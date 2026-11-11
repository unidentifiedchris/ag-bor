# Bitácora inicial de uso de IA

| Solicitud | Herramienta | Resultado | Validación | Decisión |
|---|---|---|---|---|
| Comenzar AG-BOR con plantillas HTML y proponer comunicación con el orquestador | Asistente de desarrollo | Servicio Python, dos composiciones y propuesta HTTP | 18 pruebas locales, renderizado real e inspección visual | Aceptar como primera base; no declarar terminado el agente |
| Revisar el espacio de texto en las composiciones | Asistente de desarrollo | Ajuste del interlineado y comprobación de desbordamiento | Las cuatro combinaciones producen JPEG con dimensiones correctas | Aceptar la corrección |
| Evaluar opciones de comunicación y alojamiento | Asistente de desarrollo con consulta a documentación oficial | HTTP inicialmente, túnel local y alternativa Render | Consulta a fuentes de Cloudflare, Render y A2A enlazadas en la guía | Mantener como propuesta pendiente de acuerdo entre equipos |

Esta bitácora registra asistencia al desarrollo. No demuestra uso de IA dentro del agente en ejecución; ese componente aún está pendiente.

## Ampliación de RetailVenture

- Solicitud: utilizar el contexto del Proyecto 01 para avanzar con fotografías y selección por IA.
- Datos utilizados: documento académico y categoría de productos.csv. No se usaron datos de clientes ni se transformaron precios históricos en promociones vigentes.
- Herramienta de imágenes: se solicitaron dos fotografías de estudio de calzado genérico sin marca, una lateral y otra elevada. Son activos sintéticos de demostración, no fotos de los SKU originales. Se aceptaron tras inspección visual y se conservaron para reutilización.
- Selector: integración de visión y salida estructurada con OpenAI; prompt versionado en el código. Pruebas con respuestas simuladas verifican límites y errores. No hay evidencia de ejecución real del selector todavía.
- Decisión: aceptar la implementación y los ejemplos como avance local; posponer la validación de calidad de IA hasta configurar el acceso real.

## Separación de fotografía y dirección de arte

Solicitud del usuario: incorporar generación fotográfica y un director de arte, mejorar el aspecto de las publicaciones y conservar commits pequeños. Se implementaron dos modelos configurables, referencias para productos reales, revisión de activos y controles de diseño. Se validaron solicitudes simuladas del proveedor y renders reales de paletas, formatos y composiciones. La elección del modelo y la calidad de su respuesta en vivo siguen pendientes de credenciales. Las nuevas muestras usan decisiones manuales, no se atribuyen al director en ejecución.
