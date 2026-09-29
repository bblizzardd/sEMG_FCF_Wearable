"""
P2 — phân tầng theo vùng FCF, và bảng RIR gần failure có cột bộ đếm
====================================================================
Khai báo đầy đủ (viết và khoá TRƯỚC khi chạy): handoff/DECISION_NOTES_slice_probe.md
mục 3 (P2), mục 5.2 (dự đoán), mục 6 (RIR), mục 7 (assert).

Phần A — P2: 10 318 hàng giao thức 2, LOSO 13 fold, cắt thành 5 bin theo FCF thật.
  Báo trong từng bin: naive, count_k, count_k_muscle, G12, G12_ctrl, G12+k, G12+k_ctrl.
  Đại lượng đọc được DUY NHẤT giữa các bin là hiệu thật − xáo TRONG cùng một bin
  (bin cắt theo biến mục tiêu ⇒ RMSE tuyệt đối không so được giữa các bin).

Phần B — RIR gần failure: test = hàng có RIR_clipped < 10, ba mức lọc train.
  Thêm cột bộ đếm mà bảng cũ (v1, giao thức 1) không có.
  Lưu ý khai trước: thứ tự nhóm G12 được chọn theo liên quan với FCF (module mRMR
  dùng TARGET = FCF). Đầu RIR dùng lại đúng bộ đặc trưng đó, vì thiết bị thật chỉ
  nạp một bộ. Đây là lựa chọn, không phải tối ưu cho RIR.

Output (file mới): data/results/slice_bins_p2.csv, _binfolds.csv, _rir.csv

Usage:
    python slice_bins_p2.py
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
OUT = os.path.join(RESULTS_DIR, "slice_bins_p2.csv")
OUT_BF = os.path.join(RESULTS_DIR, "slice_bins_p2_binfolds.csv")
OUT_RIR = os.path.join(RESULTS_DIR, "slice_bins_p2_rir.csv")

K = 12
N_ROWS, N_FOLDS = 10318, 13
NAIVE_REF = 27.760217455672926
BIN_EDGES = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
BIN_N = [1667, 2152, 2141, 2153, 2205]
RIR_TARGET = "RIR_clipped"
RIR_THR = 10
N_NEAR = 1409
TRAIN_FILTERS = [None, 0.5, 0.7]
CFGS = ["naive", "count_k", "count_k_muscle", "G12", "G12_ctrl", "G12+k", "G12+k_ctrl"]


def rmse(y, p):
    return float(np.sqrt(np.mean((y - p) ** 2)) * 100)


def counter_preds(df, target, train_mask_extra=None):
    """Dự đoán theo hàng của naive / count_k / count_k_muscle, LOSO."""
    n = len(df)
    out = {k: np.full(n, np.nan) for k in ("naive", "count_k", "count_k_muscle")}
    fb = {"count_k": 0, "count_k_muscle": 0}
    pos = pd.Series(np.arange(n), index=df.index)
    for s in sorted(df["subject"].unique()):
        trm = df["subject"] != s
        if train_mask_extra is not None:
            trm = trm & train_mask_extra
        tr, te = df[trm], df[df["subject"] == s]
        i = pos[te.index].to_numpy()
        mu = tr[target].mean()
        pk = te["rep_idx"].map(tr.groupby("rep_idx")[target].mean())
        fb["count_k"] += int(pk.isna().sum())
        pk = pk.fillna(mu)
        cell = tr.groupby(["rep_idx", "muscle"])[target].mean()
        idx = pd.MultiIndex.from_arrays([te["rep_idx"], te["muscle"]])
        pkm = pd.Series(cell.reindex(idx).to_numpy(), index=te.index)
        fb["count_k_muscle"] += int(pkm.isna().sum())
        pkm = pkm.fillna(pk)
        out["naive"][i] = mu
        out["count_k"][i] = pk.to_numpy()
        out["count_k_muscle"][i] = pkm.to_numpy()
    for v in out.values():
        assert np.isfinite(v).all()
    return out, fb


def rf_preds(df, orders, extra, target=TARGET, train_mask_extra=None, df_test=None):
    """Dự đoán theo hàng của RF trên 12 nhóm + `extra`, LOSO. Trả (preds, n_cols)."""
    spec = TARGET_SPECS[target]
    test_src = df if df_test is None else df_test
    n = len(test_src)
    preds = np.full(n, np.nan)
    pos = pd.Series(np.arange(n), index=test_src.index)
    ncols = set()
    for subj, order in orders.items():
        base_cols = [c for g in order[:K] for c in group_cols(g)]
        assert "rep_idx" not in base_cols
        cols = base_cols + extra
        ncols.add(len(cols))
        trm = df["subject"] != subj
        if train_mask_extra is not None:
            trm = trm & train_mask_extra
        tr = df[trm]
        te = test_src[test_src["subject"] == subj]
        if len(te) == 0:
            continue
        y = _fit_predict(RandomForestRegressor, RF_KWARGS, tr[cols].values,
                         tr[target].values, te[cols].values, y_range=spec["y_range"])
        preds[pos[te.index].to_numpy()] = y
    assert np.isfinite(preds).all()
    return preds, ncols


def fold_rmse(df, preds, target=TARGET, scale=100.0, mask=None):
    """RMSE theo fold trên tập hàng `mask` (mặc định: tất cả)."""
    m = np.ones(len(df), bool) if mask is None else np.asarray(mask)
    out = {}
    subj = df["subject"].to_numpy()
    y = df[target].to_numpy()
    for s in sorted(df["subject"].unique()):
        sel = m & (subj == s)
        out[s] = float(np.sqrt(np.mean((y[sel] - preds[sel]) ** 2)) * scale)
    return pd.Series(out).sort_index()


def fold_mae(df, preds, target, mask):
    m, subj, y = np.asarray(mask), df["subject"].to_numpy(), df[target].to_numpy()
    return pd.Series({s: float(np.mean(np.abs(y[m & (subj == s)] - preds[m & (subj == s)])))
                      for s in sorted(df["subject"].unique())}).sort_index()


def main():
    t0 = time.time()
    for p in (OUT, OUT_BF, OUT_RIR):
        assert not os.path.exists(p), f"không ghi đè {p}"
    print("=" * 88)
    print("P2 — PHÂN TẦNG THEO VÙNG FCF, và bảng RIR gần failure có cột bộ đếm")
    print("=" * 88)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    _, real = prepare(df_raw, shuffled=False)
    _, ctrl = prepare(df_raw, shuffled=True)
    orders = fold_orders(real, list(ALL_BASE), verbose=False)[0]
    print(f"  thứ tự nhóm xong        [{time.time()-t0:.0f}s]")

    # ── Dự đoán theo hàng ─────────────────────────────────────────────────
    keys = ["subject", "trial", "rep_idx"]
    # Nhánh xáo phải được FIT theo đúng thứ tự hàng gốc (bootstrap của RF phụ thuộc
    # thứ tự hàng ⇒ đảo hàng trước khi fit sẽ làm 21.35 không tái lập). Vì vậy chỉ
    # HOÁN VỊ MẢNG DỰ ĐOÁN về thứ tự hàng của nhánh thật, sau khi đã fit.
    perm = pd.MultiIndex.from_frame(ctrl[keys]).get_indexer(
        pd.MultiIndex.from_frame(real[keys]))
    assert (perm >= 0).all() and len(np.unique(perm)) == len(perm), "khoá không khớp 1-1"
    assert np.allclose(ctrl[TARGET].to_numpy()[perm], real[TARGET].to_numpy(),
                       atol=0, rtol=0), "y của hai nhánh lệch sau hoán vị"

    cnt, fb = counter_preds(real, TARGET)
    P = dict(cnt)
    P["G12"], nc1 = rf_preds(real, orders, [])
    print(f"  G12 xong                [{time.time()-t0:.0f}s]")
    pc, nc2 = rf_preds(ctrl, orders, [])
    P["G12_ctrl"] = pc[perm]
    print(f"  G12_ctrl xong           [{time.time()-t0:.0f}s]")
    P["G12+k"], nc3 = rf_preds(real, orders, ["rep_idx"])
    print(f"  G12+k xong              [{time.time()-t0:.0f}s]")
    pc, nc4 = rf_preds(ctrl, orders, ["rep_idx"])
    P["G12+k_ctrl"] = pc[perm]
    print(f"  G12+k_ctrl xong         [{time.time()-t0:.0f}s]")

    # ── ASSERT (mục 7) trước khi in bất kỳ con số nào ──────────────────────
    assert len(real) == N_ROWS and len(ctrl) == N_ROWS
    assert real["subject"].nunique() == N_FOLDS == ctrl["subject"].nunique()
    assert real[keys].sort_values(keys).reset_index(drop=True).equals(
        ctrl[keys].sort_values(keys).reset_index(drop=True))
    assert (np.abs(real[TARGET] - real["rep_idx"] / real["N_total"]) <= 1e-12).all()
    assert real.groupby(["subject", "trial"])["muscle"].nunique().max() == 1
    assert (real["rep_idx"] > 3).all()
    assert nc1 == nc2 == {36} and nc3 == nc4 == {37}, (nc1, nc2, nc3, nc4)

    folds = {c: fold_rmse(real, P[c]) for c in CFGS}
    assert np.isclose(folds["naive"].mean(), NAIVE_REF, atol=1e-9, rtol=0)
    prior = pd.read_csv(PRIOR, float_precision="round_trip").set_index("test_subject")
    prior = prior.sort_index()
    for c in ("G12", "G12+k", "G12+k_ctrl", "naive", "count_k", "count_k_muscle"):
        assert list(folds[c].index) == list(prior.index)
        assert np.allclose(folds[c].values, prior[c].values, atol=1e-9, rtol=0), \
            f"{c} không tái lập count_baseline_p2_folds.csv"

    binid = pd.cut(real[TARGET], BIN_EDGES, labels=False).to_numpy()
    assert np.isfinite(binid).all()
    counts = [int((binid == b).sum()) for b in range(5)]
    assert counts == BIN_N, counts
    cell = pd.crosstab(real["subject"], binid)
    assert cell.min().min() >= 20, cell

    print(f"\n  n = {N_ROWS}, {N_FOLDS} fold. Mọi assert mục 7 (phần P2) đạt.")
    print(f"  hàng phải lùi: count_k {fb['count_k']}, count_k_muscle {fb['count_k_muscle']}")
    print(f"  ô subject × bin nhỏ nhất: {int(cell.min().min())} hàng")

    # ── Bảng P2 ───────────────────────────────────────────────────────────
    print("\n" + "-" * 88)
    print("P2 — RMSE theo bin FCF (CẢNH BÁO: bin cắt theo biến mục tiêu, RMSE tuyệt đối")
    print("     KHÔNG so được giữa các bin; chỉ hiệu thật−xáo trong cùng bin đọc được)")
    print("-" * 88)
    lbl = ["(0.0,0.2]", "(0.2,0.4]", "(0.4,0.6]", "(0.6,0.8]", "(0.8,1.0]"]
    hdr = f"{'cấu hình':16s}" + "".join(f"{x:>11s}" for x in lbl) + f"{'gộp':>9s}"
    print(hdr)
    rows, bfrows = [], []
    perbin = {}
    for c in CFGS:
        vals = []
        for b in range(5):
            fr = fold_rmse(real, P[c], mask=(binid == b))
            perbin[(c, b)] = fr
            vals.append(fr.mean())
            for s, v in fr.items():
                bfrows.append({"config": c, "bin": lbl[b], "test_subject": s, "rmse": v})
        print(f"{c:16s}" + "".join(f"{v:>11.2f}" for v in vals) + f"{folds[c].mean():>9.2f}")
        rows.append({"config": c, **{lbl[b]: vals[b] for b in range(5)},
                     "pooled": folds[c].mean()})

    print("\n--- Hiệu XÁO − THẬT trong từng bin (dương = sEMG thật có ích), CI cluster ---")
    for a, b_, tag in (("G12+k_ctrl", "G12+k", "có k"), ("G12_ctrl", "G12", "không có k")):
        print(f"  {tag}:")
        for b in range(5):
            d = perbin[(a, b)].values - perbin[(b_, b)].values
            lo, hi = cluster_boot(d)
            print(f"    {lbl[b]:>11s}  {d.mean():+6.2f}  [{lo:+6.2f}, {hi:+6.2f}]  "
                  f"thật tốt hơn ở {(d > 0).sum():2d}/13")
            rows.append({"config": f"delta_{a}_minus_{b_}", "bin": lbl[b],
                         "delta": d.mean(), "ci_lo": lo, "ci_hi": hi,
                         "n_folds_real_better": int((d > 0).sum())})
    print("\n--- Hiệu BỘ ĐẾM − G12 và NAIVE − G12 trong từng bin, CI cluster ---")
    for a, b_ in (("count_k_muscle", "G12"), ("naive", "G12")):
        print(f"  {a} − G12:")
        for b in range(5):
            d = perbin[(a, b)].values - perbin[(b_, b)].values
            lo, hi = cluster_boot(d)
            print(f"    {lbl[b]:>11s}  {d.mean():+6.2f}  [{lo:+6.2f}, {hi:+6.2f}]")
            rows.append({"config": f"delta_{a}_minus_{b_}", "bin": lbl[b],
                         "delta": d.mean(), "ci_lo": lo, "ci_hi": hi})

    # S3 của họ H-SLICE (Holm chạy ở slice_band_p2.py, cùng họ)
    d5 = perbin[("G12+k_ctrl", 4)].values - perbin[("G12+k", 4)].values
    np.save(os.path.join(RESULTS_DIR, "_s3_bin5_delta.npy"), d5)

    print("\n--- Đối chiếu dự đoán khai trước (mục 5.2) ---")
    dd = [perbin[("G12+k_ctrl", b)].values.mean() - perbin[("G12+k", b)].values.mean()
          for b in range(5)]
    rb = [perbin[("G12+k", b)].values.mean() for b in range(5)]
    checks = [
        ("dồn: Δ(bin5) ≥ +1.5pp", dd[4] >= 1.5, f"{dd[4]:+.2f}"),
        ("dồn: Δ(bin1..4) ≤ +0.7pp mỗi bin", all(x <= 0.7 for x in dd[:4]),
         " ".join(f"{x:+.2f}" for x in dd[:4])),
        ("phẳng: mọi Δ trong [0.2, 0.8]", all(0.2 <= x <= 0.8 for x in dd),
         " ".join(f"{x:+.2f}" for x in dd)),
        ("RMSE(G12+k) hình chữ U (bin1,bin5 > bin3)",
         rb[0] > rb[2] and rb[4] > rb[2], " ".join(f"{x:.1f}" for x in rb)),
    ]
    for name, ok, val in checks:
        print(f"  {'ĐÚNG' if ok else 'SAI '}  {name:42s} {val}")

    pd.DataFrame(rows).to_csv(OUT, index=False)
    pd.DataFrame(bfrows).to_csv(OUT_BF, index=False)

    # ══ Phần B — RIR vùng gần failure ═════════════════════════════════════
    print("\n" + "=" * 88)
    print("B — RIR VÙNG GẦN FAILURE (RIR_clipped < 10), pipeline hiện hành v2b/giao thức 2")
    print("=" * 88)
    near = (real[RIR_TARGET] < RIR_THR).to_numpy()
    assert near.sum() == N_NEAR, near.sum()
    assert (real.loc[near, RIR_TARGET] < RIR_THR).all()
    print(f"  test = {int(near.sum())} hàng, cố định qua mọi mức lọc train")
    print(f"\n{'lọc train':>10s}{'cấu hình':>18s}{'MAE':>8s}{'CI 95%':>16s}{'RMSE':>8s}"
          f"{'#train':>9s}")
    rrows = []
    for thr in TRAIN_FILTERS:
        tm = None if thr is None else (real["FCF"] > thr)
        ntr = len(real) if tm is None else int(tm.sum())
        cntR, _ = counter_preds(real, RIR_TARGET, train_mask_extra=tm)
        pr = dict(cntR)
        pr["G12"], ncA = rf_preds(real, orders, [], target=RIR_TARGET, train_mask_extra=tm)
        pr["G12+k"], ncB = rf_preds(real, orders, ["rep_idx"], target=RIR_TARGET,
                                    train_mask_extra=tm)
        assert ncA == {36} and ncB == {37}
        for c in ("naive", "count_k", "count_k_muscle", "G12", "G12+k"):
            fm = fold_mae(real, pr[c], RIR_TARGET, near)
            fr = fold_rmse(real, pr[c], target=RIR_TARGET, scale=1.0, mask=near)
            lo, hi = cluster_boot(fm.values)
            tag = "không" if thr is None else f"FCF>{thr}"
            print(f"{tag:>10s}{c:>18s}{fm.mean():>8.3f}  [{lo:5.3f}, {hi:5.3f}]"
                  f"{fr.mean():>8.3f}{ntr:>9d}")
            rrows.append({"train_filter": tag, "config": c, "mae": fm.mean(),
                          "mae_ci_lo": lo, "mae_ci_hi": hi, "rmse": fr.mean(),
                          "n_train": ntr})
        # hiệu đóng vai trò tiêu chí WP4: mô hình so bộ đếm, ghép cặp theo subject
        for a, b_ in (("count_k_muscle", "G12"), ("naive", "G12"),
                      ("count_k_muscle", "G12+k")):
            d = (fold_mae(real, pr[a], RIR_TARGET, near).values
                 - fold_mae(real, pr[b_], RIR_TARGET, near).values)
            lo, hi = cluster_boot(d)
            tag = "không" if thr is None else f"FCF>{thr}"
            print(f"{'':>10s}{'Δ ' + a + '−' + b_:>18s}{d.mean():>8.3f}  "
                  f"[{lo:+5.3f}, {hi:+5.3f}]")
            rrows.append({"train_filter": tag, "config": f"delta_{a}_minus_{b_}",
                          "mae": d.mean(), "mae_ci_lo": lo, "mae_ci_hi": hi})
        print()
    pd.DataFrame(rrows).to_csv(OUT_RIR, index=False)
    print(f"  ghi: {OUT}\n       {OUT_BF}\n       {OUT_RIR}   [{time.time()-t0:.0f}s]")


if __name__ == "__main__":
    main()
