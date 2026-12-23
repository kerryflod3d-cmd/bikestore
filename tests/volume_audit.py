"""Ejecutar exclusivamente sobre una base de prueba vacía, no sobre inventario real."""
import os,time,json
os.environ.setdefault("DJANGO_SETTINGS_MODULE","config.settings_test")
import django
django.setup()
from django.conf import settings
from django.test import Client
from django.test.utils import CaptureQueriesContext, setup_test_environment
from django.db import connection
from bicicletas.models import Bicicleta
from pathlib import Path
if connection.vendor!="sqlite" or not os.getenv("BIKESTORE_TEST_DB") or Bicicleta.objects.exists():
    raise SystemExit("Requiere una SQLite de pruebas separada y vacía.")
count=10000
start=time.perf_counter()
Bicicleta.objects.bulk_create([Bicicleta(marca="Auditoria",modelo=f"Volumen {i:05d}",tipo="mtb" if i%2 else "ruta",
    aro="29",color="Negro",precio=100000+i,stock=i%10) for i in range(count)],batch_size=500)
result={"motor":connection.vendor,"registros":count,"fixture_ms":round((time.perf_counter()-start)*1000),"pruebas":[]}
setup_test_environment()
client=Client()
for label,path,checks in [
    ("Panel","/",lambda r:r.context["total_referencias"]==count),
    ("Inventario página 1000","/bicicletas/?page=1000",lambda r:r.context["page"].number==1000 and len(r.context["page"].object_list)==10),
    ("API filtro","/api/bicicletas/?tipo=mtb",lambda r:r.json()["count"]==5000 and len(r.json()["results"])==50),
    ("API búsqueda","/api/bicicletas/?q=Volumen+09999",lambda r:r.json()["count"]==1),
]:
    tic=time.perf_counter()
    with CaptureQueriesContext(connection) as q:
        r=client.get(path)
    duration=round((time.perf_counter()-tic)*1000,2)
    assert r.status_code==200 and checks(r),(label,r.status_code)
    result["pruebas"].append({"caso":label,"ms":duration,"consultas":len(q),"status":200})
tic=time.perf_counter()
r=client.get("/bicicletas/exportar/?tipo=mtb")
body=b"".join(r.streaming_content)
assert len(body.decode("utf-8-sig").splitlines())==5001
result["pruebas"].append({"caso":"CSV filtrado","ms":round((time.perf_counter()-tic)*1000,2),"registros":5000,"status":200})
Path("evidence/volume.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
print(json.dumps(result,ensure_ascii=False,indent=2))
