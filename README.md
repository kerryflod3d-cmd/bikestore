# BikeStore

Sistema web de gestión de inventario de bicicletas para la evaluación EVA04 de Programación Backend (INACAP).

## Funcionalidades

- Inventario con registro, búsqueda, filtros, edición y eliminación de bicicletas.
- Inicio y cierre de sesión; sesiones persistentes y revocables.
- API REST protegida mediante TokenAuthentication de Django REST Framework.
- Validaciones en formularios, serializadores y base de datos MySQL.

## Requisitos

- Windows x64, Git y Python 3.14.4.
- MySQL Community Server 8.4.13 instalado e iniciado (paquete Windows 8.4.13.1); runtime Microsoft Visual C++ x64.
- Django 5.2.20 y Django REST Framework 3.16.1, instalados desde `requirements-docente.txt`.
- Postman es opcional para demostrar la API REST.

## Instalación desde cero en Windows

Usar **Símbolo del sistema (CMD)**. El proyecto no requiere instaladores propios ni cambios en la política de ejecución de PowerShell.

### 1. Clonar e instalar dependencias

```cmd
git clone https://github.com/kerryflod3d-cmd/bikestore.git
cd bikestore
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements-docente.txt
python -m pip check
```

`pip check` debe indicar `No broken requirements found.`

### 2. Crear la base de datos en MySQL

Si MySQL ya está instalado e iniciado, no es necesario reinstalarlo. Utilizar el puerto asignado al servidor MySQL: normalmente 3306; en el equipo de validación se utilizó 3307 porque XAMPP ocupaba 3306.

Abrir el cliente MySQL con la cuenta administrativa. Ejemplo para la instalación oficial y puerto 3306 (ajustar ruta o puerto si corresponde):

```cmd
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -h 127.0.0.1 -P 3306 -u root -p
```

Introducir la contraseña de MySQL al solicitarla. En el indicador `mysql>`, ejecutar:

```sql
CREATE DATABASE bikestore_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'bikestore_user'@'127.0.0.1' IDENTIFIED BY 'TU_CONTRASENA';
GRANT ALL PRIVILEGES ON `bikestore\_db`.* TO 'bikestore_user'@'127.0.0.1';
GRANT ALL PRIVILEGES ON `test\_bikestore\_db`.* TO 'bikestore_user'@'127.0.0.1';
SELECT VERSION(), @@port;
exit;
```

Sustituir `TU_CONTRASENA` por una contraseña local propia. Los guiones bajos se escapan en las concesiones para limitar los permisos a los nombres exactos de los esquemas. El segundo permiso permite a Django crear y eliminar su base de pruebas temporal. Si la base o la cuenta ya existen, revisar sus credenciales y permisos; no eliminar datos existentes ni recrear cuentas innecesariamente.

### 3. Configurar la conexión

Desde la carpeta que contiene `manage.py`, crear `.env` solo si todavía no existe y generar una clave aleatoria:

```cmd
copy .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
notepad "%CD%\.env"
```

Reemplazar los valores de la plantilla por los datos reales de la instalación:

```dotenv
DJANGO_SECRET_KEY=CLAVE_ALEATORIA_GENERADA
DB_NAME=bikestore_db
DB_USER=bikestore_user
DB_PASSWORD="TU_CONTRASENA"
DB_HOST=127.0.0.1
DB_PORT=3306
DJANGO_DEBUG=1
```

Usar la clave generada y la misma contraseña definida en SQL. Si MySQL escucha en 3307, cambiar `DB_PORT` a 3307. Guardar con Ctrl+S y cerrar el editor. Comprobar el archivo real sin mostrar contraseñas:

```cmd
findstr /B "DB_NAME= DB_USER= DB_HOST= DB_PORT=" .env
```

El nombre, el usuario, el host y el puerto deben coincidir con la conexión MySQL anterior.

### 4. Migrar y ejecutar

```cmd
python manage.py migrate
python manage.py check --database default
python manage.py createsuperuser
```

Completar el usuario, correo opcional y contraseña cuando Django los solicite. Si la cuenta ya existe, no recrearla. A continuación:

```cmd
python manage.py runserver 127.0.0.1:8000
```

