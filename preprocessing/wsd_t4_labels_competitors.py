# -*- coding: utf-8 -*-
"""
T4 — NHÃN VÀ ĐỐI THỦ: kiểm trên dữ liệu thật
=============================================
KHÔNG chấm RMSE ở đây. RMSE của đối thủ là T5 (`sim_wsd_labels`), và T5 là một
phép đo có dự đoán đã khai ở T0 §4.1. T4 chỉ làm ba việc:

  (1) kiểm ĐỊNH NGHĨA NHÃN trên đúng tập hàng dùng chung;
  (2) kiểm KHÔNG RÒ RỈ trên đủ 34 fold LOSO với dữ liệu thật, bằng phép thử bất
      biến: xáo nhãn và N_total của fold test thì mọi dự đoán phải y hệt;
  (3) đo ĐỘ PHỦ Ô TRA (`fallback_frac`) của từng đối thủ theo fold — nghĩa vụ
      báo cáo đã khoá ở T0 §9.2.

Mục (3) là thống kê phía nhãn, không đụng sEMG, nên không tiêu bậc tự do nào.

Output: data/results/wsd_t4_competitor_coverage.csv  (KHÔNG ghi đè)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_row_mask, ROW_USABLE_GT2_N        # noqa: E402
from wsd_competitors import (build_competitors, loso_folds, inference_view,   # noqa: E402
                             selftest, LABELS, RIR_CLIP, PIPELINE,
                             ALLOWED_AT_INFERENCE, FORBIDDEN_AT_INFERENCE)

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_t4_competitor_coverage.csv"
META = ["subject", "task_code", "muscle", "rep_idx", "rep_start_s", "load_pct",
        "load_N", "movement", "group", "task_position", "N_total",
        "FCF", "RIR", "RIR_clipped", "gt2_scored"]
SEED = 42


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")

    assert selftest(verbose=True)
    print()

    d = pd.read_csv(FEAT, float_precision="round_trip", usecols=META)
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N, f"{len(d)} != {ROW_USABLE_GT2_N}"

    print("=== (1) ĐỊNH NGHĨA NHÃN, kiểm trên đúng tập chấm điểm ===")
    print(f"  hàng: {len(d)} | trial: {d.groupby(['subject','task_code']).ngroups}"
          f" | cơ: {d.muscle.nunique()} | subject: {d.subject.nunique()} | seed {SEED}")
    assert np.allclose(d.FCF, d.rep_idx / d.N_total, atol=0, rtol=1e-12)
    assert (d.RIR == d.N_total - d.rep_idx).all()
    assert (d.RIR_clipped == np.minimum(d.RIR, RIR_CLIP)).all()
    assert (d.rep_idx > 3).all(), "GT2: rep k ≤ 3 phải bị loại khỏi tập chấm"
    print("  FCF = rep_idx/N_total ✓ | RIR = N_total − rep_idx ✓ | "
          f"RIR_clipped = min(RIR,{RIR_CLIP}) ✓ | GT2 (k ≥ 4) ✓")
    for lab in LABELS:
        v = d[lab]
        print(f"  {lab:12s}: min {v.min():.4f} | trung vị {v.median():.4f} | "
              f"max {v.max():.4f} | sd {v.std():.4f}")
    print(f"  tỉ lệ hàng ở trần RIR_clipped = {100*(d.RIR>=RIR_CLIP).mean():.1f}%")

    print("\n=== (2) KIỂM RÒ RỈ trên đủ 34 fold, dữ liệu thật ===")
    rng = np.random.default_rng(SEED)
    rows, n_checked = [], 0
    for s, tr, te in loso_folds(d):
        te_shuf = te.copy()
        for lab in LABELS:
            te_shuf[lab] = rng.permutation(te_shuf[lab].to_numpy())
        te_shuf["N_total"] = rng.permutation(te_shuf["N_total"].to_numpy())
        for lab in LABELS:
            for c in build_competitors():
                p = c.fit_predict(tr, te, lab)
                fb = c.fallback_frac_
                q = c.fit_predict(tr, te_shuf, lab)
                assert np.array_equal(p, q), f"{c.name}/{lab}/S{s}: RÒ RỈ"
                n_checked += 1
                assert np.isfinite(p).all(), f"{c.name}/{lab}/S{s}: dự đoán không hữu hạn"
                rows.append(dict(subject_test=s, label=lab, competitor=c.name,
                                 n_train=len(tr), n_test=len(te),
                                 fallback_frac=fb,
                                 pred_min=float(p.min()), pred_max=float(p.max()),
                                 pipeline=PIPELINE))
    print(f"  {n_checked} cặp (fold × nhãn × đối thủ) bất biến khi xáo nhãn và N_total của test")
    print(f"  predict() thấy {len(ALLOWED_AT_INFERENCE)} cột; "
          f"{len(FORBIDDEN_AT_INFERENCE)} cột bị chặn bằng cấu trúc: {FORBIDDEN_AT_INFERENCE}")

    cov = pd.DataFrame(rows)
    cov.to_csv(OUT, index=False)

    print("\n=== (3) ĐỘ PHỦ Ô TRA — tỉ lệ hàng test phải lùi về naive [T0 §9.2] ===")
    g = cov[cov.label == "FCF"].groupby("competitor").fallback_frac
    t = pd.DataFrame({"trung vị": g.median(), "min": g.min(), "max": g.max()})
    order = ["naive", "count_k", "count_time", "count_k_load",
             "count_k_load_mv", "count_extrap"]
    print((100 * t.loc[order]).round(2).to_string())
    print("  (đơn vị %, qua 34 fold; giống nhau ở cả ba nhãn vì chỉ phụ thuộc cấu trúc ô)")

    worst = cov[(cov.label == "FCF") & (cov.competitor == "count_k_load_mv")] \
        .nlargest(3, "fallback_frac")[["subject_test", "n_test", "fallback_frac"]]
    print("\n  3 fold thiếu ô nhiều nhất của count_k_load_mv:")
    print(("  " + worst.to_string(index=False).replace("\n", "\n  ")))

    print(f"\n  đã ghi: {OUT}")
    print(f"  seed {SEED} | pipeline {PIPELINE}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
