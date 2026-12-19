"""Capture PPK2 Source Meter current measurements for HW-1 B-4 (ESP32-S3) and B-6 (BMI160)."""

import argparse
import csv
import re
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import serial

try:
    from scripts.run_b3_wake import PPK_RATE_HZ, decode_current, read_calibration
except ImportError:
    from run_b3_wake import PPK_RATE_HZ, decode_current, read_calibration

B4_STATES = ('active_500', 'active_1000', 'active_2000', 'sleep_fifo')
B6_STATES = ('gyro_100hz_fifo',)


def capture_window(meter, duration_s):
    """Capture a continuous PPK2 stream of `duration_s` seconds at 100 kSPS."""
    target_samples = int(round(PPK_RATE_HZ * duration_s))
    target_bytes = target_samples * 4
    data = bytearray()
    meter.reset_input_buffer()
    meter.write(b'\x06')
    try:
        deadline = time.monotonic() + duration_s + 5.0
        while len(data) < target_bytes and time.monotonic() < deadline:
            chunk = meter.read(min(65536, target_bytes - len(data)))
            if chunk:
                data.extend(chunk)
    finally:
        meter.write(b'\x07')
    if len(data) != target_bytes:
        raise ValueError(f'Incomplete PPK2 capture ({len(data)}/{target_bytes} bytes)')
    words = np.frombuffer(data, dtype='<u4')
    counters = ((words >> 18) & 63).astype(np.int16)
    if np.any((np.diff(counters) & 63) != 1):
        raise ValueError('PPK2 frame counter discontinuity')
    return words


