# BikeStore V7 — EVA04

Sistema de gestión de inventario de bicicletas para Programación Backend (INACAP). Amplía la aplicación original con autenticación de usuarios, sesiones persistentes revocables y una API REST protegida con `TokenAuthentication` de Django REST Framework (no JWT).


## Estado de la V7 (15 de diciembre de 2026)

Versión visual Carbon / Race aprobada. Recursos fotográficos locales, sin descargas externas. Resultados de la instalación local: 46/46 pruebas Django (69,560 s), 12/12 verificaciones Postman y 18/18 pruebas Chromium; motor comprobado MariaDB 10.11.19. La misma V7, en el commit `4bda6abe717f1b468493045417fe300a13f8f8ac`, aprobó también 46/46 pruebas Django, 12/12 aserciones Postman mediante Newman y 18/18 casos Chromium sobre MySQL Community Server 8.4.13 (paquete Windows x64 8.4.13.1 LTS), con 24 migraciones desde un esquema vacío. Se conserva el backend auditado. Ver [registro de auditoría](docs/AUDITORIA_EVA04.md) y [cambios V7](V7_CAMBIOS.md). Las evidencias completas se conservan localmente; no se publican secretos ni perfiles de prueba.

## Requisitos

- Python 3.14.4 x64 es la versión comprobada en la auditoría MySQL. Python 3.12 o 3.13 son alternativas no verificadas en esa auditoría.
- MySQL Server 8.4 LTS recomendado (Django 5.2 admite MySQL desde 8.0.11; usar 8.0.16 o superior para que las restricciones CHECK se apliquen). XAMPP incluye normalmente MariaDB, no MySQL Server; si se usa MariaDB, Django 5.2 requiere 10.5 o superior y el docente debe aceptar esa alternativa.
- Git, y Postman para la demostración.
- Las dependencias se especifican por rangos compatibles en `requirements.txt`; `requirements-docente.txt` contiene las versiones exactas validadas sobre MySQL.

## Instalación en Windows (PowerShell)

Si ya tienes el repositorio y `.env`, conserva tu archivo `.env`, la carpeta `.git` y el entorno virtual si es compatible. No elimines tu base de datos existente. Integra los archivos de esta actualización sobre el repositorio original.

```powershell
py -3.14 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-docente.txt
```

Para reproducir exactamente la auditoría, utiliza Python 3.14.4 x64. Verifica `python --version` y `python -m pip show Django djangorestframework mysqlclient`. Si `mysqlclient` no tiene una rueda compatible, utiliza una versión de Python soportada con una rueda disponible; no cambies silenciosamente a SQLite.

### Base de datos

Inicia MySQL Server y, desde MySQL Workbench o un cliente SQL con una cuenta administrativa, ejecuta (solo si todavía no existen la BD y el usuario):

```sql
CREATE DATABASE bikestore_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'bikestore_user'@'127.0.0.1' IDENTIFIED BY 'TU_CONTRASENA';
GRANT ALL PRIVILEGES ON bikestore_db.* TO 'bikestore_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON test_bikestore_db.* TO 'bikestore_user'@'127.0.0.1';
SELECT VERSION();
```

Usa tu contraseña real en el archivo local `.env`. Si ya hay una base de datos con bicicletas, realiza una copia de seguridad antes de migrar. No ejecutes `flush` ni borres la migración 0001.

