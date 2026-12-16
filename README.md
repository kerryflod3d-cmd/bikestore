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

## Reglas de negocio

- Precio: $10.000 a $20.000.000 CLP enteros. Stock: 0 a 500 por referencia.
- Marca y color: mínimo 2 caracteres; modelo: mínimo 1. Se normalizan espacios y se exige al menos un carácter alfanumérico. Descripción: hasta 1.000 caracteres.
- Una referencia se identifica por marca, modelo, tipo, aro y color. La base de datos impide duplicados de esa combinación según su intercalación.
- El inventario muestra precios con puntos y advierte cuando quedan entre 1 y 5 unidades.
- Antes de actualizar una instalación existente, corregir registros incompatibles y resolver duplicados. La migración 0003 comprueba los datos antes de cambiar el esquema y no corrige ni elimina registros automáticamente. Detener Django y otras escrituras durante la migración.

## Pruebas

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test --verbosity 2
```

La versión funcional V7 anterior a las nuevas reglas de negocio fue validada sobre MySQL 8.4.13 y MariaDB 10.11.19: 46 pruebas Django, 12 aserciones de Postman y 18 pruebas de navegador aprobadas en cada motor. Consultar [auditoría](docs/AUDITORIA_EVA04.md), [control de evaluación](docs/CONTROL_EVA04.md) y [créditos de recursos](docs/CREDITOS_FOTOGRAFIA.md).

No incluir `.env`, contraseñas ni tokens en Git. El servidor de desarrollo es exclusivamente para uso local.

**Estudiante:** Iván Morales.
