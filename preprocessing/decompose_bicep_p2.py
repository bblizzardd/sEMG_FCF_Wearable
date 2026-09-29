"""
Tách "thu hẹp tập đánh giá" khỏi "chuyên biệt hoá mô hình" trên Bicep L+R
=========================================================================
Khai báo đầy đủ trong handoff/DECISION_NOTES_decompose_bicep.md (viết TRƯỚC khi chạy).

  A  huấn luyện 12 cơ, chấm 12 cơ                (số chính, 24.33)
  B  huấn luyện 12 cơ, chấm RIÊNG hàng Bicep L+R (cùng dự đoán với A, lọc hàng)
  C  huấn luyện Bicep, chấm Bicep                (headline phạm vi ứng dụng, 22.35)
  Thu hẹp tập đánh giá = B − A;  chuyên biệt hoá mô hình = C − B;  tổng = C − A.

Đo trong không gian RMSE (cộng được), KHÔNG quy đổi phần trăm. Thứ tự nhóm G12 của
A và C là một (chọn in-fold trên 12 cơ). CI: cluster bootstrap theo subject (mỗi
fold = một subject), 10 000 lần, ghép cặp theo fold. Không kiểm định.

Chẩn đoán kèm: N_total, số trial, số rep của S3 và S7 so với 11 subject còn lại.

Output (file mới):
  data/results/g12_rowlevel_predictions_v2b.csv   dự đoán mức hàng của A và C
  data/results/decompose_bicep_p2.csv             bảng A/B/C + hai hiệu
  data/results/decompose_bicep_p2_folds.csv       RMSE từng fold A, B, C
  data/results/subject_profile_v2b.csv            hồ sơ N_total / trial theo subject

Usage:
    python decompose_bicep_p2.py
"""

import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import TARGET_SPECS, _fit_predict
from g12_bicep_v2b import BICEPS
from grouped_mrmr_p2 import fold_orders, group_cols
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, prepare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_A = os.path.join(RESULTS_DIR, "threshold_baseline_p2_folds.csv")
PRIOR_C = os.path.join(RESULTS_DIR, "g12_bicep_sel12_v2b_folds.csv")
K = 12
N_FOLDS = 13
N_ROWS_12, N_ROWS_B = 10318, 2275
FOCUS = [3, 7]
KEYS = ["subject", "trial", "rep_idx"]


def predict_grouped(df, orders, k):
    """Như grouped_mrmr_p2.run_grouped nhưng trả về dự đoán mức hàng."""
    spec = TARGET_SPECS[TARGET]
    out = []
    for subj, order in orders.items():
        cols = [c for g in order[:k] for c in group_cols(g)]
        tr, te = df[df["subject"] != subj], df[df["subject"] == subj]
        y_pred = _fit_predict(RandomForestRegressor, RF_KWARGS,
                              tr[cols].values, tr[TARGET].values, te[cols].values,
                              y_range=spec["y_range"])
        o = te[KEYS + ["muscle"]].copy()
        o["y_true"] = te[TARGET].values
        o["y_pred"] = y_pred
        o["test_subject"] = subj
        out.append(o)
    return pd.concat(out, ignore_index=True)


def fold_rmse(pred):
    return (pred.groupby("test_subject")
                .apply(lambda g: float(np.sqrt(np.mean((g.y_true - g.y_pred) ** 2)) * 100))
                .sort_index())


