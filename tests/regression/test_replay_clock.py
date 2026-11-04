"""T2: measured clock is an explicit trace-replay input, never a new benchmark."""
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from replay import RecordedClock
from drone_coordination.scenarios import scenario
from drone_coordination.simulation import run


class ReplayClock(unittest.TestCase):
    def test_recorded_deadline_is_reproduced_and_restored(self):
        import drone_coordination.simulation as simulation
        original=simulation.time
        for duration,expected in [(2.1,10),(.001,0)]:
            clock=RecordedClock([duration]*10)
            with patch("drone_coordination.simulation.time",SimpleNamespace(perf_counter=clock.perf_counter)):
                result,timing=run(scenario(9,4))
            self.assertEqual(result["planning_timeouts"],expected)
            self.assertEqual(timing["planning_seconds"],[duration]*10)
            self.assertEqual(clock.calls,20)
            self.assertIs(simulation.time,original)

    def test_invalid_and_exhausted_tape(self):
        with self.assertRaises(ValueError):RecordedClock([float("nan")])
        with self.assertRaises(ValueError):RecordedClock([-1])
        clock=RecordedClock([1]);clock.perf_counter();clock.perf_counter()
        with self.assertRaises(ValueError):clock.perf_counter()


if __name__=="__main__":unittest.main()
