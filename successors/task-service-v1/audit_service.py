"""Independent full matrix witness audit; never imports the task planner."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import service_records as record
import service_inputs as source
import service_audit as audit

def execute(freeze,settings,study_sha,state):
    audit.independent_process();assert record.sha(record.HERE/'results/study.json')==study_sha
    report=record.load(record.HERE/'results/study.json');counts=Counter();began=time.monotonic()
    assert report['status']=='PASS' and report['version']==record.VERSION and report['freeze_sha256']==freeze
    assert report['source_binding_sha256']==record.sha(record.HERE/'source-binding.json')
    assert [report[k] for k in ['source_scenarios','source_maps','planning_rows','retained_task_rows']]==[24,12,192,960]
    assert report['new_measurements']==report['new_independent_maps']==0 and report['all_vehicles_hover_for_checked_prefix'] is True
    assert report['native_policy_comparison'] is report['native_mission_rerun'] is report['physical_validation'] is False
    assert report['operating_authority']=='none'
    pool=report['route_pool'];assert len({record.encoded(r) for r in pool})==len(pool)
    expected=[(s,rule,Q(spacing)) for s in source.inputs() for rule in settings['rules'] for spacing in settings['grid_spacings_m']]
    assert len(report['rows'])==len(expected)==192
    used=set()
    for index,(row,(s,rule,spacing)) in enumerate(zip(report['rows'],expected,strict=True)):
        state['row']=index
        if time.monotonic()-began>settings['phase_wall_seconds']:raise TimeoutError('audit phase cap')
        assert set(row)=={'scenario_id','fleet','plan'} and row['scenario_id']==s['id'] and row['fleet']==len(s['vehicles'])
        audit.verify(s,row['plan'],pool,spacing,rule,settings,counts)
        used.update(c[2] for e in row['plan']['events'] for c in e['candidates'] if c[2]>=0)
    assert used==set(range(len(pool))) and counts['retained_task_rows']==960;audit.independent_process()
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':freeze,'study_sha256':study_sha,'counts':dict(counts),
            'primary_planner_imported':False,'shared_records_source_and_prior_geometry_checker':True,'formal_proof_checker':False,
            'physical_validation':False,'operating_authority':'none'}

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    settings=record.checked(a.freeze_sha256);target=record.HERE/'results/audit.json';state={}
    try:
        if a.mode=='replay' and record.sha(target)!=a.audit_sha256:raise ValueError('external audit mismatch')
        result=execute(a.freeze_sha256,settings,a.study_sha256,state);record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        elif target.read_bytes()!=record.encoded(result):raise AssertionError('exact audit replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        path=record.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not path.exists():record.write(path,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'progress':state})
        raise

if __name__=='__main__':main()
