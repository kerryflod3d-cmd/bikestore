"""Auditoría destructiva solo sobre una SQLite temporal creada por este script."""
import json, os, sqlite3, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BOOT="import django; django.setup(); "
def run(env,*args):
    return subprocess.check_output([sys.executable,*args],cwd=ROOT,env=env,text=True)
with tempfile.TemporaryDirectory(prefix="bikestore-recovery-") as tmp:
    db=Path(tmp)/"recovery.sqlite3"
    env={**os.environ,"DJANGO_SETTINGS_MODULE":"config.settings_test","BIKESTORE_TEST_DB":str(db)}
    results={"motor":"sqlite","casos":[]}
    # Construye un esquema de la revisión original, sin tocar la BD de ningún usuario.
    run(env,"manage.py","migrate","bicicletas","0002","--noinput")
    with sqlite3.connect(db) as c:
        c.execute("""INSERT INTO bicicletas_bicicleta (marca,modelo,tipo,aro,color,precio,stock,descripcion,fecha_registro)
                  VALUES ('Recuperacion','R1','mtb','29','Negro',100000,12,'Registro histórico','2026-12-19 12:00:00')""")
        before=c.execute("SELECT id,marca,modelo,tipo,aro,color,precio,stock,descripcion,fecha_registro FROM bicicletas_bicicleta").fetchall()
    run(env,"manage.py","migrate","--noinput")
    with sqlite3.connect(db) as c:
        after=c.execute("SELECT id,marca,modelo,tipo,aro,color,precio,stock,descripcion,fecha_registro FROM bicicletas_bicicleta").fetchall()
        assert before==after and c.execute("SELECT version FROM bicicletas_bicicleta").fetchone()==(1,)
        assert c.execute("SELECT COUNT(*) FROM bicicletas_operacion").fetchone()==(0,)
    results["casos"].append({"caso":"Migración 0002 → 0004, preservación de ID y datos","resultado":"OK"})
    # Escribe, añade historial, interrumpe antes del commit y reabre en otro proceso.
    write=BOOT+"""
from django.db import transaction
from bicicletas.models import Bicicleta,Operacion
import time
with transaction.atomic():
    b=Bicicleta.objects.get()
    b.stock=99; b.version=2; b.save()
    Operacion.objects.create(referencia=b.pk,nombre=str(b),accion='editar',antes={'stock':12},despues={'stock':99},origen='web')
    print('ESCRITURA_SIN_COMMIT',flush=True)
    time.sleep(60)
"""
    p=subprocess.Popen([sys.executable,"-u","-c",write],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        assert p.stdout.readline().strip()=="ESCRITURA_SIN_COMMIT",p.stderr.read()
        p.kill(); p.wait(timeout=10)
    finally:
        if p.poll() is None: p.kill(); p.wait()
    check=BOOT+"""
from bicicletas.models import Bicicleta,Operacion
from django.db import connection
b=Bicicleta.objects.get()
assert b.stock==12 and b.version==1 and Operacion.objects.count()==0
with connection.cursor() as c:
    c.execute('PRAGMA integrity_check'); assert c.fetchone()==('ok',)
"""
    run(env,"-c",check)
    results["casos"].append({"caso":"Corte antes de commit: rollback de datos e historial, integridad al reabrir","resultado":"OK"})
    commit=BOOT+"""
from bicicletas.models import Bicicleta,Operacion
from django.db import transaction
with transaction.atomic():
    b=Bicicleta.objects.get()
    b.stock=15; b.version=2; b.save()
    Operacion.objects.create(referencia=b.pk,nombre=str(b),accion='editar',antes={'stock':12},despues={'stock':15},origen='web')
"""
    run(env,"-c",commit)
    run(env,"-c",BOOT+"from bicicletas.models import Bicicleta,Operacion; b=Bicicleta.objects.get(); assert b.stock==15 and b.version==2 and Operacion.objects.count()==1")
    results["casos"].append({"caso":"Persistencia de escritura confirmada al reiniciar proceso","resultado":"OK"})
    # Respaldar la aplicación detenida y restaurar en otra base vacía.
    fixture=Path(tmp)/"respaldo.json"
    run(env,"manage.py","dumpdata","bicicletas","--output",str(fixture))
    target={**env,"BIKESTORE_TEST_DB":str(Path(tmp)/"restored.sqlite3")}
    run(target,"manage.py","migrate","--noinput")
    run(target,"manage.py","loaddata",str(fixture))
    run(target,"-c",BOOT+"from bicicletas.models import Bicicleta,Operacion; b=Bicicleta.objects.get(); assert b.stock==15 and b.version==2 and Operacion.objects.count()==1")
    results["casos"].append({"caso":"Respaldo lógico y restauración en base nueva", "resultado":"OK"})
    (ROOT/"evidence/recovery.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(results,ensure_ascii=False,indent=2))
