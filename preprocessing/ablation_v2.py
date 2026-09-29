"""
Ablation v2: A1 mở rộng + A4 theo nhóm đặc trưng mục 5.3
=========================================================
Chạy trên `per_cycle_features_v2.csv` (54 đại trưng gốc = 12 cũ + 42 mới).

VÌ SAO LÀ SCRIPT RIÊNG, KHÔNG SỬA `ablation_runner.py`:
`data/results/ablation_A1.csv` là result artifact mà WP1 đã neo vào, và
`naive_baseline_check.py` cùng `run_rir_evaluation.py` đọc nó để lấy best
feature set. Ghi đè sẽ vừa xoá mất bản ghi WP1 vừa âm thầm đổi hành vi của
hai script đó. Nên mọi output ở đây mang hậu tố `_v2`, và việc có chuyển
downstream sang trỏ vào v2 hay không là một quyết định riêng, tường minh.

A1 (mở rộng): so các biến thể chuẩn hoá neo trên bộ 54 đại lượng.
    Điều kiện công bằng: mọi đại lượng — cũ và mới — đều nhận đủ ba biến thể
    (zscore/ratio/diff) nhờ `build_all_feature_sets(cols=...)`. Nếu 42 cột
    mới chỉ có z-score trong khi 12 cột cũ có đủ ba thì kết quả là confound,
    không phải phát hiện.

A4 (nhóm mới): chia theo mục 5.3 thay vì 3 nhóm cũ (Freq/Time/All).
    TD  : RMS, MAV, iEMG, WL, ZC, SSC, WAMP, DASDV          (8 đại lượng)
    FD  : MNF, MDF, TP, PKF, LFHF, FInsm5, SpecEnt, SM1–3  (10 đại lượng)
    Thêm các nhóm con để trả lời trực tiếp câu hỏi cho N5: bộ TD rẻ (không
    cần FFT) có đạt được mức của bộ FD hay không.

Usage:
    python ablation_v2.py                # chạy cả A1 và A4
    python ablation_v2.py --only A4
    python ablation_v2.py --model RF     # RF (mặc định) hoặc Ridge
"""

import argparse
import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired, run_loso, summary
from extra_features import EXTRA_BASE_COLS
from iqr_filter import filter_outlier_trials
from n1_features import F0_COLS, build_all_feature_sets
from stats_utils import bootstrap_ci_table

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET_FCF = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
LR_KWARGS = {"alpha": 1.0}

ALL_BASE = F0_COLS + EXTRA_BASE_COLS

# ── Nhóm đặc trưng theo mục 5.3 ─────────────────────────────────────────────
TD_NAMES = ["RMS", "MAV", "iEMG", "WL", "ZC", "SSC", "WAMP", "DASDV"]
FD_NAMES = ["MNF", "MDF", "TP", "PKF", "LFHF", "FInsm5", "SpecEnt", "SM1", "SM2", "SM3"]

# Nhóm con: bộ TD chỉ cần đếm/cộng, không cần FFT — đúng cái chạy được trên
# vi điều khiển mà không cần thư viện DSP.
TD_CHEAP_NAMES = ["RMS", "MAV", "ZC", "SSC", "WAMP", "DASDV"]
# Bộ phổ kinh điển của [C1] — mốc để biết đặc trưng mới thêm được bao nhiêu
FD_CLASSIC_NAMES = ["MNF", "MDF", "TP"]


def _cols_for(names, suffix="_N1"):
    """Các cột {NAME}_{stat}{suffix} thuộc nhóm `names`."""
    out = []
    for base in ALL_BASE:
        name = base.rsplit("_", 1)[0]  # 'MNF_mean' -> 'MNF'
        if name in names:
            out.append(f"{base}{suffix}")
    return out


def _model(model_name):
    if model_name == "Ridge":
        return Ridge, LR_KWARGS, True
    return RandomForestRegressor, RF_KWARGS, False


def load_data(verbose=True):
    df = pd.read_csv(V2_CSV)
    if verbose:
        print(f"v2: {len(df)} reps × {len(df.columns)} cột")

    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    if verbose:
        print(f"Sau IQR filter: {len(df)} reps, "
              f"{df.groupby(['subject', 'trial']).ngroups} trials")

    # Điểm then chốt: truyền cols=ALL_BASE để 42 cột mới cũng nhận đủ
    # zscore/ratio/diff, bằng đúng cách 12 cột cũ được xử lý.
    feature_sets, df = build_all_feature_sets(df, cols=ALL_BASE)
    if verbose:
        print(f"Feature sets: {', '.join(f'{k}={len(v)}' for k, v in feature_sets.items())}")
    return df, feature_sets


