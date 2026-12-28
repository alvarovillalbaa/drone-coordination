"""Independent selection, polynomial energy, timing and geometry certificates."""
from collections import Counter
from fractions import Fraction as Q
from math import isqrt
from pathlib import Path
import sys
import service_records as record
import service_inputs as source

PARENT=record.HERE.parent/'serial-roadmap-v1'
sys.path.insert(0,str(PARENT))
geometry=record.module('_task_geometry_audit',PARENT/'route_audit.py')
RULES=['task_id','earliest_deadline','highest_priority','earliest_completion']

def independent_process():
    forbidden={record.HERE/'service_planner.py',record.HERE/'service_study.py',PARENT/'roadmap.py',PARENT/'plan_study.py'}
    for module in list(sys.modules.values()):
        path=getattr(module,'__file__',None)
        if path and Path(path).resolve() in forbidden:raise AssertionError('audit imported primary')

def ceil_root(x,power):
    assert x>=0 and power in [2,4]
    y=isqrt(x.numerator//x.denominator)
    if power==4:y=isqrt(y)
    return y+(y**power<x)

def leg(delta,speed,acceleration,limit,counts):
    d2=sum(x*x for x in delta)
    if not d2:counts['zero_length_path_edges']+=1;return Q(0),Q(0)
    k=max(ceil_root(36*d2/speed**2,2),ceil_root(9216*d2/acceleration**2,4));assert 0<k<=limit
    t=Q(k,4);before=Q(k-1,4)
    assert Q(9,4)*d2<=speed**2*t*t and 36*d2<=acceleration**2*t**4
    assert Q(9,4)*d2>speed**2*before**2 or 36*d2>acceleration**2*before**4
    integral=Q(0)
    for d in delta:
        # dp/dt as a polynomial in u=t/T; integrate its square over 0<=u<=1.
        velocity=[Q(0),6*d/t,-6*d/t]
        integral+=t*sum(a*b/Q(i+j+1) for i,a in enumerate(velocity) for j,b in enumerate(velocity))
        assert 3*d-2*d==d and 6*d-6*d==0
    assert integral==6*d2/(5*t)
    counts['minimal_leg_duration_checks']+=1;counts['polynomial_energy_integrals']+=1;counts['C1_rest_joins']+=1
    return t,integral

def priority(rule,task,finish,vehicle):
    task_id,vehicle_id=task['id'],vehicle['id'];deadline=Q(task['deadline_s'])
    keys={'task_id':(task_id,finish,vehicle_id),'earliest_deadline':(deadline,finish,task_id,vehicle_id),
          'highest_priority':(-Q(task['priority']),deadline,finish,task_id,vehicle_id),
          'earliest_completion':(finish,deadline,task_id,vehicle_id)}
    return keys[rule]

def ledger(s,t,integrals):
    # Divide each physical power contribution separately from the planner expression.
    return [Q(s['hover_w'])/3600*t+Q(s['move_w_per_m_s2'])/3600*x for x in integrals]

def verify(s,plan,pool,spacing,rule,settings,counts):
    assert plan['rule']==rule and plan['spacing_m']==str(spacing)
    tasks=s['tasks'];vehicles=s['vehicles'];positions=[tuple(map(Q,v['position_m'])) for v in vehicles]
    done={};now=Q(0);integrals=[Q(0)]*len(vehicles)
    limits=[Q(s['capacity_wh'])*Q(v['soc'])-Q(s['capacity_wh'])*Q(.15) for v in vehicles]
    end=min([Q(s['horizon_s'])]+[Q(x) for x in [s['faults']['localization_loss_s']] if x is not None])
    assert not geometry.endpoints(source.world(s,positions,0,positions[0]))
    points=geometry.vertices(source.world(s,positions,0,positions[0]),spacing);assert len(points)+2<=settings['maximum_vertices']
    assert len(plan['events'])<=settings['maximum_events'];query_count=0;stopped=False
    for event in plan['events']:
        assert not stopped and len(done)<len(tasks) and event['start_s']==str(now)
        expected=[(ti,vi) for ti,t in enumerate(tasks) if ti not in done and Q(t['arrival_s'])<=now for vi in range(len(vehicles))]
        assert len(event['candidates'])==len(expected);feasible=[]
        for candidate,(ti,vi) in zip(event['candidates'],expected,strict=True):
            assert len(candidate)==4 and all(type(x) is int for x in candidate) and candidate[:2]==[ti,vi]
            _,_,ri,reason=candidate;task=tasks[ti];vehicle=vehicles[vi]
            if Q(task['deadline_s'])<=now:assert ri==-1 and reason==1
            elif task['payload'] not in vehicle['payloads']:assert ri==-1 and reason==2
            else:
                assert 0<=ri<len(pool);r=pool[ri];w=source.world(s,positions,vi,task['position_m']);query_count+=1
                assert type(r['reachable']) is bool
                if not r['reachable']:
                    geometry.check_failed_route({'vehicle':vi,**r},w,0,vi,points,spacing,counts);assert reason==3
                else:
                    assert set(r)=={'reachable','path'}
                    nodes=geometry.check_path(r['path'],w,0,vi,points,spacing,counts);duration=Q(0);increment=Q(0)
                    for a,b in zip(r['path'],r['path'][1:]):
                        dt,di=leg([y-x for x,y in zip(nodes[a],nodes[b])],Q(s['speed_m_s']),Q(s['accel_m_s2']),settings['maximum_leg_ticks'],counts)
                        duration+=dt;increment+=di
                    finish=now+duration+Q(task['service_s']);trial=list(integrals);trial[vi]+=increment
                    expected_reason=4 if finish>Q(task['deadline_s']) or finish>end else 5 if any(e>b for e,b in zip(ledger(s,finish,trial),limits)) else 0
                    assert reason==expected_reason
                    if not reason:feasible.append((priority(rule,task,finish,vehicle),ti,vi,finish,duration,increment))
            counts['candidate_rows']+=1;counts['candidate_reason_'+str(reason)]+=1
        if feasible:
            _,ti,vi,finish,duration,increment=min(feasible)
            assert event=={'kind':'SERVICE','start_s':str(now),'candidates':event['candidates'],'chosen':[ti,vi],
                           'arrival_s':str(now+duration),'finish_s':str(finish)}
            assert Q(tasks[ti]['arrival_s'])<=now and Q(tasks[ti]['service_s'])>0
            positions[vi]=tuple(map(Q,tasks[ti]['position_m']));now=finish;integrals[vi]+=increment;done[ti]=[vi,str(now)]
            counts['task_services']+=1;counts['dwell_intervals']+=1
        else:
            future=sorted(Q(t['arrival_s']) for ti,t in enumerate(tasks) if ti not in done and Q(t['arrival_s'])>now)
            release=future[0] if future else None
            if release is not None and release<=end and all(e<=b for e,b in zip(ledger(s,release,integrals),limits)):
                assert event=={'kind':'WAIT','start_s':str(now),'end_s':str(release),'candidates':event['candidates']}
                now=release;counts['wait_intervals']+=1
            else:
                cause='NO_FUTURE_RELEASE' if release is None else 'CUTOFF_BEFORE_RELEASE' if release>end else 'FLEET_RESERVE_BEFORE_RELEASE'
                assert event=={'kind':'STOP','start_s':str(now),'next_release_s':str(release) if release is not None else None,
                               'reason':cause,'candidates':event['candidates']}
                stopped=True;counts['partial_stops']+=1
        assert now<=end and all(e<=b for e,b in zip(ledger(s,now,integrals),limits));counts['fleet_resource_prefix_checks']+=1
    assert query_count<=settings['maximum_candidate_routes'] and (stopped or len(done)==len(tasks))
    ordered=sorted(tasks,key=lambda t:(t['arrival_s'],t['id']))
    lower=max(Q(t['arrival_s'])+sum(Q(v['service_s']) for v in ordered[j:]) for j,t in enumerate(ordered))
    impossible=lower>end or any(e>b for e,b in zip(ledger(s,lower,[Q(0)]*len(vehicles)),limits))
    assert plan=={'rule':rule,'spacing_m':str(spacing),'status':'COMPLETE' if len(done)==len(tasks) else 'PARTIAL',
        'events':plan['events'],'prefix_end_s':str(now),'completion_time_s':str(now) if len(done)==len(tasks) else None,
        'source_cutoff_s':str(end),'service_only_lower_bound_s':str(lower),'all_active_serial_full_service_necessary_bound_failed':impossible,
        'tasks':[{'task_index':ti,'vehicle_index':done[ti][0] if ti in done else None,'finish_s':done[ti][1] if ti in done else None} for ti in range(len(tasks))],
        'vehicles':[{'vehicle_index':vi,'position_m':list(map(str,positions[vi])),'speed_squared_integral_m2_s':str(integrals[vi]),
                     'energy_wh':str(ledger(s,now,integrals)[vi]),'usable_to_reserve_wh':str(limits[vi])} for vi in range(len(vehicles))]}
    assert not impossible or len(done)<len(tasks)
    counts['planning_rows']+=1;counts['retained_task_rows']+=len(tasks);counts['terminal_vehicle_ledgers']+=len(vehicles)
