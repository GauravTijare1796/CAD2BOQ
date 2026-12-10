from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Any, Dict
from datetime import datetime

# Drawing schemas
class DrawingOut(BaseModel):
    viewer_preferences: Dict[str, Any] = {}
    unit_source: str = "assumed (default)"
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    filename: str
    status: str
    file_size: int
    unit: str
    unit_confident: bool
    total_elements: int
    verified_elements: int
    boq_stale: bool
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None

class DrawingListOut(BaseModel):
    drawings: List[DrawingOut]
    total: int

# Element schemas
class MeasurementsOut(BaseModel):
    length: Optional[float] = None
    thickness: Optional[float] = None
    height: Optional[float] = None
    area: Optional[float] = None
    perimeter: Optional[float] = None
    count: Optional[int] = None

class ElementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    element_id: str
    drawing_id: int
    type: str
    source_entity_id: Optional[str] = None
    source_entity_type: Optional[str] = None
    layer: Optional[str] = None
    detection_method: str
    confidence: float
    geometry: Dict[str, Any] = {}
    properties: Dict[str, Any] = {}
    measurements: Dict[str, Any] = {}
    verification_status: str
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    created_at: datetime

class ElementListOut(BaseModel):
    elements: List[ElementOut]
    total: int
    verified: int
    pending: int
    rejected: int

class ElementUpdate(BaseModel):
    measurements: Optional[Dict[str, Any]] = None
    type: Optional[str] = None
    layer: Optional[str] = None
    performed_by: str = "demo_user"

class VerifyRequest(BaseModel):
    verified_by: str = "demo_user"

class RejectRequest(BaseModel):
    reason: str
    rejected_by: str = "demo_user"

# Quantity / Traceability schemas
class QuantityCalcOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    formula: str
    formula_expression: str
    inputs: Dict[str, Any] = {}
    quantity: float
    unit: str

class TraceabilityItem(BaseModel):
    properties: Dict[str, Any] = {}
    element_id: str
    element_type: str
    source_entity_id: Optional[str] = None
    source_entity_type: Optional[str] = None
    layer: Optional[str] = None
    detection_method: str
    confidence: float
    measurements: Dict[str, Any] = {}
    verification_status: str
    formula: Optional[str] = None
    formula_expression: Optional[str] = None
    inputs: Dict[str, Any] = {}
    quantity: Optional[float] = None
    unit: Optional[str] = None
    boq_item_sr_no: Optional[int] = None
    boq_description: Optional[str] = None

class TraceabilityOut(BaseModel):
    drawing_id: int
    drawing_name: str
    items: List[TraceabilityItem]
    total: int

# BOQ schemas
class BOQItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sr_no: int
    description: str
    unit: str
    quantity: float
    element_type: str
    formula: Optional[str] = None
    source_element_ids: List[str] = []
    rate: Optional[float] = None
    amount: Optional[float] = None

    @classmethod
    def model_validate(cls, obj, *args, **kwargs):
        # Parse source_element_ids from JSON string if needed
        if hasattr(obj, 'source_element_ids') and isinstance(obj.source_element_ids, str):
            import json as _json
            try:
                obj.source_element_ids = _json.loads(obj.source_element_ids)
            except Exception:
                obj.source_element_ids = []
        return super().model_validate(obj, *args, **kwargs)

class BOQOut(BaseModel):
    drawing_id: int
    drawing_name: str
    items: List[BOQItemOut]
    total_items: int
    all_verified: bool
    verified_count: int
    total_elements: int
    boq_stale: bool

class DrawingUpdate(BaseModel):
    name: str

class MessageOut(BaseModel):
    message: str
    detail: Optional[str] = None

class UnitSelection(BaseModel):
    unit: Literal['mm', 'cm', 'm', 'ft']


class ViewerPreferences(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    theme: Literal['light', 'dark'] = 'light'
    labels: Literal['selected', 'all', 'none'] = 'selected'
    showGrid: bool = True
    showCadText: bool = False
    zoom: float = Field(default=1, ge=.2, le=8)
    panX: float = 0
    panY: float = 0
