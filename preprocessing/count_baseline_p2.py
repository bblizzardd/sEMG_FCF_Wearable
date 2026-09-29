"""
Bộ đếm rep trên Zenodo: G12 có hơn một đối thủ triển khai được không
====================================================================
Khai báo đầy đủ (viết và khoá TRƯỚC khi chạy) ở handoff/DECISION_NOTES_count_baseline.md.

Cấu hình, cùng 10 318 hàng giao thức 2, LOSO 13 fold:
  naive           trung bình FCF train
  count_k         trung bình FCF train tại cùng rep_idx (lùi về naive)
  count_k_muscle  trung bình FCF train tại cùng (rep_idx, muscle) (lùi về count_k)
  G12             36 cột nhóm mRMR in-fold (tái lập 24.33)
  G12+k           36 cột + rep_idx
  G12+k_ctrl      như G12+k, khối sEMG xáo trong trial, rep_idx giữ nguyên

HỌ GIẢ THUYẾT H-COUNT (m = 3, Holm step-down), expected_sign dương cả ba:
  H1  count_k_muscle − G12
  H2  count_k_muscle − G12+k
  H3  G12+k_ctrl − G12+k

DỰ ĐOÁN (agent): count_k 19–23; count_k_muscle ±1 quanh count_k; bộ đếm thắng G12
2–4pp; G12+k 18–21; G12+k_ctrl bằng bộ đếm hoặc kém ≤ 1pp.

Output (file mới): data/results/count_baseline_p2.csv, _folds.csv, _diffs.csv

Usage:
    python count_baseline_p2.py
"""

import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from decompose_bicep_p2 import cluster_boot
from eval_protocols import TARGET_SPECS, _fit_predict, compare_paired
from g12_bicep_v2b import go_bootstrap
from grouped_mrmr_p2 import fold_orders, group_cols
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, naive_loso, prepare
from verdict import EXPECT_POSITIVE, from_compare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_A = os.path.join(RESULTS_DIR, "threshold_baseline_p2_folds.csv")
OUT = os.path.join(RESULTS_DIR, "count_baseline_p2.csv")
OUT_FOLDS = os.path.join(RESULTS_DIR, "count_baseline_p2_folds.csv")
OUT_DIFFS = os.path.join(RESULTS_DIR, "count_baseline_p2_diffs.csv")

K = 12
N_ROWS, N_FOLDS = 10318, 13
NAIVE_REF = 27.760217455672926
KEYS = ["subject", "trial", "rep_idx"]
ALPHA = 0.05


def rmse(y, p):
    return float(np.sqrt(np.mean((y - p) ** 2)) * 100)


def counters(df):
    """RMSE theo fold của count_k và count_k_muscle, kèm số hàng phải lùi."""
    rk, rkm, fb_k, fb_km, allp = {}, {}, 0, 0, []
    for s in sorted(df["subject"].unique()):
        tr, te = df[df["subject"] != s], df[df["subject"] == s]
        mu = tr[TARGET].mean()
        pk = te["rep_idx"].map(tr.groupby("rep_idx")[TARGET].mean())
        fb_k += int(pk.isna().sum())
        pk = pk.fillna(mu)
        cell = tr.groupby(["rep_idx", "muscle"])[TARGET].mean()
        idx = pd.MultiIndex.from_arrays([te["rep_idx"], te["muscle"]])
        pkm = pd.Series(cell.reindex(idx).to_numpy(), index=te.index)
        fb_km += int(pkm.isna().sum())
        pkm = pkm.fillna(pk)
        assert pk.notna().all() and pkm.notna().all()
        rk[s] = rmse(te[TARGET].to_numpy(), pk.to_numpy())
        rkm[s] = rmse(te[TARGET].to_numpy(), pkm.to_numpy())
    return pd.Series(rk).sort_index(), pd.Series(rkm).sort_index(), fb_k, fb_km


def rf_folds(df, orders, extra):
    spec = TARGET_SPECS[TARGET]
    res, ncols = {}, {}
    for subj, order in orders.items():
        base_cols = [c for g in order[:K] for c in group_cols(g)]
        assert "rep_idx" not in base_cols
        cols = base_cols + extra
        tr, te = df[df["subject"] != subj], df[df["subject"] == subj]
        y_pred = _fit_predict(RandomForestRegressor, RF_KWARGS,
                              tr[cols].values, tr[TARGET].values, te[cols].values,
                              y_range=spec["y_range"])
        assert np.isfinite(y_pred).all()
        res[subj] = rmse(te[TARGET].values, y_pred)
        ncols[subj] = len(cols)
    return pd.Series(res).sort_index(), ncols


