"""Every reference,task,vehicle,event and candidate retained in exact tables."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/task-service-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import service_records as record
import service_inputs as source
FREEZE='ab442316a5fc6cc905ab52e2cd2f556322dc262996f4798f1308e9dbf2bf4857'
REASONS=['FEASIBLE','EXPIRED','PAYLOAD','ROUTE','TIME','ENERGY']
COLUMNS={
 'task-service-plans.csv':['slot','scenario_id','fleet','rule','spacing_m','status','tasks_completed','tasks_total','area_completed_m2','area_total_m2','prefix_end_s','completion_time_s','cutoff_s','service_only_lower_bound_s','all_active_serial_bound_failed','complete_energy_wh','partial_prefix_energy_wh'],
 'task-service-tasks.csv':['slot','scenario_id','rule','spacing_m','task_index','task_id','x_m','y_m','arrival_s','deadline_s','service_s','priority','payload','area_m2','completed','vehicle_index','finish_s','terminal_candidate_reasons'],
 'task-service-vehicles.csv':['slot','scenario_id','rule','spacing_m','vehicle_index','x_m','y_m','speed_squared_integral_m2_s','prefix_energy_wh','usable_to_reserve_wh','reserve_margin_wh'],
 'task-service-events.csv':['slot','event_index','kind','start_s','end_s','task_index','vehicle_index','arrival_s','stop_reason'],
 'task-service-candidates.csv':['slot','event_index','task_index','vehicle_index','route_pool_index','reason']}

def analyze():
    record.checked(FREEZE);study=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert study['status']==audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json')
    cases={s['id']:s for s in source.inputs()};tables={n:[] for n in COLUMNS};groups=[]
    for slot,row in enumerate(study['rows']):
        s=cases[row['scenario_id']];p=row['plan'];done=sum(t['finish_s'] is not None for t in p['tasks']);energy=sum(Q(v['energy_wh']) for v in p['vehicles'])
        area=sum(Q(s['tasks'][t['task_index']]['area_m2']) for t in p['tasks'] if t['finish_s'] is not None)
        tables['task-service-plans.csv'].append(dict(zip(COLUMNS['task-service-plans.csv'],[
            slot,s['id'],row['fleet'],p['rule'],p['spacing_m'],p['status'],done,len(s['tasks']),str(area),str(sum(Q(t['area_m2']) for t in s['tasks'])),
            p['prefix_end_s'],p['completion_time_s'] or '',p['source_cutoff_s'],p['service_only_lower_bound_s'],p['all_active_serial_full_service_necessary_bound_failed'],
            str(energy) if p['status']=='COMPLETE' else '',str(energy) if p['status']=='PARTIAL' else ''])))
        last=p['events'][-1] if p['events'] else None
        for t in p['tasks']:
            task=s['tasks'][t['task_index']];complete=t['finish_s'] is not None
            reasons=sorted({REASONS[c[3]] for c in last['candidates'] if c[0]==t['task_index']}) if not complete and last else []
            if not complete and Q(task['arrival_s'])>Q(p['prefix_end_s']):reasons=['NOT_ARRIVED_AT_STOP']
            tables['task-service-tasks.csv'].append(dict(zip(COLUMNS['task-service-tasks.csv'],[
                slot,s['id'],p['rule'],p['spacing_m'],t['task_index'],task['id'],*map(lambda x:str(Q(x)),task['position_m']),
                *[str(Q(task[k])) for k in ['arrival_s','deadline_s','service_s','priority']],task['payload'],str(Q(task['area_m2'])),
                complete,t['vehicle_index'] if complete else '',t['finish_s'] or '', '|'.join(reasons)])))
        for v in p['vehicles']:
            tables['task-service-vehicles.csv'].append(dict(zip(COLUMNS['task-service-vehicles.csv'],[
                slot,s['id'],p['rule'],p['spacing_m'],v['vehicle_index'],*v['position_m'],v['speed_squared_integral_m2_s'],v['energy_wh'],v['usable_to_reserve_wh'],str(Q(v['usable_to_reserve_wh'])-Q(v['energy_wh']))])))
        for ei,event in enumerate(p['events']):
            chosen=event.get('chosen',['',''])
            tables['task-service-events.csv'].append(dict(zip(COLUMNS['task-service-events.csv'],[
                slot,ei,event['kind'],event['start_s'],event.get('finish_s',event.get('end_s',event['start_s'])),*chosen,event.get('arrival_s',''),event.get('reason','')])))
            for c in event['candidates']:
                tables['task-service-candidates.csv'].append(dict(zip(COLUMNS['task-service-candidates.csv'],[slot,ei,*c[:3],REASONS[c[3]]])))
    for rule in record.load(STAGE/'protocol.json')['rules']:
        for spacing in ['8','4']:
            selected=[r for r in tables['task-service-plans.csv'] if r['rule']==rule and r['spacing_m']==spacing];assert len(selected)==24
            statuses=Counter(r['status'] for r in selected);times=[Q(r['completion_time_s']) for r in selected if r['status']=='COMPLETE']
            groups.append({'rule':rule,'spacing_m':spacing,'plans':24,'complete':statuses['COMPLETE'],'partial':statuses['PARTIAL'],
                'zero_completion':sum(r['tasks_completed']==0 for r in selected),'tasks_completed':sum(r['tasks_completed'] for r in selected),'tasks_total':120,
                'all_active_serial_bound_failed':sum(r['all_active_serial_bound_failed'] for r in selected),
                'complete_time_min_s':str(min(times)) if times else None,'complete_time_max_s':str(max(times)) if times else None,
                'prefix_end_min_s':str(min(Q(r['prefix_end_s']) for r in selected)),'prefix_end_max_s':str(max(Q(r['prefix_end_s']) for r in selected))})
    raw={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=COLUMNS[name],lineterminator='\n');writer.writeheader();writer.writerows(rows);raw[name]=stream.getvalue().encode()
    result={'status':'PASS','version':record.VERSION,'pins':{n:record.sha(STAGE/n) for n in ['freeze.json','source-binding.json','results/study.json','results/audit.json']},
        'groups':groups,'audit_counts':audit['counts'],'source_scenarios':24,'source_maps':12,'planning_rows':192,'retained_task_slots':960,
        'CSV':{n:{'sha256':hashlib.sha256(v).hexdigest(),'data_rows':len(tables[n])} for n,v in raw.items()},
        'comparison':'Descriptive deterministic new-rule reference results on exposed fixtures;no native policy or physical comparison.',
        'energy_boundary':'COMPLETE energy ends at full service;PARTIAL energy covers only checked prefix. Do not pool or rank these as equal missions.',
        'native_policy_comparison':False,'new_measurements':0,'physical_validation':False,'operating_authority':'none'}
    return result,tables,raw

def main(check):
    analysis,_,payloads=analyze();payloads['task-service-analysis.json']=record.encoded(analysis)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as f:f.write(raw)
    print({'status':'PASS','groups':analysis['groups'],'audit_counts':analysis['audit_counts'],'CSV':analysis['CSV']})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
