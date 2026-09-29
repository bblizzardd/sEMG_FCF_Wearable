# -*- coding: utf-8 -*-
"""
T7 / W2a — DỊCH CHUYỂN TẢI: train 35/45%, test 55% (WSD4FEDSRM)
================================================================
Điều kiện **bỏ tải**: mô hình và mọi đối thủ chỉ thấy tải 35% và 45% ở train,
rồi bị chấm trên tải 55% của một subject khác. Đây là phép thử của **K2** —
thứ duy nhất còn sống sau K1 [T0 §1].

ĐƠN VỊ: **một trial test** (61 trial: IR 31 | ER 30) [T0 §9.10(3)]. Tập train
chỉ phụ thuộc subject nên mỗi subject huấn luyện MỘT lần rồi chấm riêng từng
trial 55% của subject đó — 34 lần khớp, 61 đơn vị chấm. Cluster bootstrap theo
**subject**, và báo riêng từng động tác vì cổng G2 đếm fold theo động tác.

ĐÃ KHAI TRƯỚC, TRƯỚC KHI CHẠY [T0 §9.10]
  (2) lọc IQR cắt đuôi dài phía train nhiều hơn phía test -> làm W2a DỄ HƠN cho
      bộ đếm, tức chống lại K2. Chiều của thiên lệch ghi trước.
  (6) `count_k_load` SUY BIẾN thành `naive` ở đây (100% trượt ô), nên L1 dương
      là chiều bị ép cơ học. Câu hỏi có thông tin chuyển sang
      L1' (vs `count_extrap`) và L1'' (vs `count_k`).

Output: data/results/wsd_w2a_t7_trials.csv  (KHÔNG ghi đè)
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
from wsd_competitors import (build_competitors, inference_view,      # noqa: E402
                             selftest, CountExtrap, PIPELINE)
from wsd_w1_t6 import (iqr_filter, cols_for, group_cols, rmse,       # noqa: E402
                       GROUPS, K_GROUPS, SEED, TARGET, META)
from feature_selection import select_mrmr                            # noqa: E402

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_w2a_t7_trials.csv"
SPACES = {"F0": "F0", "N1-A": "_lnA", "N1-B": "_lnB", "N1-B-z": "_N1"}
TEST_LOAD = 55
TRAIN_LOADS = (35, 45)


def load_rows():
    use = META + list(ALL54) + [c + s for c in ALL54 for s in ("_lnA", "_lnB", "_N1")]
    d = pd.read_csv(FEAT, float_precision="round_trip", usecols=lambda c: c in set(use))
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N
    d, fences, n_trials = iqr_filter(d)
    return d, fences, n_trials


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")
    assert selftest(verbose=False)
    t0 = time.time()

    d, fences, n_trials = load_rows()
    fl = list(fences.values())[0]
    te_all = d[d.load_pct == TEST_LOAD]
    tr_all = d[d.load_pct.isin(TRAIN_LOADS)]
    units = (te_all.groupby(["subject", "task_code"])
             .agg(movement=("movement", "first"), N_test=("N_total", "first"),
                  n_rows=("rep_idx", "size")).reset_index())
    assert len(units) == 61, f"{len(units)} trial test, khai trước 61 [§9.10(3)]"

    print("=== T7 / W2a — BỎ TẢI: train 35/45%, test 55% ===")
    print(f"  hàng rào N_total = [{fl[0]:.1f}, {fl[1]:.1f}] | trial sau lọc {n_trials}->"
          f"{d.groupby(['subject','task_code']).ngroups}")
    print(f"  trial test {len(units)} (IR {int((units.movement=='IR').sum())}"
          f" | ER {int((units.movement=='ER').sum())}) | hàng test {len(te_all)}")
    print(f"  trial train {tr_all.groupby(['subject','task_code']).ngroups}"
          f" | hàng train (toàn bộ) {len(tr_all)}")
    print(f"  N_total trung vị: train {tr_all.groupby(['subject','task_code']).N_total.first().median():.1f}"
          f" | test {units.N_test.median():.1f}  -> DỊCH CHUYỂN LÀ CÓ THẬT")
    print(f"  RF(200, depth 10, seed {SEED}) | mRMR in-fold {K_GROUPS} nhóm")
    print(f"  pipeline: {PIPELINE} + w2a_t7", flush=True)

    rows = []
    rng_master = np.random.default_rng(SEED)
    for s, te_s in te_all.groupby("subject"):
        tr = tr_all[tr_all.subject != s]
        assert not (tr.load_pct == TEST_LOAD).any(), "tải test lọt vào train"
        assert s not in set(tr.subject), "subject test lọt vào train"
        tr_sh = tr.copy()
        tr_sh[TARGET] = tr_sh.groupby(["subject", "task_code"])[TARGET].transform(
            lambda x: rng_master.permutation(x.to_numpy()))

        fitted = {}
        for name, suf in SPACES.items():
            cols = cols_for(suf)
            m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                      random_state=SEED, n_jobs=-1)
            m.fit(tr[cols].to_numpy(float), tr[TARGET].to_numpy(float))
            fitted[name] = (m, cols)
        base_sel = select_mrmr(tr.assign(trial=tr.task_code),
                               [b + "_mean_lnA" for b in GROUPS], K_GROUPS, target=TARGET)
        bases = [re.sub(r"_mean_lnA$", "", c) for c in base_sel]
        gcols = group_cols(bases, "_lnA")
        for tag, trd in (("", tr), ("_shuf", tr_sh)):
            m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                      random_state=SEED, n_jobs=-1)
            m.fit(trd[gcols].to_numpy(float), trd[TARGET].to_numpy(float))
            fitted["G-sel" + tag] = (m, gcols)

        comps = build_competitors()
        for c in comps:
            c.fit(tr, TARGET)
        ce = CountExtrap().fit(tr, TARGET)

        for tc, te in te_s.groupby("task_code"):
            yte = te[TARGET].to_numpy(float)
            view = inference_view(te)
            base = dict(subject_test=int(s), task_code=tc,
                        movement=te.movement.iloc[0], N_test=int(te.N_total.iloc[0]),
                        n_train=len(tr), n_test=len(te),
                        n_train_trials=tr.groupby(["subject", "task_code"]).ngroups)
            for c in comps:
                rows.append(dict(base, config=c.name, kind="counter",
                                 rmse=rmse(yte, c.predict(view)),
                                 fallback_frac=c.fallback_frac_, n_feat=0))
            n_hat = float(ce._n_hat(view)[0])
            for name, (m, cols) in fitted.items():
                rows.append(dict(base, config=name,
                                 kind="model_control" if name.endswith("_shuf") else "model",
                                 rmse=rmse(yte, m.predict(te[cols].to_numpy(float))),
                                 fallback_frac=np.nan, n_feat=len(cols),
                                 n_hat=n_hat, sel_bases="|".join(bases)))
        print(f"    S{s:<2d} xong ({len(te_s.groupby('task_code'))} trial)"
              f"  ({time.time()-t0:.0f}s)", flush=True)

    r = pd.DataFrame(rows)
    r["pipeline"] = PIPELINE + " + w2a_t7"
    r.to_csv(OUT, index=False)
    print(f"\n  đã ghi: {OUT}  ({time.time()-t0:.0f}s)")
    print("  chấm ở wsd_t7_stats.py (chỉ đọc)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
