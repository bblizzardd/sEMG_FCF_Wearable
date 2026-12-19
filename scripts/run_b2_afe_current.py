"""Capture PPK2 Source Meter current measurements for HW-1 B-2 (ADS1292R AFE)."""

import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import serial

try:
    from scripts.run_b3_wake import PPK_RATE_HZ, decode_current, read_calibration
    from scripts.run_b4_b6_power import capture_window
except ImportError:
    from run_b3_wake import PPK_RATE_HZ, decode_current, read_calibration
    from run_b4_b6_power import capture_window

B2_STATES = (
    ('power-down', 0, '@B2 2000 w', 'M2_STATE=0', False),
    ('standby', 0, '@B2 2000 x', 'M2_STATE=1', True),
    ('active_500', 500, '@B2 500 v', 'M2_STATE=3B', True),
    ('active_1000', 1000, '@B2 1000 v', 'M2_STATE=3B', True),
    ('active_2000', 2000, '@B2 2000 v', 'M2_STATE=3B', True),
)

MOI_REFERENCE_MA = {
    'power-down': 4.9315,
    'standby': 5.0103,
    'active_500': 5.1586,
    'active_1000': 5.2083,
    'active_2000': 5.3042,
}


def open_esp_serial(port, baud=2_000_000):
    """Open ESP32 serial port while avoiding unnecessary DTR/RTS resets."""
    ser = serial.Serial()
    ser.port = port
    ser.baudrate = baud
    ser.timeout = 0.25
    ser.dtr = False
    ser.rts = False
    ser.open()
    time.sleep(1.5)
    ser.reset_input_buffer()
    return ser


def set_esp_b2_state(esp, cmd, expected_tag, require_reg_ok=True, timeout_s=5.0):
    """Command ESP32 into a B-2 ADS1292R state and verify firmware acknowledgement."""
    esp.reset_input_buffer()
    esp.write(f'{cmd}\n'.encode('ascii'))
    esp.flush()
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        raw_line = esp.readline()
        if not raw_line:
            continue
        line = raw_line.decode('ascii', errors='replace').strip()
        if not line:
            continue
        if line.startswith('# [ERR]'):
            raise ValueError(f"ESP32 error for '{cmd}': {line}")
        if expected_tag in line:
            if require_reg_ok and 'REG_OK=1' not in line:
                raise ValueError(f"Register verification failed for '{cmd}': {line}")
            return line
    raise ValueError(f"Timeout waiting for '{expected_tag}' after sending '{cmd}'")


