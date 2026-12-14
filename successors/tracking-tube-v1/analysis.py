"""Postcapture provenance/claim readback and exclusive descriptive CSV exports."""
import argparse
from collections import Counter
import copy
import csv
from fractions import Fraction as F
import io
import json

import experiment as exp
import source
import tubes

FREEZE = '44fa6762172f61d5d29c02d3bbe1207dc3c20fbcba001897963220e82b08efec'
STUDY = '9eb82528f3cb973e151f29ffe6aaf5f335546a50ae19810a79f6f6410024e5dd'
AUDIT = '9ca13878343acb0bd293539442fc957af2b8ab26b9c8d42e4a3b53be67700621'
OUT = exp.HERE.parents[1] / 'docs/results/2026/11-18'


def validate(report):
    settings, cards, inputs = exp.checked(FREEZE)
    scenarios, _, timing, _, nominal = inputs
    assert report['status'] == 'PASS' and report['version'] == exp.VERSION
    assert report['freeze_sha256'] == FREEZE
    assert report['new_independent_maps'] == report['new_measurements'] == 0
    for flag in ['physical_validation', 'physical_error_bound_coverage', 'fresh_timing_replication', 'policy_changed']:
        assert report[flag] is False
    assert report['operating_authority'] == 'none'
    expected = [(s['id'], method) for s in scenarios for method in source.parent.METHODS]
    assert [(r['scenario_id'], r['arm']) for r in report['rows']] == expected
    assert len(report['rows']) == report['completed_slots'] == report['scheduled_slots'] == 96
    scenarios = {s['id']: s for s in scenarios}; rows = []; predicates = 0
    totals = {(c['id'], t): Counter() for c in cards for t in settings['thresholds']}
    for row in report['rows']:
        key = (row['scenario_id'], row['arm']); old = nominal[key]; s = scenarios[key[0]]
        assert row['status'] == 'COMPLETED' and row['original_outcome_equivalent'] is True
        assert row['trace_sha256'] == old['recomputed_trace_sha256']
        assert row['original_latency_samples_consumed'] == len(timing[key]['planning_seconds'])
        assert row['original_retained_frames_compared'] == old['original_retained_frames_compared']
        assert row['fleet'] == len(s['vehicles']) and row['map_seed'] == s['seed']
        assert row['frames_checked'] == round(s['horizon_s'] / s['dt_s'])
        pairs = row['frames_checked'] * row['fleet'] * (row['fleet'] - 1) // 2
        assert row['pair_intervals_checked'] == pairs and row['card_threshold_pair_checks'] == pairs * 8
        assert set(row['cards']) == {c['id'] for c in cards}
        predicates += 9
        for threshold in settings['thresholds']:
            base = row['cards']['nominal'][threshold]
            assert base['BALL_OVERLAP'] == old['audit']['thresholds'][threshold]['definite_violation_pair_intervals']
            previous_overlap = 0; previous_clear = pairs
            for c in cards:
                item = row['cards'][c['id']][threshold]
                for field in ['ROBUST_CLEAR', 'BALL_OVERLAP', 'INDETERMINATE', 'aabb_clear', 'polynomial_checks', 'nominal_clear_lost']:
                    assert type(item[field]) is int and item[field] >= 0
                assert sum(item[k] for k in exp.STATUSES) == pairs
                assert item['aabb_clear'] + item['polynomial_checks'] == pairs
                assert item['ROBUST_CLEAR'] >= item['aabb_clear']
                assert item['BALL_OVERLAP'] >= previous_overlap and item['ROBUST_CLEAR'] <= previous_clear
                previous_overlap, previous_clear = item['BALL_OVERLAP'], item['ROBUST_CLEAR']
                assert item['INDETERMINATE'] == 0
                assert item['nominal_clear_lost'] == item['BALL_OVERLAP'] - base['BALL_OVERLAP']
                example = item['example_overlap']
                if item['BALL_OVERLAP']:
                    assert example is not None
                    p = tuple(map(F, example['polynomial_m2_exact'])); u = F(example['witness_u_exact'])
                    assert len(p) == 5 and 0 <= u <= 1
                    assert tubes.evaluate(p, u) == F(example['signed_margin_m2_exact']) < 0
                else:
                    assert example is None
                for field in ['ROBUST_CLEAR', 'BALL_OVERLAP', 'INDETERMINATE', 'aabb_clear', 'polynomial_checks', 'nominal_clear_lost']:
                    totals[c['id'], threshold][field] += item[field]
                rows.append({'scenario_id': row['scenario_id'], 'arm': row['arm'],
                    'map_seed': row['map_seed'], 'fleet': row['fleet'], 'card_id': c['id'],
                    'threshold': threshold, 'pair_intervals': pairs,
                    'robust_clear': item['ROBUST_CLEAR'], 'ball_overlap': item['BALL_OVERLAP'],
                    'indeterminate': item['INDETERMINATE'], 'nominal_clear_lost': item['nominal_clear_lost'],
                    'polynomial_checks': item['polynomial_checks'], 'aabb_clear': item['aabb_clear'],
                    'physical_validation': False})
                predicates += 14
    assert sum(r['pair_intervals_checked'] for r in report['rows']) == report['pair_intervals_checked'] == 111360
    assert sum(r['card_threshold_pair_checks'] for r in report['rows']) == report['card_threshold_pair_checks'] == 890880
    return rows, totals, predicates


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader(); writer.writerows(rows)
    decoded = list(csv.DictReader(io.StringIO(stream.getvalue())))
    assert len(decoded) == len(rows)
    for actual, expected in zip(decoded, rows):
        assert actual == {key: str(value) for key, value in expected.items()}
    return stream.getvalue().encode(), len(rows) * len(rows[0])


