"""
Giai đoạn 2: cô lập hoàn toàn kênh biên của rolling slope
=========================================================
Giai đoạn 1 cho thấy slope "tốt lên theo cửa sổ" có ít nhất 50% là artefact:
control tính slope trên MNF đã xáo trộn trong trial vẫn cải thiện +0.85pp
(p=0.0005). Và nghịch lý `min_periods=window` lợi NHIỀU HƠN (+2.84pp so với
+1.71pp) chỉ ra cơ chế: khi bắt buộc cửa sổ đầy, w−1 rep đầu nhận đúng 0 —
một cờ "rep sớm" hoàn hảo, tức mã hoá trực tiếp rep_idx, mà FCF = rep_idx/N.

Giai đoạn 2 so ba cách xử lý biên, mỗi cách chạy kèm CONTROL xáo trộn:

  (a) mp=2          — slope khuyết nhiễu ở w−1 rep đầu
  (b) mp=window     — w−1 rep đầu nhận sentinel 0
  (c) mp=window + BỎ HẲN w−1 rep đầu khỏi tập dữ liệu
      Đây là cách duy nhất triệt tiêu kênh biên: không còn hàng nào có slope
      đến từ cửa sổ khuyết hay sentinel.

Đọc kết quả: với mỗi cách, lợi THẬT = lợi(dữ liệu thật) − lợi(control xáo
trộn). Nếu ở (c) hiệu số này về 0 thì rolling slope KHÔNG đóng góp gì thật và
quyết định slope7 của WP1 cần xem lại. Nếu còn dương đáng kể thì slope thật
sự mang xu hướng sinh lý, và (c) là cách dùng đúng.

Lưu ý (c) làm giảm số hàng nên RMSE không so trực tiếp được với (a)/(b);
vì vậy mỗi cách đều có baseline no-slope RIÊNG trên đúng tập hàng của nó.

GIỚI HẠN CỦA PHÉP TRỪ CONTROL. "lợi thật = lợi(thật) − lợi(control)" giả định
phần artefact CỘNG TÍNH và bằng nhau ở hai nhánh. Giả định này hợp lý và đây là
ước lượng tốt nhất hiện có, nhưng không phải phép đo chính xác: nhánh control
còn chứa cả hiệu ứng "thêm một cột bất kỳ làm ensemble RF đa dạng hơn", vốn
không phải rò rỉ. Vì vậy khi viết bài, phần trừ đi phải được gọi là ƯỚC LƯỢNG
CẬN TRÊN của artefact, và "lợi thật" là ước lượng CẬN DƯỚI của đóng góp thật.

Output: data/results/slope_leakage_stage2.csv

Usage:
    python slope_leakage_stage2.py
"""

import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired, run_loso
from extra_features import EXTRA_BASE_COLS
from iqr_filter import filter_outlier_trials
from n1_features import F0_COLS, apply_N1_zscore

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}
ALL_BASE = F0_COLS + EXTRA_BASE_COLS
WINDOWS = [7, 11]  # 7 = lựa chọn của WP1, 11 = tốt nhất biểu kiến của A5-v2
SEED = 42

STABLE_CORE = [
    "ZC_mean_N1", "ZC_max_N1", "ZC_min_N1",
    "SSC_mean_N1", "SSC_max_N1", "SSC_min_N1",
    "MNF_mean_N1", "MNF_max_N1", "MNF_min_N1",
    "MDF_mean_N1", "SpecEnt_mean_N1",
]
SRC = "MNF_mean_N1"


def _slope(w):
    if len(w) < 2:
        return 0.0
    return float(np.polyfit(range(len(w)), w, 1)[0])


def build(df, source, window, mode):
    """
    Trả về (dataframe, tên cột slope) theo cách xử lý biên `mode`.
    mode: 'mp2' | 'mpfull' | 'drop'
    """
    out = df.sort_values(["subject", "trial", "rep_idx"]).reset_index(drop=True)
    mp = 2 if mode == "mp2" else window
    col = f"_sl_{mode}_{window}"
    out[col] = (
        out.groupby(["subject", "trial"])[source]
        .transform(lambda x: x.rolling(window, min_periods=mp).apply(_slope, raw=False))
        .fillna(0)
    )
    if mode == "drop":
        # Bỏ w−1 rep đầu MỖI TRIAL: đó đúng là các hàng có slope đến từ cửa sổ
        # khuyết / sentinel, tức các hàng mang kênh rò rỉ biên.
        keep = out.groupby(["subject", "trial"]).cumcount() >= (window - 1)
        out = out[keep].reset_index(drop=True)
    return out, col


