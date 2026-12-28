"""Independent numerical reconstruction with explicit shared traversal boundaries."""
import argparse
from fractions import Fraction as Q
import sys
import records as common
import engine
import reference


def admit(report, freeze):
    expected = {'version': common.VERSION, 'status': 'PASS', 'freeze_sha256': freeze,
                'source_binding_sha256': common.sha(common.HERE/'source-binding.json'), 'errors': [], 'scheduled_slots': 96,
                'pair_intervals_checked': 111360, 'classifications': 1781760, 'new_independent_maps': 0, 'original_map_seeds': 12,
                'new_measurements': 0, 'physical_validation': False, 'physical_error_bound_coverage': False,
                'policy_changed': False, 'fresh_timing_replication': False, 'global_error_histories_are_additive_model_witnesses': True,
                'different_overlap_witnesses_need_not_be_simultaneously_attainable': True, 'nominal_stop_does_not_guarantee_discrepancy_arrest': True,
                'total_vehicle_constraints_reimposed_on_discrepancy': False, 'operating_authority': 'none'}
    if set(report) != set(expected)|{'rows'} or len(report['rows']) != 96:
        raise ValueError('complete report shape')
    for key, value in expected.items():
        if type(report[key]) is not type(value) or report[key] != value:
            raise ValueError('report metadata: '+key)
    cases, _, _, _, _, old, cards = engine.source.inputs()
    identities = [(s, arm) for s in cases for arm in engine.source.parent.parent.METHODS]
    for row, (scenario, arm) in zip(report['rows'], identities, strict=True):
        parent = old[scenario['id'], arm]; pairs = parent['pair_intervals_checked']
        if (row['scenario_id'], row['arm'], row['status']) != (scenario['id'], arm, 'COMPLETED'):
            raise ValueError('row identity/status')
        if row['pair_intervals_checked'] != pairs or row['classifications'] != pairs*16 or row['local_parent_certificate_sha256'] != parent['ordered_certificate_sha256']:
            raise ValueError('row counts/local parent binding')
        for domain in ('local', 'cumulative'):
            for card in cards:
                for name in ('collision', 'separation'):
                    item = row['domains'][domain][card['id']][name]
                    if sum(item[k] for k in engine.STATUSES) != pairs or item['aabb_clear']+item['polynomial_checks'] != pairs:
                        raise ValueError('complete pair partition')
                    if any(type(item[k]) is not int or item[k] < 0 for k in (*engine.STATUSES, 'aabb_clear', 'polynomial_checks', 'local_clear_lost')):
                        raise ValueError('nonnegative exact count fields')
                    old_item = parent['cards'][card['id']][name]
                    if domain == 'local' and any(item[k] != old_item[k] for k in (*engine.STATUSES, 'aabb_clear', 'polynomial_checks')):
                        raise ValueError('all local source counts')
                    if item['local_clear_lost'] > min(old_item['ROBUST_CLEAR'], item['BALL_OVERLAP']) or domain == 'local' and item['local_clear_lost']:
                        raise ValueError('reset-sensitive loss count')
                    ex = item['example_overlap']
                    if bool(item['BALL_OVERLAP']) != (ex is not None):
                        raise ValueError('overlap example availability')
                    if ex is None:
                        continue
                    u = Q(ex['witness_u_exact']); poly = tuple(map(Q, ex['polynomial_m2_exact']))
                    if not 0 <= u <= 1 or len(poly) != 5 or reference.evaluate(poly, u) != Q(ex['signed_margin_m2_exact']) or Q(ex['signed_margin_m2_exact']) >= 0:
                        raise ValueError('stored exact negative example')
                    if not 0 <= ex['tick'] < row['frames_checked']:
                        raise ValueError('example tick')
                    if domain == 'cumulative':
                        witness = ex['full_time_error_history']; time = Q(ex['tick'])*Q(scenario['dt_s'])+u*Q(scenario['dt_s'])
                        threshold = Q(scenario[name+'_m']); relative = tuple(map(Q, witness['relative_position_m_exact']))
                        reference.verify_history(witness, relative, time, threshold, card)
                        radius = 2*Q(card['position'])+2*Q(card['velocity'])*time+Q(card['acceleration'])*time*time
                        if sum(x*x for x in relative)-(threshold+radius)**2 != reference.evaluate(poly, u):
                            raise ValueError('history/polynomial anchor consistency')


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256', required=True); parser.add_argument('--audit-sha256')
    args = parser.parse_args(); protocol = common.checked(args.freeze_sha256); path = common.HERE/'results/audit.json'; study_path = common.HERE/'results/study.json'
    if common.sha(study_path) != args.study_sha256:
        raise ValueError('external study mismatch')
    if args.mode == 'capture' and path.exists():
        raise ValueError('preserve first audit')
    if args.mode == 'replay' and common.sha(path) != args.audit_sha256:
        raise ValueError('external audit mismatch')
    primary = common.load(study_path); admit(primary, args.freeze_sha256)
    rebuilt, counts = engine.execute(args.freeze_sha256, protocol, reference, True)
    if common.encoded(rebuilt) != study_path.read_bytes():
        raise ValueError('independently reconstructed complete report differs')
    unresolved = counts.get('unresolved_Sturm_clearances', 0)+counts.get('primary_indeterminate_retained', 0)
    if {'kernel', '_cumulative_bernstein'}.intersection(sys.modules):
        raise ValueError('primary numerical module imported')
    result = {'version': common.VERSION, 'status': 'INDETERMINATE' if unresolved else 'PASS',
              'freeze_sha256': args.freeze_sha256, 'study_sha256': args.study_sha256, 'counts': counts,
              'unresolved_independent_checks': unresolved, 'complete_primary_rows_rebuilt': 96,
              'primary_numerical_modules_imported': False, 'shared_source_traversal_recorded_latency_and_history_constructor': True,
              'Bernstein_selection_reconstructed_for_exact_digest_then_Sturm_verified': True,
              'shared_written_error_and_nominal_model': True, 'formal_proof_assistant': False,
              'physical_validation': False, 'operating_authority': 'none'}
    common.checked(args.freeze_sha256)
    if args.mode == 'capture':
        common.write(path, result)
    elif common.encoded(result) != path.read_bytes():
        raise ValueError('byte-exact audit replay mismatch')
    print({'mode': args.mode, 'status': result['status'], 'sha256': common.sha(path), 'counts': counts})
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
