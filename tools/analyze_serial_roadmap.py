"""Complete plan,leg and refusal tables for the fixed endpoint contracts."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
import json
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/serial-roadmap-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import routed_records as record
import route_audit
FREEZE='1a4552e4d2fd20b4387878f0f855647ca73c414a6999b4fbe05a689020c91b2b'
COLUMNS={
 'serial-roadmap-plans.csv':['slot','scenario_id','arm','fleet','spacing_m','status','source_geometry_status','within_source_horizon','arrival_time_s','leg_count','endpoint_witness_count','failed_subset_states','zero_displacement_vehicles'],
 'serial-roadmap-legs.csv':['slot','spacing_m','leg_index','vehicle','move_index','start_s','duration_s','end_s','from_x_m','from_y_m','to_x_m','to_y_m','distance_squared_m2','peak_speed_squared_m2_s2','peak_acceleration_squared_m2_s4'],
 'serial-roadmap-endpoint-refusals.csv':['slot','spacing_m','witness_index','epoch','kind','vehicle','axis','rectangle','pair','exact_value'],
 'serial-roadmap-family-refusals.csv':['slot','spacing_m','mask','vehicle','reachable','path_vertex_ids','blocked_endpoint','closed_cut_base64']}


def analyze():
    record.checked(FREEZE);study=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert study['status']==audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json')
    tables={name:[] for name in COLUMNS};groups=[]
    for spacing in ['8','4']:
        statuses=Counter();arrivals=[];within=source_bad_replaced=source_clear_without_plan=legs=0
        for slot,row in enumerate(study['rows']):
            world=record.unpacked_world(row['world']);plan=next(p for p in row['plans'] if p['spacing_m']==spacing);status=plan['status'];statuses[status]+=1
            if status=='PLANNED':
                arrivals.append(Q(plan['arrival_time_s']));within+=plan['within_source_horizon'];source_bad_replaced+=row['source_geometry_status']=='VIOLATION';legs+=len(plan['legs'])
            else:source_clear_without_plan+=row['source_geometry_status']=='CLEAR'
            tables['serial-roadmap-plans.csv'].append({'slot':slot,'scenario_id':row['scenario_id'],'arm':row['arm'],'fleet':row['fleet'],
                'spacing_m':spacing,'status':status,'source_geometry_status':row['source_geometry_status'],
                'within_source_horizon':plan.get('within_source_horizon',''),'arrival_time_s':plan.get('arrival_time_s',''),
                'leg_count':len(plan.get('legs',[])),'endpoint_witness_count':len(plan.get('endpoint_witnesses',[])),
                'failed_subset_states':len(plan.get('closed_subset_states',[])),
                'zero_displacement_vehicles':sum(a==b for a,b in zip(world['starts'],world['goals']))})
            if status=='PLANNED':
                points=route_audit.vertices(world,Q(spacing))
                for index,leg in enumerate(plan['legs']):
                    move=plan['moves'][leg['move_index']];i=move['vehicle'];nodes=points+[world['starts'][i],world['goals'][i]]
                    a,b=[nodes[k] for k in move['path'][leg['edge_index']:leg['edge_index']+2]];d2=sum((x-y)**2 for x,y in zip(a,b));t=Q(leg['duration_quarters'],4)
                    tables['serial-roadmap-legs.csv'].append(dict(zip(COLUMNS['serial-roadmap-legs.csv'],[
                        slot,spacing,index,i,leg['move_index'],str(Q(leg['start_quarter'],4)),str(t),str(Q(leg['start_quarter'],4)+t),
                        *map(str,a),*map(str,b),str(d2),str(Q(9,4)*d2/t**2),str(36*d2/t**4)])))
            for index,w in enumerate(plan.get('endpoint_witnesses',[])):
                tables['serial-roadmap-endpoint-refusals.csv'].append(dict(zip(COLUMNS['serial-roadmap-endpoint-refusals.csv'],[
                    slot,spacing,index,w['epoch'],w['kind'],w.get('vehicle',''),w.get('axis',''),w.get('rectangle',''),
                    json.dumps(w['pair'],separators=(',',':')) if 'pair' in w else '',w.get('value',w.get('distance_squared',''))])))
            for entry in plan.get('closed_subset_states',[]):
                for attempt in entry['attempts']:
                    tables['serial-roadmap-family-refusals.csv'].append(dict(zip(COLUMNS['serial-roadmap-family-refusals.csv'],[
                        slot,spacing,entry['mask'],attempt['vehicle'],attempt['reachable'],
                        json.dumps(attempt['path'],separators=(',',':')) if 'path' in attempt else '',
                        attempt.get('blocked_endpoint',''),attempt.get('closed_cut_base64','')])))
        groups.append({'spacing_m':spacing,'statuses':{s:statuses[s] for s in ['ENDPOINT_INFEASIBLE','NO_SERIAL_ROADMAP','PLANNED']},
            'within_source_horizon':within,'source_violating_paths_with_new_endpoint_reference':source_bad_replaced,
            'source_clear_cases_without_family_plan':source_clear_without_plan,'analytic_legs':legs,
            'arrival_min_s':str(min(arrivals)) if arrivals else None,'arrival_max_s':str(max(arrivals)) if arrivals else None})
    payloads={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=COLUMNS[name],lineterminator='\n');writer.writeheader();writer.writerows(rows)
        payloads[name]=stream.getvalue().encode()
    result={'status':'PASS','version':record.VERSION,'pins':{n:record.sha(STAGE/n) for n in ['freeze.json','source-binding.json','results/study.json','results/audit.json']},
        'groups':groups,'audit_counts':audit['counts'],'source_slots':96,'planning_rows':192,'new_measurements':0,
        'CSV':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'data_rows':len(tables[n])} for n,raw in payloads.items()},
        'only_source_endpoints_preserved':True,'native_mission_rerun':False,'physical_validation':False,'operating_authority':'none'}
    return result,tables,payloads


def main(check):
    analysis,_,payloads=analyze();payloads['serial-roadmap-analysis.json']=record.encoded(analysis)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as f:f.write(raw)
    print({'status':'PASS','groups':analysis['groups'],'audit_counts':analysis['audit_counts'],'CSV':analysis['CSV']})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
