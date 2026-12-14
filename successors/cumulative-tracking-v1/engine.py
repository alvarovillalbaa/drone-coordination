"""Shared source traversal and accounting; numerical methods are injected."""
from collections import Counter
from fractions import Fraction as Q
import hashlib
import time
import records as common
import history
import source

STATUSES = ('ROBUST_CLEAR', 'BALL_OVERLAP', 'INDETERMINATE')
DOMAINS = ('local', 'cumulative')


def measure(scenario, frames, cards, protocol, old, methods, independent=False):
    thresholds = {k: source.cm.number(scenario[k+'_m']) for k in protocol['thresholds']}
    stats = {domain: {c['id']: {name: {**{s: 0 for s in STATUSES}, 'aabb_clear': 0, 'polynomial_checks': 0,
                      'local_clear_lost': 0, 'example_overlap': None} for name in thresholds} for c in cards} for domain in DOMAINS}
    digest = hashlib.sha256(); local_digest = hashlib.sha256(); coefficient_digest = hashlib.sha256()
    counts = Counter(); pairs = 0
    for tick, t0, dt, curves, modes in source.curves(scenario, frames):
        boxes = [methods.bounds(c) for c in curves]; counts['axis_bounds'] += len(curves)*2
        radii = {(d, i, a): methods.radius(c, t0, dt, a, d) for d in DOMAINS for i, c in enumerate(cards) for a in range(3)}
        for i in range(len(curves)):
            for j in range(i+1, len(curves)):
                pairs += 1; active = int(modes[i] == 'active')+int(modes[j] == 'active')
                lower = methods.lower(boxes[i], boxes[j]); q = None; local_results = {}
                for domain_index, domain in enumerate(DOMAINS):
                    smaller = {}
                    for card_index, card in enumerate(cards):
                        radius = radii[domain, card_index, active]
                        for threshold_index, (name, threshold) in enumerate(thresholds.items()):
                            item = stats[domain][card['id']][name]; pruned = lower >= (threshold+sum(radius))**2
                            if pruned:
                                result = {'status': 'ROBUST_CLEAR', 'nodes': 0}; item['aabb_clear'] += 1
                                counts['broad_phase_predicates'] += 1
                            else:
                                if q is None:
                                    q = methods.squared(curves[i], curves[j])
                                poly = methods.polynomial(q, threshold, radius); result = methods.classify(poly, protocol)
                                coefficient_digest.update(common.encoded(list(map(str, poly))))
                                counts['polynomial_coefficients'] += 5; item['polynomial_checks'] += 1
                                if independent:
                                    counts[methods.verify_polynomial(poly, result)] += 1
                                if name in smaller and source.cm.evaluate(poly, smaller[name]) >= 0:
                                    raise ValueError('nested-card witness inconsistency')
                                if result['status'] == 'BALL_OVERLAP':
                                    u = Q(result['witness_u']); smaller[name] = u
                                    if item['example_overlap'] is None:
                                        example = {'tick': tick, 'pair_indices': [i, j], 'witness_u_exact': str(u),
                                                   'signed_margin_m2_exact': str(source.cm.evaluate(poly, u)), 'polynomial_m2_exact': list(map(str, poly)),
                                                   'active_vehicles_in_pair': active}
                                        if domain == 'cumulative':
                                            relative = tuple(sum((curves[i][k][axis]-curves[j][k][axis])*u**k for k in range(3)) for axis in range(2))
                                            witness = history.construct(relative, t0+dt*u, threshold, card, protocol['history_dyadic_precisions_bits'])
                                            example['full_time_error_history'] = witness
                                            if independent:
                                                methods.verify_history(witness, relative, t0+dt*u, threshold, card); counts['full_time_histories'] += 1
                                        item['example_overlap'] = example
                            status = result['status']; item[status] += 1
                            if status == 'ROBUST_CLEAR' and name in smaller:
                                raise ValueError('larger card recovered witnessed clearance')
                            if domain == 'local':
                                local_results[card_index, name] = result
                            else:
                                local = local_results[card_index, name]
                                if local['status'] == 'ROBUST_CLEAR' and status == 'BALL_OVERLAP':
                                    item['local_clear_lost'] += 1
                                if local['status'] == 'BALL_OVERLAP':
                                    if pruned or source.cm.evaluate(methods.polynomial(q, threshold, radius), Q(local['witness_u'])) >= 0:
                                        raise ValueError('no-reset family lost a local overlap witness')
                            piece = bytes([card_index, threshold_index, STATUSES.index(status), int(pruned)])
                            digest.update(bytes([domain_index])+piece)
                            if domain == 'local':
                                local_digest.update(piece)
                            if 'witness_u' in result:
                                raw = result['witness_u'].encode()+b'\n'; digest.update(raw)
                                if domain == 'local':
                                    local_digest.update(raw)
    if local_digest.hexdigest() != old['ordered_certificate_sha256']:
        raise ValueError('full local ordered-certificate parity')
    for card in cards:
        for name in thresholds:
            for key in (*STATUSES, 'aabb_clear', 'polynomial_checks'):
                if stats['local'][card['id']][name][key] != old['cards'][card['id']][name][key]:
                    raise ValueError('local parent summary parity')
            if card['id'] == 'nominal' and any(stats['local'][card['id']][name][k] != stats['cumulative'][card['id']][name][k] for k in STATUSES):
                raise ValueError('zero-card reset parity')
    return {'frames_checked': len(frames), 'pair_intervals_checked': pairs, 'classifications': pairs*16,
            'local_parent_certificate_sha256': local_digest.hexdigest(), 'ordered_certificate_sha256': digest.hexdigest(),
            'polynomial_coefficients_sha256': coefficient_digest.hexdigest(), 'domains': stats}, counts


