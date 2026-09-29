"""
Điểm 1 + 2: So cùng số chiều, và bảng GO với mẫu số đúng
=========================================================

ĐIỂM 1 — tách hiệu ứng "chất lượng feature" khỏi hiệu ứng "số chiều".
`F1_ZSCORE` v1 có 12 feature, v2 có 54. Random Forest gần như luôn tốt lên
khi tăng số feature (mỗi split chọn ngẫu nhiên trong tập lớn hơn → ensemble
đa dạng hơn), nên kết luận "42 đặc trưng mới thắng có ý nghĩa thống kê" đang
lẫn hai hiệu ứng. Phép kiểm dứt điểm: lấy đúng 12 feature tốt nhất từ bộ 54,
cùng model, cùng fold, so với đúng 12 feature cũ.

Việc chọn 12 feature đó PHẢI làm trong fold (chỉ từ train). Nếu chọn trên
toàn bộ dữ liệu thì chính phép kiểm này lại mắc leakage. Script chạy cả hai
cách để định lượng luôn mức thổi phồng.

ĐIỂM 2 — chốt mẫu số. Ngưỡng GO 15% trong kế hoạch là N1 so với F0 CỦA CÙNG
MỘT BỘ, không phải v2 so với v1. Tính đúng:
    v1: (28.80 − 25.12)/28.80 = 12.78%
    v2: (28.03 − 24.17)/28.03 = 13.77%
Tức 42 đặc trưng mới kéo con số GO từ 12.78% lên 13.77%, chứ không phải
"cải thiện 3.8%" như cách phát biểu sai trước đó. Mọi bảng từ nay dùng F0
cùng bộ làm mẫu số và luôn kèm dòng naive.

Usage:
    python same_dim_and_go.py
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired, run_loso
from extra_features import EXTRA_BASE_COLS
from feature_selection import (
    rank_by_per_trial_rho,
    run_loso_global_selection,
    run_loso_in_fold_selection,
)
from iqr_filter import filter_outlier_trials
from n1_features import F0_COLS, build_all_feature_sets

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
ALL_BASE = F0_COLS + EXTRA_BASE_COLS
K = 12  # bằng đúng số đại lượng của bộ cũ


def naive_rmse_loso(df, target=TARGET):
    out = []
    for subj in sorted(df["subject"].unique()):
        train = df[df["subject"] != subj]
        test = df[df["subject"] == subj]
        if len(test) < 3:
            continue
        err = test[target].values - train[target].mean()
        out.append({"test_subject": subj, "rmse": float(np.sqrt(np.mean(err**2)) * 100)})
    return pd.DataFrame(out)


def main():
    print("=" * 74)
    print("ĐIỂM 1 + 2: cùng số chiều, và mẫu số GO đúng")
    print("=" * 74)

    df = pd.read_csv(V2_CSV)
    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    _, df = build_all_feature_sets(df, cols=ALL_BASE)
    print(f"\nDữ liệu: {len(df)} reps, {df.groupby(['subject','trial']).ngroups} trials")

    naive = naive_rmse_loso(df)
    naive_rmse = naive["rmse"].mean()
    print(f"Naive baseline: {naive_rmse:.2f}%")

    # Ứng viên & nhóm đối chứng, đều ở mức _N1 để so đúng cùng biểu diễn
    cand_all = [f"{c}_N1" for c in ALL_BASE]
    old12 = [f"{c}_N1" for c in F0_COLS]
    cand_new_only = [f"{c}_N1" for c in EXTRA_BASE_COLS]

    # ── ĐIỂM 1 ─────────────────────────────────────────────────────────────
    print("\n" + "=" * 74)
    print(f"ĐIỂM 1: {K} feature vs {K} feature (cùng số chiều)")
    print("=" * 74)

    print(f"\n  [A] 12 feature CŨ (cố định, không chọn lọc → không leakage)")
    res_old = run_loso(RandomForestRegressor, old12, TARGET, df, model_kwargs=RF_KWARGS)
    print(f"      RMSE = {res_old['rmse'].mean():.2f}% ± {res_old['rmse'].std():.2f}")

    print(f"\n  [B] top-{K} từ bộ 54, chọn TRONG FOLD (đúng cách)")
    res_in, log_in = run_loso_in_fold_selection(
        RandomForestRegressor, cand_all, TARGET, df, k=K, model_kwargs=RF_KWARGS
    )
    print(f"      RMSE = {res_in['rmse'].mean():.2f}% ± {res_in['rmse'].std():.2f}")

    print(f"\n  [C] top-{K} từ bộ 54, chọn TOÀN CỤC (leaky — chỉ để đo thổi phồng)")
    res_gl, feats_gl = run_loso_global_selection(
        RandomForestRegressor, cand_all, TARGET, df, k=K, model_kwargs=RF_KWARGS
    )
    print(f"      RMSE = {res_gl['rmse'].mean():.2f}% ± {res_gl['rmse'].std():.2f}")

    print(f"\n  [D] top-{K} CHỈ từ 42 đặc trưng mới, chọn trong fold")
    res_new, log_new = run_loso_in_fold_selection(
        RandomForestRegressor, cand_new_only, TARGET, df, k=K, model_kwargs=RF_KWARGS
    )
    print(f"      RMSE = {res_new['rmse'].mean():.2f}% ± {res_new['rmse'].std():.2f}")

    inflation = res_in["rmse"].mean() - res_gl["rmse"].mean()
    print(f"\n  Mức thổi phồng do chọn feature ngoài vòng CV: {inflation:+.2f}pp")
    print(f"    (C leaky = {res_gl['rmse'].mean():.2f}% vs B đúng = {res_in['rmse'].mean():.2f}%)")

    print("\n  --- Kiểm định ghép cặp ---")
    cmp_b = compare_paired(res_old, res_in, "old-12", "new-top12-infold")
    cmp_d = compare_paired(res_old, res_new, "old-12", "newonly-top12")

    print("\n  --- KẾT LUẬN ĐIỂM 1 ---")
    delta = res_old["rmse"].mean() - res_in["rmse"].mean()
    if cmp_b["significant"] and delta > 0:
        print(f"  Top-12 từ bộ 54 THẮNG 12 feature cũ {delta:.2f}pp (p={cmp_b['p_value']:.4f})")
        print("  -> Ở CÙNG số chiều, kết luận 'đặc trưng mới tốt hơn' vẫn đứng vững.")
    elif not cmp_b["significant"]:
        print(f"  HOÀ (delta={delta:+.2f}pp, p={cmp_b['p_value']:.4f}).")
        print("  -> Phần lớn cải thiện trước đó là do SỐ CHIỀU, không phải chất lượng feature.")
    else:
        print(f"  Top-12 mới KÉM hơn 12 cũ {-delta:.2f}pp (p={cmp_b['p_value']:.4f}).")

    # Độ ổn định của lựa chọn qua 13 fold — feature nào đáng nạp vào firmware
    print(f"\n  --- Độ ổn định lựa chọn qua {res_in['test_subject'].nunique()} fold ---")
    print(log_in.head(18).to_string(index=False))
    log_in.to_csv(os.path.join(RESULTS_DIR, "selection_stability_top12.csv"), index=False)

    n_all_folds = int((log_in["n_folds_selected"] == res_in["test_subject"].nunique()).sum())
    print(f"\n  {n_all_folds} feature được chọn ở MỌI fold → ổn định, ưu tiên cho firmware")

    # ── ĐIỂM 2 ─────────────────────────────────────────────────────────────
    print("\n" + "=" * 74)
    print("ĐIỂM 2: bảng GO với mẫu số đúng (F0 cùng bộ)")
    print("=" * 74)

    a1_v1 = pd.read_csv(os.path.join(RESULTS_DIR, "ablation_A1.csv")).set_index("config")
    a1_v2 = pd.read_csv(os.path.join(RESULTS_DIR, "ablation_A1_v2.csv")).set_index("feature_set")

    rows = []
    for label, tbl in [("v1 (12 đại lượng)", a1_v1), ("v2 (54 đại lượng)", a1_v2)]:
        f0 = tbl.loc["F0", "rmse_mean"]
        best_cfg = tbl["rmse_mean"].idxmin()
        best = tbl.loc[best_cfg, "rmse_mean"]
        rows.append(
            {
                "bo": label,
                "naive": round(naive_rmse, 2),
                "F0": round(f0, 2),
                "best_config": best_cfg,
                "best_rmse": round(best, 2),
                "GO_vs_F0_cung_bo_pct": round((f0 - best) / f0 * 100, 2),
                "tot_hon_naive_pct": round((naive_rmse - best) / naive_rmse * 100, 2),
            }
        )

    go = pd.DataFrame(rows)
    go.to_csv(os.path.join(RESULTS_DIR, "go_table_canonical.csv"), index=False)
    print()
    print(go.to_string(index=False))

    print("\n  Quy ước chốt một lần:")
    print("    - Mẫu số của mọi con số cải thiện = F0 CỦA CÙNG BỘ feature.")
    print("    - Mọi bảng kèm dòng naive.")
    print(f"    - GO: v1 = {go.iloc[0]['GO_vs_F0_cung_bo_pct']:.2f}%  ->  "
          f"v2 = {go.iloc[1]['GO_vs_F0_cung_bo_pct']:.2f}%  (ngưỡng 15%)")

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
