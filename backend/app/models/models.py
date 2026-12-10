import json
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
import enum
from app.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class DrawingStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    ERROR = "error"

class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    MODIFIED = "modified"

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    is_demo = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=utcnow)

class Drawing(Base):
    __tablename__ = "drawings"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=True, index=True)
    is_demo_sample = Column(Boolean, nullable=False, default=False, server_default="0")
    name = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(512), nullable=False)
    status = Column(String(50), default=DrawingStatus.UPLOADED.value)
    file_size = Column(Integer, default=0)
    unit = Column(String(20), default="mm")
    unit_confident = Column(Boolean, default=False)
    unit_override = Column(String(20), nullable=True)
    viewer_preferences_json = Column(Text, nullable=True)
    layer_mapping_json = Column(Text, nullable=True)
    cleanup_report_json = Column(Text, nullable=True)
    validation_stale = Column(Boolean, nullable=False, default=True, server_default='1')
    boq_config_json = Column(Text, nullable=True)
    current_boq_version_id = Column(Integer, nullable=True)
    total_elements = Column(Integer, default=0)
    verified_elements = Column(Integer, default=0)
    boq_stale = Column(Boolean, nullable=False, default=True, server_default="1")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    error_message = Column(Text, nullable=True)
    elements = relationship("Element", back_populates="drawing", cascade="all, delete-orphan")
    boq_items = relationship("BOQItem", back_populates="drawing", cascade="all, delete-orphan")
    boq_versions = relationship("BOQVersion", cascade="all, delete-orphan")
    validation_flags = relationship("ValidationFlag", cascade="all, delete-orphan")

    @property
    def viewer_preferences(self):
        return json.loads(self.viewer_preferences_json) if self.viewer_preferences_json else {}

    @property
    def unit_source(self):
        return 'user-entered' if self.unit_override else ('extracted' if self.unit_confident else 'assumed (default)')

class Element(Base):
    __tablename__ = "elements"
    id = Column(Integer, primary_key=True, index=True)
    element_id = Column(String(50), nullable=False)  # e.g. WALL-001
    drawing_id = Column(Integer, ForeignKey("drawings.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)  # wall, door, window, room, dimension
    source_entity_id = Column(String(100), nullable=True)  # DXF handle
    source_entity_type = Column(String(50), nullable=True)  # LINE, INSERT, LWPOLYLINE etc
    layer = Column(String(255), nullable=True)
    detection_method = Column(String(50), default="rule_based")
    confidence = Column(Float, default=1.0)
    geometry_json = Column(Text, nullable=True)  # JSON string of geometry data
    properties_json = Column(Text, nullable=True)  # JSON string of element-specific properties
    measurements_json = Column(Text, nullable=True)  # JSON: {length, thickness, height, area}
    verification_status = Column(String(50), default=VerificationStatus.PENDING.value)
    verified_by = Column(String(100), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    drawing = relationship("Drawing", back_populates="elements")
    quantity_calc = relationship("QuantityCalculation", back_populates="element", uselist=False, cascade="all, delete-orphan")

    @property
    def geometry(self):
        return json.loads(self.geometry_json) if self.geometry_json else {}
    
    @property
    def measurements(self):
        return json.loads(self.measurements_json) if self.measurements_json else {}
    
    @property
    def properties(self):
        return json.loads(self.properties_json) if self.properties_json else {}

class QuantityCalculation(Base):
    __tablename__ = "quantity_calculations"
    id = Column(Integer, primary_key=True, index=True)
    element_id = Column(Integer, ForeignKey("elements.id", ondelete="CASCADE"), nullable=False, unique=True)
    formula = Column(String(255), nullable=False)  # e.g. "length × height × thickness"
    formula_expression = Column(String(255), nullable=False)  # e.g. "length * height * thickness"
    inputs_json = Column(Text, nullable=False)  # JSON: {length: 4.5, height: 3.0, thickness: 0.23}
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)  # m3, m2, nos
    created_at = Column(DateTime, default=utcnow)
    element = relationship("Element", back_populates="quantity_calc")

class BOQItem(Base):
    __tablename__ = "boq_items"
    id = Column(Integer, primary_key=True, index=True)
    drawing_id = Column(Integer, ForeignKey("drawings.id", ondelete="CASCADE"), nullable=False)
    sr_no = Column(Integer, nullable=False)
    description = Column(String(512), nullable=False)
    unit = Column(String(20), nullable=False)
    quantity = Column(Float, nullable=False)
    element_type = Column(String(50), nullable=False)  # wall, door, window, room
    formula = Column(String(255), nullable=True)
    source_element_ids = Column(Text, nullable=True)  # JSON array of element IDs
    rate = Column(Float, nullable=True)  # placeholder for future
    amount = Column(Float, nullable=True)  # placeholder for future
    category = Column(String(80), nullable=True)
    rule_id = Column(Integer, ForeignKey('boq_rules.id'), nullable=True)
    calc_status = Column(String(40), nullable=False, default='calculated', server_default='calculated')
    trace_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    drawing = relationship("Drawing", back_populates="boq_items")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    drawing_id = Column(Integer, ForeignKey("drawings.id", ondelete="CASCADE"), nullable=True)
    element_id = Column(Integer, nullable=True)
    action = Column(String(100), nullable=False)
    details_json = Column(Text, nullable=True)
    user = Column(String(100), default="demo_user")
    timestamp = Column(DateTime, default=utcnow)


class ValidationFlag(Base):
    __tablename__ = 'validation_flags'
    id = Column(Integer, primary_key=True)
    drawing_id = Column(Integer, ForeignKey('drawings.id',ondelete='CASCADE'), nullable=False, index=True)
    element_id = Column(String(50), nullable=True)
    code = Column(String(64), nullable=False)
    severity = Column(String(16), nullable=False)
    message = Column(Text, nullable=False)
    details_json = Column(Text, nullable=False, default='{}')
    created_at = Column(DateTime, default=utcnow)


class BOQTemplate(Base):
    __tablename__ = 'boq_templates'
    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    name = Column(String(120), nullable=False)
    source = Column(String(255), nullable=False)
    source_date = Column(String(10), nullable=False)
    rules = relationship('BOQRule', cascade='all, delete-orphan', order_by='BOQRule.id')


class BOQRule(Base):
    __tablename__ = 'boq_rules'
    id = Column(Integer, primary_key=True)
    template_id = Column(Integer, ForeignKey('boq_templates.id'), nullable=False)
    key = Column(String(40), nullable=False)
    element_type = Column(String(20), nullable=False)
    description = Column(String(512), nullable=False)
    formula = Column(String(255), nullable=False)
    unit = Column(String(20), nullable=False)
    category = Column(String(80), nullable=False)
    rate = Column(String(40), nullable=False)


class BOQVersion(Base):
    __tablename__ = 'boq_versions'
    id = Column(Integer, primary_key=True)
    drawing_id = Column(Integer, ForeignKey('drawings.id', ondelete='CASCADE'), nullable=False, index=True)
    created_by = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    snapshot_json = Column(Text, nullable=False)


from sqlalchemy import event
from sqlalchemy import DDL
from app.models.snapshot_guard import IMMUTABLE_VERSION_SQL

event.listen(BOQVersion.__table__, 'after_create',
             DDL(IMMUTABLE_VERSION_SQL).execute_if(dialect='sqlite'))


@event.listens_for(BOQVersion, 'before_update')
def prevent_snapshot_update(mapper, connection, target):
    raise ValueError('BOQVersion snapshots are immutable')
