# -*- coding: utf-8 -*-
"""
W3(c) — DIEU KIEN PHAM VI cua W3(b): 36 cot hay ca khong gian sEMG?
====================================================================
W3(b) dung DUNG 36 cot ma `G-sel` chon in-fold cho FCF, va do chinh xac phan
loai `movement` chi hon lop da so +3.89pp. Cau hoi con lai: do la tinh chat cua
**tap con dac trung ma mo hinh FCF thuc su dung**, hay cua **ca khong gian sEMG**?

Script nay lap lai W3(b) tren **ca 54 cot N1-A** (khong chon loc).

**KHAI RO: phep do nay chon SAU khi da thay W3(b).** No khong phai mot lan tim
lat cat, vi chieu cua ket qua co the co deu BAT LOI cho phia minh:
  - acc cao tren 54 cot  -> sEMG CO mang "dong tac nao", tuc K3 dung o dang goc,
    va thiet bi sEMG cang kho bien minh;
  - acc van thap         -> W3(b) khong phai artefact cua buoc chon dac trung.
Khong co o nao trong hai o do khoi phuc duoc con so headline. Ghi lai o §9.14.

Output: data/results/wsd_w3_fullspace_folds.csv  (KHONG ghi de)
"""
import os
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_row_mask, ROW_USABLE_GT2_N              # noqa: E402
from wsd_competitors import loso_folds, PIPELINE                     # noqa: E402
from wsd_features_v3 import ALL54                                    # noqa: E402
from wsd_w1_t6 import iqr_filter, cols_for, boot_diff, SEED, META    # noqa: E402
from wsd_w3_t8 import perm_trial, LABELS_CLS                         # noqa: E402

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_w3_fullspace_folds.csv"


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: da ton tai {OUT}")
    t0 = time.time()
    use = META + list(ALL54) + [c + "_lnA" for c in ALL54]
    d = pd.read_csv(FEAT, float_precision="round_trip",
                    usecols=lambda c: c in set(use))
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N
    d, _, _ = iqr_filter(d)
    cols = cols_for("_lnA")
    assert len(cols) == 54, len(cols)
    print("=== W3(c) — phan loai tren CA 54 cot N1-A (dieu kien pham vi) ===")
    print(f"  {len(d)} hang | 34 fold LOSO | RF classifier(200, depth 10,"
          f" seed {SEED}) | {len(cols)} cot", flush=True)

    rows = []
    rng = np.random.default_rng(SEED)
    for s, tr, te in loso_folds(d):
        Xtr, Xte = tr[cols].to_numpy(float), te[cols].to_numpy(float)
        for lab in LABELS_CLS:
            ytr, yte = tr[lab].to_numpy(), te[lab].to_numpy()
            maj = pd.Series(ytr).value_counts().idxmax()
            for arm, yy in (("real", ytr), ("shuf", perm_trial(tr, lab, rng))):
                m = RandomForestClassifier(n_estimators=200, max_depth=10,
                                           random_state=SEED, n_jobs=-1)
                m.fit(Xtr, yy)
                pr = m.predict(Xte)
                tv = (pd.DataFrame({"tc": te.task_code.to_numpy(), "p": pr, "y": yte})
                      .groupby("tc")
                      .agg(p=("p", lambda x: x.value_counts().idxmax()),
                           y=("y", "first")))
                rows.append(dict(subject_test=s, label=lab, arm=arm,
                                 acc_row=float((pr == yte).mean()),
                                 acc_trial=float((tv.p == tv.y).mean()),
                                 acc_major=float((yte == maj).mean()),
                                 n_test=len(te), n_feat=len(cols)))
        print(f"    fold S{s:<2d} xong  ({time.time()-t0:.0f}s)", flush=True)

    out = pd.DataFrame(rows)
    out["pipeline"] = PIPELINE + " + w3_fullspace"
    out.to_csv(OUT, index=False)
    print(f"\n  da ghi: {OUT}  ({time.time()-t0:.0f}s)\n")

    hdr = (f"  {'nhan':<10} {'nhanh':<6} {'acc hang':>9} {'acc trial':>10}"
           f" {'lop da so':>10} {'hon da so':>10}")
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    for lab in LABELS_CLS:
        for arm in ("real", "shuf"):
            g = out[(out.label == lab) & (out.arm == arm)]
            print(f"  {lab:<10} {arm:<6} {g.acc_row.mean():9.4f}"
                  f" {g.acc_trial.mean():10.4f} {g.acc_major.mean():10.4f}"
                  f" {g.acc_row.mean()-g.acc_major.mean():+10.4f}")
    for lab in LABELS_CLS:
        g = out[(out.label == lab) & (out.arm == "real")]
        d_, lo_, hi_, p_ = boot_diff(g.acc_row.to_numpy(), g.acc_major.to_numpy())
        print(f"  real - da so [{lab}] = {d_:+.4f}  CI [{lo_:+.4f}, {hi_:+.4f}]"
              f"  p {p_:.4g}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
