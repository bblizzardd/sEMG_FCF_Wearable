"""
Điểm 4: Độ nhạy của ZC/SSC/WAMP theo hằng số ngưỡng
====================================================
K_ZC = 0.01, K_SSC = 0.01, K_WAMP = 0.10 là giá trị khởi điểm, không phải
hằng số có căn cứ. ZC giờ là đặc trưng đứng đầu bảng xếp hạng và là trụ của
luận điểm "bỏ FFT khỏi firmware", nên độ nhạy theo ngưỡng phải được báo cáo —
nếu rho đổi mạnh theo K thì kết luận chỉ là may mắn trúng một giá trị.

Quét K ∈ {0.005, 0.01, 0.02, 0.05} (nhân với σ tín hiệu đã lọc của từng
trial) và đo rho per-trial theo từng K.

Ngưỡng của SSC được bình phương trong `compute_trial_thresholds` vì SSC so
sánh với tích hai độ dốc (đơn vị V²); ở đây quét K TRƯỚC khi bình phương để
cả ba đặc trưng cùng thang tham số.

Output: data/results/threshold_sweep.csv

Usage:
    python threshold_sweep.py
"""

import os
import re
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import signal
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extra_features import slope_sign_changes, willison_amplitude, zero_crossings
from iqr_filter import filter_outlier_trials
from rep_segmentation import segment_reps

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMG_DIR = os.path.join(BASE, "dataset", "sEMG_data")
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

EMG_INDEX = [1, 3, 5, 7]
TIME_INDEX = [0, 2, 4, 6]
FS = 1259
PRIME_MOVER = {1: 1, 2: 0, 3: 3, 4: 2, 5: 0, 6: 1, 7: 2, 8: 3, 9: 1, 10: 0, 11: 3, 12: 2}

K_GRID = [0.005, 0.01, 0.02, 0.05]
TARGET = "FCF"


def extract_counts_per_rep(filtered, fs, segments, k):
    """ZC/SSC/WAMP cho từng rep, dưới một hệ số ngưỡng k duy nhất."""
    sigma = float(np.std(filtered))
    thr_zc = k * sigma
    thr_ssc = (k * sigma) ** 2
    thr_wamp = k * sigma

    rows = []
    for idx, (s, e) in enumerate(segments):
        seg = filtered[s:e]
        if len(seg) < int(fs * 0.5):
            continue
        third = len(seg) // 3
        if third < 16:
            continue
        thirds = [seg[:third], seg[third : 2 * third], seg[2 * third :]]

        vals = {"ZC": [], "SSC": [], "WAMP": []}
        for p in thirds:
            if len(p) < 16:
                continue
            vals["ZC"].append(zero_crossings(p, fs, thr_zc))
            vals["SSC"].append(slope_sign_changes(p, fs, thr_ssc))
            vals["WAMP"].append(willison_amplitude(p, fs, thr_wamp))

        row = {"rep_idx": idx + 1}
        for n, v in vals.items():
            if v:
                row[f"{n}_max"] = float(np.max(v))
                row[f"{n}_min"] = float(np.min(v))
                row[f"{n}_mean"] = float(np.mean(v))
        if len(row) > 1:
            rows.append(row)

    return pd.DataFrame(rows)


def main():
    print("=" * 72)
    print("ĐIỂM 4: Quét hằng số ngưỡng cho ZC / SSC / WAMP")
    print("=" * 72)

    v2 = pd.read_csv(V2_CSV)
    keep = filter_outlier_trials(v2, min_reps=10, verbose=False)
    valid = set(map(tuple, keep[["subject", "trial"]].drop_duplicates().values))
    print(f"\n{len(valid)} trial sau IQR filter")

    b, a = signal.butter(4, [20, 450], btype="bandpass", fs=FS)
    per_k = {k: [] for k in K_GRID}

    for subj in range(1, 14):
        subj_dir = os.path.join(EMG_DIR, f"subject_{subj}")
        if not os.path.exists(subj_dir):
            continue
        for fname in sorted(os.listdir(subj_dir)):
            if not fname.endswith(".csv"):
                continue
            trial = int(re.findall(r"\d+", fname)[0])
            if trial not in PRIME_MOVER or (subj, trial) not in valid:
                continue

            idx = PRIME_MOVER[trial]
            raw = pd.read_csv(os.path.join(subj_dir, fname)).values
            t = raw[:, TIME_INDEX[idx]].astype(float)
            emg = raw[:, EMG_INDEX[idx]].astype(float)
            filtered = signal.filtfilt(b, a, np.nan_to_num(emg, nan=0.0))
            segments, _, _, _ = segment_reps(filtered, t, FS)
            if len(segments) < 3:
                continue

            fcf = keep[(keep.subject == subj) & (keep.trial == trial)][["rep_idx", TARGET]]
            for k in K_GRID:
                d = extract_counts_per_rep(filtered, FS, segments, k)
                if d.empty:
                    continue
                d = d.merge(fcf, on="rep_idx", how="inner")
                if len(d) >= 10:
                    d["subject"], d["trial"] = subj, trial
                    per_k[k].append(d)
        print(f"  subject_{subj}: xong")

    # rho per-trial theo từng K
    cols = [f"{n}_{s}" for n in ["ZC", "SSC", "WAMP"] for s in ("max", "min", "mean")]
    rows = []
    for k, frames in per_k.items():
        if not frames:
            continue
        df = pd.concat(frames, ignore_index=True)
        for col in cols:
            rhos = []
            for _, g in df.groupby(["subject", "trial"]):
                if g[col].notna().sum() < 10 or g[col].nunique() < 3:
                    continue
                r, _ = spearmanr(g[col], g[TARGET], nan_policy="omit")
                if np.isfinite(r):
                    rhos.append(r)
            if rhos:
                rows.append({
                    "K": k, "feature": col,
                    "rho_median": float(np.median(rhos)),
                    "rho_q1": float(np.percentile(rhos, 25)),
                    "rho_q3": float(np.percentile(rhos, 75)),
                    "n_trials": len(rhos),
                })

    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(RESULTS_DIR, "threshold_sweep.csv"), index=False)

    print("\n--- rho trung vị per-trial theo K ---")
    pivot = res.pivot(index="feature", columns="K", values="rho_median").round(3)
    print(pivot.to_string())

    print("\n--- Biên độ dao động của rho trên toàn dải K ---")
    spread = (pivot.max(axis=1) - pivot.min(axis=1)).abs().sort_values(ascending=False)
    for feat, sp in spread.items():
        flag = "ON DINH" if sp < 0.05 else ("NHAY" if sp < 0.15 else "RAT NHAY")
        print(f"  {feat:12s} dao động = {sp:.3f}  [{flag}]")

    print("\n--- Kết luận ---")
    for name in ["ZC_mean", "SSC_mean", "WAMP_mean"]:
        if name in pivot.index:
            row = pivot.loc[name]
            best_k = row.abs().idxmax()
            print(f"  {name:10s} K tốt nhất = {best_k}, rho = {row[best_k]:+.3f} "
                  f"| tại K mặc định = {row[0.01 if 'WAMP' not in name else 0.05]:+.3f}")
    zc_spread = spread.get("ZC_mean", np.nan)
    if np.isfinite(zc_spread) and zc_spread < 0.05:
        print("\n  ZC_mean gần như KHÔNG phụ thuộc ngưỡng → luận điểm dựa trên ZC bền,"
              " không phải may mắn trúng một giá trị K.")
    else:
        print(f"\n  ZC_mean dao động {zc_spread:.3f} theo K → phải báo cáo độ nhạy này"
              " trong bài và nêu rõ K đã chọn.")

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
