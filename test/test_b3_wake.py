import unittest

import numpy as np

from scripts.run_b3_wake import REST_MODES, integrate_wake_charge, settled_sample_time


class WakeAnalysisTests(unittest.TestCase):
    def test_reports_first_sample_of_settled_segment(self):
        times = np.arange(100) * 2000 + 100_000
        readings = np.full(times.size, 21_000)
        readings[:5] = 500
        readings[14] = 19_000
        self.assertEqual(settled_sample_time(times, readings, 500), times[15])

    def test_rejects_flat_trace_without_test_signal(self):
        times = np.arange(100) * 2000 + 100_000
        with self.assertRaisesRegex(ValueError, 'test signal'):
            settled_sample_time(times, np.full(times.size, 12), 500)

    def test_integrates_total_and_excess_above_rest(self):
        current = np.array([4, 4, 4, 4, 6, 6, 6, 6, 6], dtype=float)
        marker = np.array([0, 0, 0, 0, 1, 1, 1, 1, 0], dtype=bool)
        total, excess, rest = integrate_wake_charge(current, marker, 3000, 1000, baseline_ms=2)
        self.assertAlmostEqual(total, 18)
        self.assertAlmostEqual(excess, 6)
        self.assertAlmostEqual(rest, 4)

    def test_integrates_fractional_last_sample(self):
        current = np.array([4, 4, 4, 4, 6, 8, 6, 6, 6], dtype=float)
        marker = np.array([0, 0, 0, 0, 1, 1, 1, 1, 0], dtype=bool)
        total, excess, _ = integrate_wake_charge(current, marker, 1500, 1000, baseline_ms=2)
        self.assertAlmostEqual(total, 10)
        self.assertAlmostEqual(excess, 4)

    def test_rest_modes_match_decision_notes(self):
        self.assertEqual(REST_MODES, ('standby', 'power-down'))

    def test_rejects_missing_marker(self):
        with self.assertRaisesRegex(ValueError, 'marker'):
            integrate_wake_charge(np.ones(9), np.zeros(9, dtype=bool), 3000, 1000)


if __name__ == '__main__':
    unittest.main()
