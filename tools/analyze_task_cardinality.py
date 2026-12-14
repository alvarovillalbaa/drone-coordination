"""Complete count,witness,baseline,route and proof tables,without search imports."""
import argparse
from collections import Counter
import csv
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]; STAGE=OWNER/'successors/task-cardinality-v1'; OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE))
import inherit
import record
FREEZE='aaac22711e58128444c0ff471877d97b82970e008bf4ceb8bd6528863348b1e5'
STUDY='443c74d3ff87ae0cda49222cb4562c494c54b2da65d66d3b38aa7dd3983e8938'
AUDIT='0db48247fd6a2f308e8312702b763c0b57be093dde15ea1479dcccc53068292d'
ACTION_FIELDS=['row_id','node_path','task_index','vehicle_index','route_index','reason_code','child_certified_upper']
def csv_bytes(rows,fields=None):
    output=io.StringIO(newline=''); writer=csv.DictWriter(output,fields or list(rows[0]),lineterminator='\n'); writer.writeheader(); writer.writerows(rows); return output.getvalue().encode()
def analyze():
    p=record.checked(FREEZE); report=record.load(STAGE/'results/study.json'); audit=record.load(STAGE/'results/audit.json')
    assert STUDY is not None and AUDIT is not None and record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    assert report['status']==audit['status']=='PASS' and audit['study_sha256']==STUDY and report['counts']==audit['summary']
    payload=record.read_proof(report['proof']); source=inherit.shared(); cases={s['id']:s for s in source.inputs()}
    summaries,tasks,vehicles,routes,nodes,actions=[],[],[],[],[],[]; refusal=Counter()
    for row,root in zip(report['rows'],payload['roots'],strict=True):
        rid=row['row_id']; s=cases[row['scenario_id']]; w=row['witness']
        summaries.append({k:row[k] for k in ['row_id','scenario_id','spacing_m','fleet','source_tasks','parent_best_attained_count','parent_seed_rule',
            'attained_count','certified_upper_count','count_gap','count_status','witness_origin','search_expanded_states','source_route_queries']}|
            {'witness_status':w['status'],'prefix_end_s_exact':w['prefix_end_s'],'completion_time_s_exact':w['completion_time_s'] if w['completion_time_s'] is not None else 'NA',
            'root_relaxed_upper':root['tree']['bound']['upper_count'],'root_effective_cap_s_exact':root['tree']['bound']['effective_time_cap_s']})
        for original,task in zip(s['tasks'],w['tasks'],strict=True):
            tasks.append({'row_id':rid,'task_index':task['task_index'],'source_task_id':original['id'],'source_payload':original['payload'],
                'source_release_s':original['arrival_s'],'source_deadline_s':original['deadline_s'],'source_dwell_s':original['service_s'],
                'served':task['finish_s'] is not None,'vehicle_index':task['vehicle_index'] if task['vehicle_index'] is not None else 'NA',
                'finish_s_exact':task['finish_s'] if task['finish_s'] is not None else 'NA'})
        for vehicle in w['vehicles']:
            vehicles.append({'row_id':rid,'vehicle_index':vehicle['vehicle_index'],'x_m_exact':vehicle['position_m'][0],'y_m_exact':vehicle['position_m'][1],
                'speed_squared_integral_m2_s_exact':vehicle['speed_squared_integral_m2_s'],'prefix_energy_Wh_exact':vehicle['energy_wh'],
                'usable_to_reserve_Wh_exact':vehicle['usable_to_reserve_wh'],'prefix_end_s_exact':w['prefix_end_s'],'full_completion':w['status']=='COMPLETE'})
        def visit(node,path):
            state=node['state']; bound=node['bound']
            nodes.append({'row_id':rid,'node_path':path,'kind':node['kind'],'completed_mask':state[0],'locations':','.join(map(str,state[1])),
                'time_s_exact':state[2],'motion_integrals_exact':','.join(state[3]),'relaxed_upper_count':bound['upper_count'],
                'certified_upper_count':node['certified_upper'],'effective_cap_s_exact':bound['effective_time_cap_s'],
                'relaxation_labels':bound['relaxation_labels'],'relaxation_sha256':bound['relaxation_sha256'],
                'open_reason':node.get('reason','NA'),'enumerated_actions':len(node.get('actions',[]))})
            for i,a in enumerate(node.get('actions',[])):
                ti,vi,ri,reason=a['attempt']; refusal[reason]+=1
                actions.append({'row_id':rid,'node_path':path,'task_index':ti,'vehicle_index':vi,'route_index':ri,'reason_code':reason,
                    'child_certified_upper':a['child']['certified_upper'] if a['child'] is not None else 'NA'})
                if a['child'] is not None: visit(a['child'],path+'/'+str(i))
        visit(root['tree'],'root')
    for i,entry in enumerate(payload['route_catalogue']):
        route=entry['route']
        routes.append({'route_index':i,'scenario_id':entry['scenario_id'],'spacing_m':entry['spacing_m'],'locations':','.join(map(str,entry['locations'])),
            'task_index':entry['task_index'],'vehicle_index':entry['vehicle_index'],'reachable':route['reachable'],
            'path_indices':','.join(map(str,route['path'])) if route['reachable'] else 'NA','blocked_endpoint':route.get('blocked_endpoint','NA'),
            'closed_cut_base64':route.get('closed_cut_base64','NA'),'route_sha256':record.digest(route)})
    comparisons=report['baseline_comparisons']
    tables={'task-cardinality-counts.csv':summaries,'task-cardinality-tasks.csv':tasks,'task-cardinality-vehicles.csv':vehicles,
        'task-cardinality-baselines.csv':comparisons,'task-cardinality-routes.csv':routes,'task-cardinality-nodes.csv':nodes,'task-cardinality-actions.csv':actions}
    payloads={n:csv_bytes(rows,ACTION_FIELDS if n.endswith('actions.csv') else None) for n,rows in tables.items()}
    result={'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,'study_sha256':STUDY,'audit_sha256':AUDIT,'counts':report['counts'],
        'grid_groups':[{'spacing_m':spacing,'count_statuses':dict(Counter(r['count_status'] for r in report['rows'] if r['spacing_m']==spacing)),
            'attained_services':sum(r['attained_count'] for r in report['rows'] if r['spacing_m']==spacing),
            'certified_upper_services':sum(r['certified_upper_count'] for r in report['rows'] if r['spacing_m']==spacing),
            'best_parent_improvements':sum(r['attained_count']>r['parent_best_attained_count'] for r in report['rows'] if r['spacing_m']==spacing)} for spacing in p['grid_spacings_m']],
        'improved_cases':[r for r in summaries if r['attained_count']>r['parent_best_attained_count']],
        'open_cases':[r for r in summaries if r['count_gap']>0],
        'baseline_gain_distribution':dict(Counter(str(r['attained_count_gain']) for r in comparisons)),
        'proof_refusal_codes':{str(k):v for k,v in sorted(refusal.items())},
        'CSV_rows':{n:len(rows) for n,rows in tables.items()},'CSV_cells':sum(len(r) for rows in tables.values() for r in rows),
        'new_measurements':0,'offline_complete_task_knowledge':True,'fair_online_or_native_policy_comparison':False,
        'arbitrary_motion_optimality':False,'makespan_or_energy_optimality':False,'physical_validation':False,'limits':p['limits']}
    return result,tables,payloads
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); a=parser.parse_args()
    result,tables,payloads=analyze(); payloads['task-cardinality-analysis.json']=record.encoded(result)
    for name,raw in payloads.items():
        if a.check: assert (OUT/name).read_bytes()==raw
        else:
            with (OUT/name).open('xb') as stream: stream.write(raw)
    print({'status':'PASS','counts':result['counts'],'CSV_rows':result['CSV_rows'],'CSV_cells':result['CSV_cells']})
