"""Independent orientation geometry, closed cuts and analytic leg certificates."""
import base64
from fractions import Fraction as Q
from pathlib import Path
import sys
import routed_records as record


def independent_process():
    forbidden={record.HERE/'roadmap.py',record.HERE/'plan_study.py'}
    for module in list(sys.modules.values()):
        f=getattr(module,'__file__',None)
        if f and Path(f).resolve() in forbidden:raise AssertionError('audit imported planner')


def inside(p,r):return r[0]<=p[0]<=r[2] and r[1]<=p[1]<=r[3]
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def on(a,b,p):return orient(a,b,p)==0 and all(min(a[k],b[k])<=p[k]<=max(a[k],b[k]) for k in range(2))


def segment_intersects(a,b,c,d):
    x,y,z,w=orient(a,b,c),orient(a,b,d),orient(c,d,a),orient(c,d,b)
    return x*y<0 and z*w<0 or any([x==0 and on(a,b,c),y==0 and on(a,b,d),z==0 and on(c,d,a),w==0 and on(c,d,b)])


def rectangle_intersects(a,b,r):
    if inside(a,r) or inside(b,r):return True
    corners=[(r[0],r[1]),(r[2],r[1]),(r[2],r[3]),(r[0],r[3])]
    return any(segment_intersects(a,b,c,d) for c,d in zip(corners,corners[1:]+corners[:1]))


def free_point(p,world,rects):return all(world['fence'][0]<=x<=world['fence'][1] for x in p) and not any(inside(p,r) for r in rects)


def edge_free(a,b,world,rects,counts):
    counts['orientation_edge_predicates']+=1
    return all(world['fence'][0]<=x<=world['fence'][1] for p in (a,b) for x in p) and not any(rectangle_intersects(a,b,r) for r in rects)


def endpoints(world):
    result=[]
    for epoch,points in [('initial',world['starts']),('final',world['goals'])]:
        for i,p in enumerate(points):
            for axis in [0,1]:
                if not world['fence'][0]<=p[axis]<=world['fence'][1]:result.append({'epoch':epoch,'kind':'geofence','vehicle':i,'axis':axis,'value':str(p[axis])})
            result.extend({'epoch':epoch,'kind':'obstacle','vehicle':i,'rectangle':k} for k,r in enumerate(world['rectangles']) if inside(p,r))
            for j in range(i):
                x,y=p[0]-points[j][0],p[1]-points[j][1]
                if x*x+y*y<world['separation']**2:result.append({'epoch':epoch,'kind':'separation','pair':[j,i],'distance_squared':str(x*x+y*y)})
    return result


