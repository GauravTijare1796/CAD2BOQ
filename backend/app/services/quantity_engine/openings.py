"""Explicit reviewed opening associations; ambiguous/overlapping cases stop generation."""
import math
from decimal import Decimal
from shapely.geometry import box
from app.services.boq_engine.formulas import number

SCALE = {'mm': .001, 'cm': .01, 'm': 1., 'ft': .3048}


def dimensions(measurements, keys):
    try:
        return [float(number(measurements[key])) for key in keys]
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError('Missing or invalid element dimensions; review measurements') from error


def point(value, scale):
    try:
        result = [float(value[0]) * scale, float(value[1]) * scale]
        if not all(math.isfinite(v) and abs(v) <= 1e12 for v in result):
            raise ValueError('Nonfinite geometry')
        return result
    except (ValueError, TypeError, IndexError) as error:
        raise ValueError('Invalid opening association geometry') from error


def wall_inputs(elements, associations, unit):
    if unit not in SCALE:
        raise ValueError('Confirm a supported drawing unit')
    accepted = [e for e in elements if e.verification_status in ('verified', 'modified')]
    walls = {e.element_id: e for e in accepted if e.type == 'wall'}
    openings = {e.element_id: e for e in accepted if e.type in ('door', 'window')}
    if set(associations) - set(openings):
        raise ValueError('Opening associations refer to missing or rejected elements')
    values, occupied = {}, {}
    for key, wall in walls.items():
        m = wall.measurements
        keys = ('length', 'height', 'thickness')
        values[key] = dict(zip(keys, dimensions(m, keys)))
        if any(v <= 0 for v in values[key].values()):
            raise ValueError('Wall dimensions must be positive')
        values[key]['opening_area'] = Decimal(0)
        occupied[key] = []
    for key, opening in openings.items():
        wall_id = associations.get(key)
        if wall_id not in walls:
            raise ValueError(f'Explicitly associate opening {key} with an accepted wall')
        m, inputs = opening.measurements, values[wall_id]
        width, height = dimensions(m, ('width', 'height'))
        if number(m.get('count', 1)) != 1:
            raise ValueError('Each associated opening must have count 1; separate repeated symbols')
        sill = float(number(m.get('sill_height', 0 if opening.type == 'door' else .9)))
        if width <= 0 or height <= 0 or height + sill > inputs['height'] or width > inputs['length']:
            raise ValueError(f'Opening {key} does not fit wall dimensions')
        geometry = opening.geometry
        points = geometry.get('points') or []
        if not points and 'position' in geometry:
            points = [geometry['position']]
        if not points and 'bbox' in geometry:
            a, b, c, d = geometry['bbox']; points = [[a,b], [c,b], [a,d], [c,d]]
        wall_points = walls[wall_id].geometry.get('points', [])
        if len(wall_points) != 2 or not points:
            raise ValueError('Opening association requires line wall and opening geometry')
        scale = SCALE[unit]
        start, end = sorted(point(p, scale) for p in wall_points)
        dx, dy = end[0]-start[0], end[1]-start[1]
        norm = math.hypot(dx, dy)
        if norm <= 0:
            raise ValueError('Zero-length wall geometry')
        coordinates = []
        for p in points:
            px, py = point(p, scale)
            x, y = px-start[0], py-start[1]
            coordinates.append(((x*dx+y*dy)/norm, abs(x*dy-y*dx)/norm))
        anchor, distance = min(coordinates, key=lambda p: (p[1], p[0]))
        if distance > .15 or anchor < -.05 or anchor + width > min(norm, inputs['length']) + .05:
            raise ValueError(f'Opening {key} is not located on associated wall; review geometry')
        rect = box(anchor, sill, anchor+width, sill+height)
        if any(rect.intersection(other).area > 1e-8 for other in occupied[wall_id]):
            raise ValueError('Opening rectangles overlap; review associations instead of double deduction')
        occupied[wall_id].append(rect)
        inputs['opening_area'] += Decimal(str(width)) * Decimal(str(height))
    for inputs in values.values():
        inputs['opening_area'] = float(inputs['opening_area'])
    return values
