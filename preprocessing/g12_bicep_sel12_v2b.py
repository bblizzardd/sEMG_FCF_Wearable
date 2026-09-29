"""
Bicep L+R: CHỌN nhóm trên 12 cơ, CHẤM ĐIỂM trên Bicep (v2b, giao thức 2)
=======================================================================
Lần chạy trước (g12_bicep_v2b.py) chọn G12 in-fold CHỈ trên ~22 trial Bicep của
subject train: GO 14.56%, hơn naive 13.79%, giá rút gọn so với F1_FULL +0.87pp,
chỉ 5 nhóm ổn định qua 13 fold. Thiết bị nạp MỘT bộ G12 bất kể cơ nào, nên
thiết kế sát triển khai hơn là chọn trên toàn bộ 12 cơ của subject train.

THIẾT KẾ — KHAI BÁO TRƯỚC KHI CHẠY
  Chỉ đổi MỘT thứ so với g12_bicep_v2b.py: dữ liệu dùng để CHỌN nhóm.
    - Chọn nhóm: mRMR theo nhóm, k = 12, in-fold, trên các trial của CẢ 12 cơ
      thuộc subject train (subject test không tham gia chọn -> không rò rỉ). Đây
      chính là thứ tự nhóm của số chính 12 cơ, nên bộ nạp firmware trùng nhau.
    - Mô hình: RF huấn luyện trên Bicep L+R của subject train, chấm điểm trên
      Bicep L+R của subject test — GIỐNG lần trước. Vì vậy naive, F0, F1_FULL
      giữ nguyên và giá rút gọn so trực tiếp được.
  VAI TRÒ: kết quả này THAY THẾ con số phạm vi ứng dụng (14.56% / 13.79%) bất kể
  tốt hay xấu hơn, vì nó khớp cách thiết bị hoạt động. Lần chọn-trên-Bicep giữ
  lại làm phân tích độ nhạy. Không được đổi vai trò sau khi thấy kết quả.
  BÁO CÁO: cả GO (mẫu số F0) lẫn "hơn naive", đặt cạnh nhau; không chọn một trong
  hai sau khi thấy kết quả (mẫu số của ngưỡng chờ thầy quyết).

HỌ H-SEL — m = 1, α = 0.05
  delta = RMSE G12(chọn trên Bicep) − RMSE G12(chọn trên 12 cơ). Kỳ vọng DƯƠNG:
  phép chọn có gấp ~6 lần dữ liệu thì ổn định hơn và tốt hơn.
    CONFIRMED    -> chọn trên dữ liệu lớn tốt hơn; giá rút gọn +0.87pp trước đó
                    phần lớn do nhiễu chọn lọc.
    REVERSED     -> bộ chọn riêng cho Bicep tốt hơn rõ: đặc trưng phụ thuộc cơ,
                    luận cứ cho bộ firmware theo từng cơ.
    INCONCLUSIVE -> không phát hiện; đọc bằng CI.
  Mô tả: giá so với F1_FULL kèm CI bootstrap cho cả hai cách chọn; cặp
  thật-vs-control; CI bootstrap của GO và của "hơn naive".

Output (file mới): data/results/g12_bicep_sel12_v2b.csv, _folds.csv

Usage:
    python g12_bicep_sel12_v2b.py
"""

import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired, run_loso
from g12_bicep_v2b import BICEPS, N_FOLDS, N_ROWS, N_TRIALS
from grouped_mrmr_p2 import fold_orders, group_cols, paired_delta_ci, run_grouped
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, naive_loso, prepare
from verdict import EXPECT_POSITIVE, verdict

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_FOLDS = os.path.join(RESULTS_DIR, "g12_bicep_v2b_folds.csv")
K = 12
N_ROWS_12 = 10318
STABLE_12_MUSCLE = {"FInsm5_max", "MDF_mean", "MDF_min", "MNF_mean",
                    "SSC_max", "SSC_mean", "SSC_min", "ZC_mean"}


