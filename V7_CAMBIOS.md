# BikeStore V7 — Carbon / Race

Reimplementación de las plantillas y estilos a partir del segundo boceto oscuro del usuario. Se reemplazó la navegación horizontal por una barra lateral, la identidad por un monograma deportivo y el acceso por una composición fotográfica de pantalla completa. El dashboard usa las tres métricas reales existentes. No se agregan métricas inventadas, rutas nuevas ni controles sin función. El catálogo conserva las fotos referenciales de V6; no son una reproducción exacta de la iluminación de estudio oscura del boceto. La confirmación de eliminación es una página real con aspecto de modal, no un modal JavaScript.

## Instalación en una copia V6
Desde la carpeta que contiene `manage.py`, con el servidor detenido, extraer el parche encima del proyecto y ejecutar `python manage.py check --database default`, `python manage.py test --verbosity 2`, `python manage.py runserver 8001`. No requiere nuevas migraciones ni dependencias. Mantener `.env` y la base de datos existentes. Para una copia independiente del código, extraer el ZIP completo, entrar en su subcarpeta `bikestore-eva04`, crear y activar un entorno virtual, instalar `requirements.txt` y copiar el `.env` local de la instalación anterior.

## Verificación
- Comparación binaria de los archivos Python contra V6: sin cambios.
- 7 pantallas × 3 anchuras (320, 390, 1440 px), Chromium con plantillas adaptadas y datos ficticios: sin desbordamientos de página ni errores JavaScript observados.
- Pruebas de selector de vista, contraseña visible/oculta y vista previa de formulario en previsualización.
- La tabla funciona sin JavaScript.
- No se ejecutó Django ni MySQL en este entorno; repetir las 46 pruebas y la demostración real.
- Pendientes: aprobación visual del usuario, Postman, Git colaborativo, defensa, verificación de motor SQL según pauta y revisión de credenciales de desarrollo.

## Cierre de validación local

El usuario aprobó el diseño V7. El 15 de diciembre de 2026 se aprobaron 46 pruebas Django, 12 verificaciones Postman y 18 pruebas E2E sobre MariaDB 10.11.19. MySQL nativo y defensa siguen pendientes. Los pendientes de previsualización arriba son históricos. Véase docs/AUDITORIA_EVA04.md.