def run_a1(df, feature_sets, model_name="RF", verbose=True):
    """A1 mở rộng: các biến thể chuẩn hoá neo trên bộ 54 đại lượng."""
    print("\n" + "=" * 70)
    print(f"A1-v2: Biến thể chuẩn hoá neo (54 đại lượng gốc, model={model_name})")
    print("=" * 70)

    model_cls, kwargs, needs_scale = _model(model_name)
    order = [
        "F0", "F1_ZSCORE", "F1_RATIO", "F1_DIFF",
        "F1_ZSCORE_RATIO", "F1_ZSCORE_DIFF", "F1_RATIO_DIFF",
        "F1_FULL", "F1_ZSCORE_SLOPE", "F1_FULL_SLOPE",
    ]

    results, rows = {}, []
    for name in order:
        cols = [c for c in feature_sets[name] if c in df.columns]
        if not cols:
            continue
        res = run_loso(model_cls, cols, TARGET_FCF, df,
                       model_kwargs=kwargs, model_needs_scale=needs_scale)
        results[name] = res
        s = summary(res)
        s.update({"feature_set": name, "n_features": len(cols)})
        rows.append(s)
        if verbose:
            print(f"  {name:18s} {len(cols):4d} feat  "
                  f"RMSE = {s['rmse_mean']:6.2f}% ± {s['rmse_std']:.2f}")

    out = pd.DataFrame(rows).sort_values("rmse_mean")
    out.to_csv(os.path.join(RESULTS_DIR, "ablation_A1_v2.csv"), index=False)

    best = out.iloc[0]["feature_set"]
    print(f"\n  Tốt nhất: {best} (RMSE={out.iloc[0]['rmse_mean']:.2f}%)")

    print("\n  Wilcoxon so với F0 (đặc trưng thô):")
    for name in order:
        if name != "F0" and name in results:
            compare_paired(results["F0"], results[name], "F0", name)

    print("\n  Bootstrap CI:")
    try:
        print(bootstrap_ci_table(results, metric="rmse").to_string(index=False))
    except Exception as err:
        print(f"    (bỏ qua: {err})")

    return results, best


def run_a4(df, model_name="RF", verbose=True):
    """A4 theo nhóm mục 5.3: TD vs FD vs tổ hợp."""
    print("\n" + "=" * 70)
    print(f"A4-v2: Nhóm đặc trưng theo mục 5.3 (model={model_name})")
    print("=" * 70)

    model_cls, kwargs, needs_scale = _model(model_name)
    groups = {
        "FD-classic (MNF+MDF+TP)": _cols_for(FD_CLASSIC_NAMES),
        "TD-cheap (khong FFT)": _cols_for(TD_CHEAP_NAMES),
        "TD (8 dai luong)": _cols_for(TD_NAMES),
        "FD (10 dai luong)": _cols_for(FD_NAMES),
        "TD+FD (tat ca 18)": _cols_for(TD_NAMES + FD_NAMES),
    }

    results, rows = {}, []
    for name, cols in groups.items():
        cols = [c for c in cols if c in df.columns]
        if not cols:
            print(f"  {name}: không có cột nào, bỏ qua")
            continue
        res = run_loso(model_cls, cols, TARGET_FCF, df,
                       model_kwargs=kwargs, model_needs_scale=needs_scale)
        results[name] = res
        s = summary(res)
        s.update({"group": name, "n_features": len(cols)})
        rows.append(s)
        if verbose:
            print(f"  {name:26s} {len(cols):4d} feat  "
                  f"RMSE = {s['rmse_mean']:6.2f}% ± {s['rmse_std']:.2f}")

    out = pd.DataFrame(rows).sort_values("rmse_mean")
    out.to_csv(os.path.join(RESULTS_DIR, "ablation_A4_v2.csv"), index=False)

    ref = "TD+FD (tat ca 18)"
    print(f"\n  Wilcoxon so với {ref}:")
    for name in results:
        if name != ref:
            compare_paired(results[ref], results[name], ref, name)

    # Câu hỏi cốt lõi cho N5: bỏ FFT khỏi firmware được không?
    print("\n  --- Câu hỏi N5: bỏ FFT khỏi firmware được không? ---")
    if "TD-cheap (khong FFT)" in results and "FD-classic (MNF+MDF+TP)" in results:
        td = out.loc[out["group"] == "TD-cheap (khong FFT)", "rmse_mean"].values[0]
        fd = out.loc[out["group"] == "FD-classic (MNF+MDF+TP)", "rmse_mean"].values[0]
        print(f"  TD-cheap = {td:.2f}%  vs  FD-classic = {fd:.2f}%  "
              f"(delta = {td - fd:+.2f}pp)")
        cmp = compare_paired(
            results["FD-classic (MNF+MDF+TP)"], results["TD-cheap (khong FFT)"],
            "FD-classic", "TD-cheap",
        )
        if td <= fd:
            print("  -> Bộ TD rẻ ĐẠT HOẶC VƯỢT bộ phổ kinh điển.")
            # Khoá đúng là "significant" (không phải "sig"), nếu sai khoá thì
            # điều kiện luôn True và câu kết luận sẽ không phản ánh p-value.
            if cmp and not cmp["significant"]:
                print("     Khác biệt KHÔNG có ý nghĩa thống kê → luận điểm"
                      " 'bỏ FFT' cần nói là tương đương, không phải vượt trội.")
        else:
            print("  -> Bộ TD rẻ còn kém bộ phổ; chưa bỏ được FFT.")

    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["A1", "A4"], default=None)
    ap.add_argument("--model", choices=["RF", "Ridge"], default="RF")
    args = ap.parse_args()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    print("=" * 70)
    print("ABLATION v2 — bộ đặc trưng mở rộng theo mục 5.3")
    print("=" * 70)

    df, feature_sets = load_data()

    if args.only != "A4":
        run_a1(df, feature_sets, model_name=args.model)
    if args.only != "A1":
        run_a4(df, model_name=args.model)

    print("\nHoàn tất. Output: ablation_A1_v2.csv, ablation_A4_v2.csv")
    print("LƯU Ý: ablation_A1.csv (v1) KHÔNG bị thay đổi; downstream "
          "(naive_baseline_check, run_rir_evaluation) vẫn trỏ vào v1.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
