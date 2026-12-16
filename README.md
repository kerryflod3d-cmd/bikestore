# BikeStore

Sistema web de gestión de inventario de bicicletas para la evaluación EVA04 de Programación Backend (INACAP).

## Funcionalidades

- Inventario con registro, búsqueda, filtros, edición y eliminación de bicicletas.
- Inicio y cierre de sesión; sesiones persistentes y revocables.
- API REST protegida mediante TokenAuthentication de Django REST Framework.
- Validaciones en formularios, serializadores y base de datos MySQL.

## Requisitos

Entorno validado en Windows x64: Python 3.14.4, MySQL Community Server 8.4.13 (paquete 8.4.13.1), Django 5.2.20 y Django REST Framework 3.16.1. Para MySQL se requiere el runtime de Microsoft Visual C++ x64. Postman es opcional para probar la API.

## Instalación

### Instalación guiada (Windows)

1. Instalar Python 3.14 x64 con el lanzador `py`, y tener un servidor MySQL compatible iniciado. Se recomienda MySQL 8.4.13, que ya fue validado con la aplicación.
2. Clonar el repositorio y abrir `INSTALAR.bat`. Instala las dependencias en `.venv`, solicita el puerto SQL y permite crear una base nueva con un usuario dedicado o usar una base dedicada existente. Solo solicita la cuenta administrativa de MySQL para crear una base nueva; no guarda esa contraseña. Si existe `.env`, lo conserva. Crea las tablas y, si hace falta, solicita crear el administrador web. La carga de seis bicicletas ficticias es opcional.
3. Abrir `INICIAR.bat` para iniciar Django y abrir el navegador. Indica la URL real (8000 o el siguiente puerto libre entre 8000 y 8019); úsala también en Postman. Ctrl+C detiene únicamente Django.
4. Abrir `MYSQL.bat` para consultar la misma base desde el cliente SQL nativo, con el usuario de BikeStore. Detecta el cliente junto al servidor o en ubicaciones habituales. Si no se encuentra, solicita la ruta de `mysql.exe`. No se guarda la contraseña administrativa; utiliza un archivo temporal de opciones para las credenciales de la aplicación y lo elimina al cerrar normalmente.

Los lanzadores no instalan Python ni MySQL, no arrancan ni detienen servicios SQL, no requieren el portable y no cambian las vistas, modelos ni API. Para instalar dependencias se necesita acceso a PyPI o una caché/fuente local. Usar una base dedicada al proyecto; nunca una base de terceros. Si un servidor tiene varios puertos, elegir el correcto (por ejemplo, 3306 para una instalación estándar). Si MySQL rechaza la contraseña de administrador, verificar las credenciales; no se intenta restablecerlas. Si falla una creación SQL a mitad de camino, se muestran los nombres y se conservan los objetos creados para revisión; no se borran automáticamente.

El usuario creado por el asistente tiene privilegios limitados a su base de aplicación. Para ejecutar la suite Django con una base de pruebas separada, un administrador deberá conceder adicionalmente los permisos del esquema de pruebas correspondiente, como en la instalación manual. No se necesita para ejecutar la aplicación.

### Instalación manual (alternativa)

Clonar el repositorio y abrir PowerShell en la carpeta que contiene `manage.py`.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-docente.txt
Copy-Item .env.example .env
```

Crear una base vacía y una cuenta local en MySQL. Ejecutar lo siguiente con una cuenta administrativa; si ya existen la base o el usuario, revisar la configuración antes de continuar.

```sql
CREATE DATABASE bikestore_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'bikestore_user'@'127.0.0.1' IDENTIFIED BY 'TU_CONTRASENA';
GRANT ALL PRIVILEGES ON bikestore_db.* TO 'bikestore_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON test_bikestore_db.* TO 'bikestore_user'@'127.0.0.1';
SELECT VERSION();
```

Editar el archivo local `.env`: asignar una clave Django aleatoria, las credenciales SQL, el host 127.0.0.1 y el puerto de MySQL (3306 o el configurado). Mantener `DJANGO_DEBUG=1` únicamente para la demostración local. Generar la clave con:

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Aplicar migraciones, crear una cuenta y ejecutar:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check --database default
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Abrir http://127.0.0.1:8000/ e iniciar sesión. No volver a crear el usuario si ya existe. Los datos de ejemplo son opcionales: `.\.venv\Scripts\python.exe manage.py shell -c "exec(open('cargar_demo.py', encoding='utf-8').read())"`.

## API REST

| Método | Ruta | Éxito |
|---|---|---|
| POST | /api/login/ | 200 |
| GET | /api/bicicletas/ | 200 |
| GET | /api/bicicletas/{id}/ | 200 |
| POST | /api/bicicletas/ | 201 |
| PUT | /api/bicicletas/{id}/ | 200 |
| DELETE | /api/bicicletas/{id}/ | 204 |
| POST | /api/logout/ | 204 |

Enviar usuario y contraseña en JSON al login. Usar el token recibido en la cabecera `Authorization: Token CLAVE`. Sin token válido: 401; datos inválidos: 400; recurso inexistente: 404. La colección de Postman está en `postman/`. Configurar sus variables locales sin publicar credenciales.

## Arquitectura

| Archivo | Responsabilidad |
|---|---|
| bicicletas/models.py | Modelos y restricciones |
| bicicletas/forms.py | Validación web |
| bicicletas/views.py | CRUD de inventario |
| bicicletas/auth_views.py | Autenticación y sesiones |
| bicicletas/decorators.py | Protección de vistas web |
| bicicletas/api.py | Endpoints REST |
| bicicletas/serializers.py | Validación y representación JSON |
| config/settings.py | Configuración del proyecto |

Las sesiones web duran siete días y se almacenan en `django_session`, con un registro administrativo asociado al usuario. DRF utiliza un token opaco por cuenta, no JWT. El cierre de sesión web invalida el token de la cuenta; revocar otra sesión web solo invalida esa sesión concreta.

## Pruebas

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test --verbosity 2
```

La versión funcional V7 fue validada sobre MySQL 8.4.13 y MariaDB 10.11.19: 46 pruebas Django, 12 aserciones de Postman y 18 pruebas de navegador aprobadas en cada motor. Consultar [auditoría](docs/AUDITORIA_EVA04.md), [control de evaluación](docs/CONTROL_EVA04.md) y [créditos de recursos](docs/CREDITOS_FOTOGRAFIA.md).

No incluir `.env`, contraseñas ni tokens en Git. El servidor de desarrollo es exclusivamente para uso local.

**Estudiante:** Iván Morales.
