"""
HW-1 — Mô phỏng kênh thu sEMG tối thiểu (ADS1292R) trên hai dataset công khai
==========================================================================
Khoá bởi: handoff/DECISION_NOTES_hw1_acq.md
  §3 mô hình kênh thu (bước 1, 1b, 2-7), §4 thước đo, §5 quy tắc quyết định,
  §10 artifact và đóng băng.

Ba chế độ
---------
  python hw1_acq_sim.py --check
      Chỉ chạy các phép kiểm, không đụng tới cấu hình suy giảm:
        (a) Sinc3 theo datasheet: −3 dB ≈ 0.262 f_DR, −2.21 dB tại 450 Hz @ 2000 SPS,
            và FIR 1023 tap bám đúng đáp ứng đó;
        (b) T_IIR tính lại từ hệ số lọc khớp số đã ghi trong note;
        (c) hệ số lọc ở 1000 Hz trùng bit với `wsd_features_v3._SOS`;
        (d) WSD: lọc + 54 đại lượng trên golden vectors khớp BIT-IDENTICAL;
        (e) Zenodo: phân đoạn + đặc trưng chế độ v2b (filtfilt) khớp v2b, sai lệch
            tương đối ≤ 1e-9 (H-ZMVC §5a), trên 3 set đầu;
        (f) hệ số khuếch đại nhiễu trắng g(f_DR) = √Σh² của bộ lọc bước 7 khớp
            độ lệch chuẩn đo được khi lọc nhiễu Gaussian thật (§3 bước 4).

  python hw1_acq_sim.py --smoke
      --check, rồi chạy trọn chuỗi 16 cấu hình ("gốc", lưới 3 × 3 nghỉ standby, và
      6 cấu hình M = 2, 4 nghỉ power-down) trên 1 trial mỗi dataset với σ tạm 1 µV
      và T_wake tạm 10 ms (datasheet). Chạy thử đường thống kê/bootstrap nhưng
      KHÔNG in độ dốc, R, E hay RMSE, KHÔNG ghi file.

  python hw1_acq_sim.py --noise-csv data/bench_hw1/B1_noise_summary.csv \\
                        --twake-csv data/bench_hw1/B3_wake.csv
      Chạy đầy đủ. Chỉ chạy được khi note đã KHOÁ (dòng TRẠNG THÁI). Dừng nếu
      bất kỳ file kết quả nào đã tồn tại.

Định dạng file đo bàn (đơn vị ghi trong tên cột)
-----------------------------------------------
  B1_noise_summary.csv : mode, fdr_sps, gain, n_repeats, bp_band_hz, rms_bandpass_mean_uv, …
                 µV rms trong dải của bước 7, quy về đầu vào, trung bình 3 lần đo.
                 Script dùng các hàng mode = ext, gain = 6, và đặt
                 σ_sim = rms_bandpass_mean_uv / g(f_DR) (§3 bước 4, sửa 11/12).
  B3_wake.csv  : fdr_sps, rest_mode, t_wake_ms
                 trung vị 20 lần; rest_mode ∈ {standby, power-down}. Script dùng cả
                 hai: standby cho lưới chính, power-down cho dòng phụ ở M = 2, 4.
                 Cấu hình dòng phụ có hậu tố "_pd" (ví dụ 1000_M2_pd).

Ghi chú cài đặt
---------------
- Bộ trích đặc trưng đã khoá (`f0_per_rep`, `extract_extra_per_rep`) vốn đã nhận
  fs làm tham số; chỉ `causal_filter` cố định 1000 Hz. Script dựng bộ lọc theo
  f_DR bằng đúng lời gọi `butter(4, …, btype="band", output="sos")` và kiểm (c).
  Không sửa hàm dùng chung nào.
- FFT theo phần ba rep dùng độ dài tự nhiên của đoạn, đúng như code đã khoá.
- Mọi tín hiệu mô phỏng ở đơn vị V quy về đầu vào (Zenodo lưu V, WSD lưu mV).
  Độ dốc ln(x) không phụ thuộc thang đơn vị.
"""

import argparse
import os
import re
import sys
import time

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.signal import (butter, filtfilt, firwin2, freqz, lfilter, oaconvolve,
                          resample_poly, sosfilt)
from scipy.stats import spearmanr

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_features_v2 import (BANDPASS, BUTTER_ORDER as ZEN_ORDER, EMG_DIR,  # noqa: E402
                               EMG_INDEX, PRIME_MOVER, SAMPLE_FREQ as FS_ZEN,
                               TIME_INDEX, TRIAL_TO_MUSCLE)
from extra_features import compute_baseline_thresholds, extract_extra_per_rep  # noqa: E402
from iqr_filter import filter_outlier_trials  # noqa: E402
from rep_segmentation import segment_reps  # noqa: E402
from wsd_features_v3 import _SOS as WSD_SOS, f0_per_rep  # noqa: E402
from wsd_loader import BASE, FS_EMG as FS_WSD, MUSCLES, TASK_CODES, read_emg  # noqa: E402

# ── Hằng số khoá trong note ─────────────────────────────────────────────────
NOTE = os.path.join(BASE, "handoff", "DECISION_NOTES_hw1_acq.md")
F_MOD = 128_000.0                 # §3 bước 2 (SBAS502C)
F_GRID = 4000                     # §3 bước 1
FDRS = (500, 1000, 2000)
MS = (1, 2, 4)
REF = (2000, 1)
GAIN = 6
VREF = 2.42
LSB = VREF / GAIN / 2 ** 23       # 48.1 nV
CLIP = VREF / GAIN
BAND_LO = 20.0
FILT_ORDER = 4
BASELINE_N = 3
SEED = 42
N_BOOT = 10_000
MARGIN = (0.90, 1.10)
FIR_TAPS = 1023
R_EFF = 1.0 / (2 * np.pi * 8400.0 * 4.7e-9)   # datasheet: 8.4 kHz với 4.7 nF
T_IIR_NOTE_MS = {500: 112.0, 1000: 52.0, 2000: 50.5}
T_WAKE_SMOKE_S = 0.010            # datasheet, chỉ dùng cho --smoke
SIGMA_SMOKE_V = 1e-6              # §3 bước 4, chỉ dùng cho --smoke
NOISE_MODE = "ext"                # §3 bước 4: ngắn mạch ngoài
NOISE_REPEATS = 3                 # §9: mỗi phép đo lặp 3 lần
REST_PRIMARY = "standby"          # §9, sửa 11/12: dòng chính
REST_SECONDARY = "power-down"     # §9, sửa 11/12: dòng phụ, chỉ ở M ≥ 2
MS_SECONDARY = (2, 4)             # M = 1 không có lần đánh thức nào

