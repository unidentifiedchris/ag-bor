import asyncio
import json
import os
from pathlib import Path
from ag_bor.models import InvokeRequest
from ag_bor.preparation import photo_candidates, prepare
from ag_bor.renderer import render

ROOT = Path(__file__).resolve().parents[1]


async def main():
    os.environ['AG_BOR_ASSET_DIR'] = str(ROOT / 'examples/assets')
    designs = [
        ('product_hero', 'DEMO-SHOE-01', 'modern', 'paper', 'left'),
        ('product_split', 'DEMO-SHOE-02', 'editorial', 'ink', 'left'),
        ('product_frame', 'DEMO-SHOE-01', 'modern', 'accent', 'left'),
    ]
    for template, asset, typography, palette, alignment in designs:
        data = json.loads((ROOT / 'examples/retailventure-campaign.json').read_text())
        data['input']['brief'].update(template=template, asset_id=asset, art_direction={
            'typography': typography, 'palette': palette, 'alignment': alignment,
            'headline_scale': 'bold', 'image_position': 'center',
        })
        request = InvokeRequest.model_validate(data)
        assets, images = photo_candidates(request)
        composition, *_ = await prepare(request, assets, images)
        await render(composition, ROOT / 'previews' / f'retailventure-{template}.jpg')


if __name__ == '__main__':
    asyncio.run(main())
