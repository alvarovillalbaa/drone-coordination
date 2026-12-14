"""Bound whole-report integrity refusals; the separate audit owns global proof."""
import argparse
import hashlib
from copy import deepcopy
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/cubic-geometry-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import ledger as record
import decision_codec as codec
FREEZE='d0e544eac90d8704935199aaf0e8a3186884b57a4f9d0e745603295eaec951d6'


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
    need(report.get('query_decisions')==599040,'COMPLETE_QUERIES')
    need(report.get('tracking_error_or_physical_body_coverage') is False,'PHYSICAL_COVERAGE_BOUNDARY')
    need(report.get('task_schedule_or_energy_requalified') is False,'SCHEDULE_BOUNDARY')
    need(report.get('native_mission_rerun_on_reference') is False,'NATIVE_MISSION_BOUNDARY')
    try:
        for row in report['rows']:
            counts,moves=codec.summarize(row['decision_tape'],row['steps'],row['fleet'])
            need(counts==row['counts'] and moves==row['transitions'],'TAPE_ACCOUNTING')
    except (ValueError,KeyError,TypeError):errors.append({'code':'TAPE_DECODING'})
    return errors


def main(check):
    record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert not validate(report,audit)
    mutations=[('freeze',lambda x:x.update(freeze_sha256='0'*64)),
        ('physical',lambda x:x.update(physical_validation=True)),('actuation',lambda x:x.update(operating_authority='enabled')),
        ('measurements',lambda x:x.update(new_measurements=1)),('missing_slot',lambda x:x['rows'].pop()),
        ('missing_queries',lambda x:x.update(query_decisions=599039)),
        ('physical_coverage',lambda x:x.update(tracking_error_or_physical_body_coverage=True)),
        ('mission_promotion',lambda x:x.update(native_mission_rerun_on_reference=True)),
        ('schedule_promotion',lambda x:x.update(task_schedule_or_energy_requalified=True)),
        ('bad_tape_length',lambda x:x['rows'][0]['decision_tape'].update(entries=0)),
        ('false_count',lambda x:x['rows'][0]['counts']['cubic_reference']['collision'].update(CLEAR=0)),
        ('wrong_parent_factor',lambda x:x['rows'][0].update(parent_fleet_dilation_upper='0'))]
    checks=[]
    for name,mutate in mutations:
        altered=deepcopy(report);mutate(altered);errors=validate(altered,audit);assert errors,name
        checks.append({'mutation':name,'rejected':True,'structured_errors':errors})
    result={'status':'PASS','complete_report_integrity_mutations_refused':12,'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json'),
        'scope':'Audited byte/semantic binding;does not independently repeat geometry proofs for forged reports.'}
    path=OUT/'cubic-geometry-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','integrity_refusals':12})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)

