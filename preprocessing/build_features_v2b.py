"""
per_cycle_features_v2b.csv — ngưỡng ZC/SSC/WAMP tính từ 3 rep baseline
======================================================================
v2 dùng `compute_trial_thresholds` (σ của TOÀN trial) làm ngưỡng chống nhiễu
cho ZC, SSC, WAMP. σ_trial gồm cả rep chưa xảy ra lúc suy luận, và vì biên độ
tăng khi mỏi nên nó mang thông tin về N_total — nghi vấn là kênh rò rỉ. ZC/SSC
chiếm 4/8 nhóm ổn định của G12.

v2b = v2 với ĐÚNG 9 cột {ZC, SSC, WAMP} × {max, min, mean} trích lại bằng
`compute_baseline_thresholds` (σ của 3 rep segment đầu). 33 cột đặc trưng mới
còn lại không phụ thuộc ngưỡng, và mọi cột khác, giữ nguyên từ v2.

v2 ĐÓNG BĂNG, không ghi đè.

Kiểm tra (script dừng nếu fail):
  1. rep_idx mỗi (subject, trial) khớp tuyệt đối với v2.
  2. 33 cột không phụ thuộc ngưỡng trích lại khớp v2 BIT-IDENTICAL — chứng
     minh pipeline (kênh cơ, bandpass, phân đoạn, chia 3 phần) tái lập v2, nên
     khác biệt ở 9 cột chỉ có thể đến từ ngưỡng.
  3. Trích bằng ngưỡng CŨ trên một trial mỗi subject tái lập 9 cột v2
     bit-identical — chứng minh đường gọi ngưỡng không lệch.
  4. Số hàng v2b == v2; mọi cột ngoài 9 cột bit-identical với v2.

Chẩn đoán kèm theo: σ_trial/σ_baseline theo trial và Spearman của nó với
N_total — đo trực tiếp kênh nghi vấn.

Output: data/processed/per_cycle_features_v2b.csv
        data/results/threshold_sigma_v2b.csv

Usage:
    python build_features_v2b.py
"""

import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import signal
from scipy.stats import spearmanr

from build_features_v2 import (BANDPASS, BUTTER_ORDER, EMG_DIR, EMG_INDEX, PRIME_MOVER,
                               SAMPLE_FREQ, SUBJECTS, TIME_INDEX, TRIAL_TO_MUSCLE, V2_CSV)
from extra_features import (EXTRA_BASE_COLS, MERGE_KEYS, compute_baseline_thresholds,
                            compute_trial_thresholds, extract_extra_per_rep)
from rep_segmentation import segment_reps

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
SIGMA_CSV = os.path.join(BASE, "data", "results", "threshold_sigma_v2b.csv")

THR_COLS = [f"{n}_{s}" for n in ("ZC", "SSC", "WAMP") for s in ("max", "min", "mean")]
FREE_COLS = [c for c in EXTRA_BASE_COLS if c not in THR_COLS]


