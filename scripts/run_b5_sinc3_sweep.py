"""Measure ADS1292R Sinc3 x analog RC frequency response via sine-wave sweep (HW-1 B-5)."""

import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

try:
    from scripts.run_b2_afe_current import open_esp_serial
except ImportError:
    from run_b2_afe_current import open_esp_serial

VREF_V = 2.42
GAIN = 6
ADC_FULL_SCALE = (1 << 23) - 1
LSB_MV = (VREF_V / (GAIN * ADC_FULL_SCALE)) * 1000.0
F_MOD_HZ = 128_000.0
RC_FC_HZ = 840.0
RC_FC_LO_HZ = 730.0
RC_FC_HI_HZ = 990.0

DEFAULT_FREQS_HZ = (20, 40, 80, 130, 180, 230, 260, 320, 390, 450)
DEFAULT_RATES_SPS = (2000, 1000, 500)


def sinc3_mag(freq_hz, fdr_sps, f_mod_hz=F_MOD_HZ):
    """Exact ADS1292R Sinc3 magnitude response |H(f)| (TI SBAS502C Eq. 9)."""
    n_decim = float(f_mod_hz) / float(fdr_sps)
    f = np.asarray(freq_hz, dtype=float)
    x = np.pi * f / float(f_mod_hz)
    num = np.sin(n_decim * x)
    den = n_decim * np.sin(x)
    with np.errstate(divide='ignore', invalid='ignore'):
        ratio = np.where(np.isclose(f, 0.0), 1.0, num / den)
    mag = np.abs(ratio) ** 3
    return float(mag) if np.ndim(freq_hz) == 0 else mag


def rc_mag(freq_hz, fc_hz=RC_FC_HZ):
    """First-order differential PGA output RC filter magnitude 1 / sqrt(1 + (f/fc)^2)."""
    f = np.asarray(freq_hz, dtype=float)
    mag = 1.0 / np.sqrt(1.0 + (f / float(fc_hz)) ** 2)
    return float(mag) if np.ndim(freq_hz) == 0 else mag


def fit_sine_amplitude(times_us, raw_counts, target_freq_hz=None):
    """Fit exact frequency, amplitude, DC offset, and SNR via least-squares sine regression."""
    times_arr = np.asarray(times_us, dtype=np.int64)
    counts_arr = np.asarray(raw_counts, dtype=float)
    if times_arr.size != counts_arr.size or times_arr.size < 32:
        raise ValueError('Insufficient samples for sine fit')

    clipped = bool(np.any(np.abs(counts_arr) >= 0.95 * ADC_FULL_SCALE))

    total_dur_s = (times_arr[-1] - times_arr[0]) * 1e-6
    if total_dur_s > 1.0:
        keep = (times_arr - times_arr[0]) * 1e-6 >= 0.2
        if np.count_nonzero(keep) >= 32:
            times_arr = times_arr[keep]
            counts_arr = counts_arr[keep]

    t_s = (times_arr - times_arr[0]) * 1e-6
    mv = counts_arr * LSB_MV
    fs_hz = float((t_s.size - 1) / (t_s[-1] - t_s[0]))

    ac_mv = mv - float(np.mean(mv))
    win = np.hanning(ac_mv.size)
    freqs = np.fft.rfftfreq(ac_mv.size, d=1.0 / fs_hz)
    fft_mag = np.abs(np.fft.rfft(ac_mv * win))

    if target_freq_hz is None:
        mask = (freqs >= 5.0) & (freqs <= 0.49 * fs_hz)
    else:
        lo = max(5.0, float(target_freq_hz) * 0.8)
        hi = min(0.49 * fs_hz, float(target_freq_hz) * 1.2)
        mask = (freqs >= lo) & (freqs <= hi)
        if not np.any(mask):
            mask = (freqs >= 5.0) & (freqs <= 0.49 * fs_hz)

    if not np.any(mask):
        raise ValueError('No valid FFT bins in search band')

    masked_freqs = freqs[mask]
    f_coarse = float(masked_freqs[int(np.argmax(fft_mag[mask]))])

    def fit_at_freq(freq):
        w = 2.0 * np.pi * freq * t_s
        design = np.column_stack((np.cos(w), np.sin(w), np.ones_like(t_s)))
        coef, _, _, _ = np.linalg.lstsq(design, mv, rcond=None)
        res = mv - design @ coef
        return float(np.dot(res, res)), coef, res

    bound_lo = max(1.0, f_coarse - 1.5)
    bound_hi = min(0.499 * fs_hz, f_coarse + 1.5)
    if bound_hi > bound_lo:
        opt = minimize_scalar(
            lambda f: fit_at_freq(f)[0],
            bounds=(bound_lo, bound_hi),
            method='bounded',
        )
        f_hat = float(opt.x)
    else:
        f_hat = f_coarse

    _, coef, res = fit_at_freq(f_hat)
    amp_mv = float(np.hypot(coef[0], coef[1]))
    vrms_mv = amp_mv / np.sqrt(2.0)
    vpp_fit_mv = 2.0 * amp_mv
    dc_mv = float(coef[2])
    res_rms = float(np.sqrt(np.mean(res ** 2)))
    snr_db = float(20.0 * np.log10(vrms_mv / res_rms)) if res_rms > 0.0 and vrms_mv > 0.0 else float('inf')

    return {
        'freq_hz': f_hat,
        'amp_mv': amp_mv,
        'vrms_mv': vrms_mv,
        'vpp_fit_mv': vpp_fit_mv,
        'dc_mv': dc_mv,
        'snr_db': snr_db,
        'clipped': clipped,
        'fs_actual_hz': fs_hz,
        'n_samples': int(t_s.size),
    }


