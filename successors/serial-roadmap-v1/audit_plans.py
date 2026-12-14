"""Independent complete endpoint/roadmap/leg witness audit."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import routed_records as record
import routed_inputs as source
import route_audit as audit


def execute(freeze,settings,study_sha,state):
    audit.independent_process()
    if record.sha(record.HERE/'results/study.json')!=study_sha:raise ValueError('external study mismatch')
    report=record.load(record.HERE/'results/study.json');cases,outcomes,timings,configs,nominal,parent=source.inputs()
    assert report['status']=='PASS' and report['version']==record.VERSION and report['freeze_sha256']==freeze
    assert report['source_binding_sha256']==record.sha(record.HERE/'source-binding.json')
    assert (report['source_slots'],report['planning_rows'],report['source_maps'])==(96,192,12)
    assert report['new_independent_maps']==report['new_measurements']==0 and report['only_source_endpoints_preserved'] is True
    assert report['native_mission_rerun'] is False and report['task_service_or_energy_requalified'] is False
    assert report['physical_validation'] is False and report['operating_authority']=='none'
    assert [(r['scenario_id'],r['arm']) for r in report['rows']]==[(s['id'],a) for s in cases for a in source.parent_inputs.parent_source.parent.parent.METHODS]
    counts=Counter();index=0;began=time.monotonic()
    for s in cases:
        for arm in source.parent_inputs.parent_source.parent.parent.METHODS:
            if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('audit phase cap')
            state['source_slot']=index;row=report['rows'][index];index+=1;old=parent[s['id'],arm]
            world,context=source.case(s,arm,outcomes,timings,configs,nominal,old)
            assert row['world']==record.packed_world(world) and row['source_geometry_status']==source.prior_status(old)
            assert row['fleet']==len(s['vehicles']) and row['map_seed']==s['seed']
            for k,v in context.items():assert row[k]==v
            assert len(row['plans'])==len(settings['grid_spacings_m'])==2
            for plan,spacing in zip(row['plans'],settings['grid_spacings_m'],strict=True):
                audit.verify_plan(world,plan,Q(spacing),settings,counts);counts['planning_rows']+=1
            assert row['plans'][0]['status']!='PLANNED' or row['plans'][1]['status']=='PLANNED'
            counts['nested_grid_checks']+=1
        print({'source_slots_processed':index,'phase':'audit'},flush=True)
    assert counts['planning_rows']==192;audit.independent_process()
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':freeze,'study_sha256':study_sha,'counts':dict(counts),
        'primary_planner_imported':False,'source_replay_written_family_and_records_shared':True,
        'formal_proof_checker':False,'physical_validation':False,'operating_authority':'none'}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args();settings=record.checked(a.freeze_sha256)
    target=record.HERE/'results/audit.json';state={}
    try:
        if a.mode=='replay' and record.sha(target)!=a.audit_sha256:raise ValueError('external audit mismatch')
        result=execute(a.freeze_sha256,settings,a.study_sha256,state);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        elif target.read_bytes()!=record.encoded(result):raise AssertionError('exact audit replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        path=record.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not path.exists():record.write(path,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'freeze_sha256':a.freeze_sha256,'progress':state})
        raise


if __name__=='__main__':main()
