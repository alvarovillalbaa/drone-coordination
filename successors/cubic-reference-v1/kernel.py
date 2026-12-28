"""Exact Hermite coefficients and adaptive squared-speed Bernstein covers."""
from fractions import Fraction as Q
import heapq
from math import comb


def curve(p0,p1,v0,v1,dt):
    delta=tuple(b-a for a,b in zip(p0,p1))
    return [tuple(p0),tuple(dt*v for v in v0),
        tuple(3*d-dt*(2*a+b) for d,a,b in zip(delta,v0,v1)),
        tuple(-2*d+dt*(a+b) for d,a,b in zip(delta,v0,v1))]


def evaluate(p,x):
    out=Q(0)
    for c in reversed(p):out=out*x+c
    return out


def velocity(c,dt):return [tuple((j+1)*v/dt for v in c[j+1]) for j in range(3)]


def squared(v):
    out=[Q(0)]*5
    for i,a in enumerate(v):
        for j,b in enumerate(v):out[i+j]+=sum(x*y for x,y in zip(a,b))
    return out


def bernstein(p):return tuple(sum(p[k]*Q(comb(j,k),comb(4,k)) for k in range(j+1)) for j in range(5))


def split(b):
    levels=[list(b)]
    while len(levels[-1])>1:levels.append([(x+y)/2 for x,y in zip(levels[-1],levels[-1][1:])])
    return tuple(level[0] for level in levels),tuple(level[-1] for level in reversed(levels))


def peak(polynomials,settings):
    heap=[];lower=Q(-1);witness=None
    def sample(i,u):
        nonlocal lower,witness
        value=evaluate(polynomials[i],u)
        if value>lower:lower,witness=value,{'segment':i,'u':str(u),'value_squared':str(value)}
    for i,p in enumerate(polynomials):
        b=bernstein(p);heapq.heappush(heap,(-max(b),i,0,0,b))
        for u in (Q(0),Q(1,2),Q(1)):sample(i,u)
    steps=0
    while -heap[0][0]-lower>Q(settings['speed_squared_absolute_width'])+Q(settings['speed_squared_relative_width'])*lower:
        _,i,depth,index,b=heapq.heappop(heap)
        if depth>=settings['maximum_depth'] or steps>=settings['maximum_refinements_per_vehicle']:raise ValueError('peak resource cap')
        for offset,child in enumerate(split(b)):
            d,j=depth+1,2*index+offset
            heapq.heappush(heap,(-max(child),i,d,j,child));sample(i,Q(2*j+1,1<<(d+1)))
        steps+=1
    upper=max(lower,-heap[0][0]);cover=[[] for _ in polynomials]
    for _,i,d,j,b in heap:cover[i].append([d,j])
    for cells in cover:cells.sort(key=lambda dj:Q(dj[1],1<<dj[0]))
    return {'speed_squared_lower':str(lower),'speed_squared_upper':str(upper),'speed_witness':witness,
            'cover':cover,'refinements':steps,'leaf_cells':len(heap)}


def acceleration(c,dt):
    candidates=[tuple(2*c[2][a]/dt**2 for a in range(2)),tuple((2*c[2][a]+6*c[3][a])/dt**2 for a in range(2))]
    return [sum(v*v for v in a) for a in candidates]
