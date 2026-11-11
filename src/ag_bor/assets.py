import base64
import hashlib
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from PIL import Image
from .composition import ContentError


def eligible_assets(request):
    now = datetime.now(timezone.utc)
    return [a for a in request.input.context_pack.assets if a.approved and a.product_id == request.input.brief.product_id and a.valid_from <= now < a.valid_until]


def load_asset(asset, root):
    root = Path(root).resolve(strict=True)
    path = (root / (asset.id + ".jpg")).resolve(strict=True)
    if path.parent != root:
        raise ContentError("El activo está fuera del banco autorizado")
    if path.stat().st_size > 8_000_000:
        raise ContentError("El activo excede 8 MB")
    raw = path.read_bytes()
    with Image.open(BytesIO(raw)) as image:
        if image.format != "JPEG" or min(image.size) < 600 or max(image.size) > 6000:
            raise ContentError("Se requiere JPEG entre 600 y 6000 píxeles por lado")
        image.verify()
    return {"id": asset.id, "sha256": hashlib.sha256(raw).hexdigest(), "data_url": "data:image/jpeg;base64," + base64.b64encode(raw).decode()}
