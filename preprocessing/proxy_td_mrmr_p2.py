"""
H-PROXY — nhánh TD thiệt vì BIỂU DIỄN hay vì THÔNG TIN?
=======================================================
DECISION_NOTES_nofft_mrmr.md kết luận bỏ FFT có giá +1.10pp và "mất mát nằm ở
nguồn thông tin" vì TD_ALL (72 cột) vẫn kém +1.03pp. Giả thuyết cạnh tranh chưa
bị loại: RANDOM FOREST KHÔNG TẠO ĐƯỢC TỈ SỐ. Cây chia theo ngưỡng trên từng biến,
nên không biểu diễn được a/b trừ khi tỉ số được đưa vào sẵn. Mà đại lượng phổ
nhánh TD thiếu lại chính là tỉ số của các cột TD đã có:

  với tín hiệu trung bình 0,  f_rms = (1/2π)·sqrt( mean(ẋ²) / mean(x²) ) ∝ DASDV/RMS

tức sqrt(SM2/SM0) — một moment phổ không cần FFT, khác trọng số với MNF = SM1/SM0.

THIẾT KẾ — KHAI BÁO TRƯỚC KHI CHẠY
  Dữ liệu    : v2b, filter_outlier_trials, 12 cơ, giao thức 2 (n = 10 318, 13 fold).
  Proxy (đúng 2 đại lượng nền mới, dựng từ cột đã có, tính theo từng rep):
    FRMS = DASDV_mean / RMS_mean
           DASDV và RMS cùng tính trên ba phần ba của cùng tín hiệu đã lọc, cùng
           bất biến theo độ dài -> proxy sqrt(SM2/SM0).
    FL1  = [WL_mean / (rep_duration_s · fs / 3)] / MAV_mean
           WL là đại lượng TÍCH LUỸ (Σ|Δx|) nên WL/MAV thô lẫn thời lượng rep —
           một kênh không phải phổ. Chia cho số mẫu xấp xỉ của một phần ba đưa
           về mean|Δx|, proxy tần số dạng L1. rep_duration_s có sẵn khi rep kết
           thúc nên nhân quả. Chẩn đoán mô tả kèm theo: Spearman trong trial của
           FL1 và của WL_mean/MAV_mean thô với rep_duration_s.
  Mỗi proxy nhận đủ 3 biến thể neo -> tập ứng viên TDP = 24 nhóm TD + 2 = 26 nhóm.
  Control xáo trộn: xáo khối ALL_BASE + rep_duration_s bằng CÙNG hoán vị rồi mới
  dựng proxy, để tử và mẫu của tỉ số luôn cùng một rep.
  Tiêu chí, k, mô hình: giống hệt grouped_mrmr_p2.py / nofft_mrmr_p2.py.

HỌ H-PROXY — Holm step-down, m = 2
  H-PROXY-1  delta = RMSE TD12 − RMSE TDP12. Kỳ vọng DƯƠNG (proxy giúp nhánh TD).
             REVERSED -> thêm proxy làm tệ đi (mRMR đẩy nhóm tốt hơn ra ngoài).
  H-PROXY-2  delta = RMSE TDP12 − RMSE G12 tự do. Kỳ vọng DƯƠNG (vẫn còn khoảng
             cách với bộ có FFT). REVERSED -> TD + proxy hơn cả bộ có FFT.
  Tỉ lệ lấy lại R = (TD12 − TDP12)/(TD12 − G12 tự do), CI bootstrap theo fold.
  "Lấy lại PHẦN LỚN" nghĩa là R ≥ 50% — ngưỡng khai báo trước.

  ĐỌC KẾT QUẢ (khai trước):
    - H1 CONFIRMED và R ≥ 50%  -> thông tin phổ CÓ trong miền thời gian, RF không
      tự rút ra được; kết luận "mất mát ở nguồn thông tin" bị bác; nếu thêm H2
      INCONCLUSIVE với CI trên < +0.30pp thì FFT không cần.
    - H1 không CONFIRMED hoặc R < 50%, và H2 CONFIRMED -> kết luận hiện tại mạnh
      hơn: đã loại giả thuyết cạnh tranh rõ ràng nhất (với HAI proxy này).
    - Các tổ hợp khác -> báo từng phần, không gộp thành một câu.

MÔ TẢ: đường giá TDP theo k, TDP_ALL (26 nhóm, 78 cột); GO của TDP có mẫu số
  F0_TDP (26 cột thô, F0 cùng bộ); proxy có được chọn ở cả 13 fold không; độ liên
  quan per-trial của proxy so với MNF_mean; cặp thật-vs-control cho TDP12.

Output (file mới): data/results/proxy_td_mrmr_p2.csv, _folds.csv, _family.csv,
                   _stability.csv

Usage:
    python proxy_td_mrmr_p2.py
"""

