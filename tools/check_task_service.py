"""Complete report integrity refusals;domain proof remains with the audit."""
import argparse
from copy import deepcopy
import hashlib
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/task-service-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import service_records as record
FREEZE='ab442316a5fc6cc905ab52e2cd2f556322dc262996f4798f1308e9dbf2bf4857'

def validate(report,audit):
    errors=[]
    def need(ok,code):
        if not ok:errors.append({'code':code})
    need(hashlib.sha256(record.encoded(report)).hexdigest()==audit['study_sha256'],'AUDITED_REPORT_INTEGRITY')
    need(report.get('freeze_sha256')==FREEZE,'FREEZE_BINDING')
    need(report.get('physical_validation') is False and report.get('operating_authority')=='none','PHYSICAL_BOUNDARY')
    need(report.get('new_measurements')==0,'NO_NEW_MEASUREMENTS')
    need(report.get('all_vehicles_hover_for_checked_prefix') is True,'FULL_FLEET_HOVER')
    need(report.get('native_mission_rerun') is False and report.get('native_policy_comparison') is False,'NATIVE_BOUNDARY')
    need(report.get('source_scenarios')==24 and report.get('planning_rows')==192 and len(report['rows'])==192,'SOURCE_MATRIX')
    need(report.get('retained_task_rows')==960 and sum(len(r['plan']['tasks']) for r in report['rows'])==960,'TASK_DENOMINATOR')
    return errors

def main(check):
    record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json');assert not validate(report,audit)
    mutations=[('freeze',lambda x:x.update(freeze_sha256='0'*64)),('physical',lambda x:x.update(physical_validation=True)),
        ('authority',lambda x:x.update(operating_authority='enabled')),('measurement',lambda x:x.update(new_measurements=1)),
        ('free_idle',lambda x:x.update(all_vehicles_hover_for_checked_prefix=False)),('native_comparison',lambda x:x.update(native_policy_comparison=True)),
        ('source_count',lambda x:x.update(source_scenarios=23)),('task_count',lambda x:x.update(retained_task_rows=959)),
        ('missing_plan',lambda x:x['rows'].pop()),('missing_task',lambda x:x['rows'][0]['plan']['tasks'].pop()),
        ('energy_erasure',lambda x:x['rows'][0]['plan']['vehicles'][0].update(energy_wh='0')),
        ('partial_promotion',lambda x:next(r['plan'] for r in x['rows'] if r['plan']['status']=='PARTIAL').update(status='COMPLETE',completion_time_s='0'))]
    checks=[]
    for name,mutate in mutations:
        altered=deepcopy(report);mutate(altered);errors=validate(altered,audit);assert errors,name
        checks.append({'mutation':name,'rejected':True,'structured_errors':errors})
    result={'status':'PASS','complete_report_integrity_mutations_refused':12,'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json'),
        'scope':'Byte/semantic binding;does not repeat domain proof of arbitrary forged candidates.'}
    path=OUT/'task-service-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','integrity_refusals':12})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
