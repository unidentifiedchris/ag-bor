# Fotos y selección visual para RetailVenture

## Qué se preparó

El documento del Proyecto 01 identifica RetailVenture como una cadena de retail multicanal en Venezuela y describe conjuntos de datos sintéticos. El catálogo junto al documento contiene la categoría Calzado_deportivo en PRD0215, pero no fotografías ni disponibilidad actual.

La demostración usa un artículo separado, DEMO-CALZADO-01. Sus dos imágenes son sintéticas y reutilizables, creadas una sola vez. No representan el SKU PRD0215. Los colores y la redacción son propuestas de demostración; no provienen de un manual de marca. Se conserva esa distinción en el perfil y en el pie de cada imagen.

No se anuncian precios, descuentos, stock ni prestaciones del producto. Los precios históricos del CSV no incluyen una moneda confirmada ni una vigencia comercial actual. La vigencia hasta el 1 de enero de 2027 es una ventana de pruebas elegida para el ejemplo, no una fecha suministrada por el negocio.

## Cómo probar

1. Configurar `AG_BOR_ASSET_DIR` con la ruta a `examples/assets`. Docker ya monta esa carpeta como banco de solo lectura.
2. Para una prueba sin consumo de IA, enviar `examples/retailventure-manual.json` al endpoint existente. Produce una foto protagonista con selección manual explícita.
3. Para selección automática, configurar localmente `OPENAI_API_KEY` y `AG_BOR_OPENAI_MODEL` con un modelo disponible en la cuenta que admita imágenes y salidas estructuradas. No existe modelo predeterminado ni sustitución automática.
4. Enviar `examples/retailventure-auto.json`. El modelo recibe las fotos autorizadas, sus descripciones, el brief, la identidad y los hechos. Estos datos salen hacia la API de OpenAI; usar solo el perfil sintético durante las pruebas.
5. Revisar `output.borrador.selection`: registra plantilla, activo, encuadre, justificación, modelo, versión del prompt, identificador de respuesta y consumo informado por el proveedor.

La API se solicita con `store=false`. Esto no equivale a una garantía general sobre todas las políticas de conservación del proveedor. El banco no recibe ni necesita credenciales de WhatsApp o Instagram.

## Qué decide el agente

Elige entre foto protagonista, composición dividida y ficha editorial, además de paleta, tipografía, alineación, jerarquía y posición de imagen. Selecciona únicamente activos autorizados, vigentes y asociados al `product_id` solicitado. Puede conservar la foto completa o recortarla solo si el perfil lo permite. Los textos continúan tomándose literalmente de los hechos recibidos: el modelo no redacta ofertas ni cambia cifras.

La selección manual sigue disponible para pruebas y control editorial. Nunca se utiliza como sustitución silenciosa cuando falla el modelo. Las muestras entregadas se hicieron de manera manual para verificar las plantillas sin fingir una ejecución real de IA.

## Acuerdo necesario con otros equipos

AG-CTX entrega los metadatos de los activos y AG-EST el `product_id` del brief. Cada archivo autorizado se provisiona en el banco de AG-BOR con el nombre `{asset_id}.jpg`; esta versión no descarga URLs arbitrarias ni acepta HTML del usuario. También se pueden generar y revisar nuevas fotos mediante el flujo descrito en `flujo-creativo.md`. Los datos de ejemplo no sustituyen el Perfil de Negocio oficial de la sección.

El límite es ocho activos por solicitud, cada JPEG entre 600 y 6000 píxeles por lado y hasta 8 MB. El modelo recibe las fotos en detalle bajo. La selección puede consumir hasta 35 segundos y el render hasta 45; proponer al orquestador un tiempo de espera de 90 segundos para una solicitud aislada. El servicio aún serializa las solicitudes, por lo que no ofrece ese plazo bajo carga concurrente.

Se propone añadir `selected_asset`, `selection` y las huellas de los activos al resultado. El esquema de entrada actualizado se encuentra en `schemas/invoke.schema.json`. Se mantiene el sobre v1.0 como propuesta local compatible con las solicitudes tipográficas previas; la sección debe aprobar las ampliaciones.

## Estado de verificación

Probados: renderizado real en las cuatro combinaciones de plantilla fotográfica y formato; rechazo de activos no autorizados, vencidos o de otro producto; rechazo de rutas inválidas; falta de clave; respuestas simuladas válidas, inventadas, incompletas, malformadas y negativas del proveedor; prohibición de recorte.

Pendientes: selección con una cuenta y modelo reales, calidad comparada entre decisiones del modelo, alojamiento externo, integración con los equipos, Docker y publicación. No se hizo ninguna llamada de pago a la API del selector.

Referencias de implementación: [salidas estructuradas](https://developers.openai.com/api/docs/guides/structured-outputs) e [imágenes y visión](https://developers.openai.com/api/docs/guides/images-vision).

La generación durante la preparación del banco ya está implementada como una operación separada. Esta guía describe la reutilización del banco; para generación y aprobación consultar `flujo-creativo.md`.
