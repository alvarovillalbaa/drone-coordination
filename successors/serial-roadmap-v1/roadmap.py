"""Finite monotone serial routing, with exact clipping and closed-cut evidence."""
import base64
from collections import Counter,deque
from fractions import Fraction as Q


def in_box(p,r):return all(r[a]<=p[a]<=r[a+2] for a in range(2))


def intersects(a,b,r):
    lo,hi=Q(0),Q(1)
    for axis in range(2):
        d=b[axis]-a[axis]
        if not d:
            if not r[axis]<=a[axis]<=r[axis+2]:return False
        else:
            x,y=(r[axis]-a[axis])/d,(r[axis+2]-a[axis])/d
            lo,hi=max(lo,min(x,y)),min(hi,max(x,y))
            if lo>hi:return False
    return True


def point_clear(p,fence,rects):return all(fence[0]<=x<=fence[1] for x in p) and not any(in_box(p,r) for r in rects)


def edge_clear(a,b,fence,rects,counts):
    counts['edge_predicates']+=1
    return all(fence[0]<=x<=fence[1] for p in (a,b) for x in p) and not any(intersects(a,b,r) for r in rects)


def endpoint_witnesses(world):
    out=[]
    for name,points in [('initial',world['starts']),('final',world['goals'])]:
        for i,p in enumerate(points):
            for a,x in enumerate(p):
                if x<world['fence'][0] or x>world['fence'][1]:out.append({'epoch':name,'kind':'geofence','vehicle':i,'axis':a,'value':str(x)})
            for k,r in enumerate(world['rectangles']):
                if in_box(p,r):out.append({'epoch':name,'kind':'obstacle','vehicle':i,'rectangle':k})
            for j in range(i):
                distance=sum((a-b)**2 for a,b in zip(p,points[j]))
                if distance<world['separation']**2:out.append({'epoch':name,'kind':'separation','pair':[j,i],'distance_squared':str(distance)})
    return out


def grid(world,spacing):
    if spacing<=0:raise ValueError('positive grid spacing required')
    axis=[];x=world['grid_anchor']
    while x<=world['world_size']-world['grid_anchor']:
        if world['fence'][0]<=x<=world['fence'][1]:axis.append(x)
        x+=spacing
    points=[(x,y) for x in axis for y in axis];index={p:i for i,p in enumerate(points)}
    neighbors=[]
    for x,y in points:neighbors.append(sorted(index[p] for p in [(x-spacing,y),(x+spacing,y),(x,y-spacing),(x,y+spacing)] if p in index))
    return points,neighbors


def reservation_rectangles(world,mask,moving):
    out=list(world['rectangles']);d=world['separation']
    for j in range(len(world['starts'])):
        if j==moving:continue
        p=world['goals'][j] if mask&(1<<j) else world['starts'][j]
        out.append((p[0]-d,p[1]-d,p[0]+d,p[1]+d))
    return out


def pack_cut(vertices,count):
    bits=sum(1<<v for v in vertices)
    return base64.b64encode(bits.to_bytes((count+7)//8,'little')).decode('ascii')


def route(world,mask,moving,points,neighbors,counts):
    counts['route_queries']+=1;nodes=points+[world['starts'][moving],world['goals'][moving]];n=len(points);start,goal=n,n+1
    rects=reservation_rectangles(world,mask,moving);fence=world['fence']
    for label,index in [('start',start),('goal',goal)]:
        if not point_clear(nodes[index],fence,rects):return {'reachable':False,'blocked_endpoint':label}
    if edge_clear(nodes[start],nodes[goal],fence,rects,counts):return {'reachable':True,'path':[start,goal]}
    valid={};parents={start:None};queue=deque([start])
    while queue:
        v=queue.popleft();adj=list(range(n))+[goal] if v==start else neighbors[v]+[start,goal]
        for w in adj:
            if w in parents:continue
            edge=tuple(sorted((v,w)))
            if edge not in valid:valid[edge]=edge_clear(nodes[v],nodes[w],fence,rects,counts)
            if not valid[edge]:continue
            parents[w]=v
            if w==goal:
                path=[w]
                while parents[path[-1]] is not None:path.append(parents[path[-1]])
                return {'reachable':True,'path':path[::-1]}
            queue.append(w)
    return {'reachable':False,'closed_cut_base64':pack_cut(parents,len(nodes))}


def minimum_ticks(distance_squared,speed,acceleration,limit):
    if distance_squared<0 or min(speed,acceleration)<=0 or limit<1:raise ValueError('invalid leg bounds')
    if distance_squared==0:return 0
    def sufficient(k):
        t=Q(k,4)
        return Q(9,4)*distance_squared<=speed**2*t**2 and 36*distance_squared<=acceleration**2*t**4
    hi=1
    while not sufficient(hi):
        hi*=2
        if hi>limit:raise ValueError('leg duration resource cap')
    lo=0
    while hi-lo>1:
        mid=(lo+hi)//2
        if sufficient(mid):hi=mid
        else:lo=mid
    return hi


def plan(world,spacing,settings):
    if not 0<world['collision']<=world['separation']:raise ValueError('threshold ordering')
    witnesses=endpoint_witnesses(world)
    if witnesses:return {'status':'ENDPOINT_INFEASIBLE','endpoint_witnesses':witnesses,'spacing_m':str(spacing)}
    points,neighbors=grid(world,spacing)
    if len(points)+2>settings['maximum_vertices']:raise ValueError('roadmap vertex cap')
    full=(1<<len(world['starts']))-1;failed={};counts=Counter();memo={}
    def search(mask):
        if mask==full:return []
        if mask in failed:return None
        counts['subset_states_expanded']+=1;attempts=[]
        for i in range(len(world['starts'])):
            if mask&(1<<i):continue
            key=mask,i
            if key not in memo:memo[key]=route(world,mask,i,points,neighbors,counts)
            r=memo[key];attempts.append({'vehicle':i,**r})
            if counts['route_queries']>settings['maximum_route_queries']:raise ValueError('route query cap')
            if r['reachable']:
                tail=search(mask|(1<<i))
                if tail is not None:return [{'mask_before':mask,'vehicle':i,'path':r['path']}]+tail
        failed[mask]=attempts;return None
    moves=search(0)
    if moves is None:
        return {'status':'NO_SERIAL_ROADMAP','spacing_m':str(spacing),'grid_vertices':len(points),
            'closed_subset_states':[{'mask':mask,'attempts':failed[mask]} for mask in sorted(failed)],'primary_work':dict(counts)}
    legs=[];tick=0
    for move_index,move in enumerate(moves):
        i=move['vehicle'];nodes=points+[world['starts'][i],world['goals'][i]]
        for edge_index,(a,b) in enumerate(zip(move['path'],move['path'][1:])):
            d2=sum((x-y)**2 for x,y in zip(nodes[a],nodes[b]));duration=minimum_ticks(d2,world['speed_cap'],world['acceleration_cap'],settings['maximum_leg_ticks'])
            if duration:
                legs.append({'move_index':move_index,'edge_index':edge_index,'start_quarter':tick,'duration_quarters':duration});tick+=duration
    return {'status':'PLANNED','spacing_m':str(spacing),'grid_vertices':len(points),'moves':moves,'legs':legs,
        'arrival_time_s':str(Q(tick,4)),'padded_reference_horizon_s':str(max(Q(tick,4),world['source_horizon'])),
        'within_source_horizon':Q(tick,4)<=world['source_horizon'],'primary_work':dict(counts)}
