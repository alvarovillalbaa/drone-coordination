"""Exclusive frozen continuous tracking-ball study and exact replay."""
import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path

import audit_reference as ref
import source
import tubes

HERE = Path(__file__).resolve().parent
VERSION = 'ae04/tracking-tube/1.0.0'
FILES = ('README.md', 'reference.md', 'cards.json', 'protocol.json', 'source-audit.json',
         'source-contract.json', 'source.py', 'tubes.py', 'audit_reference.py',
         'experiment.py', 'tests/unit/test_tubes.py', 'development.json')
STATUSES = ('ROBUST_CLEAR', 'BALL_OVERLAP', 'INDETERMINATE')


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def exclusive(path, value):
    path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream:
        stream.write(encoded(value))
    return source.sha(path)


def checked(freeze):
    if source.sha(HERE / 'freeze.json') != freeze:
        raise ValueError('external freeze differs')
    record = source.load(HERE / 'freeze.json')
    if record['version'] != VERSION or set(record['files']) != set(FILES):
        raise ValueError('scientific source closure differs')
    for name, expected in record['files'].items():
        if source.sha(HERE / name) != expected:
            raise ValueError('frozen source drift: ' + name)
    protocol = source.load(HERE / 'protocol.json')
    cards = source.load(HERE / 'cards.json')['cards']
    if protocol['version'] != VERSION or len(cards) != 4 or cards[0]['id'] != 'nominal':
        raise ValueError('registered version or card matrix differs')
    values = [tubes.card_values(c) for c in cards]
    if any(values[0]) or any(a > b for first, second in zip(values, values[1:]) for a, b in zip(first, second)):
        raise ValueError('nested zero-first discrepancy cards required')
    return protocol, cards, source.checked()


