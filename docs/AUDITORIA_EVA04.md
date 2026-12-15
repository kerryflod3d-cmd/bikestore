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

## Pendientes de cierre
- Código V7 y recursos locales incorporados por etapas; verificar el historial y repetir las pruebas en la instalación de entrega.
- Comprobar MySQL nativo, exigido en la pauta; MariaDB no es el mismo motor.
- Configurar usuario SQL limitado y secretos locales; no publicar .env, tokens ni evidencias privadas.
- Verificar el repositorio final y preparar la defensa individual.
- Confirmar con el docente la modalidad individual solicitada por el estudiante.

Las evidencias completas se conservan localmente. Este registro no garantiza una calificación oficial ni certifica seguridad de producción.