Abrir http://127.0.0.1:8000/ e iniciar sesión con la cuenta creada. Mantener CMD abierto mientras se usa el sitio. Para detener el servidor, presionar Ctrl+C.

El inventario vacío es normal en una instalación nueva. Los datos de ejemplo son opcionales: `python manage.py shell -c "exec(open('cargar_demo.py', encoding='utf-8').read())"`.

### 5. Comprobar la persistencia

Registrar una bicicleta desde la interfaz. En otro CMD, conectar al mismo motor, puerto y base con la cuenta de aplicación:

```cmd
"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -h 127.0.0.1 -P 3306 -u bikestore_user -p bikestore_db
```

```sql
SELECT VERSION(), @@port, DATABASE();
SELECT * FROM bicicletas_bicicleta;
```

Confirmar que la fila corresponde al registro web. Repetir la consulta después de editarlo y eliminarlo desde la interfaz. Utilizar una bicicleta de demostración y no mostrar credenciales ni tokens.

## Errores frecuentes de instalación

| Mensaje o síntoma | Comprobación |
|---|---|
| PowerShell bloquea `Activate.ps1` | Abrir CMD y ejecutar `.venv\Scripts\activate.bat`; no cambiar las políticas del equipo. |
| MySQL 1045: Access denied | Revisar el usuario y puerto indicados en el error y en `.env`, la contraseña local y los permisos. No reinstalar MySQL por un error de credenciales. |
| Los cambios de `.env` no se reflejan | Confirmar que se editó el archivo exacto, no `.env.example` ni `.env.txt`; guardar y repetir `findstr`. Si el archivo es correcto, comprobar si hay variables DB_* definidas en el entorno de CMD que tienen prioridad. |
| No se puede conectar al servidor MySQL | Comprobar que el servicio oficial está iniciado y que el puerto es el del MySQL correcto (especialmente si coexiste XAMPP). |
| Puerto web 8000 ocupado | Ejecutar `python manage.py runserver 127.0.0.1:8001` y usar esa URL también en Postman. |
| No se puede crear la base de pruebas | Verificar el permiso sobre `test_bikestore_db`; no ejecutar la suite sobre una base de producción. |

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

Enviar usuario y contraseña en JSON al login. Usar el token recibido en la cabecera `Authorization: Token CLAVE`. Sin token válido: 401; datos inválidos: 400; recurso inexistente: 404. Importar `postman/BikeStore_EVA04.postman_collection.json` en Postman. Configurar `base_url` con la URL del servidor y `username` y `password` con una cuenta local de prueba. Dejar `token` y `bicicleta_id` vacíos; se completan durante la ejecución. Con Django iniciado, ejecutar las 11 solicitudes en orden. No publicar ni sincronizar credenciales o tokens reales. Si el alta falla, detener la colección antes de operar con un ID previo.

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

Con el entorno virtual activo y MySQL conectado:

```cmd
python manage.py check --database default
python manage.py makemigrations --check --dry-run
python manage.py test
```

Resultado de la instalación convencional desde GitHub del 16 de diciembre de 2026 sobre MySQL 8.4.13:

| Verificación | Resultado |
|---|---|
| Instalación de dependencias / pip check | Sin incidencias |
| Migraciones sobre una base vacía | 25 aplicadas |
| Suite Django | 53/53 aprobadas (80,596 s) |
| Auditoría funcional web, API y MySQL | 27/27 registros aprobados |
| Colección Postman ejecutada con Newman | 11 solicitudes; 12/12 aserciones aprobadas |
| Conservación de datos | Inventario previo intacto; sin registros temporales residuales |

Las aserciones Postman forman parte de la auditoría funcional; los recuentos no son pruebas independientes acumulables. Estos resultados corresponden al equipo local validado y no sustituyen la demostración en otro computador. Consultar [auditoría](docs/AUDITORIA_EVA04.md), [control de evaluación](docs/CONTROL_EVA04.md) y [créditos de recursos](docs/CREDITOS_FOTOGRAFIA.md).

No incluir `.env`, contraseñas ni tokens en Git. El servidor de desarrollo es exclusivamente para uso local.

**Estudiante:** Iván Morales.
