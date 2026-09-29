# -*- coding: utf-8 -*-
"""
T7 / W2b — GHÉP CẶP N_total: tách "dịch chuyển tải" khỏi "dịch chuyển độ dài set"
==================================================================================
Bộ ba A/B/C đã khoá ở T0 §2.6, đo trong **không gian RMSE** vì RMSE cộng được:

  A — train đầy đủ của W2a (rộng, nguyên vẹn)   <- LẤY LẠI từ wsd_w2a_t7_trials.csv
  B — lấy mẫu con của A về ĐÚNG cỡ caliper, GIỮ NGUYÊN histogram N của A, 20 seed
  C — caliper ±20% quanh N_total của TỪNG TRIAL TEST [T0 §2.5 KHOÁ Q1]

  L3 = adv(B) - adv(A)   hiệu ứng CỠ train
  L2 = adv(C) - adv(B)   hiệu ứng THU HẸP phân bố N   <- đại lượng của W2b
  với adv(X) = RMSE(count_k_load | X) - RMSE(G-sel | X)  [cách đọc khoá ở §9.10(4)]

Script này chỉ chạy **B và C**; A đã có trong artifact đóng băng của W2a trên
ĐÚNG cùng tập hàng test, nên khớp lại rẻ hơn và không có rủi ro lệch seed.

Độ nhạy caliper ±15% / ±25% chạy cho C. **Kết luận chính chỉ lấy từ ±20%**
[T0 §2.5]. B lấy đúng cỡ của ±20%, vì B tồn tại để tách cỡ train khỏi độ rộng
phân bố, không phải để quét độ rộng.

ĐIỂM YẾU PHẢI IN KÈM [T0 §2.5 mục 4]: test mỗi đơn vị chỉ còn ~136 hàng (IR) /
~77 hàng (ER). Kết luận CHỈ đọc ở mức gộp qua cluster bootstrap; CẤM quy tắc
"thắng ở x/y fold".

Output: data/results/wsd_w2b_t7_trials.csv  (KHÔNG ghi đè)
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_competitors import (build_competitors, inference_view,      # noqa: E402
                             selftest, PIPELINE)
from wsd_w1_t6 import (group_cols, rmse, GROUPS, K_GROUPS,           # noqa: E402
                       SEED, TARGET)
from wsd_w2a_t7 import load_rows, TEST_LOAD, TRAIN_LOADS             # noqa: E402
from feature_selection import select_mrmr                            # noqa: E402

OUT = "data/results/wsd_w2b_t7_trials.csv"
CKPT = "data/results/_w2b_ckpt.csv"   # tam, xoa khi xong
CALIPERS = (0.15, 0.20, 0.25)
MAIN_CALIPER = 0.20
N_SEEDS_B = 20              # T0 §2.6: 20 seed cho B
N_BINS = 5                  # phân tầng histogram N của A


def trial_table(df):
    return (df.groupby(["subject", "task_code"])
            .agg(N=("N_total", "first"), load_pct=("load_pct", "first"),
                 movement=("movement", "first"), n_rows=("rep_idx", "size"))
            .reset_index())


def fit_gsel_cols(tr):
    """mRMR 12 nhom in-fold tren khong gian N1-A -> 36 cot [D13]."""
    base_sel = select_mrmr(tr.assign(trial=tr.task_code),
                           [b + "_mean_lnA" for b in GROUPS], K_GROUPS, target=TARGET)
    bases = [re.sub(r"_mean_lnA$", "", c) for c in base_sel]
    return group_cols(bases, "_lnA"), "|".join(bases)


def draw_b(pool, f, seed, max_try=50):
    """D15 — mot lan boc cua dong B: phan tang theo bin N, ti le f.

    Dieu kien hop le CUA CHINH C ap luon cho B: mau con phai co >= 1 trial o
    MOI muc tai. Mot lan boc thieu tai khong phai ket qua, no la mot lan boc
    hong (da xay ra that o don vi 26/61, dong B). Boc lai voi seed con tang
    dan, KHONG noi dieu kien, va ghi so lan boc lai vao output de kiem duoc.
    Phan tang van chi theo bin N, dung nhu T0 §2.6 khoa ("giu nguyen histogram
    N cua A"); khong them phan tang theo tai, vi do la doi thiet ke.
    """
    for t in range(max_try):
        rng = np.random.default_rng(seed * 100 + t)
        pick = []
        for _, g in pool.groupby("bin"):
            k = int(round(f * len(g)))
            if k > 0:
                pick.append(g.iloc[rng.choice(len(g), size=min(k, len(g)),
                                              replace=False)])
        sel = pd.concat(pick)
        if (sel.load_pct == 35).any() and (sel.load_pct == 45).any():
            return sel, t
    raise RuntimeError(f"khong boc duoc mau con B hop le sau {max_try} lan (f={f:.4f})")


def score(tr, te, base_rec, rows, shuffle_rng=None):
    """Khop G-sel + moi doi thu tren `tr`, cham tren `te`. Ghi vao `rows`."""
    yte = te[TARGET].to_numpy(float)
    view = inference_view(te)
    for c in build_competitors():
        c.fit(tr, TARGET)
        rows.append(dict(base_rec, config=c.name, kind="counter",
                         rmse=rmse(yte, c.predict(view)),
                         fallback_frac=c.fallback_frac_, n_feat=0))
    gcols, sel = fit_gsel_cols(tr)
    m = RandomForestRegressor(n_estimators=200, max_depth=10,
                              random_state=SEED, n_jobs=-1)
    m.fit(tr[gcols].to_numpy(float), tr[TARGET].to_numpy(float))
    rows.append(dict(base_rec, config="G-sel", kind="model",
                     rmse=rmse(yte, m.predict(te[gcols].to_numpy(float))),
                     fallback_frac=np.nan, n_feat=len(gcols), sel_bases=sel))
    if shuffle_rng is not None:
        trs = tr.copy()
        trs[TARGET] = trs.groupby(["subject", "task_code"])[TARGET].transform(
            lambda x: shuffle_rng.permutation(x.to_numpy()))
        m2 = RandomForestRegressor(n_estimators=200, max_depth=10,
                                   random_state=SEED, n_jobs=-1)
        m2.fit(trs[gcols].to_numpy(float), trs[TARGET].to_numpy(float))
        rows.append(dict(base_rec, config="G-sel_shuf", kind="model_control",
                         rmse=rmse(yte, m2.predict(te[gcols].to_numpy(float))),
                         fallback_frac=np.nan, n_feat=len(gcols), sel_bases=sel))


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: da ton tai {OUT}")
    assert selftest(verbose=False)
    t0 = time.time()

    d, _, _ = load_rows()
    te_all = d[d.load_pct == TEST_LOAD]
    tr_all = d[d.load_pct.isin(TRAIN_LOADS)]
    tt = trial_table(tr_all)
    units = trial_table(te_all)
    assert len(units) == 61, f"{len(units)} trial test, khai truoc 61"

    # Tang co dinh, tinh MOT LAN tren toan bo 121 trial train -> moi seed dung
    # chung, nen "giu nguyen histogram N cua A" la cung mot histogram.
    edges = np.unique(np.quantile(tt.N, np.linspace(0, 1, N_BINS + 1)))
    tt["bin"] = np.clip(np.digitize(tt.N, edges[1:-1]), 0, len(edges) - 2)

    print("=== T7 / W2b — GHEP CAP N_total (bo ba A/B/C) ===")
    print(f"  trial train {len(tt)} | trial test {len(units)}"
          f" | bien tang N = {np.round(edges, 1).tolist()}")
    cal_txt = ", ".join(f"±{100*c:.0f}%" for c in CALIPERS)
    print(f"  caliper: {cal_txt} | chinh = ±{100*MAIN_CALIPER:.0f}%"
          f" | B: {N_SEEDS_B} seed | seed goc {SEED}")
    print(f"  DIEM YEU [T0 §2.5(4)]: hang test trung vi"
          f" IR {units[units.movement == 'IR'].n_rows.median():.0f}"
          f" | ER {units[units.movement == 'ER'].n_rows.median():.0f}"
          f" -> CHI doc o muc gop", flush=True)

    rows, done = [], set()
    if os.path.exists(CKPT):
        ck = pd.read_csv(CKPT, float_precision="round_trip")
        rows = ck.to_dict("records")
        done = set(zip(ck.subject_test, ck.task_code))
        print(f"  CHECKPOINT: doc lai {len(rows)} hang, {len(done)} don vi da xong",
              flush=True)

    rng_shuf = np.random.default_rng(SEED)
    for i, u in units.iterrows():
        if (int(u.subject), u.task_code) in done:
            print(f"    [{i+1:2d}/61] S{int(u.subject):<2d} {u.task_code}"
                  f" — bo qua (checkpoint)", flush=True)
            continue
        te = te_all[(te_all.subject == u.subject) & (te_all.task_code == u.task_code)]
        pool = tt[tt.subject != u.subject]
        base0 = dict(subject_test=int(u.subject), task_code=u.task_code,
                     movement=u.movement, N_test=int(u.N), n_test=len(te))

        # ---- C: caliper quanh N cua CHINH trial test nay
        n_rows_main = None
        for w in CALIPERS:
            lo, hi = (1 - w) * u.N, (1 + w) * u.N
            sel = pool[(pool.N >= lo) & (pool.N <= hi)]
            ok = bool((sel.load_pct == 35).any() and (sel.load_pct == 45).any())
            if not ok:
                rows.append(dict(base0, line="C", caliper=w, seed=-1,
                                 config="__invalid__", kind="skip", rmse=np.nan,
                                 fallback_frac=np.nan, n_feat=0, n_train=0,
                                 n_train_trials=len(sel)))
                continue
            trC = tr_all.merge(sel[["subject", "task_code"]], on=["subject", "task_code"])
            rec = dict(base0, line="C", caliper=w, seed=-1,
                       n_train=len(trC), n_train_trials=len(sel),
                       n_load35=int((sel.load_pct == 35).sum()),
                       n_load45=int((sel.load_pct == 45).sum()))
            score(trC, te, rec, rows,
                  shuffle_rng=rng_shuf if w == MAIN_CALIPER else None)
            if w == MAIN_CALIPER:
                n_rows_main = len(trC)

        # ---- B: lay mau con cua A ve dung co C(±20%), giu histogram N cua A
        if n_rows_main is not None:
            f = n_rows_main / pool.n_rows.sum()
            for j in range(N_SEEDS_B):
                sel, tries = draw_b(pool, f, SEED * 1000 + int(u.subject) * 10 + j)
                trB = tr_all.merge(sel[["subject", "task_code"]],
                                   on=["subject", "task_code"])
                rec = dict(base0, line="B", caliper=MAIN_CALIPER, seed=j,
                           n_train=len(trB), n_train_trials=len(sel), n_retry=tries,
                           n_load35=int((sel.load_pct == 35).sum()),
                           n_load45=int((sel.load_pct == 45).sum()))
                score(trB, te, rec, rows)
        pd.DataFrame(rows).to_csv(CKPT, index=False)
        print(f"    [{i+1:2d}/61] S{int(u.subject):<2d} {u.task_code} N={int(u.N):<3d}"
              f" C(±20%)={n_rows_main} hang  ({time.time()-t0:.0f}s)", flush=True)

    r = pd.DataFrame(rows)
    r["pipeline"] = PIPELINE + " + w2b_t7"
    r.to_csv(OUT, index=False)
    os.remove(CKPT)
    print(f"\n  da ghi: {OUT}  ({time.time()-t0:.0f}s)")
    print("  A lay lai tu wsd_w2a_t7_trials.csv; cham o wsd_t7_stats.py")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
