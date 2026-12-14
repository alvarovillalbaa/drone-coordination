"""Exact constraint solve and separate convex-hull/Sturm peak audit."""
import argparse
import hashlib
from fractions import Fraction as Q
from pathlib import Path
import sys
import time
import record
import source

roots=record.module('_cubic_independent_sturm',Path(source.cm.__file__))


def independent_process():
    forbidden={record.HERE/'kernel.py',record.HERE/'study.py'}
    for m in list(sys.modules.values()):
        file=getattr(m,'__file__',None)
        if file and Path(file).resolve() in forbidden:raise AssertionError('audit imported primary kernel')


def solve_axis(p0,p1,v0,v1,h):
    rows=[[Q(1),Q(0),Q(0),Q(0),p0],
        [Q(1),Q(1),Q(1),Q(1),p1],
        [Q(0),Q(1),Q(0),Q(0),h*v0],
        [Q(0),Q(1),Q(2),Q(3),h*v1]]
    for j in range(4):
        pivot=next(i for i in range(j,4) if rows[i][j]);rows[j],rows[pivot]=rows[pivot],rows[j]
        divisor=rows[j][j];rows[j]=[x/divisor for x in rows[j]]
        for i in range(4):
            if i!=j:
                ratio=rows[i][j];rows[i]=[a-ratio*b for a,b in zip(rows[i],rows[j])]
    return [r[-1] for r in rows]


def multiply(p,q):
    result=[Q(0)]*(len(p)+len(q)-1)
    for i,a in enumerate(p):
        for j,b in enumerate(q):result[i+j]+=a*b
    return result


NODES=[Q(i,4) for i in range(5)]
BASES=[]
for j,x in enumerate(NODES):
    p=[Q(1)];den=Q(1)
    for k,y in enumerate(NODES):
        if j!=k:p=multiply(p,[-y,Q(1)]);den*=x-y
    BASES.append([v/den for v in p])


def dot(v):return sum(x*x for x in v)


def squared_from_samples(v):
    samples=[dot([roots.evaluate([a[axis] for a in v],u) for axis in range(2)]) for u in NODES]
    return [sum(samples[j]*BASES[j][k] for j in range(5)) for k in range(5)]


def upper_check(v,q,upper,counts):
    controls=[v[0],tuple(v[0][a]+v[1][a]/2 for a in range(2)),tuple(sum(v[k][a] for k in range(3)) for a in range(2))]
    if max(map(dot,controls))<=upper:
        counts['quadratic_vector_hull_covers']+=1;return
    brackets=roots.root_brackets(roots.derivative(q));counts['Sturm_checked_segments']+=1
    counts['critical_root_brackets']+=len(brackets)
    assert max(roots.evaluate(q,Q(0)),roots.evaluate(q,Q(1)))<=upper
    for a,b in brackets:
        assert roots.interval_value(q,a,b)[1]<=upper,'critical-root enclosure cannot certify upper bound'


