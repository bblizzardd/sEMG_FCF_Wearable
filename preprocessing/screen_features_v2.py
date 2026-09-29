"""
Screening đặc trưng v2: Spearman per-trial + collinearity
=========================================================
Hai câu hỏi rẻ cần trả lời TRƯỚC khi chạy A1/A4 tốn thời gian:

  1. Đặc trưng nào theo dõi tiến trình mỏi tốt nhất? Đo bằng Spearman rho
     với FCF tính RIÊNG TRONG TỪNG trial rồi lấy trung vị + IQR trên 156
     trial. Phải tính trong từng trial: gộp thô mọi trial lại sẽ lẫn biến
     thiên gain giữa các subject và làm loãng hết tương quan thật (MDF gộp
     thô cho rho = −0.04, p = 0.48, trông như vô dụng, nhưng trong từng
     trial lại đạt −0.40).

  2. ZC/SSC có phải thông tin MỚI so với MNF, hay chỉ là ước lượng rẻ hơn
     của cùng hiện tượng dịch phổ? Với tín hiệu trung bình 0, tần suất cắt
     0 xấp xỉ tỷ lệ với tần số đặc trưng của phổ, nên về lý thuyết chúng đo
     cùng một thứ. |Pearson| > 0.95 thì đúng là một thứ; thấp hơn đáng kể
     thì chúng bổ sung cho nhau. Câu trả lời định hướng hẳn phần N5: nếu ZC
     thay được MNF thì firmware bỏ được FFT.

Output: data/results/screening_v2_spearman.csv
        data/results/screening_v2_collinear.csv

Usage:
    python screen_features_v2.py
"""

import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from extra_features import EXTRA_BASE_COLS, drop_collinear
from iqr_filter import filter_outlier_trials
from n1_features import F0_COLS

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

TARGET = "FCF"
MIN_REPS_PER_TRIAL = 10  # cần đủ điểm để Spearman trong trial có nghĩa


def spearman_per_trial(df, cols, target=TARGET):
    """
    Spearman rho giữa mỗi feature và target, tính riêng trong từng
    (subject, trial), trả về thống kê phân bố trên các trial.

    Trung vị + IQR thay cho trung bình + std: phân bố rho trên 156 trial
    không đối xứng và có trial nhiễu nặng, nên trung vị bền hơn.

    Returns
    -------
    pd.DataFrame : một hàng mỗi feature, sắp theo |rho_median| giảm dần
    """
    groups = list(df.groupby(["subject", "trial"]))
    rows = []

    for col in cols:
        if col not in df.columns:
            continue
        rhos = []
        for _, grp in groups:
            if grp[col].notna().sum() < MIN_REPS_PER_TRIAL:
                continue
            if grp[col].nunique() < 3:  # feature hằng số → rho không xác định
                continue
            rho, _ = spearmanr(grp[col], grp[target], nan_policy="omit")
            if np.isfinite(rho):
                rhos.append(rho)

        if len(rhos) < 10:
            continue

        rhos = np.asarray(rhos)
        q1, med, q3 = np.percentile(rhos, [25, 50, 75])
        # Tỷ lệ trial cùng chiều với chiều trung vị — đo độ NHẤT QUÁN, thứ
        # mà riêng giá trị trung vị không nói lên được
        consistency = float(np.mean(np.sign(rhos) == np.sign(med)))
        rows.append(
            {
                "feature": col,
                "rho_median": med,
                "rho_q1": q1,
                "rho_q3": q3,
                "rho_iqr": q3 - q1,
                "abs_rho_median": abs(med),
                "consistency": consistency,
                "n_trials": len(rhos),
                "is_new": col in EXTRA_BASE_COLS,
            }
        )

    return pd.DataFrame(rows).sort_values("abs_rho_median", ascending=False)


