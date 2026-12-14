"""Bound whole-report integrity refusals; the separate audit owns global proof."""
import argparse
import hashlib
from copy import deepcopy
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/cubic-reference-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='7b917d576d910c6b9ce80ca219471736fde5687d970da57438748904b4b31bc1'


def validate(report,audit):
    errors=[]
    def need(ok,code):
        if not ok:errors.append({'code':code})
    need(hashlib.sha256(record.encoded(report)).hexdigest()==audit['study_sha256'],'AUDITED_REPORT_INTEGRITY')
    need(audit['study_sha256']==record.sha(STAGE/'results/study.json'),'AUDIT_BINDING')
    need(report.get('freeze_sha256')==FREEZE,'FREEZE_BINDING')
    need(report.get('physical_validation') is False and report.get('operating_authority')=='none','EVIDENCE_BOUNDARY')
    need(report.get('new_measurements')==0,'NO_NEW_MEASUREMENTS')
    need(len(report.get('rows',[]))==96,'COMPLETE_SOURCE_COHORT')
    need(sum(len(r['vehicles']) for r in report['rows'])==480,'COMPLETE_VEHICLES')
    need(sum(v['segments'] for r in report['rows'] for v in r['vehicles'])==38400,'COMPLETE_SEGMENTS')
    need(report.get('offline_future_dependent_reference') is True and report.get('native_mission_rerun_on_reference') is False,'OFFLINE_REFERENCE_BOUNDARY')
    need(report.get('pair_separation_requalified') is False,'SEPARATION_BOUNDARY')
    return errors


def main(check):
    record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert not validate(report,audit)
    mutations=[('freeze',lambda x:x.update(freeze_sha256='0'*64)),
        ('physical',lambda x:x.update(physical_validation=True)),('actuation',lambda x:x.update(operating_authority='enabled')),
        ('measurements',lambda x:x.update(new_measurements=1)),('missing_slot',lambda x:x['rows'].pop()),
        ('missing_vehicle',lambda x:x['rows'][0]['vehicles'].pop()),
        ('causal_promotion',lambda x:x.update(offline_future_dependent_reference=False)),
        ('mission_promotion',lambda x:x.update(native_mission_rerun_on_reference=True)),
        ('separation_promotion',lambda x:x.update(pair_separation_requalified=True)),
        ('unsafe_dilation',lambda x:x['rows'][0]['vehicles'][0].update(uniform_dilation_upper='0')),
        ('false_speed',lambda x:x['rows'][0]['vehicles'][0].update(speed_squared_upper='0')),
        ('missing_cover',lambda x:x['rows'][0]['vehicles'][0]['cover'][0].pop())]
    checks=[]
    for name,mutate in mutations:
        altered=deepcopy(report);mutate(altered);errors=validate(altered,audit);assert errors,name
        checks.append({'mutation':name,'rejected':True,'structured_errors':errors})
    result={'status':'PASS','complete_report_integrity_mutations_refused':12,'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json'),
        'scope':'Audited byte/semantic binding;does not independently repeat global proof for forged reports.'}
    path=OUT/'cubic-reference-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','integrity_refusals':12})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)