def inspect(history,claimed,h,s,settings,counts):
    positions,tangents,raw,modes=(history[k] for k in ['positions','tangents','source_curves','modes'])
    assert tangents[0]==tangents[-1]==(0,0)
    assert len(claimed['cover'])==claimed['segments']==len(raw)
    for j in range(1,len(raw)):
        if 'active'==modes[j-1]==modes[j]:
            expected=tuple(((raw[j-1][1][a]+2*raw[j-1][2][a])/h+raw[j][1][a]/h)/2 for a in range(2))
        else:expected=(Q(0),Q(0))
        assert tangents[j]==expected;counts['nodal_tangent_checks']+=1
    lower,upper=Q(claimed['speed_squared_lower']),Q(claimed['speed_squared_upper'])
    assert 0<=lower<=upper and upper-lower<=Q(settings['speed_squared_absolute_width'])+Q(settings['speed_squared_relative_width'])*lower
    digest=hashlib.sha256();max_accel=Q(0);witness_seen=False;cells=0;previous_v=None
    for j in range(len(raw)):
        axes=[solve_axis(positions[j][a],positions[j+1][a],tangents[j][a],tangents[j+1][a],h) for a in range(2)]
        c=[tuple(axis[k] for axis in axes) for k in range(4)]
        v=[tuple((k+1)*axis[k+1]/h for axis in axes) for k in range(3)]
        assert tuple(roots.evaluate(axis,Q(0)) for axis in axes)==positions[j]
        assert tuple(roots.evaluate(axis,Q(1)) for axis in axes)==positions[j+1]
        assert v[0]==tangents[j] and tuple(sum(row[a] for row in v) for a in range(2))==tangents[j+1]
        if previous_v is not None:assert previous_v==v[0];counts['C1_internal_joins']+=1
        previous_v=tuple(sum(row[a] for row in v) for a in range(2))
        if modes[j]!='active':
            assert c[0]==positions[j] and all(x==0 for row in c[1:] for x in row);counts['constant_stopped_segments']+=1
        q=squared_from_samples(v);counts['squared_speed_interpolation_samples']+=5
        upper_check(v,q,upper,counts)
        point=claimed['speed_witness']
        if point['segment']==j:
            u=Q(point['u']);assert 0<=u<=1 and roots.evaluate(q,u)==Q(point['value_squared'])==lower;witness_seen=True
        extrema=[dot(tuple(v[1][a]/h for a in range(2))),dot(tuple((v[1][a]+2*v[2][a])/h for a in range(2)))]
        max_accel=max(max_accel,*extrema);counts['acceleration_endpoint_checks']+=2
        w=claimed['acceleration_witness']
        if w['segment']==j:assert w['endpoint'] in (0,1) and extrema[w['endpoint']]==Q(w['value_squared'])==Q(claimed['acceleration_squared_peak'])
        edge=Q(0)
        for depth,index in claimed['cover'][j]:
            assert type(depth) is int and type(index) is int and 0<=depth<=settings['maximum_depth'] and 0<=index<(1<<depth)
            a,b=Q(index,1<<depth),Q(index+1,1<<depth)
            assert a==edge;edge=b;cells+=1
        assert edge==1
        digest.update(record.encoded([[str(x) for x in row] for row in c]));counts['cubic_segments']+=1;counts['exact_constraint_solves']+=2
    assert witness_seen and max_accel==Q(claimed['acceleration_squared_peak'])
    assert digest.hexdigest()==claimed['cubic_coefficients_sha256'] and cells==claimed['leaf_cells']
    assert claimed['refinements']==cells-len(raw)
    for key in ['vehicle_index','native_velocity_jumps_nonzero','native_max_velocity_jump_squared','native_max_endpoint_closure_squared']:
        assert claimed[key]==history[key]
    speed_cap,accel_cap=Q(s['speed_m_s']),Q(s['accel_m_s2'])
    lo,hi=Q(claimed['uniform_dilation_lower']),Q(claimed['uniform_dilation_upper'])
    assert 1<=lo<=hi and hi-lo<=Q(1,10**6)*hi
    assert lo**4<=max(Q(1),lower**2/speed_cap**4,max_accel/accel_cap**2)
    assert hi**4>=max(Q(1),upper**2/speed_cap**4,max_accel/accel_cap**2)
    assert upper/hi**2<=speed_cap**2 and max_accel/hi**4<=accel_cap**2
    status='WITHIN_LIMITS' if upper<=speed_cap**2 and max_accel<=accel_cap**2 else 'EXCEEDS_LIMIT' if lower>speed_cap**2 or max_accel>accel_cap**2 else 'UNRESOLVED'
    assert claimed['native_rate_status']==status
    counts['vehicle_histories']+=1;counts['cover_leaf_partitions']+=cells;counts['dilation_inequalities']+=8


