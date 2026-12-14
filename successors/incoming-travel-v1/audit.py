"""Integer-root endpoint bounds, backward subset DP and old witness readback."""
import argparse
from collections import Counter
from fractions import Fraction as Q
from math import isqrt
import json
import sys
import record
import source


def need(condition, message):
    if not condition:
        raise ValueError(message)


def root_ceiling(value, degree):
    need(value >= 0 and degree in (2, 4), 'root domain')
    root = isqrt(value.numerator//value.denominator)
    if degree == 4:
        root = isqrt(root)
    return root+(root**degree < value)


def endpoint_ticks(d2, speed, acceleration, limit):
    d2, speed, acceleration = map(Q, (d2, speed, acceleration))
    need(d2 >= 0 and speed > 0 and acceleration > 0, 'endpoint domain')
    k = max(root_ceiling(36*d2/speed**2, 2), root_ceiling(9216*d2/acceleration**2, 4))
    need(k <= limit, 'endpoint tick cap')
    need(36*d2 <= speed**2*k*k and 9216*d2 <= acceleration**2*k**4, 'endpoint admitted tick')
    if k:
        need(36*d2 > speed**2*(k-1)**2 or 9216*d2 > acceleration**2*(k-1)**4, 'endpoint minimal tick')
    return k


def jobs(s, limit):
    out = []
    for j, task in enumerate(s['tasks']):
        vehicle_indices = [i for i, v in enumerate(s['vehicles']) if task['payload'] in v['payloads']]
        rows = []
        keys = [('vehicle', i) for i in vehicle_indices]
        if vehicle_indices:
            keys.extend(('task', k) for k in range(len(s['tasks'])) if k != j)
        for kind, index in keys:
            point = (s['vehicles'] if kind == 'vehicle' else s['tasks'])[index]['position_m']
            d2 = sum((Q(point[axis])-Q(task['position_m'][axis]))**2 for axis in range(2))
            rows.append({'kind': kind, 'index': index, 'distance_squared_m2': d2,
                         'minimum_endpoint_ticks': endpoint_ticks(d2, s['speed_m_s'], s['accel_m_s2'], limit)})
        shortest = min((r['minimum_endpoint_ticks'] for r in rows), default=None)
        out.append({'task_index': j, 'payload_available': bool(vehicle_indices), 'origins': rows,
                    'minimum_travel_s': Q(shortest, 4) if shortest is not None else None,
                    'processing_lower_s': Q(shortest, 4)+Q(task['service_s']) if shortest is not None else None})
    return out


def relaxation(s, rows):
    cap = Q(s['horizon_s'])
    loss = s['faults']['localization_loss_s']
    if loss is not None:
        cap = min(cap, Q(loss))
    if Q(s['hover_w']) > 0:
        for v in s['vehicles']:
            usable = Q(s['capacity_wh'])*Q(v['soc'])-Q(s['capacity_wh'])*Q(.15)
            cap = min(cap, usable/(Q(s['hover_w'])/3600))
    need(cap >= 0, 'initial reserve')
    dp = {0: Q(0)}
    for subset in range(1, 1 << len(rows)):
        finishes = []
        for j, row in enumerate(rows):
            if not subset & (1 << j) or not row['payload_available']:
                continue
            previous = subset ^ (1 << j)
            if previous not in dp:
                continue
            task = s['tasks'][j]
            finish = max(dp[previous], Q(task['arrival_s']))+row['processing_lower_s']
            if finish <= cap and finish <= Q(task['deadline_s']):
                finishes.append(finish)
        if finishes:
            dp[subset] = min(finishes)
    return {'effective_time_cap_s': cap,
            'total_processing_lower_s': sum(r['processing_lower_s'] for r in rows) if all(r['payload_available'] for r in rows) else None,
            'upper_count': max(mask.bit_count() for mask in dp), 'feasible_subset_count': len(dp),
            'subset_finish_s': [dp.get(mask) for mask in range(1 << len(rows))]}


def check_report(report, pin, protocol):
    """Check every scientific report field without the new primary modules."""
    need(not any(name in sys.modules for name in ['bounds', 'study']), 'new primary module imported')
    parent = source.accepted()
    cases = source.shared().inputs()
    need(report['version'] == record.VERSION and report['status'] == 'PASS' and report['freeze_sha256'] == pin, 'header')
    need(report['parent_pins'] == source.PINS and report['unit_roles'] == protocol['unit_roles'] and report['limits'] == protocol['limits'], 'bindings/units/limits')
    expected_scenarios = []
    new_bounds = {}
    for s in cases:
        job_rows = jobs(s, protocol['maximum_endpoint_ticks'])
        relaxed = relaxation(s, job_rows)
        expected_scenarios.append({'scenario_id': s['id'], 'jobs': job_rows, 'relaxation': relaxed})
        new_bounds[s['id']] = relaxed['upper_count']
    need(report['scenario_bounds'] == record.pack(expected_scenarios), 'all origins and subset finishes')
    expected_rows = []
    for old in parent['rows']:
        lower, before = old['attained_count'], old['certified_upper_count']
        upper = min(before, new_bounds[old['scenario_id']])
        need(lower <= upper, 'accepted witness contradicts relaxed bound')
        expected_rows.append({'row_id': old['row_id'], 'scenario_id': old['scenario_id'], 'spacing_m': old['spacing_m'],
            'source_tasks': old['source_tasks'], 'parent_row_sha256': record.digest(old),
            'parent_attained_count': lower, 'parent_upper_count': before,
            'travel_relaxation_upper_count': new_bounds[old['scenario_id']], 'attained_count': lower,
            'certified_upper_count': upper, 'count_gap': upper-lower,
            'count_status': 'EXACT_FINITE_FAMILY_OPTIMUM' if upper == lower else 'BOUND_GAP_OPEN',
            'parent_witness_sha256': record.digest(old['witness']), 'new_service_sequence': False})
    need(report['rows'] == expected_rows, 'every combined count row')
    counts = {'source_scenarios': len(cases), 'source_tasks': sum(len(s['tasks']) for s in cases),
        'count_roles': len(expected_rows), 'retained_task_slots': sum(r['source_tasks'] for r in expected_rows),
        'origin_comparisons': sum(len(j['origins']) for s in expected_scenarios for j in s['jobs']),
        'subset_slots': sum(1 << len(s['tasks']) for s in cases),
        'attained_services': sum(r['attained_count'] for r in expected_rows),
        'certified_upper_services': sum(r['certified_upper_count'] for r in expected_rows),
        'tightened_roles': sum(r['certified_upper_count'] < r['parent_upper_count'] for r in expected_rows),
        'newly_closed_roles': sum(r['count_gap'] == 0 and r['parent_upper_count'] > r['parent_attained_count'] for r in expected_rows),
        'count_statuses': dict(Counter(r['count_status'] for r in expected_rows))}
    need(report['counts'] == counts, 'complete summary')
    need(type(report['new_measurements']) is int and report['new_measurements'] == 0 and type(report['new_service_sequences']) is int and report['new_service_sequences'] == 0, 'no new measurements/sequences')
    for name in ['new_route_search', 'physical_validation', 'arbitrary_motion_optimality', 'fair_online_or_native_policy_comparison']:
        need(report[name] is False, 'unsupported claim:'+name)
    need(report['operating_authority'] == 'none', 'authority')
    need(set(report) == {'version', 'status', 'freeze_sha256', 'parent_pins', 'counts', 'scenario_bounds', 'rows', 'unit_roles', 'limits', 'new_measurements', 'new_route_search', 'new_service_sequences', 'physical_validation', 'arbitrary_motion_optimality', 'fair_online_or_native_policy_comparison', 'operating_authority'}, 'whole report schema')
    return parent, cases, counts


def verify(report, pin, study_sha):
    protocol = record.checked(pin)
    parent, cases, counts = check_report(report, pin, protocol)
    api = source.audit_api()
    api.inherit.secondary().independent_process()
    payload = source.module('record.py').read_proof(parent['proof'])
    independent = Counter()
    by_id = {s['id']: s for s in cases}
    for row in parent['rows']:
        ctx = api.Context(by_id[row['scenario_id']], Q(row['spacing_m']), record.load(source.PARENT/'protocol.json'), independent)
        indices = sorted({event['route_index'] for event in row['witness']['events']})
        for index in indices:
            entry = payload['route_catalogue'][index]
            need((entry['scenario_id'], entry['spacing_m']) == (row['scenario_id'], row['spacing_m']), 'selected route source role')
            ctx.route(index, entry)
        reconstructed = ctx.witness(row['witness']['sequence'])
        need(record.pack(reconstructed) == row['witness'], 'complete accepted witness reconstruction')
        independent['attaining_witnesses'] += 1
        independent['task_ledger_rows'] += len(reconstructed['tasks'])
        independent['vehicle_ledger_rows'] += len(reconstructed['vehicles'])
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': study_sha,
        'counts': counts, 'independent_counts': dict(independent), 'new_primary_imported': False,
        'parent_entire_upper_search_reexecuted': False, 'parent_selected_witnesses_reconstructed': True,
        'shared_source_Fraction_written_model_and_parent_geometry_APIs': True, 'formal_proof_checker': False,
        'physical_validation': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256')
    args = parser.parse_args()
    need(record.sha(record.HERE/'results/study.json') == args.study_sha256, 'external study identity')
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-audit-attempt.json', {'freeze_sha256': args.freeze_sha256, 'study_sha256': args.study_sha256, 'preserve_on_failure': True})
    result = verify(record.load(record.HERE/'results/study.json'), args.freeze_sha256, args.study_sha256)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.audit_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact audit replay differs')
    print(json.dumps({'status': 'PASS', 'sha256': record.sha(path), 'counts': result['counts'], 'independent_counts': result['independent_counts']}, sort_keys=True))
