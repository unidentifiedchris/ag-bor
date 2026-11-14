# AG-BOR

Genera borradores para Instagram a partir del perfil de un negocio: fotografías, dirección de arte con IA y composición en HTML/CSS exportada a JPEG.

## Ejecutar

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

Las pruebas incluyen renderizado real y respuestas simuladas de los proveedores. La integración en vivo con los modelos y el despliegue aún están pendientes de validación. No incluir credenciales en Git.
