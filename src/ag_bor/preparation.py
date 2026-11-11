import os
from .assets import eligible_assets, load_asset
from .composition import ContentError, compose
from .planner import choose_layout
from .art_direction import manual_direction, style_tokens


def photo_candidates(request):
    if request.input.brief.template in ("editorial", "statement"):
        return [], []
    if not request.input.brief.product_id:
        raise ContentError("El brief requiere product_id")
    assets = eligible_assets(request)
    if not assets:
        raise ContentError("No existen fotos autorizadas y vigentes para este producto")
    root = os.environ.get("AG_BOR_ASSET_DIR")
    if not root:
        raise ContentError("Configurar AG_BOR_ASSET_DIR con el banco de fotos")
    try:
        images = [load_asset(a, root) for a in assets]
    except (FileNotFoundError, OSError) as error:
        raise ContentError("Falta un archivo del banco de fotos o no es legible") from error
    return assets, images


async def prepare(request, assets, images):
    composition, facts = compose(request)
    if not assets:
        return composition, facts, None, None
    brief = request.input.brief
    if brief.template == "auto":
        decision, audit = await choose_layout(request, assets, images)
        template, identifier, fit = decision.template, decision.asset_id, decision.fit
        direction = decision.art_direction
    else:
        template, identifier, fit = brief.template, brief.asset_id, "contain"
        direction = brief.art_direction if brief.art_direction is not None else manual_direction(template)
        audit = {"mode": "manual", "template": template, "asset_id": identifier, "fit": fit, "art_direction": direction.model_dump()}
    selected = next((a for a in assets if a.id == identifier), None)
    if selected is None:
        raise ContentError("El activo seleccionado no está autorizado para el producto")
    image = next(i for i in images if i["id"] == identifier)
    composition.update(template=template, image_url=image["data_url"], image_alt=selected.description, fit=fit, synthetic=selected.synthetic, title_size=66 if template == "product_split" else 74)
    composition.update(style_tokens(direction, composition["brand"], composition["title"], composition["height"]))
    return composition, facts, {"id": selected.id, "source": selected.source, "sha256": image["sha256"], "description": selected.description, "synthetic": selected.synthetic}, audit