def vertices(world,spacing):
    count=int((world['world_size']-2*world['grid_anchor'])//spacing)+1
    axis=[world['grid_anchor']+j*spacing for j in range(count)]
    axis=[x for x in axis if world['fence'][0]<=x<=world['fence'][1]]
    return [(x,y) for x in axis for y in axis]


def rectangles(world,mask,moving):
    rects=list(world['rectangles']);d=world['separation']
    for j,(start,goal) in enumerate(zip(world['starts'],world['goals'])):
        if j!=moving:
            x,y=goal if mask&(1<<j) else start;rects.append((x-d,y-d,x+d,y+d))
    return rects


def adjacent(v,w,nodes,spacing):
    n=len(nodes)-2
    if v==w:return False
    if v>=n or w>=n:return True
    a,b=nodes[v],nodes[w]
    return a[0]==b[0] and abs(a[1]-b[1])==spacing or a[1]==b[1] and abs(a[0]-b[0])==spacing


def closest_squared(a,b,p):
    d=[y-x for x,y in zip(a,b)];n=sum(v*v for v in d)
    u=max(Q(0),min(Q(1),sum((x-y)*v for x,y,v in zip(p,a,d))/n)) if n else Q(0)
    return sum((a[k]+u*d[k]-p[k])**2 for k in range(2))


def check_path(path,world,mask,moving,points,spacing,counts):
    nodes=points+[world['starts'][moving],world['goals'][moving]];n=len(points);rects=rectangles(world,mask,moving)
    assert path[0]==n and path[-1]==n+1 and len(path)==len(set(path))
    assert all(type(v) is int and 0<=v<len(nodes) for v in path)
    for v,w in zip(path,path[1:]):
        assert adjacent(v,w,nodes,spacing) and edge_free(nodes[v],nodes[w],world,rects,counts)
        for j in range(len(world['starts'])):
            if j!=moving:
                p=world['goals'][j] if mask&(1<<j) else world['starts'][j]
                assert closest_squared(nodes[v],nodes[w],p)>=world['separation']**2;counts['Euclidean_pair_projection_checks']+=1
        counts['certified_path_edges']+=1
    return nodes


def check_failed_route(route,world,mask,moving,points,spacing,counts):
    nodes=points+[world['starts'][moving],world['goals'][moving]];n=len(points);rects=rectangles(world,mask,moving)
    if 'blocked_endpoint' in route:
        assert set(route)=={'vehicle','reachable','blocked_endpoint'} and route['blocked_endpoint'] in ['start','goal']
        assert not free_point(nodes[n if route['blocked_endpoint']=='start' else n+1],world,rects)
        counts['blocked_roadmap_endpoints']+=1;return
    assert set(route)=={'vehicle','reachable','closed_cut_base64'}
    raw=base64.b64decode(route['closed_cut_base64'],validate=True)
    assert len(raw)==(len(nodes)+7)//8
    value=int.from_bytes(raw,'little');assert value<(1<<len(nodes))
    cut={j for j in range(len(nodes)) if value&(1<<j)}
    assert n in cut and n+1 not in cut and all(free_point(nodes[v],world,rects) for v in cut)
    for v in cut:
        for w in range(len(nodes)):
            if w not in cut and adjacent(v,w,nodes,spacing):
                assert not edge_free(nodes[v],nodes[w],world,rects,counts);counts['closed_cut_boundary_edges']+=1
    counts['closed_roadmap_cuts']+=1


def verify_plan(world,plan,spacing,settings,counts):
    assert Q(plan['spacing_m'])==spacing;bad=endpoints(world)
    if bad:
        assert plan=={'status':'ENDPOINT_INFEASIBLE','endpoint_witnesses':bad,'spacing_m':str(spacing)}
        counts['endpoint_refusals']+=1;counts['endpoint_violation_witnesses']+=len(bad);return
    points=vertices(world,spacing);assert plan['grid_vertices']==len(points)
    full=(1<<len(world['starts']))-1
    if plan['status']=='NO_SERIAL_ROADMAP':
        states={entry['mask']:entry['attempts'] for entry in plan['closed_subset_states']}
        assert len(states)==len(plan['closed_subset_states']) and 0 in states and full not in states
        for mask,attempts in states.items():
            assert type(mask) is int and 0<=mask<full
            assert [a['vehicle'] for a in attempts]==[i for i in range(len(world['starts'])) if not mask&(1<<i)]
            for attempt in attempts:
                i=attempt['vehicle'];assert type(attempt['reachable']) is bool
                if attempt['reachable']:
                    check_path(attempt['path'],world,mask,i,points,spacing,counts);assert mask|(1<<i) in states
                else:check_failed_route(attempt,world,mask,i,points,spacing,counts)
            counts['closed_subset_states']+=1
        counts['finite_family_refusals']+=1;return
    assert plan['status']=='PLANNED'
    assert sorted(move['vehicle'] for move in plan['moves'])==list(range(len(world['starts'])))
    leg_index=0;tick=0;mask=0
    for move_index,move in enumerate(plan['moves']):
        i=move['vehicle'];assert move['mask_before']==mask and not mask&(1<<i)
        nodes=check_path(move['path'],world,mask,i,points,spacing,counts)
        for edge_index,(a,b) in enumerate(zip(move['path'],move['path'][1:])):
            delta=[y-x for x,y in zip(nodes[a],nodes[b])];d2=sum(v*v for v in delta)
            if d2==0:counts['zero_length_path_edges']+=1;continue
            leg=plan['legs'][leg_index];leg_index+=1
            assert leg['move_index']==move_index and leg['edge_index']==edge_index and leg['start_quarter']==tick
            k=leg['duration_quarters'];assert type(k) is int and 1<=k<=settings['maximum_leg_ticks']
            t=Q(k,4);previous=Q(k-1,4)
            assert Q(9,4)*d2/t**2<=world['speed_cap']**2 and 36*d2/t**4<=world['acceleration_cap']**2
            assert Q(9,4)*d2>world['speed_cap']**2*previous**2 or 36*d2>world['acceleration_cap']**2*previous**4
            assert all(3*d-2*d==d and 2*3*d-3*2*d==0 for d in delta)
            counts['analytic_C1_legs']+=1;counts['minimal_quarter_tick_checks']+=1;tick+=k
        mask|=1<<i
    assert mask==full and leg_index==len(plan['legs'])
    assert Q(plan['arrival_time_s'])==Q(tick,4) and plan['within_source_horizon']==(Q(tick,4)<=world['source_horizon'])
    assert Q(plan['padded_reference_horizon_s'])==max(Q(tick,4),world['source_horizon'])
    counts['planned_references']+=1