def cluster_boot(arr, n_boot=10000, seed=42):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    m = arr[idx].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main():
    t0 = time.time()
    print("=" * 84)
    print("TÁCH HIỆU ỨNG TRÊN BICEP — A (12→12), B (12→Bicep), C (Bicep→Bicep), RMSE")
    print("=" * 84)

    raw_all = pd.read_csv(V2B_CSV)
    df_raw = filter_outlier_trials(raw_all, min_reps=10, verbose=False)
    _, real12 = prepare(df_raw, shuffled=False)
    real_b = real12[real12["muscle"].isin(BICEPS)].reset_index(drop=True)
    groups = list(ALL_BASE)
    assert len(real12) == N_ROWS_12 and len(real_b) == N_ROWS_B

    orders = fold_orders(real12, groups, verbose=False)[0]
    pred_a = predict_grouped(real12, orders, K)            # A và B dùng chung
    pred_c = predict_grouped(real_b, orders, K)            # C
    print(f"  dự đoán xong   [{time.time()-t0:.0f}s]")

    pred_b = pred_a[pred_a["muscle"].isin(BICEPS)].reset_index(drop=True)
    rA, rB, rC = fold_rmse(pred_a), fold_rmse(pred_b), fold_rmse(pred_c)

    # ── ASSERT trước khi in bất kỳ con số nào ──────────────────────────────
    pa = pd.read_csv(PRIOR_A)
    pa = pa[pa.config == "G12_v2b"].set_index("test_subject")["rmse"].sort_index()
    pc = pd.read_csv(PRIOR_C)
    pc = pc[(pc.config == "G12_sel12") & (pc.branch == "real")].set_index("test_subject")["rmse"].sort_index()
    assert len(rA) == len(rB) == len(rC) == N_FOLDS, (len(rA), len(rB), len(rC))
    assert list(rA.index) == list(pa.index) == list(pc.index) == list(rB.index) == list(rC.index)
    assert np.allclose(rA.values, pa.values, atol=1e-9), "A không khớp threshold_baseline_p2_folds (G12_v2b)"
    assert np.allclose(rC.values, pc.values, atol=1e-9), "C không khớp g12_bicep_sel12_v2b_folds (G12_sel12)"
    assert len(pred_a) == N_ROWS_12 and len(pred_b) == N_ROWS_B and len(pred_c) == N_ROWS_B
    assert pred_b.groupby("test_subject").size().equals(pred_c.groupby("test_subject").size()), \
        "số hàng Bicep theo subject lệch giữa B và C"
    assert set(map(tuple, pred_b[["subject", "trial"]].drop_duplicates().values)) == \
        set(map(tuple, pred_c[["subject", "trial"]].drop_duplicates().values)), "tập trial lệch"
    kb = pred_b[KEYS].sort_values(KEYS).values
    kc = pred_c[KEYS].sort_values(KEYS).values
    assert (kb == kc).all(), "tập (subject, trial, rep_idx) lệch giữa B và C"
    assert np.array_equal(pred_b.sort_values(KEYS)["y_true"].values,
                          pred_c.sort_values(KEYS)["y_true"].values), "y_true lệch giữa B và C"
    assert (pred_a["subject"] == pred_a["test_subject"]).all() and \
        (pred_c["subject"] == pred_c["test_subject"]).all(), "hàng test không thuộc subject test"
    print(f"Assert OK: A khớp {pa.mean():.2f}% và C khớp {pc.mean():.2f}% từng fold; "
          f"B và C trùng khít {N_ROWS_B} hàng, {pred_b[['subject','trial']].drop_duplicates().shape[0]} "
          f"trial, số hàng theo từng subject; A và C dùng cùng một thứ tự nhóm")

    # ── Bảng A/B/C ─────────────────────────────────────────────────────────
    folds = pd.DataFrame({"A_12to12": rA, "B_12toBicep": rB, "C_BiceptoBicep": rC})
    folds["B_minus_A"] = folds["B_12toBicep"] - folds["A_12to12"]
    folds["C_minus_B"] = folds["C_BiceptoBicep"] - folds["B_12toBicep"]
    folds["C_minus_A"] = folds["C_BiceptoBicep"] - folds["A_12to12"]
    assert np.allclose(folds["B_minus_A"] + folds["C_minus_B"], folds["C_minus_A"])

    rows = []
    for col, label in (("A_12to12", "A huấn luyện 12 cơ, chấm 12 cơ"),
                       ("B_12toBicep", "B huấn luyện 12 cơ, chấm Bicep"),
                       ("C_BiceptoBicep", "C huấn luyện Bicep, chấm Bicep"),
                       ("B_minus_A", "B − A  thu hẹp tập đánh giá"),
                       ("C_minus_B", "C − B  chuyên biệt hoá mô hình"),
                       ("C_minus_A", "C − A  tổng")):
        v = folds[col].values
        lo, hi = cluster_boot(v)
        rows.append({"row": label, "mean_pp": v.mean(), "ci_lower": lo, "ci_upper": hi,
                     "median_pp": float(np.median(v)),
                     "n_folds_negative": int((v < 0).sum()) if "−" in label else np.nan})
    tbl = pd.DataFrame(rows)

    print("\n" + "=" * 84)
    print("BẢNG A/B/C (RMSE %, trung bình theo fold; CI cluster bootstrap theo subject 10 000 lần)")
    print("=" * 84)
    print(tbl.round(2).to_string(index=False))
    print("\n  Lưu ý: B − A là so sánh tập con hàng trong CÙNG một mô hình -> A và B không độc lập;")
    print("  CI theo subject là cách xử lý sự phụ thuộc đó.")
    print("  Lưu ý: C − B gộp 'phân bố huấn luyện khớp cơ' (lợi) với 'ít dữ liệu ~6 lần' (hại).")

    print("\n--- RMSE từng fold ---")
    print(folds.round(2).to_string())

    # ── Hồ sơ subject ──────────────────────────────────────────────────────
    trials_raw = raw_all.groupby(["subject", "trial"]).agg(N_total=("N_total", "first"),
                                                          muscle=("muscle", "first")).reset_index()
    kept = set(map(tuple, df_raw[["subject", "trial"]].drop_duplicates().values))
    trials_raw["kept_iqr"] = [(s, t) in kept for s, t in trials_raw[["subject", "trial"]].values]
    prof = []
    for s, g in trials_raw.groupby("subject"):
        gk = g[g.kept_iqr]
        gb = gk[gk.muscle.isin(BICEPS)]
        prof.append({"subject": s,
                     "n_trials_raw": len(g), "n_trials_kept": len(gk),
                     "n_trials_removed_iqr": int((~g.kept_iqr).sum()),
                     "N_total_median_kept": float(gk.N_total.median()),
                     "N_total_min_kept": int(gk.N_total.min()), "N_total_max_kept": int(gk.N_total.max()),
                     "n_bicep_trials": len(gb),
                     "bicep_N_total": ",".join(map(str, gb.N_total.astype(int))),
                     "reps_P2_12": int((real12.subject == s).sum()),
                     "reps_P2_bicep": int((real_b.subject == s).sum()),
                     "rmse_A": rA.get(s), "rmse_B": rB.get(s), "rmse_C": rC.get(s)})
    prof = pd.DataFrame(prof)
    prof["focus"] = prof.subject.isin(FOCUS)
    print("\n" + "=" * 84)
    print(f"HỒ SƠ SUBJECT (tập trung S{FOCUS[0]}, S{FOCUS[1]})")
    print("=" * 84)
    print(prof.round(2).to_string(index=False))
    others = prof[~prof.focus]
    print("\n  11 subject còn lại — trung vị / [min, max]:")
    for c in ("n_trials_kept", "N_total_median_kept", "n_bicep_trials", "reps_P2_bicep",
              "rmse_A", "rmse_C"):
        print(f"    {c:22s} {others[c].median():8.2f}  [{others[c].min():.2f}, {others[c].max():.2f}]"
              f"   | S3 = {prof.loc[prof.subject == 3, c].iloc[0]:.2f}"
              f"   S7 = {prof.loc[prof.subject == 7, c].iloc[0]:.2f}")

    pd.concat([pred_a.assign(model="train12_scoreall"),
               pred_c.assign(model="trainBicep_scoreBicep")]).to_csv(
        os.path.join(RESULTS_DIR, "g12_rowlevel_predictions_v2b.csv"), index=False)
    tbl.to_csv(os.path.join(RESULTS_DIR, "decompose_bicep_p2.csv"), index=False)
    folds.to_csv(os.path.join(RESULTS_DIR, "decompose_bicep_p2_folds.csv"))
    prof.to_csv(os.path.join(RESULTS_DIR, "subject_profile_v2b.csv"), index=False)
    print(f"\nĐã ghi 4 file  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