def summarize_b2_records(records, source_mv=3300):
    """Compute per-state mean/SD and paired delta vs power-down within each round."""
    pd_by_rep = {
        int(rec['rep']): float(rec['mean_ma'])
        for rec in records
        if rec['state'] == 'power-down'
    }
    by_state = {}
    for rec in records:
        by_state.setdefault(rec['state'], []).append(rec)

    scale_v = source_mv / 1000.0
    summaries = []
    for state, fdr_sps, _, _, _ in B2_STATES:
        items = by_state.get(state, [])
        if not items:
            continue
        items = sorted(items, key=lambda item: int(item['rep']))
        vals = np.array([float(item['mean_ma']) for item in items], dtype=float)
        deltas = np.array(
            [float(item['mean_ma']) - pd_by_rep[int(item['rep'])] for item in items],
            dtype=float,
        )
        cur_mean = float(np.mean(vals))
        cur_sd = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        delta_mean = float(np.mean(deltas))
        delta_sd = float(np.std(deltas, ddof=1)) if len(deltas) > 1 else 0.0
        summaries.append({
            'state': state,
            'fdr_sps': fdr_sps,
            'n_repeats': len(vals),
            'current_mean_ma': cur_mean,
            'current_sd_ma': cur_sd,
            'delta_pd_mean_ma': delta_mean,
            'delta_pd_sd_ma': delta_sd,
            'power_mean_mw': cur_mean * scale_v,
            'delta_power_mw': delta_mean * scale_v,
        })
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--esp-port', required=True, help='ESP32 serial port (e.g. /dev/ttyACM0)')
    parser.add_argument('--ppk-port', required=True, help='PPK2 serial port (e.g. /dev/ttyACM1)')
    parser.add_argument('--source-mv', type=int, default=3300, help='PPK2 source voltage in mV (default 3300)')
    parser.add_argument('--repeats', type=int, default=3, help='Interleaved rounds across 5 states (default 3)')
    parser.add_argument('--duration', type=float, default=30.0, help='Seconds per repeat (default 30)')
    parser.add_argument('--settle-s', type=float, default=2.0,
                        help='Wait time after switching state before sampling (default 2.0)')
    parser.add_argument('--pilot', action='store_true',
                        help='Run 1 repeat x 3 s without writing B2_afe_current.csv')
    parser.add_argument('--force', action='store_true',
                        help='Allow overwriting existing data/bench_hw1/B2_afe_current.csv')
    args = parser.parse_args()

    if not 1500 <= args.source_mv <= 5000:
        parser.error('--source-mv must be in [1500, 5000]')

    if args.pilot:
        args.repeats = 1
        args.duration = 3.0

    summary_path = Path('data/bench_hw1/B2_afe_current.csv')
    if summary_path.exists() and not args.force and not args.pilot:
        parser.error(f'{summary_path} already exists. Pass --force to overwrite or --pilot for a test run.')

    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    run_dir = Path('data/bench_hw1/B2_raw') / stamp
    run_dir.mkdir(parents=True, exist_ok=False)
    log_path = run_dir / 'measurements.csv'
    metadata_path = run_dir / 'ppk2_metadata.txt'

    records = []
    with open_esp_serial(args.esp_port) as esp, \
         serial.Serial(args.ppk_port, 115200, timeout=0.2) as meter, \
         log_path.open('w', newline='', encoding='utf-8') as log_f:
        writer = csv.writer(log_f)
        writer.writerow([
            'rep', 'state', 'fdr_sps', 'duration_s',
            'mean_ma', 'min_ma', 'max_ma', 'delta_vs_pd_ma', 'raw_file',
        ])

        try:
            calibration, metadata = read_calibration(meter)
            metadata_path.write_text(metadata, encoding='utf-8')

            cmds = (
                b'\x0c\x00',  # VOUT OFF
                b'\x11\x02',  # Source meter mode
                bytes((0x0d, args.source_mv >> 8, args.source_mv & 255)),
                b'\x0c\x01',  # VOUT ON
            )
            for cmd in cmds:
                meter.write(cmd)
                time.sleep(0.15)
            print(f'PPK2 VOUT enabled at {args.source_mv} mV; waiting 1.5 s for ADS1292R POR...', flush=True)
            time.sleep(1.5)

            for rep in range(1, args.repeats + 1):
                pd_mean_ma = None
                for state, fdr_sps, esp_cmd, expected_tag, require_reg_ok in B2_STATES:
                    ack = set_esp_b2_state(esp, esp_cmd, expected_tag, require_reg_ok=require_reg_ok)
                    time.sleep(args.settle_s)

                    words = capture_window(meter, args.duration)
                    cur_ma = decode_current(words, calibration, source_mv=args.source_mv)
                    mean_ma = float(np.mean(cur_ma))
                    min_ma = float(np.min(cur_ma))
                    max_ma = float(np.max(cur_ma))

                    if state == 'power-down':
                        pd_mean_ma = mean_ma
                    delta_ma = mean_ma - pd_mean_ma

                    raw_name = f'{state}_rep{rep:02}.npz'
                    np.savez_compressed(
                        run_dir / raw_name,
                        raw_words=words,
                        ppk_sample_rate_hz=PPK_RATE_HZ,
                        source_mv=args.source_mv,
                    )
                    records.append({
                        'rep': rep,
                        'state': state,
                        'fdr_sps': fdr_sps,
                        'mean_ma': mean_ma,
                    })
                    writer.writerow([
                        rep, state, fdr_sps, f'{args.duration:.1f}',
                        f'{mean_ma:.6f}', f'{min_ma:.4f}', f'{max_ma:.4f}',
                        f'{delta_ma:.6f}', raw_name,
                    ])
                    log_f.flush()
                    print(
                        f'[B2 rep {rep}/{args.repeats} | {state}] {mean_ma:.4f} mA '
                        f'(ΔPD={delta_ma:+.4f} mA, min={min_ma:.3f}, max={max_ma:.3f}) | {ack}',
                        flush=True,
                    )
        finally:
            try:
                esp.write(b's\n')
                esp.flush()
            except Exception:
                pass
            meter.write(b'\x07')
            meter.write(b'\x0c\x00')
            meter.flush()

    summaries = summarize_b2_records(records, source_mv=args.source_mv)
    raw_dir_str = str(run_dir).replace('\\', '/')

    print('\n=== B-2 SUMMARY vs Moi (08/12) ===')
    print(f"{'State':<14} {'Mean (mA)':>11} {'SD':>8} {'ΔPD (mA)':>11} {'ΔPower (mW)':>12} {'Moi (mA)':>10}")
    for row in summaries:
        moi_val = MOI_REFERENCE_MA.get(row['state'], float('nan'))
        print(
            f"{row['state']:<14} {row['current_mean_ma']:>11.4f} {row['current_sd_ma']:>8.4f} "
            f"{row['delta_pd_mean_ma']:>11.4f} {row['delta_power_mw']:>12.3f} {moi_val:>10.4f}"
        )

    if args.pilot:
        print(f'\n[PILOT] Skipped writing {summary_path}. Raw saved in {raw_dir_str}')
        return

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        'state', 'fdr_sps', 'source_mv', 'n_repeats', 'duration_s',
        'current_mean_ma', 'current_sd_ma', 'delta_pd_mean_ma', 'delta_pd_sd_ma',
        'power_mean_mw', 'delta_power_mw', 'raw_dir',
    ]
    with summary_path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in summaries:
            writer.writerow({
                'state': row['state'],
                'fdr_sps': str(row['fdr_sps']),
                'source_mv': str(args.source_mv),
                'n_repeats': str(row['n_repeats']),
                'duration_s': f'{args.duration:.1f}',
                'current_mean_ma': f"{row['current_mean_ma']:.4f}",
                'current_sd_ma': f"{row['current_sd_ma']:.4f}",
                'delta_pd_mean_ma': f"{row['delta_pd_mean_ma']:.4f}",
                'delta_pd_sd_ma': f"{row['delta_pd_sd_ma']:.4f}",
                'power_mean_mw': f"{row['power_mean_mw']:.3f}",
                'delta_power_mw': f"{row['delta_power_mw']:.3f}",
                'raw_dir': raw_dir_str,
            })
    print(f'\nSaved summary -> {summary_path}')


if __name__ == '__main__':
    main()