def main():
    print("=" * 74)
    print("GIAI ĐOẠN 2: cô lập kênh biên của rolling slope")
    print("=" * 74)

    df = pd.read_csv(V2_CSV)
    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    need = [c for c in ALL_BASE if f"{c}_N1" not in df.columns]
    if need:
        df = apply_N1_zscore(df, cols=need, baseline_n=3, report=False)
    df = df.sort_values(["subject", "trial", "rep_idx"]).reset_index(drop=True)

    rng = np.random.default_rng(SEED)
    df["MNF_shuffled"] = (
        df.groupby(["subject", "trial"])[SRC].transform(lambda s: rng.permutation(s.values))
    )
    print(f"\nDữ liệu: {len(df)} reps, {df.groupby(['subject','trial']).ngroups} trials")

    rows = []
    print(f"\n{'w':>3s} {'cách xử lý biên':22s}{'n_reps':>8s}{'no-slope':>10s}"
          f"{'thật':>9s}{'control':>9s}{'lợi THẬT':>11s}")
    print("-" * 74)

    for w in WINDOWS:
        for mode, label in [("mp2", "(a) mp=2"),
                            ("mpfull", "(b) mp=window"),
                            ("drop", "(c) mp=window + bỏ biên")]:
            d_real, col = build(df, SRC, w, mode)
            d_ctrl, col_c = build(df, "MNF_shuffled", w, mode)

            # baseline RIÊNG cho đúng tập hàng của mode này
            b = run_loso(RandomForestRegressor, STABLE_CORE, TARGET, d_real,
                         model_kwargs=RF_KWARGS)
            r = run_loso(RandomForestRegressor, STABLE_CORE + [col], TARGET, d_real,
                         model_kwargs=RF_KWARGS)
            c = run_loso(RandomForestRegressor, STABLE_CORE + [col_c], TARGET, d_ctrl,
                         model_kwargs=RF_KWARGS)

            b_m, r_m, c_m = b["rmse"].mean(), r["rmse"].mean(), c["rmse"].mean()
            gain_real, gain_ctrl = b_m - r_m, b_m - c_m
            true_gain = gain_real - gain_ctrl

            print(f"{w:>3d} {label:22s}{len(d_real):>8d}{b_m:>9.2f}%"
                  f"{gain_real:>+8.2f}{gain_ctrl:>+9.2f}{true_gain:>+10.2f}pp")

            rows.append({
                "window": w, "mode": mode, "label": label, "n_reps": len(d_real),
                "rmse_noslope": b_m, "rmse_real": r_m, "rmse_control": c_m,
                "gain_real_pp": gain_real, "gain_control_pp": gain_ctrl,
                "true_gain_pp": true_gain,
                "p_real_vs_noslope": compare_paired(
                    b, r, f"noslope-{mode}{w}", f"real-{mode}{w}")["p_value"],
                "p_control_vs_noslope": compare_paired(
                    b, c, f"noslope-{mode}{w}", f"ctrl-{mode}{w}")["p_value"],
            })

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS_DIR, "slope_leakage_stage2.csv"), index=False)

    # ── Phán quyết ─────────────────────────────────────────────────────────
    print("\n" + "=" * 74)
    print("PHÁN QUYẾT")
    print("=" * 74)

    for w in WINDOWS:
        sub = out[out["window"] == w]
        print(f"\nCửa sổ {w}:")
        for _, r in sub.iterrows():
            verdict = ""
            if r["p_control_vs_noslope"] < 0.05 and r["gain_control_pp"] > 0:
                verdict = f"control CŨNG lợi {r['gain_control_pp']:+.2f}pp => có rò rỉ biên"
            else:
                verdict = "control không lợi => sạch"
            print(f"  {r['label']:24s} lợi thật = {r['true_gain_pp']:+.2f}pp  | {verdict}")

    clean = out[out["mode"] == "drop"]
    print("\nVới cách (c) — cách duy nhất triệt tiêu kênh biên:")
    for _, r in clean.iterrows():
        sig_ctrl = r["p_control_vs_noslope"] < 0.05
        print(f"  w={int(r['window'])}: lợi thật = {r['true_gain_pp']:+.2f}pp, "
              f"control {'CÒN' if sig_ctrl else 'KHÔNG'} có ý nghĩa "
              f"(p={r['p_control_vs_noslope']:.4f})")

    best_true = clean["true_gain_pp"].max()
    if best_true < 0.3:
        print("\n  => Sau khi triệt tiêu kênh biên, rolling slope KHÔNG còn đóng góp")
        print("     đáng kể. Quyết định slope7 của WP1 cần kiểm lại bằng đúng quy trình này,")
        print("     và tin tốt cho nhúng: bỏ slope là bỏ luôn yêu cầu đệm rep.")
    else:
        print(f"\n  => Rolling slope vẫn đóng góp thật {best_true:.2f}pp sau khi xử lý biên.")
        print("     Phải dùng cách (c) (bỏ w−1 rep đầu) và nêu rõ chi phí đệm.")

    print("\n  GIỚI HẠN: phép trừ control giả định artefact cộng tính và bằng nhau ở")
    print("  hai nhánh. Nhánh control còn chứa hiệu ứng 'thêm cột bất kỳ làm RF đa")
    print("  dạng hơn' (không phải rò rỉ), nên phần trừ đi là ƯỚC LƯỢNG CẬN TRÊN của")
    print("  artefact, và 'lợi thật' là ước lượng CẬN DƯỚI của đóng góp thật.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
