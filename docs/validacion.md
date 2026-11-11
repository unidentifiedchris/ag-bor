# Validación de la primera entrega

Se ejecutaron 18 pruebas locales satisfactorias: disponibilidad, acceso sin credenciales y con clave incorrecta, cuatro errores del sobre, hecho inexistente, hecho vencido, identificadores repetidos, inyección de CSS, escape de HTML, título excesivo, cuatro renders reales con reutilización del resultado y fallo visible del renderizador.

Se comprobaron dimensiones y formato JPEG en las cuatro combinaciones de plantilla y proporción. Se inspeccionaron visualmente ambas muestras verticales. Las pruebas detectaron inicialmente falta de espacio vertical para los títulos; se ajustó el interlineado y se volvieron a ejecutar satisfactoriamente.

Entorno comprobado: Python 3.14 en macOS, Chromium de Playwright. La biblioteca de pruebas emitió un aviso de futura migración de su cliente HTTP; no hubo pruebas fallidas. La instalación Docker con Python 3.12 aún no ha sido comprobada.

No se validaron todavía: alojamiento público, descarga desde el publicador, integración con los otros agentes, A2A, selección mediante IA, retención de archivos, múltiples procesos ni una publicación real en Instagram.

## Ampliación con fotos

La batería se amplió con renderizados fotográficos reales y pruebas simuladas del proveedor. Las muestras RetailVenture se inspeccionaron visualmente. El selector en vivo y la elección del modelo siguen pendientes de credenciales; las imágenes sintéticas del banco se generaron una sola vez mediante la herramienta de imágenes.

Resultado final de esta ampliación: 34 pruebas satisfactorias. Incluye un recorrido del endpoint automático con un doble de prueba identificado explícitamente; no se confunde con una llamada real al proveedor.

## Fotografía y dirección de arte

Resultado: 62 pruebas satisfactorias. Se verificaron las tres composiciones fotográficas en dos formatos y tres paletas con renderizado real; contraste y rechazo de estilos inválidos; generación y edición con respuestas simuladas; referencia obligatoria para productos reales; autenticación; reutilización de solicitudes; bloqueo de reintentos inciertos; aprobación e incorporación al banco correcto.

Se inspeccionaron visualmente las tres muestras actualizadas y la lámina comparativa. No se han validado llamadas reales a los modelos, Docker, publicación en Instagram ni alojamiento externo. Persiste un aviso de deprecación del cliente HTTP utilizado por la biblioteca de pruebas, sin pruebas fallidas.
