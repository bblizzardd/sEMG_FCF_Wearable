"""
P1 — bỏ một dải N_total, và phán quyết họ H-SLICE
==================================================
Khai báo đầy đủ (viết và khoá TRƯỚC khi chạy): handoff/DECISION_NOTES_slice_probe.md
mục 2 (thiết kế), mục 4 (họ H-SLICE), mục 5.1 (dự đoán), mục 7 (assert).

Lồng LOSO × bỏ dải: với mỗi dải test C và mỗi subject s,
  train = {subject ≠ s} ∩ {dải ≠ C},  test = {subject = s} ∩ {dải = C}.
Mỗi hàng được chấm đúng một lần. Thứ tự nhóm mRMR chọn LẠI trong từng dải test,
trên tập train đã bỏ dải, in-fold theo subject.

HỌ H-SLICE (m = 3, Holm step-down), expected_sign dương cả ba:
  S1  naive(S) − G12(S)                         sEMG còn hơn naive khi N ngoài phân bố
  S2  count_k_muscle(gộp) − G12(gộp)            sEMG hơn bộ đếm dưới dịch chuyển N
  S3  G12+k_ctrl − G12+k trong bin (0.8, 1.0]   (đọc từ slice_bins_p2_binfolds.csv)

Output (file mới): data/results/slice_band_p2.csv, _folds.csv, _family.csv

Usage:
    python slice_band_p2.py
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
from eval_protocols import _fit_predict, compare_paired
from g12_bicep_v2b import go_bootstrap
from grouped_mrmr_p2 import fold_orders, group_cols
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, prepare
from verdict import EXPECT_POSITIVE, from_compare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
BINFOLDS = os.path.join(RESULTS_DIR, "slice_bins_p2_binfolds.csv")
OUT = os.path.join(RESULTS_DIR, "slice_band_p2.csv")
OUT_FOLDS = os.path.join(RESULTS_DIR, "slice_band_p2_folds.csv")
OUT_FAM = os.path.join(RESULTS_DIR, "slice_band_p2_family.csv")

K = 12
N_ROWS, N_FOLDS = 10318, 13
N_TRIALS = 141
BANDS = ["S", "M", "L"]
BAND_TRIALS = {"S": 47, "M": 47, "L": 47}
BAND_ROWS = {"S": 1100, "M": 2508, "L": 6710}
BIN5 = "(0.8,1.0]"
ALPHA = 0.05
CFGS = ["naive", "count_k", "count_k_muscle", "RF_k",
        "G12", "G12_ctrl", "G12+k", "G12+k_ctrl"]


def assign_bands(df):
    tr = df.groupby(["subject", "trial"])["N_total"].first()
    q1, q2 = np.percentile(tr.to_numpy(), [100 / 3, 200 / 3])
    n = df["N_total"].to_numpy()
    return np.where(n <= q1, "S", np.where(n <= q2, "M", "L")), q1, q2, tr


def band_counters(df, bands):
    n = len(df)
    out = {k: np.full(n, np.nan) for k in ("naive", "count_k", "count_k_muscle")}
    fb = {C: {"count_k": 0, "count_k_muscle": 0, "n": 0} for C in BANDS}
    subj = df["subject"].to_numpy()
    for C in BANDS:
        inC = bands == C
        for s in sorted(df["subject"].unique()):
            trm, tem = (subj != s) & ~inC, (subj == s) & inC
            tr, te = df[trm], df[tem]
            fb[C]["n"] += len(te)
            mu = tr[TARGET].mean()
            pk = te["rep_idx"].map(tr.groupby("rep_idx")[TARGET].mean())
            fb[C]["count_k"] += int(pk.isna().sum())
            pk = pk.fillna(mu)
            cell = tr.groupby(["rep_idx", "muscle"])[TARGET].mean()
            idx = pd.MultiIndex.from_arrays([te["rep_idx"], te["muscle"]])
            pkm = pd.Series(cell.reindex(idx).to_numpy(), index=te.index)
            fb[C]["count_k_muscle"] += int(pkm.isna().sum())
            pkm = pkm.fillna(pk)
            out["naive"][tem] = mu
            out["count_k"][tem] = pk.to_numpy()
            out["count_k_muscle"][tem] = pkm.to_numpy()
    for v in out.values():
        assert np.isfinite(v).all()
    return out, fb


def band_rf(df, bands, orders_by_band, extra=None, fixed_cols=None):
    """Mỗi hàng chấm đúng một lần, khi dải của nó bị bỏ."""
    preds = np.full(len(df), np.nan)
    subj = df["subject"].to_numpy()
    ncols, ntrain = set(), {}
    for C in BANDS:
        inC = bands == C
        for s in sorted(df["subject"].unique()):
            trm, tem = (subj != s) & ~inC, (subj == s) & inC
            assert tem.sum() > 0 and trm.sum() > 0
            if fixed_cols is not None:
                cols = list(fixed_cols)
            else:
                base = [c for g in orders_by_band[C][s][:K] for c in group_cols(g)]
                assert "rep_idx" not in base
                cols = base + list(extra or [])
            ncols.add(len(cols))
            ntrain[(C, s)] = int(trm.sum())
            preds[tem] = _fit_predict(
                RandomForestRegressor, RF_KWARGS,
                df.loc[trm, cols].to_numpy(), df.loc[trm, TARGET].to_numpy(),
                df.loc[tem, cols].to_numpy(), y_range=(0.0, 1.0))
    assert np.isfinite(preds).all()
    return preds, ncols, ntrain


def fold_rmse(df, preds, mask=None):
    m = np.ones(len(df), bool) if mask is None else np.asarray(mask)
    subj, y = df["subject"].to_numpy(), df[TARGET].to_numpy()
    return pd.Series({s: float(np.sqrt(np.mean((y[m & (subj == s)]
                                                - preds[m & (subj == s)]) ** 2)) * 100)
                      for s in sorted(df["subject"].unique())}).sort_index()


def as_res(sr):
    return pd.DataFrame({"test_subject": sr.index, "rmse": sr.values})


def main():
    t0 = time.time()
    for p in (OUT, OUT_FOLDS, OUT_FAM):
        assert not os.path.exists(p), f"không ghi đè {p}"
    print("=" * 92)
    print("P1 — BỎ MỘT DẢI N_total (lồng LOSO × bỏ dải), giao thức 2, v2b")
    print("=" * 92)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    _, real = prepare(df_raw, shuffled=False)
    _, ctrl = prepare(df_raw, shuffled=True)
    keys = ["subject", "trial", "rep_idx"]
    perm = pd.MultiIndex.from_frame(ctrl[keys]).get_indexer(
        pd.MultiIndex.from_frame(real[keys]))
    assert (perm >= 0).all() and len(np.unique(perm)) == len(perm)
    assert np.allclose(ctrl[TARGET].to_numpy()[perm], real[TARGET].to_numpy(),
                       atol=0, rtol=0)

    bands, q1, q2, trN = assign_bands(real)
    bands_c = assign_bands(ctrl)[0]
    assert (bands_c[perm] == bands).all(), "dải của hai nhánh lệch"

    # ── ASSERT cấu trúc (mục 7) ───────────────────────────────────────────
    assert len(real) == N_ROWS and len(ctrl) == N_ROWS and len(trN) == N_TRIALS
    assert real["subject"].nunique() == N_FOLDS
    assert (real["rep_idx"] > 3).all()
    assert (np.abs(real[TARGET] - real["rep_idx"] / real["N_total"]) <= 1e-12).all()
    tb = np.where(trN.to_numpy() <= q1, "S", np.where(trN.to_numpy() <= q2, "M", "L"))
    for C in BANDS:
        assert int((tb == C).sum()) == BAND_TRIALS[C], (C, int((tb == C).sum()))
        assert int((bands == C).sum()) == BAND_ROWS[C], (C, int((bands == C).sum()))
    assert sum(BAND_ROWS.values()) == N_ROWS
    subj = real["subject"].to_numpy()
    for C in BANDS:
        for s in sorted(real["subject"].unique()):
            assert ((subj == s) & (bands == C)).sum() > 0, (C, s)
    print(f"\n  ngưỡng dải: N ≤ {q1:.2f} (S) | ≤ {q2:.2f} (M) | > {q2:.2f} (L)")
    print(f"  trial/dải: {BAND_TRIALS} | hàng/dải: {BAND_ROWS} | tổng {N_ROWS}")
    print("\n  dải × cơ (số trial) — cơ tương quan với dải, phải đọc kèm:")
    ct = pd.crosstab(pd.Series(tb, index=trN.index, name="band"),
                     real.groupby(["subject", "trial"])["muscle"].first())
    print(ct.to_string(max_colwidth=14))

    # ── Thứ tự nhóm, chọn lại trong từng dải test ─────────────────────────
    orders_by_band = {}
    for C in BANDS:
        orders_by_band[C] = fold_orders(real[bands != C], list(ALL_BASE), verbose=False)[0]
        assert set(orders_by_band[C]) == set(real["subject"].unique())
    print(f"\n  thứ tự nhóm (3 dải) xong  [{time.time()-t0:.0f}s]")

    P = {}
    cnt, fb = band_counters(real, bands)
    P.update(cnt)
    P["RF_k"], ncK, _ = band_rf(real, bands, orders_by_band, fixed_cols=["rep_idx"])
    print(f"  RF_k xong                 [{time.time()-t0:.0f}s]")
    P["G12"], nc1, ntr = band_rf(real, bands, orders_by_band, extra=[])
    print(f"  G12 xong                  [{time.time()-t0:.0f}s]")
    pc, nc2, _ = band_rf(ctrl, bands_c, orders_by_band, extra=[])
    P["G12_ctrl"] = pc[perm]
    print(f"  G12_ctrl xong             [{time.time()-t0:.0f}s]")
    P["G12+k"], nc3, _ = band_rf(real, bands, orders_by_band, extra=["rep_idx"])
    print(f"  G12+k xong                [{time.time()-t0:.0f}s]")
    pc, nc4, _ = band_rf(ctrl, bands_c, orders_by_band, extra=["rep_idx"])
    P["G12+k_ctrl"] = pc[perm]
    print(f"  G12+k_ctrl xong           [{time.time()-t0:.0f}s]")
    assert ncK == {1} and nc1 == nc2 == {36} and nc3 == nc4 == {37}

    print(f"\n  cỡ train nhỏ nhất / lớn nhất: {min(ntr.values())} / {max(ntr.values())} hàng")
    print("  hàng test phải lùi (bảng tra không có ô tương ứng):")
    for C in BANDS:
        f = fb[C]
        print(f"    dải {C}: count_k {f['count_k']:5d}/{f['n']:5d} "
              f"({f['count_k']/f['n']*100:5.1f}%)   "
              f"count_k_muscle {f['count_k_muscle']:5d}/{f['n']:5d} "
              f"({f['count_k_muscle']/f['n']*100:5.1f}%)")

    # ── Bảng P1 ───────────────────────────────────────────────────────────
    per = {}
    for c in CFGS:
        per[(c, "gộp")] = fold_rmse(real, P[c])
        for C in BANDS:
            per[(c, C)] = fold_rmse(real, P[c], mask=(bands == C))
    print("\n" + "-" * 92)
    print("RMSE theo dải test bị bỏ (trung bình 13 fold), và gộp cả ba dải")
    print("-" * 92)
    print(f"{'cấu hình':16s}" + "".join(f"{'dải ' + C:>20s}" for C in BANDS)
          + f"{'gộp':>20s}")
    rows, frows = [], []
    for c in CFGS:
        line = f"{c:16s}"
        rec = {"config": c}
        for C in BANDS + ["gộp"]:
            v = per[(c, C)].values
            lo, hi = cluster_boot(v)
            line += f"{v.mean():>9.2f} [{lo:5.1f},{hi:5.1f}]"
            rec[f"rmse_{C}"] = v.mean()
            rec[f"ci_lo_{C}"], rec[f"ci_hi_{C}"] = lo, hi
            for s, x in per[(c, C)].items():
                frows.append({"config": c, "band": C, "test_subject": s, "rmse": x})
        print(line)
        rows.append(rec)

    print("\n--- 'hơn naive' trong từng dải (mẫu số là naive CỦA CHÍNH DẢI ĐÓ) ---")
    print(f"{'cấu hình':16s}" + "".join(f"{'dải ' + C:>22s}" for C in BANDS))
    for c in CFGS[1:]:
        line = f"{c:16s}"
        for C in BANDS:
            nv, v = per[("naive", C)].values, per[(c, C)].values
            g = (nv.mean() - v.mean()) / nv.mean() * 100
            lo, hi = go_bootstrap(nv, v)
            line += f"{g:>10.2f} [{lo:5.1f},{hi:5.1f}]"
            rows.append({"config": f"vs_naive_{c}", "band": C, "delta": g,
                         "ci_lo": lo, "ci_hi": hi})
        print(line)

    print("\n--- Hiệu ghép cặp theo subject, CI cluster bootstrap ---")
    pairs = [("naive", "G12"), ("count_k_muscle", "G12"), ("RF_k", "G12"),
             ("count_k_muscle", "G12+k"), ("G12_ctrl", "G12"),
             ("G12+k_ctrl", "G12+k"), ("naive", "G12_ctrl")]
    for a, b in pairs:
        line = f"  {a:>14s} − {b:<11s}"
        for C in BANDS + ["gộp"]:
            d = per[(a, C)].values - per[(b, C)].values
            lo, hi = cluster_boot(d)
            line += f"{d.mean():>8.2f} [{lo:+5.1f},{hi:+5.1f}]"
            rows.append({"config": f"delta_{a}_minus_{b}", "band": C, "delta": d.mean(),
                         "ci_lo": lo, "ci_hi": hi,
                         "n_folds_b_better": int((d > 0).sum())})
        print(line)
    print("  (dương = cấu hình thứ hai tốt hơn)")

    # ── Họ H-SLICE ────────────────────────────────────────────────────────
    bf = pd.read_csv(BINFOLDS, float_precision="round_trip")
    b5 = bf[bf["bin"] == BIN5]
    s3a = b5[b5.config == "G12+k_ctrl"].set_index("test_subject")["rmse"].sort_index()
    s3b = b5[b5.config == "G12+k"].set_index("test_subject")["rmse"].sort_index()
    assert len(s3a) == len(s3b) == N_FOLDS and list(s3a.index) == list(s3b.index)

    print("\n--- HỌ H-SLICE (m = 3, Holm step-down) ---")
    fam = [("S1", per[("naive", "S")], per[("G12", "S")],
            "sEMG vẫn hơn naive ở dải N ngoài phân bố train"),
           ("S2", per[("count_k_muscle", "gộp")], per[("G12", "gộp")],
            "sEMG hơn bộ đếm khi gộp ba dải bị bỏ"),
           ("S3", s3a, s3b,
            "sEMG thật thêm thông tin trên nền k, ở bin FCF (0.8, 1.0]")]
    cmps = [(h, lbl, compare_paired(as_res(a), as_res(b), h + "_a", h + "_b"))
            for h, a, b, lbl in fam]
    m, stop, frows2 = len(cmps), False, []
    for rank, (h, lbl, cm) in enumerate(sorted(cmps, key=lambda x: x[2]["p_value"])):
        alpha = 0.0 if stop else ALPHA / (m - rank)
        v = from_compare(cm, EXPECT_POSITIVE, alpha=alpha, claim=f"{h}: {lbl}")
        print(v)
        if not (cm["p_value"] < alpha):
            stop = True
        frows2.append({"test": h, "claim": lbl, "delta": cm["delta_mean"],
                       "p_value": cm["p_value"], "alpha_holm": alpha,
                       "verdict": v.state})

    print("\n--- Đại lượng BỊ ÉP CƠ HỌC (mục 4, không được kể như phát hiện) ---")
    d = per[("count_k_muscle", "S")].values - per[("G12", "S")].values
    lo, hi = cluster_boot(d)
    print(f"  count_k_muscle(S) − G12(S) = {d.mean():+.2f} [{lo:+.2f}, {hi:+.2f}]")

    print("\n--- Đối chiếu dự đoán khai trước (mục 5.1) ---")
    g = lambda c, C: per[(c, C)].values.mean()
    checks = [
        ("naive không tụt: mọi dải trong [27, 29]",
         all(27 <= g("naive", C) <= 29 for C in BANDS),
         " ".join(f"{g('naive', C):.2f}" for C in BANDS)),
        ("count_k_muscle(S) ≥ 33 và tệ hơn naive(S)",
         g("count_k_muscle", "S") >= 33 and g("count_k_muscle", "S") > g("naive", "S"),
         f"{g('count_k_muscle','S'):.2f} vs naive {g('naive','S'):.2f}"),
        ("G12(S) trong [24, 28]", 24 <= g("G12", "S") <= 28, f"{g('G12','S'):.2f}"),
        ("G12_ctrl ≈ naive ở mọi dải (|hiệu| ≤ 1.5)",
         all(abs(g("G12_ctrl", C) - g("naive", C)) <= 1.5 for C in BANDS),
         " ".join(f"{g('G12_ctrl',C)-g('naive',C):+.2f}" for C in BANDS)),
        ("S1 dương, +1.5 đến +3.5pp",
         1.5 <= g("naive", "S") - g("G12", "S") <= 3.5,
         f"{g('naive','S') - g('G12','S'):+.2f}"),
        ("S2 dương, +1 đến +4pp",
         1 <= g("count_k_muscle", "gộp") - g("G12", "gộp") <= 4,
         f"{g('count_k_muscle','gộp') - g('G12','gộp'):+.2f}"),
    ]
    for name, ok, val in checks:
        print(f"  {'ĐÚNG' if ok else 'SAI '}  {name:44s} {val}")

    pd.DataFrame(rows).to_csv(OUT, index=False)
    pd.DataFrame(frows).to_csv(OUT_FOLDS, index=False)
    pd.DataFrame(frows2).to_csv(OUT_FAM, index=False)
    print(f"\n  ghi: {OUT}\n       {OUT_FOLDS}\n       {OUT_FAM}   [{time.time()-t0:.0f}s]")


if __name__ == "__main__":
    main()
