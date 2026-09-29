"""
wp2_report.py — Tổng hợp kết quả WP2 và nối vào bộ thống kê sẵn có
==================================================================
Mục tiêu: KHÔNG viết lại thống kê. Bộ `stats_utils.py` (bootstrap CI,
Friedman + Nemenyi) và `eval_protocols.compare_paired` đã dùng xuyên suốt
WP1 thì WP2 phải dùng đúng bộ đó, nếu không hai phần của paper sẽ báo cáo
theo hai chuẩn khác nhau.

Hai hàm đó đòi DataFrame có cột `rmse` và `test_subject`. Kết quả WP2 có
nhiều metric (rmse_fcf, mae_rir_nf, ...), nên `to_paired()` đổi tên metric
cần so sánh thành `rmse` rồi trả về DataFrame tương thích.

Quy ước báo cáo (chốt luôn để tránh lặp lại tranh cãi 19.2% vs 20.23% ở WP1):
  - Headline FCF  : rmse_fcf,   select='combined'
  - Headline RIR  : mae_rir_nf, select='combined'
  - select='fcf'/'rir' chỉ dùng trong bảng ablation "trần hiệu năng từng head",
    phải ghi rõ là hai checkpoint khác nhau, không phải một model triển khai được.
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired
from stats_utils import bootstrap_ci_table, friedman_nemenyi

HEADLINE = {"fcf": "rmse_fcf", "rir": "mae_rir_nf"}


def to_paired(res_df, metric, select="combined"):
    """
    Lọc theo select và đổi tên metric -> 'rmse' để dùng được với
    compare_paired / bootstrap_ci_table / friedman_nemenyi.
    """
    if metric not in res_df.columns:
        raise KeyError(f"Không có cột '{metric}'. Có: {list(res_df.columns)}")
    sub = res_df[res_df["select"] == select][["test_subject", metric]].copy()
    return sub.rename(columns={metric: "rmse"}).sort_values("test_subject")


def summarize(res_df, select="combined"):
    """Bảng mean ± std cho từng model, ở đơn vị gốc."""
    cols = [
        "rmse_fcf", "mae_fcf", "r2_fcf",
        "mae_rir", "mae_rir_nf", "rmse_rir_nf", "bias_rir_nf",
    ]
    sub = res_df[res_df["select"] == select]
    rows = []
    for model, grp in sub.groupby("model", sort=False):
        row = {"model": model, "n_folds": len(grp), "n_params": int(grp["n_params"].iloc[0])}
        for c in cols:
            if c in grp.columns:
                row[f"{c}_mean"] = grp[c].mean()
                row[f"{c}_std"] = grp[c].std()
        rows.append(row)
    return pd.DataFrame(rows)


def compare_models(res_df, metric, select="combined", baseline=None, alpha=0.05):
    """
    So sánh từng model với baseline bằng Wilcoxon paired (n = 13 subject).
    baseline mặc định = model đầu tiên xuất hiện trong res_df.
    """
    models = list(pd.unique(res_df["model"]))
    baseline = baseline or models[0]
    paired = {m: to_paired(res_df[res_df["model"] == m], metric, select) for m in models}

    print(f"\n  Paired Wilcoxon trên '{metric}' (select={select}), baseline = {baseline}")
    out = []
    for m in models:
        if m == baseline:
            continue
        r = compare_paired(paired[baseline], paired[m], baseline, m, alpha=alpha)
        r["model"] = m
        r["baseline"] = baseline
        r["metric"] = metric
        out.append(r)
    return pd.DataFrame(out)


def stats_block(res_df, metric, select="combined", n_boot=10000):
    """Bootstrap CI cho mọi model + Friedman/Nemenyi nếu có ≥3 model."""
    models = list(pd.unique(res_df["model"]))
    paired = {m: to_paired(res_df[res_df["model"] == m], metric, select) for m in models}

    ci = bootstrap_ci_table(paired, metric="rmse", n_boot=n_boot)
    ci = ci.rename(
        columns={
            "rmse_mean": f"{metric}_mean",
            "rmse_ci_lower": f"{metric}_ci_lower",
            "rmse_ci_upper": f"{metric}_ci_upper",
            "rmse_ci_width": f"{metric}_ci_width",
        }
    )
    ci["CI_str"] = [
        f"{r[f'{metric}_mean']:.2f} [{r[f'{metric}_ci_lower']:.2f}, {r[f'{metric}_ci_upper']:.2f}]"
        for _, r in ci.iterrows()
    ]

    fn = None
    if len(models) >= 3:
        print(f"\n  Friedman + Nemenyi trên '{metric}':")
        fn = friedman_nemenyi(paired, metric="rmse")
    return ci, fn


def rf_reference(df, feat_cols, target="FCF", rf_kwargs=None):
    """
    Baseline RF chạy trên ĐÚNG df/feature set/LOSO mà deep model đang dùng.
    Cần thiết vì con số RF trong handoff (25.12–23.27%) được tính trên subset
    cơ và feature set khác — đem so trực tiếp với deep model là so lệch điều kiện.
    """
    from sklearn.ensemble import RandomForestRegressor
    from eval_protocols import run_loso

    rf_kwargs = rf_kwargs or {
        "n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42
    }
    res = run_loso(RandomForestRegressor, feat_cols, target, df, model_kwargs=rf_kwargs)
    return res


def export_excel(path, sheets):
    """sheets: dict[str, DataFrame]"""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        for name, d in sheets.items():
            if d is None or len(d) == 0:
                continue
            d.to_excel(w, sheet_name=name[:31], index=False)
    print(f"  Đã lưu -> {path}")


def print_headline(res_df, select="combined"):
    s = summarize(res_df, select=select)
    if s.empty:
        print("  (không có kết quả)")
        return s
    cols = ["model", "n_params", "rmse_fcf_mean", "rmse_fcf_std",
            "mae_rir_nf_mean", "mae_rir_nf_std", "bias_rir_nf_mean"]
    cols = [c for c in cols if c in s.columns]
    print(f"\n  KẾT QUẢ (select={select}) — FCF RMSE %, RIR MAE near-failure reps")
    print(s[cols].round(3).to_string(index=False))
    return s
