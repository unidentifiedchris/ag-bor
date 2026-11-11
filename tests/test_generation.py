import base64
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
import asyncio
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from ag_bor.app import create_app
from ag_bor.photography import PhotoRequest, generate_photo, PhotoError

@pytest.fixture
def request_data():
    return {'request_id':'PHOTO-001','business_profile_id':'DEMO','product_id':'SHOE','subject':'Zapatilla sin marca, crema y terracota','scene':'studio','purpose':'demo','reference':None,'valid_from':'2026-01-01T00:00:00Z','valid_until':'2030-01-01T00:00:00Z'}

@pytest.fixture
def client(tmp_path,monkeypatch):
    for k,v in {'AG_BOR_API_KEY':'x'*32,'AG_BOR_PUBLIC_BASE_URL':'https://example.test','AG_BOR_DATA_DIR':str(tmp_path),'OPENAI_API_KEY':'test','AG_BOR_IMAGE_MODEL':'image-test'}.items(): monkeypatch.setenv(k,v)
    with TestClient(create_app()) as c: yield c

HEADERS={'Authorization':'Bearer '+'x'*32}

def jpeg():
    buffer=BytesIO();Image.new('RGB',(1024,1024),'tan').save(buffer,format='JPEG');return buffer.getvalue()

def test_real_requires_reference(request_data):
    request_data['purpose']='real_product'
    with pytest.raises(ValueError): PhotoRequest.model_validate(request_data)

def test_generation_auth(client,request_data):
    assert client.post('/photos/generate',json=request_data).status_code in (401,403)

def test_generate_and_replay(client,request_data,monkeypatch):
    calls=[]
    async def fake(request): calls.append(request);return jpeg(),{'model':'test'}
    monkeypatch.setattr('ag_bor.photo_routes.generate_photo',fake)
    first=client.post('/photos/generate',json=request_data,headers=HEADERS)
    assert first.status_code==200
    assert first.json()['asset']['approved'] is False
    assert client.get(first.json()['review_url'],headers=HEADERS).status_code==200
    assert client.post('/photos/generate',json=request_data,headers=HEADERS).json()==first.json()
    assert len(calls)==1
    request_data['subject']='different'
    assert client.post('/photos/generate',json=request_data,headers=HEADERS).status_code==409

def test_failure_is_not_automatically_billed_again(client,request_data,monkeypatch):
    async def fail(request): raise PhotoError('provider unavailable')
    monkeypatch.setattr('ag_bor.photo_routes.generate_photo',fail)
    assert client.post('/photos/generate',json=request_data,headers=HEADERS).status_code==502
    assert client.post('/photos/generate',json=request_data,headers=HEADERS).status_code==409

@pytest.mark.parametrize('valid',[True,False])
def test_provider_generation(request_data,monkeypatch,valid):
    monkeypatch.setenv('OPENAI_API_KEY','test');monkeypatch.setenv('AG_BOR_IMAGE_MODEL','test')
    class Client:
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): return None
        async def post(self,url,headers,json):
            assert url.endswith('/images/generations')
            assert json['n']==1 and json['output_format']=='jpeg'
            return SimpleNamespace(raise_for_status=lambda:None,json=lambda:{'data':[{'b64_json':base64.b64encode(jpeg()).decode() if valid else 'invalid'}]})
    monkeypatch.setattr('ag_bor.photography.httpx.AsyncClient',Client)
    if valid: assert asyncio.run(generate_photo(PhotoRequest.model_validate(request_data)))[0]==jpeg()
    else:
        with pytest.raises(PhotoError): asyncio.run(generate_photo(PhotoRequest.model_validate(request_data)))

def test_approval_promotes_only_matching_profile(client,request_data,monkeypatch,tmp_path):
    bank=tmp_path/'bank';bank.mkdir();monkeypatch.setenv('AG_BOR_ASSET_DIR',str(bank))
    async def fake(request): return jpeg(),{'model':'test'}
    monkeypatch.setattr('ag_bor.photo_routes.generate_photo',fake)
    response=client.post('/photos/generate',json=request_data,headers=HEADERS).json()
    url=response['review_url']+'/approve'
    assert client.post(url,json={'reviewer':'Equipo','business_profile_id':'OTHER'},headers=HEADERS).status_code==409
    approval=client.post(url,json={'reviewer':'Equipo','business_profile_id':'DEMO'},headers=HEADERS)
    assert approval.status_code==200
    assert approval.json()['asset']['approved'] is True
    assert (bank/(response['photo_id']+'.jpg')).read_bytes()==jpeg()

def test_provider_reference_uses_edit(request_data,monkeypatch,tmp_path):
    monkeypatch.setenv('OPENAI_API_KEY','test');monkeypatch.setenv('AG_BOR_IMAGE_MODEL','test');monkeypatch.setenv('AG_BOR_ASSET_DIR',str(tmp_path))
    (tmp_path/'REF.jpg').write_bytes(jpeg())
    request_data['purpose']='real_product'
    request_data['reference']={'id':'REF','product_id':'SHOE','description':'Referencia autorizada','source':'test','approved':True,'synthetic':False,'allow_crop':False,'valid_from':'2026-01-01T00:00:00Z','valid_until':'2030-01-01T00:00:00Z'}
    class Client:
        def __init__(self,**kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self,*args): return None
        async def post(self,url,headers,data,files):
            assert url.endswith('/images/edits')
            assert files['image'][1]==jpeg()
            return SimpleNamespace(raise_for_status=lambda:None,json=lambda:{'data':[{'b64_json':base64.b64encode(jpeg()).decode()}]})
    monkeypatch.setattr('ag_bor.photography.httpx.AsyncClient',Client)
    assert asyncio.run(generate_photo(PhotoRequest.model_validate(request_data)))[1]['reference_sha256']