def main():
    print("=" * 72)
    print("SCREENING v2: Spearman per-trial + collinearity")
    print("=" * 72)

    df = pd.read_csv(V2_CSV)
    print(f"\nv2: {len(df)} reps × {len(df.columns)} cột")

    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    n_trials = df.groupby(["subject", "trial"]).ngroups
    print(f"Sau IQR filter: {len(df)} reps, {n_trials} trials")

    all_base = F0_COLS + EXTRA_BASE_COLS

    # ── 1. Spearman per-trial ──────────────────────────────────────────────
    print(f"\n--- Spearman per-trial với {TARGET} (trung vị trên {n_trials} trial) ---")
    res = spearman_per_trial(df, all_base)

    print(f"\n{'feature':18s}{'median':>9s}{'IQR':>16s}{'nhất quán':>11s}{'mới':>6s}")
    print("-" * 62)
    for _, r in res.head(20).iterrows():
        iqr_str = f"[{r['rho_q1']:+.2f},{r['rho_q3']:+.2f}]"
        print(f"{r['feature']:18s}{r['rho_median']:+9.3f}{iqr_str:>16s}"
              f"{r['consistency'] * 100:>10.0f}%{'  moi' if r['is_new'] else '   cu':>6s}")

    # Đối chiếu trực tiếp cũ vs mới
    print("\n--- Đối chiếu: đặc trưng CŨ đứng đâu trong bảng xếp hạng? ---")
    res_idx = res.reset_index(drop=True)
    for col in F0_COLS:
        hit = res_idx[res_idx["feature"] == col]
        if not hit.empty:
            rank = hit.index[0] + 1
            print(f"  #{rank:3d}/{len(res_idx)}  {col:16s} rho_median={hit.iloc[0]['rho_median']:+.3f}")

    n_new_better = int((res_idx.index[res_idx["is_new"]] < res_idx.index[~res_idx["is_new"]].min()).sum())
    print(f"\n  Số đặc trưng MỚI xếp trên đặc trưng CŨ tốt nhất: {n_new_better}")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_sp = os.path.join(RESULTS_DIR, "screening_v2_spearman.csv")
    res.to_csv(out_sp, index=False)
    print(f"\nĐã ghi → {out_sp}")

    # ── 2. Collinearity ────────────────────────────────────────────────────
    print("\n" + "=" * 72)
    print("COLLINEARITY |Pearson| > 0.95")
    print("=" * 72)
    # drop_collinear giữ cột ĐỨNG TRƯỚC trong danh sách, nên phải truyền vào
    # theo thứ tự sức dự báo giảm dần. Nếu truyền theo thứ tự khai báo
    # (F0 trước) thì kết quả đi ngược mục tiêu: MNF_mean (rho −0.551) bị loại
    # để giữ MNF_max (−0.443), ZC_mean (−0.615) bị loại để giữ ZC_max (−0.524)
    # — vì *_max và *_mean của cùng một đại lượng gần như trùng nhau (r~0.96),
    # và cái nào sống sót hoàn toàn do thứ tự.
    ranked = [c for c in res["feature"].tolist() if c in df.columns]
    ranked += [c for c in all_base if c in df.columns and c not in ranked]
    kept, dropped = drop_collinear(df, ranked, threshold=0.95, verbose=True)

    n_new_kept = sum(1 for c in kept if c in EXTRA_BASE_COLS)
    print(f"\n  Trong {len(kept)} cột sống sót: {n_new_kept} mới, {len(kept) - n_new_kept} cũ")
    print(f"  Top 10 cột sống sót (theo sức dự báo): {kept[:10]}")

    pd.DataFrame(dropped, columns=["dropped", "kept_instead", "abs_r"]).to_csv(
        os.path.join(RESULTS_DIR, "screening_v2_collinear.csv"), index=False
    )

    # ── 3. Câu hỏi cốt lõi: ZC có thay được MNF? ───────────────────────────
    print("\n" + "=" * 72)
    print("ZC/SSC vs MNF/MDF — cùng một thứ hay bổ sung nhau?")
    print("=" * 72)
    pairs = [
        ("ZC_mean", "MNF_mean"), ("ZC_mean", "MDF_mean"),
        ("SSC_mean", "MNF_mean"), ("SSC_max", "MNF_mean"),
        ("ZC_mean", "SSC_mean"),
    ]
    print(f"\n{'cặp':34s}{'Pearson':>10s}{'Spearman':>11s}  kết luận")
    print("-" * 72)
    for a, b in pairs:
        if a not in df.columns or b not in df.columns:
            continue
        pr = df[[a, b]].corr().iloc[0, 1]
        sr, _ = spearmanr(df[a], df[b], nan_policy="omit")
        verdict = "trùng (>0.95)" if abs(pr) > 0.95 else "bổ sung nhau"
        print(f"{a + ' vs ' + b:34s}{pr:+10.3f}{sr:+11.3f}  {verdict}")

    # Tương quan trong từng trial mới là phép đo đúng: tương quan gộp thô bị
    # biến thiên giữa subject chi phối và thường THẤP hơn thực tế.
    print("\n--- Pearson TRONG TỪNG trial (trung vị) ---")
    for a, b in pairs:
        if a not in df.columns or b not in df.columns:
            continue
        rs = [
            g[[a, b]].corr().iloc[0, 1]
            for _, g in df.groupby(["subject", "trial"])
            if g[a].notna().sum() >= MIN_REPS_PER_TRIAL
        ]
        rs = [r for r in rs if np.isfinite(r)]
        if rs:
            med = float(np.median(rs))
            verdict = "trùng (>0.95)" if abs(med) > 0.95 else "bổ sung nhau"
            print(f"  {a + ' vs ' + b:32s} median={med:+.3f}  {verdict}")

    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
