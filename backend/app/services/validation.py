"""Advisory-only diagnostics. Never changes elements, reviews, maths or BOQ state."""
import json
import math
from shapely.geometry import LineString, Point, Polygon
from app.models.models import ValidationFlag
from app.services.cad_engine.cleanup import SCALES, SNAP_M


def collect_flags(drawing,report):
    flags=[]
    def add(code,message,element_id=None,details=None,severity='warning'):
        flags.append({'code':code,'message':message,'element_id':element_id,
                      'severity':severity,'details':details or {}})
    scale=SCALES.get(drawing.unit,1.)
    if not drawing.unit_confident: add('units_unconfirmed','Confirm drawing units; diagnostics use the provisional unit.')
    accepted=[e for e in drawing.elements if e.verification_status!='rejected']
    required={'wall':('length','height','thickness'),'door':('width','height'),'window':('width','height'),'room':('area',)}
    for element in accepted:
        m=element.measurements
        invalid=[key for key in required.get(element.type,()) if not isinstance(m.get(key),(int,float))
                 or isinstance(m.get(key),bool) or not math.isfinite(m[key]) or m[key]<=0]
        if invalid: add('missing_dimensions','Missing or invalid dimensions; review measurements.',element.element_id,{'fields':invalid})
    lines=[]
    for element in accepted:
        if element.type!='wall': continue
        points=[[p[0]*scale,p[1]*scale] for p in element.geometry.get('points',[])]
        if len(points)>=2:
            geometry=LineString(points)
            if geometry.is_valid and geometry.length>0: lines.append((element,points,geometry))
        if len(points)!=2: add('wall_geometry_review','Opening association currently requires a straight, two-point wall.',element.element_id)
    for element,points,line in lines:
        disconnected=[]
        for p in (points[0],points[-1]):
            distances=[Point(p).distance(other) for e,_,other in lines if e is not element]
            closed=math.dist(points[0],points[-1])<=1e-9
            if not closed and (not distances or min(distances)>SNAP_M+1e-8):
                disconnected.append({'point_m':p,'nearest_other_wall_m':min(distances) if distances else None})
        if disconnected: add('wall_gap','Wall has unconnected endpoints; inspect intentional openings or drafting gaps.',element.element_id,{'endpoints':disconnected})
    doors=[]
    for element in accepted:
        if element.type!='door': continue
        points=[[p[0]*scale,p[1]*scale] for p in element.geometry.get('points',[])]
        if points: doors.append(LineString(points) if len(points)>=2 else Point(points[0]))
    for element in accepted:
        if element.type!='room': continue
        points=[[p[0]*scale,p[1]*scale] for p in element.geometry.get('points',[])]
        if len(points)>=3:
            room=Polygon(points)
            if room.is_valid and not any(room.boundary.distance(door)<=.15 for door in doors):
                add('room_without_door','No detected door near this room boundary; advisory, not a compliance finding.',element.element_id)
        if len(element.properties.get('room_labels',[]))>1:
            add('ambiguous_room_label','Multiple room labels found; no single label was guessed.',element.element_id)
    for layer in report.get('unmapped_layers',[]): add('unmapped_layer','Layer has no detection mapping.',details={'layer':layer})
    for item in report.get('tiny_segments',[]): add('tiny_wall','Original wall segment below 0.1 m; inspect cleanup provenance and detection threshold.',details=item)
    for item in report.get('parallel_candidates',[]):
        if not item.get('applied'): add('parallel_wall_candidates','Possible wall faces retained as separate lines; review layer double-line policy.',details=item)
    for item in report.get('ambiguous_parallel_groups',[]): add('ambiguous_wall_thickness','Parallel faces are ambiguous; no thickness was extracted.',details=item)
    if report.get('removed_or_paired_wall_entities',0) or report.get('snaps'):
        add('cleanup_applied','Deterministic cleanup changed detection geometry; inspect source provenance before approval.',
            details={'removed_or_paired':report.get('removed_or_paired_wall_entities',0),'snapped_endpoints':len(report.get('snaps',[]))},severity='info')
    return flags


def refresh_validation(db,drawing):
    report=json.loads(drawing.cleanup_report_json) if drawing.cleanup_report_json else {}
    flags=collect_flags(drawing,report)
    db.query(ValidationFlag).filter_by(drawing_id=drawing.id).delete(synchronize_session=False)
    for flag in flags:
        fields={key:value for key,value in flag.items() if key!='details'}
        db.add(ValidationFlag(drawing_id=drawing.id,**fields,details_json=json.dumps(flag['details'],allow_nan=False)))
    drawing.validation_stale=False
    db.flush()
    db.expire(drawing,['validation_flags'])
    return flags
