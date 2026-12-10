"""Deterministic, audited wall preprocessing. Coordinates remain in CAD units."""
import copy
import math
from shapely.geometry import Point, Polygon

SCALES = {'mm':.001,'cm':.01,'m':1.,'ft':.3048,'in':.0254,'mi':1609.344}
SNAP_M = .01
COLLINEAR_M = 1e-6


def physical_points(entity, scale):
    return [[float(p[0])*scale,float(p[1])*scale] for p in entity.get('geometry',{}).get('points',[])]


def sources(entity):
    return entity.get('_source_entity_ids',[entity.get('handle','')])


def changed(entity, points, scale, operation, other=None):
    result=copy.deepcopy(entity)
    if '_source_geometries' not in result:
        result['_source_geometries']=[{'handle':entity.get('handle'),'layer':entity.get('layer'),
            'type':entity.get('type'),'geometry':copy.deepcopy(entity.get('geometry',{}))}]
    if other is not None:
        result['_source_geometries'] += copy.deepcopy(other.get('_source_geometries',[
            {'handle':other.get('handle'),'layer':other.get('layer'),'type':other.get('type'),
             'geometry':other.get('geometry',{})}]))
    result['_source_entity_ids']=sorted(set(sources(entity)+(sources(other) if other else [])))
    result['_cleanup_operations']=list(dict.fromkeys(entity.get('_cleanup_operations',[])+
        (other.get('_cleanup_operations',[]) if other else [])+[operation]))
    result['geometry']={**result.get('geometry',{}),'points':[[p[0]/scale,p[1]/scale] for p in points],
                        'source_entity_ids':result['_source_entity_ids']}
    if len(points)==2:
        result['geometry']['type']='line'
    return result


def line_pair(a,b,scale):
    """Coextensive parallel candidates, expressed in physical metres."""
    pa,pb=physical_points(a,scale),physical_points(b,scale)
    if len(pa)!=2 or len(pb)!=2: return None
    p,q=sorted(pa); r,s=sorted(pb)
    length=math.dist(p,q)
    if length <= .1: return None
    u=[(q[i]-p[i])/length for i in (0,1)]
    def project(v): return sum((v[i]-p[i])*u[i] for i in (0,1))
    def offset(v): return (v[0]-p[0])*u[1]-(v[1]-p[1])*u[0]
    off1,off2=offset(r),offset(s)
    if abs(off1-off2)>COLLINEAR_M: return None
    thickness=abs(off1)
    if not .05 <= thickness <= .6: return None
    if abs(project(r))>SNAP_M or abs(project(s)-length)>SNAP_M: return None
    return {'points':[[(p[i]+r[i])/2 for i in (0,1)],[(q[i]+s[i])/2 for i in (0,1)]],
            'thickness_m':thickness}


def union_walls(walls,scale):
    """Merge same-layer collinear overlap; do not split at T junctions."""
    output=list(walls)
    again=True
    while again:
        again=False
        for i,a in enumerate(output):
            pa=physical_points(a,scale)
            for j in range(i+1,len(output)):
                b=output[j]
                if a.get('layer')!=b.get('layer'): continue
                pb=physical_points(b,scale)
                if len(pa)!=2 or len(pb)!=2:
                    # Exact reversed multi-point copies can be removed safely.
                    if pa and (pa==pb or pa==pb[::-1]):
                        output[i]=changed(a,pa,scale,'duplicate_union',b)
                        output.pop(j); again=True; break
                    continue
                p,q=pa; length=math.dist(p,q)
                if length<=1e-12: continue
                ux,uy=(q[0]-p[0])/length,(q[1]-p[1])/length
                if any(abs((r[0]-p[0])*uy-(r[1]-p[1])*ux)>COLLINEAR_M for r in pb): continue
                projections=[(r[0]-p[0])*ux+(r[1]-p[1])*uy for r in pb]
                low,high=sorted(projections)
                if min(length,high)-max(0,low)<=1e-8: continue
                start,end=min(0,low),max(length,high)
                points=[[p[0]+v*ux,p[1]+v*uy] for v in (start,end)]
                output[i]=changed(a,points,scale,'overlap_union',b)
                output.pop(j); again=True; break
            if again: break
    return output


