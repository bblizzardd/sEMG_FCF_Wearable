"""
Định vị phần dư +0.77pp: thêm proxy vào tập ứng viên TỰ DO (v2b, P2, 12 cơ)
==========================================================================
H-PROXY: TD + hai proxy tỉ số (FRMS = DASDV/RMS, FL1 = WL chuẩn hoá/MAV) vẫn kém
bộ có FFT +0.77pp [+0.21, +1.31]. Cả hai proxy tương quan ≥ 0.91 với MNF_mean
trong trial, nên nhiều khả năng phần dư KHÔNG nằm ở tâm phổ (MNF) mà ở các đặc
trưng HÌNH DẠNG phổ (MDF, FInsm5).

Phép chẩn đoán: thêm 2 proxy vào 54 nhóm tự do (-> 56 nhóm, FREEP) rồi chạy lại
mRMR theo nhóm. Nếu MNF_mean rơi khỏi nhóm ổn định mà MDF_* và FInsm5_max vẫn ở
lại, phần dư được định vị: proxy miền thời gian thay được tâm phổ nhưng không
thay được hình dạng phổ.

THIẾT KẾ — KHAI BÁO TRƯỚC KHI CHẠY
  Dữ liệu, tiêu chí mRMR, k, mô hình, proxy: giống hệt proxy_td_mrmr_p2.py.
  Mẫu số GO của FREEP là F0_P (54 cột thô + 2 proxy thô, F0 cùng bộ).

  QUY TẮC ĐỌC (mô tả, không có họ kiểm định):
    L1 — MNF_mean trong FREEP12:  13/13 fold -> "không bị thay";
                                  7–12 fold  -> "rơi khỏi nhóm ổn định";
                                  ≤ 6 fold   -> "bị thay thế".
    L2 — MDF_min, MDF_mean, FInsm5_max ĐỀU có mặt 13/13 fold -> "hình dạng phổ ở lại".
    L3 — ít nhất một proxy có mặt 13/13 fold.
    L4 — KHÔNG KÉM: CI bootstrap 95% của RMSE FREEP12 − RMSE FREE12 có cận trên
         < +0.30pp (cùng biên các việc trước).
  Lý do cần L4: tiêu chí dư thừa của mRMR sẽ phạt MNF một cách CƠ HỌC khi FL1
  (độ liên quan per-trial 0.610 > MNF 0.547) đã được chọn. MNF rơi ra chỉ có
  nghĩa "proxy thay được tâm phổ" nếu hiệu năng không giảm.
    ĐỊNH VỊ THÀNH CÔNG (bản mạnh)  : L1 = "bị thay thế" và L2 và L3 và L4.
    ĐỊNH VỊ THÀNH CÔNG (bản yếu)   : L1 = "rơi khỏi nhóm ổn định" và L2 và L3 và L4.
    Còn lại                        : báo từng thành phần, không gộp thành một câu.
  Hệ quả firmware ghi rõ: dù MNF bị thay, MDF/FInsm5 vẫn cần FFT.

Output (file mới): data/results/freep_mrmr_p2.csv, _folds.csv, _stability.csv

Usage:
    python freep_mrmr_p2.py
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
from grouped_mrmr_p2 import K_GRID, fold_orders, group_cols, paired_delta_ci, run_grouped
from iqr_filter import filter_outlier_trials
from nofft_mrmr_p2 import TD_GROUPS
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, naive_loso
from proxy_td_mrmr_p2 import PROXIES, prepare_with_proxy

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_FOLDS = os.path.join(RESULTS_DIR, "nofft_mrmr_p2_folds.csv")

FREE = list(ALL_BASE)
FREEP = FREE + PROXIES
SHAPE = ["MDF_min", "MDF_mean", "FInsm5_max"]
N_ROWS_P2 = 10318
N_FOLDS = 13
K = 12
MARGIN_PP = 0.30


def main():
    t0 = time.time()
    print("=" * 84)
    print("Định vị phần dư: 2 proxy vào tập ứng viên tự do (56 nhóm), v2b, P2, 12 cơ")
    print("=" * 84)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    _, real = prepare_with_proxy(df_raw, shuffled=False)
    _, ctrl = prepare_with_proxy(df_raw, shuffled=True)

    # ── Assert dữ liệu ─────────────────────────────────────────────────────
    assert len(real) == N_ROWS_P2 and len(ctrl) == N_ROWS_P2
    assert real["subject"].nunique() == N_FOLDS
    assert len(FREE) == 54 and len(FREEP) == 56 and set(SHAPE + ["MNF_mean"]) <= set(FREE)
    assert all(c in real.columns for g in FREEP for c in group_cols(g))
    print(f"\nAssert OK: {N_ROWS_P2} hàng, {N_FOLDS} subject, FREEP 56 nhóm/168 cột")

    naive = naive_loso(real)["rmse"].mean()
    naive_c = naive_loso(ctrl)["rmse"].mean()
    res, res_c = {}, {}
    res["F0_P"] = run_loso(RandomForestRegressor, FREEP, TARGET, real, model_kwargs=RF_KWARGS)
    res_c["F0_P"] = run_loso(RandomForestRegressor, FREEP, TARGET, ctrl, model_kwargs=RF_KWARGS)
    orders = {"free": fold_orders(real, FREE, verbose=False)[0],
              "freep": fold_orders(real, FREEP, verbose=False)[0],
              "freep_ctrl": fold_orders(ctrl, FREEP, verbose=False)[0]}
    res[f"FREE{K}"] = run_grouped(real, orders["free"], K)
    for k in K_GRID:
        res[f"FREEP{k}"] = run_grouped(real, orders["freep"], k)
    res_c[f"FREEP{K}"] = run_grouped(ctrl, orders["freep_ctrl"], K)
    print(f"  chạy xong   [{time.time()-t0:.0f}s]")

    # ── Assert kết quả TRƯỚC khi in phán quyết ────────────────────────────
    subj = set(real["subject"])
    for name, r in list(res.items()) + [(n + "_ctrl", r) for n, r in res_c.items()]:
        assert len(r) == N_FOLDS and set(r["test_subject"]) == subj, name
    pools = {"free": FREE, "freep": FREEP, "freep_ctrl": FREEP}
    for key, od in orders.items():
        assert len(od) == N_FOLDS and all(set(o) <= set(pools[key]) for o in od.values()), key
        assert all(len({c for g in o[:K] for c in group_cols(g)}) == 3 * K for o in od.values())
    p = pd.read_csv(PRIOR_FOLDS)
    p = p[(p.config == f"FREE{K}") & (p.branch == "real")].sort_values("test_subject")
    assert np.allclose(p["rmse"].values, res[f"FREE{K}"].sort_values("test_subject")["rmse"].values,
                       atol=1e-9), "FREE12 không tái lập nofft_mrmr_p2_folds.csv"
    print("Assert OK: 13 fold mọi cấu hình; nhóm lấy đúng từ tập ứng viên; FREE12 tái lập "
          "nofft_mrmr_p2 từng fold")

    # ── Độ ổn định ──────────────────────────────────────────────────────────
    def counts(key, k=K):
        return pd.Series([g for o in orders[key].values() for g in o[:k]]).value_counts()

    c_free, c_freep = counts("free"), counts("freep")
    watch = ["MNF_mean"] + SHAPE + PROXIES + ["ZC_mean", "SSC_mean", "SSC_min", "SSC_max"]
    stab = pd.DataFrame([{"base": g, f"folds_FREE{K}": int(c_free.get(g, 0)),
                          f"folds_FREEP{K}": int(c_freep.get(g, 0)),
                          "needs_fft": g not in TD_GROUPS + PROXIES}
                         for g in sorted(set(c_free.index) | set(c_freep.index))])
    stab = stab.sort_values([f"folds_FREEP{K}", f"folds_FREE{K}"], ascending=False)

    # ── Bảng ───────────────────────────────────────────────────────────────
    f0p, f0pc, free12 = res["F0_P"]["rmse"].mean(), res_c["F0_P"]["rmse"].mean(), res[f"FREE{K}"]["rmse"].mean()
    rows = [{"config": "naive", "rmse": naive, "rmse_control": naive_c},
            {"config": "F0_P (56 thô)", "rmse": f0p, "rmse_control": f0pc},
            {"config": f"FREE{K} (54 nhóm)", "rmse": free12, "rmse_control": np.nan}]
    for k in K_GRID:
        rows.append({"config": f"FREEP{k}", "rmse": res[f"FREEP{k}"]["rmse"].mean(),
                     "rmse_control": res_c[f"FREEP{k}"]["rmse"].mean() if f"FREEP{k}" in res_c else np.nan,
                     "n_proxy": np.mean([sum(p_ in o[:k] for p_ in PROXIES) for o in orders["freep"].values()]),
                     "n_fft_groups": np.mean([sum(g not in TD_GROUPS + PROXIES for g in o[:k])
                                              for o in orders["freep"].values()])})
    tbl = pd.DataFrame(rows)
    tbl["GO_vs_F0_P_pct"] = (f0p - tbl["rmse"]) / f0p * 100
    tbl["vs_naive_pct"] = (naive - tbl["rmse"]) / naive * 100
    tbl["cost_vs_FREE12_pp"] = tbl["rmse"] - free12
    tbl["gain_control_pp"] = f0pc - tbl["rmse_control"]
    n_fft_free = np.mean([sum(g not in TD_GROUPS for g in o[:K]) for o in orders["free"].values()])

    print("\n" + "=" * 84)
    print("BẢNG (12 cơ, P2, v2b). GO của FREEP có mẫu số F0_P; FREE12 chỉ để đối chiếu")
    print("=" * 84)
    print(tbl.round(2).to_string(index=False))
    print(f"  (FREE12: trung bình {n_fft_free:.2f}/12 nhóm cần FFT)")

    print(f"\n--- Số fold có mặt trong top-{K}: FREE vs FREEP ---")
    print(stab[stab.base.isin(watch) | (stab[f"folds_FREEP{K}"] == N_FOLDS) |
               (stab[f"folds_FREE{K}"] == N_FOLDS)].to_string(index=False))

    # ── Quy tắc đọc khai trước ─────────────────────────────────────────────
    mnf = int(c_freep.get("MNF_mean", 0))
    L1 = "không bị thay" if mnf == N_FOLDS else ("rơi khỏi nhóm ổn định" if mnf >= 7 else "bị thay thế")
    L2 = all(int(c_freep.get(g, 0)) == N_FOLDS for g in SHAPE)
    L3 = any(int(c_freep.get(p_, 0)) == N_FOLDS for p_ in PROXIES)
    ci = paired_delta_ci(res[f"FREEP{K}"], res[f"FREE{K}"])
    L4 = ci["ci_upper"] < MARGIN_PP
    print("\n" + "=" * 84)
    print("QUY TẮC ĐỌC KHAI TRƯỚC")
    print("=" * 84)
    print(f"  L1 MNF_mean trong FREEP12: {mnf}/13 fold -> {L1}")
    print(f"  L2 hình dạng phổ ở lại 13/13: " +
          ", ".join(f"{g}={int(c_freep.get(g, 0))}" for g in SHAPE) + f" -> {L2}")
    print(f"  L3 proxy 13/13: " + ", ".join(f"{p_}={int(c_freep.get(p_, 0))}" for p_ in PROXIES) +
          f" -> {L3}")
    print(f"  L4 không kém: FREEP12 − FREE12 = {ci['point_estimate']:+.2f}pp "
          f"[{ci['ci_lower']:+.2f}, {ci['ci_upper']:+.2f}] | biên +{MARGIN_PP:.2f} -> {L4}")
    if L1 == "bị thay thế" and L2 and L3 and L4:
        reading = "ĐỊNH VỊ THÀNH CÔNG (bản mạnh)"
    elif L1 == "rơi khỏi nhóm ổn định" and L2 and L3 and L4:
        reading = "ĐỊNH VỊ THÀNH CÔNG (bản yếu)"
    else:
        reading = "KHÔNG đủ điều kiện định vị — báo từng thành phần"
    print(f"  -> {reading}")
    r12 = tbl[tbl.config == f"FREEP{K}"].iloc[0]
    print(f"\n  Cặp thật-vs-control FREEP12: lợi THẬT {f0p - r12.rmse:+.2f}pp vs lợi CONTROL "
          f"{r12.gain_control_pp:+.2f}pp")

    tbl.to_csv(os.path.join(RESULTS_DIR, "freep_mrmr_p2.csv"), index=False)
    pd.concat([r.assign(config=n, branch="real") for n, r in res.items()] +
              [r.assign(config=n, branch="control") for n, r in res_c.items()]).to_csv(
        os.path.join(RESULTS_DIR, "freep_mrmr_p2_folds.csv"), index=False)
    stab.assign(L1=L1, L2=L2, L3=L3, L4=L4, reading=reading,
                ci_lower=ci["ci_lower"], ci_upper=ci["ci_upper"]).to_csv(
        os.path.join(RESULTS_DIR, "freep_mrmr_p2_stability.csv"), index=False)
    print(f"\nĐã ghi freep_mrmr_p2*.csv  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
