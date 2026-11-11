from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .art_direction import ArtDirection


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Fact(StrictModel):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1, max_length=170)
    source: str = Field(min_length=1)
    valid_from: datetime
    valid_until: datetime

    @model_validator(mode="after")
    def valid_interval(self):
        if not self.valid_from.tzinfo or not self.valid_until.tzinfo:
            raise ValueError("Las vigencias requieren zona horaria")
        if self.valid_until <= self.valid_from:
            raise ValueError("Intervalo de vigencia inválido")
        return self


class Brand(StrictModel):
    name: str = Field(min_length=1, max_length=45)
    background: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    foreground: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    accent: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class Brief(StrictModel):
    title_fact_id: str
    detail_fact_id: str
    format: Literal["4:5", "1:1"]
    template: Literal["editorial", "statement", "product_hero", "product_split", "product_frame", "auto"]
    product_id: str | None = None
    asset_id: str | None = None
    art_direction: ArtDirection | None = None


class Asset(StrictModel):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")
    product_id: str
    description: str = Field(min_length=1, max_length=300)
    source: str = Field(min_length=1)
    approved: bool
    synthetic: bool
    allow_crop: bool
    valid_from: datetime
    valid_until: datetime

    @model_validator(mode="after")
    def validate_dates(self):
        if not self.valid_from.tzinfo or not self.valid_until.tzinfo or self.valid_until <= self.valid_from:
            raise ValueError("Vigencia del activo inválida")
        return self


class Context(StrictModel):
    brand: Brand
    assets: list[Asset] = Field(default_factory=list, max_length=8)
    facts: list[Fact] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_facts(self):
        if len({f.id for f in self.facts}) != len(self.facts):
            raise ValueError("Los identificadores de hechos deben ser únicos")
        if len({a.id for a in self.assets}) != len(self.assets):
            raise ValueError("Los activos deben tener identificadores únicos")
        return self


class DraftInput(StrictModel):
    brief: Brief
    context_pack: Context


class InvokeRequest(StrictModel):
    contract_version: Literal["1.0"]
    execution_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")
    step: int = Field(ge=1)
    iteration: int = Field(ge=0)
    agent_id: Literal["AG-BOR"]
    business_profile_id: str = Field(min_length=1, max_length=80)
    user_request: str = Field(min_length=1, max_length=4000)
    input: DraftInput
    sent_at: datetime
