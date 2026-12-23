"""Prepara una base y cuenta nuevas. No modifica bases preexistentes."""
from pathlib import Path
import getpass, secrets, re, sys
import MySQLdb

path=Path(__file__).resolve().parent/".env"
def main():
    if path.exists():
        print("Ya existe .env. No se sobrescribirá. Si es una configuración válida, continúa con PREPARAR.bat.")
        return
    print("Motor requerido: MySQL 8.0.16+ o MariaDB 10.5+. No se instalará ni modificará el motor.")
    raw=input("Puerto del servidor SQL [3306]: ").strip() or "3306"
    if not raw.isdigit() or not 1<=int(raw)<=65535:
        raise ValueError("Puerto inválido.")
    admin=input("Usuario administrador del motor [root]: ").strip() or "root"
    password=getpass.getpass("Contraseña del administrador SQL (vacía si corresponde): ")
    conn=MySQLdb.connect(host="127.0.0.1", port=int(raw),user=admin,passwd=password,connect_timeout=5,charset="utf8mb4")
    conn.autocommit(True)
    cur=conn.cursor()
    cur.execute("SELECT VERSION(), @@version_comment, @@port")
    version, comment, port=cur.fetchone()
    m=re.search(r"(\d+)\.(\d+)\.(\d+)",version.removeprefix("5.5.5-"))
    if not m: raise RuntimeError(f"No se reconoce el motor: {version}.")
    v=tuple(map(int,m.groups()))
    maria="mariadb" in version.lower() or "mariadb" in comment.lower()
    minimum=(10,5,0) if maria else (8,0,16)
    print(f"Motor detectado: {version}, {comment}, puerto {port}")
    if v<minimum:
        raise RuntimeError("Versión SQL incompatible. Usa MySQL 8.0.16+ (por ejemplo 8.4) en otro puerto o MariaDB 10.5+.")
    suffix=secrets.token_hex(3)
    db="bikestoreeva02"+suffix; testdb="bikestoretest"+suffix; user="bseva02"+suffix
    app_password=secrets.token_urlsafe(24)
    print(f"Se creará la nueva base {db} y la cuenta {user}, con permisos únicamente sobre esta base y {testdb}.")
    if input("¿Continuar? [s/N]: ").strip().lower()!="s":
        print("Cancelado sin crear bases ni usuarios."); return
    try:
        cur.execute(f"CREATE DATABASE `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cur.execute("CREATE USER %s@%s IDENTIFIED BY %s",(user,"127.0.0.1",app_password))
        for schema in (db,testdb):
            cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES ON `{schema}`.* TO %s@%s",(user,"127.0.0.1"))
        # Confirma acceso real de la cuenta limitada antes de persistir configuración.
        limited=MySQLdb.connect(host="127.0.0.1",port=int(raw),user=user,passwd=app_password,db=db,connect_timeout=5,charset="utf8mb4")
        limited.close()
        with path.open("x",encoding="utf-8") as f:
            f.write(f"DJANGO_SECRET_KEY={secrets.token_urlsafe(48)}\nDJANGO_DEBUG=0\nDB_NAME={db}\nDB_TEST_NAME={testdb}\nDB_USER={user}\nDB_PASSWORD={app_password}\nDB_HOST=127.0.0.1\nDB_PORT={raw}\n")
        print("Configuración creada. El administrador SQL no se guarda.")
    except Exception:
        print(f"No se completó la configuración. Revisa únicamente los recursos nuevos {db}, {testdb}, {user}; no se eliminó nada automáticamente.",file=sys.stderr)
        raise
    finally: conn.close()
if __name__=="__main__":
    try: main()
    except (MySQLdb.Error,ValueError,RuntimeError,OSError) as exc:
        print(f"Configuración no completada: {exc}",file=sys.stderr); sys.exit(1)
