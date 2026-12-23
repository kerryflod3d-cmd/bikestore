# Guion de defensa · EVA02

## Demostración de 6–8 minutos
1. Terminal: `manage.py diagnostico` (versión, puerto, base, modo SQL, migraciones).
2. Mostrar el panel, explicar indicadores reales y filtros.
3. Abrir phpMyAdmin conectado al mismo puerto y base. Ejecutar SELECT.
4. Crear un registro temporal. Verificar ID y campos en SQL.
5. Editar mediante PUT. Verificar que se conserva la clave primaria.
6. En la ficha, ajustar unidades mediante PATCH. Verificar que solo cambia stock.
7. Intentar precio 0 y stock -1. Mostrar pruebas de servidor ante manipulación del cliente.
8. Cancelar eliminación. Confirmar que persiste. Luego DELETE y verificar que ya no existe.
9. Mostrar historial y verificar antes/después de cada operación. Abrir dos pestañas y provocar un conflicto de edición; explicar por qué evita pérdida de datos.
10. Mostrar Network de DevTools y la API; POST 201, PUT/PATCH 200, DELETE 204, GET 404 posterior.
11. Mostrar modelos, migraciones, formularios y rama/commits reales.

## Matriz de pauta
| Criterio | Puntos | Evidencia / acción |
|---|---:|---|
| Configuración Django | 7 | check y migraciones limpias |
| Conexión SQL | 10 | diagnostico y consulta SQL |
| Modelo y estructura | 8 | modelo, 0001 a 0004, restricciones y tabla |
| Temática | 8 | inventario, categorías y referencias |
| CRUD web/BD | 12 | crear, consultar, editar, eliminar y verificar SQL |
| Formularios/validaciones | 5 | formularios separados, casos límite, pruebas |
| Interfaz | 5 | panel y navegación, estados, responsive, captura real |
| Git | 5 | rama e historial individual reales; pendientes de publicar |
| Defensa | 40 | dos preguntas (15+15) y demostración (10) |

## Preguntas de entrenamiento
- ¿Qué hace MVT? Modelo: datos; vista: procesamiento y respuesta; template: presentación.
- ¿Cómo viaja un GET? URLs → vista → ORM → SQL → render / JSON.
- ¿Por qué usar DecimalField en CLP? Precisión decimal y reglas de rango; evita errores de float.
- ¿Cómo se evita duplicar un registro al editar? instance y clave primaria, UPDATE sobre la misma fila.
- ¿Qué diferencia hay entre PUT y PATCH? Reemplazo completo frente a actualización de campos presentes.
- ¿Por qué GET no elimina? Es un método seguro; mostrar confirmación no modifica datos.
- ¿Cómo se valida una solicitud? ModelForm, is_valid, validadores y restricciones SQL; HTML no basta.
- ¿Qué es CSRF? Validación de origen/token para impedir escrituras involuntarias desde otros sitios; aquí no sustituye autenticación.
- ¿Por qué el ORM ayuda contra SQL injection? Valores parametrizados; no SQL concatenado ni orden arbitrario.
- ¿Qué son makemigrations y migrate? Generar instrucciones versionadas y ejecutarlas sobre el esquema.
- ¿Por qué no hay login? La pauta EVA02 lo excluye expresamente; aplicación local de demostración.
- ¿Cuál es el motor real? Demostrar VERSION(), @@port y DATABASE(), no asumirlo por XAMPP.
- ¿Cómo se conserva el stock en PATCH? Se parte de los campos existentes; el formulario valida el objeto completo y se modifica el registro bajo transacción.
- ¿Qué pasa si la BD no responde? El middleware devuelve 503 sin conmutar a una base ficticia.
- ¿Qué pruebas ejecutaste tú? Explicar la evidencia real, distinguiendo pruebas SQLite y comprobación posterior MySQL.
- ¿Qué son una rama y un commit? Explicar los cambios propios y el historial auténtico, no solo los comandos.

- ¿Qué es una transacción atómica? Cambios de inventario e historial se confirman juntos o se revierten juntos.
- ¿Por qué ETag e If-Match? Identifican la versión leída y permiten rechazar una escritura desactualizada con 412; evita sobrescribir cambios ajenos.
- ¿Por qué no un UNIQUE para posibles duplicados? La coincidencia por marca/modelo/tipo/aro/color puede ser válida; se avisa al crear y se exige confirmación.
- ¿Es el historial una auditoría de seguridad? No: refleja las operaciones de la aplicación local, no las sentencias SQL externas ni la identidad de un usuario.

## Estado de aceptación
Recuperar la pauta original en Library. No dar por aprobada una prueba SQL ni Windows hasta ejecutarla. No se garantiza una calificación: el profesor también evalúa dominio individual. Explica cualquier asistencia recibida conforme a las normas del ramo.

### R3: preguntas adicionales
- ¿Qué hace Idempotency-Key? Una intención POST obtiene UUID; su huella y respuesta quedan registradas en la misma transacción. Reintentos con mismo cuerpo devuelven la respuesta original y no crean otra fila; distinto cuerpo produce 409.
- ¿Qué ocurre con PUT sin cambios? Mantiene la versión, no genera un evento ficticio.
- ¿Cómo se evita un redireccionamiento externo? Solo se acepta la ruta local exacta del inventario, con sus parámetros.
- ¿Qué diferencia existe entre diagnóstico y prueba SQL? El diagnóstico comprueba conexión y lectura; las pruebas verifican escrituras y restricciones sobre datos desechables.
