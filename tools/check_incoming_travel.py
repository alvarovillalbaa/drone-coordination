"""Actual-report corruption refusals and bounded FND-01 exchange records."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys
from analyze_incoming_travel import OWNER, STAGE, OUT, FREEZE, STUDY, AUDIT

sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import audit as domain
import record
import source


def emit(name, value, check):
    path = OUT/('incoming-travel-'+name+'.json')
    if check:
        assert path.read_bytes() == record.encoded(value)
    else:
        record.write(path, value)


def negative(check=False):
    protocol = record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    original = record.load(STAGE/'results/study.json')
    assert record.pack(domain.verify(original, FREEZE, STUDY)) == record.load(STAGE/'results/audit.json')
    changes = [
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('online-promotion', lambda d: d.update(fair_online_or_native_policy_comparison=True)),
        ('arbitrary-motion-promotion', lambda d: d.update(arbitrary_motion_optimality=True)),
        ('new-search-invented', lambda d: d.update(new_route_search=True)),
        ('new-measurement-invented', lambda d: d.update(new_measurements=1)),
        ('wrong-unit', lambda d: d['unit_roles'].update(time='ms')),
        ('parent-digest-forged', lambda d: d['parent_pins'].__setitem__('results/study.json', '0'*64)),
        ('origin-omitted', lambda d: d['scenario_bounds'][0]['jobs'][0]['origins'].pop()),
        ('origin-distance-altered', lambda d: d['scenario_bounds'][0]['jobs'][0]['origins'][0].update(distance_squared_m2='-1')),
        ('origin-tick-altered', lambda d: d['scenario_bounds'][0]['jobs'][0]['origins'][0].update(minimum_endpoint_ticks=999)),
        ('processing-time-altered', lambda d: d['scenario_bounds'][0]['jobs'][0].update(processing_lower_s='0')),
        ('subset-finish-altered', lambda d: d['scenario_bounds'][0]['relaxation']['subset_finish_s'].__setitem__(0, '1')),
        ('count-upper-altered', lambda d: d['rows'][0].update(certified_upper_count=999)),
        ('witness-identity-altered', lambda d: d['rows'][0].update(parent_witness_sha256='0'*64)),
        ('summary-count-altered', lambda d: d['counts'].update(newly_closed_roles=999)),
        ('role-omitted', lambda d: d['rows'].pop()),
    ]
    checks = []
    for name, mutate in changes:
        fake = copy.deepcopy(original)
        mutate(fake)
        assert fake != original
        try:
            domain.check_report(fake, FREEZE, protocol)
        except ValueError as error:
            checks.append({'case': name, 'rejected': True, 'scope': 'complete_new_report_without_repeating_parent_route_audit',
                'structured_errors': [{'code': 'incoming_travel_domain_rejection', 'message': str(error)}]})
        else:
            raise AssertionError('corruption admitted:'+name)
    value = {'status': 'PASS', 'positive_full_audit_recomputed': True, 'scientific_report_corruptions_refused': len(checks),
        'checks': checks, 'study_sha256': STUDY, 'audit_sha256': AUDIT, 'checker_sha256': record.sha(Path(__file__)),
        'exceptions_counted': ['ValueError'], 'physical_validation': False}
    emit('negative', value, check)
    print({'status': 'PASS', 'scientific_report_refusals': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    protocol = record.checked(FREEZE)
    source.accepted()
    path = OUT/'incoming-travel-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    specs = [('freeze', STAGE/'freeze.json'), ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'),
             ('analysis', OUT/'incoming-travel-analysis.json'), ('counts', OUT/'incoming-travel-counts.csv'), ('jobs', OUT/'incoming-travel-jobs.csv')]
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != protocol['unit_roles']:
            found.append({'code': 'incoming_travel_units', 'path': 'units'})
        if obj['producer_version'] != 'sha256:'+FREEZE:
            found.append({'code': 'incoming_travel_producer', 'path': 'producer_version'})
        return found
    artifacts, checks = [], []
    for name, payload in specs:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-04:incoming-travel:1.0.0:'+name, 'project_id': 'AE-04',
            'artifact_type': 'OfflineSerialServiceCountBound', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'ae04/incoming-travel/'+name+'/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': protocol['unit_roles'], 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                'source_refs': ['urn:sha256:'+source.PINS['results/study.json'], 'urn:sha256:'+record.sha(STAGE/'source-binding.json')],
                'parent_artifact_ids': []}, 'limitations': protocol['limits']}
        assert not errors(obj), errors(obj)
        target = OUT/('incoming-travel-'+name+'.artifact.json')
        if check:
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['time'] = 'ms'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    value = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'structured_tamper_refusals': len(checks),
        'checks': checks, 'FND_source_changed': False, 'new_dataset_issued': False, 'new_measurements': 0,
        'physical_validation': False, 'source_bindings_reopened': len(record.load(STAGE/'source-binding.json')['owner_files'])}
    emit('fnd', value, check)
    print({'status': 'PASS', 'artifacts': len(artifacts), 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['negative', 'contracts'])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    globals()[args.mode](args.check)
