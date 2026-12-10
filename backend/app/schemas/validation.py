from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LayerRule(BaseModel):
    model_config=ConfigDict(extra='forbid')
    type: Literal['wall','door','window','room','dimension','text','ignore']
    wall_mode: Literal['centerline','double_line']='centerline'

    @model_validator(mode='after')
    def wall_policy_only_for_walls(self):
        if self.type!='wall' and self.wall_mode!='centerline':
            raise ValueError('Double-line policy is only available for wall layers')
        return self


class LayerMappingIn(BaseModel):
    model_config=ConfigDict(extra='forbid')
    layers: dict[str,LayerRule]=Field(default_factory=dict,max_length=500)

    @field_validator('layers')
    @classmethod
    def valid_names(cls,layers):
        if any(not name or len(name)>255 or not name.isprintable() for name in layers):
            raise ValueError('Layer names must be printable and 1–255 characters')
        return layers
