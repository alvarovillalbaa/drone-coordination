"""Postcapture finite-matrix summaries; no new nominal or error trajectories."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]; OUT = OWNER/'docs/results/2026/11-19'; STAGE = OWNER/'successors/cumulative-tracking-v1'
sys.path.insert(0, str(STAGE)); import records
FREEZE = 'a16db25336e4d6905858e3bb964e78a1cf5c017d827d9ba04cd2b507c19a8633'
STUDY = 'e6411376c283cecd470903ff36dae8d17916bf6fae2f42aa134b4fa1710d351c'
AUDIT = '09871940827aa8253719fd374dba96fe6564027bf7b5bdcf52835927939bae94'


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def outward(value, places=6):
    q = Q(value); n = 10**places; a = q.numerator*n//q.denominator; b = -((-q.numerator*n)//q.denominator)
    def display(v):
        sign = '-' if v < 0 else ''; v = abs(v)
        return sign+str(v//n)+'.'+str(v % n).zfill(places)
    return [display(a), display(b)]


def analyze():
    records.checked(FREEZE)
    assert records.sha(STAGE/'results/study.json') == STUDY and records.sha(STAGE/'results/audit.json') == AUDIT
    study = records.load(STAGE/'results/study.json'); audit = records.load(STAGE/'results/audit.json')
    assert study['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY
    cards = records.load(OWNER/'successors/tracking-tube-v1/cards.json')['cards']; slots = []; totals = []
    for row in study['rows']:
        for domain in ('local', 'cumulative'):
            for card in cards:
                for threshold in ('collision', 'separation'):
                    item = row['domains'][domain][card['id']][threshold]; example = item['example_overlap']
                    slots.append({'scenario_id': row['scenario_id'], 'arm': row['arm'], 'map_seed': row['map_seed'], 'fleet': row['fleet'],
                                  'domain': domain, 'card': card['id'], 'threshold': threshold, 'pair_intervals': row['pair_intervals_checked'],
                                  'clear': item['ROBUST_CLEAR'], 'overlap': item['BALL_OVERLAP'], 'indeterminate': item['INDETERMINATE'],
                                  'aabb_clear': item['aabb_clear'], 'polynomial_checks': item['polynomial_checks'], 'local_clear_lost': item['local_clear_lost'],
                                  'first_example_tick': '' if example is None else example['tick'],
                                  'has_whole_time_error_history': example is not None and 'full_time_error_history' in example})
    for domain in ('local', 'cumulative'):
        for card in cards:
            for threshold in ('collision', 'separation'):
                selected = [r for r in slots if (r['domain'], r['card'], r['threshold']) == (domain, card['id'], threshold)]
                totals.append({'domain': domain, 'card': card['id'], 'threshold': threshold, 'slots': len(selected),
                               **{key: sum(r[key] for r in selected) for key in ('pair_intervals', 'clear', 'overlap', 'indeterminate', 'local_clear_lost')},
                               'slots_with_overlap': sum(r['overlap'] > 0 for r in selected),
                               'whole_time_histories': sum(r['has_whole_time_error_history'] for r in selected)})
    example = None
    for row in study['rows']:
        item = row['domains']['cumulative']['small']['collision']
        if item['example_overlap'] is not None:
            ex = item['example_overlap']; w = ex['full_time_error_history']
            example = {'scenario_id': row['scenario_id'], 'arm': row['arm'], 'card': 'small', 'threshold': 'collision',
                       'selection': 'First cumulative overlap example in source order;not necessarily a newly lost local-clear interval.',
                       'tick': ex['tick'], 'witness_u_exact': ex['witness_u_exact'], 'global_time_s_exact': w['global_time_s_exact'],
                       'direction_norm_squared_outward': outward(w['direction_norm_squared_exact']),
                       'attained_distance_squared_m2_outward': outward(w['actual_pair_distance_squared_m2_exact']),
                       'full_time_error_history': w}; break
    tables = {'cumulative-tracking-slots.csv': slots, 'cumulative-tracking-totals.csv': totals}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    analysis = {'version': records.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': STUDY, 'audit': AUDIT},
                'scheduled_slots': 96, 'pair_intervals': study['pair_intervals_checked'], 'classifications': study['classifications'],
                'totals': totals, 'independent_counts': audit['counts'], 'full_time_histories': sum(r['whole_time_histories'] for r in totals),
                'radius_at_80s_exact': {c['id']: str(2*Q(c['position'])+160*Q(c['velocity'])+6400*Q(c['acceleration'])) for c in cards},
                'first_cumulative_overlap_example_selected_after_capture': example,
                'CSV': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[name])} for name, raw in payloads.items()},
                'original_local_source_certificates_reproduced': 96, 'same_nominal_traces_and_latency_inputs': True,
                'overlaps_are_not_new_nominal_or_physical_collisions': True, 'distinct_witnesses_are_not_simultaneous_accident_counts': True,
                'new_measurements': 0, 'new_independent_maps': 0, 'physical_error_bound_coverage': False,
                'physical_validation': False, 'operating_authority': 'none'}
    return analysis, tables, payloads


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    analysis, tables, payloads = analyze(); payloads['cumulative-tracking-analysis.json'] = records.encoded(analysis)
    for name, raw in payloads.items():
        assert len(raw) <= 4194304
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'CSV_rows': sum(map(len, tables.values())), 'CSV_cells': sum(len(r) for rows in tables.values() for r in rows), 'totals': analysis['totals']})


if __name__ == '__main__':
    main()
