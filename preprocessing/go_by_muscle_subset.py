"""
GO theo tập con cơ + biến thể neo nào sạch nhất
================================================
Trả lời hai câu hỏi cùng lúc:

CÂU 1 (mục 12 câu 1 của handoff v6) — ngưỡng GO 15% áp cho mẫu số nào?
Giả thuyết: 15% được đặt ra trên 3 CƠ SẠCH, không phải toàn bộ 12 cơ, vì
(a) 3 cơ sạch đã được chọn lọc từ trước và (b) bài tập đích là bicep curl.
Con số lịch sử 16.8% của v5 chính là trên 3 cơ sạch (1966 reps — khớp đúng
baseline ghi trong notebook cell 30), nhưng ở giao thức 1 và còn chứa slope5.
Script tính GO cho từng tập con × từng giao thức để biết con số nào so được
với ngưỡng nào.

CÂU 2 (việc 2 của mục 11) — biến thể neo nào sạch nhất?
Mục 5.1 của v6 lập luận ratio bền hơn z-score vì không mang ràng buộc đại số
trên rep baseline. Nếu F1_RATIO một mình đủ tốt thì đó là lựa chọn sạch nhất
cho bài, và là một dòng đóng góp riêng. Cần chạy F1_RATIO dưới giao thức 2.

HỌ GIẢ THUYẾT — KHAI BÁO TRƯỚC KHI CHẠY (quy ước 4):
  H-RATIO-P2 (3 kiểm định, trên tập chính = 3 cơ sạch, giao thức 2)
    - F1_ZSCORE vs F1_RATIO   kỳ vọng DƯƠNG (ratio sạch hơn nên tốt hơn)
    - F1_RATIO  vs F1_FULL    kỳ vọng DƯƠNG (bộ đầy đủ vẫn tốt hơn)
    - F0        vs F1_RATIO   kỳ vọng DƯƠNG (neo tốt hơn thô)
  Các tập con khác báo cáo mô tả, KHÔNG kiểm định, để không thổi số phép kiểm.

Quy ước 2: naive tính trên ĐÚNG tập hàng của từng bảng — RMSE tuyệt đối giữa
các tập con KHÔNG so được với nhau, chỉ GO và "hơn naive" mới so được.

Output: data/results/go_by_muscle_subset.csv

Usage:
    python go_by_muscle_subset.py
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
from n1_boundary_check import shuffle_rows_within_trial
from n1_features import F0_COLS, apply_N1_zscore, build_all_feature_sets
from verdict import EXPECT_POSITIVE, from_compare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
ALL_BASE = F0_COLS + EXTRA_BASE_COLS
BASELINE_N = 3
SEED = 42
ALPHA = 0.05

CLEAN3 = ["L DELTOID ANTERIOR", "R DELTOID MEDIUS", "L BICEPS BRACHII"]
BICEPS = ["L BICEPS BRACHII", "R BICEPS BRACHII"]

# Không chứa cấu hình slope (decision note: slope bị loại khỏi kết quả chính)
CONFIGS = ["F0", "F1_ZSCORE", "F1_RATIO", "F1_DIFF", "F1_FULL"]


def naive_rmse(df):
    out = []
    for subj in sorted(df["subject"].unique()):
        tr, te = df[df["subject"] != subj], df[df["subject"] == subj]
        if len(te) < 3:
            continue
        err = te[TARGET].values - tr[TARGET].mean()
        out.append(float(np.sqrt(np.mean(err**2)) * 100))
    return float(np.mean(out))


def enrich(df_raw, shuffled=False):
    base = shuffle_rows_within_trial(df_raw, ALL_BASE, seed=SEED) if shuffled else df_raw
    drop = [c for c in base.columns if c.endswith("_N1")]
    d = apply_N1_zscore(base.drop(columns=drop), cols=ALL_BASE,
                        baseline_n=BASELINE_N, report=False)
    return build_all_feature_sets(d, cols=ALL_BASE)


def evaluate_subset(df_full, sets, label, protocol, keep_results=False):
    """Chạy mọi cấu hình trên một tập con × giao thức. Trả về (rows, results)."""
    d = df_full[df_full["rep_idx"] > BASELINE_N] if protocol == 2 else df_full
    if d["subject"].nunique() < 6 or len(d) < 200:
        print(f"  {label} P{protocol}: cỡ mẫu quá nhỏ, bỏ qua")
        return [], {}

    nv = naive_rmse(d)
    res, rows = {}, []
    for cfg in CONFIGS:
        cols = [c for c in sets[cfg] if c in d.columns]
        r = run_loso(RandomForestRegressor, cols, TARGET, d, model_kwargs=RF_KWARGS)
        res[cfg] = r
        rows.append({"subset": label, "protocol": protocol, "config": cfg,
                     "n_features": len(cols), "n_reps": len(d),
                     "rmse": r["rmse"].mean(), "rmse_std": r["rmse"].std(),
                     "naive": nv})

    f0 = next(x["rmse"] for x in rows if x["config"] == "F0")
    best_row = min((x for x in rows if x["config"] != "F0"), key=lambda x: x["rmse"])
    for x in rows:
        x["GO_vs_F0_pct"] = (f0 - x["rmse"]) / f0 * 100
        x["vs_naive_pct"] = (nv - x["rmse"]) / nv * 100

    go = (f0 - best_row["rmse"]) / f0 * 100
    print(f"  {label:22s} P{protocol}  n={len(d):5d}  naive={nv:6.2f}%  "
          f"F0={f0:6.2f}%  best={best_row['config']:10s}{best_row['rmse']:6.2f}%  "
          f"GO={go:6.2f}%  {'ĐẠT 15%' if go >= 15 else ''}")
    return rows, (res if keep_results else {})


def main():
    print("=" * 96)
    print("GO theo tập con cơ × giao thức, và biến thể neo nào sạch nhất")
    print("=" * 96)

    raw = filter_outlier_trials(pd.read_csv(V2_CSV), min_reps=10, verbose=False)
    sets, enriched = enrich(raw)
    sets_c, enriched_c = enrich(raw, shuffled=True)

    subsets = {
        "Toan bo 12 co": enriched,
        "8 co uni-articular": enriched[~enriched["muscle"].str.endswith(" C")],
        "3 CO SACH": enriched[enriched["muscle"].isin(CLEAN3)],
        "Bicep L+R": enriched[enriched["muscle"].isin(BICEPS)],
        "L BICEPS BRACHII": enriched[enriched["muscle"] == "L BICEPS BRACHII"],
    }

    all_rows, main_res = [], {}
    for protocol in (1, 2):
        print(f"\n--- GIAO THỨC {protocol}"
              f"{' (toàn bộ rep)' if protocol == 1 else ' (bỏ rep_idx ≤ 3)'} ---")
        for label, sub in subsets.items():
            keep = (label == "3 CO SACH" and protocol == 2)
            rows, res = evaluate_subset(sub, sets, label, protocol, keep_results=keep)
            all_rows += rows
            if keep:
                main_res = res

    out = pd.DataFrame(all_rows)
    out.to_csv(os.path.join(RESULTS_DIR, "go_by_muscle_subset.csv"), index=False)

    # ── Bảng GO tổng hợp ───────────────────────────────────────────────────
    print("\n" + "=" * 96)
    print("BẢNG GO (mẫu số = F0 cùng tập con, cùng giao thức)")
    print("=" * 96)
    piv = out[out.config != "F0"].pivot_table(
        index=["subset", "protocol"], columns="config", values="GO_vs_F0_pct"
    ).round(2)
    print(piv.to_string())

    print("\n--- Câu 1: ngưỡng 15% áp được cho tập con nào? ---")
    best = (out[out.config != "F0"]
            .loc[out[out.config != "F0"].groupby(["subset", "protocol"])["rmse"].idxmin()])
    for _, r in best.sort_values("GO_vs_F0_pct", ascending=False).iterrows():
        flag = "  <-- ĐẠT" if r["GO_vs_F0_pct"] >= 15 else ""
        print(f"  {r['subset']:22s} P{int(r['protocol'])}  GO={r['GO_vs_F0_pct']:6.2f}%  "
              f"(best={r['config']}, hơn naive {r['vs_naive_pct']:.2f}%){flag}")

    # ── Câu 2: họ H-RATIO-P2 trên 3 cơ sạch ────────────────────────────────
    if main_res:
        print("\n" + "=" * 96)
        print("Câu 2 — HỌ H-RATIO-P2 (3 cơ sạch, giao thức 2, Holm trong họ m=3)")
        print("=" * 96)
        pairs = [
            ("F1_ZSCORE", "F1_RATIO", "ratio sạch hơn nên tốt hơn z-score"),
            ("F1_RATIO", "F1_FULL", "bộ neo đầy đủ vẫn tốt hơn ratio một mình"),
            ("F0", "F1_RATIO", "ratio một mình đã hơn đặc trưng thô"),
        ]
        cmps = [(lbl, compare_paired(main_res[a], main_res[b], f"{a}", f"{b}"))
                for a, b, lbl in pairs]
        m = len(cmps)
        for rank, (lbl, cm) in enumerate(sorted(cmps, key=lambda x: x[1]["p_value"])):
            print(from_compare(cm, EXPECT_POSITIVE, alpha=ALPHA / (m - rank), claim=lbl))

        print("\n  RMSE trên 3 cơ sạch, giao thức 2:")
        for cfg in CONFIGS:
            if cfg in main_res:
                print(f"    {cfg:12s} {main_res[cfg]['rmse'].mean():6.2f}%")

        # Cặp thật-vs-control (quy ước 5)
        print("\n  Cặp thật-vs-control trên 3 cơ sạch, giao thức 2:")
        dc = enriched_c[enriched_c["muscle"].isin(CLEAN3)]
        dc = dc[dc["rep_idx"] > BASELINE_N]
        f0c = run_loso(RandomForestRegressor,
                       [c for c in sets_c["F0"] if c in dc.columns],
                       TARGET, dc, model_kwargs=RF_KWARGS)["rmse"].mean()
        f0r = main_res["F0"]["rmse"].mean()
        for cfg in ["F1_ZSCORE", "F1_RATIO", "F1_FULL"]:
            cc = run_loso(RandomForestRegressor,
                          [c for c in sets_c[cfg] if c in dc.columns],
                          TARGET, dc, model_kwargs=RF_KWARGS)["rmse"].mean()
            print(f"    {cfg:12s} lợi THẬT {f0r - main_res[cfg]['rmse'].mean():+.2f}pp"
                  f"  vs  lợi CONTROL {f0c - cc:+.2f}pp")

    print(f"\nĐã ghi → {os.path.join(RESULTS_DIR, 'go_by_muscle_subset.csv')}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
