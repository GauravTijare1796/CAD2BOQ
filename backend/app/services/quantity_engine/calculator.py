from typing import Dict, Any, Optional, Tuple

class QuantityResult:
    def __init__(self, formula: str, formula_expression: str, 
                 inputs: Dict[str, float], quantity: float, unit: str):
        self.formula = formula
        self.formula_expression = formula_expression
        self.inputs = inputs
        self.quantity = quantity
        self.unit = unit

class QuantityCalculator:
    """Deterministic quantity calculator. No AI. No guessing.
    Every calculation stores its formula, inputs, and result."""
    
    def calculate(self, element_type: str, measurements: Dict[str, Any]) -> Optional[QuantityResult]:
        calculators = {
            'wall': self._calc_wall,
            'door': self._calc_door,
            'window': self._calc_window,
            'room': self._calc_room,
            'dimension': self._calc_dimension,
        }
        
        calc_fn = calculators.get(element_type)
        if calc_fn:
            return calc_fn(measurements)
        return None
    
    def _calc_wall(self, m: Dict) -> QuantityResult:
        length = m.get('length', 0)
        height = m.get('height', 3.0)
        thickness = m.get('thickness', 0.23)
        
        volume = round(length * height * thickness, 4)
        
        return QuantityResult(
            formula="length × height × thickness",
            formula_expression="length * height * thickness",
            inputs={'length': length, 'height': height, 'thickness': thickness},
            quantity=volume,
            unit="m³"
        )
    
    def _calc_door(self, m: Dict) -> QuantityResult:
        count = m.get('count', 1)
        
        return QuantityResult(
            formula="count",
            formula_expression="count",
            inputs={'count': count},
            quantity=float(count),
            unit="nos"
        )
    
    def _calc_window(self, m: Dict) -> QuantityResult:
        count = m.get('count', 1)
        
        return QuantityResult(
            formula="count",
            formula_expression="count",
            inputs={'count': count},
            quantity=float(count),
            unit="nos"
        )
    
    def _calc_room(self, m: Dict) -> QuantityResult:
        area = m.get('area', 0)
        
        return QuantityResult(
            formula="polygon area (Shapely)",
            formula_expression="polygon.area * scale²",
            inputs={'area': area},
            quantity=round(area, 4),
            unit="m²"
        )
    
    def _calc_dimension(self, m: Dict) -> Optional[QuantityResult]:
        value = m.get('value')
        if value is not None:
            return QuantityResult(
                formula="extracted dimension value",
                formula_expression="dimension_value",
                inputs={'value': value},
                quantity=float(value),
                unit=m.get("value_unit", "drawing units")
            )
        return None
