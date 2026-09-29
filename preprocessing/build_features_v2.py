"""
Batch trích xuất đặc trưng bổ sung (mục 5.3) → per_cycle_features_v2.csv
========================================================================
Chạy toàn bộ 13 subject, tính 42 cột đặc trưng mới, rồi merge how='left'
lên `per_cycle_features.csv` (v1).

KHÔNG BAO GIỜ ghi đè v1. Toàn bộ kết quả WP1 — mốc GO 16.8%, ablation
A1–A8, bảng bootstrap CI — đều neo vào v1; ghi đè sẽ làm mọi con số đã
báo cáo không còn tái lập và không thể tách biệt đâu là tác động của đặc
trưng mới, đâu là do dữ liệu bên dưới bị đổi.

Ba kiểm tra bắt buộc trước khi ghi file (script dừng nếu có cái nào fail):
  1. Số hàng v2 == số hàng v1 (merge left không được làm mất/nhân hàng).
  2. 12 cột đặc trưng cũ giữ nguyên BIT-IDENTICAL, không lệch một giá trị.
  3. Tập rep_idx mỗi (subject, trial) khớp tuyệt đối với v1 — đây là phép
     kiểm gián tiếp nhưng mạnh cho get_prime_mover + bandpass +
     segment_reps: nếu đọc sai kênh cơ hoặc tham số phân đoạn lệch thì số
     rep phát hiện được sẽ khác ngay.

Usage:
    python build_features_v2.py
"""

import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import signal

from extra_features import (
    EXTRA_BASE_COLS,
    compute_trial_thresholds,
    extract_extra_per_rep,
    merge_extra_features,
)
from n1_features import F0_COLS
from rep_segmentation import segment_reps

# ── Cấu hình dataset (khớp notebook cell 3) ─────────────────────────────────
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMG_DIR = os.path.join(BASE, "dataset", "sEMG_data")
V1_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features.csv")
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")

EMG_INDEX = [1, 3, 5, 7]
TIME_INDEX = [0, 2, 4, 6]
SAMPLE_FREQ = 1259  # Hz
BANDPASS = [20, 450]
BUTTER_ORDER = 4
SUBJECTS = range(1, 14)

# Các hằng số mô tả dữ liệu, trùng với notebook cell 2
PRIME_MOVER = {1: 1, 2: 0, 3: 3, 4: 2, 5: 0, 6: 1, 7: 2, 8: 3, 9: 1, 10: 0, 11: 3, 12: 2}

TRIAL_TO_MUSCLE = {
    1: "R DELTOID ANTERIOR",
    2: "L DELTOID ANTERIOR",
    3: "R DELTOID POSTERIOR",
    4: "L DELTOID POSTERIOR",
    5: "R BICEPS BRACHII",
    6: "L BICEPS BRACHII",
    7: "R DELTOID MEDIUS",
    8: "L DELTOID MEDIUS",
    9: "R DELTOID ANTERIOR C",
    10: "L DELTOID ANTERIOR C",
    11: "R DELTOID POSTERIOR C",
    12: "L DELTOID POSTERIOR C",
}


