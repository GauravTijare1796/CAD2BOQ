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
    
    def detect_all(self, entities: List[Dict[str, Any]], unit: str = "mm", layer_mapping=None) -> List[DetectedElement]:
        """Run all detection rules on parsed entities."""
        self.wall_count = 0
        self.door_count = 0
        self.window_count = 0
        self.room_count = 0
        self.dim_count = 0
        
        elements = []
        wall_lines = []  # Collect wall lines for room detection
        
        scale = self._get_scale_factor(unit)
        
        from app.services.cad_engine.cleanup import cleanup_entities, attach_room_labels
        prepared=[]
        mapping=layer_mapping or {}
        for entity in entities:
            override=mapping.get(entity.get('layer',''),{})
            automatic=self.classify_entity(entity)
            kind=override.get('type') or automatic
            prepared.append({**entity, '_mapped_type':kind,'_auto_type':automatic})
        prepared,self.cleanup_report=cleanup_entities(prepared,unit,mapping)
        by_handle={e.get('handle'):e for e in prepared}
        for entity in self._group_openings(prepared):
            layer = entity.get('layer', '').upper()
            etype = entity.get('type', '')
            geo = entity.get('geometry', {})
            handle = entity.get('handle', '')
            
            kind=entity.get('_mapped_type')
            if kind=='ignore':
                continue
            # Wall detection
            if kind=='wall':
                if etype in ('LINE', 'LWPOLYLINE', 'POLYLINE'):
                    wall_elem = self._detect_wall(entity, scale)
                    if wall_elem:
                        elements.append(wall_elem)
                        wall_lines.append(entity)
            
            # Door detection  
            elif kind=='door':
                door_elem = self._detect_door(entity, scale)
                if door_elem:
                    elements.append(door_elem)
            
            # Window detection
            elif kind=='window':
                win_elem = self._detect_window(entity, scale)
                if win_elem:
                    elements.append(win_elem)
            
            # Room detection
            elif kind=='room':
                if geo.get('is_closed') or etype == 'HATCH':
                    room_elem = self._detect_room_from_entity(entity, scale)
                    if room_elem:
                        elements.append(room_elem)
            
            # Dimension detection
            elif kind=='dimension':
                dim_elem = self._detect_dimension(entity, scale)
                if dim_elem:
                    elements.append(dim_elem)
            
            # Text detection
            elif kind=='text':
                dim_elem = self._detect_dimension(entity, scale)
                if dim_elem:
                    elements.append(dim_elem)
        
        # Try to detect rooms from wall geometry if no rooms found yet
        room_elements = [e for e in elements if e.type == 'room']
        if not room_elements and wall_lines:
            rooms = self._detect_rooms_from_walls(wall_lines, scale)
            elements.extend(rooms)
        
        for element in elements:
            assumed = {'wall': {'height', 'thickness'}, 'door': {'height', 'width'}, 'window': {'height', 'width', 'sill_height'}}.get(element.type, set())
            element.properties['measurement_sources'] = {key: ('assumed (default)' if key in assumed else 'extracted') for key in element.measurements}
            if element.type in ('door', 'window'):
                element.properties['source_entity_ids'] = element.geometry.get('source_entity_ids', [element.source_entity_id])
                if element.properties.get('width_extracted'):
                    element.properties['measurement_sources']['width'] = 'extracted'
            source=by_handle.get(element.source_entity_id,{})
            if element.type=='wall':
                element.properties['source_entity_ids']=source.get('_source_entity_ids',[element.source_entity_id])
                if source.get('_cleanup_operations'):
                    element.properties['cleanup']={'operations':source['_cleanup_operations'],
                        'source_geometries':source.get('_source_geometries',[])}
                    element.properties['measurement_sources']['length']='geometry-derived (cleanup)'
                if '_thickness_m' in source:
                    element.measurements['thickness']=round(source['_thickness_m'],6)
                    element.properties['measurement_sources']['thickness']='extracted'
            if element.type=='room' and element.source_entity_id=='derived':
                element.properties['source_entity_ids']=sorted({h for e in wall_lines for h in e.get('_source_entity_ids',[e.get('handle','')])})
        attach_room_labels(elements,prepared)
        return elements

    def classify_entity(self,entity):
        layer=entity.get('layer','')
        for kind,patterns in [('wall',self.WALL_PATTERNS),('door',self.DOOR_PATTERNS),
                              ('window',self.WINDOW_PATTERNS),('room',self.ROOM_PATTERNS)]:
            if self._matches_patterns(layer,patterns): return kind
        if self._matches_patterns(layer,self.DIM_PATTERNS) or entity.get('type')=='DIMENSION': return 'dimension'
        if entity.get('type') in ('TEXT','MTEXT') or self._matches_patterns(layer,self.TEXT_PATTERNS): return 'text'
        return 'unmapped'

    def _opening_width(self, entity, scale, kind):
        geo = entity.get('geometry', {})
        geometries = geo.get('children', []) if geo.get('type') in ('symbol', 'block_ref') else [geo]
        # Arc radius is a door leaf length; do not use sampled arc chord length.
        for geometry in geometries:
            if geometry.get('type') == 'arc' and kind == 'door':
                width = geometry['radius'] * scale
                if .5 <= width <= 3:
                    return round(width, 4)
        for geometry in geometries:
            points = geometry.get('points', [])
            if geometry.get('type') in ('line', 'polyline') and len(points) >= 2:
                width = math.dist(points[0], points[-1]) * scale
                low, high = (.5, 3) if kind == 'door' else (.3, 5)
                if low <= width <= high:
                    return round(width, 4)
        return None

    def _group_openings(self, entities):
        # Connected components of touching same-layer symbol bounding boxes.
        remaining = list(entities)
        output = []
        def bounds(entity):
            points = entity.get('geometry', {}).get('points', [])
            if not points:
                return None
            return min(p[0] for p in points), min(p[1] for p in points), max(p[0] for p in points), max(p[1] for p in points)
        def touches(a, b):
            a, b = bounds(a), bounds(b)
            return a is not None and b is not None and a[0] <= b[2] + 1e-8 and b[0] <= a[2] + 1e-8 and a[1] <= b[3] + 1e-8 and b[1] <= a[3] + 1e-8
        while remaining:
            first = remaining.pop(0)
            layer = first.get('layer', '')
            if first.get('_mapped_type') not in ('door','window'):
                output.append(first)
                continue
            group = [first]
            changed = True
            while changed:
                changed = False
                for candidate in list(remaining):
                    if candidate.get('layer', '') == layer and any(touches(candidate, member) for member in group):
                        group.append(candidate)
                        remaining.remove(candidate)
                        changed = True
            if len(group) == 1:
                output.append(first)
            else:
                points = [p for member in group for p in member['geometry'].get('points', [])]
                x0, y0 = min(p[0] for p in points), min(p[1] for p in points)
                x1, y1 = max(p[0] for p in points), max(p[1] for p in points)
                output.append({**first, 'geometry': {'type': 'symbol', 'points': [[x0,y0],[x1,y0],[x1,y1],[x0,y1]], 'children': [member['geometry'] for member in group], 'source_entity_ids': [member['handle'] for member in group]}})
        return output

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
            'unitless': 1.0,  # Provisional metres; final output requires confirmation
        }
        return scales.get(unit, 1.0)
    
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
        
        extracted_width = self._opening_width(entity, scale, 'door')
        if extracted_width is not None:
            width = extracted_width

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
            properties={'width_extracted': extracted_width is not None}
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
        
        extracted_width = self._opening_width(entity, scale, 'window')
        if extracted_width is not None:
            width = extracted_width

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
            properties={'width_extracted': extracted_width is not None}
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
            if not polygon.is_valid or polygon.area * scale * scale < 0.5:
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
                if polygon.is_valid and polygon.area * scale * scale >= 0.5:  # Physical area in m2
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
    
    def _detect_dimension(self, entity: Dict, scale: float = 1.0) -> Optional[DetectedElement]:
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
                'value': (geo['actual_measurement'] * (1 if geo.get('angular') else scale)) if geo.get('actual_measurement') is not None else None,
                'value_unit': 'deg' if geo.get('angular') else 'm',
            },
            confidence=0.80,
            properties={}
        )
