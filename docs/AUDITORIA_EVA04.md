# BikeStore V7 — Registro de auditoría EVA04

Fecha: 15 de diciembre de 2026.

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

## Pendientes de cierre
- Demostración con una cuenta y datos ficticios locales; mantener secretos fuera de GitHub.
- Defensa individual y confirmación de esa modalidad por el docente.

Las evidencias completas se conservan localmente. Este registro no garantiza una calificación oficial ni certifica seguridad de producción.
