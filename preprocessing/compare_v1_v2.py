"""
Bước 6: 42 đặc trưng mới thực sự đóng góp bao nhiêu?
=====================================================
Đối chiếu bộ 12 đại lượng (v1) với bộ 54 đại lượng (v2) ở CÙNG một cấu hình
chuẩn hoá, cộng naive baseline.

Vì sao phải chạy lại cả hai thay vì đọc `ablation_A1.csv`: file đó chỉ lưu
tổng hợp (mean ± std), không có kết quả từng fold, nên không làm được kiểm
định ghép cặp. Chạy cả hai trên cùng một DataFrame vừa cho per-fold vừa loại
bỏ mọi khác biệt do dữ liệu, để phần chênh lệch còn lại đúng là do feature.

Naive baseline (đoán = mean FCF của tập train) là mốc bắt buộc: FCF phân bố
xấp xỉ đều trên [0,1] nên naive đã cho RMSE ~29%. Nếu một cấu hình không bỏ
xa mốc này thì nó chưa học được gì đáng kể, bất kể Wilcoxon nói gì về việc
nó hơn cấu hình khác.

Usage:
    python compare_v1_v2.py
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired, run_loso, summary
from extra_features import EXTRA_BASE_COLS
from iqr_filter import filter_outlier_trials
from n1_features import F0_COLS, build_all_feature_sets

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
ALL_BASE = F0_COLS + EXTRA_BASE_COLS


def naive_baseline_loso(df, target=TARGET):
    """Đoán = mean(train) cho mọi test case, tính riêng từng fold LOSO."""
    rows = []
    for subj in sorted(df["subject"].unique()):
        train = df[df["subject"] != subj]
        test = df[df["subject"] == subj]
        if len(test) < 3:
            continue
        pred = train[target].mean()
        err = test[target].values - pred
        rows.append(
            {
                "test_subject": subj,
                "rmse": float(np.sqrt(np.mean(err**2)) * 100),
                "mae": float(np.mean(np.abs(err)) * 100),
                "r2": 0.0,
                "n_test": len(test),
            }
        )
    return pd.DataFrame(rows)


def main():
    print("=" * 72)
    print("BƯỚC 6: Đóng góp thực của 42 đặc trưng mới")
    print("=" * 72)

    df = pd.read_csv(V2_CSV)
    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    print(f"\nDữ liệu: {len(df)} reps, "
          f"{df.groupby(['subject', 'trial']).ngroups} trials, "
          f"{df['subject'].nunique()} subjects")

    # Hai bộ feature trên CÙNG df
    sets_v1, df = build_all_feature_sets(df, cols=F0_COLS)
    sets_v2, df = build_all_feature_sets(df, cols=ALL_BASE)

    configs = ["F0", "F1_ZSCORE", "F1_ZSCORE_SLOPE", "F1_FULL", "F1_FULL_SLOPE"]

    # ── Naive ──────────────────────────────────────────────────────────────
    naive = naive_baseline_loso(df)
    naive_rmse = naive["rmse"].mean()
    print(f"\nNaive baseline (mean train FCF): RMSE = {naive_rmse:.2f}%")

    # ── Chạy từng cấu hình cho cả hai bộ ───────────────────────────────────
    print(f"\n{'cấu hình':18s}{'v1 (12 gốc)':>22s}{'v2 (54 gốc)':>22s}{'delta':>9s}")
    print("-" * 72)

    res_v1, res_v2, rows = {}, {}, []
    for cfg in configs:
        cols1 = [c for c in sets_v1[cfg] if c in df.columns]
        cols2 = [c for c in sets_v2[cfg] if c in df.columns]

        r1 = run_loso(RandomForestRegressor, cols1, TARGET, df, model_kwargs=RF_KWARGS)
        r2 = run_loso(RandomForestRegressor, cols2, TARGET, df, model_kwargs=RF_KWARGS)
        res_v1[cfg], res_v2[cfg] = r1, r2

        m1, m2 = r1["rmse"].mean(), r2["rmse"].mean()
        print(f"{cfg:18s}{m1:>14.2f}% ({len(cols1):3d}f){m2:>14.2f}% ({len(cols2):3d}f)"
              f"{m2 - m1:>+8.2f}pp")
        rows.append(
            {
                "config": cfg,
                "v1_rmse": m1, "v1_nfeat": len(cols1),
                "v2_rmse": m2, "v2_nfeat": len(cols2),
                "delta_pp": m2 - m1,
                "rel_improvement_pct": (m1 - m2) / m1 * 100,
            }
        )

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS_DIR, "compare_v1_v2.csv"), index=False)

    # ── Kiểm định ghép cặp v1 vs v2 ────────────────────────────────────────
    print("\n--- Wilcoxon ghép cặp theo subject: v2 có hơn v1 không? ---")
    for cfg in configs:
        compare_paired(res_v1[cfg], res_v2[cfg], f"{cfg}-v1", f"{cfg}-v2")

    # ── So với naive ───────────────────────────────────────────────────────
    print("\n--- So với naive baseline ---")
    for cfg in configs:
        m2 = res_v2[cfg]["rmse"].mean()
        gain = (naive_rmse - m2) / naive_rmse * 100
        print(f"  {cfg + '-v2':22s} RMSE={m2:6.2f}%  tốt hơn naive {gain:5.1f}%")

    # ── Kết luận ───────────────────────────────────────────────────────────
    best_v1 = min(res_v1, key=lambda c: res_v1[c]["rmse"].mean())
    best_v2 = min(res_v2, key=lambda c: res_v2[c]["rmse"].mean())
    b1, b2 = res_v1[best_v1]["rmse"].mean(), res_v2[best_v2]["rmse"].mean()
    rel = (b1 - b2) / b1 * 100

    print("\n" + "=" * 72)
    print("KẾT LUẬN")
    print("=" * 72)
    print(f"  Tốt nhất v1: {best_v1} = {b1:.2f}% "
          f"({len([c for c in sets_v1[best_v1] if c in df.columns])} feat)")
    print(f"  Tốt nhất v2: {best_v2} = {b2:.2f}% "
          f"({len([c for c in sets_v2[best_v2] if c in df.columns])} feat)")
    print(f"  Cải thiện tương đối: {rel:.1f}%")
    print(f"  Ngưỡng GO (>=15%): {'GO' if rel >= 15 else 'CHUA DAT'}")
    # Khoá đúng là "significant"; dùng "sig" sẽ luôn ra False và in ra kết
    # luận trái ngược với chính dòng Wilcoxon ngay phía trên.
    cmp = compare_paired(res_v1[best_v1], res_v2[best_v2], f"{best_v1}-v1", f"{best_v2}-v2")
    if cmp and cmp["significant"]:
        print("  42 đặc trưng mới giúp CÓ Ý NGHĨA THỐNG KÊ, nhưng hiệu ứng nhỏ"
              f" ({b1 - b2:.2f}pp) và tốn {len([c for c in sets_v2[best_v2] if c in df.columns])}"
              f" feature so với {len([c for c in sets_v1[best_v1] if c in df.columns])}.")
    else:
        print("  Chênh lệch KHÔNG có ý nghĩa thống kê — chưa kết luận được"
              " 42 đặc trưng mới giúp cho cấu hình tốt nhất.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