def capture_b5_run(esp, fdr_sps, duration_s):
    """Capture one ADS1292R Gain-6 external-input run at `fdr_sps`."""
    dur_int = int(round(duration_s))
    expected_samples = int(fdr_sps) * dur_int
    esp.reset_input_buffer()
    esp.write(f'@B1 {int(fdr_sps)} 6 ext {dur_int}\n'.encode('ascii'))
    esp.flush()

    deadline = time.monotonic() + dur_int + 10.0
    frames = []
    while time.monotonic() < deadline:
        raw_line = esp.readline()
        if not raw_line:
            continue
        line = raw_line.decode('ascii', errors='replace').strip()
        if not line:
            continue
        if line.startswith('# [ERR]'):
            raise ValueError(line)
        if line.startswith('$M1,'):
            frames.append(tuple(map(int, line.split(',')[1:])))
        elif 'RUN_END' in line:
            if 'STATUS=PASS' not in line:
                raise ValueError(line)
            break
    else:
        raise ValueError(f'Timeout waiting for RUN_END ({len(frames)}/{expected_samples} samples)')

    if len(frames) != expected_samples:
        raise ValueError(f'Incomplete ADS capture ({len(frames)}/{expected_samples} samples)')

    seq, times_us, raw_counts = np.array(frames, dtype=np.int64).T
    if np.any(np.diff(seq) != 1) or np.any(np.diff(times_us) <= 0):
        raise ValueError('ADS sample sequence discontinuity')
    return times_us, raw_counts