import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from build_features_v2 import SAMPLE_FREQ
from eval_protocols import compare_paired, run_loso
from grouped_mrmr_p2 import (K_GRID, fold_orders, group_cols, paired_delta_ci,
                             per_trial_rho_matrix, run_grouped, signal_name)
from iqr_filter import filter_outlier_trials
from n1_boundary_check import shuffle_rows_within_trial
from n1_features import apply_N1_zscore, build_all_feature_sets
from nofft_mrmr_p2 import TD_GROUPS
from protocol2_final import ALL_BASE, BASELINE_N, RF_KWARGS, SEED, TARGET, naive_loso, prepare
from verdict import EXPECT_POSITIVE, verdict

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
PRIOR_FOLDS = os.path.join(RESULTS_DIR, "nofft_mrmr_p2_folds.csv")

PROXIES = ["FRMS_mean", "FL1_mean"]
TDP_GROUPS = TD_GROUPS + PROXIES
N_ROWS_P2 = 10318
N_FOLDS = 13
K_TEST = 12
MARGIN_PP = 0.30
RECOVERY_MAJOR = 0.50
ALPHA = 0.05
FREE_GROUPS = list(ALL_BASE)


def add_proxies(df):
    out = df.copy()
    out["FRMS_mean"] = out["DASDV_mean"] / out["RMS_mean"]
    out["FL1_mean"] = (out["WL_mean"] / (out["rep_duration_s"] * SAMPLE_FREQ / 3)) / out["MAV_mean"]
    out["WLMAV_raw_diag"] = out["WL_mean"] / out["MAV_mean"]
    return out


def prepare_with_proxy(df_raw, shuffled):
    """Như protocol2_final.prepare nhưng thêm 2 proxy trước khi neo."""
    base = df_raw
    if shuffled:
        base = shuffle_rows_within_trial(base, ALL_BASE + ["rep_duration_s"], seed=SEED)
    base = add_proxies(base)
    cols = ALL_BASE + PROXIES
    drop = [c for c in base.columns if c.endswith("_N1")]
    enriched = apply_N1_zscore(base.drop(columns=drop), cols=cols,
                               baseline_n=BASELINE_N, report=False)
    sets, enriched = build_all_feature_sets(enriched, cols=cols)
    return sets, enriched[enriched["rep_idx"] > BASELINE_N].reset_index(drop=True)


def holm(tests, m):
    out, stopped = [], False
    for rank, (claim, cm) in enumerate(sorted(tests, key=lambda t: t[1]["p_value"])):
        a = ALPHA / (m - rank)
        if not stopped and not (cm["p_value"] < a):
            stopped = True
        out.append((claim, cm, a, verdict(cm["p_value"], cm["delta_mean"], EXPECT_POSITIVE,
                                          alpha=0.0 if stopped else a, claim=claim)))
    return out


def recovery_ci(td, tdp, free, n_boot=10000, seed=42):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(td), size=(n_boot, len(td)))
    a, b, c = td[idx].mean(1), tdp[idx].mean(1), free[idx].mean(1)
    gap = a - c
    r = np.where(np.abs(gap) > 1e-12, (a - b) / gap, np.nan)
    return np.nanpercentile(r, 2.5), np.nanpercentile(r, 97.5)


