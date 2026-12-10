import json
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.models import Element, BOQItem, QuantityCalculation, Drawing

# Deterministic BOQ rules — these map element types to BOQ line items
# In V2 this would be loaded from a user-configurable rules table
DEFAULT_BOQ_RULES = [
    {
        "sr_no": 1,
        "element_type": "wall",
        "description": "Brick Wall Construction (230mm thick) in cement mortar 1:6",
        "unit": "m³",
        "aggregation": "sum",  # Sum all wall volumes
        "rate": None,  # Placeholder — rates are V2
    },
    {
        "sr_no": 2,
        "element_type": "door",
        "description": "Providing and fixing flush door shutter (35mm thick) with hardware",
        "unit": "nos",
        "aggregation": "sum",
        "rate": None,
    },
    {
        "sr_no": 3,
        "element_type": "window",
        "description": "Providing and fixing aluminium sliding window with glass",
        "unit": "nos",
        "aggregation": "sum",
        "rate": None,
    },
    {
        "sr_no": 4,
        "element_type": "room",
        "description": "Flooring with vitrified tiles (600×600mm) including base",
        "unit": "m²",
        "aggregation": "sum",
        "rate": None,
    },
]

class BOQGenerator:
    def __init__(self, rules: List[Dict] = None):
        self.rules = rules or DEFAULT_BOQ_RULES
    
    def generate(self, drawing_id: int, elements: List[Element], 
                 db: Session, *, commit: bool = True) -> List[BOQItem]:
        """Generate BOQ items from verified elements using deterministic rules."""
        # Clear existing BOQ items for this drawing
        db.query(BOQItem).filter(BOQItem.drawing_id == drawing_id).delete()
        
        boq_items = []
        
        for rule in self.rules:
            elem_type = rule['element_type']
            matching = [e for e in elements if e.type == elem_type 
                       and e.verification_status in ('verified', 'modified')]
            
            if not matching:
                continue
            
            # Aggregate quantities
            total_qty = 0
            source_ids = []
            formula_parts = []
            
            for elem in matching:
                if elem.quantity_calc:
                    total_qty += elem.quantity_calc.quantity
                    formula_parts.append(f"{elem.element_id}: {elem.quantity_calc.quantity}")
                source_ids.append(elem.element_id)
            
            total_qty = round(total_qty, 4)
            
            formula_desc = f"Sum of {len(matching)} {elem_type}(s): " + " + ".join(
                [f"{e.quantity_calc.quantity}" for e in matching if e.quantity_calc]
            )
            
            boq_item = BOQItem(
                drawing_id=drawing_id,
                sr_no=rule['sr_no'],
                description=rule['description'],
                unit=rule['unit'],
                quantity=total_qty,
                element_type=elem_type,
                formula=formula_desc,
                source_element_ids=json.dumps(source_ids),
                rate=rule.get('rate'),
                amount=round(total_qty * rule['rate'], 2) if rule.get('rate') else None,
            )
            
            db.add(boq_item)
            boq_items.append(boq_item)
        
        drawing = db.get(Drawing, drawing_id)
        drawing.boq_stale = False
        if commit:
            db.commit()
        else:
            db.flush()
        return boq_items