def as_res(series):
    return pd.DataFrame({"test_subject": series.index, "rmse": series.values})


def main():
    t0 = time.time()
    for p in (OUT, OUT_FOLDS, OUT_DIFFS):
        assert not os.path.exists(p), f"không ghi đè {p}"
    print("=" * 84)
    print("BỘ ĐẾM REP TRÊN ZENODO — naive / bộ đếm / G12 / G12+k / G12+k_ctrl, giao thức 2")
    print("=" * 84)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    _, real = prepare(df_raw, shuffled=False)
    _, ctrl = prepare(df_raw, shuffled=True)

    orders = fold_orders(real, list(ALL_BASE), verbose=False)[0]
    print(f"  thứ tự nhóm xong   [{time.time()-t0:.0f}s]")
    r_nv = naive_loso(real).set_index("test_subject")["rmse"].sort_index()
    r_k, r_km, fb_k, fb_km = counters(real)
    r_g12, nc_g12 = rf_folds(real, orders, [])
    print(f"  G12 xong           [{time.time()-t0:.0f}s]")
    r_g12k, nc_g12k = rf_folds(real, orders, ["rep_idx"])
    print(f"  G12+k xong         [{time.time()-t0:.0f}s]")
    r_ctrl, nc_ctrl = rf_folds(ctrl, orders, ["rep_idx"])
    print(f"  G12+k_ctrl xong    [{time.time()-t0:.0f}s]")

    # ── ASSERT trước khi in bất kỳ con số / phán quyết nào ─────────────────
    assert len(real) == N_ROWS and len(ctrl) == N_ROWS
    assert real["subject"].nunique() == N_FOLDS == ctrl["subject"].nunique()
    ka = real[KEYS].sort_values(KEYS).reset_index(drop=True)
    kb = ctrl[KEYS].sort_values(KEYS).reset_index(drop=True)
    assert ka.equals(kb), "tập hàng control khác nhánh thật"
    assert (np.abs(real[TARGET] - real["rep_idx"] / real["N_total"]) <= 1e-12).all()
    assert real.groupby(["subject", "trial"])["muscle"].nunique().max() == 1
    assert (real["rep_idx"] > 3).all()
    series = {"naive": r_nv, "count_k": r_k, "count_k_muscle": r_km,
              "G12": r_g12, "G12+k": r_g12k, "G12+k_ctrl": r_ctrl}
    idx = list(r_nv.index)
    for name, sr in series.items():
        assert len(sr) == N_FOLDS and list(sr.index) == idx, name
    assert set(nc_g12.values()) == {36}, nc_g12
    assert set(nc_g12k.values()) == {37} and set(nc_ctrl.values()) == {37}
    pa = pd.read_csv(PRIOR_A, float_precision="round_trip")
    pa = pa[pa.config == "G12_v2b"].set_index("test_subject")["rmse"].sort_index()
    assert list(pa.index) == idx
    assert np.allclose(r_g12.values, pa.values, atol=1e-9, rtol=0), "G12 không tái lập 24.33"
    assert np.isclose(r_nv.mean(), NAIVE_REF, atol=1e-9, rtol=0)

    # ── Bảng chính ─────────────────────────────────────────────────────────
    nv = r_nv.values
    print(f"\n  hàng test phải lùi: count_k {fb_k}/{N_ROWS}, count_k_muscle {fb_km}/{N_ROWS}")
    print(f"\n{'cấu hình':16s}{'#cột':>6s}{'RMSE':>8s}{'CI 95%':>18s}{'hơn naive':>11s}{'CI 95%':>18s}{'trung vị':>10s}")
    rows = []
    ncol = {"naive": 0, "count_k": 1, "count_k_muscle": 2, "G12": 36, "G12+k": 37, "G12+k_ctrl": 37}
    for name, sr in series.items():
        v = sr.values
        lo, hi = cluster_boot(v)
        if name == "naive":
            g, glo, ghi = 0.0, np.nan, np.nan
        else:
            g = (nv.mean() - v.mean()) / nv.mean() * 100
            glo, ghi = go_bootstrap(nv, v)
        print(f"{name:16s}{ncol[name]:>6d}{v.mean():>8.2f}   [{lo:5.2f}, {hi:5.2f}]"
              f"{g:>11.2f}   [{glo:6.2f}, {ghi:6.2f}]{np.median(v):>10.2f}")
        rows.append({"config": name, "n_inputs": ncol[name], "rmse": v.mean(), "rmse_ci_lo": lo,
                     "rmse_ci_hi": hi, "vs_naive_pct": g, "vs_naive_ci_lo": glo,
                     "vs_naive_ci_hi": ghi, "median": float(np.median(v))})

    # ── Hiệu mô tả kèm CI cluster ─────────────────────────────────────────
    print("\n--- Hiệu RMSE (a − b), CI cluster bootstrap theo subject, số fold a < b ---")
    diffs = [("G12", "count_k"), ("G12", "count_k_muscle"), ("G12+k", "count_k"),
             ("G12+k", "count_k_muscle"), ("G12+k", "G12"), ("G12+k", "G12+k_ctrl"),
             ("G12+k_ctrl", "count_k_muscle"), ("count_k_muscle", "count_k")]
    drows = []
    for a, b in diffs:
        d = series[a].values - series[b].values
        lo, hi = cluster_boot(d)
        print(f"  {a:>14s} − {b:<15s} {d.mean():+6.2f}  [{lo:+6.2f}, {hi:+6.2f}]  "
              f"trung vị {np.median(d):+6.2f}  a<b ở {(d < 0).sum()}/13")
        drows.append({"a": a, "b": b, "delta": d.mean(), "ci_lo": lo, "ci_hi": hi,
                      "median": float(np.median(d)), "n_a_better": int((d < 0).sum())})

    # ── Họ H-COUNT, Holm step-down ────────────────────────────────────────
    print("\n--- HỌ H-COUNT (m = 3, Holm step-down) ---")
    fam = [("H1", "count_k_muscle", "G12", "G12 chỉ sEMG hơn bộ đếm (k, cơ)"),
           ("H2", "count_k_muscle", "G12+k", "sEMG cộng k hơn bộ đếm (k, cơ)"),
           ("H3", "G12+k_ctrl", "G12+k", "sEMG thật thêm thông tin trên nền k, cùng learner")]
    cmps = [(h, lbl, compare_paired(as_res(series[a]), as_res(series[b]), a, b))
            for h, a, b, lbl in fam]
    m, stop, verdicts = len(cmps), False, {}
    for rank, (h, lbl, cm) in enumerate(sorted(cmps, key=lambda x: x[2]["p_value"])):
        alpha = 0.0 if stop else ALPHA / (m - rank)
        v = from_compare(cm, EXPECT_POSITIVE, alpha=alpha, claim=f"{h}: {lbl}")
        print(v)
        if not (cm["p_value"] < alpha):
            stop = True
        verdicts[h] = (str(v), cm["p_value"], alpha)

    print("\n--- Đối chiếu dự đoán khai trước (mục 5) ---")
    mk, mkm = r_k.mean(), r_km.mean()
    best_counter = min(mk, mkm)
    checks = [
        ("count_k trong [19, 23]", 19 <= mk <= 23, f"{mk:.2f}"),
        ("count_k_muscle trong ±1 quanh count_k", abs(mkm - mk) <= 1, f"{mkm:.2f}"),
        ("bộ đếm thắng G12 2–4pp", 2 <= r_g12.mean() - best_counter <= 4,
         f"G12 − bộ đếm tốt nhất = {r_g12.mean() - best_counter:+.2f}"),
        ("G12+k trong [18, 21]", 18 <= r_g12k.mean() <= 21, f"{r_g12k.mean():.2f}"),
        ("G12+k thấp hơn bộ đếm 1–3pp", 1 <= best_counter - r_g12k.mean() <= 3,
         f"{best_counter - r_g12k.mean():+.2f}"),
        ("G12+k_ctrl − count_k_muscle trong [0, 1]", 0 <= r_ctrl.mean() - mkm <= 1,
         f"{r_ctrl.mean() - mkm:+.2f}"),
        ("[trưởng nhóm] bộ đếm hơn naive ít hơn nhiều 55.8%",
         (nv.mean() - best_counter) / nv.mean() * 100 < 55.8,
         f"{(nv.mean() - best_counter) / nv.mean() * 100:.2f}%"),
    ]
    for name, ok, val in checks:
        print(f"  {'ĐÚNG' if ok else 'SAI '}  {name:45s} {val}")

    out = pd.DataFrame(rows)
    for h, (vs, p, a) in verdicts.items():
        out.loc[len(out)] = {"config": h, "median": np.nan}
        out.loc[out.index[-1], ["verdict", "p_value", "alpha_holm"]] = [vs, p, a]
    out.to_csv(OUT, index=False)
    pd.DataFrame({"test_subject": idx, **{k: v.values for k, v in series.items()}}).to_csv(
        OUT_FOLDS, index=False)
    pd.DataFrame(drows).to_csv(OUT_DIFFS, index=False)
    print(f"\n  ghi: {OUT}\n       {OUT_FOLDS}\n       {OUT_DIFFS}   [{time.time()-t0:.0f}s]")


if __name__ == "__main__":
    main()
