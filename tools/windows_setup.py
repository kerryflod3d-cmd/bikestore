"""Asistente local de instalacion y arranque. No instala ni detiene MySQL."""
import getpass
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import webbrowser

import MySQLdb
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
KEYS = ("DJANGO_SECRET_KEY", "DJANGO_DEBUG", "DB_NAME", "DB_USER",
        "DB_PASSWORD", "DB_HOST", "DB_PORT")


def ask(label, default=None):
    value = input(f"{label}" + (f" [{default}]" if default is not None else "") + ": ").strip()
    return value or default or ""


def yes(label, default=False):
    return ask(label + " (s/n)", "s" if default else "n").lower() in ("s", "si", "sí")


def local_port(value):
    port = int(value)
    if not 1 <= port <= 65535:
        raise ValueError("Puerto fuera de rango.")
    return port


def config():
    if not ENV.is_file():
        raise RuntimeError("No existe .env. Ejecute INSTALAR.bat.")
    values = dotenv_values(ENV)
    if any(values.get(k) is None for k in KEYS if k != "DJANGO_DEBUG"):
        raise RuntimeError("El archivo .env esta incompleto. No se modificara.")
    if values["DB_HOST"] not in ("127.0.0.1", "localhost"):
        raise RuntimeError("Solo se permiten servidores locales en este asistente.")
    if values["DJANGO_SECRET_KEY"] in ("", "REEMPLAZAR"):
        raise RuntimeError("Configure una clave Django valida en .env.")
    if not values["DB_NAME"] or not values["DB_USER"]:
        raise RuntimeError("Falta el nombre de base o usuario en .env.")
    if values.get("DJANGO_DEBUG", "1") != "1":
        raise RuntimeError("Este lanzador es solo para la demostracion local (DEBUG=1).")
    local_port(values["DB_PORT"])
    return values


def connect(values, database=True):
    kwargs = dict(host=values.get("DB_HOST", "127.0.0.1"), port=local_port(values["DB_PORT"]),
                  user=values["DB_USER"], passwd=values["DB_PASSWORD"],
                  charset="utf8mb4", connect_timeout=5)
    if database:
        kwargs["db"] = values["DB_NAME"]
    return MySQLdb.connect(**kwargs)


def verify(values):
    conn = connect(values)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION(), @@port, DATABASE(), CURRENT_USER()")
            version, port, database, user = cur.fetchone()
            print(f"Servidor: {version} | Puerto: {port} | Base: {database} | Usuario: {user}")
    finally:
        conn.close()


def listening_ports():
    result = []
    # No se selecciona automaticamente el puerto del portable.
    for port in (3306, 3307, 3308):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                result.append(port)
        except OSError:
            pass
    return result


def quote_env(value):
    if any(c in value for c in ("\r", "\n", "\x00")) or "$" + "{" in value:
        raise ValueError("El valor contiene caracteres no admitidos por el asistente .env.")
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def write_config(values):
    # Nunca reemplazar credenciales preexistentes.
    text = "".join(f"{key}={quote_env(values[key])}\n" for key in KEYS)
    with ENV.open("x", encoding="utf-8", newline="\n") as out:
        out.write(text)
    print("Configuracion guardada en .env (ignorado por Git).")


def new_config():
    ports = listening_ports()
    print("Puertos locales habituales abiertos:", ", ".join(map(str, ports)) or "ninguno")
    print("MySQL debe estar instalado e iniciado. No se arrancan ni detienen servicios.")
    port = local_port(ask("Puerto de MySQL", str(ports[0] if len(ports) == 1 else 3306)))
    values = dict(DJANGO_SECRET_KEY=secrets.token_hex(32), DJANGO_DEBUG="1",
                  DB_HOST="127.0.0.1", DB_PORT=str(port))
    if yes("Ya tiene una base y un usuario dedicados a BikeStore"):
        values.update(DB_NAME=ask("Base existente"), DB_USER=ask("Usuario SQL"),
                      DB_PASSWORD=getpass.getpass("Contrasena SQL: "))
        if not values["DB_NAME"] or not values["DB_USER"]:
            raise ValueError("Base y usuario son obligatorios.")
        verify(values)
        # Comprobar representacion antes de escribir.
        for value in values.values():
            quote_env(value)
    else:
        # Nombres alfanumericos evitan comodines en privilegios SQL.
        database = ask("Nombre de la nueva base", "bikestoredb")
        if not re.fullmatch(r"[a-z][a-z0-9]{0,29}", database):
            raise ValueError("Use letras minusculas y numeros, empezando por letra.")
        admin = dict(DB_PORT=str(port), DB_USER=ask("Administrador de MySQL", "root"),
                     DB_PASSWORD=getpass.getpass("Contrasena administrativa de MySQL: "))
        conn = connect(admin, database=False)
        username = "bike" + secrets.token_hex(5)
        password = secrets.token_urlsafe(24) + "Aa1!"
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT VERSION(), @@port")
                version, actual_port = cur.fetchone()
                print(f"Servidor seleccionado: {version} | Puerto {actual_port}")
                if not yes(f"Crear base NUEVA {database} en este servidor", True):
                    raise RuntimeError("Operacion cancelada.")
                cur.execute("SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME=%s",
                            (database,))
                if cur.fetchone():
                    raise RuntimeError("Esa base ya existe. No se reutiliza ni sobrescribe.")
                # MySQL aplica DDL de manera implicita. Si hay un error parcial,
                # no se borra ningun objeto ni se cambia un usuario existente.
                cur.execute(f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
                print(f"Base creada: {database}")
                cur.execute("CREATE USER %s@%s IDENTIFIED BY %s",
                            (username, "127.0.0.1", password))
                print(f"Usuario dedicado creado: {username}")
                cur.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, INDEX, REFERENCES ON `{database}`.* TO %s@%s",
                            (username, "127.0.0.1"))
                conn.commit()
        finally:
            conn.close()
        values.update(DB_NAME=database, DB_USER=username, DB_PASSWORD=password)
        verify(values)
    write_config(values)
    return values


