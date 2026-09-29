"""
G12 trên v2b, tập Bicep L+R — sửa mâu thuẫn hai con số headline
================================================================
Số chính       : G12 (36 cột) trên v2b, 12 cơ, giao thức 2       -> GO 10.30%
Số phạm vi ứng dụng cũ: F1_FULL (162 cột) trên v2, Bicep L+R, giao thức 2 -> 15.84%
Hai con số đến từ hai pipeline khác nhau (bộ đặc trưng VÀ phiên bản dữ liệu),
nên không được đặt cạnh nhau. Con số so được — và là con số đúng vì thiết bị
nạp G12 chứ không nạp 162 cột — là G12 trên v2b giới hạn Bicep L+R.

THIẾT KẾ — KHAI BÁO TRƯỚC KHI CHẠY
  Tập con    : muscle ∈ {L BICEPS BRACHII, R BICEPS BRACHII}, chọn a priori theo
               bài tập đích (DECISION_NOTES_go_denominator.md mục 4).
  Dữ liệu    : v2b, filter_outlier_trials trên TOÀN bộ 12 cơ (giống số chính), neo
               N1 tính theo trial, rồi giới hạn tập con và giao thức 2.
  Chọn nhóm  : mRMR theo nhóm 54 đại lượng nền × {_N1,_ratio,_diff}, in-fold,
               CHỈ trên các trial Bicep của subject train; k = 12.
  Headline   : GO = (F0 − G12)/F0, F0 = 54 cột thô trên CÙNG tập hàng.
  Đọc        : GO ≥ 15% -> ĐẠT; ngược lại -> CHƯA ĐẠT. KHÔNG đổi cấu hình sau
               khi thấy kết quả: hàng F1_FULL chỉ là cầu nối tới con số cũ 15.84%,
               không phải ứng viên headline.
  Bất định   : CI bootstrap 95% của GO bằng lấy mẫu lại fold (tỉ số của trung
               bình, 10 000 lần). Mô tả, không có họ kiểm định.

Output (file mới): data/results/g12_bicep_v2b.csv, g12_bicep_v2b_folds.csv

Usage:
    python g12_bicep_v2b.py
"""

import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import run_loso
from grouped_mrmr_p2 import fold_orders, group_cols, run_grouped, signal_name
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, naive_loso, prepare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
OLD_SUBSET_CSV = os.path.join(RESULTS_DIR, "go_by_muscle_subset.csv")

BICEPS = ["L BICEPS BRACHII", "R BICEPS BRACHII"]
K = 12
N_ROWS = 2275
N_TRIALS = 24
N_FOLDS = 13
GO_THRESHOLD = 15.0


def go_bootstrap(f0, g, n_boot=10000, seed=42):
    rng = np.random.default_rng(seed)
    n = len(f0)
    idx = rng.integers(0, n, size=(n_boot, n))
    a, b = f0[idx].mean(axis=1), g[idx].mean(axis=1)
    boot = (a - b) / a * 100
    return np.percentile(boot, 2.5), np.percentile(boot, 97.5)


