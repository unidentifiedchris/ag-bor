# Fotografía, dirección de arte y publicación

AG-BOR separa la fotografía del diseño del post. Una imagen del banco puede utilizarse en muchas publicaciones; no es necesario volver a generarla en cada ejecución.

## 1. Crear una fotografía

Enviar `examples/generate-photo.json` a `POST /photos/generate` con la misma credencial privada del servicio. El ejemplo representa un producto ficticio. Se puede elegir estudio, mesa con luz natural o entorno arquitectónico. Para productos reales se exige una referencia autorizada del mismo producto y se utiliza la operación de edición del proveedor.

Configurar `OPENAI_API_KEY` y `AG_BOR_IMAGE_MODEL`. El modelo debe admitir la API de imágenes, generación y edición, JPEG, tamaño 1024 × 1024 y calidad media. No hay modelo predeterminado. El proveedor recibe la descripción y, cuando existe, la fotografía de referencia. No se promete conservación perfecta de un producto por el solo hecho de usar una referencia: revisar forma, color, marca y materiales antes de aprobar.

La solicitud produce una foto sin textos comerciales ni elementos gráficos del post. La respuesta incluye el identificador, una dirección privada de revisión, el registro de generación y metadatos del activo con `approved=false`. Para ver la foto, descargar `GET /photos/{photo_id}` con autenticación.

El mismo `request_id` y perfil reutilizan una generación terminada. Cambiar su contenido devuelve conflicto. Si la operación falla o queda interrumpida, no se vuelve a llamar automáticamente al proveedor: revisar el registro y el consumo antes de iniciar otra solicitud con un identificador nuevo. Es un control de gasto local para una sola instancia, no una garantía de idempotencia del proveedor. La llamada puede esperar hasta 180 segundos; no forma parte del tiempo normal de `/invoke`.

## 2. Incorporarla al banco

Después de revisar la fotografía, enviar a `POST /photos/{photo_id}/approve`:

```json
{"reviewer":"Equipo AG-BOR","business_profile_id":"BP-RETAILVENTURE-DEMO"}
```

La operación comprueba la huella del archivo, registra al revisor y copia la foto al banco configurado en `AG_BOR_ASSET_DIR`. Ese directorio debe permitir escritura; Docker lo monta con ese permiso. La aprobación devuelve el objeto `asset` para incorporarlo a `context_pack.assets` del perfil correspondiente. Esta versión no modifica automáticamente la base de AG-CTX: el equipo debe entregarle esos metadatos o acordar la sincronización.

Aprobar una foto no autoriza una publicación: AG-AUD sigue revisando el post final. Todos estos endpoints comparten actualmente una credencial de servicio; solo debe estar disponible para operadores y equipos de confianza. No hay interfaz de revisión ni permisos separados por persona todavía.

## 3. Solicitar la dirección de arte

Enviar el brief habitual a `/invoke` con `template=auto`. El director visual analiza las fotos permitidas y selecciona:

- Composición: titular con fotografía amplia, editorial dividido o foto con ficha inferior.
- Fotografía y encuadre; conserva el producto completo cuando no se permite recortar.
- Tipografía moderna o editorial.
- Paleta clara, oscura o de acento tomada de la marca.
- Alineación, peso visual del titular y posición de la fotografía.

La decisión se conserva con su justificación. La aplicación verifica los valores, los permisos de recorte y un contraste mínimo de 4,5 entre el texto principal y el fondo. No acepta HTML ni CSS del modelo. Los textos del post siguen siendo los hechos autorizados del perfil; el director no inventa descuentos, precios ni características.

Configurar `AG_BOR_OPENAI_MODEL` para un modelo con visión y salidas estructuradas. Es independiente de `AG_BOR_IMAGE_MODEL`: cada uno realiza una función distinta.

## 4. Construir el post

HTML/CSS aplica las decisiones y Chromium produce el JPEG. Los formatos disponibles son cuadrado y vertical 4:5. El servicio verifica que el contenido quepa y que las fotografías se carguen antes de guardar la imagen. Si falla una etapa, devuelve el error; no sustituye la IA por una elección manual silenciosa.

## Revisar los ejemplos sin consumo

Ejecutar `python scripts/preview_posts.py` desde el proyecto instalado. Produce las tres muestras con las fotos existentes y decisiones manuales explícitas. La propuesta editorial “Tu próximo paso.” está identificada como texto sintético del ejemplo, no como hallazgo de los datos históricos.

Las fotografías de las muestras se crearon previamente. No se ha ejecutado en vivo la nueva generación por API ni el director de arte, porque no hay credenciales configuradas. Las pruebas del proveedor usan respuestas simuladas y las plantillas se prueban con renderizado real.

Referencias: [generación y edición de imágenes](https://developers.openai.com/api/docs/guides/image-generation) y [salidas estructuradas](https://developers.openai.com/api/docs/guides/structured-outputs).
