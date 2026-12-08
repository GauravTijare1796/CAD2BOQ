import math
import json
from typing import List, Dict, Any, Tuple, Optional
from shapely.geometry import LineString, Polygon, Point, MultiPoint
from app.config import settings

class DetectedElement:
    def __init__(self, element_id: str, elem_type: str, source_entity_id: str,
                 source_entity_type: str, layer: str, geometry: Dict,
                 measurements: Dict, confidence: float = 1.0,
                 properties: Dict = None):
        self.element_id = element_id
        self.type = elem_type
        self.source_entity_id = source_entity_id
        self.source_entity_type = source_entity_type
        self.layer = layer
        self.geometry = geometry
        self.measurements = measurements
        self.detection_method = "rule_based"
        self.confidence = confidence
        self.properties = properties or {}

class ElementDetector:
    # Layer name patterns for detection
    WALL_PATTERNS = ['WALL', 'WALLS', 'A-WALL', 'ARCH-WALL', 'A-WALLS', 'S-WALL']
    DOOR_PATTERNS = ['DOOR', 'DOORS', 'A-DOOR', 'ARCH-DOOR', 'A-DOORS']
    WINDOW_PATTERNS = ['WINDOW', 'WIN', 'A-WINDOW', 'WINDOWS', 'A-GLAZ', 'A-WIN']
    ROOM_PATTERNS = ['ROOM', 'ROOMS', 'A-ROOM', 'AREA', 'SPACE', 'A-AREA']
    DIM_PATTERNS = ['DIM', 'DIMENSION', 'DIMENSIONS', 'ANNO-DIM', 'A-ANNO-DIM', 'ANNO']
    TEXT_PATTERNS = ['TEXT', 'ANNOTATION', 'NOTE', 'NOTES', 'A-ANNO', 'LABEL']
    
    def __init__(self):
        self.wall_count = 0
        self.door_count = 0
        self.window_count = 0
        self.room_count = 0
        self.dim_count = 0
    
    def detect_all(self, entities: List[Dict[str, Any]], unit: str = "mm") -> List[DetectedElement]:
        """Run all detection rules on parsed entities."""
        self.wall_count = 0
        self.door_count = 0
        self.window_count = 0
        self.room_count = 0
        self.dim_count = 0
        
        elements = []
        wall_lines = []  # Collect wall lines for room detection
        
        scale = self._get_scale_factor(unit)
        
        for entity in entities:
            layer = entity.get('layer', '').upper()
            etype = entity.get('type', '')
            geo = entity.get('geometry', {})
            handle = entity.get('handle', '')
            
            # Wall detection
            if self._matches_patterns(layer, self.WALL_PATTERNS):
                if etype in ('LINE', 'LWPOLYLINE', 'POLYLINE'):
                    wall_elem = self._detect_wall(entity, scale)
                    if wall_elem:
                        elements.append(wall_elem)
                        wall_lines.append(entity)
            
            # Door detection  
            elif self._matches_patterns(layer, self.DOOR_PATTERNS):
                door_elem = self._detect_door(entity, scale)
                if door_elem:
                    elements.append(door_elem)
            
            # Window detection
            elif self._matches_patterns(layer, self.WINDOW_PATTERNS):
                win_elem = self._detect_window(entity, scale)
                if win_elem:
                    elements.append(win_elem)
            
            # Room detection
            elif self._matches_patterns(layer, self.ROOM_PATTERNS):
                if geo.get('is_closed') or etype == 'HATCH':
                    room_elem = self._detect_room_from_entity(entity, scale)
                    if room_elem:
                        elements.append(room_elem)
            
            # Dimension detection
            elif self._matches_patterns(layer, self.DIM_PATTERNS) or etype == 'DIMENSION':
                dim_elem = self._detect_dimension(entity)
                if dim_elem:
                    elements.append(dim_elem)
            
            # Text detection
            elif etype in ('TEXT', 'MTEXT') or self._matches_patterns(layer, self.TEXT_PATTERNS):
                dim_elem = self._detect_dimension(entity)
                if dim_elem:
                    elements.append(dim_elem)
        
        # Try to detect rooms from wall geometry if no rooms found yet
        room_elements = [e for e in elements if e.type == 'room']
        if not room_elements and wall_lines:
            rooms = self._detect_rooms_from_walls(wall_lines, scale)
            elements.extend(rooms)
        
        return elements
    
    def _matches_patterns(self, layer: str, patterns: List[str]) -> bool:
        layer_upper = layer.upper()
        for pattern in patterns:
            if pattern in layer_upper:
                return True
        return False
    
    def _get_scale_factor(self, unit: str) -> float:
        # Convert to meters
        scales = {
            'mm': 0.001,
            'cm': 0.01,
            'm': 1.0,
            'in': 0.0254,
            'ft': 0.3048,
            'unitless': 0.001,  # Assume mm
        }
        return scales.get(unit, 0.001)
    
    def _detect_wall(self, entity: Dict, scale: float) -> Optional[DetectedElement]:
        geo = entity.get('geometry', {})
        points = geo.get('points', [])
        handle = entity.get('handle', '')
        etype = entity.get('type', '')
        layer = entity.get('layer', '')
        
        if not points or len(points) < 2:
            return None
        
        # Calculate length from points
        total_length = 0
        for i in range(len(points) - 1):
            dx = points[i+1][0] - points[i][0]
            dy = points[i+1][1] - points[i][1]
            total_length += math.sqrt(dx*dx + dy*dy)
        
        length_m = round(total_length * scale, 4)
        
        if length_m < 0.1:  # Skip tiny segments
            return None
        
        self.wall_count += 1
        height = settings.DEFAULT_WALL_HEIGHT
        thickness = settings.DEFAULT_WALL_THICKNESS
        
        return DetectedElement(
            element_id=f"WALL-{self.wall_count:03d}",
            elem_type="wall",
            source_entity_id=handle,
            source_entity_type=etype,
            layer=layer,
            geometry=geo,
            measurements={
                'length': length_m,
                'height': height,
                'thickness': thickness,
            },
            confidence=0.95,
            properties={'original_length_units': total_length, 'unit_scale': scale}
        )
    
    def _detect_door(self, entity: Dict, scale: float) -> Optional[DetectedElement]:
        handle = entity.get('handle', '')
        etype = entity.get('type', '')
        layer = entity.get('layer', '')
        geo = entity.get('geometry', {})
        
        self.door_count += 1
        
        # Try to extract width from geometry
        width = 0.9  # Default 900mm door
        height = 2.1  # Default 2100mm door
        
        if geo.get('type') == 'block_ref':
            x_scale = geo.get('x_scale', 1.0)
            if x_scale != 1.0:
                width = round(abs(x_scale) * scale, 4) if abs(x_scale) > 10 else width
        elif 'points' in geo:
            points = geo['points']
            if len(points) >= 2:
                dx = points[-1][0] - points[0][0]
                dy = points[-1][1] - points[0][1]
                w = math.sqrt(dx*dx + dy*dy) * scale
                if 0.5 <= w <= 3.0:
                    width = round(w, 4)
        
        return DetectedElement(
            element_id=f"DOOR-{self.door_count:03d}",
            elem_type="door",
            source_entity_id=handle,
            source_entity_type=etype,
            layer=layer,
            geometry=geo,
            measurements={
                'width': width,
                'height': height,
                'count': 1,
            },
            confidence=0.90,
            properties={}
        )
    
    def _detect_window(self, entity: Dict, scale: float) -> Optional[DetectedElement]:
        handle = entity.get('handle', '')
        etype = entity.get('type', '')
        layer = entity.get('layer', '')
        geo = entity.get('geometry', {})
        
        self.window_count += 1
        
        width = 1.2  # Default 1200mm window
        height = 1.2  # Default 1200mm window
        sill_height = 0.9  # Default 900mm sill
        
        if 'points' in geo:
            points = geo['points']
            if len(points) >= 2:
                dx = points[-1][0] - points[0][0]
                dy = points[-1][1] - points[0][1]
                w = math.sqrt(dx*dx + dy*dy) * scale
                if 0.3 <= w <= 5.0:
                    width = round(w, 4)
        
        return DetectedElement(
            element_id=f"WIN-{self.window_count:03d}",
            elem_type="window",
            source_entity_id=handle,
            source_entity_type=etype,
            layer=layer,
            geometry=geo,
            measurements={
                'width': width,
                'height': height,
                'sill_height': sill_height,
                'count': 1,
            },
            confidence=0.90,
            properties={}
        )
    
    def _detect_room_from_entity(self, entity: Dict, scale: float) -> Optional[DetectedElement]:
        geo = entity.get('geometry', {})
        handle = entity.get('handle', '')
        etype = entity.get('type', '')
        layer = entity.get('layer', '')
        points = geo.get('points', [])
        
        if not points or len(points) < 3:
            return None
        
        try:
            coords = [(p[0], p[1]) for p in points]
            if coords[0] != coords[-1]:
                coords.append(coords[0])
            polygon = Polygon(coords)
            if not polygon.is_valid or polygon.area < 1:
                return None
            
            area_m2 = round(polygon.area * scale * scale, 4)
            perimeter_m = round(polygon.length * scale, 4)
            
            if area_m2 < 0.5:  # Skip tiny areas
                return None
            
            self.room_count += 1
            
            return DetectedElement(
                element_id=f"ROOM-{self.room_count:03d}",
                elem_type="room",
                source_entity_id=handle,
                source_entity_type=etype,
                layer=layer,
                geometry={
                    'type': 'polygon',
                    'points': [[round(c[0], 4), round(c[1], 4)] for c in coords],
                    'centroid': [round(polygon.centroid.x, 4), round(polygon.centroid.y, 4)]
                },
                measurements={
                    'area': area_m2,
                    'perimeter': perimeter_m,
                },
                confidence=0.85,
                properties={'vertex_count': len(points)}
            )
        except Exception:
            return None
    
    def _detect_rooms_from_walls(self, wall_entities: List[Dict], scale: float) -> List[DetectedElement]:
        """Try to detect rooms by finding closed polygons formed by wall lines."""
        from shapely.ops import polygonize, unary_union
        
        lines = []
        for entity in wall_entities:
            geo = entity.get('geometry', {})
            points = geo.get('points', [])
            if len(points) >= 2:
                try:
                    ls = LineString([(p[0], p[1]) for p in points])
                    if ls.is_valid and ls.length > 0:
                        lines.append(ls)
                except:
                    pass
        
        if not lines:
            return []
        
        rooms = []
        try:
            merged = unary_union(lines)
            polygons = list(polygonize(merged))
            
            for polygon in polygons:
                if polygon.is_valid and polygon.area > 100:  # Min area in drawing units
                    area_m2 = round(polygon.area * scale * scale, 4)
                    perimeter_m = round(polygon.length * scale, 4)
                    
                    if area_m2 < 0.5:
                        continue
                    
                    self.room_count += 1
                    coords = list(polygon.exterior.coords)
                    
                    rooms.append(DetectedElement(
                        element_id=f"ROOM-{self.room_count:03d}",
                        elem_type="room",
                        source_entity_id="derived",
                        source_entity_type="POLYGON",
                        layer="DERIVED-ROOM",
                        geometry={
                            'type': 'polygon',
                            'points': [[round(c[0], 4), round(c[1], 4)] for c in coords],
                            'centroid': [round(polygon.centroid.x, 4), round(polygon.centroid.y, 4)]
                        },
                        measurements={
                            'area': area_m2,
                            'perimeter': perimeter_m,
                        },
                        confidence=0.75,
                        properties={'derived_from': 'wall_geometry', 'vertex_count': len(coords)}
                    ))
        except Exception:
            pass
        
        return rooms
    
    def _detect_dimension(self, entity: Dict) -> Optional[DetectedElement]:
        geo = entity.get('geometry', {})
        handle = entity.get('handle', '')
        etype = entity.get('type', '')
        layer = entity.get('layer', '')
        
        text = geo.get('text', '')
        if not text and etype != 'DIMENSION':
            return None
        
        self.dim_count += 1
        
        return DetectedElement(
            element_id=f"DIM-{self.dim_count:03d}",
            elem_type="dimension",
            source_entity_id=handle,
            source_entity_type=etype,
            layer=layer,
            geometry=geo,
            measurements={
                'text': text,
                'value': geo.get('actual_measurement'),
            },
            confidence=0.80,
            properties={}
        )
