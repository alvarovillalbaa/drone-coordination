"""Complete exact count, incoming-origin and relaxed-subset tables."""
import argparse
import csv
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/incoming-travel-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record
import source

FREEZE = '98d1e4ffab986c400bd9f254303c71427366fd058ab4b3f4c7b828911bf7a8c0'
STUDY = 'd96cc6f30d3facf6b2be43f7e714e71172ab006fdbd2ef1aab2845a29e634963'
AUDIT = '3c099d17f24588d09c1135892fce38a82580913212c45c1af52e5e47dd4937c3'


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    protocol = record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json') == STUDY and record.sha(STAGE/'results/audit.json') == AUDIT
    report, audit = [record.load(STAGE/name) for name in ['results/study.json', 'results/audit.json']]
    assert report['status'] == audit['status'] == 'PASS' and audit['study_sha256'] == STUDY and audit['counts'] == report['counts']
    source.accepted()
    cases = {s['id']: s for s in source.shared().inputs()}
    counts = [{key: r[key] for key in ['row_id', 'scenario_id', 'spacing_m', 'source_tasks', 'parent_attained_count',
        'parent_upper_count', 'travel_relaxation_upper_count', 'attained_count', 'certified_upper_count', 'count_gap', 'count_status']} for r in report['rows']]
    jobs, origins, subsets = [], [], []
    for row in report['scenario_bounds']:
        sid = row['scenario_id']
        s = cases[sid]
        for job in row['jobs']:
            task = s['tasks'][job['task_index']]
            jobs.append({'scenario_id': sid, 'task_index': job['task_index'], 'task_id': task['id'],
                'payload_available': job['payload_available'], 'origin_count': len(job['origins']),
                'minimum_travel_s_exact': job['minimum_travel_s'] if job['minimum_travel_s'] is not None else 'NA',
                'dwell_s': task['service_s'], 'processing_lower_s_exact': job['processing_lower_s'] if job['processing_lower_s'] is not None else 'NA'})
            for origin in job['origins']:
                origins.append({'scenario_id': sid, 'task_index': job['task_index'], 'origin_kind': origin['kind'],
                    'origin_index': origin['index'], 'distance_squared_m2_exact': origin['distance_squared_m2'],
                    'minimum_endpoint_ticks': origin['minimum_endpoint_ticks']})
        for mask, finish in enumerate(row['relaxation']['subset_finish_s']):
            subsets.append({'scenario_id': sid, 'task_subset_mask': mask, 'selected_count': mask.bit_count(),
                'relaxed_feasible': finish is not None, 'earliest_relaxed_finish_s_exact': finish if finish is not None else 'NA'})
    tables = {'incoming-travel-counts.csv': counts, 'incoming-travel-jobs.csv': jobs,
              'incoming-travel-origins.csv': origins, 'incoming-travel-subsets.csv': subsets}
    result = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
        'counts': report['counts'], 'independent_counts': audit['independent_counts'],
        'tightened_roles': [r for r in report['rows'] if r['certified_upper_count'] < r['parent_upper_count']],
        'CSV_rows': {name: len(rows) for name, rows in tables.items()},
        'CSV_cells': sum(len(row) for rows in tables.values() for row in rows),
        'physical_validation': False, 'new_measurements': 0, 'new_route_search': False, 'new_service_sequences': 0,
        'source_proof_reused_in_place': True, 'limits': protocol['limits']}
    return result, {name: csv_bytes(rows) for name, rows in tables.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    analysis, payloads = analyze()
    payloads['incoming-travel-analysis.json'] = record.encoded(analysis)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'counts': analysis['counts'], 'CSV_rows': analysis['CSV_rows'], 'CSV_cells': analysis['CSV_cells']})