def main():
    t0 = time.time()
    print("=" * 84)
    print("G12 trên v2b — Bicep L+R, in-fold, giao thức 2")
    print("=" * 84)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    sets_r, real = prepare(df_raw, shuffled=False)
    sets_c, ctrl = prepare(df_raw, shuffled=True)
    real = real[real["muscle"].isin(BICEPS)].reset_index(drop=True)
    ctrl = ctrl[ctrl["muscle"].isin(BICEPS)].reset_index(drop=True)
    groups = list(ALL_BASE)

    # ── Assert dữ liệu ─────────────────────────────────────────────────────
    for tag, d in (("real", real), ("ctrl", ctrl)):
        assert len(d) == N_ROWS, (tag, len(d))
        assert set(d["muscle"]) == set(BICEPS), (tag, set(d["muscle"]))
        assert d.groupby(["subject", "trial"]).ngroups == N_TRIALS, tag
        assert d["subject"].nunique() == N_FOLDS, tag
        assert (d["rep_idx"] > 3).all(), tag
    assert len(sets_r["F0"]) == 54 and len(sets_r["F1_FULL"]) == 162
    assert all(c in real.columns for g in groups for c in group_cols(g))
    print(f"\nAssert OK: {N_ROWS} rep, {N_TRIALS} trial, {N_FOLDS} subject, chỉ Bicep L+R, "
          f"toàn rep_idx > 3")

    naive = naive_loso(real)["rmse"].mean()
    naive_c = naive_loso(ctrl)["rmse"].mean()

    res, res_c = {}, {}
    for cfg in ("F0", "F1_FULL"):
        res[cfg] = run_loso(RandomForestRegressor, sets_r[cfg], TARGET, real, model_kwargs=RF_KWARGS)
    res_c["F0"] = run_loso(RandomForestRegressor, sets_c["F0"], TARGET, ctrl, model_kwargs=RF_KWARGS)
    orders, _ = fold_orders(real, groups, verbose=False)
    orders_c, _ = fold_orders(ctrl, groups, verbose=False)
    res["G12"] = run_grouped(real, orders, K)
    res_c["G12"] = run_grouped(ctrl, orders_c, K)
    print(f"  chạy xong   [{time.time()-t0:.0f}s]")

    # ── Assert kết quả TRƯỚC khi in phán quyết ────────────────────────────
    subj = set(real["subject"].unique())
    for name, r in list(res.items()) + [(n + "_ctrl", r) for n, r in res_c.items()]:
        assert len(r) == N_FOLDS and set(r["test_subject"]) == subj, name
    for od in (orders, orders_c):
        assert len(od) == N_FOLDS
        assert all(len({c for g in o[:K] for c in group_cols(g)}) == 3 * K for o in od.values())
    f0_s = res["F0"].sort_values("test_subject")["rmse"].values
    g_s = res["G12"].sort_values("test_subject")["rmse"].values
    assert (res["F0"].sort_values("test_subject")["test_subject"].values ==
            res["G12"].sort_values("test_subject")["test_subject"].values).all()
    print(f"Assert OK: mọi cấu hình {N_FOLDS} fold cùng tập subject; G12 = {3*K} cột mỗi fold")

    f0 = res["F0"]["rmse"].mean()
    f0c = res_c["F0"]["rmse"].mean()
    rows = [{"config": "naive", "n_cols": 0, "rmse": naive, "rmse_control": naive_c}]
    for cfg, nc in (("F0", 54), ("F1_FULL (cầu nối, không headline)", 162), ("G12", 36)):
        key = cfg.split(" ")[0]
        rows.append({"config": cfg, "n_cols": nc, "rmse": res[key]["rmse"].mean(),
                     "rmse_control": res_c[key]["rmse"].mean() if key in res_c else np.nan})
    tbl = pd.DataFrame(rows)
    tbl["GO_pct"] = (f0 - tbl["rmse"]) / f0 * 100
    tbl["vs_naive_pct"] = (naive - tbl["rmse"]) / naive * 100
    tbl["gain_real_pp"] = f0 - tbl["rmse"]
    tbl["gain_control_pp"] = f0c - tbl["rmse_control"]

    print("\n" + "=" * 84)
    print("BẢNG — Bicep L+R, v2b, giao thức 2 (mẫu số GO = F0 cùng tập hàng)")
    print("=" * 84)
    print(tbl.round(2).to_string(index=False))

    go = (f0 - res["G12"]["rmse"].mean()) / f0 * 100
    lo, hi = go_bootstrap(f0_s, g_s)
    print(f"\n  HEADLINE phạm vi ứng dụng: GO(G12, Bicep L+R, v2b, P2) = {go:.2f}%  "
          f"[CI bootstrap 95%: {lo:.2f}, {hi:.2f}]")
    print(f"  Ngưỡng {GO_THRESHOLD:.0f}%: {'ĐẠT' if go >= GO_THRESHOLD else 'CHƯA ĐẠT'} "
          f"(điểm ước lượng); CI {'nằm trọn trên' if lo >= GO_THRESHOLD else 'nằm trọn dưới' if hi < GO_THRESHOLD else 'cắt qua'} ngưỡng")

    old = pd.read_csv(OLD_SUBSET_CSV)
    print("\n  Đối chiếu con số cũ (go_by_muscle_subset.csv, v2, KHÔNG so trực tiếp):")
    print(old[(old.subset.str.contains("Bicep", case=False))].round(2).to_string(index=False)
          if "subset" in old.columns else old.head().to_string())

    print("\n  Cặp thật-vs-control:")
    r = tbl[tbl.config == "G12"].iloc[0]
    print(f"    G12 lợi THẬT {r.gain_real_pp:+.2f}pp  vs  lợi CONTROL {r.gain_control_pp:+.2f}pp")

    cnt = pd.Series([g for o in orders.values() for g in o[:K]]).value_counts()
    stable = sorted(cnt[cnt == N_FOLDS].index)
    print(f"\n  Nhóm có mặt trong G12 ở cả {N_FOLDS} fold trên Bicep ({len(stable)} nhóm, "
          f"{len({signal_name(g) for g in stable})} đại lượng tín hiệu) — KHÔNG kèm hiệu năng:")
    print(f"    {stable}")

    tbl.assign(GO_ci_lower=np.where(tbl.config == "G12", lo, np.nan),
               GO_ci_upper=np.where(tbl.config == "G12", hi, np.nan)).to_csv(
        os.path.join(RESULTS_DIR, "g12_bicep_v2b.csv"), index=False)
    pd.concat([r_.assign(config=n, branch="real") for n, r_ in res.items()] +
              [r_.assign(config=n, branch="control") for n, r_ in res_c.items()]).to_csv(
        os.path.join(RESULTS_DIR, "g12_bicep_v2b_folds.csv"), index=False)
    print(f"\nĐã ghi g12_bicep_v2b*.csv  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
