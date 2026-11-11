import asyncio
import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from urllib.parse import urlparse
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from .composition import ContentError, compose
from .models import InvokeRequest
from .renderer import render
from .storage import Store


def create_app():
    api_key = os.environ["AG_BOR_API_KEY"]
    public_url = os.environ["AG_BOR_PUBLIC_BASE_URL"].rstrip("/")
    if len(api_key) < 32:
        raise ValueError("AG_BOR_API_KEY debe tener al menos 32 caracteres")
    parsed = urlparse(public_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.query or parsed.fragment or parsed.username:
        raise ValueError("AG_BOR_PUBLIC_BASE_URL debe ser una dirección HTTPS")
    store = Store(os.environ["AG_BOR_DATA_DIR"])
    assets = store.directory / "assets"
    assets.mkdir(exist_ok=True)
    app = FastAPI(title="AG-BOR", version="0.1.0")
    app.mount("/assets", StaticFiles(directory=assets), name="assets")
    lock = asyncio.Lock()
    bearer = HTTPBearer()

    def authenticate(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
        if not secrets.compare_digest(credentials.credentials, api_key):
            raise HTTPException(401, "Credencial inválida")

    @app.get("/health")
    def health():
        return {"status": "ok", "agent_id": "AG-BOR", "contract_version": "1.0"}

    @app.post("/invoke", dependencies=[Depends(authenticate)])
    async def invoke(request: InvokeRequest):
        payload = request.model_dump(mode="json")
        identity = {k: v for k, v in payload.items() if k != "sent_at"}
        key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        async with lock:
            cached = store.get(key)
            if cached and cached["status"] == "completed":
                return cached
            started = datetime.now(timezone.utc).isoformat()
            result = {"contract_version": "1.0", "execution_id": request.execution_id, "agent_id": "AG-BOR", "status": "completed", "output": {}, "data_sources": [], "warnings": [], "error": None, "started_at": started}
            try:
                composition, facts = compose(request)
                name = secrets.token_hex(24) + ".jpg"
                target = assets / name
                await asyncio.wait_for(render(composition, target), timeout=45)
                result["data_sources"] = [{"source": f.source, "ref": f.id} for f in facts]
                result["output"] = {"borrador": {
                    "concepto": request.input.brief.template,
                    "descripcion_visual": "Composición tipográfica con identidad visual del perfil",
                    "prompt_imagen": None,
                    "asset_url": f"{public_url}/assets/{name}",
                    "formato": request.input.brief.format,
                    "alt_text": composition["title"] + ". " + composition["detail"],
                    "texto_en_imagen": [composition["title"], composition["detail"]],
                    "asset_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                    "facts_used": [f.id for f in facts],
                    "render_method": "html_template",
                }}
            except ContentError as error:
                result.update(status="needs_info", error={"code": "DATA_NOT_FOUND", "message": str(error), "retryable": False})
            except Exception:
                import logging
                logging.exception("Fallo de renderizado: %s", request.execution_id)
                result.update(status="failed", error={"code": "RENDER_ERROR", "message": "No fue posible producir la imagen; revisar el registro del servicio", "retryable": True})
            result["finished_at"] = datetime.now(timezone.utc).isoformat()
            store.save(key, payload, result)
            return result
    return app
