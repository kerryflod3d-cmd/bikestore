# Aceptación adicional · Windows y SQL real
## Encargo para Codex en el PC de Iván
Ejecutar exclusivamente las verificaciones de entorno faltantes, no reimplementar BikeStore ni repetir innecesariamente la auditoría Linux/SQLite. Trabajar sobre una extracción separada de R3. No modificar R1, R2, proyectos funcionales, XAMPP, el motor de puerto 3306 ni bases existentes; no elevar privilegios o instalar nuevos servicios sin autorización. No guardar contraseñas en evidencias. Si falta un motor compatible, registrar BLOQUEADO y solicitar autorización para una instalación aislada.

### 1. Inventario de entorno
En PowerShell, desde la carpeta extraída:
```powershell
py -0p
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 3306,3307,3308 }
Get-Service | Where-Object { $_.Name -match 'mysql|maria' }
```
Preferir MySQL 8.4 en 3307 si sigue instalado. MariaDB 10.4 del laboratorio no es compatible. La segunda comprobación debe usar una instancia MariaDB compatible, preferiblemente 10.11, sin tocar la anterior. Usar carpetas distintas por motor y bases/usuarios nuevos; no copiar .env entre ellas.

### 2. Inicio limpio y pruebas por motor
Ejecutar PREPARAR.bat, introducir únicamente los datos del motor seleccionado y confirmar creación de recursos nuevos. La cuenta SQL administrativa no se persiste; datos de aplicación y test son distintos. Capturar el nombre de base, puerto y versión, nunca las claves.
```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py showmigrations
.\.venv\Scripts\python.exe manage.py diagnostico
.\.venv\Scripts\python.exe manage.py test --noinput --verbosity 2
.\.venv\Scripts\python.exe manage.py datos_demo
.\.venv\Scripts\python.exe iniciar.py
```
Antes de test --noinput confirmar que DB_TEST_NAME es una base reservada de pruebas, nueva y distinta de DB_NAME. Si se detecta una base de test preexistente cuya identidad no es inequívoca, detenerse. No aceptar SQLite: el diagnóstico debe mostrar SQL real. Revisar resultados completos, investigar cualquier fallo y autorizar una corrección solo con repro fácil de repetir. No instalar dependencias globalmente.

### 3. Prueba funcional
Sobre la base ficticia, con el servidor iniciado en otra terminal:
- Ejecutar Postman o Newman con el puerto impreso y la colección postman/BikeStore_EVA02.postman_collection.json. Confirmar POST 201, PUT y PATCH 200, DELETE 204 y GET 404 posterior.
- Abrir la interfaz en Chromium: probar las dos pantallas de form, stock, filtros, CSV, historial y dos pestañas concurrentes. Comprobar que la obsoleta no sobrescribe la otra. 
- Si Playwright Python está ya disponible, configurar las variables que indican tests/browser_workflow.py y tests/visual_audit.py y ejecutarlos con el navegador instalado. Si no, documentar una verificación manual; solicitar permiso antes de instalar herramientas.
- En phpMyAdmin o cliente SQL, consultar VERSION(), @@port, DATABASE(), y verificar la fila temporal después de POST, PUT y PATCH; tras DELETE comprobar su ausencia y que permanezca el historial.
- Reiniciar solo el servidor Django de prueba: comprobar persistencia del inventario y del historial. No detener el motor de una instalación compartida. La recuperación ante caída del motor se prueba únicamente en una instancia desechable autorizada.
- Verificar restricciones en SQL mediante escrituras inválidas en una base de prueba aislada y confirmar que la transacción revierte.
- En una base desechable adicional, migrar primero a bicicletas 0002, crear datos válidos representativos del esquema R1, migrar a 0004 y comprobar preservación de filas, IDs y versión inicial. No migrar bases de uso real.
- Comprobar inicio en un puerto alternativo si el preferido está ocupado por un proceso propio de prueba; dejar los procesos de terceros intactos.
- Registrar resultado por cada motor con versión, captura y salida de terminal, tiempos y fallos. No considerar aprobada una prueba bloqueada o no ejecutada.

### 4. Ensayo de instalación/defensa
Si se necesita certificar instalación de cero, usar una VM Windows 11 limpia con Python y motor previamente instalados por un método autorizado, probar PREPARAR sin internet y verificar que el conjunto de wheels permite instalar dependencias. R3 no incluye instaladores de Windows/Python/SQL. En INACAP repetir diagnóstico real y CRUD de muestra. Preparar Git auténtico y el guion DEFENSA.md con Iván.

### 5. R3 (casos específicos)
Ejecutar tests/browser_r3.py únicamente sobre una base demo nueva sembrada con datos_demo (usa SQLite para el caso diagnóstico; en SQL comprobar manualmente el estado correcto). Repetir idempotencia POST con misma clave y cuerpo, conflicto por cuerpo diferente, actualización sin cambios, conflicto entre pestañas, retorno al filtro, respaldo/restauración en base distinta. Para concurrencia de verdad, usar dos conexiones SQL separadas sobre una base desechable y comprobar un único resultado por clave y no sobrescritura de versión. No detener el SQL compartido.
