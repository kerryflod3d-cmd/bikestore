# BikeStore · EVA02 / R3

Aplicación local de gestión de referencias de bicicletas, reconstruida sobre la primera entrega del 24–25 de noviembre. Programación Backend, INACAP. El proyecto cumple el alcance de la evaluación: **sin login ni registro de usuarios**. No se recomienda exponer a Internet esta aplicación local.

## Puesta en marcha (Windows x64)

1. Extraer el ZIP completo a una carpeta propia. Tener Python 3.13 o 3.14 x64 instalado y un servicio SQL compatible iniciado. Las ruedas Python están incluidas; no se requiere Internet para instalarlas.
2. Ejecutar `PREPARAR.bat`. Detecta Python mediante el lanzador `py`, crea una .venv local, instala dependencias desde wheels y solicita puerto y credenciales administrativas del motor **solo para crear una nueva base y cuenta limitada**. No sobrescribe .env ni bases existentes. Anota el nombre de la base que imprime (lo necesitarás en phpMyAdmin).
3. Si necesitas datos ficticios, ejecutar `DATOS_DEMO.bat`. Agrega 14 referencias solo si el inventario está vacío. No modifica datos existentes.
4. Ejecutar `INICIAR.bat`. Comprueba la conexión real, las migraciones y elige un puerto web libre entre 8000 y 8099. Abrir la URL que imprime. Mantener la ventana abierta.
5. Ejecutar `PRUEBAS.bat` para probar el motor SQL configurado; usa una base separada. No ejecutarlo sobre una base que contenga información útil con el nombre reservado de test.

**Importante:** Para BikeStore R3 se exige MariaDB 10.5+ o MySQL 8.0.16+ (mínimo propio de BikeStore R3 por las restricciones CHECK). MariaDB 10.4.32 que venía con XAMPP en el laboratorio no cumple el mínimo. La alternativa ya usada fue MySQL 8.4 en puerto 3307. En ese caso configurar puerto 3307; no detener ni alterar el servicio 3306. phpMyAdmin debe acceder al mismo servidor/puerto. No usar SQLite para presentar esta evaluación.

No se incluyen instaladores del motor, Python ni VC++ Redistributable. Si la máquina no tiene esos componentes, preparar e instalar con autorización antes de la defensa. Los archivos BAT no han sido ejecutados aquí en Windows. Si el lanzador py no existe, crear .venv mediante la instalación local de Python 3.13/3.14 y seguir los comandos manuales.

