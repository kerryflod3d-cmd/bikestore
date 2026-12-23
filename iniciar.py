"""Selecciona un puerto disponible en loopback y ejecuta Django localmente."""
import os, socket, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
def main():
    if not (root/".env").exists():
        print("Falta .env. Ejecuta PREPARAR.bat."); return 2
    check=subprocess.run([sys.executable,"manage.py","diagnostico"])
    if check.returncode: return check.returncode
    for port in range(8000,8100):
        try:
            with socket.socket() as s:
                s.bind(("127.0.0.1",port))
            break
        except OSError: continue
    else:
        print("No hay puerto web disponible entre 8000 y 8099."); return 3
    print(f"Abre http://127.0.0.1:{port}/ en el navegador. Ctrl+C para detener.",flush=True)
    try: return subprocess.call([sys.executable,"manage.py","runserver",f"127.0.0.1:{port}","--insecure","--noreload"])
    except KeyboardInterrupt: return 0
if __name__=="__main__":sys.exit(main())