def ratio_ci(num_a, num_b, den, n_boot=10000, seed=42):
    """CI của (mean(num_a) − mean(num_b)) / mean(den) × 100 bằng lấy mẫu lại fold."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(den), size=(n_boot, len(den)))
    v = (num_a[idx].mean(1) - num_b[idx].mean(1)) / den[idx].mean(1) * 100
    return np.percentile(v, 2.5), np.percentile(v, 97.5)


def main():
    t0 = time.time()
    print("=" * 84)
    print("Bicep L+R — chọn G12 trên 12 cơ, chấm điểm trên Bicep (v2b, giao thức 2)")
    print("=" * 84)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    sets_r, real12 = prepare(df_raw, shuffled=False)
    sets_c, ctrl12 = prepare(df_raw, shuffled=True)
    real = real12[real12["muscle"].isin(BICEPS)].reset_index(drop=True)
    ctrl = ctrl12[ctrl12["muscle"].isin(BICEPS)].reset_index(drop=True)
    groups = list(ALL_BASE)

    # ── Assert dữ liệu ─────────────────────────────────────────────────────
    assert len(real12) == N_ROWS_12 and len(ctrl12) == N_ROWS_12
    for tag, d in (("real", real), ("ctrl", ctrl)):
        assert len(d) == N_ROWS and set(d["muscle"]) == set(BICEPS), tag
        assert d.groupby(["subject", "trial"]).ngroups == N_TRIALS and d["subject"].nunique() == N_FOLDS
    assert set(real["subject"]) == set(real12["subject"])
    print(f"\nAssert OK: chọn trên {N_ROWS_12} rep (12 cơ); chấm trên {N_ROWS} rep, "
          f"{N_TRIALS} trial Bicep, {N_FOLDS} subject")

    naive = naive_loso(real)["rmse"].mean()
    res, res_c = {}, {}
    res["F0"] = run_loso(RandomForestRegressor, sets_r["F0"], TARGET, real, model_kwargs=RF_KWARGS)
    res_c["F0"] = run_loso(RandomForestRegressor, sets_c["F0"], TARGET, ctrl, model_kwargs=RF_KWARGS)
    res["F1_FULL"] = run_loso(RandomForestRegressor, sets_r["F1_FULL"], TARGET, real,
                              model_kwargs=RF_KWARGS)
    orders_b, _ = fold_orders(real, groups, verbose=False)
    orders_12, _ = fold_orders(real12, groups, verbose=False)
    orders_12c, _ = fold_orders(ctrl12, groups, verbose=False)
    res["G12_selBicep"] = run_grouped(real, orders_b, K)
    res["G12_sel12"] = run_grouped(real, orders_12, K)
    res_c["G12_sel12"] = run_grouped(ctrl, orders_12c, K)
    print(f"  chạy xong   [{time.time()-t0:.0f}s]")

    # ── Assert kết quả TRƯỚC khi in phán quyết ────────────────────────────
    subj = set(real["subject"])
    for name, r in list(res.items()) + [(n + "_ctrl", r) for n, r in res_c.items()]:
        assert len(r) == N_FOLDS and set(r["test_subject"]) == subj, name
    for od in (orders_b, orders_12, orders_12c):
        assert len(od) == N_FOLDS and set(od) == subj
        assert all(len({c for g in o[:K] for c in group_cols(g)}) == 3 * K for o in od.values())
    prior = pd.read_csv(PRIOR_FOLDS)
    for mine, cfg, br in ((res["F0"], "F0", "real"), (res["F1_FULL"], "F1_FULL", "real"),
                          (res["G12_selBicep"], "G12", "real"), (res_c["F0"], "F0", "control")):
        p = prior[(prior.config == cfg) & (prior.branch == br)].sort_values("test_subject")
        assert np.allclose(p["rmse"].values, mine.sort_values("test_subject")["rmse"].values,
                           atol=1e-9), f"{cfg}/{br} không tái lập g12_bicep_v2b_folds.csv"
    cnt12 = pd.Series([g for o in orders_12.values() for g in o[:K]]).value_counts()
    stable12 = set(cnt12[cnt12 == N_FOLDS].index)
    assert stable12 == STABLE_12_MUSCLE, stable12 ^ STABLE_12_MUSCLE
    print("Assert OK: 13 fold mọi cấu hình; F0, F1_FULL, G12(chọn trên Bicep), F0 control "
          "tái lập lần trước từng fold; thứ tự nhóm 12 cơ cho đúng 8 nhóm ổn định của số chính")

    s = lambda r: r.sort_values("test_subject")["rmse"].values
    f0, full = res["F0"]["rmse"].mean(), res["F1_FULL"]["rmse"].mean()
    f0c = res_c["F0"]["rmse"].mean()
    naive_arr = naive_loso(real).sort_values("test_subject")["rmse"].values
    rows = []
    for name, nc in (("naive", 0), ("F0", 54), ("F1_FULL", 162), ("G12_selBicep", 36),
                     ("G12_sel12", 36)):
        rmse = naive if name == "naive" else res[name]["rmse"].mean()
        row = {"config": name, "n_cols": nc, "rmse": rmse,
               "GO_pct": (f0 - rmse) / f0 * 100, "vs_naive_pct": (naive - rmse) / naive * 100,
               "cost_vs_FULL_pp": rmse - full}
        if name.startswith("G12"):
            row["GO_ci"] = "[%.2f, %.2f]" % ratio_ci(s(res["F0"]), s(res[name]), s(res["F0"]))
            row["vs_naive_ci"] = "[%.2f, %.2f]" % ratio_ci(naive_arr, s(res[name]), naive_arr)
            ci = paired_delta_ci(res[name], res["F1_FULL"])
            row["cost_ci"] = f"[{ci['ci_lower']:+.2f}, {ci['ci_upper']:+.2f}]"
            row["role"] = "HEADLINE phạm vi ứng dụng" if name == "G12_sel12" else "độ nhạy"
        if name in res_c:
            row["gain_real_pp"] = f0 - rmse
            row["gain_control_pp"] = f0c - res_c[name]["rmse"].mean()
        rows.append(row)
    tbl = pd.DataFrame(rows)

    print("\n" + "=" * 84)
    print("BẢNG — Bicep L+R, v2b, P2 (GO mẫu số F0 cùng tập hàng; 'hơn naive' đặt cạnh)")
    print("=" * 84)
    print(tbl.round(2).to_string(index=False))

    print("\n" + "=" * 84)
    print("HỌ H-SEL (m=1, α=0.05)")
    print("=" * 84)
    cm = compare_paired(res["G12_selBicep"], res["G12_sel12"], "G12(chọn Bicep)", "G12(chọn 12 cơ)")
    v = verdict(cm["p_value"], cm["delta_mean"], EXPECT_POSITIVE, alpha=0.05,
                claim="chọn trên 12 cơ tốt hơn chọn trên Bicep")
    print(v)
    ci = paired_delta_ci(res["G12_selBicep"], res["G12_sel12"])
    print(f"  CI 95%: {ci['point_estimate']:+.2f}pp [{ci['ci_lower']:+.2f}, {ci['ci_upper']:+.2f}]")

    h = tbl[tbl.config == "G12_sel12"].iloc[0]
    print(f"\n  HEADLINE phạm vi ứng dụng (khai trước là số thay thế): RMSE {h.rmse:.2f}% | "
          f"GO {h.GO_pct:.2f}% {h.GO_ci} | hơn naive {h.vs_naive_pct:.2f}% {h.vs_naive_ci}")
    print(f"  Cặp thật-vs-control: lợi THẬT {h.gain_real_pp:+.2f}pp vs lợi CONTROL "
          f"{h.gain_control_pp:+.2f}pp")

    tbl.to_csv(os.path.join(RESULTS_DIR, "g12_bicep_sel12_v2b.csv"), index=False)
    pd.concat([r.assign(config=n, branch="real") for n, r in res.items()] +
              [r.assign(config=n, branch="control") for n, r in res_c.items()]).to_csv(
        os.path.join(RESULTS_DIR, "g12_bicep_sel12_v2b_folds.csv"), index=False)
    pd.DataFrame([{"claim": v.claim, "delta_pp": cm["delta_mean"], "p_value": cm["p_value"],
                   "alpha": 0.05, "state": v.state, "ci_lower": ci["ci_lower"],
                   "ci_upper": ci["ci_upper"]}]).to_csv(
        os.path.join(RESULTS_DIR, "g12_bicep_sel12_v2b_family.csv"), index=False)
    print(f"\nĐã ghi g12_bicep_sel12_v2b*.csv  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