def cleanup_entities(entities,unit,layer_mapping=None):
    scale=SCALES.get(unit,1.)
    mapping=layer_mapping or {}
    copied=copy.deepcopy(entities)
    inventory={}
    for e in copied:
        layer=e.get('layer','')
        inventory.setdefault(layer,{'name':layer,'entity_count':0,'detected_type':e.get('_auto_type',e.get('_mapped_type','unmapped')),
                                    'effective_type':e.get('_mapped_type','unmapped')})['entity_count']+=1
    report={'policy_version':1,'snap_tolerance_m':SNAP_M,'collinear_tolerance_m':COLLINEAR_M,
        'layers':list(inventory.values()),'unmapped_layers':sorted(name for name,item in inventory.items() if item['effective_type']=='unmapped'),
        'tiny_segments':[],'parallel_candidates':[],'ambiguous_parallel_groups':[], 'snaps':[]}
    walls=[e for e in copied if e.get('_mapped_type')=='wall' and e.get('type') in ('LINE','LWPOLYLINE','POLYLINE')]
    others=[e for e in copied if not(e.get('_mapped_type')=='wall' and e.get('type') in ('LINE','LWPOLYLINE','POLYLINE'))]
    report['wall_entities_before']=len(walls)
    for e in walls:
        points=physical_points(e,scale)
        if any(not math.isfinite(v) for p in points for v in p):
            raise ValueError('Nonfinite wall geometry')
        length=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        if length<.1: report['tiny_segments'].append({'handle':e.get('handle'),'length_m':length})
    walls=union_walls(walls,scale)
    # Snap only endpoints belonging to distinct entities. Lexicographic anchors
    # prevent input-order dependence and bounded-radius clusters avoid chain drift.
    point_sets=[physical_points(entity,scale) for entity in walls]
    endpoints=[]
    for i,points in enumerate(point_sets):
        for k in sorted({0,len(points)-1}):
            if k<0 or not points: continue
            if len(points)>2 and k==len(points)-1 and points[0]==points[-1]: continue
            endpoints.append((tuple(points[k]),i,k))
    endpoints.sort()
    clusters=[]; updates={}
    for p,i,k in endpoints:
        group=next((g for g in clusters if i not in g['owners'] and math.dist(p,g['point'])<=SNAP_M+1e-10),None)
        if group is None:
            group={'point':p,'owners':set()}; clusters.append(group)
        group['owners'].add(i)
        if tuple(p)!=tuple(group['point']):
            updates.setdefault(i,copy.deepcopy(point_sets[i]))[k]=list(group['point'])
            if k==0 and len(point_sets[i])>2 and point_sets[i][0]==point_sets[i][-1]:
                updates[i][-1]=list(group['point'])
            report['snaps'].append({'source_entity_ids':sources(walls[i]),'from_m':list(p),'to_m':list(group['point'])})
    for i,points in updates.items(): walls[i]=changed(walls[i],points,scale,'endpoint_snap')
    walls=union_walls(walls,scale)
    candidates={i:[] for i in range(len(walls))}; pairs={}
    for i,a in enumerate(walls):
        for j in range(i+1,len(walls)):
            b=walls[j]
            if a.get('layer')!=b.get('layer'): continue
            pair=line_pair(a,b,scale)
            if pair:
                candidates[i].append(j); candidates[j].append(i); pairs[i,j]=pair
                report['parallel_candidates'].append({'source_entity_ids':sources(a)+sources(b),'thickness_m':pair['thickness_m'],'applied':False})
    used=set(); result=[]
    for i,a in enumerate(walls):
        if i in used: continue
        mode=mapping.get(a.get('layer',''),{}).get('wall_mode','centerline')
        partners=candidates[i]
        if mode=='double_line' and partners:
            if len(partners)==1 and len(candidates[partners[0]])==1:
                j=partners[0]; pair=pairs[min(i,j),max(i,j)]
                merged=changed(a,pair['points'],scale,'double_line_centerline',walls[j])
                for candidate in report['parallel_candidates']:
                    if set(candidate['source_entity_ids'])==set(sources(a)+sources(walls[j])): candidate['applied']=True
                merged['_thickness_m']=pair['thickness_m']; result.append(merged); used.update([i,j]); continue
            report['ambiguous_parallel_groups'].append({'source_entity_ids':sources(a),'candidate_count':len(partners)})
        result.append(a); used.add(i)
    report['wall_entities_after']=len(result)
    report['removed_or_paired_wall_entities']=report['wall_entities_before']-len(result)
    return result+others,report


def attach_room_labels(elements,entities):
    rooms=[e for e in elements if e.type=='room']
    assignments={e.element_id:[] for e in rooms}
    for entity in entities:
        if entity.get('type') not in ('TEXT','MTEXT') or entity.get('_mapped_type')=='ignore': continue
        geo=entity.get('geometry',{}); text=geo.get('text','').strip()
        position=[geo['x'],geo['y']] if 'x' in geo and 'y' in geo else next(iter(geo.get('points',[])),None)
        if not text or position is None: continue
        candidates=[e for e in rooms if Polygon(e.geometry['points']).contains(Point(position))]
        if len(candidates)==1:
            assignments[candidates[0].element_id].append((text,entity.get('handle')))
    for room in rooms:
        matches=assignments[room.element_id]
        if matches:
            names=sorted(set(text for text,_ in matches))
            room.properties['room_labels']=names
            room.properties['room_label']=names[0] if len(names)==1 else None
            room.properties['label_source_entity_ids']=sorted(handle for _,handle in matches)
