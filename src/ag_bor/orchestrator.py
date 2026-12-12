import json
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, ValidationError
from .models import InvokeRequest


class Pipeline(BaseModel):
    parsed_request: dict
    contexto_previo: dict
    correction_payload: dict | list | str | None


class FlatRequest(Pipeline):
    execution_id: str
    business_profile_id: str
    iteration: int = Field(ge=1)


class WorkflowRequest(BaseModel):
    contract_version: Literal["1.0"]
    execution_id: str
    business_profile_id: str
    iteration: int = Field(ge=1)
    step: Literal[4]
    agent_id: Literal["AG-BOR"]
    user_request: str
    sent_at: datetime
    input: Pipeline


def component(previous, agent, field):
    obj = previous.get(agent)
    if not isinstance(obj, dict):
        raise ValueError(f"Falta {agent} en contexto_previo")
    if obj.get("status") not in (None, "ok", "completed"):
        raise ValueError(f"{agent} no terminó correctamente")
    data = obj.get("output", obj.get("data", obj))
    if not isinstance(data, dict):
        raise ValueError(f"Salida inválida de {agent}")
    return data.get(field, data)


def normalize(message):
    flat = isinstance(message, FlatRequest)
    pipeline = message if flat else message.input
    parsed = pipeline.parsed_request
    if parsed.get("business_profile_id") not in (None, message.business_profile_id):
        raise ValueError("El perfil de la solicitud no coincide")
    previous = pipeline.contexto_previo
    brief = component(previous, "AG-EST", "brief")
    context = component(previous, "AG-CTX", "context_pack")
    correction = pipeline.correction_payload
    if correction and message.iteration == 1:
        raise ValueError("Una corrección requiere una nueva iteración")
    if correction and isinstance(correction, dict) and "brief" in correction:
        brief = correction["brief"]
    elif correction and isinstance(brief, dict) and brief.get("template") != "auto":
        raise ValueError("La corrección manual requiere un brief actualizado en correction_payload.brief")
    text = json.dumps(parsed, ensure_ascii=False, sort_keys=True) if flat else message.user_request
    if correction:
        text += "\nCorrección de AG-AUD: " + json.dumps(correction, ensure_ascii=False, sort_keys=True)
    try:
        return InvokeRequest(
            contract_version="1.0", execution_id=message.execution_id,
            business_profile_id=message.business_profile_id, iteration=message.iteration,
            step=4, agent_id="AG-BOR", user_request=text,
            sent_at=datetime.now(timezone.utc) if flat else message.sent_at,
            input={"brief": brief, "context_pack": context},
        )
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, e["loc"])) for e in exc.errors()[:5])
        raise ValueError(f"Revisar campos de AG-EST y AG-CTX o del sobre: {fields}") from exc


def encode(message, result):
    if isinstance(message, WorkflowRequest):
        return result
    if result["status"] != "completed":
        return {"status": "error", "message": result["error"]["message"]}
    return {"status": "ok", "data": result["output"], **{
        key: result[key] for key in ("agent_id", "execution_id", "data_sources", "warnings")
    }}
