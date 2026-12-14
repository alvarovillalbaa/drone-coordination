"""Exact Bernstein sign/box certificates for the complete continuous query."""
from fractions import Fraction as Q
from math import comb


def evaluate(p,u):
    x=Q(0)
    for c in reversed(p):x=x*u+c
    return x


def axes(curve):return [[c[a] for c in curve] for a in range(2)]


def bernstein(p):
    n=len(p)-1
    return tuple(sum(p[k]*Q(comb(j,k),comb(n,k)) for k in range(j+1)) for j in range(n+1))


def split(b):
    levels=[list(b)]
    while len(levels[-1])>1:levels.append([(a+c)/2 for a,c in zip(levels[-1],levels[-1][1:])])
    return tuple(r[0] for r in levels),tuple(r[-1] for r in reversed(levels))


def bounds(c):return [(min(b),max(b)) for b in map(bernstein,axes(c))]


def lower_squared(a,b):return sum(max(Q(0),x[0]-y[1],y[0]-x[1])**2 for x,y in zip(a,b))


def point(c,u):return tuple(evaluate(p,u) for p in axes(c))


def nonnegative(p,settings,counts):
    for u in (Q(0),Q(1)):
        if evaluate(p,u)<0:return 'VIOLATION',u
    todo=[(bernstein(p),0,0)];visited=0;unresolved=False
    while todo:
        b,depth,index=todo.pop();visited+=1
        if min(b)>=0:continue
        mid=Q(2*index+1,1<<(depth+1))
        if evaluate(p,mid)<0:
            counts['polynomial_nodes']+=visited;return 'VIOLATION',mid
        if depth>=settings['maximum_depth']:unresolved=True;continue
        if visited>=settings['maximum_nodes_per_query']:
            counts['polynomial_nodes']+=visited;return 'UNRESOLVED',None
        left,right=split(b);todo.extend([(right,depth+1,2*index+1),(left,depth+1,2*index)])
    counts['polynomial_nodes']+=visited
    return ('UNRESOLVED' if unresolved else 'CLEAR'),None


def pair(c,d,aabb_c,aabb_d,threshold,settings,counts):
    if lower_squared(aabb_c,aabb_d)>=threshold**2:
        counts['pair_aabb_covers']+=1;return 'CLEAR',None
    r=[tuple(x-y for x,y in zip(a,b)) for a,b in zip(c,d)];p=[Q(0)]*7
    for i,a in enumerate(r):
        for j,b in enumerate(r):p[i+j]+=sum(x*y for x,y in zip(a,b))
    p[0]-=threshold**2;counts['pair_polynomials']+=1
    return nonnegative(p,settings,counts)


def geofence(c,box,fence,settings,counts):
    lo,hi=fence
    if all(lo<=a<=b<=hi for a,b in box):counts['fence_aabb_covers']+=1;return 'CLEAR',None
    unknown=False
    for p in axes(c):
        lower=p[:];lower[0]-=lo;upper=[-v for v in p];upper[0]+=hi
        for poly in (lower,upper):
            status,u=nonnegative(poly,settings,counts)
            if status=='VIOLATION':return status,u
            unknown|=status=='UNRESOLVED'
    return ('UNRESOLVED' if unknown else 'CLEAR'),None


def outside(aabb,rect):return any(b<rect[a] or lo>rect[a+2] for a,(lo,b) in enumerate(aabb))


def inside(point,rect):return all(rect[a]<=point[a]<=rect[a+2] for a in range(2))


def avoid_box(c,aabb,rect,settings,counts):
    if outside(aabb,rect):counts['obstacle_aabb_covers']+=1;return 'CLEAR',None
    for u in (Q(0),Q(1)):
        if inside(point(c,u),rect):return 'VIOLATION',u
    todo=[(tuple(map(bernstein,axes(c))),0,0)];visited=0;unknown=False
    while todo:
        bs,depth,index=todo.pop();visited+=1;bound=[(min(b),max(b)) for b in bs]
        if outside(bound,rect):continue
        u=Q(2*index+1,1<<(depth+1))
        if inside(point(c,u),rect):counts['obstacle_nodes']+=visited;return 'VIOLATION',u
        if depth>=settings['maximum_depth']:unknown=True;continue
        if visited>=settings['maximum_nodes_per_query']:counts['obstacle_nodes']+=visited;return 'UNRESOLVED',None
        children=[split(b) for b in bs]
        left,right=tuple(v[0] for v in children),tuple(v[1] for v in children)
        todo.extend([(right,depth+1,2*index+1),(left,depth+1,2*index)])
    counts['obstacle_nodes']+=visited
    return ('UNRESOLVED' if unknown else 'CLEAR'),None


def obstacles(c,aabb,rects,settings,counts):
    unknown=False
    for rect in rects:
        counts['obstacle_rectangle_queries']+=1
        status,u=avoid_box(c,aabb,rect,settings,counts)
        if status=='VIOLATION':return status,u
        unknown|=status=='UNRESOLVED'
    return ('UNRESOLVED' if unknown else 'CLEAR'),None
