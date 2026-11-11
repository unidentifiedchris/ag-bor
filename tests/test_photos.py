import copy
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient
from ag_bor.app import create_app
from ag_bor.assets import eligible_assets, load_asset
from ag_bor.models import InvokeRequest
from ag_bor.planner import choose_layout, PlannerError

DIRECTION = {'typography':'modern','palette':'paper','alignment':'left','headline_scale':'bold','image_position':'center'}

ROOT = Path(__file__).parents[1]
HEADERS = {'Authorization': 'Bearer ' + 'x' * 32}

@pytest.fixture
def payload():
    return json.loads((ROOT / 'examples/retailventure-auto.json').read_text())

@pytest.fixture
def client(tmp_path, monkeypatch):
    for k,v in {'AG_BOR_API_KEY':'x'*32,'AG_BOR_PUBLIC_BASE_URL':'https://example.test','AG_BOR_DATA_DIR':str(tmp_path),'AG_BOR_ASSET_DIR':str(ROOT/'examples/assets')}.items():
        monkeypatch.setenv(k,v)
    with TestClient(create_app()) as client:
        yield client

@pytest.mark.parametrize('template', ['product_hero','product_split'])
@pytest.mark.parametrize('format', ['4:5','1:1'])
def test_photo_render(client,payload,template,format):
    payload['input']['brief'].update(template=template,format=format,asset_id='DEMO-SHOE-01')
    result=client.post('/invoke',json=payload,headers=HEADERS).json()
    assert result['status']=='completed',result
    assert result['output']['borrador']['selected_asset']['id']=='DEMO-SHOE-01'
    assert result['warnings']

@pytest.mark.parametrize('field,value',[('approved',False),('valid_until','2026-11-11T00:01:00Z'),('product_id','another')])
def test_disallowed_asset(client,payload,field,value):
    for asset in payload['input']['context_pack']['assets']:
        asset[field]=value
    result=client.post('/invoke',json=payload,headers=HEADERS).json()
    assert result['status']=='needs_info'

def test_missing_key_fails_without_fallback(client,payload,monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    result=client.post('/invoke',json=payload,headers=HEADERS).json()
    assert result['status']=='failed'
    assert result['error']['code']=='LLM_ERROR'
    assert result['output']=={}

def test_path_traversal_rejected(client,payload):
    payload['input']['context_pack']['assets'][0]['id']='../../secret'
    assert client.post('/invoke',json=payload,headers=HEADERS).status_code==422

@pytest.mark.parametrize('case',['valid','unknown','crop','refusal','incomplete','malformed'])
def test_provider_contract(payload,monkeypatch,case):
    import asyncio
    req=InvokeRequest.model_validate(payload)
    assets=eligible_assets(req)
    images=[load_asset(a,ROOT/'examples/assets') for a in assets]
    monkeypatch.setenv('OPENAI_API_KEY','test-key')
    monkeypatch.setenv('AG_BOR_OPENAI_MODEL','test-model')
    decision={'template':'product_hero','asset_id':'UNKNOWN' if case=='unknown' else 'DEMO-SHOE-01','fit':'cover' if case=='crop' else 'contain','reason':'Producto completo y texto separado.','art_direction':DIRECTION}
    content=[{'type':'refusal','refusal':'No'}] if case=='refusal' else [{'type':'output_text','text':'bad json' if case=='malformed' else json.dumps(decision)}]
    response={'id':'response-test','status':'incomplete' if case=='incomplete' else 'completed','output':[{'type':'message','content':content}],'usage':{'total_tokens':100}}
    class Client:
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def post(self,url,headers,json):
            assert json['store'] is False
            assert any(c['type']=='input_image' for c in json['input'][0]['content'])
            return SimpleNamespace(raise_for_status=lambda:None,json=lambda:response)
    monkeypatch.setattr('ag_bor.planner.httpx.AsyncClient',Client)
    if case=='valid':
        selected,trace=asyncio.run(choose_layout(req,assets,images))
        assert selected.asset_id=='DEMO-SHOE-01'
        assert trace['response_id']=='response-test'
    else:
        with pytest.raises(PlannerError): asyncio.run(choose_layout(req,assets,images))

def test_auto_endpoint_with_explicit_test_double(client,payload,monkeypatch):
    from ag_bor.planner import Decision
    async def fake(request,assets,images):
        decision=Decision(template='product_split',asset_id='DEMO-SHOE-02',fit='contain',reason='Prueba simulada, no decisión de IA real',art_direction=DIRECTION)
        return decision, {'provider':'test-double','decision':decision.model_dump()}
    monkeypatch.setattr('ag_bor.preparation.choose_layout',fake)
    result=client.post('/invoke',json=payload,headers=HEADERS).json()
    assert result['status']=='completed',result
    assert result['output']['borrador']['selected_asset']['id']=='DEMO-SHOE-02'
    assert result['output']['borrador']['concepto']=='product_split'
