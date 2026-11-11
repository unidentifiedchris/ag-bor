# Comunicación con el orquestador

## Propuesta para acordar con la sección

Usar HTTPS y JSON: el orquestador llama a cada especialista. Cada equipo publica su propia dirección y el orquestador conserva un registro con identificador, versión, dirección, tiempo de espera y referencia a la credencial. No se necesita que AG-BOR llame de vuelta al orquestador en esta primera versión.

- `GET /health`: comprueba disponibilidad básica del servicio, no confirma el navegador ni la accesibilidad externa de las imágenes.
- `POST /invoke`: recibe el sobre v1.0 y entrega el resultado de AG-BOR.
- `GET /assets/{archivo}`: permite descargar la imagen resultante.
- `GET /openapi.json`: describe las entradas implementadas.

`Authorization: Bearer <clave>` protege las invocaciones. La clave se comparte por un canal privado y se guarda fuera del repositorio. HTTPS es obligatorio para comunicación entre equipos.

El sobre conserva `contract_version`, `execution_id`, `step`, `iteration`, `agent_id`, `business_profile_id`, `user_request`, `input` y `sent_at`. La propuesta específica de `input` está en el ejemplo y el esquema generado. Los nombres internos del perfil aún no están acordados; no se presentan como contrato oficial.

La respuesta conserva estado, salida, fuentes, advertencias, error y tiempos. Una entrada estructuralmente inválida produce HTTP 422; credenciales incorrectas producen 401 o 403. Un hecho inexistente o no vigente produce `needs_info`. Un fallo del navegador produce `failed`. Se propone el código adicional `RENDER_ERROR`, que necesita aprobación de la sección.

Propuesta de tiempos: el orquestador espera hasta 90 segundos para una solicitud aislada; la selección visual tiene un límite de 35 segundos y el render de 45 segundos. El orquestador puede reintentar dos veces ante fallas transitorias. Una corrección de contenido aumenta `iteration` y se audita de nuevo. Estas reglas son propuestas, no acuerdos ya firmados. El servicio serializa los renders para la demostración de bajo volumen; no está preparado para una cola concurrente sostenida.

## Dónde alojar los servicios

**Desarrollo sin contratar alojamiento:** cada equipo ejecuta su backend local y lo expone con Cloudflare Tunnel. Un Quick Tunnel ofrece una dirección HTTPS temporal; cambia al recrearlo y exige mantener el equipo y el proceso encendidos. Registrar la dirección nueva antes de cada ensayo. No equivale a un servicio permanente.

**Dirección estable para el orquestador:** Render Web Service puede alojar el backend y darle una dirección HTTPS. El nivel gratuito se suspende tras 15 minutos inactivo y pierde archivos locales al reiniciar: no guardar allí la única copia de estados o imágenes. Para defensa, preferir una instancia sin suspensión o una máquina con túnel estable y verificar disponibilidad antes del ensayo. La base de datos del orquestador debe ser persistente.

**AG-BOR:** por usar Chromium y guardar imágenes, empezar localmente con disco persistente. Para alojamiento permanente, usar un contenedor con recursos suficientes y almacenamiento persistente u objetos externos. No afirmar que una imagen estará disponible si solo fue generada localmente: comprobar la URL desde otro equipo antes de integrar AG-PUB.

## HTTP o A2A

Recomendación: HTTP en la primera entrega, pues coincide con el contrato del proyecto. A2A es un protocolo con descubrimiento mediante Agent Card, mensajes, tareas y artefactos; no es sinónimo de tener un endpoint. Si toda la sección lo adopta, añadir un adaptador que invoque la misma lógica de composición. Esta entrega no implementa A2A ni anuncia compatibilidad.

## Repositorio compartido futuro

El usuario pidió posponerlo. Cuando se retome, separar los contratos y ejemplos sintéticos del código de cada agente. Incluir esquemas, registro de versiones, errores y pruebas de compatibilidad; excluir credenciales, trazas reales y datos personales. GitHub almacena y versiona el acuerdo; un repositorio público no aloja por sí mismo un backend ejecutable.

## Referencias verificadas

- [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
- [Render: servicios web](https://render.com/docs/web-services)
- [Render: límites gratuitos](https://render.com/docs/free)
- [Especificación A2A](https://a2a-protocol.org/latest/specification/)
- [Playwright: capturas](https://playwright.dev/python/docs/screenshots)

## Preparación del banco de fotografías

Se añaden operaciones autenticadas para generar (`POST /photos/generate`), revisar (`GET /photos/{photo_id}`) y aprobar (`POST /photos/{photo_id}/approve`) una fotografía. La generación tiene un tiempo de espera de proveedor de 180 segundos; proponer 210 segundos para esa operación aislada. Mantenerla fuera del flujo habitual de publicación para reutilizar activos. El orquestador no debe reintentar automáticamente una generación en estado desconocido. Ver `flujo-creativo.md`.

El resultado del director incorpora `art_direction`; el sobre de invocación conserva v1.0. Los campos adicionales y los nuevos endpoints deben acordarse con la sección antes de la integración.
