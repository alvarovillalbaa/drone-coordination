"""Full header/route refusals and focused actual-proof corruption controls."""
import argparse
from collections import Counter
import copy
from datetime import datetime,timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]; STAGE=OWNER/'successors/task-cardinality-v1'; OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE)); sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import audit as domain
import inherit
import record
from analyze_task_cardinality import FREEZE,STUDY,AUDIT
def emit(name,value,check):
    path=OUT/('task-cardinality-'+name+'.json')
    if check: assert path.read_bytes()==record.encoded(value)
    else: record.write(path,value)
def negative(check=False):
    original=record.load(STAGE/'results/study.json'); payload=record.read_proof(original['proof']); p=record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    assert record.pack(domain.verify(original,FREEZE,STUDY))==record.load(STAGE/'results/audit.json')
    def route(d,t):
        first=t['route_catalogue'][0]['route']
        if first['reachable']: first['path'][0]=-1
        else: first['blocked_endpoint']='invented'
    mutations=[('physical-promotion',lambda d,t:d.update(physical_validation=True)),
        ('fair-online-promotion',lambda d,t:d.update(fair_online_or_native_policy_comparison=True)),
        ('arbitrary-motion-promotion',lambda d,t:d.update(arbitrary_motion_optimality=True)),
        ('makespan-optimality-promotion',lambda d,t:d.update(makespan_or_energy_optimality=True)),
        ('wrong-energy-unit',lambda d,t:d['unit_roles'].update(energy='kWh')),
        ('parent-identity-forged',lambda d,t:d.update(parent_study_sha256='0'*64)),
        ('canonical-route-corrupted',route),('route-location-context-corrupted',lambda d,t:t['route_catalogue'][0]['locations'].__setitem__(0,999))]
    checks=[]
    def refused(name,scope,call):
        try: call()
        except ValueError as error: checks.append({'case':name,'scope':scope,'rejected':True,'structured_errors':[{'code':'task_cardinality_domain_rejection','message':str(error)}]})
        else: raise AssertionError('corruption admitted:'+name)
    for name,mutate in mutations:
        fake,altered=copy.deepcopy(original),copy.deepcopy(payload); mutate(fake,altered); assert fake!=original or altered!=payload
        raw=record.encoded(altered); fake['proof'].update(canonical_sha256=record.digest(altered),canonical_bytes=len(raw))
        refused(name,'whole_report_or_route',lambda:domain.verify(fake,FREEZE,STUDY,supplied_proof=altered))
    cases={s['id']:s for s in inherit.shared().inputs()}
    def descendants(node):
        yield node
        for a in node.get('actions',[]):
            if a['child'] is not None: yield from descendants(a['child'])
    all_nodes=[(row,n) for row,root in zip(original['rows'],payload['roots'],strict=True) for n in descendants(root['tree'])]
    first_bound=next((r,n) for r,n in all_nodes if n['kind']=='BOUND')
    branch=next((r,n) for r,n in all_nodes if n['kind']=='BRANCH')
    feasible=next((r,n) for r,n in all_nodes if n['kind']=='BRANCH' and any(a['child'] is not None for a in n['actions']))
    focused=[('relaxed-time-cap-inflated',first_bound,'cap'),('certified-count-inflated',first_bound,'count'),
        ('branch-action-omitted',branch,'action'),('feasible-successor-omitted',feasible,'child')]
    for name,(row,node),kind in focused:
        ctx=domain.Context(cases[row['scenario_id']],Q(row['spacing_m']),p,Counter()); fake=copy.deepcopy(node)
        # Only this actual node's queried contexts are needed before the seeded
        # corruption is rejected. This is a focused proof check,not a full replay.
        for index in sorted({a['attempt'][2] for a in node.get('actions',[]) if a['attempt'][2]>=0}): ctx.route(index,payload['route_catalogue'][index])
        if kind=='cap': fake['bound']['effective_time_cap_s']=str(Q(fake['bound']['effective_time_cap_s'])+1)
        elif kind=='count': fake['certified_upper']+=1
        elif kind=='action': fake['actions'].pop()
        else: next(a for a in fake['actions'] if a['child'] is not None)['child']=None
        raw=node['state']; state=(raw[0],tuple(raw[1]),Q(raw[2]),tuple(map(Q,raw[3])))
        refused(name,'focused_proof_node',lambda:ctx.tree(fake,state,row,Counter()))
    value={'status':'PASS','positive_baseline_recomputed':True,'whole_report_or_route_corruptions_refused':8,
        'focused_proof_corruptions_refused':4,'total_corruptions_refused':len(checks),'checks':checks,'checker_sha256':record.sha(Path(__file__)),
        'study_sha256':STUDY,'audit_sha256':AUDIT,'tampered_canonical_payload_identity_recomputed_before_full_domain_checks':True,
        'focused_controls_reuse_frozen_context_tree_checker_on_actual_nodes':True,'exceptions_counted':['ValueError']}
    emit('negative',value,check); print({'status':'PASS','whole_report_or_route_refusals':8,'focused_proof_refusals':4})
def contracts(check=False):
    from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE); path=OUT/'task-cardinality-fnd.json'; created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs=[('freeze',STAGE/'freeze.json'),('study',STAGE/'results/study.json'),('proof',STAGE/'results/proof.json.gz'),
        ('audit',STAGE/'results/audit.json'),('analysis',OUT/'task-cardinality-analysis.json'),('counts',OUT/'task-cardinality-counts.csv'),('actions',OUT/'task-cardinality-actions.csv')]
    limits=p['limits']+['Proof gzip bytes and canonical decompressed bytes are both bound in the study. All source scenarios and source-native latency tapes remain at their original owner;no source copies or new datasets.']
    artifacts,checks=[],[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=p['unit_roles']: found+=[{'code':'task_cardinality_units','path':'units'}]
        if obj['producer_version']!='sha256:'+FREEZE: found+=[{'code':'task_cardinality_producer','path':'producer_version'}]
        return found
    for name,payload in specs:
        obj={'schema_version':'0.1.0','artifact_id':'AE-04:task-cardinality:1.0.0:'+name,'project_id':'AE-04','artifact_type':'OfflineTaskCardinalityEvidence',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'ae04/task-cardinality/'+name+'/1.0.0','payload_path':str(payload.relative_to(OWNER)),
            'payload_sha256':record.sha(payload),'units':p['unit_roles'],'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+inherit.PINS['results/study.json'],
                'urn:sha256:'+record.sha(STAGE/'source-binding.json')],'parent_artifact_ids':[]},'limitations':limits}
        assert not errors(obj),errors(obj); target=OUT/('task-cardinality-'+name+'.artifact.json')
        if check: assert target.read_bytes()==record.encoded(obj)
        else: record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash': fake['payload_sha256']='0'*64
            elif kind=='producer': fake['producer_version']='main'
            else: fake['units']['energy']='kWh'
            found=errors(fake); assert found; checks.append({'artifact':name,'tamper':kind,'rejected':True,'structured_errors':found})
    value={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'new_dataset_issued':False,'FND_source_changed':False,'physical_validation':False,'new_measurements':0}
    emit('fnd',value,check); print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['negative','contracts']); parser.add_argument('--check',action='store_true'); a=parser.parse_args()
    globals()[a.mode](a.check)
