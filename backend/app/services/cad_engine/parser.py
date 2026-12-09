import math
from ezdxf import bbox
import ezdxf
import os
import json
from typing import Dict, List, Any, Tuple, Optional

class DXFParseResult:
    def __init__(self):
        self.entities: List[Dict[str, Any]] = []
        self.layers: List[str] = []
        self.unit: str = "m"
        self.unit_confident: bool = False
        self.bounds: Dict[str, float] = {}
        self.errors: List[str] = []
        self.metadata: Dict[str, Any] = {}

class DXFParser:
    # Map ezdxf $INSUNITS values to unit strings
    UNIT_MAP = {
        0: ("m", False),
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
            unit_str, confident = self.UNIT_MAP.get(insunits, ("m", False))
            result.unit = unit_str
            result.unit_confident = confident
        except Exception:
            result.unit = "m"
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
            'unit_warning': None if result.unit_confident else 'Drawing units unknown; metres assumed provisionally. Confirm units before final BOQ.',
        }
        
        return result
    
    def _curve_points(self, entity, start, end):
        # Include cardinal extrema and endpoints; samples are display geometry only.
        sweep = (end - start) % 360 or 360
        angles = {start + sweep * i / max(1, math.ceil(sweep / 5)) for i in range(max(1, math.ceil(sweep / 5)) + 1)}
        angles.update(a for a in range(math.floor(start / 90) * 90, math.ceil((start + sweep) / 90) * 90 + 1, 90) if start <= a <= start + sweep)
        c, r = entity.dxf.center, entity.dxf.radius
        return [[round(c.x + r * math.cos(math.radians(a)), 8), round(c.y + r * math.sin(math.radians(a)), 8)] for a in sorted(angles)]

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
                            [round(entity.dxf.start.x, 8), round(entity.dxf.start.y, 8)],
                            [round(entity.dxf.end.x, 8), round(entity.dxf.end.y, 8)]
                        ]
                    }
                }
            
            elif dxftype == 'LWPOLYLINE':
                points = [[round(p[0], 8), round(p[1], 8)] for p in entity.get_points(format='xy')]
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
                points = [[round(v.dxf.location.x, 8), round(v.dxf.location.y, 8)] for v in entity.vertices]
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
                        'points': self._curve_points(entity, 0, 360),
                        'x': round(entity.dxf.center.x, 8),
                        'y': round(entity.dxf.center.y, 8),
                        'radius': round(entity.dxf.radius, 8)
                    }
                }
            
            elif dxftype == 'ARC':
                return {
                    'handle': handle,
                    'type': 'ARC',
                    'layer': layer,
                    'geometry': {
                        'type': 'arc',
                        'points': self._curve_points(entity, entity.dxf.start_angle, entity.dxf.end_angle),
                        'x': round(entity.dxf.center.x, 8),
                        'y': round(entity.dxf.center.y, 8),
                        'radius': round(entity.dxf.radius, 8),
                        'start_angle': round(entity.dxf.start_angle, 8),
                        'end_angle': round(entity.dxf.end_angle, 8)
                    }
                }
            
            elif dxftype == 'INSERT':
                bounds = bbox.extents([entity])
                if not bounds.has_data:
                    raise ValueError('Block has no supported geometry')
                x0, y0 = bounds.extmin.x, bounds.extmin.y
                x1, y1 = bounds.extmax.x, bounds.extmax.y
                children = [self._parse_entity(child) for child in entity.virtual_entities()]
                return {
                    'handle': handle,
                    'type': 'INSERT',
                    'layer': layer,
                    'geometry': {
                        'type': 'block_ref',
                        'points': [[round(x, 8), round(y, 8)] for x, y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]],
                        'children': [child['geometry'] for child in children if child],
                        'block_name': entity.dxf.name,
                        'x': round(entity.dxf.insert.x, 8),
                        'y': round(entity.dxf.insert.y, 8),
                        'x_scale': round(getattr(entity.dxf, 'xscale', 1.0), 8),
                        'y_scale': round(getattr(entity.dxf, 'yscale', 1.0), 8),
                        'rotation': round(getattr(entity.dxf, 'rotation', 0.0), 8)
                    }
                }
            
            elif dxftype in ('TEXT', 'MTEXT'):
                text = ''
                x, y = 0.0, 0.0
                if dxftype == 'TEXT':
                    text = entity.dxf.text if hasattr(entity.dxf, 'text') else ''
                    insert = entity.dxf.insert if hasattr(entity.dxf, 'insert') else None
                    if insert:
                        x, y = round(insert.x, 8), round(insert.y, 8)
                else:
                    text = entity.text if hasattr(entity, 'text') else ''
                    insert = entity.dxf.insert if hasattr(entity.dxf, 'insert') else None
                    if insert:
                        x, y = round(insert.x, 8), round(insert.y, 8)
                return {
                    'handle': handle,
                    'type': dxftype,
                    'layer': layer,
                    'geometry': {
                        'type': 'text',
                        'height': float(entity.dxf.get('height', .0) if dxftype == 'TEXT' else entity.dxf.get('char_height', .0)),
                        'points': [[x, y], [x, y + float(entity.dxf.get('height', .0) if dxftype == 'TEXT' else entity.dxf.get('char_height', .0))]],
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
                    x, y = round(defpoint.x, 8), round(defpoint.y, 8)
                return {
                    'handle': handle,
                    'type': 'DIMENSION',
                    'layer': layer,
                    'geometry': {
                        'type': 'dimension',
                        'angular': (entity.dxf.get('dimtype', 0) & 15) in (2, 5),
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