def summarize_b5_records(records):
    """Aggregate fitted sine amplitudes into normalized dB curves and cross-rate ratios."""
    grouped = {}
    for rec in records:
        key = (int(rec['fdr_sps']), float(rec['target_freq_hz']))
        grouped.setdefault(key, []).append(rec)

    stats = {}
    for (fdr_sps, freq_hz), items in grouped.items():
        amps = np.array([float(x['amp_mv']) for x in items], dtype=float)
        f_hats = np.array([float(x['freq_hz']) for x in items], dtype=float)
        snrs = np.array([float(x['snr_db']) for x in items], dtype=float)
        dcs = np.array([float(x['dc_mv']) for x in items], dtype=float)
        amp_mean = float(np.mean(amps))
        amp_sd = float(np.std(amps, ddof=1)) if amps.size > 1 else 0.0
        stats[(fdr_sps, freq_hz)] = {
            'fdr_sps': fdr_sps,
            'target_freq_hz': freq_hz,
            'n_repeats': int(amps.size),
            'freq_hat_mean_hz': float(np.mean(f_hats)),
            'amp_mean_mv': amp_mean,
            'amp_sd_mv': amp_sd,
            'vpp_mean_mv': 2.0 * amp_mean,
            'dc_mean_mv': float(np.mean(dcs)),
            'snr_min_db': float(np.min(snrs)),
        }

    ref_by_rate = {}
    for fdr_sps, freq_hz in sorted(stats):
        if fdr_sps not in ref_by_rate:
            ref_by_rate[fdr_sps] = freq_hz

    rows = []
    for (fdr_sps, freq_hz) in sorted(stats, key=lambda k: (-k[0], k[1])):
        entry = stats[(fdr_sps, freq_hz)]
        ref_freq = ref_by_rate[fdr_sps]
        ref_amp = stats[(fdr_sps, ref_freq)]['amp_mean_mv']
        db_vs_ref = float(20.0 * np.log10(entry['amp_mean_mv'] / ref_amp))
        theo_ref = sinc3_mag(ref_freq, fdr_sps) * rc_mag(ref_freq, RC_FC_HZ)
        db_calibrated = float(db_vs_ref + 20.0 * np.log10(theo_ref))

        theo_sinc3_db = float(20.0 * np.log10(sinc3_mag(freq_hz, fdr_sps)))
        theo_rc_db = float(20.0 * np.log10(rc_mag(freq_hz, RC_FC_HZ)))
        theo_total_db = theo_sinc3_db + theo_rc_db
        theo_total_lo_db = theo_sinc3_db + float(20.0 * np.log10(rc_mag(freq_hz, RC_FC_LO_HZ)))
        theo_total_hi_db = theo_sinc3_db + float(20.0 * np.log10(rc_mag(freq_hz, RC_FC_HI_HZ)))
        err_vs_theo_db = db_calibrated - theo_total_db

        amp_2000 = stats.get((2000, freq_hz), {}).get('amp_mean_mv')
        if amp_2000 is not None and amp_2000 > 0.0:
            db_ratio_vs_2000 = float(20.0 * np.log10(entry['amp_mean_mv'] / amp_2000))
            theo_ratio_db = float(
                20.0 * np.log10(sinc3_mag(freq_hz, fdr_sps) / sinc3_mag(freq_hz, 2000))
            )
            err_sinc3_ratio_db = db_ratio_vs_2000 - theo_ratio_db
        else:
            db_ratio_vs_2000 = float('nan')
            theo_ratio_db = float('nan')
            err_sinc3_ratio_db = float('nan')

        rows.append({
            **entry,
            'ref_freq_hz': ref_freq,
            'db_vs_ref': db_vs_ref,
            'db_calibrated': db_calibrated,
            'theo_sinc3_db': theo_sinc3_db,
            'theo_rc_db': theo_rc_db,
            'theo_total_db': theo_total_db,
            'theo_total_lo_db': theo_total_lo_db,
            'theo_total_hi_db': theo_total_hi_db,
            'err_vs_theo_db': err_vs_theo_db,
            'db_ratio_vs_2000': db_ratio_vs_2000,
            'theo_sinc3_ratio_vs_2000_db': theo_ratio_db,
            'err_sinc3_ratio_db': err_sinc3_ratio_db,
        })
    return rows


