# BikeStore — Registro de auditoría EVA04

Historial de validaciones: 15 y 16 de diciembre de 2026.

## Alcance
La V7 (Carbon / Race) es la versión visual aprobada por Iván Morales. La evaluación se realiza individualmente; las ramas organizan cambios reales por responsabilidad técnica, no representan integrantes ficticios.

## Evidencia de validación de la instalación local V7
| Verificación | Resultado |
|---|---|
| Django 5.2.20: check --database default | Sin errores |
| makemigrations --check --dry-run | Sin cambios |
| showmigrations | Todas aplicadas |
| Suite Django | 46/46, 69,560 s |
| Postman: 11 solicitudes | 12/12 verificaciones |
| Chromium: auditoría QA de Codex | 18/18 pruebas |
| Responsive QA | 40 combinaciones |
| Respuestas HTTP inspeccionadas | 622 |
| Capturas QA | 60 |
| Motor comprobado | MariaDB 10.11.19 |

Los resultados provienen de la ejecución local del estudiante y del informe QA suministrado por Codex; no constituyen una ejecución de CI de este repositorio. Las pruebas se solapan parcialmente. El informe QA señala un hallazgo bajo: el formulario de login fallido conserva el nombre de usuario introducido, sin detectar contraseñas ni tokens en las superficies examinadas. Se mantiene este comportamiento. La auditoría informó limpieza de datos temporales y conservación de las huellas del código.

## Reproducción
En la versión EVA04 integrada, ejecutar:
```powershell
python manage.py check --database default
python manage.py makemigrations --check --dry-run
python manage.py showmigrations
python manage.py test --verbosity 2
```
Importar la colección Postman incluida en EVA04, configurar sus variables locales y ejecutar sus 11 solicitudes. Demostrar login, CRUD, persistencia de sesión, revocación de otro navegador y logout.

## Validación adicional sobre MySQL nativo

15 de diciembre de 2026, 18:42:04–18:43:40 (Santiago). Commit auditado: [4bda6ab](https://github.com/kerryflod3d-cmd/bikestore/commit/4bda6abe717f1b468493045417fe300a13f8f8ac).

| Verificación | Resultado |
|---|---|
| MySQL Community Server — GPL | Motor 8.4.13; ZIP 8.4.13.1 LTS Windows x64 |
| Migraciones desde esquema vacío | 24 aplicadas; 13 tablas; 0 pendientes |
| Django | 46/46; 82,646 s |
| Newman 6.2.3 / colección Postman | 12/12 aserciones, 11 solicitudes; 2,226 s |
| Chromium | 18/18; 71,891 s |
| Responsive | 40 combinaciones |
| HTTP | 572 respuestas, 10 errores esperados, 0 inesperados |
| JavaScript y transporte | 0 errores inesperados |
| Limpieza | 0 usuarios, tokens, sesiones, bicicletas y registros de sesión residuales |
| Integridad de evidencias | 90/90 archivos del manifiesto SHA-256, 60/60 capturas del manifiesto Chromium |
| Ejecución completa | Código 0; 96,291 s (suites parcialmente paralelas) |

MySQL se ejecutó en 127.0.0.1:3307 con un usuario limitado a los esquemas de validación y pruebas. MariaDB en 3306 conservó su PID. Python 3.14.4 x64, pip 26.3.1; las dependencias exactas de Django se incluyen en requirements-docente.txt. pip check sin incidencias. Se reprodujo el hallazgo bajo del identificador conservado tras un login fallido; no se detectaron secretos en las superficies examinadas. npm notificó dependencias transitivas obsoletas de Newman, herramienta de auditoría externa al runtime de Django.

Resultados documentados por Codex en la instalación local; las huellas del código coincidieron antes y después y el árbol estaba limpio. La revisión posterior comprobó la integridad del ZIP suministrado, no ejecutó nuevamente el servidor. La documentación posterior no modifica el código auditado.

## Instalación convencional y auditoría funcional de las reglas de negocio — 16 de diciembre de 2026

Se clonó la versión integrada desde GitHub en una carpeta nueva de Windows, se creó un entorno virtual y se instaló `requirements-docente.txt`. Se creó un esquema MySQL independiente, sin tablas previas, y una cuenta limitada a ese esquema y al esquema de pruebas temporal. El código incluye la migración `0003_reglas_negocio.py`.

| Verificación | Resultado |
|---|---|
| Python y dependencias | Python 3.14; Django 5.2.20, DRF 3.16.1; `pip check` sin incidencias |
| Motor y destino | MySQL Community Server 8.4.13, puerto 3307, esquema de evaluación independiente |
| Migraciones desde esquema vacío | 25 aplicadas correctamente |
| `python manage.py check --database default` | Sin incidencias |
| `python manage.py test` | 53/53 pruebas aprobadas; 80,596 s; base temporal eliminada |
| Interfaz y SQL directo | Inicio de sesión, alta de una bicicleta y consulta de la fila en MySQL |
| Auditoría funcional posterior | 27/27 registros con estado OK |
| Postman / Newman 6.2.1 | 11 solicitudes, 12/12 aserciones; 0 fallos y 0 errores SQL |
| Limpieza de auditoría | Inventario anterior intacto; 0 bicicletas, cuentas, sesiones y tokens de prueba restantes |

### Casos funcionales comprobados

- Login válido/inválido, cierre de sesión, redirección de vistas protegidas, persistencia al reabrir Chrome y revocación de una sesión desde otra.
- CRUD web y REST contrastado con filas reales de MySQL, incluidas modificaciones sobre el mismo identificador y eliminación efectiva.
- Precio mínimo/máximo, rechazo de precio y stock fuera de rango o fraccionarios, rechazo de referencias duplicadas con espacios adicionales; los intentos inválidos no alteraron las filas.
- Token DRF emitido y almacenado, rechazo de solicitudes sin token o con token inválido, invalidación tras logout.
- Colección original Postman: respuestas HTTP esperadas, comprobación de stock actualizado y persistencia SQL; la colección forma parte del registro de auditoría funcional.

### Incidencia de instalación y resolución

La primera migración devolvió MySQL 1045 porque el archivo local `.env` conservaba el usuario y el puerto de la plantilla a pesar de la edición. Se verificó el archivo guardado y se reescribieron los valores de conexión y una clave Django aleatoria. Las 25 migraciones y las 53 pruebas pasaron después de esa configuración; no se modificó el código ni se reinstaló MySQL. El README incorpora el procedimiento preventivo.

Durante la auditoría funcional, el verificador externo notificó inicialmente una comparación incorrecta de lista y tupla en la limpieza. Se corrigió ese verificador temporal y se repitió la auditoría completa. No fue un defecto de BikeStore. El registro final contiene 27 entradas `OK` y la huella SHA-256 del inventario antes y después coincide. El informe de ejecución indica que no se modificó el código ni Git durante el ensayo.

Los resultados de la suite Django proceden de la consola del estudiante. Los resultados de la auditoría posterior proceden de `evidence-Audit-6e725ad52fb1.json`, conservado localmente y revisado sin volver a ejecutar dicha auditoría. La colección Postman es parte de esas 27 entradas; no sumar los recuentos como pruebas independientes. La validación se realizó en un equipo local, no en el PC de evaluación ni en un Windows limpio sin los programas requeridos.

## Pendientes de cierre
- Demostración con una cuenta y datos ficticios locales; mantener secretos fuera de GitHub.
- Defensa individual y confirmación de esa modalidad por el docente.

Las evidencias completas se conservan localmente. Este registro no garantiza una calificación oficial ni certifica seguridad de producción.