def main():
    assert len(THR_COLS) == 9 and len(FREE_COLS) == 33, (len(THR_COLS), len(FREE_COLS))
    # round_trip BẮT BUỘC: parser mặc định của pandas lệch ~1 ulp so với chuỗi
    # trong file, đủ để mọi phép so bit-identical fail dù pipeline tái lập đúng
    # (đã chẩn đoán: trích lại khớp v2 tuyệt đối khi đọc round_trip).
    v2 = pd.read_csv(V2_CSV, float_precision="round_trip")
    print(f"v2: {v2.shape[0]} hàng × {v2.shape[1]} cột")
    b, a = signal.butter(BUTTER_ORDER, BANDPASS, btype="bandpass", fs=SAMPLE_FREQ)

    frames, sig_rows, mismatches, old_check = [], [], [], []
    for subj in SUBJECTS:
        subj_dir = os.path.join(EMG_DIR, f"subject_{subj}")
        files = sorted([f for f in os.listdir(subj_dir) if f.endswith(".csv")],
                       key=lambda x: int(re.findall(r"\d+", x)[-1]))
        checked_old = False
        for fname in files:
            trial = int(re.findall(r"\d+", fname)[0])
            if TRIAL_TO_MUSCLE.get(trial) is None:
                continue
            idx = PRIME_MOVER[trial]
            raw = pd.read_csv(os.path.join(subj_dir, fname)).values
            raw_time = raw[:, TIME_INDEX[idx]].astype(float)
            filtered = signal.filtfilt(b, a, np.nan_to_num(
                raw[:, EMG_INDEX[idx]].astype(float), nan=0.0))
            segments, _, _, _ = segment_reps(filtered, raw_time, SAMPLE_FREQ)
            if len(segments) < 3:
                continue

            thr_old = compute_trial_thresholds(filtered)
            thr_new = compute_baseline_thresholds(filtered, segments, baseline_n=3)
            ex = extract_extra_per_rep(filtered, raw_time, SAMPLE_FREQ, segments,
                                       subject=subj, trial=trial, thresholds=thr_new)
            if ex.empty:
                continue
            frames.append(ex)

            v2_reps = set(v2[(v2.subject == subj) & (v2.trial == trial)]["rep_idx"].astype(int))
            if v2_reps and v2_reps != set(ex["rep_idx"].astype(int)):
                mismatches.append((subj, trial))

            sigma_trial = float(np.std(filtered))
            n_total = v2.loc[(v2.subject == subj) & (v2.trial == trial), "N_total"]
            sig_rows.append({"subject": subj, "trial": trial,
                             "muscle": TRIAL_TO_MUSCLE[trial],
                             "N_total": int(n_total.iloc[0]) if len(n_total) else np.nan,
                             "sigma_trial": sigma_trial, "sigma_baseline": thr_new["sigma"],
                             "ratio_trial_over_baseline": sigma_trial / thr_new["sigma"]})

            if not checked_old:
                ex_old = extract_extra_per_rep(filtered, raw_time, SAMPLE_FREQ, segments,
                                               subject=subj, trial=trial,
                                               thresholds=thr_old)
                ref = v2[(v2.subject == subj) & (v2.trial == trial)]
                m = ref[MERGE_KEYS + THR_COLS].merge(ex_old[MERGE_KEYS + THR_COLS],
                                                     on=MERGE_KEYS, suffixes=("_v2", "_old"))
                same = all(np.array_equal(m[f"{c}_v2"].values, m[f"{c}_old"].values,
                                          equal_nan=True) for c in THR_COLS)
                old_check.append((subj, trial, len(m), len(ref), same))
                checked_old = True
        print(f"  subject_{subj}: xong")

    extra = pd.concat(frames, ignore_index=True)

    # ── Kiểm tra 1 ────────────────────────────────────────────────────────
    assert not mismatches, f"rep_idx lệch v2 ở {mismatches[:10]}"
    print("\nKiểm tra 1 OK — rep_idx khớp v2 ở mọi trial")

    # ── Kiểm tra 3 ────────────────────────────────────────────────────────
    bad = [c for c in old_check if not (c[4] and c[2] == c[3])]
    assert not bad, f"ngưỡng cũ không tái lập v2: {bad}"
    print(f"Kiểm tra 3 OK — ngưỡng cũ tái lập 9 cột v2 bit-identical trên "
          f"{len(old_check)} trial ({sum(c[2] for c in old_check)} rep)")

    # ── Ghép ──────────────────────────────────────────────────────────────
    v2b = v2.drop(columns=THR_COLS).merge(extra[MERGE_KEYS + THR_COLS],
                                          on=MERGE_KEYS, how="left")
    v2b = v2b[v2.columns]
    new_free = v2[MERGE_KEYS].merge(extra[MERGE_KEYS + FREE_COLS], on=MERGE_KEYS, how="left")

    # ── Kiểm tra 4 ────────────────────────────────────────────────────────
    assert len(v2b) == len(v2), (len(v2b), len(v2))
    assert (v2b[MERGE_KEYS].values == v2[MERGE_KEYS].values).all(), "thứ tự hàng lệch"
    others = [c for c in v2.columns if c not in THR_COLS]
    pd.testing.assert_frame_equal(v2[others], v2b[others], check_exact=True)
    print(f"Kiểm tra 4 OK — {len(v2b)} hàng, {len(others)} cột ngoài 9 cột ngưỡng "
          f"bit-identical với v2")

    # ── Kiểm tra 2 ────────────────────────────────────────────────────────
    for c in FREE_COLS:
        assert np.array_equal(v2[c].values, new_free[c].values, equal_nan=True), \
            f"cột {c} trích lại không khớp v2"
    print(f"Kiểm tra 2 OK — {len(FREE_COLS)} cột không phụ thuộc ngưỡng trích lại "
          f"bit-identical với v2")

    # ── Mức thay đổi ở 9 cột ──────────────────────────────────────────────
    print("\n--- 9 cột ngưỡng: v2 → v2b ---")
    for c in THR_COLS:
        d = (v2b[c] - v2[c]).abs()
        r = np.corrcoef(v2[c].fillna(0), v2b[c].fillna(0))[0, 1]
        print(f"  {c:10s} đổi ở {(d > 0).mean()*100:5.1f}% hàng | "
              f"trung vị |Δ| = {d.median():8.3f} | Pearson v2↔v2b = {r:.4f}")

    # ── Chẩn đoán kênh nghi vấn ───────────────────────────────────────────
    sig = pd.DataFrame(sig_rows)
    rho, p = spearmanr(sig["ratio_trial_over_baseline"], sig["N_total"], nan_policy="omit")
    print(f"\n--- σ_trial / σ_baseline trên {len(sig)} trial ---")
    print(sig["ratio_trial_over_baseline"].describe().round(3).to_string())
    print(f"  Spearman(σ_trial/σ_baseline, N_total) = {rho:+.3f}, p = {p:.4f}")
    print("  (mô tả, không kiểm định trong họ — gộp mọi cơ, trial không độc lập "
          "trong subject)")

    v2b.to_csv(V2B_CSV, index=False)
    sig.to_csv(SIGMA_CSV, index=False)

    # ── Kiểm tra 5: sau khi ghi, đọc lại bằng CẢ HAI parser ────────────────
    # Script phân tích đọc bằng parser mặc định; chuỗi float ghi ra có thể khác
    # chuỗi gốc (cùng giá trị double) nên phải kiểm lại ở đúng chế độ đọc đó.
    for mode in ("round_trip", None):
        a_ = pd.read_csv(V2_CSV, float_precision=mode)
        b_ = pd.read_csv(V2B_CSV, float_precision=mode)
        assert a_.shape == b_.shape, (mode, a_.shape, b_.shape)
        pd.testing.assert_frame_equal(a_[others], b_[others], check_exact=True)
        n_diff9 = sum(not np.array_equal(a_[c].values, b_[c].values, equal_nan=True)
                      for c in THR_COLS)
        print(f"Kiểm tra 5 OK — đọc lại ({mode or 'mặc định'}): {len(others)} cột "
              f"ngoài ngưỡng bit-identical; {n_diff9}/9 cột ngưỡng khác v2")
    print(f"\nĐã ghi → {V2B_CSV}\n       → {SIGMA_CSV}\nv2 giữ nguyên tại {V2_CSV}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
