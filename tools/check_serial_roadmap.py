"""Complete report integrity refusals;domain proof remains with the audit."""
import argparse
from copy import deepcopy
import hashlib
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/serial-roadmap-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import routed_records as record
FREEZE='1a4552e4d2fd20b4387878f0f855647ca73c414a6999b4fbe05a689020c91b2b'


def validate(report,audit):
    errors=[]
    def need(ok,code):
        if not ok:errors.append({'code':code})
    need(hashlib.sha256(record.encoded(report)).hexdigest()==audit['study_sha256'],'AUDITED_REPORT_INTEGRITY')
    need(report.get('freeze_sha256')==FREEZE,'FREEZE_BINDING')
    need(report.get('physical_validation') is False and report.get('operating_authority')=='none','PHYSICAL_BOUNDARY')
    need(report.get('new_measurements')==0,'NO_NEW_MEASUREMENTS')
    need(report.get('only_source_endpoints_preserved') is True,'ENDPOINT_CONTRACT')
    need(report.get('native_mission_rerun') is False and report.get('task_service_or_energy_requalified') is False,'MISSION_BOUNDARY')
    need(report.get('source_slots')==96 and len(report['rows'])==96,'SOURCE_COHORT')
    need(report.get('planning_rows')==192 and sum(len(r['plans']) for r in report['rows'])==192,'PLANNING_MATRIX')
    return errors


def main(check):
    record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json');assert not validate(report,audit)
    mutations=[('freeze',lambda x:x.update(freeze_sha256='0'*64)),('physical',lambda x:x.update(physical_validation=True)),
        ('authority',lambda x:x.update(operating_authority='enabled')),('measurement',lambda x:x.update(new_measurements=1)),
        ('intent_promotion',lambda x:x.update(only_source_endpoints_preserved=False)),('mission_promotion',lambda x:x.update(native_mission_rerun=True)),
        ('resource_promotion',lambda x:x.update(task_service_or_energy_requalified=True)),('source_count',lambda x:x.update(source_slots=95)),
        ('plan_count',lambda x:x.update(planning_rows=191)),('missing_slot',lambda x:x['rows'].pop()),
        ('refusal_promotion',lambda x:x['rows'][0]['plans'][0].update(status='PLANNED')),
        ('goal_corruption',lambda x:x['rows'][0]['world']['goals'][0].__setitem__(0,'9999'))]
    checks=[]
    for name,mutate in mutations:
        altered=deepcopy(report);mutate(altered);errors=validate(altered,audit);assert errors,name
        checks.append({'mutation':name,'rejected':True,'structured_errors':errors})
    result={'status':'PASS','complete_report_integrity_mutations_refused':12,'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json'),
        'scope':'Byte/semantic binding;does not repeat planning or prove arbitrary forged candidates.'}
    path=OUT/'serial-roadmap-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','integrity_refusals':12})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
