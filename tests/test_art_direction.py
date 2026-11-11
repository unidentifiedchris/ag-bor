import asyncio
import json
import os
from pathlib import Path
import pytest
from ag_bor.art_direction import ArtDirection, style_tokens
from ag_bor.composition import ContentError
from ag_bor.models import InvokeRequest
from ag_bor.preparation import prepare, photo_candidates
from ag_bor.renderer import render

ROOT=Path(__file__).parents[1]

@pytest.mark.parametrize('palette',['paper','ink','accent'])
@pytest.mark.parametrize('template',['product_hero','product_split','product_frame'])
@pytest.mark.parametrize('format',['1:1','4:5'])
def test_direction_renders_with_all_palettes(tmp_path,monkeypatch,palette,template,format):
    monkeypatch.setenv('AG_BOR_ASSET_DIR',str(ROOT/'examples/assets'))
    payload=json.loads((ROOT/'examples/retailventure-manual.json').read_text())
    payload['input']['brief'].update(template=template,format=format,art_direction={'typography':'editorial' if palette=='ink' else 'modern','palette':palette,'alignment':'center' if template=='product_frame' else 'left','headline_scale':'bold','image_position':'center'})
    request=InvokeRequest.model_validate(payload)
    async def run():
        assets,images=photo_candidates(request)
        composition,*_=await prepare(request,assets,images)
        await render(composition,tmp_path/'post.jpg')
    asyncio.run(run())
    assert (tmp_path/'post.jpg').stat().st_size>10000

def test_rejects_unreadable_brand_palette():
    direction=ArtDirection(typography='modern',palette='paper',alignment='left',headline_scale='bold',image_position='center')
    with pytest.raises(ContentError): style_tokens(direction,{'background':'#eeeeee','foreground':'#dddddd','accent':'#cccccc'},'Texto',1350)

def test_rejects_arbitrary_styles():
    with pytest.raises(ValueError):
        ArtDirection(typography='url(evil)',palette='paper',alignment='left',headline_scale='bold',image_position='center')
