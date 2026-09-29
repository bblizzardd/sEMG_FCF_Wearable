# -*- coding: utf-8 -*-
"""
T9 — W5: RIR, va MUC QUYET DINH da khoa o T0 §4.5
==================================================
Dong-chinh cua giai doan WSD. Thiet ke kieu §8 Zenodo: **tap test co dinh,
chi doi tap train** — khong cat bin theo bien muc tieu [ke hoach §T9].

Nhan: `RIR_clipped` = min(N_total - rep_idx, 10). Sai so: **MAE, don vi rep**.
Tap hang: DUNG tap hang cua T6/W1 (mat na QC kenh ∧ GT2 ∧ loc IQR), de W5 va
W1 dat canh nhau duoc [T0 §7.1].

HO H-RIR, m = 2, Holm step-down TRONG HO [T0 §3]:
  R1 = MAE(count_k_load) - MAE(G-sel)   expected_sign = +1
  R2 = MAE(count_k)      - MAE(G-sel)   expected_sign = +1

MUC QUYET DINH [T0 §4.5, KHOA]: sEMG "vuot" khi R1 >= +0.25 rep VA CI 95%
khong chua 0.

HAI NGHIA VU BAO CAO, deu da khoa truoc:
  - §9.2 : in ti le hang test phai lui ve naive cua `count_k_load` CANH MAE.
  - §9.7 : in `MAE(count_k_load_mv)` CANH R1 — vuot `count_k_load` KHONG dong
           nghia voi vuot bo dem tot nhat.
  - §9.13(1): `N1-B` phai co mat trong bang, nhan ro la cau hinh sEMG tot nhat
           do duoc, KHONG phai cau hinh chinh da khai truoc.

Script nay CHI sinh artifact. Cham o `wsd_w5_stats.py` (chi doc), de mot loi o
doan in khong lam mat mot lan chay dai [bai hoc §9.12/D15].

Output: data/results/wsd_w5_t9_folds.csv  (KHONG ghi de)
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_row_mask, ROW_USABLE_GT2_N              # noqa: E402
from wsd_features_v3 import ALL54                                    # noqa: E402
from wsd_competitors import (build_competitors, loso_folds,          # noqa: E402
                             inference_view, selftest, PIPELINE)
from wsd_w1_t6 import (iqr_filter, cols_for, group_cols, GROUPS,     # noqa: E402
                       K_GROUPS, SEED, META)
from feature_selection import select_mrmr                            # noqa: E402

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_w5_t9_folds.csv"
CKPT = "data/results/_w5_ckpt.csv"      # tam, xoa khi xong
TARGET = "RIR_clipped"
SPACES = {"F0": "F0", "N1-A": "_lnA", "N1-B": "_lnB", "N1-B-z": "_N1"}


def mae(y, p):
    return float(np.mean(np.abs(np.asarray(y, float) - np.asarray(p, float))))


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: da ton tai {OUT}")
    assert selftest(verbose=False)
    t0 = time.time()

    use = META + list(ALL54) + [c + s for c in ALL54
                                for s in ("_lnA", "_lnB", "_N1")]
    d = pd.read_csv(FEAT, float_precision="round_trip",
                    usecols=lambda c: c in set(use))
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N, len(d)
    n_before = len(d)
    d, fences, n_trials = iqr_filter(d)

    print("=== T9 — W5, RIR (dong-chinh) ===")
    print(f"  tap cham: {len(d)} hang / {n_before} truoc loc IQR"
          f" | trial {d.groupby(['subject','task_code']).ngroups} / {n_trials}"
          f" | subject {d.subject.nunique()} | co {d.muscle.nunique()}")
    print(f"  nhan {TARGET}: trung vi {d[TARGET].median():.1f} rep,"
          f" sd {d[TARGET].std():.4f} rep,"
          f" cham tran (=10) {100*(d[TARGET] >= 10).mean():.2f}%")
    print(f"  LOSO {d.subject.nunique()} fold | RF(200, depth 10, seed {SEED})"
          f" | mRMR in-fold {K_GROUPS} nhom, target={TARGET}")
    print(f"  pipeline: {PIPELINE} + w5_t9", flush=True)

    rows, done = [], set()
    if os.path.exists(CKPT):
        ck = pd.read_csv(CKPT, float_precision="round_trip")
        rows = ck.to_dict("records")
        done = set(ck.subject_test)
        print(f"  CHECKPOINT: doc lai {len(rows)} hang, {len(done)} fold da xong",
              flush=True)

    rng_master = np.random.default_rng(SEED)
    for s, tr, te in loso_folds(d):
        # nhan xao TRONG TRIAL, chi o train [D12] — sinh moi fold de giu thu tu
        tr_sh = tr.copy()
        tr_sh[TARGET] = tr_sh.groupby(["subject", "task_code"])[TARGET].transform(
            lambda x: rng_master.permutation(x.to_numpy()))
        if s in done:
            print(f"    fold S{s:<2d} — bo qua (checkpoint)", flush=True)
            continue

        yte = te[TARGET].to_numpy(float)
        view = inference_view(te)

        for c in build_competitors():
            c.fit(tr, TARGET)
            rows.append(dict(subject_test=s, config=c.name, kind="counter",
                             mae=mae(yte, c.predict(view)),
                             fallback_frac=c.fallback_frac_, n_feat=0,
                             n_train=len(tr), n_test=len(te)))

        for name, suf in SPACES.items():
            cols = cols_for(suf)
            for tag, trd in (("", tr), ("_shuf", tr_sh)):
                m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                          random_state=SEED, n_jobs=-1)
                m.fit(trd[cols].to_numpy(float), trd[TARGET].to_numpy(float))
                rows.append(dict(subject_test=s, config=name + tag,
                                 kind="model_control" if tag else "model",
                                 mae=mae(yte, m.predict(te[cols].to_numpy(float))),
                                 fallback_frac=np.nan, n_feat=len(cols),
                                 n_train=len(trd), n_test=len(te)))

        # G-sel: mRMR 12 nhom in-fold tren N1-A, target = RIR_clipped [D13]
        base_sel = select_mrmr(tr.assign(trial=tr.task_code),
                               [b + "_mean_lnA" for b in GROUPS],
                               K_GROUPS, target=TARGET)
        bases = [re.sub(r"_mean_lnA$", "", c) for c in base_sel]
        gcols = group_cols(bases, "_lnA")
        assert len(gcols) == 3 * K_GROUPS, len(gcols)
        for tag, trd in (("", tr), ("_shuf", tr_sh)):
            m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                      random_state=SEED, n_jobs=-1)
            m.fit(trd[gcols].to_numpy(float), trd[TARGET].to_numpy(float))
            rows.append(dict(subject_test=s, config="G-sel" + tag,
                             kind="model_control" if tag else "model",
                             mae=mae(yte, m.predict(te[gcols].to_numpy(float))),
                             fallback_frac=np.nan, n_feat=len(gcols),
                             n_train=len(trd), n_test=len(te),
                             sel_bases="|".join(bases)))
        pd.DataFrame(rows).to_csv(CKPT, index=False)
        print(f"    fold S{s:<2d} xong  ({time.time()-t0:.0f}s)", flush=True)

    r = pd.DataFrame(rows)
    r["pipeline"] = PIPELINE + " + w5_t9"
    r.to_csv(OUT, index=False)
    os.remove(CKPT)
    print(f"\n  da ghi: {OUT}  ({time.time()-t0:.0f}s)")
    print("  cham o wsd_w5_stats.py (chi doc)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
