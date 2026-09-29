"""
T2 — Phân đoạn rep trên trục gyro CÓ DẤU + chấm cổng G1
=======================================================
Sinh `data/processed/wsd_rep_boundaries.csv` và hình kiểm mắt.

THAM SỐ KHOÁ [T0 §2.1] — không sửa để G1 đạt:
    trục      : gyro cánh tay trên, trục có PHƯƠNG SAI LỚN NHẤT (có dấu)
    bandpass  : 0.08 - 2.5 Hz
    distance  : 2.0 s
    prominence: 0.5 * std
    min_rep_s : 2.0
    max_rep_s : 4.5

CẤM [T0 §2.1]: không phân đoạn trên `norm` gyro — |w| có 2 đỉnh mỗi rep.

CỔNG G1 (plan T2):
    ĐK1: |N_gyro - N_EMG| / N <= 0.10  ở >= 90% trial
    ĐK2: IQR chu kỳ rep trong trial <= 0.40 s   [tỉ lệ trial: CHƯA KHOÁ — xem D1]

Pipeline: wsd_v3_repseg / T0-2026-09-18
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from scipy.signal import butter, filtfilt, find_peaks  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):   # console Windows mặc định cp1252
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wsd_loader import (  # noqa: E402
    BASE, MUSCLES, FS_EMG, FS_IMU, read_emg, read_gyro,
)

PIPELINE = "wsd_v3_repseg / T0-2026-09-18"
SEED = 42
N_VISUAL_CHECK = 21

# ── Tham số khoá [T0 §2.1] ───────────────────────────────────────────────────
BP_LO, BP_HI = 0.08, 2.5
DISTANCE_S = 2.0
PROM_K = 0.5
MIN_REP_S = 2.0
MAX_REP_S = 4.5

# ── Cổng G1 ──────────────────────────────────────────────────────────────────
G1_C1_REL_ERR = 0.10
G1_C1_FRAC = 0.90
G1_C2_IQR_S = 0.40

INV = os.path.join(BASE, "data", "processed", "wsd_trial_inventory.csv")
OUT = os.path.join(BASE, "data", "processed", "wsd_rep_boundaries.csv")
OUT_G1 = os.path.join(BASE, "data", "results", "wsd_g1_per_trial.csv")
FIGDIR = os.path.join(BASE, "data", "results", "wsd_repseg_check")


def _bandpass(x, fs, lo=BP_LO, hi=BP_HI, order=3):
    b, a = butter(order, [lo / (fs / 2), hi / (fs / 2)], btype="band")
    return filtfilt(b, a, x)


def segment_signed(sig, fs):
    """
    Phân đoạn rep trên MỘT tín hiệu có dấu, đúng tham số khoá T0 §2.1.

    Returns
    -------
    segments : list[(t_start, t_end)] giây, đã lọc [MIN_REP_S, MAX_REP_S]
    peaks_t  : np.ndarray thời điểm đỉnh (giây)
    sf       : tín hiệu đã lọc
    """
    sf = _bandpass(sig - np.mean(sig), fs)
    pk, _ = find_peaks(sf, distance=int(DISTANCE_S * fs), prominence=PROM_K * np.std(sf))
    t = pk / fs
    segments = [(t[i], t[i + 1]) for i in range(len(t) - 1)
                if MIN_REP_S <= (t[i + 1] - t[i]) <= MAX_REP_S]
    return segments, t, sf


def gyro_segments(task_code, subject):
    V = read_gyro(task_code, subject)
    ax = int(np.argmax(V.var(axis=0)))          # trục phương sai lớn nhất [T0]
    seg, pk, sf = segment_signed(V[:, ax], FS_IMU)
    return seg, pk, sf, ax


def emg_envelope(x, fs_emg=FS_EMG, decim=10, rms_ms=200.0):
    """Đường bao RMS 200 ms, hạ mẫu về 100 Hz. Chỉ dùng để ĐỐI CHIẾU G1."""
    b, a = butter(4, [20 / (fs_emg / 2), 450 / (fs_emg / 2)], btype="band")
    xf = filtfilt(b, a, x)
    w = int(rms_ms * 1e-3 * fs_emg)
    env = np.sqrt(np.convolve(xf ** 2, np.ones(w) / w, mode="same"))
    return env[::decim], fs_emg / decim


def emg_rep_count(task_code, subject):
    """Trung vị số rep qua CẢ 6 CƠ (xem D2: tránh chọn tuỳ tiện một cơ)."""
    counts = []
    for m in MUSCLES:
        env, fs = emg_envelope(read_emg(task_code, subject, m))
        seg, _, _ = segment_signed(env, fs)
        counts.append(len(seg))
    return float(np.median(counts)), counts


def run():
    for p in (OUT, OUT_G1):
        if os.path.exists(p):
            raise FileExistsError(f"ASSERT THẤT BẠI [T0 §7.3]: đã tồn tại: {p}")
    if not os.path.exists(INV):
        raise FileNotFoundError(f"Chưa có inventory: {INV}. Chạy wsd_inventory.py trước.")
    os.makedirs(FIGDIR, exist_ok=True)

    inv = pd.read_csv(INV)
    active = inv[~inv["excluded"]].reset_index(drop=True)
    print(f"Trial đưa vào phân đoạn: {len(active)} (đã loại {int(inv.excluded.sum())})")

    rep_rows, g1_rows = [], []
    for i, r in active.iterrows():
        tc, subj = r["task_code"], int(r["subject"])
        seg, pk, sf, ax = gyro_segments(tc, subj)
        n_gyro = len(seg)
        n_emg, per_muscle = emg_rep_count(tc, subj)

        T = np.array([e - s for s, e in seg], dtype=float)
        iqr = float(np.percentile(T, 75) - np.percentile(T, 25)) if len(T) >= 4 else np.nan
        rel = abs(n_gyro - n_emg) / n_gyro if n_gyro > 0 else np.nan

        for k, (s0, e0) in enumerate(seg, start=1):
            rep_rows.append(dict(
                subject=subj, task_code=tc, movement=r["movement"],
                load_pct=r["load_pct"], rep_idx=k, N_total=n_gyro,
                rep_start_s=s0, rep_end_s=e0, rep_duration_s=e0 - s0,
                gyro_axis=ax, pipeline=PIPELINE))

        g1_rows.append(dict(
            subject=subj, task_code=tc, movement=r["movement"], load_pct=r["load_pct"],
            gyro_axis=ax, N_gyro=n_gyro, N_emg_median=n_emg,
            emg_counts=";".join(str(c) for c in per_muscle),
            rel_err=rel, T_rep_median=float(np.median(T)) if len(T) else np.nan,
            T_rep_iqr=iqr, dur_s=r["dur_emg_s"],
            c1_pass=(rel <= G1_C1_REL_ERR) if np.isfinite(rel) else False,
            c2_pass=(iqr <= G1_C2_IQR_S) if np.isfinite(iqr) else False,
            pipeline=PIPELINE))

        if (i + 1) % 25 == 0:
            print(f"  ... {i+1}/{len(active)}")

    reps = pd.DataFrame(rep_rows)
    g1 = pd.DataFrame(g1_rows)
    reps.to_csv(OUT, index=False)
    g1.to_csv(OUT_G1, index=False)

    # ── Hình kiểm mắt, seed cố định ─────────────────────────────────────────
    rng = np.random.default_rng(SEED)
    pick = rng.choice(len(active), size=min(N_VISUAL_CHECK, len(active)), replace=False)
    for idx in pick:
        r = active.iloc[int(idx)]
        tc, subj = r["task_code"], int(r["subject"])
        seg, pk, sf, ax = gyro_segments(tc, subj)
        t = np.arange(len(sf)) / FS_IMU
        fig, axx = plt.subplots(figsize=(14, 3.2))
        axx.plot(t, sf, lw=0.7, color="#33628f")
        axx.plot(pk, np.interp(pk, t, sf), "v", ms=5, color="#c2410c")
        for s0, e0 in seg:
            axx.axvspan(s0, e0, alpha=0.08, color="#16a34a")
        axx.set_title(f"S{subj} {tc} | trục {ax} | N_gyro={len(seg)} | seed={SEED} | {PIPELINE}",
                      fontsize=9)
        axx.set_xlabel("thời gian (s)"); axx.set_ylabel("gyro có dấu (rad/s)")
        fig.tight_layout()
        fig.savefig(os.path.join(FIGDIR, f"S{subj:02d}_{tc}.png"), dpi=110)
        plt.close(fig)

    # ── Phán quyết G1 ───────────────────────────────────────────────────────
    f1 = g1["c1_pass"].mean()
    f2 = g1["c2_pass"].mean()
    print("\n" + "=" * 74)
    print(f"CỔNG G1 — pipeline: {PIPELINE}")
    print("=" * 74)
    print(f"  số trial chấm : {len(g1)} | số cơ đối chiếu: {len(MUSCLES)} | seed: {SEED}")
    print(f"  số rep tổng   : {len(reps)}")
    print(f"\n  ĐK1  |N_gyro-N_EMG|/N <= {G1_C1_REL_ERR}")
    print(f"       tỉ lệ đạt      : {f1*100:.1f}%   (ngưỡng >= {G1_C1_FRAC*100:.0f}%)")
    print(f"       rel_err trung vị: {g1.rel_err.median()*100:.2f}%")
    print(f"       => {'ĐẠT' if f1 >= G1_C1_FRAC else 'TRƯỢT'}")
    print(f"\n  ĐK2  IQR chu kỳ rep <= {G1_C2_IQR_S}s")
    print(f"       tỉ lệ đạt      : {f2*100:.1f}%   (ngưỡng tỉ lệ: CHƯA KHOÁ — D1)")
    print(f"       IQR trung vị   : {g1.T_rep_iqr.median():.3f}s")
    print(f"       IQR tứ phân vị : [{g1.T_rep_iqr.quantile(.25):.3f}, "
          f"{g1.T_rep_iqr.quantile(.75):.3f}]s")
    print(f"\n  N_total: trung vị {reps.groupby(['subject','task_code']).N_total.first().median():.1f}")
    print(f"  T_rep  : trung vị {reps.rep_duration_s.median():.3f}s")
    print(f"\n  đã ghi: {OUT}")
    print(f"  đã ghi: {OUT_G1}")
    print(f"  hình  : {FIGDIR} ({len(pick)} trial)")
    return reps, g1


if __name__ == "__main__":
    run()

# ── DECISION D2 — CẦN DUYỆT ─────────────────────────────────────────────────
# T0 không nói dùng CƠ NÀO làm đối chiếu EMG cho ĐK1 của G1. Chọn một cơ cụ thể
# là một bậc tự do. Dùng TRUNG VỊ số rep qua cả 6 cơ để không phải chọn.
#
# ── DECISION D3 — CẦN DUYỆT ─────────────────────────────────────────────────
# Cách tính đường bao EMG cho đối chiếu G1 không được T0 khoá. Đang dùng:
# bandpass 20-450 Hz (filtfilt), moving RMS 200 ms, hạ mẫu về 100 Hz, rồi CÙNG
# bandpass 0.08-2.5 Hz và CÙNG tham số đỉnh như gyro. Lưu ý filtfilt ở đây là
# hợp lệ vì đây CHỈ là phép đối chiếu phân đoạn, không phải đặc trưng v3 (v3 bắt
# buộc nhân quả theo T0 §2.2).
#
# ── DECISION D4 — CẦN DUYỆT ─────────────────────────────────────────────────
# N_total = số SEGMENT hợp lệ giữa hai đỉnh liên tiếp (P đỉnh -> tối đa P-1
# segment), sau khi lọc [2.0, 4.5]s. Cách này bỏ qua rep đầu/cuối không trọn.
# T0 §2.1 khoá min_rep_s/max_rep_s nên hàm ý lối phân đoạn theo segment, nhưng
# không nói rõ N_total đếm đỉnh hay đếm segment.
