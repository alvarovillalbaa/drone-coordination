"""Complete-report audit-preflight refusals and FND raw-payload admission."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]; OUT = OWNER/'docs/results/2026/11-19'; STAGE = OWNER/'successors/cumulative-tracking-v1'
sys.path.insert(0, str(STAGE)); import records; import audit
from analyze_cumulative_tracking import FREEZE, STUDY, AUDIT


def save_or_check(name, value, check):
    path = OUT/name
    if check:
        assert path.read_bytes() == records.encoded(value), name
    else:
        records.write(path, value)


def negative(check):
    records.checked(FREEZE); assert records.sha(STAGE/'results/study.json') == STUDY and records.sha(STAGE/'results/audit.json') == AUDIT
    report = records.load(STAGE/'results/study.json'); checks = []
    def history_example(r):
        return next(item['example_overlap'] for row in r['rows'] for card in row['domains']['cumulative'].values() for item in card.values() if item['example_overlap'] is not None)
    def variant(name, change):
        forged = deepcopy(report); change(forged)
        try:
            audit.admit(forged, FREEZE)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged complete report passed preflight: '+name)
    variant('source_binding_forged', lambda r: r.__setitem__('source_binding_sha256', '0'*64))
    variant('slot_removed', lambda r: r['rows'].pop())
    variant('physical_validation_promoted', lambda r: r.__setitem__('physical_validation', True))
    variant('fresh_timing_promoted', lambda r: r.__setitem__('fresh_timing_replication', True))
    variant('local_source_digest_forged', lambda r: r['rows'][0].__setitem__('local_parent_certificate_sha256', '0'*64))
    variant('clear_partition_count_changed', lambda r: r['rows'][0]['domains']['cumulative']['nominal']['collision'].__setitem__('ROBUST_CLEAR', -1))
    variant('negative_margin_erased', lambda r: history_example(r).__setitem__('signed_margin_m2_exact', '0'))
    variant('witness_outside_interval', lambda r: history_example(r).__setitem__('witness_u_exact', '2'))
    variant('direction_norm_forged', lambda r: history_example(r)['full_time_error_history'].__setitem__('direction_norm_squared_exact', '2'))
    variant('initial_error_forged', lambda r: history_example(r)['full_time_error_history']['initial_position_error_vehicle0_m_exact'].__setitem__(0, '100'))
    variant('history_epoch_forged', lambda r: history_example(r)['full_time_error_history'].__setitem__('global_time_s_exact', '1000'))
    variant('physical_constraints_promoted', lambda r: history_example(r)['full_time_error_history'].__setitem__('total_acceleration_speed_geofence_and_controller_constraints_reimposed', True))
    assert not {'kernel', '_cumulative_bernstein'}.intersection(sys.modules)
    save_or_check('cumulative-tracking-negative-reports.json', {'status': 'PASS', 'complete_report_preflight_tamper_rejections': len(checks),
                  'checks': checks, 'source_sha256': records.sha(Path(__file__)), 'primary_numerical_modules_imported': False,
                  'scope': 'Twelve specific full-report audit-preflight mutations. Full source/curve/coefficient reconstruction is separately captured and replayed;not rerun for every mutation. Not exhaustive or formal.'}, check)
    print({'status': 'PASS', 'complete_report_preflight_tamper_rejections': len(checks)})


def contracts(check):
    records.checked(FREEZE); sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    envelopes = []; controls = []
    for role, path in [('freeze', STAGE/'freeze.json'), ('source-binding', STAGE/'source-binding.json'), ('protocol', STAGE/'protocol.json'),
                       ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'cumulative-tracking-analysis.json')]:
        name = 'cumulative-tracking-'+role+'.artifact.json'
        created = records.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'AE-04:cumulative-tracking:1.0.0:'+role, 'artifact_type': 'CumulativeTracking'+role.title(),
               'project_id': 'AE-04', 'producer_version': 'sha256:'+FREEZE, 'evidence_class': 'derived',
               'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': records.sha(path), 'payload_schema': 'ae04/cumulative-tracking-'+role+'/1.0.0',
               'units': {'position': 'm', 'velocity': 'm/s', 'acceleration': 'm/s2', 'time': 's', 'squared_distance': 'm2'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['AE-04:cumulative-tracking:1.0.0:freeze']},
               'limitations': ['Same96exposed authored nominal slots and recorded latency inputs;no new map,measurement,independent empirical holdout or changed controller.',
                               'Compares two explicit discrepancy families:old per-tick reset and one initial epoch. Nominal stops do not establish arrest of unmodeled drift.',
                               'Whole-time witnesses satisfy additive initial-position,initial-velocity and acceleration error budgets. Actual total acceleration,speed,terrain,geofence,controller response and calibrated error coverage remain unverified.',
                               'Distinct overlap witnesses need not occur simultaneously. Pair intervals and loss of conditional clearance are not physical collision or independent accident counts.',
                               'Source replay,traversal,history constructor and written model are shared. Independent coefficient/negative-point/Sturm verification is numerical evidence,not a formal proof assistant or validated flight physics.',
                               'FND checks structure and payload integrity,not the model or uncertainty coverage. No hardware,source export,fresh installation,publication or operating authority.']}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check); envelopes.append({'role': role, 'path': name, 'sha256': records.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            forged = deepcopy(obj); forged[key] = value; errors = validate(forged, 'artifact', root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    save_or_check('cumulative-tracking-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls),
                  'checks': controls, 'FND_source_changed': False, 'physical_validation': False, 'operating_authority': 'none'}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('negative', 'contracts')); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    else:
        contracts(args.check)
