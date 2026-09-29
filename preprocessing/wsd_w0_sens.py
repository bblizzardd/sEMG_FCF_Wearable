# -*- coding: utf-8 -*-
"""
W0 — NHÁNH ĐỘ NHẠY: chạy lại trên `row_usable_v3_sens` (WSD4FEDSRM)
====================================================================
Nhánh chính của W0 đã có sẵn trong artifact đóng băng `wsd_w1_t6_folds.csv`
(cùng pipeline, cùng tập hàng, cùng seed) nên **không huấn luyện lại**. Script
này chỉ chạy **nhánh độ nhạy**: bỏ 19 khối có độ nhiễu neo MVIC vượt ngưỡng
X = 1.4576 [note channel_qc §6.2], rồi lặp đúng pipeline T6.

VÌ SAO NHÁNH NÀY CÓ NỘI DUNG (khai ở T0 §9.10 mục 5, trước khi chạy)
--------------------------------------------------------------------
A1 ở nhánh chính ra **âm** (−2.70pp, CI không chứa 0): neo MVIC THUA neo trong
set, ngược chiều đã khai. Nếu A1 vẫn âm sau khi loại 19 khối neo nhiễu thì lời
giải thích "tại neo MVIC nhiễu" mất chỗ đứng.

Phạm vi mặt nạ độ nhạy là **cả W0 lẫn W1** [channel_qc §6.2], nên chạy luôn
`G-sel` và control nhãn xáo của nó để C1 cũng có bản độ nhạy. Các cấu hình
không có bản độ nhạy thì KHÔNG được đặt cạnh bản có.

Output: data/results/wsd_w0_sens_folds.csv  (KHÔNG ghi đè)
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_sens_mask, ROW_SENS_GT2_N               # noqa: E402
from wsd_features_v3 import ALL54                                    # noqa: E402
from wsd_competitors import (build_competitors, loso_folds,          # noqa: E402
                             inference_view, selftest, PIPELINE)
from wsd_w1_t6 import (iqr_filter, cols_for, group_cols, rmse,       # noqa: E402
                       GROUPS, K_GROUPS, SEED, TARGET, META)
from feature_selection import select_mrmr                            # noqa: E402

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_w0_sens_folds.csv"
SPACES = {"F0": "F0", "N1-A": "_lnA", "N1-B": "_lnB", "N1-B-z": "_N1"}


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")
    assert selftest(verbose=False)
    t0 = time.time()

    use = META + list(ALL54) + [c + s for c in ALL54 for s in ("_lnA", "_lnB", "_N1")]
    d = pd.read_csv(FEAT, float_precision="round_trip", usecols=lambda c: c in set(use))
    d = apply_sens_mask(d, gt2_only=True)
    assert len(d) == ROW_SENS_GT2_N
    n_before = len(d)
    d, fences, n_trials = iqr_filter(d)
    fl = list(fences.values())[0]

    print("=== W0 — NHÁNH ĐỘ NHẠY (row_usable_v3_sens) ===")
    print(f"  trước lọc IQR: {n_before} hàng | sau lọc: {len(d)} hàng"
          f" ({100*len(d)/n_before:.2f}%)")
    print(f"  trial {d.groupby(['subject','task_code']).ngroups} / {n_trials}"
          f" | subject {d.subject.nunique()} | cơ {d.muscle.nunique()}")
    print(f"  hàng rào N_total = [{fl[0]:.1f}, {fl[1]:.1f}]")
    print(f"  naive giải tích trên tập này = {100*d[TARGET].std():.2f}%")
    print(f"  LOSO {d.subject.nunique()} fold | RF(200, depth 10, seed {SEED})"
          f" | mRMR in-fold {K_GROUPS} nhóm")
    print(f"  pipeline: {PIPELINE} + w0_sens")

    rows = []
    rng_master = np.random.default_rng(SEED)
    for s, tr, te in loso_folds(d):
        yte = te[TARGET].to_numpy(float)
        view = inference_view(te)
        for c in build_competitors():
            c.fit(tr, TARGET)
            rows.append(dict(subject_test=s, config=c.name, kind="counter",
                             rmse=rmse(yte, c.predict(view)),
                             fallback_frac=c.fallback_frac_, n_feat=0,
                             n_train=len(tr), n_test=len(te)))

        tr_sh = tr.copy()
        tr_sh[TARGET] = tr_sh.groupby(["subject", "task_code"])[TARGET].transform(
            lambda x: rng_master.permutation(x.to_numpy()))

        for name, suf in SPACES.items():
            cols = cols_for(suf)
            m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                      random_state=SEED, n_jobs=-1)
            m.fit(tr[cols].to_numpy(float), tr[TARGET].to_numpy(float))
            rows.append(dict(subject_test=s, config=name, kind="model",
                             rmse=rmse(yte, m.predict(te[cols].to_numpy(float))),
                             fallback_frac=np.nan, n_feat=len(cols),
                             n_train=len(tr), n_test=len(te)))

        base_sel = select_mrmr(tr.assign(trial=tr.task_code),
                               [b + "_mean_lnA" for b in GROUPS],
                               K_GROUPS, target=TARGET)
        bases = [re.sub(r"_mean_lnA$", "", c) for c in base_sel]
        gcols = group_cols(bases, "_lnA")
        for tag, trd in (("", tr), ("_shuf", tr_sh)):
            m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                      random_state=SEED, n_jobs=-1)
            m.fit(trd[gcols].to_numpy(float), trd[TARGET].to_numpy(float))
            rows.append(dict(subject_test=s, config="G-sel" + tag,
                             kind="model_control" if tag else "model",
                             rmse=rmse(yte, m.predict(te[gcols].to_numpy(float))),
                             fallback_frac=np.nan, n_feat=len(gcols),
                             n_train=len(trd), n_test=len(te),
                             sel_bases="|".join(bases)))
        print(f"    fold S{s:<2d} xong  ({time.time()-t0:.0f}s)", flush=True)

    r = pd.DataFrame(rows)
    r["pipeline"] = PIPELINE + " + w0_sens"
    r["branch"] = "sens"
    r.to_csv(OUT, index=False)
    print(f"\n  đã ghi: {OUT}  ({time.time()-t0:.0f}s)")
    print("  chấm ở wsd_w0_stats.py (chỉ đọc)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
