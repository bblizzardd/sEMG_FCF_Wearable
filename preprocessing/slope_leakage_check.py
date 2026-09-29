"""
Rolling slope tốt lên theo cửa sổ là thật, hay là rò rỉ rep_idx?
================================================================
A5 trên v2 cho RMSE giảm ĐƠN ĐIỆU theo cửa sổ slope (no-slope 26.50% →
slope11 24.79% trên lõi 11 feature), không bão hoà. Mẫu hình đơn điệu không
bão hoà như vậy đáng nghi, vì `apply_rolling_slope` dùng `min_periods=2`:

    out.groupby([...])[col].transform(
        lambda x: x.rolling(window, min_periods=2).apply(slope_fn))

nên w−1 rep ĐẦU của mỗi trial có cửa sổ KHUYẾT, và số rep bị ảnh hưởng tăng
theo w (2 rep với slope3, 10 rep với slope11). Slope tính từ ít điểm hơn có
phương sai khác hẳn, nên "độ kỳ dị" của giá trị slope mã hoá ngầm thông tin
"đây là rep đầu trial" — tức mã hoá ngầm rep_idx, mà FCF = rep_idx / N_total.
Đây đúng họ với lỗi `elapsed_time_s` / `rep_idx_so_far` đã bị loại khỏi
notebook vì leakage.

BA NHÁNH ĐƯỢC SO:
  (1) min_periods=2        — đúng cách hiện tại
  (2) min_periods=window   — chỉ giữ cửa sổ ĐẦY, rep đầu nhận 0
  (3) CONTROL: slope tính trên MNF đã XÁO TRỘN TRONG TRIAL
      Xáo trộn phá huỷ xu hướng sinh lý nhưng GIỮ NGUYÊN cấu trúc cửa sổ
      khuyết. Nếu nhánh control cũng tốt lên theo w thì phần cải thiện KHÔNG
      đến từ xu hướng sinh lý mà từ artefact cửa sổ — đây là phép kiểm quyết
      định, vì nó cô lập đúng một biến.

Output: data/results/slope_leakage_check.csv

Usage:
    python slope_leakage_check.py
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
from iqr_filter import filter_outlier_trials
from n1_features import F0_COLS, apply_N1_zscore

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
ALL_BASE = F0_COLS + EXTRA_BASE_COLS
WINDOWS = [3, 7, 11]
SEED = 42

STABLE_CORE = [
    "ZC_mean_N1", "ZC_max_N1", "ZC_min_N1",
    "SSC_mean_N1", "SSC_max_N1", "SSC_min_N1",
    "MNF_mean_N1", "MNF_max_N1", "MNF_min_N1",
    "MDF_mean_N1", "SpecEnt_mean_N1",
]
SRC = "MNF_mean_N1"


def _slope(w):
    if len(w) < 2:
        return 0.0
    return float(np.polyfit(range(len(w)), w, 1)[0])


def add_slope(df, source, window, min_periods, out_col):
    out = df.sort_values(["subject", "trial", "rep_idx"]).reset_index(drop=True)
    out[out_col] = (
        out.groupby(["subject", "trial"])[source]
        .transform(lambda x: x.rolling(window, min_periods=min_periods).apply(_slope, raw=False))
        .fillna(0)
    )
    return out


def main():
    print("=" * 72)
    print("Kiểm tra: slope tốt lên theo cửa sổ là thật hay artefact cửa sổ khuyết?")
    print("=" * 72)

    df = pd.read_csv(V2_CSV)
    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    need = [c for c in ALL_BASE if f"{c}_N1" not in df.columns]
    if need:
        df = apply_N1_zscore(df, cols=need, baseline_n=3, report=False)
    df = df.sort_values(["subject", "trial", "rep_idx"]).reset_index(drop=True)

    # Nguồn đã xáo trộn TRONG TRIAL: phá xu hướng, giữ cấu trúc cửa sổ
    rng = np.random.default_rng(SEED)
    df["MNF_shuffled"] = (
        df.groupby(["subject", "trial"])[SRC]
        .transform(lambda s: rng.permutation(s.values))
    )
    print(f"\nDữ liệu: {len(df)} reps, {df.groupby(['subject','trial']).ngroups} trials")

    base = run_loso(RandomForestRegressor, STABLE_CORE, TARGET, df, model_kwargs=RF_KWARGS)
    base_rmse = base["rmse"].mean()
    print(f"Lõi 11 feature, no-slope: {base_rmse:.2f}%\n")

    variants = {
        "(1) min_periods=2 (hiện tại)": dict(source=SRC, mp=2),
        "(2) min_periods=window": dict(source=SRC, mp=None),
        "(3) CONTROL xáo trộn, mp=2": dict(source="MNF_shuffled", mp=2),
    }

    rows, results = [], {}
    print(f"{'nhánh':30s}{'w=3':>9s}{'w=7':>9s}{'w=11':>9s}{'xu hướng':>12s}")
    print("-" * 72)

    for label, cfg in variants.items():
        rmses = []
        for w in WINDOWS:
            mp = cfg["mp"] if cfg["mp"] is not None else w
            col = f"_slope_tmp_{w}"
            d = add_slope(df, cfg["source"], w, mp, col)
            res = run_loso(
                RandomForestRegressor, STABLE_CORE + [col], TARGET, d,
                model_kwargs=RF_KWARGS,
            )
            results[(label, w)] = res
            rmses.append(res["rmse"].mean())
            rows.append({
                "variant": label, "window": w,
                "rmse_mean": res["rmse"].mean(), "rmse_std": res["rmse"].std(),
                "gain_vs_noslope_pp": base_rmse - res["rmse"].mean(),
            })
        trend = rmses[-1] - rmses[0]
        print(f"{label:30s}{rmses[0]:>8.2f}%{rmses[1]:>8.2f}%{rmses[2]:>8.2f}%"
              f"{trend:>+11.2f}pp")

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS_DIR, "slope_leakage_check.csv"), index=False)

    # ── Phán quyết ─────────────────────────────────────────────────────────
    print("\n" + "=" * 72)
    print("PHÁN QUYẾT")
    print("=" * 72)

    def gain(label, w):
        return base_rmse - results[(label, w)]["rmse"].mean()

    lbl1, lbl2, lbl3 = list(variants.keys())

    print(f"\nLợi của slope11 so với no-slope ({base_rmse:.2f}%):")
    for lbl in variants:
        print(f"  {lbl:30s} {gain(lbl, 11):+.2f}pp")

    ctrl_gain = gain(lbl3, 11)
    real_gain = gain(lbl1, 11)
    full_gain = gain(lbl2, 11)

    print(f"\n1. CONTROL xáo trộn có tự tốt lên không? lợi = {ctrl_gain:+.2f}pp")
    c = compare_paired(base, results[(lbl3, 11)], "no-slope", "control-shuffled-slope11")
    if c["significant"] and ctrl_gain > 0:
        print("   -> CÓ. Slope tính trên dữ liệu ĐÃ XÁO TRỘN vẫn cải thiện RMSE")
        print("      => phần cải thiện KHÔNG thể đến từ xu hướng sinh lý.")
        print(f"      Phần artefact chiếm tới {ctrl_gain / real_gain * 100:.0f}% mức lợi"
              f" của nhánh hiện tại.")
    else:
        print("   -> KHÔNG. Control không cải thiện => mức lợi là xu hướng sinh lý thật.")

    print(f"\n2. Bắt buộc cửa sổ ĐẦY thì còn lợi bao nhiêu? {full_gain:+.2f}pp "
          f"(so với {real_gain:+.2f}pp của min_periods=2)")
    if full_gain > real_gain + 0.2:
        print(f"   -> TĂNG {full_gain - real_gain:.2f}pp. Nghịch lý này tự tố cáo cơ chế:")
        print("      với min_periods=window, w−1 rep đầu nhận ĐÚNG 0 — một cờ 'rep sớm'")
        print("      hoàn hảo, rò rỉ rep_idx MẠNH HƠN cả slope khuyết nhiễu ở nhánh (1).")
        print("      Cần kiểm control cho chính nhánh (2) — xem GIAI ĐOẠN 2.")
    elif real_gain - full_gain > 0.2:
        print(f"   -> Mất {real_gain - full_gain:.2f}pp khi bỏ cửa sổ khuyết"
              " => cửa sổ khuyết đang đóng góp đáng kể, cần xử lý.")
    else:
        print("   -> Gần như không đổi => cửa sổ khuyết không phải nguồn cải thiện.")

    print("\n3. Khuyến nghị:")
    if ctrl_gain > 0.3 * real_gain:
        print("   KHÔNG dùng slope11 cho đến khi sửa `apply_rolling_slope` sang")
        print("   min_periods=window. Con số slope7 của WP1 cũng nên kiểm lại cùng cách.")
    else:
        print("   Mức lợi của slope là thật; slope11 dùng được, nhưng phải nêu rõ chi phí")
        print("   đệm 11 rep trước dự đoán đầu tiên trong phần thiết kế nhúng.")

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