def build():
    assert source.sha(exp.HERE / 'results/study.json') == STUDY
    assert source.sha(exp.HERE / 'results/independent.json') == AUDIT
    report = source.load(exp.HERE / 'results/study.json')
    audit = source.load(exp.HERE / 'results/independent.json')
    assert audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    assert audit['unresolved_independent_checks'] == 0 and len(audit['rows']) == 96
    rows, totals, predicates = validate(report)
    aggregate = [{'card_id': c, 'threshold': t, **dict(count)} for (c, t), count in totals.items()]
    table, fields = csv_bytes(rows); grouped, extra_fields = csv_bytes(aggregate)
    counts = Counter()
    for row in audit['rows']:
        for key, value in row.items():
            if type(value) is int:
                counts[key] += value
    summary = {'version': exp.VERSION, 'freeze_sha256': FREEZE, 'study_sha256': STUDY,
        'independent_sha256': AUDIT, 'status': 'PASS', 'scheduled_slots': 96,
        'original_map_seeds': 12, 'new_independent_maps': 0, 'new_measurements': 0,
        'frames_checked': sum(r['frames_checked'] for r in report['rows']),
        'original_latency_samples_consumed': sum(r['original_latency_samples_consumed'] for r in report['rows']),
        'original_retained_frames_compared': sum(r['original_retained_frames_compared'] for r in report['rows']),
        'pair_intervals_checked': 111360, 'card_threshold_pair_checks': 890880,
        'aggregate': aggregate, 'independent_counts': dict(counts),
        'grouped_readback_predicates': predicates, 'CSV_fields_read_back': fields + extra_fields,
        'physical_validation': False, 'physical_error_bound_coverage': False,
        'fresh_timing_replication': False, 'policy_changed': False, 'operating_authority': 'none',
        'interpretation': 'Ball overlap is loss of clearance for an authored relaxed discrepancy family, not a new observed collision, calibrated risk or feasible aircraft perturbation.'}
    return summary, table, grouped, report


def refusals(report):
    target = next(i for i, row in enumerate(report['rows']) if row['cards']['large']['collision']['example_overlap'])
    mutations = [lambda r: r['rows'].pop(),
        lambda r: r['rows'].__setitem__(0, copy.deepcopy(r['rows'][1])),
        lambda r: r.__setitem__('physical_validation', True),
        lambda r: r.__setitem__('physical_error_bound_coverage', True),
        lambda r: r.__setitem__('new_independent_maps', 1),
        lambda r: r['rows'][0].__setitem__('trace_sha256', '0' * 64),
        lambda r: r['rows'][0]['cards']['nominal']['collision'].__setitem__('ROBUST_CLEAR', -1),
        lambda r: r['rows'][0]['cards']['nominal']['collision'].__setitem__('aabb_clear', 999999),
        lambda r: r['rows'][target]['cards']['large']['collision']['example_overlap'].__setitem__('witness_u_exact', '2'),
        lambda r: r['rows'][target]['cards']['large']['collision']['example_overlap'].__setitem__('signed_margin_m2_exact', '1')]
    for change in mutations:
        forged = copy.deepcopy(report); change(forged)
        try:
            validate(forged)
        except (AssertionError, ValueError, KeyError):
            continue
        raise ValueError('forged source or claim admitted')
    return len(mutations)


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true')
    parser.add_argument('--refusals', action='store_true'); args = parser.parse_args()
    summary, table, grouped, report = build()
    if args.refusals:
        print(json.dumps({'status': 'PASS', 'in_memory_claim_refusals': refusals(report)})); return
    for path, data in [(OUT / 'tracking-tube-analysis.json', exp.encoded(summary)),
                       (OUT / 'tracking-tube-slots.csv', table),
                       (OUT / 'tracking-tube-totals.csv', grouped)]:
        if args.check:
            assert path.read_bytes() == data
        else:
            with path.open('xb') as stream:
                stream.write(data)
    print(json.dumps(summary))


if __name__ == '__main__':
    main()

