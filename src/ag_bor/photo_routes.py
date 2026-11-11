import asyncio
import hashlib
import json
import logging
import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from .photography import PhotoError, PhotoRequest, generate_photo
from .models import StrictModel
from pydantic import Field


class PhotoApproval(StrictModel):
    reviewer: str = Field(min_length=1, max_length=100)
    business_profile_id: str = Field(min_length=1, max_length=80)


def photo_router(authenticate, store):
    router = APIRouter(prefix="/photos", dependencies=[Depends(authenticate)])
    directory = store.directory / "photos"
    directory.mkdir(exist_ok=True)
    lock = asyncio.Lock()

    @router.post("/generate")
    async def generate(request: PhotoRequest):
        payload = request.model_dump(mode="json")
        identity = request.business_profile_id + ":" + request.request_id
        identifier = "GEN-" + hashlib.sha256(identity.encode()).hexdigest()[:32]
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        key = "photo:" + identifier
        async with lock:
            previous = store.get(key)
            if previous:
                if previous["request_hash"] != digest:
                    raise HTTPException(409, "El request_id ya identifica otra solicitud")
                if previous["status"] != "completed":
                    raise HTTPException(409, "La generación quedó pendiente o falló; revisar antes de usar otro request_id")
                return previous
            if not os.environ.get("OPENAI_API_KEY") or not os.environ.get("AG_BOR_IMAGE_MODEL"):
                raise HTTPException(503, "Falta configurar el proveedor de fotografías")
            pending = {"status": "pending", "request_hash": digest, "photo_id": identifier}
            store.save(key, payload, pending)
            try:
                raw, trace = await generate_photo(request)
                path = directory / (identifier + ".jpg")
                path.write_bytes(raw)
                asset = {"id": identifier, "product_id": request.product_id, "description": "Fotografía generada con IA; requiere revisión de correspondencia con el producto.", "source": "AG-BOR/photo-generation/" + identifier, "approved": False, "synthetic": True, "allow_crop": False, "valid_from": request.valid_from.isoformat(), "valid_until": request.valid_until.isoformat()}
                response = {"status": "completed", "request_hash": digest, "photo_id": identifier, "business_profile_id": request.business_profile_id, "review_url": "/photos/" + identifier, "asset": asset, "trace": trace, "sha256": hashlib.sha256(raw).hexdigest()}
                (directory / (identifier + ".json")).write_text(json.dumps(response, ensure_ascii=False, indent=2))
                store.save(key, payload, response)
                return response
            except Exception as error:
                store.save(key, payload, {**pending, "status": "failed"})
                logging.exception("Generación fallida: %s", identifier)
                raise HTTPException(502, "No se completó la fotografía; revisar el registro antes de reintentar") from error

    @router.post("/{photo_id}/approve")
    async def approve(photo_id: str, approval: PhotoApproval):
        if len(photo_id) != 36 or not photo_id.startswith("GEN-") or any(c not in "0123456789abcdef" for c in photo_id[4:]):
            raise HTTPException(404, "Fotografía inexistente")
        async with lock:
            receipt_path = directory / (photo_id + ".json")
            if not receipt_path.is_file():
                raise HTTPException(404, "Fotografía inexistente")
            receipt = json.loads(receipt_path.read_text())
            if receipt["business_profile_id"] != approval.business_profile_id:
                raise HTTPException(409, "La fotografía pertenece a otro perfil")
            root = os.environ.get("AG_BOR_ASSET_DIR")
            if not root:
                raise HTTPException(503, "Configurar el banco de activos antes de aprobar")
            bank = Path(root)
            if not bank.is_dir():
                raise HTTPException(503, "El banco de activos no existe")
            raw = (directory / (photo_id + ".jpg")).read_bytes()
            if hashlib.sha256(raw).hexdigest() != receipt["sha256"]:
                raise HTTPException(409, "La fotografía cambió desde su generación")
            target = bank / (photo_id + ".jpg")
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != receipt["sha256"]:
                raise HTTPException(409, "Ya existe otro archivo con ese identificador")
            target.write_bytes(raw)
            receipt["asset"]["approved"] = True
            receipt["approval"] = approval.model_dump()
            receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2))
            store.save("approval:" + photo_id, approval.model_dump(), receipt)
            return {"asset": receipt["asset"], "approval": receipt["approval"]}

    @router.get("/{photo_id}")
    async def download(photo_id: str):
        if len(photo_id) != 36 or not photo_id.startswith("GEN-") or any(c not in "0123456789abcdef" for c in photo_id[4:]):
            raise HTTPException(404, "Fotografía inexistente")
        path = directory / (photo_id + ".jpg")
        if not path.is_file():
            raise HTTPException(404, "Fotografía inexistente")
        return FileResponse(path, media_type="image/jpeg")

    return router
