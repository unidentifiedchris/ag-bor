import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ag_bor.app import create_app

ROOT = Path(__file__).parents[1]
URL = "/orq/" + "b"*40 + "/invoke"


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("AG_BOR_API_KEY", "a"*40)
    monkeypatch.setenv("AG_BOR_ORQ_TOKEN", "b"*40)
    monkeypatch.setenv("AG_BOR_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AG_BOR_PUBLIC_BASE_URL", "https://example.test")
    monkeypatch.setenv("AG_BOR_ASSET_DIR", str(ROOT/"examples/assets"))
    with TestClient(create_app()) as app:
        yield app


@pytest.fixture
def message():
    return json.loads((ROOT/"examples/orq.json").read_text())


def test_n8n(client, message):
    result = client.post(URL, json=message).json()
    assert result["status"] == "completed", result
    draft = result["output"]["borrador"]
    assert client.get(draft["asset_url"]).headers["content-type"] == "image/jpeg"
    message["sent_at"] = "2026-12-14T12:00:00Z"
    assert client.post(URL, json=message).json() == result
    assert client.get("/traces").status_code in (401,403)
    traces = client.get("/traces/"+message["execution_id"], headers={"Authorization":"Bearer "+"a"*40})
    assert traces.json()[0]["response"] == result


def test_flat_correction(client, message):
    data = message["input"]
    for agent in data["contexto_previo"]:
        data["contexto_previo"][agent] = {"status":"ok","data":data["contexto_previo"][agent]}
    data.update(iteration=2, execution_id="EXE-2",business_profile_id=message["business_profile_id"],
                correction_payload={"brief":dict(data["contexto_previo"]["AG-EST"]["data"]["brief"],template="product_frame")})
    result = client.post(URL, json=data).json()
    assert result["status"] == "ok"
    assert result["data"]["borrador"]["concepto"] == "product_frame"


def test_missing_context(client, message):
    message["input"]["contexto_previo"] = {}
    assert client.post(URL, json=message).json()["error"]["code"] == "INVALID_INPUT"
    assert client.post("/orq/incorrect/invoke", json=message).status_code == 404
    assert client.post("/invoke", json=message).status_code in (401,403)
