from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class RuleIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str = Field(pattern=r'^[a-z][a-z0-9_-]{0,39}$')
    element_type: Literal['wall', 'room', 'door', 'window']
    description: str = Field(min_length=1, max_length=512)
    formula: str = Field(min_length=1, max_length=255)
    unit: Literal['m', 'm2', 'm3', 'nos']
    category: str = Field(min_length=1, max_length=80)
    rate: str = '0'


class TemplateIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str = Field(min_length=1, max_length=120)
    source: str = Field(default='User-entered; not a certified schedule', min_length=1, max_length=255)
    source_date: str = Field(default='2026-12-10', pattern=r'^\d{4}-\d{2}-\d{2}$')
    rules: list[RuleIn] = Field(min_length=1, max_length=40)


class ManualIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    description: str = Field(min_length=1, max_length=512)
    category: str = Field(default='Manual', min_length=1, max_length=80)
    unit: Literal['m', 'm2', 'm3', 'nos', 'item']
    quantity: str
    rate: str


class ConfigIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    template_id: int | None = None
    opening_map: dict[str, str] = Field(default_factory=dict, max_length=5000)
    rates: dict[str, str] = Field(default_factory=dict, max_length=40)
    manual_items: list[ManualIn] = Field(default_factory=list, max_length=100)
    contingency_percent: str = '0'


class VersionViewIn(BaseModel):
    model_config = ConfigDict(extra='forbid')
    selected_version_id: int | None = None
    compare_version_id: int | None = None