def child_env():
    env = os.environ.copy()
    for key in KEYS:
        env.pop(key, None)
    return env


def manage(*args):
    subprocess.run([sys.executable, str(ROOT / "manage.py"), *args],
                   cwd=ROOT, env=child_env(), check=True)


def install():
    existing = ENV.exists()
    values = config() if existing else new_config()
    verify(values)
    if not yes("Aplicar migraciones a la base identificada arriba", True):
        raise RuntimeError("Operacion cancelada. .env intacto.")
    manage("check", "--database", "default")
    manage("makemigrations", "--check", "--dry-run")
    manage("migrate", "--noinput")
    conn = connect(values)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM auth_user WHERE is_superuser=1 AND is_active=1")
            has_admin = cur.fetchone()[0] > 0
    finally:
        conn.close()
    if not has_admin:
        print("Cree la cuenta administradora de BikeStore (distinta de root de MySQL).")
        manage("createsuperuser")
    if yes("Cargar seis bicicletas ficticias para la demostracion", not existing):
        manage("shell", "-c", "exec(open('cargar_demo.py', encoding='utf-8').read())")
    print("BikeStore listo. Use INICIAR.bat y MYSQL.bat.")


def free_web_port():
    for port in range(8000, 8020):
        try:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", port))
                return port
        except OSError:
            pass
    raise RuntimeError("No hay puertos web libres entre 8000 y 8019.")


def start():
    values = config()
    verify(values)
    manage("check", "--database", "default")
    manage("migrate", "--check")
    port = free_web_port()
    url = f"http://127.0.0.1:{port}/"
    print(f"BikeStore y URL base de Postman: {url}\nCtrl+C para detener Django.", flush=True)
    child = subprocess.Popen([sys.executable, str(ROOT / "manage.py"), "runserver",
                              f"127.0.0.1:{port}", "--noreload"], cwd=ROOT, env=child_env())
    try:
        for _ in range(30):
            if child.poll() is not None:
                raise RuntimeError("Django finalizo antes de abrir la pagina.")
            try:
                with urllib.request.urlopen(url, timeout=0.5) as response:
                    if response.status == 200 and child.poll() is None:
                        webbrowser.open(url)
                        break
            except OSError:
                pass
            time.sleep(0.3)
        else:
            print("Abra manualmente la URL indicada si el navegador no se abrio.")
        if child.wait():
            raise RuntimeError("Django finalizo con error.")
    except KeyboardInterrupt:
        print("\nDeteniendo solo el servidor Django de este lanzador.")
    finally:
        if child.poll() is None:
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.terminate()
                child.wait()


def find_mysql(port):
    # Priorizar el cliente junto al servidor que escucha en el puerto elegido.
    command = (f"$c=Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1; "
               "if ($c) { (Get-CimInstance Win32_Process -Filter ('ProcessId=' + $c.OwningProcess)).ExecutablePath }")
    candidates = []
    try:
        result = subprocess.run(["powershell.exe", "-NoProfile", "-Command", command],
                                capture_output=True, text=True, errors="replace", timeout=8)
        if result.returncode == 0 and result.stdout.strip():
            candidates.append(Path(result.stdout.strip()).with_name("mysql.exe"))
    except (OSError, subprocess.TimeoutExpired):
        pass
    found = shutil.which("mysql")
    if found:
        candidates.append(Path(found))
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(key):
            candidates.extend(sorted((Path(os.environ[key]) / "MySQL").glob("MySQL Server*/bin/mysql.exe"), reverse=True))
    candidates.append(Path("C:/xampp/mysql/bin/mysql.exe"))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    answer = ask("Ruta completa al cliente mysql.exe").strip('"')
    if answer and Path(answer).is_file() and Path(answer).name.lower() == "mysql.exe":
        return Path(answer)
    raise RuntimeError("No se encontro el cliente SQL mysql.exe.")


def option(value):
    if any(c in value for c in ("\r", "\n", "\x00")):
        raise ValueError("Credencial incompatible con archivo de opciones MySQL.")
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def mysql_console():
    values = config()
    verify(values)
    executable = find_mysql(local_port(values["DB_PORT"]))
    print(f"Cliente: {executable}\nEscriba exit; para cerrar. Solo se usa el usuario de BikeStore.")
    # Archivo temporal del usuario, eliminado al cerrar normalmente el cliente.
    # La contrasena no se incluye en argumentos ni en el historial de comandos.
    with tempfile.TemporaryDirectory(prefix="bikestore-sql-") as tmp:
        defaults = Path(tmp) / "client.cnf"
        defaults.write_text("[client]\n" + "\n".join([
            "protocol=TCP", "host=" + values["DB_HOST"],
            "port=" + values["DB_PORT"],
            "user=" + option(values["DB_USER"]),
            "password=" + option(values["DB_PASSWORD"]),
        ]) + "\n", encoding="utf-8")
        subprocess.run([str(executable), f"--defaults-file={defaults}",
                        "--database=" + values["DB_NAME"]], check=True)


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in ("install", "start", "mysql"):
            raise ValueError("Uso: windows_setup.py install|start|mysql")
        {"install": install, "start": start, "mysql": mysql_console}[sys.argv[1]]()
    except KeyboardInterrupt:
        print("\nOperacion cancelada.")
        sys.exit(1)
    except (MySQLdb.Error, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        print("No se eliminan bases ni se reemplaza .env. Si hubo creacion parcial, revise los nombres indicados.", file=sys.stderr)
        sys.exit(1)
