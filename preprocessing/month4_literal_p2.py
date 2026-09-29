"""
Mốc go/no-go tháng 4 theo ĐÚNG CHỮ kế hoạch, giao thức 2
=========================================================
Khai báo đầy đủ (viết và khoá TRƯỚC khi chạy) ở
handoff/DECISION_NOTES_go_criterion_scope.md mục 3.4.

  F0_12 = 12 cột [C1] thô (MNF/MDF/TP/RMS × max/min/mean)
  F1_12 = z-score neo 3 rep đầu trên đúng 12 cột đó (N1 theo kế hoạch)
  GO_lit = (F0_12 − F1_12)/F0_12, trên RMSE trung bình theo fold.
  Quy tắc quyết định: điểm ước lượng ≥ 15% → GO theo chữ kế hoạch; < 15% → NO-GO.
  CI báo kèm, không dùng để quyết định.

HỌ GIẢ THUYẾT — KHAI BÁO TRƯỚC KHI CHẠY:
  H-LIT (m = 1): RMSE(F0_12) − RMSE(F1_12) > 0, expected_sign dương.

DỰ ĐOÁN CHIỀU (khai trước, mục 3.4.2):
  trưởng nhóm: GO_lit > 10.30% (mẫu số F0_12 yếu hơn F0_54).
  agent      : GO_lit < 10.30% (tử F1_12 yếu đi nhiều hơn mẫu); F0_12 > 27.14.

PHẠM VI CẤP PHÉP (mục 3.4.4): kết quả chỉ xác định trạng thái mốc tháng 4. Không đổi
headline G12, không gỡ nghĩa vụ báo con số 54 cột, không lật lại các đường thoát đã đóng.

Output (file mới, không ghi đè):
  data/results/month4_literal_p2.csv
  data/results/month4_literal_p2_folds.csv

Usage:
    python month4_literal_p2.py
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
from g12_bicep_v2b import go_bootstrap
from iqr_filter import filter_outlier_trials
from n1_boundary_check import shuffle_rows_within_trial
from n1_features import F0_COLS, apply_N1_zscore
from protocol2_final import BASELINE_N, RF_KWARGS, SEED, TARGET, naive_loso, prepare
from verdict import EXPECT_POSITIVE, from_compare

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2B_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2b.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")
OUT = os.path.join(RESULTS_DIR, "month4_literal_p2.csv")
OUT_FOLDS = os.path.join(RESULTS_DIR, "month4_literal_p2_folds.csv")

N_ROWS, N_FOLDS, N_COLS = 10318, 13, 12
GO_THRESHOLD = 15.0
KEYS = ["subject", "trial", "rep_idx"]

# Số tham chiếu đã có từ trước (giao thức 2, 12 cơ)
REF_G12_RMSE, REF_G12_GO, REF_G12_VS_NAIVE = 24.33, 10.30, 12.34


def prepare12(df_raw, shuffled):
    base = shuffle_rows_within_trial(df_raw, F0_COLS, seed=SEED) if shuffled else df_raw
    drop = [c for c in base.columns if c.endswith("_N1")]
    out = apply_N1_zscore(base.drop(columns=drop), cols=F0_COLS,
                          baseline_n=BASELINE_N, report=False)
    return out[out["rep_idx"] > BASELINE_N].reset_index(drop=True)


def fold_series(res):
    return res.set_index("test_subject")["rmse"].sort_index()


def main():
    t0 = time.time()
    assert not os.path.exists(OUT) and not os.path.exists(OUT_FOLDS), "không ghi đè kết quả cũ"
    print("=" * 80)
    print("MỐC THÁNG 4 THEO ĐÚNG CHỮ KẾ HOẠCH — F1 z-score 12 cột [C1] vs F0 12 cột, P2")
    print("=" * 80)

    df_raw = filter_outlier_trials(pd.read_csv(V2B_CSV), min_reps=10, verbose=False)
    f1_cols = [f"{c}_N1" for c in F0_COLS]

    data, res, naive = {}, {}, {}
    for branch, shuffled in [("real", False), ("control", True)]:
        d = prepare12(df_raw, shuffled)
        # đối chiếu: 12 cột _N1 phải trùng khít với z-score tính trên 54 cột
        _, d54 = prepare(df_raw, shuffled)
        a = d.sort_values(KEYS).reset_index(drop=True)
        b = d54.sort_values(KEYS).reset_index(drop=True)
        assert a[KEYS].equals(b[KEYS]), f"{branch}: tập hàng khác bản 54 cột"
        assert np.array_equal(a[f1_cols].to_numpy(), b[f1_cols].to_numpy(), equal_nan=True), \
            f"{branch}: z-score 12 cột không trùng khít bản 54 cột"
        assert np.array_equal(a[F0_COLS].to_numpy(), b[F0_COLS].to_numpy()), \
            f"{branch}: cột thô khác bản 54 cột"
        data[branch] = d
        naive[branch] = naive_loso(d)
        res[(branch, "F0_12")] = run_loso(RandomForestRegressor, F0_COLS, TARGET, d,
                                          model_kwargs=RF_KWARGS)
        res[(branch, "F1_12")] = run_loso(RandomForestRegressor, f1_cols, TARGET, d,
                                          model_kwargs=RF_KWARGS)
        print(f"  nhánh {branch} xong   [{time.time()-t0:.0f}s]")

    # ── ASSERT trước khi in bất kỳ con số / phán quyết nào ─────────────────
    prior = pd.read_csv(os.path.join(RESULTS_DIR, "go_official_protocol2.csv"),
                        float_precision="round_trip")
    prior_abl = pd.read_csv(os.path.join(RESULTS_DIR, "ablation_main_with_control.csv"),
                            float_precision="round_trip").set_index("config")
    for branch, d in data.items():
        assert len(d) == N_ROWS, (branch, len(d))
        assert d["subject"].nunique() == N_FOLDS
        assert d[F0_COLS + f1_cols].notna().all().all(), f"{branch}: có NaN"
        assert len(naive[branch]) == N_FOLDS
        for cfg in ["F0_12", "F1_12"]:
            assert len(res[(branch, cfg)]) == N_FOLDS, (branch, cfg)
    assert len(F0_COLS) == N_COLS and len(f1_cols) == N_COLS
    assert np.isclose(naive["real"]["rmse"].mean(), prior["naive"].iloc[0], atol=1e-9, rtol=0)
    assert np.isclose(naive["control"]["rmse"].mean(), prior_abl.loc["F0", "naive_control"],
                      atol=1e-9, rtol=0)
    idx = fold_series(naive["real"]).index
    for k, r in res.items():
        assert list(fold_series(r).index) == list(idx), k

    f0_54 = prior["f0"].iloc[0]
    f1z_54 = prior_abl.loc["F1_ZSCORE", "rmse_real"]
    f0_54_c = prior_abl.loc["F0", "rmse_control"]
    f1z_54_c = prior_abl.loc["F1_ZSCORE", "rmse_control"]

    # ── Con số ─────────────────────────────────────────────────────────────
    s = {k: fold_series(v) for k, v in res.items()}
    nv = {b: fold_series(naive[b]) for b in naive}
    m = {k: v.mean() for k, v in s.items()}
    nvm = {b: v.mean() for b, v in nv.items()}

    go = (m[("real", "F0_12")] - m[("real", "F1_12")]) / m[("real", "F0_12")] * 100
    go_lo, go_hi = go_bootstrap(s[("real", "F0_12")].values, s[("real", "F1_12")].values)
    go_c = (m[("control", "F0_12")] - m[("control", "F1_12")]) / m[("control", "F0_12")] * 100

    def vs_naive(branch, cfg):
        p = (nvm[branch] - m[(branch, cfg)]) / nvm[branch] * 100
        lo, hi = go_bootstrap(nv[branch].values, s[(branch, cfg)].values)
        return p, lo, hi

    print("\n--- RMSE tuyệt đối (%, trung bình theo fold), giao thức 2, 12 cơ, 10 318 hàng ---")
    print(f"{'cấu hình':30s}{'#cột':>6s}{'THẬT':>9s}{'CONTROL':>10s}{'hơn naive (thật) [CI]':>30s}")
    print(f"{'naive':30s}{'—':>6s}{nvm['real']:>9.2f}{nvm['control']:>10.2f}{'0':>30s}")
    rows = []
    for cfg, ncol in [("F0_12", 12), ("F1_12", 12)]:
        p, lo, hi = vs_naive("real", cfg)
        print(f"{cfg:30s}{ncol:>6d}{m[('real', cfg)]:>9.2f}{m[('control', cfg)]:>10.2f}"
              f"{p:>13.2f} [{lo:6.2f}, {hi:6.2f}]")
        rows.append({"config": cfg, "n_features": ncol, "rmse_real": m[("real", cfg)],
                     "rmse_control": m[("control", cfg)], "naive_real": nvm["real"],
                     "naive_control": nvm["control"], "vs_naive_pct": p,
                     "vs_naive_ci_lo": lo, "vs_naive_ci_hi": hi})
    print("  tham chiếu đã có (không chạy lại):")
    print(f"{'  F0_54':30s}{54:>6d}{f0_54:>9.2f}{f0_54_c:>10.2f}"
          f"{(nvm['real']-f0_54)/nvm['real']*100:>13.2f}")
    print(f"{'  F1_ZSCORE_54':30s}{54:>6d}{f1z_54:>9.2f}{f1z_54_c:>10.2f}"
          f"{(nvm['real']-f1z_54)/nvm['real']*100:>13.2f}")
    print(f"{'  G12 (v2b)':30s}{36:>6d}{REF_G12_RMSE:>9.2f}{'':>10s}{REF_G12_VS_NAIVE:>13.2f}")

    gain_r = m[("real", "F0_12")] - m[("real", "F1_12")]
    gain_c = m[("control", "F0_12")] - m[("control", "F1_12")]
    print(f"\n  cặp thật-vs-control: lợi N1 THẬT {gain_r:+.2f}pp  vs  CONTROL {gain_c:+.2f}pp")

    print("\n--- H-LIT (m = 1) ---")
    cm = compare_paired(res[("real", "F0_12")], res[("real", "F1_12")], "F0_12", "F1_12")
    v = from_compare(cm, EXPECT_POSITIVE, alpha=0.05,
                     claim="N1 z-score trên 12 cột [C1] hơn chính 12 cột đó thô")
    print(v)

    status = "GO theo chữ kế hoạch" if go >= GO_THRESHOLD else "NO-GO theo chữ kế hoạch"
    print("\n--- MỐC THÁNG 4 (quy tắc 3.4.1: điểm ước lượng) ---")
    print(f"  GO_lit = ({m[('real','F0_12')]:.2f} − {m[('real','F1_12')]:.2f})/"
          f"{m[('real','F0_12')]:.2f} = {go:.2f}%   CI [{go_lo:.2f}, {go_hi:.2f}]  (control {go_c:+.2f}%)")
    print(f"  TRẠNG THÁI: {status}")

    print("\n--- Đối chiếu dự đoán khai trước (3.4.2) ---")
    p1, _, _ = vs_naive("real", "F1_12")
    print(f"  GO_lit > 10.30% ?                  {go > REF_G12_GO}   ({go:.2f})")
    print(f"  F0_12 > F0_54 = {f0_54:.2f} ?          {m[('real','F0_12')] > f0_54}   "
          f"({m[('real','F0_12')]:.2f})")
    print(f"  hơn naive F1_12 < 12.34% (G12) ?    {p1 < REF_G12_VS_NAIVE}   ({p1:.2f})")
    denom_rule = go > REF_G12_GO and m[("real", "F0_12")] > f0_54 and p1 < REF_G12_VS_NAIVE
    if denom_rule:
        print("  -> quy tắc: GO tăng là do mẫu số; không mang thông tin mới, không kể như tốt lên.")
    elif go <= REF_G12_GO:
        print("  -> quy tắc: dự đoán của trưởng nhóm sai về chiều; giải thích bằng RMSE tuyệt đối.")
    else:
        print("  -> không rơi vào hai trường hợp khai trước; báo nguyên trạng, không diễn giải thêm.")

    rows.append({"config": "GO_lit", "n_features": 12, "rmse_real": np.nan, "rmse_control": np.nan,
                 "naive_real": nvm["real"], "naive_control": nvm["control"],
                 "vs_naive_pct": np.nan, "vs_naive_ci_lo": np.nan, "vs_naive_ci_hi": np.nan,
                 "go_lit_pct": go, "go_ci_lo": go_lo, "go_ci_hi": go_hi, "go_control_pct": go_c,
                 "gain_real_pp": gain_r, "gain_control_pp": gain_c,
                 "p_value": cm["p_value"], "verdict": str(v.state) if hasattr(v, "state") else str(v),
                 "status": status})
    pd.DataFrame(rows).to_csv(OUT, index=False)
    folds = pd.DataFrame({"test_subject": idx,
                          "naive_real": nv["real"].values, "naive_control": nv["control"].values,
                          "F0_12_real": s[("real", "F0_12")].values,
                          "F1_12_real": s[("real", "F1_12")].values,
                          "F0_12_control": s[("control", "F0_12")].values,
                          "F1_12_control": s[("control", "F1_12")].values})
    folds.to_csv(OUT_FOLDS, index=False)
    print(f"\n  ghi: {OUT}\n       {OUT_FOLDS}   [{time.time()-t0:.0f}s]")


if __name__ == "__main__":
    main()