def measure(scenario, frames, cards, settings, nominal, independent=False):
    cm = source.cm
    scenario = source.parent.validate_scenario(scenario)
    n = len(scenario['vehicles']); dt = cm.number(scenario['dt_s'])
    if scenario['dynamics'] != 'acceleration' or n not in (2, 8) or len(frames) != round(scenario['horizon_s'] / scenario['dt_s']):
        raise ValueError('complete supported source trace required')
    thresholds = {name: cm.number(scenario[name + '_m']) for name in settings['thresholds']}
    radius = {(k, card['id']): tubes.radius(card, dt, k) for k in range(3) for card in cards}
    stats = {card['id']: {name: {**{status: 0 for status in STATUSES},
                 'aabb_clear': 0, 'polynomial_checks': 0, 'nominal_clear_lost': 0,
                 'example_overlap': None} for name in thresholds} for card in cards}
    checks = {'axis_boxes': 0, 'broad_phase_pair_proofs': 0, 'polynomial_coefficients': 0,
              'EXACT_WITNESS_CONFIRMED': 0, 'STURM_CLEAR_CONFIRMED': 0,
              'INDEPENDENT_CLEAR_UNRESOLVED': 0, 'PRIMARY_INDETERMINATE_RETAINED': 0}
    old = [v['position_m'] for v in scenario['vehicles']]
    velocities = [[0., 0.] for _ in old]; previous_modes = ['active'] * n
    pair_intervals = classifications = polynomial_checks = 0
    digest = hashlib.sha256()
    for tick, frame in enumerate(frames):
        if abs(cm.number(frame['time_s']) - (tick + 1) * dt) > F(1, 10 ** 9):
            raise ValueError('source frame chronology differs')
        if any(len(frame[key]) != n for key in ('positions_m', 'velocities_m_s', 'modes')):
            raise ValueError('incomplete source frame')
        now = tick * scenario['dt_s']
        wind = [scenario['wind_m_s'] * math.sin(now / 9), scenario['wind_m_s'] * math.cos(now / 11)]
        curves = []
        for i in range(n):
            if previous_modes[i] != 'active' and frame['modes'][i] == 'active':
                raise ValueError('unsupported source reactivation')
            curves.append(cm.motion_curve(old[i], velocities[i], frame['positions_m'][i],
                frame['velocities_m_s'][i], scenario['dt_s'], wind, frame['modes'][i], scenario['accel_m_s2']))
        boxes = [cm.curve_bounds(curve) for curve in curves]
        if independent:
            for curve, box in zip(curves, boxes):
                if ref.bounds(curve) != box:
                    raise ValueError('independent quadratic bounds differ')
                checks['axis_boxes'] += 2
        for i in range(n):
            for j in range(i + 1, n):
                pair_intervals += 1
                active = int(frame['modes'][i] == 'active') + int(frame['modes'][j] == 'active')
                lower = cm.box_lower_squared(boxes[i], boxes[j])
                all_clear = lower >= (max(thresholds.values()) + sum(radius[active, cards[-1]['id']])) ** 2
                q = None if all_clear else cm.squared_distance(curves[i], curves[j])
                base_status = {}
                smaller_witness = {}
                for card_index, card in enumerate(cards):
                    combined = radius[active, card['id']]
                    for name, threshold in thresholds.items():
                        item = stats[card['id']][name]
                        pruned = all_clear or lower >= (threshold + sum(combined)) ** 2
                        if pruned:
                            result = {'status': 'ROBUST_CLEAR', 'nodes': 0}
                            item['aabb_clear'] += 1
                            if independent:
                                gap = [max(F(0), max(boxes[i][axis][0], boxes[j][axis][0]) -
                                           min(boxes[i][axis][1], boxes[j][axis][1])) for axis in range(2)]
                                if sum((x * x for x in gap), F(0)) < (threshold + sum(combined)) ** 2:
                                    raise ValueError('independent AABB predicate differs')
                                checks['broad_phase_pair_proofs'] += 1
                        else:
                            polynomial = tubes.polynomial(q, threshold, combined)
                            result = tubes.classify(polynomial, settings['maximum_depth_per_polynomial'],
                                                    settings['maximum_nodes_per_polynomial'])
                            item['polynomial_checks'] += 1; polynomial_checks += 1
                            if independent:
                                distinct = ref.polynomial(curves[i], curves[j], card, dt, active, threshold)
                                if polynomial != distinct:
                                    raise ValueError('independent polynomial coefficients differ')
                                checks['polynomial_coefficients'] += len(distinct)
                                checks[ref.check(distinct, result, cm)] += 1
                            if name in smaller_witness and tubes.evaluate(polynomial, smaller_witness[name]) >= 0:
                                raise ValueError('nested ball witness monotonicity differs')
                            if result['status'] == 'BALL_OVERLAP':
                                witness = F(result['witness_u']); smaller_witness[name] = witness
                                if item['example_overlap'] is None:
                                    item['example_overlap'] = {'tick': tick,
                                        'vehicle_ids': [scenario['vehicles'][i]['id'], scenario['vehicles'][j]['id']],
                                        'witness_u_exact': str(witness),
                                        'signed_margin_m2_exact': str(tubes.evaluate(polynomial, witness)),
                                        'polynomial_m2_exact': list(map(str, polynomial)),
                                        'active_vehicles_in_pair': active}
                        status = result['status']; item[status] += 1; classifications += 1
                        if card_index == 0:
                            base_status[name] = status
                        elif base_status[name] == 'ROBUST_CLEAR' and status == 'BALL_OVERLAP':
                            item['nominal_clear_lost'] += 1
                        if card_index and status == 'ROBUST_CLEAR' and name in smaller_witness:
                            raise ValueError('a larger ball recovered witnessed clearance')
                        digest.update(bytes([card_index, list(thresholds).index(name), STATUSES.index(status), int(pruned)]))
                        if 'witness_u' in result:
                            digest.update(result['witness_u'].encode() + b'\n')
        old, velocities, previous_modes = frame['positions_m'], frame['velocities_m_s'], frame['modes']
    for name in thresholds:
        original = nominal['audit']['thresholds'][name]
        zero = stats[cards[0]['id']][name]
        if zero['BALL_OVERLAP'] != original['definite_violation_pair_intervals'] or zero['INDETERMINATE'] != original['indeterminate_pair_intervals']:
            raise ValueError('zero-card nominal threshold counts differ')
    row = {'frames_checked': len(frames), 'pair_intervals_checked': pair_intervals,
           'card_threshold_pair_checks': classifications, 'polynomial_checks': polynomial_checks,
           'ordered_certificate_sha256': digest.hexdigest(), 'cards': stats}
    return row, checks