def run_batch():
    print("=" * 68)
    print("BATCH: đặc trưng bổ sung mục 5.3 → per_cycle_features_v2.csv")
    print("=" * 68)

    v1 = pd.read_csv(V1_CSV)
    print(f"\nv1: {len(v1)} reps × {len(v1.columns)} cột")

    b, a = signal.butter(BUTTER_ORDER, BANDPASS, btype="bandpass", fs=SAMPLE_FREQ)

    extra_frames = []
    mismatches = []
    n_trials = 0

    for subj in SUBJECTS:
        subj_dir = os.path.join(EMG_DIR, f"subject_{subj}")
        if not os.path.exists(subj_dir):
            print(f"  subject_{subj}: thư mục không tồn tại, bỏ qua")
            continue

        files = sorted(
            [f for f in os.listdir(subj_dir) if f.endswith(".csv")],
            key=lambda x: int(re.findall(r"\d+", x)[-1]),
        )

        n_subj_reps = 0
        for fname in files:
            trial = int(re.findall(r"\d+", fname)[0])
            if TRIAL_TO_MUSCLE.get(trial) is None:
                continue

            idx = PRIME_MOVER[trial]
            raw = pd.read_csv(os.path.join(subj_dir, fname)).values
            raw_time = raw[:, TIME_INDEX[idx]].astype(float)
            raw_emg = raw[:, EMG_INDEX[idx]].astype(float)

            filtered = signal.filtfilt(b, a, np.nan_to_num(raw_emg, nan=0.0))
            segments, _, _, _ = segment_reps(filtered, raw_time, SAMPLE_FREQ)
            if len(segments) < 3:
                continue

            thresholds = compute_trial_thresholds(filtered)
            ex = extract_extra_per_rep(
                filtered,
                raw_time,
                SAMPLE_FREQ,
                segments,
                subject=subj,
                trial=trial,
                thresholds=thresholds,
            )
            if ex.empty:
                continue

            extra_frames.append(ex)
            n_trials += 1
            n_subj_reps += len(ex)

            # Kiểm tra 3: rep_idx phải khớp tuyệt đối với v1
            v1_reps = set(
                v1[(v1["subject"] == subj) & (v1["trial"] == trial)]["rep_idx"].astype(int)
            )
            new_reps = set(ex["rep_idx"].astype(int))
            if v1_reps and v1_reps != new_reps:
                mismatches.append(
                    (subj, trial, len(v1_reps), len(new_reps),
                     sorted(v1_reps - new_reps)[:5], sorted(new_reps - v1_reps)[:5])
                )

        print(f"  subject_{subj}: {n_subj_reps} reps")

    extra = pd.concat(extra_frames, ignore_index=True)
    print(f"\nĐã xử lý {n_trials} trials → {len(extra)} reps × {len(extra.columns)} cột")

    # ── Kiểm tra 3 ─────────────────────────────────────────────────────────
    print("\n--- Kiểm tra 3: rep_idx khớp v1 ---")
    if mismatches:
        print(f"  LỆCH ở {len(mismatches)} trial:")
        for subj, trial, n_v1, n_new, only_v1, only_new in mismatches[:10]:
            print(f"    S{subj}T{trial}: v1={n_v1} reps, mới={n_new} reps | "
                  f"chỉ v1={only_v1} | chỉ mới={only_new}")
        print("\n  DỪNG: segment_reps hoặc get_prime_mover đã lệch khỏi notebook.")
        return 1
    print("  OK — mọi trial khớp tuyệt đối")

    # ── Merge ──────────────────────────────────────────────────────────────
    print("\n--- Merge how='left' lên v1 ---")
    v2 = merge_extra_features(v1, extra, how="left")

    # ── Kiểm tra 1 ─────────────────────────────────────────────────────────
    print("\n--- Kiểm tra 1: số hàng không đổi ---")
    if len(v2) != len(v1):
        print(f"  DỪNG: {len(v1)} → {len(v2)} hàng")
        return 1
    print(f"  OK — {len(v2)} hàng")

    # ── Kiểm tra 2 ─────────────────────────────────────────────────────────
    print("\n--- Kiểm tra 2: 12 cột cũ bit-identical ---")
    old_cols = [c for c in F0_COLS if c in v1.columns]
    try:
        pd.testing.assert_frame_equal(
            v1[old_cols], v2[old_cols], check_exact=True, check_dtype=True
        )
    except AssertionError as err:
        print(f"  DỪNG: cột cũ đã bị thay đổi\n{err}")
        return 1
    print(f"  OK — {len(old_cols)} cột cũ nguyên vẹn")

    # ── Độ phủ ─────────────────────────────────────────────────────────────
    present = [c for c in EXTRA_BASE_COLS if c in v2.columns]
    n_gap = int(v2[present].isna().all(axis=1).sum())
    print(f"\n--- Độ phủ đặc trưng mới ---")
    print(f"  {len(present)}/{len(EXTRA_BASE_COLS)} cột, "
          f"{n_gap} hàng ({n_gap / len(v2) * 100:.2f}%) không có đặc trưng mới")
    if n_gap:
        gap_rows = v2[v2[present].isna().all(axis=1)]
        print("  Phân bố theo (subject, trial):")
        for (s, t), cnt in gap_rows.groupby(["subject", "trial"]).size().items():
            print(f"    S{s}T{t}: {cnt} reps")

    # ── Ghi ────────────────────────────────────────────────────────────────
    v2.to_csv(V2_CSV, index=False)
    print(f"\nĐã ghi → {V2_CSV}")
    print(f"  {len(v2)} reps × {len(v2.columns)} cột "
          f"(v1 có {len(v1.columns)} cột, thêm {len(v2.columns) - len(v1.columns)})")
    print(f"  v1 giữ nguyên tại {V1_CSV}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(run_batch())