def update_summary_csv(summary_path, fieldnames, key_val, new_row, force=False):
    """Insert or replace a state row in a bench summary CSV."""
    rows = []
    found_idx = None
    if summary_path.exists():
        with summary_path.open('r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if row.get('state') == key_val:
                    found_idx = idx
                rows.append(row)
    if found_idx is not None:
        if not force:
            raise ValueError(
                f"State '{key_val}' already exists in {summary_path}. Pass --force to overwrite."
            )
        rows[found_idx] = new_row
    else:
        rows.append(new_row)

    with summary_path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ppk-port', required=True, help='PPK2 serial port (e.g. /dev/ttyACM1)')
    parser.add_argument('--bench', required=True, choices=('b4', 'b6'), help='Benchmark target')
    parser.add_argument('--state', default=None, help='Measurement state name')
    parser.add_argument('--cpu-mhz', type=int, default=None, help='ESP32-S3 CPU frequency in MHz (for b4)')
    parser.add_argument('--source-mv', type=int, default=3300, help='PPK2 source voltage in mV (default 3300)')
    parser.add_argument('--repeats', type=int, default=3, help='Number of repeats (default 3)')
    parser.add_argument('--duration', type=float, default=30.0, help='Seconds per repeat (default 30)')
    parser.add_argument('--settle-s', type=float, default=5.0,
                        help='Wait time in seconds after enabling VOUT before sampling (default 5.0)')
    parser.add_argument('--notes', default='', help='Optional notes recorded in measurements.csv')
    parser.add_argument('--force', action='store_true', help='Allow overwriting an existing state in summary CSV')
    args = parser.parse_args()

    if args.bench == 'b4':
        if args.state not in B4_STATES:
            parser.error(f'--bench b4 requires --state in {B4_STATES}')
        if args.cpu_mhz is None:
            parser.error('--bench b4 requires --cpu-mhz (e.g. 80)')
        summary_path = Path('data/bench_hw1/B4_mcu_current.csv')
        fieldnames = ['state', 'cpu_mhz', 'source_mv', 'n_repeats', 'duration_s',
                      'current_mean_ma', 'current_sd_ma', 'power_mean_mw', 'raw_dir']
        raw_root = Path('data/bench_hw1/B4_raw')
    else:
        state = args.state or B6_STATES[0]
        if state not in B6_STATES:
            parser.error(f'--bench b6 requires --state in {B6_STATES}')
        args.state = state
        summary_path = Path('data/bench_hw1/B6_imu_current.csv')
        fieldnames = ['state', 'source_mv', 'n_repeats', 'duration_s',
                      'current_mean_ma', 'current_sd_ma', 'power_mean_mw', 'raw_dir']
        raw_root = Path('data/bench_hw1/B6_raw')

    if not 1500 <= args.source_mv <= 5000:
        parser.error('--source-mv must be in [1500, 5000]')

    if summary_path.exists() and not args.force:
        with summary_path.open('r', newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                if row.get('state') == args.state:
                    parser.error(
                        f"State '{args.state}' already exists in {summary_path}. Use --force to overwrite."
                    )

    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    run_dir = raw_root / f'{stamp}_{args.state}'
    run_dir.mkdir(parents=True, exist_ok=False)
    log_path = run_dir / 'measurements.csv'
    metadata_path = run_dir / 'ppk2_metadata.txt'

    rep_means = []
    with serial.Serial(args.ppk_port, 115200, timeout=0.2) as meter, \
         log_path.open('w', newline='', encoding='utf-8') as log_f:
        writer = csv.writer(log_f)
        writer.writerow(['bench', 'state', 'cpu_mhz', 'rep', 'duration_s',
                         'mean_ma', 'min_ma', 'max_ma', 'raw_file', 'notes'])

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
            print(f'VOUT enabled at {args.source_mv} mV; settling {args.settle_s:.1f} s...', flush=True)
            time.sleep(args.settle_s)

            for rep in range(1, args.repeats + 1):
                words = capture_window(meter, args.duration)
                cur_ma = decode_current(words, calibration, source_mv=args.source_mv)
                mean_ma = float(np.mean(cur_ma))
                min_ma = float(np.min(cur_ma))
                max_ma = float(np.max(cur_ma))
                rep_means.append(mean_ma)

                raw_name = f'{args.state}_rep{rep:02}.npz'
                np.savez_compressed(
                    run_dir / raw_name,
                    raw_words=words,
                    ppk_sample_rate_hz=PPK_RATE_HZ,
                    source_mv=args.source_mv,
                )
                writer.writerow([
                    args.bench, args.state, args.cpu_mhz or '', rep, f'{args.duration:.1f}',
                    f'{mean_ma:.6f}', f'{min_ma:.4f}', f'{max_ma:.4f}', raw_name, args.notes,
                ])
                log_f.flush()
                print(
                    f'[{args.bench.upper()} {args.state}] rep {rep}/{args.repeats}: '
                    f'{mean_ma:.4f} mA (min={min_ma:.3f}, max={max_ma:.3f})',
                    flush=True,
                )
        finally:
            meter.write(b'\x07')
            meter.write(b'\x0c\x00')
            meter.flush()

    mean_all = float(np.mean(rep_means))
    sd_all = float(np.std(rep_means, ddof=1)) if len(rep_means) > 1 else 0.0
    power_mw = mean_all * (args.source_mv / 1000.0)

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    row = {
        'state': args.state,
        'source_mv': str(args.source_mv),
        'n_repeats': str(args.repeats),
        'duration_s': f'{args.duration:.1f}',
        'current_mean_ma': f'{mean_all:.4f}',
        'current_sd_ma': f'{sd_all:.4f}',
        'power_mean_mw': f'{power_mw:.3f}',
        'raw_dir': str(run_dir).replace('\\', '/'),
    }
    if args.bench == 'b4':
        row['cpu_mhz'] = str(args.cpu_mhz)

    update_summary_csv(summary_path, fieldnames, args.state, row, force=args.force)
    print(
        f'Saved summary -> {summary_path} ({args.state}: {mean_all:.4f} ± {sd_all:.4f} mA, '
        f'{power_mw:.3f} mW)',
        flush=True,
    )


if __name__ == '__main__':
    main()
