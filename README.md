# AG-BOR

Genera borradores para Instagram a partir del perfil de un negocio: fotografías, dirección de arte con IA y composición en HTML/CSS exportada a JPEG.

## Integración con AG-ORQ

El [servicio de Cloudflare](https://ag-bor.identified-chris.workers.dev/health) recibe el paso 4 en la URL privada registrada por el orquestador. Esa URL incluye una clave y debe mantenerse fuera de Git. También admite `POST /invoke` con la clave de orquestación como Bearer.

Usar [el ejemplo de n8n](examples/orq.json). AG-CTX entrega marca, hechos vigentes y fotos autorizadas. AG-EST indica los dos identificadores de hechos, formato y plantilla. Con `template: auto`, Workers AI elige por descripción y considera los hallazgos de auditoría. El banco publicado incluye dos fotos sintéticas de calzado del perfil de demostración. Para productos sin foto, el agente puede preparar una ilustración bajo demanda.

n8n recibe `completed` y `output.borrador`. El formato plano de los especialistas recibe `ok` y `data.borrador`. El enlace JPEG se puede descargar sin credenciales. Para probar ambos contratos, definir AG_BOR_URL con la URL privada y ejecutar `node worker/check.mjs --ai`.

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
