# AG-BOR · Borrador visual

Convierte hechos aprobados del Perfil de Negocio en una imagen JPEG usando cinco plantillas HTML. La marca, los colores y los textos proceden de la solicitud; las plantillas no contienen datos de una industria.

## Primera entrega

- Composición editorial, anuncio destacado, foto protagonista, composición dividida y ficha editorial, en 1080 × 1350 o 1080 × 1080.
- Textos tomados literalmente de hechos identificados, con fuente y vigencia.
- Rechazo de referencias inexistentes, hechos vencidos y textos demasiado largos.
- Imágenes disponibles mediante una dirección HTTPS configurada por el operador.
- Registro local de solicitudes y resultados; reutilización del resultado ante un reintento idéntico, aunque cambie la fecha de envío.

La dirección de arte automática decide plantilla, foto, paleta, tipografía, jerarquía y encuadre mediante un modelo visual y respuestas estructuradas. Se probó con respuestas simuladas del proveedor; falta la prueba real con credenciales y el acuerdo de contrato con la sección. No se inventan contenidos para suplir datos faltantes.

## Ejecutar

Requiere Python 3.11 o posterior y Chromium de Playwright, o Docker.

```sh
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
playwright install chromium
cp .env.example .env
```

Completar las tres variables de `.env`: una clave aleatoria de al menos 32 caracteres, la dirección HTTPS pública del servicio y una carpeta de datos. Nunca compartir el archivo. Para iniciar, exportar esas variables al entorno y ejecutar:

```sh
uvicorn ag_bor.app:create_app --factory --host 127.0.0.1 --port 8000
```

Con Docker, después de completar `.env`:

```sh
docker compose up --build
```

El servicio utiliza un solo proceso. La carpeta de datos debe conservarse entre reinicios. Se emplea SQLite en esta versión local para no exigir un servidor adicional; el almacenamiento está aislado para introducir PostgreSQL cuando se requieran varias instancias. No se ha validado todavía la imagen Docker ni un despliegue público.

## Probar una solicitud

Usar `examples/invoke.json` y enviar una petición autenticada:

```sh
curl "$AG_BOR_PUBLIC_BASE_URL/invoke" \
  -H "Authorization: Bearer $AG_BOR_API_KEY" \
  -H 'Content-Type: application/json' \
  --data-binary @examples/invoke.json
```

La respuesta contiene `output.borrador.asset_url`. Abrir ese enlace para ver la imagen. Los datos de ejemplo son ficticios y las vigencias deben actualizarse cuando corresponda. `pytest` ejecuta las pruebas, incluidas cuatro conversiones reales a JPEG.

## Límites actuales

Se admiten piezas tipográficas y fotografías de un banco local autorizado. El brief puede seleccionar explícitamente una plantilla o pedir `auto`. La generación de fotografías es una operación separada; `/invoke` reutiliza el banco autorizado. Aún no se incorporan logotipos. El servicio no audita ni publica en Instagram. `prompt_imagen` es nulo porque no se utiliza un modelo de imágenes; esta convención requiere acuerdo de la sección.

Las imágenes se sirven públicamente con nombres aleatorios para que el publicador pueda descargarlas. Utilizar exclusivamente datos sintéticos. Faltan retención automática, límites de solicitudes, autenticación entre equipos administrada y revisión de accesibilidad visual. La traza local guarda entradas y resultados, nunca el encabezado de autorización.

Ver [la propuesta de integración](docs/integracion.md) y [los próximos pasos](docs/proximos-pasos.md).

## Demostración con RetailVenture

Ver [la guía de fotos y selección automática](docs/fotos-e-ia.md). Las muestras en `previews/retailventure-*.jpg` se renderizaron con selección manual explícita. No son evidencia de una decisión del modelo.

## Flujo creativo ampliado

Consultar [fotografía, dirección de arte y post final](docs/flujo-creativo.md). Incluye generación con referencia, revisión de fotos y modelos configurables por separado. Los ejemplos se regeneran con `python scripts/preview_posts.py`.