def audit(freeze,settings,study_sha):
    independent_process();roots.ROOT_WIDTH=Q(1,1<<settings['audit_root_width_bits'])
    if record.sha(record.HERE/'results/study.json')!=study_sha:raise ValueError('external study mismatch')
    report=record.load(record.HERE/'results/study.json')
    assert report['version']==record.VERSION and report['freeze_sha256']==freeze and report['status']=='PASS'
    assert report['source_binding_sha256']==record.sha(record.HERE/'source-binding.json')
    assert report['new_measurements']==report['new_independent_maps']==0 and report['source_maps']==12
    assert report['offline_future_dependent_reference'] is True and report['native_mission_rerun_on_reference'] is False
    assert report['native_outcomes_or_frames_changed'] is False and report['pair_separation_requalified'] is False
    assert report['physical_validation'] is False and report['operating_authority']=='none'
    cases,outcomes,timings,configs,nominal=source.parent.checked()
    assert [(r['scenario_id'],r['arm']) for r in report['rows']]==[(s['id'],a) for s in cases for a in source.parent.parent.METHODS]
    counts={key:0 for key in ['quadratic_vector_hull_covers','Sturm_checked_segments','critical_root_brackets','nodal_tangent_checks',
        'C1_internal_joins','constant_stopped_segments','squared_speed_interpolation_samples','acceleration_endpoint_checks','cubic_segments',
        'exact_constraint_solves','vehicle_histories','cover_leaf_partitions','dilation_inequalities']}
    began=time.monotonic();index=0
    for s in cases:
        for arm in source.parent.parent.METHODS:
            if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('audit phase cap')
            row=report['rows'][index];index+=1
            frames,context=source.parent.replay(s,arm,outcomes,timings,configs,nominal)
            assert row['status']=='COMPLETED' and row['fleet']==len(s['vehicles']) and row['map_seed']==s['seed']
            for k,v in context.items():assert row[k]==v
            histories=source.histories(s,frames)
            assert [v['vehicle_index'] for v in row['vehicles']]==list(range(len(histories)))
            for history,vehicle in zip(histories,row['vehicles'],strict=True):inspect(history,vehicle,Q(s['dt_s']),s,settings,counts)
            lo=max(Q(v['uniform_dilation_lower']) for v in row['vehicles']);hi=max(Q(v['uniform_dilation_upper']) for v in row['vehicles'])
            assert (Q(row['fleet_dilation_lower']),Q(row['fleet_dilation_upper']))==(lo,hi)
            assert Q(row['retimed_horizon_lower_s'])==Q(s['horizon_s'])*lo and Q(row['retimed_horizon_upper_s'])==Q(s['horizon_s'])*hi
            assert Q(row['source_horizon_s'])==Q(s['horizon_s']) and Q(row['source_dt_s'])==Q(s['dt_s'])
            assert Q(row['numerical_speed_cap_m_s'])==Q(s['speed_m_s']) and Q(row['numerical_acceleration_cap_m_s2'])==Q(s['accel_m_s2'])
        print({'slots_processed':index,'phase':'audit'},flush=True)
    assert counts['vehicle_histories']==480 and counts['cubic_segments']==38400
    independent_process()
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':freeze,'study_sha256':study_sha,'counts':counts,
        'primary_kernel_imported':False,'old_Sturm_backend_reused':True,'shared_source_replay_and_knot_rule':True,
        'audit_root_width_bits':settings['audit_root_width_bits'],'formal_proof_checker':False,'physical_validation':False,'operating_authority':'none'}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args();settings=record.checked(a.freeze_sha256)
    target=record.HERE/'results/audit.json'
    try:
        if a.mode=='replay' and record.sha(target)!=a.audit_sha256:raise ValueError('external audit mismatch')
        result=audit(a.freeze_sha256,settings,a.study_sha256);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        elif target.read_bytes()!=record.encoded(result):raise AssertionError('exact audit replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        failure=record.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not failure.exists():record.write(failure,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'freeze_sha256':a.freeze_sha256})
        raise


if __name__=='__main__':main()
