"""Complete exposed cohort: combine a new travel bound with accepted witnesses."""
import argparse
from collections import Counter
import json
import bounds
import record
import source


def execute(pin, p):
    parent = source.accepted()
    cases = source.shared().inputs()
    scenarios = []
    by_id = {}
    for s in cases:
        jobs = bounds.jobs(s, p['maximum_endpoint_ticks'])
        row = {'scenario_id': s['id'], 'jobs': jobs, 'relaxation': bounds.relaxation(s, jobs)}
        scenarios.append(row)
        by_id[s['id']] = row
    rows = []
    for old in parent['rows']:
        new = by_id[old['scenario_id']]['relaxation']['upper_count']
        lower, before = old['attained_count'], old['certified_upper_count']
        upper = min(before, new)
        if not lower <= upper:
            raise ValueError('travel relaxation contradicts accepted attaining witness')
        rows.append({'row_id': old['row_id'], 'scenario_id': old['scenario_id'], 'spacing_m': old['spacing_m'],
                     'source_tasks': old['source_tasks'], 'parent_row_sha256': record.digest(old),
                     'parent_attained_count': lower, 'parent_upper_count': before,
                     'travel_relaxation_upper_count': new, 'attained_count': lower,
                     'certified_upper_count': upper, 'count_gap': upper-lower,
                     'count_status': 'EXACT_FINITE_FAMILY_OPTIMUM' if upper == lower else 'BOUND_GAP_OPEN',
                     'parent_witness_sha256': record.digest(old['witness']), 'new_service_sequence': False})
    counts = {'source_scenarios': len(cases), 'source_tasks': sum(len(s['tasks']) for s in cases),
              'count_roles': len(rows), 'retained_task_slots': sum(r['source_tasks'] for r in rows),
              'origin_comparisons': sum(len(j['origins']) for s in scenarios for j in s['jobs']),
              'subset_slots': sum(len(s['relaxation']['subset_finish_s']) for s in scenarios),
              'attained_services': sum(r['attained_count'] for r in rows),
              'certified_upper_services': sum(r['certified_upper_count'] for r in rows),
              'tightened_roles': sum(r['certified_upper_count'] < r['parent_upper_count'] for r in rows),
              'newly_closed_roles': sum(r['count_gap'] == 0 and r['parent_upper_count'] > r['parent_attained_count'] for r in rows),
              'count_statuses': dict(Counter(r['count_status'] for r in rows))}
    if (counts['source_scenarios'], counts['source_tasks'], counts['count_roles'], counts['retained_task_slots']) != (24, 120, 48, 240):
        raise ValueError('complete source cohort')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': source.PINS,
            'counts': counts, 'scenario_bounds': scenarios, 'rows': rows, 'unit_roles': p['unit_roles'], 'limits': p['limits'],
            'new_measurements': 0, 'new_route_search': False, 'new_service_sequences': 0,
            'physical_validation': False, 'arbitrary_motion_optimality': False,
            'fair_online_or_native_policy_comparison': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256')
    args = parser.parse_args()
    protocol = record.checked(args.freeze_sha256)
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-study-attempt.json', {'freeze_sha256': args.freeze_sha256, 'preserve_on_failure': True})
    value = execute(args.freeze_sha256, protocol)
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, value)
    elif record.sha(path) != args.study_sha256 or record.encoded(value) != path.read_bytes():
        raise ValueError('exact study replay differs')
    print(json.dumps({'status': 'PASS', 'sha256': record.sha(path), 'counts': value['counts']}, sort_keys=True))
