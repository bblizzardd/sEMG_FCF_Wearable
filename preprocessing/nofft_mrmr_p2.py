"""
Việc 2 — mRMR theo nhóm, GIỚI HẠN đại lượng không cần FFT (v2b, giao thức 2)
===========================================================================
G12 tự do chọn 5/8 nhóm ổn định cần FFT (MNF_mean, MDF_min, MDF_mean,
FInsm5_max; SSC×3 và ZC_mean là miền thời gian). Đó là bằng chứng NGƯỢC với
luận điểm bỏ FFT ở cấu hình cuối. Kết luận "TD-cheap ≡ FD-classic" trước đó chỉ
đúng cho so sánh 9-vs-9 giữa hai bộ định trước, không nói gì về bộ tối ưu.

THIẾT KẾ — KHAI BÁO TRƯỚC KHI CHẠY
  Dữ liệu    : per_cycle_features_v2b.csv (bản chốt ở việc 1 — ngưỡng σ baseline),
               filter_outlier_trials, 12 cơ, giao thức 2 (bỏ rep_idx ≤ 3).
  Ứng viên TD: {MAV, iEMG, WL, ZC, SSC, WAMP, DASDV, RMS} × {max, min, mean}
               = 24 đại lượng nền, mỗi cái × {_N1, _ratio, _diff} = 72 cột.
  Ứng viên tự do: 54 đại lượng nền (như grouped_mrmr_p2.py), chạy lại trên v2b.
  Tiêu chí   : giống hệt grouped_mrmr_p2.py (liên quan = max |trung vị Spearman
               per-trial| qua 3 biến thể, dư thừa = trung bình |Pearson| cặp biến
               thể cùng loại, tham lam, in-fold). Lưới k {6, 8, 12, 16, 20}.
  Mô hình    : RF 200 cây, max_depth 10, LOSO 13 fold.

HỌ H-NOFFT — m = 1 (không cần hiệu chỉnh, α = 0.05)
  delta = RMSE TD12 − RMSE G12 tự do, cặp theo fold.
  Kỳ vọng DƯƠNG. Lý do: mRMR tự do chọn nhóm FFT ở cả 13 fold dù có sẵn toàn bộ
  nhóm TD, nghĩa là theo tiêu chí của nó các nhóm phổ mang thông tin không dư
  thừa với TD; nếu điều đó chuyển thành hiệu năng thì bỏ FFT phải có giá.
    CONFIRMED    -> bỏ FFT có giá đo được; báo giá kèm CI.
    REVERSED     -> TD12 tốt hơn G12 tự do: tiêu chí per-trial của mRMR chọn nhóm
                    FFT không tối ưu cho mô hình; FFT không cần cho G12.
    INCONCLUSIVE -> không phát hiện; KHÔNG được nói "bằng nhau". Đọc bằng CI
                    bootstrap với biên thực tiễn khai báo trước +0.30pp (cùng biên
                    việc 1): CI trên < +0.30pp thì "giá bỏ FFT, nếu có, dưới cận
                    trên"; ngược lại thì dữ liệu không đủ để loại giá ≥ 0.30pp.

MÔ TẢ (không kiểm định): đường giá TD và tự do theo k; GO của bộ TD có mẫu số
  F0_TD (24 cột TD thô — F0 của CÙNG bộ đặc trưng), GO của bộ tự do có mẫu số
  F0 (54 cột thô); TD_ALL (cả 24 nhóm TD, 72 cột) làm trần của nhánh TD; cặp
  thật-vs-control cho G12 tự do và TD12; danh sách nhóm TD ổn định qua 13 fold
  cho firmware — KHÔNG kèm con số hiệu năng (đếm qua mọi fold là chọn toàn cục).

naive tính trên đúng tập hàng (mọi cấu hình cùng một tập hàng — assert).

Output (file mới): data/results/nofft_mrmr_p2.csv
                   data/results/nofft_mrmr_p2_folds.csv
                   data/results/nofft_mrmr_p2_family.csv
                   data/results/nofft_mrmr_p2_stability.csv

Usage:
    python nofft_mrmr_p2.py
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
from grouped_mrmr_p2 import (K_GRID, fold_orders, group_cols, paired_delta_ci,
                             run_grouped, signal_name)
from iqr_filter import filter_outlier_trials
from protocol2_final import ALL_BASE, RF_KWARGS, TARGET, naive_loso, prepare
from verdict import EXPECT_POSITIVE, verdict

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_FOLDS = os.path.join(RESULTS_DIR, "threshold_baseline_p2_folds.csv")

TD_NAMES = ["MAV", "iEMG", "WL", "ZC", "SSC", "WAMP", "DASDV", "RMS"]
TD_GROUPS = [f"{n}_{s}" for n in TD_NAMES for s in ("max", "min", "mean")]
N_ROWS_P2 = 10318
N_FOLDS = 13
K_TEST = 12
MARGIN_PP = 0.30
ALPHA = 0.05


def main():
    t0 = time.time()
    print("=" * 84)
    print("VIỆC 2 — mRMR nhóm giới hạn miền thời gian (không FFT), v2b, giao thức 2, 12 cơ")
    print("=" * 84)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    sets_r, real = prepare(df_raw, shuffled=False)
    sets_c, ctrl = prepare(df_raw, shuffled=True)
    free_groups = list(ALL_BASE)

    # ── Assert dữ liệu và tập ứng viên ───────────────────────────────────
    assert len(real) == N_ROWS_P2 and len(ctrl) == N_ROWS_P2, (len(real), len(ctrl))
    assert real["subject"].nunique() == N_FOLDS
    assert len(free_groups) == 54 and len(TD_GROUPS) == 24
    assert set(TD_GROUPS) <= set(free_groups), set(TD_GROUPS) - set(free_groups)
    td_cols = [c for g in TD_GROUPS for c in group_cols(g)]
    assert len(td_cols) == 72 and all(c in real.columns for c in td_cols)
    assert all(c in real.columns for g in free_groups for c in group_cols(g))
    print(f"\nAssert OK: {N_ROWS_P2} hàng, {N_FOLDS} subject, TD 24 nhóm/72 cột, "
          f"tự do 54 nhóm/162 cột")

    naive = naive_loso(real)["rmse"].mean()
    naive_c = naive_loso(ctrl)["rmse"].mean()

    res, res_c = {}, {}
    res["F0"] = run_loso(RandomForestRegressor, sets_r["F0"], TARGET, real, model_kwargs=RF_KWARGS)
    res_c["F0"] = run_loso(RandomForestRegressor, sets_c["F0"], TARGET, ctrl, model_kwargs=RF_KWARGS)
    res["F0_TD"] = run_loso(RandomForestRegressor, TD_GROUPS, TARGET, real, model_kwargs=RF_KWARGS)
    res_c["F0_TD"] = run_loso(RandomForestRegressor, TD_GROUPS, TARGET, ctrl, model_kwargs=RF_KWARGS)
    res["TD_ALL"] = run_loso(RandomForestRegressor, td_cols, TARGET, real, model_kwargs=RF_KWARGS)
    print(f"  tham chiếu xong   [{time.time()-t0:.0f}s]")

    orders = {
        "free": fold_orders(real, free_groups, verbose=False)[0],
        "td": fold_orders(real, TD_GROUPS, verbose=False)[0],
        "free_ctrl": fold_orders(ctrl, free_groups, verbose=False)[0],
        "td_ctrl": fold_orders(ctrl, TD_GROUPS, verbose=False)[0],
    }
    print(f"  thứ tự nhóm xong   [{time.time()-t0:.0f}s]")
    for k in K_GRID:
        res[f"FREE{k}"] = run_grouped(real, orders["free"], k)
        res[f"TD{k}"] = run_grouped(real, orders["td"], k)
    res_c[f"FREE{K_TEST}"] = run_grouped(ctrl, orders["free_ctrl"], K_TEST)
    res_c[f"TD{K_TEST}"] = run_grouped(ctrl, orders["td_ctrl"], K_TEST)
    print(f"  mô hình xong   [{time.time()-t0:.0f}s]")

    # ── Assert kết quả TRƯỚC khi in bất kỳ phán quyết nào ──────────────────
    subj_set = set(res["F0"]["test_subject"])
    for name, r in list(res.items()) + [(f"{n}_ctrl", r) for n, r in res_c.items()]:
        assert len(r) == N_FOLDS and set(r["test_subject"]) == subj_set, name
    for key, od in orders.items():
        pool = TD_GROUPS if key.startswith("td") else free_groups
        assert len(od) == N_FOLDS, key
        assert all(len(o) >= max(K_GRID) and set(o) <= set(pool) for o in od.values()), key
    assert all(set(o[:K_TEST]) <= set(TD_GROUPS) for o in orders["td"].values())
    prior = pd.read_csv(PRIOR_FOLDS)
    prior = prior[prior.config == "G12_v2b"].sort_values("test_subject")
    mine = res[f"FREE{K_TEST}"].sort_values("test_subject")
    assert np.allclose(prior["rmse"].values, mine["rmse"].values, atol=1e-9), \
        "G12 tự do (v2b) không tái lập threshold_baseline_p2_folds.csv"
    print(f"Assert OK: mọi cấu hình {N_FOLDS} fold cùng tập subject; nhóm TD chỉ lấy từ "
          f"24 ứng viên; G12 tự do tái lập {mine['rmse'].mean():.2f}% từng fold")

    # ── Bảng ───────────────────────────────────────────────────────────────
    f0, f0_td = res["F0"]["rmse"].mean(), res["F0_TD"]["rmse"].mean()
    free12 = res[f"FREE{K_TEST}"]["rmse"].mean()

    def n_sig(key, k):
        return np.mean([len({signal_name(g) for g in o[:k]}) for o in orders[key].values()])

    def n_fft(k):
        return np.mean([sum(g not in TD_GROUPS for g in o[:k]) for o in orders["free"].values()])

    rows = [{"config": "naive", "branch": "-", "n_bases": 0, "n_cols": 0, "rmse": naive,
             "rmse_control": naive_c, "denominator": np.nan}]
    rows.append({"config": "F0", "branch": "tự do", "n_bases": 54, "n_cols": 54,
                 "rmse": f0, "rmse_control": res_c["F0"]["rmse"].mean(), "denominator": f0})
    rows.append({"config": "F0_TD", "branch": "TD", "n_bases": 24, "n_cols": 24,
                 "rmse": f0_td, "rmse_control": res_c["F0_TD"]["rmse"].mean(),
                 "denominator": f0_td})
    rows.append({"config": "TD_ALL", "branch": "TD", "n_bases": 24, "n_cols": 72,
                 "rmse": res["TD_ALL"]["rmse"].mean(), "rmse_control": np.nan,
                 "denominator": f0_td})
    for k in K_GRID:
        for br, key, den in (("tự do", "FREE", f0), ("TD", "TD", f0_td)):
            name = f"{key}{k}"
            rows.append({
                "config": name, "branch": br, "n_bases": k, "n_cols": 3 * k,
                "n_signals": n_sig("free" if key == "FREE" else "td", k),
                "n_fft_groups": n_fft(k) if key == "FREE" else 0.0,
                "rmse": res[name]["rmse"].mean(),
                "rmse_control": res_c[name]["rmse"].mean() if name in res_c else np.nan,
                "denominator": den})
    tbl = pd.DataFrame(rows)
    tbl["GO_vs_F0_same_set_pct"] = (tbl["denominator"] - tbl["rmse"]) / tbl["denominator"] * 100
    tbl["vs_naive_pct"] = (naive - tbl["rmse"]) / naive * 100
    tbl["cost_vs_FREE12_pp"] = tbl["rmse"] - free12
    f0c = {"tự do": res_c["F0"]["rmse"].mean(), "TD": res_c["F0_TD"]["rmse"].mean()}
    tbl["gain_real_pp"] = tbl["denominator"] - tbl["rmse"]
    tbl["gain_control_pp"] = [f0c[b] - rc if b in f0c and np.isfinite(rc) else np.nan
                              for b, rc in zip(tbl["branch"], tbl["rmse_control"])]

    print("\n" + "=" * 84)
    print("BẢNG (12 cơ, giao thức 2, v2b; GO mẫu số = F0 của CÙNG bộ: F0 cho tự do, "
          "F0_TD cho TD)")
    print("=" * 84)
    show = ["config", "branch", "n_bases", "n_cols", "n_signals", "n_fft_groups", "rmse",
            "GO_vs_F0_same_set_pct", "vs_naive_pct", "cost_vs_FREE12_pp",
            "gain_real_pp", "gain_control_pp"]
    print(tbl[show].round(2).to_string(index=False))

    print("\n  Giá so với G12 tự do, bootstrap 95% theo fold (dương = kém hơn G12 tự do):")
    ci_rows = []
    for name in ["F0_TD", "TD_ALL"] + [f"TD{k}" for k in K_GRID] + [f"FREE{k}" for k in K_GRID]:
        if name == f"FREE{K_TEST}":
            continue
        ci = paired_delta_ci(res[name], res[f"FREE{K_TEST}"])
        ci_rows.append({"config": name, **ci})
        print(f"    {name:8s} {ci['point_estimate']:+.2f}pp  [{ci['ci_lower']:+.2f}, "
              f"{ci['ci_upper']:+.2f}]")

    # ── Họ H-NOFFT ────────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("HỌ H-NOFFT (m=1, α=0.05)")
    print("=" * 84)
    cm = compare_paired(res[f"TD{K_TEST}"], res[f"FREE{K_TEST}"], f"TD{K_TEST}",
                        f"G{K_TEST} tự do")
    v = verdict(cm["p_value"], cm["delta_mean"], EXPECT_POSITIVE, alpha=ALPHA,
                claim="bỏ FFT làm G12 xấu đi")
    print(v)
    ci = paired_delta_ci(res[f"TD{K_TEST}"], res[f"FREE{K_TEST}"])
    below = ci["ci_upper"] < MARGIN_PP
    print(f"  CI 95%: {ci['point_estimate']:+.2f}pp [{ci['ci_lower']:+.2f}, "
          f"{ci['ci_upper']:+.2f}] | biên khai báo +{MARGIN_PP:.2f}pp -> "
          f"{'CI trên DƯỚI biên' if below else 'CI trên VƯỢT biên'}")

    print("\n  Cặp thật-vs-control (lợi so với F0 của cùng bộ):")
    for name in (f"FREE{K_TEST}", f"TD{K_TEST}"):
        r = tbl[tbl.config == name].iloc[0]
        print(f"    {name:7s} lợi THẬT {r.gain_real_pp:+.2f}pp  vs  "
              f"lợi CONTROL {r.gain_control_pp:+.2f}pp")

    # ── Danh sách firmware TD (chọn toàn cục, KHÔNG kèm hiệu năng) ─────────
    stab = []
    for g in TD_GROUPS:
        stab.append({"base": g, "signal": signal_name(g),
                     f"folds_in_TD{K_TEST}": sum(g in o[:K_TEST] for o in orders["td"].values()),
                     "median_rank": float(np.median([o.index(g) + 1 for o in orders["td"].values()
                                                     if g in o]))
                     if any(g in o for o in orders["td"].values()) else np.nan})
    stab = pd.DataFrame(stab).sort_values([f"folds_in_TD{K_TEST}", "median_rank"],
                                          ascending=[False, True])
    stable = stab[stab[f"folds_in_TD{K_TEST}"] == N_FOLDS]
    print(f"\n  Nhóm TD có mặt trong TD{K_TEST} ở cả {N_FOLDS} fold ({len(stable)} nhóm, "
          f"{stable.signal.nunique()} đại lượng tín hiệu) — danh sách firmware, "
          f"KHÔNG kèm hiệu năng:")
    print(f"    {list(stable.base)}")

    tbl.to_csv(os.path.join(RESULTS_DIR, "nofft_mrmr_p2.csv"), index=False)
    pd.concat([r.assign(config=n, branch="real") for n, r in res.items()] +
              [r.assign(config=n, branch="control") for n, r in res_c.items()]).to_csv(
        os.path.join(RESULTS_DIR, "nofft_mrmr_p2_folds.csv"), index=False)
    pd.DataFrame([{"claim": "TD12 - FREE12 (bỏ FFT có giá)", "delta_pp": cm["delta_mean"],
                   "p_value": cm["p_value"], "alpha": ALPHA, "state": v.state,
                   "ci_lower": ci["ci_lower"], "ci_upper": ci["ci_upper"],
                   "margin_pp": MARGIN_PP}] + ci_rows).to_csv(
        os.path.join(RESULTS_DIR, "nofft_mrmr_p2_family.csv"), index=False)
    stab.to_csv(os.path.join(RESULTS_DIR, "nofft_mrmr_p2_stability.csv"), index=False)
    print(f"\nĐã ghi 4 file nofft_mrmr_p2*.csv  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
