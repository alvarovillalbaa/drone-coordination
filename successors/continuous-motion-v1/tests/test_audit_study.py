from copy import deepcopy
import importlib.util
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from drone_coordination.scenarios import scenario
from drone_coordination.simulation import run

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_study.py"
spec = importlib.util.spec_from_file_location("continuous_audit_study", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = scenario(8000, 2, 1, "blocks", "acceleration")
        # A deterministic clock is mandatory even for this small trace fixture.
        clock = audit.RecordedClock([0.] * 10)
        with patch("drone_coordination.simulation.time", audit.SimpleNamespace(perf_counter=clock.perf_counter)):
            cls.result, _ = run(cls.s, trace=True)
        cls.frames = cls.result["frames"]
        cls.original_read = staticmethod(audit.read)
        cls.original_cases = cls.original_read(audit.ROOT / "experiments/main-v1/cases.json.gz")
        cls.original_rows = cls.original_read(audit.ROOT / "results/main-v1/runs.json.gz")
        cls.original_times = cls.original_read(audit.ROOT / "results/main-v1/timings.json")

    def test_valid_trace_and_all_pair_chord_accounting(self):
        r = audit.audit_frames(self.s, self.frames)
        self.assertEqual(r["pair_intervals_checked"], 80)
        self.assertEqual(r["frames_checked"], 80)
        self.assertEqual(r["polynomial_pair_intervals"] + r["conservatively_pruned_pair_intervals"], 80)
        for name, key in [("collision", "collision_pair_steps"), ("separation", "separation_pair_steps")]:
            self.assertEqual(r["thresholds"][name]["original_chord_violation_pair_intervals"], self.result[key])

    def test_refuse_missing_nonfinite_chronology_endpoint_and_acceleration(self):
        mutations = []
        f = deepcopy(self.frames); f.pop(); mutations.append(f)
        f = deepcopy(self.frames); del f[0]["velocities_m_s"]; mutations.append(f)
        f = deepcopy(self.frames); f[1]["time_s"] = f[0]["time_s"]; mutations.append(f)
        f = deepcopy(self.frames); f[0]["positions_m"][0][0] = math.nan; mutations.append(f)
        f = deepcopy(self.frames); f[0]["velocities_m_s"][0][0] = math.inf; mutations.append(f)
        f = deepcopy(self.frames); f[0]["positions_m"][0][0] += .01; mutations.append(f)
        f = deepcopy(self.frames); f[0]["modes"][0] = "landed_low_battery"; f[0]["velocities_m_s"][0] = [1., 0.]; mutations.append(f)
        for i, frames in enumerate(mutations):
            with self.subTest(mutation=i), self.assertRaises(ValueError):
                audit.audit_frames(self.s, frames)

    def test_matrix_refuses_missing_duplicate_and_unregistered_evidence(self):
        def read_with(rows=None, times=None):
            def read(path):
                if path.name == "runs.json.gz": return rows if rows is not None else self.original_rows
                if path.name == "timings.json": return times if times is not None else self.original_times
                return self.original_read(path)
            return read
        mutations = [(self.original_rows[:-1], None),
                     ([*self.original_rows, self.original_rows[0]], None),
                     (None, {**self.original_times, "rows": self.original_times["rows"][:-1]})]
        unregistered = deepcopy(self.original_rows)
        unregistered[0]["arm"] = "unregistered"
        mutations.append((unregistered, None))
        for i, (rows, times) in enumerate(mutations):
            with self.subTest(mutation=i), patch.object(audit, "read", side_effect=read_with(rows, times)), \
                    self.assertRaises(ValueError):
                audit.load_matrix()

    def test_source_tape_refuses_invalid_values_and_overconsumption(self):
        for values in [[math.nan], [math.inf], [-1.]]:
            with self.assertRaises(ValueError):
                audit.RecordedClock(values)
        clock = audit.RecordedClock([.125])
        self.assertEqual([clock.perf_counter(), clock.perf_counter()], [0., .125])
        with self.assertRaises(ValueError):
            clock.perf_counter()


if __name__ == "__main__":
    unittest.main()
