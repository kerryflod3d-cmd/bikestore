# BikeStore — EVA04

Sistema de gestión de inventario de bicicletas para Programación Backend (INACAP). Amplía la aplicación original con autenticación de usuarios, sesiones persistentes revocables y una API REST protegida con `TokenAuthentication` de Django REST Framework (no JWT).

## Requisitos

- Python 3.12 o 3.13 recomendado para reducir problemas de compatibilidad de dependencias.
- MySQL Server 8.4 LTS recomendado (Django 5.2 admite MySQL desde 8.0.11; usar 8.0.16 o superior para que las restricciones CHECK se apliquen). XAMPP incluye normalmente MariaDB, no MySQL Server; si se usa MariaDB, Django 5.2 requiere 10.5 o superior y el docente debe aceptar esa alternativa.
- Git, y Postman para la demostración.
- Las dependencias se especifican por rangos compatibles; generar un archivo de versiones exactas en el entorno de entrega tras instalar y probar.

## Instalación en Windows (PowerShell)

Si ya tienes el repositorio y `.env`, conserva tu archivo `.env`, la carpeta `.git` y el entorno virtual si es compatible. No elimines tu base de datos existente. Integra los archivos de esta actualización sobre el repositorio original.

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Si tienes Python 3.13 en vez de 3.12, cambia `py -3.12` por `py -3.13`. Verifica `python --version` y `python -m pip show Django djangorestframework mysqlclient`. Si `mysqlclient` no tiene una rueda compatible, utiliza una versión de Python soportada con una rueda disponible; no cambies silenciosamente a SQLite.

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
6. Presentar historial Git, ramas remotas, contribuciones reales de cada integrante y Merge.

## Trabajo colaborativo

El ZIP original de GitHub no incluye `.git`. El ZIP EVA04 tampoco crea commits ni ramas ficticias. Integrar los cambios en el repositorio original y distribuir responsabilidades reales. Ejemplo: un integrante integra sesiones y vistas; otro integra API, pruebas y documentación, revisando juntos los archivos compartidos. Crear las ramas desde una base común, hacer commits propios y resolver conflictos reales si ocurren. No es necesario inventar conflictos.

```powershell
git switch main
git pull --ff-only
git switch -c eva04/ivan-auth
# Integrar y revisar archivos correspondientes al aporte propio.
git add <archivos-revisados>
git commit -m "Implementa autenticacion y sesiones persistentes"
git push -u origin eva04/ivan-auth
```

El otro integrante crea su propia rama desde `main`, realiza sus aportes y publica. Luego integrar mediante Merge o pull requests con merge commit y verificar el resultado con `git log --graph --oneline --all`. No compartir las credenciales del compañero ni atribuirle cambios que no realizó.

## Estado de validación de esta entrega

Se revisó la sintaxis de los archivos Python y se conservaron las migraciones anteriores. Las 38 pruebas están preparadas, pero no se han ejecutado en el entorno de generación por falta de Django/DRF/MySQL y ausencia de acceso a las dependencias. La instalación, las migraciones, pruebas con MySQL y demo del navegador/Postman deben verificarse en el equipo de entrega antes de considerar la evaluación terminada.

Autor del proyecto original: Iván Morales.