def execute(freeze, protocol, methods, independent=False):
    began = time.monotonic(); cases, outcomes, timings, configs, nominal, old, cards = source.inputs()
    rows = []; independent_counts = Counter(); errors = []
    for index, scenario in enumerate(cases):
        for arm in source.parent.parent.METHODS:
            key = (scenario['id'], arm)
            try:
                frames, context = source.parent.replay(scenario, arm, outcomes, timings, configs, nominal)
                result, checks = measure(scenario, frames, cards, protocol, old[key], methods, independent)
                rows.append({'scenario_id': scenario['id'], 'arm': arm, 'map_seed': scenario['seed'], 'fleet': len(scenario['vehicles']),
                             'status': 'COMPLETED', **context, **result}); independent_counts.update(checks)
            except ValueError as exc:
                error = {'scenario_id': scenario['id'], 'arm': arm, 'status': 'RETAINED_FAILURE', 'error': str(exc)}
                rows.append(error); errors.append(error)
        print({'slots_processed': 4*(index+1), 'independent': independent}, flush=True)
        if time.monotonic()-began > protocol['phase_wall_seconds']:
            raise ValueError('registered phase wall-time cap')
    pairs = sum(r.get('pair_intervals_checked', 0) for r in rows)
    classifications = sum(r.get('classifications', 0) for r in rows)
    status = 'PASS' if not errors and len(rows) == 96 and pairs == protocol['expected_pair_intervals'] and classifications == protocol['expected_classifications'] else 'FAIL'
    report = {'version': common.VERSION, 'status': status, 'freeze_sha256': freeze, 'source_binding_sha256': common.sha(common.HERE/'source-binding.json'),
              'rows': rows, 'errors': errors, 'scheduled_slots': 96, 'pair_intervals_checked': pairs, 'classifications': classifications,
              'new_independent_maps': 0, 'original_map_seeds': 12, 'new_measurements': 0, 'physical_validation': False,
              'physical_error_bound_coverage': False, 'policy_changed': False, 'fresh_timing_replication': False,
              'global_error_histories_are_additive_model_witnesses': True, 'different_overlap_witnesses_need_not_be_simultaneously_attainable': True,
              'nominal_stop_does_not_guarantee_discrepancy_arrest': True, 'total_vehicle_constraints_reimposed_on_discrepancy': False,
              'operating_authority': 'none'}
    return report, dict(independent_counts)
