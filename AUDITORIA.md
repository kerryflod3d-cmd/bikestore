# Auditoría R3 · alcance y resultados

Entorno de evidencia: Linux, Django 5.2.19, navegador Chromium, perfil explícito SQLite de pruebas. Se reconstruyeron bases desechables para las auditorías. No se usó ningún inventario real.

| Evidencia | Resultado |
|---|---|
| Django | 91/91, 70 de regresión de R2 y 21 añadidas |
| API REST vía Newman | 19/19 aserciones en 11 solicitudes |
| Navegador | 25/25 casos (13 de regresión y 12 de R3) |
| Pantallas | 30/30 respuestas 200 y sin desbordamiento horizontal global; 1440, 768 y 390 px |
| Detalle visual | comparación de historial desplegada en tres anchos, separación geométrica de selección móvil |
| Carga | 10.000 registros y exportación de 5.000 filtrados |
| Recuperación | 4/4: migración, corte antes del commit, persistencia y restauración lógica |
| Migraciones | sin cambios pendientes de generar |

## Archivos de evidencia
En Git, evidence contiene los resultados de Django y Newman y JSON de interacción y visualización. SHA256SUMS.txt permite comprobar los archivos versionados. El ZIP original preserva todas las capturas y su manifiesto completo. Los datos y operaciones representados son ficticios de auditoría.

## Límites y decisiones
- No se ejecutaron MySQL/MariaDB reales ni Windows en este entorno. CODEX_VALIDACION.md documenta las pruebas necesarias. Las restricciones SQL y la concurrencia multiconexión real deben certificarse allí; las verificaciones aquí no equivalen a esa certificación.
- La interfaz de entrega no permite login porque la pauta lo excluye. No se debe exponer a Internet. Historial de aplicación, no auditoría de sentencias SQL externas.
- No se añadió un ERP: stock se ajusta mediante PATCH/edición y queda registrado con su valor anterior y posterior, sin módulo de ventas ni multibodega. Respaldo/restauración lógica documentados para uso manual y base nueva.
- Idempotencia para POST con clave UUID; otros métodos usan control de versión. Advertencia de duplicados comerciales es deliberadamente no única, no bloquea creaciones concurrentes con claves diferentes.
- Borradores en sessionStorage de la pestaña; no son copias en base de datos ni recuperación después de cerrar el navegador. Sin JavaScript, el CRUD tradicional sigue funcionando, sin algunas mejoras visuales/filtros instantáneos.
- Pruebas de teclado y controles accesibles, no una certificación WCAG integral; un motor de navegador.
- Durante la auditoría original no se modificaron R1/R2 ni repositorios remotos; la integración posterior se registra con commits reales en EVA02 R3.
