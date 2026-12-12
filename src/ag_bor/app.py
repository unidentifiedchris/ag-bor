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
from .preparation import photo_candidates, prepare
from .planner import PlannerError
from .models import InvokeRequest
from .orchestrator import FlatRequest, WorkflowRequest, normalize, encode
from .renderer import render
from .storage import Store
from .photo_routes import photo_router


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

    app.include_router(photo_router(authenticate, store))

    @app.get("/health")
    def health():
        return {"status": "ok", "agent_id": "AG-BOR", "contract_version": "1.0"}

    async def dispatch(message):
        if isinstance(message, InvokeRequest):
            return await process(message)
        try:
            request = normalize(message)
            result = await asyncio.wait_for(process(request), timeout=26)
        except (ValueError, asyncio.TimeoutError) as exc:
            timeout = isinstance(exc, asyncio.TimeoutError)
            reason = "AG-BOR excedió 26 segundos" if timeout else str(exc)
            result = dict(status="failed", execution_id=message.execution_id, agent_id="AG-BOR",
                          error=dict(code="TIMEOUT" if timeout else "INVALID_INPUT",
                                     message=reason, retryable=timeout))
            store.save("error:" + message.execution_id, message.model_dump(mode="json"), result)
        return encode(message, result)

    @app.post("/invoke", dependencies=[Depends(authenticate)])
    async def invoke(request: WorkflowRequest | FlatRequest | InvokeRequest):
        return await dispatch(request)

    token = os.environ.get("AG_BOR_ORQ_TOKEN")
    if token:
        if len(token) < 32 or token == api_key:
            raise ValueError("Usar una clave de orquestación independiente de 32 caracteres o más")

        @app.post("/orq/{secret}/invoke", include_in_schema=False)
        async def invoke_orq(secret: str, request: WorkflowRequest | FlatRequest):
            if not secrets.compare_digest(secret, token):
                raise HTTPException(404)
            return await dispatch(request)

    @app.get("/traces", dependencies=[Depends(authenticate)])
    @app.get("/traces/{execution_id}", dependencies=[Depends(authenticate)])
    def traces(execution_id: str | None = None):
        return store.traces(execution_id)

    async def process(request: InvokeRequest):
        payload = request.model_dump(mode="json")
        identity = {k: v for k, v in payload.items() if k != "sent_at"}
        identity["base_url"] = public_url
        identity["pipeline_revision"] = "photo-layout-2/art-director-2"
        if request.input.brief.template == "auto":
            identity["director_model"] = os.environ.get("AG_BOR_OPENAI_MODEL")
        key = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
        async with lock:
            cached = store.get(key)
            try:
                compose(request)
                candidates, image_inputs = photo_candidates(request)
            except ContentError:
                cached = None
                candidates, image_inputs = [], []
            fingerprints = [i["sha256"] for i in image_inputs]
            if cached and cached["status"] == "completed" and cached.get("asset_fingerprints", []) == fingerprints:
                return cached
            started = datetime.now(timezone.utc).isoformat()
            result = {"contract_version": "1.0", "execution_id": request.execution_id, "agent_id": "AG-BOR", "status": "completed", "output": {}, "data_sources": [], "warnings": [], "error": None, "started_at": started}
            try:
                candidates, image_inputs = photo_candidates(request)
                composition, facts, selected_asset, selection = await prepare(request, candidates, image_inputs)
                result["asset_fingerprints"] = [i["sha256"] for i in image_inputs]
                name = secrets.token_hex(24) + ".jpg"
                target = assets / name
                await asyncio.wait_for(render(composition, target), timeout=45)
                result["data_sources"] = [{"source": f.source, "ref": f.id} for f in facts]
                result["output"] = {"borrador": {
                    "concepto": composition["template"],
                    "descripcion_visual": "Composición con identidad visual del perfil",
                    "prompt_imagen": None,
                    "asset_url": f"{public_url}/assets/{name}",
                    "formato": request.input.brief.format,
                    "alt_text": composition["title"] + ". " + composition["detail"],
                    "texto_en_imagen": [composition["title"], composition["detail"]],
                    "asset_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                    "facts_used": [f.id for f in facts],
                    "render_method": "html_template",
                    "selected_asset": selected_asset,
                    "selection": selection,
                }}
                if selected_asset:
                    result["data_sources"].append({"source": selected_asset["source"], "ref": selected_asset["id"]})
                    result["output"]["borrador"]["alt_text"] += ". " + selected_asset["description"]
                    if selected_asset["synthetic"]:
                        result["warnings"].append("Imagen ilustrativa sintética; no representa un SKU real")
            except PlannerError as error:
                result.update(status="failed", error={"code": "LLM_ERROR", "message": str(error), "retryable": False})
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
