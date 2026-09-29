"""
Neo nhiễm mỏi: lợi ích của neo có tan biến theo độ phủ 3/N không?
=================================================================
Khai báo đầy đủ (viết và khoá TRƯỚC khi chạy): handoff/DECISION_NOTES_slice_probe.md
mục 11 (11.2 thiết kế, 11.3 dự đoán, 11.4 phạm vi).

Điểm mấu chốt: chạy LOSO THƯỜNG, không bỏ dải. Mọi cơ đều có trong train, nên
confound dải × cơ của mục 8.7 biến mất gần hết.

A — không mô hình: hình dạng mỏi theo FCF (z của MNF_mean trong trial, trung vị
    theo decile FCF). Báo % tổng dịch chuyển đã xảy ra tại FCF = 0.1 và 0.25.
B — quyết định: G12_raw (12 cột THÔ của đúng 12 nhóm đã chọn) so với G12 (36 cột
    neo). Lợi ích của neo theo trial, theo tam phân vị N_total, và hệ số hồi quy
    theo độ phủ 3/N có biến giả cơ.
C — CI cho MỌI cặp trong bảng RIR, 5 cấu hình × 3 mức lọc train.

Output (file mới): data/results/anchor_coverage_p2.csv, _trials.csv, _rirci.csv

Usage:
    python anchor_coverage_p2.py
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
from eval_protocols import TARGET_SPECS, _fit_predict
from grouped_mrmr_p2 import fold_orders, group_cols
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, prepare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR = os.path.join(RESULTS_DIR, "count_baseline_p2_folds.csv")
OUT = os.path.join(RESULTS_DIR, "anchor_coverage_p2.csv")
OUT_TR = os.path.join(RESULTS_DIR, "anchor_coverage_p2_trials.csv")
OUT_RIR = os.path.join(RESULTS_DIR, "anchor_coverage_p2_rirci.csv")

K = 12
BASELINE_N = 3
N_ROWS, N_FOLDS, N_TRIALS = 10318, 13, 141
NAIVE_REF = 27.760217455672926
SHAPE_COL = "MNF_mean"
RIR_TARGET, RIR_THR, N_NEAR = "RIR_clipped", 10, 1409
TRAIN_FILTERS = [None, 0.5, 0.7]
RIR_CFGS = ["naive", "count_k", "count_k_muscle", "G12", "G12+k"]
BAND_ROWS = {"S": 1100, "M": 2508, "L": 6710}


def counter_preds(df, target, tm=None):
    n = len(df)
    out = {k: np.full(n, np.nan) for k in ("naive", "count_k", "count_k_muscle")}
    for s in sorted(df["subject"].unique()):
        trm = df["subject"] != s
        if tm is not None:
            trm = trm & tm
        tr, te = df[trm], df[df["subject"] == s]
        i = te.index.to_numpy()
        mu = tr[target].mean()
        pk = te["rep_idx"].map(tr.groupby("rep_idx")[target].mean()).fillna(mu)
        cell = tr.groupby(["rep_idx", "muscle"])[target].mean()
        idx = pd.MultiIndex.from_arrays([te["rep_idx"], te["muscle"]])
        pkm = pd.Series(cell.reindex(idx).to_numpy(), index=te.index).fillna(pk)
        out["naive"][i], out["count_k"][i] = mu, pk.to_numpy()
        out["count_k_muscle"][i] = pkm.to_numpy()
    for v in out.values():
        assert np.isfinite(v).all()
    return out


def rf_preds(df, orders, cols_fn, target=TARGET, tm=None):
    spec = TARGET_SPECS[target]
    preds, ncols = np.full(len(df), np.nan), set()
    for subj, order in orders.items():
        cols = cols_fn(order)
        ncols.add(len(cols))
        trm = df["subject"] != subj
        if tm is not None:
            trm = trm & tm
        tr, te = df[trm], df[df["subject"] == subj]
        preds[te.index.to_numpy()] = _fit_predict(
            RandomForestRegressor, RF_KWARGS, tr[cols].to_numpy(),
            tr[target].to_numpy(), te[cols].to_numpy(), y_range=spec["y_range"])
    assert np.isfinite(preds).all()
    return preds, ncols


def fold_stat(df, preds, target, mask, kind="rmse", scale=100.0):
    m, subj = np.asarray(mask), df["subject"].to_numpy()
    y = df[target].to_numpy()
    out = {}
    for s in sorted(df["subject"].unique()):
        sel = m & (subj == s)
        e = y[sel] - preds[sel]
        out[s] = float(np.sqrt(np.mean(e ** 2)) * scale) if kind == "rmse" \
            else float(np.mean(np.abs(e)) * scale)
    return pd.Series(out).sort_index()


def main():
    t0 = time.time()
    for p in (OUT, OUT_TR, OUT_RIR):
        assert not os.path.exists(p), f"không ghi đè {p}"
    print("=" * 90)
    print("NEO NHIỄM MỎI — lợi ích của neo theo độ phủ 3/N, LOSO THƯỜNG (không bỏ dải)")
    print("=" * 90)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    _, real = prepare(df_raw, shuffled=False)
    real = real.reset_index(drop=True)
    orders = fold_orders(real, list(ALL_BASE), verbose=False)[0]
    print(f"  thứ tự nhóm xong   [{time.time()-t0:.0f}s]")

    assert len(real) == N_ROWS and real["subject"].nunique() == N_FOLDS
    assert (real["rep_idx"] > BASELINE_N).all()
    assert (np.abs(real[TARGET] - real["rep_idx"] / real["N_total"]) <= 1e-12).all()
    tk = real.groupby(["subject", "trial"])
    assert len(tk) == N_TRIALS and tk["muscle"].nunique().max() == 1

    # ══ A — hình dạng mỏi theo FCF, không mô hình ═════════════════════════
    # Dùng CẢ rep baseline cho phép mô tả này (không phải đặc trưng, không chấm điểm):
    # cần rep 1 để biết điểm xuất phát.
    full = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False).copy()
    full["FCF_chk"] = full["rep_idx"] / full["N_total"]
    assert (np.abs(full[TARGET] - full["FCF_chk"]) <= 1e-12).all()
    g = full.groupby(["subject", "trial"])[SHAPE_COL]
    z = (full[SHAPE_COL] - g.transform("mean")) / g.transform("std")
    ok = np.isfinite(z)
    dec = np.clip((full.loc[ok, TARGET] * 10).astype(int), 0, 9)
    curve = pd.Series(z[ok].to_numpy()).groupby(dec.to_numpy()).median()
    lo, hi = curve.iloc[0], curve.iloc[-1]
    frac = (curve - lo) / (hi - lo)
    print(f"\nA — hình dạng mỏi: z của {SHAPE_COL} trong trial, trung vị theo decile FCF")
    print("  decile FCF :" + "".join(f"{i/10+0.05:>7.2f}" for i in range(10)))
    print("  z trung vị :" + "".join(f"{v:>7.2f}" for v in curve.values))
    print("  % tổng dịch:" + "".join(f"{v*100:>7.0f}" for v in frac.values))
    f10 = float(np.interp(0.10, np.arange(10) / 10 + 0.05, frac.values))
    f25 = float(np.interp(0.25, np.arange(10) / 10 + 0.05, frac.values))
    print(f"  → % tổng dịch chuyển đã xảy ra tại FCF = 0.10: {f10*100:.1f}%"
          f" | tại FCF = 0.25: {f25*100:.1f}%")
    print(f"  (tuyến tính sẽ cho 10% và 25%; lõm < ; lồi >)")

    # ══ B — lợi ích của neo, LOSO thường ══════════════════════════════════
    anch = lambda o: [c for g_ in o[:K] for c in group_cols(g_)]
    raw = lambda o: list(o[:K])
    p_anch, nc_a = rf_preds(real, orders, anch)
    print(f"  G12 (neo) xong     [{time.time()-t0:.0f}s]")
    p_raw, nc_r = rf_preds(real, orders, raw)
    print(f"  G12_raw xong       [{time.time()-t0:.0f}s]")
    assert nc_a == {36} and nc_r == {12}

    fa = fold_stat(real, p_anch, TARGET, np.ones(len(real), bool))
    prior = pd.read_csv(PRIOR, float_precision="round_trip").set_index(
        "test_subject").sort_index()
    assert np.allclose(fa.values, prior["G12"].values, atol=1e-9, rtol=0), \
        "G12 không tái lập 24.33"
    print(f"\nB — G12 tái lập {fa.mean():.2f}; G12_raw = "
          f"{fold_stat(real, p_raw, TARGET, np.ones(len(real), bool)).mean():.2f}")

    tr = real.groupby(["subject", "trial"])
    rows = []
    for (s, t), idx in tr.groups.items():
        i = np.asarray(idx)
        y = real.loc[i, TARGET].to_numpy()
        N = int(real.loc[i, "N_total"].iloc[0])
        rows.append({
            "subject": s, "trial": t, "muscle": real.loc[i, "muscle"].iloc[0],
            "N_total": N, "n_rows": len(i), "coverage": BASELINE_N / N,
            "rmse_anchored": float(np.sqrt(np.mean((y - p_anch[i]) ** 2)) * 100),
            "rmse_raw": float(np.sqrt(np.mean((y - p_raw[i]) ** 2)) * 100)})
    T = pd.DataFrame(rows)
    T["anchor_benefit"] = T["rmse_raw"] - T["rmse_anchored"]
    assert len(T) == N_TRIALS and T["n_rows"].sum() == N_ROWS

    q1, q2 = np.percentile(T["N_total"].to_numpy(), [100 / 3, 200 / 3])
    T["band"] = np.where(T.N_total <= q1, "S", np.where(T.N_total <= q2, "M", "L"))
    assert T.groupby("band")["n_rows"].sum().to_dict() == BAND_ROWS

    print("\n  lợi ích của neo theo tam phân vị N_total (LOSO thường, cơ KHÔNG bị bỏ):")
    print(f"{'dải':>5s}{'#trial':>8s}{'N':>12s}{'phủ 3/N':>9s}{'G12_raw':>9s}"
          f"{'G12':>8s}{'lợi ích':>10s}{'CI 95%':>18s}")
    for b in ("S", "M", "L"):
        d = T[T.band == b]
        # CI cluster theo subject trên trung bình lợi ích của trial
        per_s = d.groupby("subject")["anchor_benefit"].mean().to_numpy()
        clo, chi = cluster_boot(per_s)
        print(f"{b:>5s}{len(d):>8d}{d.N_total.min():>6d}-{d.N_total.max():<5d}"
              f"{d.coverage.mean():>9.3f}{d.rmse_raw.mean():>9.2f}"
              f"{d.rmse_anchored.mean():>8.2f}{d.anchor_benefit.mean():>10.2f}"
              f"   [{clo:+6.2f},{chi:+6.2f}]")
        rows_out = {"part": "B_band", "band": b, "n_trials": len(d),
                    "coverage": d.coverage.mean(), "rmse_raw": d.rmse_raw.mean(),
                    "rmse_anchored": d.rmse_anchored.mean(),
                    "benefit": d.anchor_benefit.mean(), "ci_lo": clo, "ci_hi": chi}
        rows.append(rows_out)

    # hồi quy: lợi ích ~ độ phủ + biến giả cơ, CI cluster bootstrap theo subject
    X = pd.get_dummies(T["muscle"], drop_first=True).astype(float)
    X.insert(0, "coverage", T["coverage"].to_numpy())
    X.insert(0, "const", 1.0)
    Xv, yv = X.to_numpy(), T["anchor_benefit"].to_numpy()
    beta = np.linalg.lstsq(Xv, yv, rcond=None)[0][1]
    beta_nc = np.linalg.lstsq(np.c_[np.ones(len(T)), T["coverage"]], yv,
                              rcond=None)[0][1]
    subs = T["subject"].to_numpy()
    uniq = np.unique(subs)
    rng = np.random.default_rng(42)
    bs = []
    for _ in range(5000):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        sel = np.concatenate([np.flatnonzero(subs == u) for u in pick])
        Xb = Xv[sel]
        keep = Xb.std(axis=0) > 0
        keep[0] = True
        try:
            bs.append(np.linalg.lstsq(Xb[:, keep], yv[sel], rcond=None)[0][1])
        except np.linalg.LinAlgError:
            pass
    blo, bhi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    print(f"\n  hệ số hồi quy lợi_ích ~ độ_phủ: {beta:+.2f} [{blo:+.2f}, {bhi:+.2f}] "
          f"(có biến giả cơ, {len(bs)}/5000 mẫu hợp lệ)")
    print(f"  cùng hệ số KHÔNG kiểm soát cơ: {beta_nc:+.2f}")
    print(f"  độ phủ chạy từ {T.coverage.min():.3f} đến {T.coverage.max():.3f}"
          f" ⇒ tầm ảnh hưởng {beta*(T.coverage.max()-T.coverage.min()):+.2f}pp")
    rows.append({"part": "B_slope", "beta_coverage": beta, "ci_lo": blo, "ci_hi": bhi,
                 "beta_no_muscle_ctrl": beta_nc})

    print("\n--- Đối chiếu dự đoán khai trước (mục 11.3) ---")
    bS, bM, bL = (T[T.band == b].anchor_benefit.mean() for b in ("S", "M", "L"))
    checks = [
        ("A: % dịch tại FCF=0.1 trong [8, 18]", 8 <= f10 * 100 <= 18, f"{f10*100:.1f}%"),
        ("B: lợi ích ≤ +1pp ở dải S", bS <= 1, f"{bS:+.2f}"),
        ("B: lợi ích ≥ +2pp ở dải M và L", bM >= 2 and bL >= 2, f"{bM:+.2f} {bL:+.2f}"),
        ("B: G12_raw(S) trong [26, 30]",
         26 <= T[T.band == "S"].rmse_raw.mean() <= 30,
         f"{T[T.band=='S'].rmse_raw.mean():.2f}"),
        ("B: G12(S) trong [25, 29]",
         25 <= T[T.band == "S"].rmse_anchored.mean() <= 29,
         f"{T[T.band=='S'].rmse_anchored.mean():.2f}"),
        ("B: hệ số theo độ phủ âm", beta < 0, f"{beta:+.2f}"),
    ]
    for name, okk, val in checks:
        print(f"  {'ĐÚNG' if okk else 'SAI '}  {name:38s} {val}")

    # ══ C — CI cho mọi cặp trong bảng RIR ═════════════════════════════════
    print("\n" + "=" * 90)
    print("C — BẢNG RIR: MAE theo fold và CI cluster cho MỌI cặp")
    print("=" * 90)
    near = (real[RIR_TARGET] < RIR_THR).to_numpy()
    assert near.sum() == N_NEAR
    rir_rows = []
    for thr in TRAIN_FILTERS:
        tm = None if thr is None else (real["FCF"] > thr)
        tag = "không" if thr is None else f"FCF>{thr}"
        pr = dict(counter_preds(real, RIR_TARGET, tm))
        pr["G12"], nca = rf_preds(real, orders, anch, target=RIR_TARGET, tm=tm)
        pr["G12+k"], ncb = rf_preds(
            real, orders, lambda o: anch(o) + ["rep_idx"], target=RIR_TARGET, tm=tm)
        assert nca == {36} and ncb == {37}
        fm = {c: fold_stat(real, pr[c], RIR_TARGET, near, kind="mae", scale=1.0)
              for c in RIR_CFGS}
        print(f"\n  lọc train = {tag}")
        for c in RIR_CFGS:
            lo_, hi_ = cluster_boot(fm[c].values)
            print(f"    {c:>16s}  MAE {fm[c].mean():.3f}  [{lo_:.3f}, {hi_:.3f}]")
            rir_rows.append({"train_filter": tag, "config": c, "mae": fm[c].mean(),
                             "ci_lo": lo_, "ci_hi": hi_})
        for a, b_ in (("count_k", "G12"), ("count_k_muscle", "G12"),
                      ("count_k", "G12+k"), ("count_k_muscle", "G12+k"),
                      ("naive", "G12"), ("count_k_muscle", "count_k")):
            d = fm[a].values - fm[b_].values
            lo_, hi_ = cluster_boot(d)
            star = "  *" if (lo_ > 0 or hi_ < 0) else ""
            print(f"      Δ {a:>14s} − {b_:<10s} {d.mean():+.3f} "
                  f"[{lo_:+.3f}, {hi_:+.3f}]  {b_} tốt hơn ở {(d>0).sum():2d}/13{star}")
            rir_rows.append({"train_filter": tag, "config": f"delta_{a}_minus_{b_}",
                             "mae": d.mean(), "ci_lo": lo_, "ci_hi": hi_,
                             "n_folds_b_better": int((d > 0).sum())})
        print(f"    [{time.time()-t0:.0f}s]")

    pd.DataFrame([r for r in rows if isinstance(r, dict) and "part" in r]).to_csv(
        OUT, index=False)
    T.to_csv(OUT_TR, index=False)
    pd.DataFrame(rir_rows).to_csv(OUT_RIR, index=False)
    print(f"\n  ghi: {OUT}\n       {OUT_TR}\n       {OUT_RIR}   [{time.time()-t0:.0f}s]")


if __name__ == "__main__":
    main()
