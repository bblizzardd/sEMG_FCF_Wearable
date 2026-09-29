"""
Chẩn đoán bổ sung cho phép tách A/B/C (khai trước ở DECISION_NOTES_decompose_bicep.md mục 8)
==========================================================================================
Mọi con số là MÔ TẢ, không thay B, không kiểm định.

  1. Jackknife đủ 13 subject cho B − A và C − B (thay phép "bỏ S3, S7" chọn sau khi thấy số).
  2. Nhãn có dễ hơn trên Bicep: std(FCF) theo tập hàng; naive KHỚP với B
     (trung bình FCF train 12 cơ, chấm trên hàng Bicep).
  3. A_nonB: RMSE mô hình 12 cơ trên riêng 10 cơ không-Bicep; B − A_nonB.
  4. Cỡ mẫu test: trial Bicep còn lại mỗi subject, số rep mỗi fold, Spearman
     (số rep, |hiệu|).
  5. Trung bình theo fold có trọng số số rep, cạnh trung bình không trọng số.

Nguồn: data/results/g12_rowlevel_predictions_v2b.csv (không huấn luyện lại).

Output (file mới): data/results/decompose_bicep_diag_jackknife.csv,
                   decompose_bicep_diag_folds.csv, decompose_bicep_diag_summary.csv

Usage:
    python decompose_bicep_diag.py
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from g12_bicep_v2b import BICEPS
from iqr_filter import filter_outlier_trials
from protocol2_final import TARGET, prepare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RES = os.path.join(BASE, "data", "results")
N_FOLDS, N_ROWS_12, N_ROWS_B = 13, 10318, 2275


def rmse(y, p):
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)) * 100)


def per_fold(pred, mask=None):
    d = pred if mask is None else pred[mask]
    return d.groupby("test_subject").apply(lambda g: rmse(g.y_true, g.y_pred)).sort_index()


def jackknife(v):
    v = np.asarray(v, dtype=float)
    n = len(v)
    loo = (v.sum() - v) / (n - 1)
    se = float(np.sqrt((n - 1) / n * np.sum((loo - loo.mean()) ** 2)))
    return loo, se


def main():
    pred = pd.read_csv(os.path.join(RES, "g12_rowlevel_predictions_v2b.csv"))
    pa = pred[pred.model == "train12_scoreall"].reset_index(drop=True)
    pc = pred[pred.model == "trainBicep_scoreBicep"].reset_index(drop=True)
    prior = pd.read_csv(os.path.join(RES, "decompose_bicep_p2_folds.csv"), index_col=0).sort_index()
    sel = pd.read_csv(os.path.join(RES, "g12_bicep_sel12_v2b_folds.csv"))
    sel = sel[sel.branch == "real"].pivot(index="test_subject", columns="config", values="rmse").sort_index()

    isB = pa["muscle"].isin(BICEPS)
    A, B, C = per_fold(pa), per_fold(pa, isB), per_fold(pc)
    A_nonB = per_fold(pa, ~isB)
    nB = pa[isB].groupby("test_subject").size().sort_index()
    nA = pa.groupby("test_subject").size().sort_index()
    nNonB = pa[~isB].groupby("test_subject").size().sort_index()

    raw_all = pd.read_csv(V2B_CSV)
    df_raw = filter_outlier_trials(raw_all, min_reps=10, verbose=False)
    _, real12 = prepare(df_raw, shuffled=False)

    # ── ASSERT trước khi in ────────────────────────────────────────────────
    assert len(pa) == N_ROWS_12 and len(pc) == N_ROWS_B and int(isB.sum()) == N_ROWS_B
    assert len(A) == len(B) == len(C) == len(A_nonB) == N_FOLDS
    for name, s in (("A_12to12", A), ("B_12toBicep", B), ("C_BiceptoBicep", C)):
        assert np.allclose(s.values, prior[name].values, atol=1e-9), f"{name} không khớp decompose_bicep_p2_folds"
    assert list(sel.index) == list(A.index)
    assert len(real12) == N_ROWS_12
    assert (nB + nNonB).equals(nA)
    print("Assert OK: A, B, C tái lập decompose_bicep_p2_folds từng fold; 10318 / 2275 hàng; 13 fold")

    # ── 1. Jackknife ───────────────────────────────────────────────────────
    d_BA, d_CB = (B - A).values, (C - B).values
    loo_BA, se_BA = jackknife(d_BA)
    loo_CB, se_CB = jackknife(d_CB)
    jk = pd.DataFrame({"left_out_subject": A.index, "BminusA_loo": loo_BA, "CminusB_loo": loo_CB})
    print("\n=== 1. JACKKNIFE bỏ-một-subject (đủ 13) ===")
    print(jk.round(3).to_string(index=False))
    for name, full, loo, se in (("B − A", d_BA.mean(), loo_BA, se_BA), ("C − B", d_CB.mean(), loo_CB, se_CB)):
        i = int(np.argmax(np.abs(loo - full)))
        same_sign = bool(np.all(np.sign(loo) == np.sign(full)))
        print(f"  {name}: đủ 13 = {full:+.3f} | bỏ-một ∈ [{loo.min():+.3f}, {loo.max():+.3f}] | "
              f"ảnh hưởng nhất: bỏ S{A.index[i]} -> {loo[i]:+.3f} | SE jackknife = {se:.3f} | "
              f"13/13 cùng dấu: {same_sign} -> {'BỀN theo subject' if same_sign else 'KHÔNG bền theo subject'}")

    # ── 2. Nhãn ───────────────────────────────────────────────────────────
    y12 = real12[TARGET].values
    yB = real12.loc[real12.muscle.isin(BICEPS), TARGET].values
    yNB = real12.loc[~real12.muscle.isin(BICEPS), TARGET].values
    naive_B, naive_A, naive_Bb = [], [], []
    for s in A.index:
        tr12 = real12[real12.subject != s]
        te = real12[real12.subject == s]
        teB = te[te.muscle.isin(BICEPS)]
        trB = tr12[tr12.muscle.isin(BICEPS)]
        naive_A.append(rmse(te[TARGET], np.full(len(te), tr12[TARGET].mean())))
        naive_B.append(rmse(teB[TARGET], np.full(len(teB), tr12[TARGET].mean())))
        naive_Bb.append(rmse(teB[TARGET], np.full(len(teB), trB[TARGET].mean())))
    print("\n=== 2. NHÃN: phân bố FCF và naive theo tập hàng ===")
    print(f"  std(FCF)×100 — 12 cơ {y12.std()*100:.2f} | Bicep {yB.std()*100:.2f} | "
          f"không-Bicep {yNB.std()*100:.2f}")
    print(f"  mean(FCF)×100 — 12 cơ {y12.mean()*100:.2f} | Bicep {yB.mean()*100:.2f} | "
          f"không-Bicep {yNB.mean()*100:.2f}")
    print(f"  naive A (train 12 cơ, chấm 12 cơ)       = {np.mean(naive_A):.2f}")
    print(f"  naive KHỚP B (train 12 cơ, chấm Bicep)  = {np.mean(naive_B):.2f}")
    print(f"  naive huấn luyện Bicep, chấm Bicep      = {np.mean(naive_Bb):.2f}  (con số 27.94 cũ)")
    print(f"  -> khe naive (B khớp − A) = {np.mean(naive_B) - np.mean(naive_A):+.2f}pp "
          f"so với khe mô hình B − A = {d_BA.mean():+.2f}pp")

    # ── 3. A_nonB ──────────────────────────────────────────────────────────
    d_BnB = (B - A_nonB).values
    print("\n=== 3. A trên riêng 10 cơ không-Bicep (mô tả, không thay B − A) ===")
    print(f"  A = {A.mean():.2f} | A_nonB = {A_nonB.mean():.2f} | B = {B.mean():.2f}")
    print(f"  B − A = {d_BA.mean():+.2f}pp (cận dưới) | B − A_nonB = {d_BnB.mean():+.2f}pp | "
          f"âm ở {(d_BnB < 0).sum()}/13 fold")

    # ── 4. Cỡ mẫu test ─────────────────────────────────────────────────────
    tr_raw = raw_all.groupby(["subject", "trial"]).agg(N_total=("N_total", "first"),
                                                      muscle=("muscle", "first")).reset_index()
    kept = set(map(tuple, df_raw[["subject", "trial"]].drop_duplicates().values))
    tr_raw["kept"] = [(s, t) in kept for s, t in tr_raw[["subject", "trial"]].values]
    bic = tr_raw[tr_raw.muscle.isin(BICEPS)]
    print("\n=== 4. CỠ MẪU TEST ===")
    print("  Trial Bicep trong dữ liệu gốc v2b và sau lọc IQR:")
    one = []
    for s, g in bic.groupby("subject"):
        if g.kept.sum() < len(g) or len(g) < 2:
            one.append(s)
            print(f"    S{s}: gốc {len(g)} trial Bicep; giữ {int(g.kept.sum())}; bị loại: " +
                  ", ".join(f"{m} (N_total={n})" for m, n, k in g[["muscle", "N_total", "kept"]].values if not k))
    print(f"  Tổng trial Bicep giữ lại = {int(bic.kept.sum())} (gốc {len(bic)})")
    sel_d = (sel["G12_selBicep"] - sel["G12_sel12"])
    folds = pd.DataFrame({"n_reps_bicep": nB, "n_reps_all": nA, "A": A, "A_nonB": A_nonB, "B": B, "C": C,
                          "BminusA": B - A, "CminusB": C - B, "BminusAnonB": B - A_nonB,
                          "selBicep_minus_sel12": sel_d, "one_bicep_trial": [s in one for s in A.index]})
    print(folds.round(2).to_string())
    print(f"\n  Số rep Bicep mỗi fold: min {nB.min()} (S{nB.idxmin()}), max {nB.max()} (S{nB.idxmax()}), "
          f"tỉ lệ {nB.max()/nB.min():.1f}×")
    for col in ("BminusA", "CminusB", "selBicep_minus_sel12"):
        r, p = spearmanr(folds.n_reps_bicep, folds[col].abs())
        print(f"  Spearman(số rep Bicep, |{col}|) = {r:+.3f} (p = {p:.3f}, n = 13, mô tả)")

    # ── 5. Trọng số số rep ────────────────────────────────────────────────
    w_all, w_B = nA.values, nB.values
    summ = pd.DataFrame([
        {"row": "A", "unweighted": A.mean(), "rep_weighted": np.average(A, weights=w_all), "pooled_rows": rmse(pa.y_true, pa.y_pred)},
        {"row": "A_nonB", "unweighted": A_nonB.mean(), "rep_weighted": np.average(A_nonB, weights=nNonB.values),
         "pooled_rows": rmse(pa[~isB].y_true, pa[~isB].y_pred)},
        {"row": "B", "unweighted": B.mean(), "rep_weighted": np.average(B, weights=w_B), "pooled_rows": rmse(pa[isB].y_true, pa[isB].y_pred)},
        {"row": "C", "unweighted": C.mean(), "rep_weighted": np.average(C, weights=w_B), "pooled_rows": rmse(pc.y_true, pc.y_pred)},
        {"row": "naive_A", "unweighted": np.mean(naive_A)},
        {"row": "naive_matched_B", "unweighted": np.mean(naive_B)},
        {"row": "naive_bicep_trained", "unweighted": np.mean(naive_Bb)},
        {"row": "std_FCF_12", "unweighted": y12.std() * 100},
        {"row": "std_FCF_bicep", "unweighted": yB.std() * 100},
        {"row": "std_FCF_nonbicep", "unweighted": yNB.std() * 100},
        {"row": "jk_se_BminusA", "unweighted": se_BA},
        {"row": "jk_se_CminusB", "unweighted": se_CB},
    ])
    print("\n=== 5. TRUNG BÌNH KHÔNG TRỌNG SỐ (headline) vs TRỌNG SỐ SỐ REP vs GỘP HÀNG ===")
    print(summ.round(2).to_string(index=False))

    jk.to_csv(os.path.join(RES, "decompose_bicep_diag_jackknife.csv"), index=False)
    folds.to_csv(os.path.join(RES, "decompose_bicep_diag_folds.csv"))
    summ.to_csv(os.path.join(RES, "decompose_bicep_diag_summary.csv"), index=False)
    print("\nĐã ghi 3 file decompose_bicep_diag_*.csv")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
