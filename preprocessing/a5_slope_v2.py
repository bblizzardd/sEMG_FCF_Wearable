"""
Điểm 6: Rolling slope có còn cần thiết trên bộ 54 đại lượng?
=============================================================
Quyết định chọn slope7 ở WP1 được đưa ra trên bộ 12 feature. Trên bộ mở rộng,
đóng góp của slope đã co từ 0.72pp xuống 0.28pp và bootstrap CI của F1_FULL
với F1_FULL_SLOPE chồng lấn gần hoàn toàn — dấu hiệu slope đã dư thừa.

Điều này quan trọng cho nhúng chứ không chỉ cho độ chính xác: rolling slope
cửa sổ 7 rep buộc firmware phải đệm 7 rep TRƯỚC KHI có đặc trưng đầu tiên.
Đó chính là lý do duy nhất slope9/slope11 bị loại ở WP1. Nếu bỏ được slope
thì bỏ luôn cả yêu cầu đệm — tức có dự đoán ngay từ rep thứ 4 (chỉ cần 3 rep
baseline cho N1) thay vì rep thứ 7.

Hai cấu hình được kiểm:
  (A) toàn bộ 54 đại lượng _N1 — để so trực tiếp với A5 của WP1
  (B) LÕI 11 FEATURE ỔN ĐỊNH (chọn ở cả 13 fold) — đây mới là bộ thực sự
      sẽ nạp vào ESP32, nên câu trả lời ở (B) mới là câu quyết định

Output: data/results/ablation_A5_v2.csv

Usage:
    python a5_slope_v2.py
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
from n1_features import F0_COLS, apply_N1_zscore, apply_rolling_slope
from stats_utils import bootstrap_ci_table

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
ALL_BASE = F0_COLS + EXTRA_BASE_COLS
WINDOWS = [None, 3, 5, 7, 9, 11]

# Lõi ổn định từ selection_stability_top12.csv (chọn ở cả 13/13 fold)
STABLE_CORE = [
    "ZC_mean_N1", "ZC_max_N1", "ZC_min_N1",
    "SSC_mean_N1", "SSC_max_N1", "SSC_min_N1",
    "MNF_mean_N1", "MNF_max_N1", "MNF_min_N1",
    "MDF_mean_N1", "SpecEnt_mean_N1",
]


def run_block(df, base_cols, label, verbose=True):
    print("\n" + "=" * 70)
    print(f"{label}  ({len(base_cols)} feature nền)")
    print("=" * 70)

    results, rows = {}, []
    for w in WINDOWS:
        if w is None:
            cols, name = list(base_cols), "no-slope"
        else:
            slope_col = f"MNF_mean_N1_slope{w}"
            if slope_col not in df.columns:
                df = apply_rolling_slope(df, feature_col="MNF_mean_N1", window=w)
            cols, name = list(base_cols) + [slope_col], f"slope{w}"

        cols = [c for c in cols if c in df.columns]
        res = run_loso(RandomForestRegressor, cols, TARGET, df, model_kwargs=RF_KWARGS)
        results[name] = res
        s = summary(res)
        s.update({"config": name, "window": w or 0, "n_features": len(cols),
                  "feature_base": label})
        rows.append(s)
        if verbose:
            print(f"  {name:10s} {len(cols):3d} feat  "
                  f"RMSE = {s['rmse_mean']:6.2f}% ± {s['rmse_std']:.2f}")

    print("\n  Wilcoxon so với no-slope:")
    for name, res in results.items():
        if name != "no-slope":
            compare_paired(results["no-slope"], res, "no-slope", name)

    print("\n  Bootstrap CI:")
    try:
        print(bootstrap_ci_table(results, metric="rmse").to_string(index=False))
    except Exception as err:
        print(f"    (bỏ qua: {err})")

    # Slope có đáng giữ không?
    base_rmse = results["no-slope"]["rmse"].mean()
    best_slope = min((n for n in results if n != "no-slope"),
                     key=lambda n: results[n]["rmse"].mean())
    best_rmse = results[best_slope]["rmse"].mean()
    cmp = compare_paired(results["no-slope"], results[best_slope],
                         "no-slope", f"best={best_slope}")
    print(f"\n  Tốt nhất có slope: {best_slope} = {best_rmse:.2f}% "
          f"(no-slope = {base_rmse:.2f}%, lợi {base_rmse - best_rmse:+.2f}pp)")
    if not cmp["significant"]:
        print("  -> SLOPE KHÔNG còn đóng góp có ý nghĩa. Bỏ được slope nghĩa là bỏ")
        print(f"     luôn yêu cầu đệm {best_slope.replace('slope','')} rep trước dự đoán đầu tiên.")
    else:
        print(f"  -> Slope VẪN đóng góp có ý nghĩa (p={cmp['p_value']:.4f}); phải giữ"
              f" và chịu chi phí đệm.")

    return pd.DataFrame(rows), results


def main():
    print("=" * 70)
    print("ĐIỂM 6: A5 — rolling slope trên bộ v2")
    print("=" * 70)

    df = pd.read_csv(V2_CSV)
    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    need = [c for c in ALL_BASE if f"{c}_N1" not in df.columns]
    if need:
        df = apply_N1_zscore(df, cols=need, baseline_n=3, report=False)
    print(f"\nDữ liệu: {len(df)} reps, {df.groupby(['subject','trial']).ngroups} trials")

    all54 = [f"{c}_N1" for c in ALL_BASE]
    missing_core = [c for c in STABLE_CORE if c not in df.columns]
    if missing_core:
        raise SystemExit(f"Thiếu cột lõi ổn định: {missing_core}")

    rows_a, _ = run_block(df, all54, "(A) Toàn bộ 54 đại lượng _N1")
    rows_b, _ = run_block(df, STABLE_CORE, "(B) LÕI 11 FEATURE ỔN ĐỊNH (bộ sẽ nhúng)")

    out = pd.concat([rows_a, rows_b], ignore_index=True)
    out.to_csv(os.path.join(RESULTS_DIR, "ablation_A5_v2.csv"), index=False)
    print(f"\nĐã ghi → {os.path.join(RESULTS_DIR, 'ablation_A5_v2.csv')}")

    # So lõi 11 feature với bộ 54 đầy đủ — giá phải trả khi rút gọn cho nhúng
    print("\n" + "=" * 70)
    print("Giá phải trả khi rút từ 54 xuống lõi 11 feature")
    print("=" * 70)
    a_best = rows_a["rmse_mean"].min()
    b_best = rows_b["rmse_mean"].min()
    print(f"  Tốt nhất (A) 54 đại lượng : {a_best:.2f}%")
    print(f"  Tốt nhất (B) lõi 11       : {b_best:.2f}%")
    print(f"  Chênh lệch                : {b_best - a_best:+.2f}pp "
          f"với 1/5 số đặc trưng nền")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
