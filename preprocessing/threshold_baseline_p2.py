"""
Việc 1 — ngưỡng σ từ 3 rep baseline: G12 trên v2 so với v2b
============================================================
v2  : ngưỡng ZC/SSC/WAMP = k·σ của TOÀN trial (gồm rep tương lai).
v2b : ngưỡng = k·σ của 3 rep segment đầu (tính được trên thiết bị).
Chỉ 9 cột {ZC, SSC, WAMP} × {max, min, mean} khác nhau; mọi cột khác
bit-identical (đã assert trong build_features_v2b.py).

THIẾT KẾ — cùng G12 của grouped_mrmr_p2.py: mRMR theo nhóm 54 đại lượng nền ×
{_N1, _ratio, _diff}, in-fold, k = 12, RF 200 cây, LOSO 13 fold, 12 cơ, giao
thức 2. Chọn nhóm chạy lại trong fold trên từng phiên bản dữ liệu (vì pipeline
thật sẽ chọn lại). Hàng mô tả thêm: G12 trên v2b nhưng GIỮ thứ tự nhóm của v2
theo từng fold, để tách phần đổi do giá trị cột khỏi phần đổi do chọn khác nhóm.

HỌ H-THR — KHAI BÁO TRƯỚC KHI CHẠY, Holm step-down, m = 2
  H-THR-1  delta = RMSE G12(v2b) − RMSE G12(v2), cặp theo fold.
           Kỳ vọng DƯƠNG. Lý do: giả thuyết đang kiểm là σ_trial rò rỉ N_total;
           nếu đúng thì bỏ nó đi làm RMSE tăng.
           CONFIRMED    -> có kênh rò rỉ thứ ba; v2 thổi phồng; v2b thành bản chính.
           REVERSED     -> v2b tốt hơn rõ rệt: ngưỡng baseline là đặc trưng TỐT HƠN
                           (σ_trial bị mỏi thổi lên nên ngưỡng quá cao cho rep sớm,
                           làm cùn ZC/SSC), không phải bằng chứng rò rỉ.
           INCONCLUSIVE -> không phát hiện; KHÔNG được nói "bằng nhau". Đọc bằng
                           CI bootstrap với BIÊN THỰC TIỄN khai báo trước 0.30pp
                           (bằng bước G8→G12 của note trước, ≈11% lợi thật 2.72pp
                           của G12 so với F0): CI trên < +0.30pp thì phát biểu
                           "rò rỉ, nếu có, dưới 0.30pp".
  H-THR-2  control xáo trộn trong trial trên v2b: delta = RMSE F0ctrl − RMSE
           G12ctrl. Kỳ vọng DƯƠNG NẾU có rò rỉ (G12 vẫn hơn F0 khi thứ tự rep
           đã bị phá).
           CONFIRMED    -> pipeline v2b tạo lợi giả không cần thứ tự rep: có vấn đề.
           REVERSED     -> G12 KÉM F0 trên dữ liệu xáo trộn: bằng chứng KHÔNG rò rỉ.
           INCONCLUSIVE -> không phát hiện lợi giả.

naive tính trên đúng tập hàng (v2 và v2b có cùng tập hàng — assert).

Output (file mới): data/results/threshold_baseline_p2.csv
                   data/results/threshold_baseline_p2_folds.csv
                   data/results/threshold_baseline_p2_family.csv

Usage:
    python threshold_baseline_p2.py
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
from grouped_mrmr_p2 import fold_orders, group_cols, paired_delta_ci, run_grouped
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, V2_CSV, naive_loso, prepare
from verdict import EXPECT_POSITIVE, verdict

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_FOLDS = os.path.join(RESULTS_DIR, "grouped_mrmr_p2_folds.csv")

K = 12
N_ROWS_P2 = 10318
N_FOLDS = 13
MARGIN_PP = 0.30
ALPHA = 0.05
KEYS = ["subject", "trial", "rep_idx"]


def holm_verdicts(tests, m):
    """tests: list of (claim, cmp_dict). Holm step-down, trả về list Verdict."""
    out, stopped = [], False
    for rank, (claim, cm) in enumerate(sorted(tests, key=lambda t: t[1]["p_value"])):
        a = ALPHA / (m - rank)
        if not stopped and not (cm["p_value"] < a):
            stopped = True
        out.append((claim, cm, a, verdict(cm["p_value"], cm["delta_mean"], EXPECT_POSITIVE,
                                          alpha=0.0 if stopped else a, claim=claim)))
    return out


def load(path):
    df_raw = filter_outlier_trials(pd.read_csv(path), min_reps=10, verbose=False)
    sets_r, real = prepare(df_raw, shuffled=False)
    sets_c, ctrl = prepare(df_raw, shuffled=True)
    return sets_r, real, sets_c, ctrl


def main():
    t0 = time.time()
    print("=" * 84)
    print("VIỆC 1 — G12 với ngưỡng σ_trial (v2) và σ_baseline (v2b), giao thức 2, 12 cơ")
    print("=" * 84)

    groups = list(ALL_BASE)
    data = {"v2": load(V2_CSV), "v2b": load(V2B_CSV)}

    # ── Assert cấu trúc dữ liệu ─────────────────────────────────────────────
    r2, r2b = data["v2"][1], data["v2b"][1]
    for tag, (sr, real, sc, ctrl) in data.items():
        assert len(real) == N_ROWS_P2 and len(ctrl) == N_ROWS_P2, (tag, len(real), len(ctrl))
        assert real["subject"].nunique() == N_FOLDS, (tag, real["subject"].nunique())
        assert len(groups) == 54 and len(sr["F0"]) == 54, tag
        assert all(c in real.columns for g in groups for c in group_cols(g)), tag
    assert (r2[KEYS].values == r2b[KEYS].values).all(), "tập hàng v2 ≠ v2b"
    assert np.array_equal(r2[TARGET].values, r2b[TARGET].values), "FCF v2 ≠ v2b"
    thr9 = [f"{n}_{s}" for n in ("ZC", "SSC", "WAMP") for s in ("max", "min", "mean")]
    changed = [c for c in data["v2"][0]["F0"]
               if not np.array_equal(r2[c].values, r2b[c].values, equal_nan=True)]
    assert set(changed) <= set(thr9), f"cột ngoài 9 cột ngưỡng bị đổi: {changed}"
    print(f"\nAssert OK: {N_ROWS_P2} hàng, {N_FOLDS} subject, 54 nhóm × 3 biến thể, "
          f"cột thô khác nhau = {len(changed)} (⊆ 9 cột ngưỡng)")

    naive = naive_loso(r2)["rmse"].mean()
    naive_c = naive_loso(data["v2"][3])["rmse"].mean()

    res, orders = {}, {}
    for tag, (sr, real, sc, ctrl) in data.items():
        res[f"F0_{tag}"] = run_loso(RandomForestRegressor, sr["F0"], TARGET, real,
                                    model_kwargs=RF_KWARGS)
        res[f"F0ctrl_{tag}"] = run_loso(RandomForestRegressor, sc["F0"], TARGET, ctrl,
                                        model_kwargs=RF_KWARGS)
        orders[tag], _ = fold_orders(real, groups, verbose=False)
        orders[f"ctrl_{tag}"], _ = fold_orders(ctrl, groups, verbose=False)
        res[f"G12_{tag}"] = run_grouped(real, orders[tag], K)
        res[f"G12ctrl_{tag}"] = run_grouped(ctrl, orders[f"ctrl_{tag}"], K)
        print(f"  {tag} xong   [{time.time()-t0:.0f}s]")
    res["G12_v2b_ordersv2"] = run_grouped(r2b, orders["v2"], K)

    # ── Assert kết quả trước khi in phán quyết ────────────────────────────
    for name, r in res.items():
        assert len(r) == N_FOLDS and r["test_subject"].nunique() == N_FOLDS, name
        assert set(r["test_subject"]) == set(res["F0_v2"]["test_subject"]), name
    for key, od in orders.items():
        assert len(od) == N_FOLDS and all(len(o) >= K for o in od.values()), key
        assert all(len({c for g in o[:K] for c in group_cols(g)}) == 3 * K
                   for o in od.values()), key
    prior = pd.read_csv(PRIOR_FOLDS)
    prior_g12 = prior[(prior.config == "G12") & (prior.branch == "real")].sort_values("test_subject")
    mine = res["G12_v2"].sort_values("test_subject")
    assert np.allclose(prior_g12["rmse"].values, mine["rmse"].values, atol=1e-9), \
        "G12(v2) không tái lập grouped_mrmr_p2_folds.csv"
    print(f"Assert OK: mọi cấu hình {N_FOLDS} fold, G12 = {3*K} cột mỗi fold, "
          f"G12(v2) tái lập {mine['rmse'].mean():.2f}% từng fold")

    # ── Bảng ───────────────────────────────────────────────────────────────
    rows = [{"config": "naive", "data": "v2=v2b", "rmse": naive, "rmse_control": naive_c}]
    for tag in ("v2", "v2b"):
        rows.append({"config": "F0", "data": tag, "rmse": res[f"F0_{tag}"]["rmse"].mean(),
                     "rmse_control": res[f"F0ctrl_{tag}"]["rmse"].mean()})
        rows.append({"config": "G12", "data": tag, "rmse": res[f"G12_{tag}"]["rmse"].mean(),
                     "rmse_control": res[f"G12ctrl_{tag}"]["rmse"].mean()})
    rows.append({"config": "G12 (thứ tự nhóm v2)", "data": "v2b",
                 "rmse": res["G12_v2b_ordersv2"]["rmse"].mean(), "rmse_control": np.nan})
    tbl = pd.DataFrame(rows)
    f0 = {t: res[f"F0_{t}"]["rmse"].mean() for t in ("v2", "v2b")}
    f0c = {t: res[f"F0ctrl_{t}"]["rmse"].mean() for t in ("v2", "v2b")}
    tbl["GO_vs_F0_same_data_pct"] = [
        np.nan if r.data not in f0 else (f0[r.data] - r.rmse) / f0[r.data] * 100
        for r in tbl.itertuples()]
    tbl["vs_naive_pct"] = (naive - tbl["rmse"]) / naive * 100
    tbl["gain_real_pp"] = [np.nan if r.data not in f0 else f0[r.data] - r.rmse
                           for r in tbl.itertuples()]
    tbl["gain_control_pp"] = [np.nan if (r.data not in f0c or pd.isna(r.rmse_control))
                              else f0c[r.data] - r.rmse_control for r in tbl.itertuples()]

    print("\n" + "=" * 84)
    print("BẢNG (12 cơ, giao thức 2; GO có mẫu số F0 của CÙNG phiên bản dữ liệu)")
    print("=" * 84)
    print(tbl.round(2).to_string(index=False))

    # ── Họ H-THR ──────────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("HỌ H-THR (Holm step-down, m=2)")
    print("=" * 84)
    tests = [
        ("H-THR-1 bỏ σ_trial làm G12 xấu đi (rò rỉ)",
         compare_paired(res["G12_v2b"], res["G12_v2"], "G12(v2b)", "G12(v2)")),
        ("H-THR-2 control v2b: G12 vẫn hơn F0 khi xáo trộn (rò rỉ)",
         compare_paired(res["F0ctrl_v2b"], res["G12ctrl_v2b"], "F0ctrl(v2b)", "G12ctrl(v2b)")),
    ]
    fam_rows = []
    for claim, cm, a, v in holm_verdicts(tests, m=2):
        print(v)
        fam_rows.append({"claim": claim, "delta_pp": cm["delta_mean"], "p_value": cm["p_value"],
                         "holm_alpha": a, "state": v.state})

    ci = paired_delta_ci(res["G12_v2b"], res["G12_v2"])
    ci_fixed = paired_delta_ci(res["G12_v2b_ordersv2"], res["G12_v2"])
    print(f"\n  G12(v2b) − G12(v2), bootstrap 95% theo fold: {ci['point_estimate']:+.2f}pp "
          f"[{ci['ci_lower']:+.2f}, {ci['ci_upper']:+.2f}]  | biên khai báo +{MARGIN_PP:.2f}pp "
          f"-> {'CI trên DƯỚI biên' if ci['ci_upper'] < MARGIN_PP else 'CI trên VƯỢT biên'}")
    print(f"  Giữ thứ tự nhóm v2 (chỉ đổi giá trị cột): {ci_fixed['point_estimate']:+.2f}pp "
          f"[{ci_fixed['ci_lower']:+.2f}, {ci_fixed['ci_upper']:+.2f}]")
    fam_rows.append({"claim": "CI G12(v2b)-G12(v2)", "delta_pp": ci["point_estimate"],
                     "ci_lower": ci["ci_lower"], "ci_upper": ci["ci_upper"],
                     "margin_pp": MARGIN_PP})
    fam_rows.append({"claim": "CI G12(v2b, orders v2)-G12(v2)",
                     "delta_pp": ci_fixed["point_estimate"],
                     "ci_lower": ci_fixed["ci_lower"], "ci_upper": ci_fixed["ci_upper"]})

    print("\n  Cặp thật-vs-control (lợi so với F0 cùng phiên bản):")
    for tag in ("v2", "v2b"):
        r = tbl[(tbl.config == "G12") & (tbl.data == tag)].iloc[0]
        print(f"    G12 {tag:4s} lợi THẬT {r.gain_real_pp:+.2f}pp  vs  "
              f"lợi CONTROL {r.gain_control_pp:+.2f}pp")

    # ── Nhóm được chọn thay đổi ra sao ─────────────────────────────────────
    print("\n  Nhóm có mặt trong G12 ở cả 13 fold:")
    for tag in ("v2", "v2b"):
        cnt = pd.Series([g for o in orders[tag].values() for g in o[:K]]).value_counts()
        stable = sorted(cnt[cnt == N_FOLDS].index)
        print(f"    {tag:4s} ({len(stable)}): {stable}")

    tbl.to_csv(os.path.join(RESULTS_DIR, "threshold_baseline_p2.csv"), index=False)
    pd.concat([r.assign(config=n) for n, r in res.items()]).to_csv(
        os.path.join(RESULTS_DIR, "threshold_baseline_p2_folds.csv"), index=False)
    pd.DataFrame(fam_rows).to_csv(
        os.path.join(RESULTS_DIR, "threshold_baseline_p2_family.csv"), index=False)
    print(f"\nĐã ghi 3 file threshold_baseline_p2*.csv  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
