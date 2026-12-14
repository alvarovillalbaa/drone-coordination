"""Separate exact GCD/Sturm and boundary-root geometry verification."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import ledger
import input_tree

roots=ledger.module('_spatial_sturm_backend',Path(input_tree.parent_source.cm.__file__))


def independent_process():
    forbidden={ledger.HERE/'geometry_kernel.py',ledger.HERE/'capture.py',input_tree.PARENT/'kernel.py'}
    for m in list(sys.modules.values()):
        f=getattr(m,'__file__',None)
        if f and Path(f).resolve() in forbidden:raise AssertionError('audit imported primary numerical code')


def axes(curve):return [[c[a] for c in curve] for a in range(2)]


def point(c,u):return tuple(roots.evaluate(p,u) for p in axes(c))


def gcd(a,b):
    while roots.trim(b):a,b=b,roots.divide(a,b)[1]
    return roots.monic(a)


def quotient(a,b):
    q,r=roots.divide(a,b)
    if r:raise AssertionError('nonexact factor division')
    return roots.monic(q)


def multiply(a,b):
    p=[Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):p[i+j]+=x*y
    return roots.trim(p)


def odd_part(p,counts):
    f=roots.monic(p);c=gcd(f,roots.derivative(f));w=quotient(f,c);odd=[Q(1)];multiplicity=1
    while len(w)>1:
        if multiplicity>len(f):raise AssertionError('squarefree decomposition did not terminate')
        y=gcd(w,c);z=quotient(w,y)
        if len(z)>1:
            counts['squarefree_factors']+=1
            if multiplicity%2:odd=roots.monic(multiply(odd,z))
        w=y;c=quotient(c,y);multiplicity+=1
    assert len(c)<=1
    return odd


def count_open_roots(p,counts):
    p=roots.monic(p)
    if len(p)<=1:return 0
    if p[0]==0:p=roots.monic(p[1:])
    if roots.evaluate(p,Q(1))==0:p=quotient(p,[Q(-1),Q(1)])
    if len(p)<=1:return 0
    sturm=[p,roots.derivative(p)]
    while sturm[-1]:
        remainder=roots.divide(sturm[-2],sturm[-1])[1]
        if not remainder:break
        scale=abs(remainder[-1]);sturm.append([-c/scale for c in remainder])
    def variations(x):
        signs=[1 if value>0 else -1 for poly in sturm if (value:=roots.evaluate(poly,x))]
        return sum(a!=b for a,b in zip(signs,signs[1:]))
    counts['Sturm_open_root_counts']+=1
    result=variations(Q(0))-variations(Q(1));assert result>=0
    return result


def nonnegative(p,counts):
    p=roots.trim(p);counts['nonnegative_polynomial_checks']+=1
    if not p:return True
    if min(roots.evaluate(p,Q(0)),roots.evaluate(p,Q(1)))<0:return False
    sample=next(roots.evaluate(p,Q(i+1,len(p)+1)) for i in range(len(p)) if roots.evaluate(p,Q(i+1,len(p)+1))!=0)
    if sample<0:return False
    return count_open_roots(odd_part(p,counts),counts)==0


def bounds(c,counts):
    result=[]
    for p in axes(c):
        derivative=roots.derivative(p)
        endpoint=[roots.evaluate(derivative,Q(0)),roots.evaluate(derivative,Q(1))]
        if len(derivative)==3 and derivative[2]:
            u=-derivative[1]/(2*derivative[2])
            if 0<u<1:endpoint.append(roots.evaluate(derivative,u))
        if min(endpoint)>=0 or max(endpoint)<=0:
            values=[roots.evaluate(p,Q(0)),roots.evaluate(p,Q(1))];result.append((min(values),max(values)));counts['monotone_axis_bounds']+=1
        else:
            brackets=roots.root_brackets(derivative);counts['axis_critical_root_brackets']+=len(brackets)
            intervals=[roots.interval_value(p,a,b) for a,b in [(Q(0),Q(0)),(Q(1),Q(1)),*brackets]]
            result.append((min(a for a,b in intervals),max(b for a,b in intervals)))
        counts['axis_bounds']+=1
    return result


def lower_squared(a,b):return sum(max(Q(0),x[0]-y[1],y[0]-x[1])**2 for x,y in zip(a,b))


NODES=[Q(j,6) for j in range(7)]
BASES=[]
for j,x in enumerate(NODES):
    p=[Q(1)];den=Q(1)
    for k,y in enumerate(NODES):
        if j!=k:p=multiply(p,[-y,Q(1)]);den*=x-y
    BASES.append([v/den for v in p])


def pair_polynomial(c,d,threshold,counts):
    samples=[sum((a-b)**2 for a,b in zip(point(c,u),point(d,u)))-threshold**2 for u in NODES]
    counts['pair_interpolation_samples']+=7
    return [sum(samples[j]*BASES[j][k] for j in range(7)) for k in range(7)]


def inside(p,rect):return all(rect[a]<=p[a]<=rect[a+2] for a in range(2))


def outside(box,rect):return any(hi<rect[a] or lo>rect[a+2] for a,(lo,hi) in enumerate(box))


def avoid_box(c,box,rect,counts):
    counts['rectangle_clearance_checks']+=1
    if outside(box,rect):counts['rectangle_aabb_covers']+=1;return True
    if inside(point(c,Q(0)),rect) or inside(point(c,Q(1)),rect):return False
    ps=axes(c);brackets=[]
    for axis in range(2):
        for side in (axis,axis+2):
            p=ps[axis][:];p[0]-=rect[side];new=roots.root_brackets(p);brackets+=new
            counts['obstacle_boundary_root_brackets']+=len(new)
    merged=[]
    for lo,hi in sorted(brackets):
        if merged and lo<=merged[-1][1]:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
        else:merged.append((lo,hi))
    previous=Q(0)
    for lo,hi in [*merged,(Q(1),Q(1))]:
        if lo>previous:
            if inside(point(c,(previous+lo)/2),rect):return False
            counts['obstacle_root_free_cells']+=1
        if lo<1:
            enclosure=[roots.interval_value(p,lo,hi) for p in ps]
            if not outside(enclosure,rect):return False
            counts['obstacle_root_cluster_covers']+=1
        previous=hi
    return True


def verify(query,status,witness,curves,boxes,fence,rects,thresholds,counts):
    domain,tick,metric,i,j=query;c=curves[i]
    if status=='UNRESOLVED':
        assert witness is None;counts['withheld_queries']+=1;return
    if status=='VIOLATION':
        u=Q(witness);assert 0<=u<=1;p=point(c,u)
        if metric=='geofence':assert any(x<fence[0] or x>fence[1] for x in p)
        elif metric=='obstacle':assert any(inside(p,r) for r in rects)
        else:assert sum((a-b)**2 for a,b in zip(p,point(curves[j],u)))<thresholds[metric]**2
        counts['exact_violation_points']+=1;return
    assert status=='CLEAR' and witness is None
    if metric=='geofence':
        if all(fence[0]<=a<=b<=fence[1] for a,b in boxes[i]):counts['fence_axis_covers']+=1
        else:
            for p in axes(c):
                a=p[:];a[0]-=fence[0];b=[-v for v in p];b[0]+=fence[1]
                assert nonnegative(a,counts) and nonnegative(b,counts),'geofence clear certificate not verified'
    elif metric=='obstacle':assert all(avoid_box(c,boxes[i],r,counts) for r in rects),'closed obstacle clearance not independently resolved'
    elif lower_squared(boxes[i],boxes[j])>=thresholds[metric]**2:counts['pair_axis_covers']+=1
    else:assert nonnegative(pair_polynomial(c,curves[j],thresholds[metric],counts),counts),'pair clear certificate not verified'
    counts['whole_interval_clear_queries']+=1