### Uso manual

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links=wheels -r requirements.txt
.\.venv\Scripts\python.exe configurar.py
.\.venv\Scripts\python.exe manage.py diagnostico --preflight
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py diagnostico
.\.venv\Scripts\python.exe manage.py datos_demo
.\.venv\Scripts\python.exe iniciar.py
```

También puede crearse manualmente una cuenta restringida y rellenar .env a partir de .env.example. Usa nombres de base de aplicación y prueba distintos, y permisos DDL/DML solo sobre ellas. No uses root como cuenta del proyecto. No subas .env a Git.

## R3 · novedades de uso
- Búsqueda instantánea con respaldo GET, filtros por marca/color/aro/rango de precio, orden por encabezado, tamaños de página, vista tarjetas, selección por página y CSV.
- Volver a la consulta original después de crear, ver, editar o eliminar desde el inventario. La URL de retorno se valida y solo permite el listado local.
- Borradores por pestaña (no sincronización ni autoguardado en SQL), advertencia de salida y recuperación voluntaria. El formulario muestra valor monetario calculado y formato CLP.
- POST de creación usa una clave UUID por intención. Si se repite el mismo cuerpo con la misma clave, devuelve la respuesta original sin crear otra fila. Si cambia el cuerpo, 409. No reutilizar claves para operaciones nuevas; no hay garantía de unicidad comercial para claves diferentes. PUT/PATCH/DELETE usan If-Match; cambios sin efecto no incrementan versión.
- Conflictos de edición muestran datos actuales frente a los propuestos. Solo tras aceptación explícita de la nueva versión puede reintentarse. El historial muestra diferencias reales por campo.
- Duplicar precarga características y deja stock en cero, sin escribir hasta confirmar. Se conserva eliminación física comprobable en SQL.
- Diagnóstico de lectura en /diagnostico/ y modo --preflight antes de migrar. El panel no equivale a una prueba completa de permisos de escritura.

## Respaldo lógico y restauración
Detén el servidor local y asegúrate de que no hay otras escrituras durante el respaldo. Estos comandos son para los modelos de BikeStore, no sustituyen un respaldo completo de MySQL/MariaDB:
```powershell
.\.venv\Scripts\python.exe manage.py dumpdata bicicletas --output bikestore-respaldo.json
```
Usa un nombre nuevo, conserva el archivo de manera privada y no lo subas a Git. Para probar la restauración prepara otra carpeta del proyecto y una base SQL nueva, vacía, con migraciones aplicadas; verifica antes el nombre/puerto usando diagnostico y luego ejecuta:
```powershell
.\.venv\Scripts\python.exe manage.py loaddata bikestore-respaldo.json
```
No cargar sobre una base con datos existentes. La restauración no se ejecuta automáticamente. Comprobar recuento, IDs, versiones, stock e historial. La evidencia incluida prueba el procedimiento en SQLite, no en SQL nativo.

## Arquitectura

- **Configuración:** config/settings.py, rutas globales, variables .env.
- **Dominio:** bicicletas/models.py (modelo original, campos conservados, migración de endurecimiento).
- **Validación:** bicicletas/forms.py, compartida entre API y vistas web.
- **Presentación:** templates, CSS/JS y fotografía local (generada previamente para BikeStore). Los precios de demostración y las existencias son ficticios.
- **Controladores:** views.py permite gestión tradicional GET/POST. api.py implementa una API JSON con GET, HEAD, POST, PUT, PATCH, DELETE y OPTIONS. Las escrituras sobre una referencia existente requieren If-Match con el ETag obtenido al consultarla. JavaScript usa POST al crear, PUT al editar, PATCH para ajuste rápido desde la ficha y DELETE al confirmar. Sin JS, los formularios de crear, editar y eliminar siguen operando mediante POST.
- **Servicios:** services.py centraliza escrituras atómicas, bitácora y control de versiones; una edición obsoleta recibe 412 vía API (409 por formulario web). Las creaciones potencialmente duplicadas exigen confirmación; no hay unicidad impuesta para referencias físicamente equivalentes. El historial registra operaciones de la aplicación, no cambios SQL externos. CSV filtrado con protección básica frente a fórmulas.
- **Base:** MySQL/MariaDB con mysqlclient. Modo estricto; restricciones de stock, precio, tipo, aro y campos de texto no vacíos. Los datos se validan en formularios/API; no toda restricción de formulario equivale a una restricción de motor.
- **Seguridad prevista:** CSRF en escrituras web y API, escape HTML de Django, ORM parametrizado, allowlist en filtros/orden, límites de tamaños, mensajes de error controlados. No es una auditoría de penetración ni una aplicación autenticada.
- **Errores:** 404 al no existir recurso, 400 al rechazar el contenido, 403 al faltar token CSRF, 405 método inválido, 413 cuerpo excesivo, 415 formato no aceptado, 409 duplicado sin confirmación / conflicto web, 412 versión obsoleta, 428 precondición ausente, 503 simulado para fallos de motor.

### API (Postman)

Importa `postman/BikeStore_EVA02.postman_collection.json` y configura baseUrl al puerto mostrado. Primera llamada GET obtiene la cookie; Postman debe mantener cookies habilitadas. Ejecutar de principio a fin en inventario de demostración; crea y elimina una referencia temporal. No borrar referencias reales.

## Demostración de persistencia

En phpMyAdmin, seleccionar exactamente la BD indicada por diagnostico. Ejecutar:

```sql
SELECT VERSION(), @@port, DATABASE();
SELECT id, marca, modelo, tipo, aro, color, precio, stock, version
FROM bicicletas_bicicleta ORDER BY id;
```

Registrar un modelo temporal, verificar la fila, editarlo conservando su ID, ajustar stock y verificar en SQL. Cancelar eliminación y demostrar que persiste; confirmar y repetir consulta. Evitar realizar cambios destructivos sobre inventarios reales.

## Pruebas y limitaciones

Resultados auditados de R3: 91 pruebas Django, 19 aserciones Newman, 25 casos Chromium y 30 pantallas (10 escritorio, 10 tablet, 10 móvil). Carga de 10.000 referencias y cuatro verificaciones de migración/recuperación en bases SQLite independientes. Se incluyen scripts, registros y capturas en tests y evidence. Para la validación real en Windows consulta CODEX_VALIDACION.md.

La evidencia de este paquete fue obtenida con Django 5.2.19 en Linux y perfil explícito config.settings_test (SQLite, únicamente para validar lógica). Son pruebas reales del sistema; **no prueban compatibilidad de MySQL/MariaDB ni Windows**. Para la nota máxima falta ejecutar PREPARAR, PRUEBAS y el CRUD en la máquina Windows con la base real, y repetir los diagnósticos en el laboratorio. El sistema normal nunca hace fallback a SQLite.

Para pruebas locales sin MySQL, instalar Django y python-dotenv (y el resto de dependencias puras) y usar:
```bash
python manage.py test --settings=config.settings_test
python manage.py migrate --settings=config.settings_test
python manage.py datos_demo --settings=config.settings_test
python manage.py runserver --settings=config.settings_test --insecure
```
El último comando sirve únicamente para revisar la interfaz. No usar la vista de prueba en la defensa.

## Git y distribución

Esta revisión se integra como EVA02 R3 desde el commit histórico `3855309` (BikeStore 1.0, 25/11/2026), mediante ramas de backend, frontend, pruebas y documentación. `main` (EVA04) se conserva intacta. La integración de la versión ya desarrollada se realiza ahora, sin fechas ni autores retroactivos.

El repositorio incluye el código y las evidencias de texto; por práctica de distribución, los paquetes de terceros (`wheels/`) y las capturas de auditoría no se versionan. Se conservan en el ZIP original de entrega `BikeStore_EVA02_R3.zip` (SHA-256: `755d54f94179dc126413eedb64c5c88f4118141f463e36dff0a99a678a99b2eb`). Solicita ese ZIP a Iván para la instalación sin Internet. Copia su carpeta `wheels/` a la raíz de esta rama antes de ejecutar PREPARAR.bat. Como alternativa, en Windows con Internet y Python compatible, genera los wheels con:

```powershell
py -3.13 -m pip download --only-binary=:all: -r requirements.txt -d wheels
```

Usa una base nueva, no la base de EVA04. Reproduce las pruebas antes de certificar MySQL/MariaDB y Windows. El repositorio no contiene claves reales, bases de datos ni entornos virtuales.