def main():
    t0 = time.time()
    print("=" * 84)
    print("H-PROXY — thêm tỉ số DASDV/RMS và WL/MAV (chuẩn hoá) vào nhánh TD, v2b, P2, 12 cơ")
    print("=" * 84)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    sets_r, real = prepare_with_proxy(df_raw, shuffled=False)
    sets_c, ctrl = prepare_with_proxy(df_raw, shuffled=True)
    _, real_ref = prepare(df_raw, shuffled=False)

    # ── Assert dữ liệu ─────────────────────────────────────────────────────
    assert len(real) == N_ROWS_P2 and len(ctrl) == N_ROWS_P2, (len(real), len(ctrl))
    assert real["subject"].nunique() == N_FOLDS
    assert len(TD_GROUPS) == 24 and len(TDP_GROUPS) == 26
    tdp_cols = [c for g in TDP_GROUPS for c in group_cols(g)]
    assert len(tdp_cols) == 78 and all(c in real.columns for c in tdp_cols)
    assert all(c in real.columns for g in FREE_GROUPS for c in group_cols(g))
    base_cols = [c for g in FREE_GROUPS for c in group_cols(g)]
    assert (real[["subject", "trial", "rep_idx"]].values ==
            real_ref[["subject", "trial", "rep_idx"]].values).all()
    for c in base_cols:
        assert np.array_equal(real[c].values, real_ref[c].values, equal_nan=True), \
            f"{c}: thêm proxy làm đổi cột có sẵn"
    n_nan = {p: int(real[p].isna().sum()) for p in PROXIES}
    n_inf = {p: int(np.isinf(real[p]).sum()) for p in PROXIES}
    assert all(v == 0 for v in n_inf.values()), n_inf
    print(f"\nAssert OK: {N_ROWS_P2} hàng, {N_FOLDS} subject, TDP 26 nhóm/78 cột; 162 cột có sẵn "
          f"bit-identical với prepare() gốc; NaN proxy = {n_nan}, inf = 0")

    # ── Chẩn đoán proxy (mô tả) ────────────────────────────────────────────
    def within_trial_rho(df, a, b):
        rh = [g[a].corr(g[b], method="spearman") for _, g in df.groupby(["subject", "trial"])
              if g[a].notna().sum() >= 10]
        return float(np.nanmedian(rh))

    print("\n--- Chẩn đoán proxy (mô tả) ---")
    for p in PROXIES + ["WLMAV_raw_diag"]:
        print(f"  {p:15s} trung vị Spearman trong trial với rep_duration_s = "
              f"{within_trial_rho(real, p, 'rep_duration_s'):+.3f} | với FCF = "
              f"{within_trial_rho(real, p, TARGET):+.3f} | với MNF_mean = "
              f"{within_trial_rho(real, p, 'MNF_mean'):+.3f}")
    print(f"  {'MNF_mean':15s} trung vị Spearman trong trial với FCF = "
          f"{within_trial_rho(real, 'MNF_mean', TARGET):+.3f}")

    naive = naive_loso(real)["rmse"].mean()
    naive_c = naive_loso(ctrl)["rmse"].mean()
    f0_tdp_cols = TDP_GROUPS

    res, res_c = {}, {}
    res["F0_TDP"] = run_loso(RandomForestRegressor, f0_tdp_cols, TARGET, real, model_kwargs=RF_KWARGS)
    res_c["F0_TDP"] = run_loso(RandomForestRegressor, f0_tdp_cols, TARGET, ctrl, model_kwargs=RF_KWARGS)
    res["TDP_ALL"] = run_loso(RandomForestRegressor, tdp_cols, TARGET, real, model_kwargs=RF_KWARGS)
    print(f"  tham chiếu xong   [{time.time()-t0:.0f}s]")

    orders = {"td": fold_orders(real, TD_GROUPS, verbose=False)[0],
              "tdp": fold_orders(real, TDP_GROUPS, verbose=False)[0],
              "free": fold_orders(real, FREE_GROUPS, verbose=False)[0],
              "tdp_ctrl": fold_orders(ctrl, TDP_GROUPS, verbose=False)[0]}
    res[f"TD{K_TEST}"] = run_grouped(real, orders["td"], K_TEST)
    res[f"FREE{K_TEST}"] = run_grouped(real, orders["free"], K_TEST)
    for k in K_GRID:
        res[f"TDP{k}"] = run_grouped(real, orders["tdp"], k)
    res_c[f"TDP{K_TEST}"] = run_grouped(ctrl, orders["tdp_ctrl"], K_TEST)
    print(f"  mô hình xong   [{time.time()-t0:.0f}s]")

    # ── Assert kết quả TRƯỚC khi in phán quyết ────────────────────────────
    subj = set(real["subject"].unique())
    for name, r in list(res.items()) + [(n + "_ctrl", r) for n, r in res_c.items()]:
        assert len(r) == N_FOLDS and set(r["test_subject"]) == subj, name
    pools = {"td": TD_GROUPS, "tdp": TDP_GROUPS, "free": FREE_GROUPS, "tdp_ctrl": TDP_GROUPS}
    for key, od in orders.items():
        assert len(od) == N_FOLDS and all(set(o) <= set(pools[key]) for o in od.values()), key
        assert all(len({c for g in o[:K_TEST] for c in group_cols(g)}) == 3 * K_TEST
                   for o in od.values()), key
    prior = pd.read_csv(PRIOR_FOLDS)
    for name in (f"TD{K_TEST}", f"FREE{K_TEST}"):
        p = prior[(prior.config == name) & (prior.branch == "real")].sort_values("test_subject")
        mine = res[name].sort_values("test_subject")
        assert np.allclose(p["rmse"].values, mine["rmse"].values, atol=1e-9), \
            f"{name} không tái lập nofft_mrmr_p2_folds.csv"
    print(f"Assert OK: mọi cấu hình {N_FOLDS} fold; nhóm lấy đúng từ tập ứng viên; TD12 và "
          f"G12 tự do tái lập nofft_mrmr_p2 từng fold")

    # ── Bảng ───────────────────────────────────────────────────────────────
    f0t = res["F0_TDP"]["rmse"].mean()
    f0tc = res_c["F0_TDP"]["rmse"].mean()
    td12, free12 = res[f"TD{K_TEST}"]["rmse"].mean(), res[f"FREE{K_TEST}"]["rmse"].mean()
    rows = [{"config": "naive", "n_bases": 0, "rmse": naive, "rmse_control": naive_c}]
    rows.append({"config": "F0_TDP", "n_bases": 26, "rmse": f0t, "rmse_control": f0tc})
    rows.append({"config": "TDP_ALL", "n_bases": 26, "rmse": res["TDP_ALL"]["rmse"].mean(),
                 "rmse_control": np.nan})
    rows.append({"config": f"TD{K_TEST} (không proxy)", "n_bases": K_TEST, "rmse": td12,
                 "rmse_control": np.nan})
    rows.append({"config": f"G{K_TEST} tự do (có FFT)", "n_bases": K_TEST, "rmse": free12,
                 "rmse_control": np.nan})
    for k in K_GRID:
        rows.append({"config": f"TDP{k}", "n_bases": k,
                     "n_proxy_selected": np.mean([sum(p in o[:k] for p in PROXIES)
                                                  for o in orders["tdp"].values()]),
                     "n_signals": np.mean([len({signal_name(g) for g in o[:k]})
                                           for o in orders["tdp"].values()]),
                     "rmse": res[f"TDP{k}"]["rmse"].mean(),
                     "rmse_control": res_c[f"TDP{k}"]["rmse"].mean()
                     if f"TDP{k}" in res_c else np.nan})
    tbl = pd.DataFrame(rows)
    tbl["GO_vs_F0_TDP_pct"] = (f0t - tbl["rmse"]) / f0t * 100
    tbl["vs_naive_pct"] = (naive - tbl["rmse"]) / naive * 100
    tbl["cost_vs_FREE12_pp"] = tbl["rmse"] - free12
    tbl["gain_control_pp"] = f0tc - tbl["rmse_control"]
    print("\n" + "=" * 84)
    print("BẢNG (12 cơ, P2, v2b). GO của nhánh TDP có mẫu số F0_TDP (26 cột thô cùng bộ);")
    print("hàng TD12 và G12 tự do chỉ để đối chiếu, GO của chúng xem nofft_mrmr_p2.csv")
    print("=" * 84)
    print(tbl.round(2).to_string(index=False))

    print("\n  Giá so với G12 tự do, bootstrap 95% theo fold:")
    ci_rows = []
    for name in ["F0_TDP", "TDP_ALL", f"TD{K_TEST}"] + [f"TDP{k}" for k in K_GRID]:
        ci = paired_delta_ci(res[name], res[f"FREE{K_TEST}"])
        ci_rows.append({"config": name, **ci})
        print(f"    {name:8s} {ci['point_estimate']:+.2f}pp  [{ci['ci_lower']:+.2f}, "
              f"{ci['ci_upper']:+.2f}]")

    # ── Họ H-PROXY ────────────────────────────────────────────────────────
    print("\n" + "=" * 84)
    print("HỌ H-PROXY (Holm step-down, m=2)")
    print("=" * 84)
    tests = [
        ("H-PROXY-1 proxy giúp nhánh TD (TD12 − TDP12)",
         compare_paired(res[f"TD{K_TEST}"], res[f"TDP{K_TEST}"], "TD12", "TDP12")),
        ("H-PROXY-2 vẫn còn khoảng cách với bộ có FFT (TDP12 − G12 tự do)",
         compare_paired(res[f"TDP{K_TEST}"], res[f"FREE{K_TEST}"], "TDP12", "G12 tự do")),
    ]
    fam_rows = []
    states = {}
    for claim, cm, a, v in holm(tests, m=2):
        print(v)
        states[claim[:9]] = v.state
        fam_rows.append({"claim": claim, "delta_pp": cm["delta_mean"], "p_value": cm["p_value"],
                         "holm_alpha": a, "state": v.state})

    s = lambda n: res[n].sort_values("test_subject")["rmse"].values
    R = (td12 - res[f"TDP{K_TEST}"]["rmse"].mean()) / (td12 - free12)
    r_lo, r_hi = recovery_ci(s(f"TD{K_TEST}"), s(f"TDP{K_TEST}"), s(f"FREE{K_TEST}"))
    ci2 = paired_delta_ci(res[f"TDP{K_TEST}"], res[f"FREE{K_TEST}"])
    print(f"\n  Tỉ lệ lấy lại R = {R*100:.1f}%  [CI bootstrap 95%: {r_lo*100:.1f}, {r_hi*100:.1f}]"
          f"  | ngưỡng 'phần lớn' {RECOVERY_MAJOR*100:.0f}%")
    print(f"  TDP12 − G12 tự do: {ci2['point_estimate']:+.2f}pp [{ci2['ci_lower']:+.2f}, "
          f"{ci2['ci_upper']:+.2f}] | biên +{MARGIN_PP:.2f}pp")
    fam_rows.append({"claim": "recovery R", "delta_pp": R * 100, "ci_lower": r_lo * 100,
                     "ci_upper": r_hi * 100, "threshold": RECOVERY_MAJOR * 100})

    h1, h2 = states["H-PROXY-1"], states["H-PROXY-2"]
    if h1 == "CONFIRMED" and R >= RECOVERY_MAJOR:
        reading = ("thông tin phổ CÓ trong miền thời gian, RF không tự rút ra; kết luận "
                   "'mất mát ở nguồn thông tin' bị bác")
        if h2 == "INCONCLUSIVE" and ci2["ci_upper"] < MARGIN_PP:
            reading += "; CI trên dưới biên -> FFT không cần"
    elif (h1 != "CONFIRMED" or R < RECOVERY_MAJOR) and h2 == "CONFIRMED":
        reading = ("kết luận hiện tại mạnh hơn: giả thuyết 'RF không tạo được tỉ số' bị loại "
                   "với hai proxy này")
    else:
        reading = "tổ hợp khác -> báo từng phần (xem H1, H2, R riêng)"
    print(f"\n  ĐỌC THEO QUY TẮC KHAI TRƯỚC: H1={h1}, H2={h2}, R={R*100:.1f}% -> {reading}")

    print("\n  Cặp thật-vs-control:")
    r12 = tbl[tbl.config == f"TDP{K_TEST}"].iloc[0]
    print(f"    TDP12 lợi THẬT {f0t - r12.rmse:+.2f}pp  vs  lợi CONTROL {r12.gain_control_pp:+.2f}pp")

    stab = pd.DataFrame([{"base": g, "is_proxy": g in PROXIES,
                          f"folds_in_TDP{K_TEST}": sum(g in o[:K_TEST] for o in orders["tdp"].values()),
                          "median_rank": float(np.median([o.index(g) + 1 for o in orders["tdp"].values()
                                                          if g in o]))
                          if any(g in o for o in orders["tdp"].values()) else np.nan}
                         for g in TDP_GROUPS]).sort_values(
        [f"folds_in_TDP{K_TEST}", "median_rank"], ascending=[False, True])
    print(f"\n  Proxy trong TDP{K_TEST}:")
    print(stab[stab.is_proxy].to_string(index=False))
    rho = per_trial_rho_matrix(real, [f"{p}_N1" for p in PROXIES] + ["MNF_mean_N1", "ZC_mean_N1"])
    print("\n  |trung vị Spearman per-trial| với FCF (toàn bộ trial, mô tả):")
    print(rho.median().abs().round(3).to_string())

    tbl.to_csv(os.path.join(RESULTS_DIR, "proxy_td_mrmr_p2.csv"), index=False)
    pd.concat([r_.assign(config=n, branch="real") for n, r_ in res.items()] +
              [r_.assign(config=n, branch="control") for n, r_ in res_c.items()]).to_csv(
        os.path.join(RESULTS_DIR, "proxy_td_mrmr_p2_folds.csv"), index=False)
    pd.DataFrame(fam_rows + ci_rows).to_csv(
        os.path.join(RESULTS_DIR, "proxy_td_mrmr_p2_family.csv"), index=False)
    stab.to_csv(os.path.join(RESULTS_DIR, "proxy_td_mrmr_p2_stability.csv"), index=False)
    print(f"\nĐã ghi 4 file proxy_td_mrmr_p2*.csv  [tổng {time.time()-t0:.0f}s]")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
