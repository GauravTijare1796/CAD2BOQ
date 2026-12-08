import ezdxf
import os
import json
from typing import Dict, List, Any, Tuple, Optional

class DXFParseResult:
    def __init__(self):
        self.entities: List[Dict[str, Any]] = []
        self.layers: List[str] = []
        self.unit: str = "mm"
        self.unit_confident: bool = False
        self.bounds: Dict[str, float] = {}
        self.errors: List[str] = []
        self.metadata: Dict[str, Any] = {}

class DXFParser:
    # Map ezdxf $INSUNITS values to unit strings
    UNIT_MAP = {
        0: ("unitless", False),
        1: ("in", True),
        2: ("ft", True),
        3: ("mi", True),
        4: ("mm", True),
        5: ("cm", True),
        6: ("m", True),
    }
    
    def parse(self, filepath: str) -> DXFParseResult:
        result = DXFParseResult()
        
        if not os.path.exists(filepath):
            result.errors.append(f"File not found: {filepath}")
            return result
        
        try:
            doc = ezdxf.readfile(filepath)
        except Exception as e:
            result.errors.append(f"Failed to parse DXF file: {str(e)}")
            return result
        
        # Extract units from header
        try:
            insunits = doc.header.get('$INSUNITS', 0)
            unit_str, confident = self.UNIT_MAP.get(insunits, ("mm", False))
            result.unit = unit_str
            result.unit_confident = confident
        except Exception:
            result.unit = "mm"
            result.unit_confident = False
        
        # Extract layers
        result.layers = [layer.dxf.name for layer in doc.layers]
        
        # Extract all entities from modelspace
        msp = doc.modelspace()
        
        min_x, min_y = float('inf'), float('inf')
        max_x, max_y = float('-inf'), float('-inf')
        
        for entity in msp:
            parsed = self._parse_entity(entity)
            if parsed:
                result.entities.append(parsed)
                # Update bounds
                geo = parsed.get('geometry', {})
                points = geo.get('points', [])
                if isinstance(points, list):
                    for p in points:
                        if isinstance(p, (list, tuple)) and len(p) >= 2:
                            min_x = min(min_x, p[0])
                            min_y = min(min_y, p[1])
                            max_x = max(max_x, p[0])
                            max_y = max(max_y, p[1])
                # Also check single point entities
                if 'x' in geo and 'y' in geo:
                    min_x = min(min_x, geo['x'])
                    min_y = min(min_y, geo['y'])
                    max_x = max(max_x, geo['x'])
                    max_y = max(max_y, geo['y'])
        
        if min_x != float('inf'):
            result.bounds = {
                'min_x': min_x, 'min_y': min_y,
                'max_x': max_x, 'max_y': max_y,
                'width': max_x - min_x, 'height': max_y - min_y
            }
        
        result.metadata = {
            'total_entities': len(result.entities),
            'total_layers': len(result.layers),
            'layer_names': result.layers,
        }
        
        return result
    
    def _parse_entity(self, entity) -> Optional[Dict[str, Any]]:
        dxftype = entity.dxftype()
        handle = entity.dxf.handle if hasattr(entity.dxf, 'handle') else str(id(entity))
        layer = entity.dxf.layer if hasattr(entity.dxf, 'layer') else "0"
        
        try:
            if dxftype == 'LINE':
                return {
                    'handle': handle,
                    'type': 'LINE',
                    'layer': layer,
                    'geometry': {
                        'type': 'line',
                        'points': [
                            [round(entity.dxf.start.x, 4), round(entity.dxf.start.y, 4)],
                            [round(entity.dxf.end.x, 4), round(entity.dxf.end.y, 4)]
                        ]
                    }
                }
            
            elif dxftype == 'LWPOLYLINE':
                points = [[round(p[0], 4), round(p[1], 4)] for p in entity.get_points(format='xy')]
                is_closed = entity.closed
                return {
                    'handle': handle,
                    'type': 'LWPOLYLINE',
                    'layer': layer,
                    'geometry': {
                        'type': 'polyline',
                        'points': points,
                        'is_closed': is_closed
                    }
                }
            
            elif dxftype == 'POLYLINE':
                points = [[round(v.dxf.location.x, 4), round(v.dxf.location.y, 4)] for v in entity.vertices]
                is_closed = entity.is_closed
                return {
                    'handle': handle,
                    'type': 'POLYLINE',
                    'layer': layer,
                    'geometry': {
                        'type': 'polyline',
                        'points': points,
                        'is_closed': is_closed
                    }
                }
            
            elif dxftype == 'CIRCLE':
                return {
                    'handle': handle,
                    'type': 'CIRCLE',
                    'layer': layer,
                    'geometry': {
                        'type': 'circle',
                        'x': round(entity.dxf.center.x, 4),
                        'y': round(entity.dxf.center.y, 4),
                        'radius': round(entity.dxf.radius, 4)
                    }
                }
            
            elif dxftype == 'ARC':
                return {
                    'handle': handle,
                    'type': 'ARC',
                    'layer': layer,
                    'geometry': {
                        'type': 'arc',
                        'x': round(entity.dxf.center.x, 4),
                        'y': round(entity.dxf.center.y, 4),
                        'radius': round(entity.dxf.radius, 4),
                        'start_angle': round(entity.dxf.start_angle, 4),
                        'end_angle': round(entity.dxf.end_angle, 4)
                    }
                }
            
            elif dxftype == 'INSERT':
                return {
                    'handle': handle,
                    'type': 'INSERT',
                    'layer': layer,
                    'geometry': {
                        'type': 'block_ref',
                        'block_name': entity.dxf.name,
                        'x': round(entity.dxf.insert.x, 4),
                        'y': round(entity.dxf.insert.y, 4),
                        'x_scale': round(getattr(entity.dxf, 'xscale', 1.0), 4),
                        'y_scale': round(getattr(entity.dxf, 'yscale', 1.0), 4),
                        'rotation': round(getattr(entity.dxf, 'rotation', 0.0), 4)
                    }
                }
            
            elif dxftype in ('TEXT', 'MTEXT'):
                text = ''
                x, y = 0.0, 0.0
                if dxftype == 'TEXT':
                    text = entity.dxf.text if hasattr(entity.dxf, 'text') else ''
                    insert = entity.dxf.insert if hasattr(entity.dxf, 'insert') else None
                    if insert:
                        x, y = round(insert.x, 4), round(insert.y, 4)
                else:
                    text = entity.text if hasattr(entity, 'text') else ''
                    insert = entity.dxf.insert if hasattr(entity.dxf, 'insert') else None
                    if insert:
                        x, y = round(insert.x, 4), round(insert.y, 4)
                return {
                    'handle': handle,
                    'type': dxftype,
                    'layer': layer,
                    'geometry': {
                        'type': 'text',
                        'x': x,
                        'y': y,
                        'text': text
                    }
                }
            
            elif dxftype == 'DIMENSION':
                text = ''
                if hasattr(entity.dxf, 'text'):
                    text = entity.dxf.text
                # Try to get actual measurement
                try:
                    actual = entity.dxf.actual_measurement if hasattr(entity.dxf, 'actual_measurement') else None
                except:
                    actual = None
                defpoint = entity.dxf.defpoint if hasattr(entity.dxf, 'defpoint') else None
                x, y = 0, 0
                if defpoint:
                    x, y = round(defpoint.x, 4), round(defpoint.y, 4)
                return {
                    'handle': handle,
                    'type': 'DIMENSION',
                    'layer': layer,
                    'geometry': {
                        'type': 'dimension',
                        'x': x,
                        'y': y,
                        'text': text,
                        'actual_measurement': actual
                    }
                }
            
            elif dxftype == 'HATCH':
                return {
                    'handle': handle,
                    'type': 'HATCH',
                    'layer': layer,
                    'geometry': {
                        'type': 'hatch',
                    }
                }
            
            # Skip unsupported entity types silently
            return None
        
        except Exception as e:
            return None