PRIMARY = ["MDF_mean", "MNF_mean", "ZC_mean", "SSC_mean", "RMS_mean"]
SECONDARY = ["FL1_mean", "FInsm5_mean"]
INDICES = PRIMARY + SECONDARY
CHECK_COLS = ["MDF_mean", "MNF_mean", "RMS_mean", "ZC_mean", "SSC_mean",
              "FInsm5_mean", "WL_mean", "MAV_mean"]

V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
WSD_RB = os.path.join(BASE, "data", "processed", "wsd_rep_boundaries.csv")
WSD_MASK = os.path.join(BASE, "data", "processed", "wsd_row_usable_v3.csv")
GOLDEN = os.path.join(BASE, "data", "golden_vectors")
OUT_CHAINS = os.path.join(BASE, "data", "results", "hw1_acq_chains.csv")
OUT_SUMMARY = os.path.join(BASE, "data", "results", "hw1_acq_summary.csv")
OUT_THEORY = os.path.join(BASE, "data", "results", "hw1_acq_theory.csv")

EXPECT = {"zenodo": dict(persons=13, chains=141, reps=10741),
          "wsd": dict(persons=34, chains=1090, reps=22317)}


# ═══════════════════════════════════════════════════════════════════════════
# Khối xây dựng của chuỗi thu
# ═══════════════════════════════════════════════════════════════════════════
def band_hi(fs):
    """§3 bước 7: cận trên min(450, 0.95·fs/2)."""
    return min(450.0, 0.95 * fs / 2.0)


def sos_for(fs):
    """Đúng lời gọi của `wsd_features_v3._SOS`, chỉ thay fs."""
    return butter(FILT_ORDER, [BAND_LO / (fs / 2), band_hi(fs) / (fs / 2)],
                  btype="band", output="sos")


def sinc3_mag(f, fdr):
    """|H(f)| của Sinc3 (Equation 8, SBAS502C), N = f_MOD / f_DR."""
    n = F_MOD / fdr
    f = np.atleast_1d(np.asarray(f, dtype=float))
    out = np.ones_like(f)
    nz = f > 0
    out[nz] = np.abs(np.sin(np.pi * n * f[nz] / F_MOD)
                     / (n * np.sin(np.pi * f[nz] / F_MOD))) ** 3
    return out


_FIR = {}


def sinc3_fir(fdr):
    """FIR pha tuyến tính trên lưới 4000 Hz, thiết kế bằng lấy mẫu tần số."""
    if fdr not in _FIR:
        grid = np.linspace(0, F_GRID / 2, 4097)
        _FIR[fdr] = firwin2(FIR_TAPS, grid, sinc3_mag(grid, fdr), fs=F_GRID)
    return _FIR[fdr]


def t_iir_samples(fs):
    """§3 bước 6: số mẫu tới khi |đáp ứng xung| không bao giờ vượt 1% đỉnh."""
    x = np.zeros(int(10 * fs))
    x[0] = 1.0
    h = np.abs(sosfilt(sos_for(fs), x))
    return int(np.nonzero(h > 0.01 * h.max())[0][-1] + 1)


def white_gain(fs):
    """§3 bước 4: độ lệch chuẩn đầu ra / đầu vào khi lọc nhiễu trắng, √Σh²."""
    x = np.zeros(int(10 * fs))
    x[0] = 1.0
    return float(np.sqrt(np.sum(sosfilt(sos_for(fs), x) ** 2)))


def cfg_name(cfg):
    """("orig",) → "orig"; (f, M) → "f_MM"; (f, M, "pd") → "f_MM_pd"."""
    if cfg == ("orig",):
        return "orig"
    return f"{cfg[0]}_M{cfg[1]}" + ("_pd" if len(cfg) == 3 else "")


def rc_ba(c_filter_nf):
    """§3 bước 1b: lọc RC bậc 1 trên lưới 4000 Hz (song tuyến, có prewarp)."""
    if not c_filter_nf:
        return None
    fc = 1.0 / (2 * np.pi * R_EFF * c_filter_nf * 1e-9)
    return butter(1, fc, btype="low", fs=F_GRID)


