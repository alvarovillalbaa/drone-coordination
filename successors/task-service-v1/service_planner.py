"""One moving vehicle, full-fleet hover and explicit service dwell."""
from collections import Counter
from fractions import Fraction as Q
import service_records as record
import service_inputs as source

roadmap=record.module('_task_primary_roadmap',record.HERE.parent/'serial-roadmap-v1/roadmap.py')
RULES=['task_id','earliest_deadline','highest_priority','earliest_completion']
REASONS=['FEASIBLE','EXPIRED','PAYLOAD','ROUTE','TIME','ENERGY']

def key(rule,task,finish,vehicle):
    if rule=='task_id':return task['id'],finish,vehicle['id']
    if rule=='earliest_deadline':return Q(task['deadline_s']),finish,task['id'],vehicle['id']
    if rule=='highest_priority':return -Q(task['priority']),Q(task['deadline_s']),finish,task['id'],vehicle['id']
    if rule=='earliest_completion':return finish,Q(task['deadline_s']),task['id'],vehicle['id']
    raise ValueError('unknown task rule')

def service_lower_bound(s):
    t=Q(0)
    for task in sorted(s['tasks'],key=lambda x:(x['arrival_s'],x['id'])):t=max(t,Q(task['arrival_s']))+Q(task['service_s'])
    return t

def travel(world,route,points,settings):
    # Caller supplies moving endpoints in its last two point entries.
    nodes=points
    duration=Q(0);integral=Q(0)
    for a,b in zip(route['path'],route['path'][1:]):
        d2=sum((x-y)**2 for x,y in zip(nodes[a],nodes[b]))
        ticks=roadmap.minimum_ticks(d2,world['speed_cap'],world['acceleration_cap'],settings['maximum_leg_ticks'])
        if ticks:
            t=Q(ticks,4);duration+=t;integral+=6*d2/(5*t)
    return duration,integral

def plan(s,rule,spacing,settings,intern):
    if rule not in RULES:raise ValueError('unknown task rule')
    tasks=s['tasks'];vehicles=s['vehicles'];positions=[tuple(map(Q,v['position_m'])) for v in vehicles]
    now=Q(0);integrals=[Q(0)]*len(vehicles);done={};events=[];queries=0
    limits=[source.budget(s,v) for v in vehicles];end=source.cutoff(s)
    assert all(x>=0 for x in limits)
    initial=source.world(s,positions,0,positions[0]);assert not roadmap.endpoint_witnesses(initial)
    points,neighbors=roadmap.grid(initial,spacing)
    assert len(points)+2<=settings['maximum_vertices']
    while len(done)<len(tasks):
        if len(events)>=settings['maximum_events']:raise ValueError('event cap')
        candidates=[];feasible=[]
        for ti,task in enumerate(tasks):
            if ti in done or Q(task['arrival_s'])>now:continue
            for vi,vehicle in enumerate(vehicles):
                ri=-1;reason=0;finish=None;increment=None
                if Q(task['deadline_s'])<=now:reason=1
                elif task['payload'] not in vehicle['payloads']:reason=2
                else:
                    w=source.world(s,positions,vi,task['position_m'])
                    r=roadmap.route(w,0,vi,points,neighbors,Counter());queries+=1
                    if queries>settings['maximum_candidate_routes']:raise ValueError('route cap')
                    ri=intern(r)
                    if not r['reachable']:reason=3
                    else:
                        duration,increment=travel(w,r,points+[positions[vi],tuple(map(Q,task['position_m']))],settings)
                        finish=now+duration+Q(task['service_s']);trial=list(integrals);trial[vi]+=increment
                        if finish>min(Q(task['deadline_s']),end):reason=4
                        elif any(e>b for e,b in zip(source.energy(s,finish,trial),limits)):reason=5
                        else:feasible.append((key(rule,task,finish,vehicle),ti,vi,finish,duration,increment))
                candidates.append([ti,vi,ri,reason])
        if feasible:
            _,ti,vi,finish,duration,increment=min(feasible)
            events.append({'kind':'SERVICE','start_s':str(now),'candidates':candidates,'chosen':[ti,vi],
                           'arrival_s':str(now+duration),'finish_s':str(finish)})
            now=finish;integrals[vi]+=increment;positions[vi]=tuple(map(Q,tasks[ti]['position_m']));done[ti]=[vi,str(now)]
        else:
            future=[Q(t['arrival_s']) for ti,t in enumerate(tasks) if ti not in done and Q(t['arrival_s'])>now]
            release=min(future) if future else None
            if release is not None and release<=end and all(e<=b for e,b in zip(source.energy(s,release,integrals),limits)):
                events.append({'kind':'WAIT','start_s':str(now),'end_s':str(release),'candidates':candidates});now=release
            else:
                reason='NO_FUTURE_RELEASE' if release is None else 'CUTOFF_BEFORE_RELEASE' if release>end else 'FLEET_RESERVE_BEFORE_RELEASE'
                events.append({'kind':'STOP','start_s':str(now),'next_release_s':str(release) if release is not None else None,
                               'reason':reason,'candidates':candidates});break
    complete=len(done)==len(tasks);lower=service_lower_bound(s)
    impossible=lower>end or any(e>b for e,b in zip(source.energy(s,lower,[Q(0)]*len(vehicles)),limits))
    return {'rule':rule,'spacing_m':str(spacing),'status':'COMPLETE' if complete else 'PARTIAL',
        'events':events,'prefix_end_s':str(now),'completion_time_s':str(now) if complete else None,
        'source_cutoff_s':str(end),'service_only_lower_bound_s':str(lower),'all_active_serial_full_service_necessary_bound_failed':impossible,
        'tasks':[{'task_index':ti,'vehicle_index':done[ti][0] if ti in done else None,'finish_s':done[ti][1] if ti in done else None} for ti in range(len(tasks))],
        'vehicles':[{'vehicle_index':vi,'position_m':list(map(str,positions[vi])),'speed_squared_integral_m2_s':str(integrals[vi]),
                     'energy_wh':str(source.energy(s,now,integrals)[vi]),'usable_to_reserve_wh':str(limits[vi])} for vi in range(len(vehicles))]}
