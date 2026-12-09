"""Measure ADS1292R wake-up using the ESP32 stream and PPK2 logic channel D0."""

import argparse
import csv
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Event

import numpy as np
import serial


PPK_RATE_HZ = 100_000
SOURCE_MV = 3300
SAMPLE_RATES = (500, 1000, 2000)
REST_MODES = ('standby', 'power-down')
DC_TEST_COUNTS = 6 * (2**23 - 1) / 2400


def settled_sample_time(times_us, counts, fdr_sps):
    """Return the first sample in the final uninterrupted in-tolerance segment."""
    if len(times_us) != len(counts) or len(counts) < fdr_sps // 10:
        raise ValueError('Missing ADS sample data')
    steady = counts[-(fdr_sps // 10):]
    level = float(np.median(steady))
    if not 0.5 * DC_TEST_COUNTS <= abs(level) <= 1.5 * DC_TEST_COUNTS:
        raise ValueError('Internal DC test signal has unexpected amplitude')
    tolerance = 0.02 * abs(level)
    if np.any(np.abs(steady - level) > tolerance):
        raise ValueError('Internal DC test signal did not settle')
    outside = np.flatnonzero(np.abs(counts - level) > tolerance)
    first = int(outside[-1]) + 1 if outside.size else 0
    return int(times_us[first])


def integrate_wake_charge(current_ma, marker, wake_us, rate_hz=PPK_RATE_HZ, *, baseline_ms=100):
    """Integrate from D0 rise to the settled ADC sample, with a paired rest baseline."""
    rises = np.flatnonzero(~marker[:-1] & marker[1:]) + 1
    falls = np.flatnonzero(marker[:-1] & ~marker[1:]) + 1
    if len(marker) != len(current_ma) or rises.size != 1 or falls.size != 1 or marker[0]:
        raise ValueError('Expected one complete D0 wake marker pulse')
    start = int(rises[0])
    baseline_samples = rate_hz * baseline_ms // 1000
    end = start + wake_us * rate_hz / 1_000_000
    if not 0 < baseline_samples <= start or wake_us <= 0 or end >= falls[0]:
        raise ValueError('D0 marker does not cover the rest and wake windows')
    rest = float(np.mean(current_ma[start - baseline_samples:start]))
    last = int(np.floor(end))
    samples = float(np.sum(current_ma[start:last])) + (end - last) * current_ma[last]
    charge_uc = samples * 1000 / rate_hz
    return charge_uc, charge_uc - rest * wake_us / 1000, rest


def read_calibration(meter):
    meter.write(b'\x07')
    meter.flush()
    time.sleep(0.15)
    meter.reset_input_buffer()
    meter.write(b'\x19')
    data = bytearray()
    until = time.monotonic() + 3
    while b'END' not in data and time.monotonic() < until:
        data.extend(meter.read(meter.in_waiting or 1))
    if b'END' not in data:
        raise ValueError('PPK2 calibration metadata incomplete')
    raw = data.split(b'END', 1)[0].decode('ascii', errors='ignore')
    fields = {name.lower(): value.strip() for name, value in re.findall(r'(?m)^([^:\r\n]+):\s*([^\r\n]+)', raw)}
    calibration = {key: np.array([float(fields[f'{key}{i}']) for i in range(5)])
                   for key in ('r', 'gs', 'gi', 'o', 's', 'i', 'ug')}
    if any(not np.isfinite(values).all() for values in calibration.values()) or not (calibration['r'] > 0).all():
        raise ValueError('Invalid PPK2 calibration')
    return calibration, raw + 'END\n'


def capture_ppk(meter, ready):
    target = PPK_RATE_HZ * 3 * 4
    data = bytearray()
    meter.reset_input_buffer()
    meter.write(b'\x06')
    try:
        until = time.monotonic() + 6
        while len(data) < target and time.monotonic() < until:
            data.extend(meter.read(min(65536, target - len(data))))
            if len(data) >= PPK_RATE_HZ * 4 // 10:
                ready.set()
    finally:
        meter.write(b'\x07')
    if len(data) != target:
        raise ValueError('Incomplete PPK2 capture')
    words = np.frombuffer(data, dtype='<u4')
    counters = ((words >> 18) & 63).astype(np.int16)
    if np.any((np.diff(counters) & 63) != 1):
        raise ValueError('PPK2 frame counter discontinuity')
    return words


def decode_current(words, calibration, source_mv=SOURCE_MV):
    ranges = (words >> 14) & 7
    if np.any(ranges >= 5):
        raise ValueError('Invalid PPK2 current range')
    c = {key: values[ranges] for key, values in calibration.items()}
    adc = ((words & 16383) * 4 - c['o']) * (1.8 / 163840 / c['r'])
    return 1000 * c['ug'] * (adc * (c['gs'] * adc + c['gi']) + c['s'] * (source_mv / 1000) + c['i'])


def capture_ads(esp, fdr, rest_mode):
    esp.reset_input_buffer()
    esp.write(f'@B3 {fdr} {rest_mode}\n'.encode('ascii'))
    deadline = time.monotonic() + 7
    wake_us = None
    frames = []
    while time.monotonic() < deadline:
        line = esp.readline().decode('ascii', 'replace').strip()
        if line.startswith('# [ERR]'):
            raise ValueError(line)
        if line.startswith('# B3_WAKE_US='):
            wake_us = int(line.split('=', 1)[1])
        elif line.startswith('$M1,'):
            frames.append(tuple(map(int, line.split(',')[1:])))
        elif 'RUN_END' in line:
            if 'PASS' not in line:
                raise ValueError(line)
            break
    else:
        raise ValueError('ESP32 did not complete B3 capture')
    if wake_us is None or len(frames) != fdr:
        raise ValueError(f'Incomplete ADS capture ({len(frames)}/{fdr} samples)')
    seq, times, counts = np.array(frames, dtype=np.int64).T
    if np.any(np.diff(seq) != 1) or np.any(np.diff(times) <= 0):
        raise ValueError('ADS sample sequence discontinuity')
    return times - wake_us, counts


def capture_trial(esp, meter, worker, rate, mode):
    for attempt in range(2):
        ready = Event()
        capture = worker.submit(capture_ppk, meter, ready)
        try:
            if not ready.wait(2):
                capture.result()
                raise ValueError('PPK2 did not begin sampling')
            try:
                times, counts = capture_ads(esp, rate, mode)
            finally:
                words = capture.result()
            return times, counts, words
        except ValueError as error:
            if attempt:
                raise
            print(f'Retrying {rate} SPS {mode}: {error}', flush=True)
            esp.write(b's\n')
            time.sleep(.25)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--esp-port', required=True)
    parser.add_argument('--ppk-port', required=True)
    parser.add_argument('--pilot', action='store_true', help='One trial per rest mode at 1000 SPS')
    parser.add_argument('--resume', type=Path, help='Continue an incomplete full run directory')
    args = parser.parse_args()

    root = Path('data/bench_hw1')
    summary = root / 'B3_wake.csv'
    if not args.pilot and summary.exists():
        parser.error(f'{summary} already exists')
    if args.pilot and args.resume:
        parser.error('--resume requires a full run')
    run = args.resume or root / 'B3_raw' / datetime.now().strftime('%Y%m%d_%H%M%S')
    log_path = run / 'measurements.csv'
    metadata_path = run / 'ppk2_metadata.txt'
    rates = (1000,) if args.pilot else SAMPLE_RATES
    repeats = 1 if args.pilot else 20
    results = {(rate, mode): {} for rate in rates for mode in REST_MODES}
    pilot_errors = []
    if args.resume:
        with log_path.open(newline='', encoding='utf-8') as previous:
            for row in csv.DictReader(previous):
                key = int(row['fdr_sps']), row['rest_mode']
                rep = int(row['rep'])
                if (key not in results or not 1 <= rep <= repeats or rep in results[key]
                        or not row['q_wake_total_uc'] or not (run / row['raw_file']).is_file()):
                    parser.error(f'Invalid prior measurement in {log_path}: {row}')
                results[key][rep] = float(row['t_wake_ms'])
    else:
        run.mkdir(parents=True)

    with serial.Serial(args.ppk_port, 115200, timeout=.15) as meter, \
         serial.Serial(args.esp_port, 2000000, timeout=.2) as esp, \
         ThreadPoolExecutor(max_workers=1) as worker, \
         log_path.open('a' if args.resume else 'x', newline='', encoding='utf-8') as log:
        writer = csv.writer(log)
        if not args.resume:
            writer.writerow(['fdr_sps', 'rest_mode', 'rep', 't_wake_ms', 'q_wake_total_uc',
                             'q_wake_above_rest_uc', 'rest_mean_ma', 'raw_file'])
        try:
            calibration, metadata = read_calibration(meter)
            if args.resume:
                coefficient = r'(?im)^(?:r|gs|gi|o|s|i|ug)[0-4]:[^\r\n]+'
                prior = metadata_path.read_text(encoding='utf-8')
                if re.findall(coefficient, prior) != re.findall(coefficient, metadata):
                    raise ValueError('PPK2 calibration differs from the original measurement session')
            else:
                metadata_path.write_text(metadata, encoding='utf-8')
            for command in (b'\x0c\x00', b'\x11\x02', bytes((0x0d, SOURCE_MV >> 8, SOURCE_MV & 255)), b'\x0c\x01'):
                meter.write(command)
                time.sleep(.15)
            time.sleep(1)
            if args.resume:
                esp.write(b's\n')
                time.sleep(.25)
            for rep in range(1, repeats + 1):
                for rate, mode in results:
                    if rep in results[(rate, mode)]:
                        continue
                    times, counts, words = capture_trial(esp, meter, worker, rate, mode)
                    name = f'{rate}sps_{mode}_rep{rep:02}.npz'
                    np.savez_compressed(run / name, raw_words=words, ads_wake_offset_us=times, ads_counts=counts,
                                        ppk_sample_rate_hz=PPK_RATE_HZ, source_mv=SOURCE_MV)
                    wake_us = settled_sample_time(times, counts, rate)
                    marker = ((words >> 24) & 1).astype(bool)
                    try:
                        total, excess, rest = integrate_wake_charge(decode_current(words, calibration), marker, wake_us)
                    except ValueError as error:
                        if not args.pilot:
                            raise
                        pilot_errors.append(f'{rate} SPS {mode}: {error}')
                        writer.writerow([rate, mode, rep, f'{wake_us / 1000:.3f}', '', '', '', name])
                        log.flush()
                        print(f'{rate} SPS {mode}: {wake_us / 1000:.3f} ms; Q unavailable ({error})', flush=True)
                        continue
                    results[(rate, mode)][rep] = wake_us / 1000
                    writer.writerow([rate, mode, rep, f'{wake_us / 1000:.3f}', f'{total:.6f}',
                                     f'{excess:.6f}', f'{rest:.6f}', name])
                    log.flush()
                    print(f'{rate} SPS {mode} {rep}/{repeats}: {wake_us / 1000:.3f} ms, {total:.3f} uC', flush=True)
        finally:
            meter.write(b'\x07')
            meter.write(b'\x0c\x00')
            meter.flush()

    if not args.pilot:
        with summary.open('x', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['fdr_sps', 'rest_mode', 't_wake_ms'])
            for (rate, mode), values in results.items():
                writer.writerow([rate, mode, f'{np.median(list(values.values())):.3f}'])
    print(run, flush=True)
    if pilot_errors:
        parser.exit(1, '\n'.join(pilot_errors) + '\n')


if __name__ == '__main__':
    main()