def execute(freeze, independent=False):
    settings, cards, inputs = checked(freeze)
    cases, outcomes, timings, configs, nominal = inputs
    rows = []; audit_rows = []
    for index, scenario in enumerate(cases):
        for method in source.parent.METHODS:
            key = (scenario['id'], method)
            try:
                frames, context = source.replay(scenario, method, outcomes, timings, configs, nominal)
                result, checks = measure(scenario, frames, cards, settings, nominal[key], independent)
                rows.append({'scenario_id': scenario['id'], 'arm': method, 'map_seed': scenario['seed'],
                             'fleet': len(scenario['vehicles']), 'status': 'COMPLETED', **context, **result})
                if independent:
                    audit_rows.append({'scenario_id': scenario['id'], 'arm': method, **checks})
            except Exception as exc:
                rows.append({'scenario_id': scenario['id'], 'arm': method, 'status': 'RETAINED_FAILURE',
                             'error': type(exc).__name__ + ':' + str(exc)})
        print('tracking-tube', (index + 1) * 4, '/96', flush=True)
    checked(freeze)
    completed = [r for r in rows if r['status'] == 'COMPLETED']
    pairs = sum(r['pair_intervals_checked'] for r in completed)
    classified = sum(r['card_threshold_pair_checks'] for r in completed)
    status = 'PASS' if len(completed) == 96 and pairs == settings['expected_pair_intervals'] and classified == settings['expected_card_threshold_pair_checks'] else 'FAIL'
    report = {'version': VERSION, 'freeze_sha256': freeze, 'status': status,
              'scheduled_slots': 96, 'completed_slots': len(completed), 'rows': rows,
              'pair_intervals_checked': pairs, 'card_threshold_pair_checks': classified,
              'new_independent_maps': 0, 'new_measurements': 0, 'original_map_seeds': 12,
              'physical_validation': False, 'physical_error_bound_coverage': False,
              'fresh_timing_replication': False, 'policy_changed': False, 'operating_authority': 'none'}
    return report, audit_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['seal', 'capture', 'audit', 'replay', 'audit-replay'])
    for key in ['freeze', 'study', 'audit']:
        parser.add_argument('--' + key + '-sha256')
    args = parser.parse_args()
    if args.action == 'seal':
        if (HERE / 'results').exists():
            raise ValueError('source outcome already exists')
        source.checked()
        print(exclusive(HERE / 'freeze.json', {'version': VERSION,
                        'files': {name: source.sha(HERE / name) for name in FILES}}))
        return
    settings, *_ = checked(args.freeze_sha256)
    audit = args.action in ['audit', 'audit-replay']; replay = args.action in ['replay', 'audit-replay']
    path = HERE / 'results' / ('independent.json' if audit else 'study.json')
    if not replay:
        exclusive(HERE / 'results' / ('first-audit-attempt.json' if audit else 'first-capture-attempt.json'),
                  {'action': args.action, 'freeze_sha256': args.freeze_sha256, 'study_sha256': args.study_sha256})
    report, audit_rows = execute(args.freeze_sha256, audit)
    if audit:
        first = HERE / 'results/study.json'
        if source.sha(first) != args.study_sha256 or source.load(first) != report:
            raise ValueError('full primary reconstruction differs')
        unresolved = sum(r['INDEPENDENT_CLEAR_UNRESOLVED'] + r['PRIMARY_INDETERMINATE_RETAINED'] for r in audit_rows)
        report = {'version': VERSION, 'freeze_sha256': args.freeze_sha256,
                  'study_sha256': args.study_sha256, 'status': 'FAIL' if report['status'] != 'PASS' else 'INDETERMINATE' if unresolved else 'PASS',
                  'complete_primary_rows_reconstructed': len(report['rows']),
                  'unresolved_independent_checks': unresolved, 'rows': audit_rows,
                  'physical_validation': False, 'shared_written_model_and_source_replay': True,
                  'operating_authority': 'none'}
    raw = encoded(report)
    if len(raw) > settings['maximum_report_bytes']:
        raise ValueError('registered output cap exceeded')
    if replay:
        if source.sha(path) != (args.audit_sha256 if audit else args.study_sha256) or path.read_bytes() != raw:
            raise ValueError('exact-byte replay differs')
    else:
        exclusive(path, report)
    print(json.dumps({'status': report['status'], 'sha256': source.sha(path), 'bytes': len(raw)}))
    if not replay and report['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()