```powershell
# Solo si no existe .env:
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Configura `.env` con la clave generada y las credenciales SQL. `DJANGO_DEBUG=1` es para la demo local HTTP; una instalación pública exige HTTPS, `DJANGO_DEBUG=0` y configurar hosts permitidos. No publiques `.env`, contraseñas, cookies ni tokens.

```powershell
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py check
python manage.py createsuperuser
python manage.py test bicicletas
python manage.py runserver
```

Si ya tienes un usuario, no necesitas crear otro. Visita http://127.0.0.1:8000/ e inicia sesión. El usuario creado por Django puede iniciar sesión tanto por la web como por la API. No hay registro público de usuarios.

## Arquitectura

- `bicicletas/models.py`: bicicleta original y `SesionUsuario`, registro con FK al usuario, clave de sesión, fecha de creación, expiración y revocación.
- `bicicletas/auth_views.py`: login web, logout y administración de sesiones.
- `bicicletas/decorators.py`: wrapper `sesion_requerida` con `functools.wraps` que verifica usuario, identificador de sesión, vigencia y revocación antes de permitir el acceso a las vistas HTML.
- `bicicletas/serializers.py`: validación y representación JSON de bicicletas.
- `bicicletas/api.py`: login por token, logout y CRUD REST.
- `bicicletas/test_eva04.py`: 19 nuevas pruebas; `bicicletas/tests.py`: 19 pruebas originales adaptadas al login.

La interfaz web usa una cookie `sessionid` persistente, HttpOnly, SameSite=Lax y de duración fija de 7 días. El contenido de la sesión vive en `django_session`; el registro de administración está en `bicicletas_sesionusuario`. Se puede invalidar una sesión propia desde «Sesiones»; nunca se presenta la clave de sesión en el HTML.

La API usa exclusivamente `Authorization: Token CLAVE`. El login API retorna el token asociado a la cuenta y no crea una sesión de navegador. El login web crea el token si falta, pero no lo muestra ni lo almacena en el navegador. Se obtiene por `/api/login/` usando credenciales válidas. DRF usa un token por usuario en `authtoken_token` y no tiene vencimiento automático. Cerrar sesión web invalida la sesión actual y el token de esa cuenta; cerrar sesión API invalida el token, sin cerrar sesiones web. Revocar otra sesión web invalida esa sesión concreta, no el token compartido de la cuenta. Estas son decisiones explícitas para separar los dos mecanismos y usar TokenAuthentication estándar.

## API REST

| Método | Ruta | Respuesta de éxito |
|---|---|---|
| POST | `/api/login/` | 200 con token |
| GET | `/api/bicicletas/` | 200, lista JSON |
| GET | `/api/bicicletas/{id}/` | 200, objeto JSON |
| POST | `/api/bicicletas/` | 201, objeto creado |
| PUT | `/api/bicicletas/{id}/` | 200, objeto actualizado |
| DELETE | `/api/bicicletas/{id}/` | 204 |
| POST | `/api/logout/` | 204, token eliminado |

Login API (JSON): `{"username":"TU_USUARIO","password":"TU_CONTRASENA"}`.

Datos de ejemplo para crear o modificar:

```json
{"marca":"Trek","modelo":"Marlin 6","tipo":"mtb","aro":"29","color":"Negro","precio":399990,"stock":3,"descripcion":"Bicicleta de ejemplo"}
```

Sin token o con token inválido: 401. Datos inválidos: 400. ID inexistente: 404. La colección `postman/BikeStore_EVA04.postman_collection.json` automatiza la secuencia de demostración con variables locales; configura usuario y contraseña en Postman y no compartas la colección exportada con valores sensibles.

## Demostración y evidencia

1. Abrir una ruta protegida sin sesión: redirección al login. Probar credenciales erróneas y correctas.
2. Cerrar y abrir el navegador manteniendo cookies; confirmar que el inventario sigue accesible. Abrir otra sesión en otro perfil o navegador y revocarla desde «Sesiones»; recargar el segundo navegador.
3. Ejecutar la colección Postman en orden. Mostrar 401 sin token; login API; listar; crear; consultar por ID; actualizar; validar error 400; eliminar; verificar 404; logout y nuevo 401.
4. Mostrar persistencia en MySQL mediante `SHOW TABLES;`, `SELECT VERSION();`, `SELECT id, marca, modelo, precio, stock FROM bicicletas_bicicleta;` y `SELECT id, usuario_id, creada, expira, revocada FROM bicicletas_sesionusuario;`. No mostrar claves de sesión ni tokens completos. Capturar la creación/actualización antes de eliminar el registro de prueba.
5. Ejecutar `python manage.py test bicicletas`. Registrar salida real, no afirmar que pasa si no se ha ejecutado.
6. Presentar historial Git, ramas remotas, commits y merges reales del trabajo individual.

## Control de versiones

Autor: Iván Morales. El trabajo se realiza individualmente; las ramas representan responsabilidades técnicas reales, no integrantes distintos. Las etapas originales de EVA04 y V7 se integran desde sus archivos fuente mediante commits y merges, conservando el historial de BikeStore 1.0. La modalidad individual debe confirmarse con el docente, dado que la pauta especifica parejas.

Consultar el historial con `git log --graph --oneline --all` y las ramas remotas con `git branch -r`.

## Historial de validación anterior (V1–V6)

Las 38 pruebas de V1 fueron ejecutadas por Iván en su equipo Windows: todas aprobadas, 0 errores, 58,142 segundos. V6 conserva el backend de V1 y añade ocho pruebas de regresión. Las pruebas fueron repetidas posteriormente en V7; véase el registro de auditoría al inicio.

Autor del proyecto original: Iván Morales.


## V6 — Atelier Performance / Studio

Seis imágenes IA fotorrealistas locales por categoría, catálogo y tabla con recursos WebP, vista previa y confirmación de eliminación con imagen referencial. No se añadió ninguna pantalla, entidad ni endpoint. El logo y los colores de V5 se conservaron y refinaron.

Para actualizar, extraer el parche V6 en la carpeta que contiene `manage.py`, manteniendo `.env`, `.venv`, `.git` y la base de datos. No reinstalar dependencias ni descargar fotos. Reiniciar el servidor y actualizar el navegador. Ejecutar `python manage.py test --verbosity 2`: se esperan 46 pruebas (38 originales y ocho regresiones nuevas); el resultado debe verificarse en el equipo de entrega. Los recursos visuales no describen modelos reales. `cargar_demo.py` es opcional y solo añade registros ficticios.

La V6 no cambia modelos, migraciones, rutas, sesiones, API ni lógica de negocio. El catálogo sigue siendo utilizable como tabla sin JavaScript. La auditoría posterior de V7 validó MySQL nativo, evidencias funcionales y Postman; las ramas y merges están publicados. La defensa individual y la aceptación de la modalidad individual corresponden al docente.

### Seguridad y alcance

HTTP y DEBUG son exclusivamente para la demo local. No publicar el servidor de desarrollo. Utilizar una cuenta SQL limitada a la base del proyecto y su base de pruebas; no publicar `.env`, contraseñas, tokens ni claves de sesión. Rotar cualquier secreto divulgado. Para producción faltaría HTTPS, configuración de hosts, gestión de secretos, limitación de intentos de login, permisos por rol si el negocio lo requiere, respaldos y estrategia de expiración/rotación de tokens. El TokenAuthentication de DRF estándar no expira automáticamente.

Véase `CONTROL_EVA04.md` para el cierre y `CREDITOS_FOTOGRAFIA.md` para la procedencia de recursos.