def to_grid(x_v, fs_native, rc):
    """Bước 1 (+1b): lên lưới 4000 Hz, rồi lọc RC nếu bật."""
    if fs_native == FS_ZEN:
        y = resample_poly(x_v, F_GRID, int(FS_ZEN))
    elif fs_native == FS_WSD:
        y = resample_poly(x_v, int(F_GRID // FS_WSD), 1)
    else:
        raise ValueError(fs_native)
    if rc is not None:
        y = lfilter(rc[0], rc[1], y)
    return y


def acquire(y_grid, fdr, sigma_v, rng):
    """Bước 2-5: Sinc3, hạ mẫu thô, cộng nhiễu, lượng tử 24 bit."""
    h = sinc3_fir(fdr)
    d = (len(h) - 1) // 2
    z = oaconvolve(y_grid, h, mode="full")[d:d + len(y_grid)]   # bù trễ nhóm
    z = z[::F_GRID // fdr]                                       # KHÔNG lọc chống chồng phổ
    z = z + rng.normal(0.0, sigma_v, size=len(z))
    code = np.clip(np.round(np.clip(z, -CLIP, CLIP) / LSB), -2 ** 23, 2 ** 23 - 1)
    return code * LSB


def active_mask(n_total, m):
    """§3 bước 6, quy ước B: k ≤ 3, hoặc k ≥ 4 và (k − 4) mod M = 0."""
    k = np.arange(1, n_total + 1)
    return (k <= 3) | ((k >= 4) & ((k - 4) % m == 0))


def map_segs(segs, fs_from, fs_to, n_max):
    r = fs_to / fs_from
    return [(int(round(s * r)), min(int(round(e * r)), n_max)) for s, e in segs]


# ═══════════════════════════════════════════════════════════════════════════
# Trích đặc trưng (gọi code đã khoá)
# ═══════════════════════════════════════════════════════════════════════════
def extract(filtered, fs, segs, rep_ids, thresholds, time_arr=None):
    """
    Đặc trưng cho danh sách đoạn `segs` (rep_ids là rep_idx thật tương ứng).
    Hai hàm đã khoá đánh rep_idx = vị trí + 1 trong danh sách truyền vào, nên
    ánh xạ lại về rep_idx thật ở đây.
    """
    if not segs:
        return pd.DataFrame(columns=["rep_idx"] + INDICES)
    t = np.arange(len(filtered)) / fs if time_arr is None else time_arr
    f0 = pd.DataFrame(f0_per_rep(filtered, t, fs, segs))
    ex = extract_extra_per_rep(filtered, t, fs, segs, subject=0, trial=0,
                               thresholds=thresholds)
    if f0.empty or ex.empty:
        return pd.DataFrame(columns=["rep_idx"] + INDICES)
    df = f0.merge(ex.drop(columns=["subject", "trial"]), on="rep_idx", how="inner")
    df["FL1_mean"] = (df["WL_mean"] / (df["rep_duration_s"] * fs / 3.0)) / df["MAV_mean"]
    pos = df["rep_idx"].astype(int).values - 1
    df["rep_idx"] = np.asarray(rep_ids)[pos]
    return df


def run_schedule(y, fdr, segs, m, n_wake, n_iir, sos):
    """
    Bước 6-7 cho một mức M trên tín hiệu đã thu ở f_DR.
    Trả về (DataFrame đặc trưng, số rep bị mất do T_wake + T_IIR ≥ độ dài rep).
    """
    n_total = len(segs)
    act = active_mask(n_total, m)
    filt = np.zeros(len(y))
    feat_segs, feat_ids, lost = [], [], 0

    k = 0
    while k < n_total:
        if not act[k]:
            k += 1
            continue
        j = k
        while j + 1 < n_total and act[j + 1]:
            j += 1                                    # nhịp liên tục k..j
        s_first, e_last = segs[k][0], segs[j][1]
        if k == 0:
            # Thiết bị bật từ đầu phiên: lọc liên tục từ mẫu 0 như pipeline gốc.
            filt[:e_last] = sosfilt(sos, y[:e_last])
            for r in range(k, j + 1):
                feat_segs.append(segs[r])
                feat_ids.append(r + 1)
        else:
            # Được đánh thức: mất T_wake, trạng thái IIR = 0, bỏ thêm T_IIR.
            a = s_first + n_wake
            if a + n_iir >= segs[k][1]:
                lost += 1
            else:
                filt[a:e_last] = sosfilt(sos, y[a:e_last])
                feat_segs.append((a + n_iir, segs[k][1]))
                feat_ids.append(k + 1)
            for r in range(k + 1, j + 1):            # không xảy ra khi M ≥ 2
                feat_segs.append(segs[r])
                feat_ids.append(r + 1)
        k = j + 1

    thr = compute_baseline_thresholds(filt, segs[:BASELINE_N], baseline_n=BASELINE_N)
    return extract(filt, fdr, feat_segs, feat_ids, thr), lost


def simulate_chain(x_native, fs_native, unit_to_v, segs_native, sigma_by_fdr,
                   t_wake_by_mode, rc, seed_key):
    """
    Một chuỗi qua 16 cấu hình: ("orig",); (f_DR, M) cho lưới 3 × 3 nghỉ standby;
    (f_DR, M, "pd") cho M = 2, 4 nghỉ power-down. Cả hai chế độ nghỉ dùng chung
    một tín hiệu đã thu ở mỗi f_DR (cùng nhiễu), chỉ khác T_wake.
    t_wake_by_mode: {rest_mode: {f_DR: giây}}.
    Trả về dict cfg → DataFrame đặc trưng, và dict cfg → số rep bị mất.
    """
    feats, lost = {}, {}

    # Dòng phụ "gốc": fs gốc, lọc nhân quả, bỏ bước 1-6 (§3 bước 8).
    xn = np.nan_to_num(np.asarray(x_native, dtype=float), nan=0.0)
    fo = sosfilt(sos_for(fs_native), xn)
    thr = compute_baseline_thresholds(fo, segs_native[:BASELINE_N], baseline_n=BASELINE_N)
    feats[("orig",)] = extract(fo, fs_native, segs_native,
                               list(range(1, len(segs_native) + 1)), thr)
    lost[("orig",)] = 0

    y_grid = to_grid(xn * unit_to_v, fs_native, rc)
    for fdr in FDRS:
        rng = np.random.default_rng(np.random.SeedSequence(list(seed_key) + [fdr]))
        y = acquire(y_grid, fdr, sigma_by_fdr[fdr], rng)
        segs = map_segs(segs_native, fs_native, fdr, len(y))
        sos = sos_for(fdr)
        n_iir = t_iir_samples(fdr)
        n_wake = int(np.ceil(t_wake_by_mode[REST_PRIMARY][fdr] * fdr))
        for m in MS:
            feats[(fdr, m)], lost[(fdr, m)] = run_schedule(y, fdr, segs, m, n_wake,
                                                           n_iir, sos)
        n_wake_pd = int(np.ceil(t_wake_by_mode[REST_SECONDARY][fdr] * fdr))
        for m in MS_SECONDARY:
            key = (fdr, m, "pd")
            feats[key], lost[key] = run_schedule(y, fdr, segs, m, n_wake_pd, n_iir, sos)
    return feats, lost


# ═══════════════════════════════════════════════════════════════════════════
# Dữ liệu
# ═══════════════════════════════════════════════════════════════════════════
def zenodo_sets():
    v2b = pd.read_csv(V2B_CSV, float_precision="round_trip")
    an = filter_outlier_trials(v2b, min_reps=10, verbose=False)
    return an


def zenodo_native(subject, trial):
    """Tín hiệu gốc + phân đoạn theo pipeline Zenodo đã khoá (filtfilt)."""
    raw = pd.read_csv(os.path.join(EMG_DIR, f"subject_{subject}", f"trial_{trial}.csv")).values
    idx = PRIME_MOVER[trial]
    t = raw[:, TIME_INDEX[idx]].astype(float)
    x = raw[:, EMG_INDEX[idx]].astype(float)
    b, a = butter(ZEN_ORDER, BANDPASS, btype="bandpass", fs=FS_ZEN)
    xff = filtfilt(b, a, np.nan_to_num(x, nan=0.0))
    segs, _, _, _ = segment_reps(xff, t, FS_ZEN)
    return t, x, xff, segs


def zenodo_check_v2b(subject, trial, t, xff, segs, ref_rows):
    """(e) Đặc trưng chế độ v2b khớp v2b, sai lệch tương đối ≤ 1e-9."""
    assert len(segs) == len(ref_rows), (subject, trial, len(segs), len(ref_rows))
    thr = compute_baseline_thresholds(xff, segs, baseline_n=BASELINE_N)
    d = extract(xff, FS_ZEN, segs, list(range(1, len(segs) + 1)), thr, time_arr=t)
    ref = ref_rows.sort_values("rep_idx")
    assert (d["rep_idx"].values == ref["rep_idx"].values).all(), (subject, trial)
    worst = 0.0
    for c in CHECK_COLS:
        a, b = d[c].values, ref[c].values
        rel = np.abs(a - b) / np.maximum(np.abs(b), 1e-300)
        worst = max(worst, float(np.nanmax(rel)))
    assert np.allclose(d["rep_start_s"].values, ref["rep_start_s"].values,
                       rtol=0, atol=1e-9), (subject, trial, "rep_start_s")
    assert worst <= 1e-9, f"Zenodo S{subject} T{trial}: lệch tương đối {worst:.2e} > 1e-9"
    return worst


def wsd_sets():
    rb = pd.read_csv(WSD_RB)
    mask = pd.read_csv(WSD_MASK)
    u = mask[mask["row_usable_v3"]].merge(
        rb[["subject", "task_code", "N_total"]].drop_duplicates(),
        on=["subject", "task_code"])
    u = u[(u["N_total"] >= 10) & (u["N_total"] <= 41.9)]
    return rb, u


def wsd_segs(rb, subject, task_code):
    sub = rb[(rb.subject == subject) & (rb.task_code == task_code)].sort_values("rep_idx")
    return [(int(round(a * FS_WSD)), int(round(b * FS_WSD)))
            for a, b in zip(sub.rep_start_s, sub.rep_end_s)]


# ═══════════════════════════════════════════════════════════════════════════
# Các phép kiểm (không đụng cấu hình suy giảm)
# ═══════════════════════════════════════════════════════════════════════════
def check_sinc3():
    for fdr in FDRS:
        f3 = brentq(lambda f: 20 * np.log10(sinc3_mag(f, fdr)[0]) + 10 * np.log10(2),
                    1.0, fdr / 2)
        assert 0.2615 <= f3 / fdr <= 0.2625, (fdr, f3 / fdr)
        w, r = freqz(sinc3_fir(fdr), worN=np.linspace(1, 1000, 4000), fs=F_GRID)
        tgt = sinc3_mag(w, fdr)
        lin = float(np.max(np.abs(np.abs(r) - tgt)))
        sel = (w >= 20) & (w <= 630) & (tgt >= 0.1)
        db = float(np.max(np.abs(20 * np.log10(np.abs(r[sel]) / tgt[sel]))))
        assert lin <= 2e-4 and db <= 0.01, (fdr, lin, db)
        print(f"  Sinc3 {fdr:4d} SPS: −3 dB = {f3:7.2f} Hz = {f3 / fdr:.4f} f_DR | "
              f"FIR {FIR_TAPS} tap: sai số |H| ≤ {lin:.1e}, ≤ {db:.4f} dB (20–630 Hz, |H| ≥ 0.1)")
    a450 = 20 * np.log10(sinc3_mag(450.0, 2000)[0])
    assert abs(a450 - (-2.21)) < 0.005, a450
    print(f"  Sinc3 2000 SPS tại 450 Hz: {a450:.2f} dB (note: −2.21 dB)")


def check_tiir():
    for fdr in FDRS:
        ms = 1000.0 * t_iir_samples(fdr) / fdr
        assert round(ms, 1) == T_IIR_NOTE_MS[fdr], (fdr, ms)
        print(f"  T_IIR {fdr:4d} SPS = {ms:.1f} ms (khớp note)")


def check_sos():
    assert np.array_equal(sos_for(FS_WSD), WSD_SOS), "hệ số lọc 1000 Hz lệch wsd_features_v3._SOS"
    print("  Hệ số lọc ở 1000 Hz trùng bit với wsd_features_v3._SOS")


def check_golden():
    """(d) WSD: lọc + đặc trưng trên golden vectors khớp BIT-IDENTICAL."""
    n_cmp = 0
    for d in sorted(x for x in os.listdir(GOLDEN) if x.startswith("trial_")):
        p = os.path.join(GOLDEN, d)
        raw = pd.read_csv(os.path.join(p, "emg_raw_6ch_1000Hz.csv"), float_precision="round_trip")
        flt = pd.read_csv(os.path.join(p, "emg_filtered_causal_6ch_1000Hz.csv"),
                          float_precision="round_trip")
        rb = pd.read_csv(os.path.join(p, "rep_boundaries.csv"), float_precision="round_trip")
        gt = pd.read_csv(os.path.join(p, "features_ground_truth_float64.csv"),
                         float_precision="round_trip")
        segs = [(int(round(a * FS_WSD)), int(round(b * FS_WSD)))
                for a, b in zip(rb.rep_start_s, rb.rep_end_s)]
        for m in MUSCLES:
            xf = sosfilt(sos_for(FS_WSD), np.nan_to_num(raw[f"{m}_raw_mV"].values, nan=0.0))
            assert np.array_equal(xf, flt[f"{m}_filt_mV"].values), f"lọc lệch golden {d}/{m}"
            thr = compute_baseline_thresholds(xf, segs, baseline_n=BASELINE_N)
            got = extract(xf, FS_WSD, segs, list(range(1, len(segs) + 1)), thr)
            ref = gt[gt.muscle == m].sort_values("rep_idx")
            assert (got["rep_idx"].values == ref["rep_idx"].values).all(), (d, m)
            for c in CHECK_COLS:
                assert np.array_equal(got[c].values, ref[c].values), f"lệch golden {d}/{m}/{c}"
                n_cmp += len(ref)
    print(f"  Golden vectors WSD: BIT-IDENTICAL ({n_cmp} giá trị, {len(CHECK_COLS)} cột, "
          f"3 trial × 6 cơ)")


def check_white_gain():
    """(f) g(f_DR) từ hệ số lọc khớp std khi lọc 600 s nhiễu Gaussian (bỏ T_IIR đầu)."""
    rng = np.random.default_rng(SEED)
    for fdr in FDRS:
        g = white_gain(fdr)
        y = sosfilt(sos_for(fdr), rng.standard_normal(600 * fdr))[t_iir_samples(fdr):]
        emp = float(np.std(y))
        assert abs(emp / g - 1) < 0.01, (fdr, g, emp)
        print(f"  Nhiễu trắng qua lọc bước 7, {fdr:4d} SPS: g = {g:.4f} "
              f"(mô phỏng 600 s: {emp:.4f})")


def run_checks(n_zenodo=3):
    print("── KIỂM TRA (không dùng cấu hình suy giảm) ──")
    check_sinc3()
    check_tiir()
    check_sos()
    check_white_gain()
    check_golden()
    an = zenodo_sets()
    keys = an[["subject", "trial"]].drop_duplicates().head(n_zenodo)
    for _, k in keys.iterrows():
        s, tr = int(k.subject), int(k.trial)
        t, _, xff, segs = zenodo_native(s, tr)
        w = zenodo_check_v2b(s, tr, t, xff, segs, an[(an.subject == s) & (an.trial == tr)])
        print(f"  Zenodo S{s} T{tr}: chế độ v2b khớp v2b, lệch tương đối lớn nhất {w:.1e}")
    print("── KIỂM TRA OK ──\n")


# ═══════════════════════════════════════════════════════════════════════════
# Thống kê (§4, §5)
# ═══════════════════════════════════════════════════════════════════════════
def ols(u, y):
    u, y = np.asarray(u, float), np.asarray(y, float)
    uc = u - u.mean()
    sxx = float(np.sum(uc ** 2))
    b = float(np.sum(uc * (y - y.mean())) / sxx)
    res = y - y.mean() - b * uc
    s2 = float(np.sum(res ** 2) / (len(u) - 2))
    return b, float(np.sqrt(s2 / sxx)), s2, sxx


def chain_rows(ds, chain_id, subject, n_total, analysis_reps, feats, lost):
    """
    Một hàng cho mỗi (chỉ số × cấu hình): s, SE, ρ, n_on, cờ gán s = 0, cờ loại.
    Cấu hình so sánh với tham chiếu (2000, M = 1); riêng tham chiếu so với "gốc".
    """
    rows = []
    reps = np.asarray(sorted(analysis_reps))
    for c in INDICES:
        ref = feats[REF].set_index("rep_idx")[c].reindex(reps)
        ref_bad = (not np.all(np.isfinite(ref.values))) or np.any(ref.values <= 0)
        for cfg, df in feats.items():
            x = df.set_index("rep_idx")[c].reindex(reps).dropna()
            k = x.index.values.astype(float)
            row = dict(dataset=ds, chain=chain_id, subject=subject, index=c,
                       cfg=cfg_name(cfg),
                       n_total=n_total, n_on=len(x), n_lost=lost[cfg],
                       ref_excluded=ref_bad, s0_flag=False,
                       s=np.nan, se=np.nan, rho=np.nan, s2=np.nan, sxx=np.nan)
            if not ref_bad:
                xv = x.values
                if len(xv) < 3 or (not np.all(np.isfinite(xv))) or np.any(xv <= 0):
                    row.update(s=0.0, s0_flag=True)
                else:
                    b, se, s2, sxx = ols(k / n_total, np.log(xv))
                    rho = spearmanr(xv, k).statistic if np.ptp(xv) > 0 else 0.0
                    row.update(s=b, se=se, rho=float(rho), s2=s2, sxx=sxx)
            rows.append(row)
    return rows


def theory_rows(ds, chain_id, subject, n_total, analysis_reps, feats):
    """§6f: E|s_sub − s_full| = √(2/π)·σ·√(1/Sxx_sub − 1/Sxx_full), chỉ do lấy mẫu con."""
    rows = []
    reps = np.asarray(sorted(analysis_reps))
    for c in INDICES:
        ref = feats[REF].set_index("rep_idx")[c].reindex(reps)
        if (not np.all(np.isfinite(ref.values))) or np.any(ref.values <= 0):
            continue
        b, _, s2, sxx_full = ols(reps / n_total, np.log(ref.values))
        for m in MS:
            sub = reps[active_mask(n_total, m)[reps - 1]]
            u = sub / n_total
            sxx_sub = float(np.sum((u - u.mean()) ** 2))
            e = np.sqrt(2 / np.pi) * np.sqrt(max(s2 * (1 / sxx_sub - 1 / sxx_full), 0.0))
            rows.append(dict(dataset=ds, chain=chain_id, subject=subject, index=c, M=m,
                             e_abs=e, abs_s_ref=abs(b)))
    return rows


def equiv_state(lo, hi, lo_margin=MARGIN[0], hi_margin=MARGIN[1]):
    """Quy tắc C2 (wsd_w1_t6_stats.py): cả CI phải nằm trong khoảng."""
    if lo >= lo_margin and hi <= hi_margin:
        return "TƯƠNG ĐƯƠNG"
    if hi < lo_margin or lo > hi_margin:
        return "KHÁC"
    return "INCONCLUSIVE"


def boot_idx(n_persons, n_boot, seed=SEED):
    return np.random.default_rng(seed).integers(0, n_persons, size=(n_boot, n_persons))


def ratio_ci(num_p, den_p, idx):
    point = num_p.mean() / den_p.mean()
    bs = num_p[idx].mean(axis=1) / den_p[idx].mean(axis=1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(point), float(lo), float(hi)


def mean_ci(v_p, idx):
    bs = v_p[idx].mean(axis=1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(v_p.mean()), float(lo), float(hi)


def summarize(chains, theory, n_boot):
    """R_slope, E_rel, Δρ_dir, SE_rel, E_rel lý thuyết; gộp theo người trước khi chia."""
    out = []
    for ds, g_ds in chains.groupby("dataset"):
        persons = np.sort(g_ds["subject"].unique())
        idx = boot_idx(len(persons), n_boot)
        for c in INDICES:
            g = g_ds[(g_ds["index"] == c) & (~g_ds["ref_excluded"])]
            base = {"ref": g[g.cfg == f"{REF[0]}_M{REF[1]}"].set_index("chain"),
                    "orig": g[g.cfg == "orig"].set_index("chain")}
            pairs = [(cfg, "ref") for cfg in sorted(g.cfg.unique())
                     if cfg not in ("orig", f"{REF[0]}_M{REF[1]}")] + [("ref_vs_orig", "orig")]
            for cfg, bname in pairs:
                b = base[bname]
                cur = (g[g.cfg == f"{REF[0]}_M{REF[1]}"] if cfg == "ref_vs_orig"
                       else g[g.cfg == cfg]).set_index("chain")
                j = cur.join(b[["s", "rho", "se"]], rsuffix="_b", how="inner")
                j["num_r"] = np.sign(j["s_b"]) * j["s"]
                j["num_e"] = np.abs(j["s"] - j["s_b"])
                j["den"] = np.abs(j["s_b"])
                j["drho"] = np.sign(j["rho_b"]) * (j["rho"] - j["rho_b"])
                pm = j.groupby("subject")[["num_r", "num_e", "den", "drho", "se_b"]].mean() \
                      .reindex(persons)
                ok = pm["den"].notna().values
                pid = idx[:, ok] if ok.all() else boot_idx(int(ok.sum()), n_boot)
                pmv = pm[ok]
                r = ratio_ci(pmv["num_r"].values, pmv["den"].values, pid)
                e = ratio_ci(pmv["num_e"].values, pmv["den"].values, pid)
                d = mean_ci(pmv["drho"].values, pid)
                se = ratio_ci(pmv["se_b"].values, pmv["den"].values, pid)
                row = dict(dataset=ds, index=c, cfg=cfg, baseline=bname,
                           n_persons=int(ok.sum()), n_chains=len(j),
                           frac_s0=float(j["s0_flag"].mean()),
                           R_slope=r[0], R_lo=r[1], R_hi=r[2],
                           E_rel=e[0], E_lo=e[1], E_hi=e[2],
                           drho_dir=d[0], drho_lo=d[1], drho_hi=d[2],
                           SE_rel=se[0], SE_lo=se[1], SE_hi=se[2])
                if cfg.endswith("_M1") and cfg != "ref_vs_orig":
                    row["equiv_state"] = equiv_state(r[1], r[2])
                out.append(row)
        th = theory[theory.dataset == ds]
        for c in INDICES:
            for m in MS:
                t = th[(th["index"] == c) & (th.M == m)]
                pm = t.groupby("subject")[["e_abs", "abs_s_ref"]].mean()
                if pm.empty:
                    continue
                out.append(dict(dataset=ds, index=c, cfg=f"theory_M{m}", baseline="ref",
                                n_persons=len(pm), n_chains=len(t),
                                E_rel=float(pm.e_abs.mean() / pm.abs_s_ref.mean())))
    return pd.DataFrame(out)


def hz_bias(feat_store):
    """Độ lệch MDF/MNF theo Hz so với tham chiếu: trung vị và IQR qua rep."""
    rows = []
    for (ds, cfg), parts in feat_store.items():
        if cfg in (REF, ("orig",)):
            continue
        for c in ("MDF_mean", "MNF_mean"):
            d = np.concatenate([np.abs(a[c] - b[c]).dropna().values for a, b in parts]) \
                if parts else np.array([])
            if len(d):
                q1, q2, q3 = np.percentile(d, [25, 50, 75])
                rows.append(dict(dataset=ds, cfg=cfg_name(cfg), index=c,
                                 hz_abs_median=q2, hz_abs_q1=q1, hz_abs_q3=q3, n_reps=len(d)))
    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════════════════════════════════
# Vòng chạy chính
# ═══════════════════════════════════════════════════════════════════════════
def note_locked():
    with open(NOTE, encoding="utf-8") as fh:
        for line in fh:
            if "TRẠNG THÁI" in line:
                return ("KHOÁ" in line) and ("CHƯA KHOÁ" not in line)
    return False


def load_bench(noise_csv, twake_csv):
    """
    §3 bước 4 (sửa 11/12): σ_sim(f_DR) = nhiễu trong dải đo ở B-1 / g(f_DR), để
    nhiễu trong dải mà mô phỏng cộng vào bằng đúng số đo, dù phổ nhiễu thật
    không trắng. §3 bước 6: T_wake của cả hai chế độ nghỉ.
    """
    nz = pd.read_csv(noise_csv, dtype={"bp_band_hz": str})
    nz = nz[(nz["mode"] == NOISE_MODE) & (nz["gain"] == GAIN)]
    sigma = {}
    print(f"  B-1 ({NOISE_MODE}, gain {GAIN}): σ_sim = nhiễu trong dải / g")
    for fdr in FDRS:
        r = nz[nz["fdr_sps"] == fdr]
        assert len(r) == 1, f"B-1 cần đúng 1 hàng ở {fdr} SPS, {NOISE_MODE}, gain {GAIN}"
        r = r.iloc[0]
        assert int(r["n_repeats"]) == NOISE_REPEATS, (fdr, r["n_repeats"])
        assert r["bp_band_hz"] == f"{BAND_LO:g}-{band_hi(fdr):.1f}", \
            f"B-1 ở {fdr} SPS đo trong dải {r['bp_band_hz']}, không phải dải của bước 7"
        g = white_gain(fdr)
        sigma[fdr] = float(r["rms_bandpass_mean_uv"]) / g * 1e-6
        print(f"    {fdr:4d} SPS: trong dải {r['rms_bandpass_mean_uv']:.4f} µV "
              f"({r['bp_band_hz']} Hz) / g {g:.4f} = σ_sim {sigma[fdr] * 1e6:.4f} µV "
              f"(σ toàn băng đo được {r['sigma_fullband_mean_uv']:.4f}, không dùng)")
    tw = pd.read_csv(twake_csv)
    twake = {}
    for mode in (REST_PRIMARY, REST_SECONDARY):
        t = tw[tw["rest_mode"] == mode]
        twake[mode] = {int(r.fdr_sps): float(r.t_wake_ms) * 1e-3 for r in t.itertuples()}
        for fdr in FDRS:
            assert fdr in twake[mode], f"B-3 thiếu T_wake ở {fdr} SPS, chế độ {mode}"
        print(f"  B-3 T_wake {mode:10s}: " + ", ".join(
            f"{fdr} SPS {twake[mode][fdr] * 1e3:.3f} ms" for fdr in FDRS))
    return sigma, twake


def run(mode, sigma, twake, c_filter_nf, n_boot):
    rc = rc_ba(c_filter_nf)
    chain_out, theory_out = [], []
    feat_store = {}
    t0 = time.time()

    def store(ds, feats, reps):
        ref = feats[REF].set_index("rep_idx")
        keep = set(int(r) for r in reps)
        for cfg, df in feats.items():
            j = df.set_index("rep_idx")[["MDF_mean", "MNF_mean"]].join(
                ref[["MDF_mean", "MNF_mean"]], rsuffix="_r", how="inner")
            j = j[j.index.isin(keep)]
            feat_store.setdefault((ds, cfg), []).append(
                (j[["MDF_mean", "MNF_mean"]],
                 j[["MDF_mean_r", "MNF_mean_r"]].rename(columns=lambda s: s[:-2])))

    # ── Zenodo ──────────────────────────────────────────────────────────
    an = zenodo_sets()
    keys = an[["subject", "trial", "muscle", "N_total"]].drop_duplicates(["subject", "trial"])
    if mode == "smoke":
        keys = keys.head(1)
    worst = 0.0
    for i, k in enumerate(keys.itertuples()):
        s, tr, n_total = int(k.subject), int(k.trial), int(k.N_total)
        t, x, xff, segs = zenodo_native(s, tr)
        worst = max(worst, zenodo_check_v2b(s, tr, t, xff, segs,
                                            an[(an.subject == s) & (an.trial == tr)]))
        feats, lost = simulate_chain(x, FS_ZEN, 1.0, segs, sigma, twake, rc,
                                     (SEED, 1, s, tr, 0))
        cid = f"Z_S{s:02d}_T{tr:02d}"
        reps = range(1, n_total + 1)
        chain_out += chain_rows("zenodo", cid, s, n_total, reps, feats, lost)
        theory_out += theory_rows("zenodo", cid, s, n_total, reps, feats)
        store("zenodo", feats, reps)
        if mode != "smoke" and (i + 1) % 10 == 0:
            print(f"  Zenodo {i + 1}/{len(keys)} set ({time.time() - t0:.0f} s)")
    print(f"  Zenodo: {len(keys)} set, chế độ v2b khớp v2b (lệch tương đối lớn nhất {worst:.1e})")

    # ── WSD ─────────────────────────────────────────────────────────────
    rb, u = wsd_sets()
    trials = u[["subject", "task_code"]].drop_duplicates().sort_values(["subject", "task_code"])
    if mode == "smoke":
        trials = trials.head(1)
    for i, tr in enumerate(trials.itertuples()):
        s, tc = int(tr.subject), tr.task_code
        segs = wsd_segs(rb, s, tc)
        n_total = len(segs)
        ut = u[(u.subject == s) & (u.task_code == tc)]
        for m in sorted(ut.muscle.unique()):
            reps = ut[ut.muscle == m]["rep_idx"].astype(int).values
            feats, lost = simulate_chain(read_emg(tc, s, m), FS_WSD, 1e-3, segs, sigma,
                                         twake, rc, (SEED, 2, s, TASK_CODES.index(tc) + 1,
                                                     MUSCLES.index(m) + 1))
            cid = f"W_S{s:02d}_{tc}_{m}"
            chain_out += chain_rows("wsd", cid, s, n_total, reps, feats, lost)
            theory_out += theory_rows("wsd", cid, s, n_total, reps, feats)
            store("wsd", feats, reps)
        if mode != "smoke" and (i + 1) % 20 == 0:
            print(f"  WSD {i + 1}/{len(trials)} trial ({time.time() - t0:.0f} s)")

    chains = pd.DataFrame(chain_out)
    theory = pd.DataFrame(theory_out)
    print(f"  Thời gian chạy chuỗi: {time.time() - t0:.0f} s")
    return chains, theory, feat_store


def smoke_report(chains, theory, feat_store):
    """Chỉ in thông tin cấu trúc. KHÔNG in độ dốc, R, E, RMSE."""
    print("\n── SMOKE: kiểm cấu trúc (không in độ dốc, R, E, RMSE) ──")
    cfgs = sorted(chains.cfg.unique())
    n_grid = len(FDRS) * len(MS) + len(FDRS) * len(MS_SECONDARY)     # 9 + 6
    assert len(cfgs) == 1 + n_grid, cfgs
    for ds, g in chains.groupby("dataset"):
        one = g[g["index"] == INDICES[0]]
        print(f"  {ds}: {g.chain.nunique()} chuỗi × {len(cfgs)} cấu hình × {len(INDICES)} chỉ số "
              f"= {len(g)} hàng")
        for cfg in cfgs:
            h = one[one.cfg == cfg]
            print(f"    {cfg:9s}: n_on = {int(h.n_on.sum()):4d} rep, rep mất do đánh thức = "
                  f"{int(h.n_lost.sum())}")
        ok = g[~g.ref_excluded]
        assert np.isfinite(ok["s"]).all(), "có độ dốc không hữu hạn"
    summ = summarize(chains, theory, n_boot=200)
    grid = summ[~summ.cfg.str.startswith("theory")]
    assert len(grid) == len(INDICES) * n_grid * chains.dataset.nunique(), len(grid)
    assert np.isfinite(grid[["R_slope", "R_lo", "R_hi", "E_rel", "E_lo", "E_hi"]]
                       .values.astype(float)).all(), "thống kê có giá trị không hữu hạn"
    hz = hz_bias(feat_store)
    print(f"  Đường thống kê chạy được: {len(summ)} hàng tóm tắt, {len(hz)} hàng lệch Hz "
          f"(bootstrap 200 lần, chỉ để kiểm code)")
    print("── SMOKE OK ──")


def full_report(chains, summ, hz):
    for ds, exp in EXPECT.items():
        g = chains[(chains.dataset == ds) & (chains.cfg == f"{REF[0]}_M{REF[1]}")
                   & (chains["index"] == INDICES[0])]
        got = dict(persons=g.subject.nunique(), chains=g.chain.nunique(), reps=int(g.n_on.sum()))
        assert got == exp, f"{ds}: {got} ≠ {exp}"
        print(f"  ASSERT {ds}: {got} khớp §2")
    print("\n── RQ1: H-ACQ-DR, R_slope tại M = 1, biên [0.90, 1.10] ──")
    m1 = summ[summ.cfg.isin(["1000_M1", "500_M1"]) & summ["index"].isin(PRIMARY)]
    for cfg in ("1000_M1", "500_M1"):
        h = m1[m1.cfg == cfg]
        for r in h.itertuples():
            print(f"  {cfg:8s} {r.dataset:7s} {r.index:9s} R = {r.R_slope:.3f} "
                  f"[{r.R_lo:.3f}, {r.R_hi:.3f}]  {r.equiv_state}")
    p1000 = (m1[m1.cfg == "1000_M1"].equiv_state == "TƯƠNG ĐƯƠNG").all() and \
        len(m1[m1.cfg == "1000_M1"]) == 10
    print(f"\n  DR1000: {'ĐẠT' if p1000 else 'KHÔNG ĐẠT'} (cần cả 10 ô TƯƠNG ĐƯƠNG)")
    if p1000:
        p500 = (m1[m1.cfg == "500_M1"].equiv_state == "TƯƠNG ĐƯƠNG").all() and \
            len(m1[m1.cfg == "500_M1"]) == 10
        print(f"  DR500 : {'ĐẠT' if p500 else 'KHÔNG ĐẠT'}")
    else:
        print("  DR500 : KHÔNG KIỂM (DR1000 không đạt); ước lượng và CI vẫn in ở trên, "
              "không gắn phán quyết")
    print("  f* cần thêm cổng điện ≥ 5% từ B-2 + B-4 (§5) — xử lý ở bước ghép số đo bàn.")
    print("  RQ2 (mô tả, không phán quyết): các hàng M2, M4 (nghỉ standby, dòng chính) và "
          "M2_pd, M4_pd (nghỉ power-down, dòng phụ) nằm trong file tóm tắt.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--noise-csv")
    ap.add_argument("--twake-csv")
    ap.add_argument("--c-filter-nf", type=float, default=47.0,
                    help="tụ C_FILTER trên board (nF); 0 = bỏ §3 bước 1b")
    a = ap.parse_args()

    print(f"HW-1 acq sim | f_MOD {F_MOD / 1e3:.0f} kHz | lưới {F_GRID} Hz | gain {GAIN} | "
          f"C_FILTER {a.c_filter_nf:g} nF | seed {SEED}\n")
    if a.check:
        run_checks()
        return 0

    if a.smoke:
        run_checks(n_zenodo=1)
        sigma = {f: SIGMA_SMOKE_V for f in FDRS}
        twake = {mode: {f: T_WAKE_SMOKE_S for f in FDRS}
                 for mode in (REST_PRIMARY, REST_SECONDARY)}
        chains, theory, store = run("smoke", sigma, twake, a.c_filter_nf, n_boot=200)
        smoke_report(chains, theory, store)
        return 0

    # ── Chạy đầy đủ ──────────────────────────────────────────────────────
    if not note_locked():
        raise SystemExit("DỪNG: note chưa KHOÁ (dòng TRẠNG THÁI). Khoá trước, chạy sau.")
    for p in (OUT_CHAINS, OUT_SUMMARY, OUT_THEORY):
        if os.path.exists(p):
            raise FileExistsError(f"DỪNG: {p} đã tồn tại. Không ghi đè.")
    if not (a.noise_csv and a.twake_csv):
        raise SystemExit("Cần --noise-csv (B-1, file tóm tắt) và --twake-csv (B-3).")
    sigma, twake = load_bench(a.noise_csv, a.twake_csv)
    run_checks()
    chains, theory, store = run("full", sigma, twake, a.c_filter_nf, n_boot=N_BOOT)
    summ = summarize(chains, theory, n_boot=N_BOOT)
    hz = hz_bias(store)
    summ = summ.merge(hz, on=["dataset", "cfg", "index"], how="left")
    full_report(chains, summ, hz)
    chains.to_csv(OUT_CHAINS, index=False)
    summ[~summ.cfg.str.startswith("theory")].to_csv(OUT_SUMMARY, index=False)
    summ[summ.cfg.str.startswith("theory")][["dataset", "index", "cfg", "n_persons",
                                             "n_chains", "E_rel"]] \
        .to_csv(OUT_THEORY, index=False)
    print(f"\nĐã ghi:\n  {OUT_CHAINS}\n  {OUT_SUMMARY}\n  {OUT_THEORY}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