def run_probe(esp, fdr_sps=2000, duration_s=2.0):
    """Run a quick single capture to verify sine amplitude, DC offset, and SNR before sweeping."""
    print(f'Running B-5 probe ({duration_s:.0f} s @ {fdr_sps} SPS, Gain 6)...', flush=True)
    times_us, raw_counts = capture_b5_run(esp, fdr_sps, duration_s)
    fit = fit_sine_amplitude(times_us, raw_counts, target_freq_hz=None)
    print(
        f"Probe result: freq={fit['freq_hz']:.3f} Hz | Vpp={fit['vpp_fit_mv']:.2f} mVpp "
        f"| DC={fit['dc_mv']:+.2f} mV | SNR={fit['snr_db']:.1f} dB "
        f"| fs={fit['fs_actual_hz']:.2f} Hz | clipped={fit['clipped']}"
    )
    if fit['clipped']:
        print('WARNING: Signal is clipping (+/-403 mV limit at Gain 6). Reduce generator amplitude!')
    elif fit['vpp_fit_mv'] < 20.0:
        print('WARNING: Signal is very weak (< 20 mVpp). Recommend 50-200 mVpp for high SNR.')
    elif fit['vpp_fit_mv'] > 300.0:
        print('WARNING: Signal is above 300 mVpp. Recommend 50-200 mVpp to avoid distortion/clipping.')
    else:
        print('OK: Signal is inside the ideal 20-300 mVpp linear range.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--esp-port', required=True, help='ESP32 serial port (e.g. /dev/ttyACM0)')
    parser.add_argument('--probe', action='store_true',
                        help='Capture 2 s at 2000 SPS and check amplitude/DC/SNR without saving CSV')
    parser.add_argument('--freqs', nargs='+', type=float, default=list(DEFAULT_FREQS_HZ),
                        help='Sweep frequencies in Hz')
    parser.add_argument('--rates', nargs='+', type=int, default=list(DEFAULT_RATES_SPS),
                        help='Sampling rates in SPS (500 SPS is run only for freq <= 230 Hz)')
    parser.add_argument('--repeats', type=int, default=3, help='Repeats per frequency/rate (default 3)')
    parser.add_argument('--duration', type=float, default=3.0, help='Seconds per repeat (default 3)')
    parser.add_argument('--force', action='store_true',
                        help='Allow overwriting existing data/bench_hw1/B5_sinc3_sweep.csv')
    args = parser.parse_args()

    if args.probe:
        with open_esp_serial(args.esp_port) as esp:
            run_probe(esp)
        return

    summary_path = Path('data/bench_hw1/B5_sinc3_sweep.csv')
    if summary_path.exists() and not args.force:
        parser.error(f'{summary_path} already exists. Pass --force to overwrite.')

    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    run_dir = Path('data/bench_hw1/B5_raw') / stamp
    run_dir.mkdir(parents=True, exist_ok=False)
    log_path = run_dir / 'measurements.csv'

    accepted_records = []
    with open_esp_serial(args.esp_port) as esp, \
         log_path.open('w', newline='', encoding='utf-8') as log_f:
        writer = csv.writer(log_f)
        writer.writerow([
            'target_freq_hz', 'fdr_sps', 'rep', 'duration_s',
            'freq_hat_hz', 'amp_mv', 'vpp_fit_mv', 'dc_mv', 'snr_db',
            'clipped', 'fs_actual_hz', 'raw_file',
        ])

        try:
            attempt = 0
            for freq_hz in args.freqs:
                applicable_rates = [r for r in args.rates if r != 500 or freq_hz <= 230.0]
                if not applicable_rates:
                    continue

                while True:
                    ans = input(
                        f'\nDat may phat song SIN = {freq_hz:g} Hz (DC offset 0V), '
                        f"nhan [Enter] de do (hoac 's' bo qua, 'q' dung): "
                    ).strip().lower()
                    if ans == 'q':
                        print('Dung som theo yeu cau; tong hop cac tan so da thu...')
                        break
                    if ans == 's':
                        print(f'Bo qua tan so {freq_hz:g} Hz.')
                        break

                    attempt += 1
                    batch = []
                    had_warning = False
                    for fdr_sps in applicable_rates:
                        for rep in range(1, args.repeats + 1):
                            times_us, raw_counts = capture_b5_run(esp, fdr_sps, args.duration)
                            fit = fit_sine_amplitude(times_us, raw_counts, target_freq_hz=freq_hz)
                            raw_name = f'f{freq_hz:g}hz_{fdr_sps}sps_rep{rep:02d}_a{attempt}.npz'
                            batch.append({
                                'target_freq_hz': float(freq_hz),
                                'fdr_sps': int(fdr_sps),
                                'rep': rep,
                                'duration_s': float(args.duration),
                                'times_us': times_us,
                                'raw_counts': raw_counts,
                                'raw_name': raw_name,
                                **fit,
                            })
                            freq_tol = max(1.0, 0.02 * freq_hz)
                            if (fit['clipped'] or
                                    abs(fit['freq_hz'] - freq_hz) > freq_tol or
                                    fit['snr_db'] < 30.0):
                                had_warning = True

                        sub = [b for b in batch if b['fdr_sps'] == fdr_sps]
                        print(
                            f"  [{fdr_sps:>4d} SPS] f_hat={np.mean([s['freq_hz'] for s in sub]):.2f} Hz | "
                            f"Vpp={np.mean([s['vpp_fit_mv'] for s in sub]):.2f} mVpp | "
                            f"DC={np.mean([s['dc_mv'] for s in sub]):+.2f} mV | "
                            f"SNR_min={min(s['snr_db'] for s in sub):.1f} dB | "
                            f"clip={any(s['clipped'] for s in sub)}"
                        )
                    if had_warning:
                        print('  [CANH BAO] Kiem tra lai tan so/bien do (bi cat ngon, lech tan so, hoac SNR < 30 dB).')

                    confirm = input("Nhan [Enter] chap nhan hoac 'r' do lai tan so nay: ").strip().lower()
                    if confirm == 'r':
                        continue

                    for item in batch:
                        np.savez_compressed(
                            run_dir / item['raw_name'],
                            times_us=item['times_us'],
                            raw_counts=item['raw_counts'],
                            fdr_sps=item['fdr_sps'],
                            target_freq_hz=item['target_freq_hz'],
                        )
                        writer.writerow([
                            f"{item['target_freq_hz']:g}",
                            item['fdr_sps'],
                            item['rep'],
                            f"{item['duration_s']:.1f}",
                            f"{item['freq_hz']:.4f}",
                            f"{item['amp_mv']:.6f}",
                            f"{item['vpp_fit_mv']:.4f}",
                            f"{item['dc_mv']:.4f}",
                            f"{item['snr_db']:.2f}",
                            int(item['clipped']),
                            f"{item['fs_actual_hz']:.3f}",
                            item['raw_name'],
                        ])
                        accepted_records.append(item)
                    log_f.flush()
                    break

                if ans == 'q':
                    break
        finally:
            try:
                esp.write(b's\n')
                esp.flush()
            except Exception:
                pass

    if not accepted_records:
        print('Khong co du lieu duoc chap nhan; khong ghi B5_sinc3_sweep.csv.')
        return

    rows = summarize_b5_records(accepted_records)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        'fdr_sps', 'target_freq_hz', 'n_repeats', 'freq_hat_mean_hz',
        'amp_mean_mv', 'amp_sd_mv', 'vpp_mean_mv', 'dc_mean_mv', 'snr_min_db',
        'ref_freq_hz', 'db_vs_ref', 'db_calibrated',
        'theo_sinc3_db', 'theo_rc_db', 'theo_total_db',
        'theo_total_lo_db', 'theo_total_hi_db', 'err_vs_theo_db',
        'db_ratio_vs_2000', 'theo_sinc3_ratio_vs_2000_db', 'err_sinc3_ratio_db',
    ]
    with summary_path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            formatted = {}
            for key in fieldnames:
                val = row[key]
                if isinstance(val, int):
                    formatted[key] = str(val)
                elif isinstance(val, float):
                    formatted[key] = '' if np.isnan(val) else f'{val:.4f}'
                else:
                    formatted[key] = str(val)
            writer.writerow(formatted)

    print('\n=== B-5 SINC3 x RC SWEEP SUMMARY ===')
    print(f"{'SPS':>5} {'Freq':>6} {'Vpp(mV)':>9} {'dB_cal':>8} {'Theo_dB':>8} {'Err_dB':>8} {'Ratio2k':>9} {'ErrRatio':>9}")
    for row in rows:
        ratio_s = f"{row['db_ratio_vs_2000']:>9.3f}" if not np.isnan(row['db_ratio_vs_2000']) else f"{'-':>9}"
        err_r_s = f"{row['err_sinc3_ratio_db']:>+9.3f}" if not np.isnan(row['err_sinc3_ratio_db']) else f"{'-':>9}"
        print(
            f"{row['fdr_sps']:>5d} {row['target_freq_hz']:>6.1f} {row['vpp_mean_mv']:>9.2f} "
            f"{row['db_calibrated']:>8.3f} {row['theo_total_db']:>8.3f} {row['err_vs_theo_db']:>+8.3f} "
            f"{ratio_s} {err_r_s}"
        )
    print(f'\nSaved summary -> {summary_path} (raw in {run_dir})')


if __name__ == '__main__':
    main()
