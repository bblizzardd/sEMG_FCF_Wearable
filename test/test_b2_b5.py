import unittest

import numpy as np

from scripts.run_b2_afe_current import summarize_b2_records
from scripts.run_b5_sinc3_sweep import (
    ADC_FULL_SCALE,
    LSB_MV,
    fit_sine_amplitude,
    rc_mag,
    sinc3_mag,
    summarize_b5_records,
)


class B2PowerTests(unittest.TestCase):
    def test_paired_delta_cancels_common_baseline_drift(self):
        records = [
            {'rep': 1, 'state': 'power-down', 'fdr_sps': 0, 'mean_ma': 4.9100},
            {'rep': 1, 'state': 'standby', 'fdr_sps': 0, 'mean_ma': 4.9900},
            {'rep': 1, 'state': 'active_2000', 'fdr_sps': 2000, 'mean_ma': 5.2800},
            {'rep': 2, 'state': 'power-down', 'fdr_sps': 0, 'mean_ma': 4.9300},
            {'rep': 2, 'state': 'standby', 'fdr_sps': 0, 'mean_ma': 5.0100},
            {'rep': 2, 'state': 'active_2000', 'fdr_sps': 2000, 'mean_ma': 5.3000},
            {'rep': 3, 'state': 'power-down', 'fdr_sps': 0, 'mean_ma': 4.9500},
            {'rep': 3, 'state': 'standby', 'fdr_sps': 0, 'mean_ma': 5.0300},
            {'rep': 3, 'state': 'active_2000', 'fdr_sps': 2000, 'mean_ma': 5.3200},
        ]
        summary = {row['state']: row for row in summarize_b2_records(records, source_mv=3300)}

        self.assertAlmostEqual(summary['power-down']['delta_pd_mean_ma'], 0.0, places=6)
        self.assertAlmostEqual(summary['standby']['current_mean_ma'], 5.0100, places=6)
        self.assertAlmostEqual(summary['standby']['current_sd_ma'], 0.0200, places=6)
        self.assertAlmostEqual(summary['standby']['delta_pd_mean_ma'], 0.0800, places=6)
        self.assertAlmostEqual(summary['standby']['delta_pd_sd_ma'], 0.0, places=6)
        self.assertAlmostEqual(summary['active_2000']['delta_pd_mean_ma'], 0.3700, places=6)
        self.assertAlmostEqual(summary['active_2000']['delta_power_mw'], 0.3700 * 3.3, places=6)


class B5SweepTests(unittest.TestCase):
    def test_sinc3_and_rc_match_decision_notes_section3(self):
        sinc3_2k_450_db = 20.0 * np.log10(sinc3_mag(450.0, 2000))
        sinc3_1k_450_db = 20.0 * np.log10(sinc3_mag(450.0, 1000))
        rc_450_db = 20.0 * np.log10(rc_mag(450.0, 840.0))
        rc_237_5_db = 20.0 * np.log10(rc_mag(237.5, 840.0))

        self.assertAlmostEqual(sinc3_2k_450_db, -2.21, places=2)
        self.assertAlmostEqual(sinc3_1k_450_db, -9.34, places=2)
        self.assertAlmostEqual(rc_450_db, -1.10, places=2)
        self.assertAlmostEqual(rc_237_5_db, -0.33, places=2)

    def test_fit_sine_amplitude_accurate_with_clock_drift_and_noise(self):
        rng = np.random.default_rng(42)
        fs_actual = 2000.0 * 1.00115
        n_samples = 6000
        t_s = np.arange(n_samples) / fs_actual
        times_us = np.round(t_s * 1e6).astype(np.int64) + 500_000

        true_freq_hz = 260.37
        true_amp_mv = 42.5
        true_dc_mv = -3.2
        signal_mv = (
            true_dc_mv
            + true_amp_mv * np.sin(2.0 * np.pi * true_freq_hz * t_s + 0.7)
            + rng.normal(0.0, 0.005, size=n_samples)
        )
        raw_counts = np.round(signal_mv / LSB_MV).astype(np.int64)

        fit = fit_sine_amplitude(times_us, raw_counts, target_freq_hz=260.0)
        amp_err_db = abs(20.0 * np.log10(fit['amp_mv'] / true_amp_mv))

        self.assertFalse(fit['clipped'])
        self.assertLess(abs(fit['freq_hz'] - true_freq_hz), 0.01)
        self.assertLess(amp_err_db, 0.02)
        self.assertAlmostEqual(fit['dc_mv'], true_dc_mv, delta=0.05)
        self.assertGreater(fit['snr_db'], 60.0)

    def test_fit_sine_detects_clipping(self):
        times_us = np.arange(200) * 500
        raw_counts = np.zeros(200, dtype=np.int64)
        raw_counts[10:] = np.round(100.0 / LSB_MV * np.sin(2.0 * np.pi * 80.0 * times_us[10:] * 1e-6)).astype(np.int64)
        raw_counts[50] = int(0.96 * ADC_FULL_SCALE)
        fit = fit_sine_amplitude(times_us, raw_counts, target_freq_hz=80.0)
        self.assertTrue(fit['clipped'])

    def test_summarize_b5_cross_rate_ratio(self):
        amp_20_2k = 50.0 * sinc3_mag(20.0, 2000) * rc_mag(20.0)
        amp_20_1k = 50.0 * sinc3_mag(20.0, 1000) * rc_mag(20.0)
        amp_450_2k = 50.0 * sinc3_mag(450.0, 2000) * rc_mag(450.0)
        amp_450_1k = 50.0 * sinc3_mag(450.0, 1000) * rc_mag(450.0)
        records = [
            {'fdr_sps': 2000, 'target_freq_hz': 20.0, 'freq_hz': 20.0, 'amp_mv': amp_20_2k, 'dc_mv': 0.0, 'snr_db': 70.0},
            {'fdr_sps': 1000, 'target_freq_hz': 20.0, 'freq_hz': 20.0, 'amp_mv': amp_20_1k, 'dc_mv': 0.0, 'snr_db': 70.0},
            {'fdr_sps': 2000, 'target_freq_hz': 450.0, 'freq_hz': 450.0, 'amp_mv': amp_450_2k, 'dc_mv': 0.0, 'snr_db': 70.0},
            {'fdr_sps': 1000, 'target_freq_hz': 450.0, 'freq_hz': 450.0, 'amp_mv': amp_450_1k, 'dc_mv': 0.0, 'snr_db': 60.0},
        ]
        by_key = {(r['fdr_sps'], r['target_freq_hz']): r for r in summarize_b5_records(records)}
        self.assertAlmostEqual(by_key[(1000, 450.0)]['err_vs_theo_db'], 0.0, places=6)
        self.assertAlmostEqual(by_key[(1000, 450.0)]['err_sinc3_ratio_db'], 0.0, places=6)
        self.assertAlmostEqual(by_key[(2000, 450.0)]['db_ratio_vs_2000'], 0.0, places=6)


if __name__ == '__main__':
    unittest.main()
