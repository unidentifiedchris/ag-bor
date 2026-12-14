# AG-BOR

Genera borradores para Instagram a partir del perfil de un negocio: fotografías, dirección de arte con IA y composición en HTML/CSS exportada a JPEG.

## Integración con AG-ORQ

El [servicio de Cloudflare](https://ag-bor.identified-chris.workers.dev/health) recibe el paso 4 en la URL privada registrada por el orquestador. Esa URL incluye una clave y debe mantenerse fuera de Git. También admite `POST /invoke` con la clave de orquestación como Bearer.

Usa [el JSON de la pistola de silicón](examples/orq-glue-gun.json) como ejemplo completo del paso 4. n8n arma el sobre a partir de las salidas de los agentes previos.

| Campo | Quién lo aporta y qué contiene |
|---|---|
| Sobre | AG-ORQ envía `contract_version: "1.0"`, `agent_id: "AG-BOR"`, `step: 4`, `execution_id`, `business_profile_id`, `iteration`, `user_request` y `sent_at` en ISO 8601. |
| `input.parsed_request` | AG-ORQ incluye la solicitud interpretada. El identificador del perfil, si se incluye aquí, debe coincidir con el del sobre. |
| `input.contexto_previo["AG-CTX"].context_pack` | AG-CTX incluye `brand` con `name`, `background`, `foreground` y `accent`. Los tres colores son hexadecimales. Cada hecho en `facts` tiene `id`, `text`, `source`, `valid_from` y `valid_until`. Si no hay foto, envía `assets: []`. |
| `input.contexto_previo["AG-EST"].brief` | AG-EST elige `title_fact_id` y `detail_fact_id` de `facts`, más `format` de `1:1` o `4:5`. Para generar una ilustración nueva, envía `template: "auto"`, `product_id` y `product_fact_id` vinculado a la descripción física vigente del producto. |
| `input.correction_payload` | AG-ORQ envía `null` al iniciar y los hallazgos de AG-AUD cuando solicita una corrección. La corrección incrementa `iteration`. |

Para reintentar la misma solicitud, conserva `execution_id` e `iteration`. Para una ejecución independiente, usa otro `execution_id`. Mantén el límite de n8n en 30 segundos y revisa `error.message` si la respuesta es `failed`.

n8n recibe `completed` y `output.borrador`. El formato plano de los especialistas recibe `ok` y `data.borrador`. El enlace JPEG se puede descargar sin credenciales. Para probar ambos contratos, definir AG_BOR_URL con la URL privada y ejecutar `node worker/check.mjs --ai`.

## Probar el Worker localmente

Desde la raíz del repositorio, instala las dependencias, inicia sesión en Cloudflare y arranca el servidor.

```sh
npm ci --prefix worker
npx wrangler@4 login
npx wrangler@4 dev --config worker/wrangler.jsonc --var ORQ_TOKEN:local-test
```

En otra terminal, desde la misma carpeta, llama al endpoint.

```sh
curl --json @examples/orq-glue-gun.json \
  -H 'Authorization: Bearer local-test' \
  http://localhost:8787/invoke
```

Busca `status: "completed"` y abre `output.borrador.asset_url`. Para un producto recién generado, `output.borrador.selection.asset_id` empieza por `FLUX-`. La URL de la imagen es local y está disponible mientras el servidor esté activo. Si n8n se ejecuta en otro equipo o en la nube, usa el endpoint alojado. Wrangler ejecuta el Worker, el navegador y el almacenamiento en tu equipo. La inferencia llama a Workers AI y consume cuota de tu cuenta de Cloudflare.

## Ejecutar la versión Python

1. Copiar `.env.example` a `.env`.
2. Configurar una clave del servicio de al menos 32 caracteres y su dirección HTTPS pública. Para usar IA, añadir la clave de OpenAI y los modelos de dirección de arte y fotografía.
3. Ejecutar `docker compose up --build`.

El servicio escucha localmente en el puerto 8000. La URL pública requiere un túnel HTTPS o alojamiento externo. Los datos se conservan en un volumen; las fotos aprobadas se guardan en `examples/assets`.

## Usar

Enviar JSON con `Authorization: Bearer <clave del servicio>`:

| Ruta | Función |
|---|---|
| `GET /health` | Comprobar disponibilidad. |
| `POST /invoke` | Crear un borrador y devolver su imagen y trazabilidad. |
| `POST /photos/generate` | Generar una fotografía; reutiliza el mismo identificador de solicitud. |
| `GET /photos/{id}` | Revisar una fotografía generada. |
| `POST /photos/{id}/approve` | Aprobarla con `reviewer` y `business_profile_id`. |

Los ejemplos están en `examples/`. Las fotos de demostración son sintéticas. Tras aprobar una foto, incorporar el objeto `asset` devuelto al perfil del negocio. La documentación de la API está en `/docs`.

## Desarrollo

```sh
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
playwright install chromium
pytest
```

Las pruebas incluyen renderizado real y respuestas simuladas de los proveedores. La generación fotográfica y el análisis visual de OpenAI pertenecen a la versión Python y requieren validación en vivo. No incluir credenciales en Git.

## Campaña de demostración

Envía [el ejemplo de campaña](examples/orq-campaign.json) para que AG-BOR elija entre acción urbana, detalle editorial y escena cotidiana. Las fotos sintéticas provienen de FLUX.2 Klein 4B y se reutilizan en cada renderizado. Si quieres una escena concreta, indica `template: campaign` y su `asset_id` en el brief. AG-CTX debe incluir el activo vigente, aprobado y autorizado para recorte. El JPEG muestra el titular y la marca. El texto secundario queda en `output.borrador.detalle_editorial` para AG-COP.

Para un producto sin foto, usa `template: auto` y envía `product_id` y `product_fact_id` en el brief. Este último identifica un hecho vigente de AG-CTX que describe físicamente el producto. También se admite el producto o categoría de la solicitud cuando coincide con el contenido de uno de los hechos del post. Consulta [el ejemplo con café](examples/orq-product.json).

FLUX genera una ilustración identificada como sintética y el agente la reutiliza para el mismo producto y dirección visual mientras el hecho esté vigente. Si el perfil no describe el producto o falla la generación, AG-BOR devuelve un error. AG-AUD conserva la revisión antes de publicación.

AG-BOR también acepta el contexto nativo de AG-CTX con `empresa.name`, `identidad_visual.palette` (texto, acento y fondo, en ese orden) y `facts[].fact_id`. Una fecha de fin sin hora incluye ese día UTC. Si un hecho no declara inicio, se comprueba su vencimiento sin asignarle una fecha inicial. Para el texto comercial se requiere una fecha de fin válida.

El brief nativo de AG-EST con `formato: "imagen_unica"` genera una pieza vertical `4:5`. Sus `fact_ids` se resuelven contra los hechos vigentes de AG-CTX. Cuando `item_ids` está vacío, FLUX crea una escena temática ilustrativa con un hecho citado en el brief. La pieza identifica la imagen como sintética y los artículos ilustrados como genéricos. Para elegir un producto, envía un solo `item_id` en `item_ids` y cita su hecho de catálogo en `fact_ids`.
