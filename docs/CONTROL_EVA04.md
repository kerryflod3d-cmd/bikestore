# BikeStore — Control de entrega EVA04

## Alcance y evidencia

| Criterio | Puntos | Evidencia requerida para cierre |
|---|---:|---|
| Inicio y cierre de sesión | 4 | Probar credenciales erróneas/correctas, cerrar sesión y abrir ruta protegida. |
| TokenAuthentication | 8 | Obtener token por login API, enviar Authorization: Token, probar ausencia, invalidez y logout. |
| Sesiones persistentes | 6 | Cerrar navegador y abrir; revocar segunda sesión desde otra ventana/perfil; comprobar tabla. |
| Wrapper | 4 | Mostrar código con functools.wraps y redirección al login sin sesión. |
| Validaciones | 4 | Precios y stock fuera de rango, duplicados, campos obligatorios; 400 en API sin persistencia. |
| Modelos y MySQL | 3 | Mostrar migraciones, SELECT VERSION(), tablas y persistencia. Confirmar motor real: MariaDB no es idéntico a MySQL; la pauta pide MySQL. |
| API REST | 9 | Demostrar GET lista/detalle, POST 201, PUT 200, DELETE 204, 404 y errores; Postman es opcional. |
| Diseño | 4 | Navegar las pantallas con recursos locales y verificar móvil. |
| Git | 3 | Ramas por responsabilidad, commits publicados y merge; trabajo individual sujeto a confirmación del docente. |
| Comprensión y defensa individual | 45 | Explicar implementación y responder dos preguntas del docente. |

No equivale a nota obtenida. La instalación convencional del 16 de diciembre de 2026 sobre MySQL Community Server 8.4.13 aplicó 25 migraciones desde una base vacía y aprobó las 53 pruebas Django. La auditoría posterior registró 27/27 entradas OK, incluidas 12/12 aserciones Postman, y comprobó el CRUD y las sesiones reales en MySQL sin alterar el inventario previo. Las evaluaciones de V7 (46 pruebas Django, 12 aserciones Postman y 18 pruebas Chromium) son antecedentes de la versión anterior. La defensa individual, la aceptación de esa modalidad y la ejecución en el computador de evaluación siguen pendientes. Véase [registro de auditoría](AUDITORIA_EVA04.md).

## Historial de previsualización V6 (anterior a la auditoría real V7)

- Seis imágenes WebP locales generadas con IA, una por categoría. No certifican modelos reales.
- Se agregaron ocho pruebas de regresión: mutaciones API sin token, PATCH no permitido, PUT incompleto, cache del token, secretos ausentes en HTML, CSRF de revocación, escape HTML y catálogo vacío.
- No se pudo instalar Django/DRF en este entorno. No se ejecutaron las pruebas de backend de V6 aquí. Las 38 aprobadas corresponden a V1 en el equipo del estudiante.
- 21 comprobaciones visuales en Chromium (7 pantallas × 320/390/1440 px) sin desbordamiento horizontal ni errores JS; se probó el selector catálogo/tabla, carga de las seis imágenes, vista previa, contraseña y tabla sin JS. Se usaron plantillas adaptadas a datos simulados con CSS y recursos incrustados; únicamente el cargador de imágenes del fixture fue adaptado a data URI debido a restricciones de navegación. No equivale a una ejecución real del servidor Django.
- Sintaxis JS comprobada con node --check; Python compilado sin errores de sintaxis. Las pruebas nuevas deben ejecutarse en Windows.

## Secuencia de demostración

1. `python manage.py check --database default` y `python manage.py makemigrations --check --dry-run`.
2. `python manage.py test` (esperado: 53 pruebas aprobadas).
3. Abrir el sitio; demostrar login, CRUD de un registro temporal y persistencia. Cerrar/abrir navegador y revocar otro acceso. Capturar evidencia sin credenciales ni tokens.
4. Demostrar la API REST; si se dispone de Postman, ejecutar la colección en orden. Usar un registro de prueba y mostrarlo en la base de datos antes de eliminarlo.
5. Mostrar `SELECT VERSION(), @@port, DATABASE();` y las tablas `auth_user`, `authtoken_token`, `django_session`, `bicicletas_bicicleta`, `bicicletas_sesionusuario`, sin mostrar valores sensibles. Para la demostración utilizar MySQL Community Server 8.4.13, motor validado y exigido por la pauta.
6. Presentar ramas remotas y commits reales. Verificar que `.env` y `.venv` están ignorados. No inventar contribuciones.

## Defensa rápida

- Sesión web: cookie HttpOnly contiene identificador; datos persistidos en django_session y registro de administración en SesionUsuario. Duración fija de siete días.
- Token DRF: credencial opaca por cuenta enviada en Authorization. No es JWT; no tiene vencimiento automático. El logout API elimina el token; el logout web también invalida el token de la cuenta.
- Wrapper: usa functools.wraps, verifica usuario, clave, expiración y revocación; si falla redirige al login. Revocar otra sesión no elimina el token compartido.
- CSRF: los formularios POST del navegador lo usan; GET no elimina datos.
- ORM/migraciones: modelos definen esquema y restricciones, migraciones aplican cambios, serializadores y formularios validan antes de persistir.
- Códigos HTTP: 200 lectura/actualización/login, 201 creación, 204 eliminación/logout API, 400 validación o login API inválido, 401 token ausente o inválido, 404 recurso inexistente.
