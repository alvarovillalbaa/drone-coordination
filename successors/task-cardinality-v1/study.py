"""All48count questions,192parent witnesses and complete proof catalogue."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import time
import inherit
import record
import search
def execute(pin,p,mode):
    began=time.monotonic(); source=inherit.shared(); cases=source.inputs(); old=inherit.parent(); rows=[]; catalogue=[]; trees=[]; comparisons=[]; legacy_actions=0
    for s in cases:
        for spacing in p['grid_spacings_m']:
            ctx=search.Context(s,Q(spacing),p,catalogue); seeds=[]
            parents=[r for r in old['rows'] if r['scenario_id']==s['id'] and r['plan']['spacing_m']==spacing]
            if len(parents)!=4: raise ValueError('complete parent role coverage')
            for row in parents:
                plan=row['plan']; events=[e for e in plan['events'] if e['kind']=='SERVICE']; sequence=[tuple(e['chosen']) for e in events]
                witness=ctx.witness(sequence); legacy_actions+=len(sequence)
                if len(sequence)!=sum(t['finish_s'] is not None for t in plan['tasks']): raise ValueError('legacy service count differs')
                for new,before in zip(witness['events'],events,strict=True):
                    if new['start_s']>Q(before['start_s']) or new['finish_s']>Q(before['finish_s']): raise ValueError('left shift worsens legacy service timing')
                    candidate=next(c for c in before['candidates'] if c[:2]==before['chosen'])
                    if catalogue[new['route_index']]['route']!=old['route_pool'][candidate[2]]: raise ValueError('parent selected route parity differs')
                seeds.append((sequence,witness['prefix_end_s'],plan['rule']))
            seed=min(seeds,key=lambda v:(-len(v[0]),v[1],v[2])); result,tree=search.solve(ctx,seed[0]); rid=s['id']+':grid:'+spacing
            rows.append({'row_id':rid,'scenario_id':s['id'],'spacing_m':spacing,'fleet':len(s['vehicles']),'source_tasks':len(s['tasks']),
                'parent_best_attained_count':len(seed[0]),'parent_seed_rule':seed[2],**result})
            trees.append({'row_id':rid,'tree':tree})
            for parent in parents:
                plan=parent['plan']; n=sum(t['finish_s'] is not None for t in plan['tasks'])
                comparisons.append({'row_id':rid,'rule':plan['rule'],'old_completed_count':n,'old_status':plan['status'],
                    'new_attained_count':result['attained_count'],'certified_upper_count':result['certified_upper_count'],
                    'attained_count_gain':result['attained_count']-n,'fair_online_comparison':False})
            print(json.dumps({'row_id':rid,'lower':result['attained_count'],'upper':result['certified_upper_count'],
                'expanded':result['search_expanded_states'],'routes':result['source_route_queries']}),flush=True)
            if time.monotonic()-began>p['phase_wall_seconds']: raise ValueError('phase wall cap')
    payload={'route_catalogue':catalogue,'roots':trees}; binding=record.proof(payload,mode)
    def leaves(node):
        return Counter({node['kind']:1})+sum((leaves(a['child']) for a in node.get('actions',[]) if a['child'] is not None),Counter())
    node_counts=sum((leaves(t['tree']) for t in trees),Counter())
    counts={'source_scenarios':len(cases),'source_maps':len({s['seed'] for s in cases}),'source_tasks':sum(len(s['tasks']) for s in cases),
        'count_cases':len(rows),'retained_task_slots':sum(r['source_tasks'] for r in rows),'parent_reference_roles':len(comparisons),
        'parent_selected_services_checked':legacy_actions,'route_contexts':len(catalogue),'proof_node_kinds':dict(node_counts),
        'count_statuses':dict(Counter(r['count_status'] for r in rows)),'witness_statuses':dict(Counter(r['witness']['status'] for r in rows)),
        'attained_services':sum(r['attained_count'] for r in rows),'certified_upper_services':sum(r['certified_upper_count'] for r in rows),
        'best_parent_count_improvements':sum(r['attained_count']>r['parent_best_attained_count'] for r in rows)}
    if (len(cases),len(rows),counts['retained_task_slots'],len(comparisons),legacy_actions)!=(24,48,240,192,785): raise ValueError('complete source matrix cardinality')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_study_sha256':inherit.PINS['results/study.json'],
        'parent_audit_sha256':inherit.PINS['results/audit.json'],'counts':counts,'rows':rows,'baseline_comparisons':comparisons,
        'proof':binding,'unit_roles':p['unit_roles'],'limits':p['limits'],'new_measurements':0,'new_maps':0,'offline_complete_task_knowledge':True,
        'fair_online_or_native_policy_comparison':False,'arbitrary_motion_optimality':False,'makespan_or_energy_optimality':False,
        'physical_validation':False,'operating_authority':'none'}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256'); a=parser.parse_args()
    p=record.checked(a.freeze_sha256)
    if a.mode=='capture': record.write(record.HERE/'results/first-study-attempt.json',{'freeze_sha256':a.freeze_sha256,'preserve_on_failure':True})
    value=execute(a.freeze_sha256,p,a.mode); path=record.HERE/'results/study.json'
    if a.mode=='capture': record.write(path,value)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(value): raise ValueError('exact study replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':value['counts']},sort_keys=True))
