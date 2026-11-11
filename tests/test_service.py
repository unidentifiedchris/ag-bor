import copy
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from ag_bor.app import create_app
from ag_bor.models import InvokeRequest
from ag_bor.composition import compose, ContentError
from ag_bor.renderer import environment

EXAMPLE = json.loads((Path(__file__).parents[1] / "examples/invoke.json").read_text())

@pytest.fixture
def payload():
    return copy.deepcopy(EXAMPLE)

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AG_BOR_API_KEY", "x" * 32)
    monkeypatch.setenv("AG_BOR_PUBLIC_BASE_URL", "https://example.test")
    monkeypatch.setenv("AG_BOR_DATA_DIR", str(tmp_path))
    with TestClient(create_app()) as client:
        yield client

HEADERS = {"Authorization": "Bearer " + "x" * 32}

def test_health(client):
    assert client.get("/health").json()["agent_id"] == "AG-BOR"

def test_unauthorized(client, payload):
    assert client.post("/invoke", json=payload).status_code in (401, 403)

def test_wrong_token(client, payload):
    assert client.post("/invoke", json=payload, headers={"Authorization": "Bearer wrong"}).status_code == 401

@pytest.mark.parametrize("field,value", [("agent_id", "AG-COP"), ("contract_version", "2.0"), ("execution_id", "../x"), ("iteration", -1)])
def test_bad_envelope(client, payload, field, value):
    payload[field] = value
    assert client.post("/invoke", json=payload, headers=HEADERS).status_code == 422

def test_missing_fact(client, payload):
    payload["input"]["brief"]["title_fact_id"] = "absent"
    assert client.post("/invoke", json=payload, headers=HEADERS).json()["status"] == "needs_info"

def test_expired_fact(client, payload):
    payload["input"]["context_pack"]["facts"][0]["valid_until"] = "2026-02-01T00:00:00Z"
    assert client.post("/invoke", json=payload, headers=HEADERS).json()["status"] == "needs_info"

def test_duplicate_fact(client, payload):
    facts = payload["input"]["context_pack"]["facts"]
    facts.append(facts[0])
    assert client.post("/invoke", json=payload, headers=HEADERS).status_code == 422

def test_css_injection(client, payload):
    payload["input"]["context_pack"]["brand"]["accent"] = "url(https://evil.test)"
    assert client.post("/invoke", json=payload, headers=HEADERS).status_code == 422

def test_html_escaped(payload):
    payload["input"]["context_pack"]["facts"][0]["text"] = "<script>alert(1)</script>"
    data, _ = compose(InvokeRequest.model_validate(payload))
    html = environment.get_template("editorial.html").render(**data)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html

def test_long_title(payload):
    payload["input"]["context_pack"]["facts"][0]["text"] = "x" * 101
    with pytest.raises(ContentError):
        compose(InvokeRequest.model_validate(payload))

@pytest.mark.parametrize("template", ["editorial", "statement"])
@pytest.mark.parametrize("format,height", [("1:1", 1080), ("4:5", 1350)])
def test_real_render_and_replay(client, payload, template, format, height):
    from PIL import Image
    from io import BytesIO
    payload["input"]["brief"].update(template=template, format=format)
    first = client.post("/invoke", json=payload, headers=HEADERS).json()
    assert first["status"] == "completed", first
    draft = first["output"]["borrador"]
    asset = client.get(draft["asset_url"].replace("https://example.test", ""))
    image = Image.open(BytesIO(asset.content))
    assert image.size == (1080, height)
    assert image.format == "JPEG"
    payload["sent_at"] = "2026-11-11T13:00:00Z"
    assert client.post("/invoke", json=payload, headers=HEADERS).json() == first

def test_renderer_failure_is_visible(client, payload, monkeypatch):
    async def fail(*args):
        raise RuntimeError("failure")
    monkeypatch.setattr("ag_bor.app.render", fail)
    result = client.post("/invoke", json=payload, headers=HEADERS).json()
    assert result["status"] == "failed"
    assert result["error"]["retryable"] is True
