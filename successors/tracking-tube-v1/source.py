"""Pinned nominal source replay; original outcomes are comparison targets only."""
import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / 'continuous-motion-v1'
spec = importlib.util.spec_from_file_location('tracking_nominal_source', PARENT / 'scripts/audit_study.py')
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)
cm = parent.cm


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError('duplicate JSON key')
            out[key] = value
        return out
    return json.loads(path.read_bytes(), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def checked():
    contract = load(HERE / 'source-contract.json')
    for name, metadata in contract['files'].items():
        path = OWNER / name
        if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink():
            raise ValueError('unconfined source path')
        if not path.resolve().is_relative_to(OWNER):
            raise ValueError('source escapes owner')
        if sha(path) != metadata['sha256'] or path.stat().st_size != metadata['bytes']:
            raise ValueError('source drift: ' + name)
    parent.check_bindings()
    cases, outcomes, timings, configs = parent.load_matrix()
    nominal = parent.read(PARENT / 'results.json.gz')
    index = {(r['scenario_id'], r['arm']): r for r in nominal['rows']}
    expected = {(s['id'], method) for s in cases for method in parent.METHODS}
    if len(index) != 96 or set(index) != expected or any(r['status'] != 'completed_audit' for r in index.values()):
        raise ValueError('complete nominal cohort required')
    return cases, outcomes, timings, configs, index


def replay(scenario, method, outcomes, timings, configs, nominal):
    key = (scenario['id'], method)
    original = outcomes[key]['result']
    tape = timings[key]['planning_seconds']
    clock = parent.RecordedClock(tape)
    with patch('drone_coordination.simulation.time', SimpleNamespace(perf_counter=clock.perf_counter)):
        actual, timing = parent.run(scenario, method, configs[method]['weights'], trace=True)
    if clock.calls != 2 * len(tape):
        raise ValueError('unconsumed original latency observation')
    parent.compare(tape, timing['planning_seconds'], 'latency')
    parent.compare({k: v for k, v in original.items() if k != 'frames'},
                   {k: v for k, v in actual.items() if k != 'frames'}, 'original outcome')
    if original['frames']:
        parent.compare(original['frames'], actual['frames'], 'original retained frames')
    trace_hash = parent.sha_value(actual['frames'])
    if trace_hash != nominal[key]['recomputed_trace_sha256']:
        raise ValueError('complete nominal trajectory hash differs')
    return actual['frames'], {'trace_sha256': trace_hash,
        'original_latency_samples_consumed': len(tape),
        'original_retained_frames_compared': len(original['frames']),
        'original_outcome_equivalent': True}

