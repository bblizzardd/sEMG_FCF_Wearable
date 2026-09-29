# -*- coding: utf-8 -*-
"""
T6 — W1: sEMG CÓ HƠN MỘT BỘ ĐẾM BIẾT TẢI KHÔNG (WSD4FEDSRM)
============================================================
LOSO 34 fold, RF(200, depth 10, seed 42), mRMR **in-fold**, lọc IQR per-muscle
— giữ nguyên để so được với Zenodo [T0 §2.3, kế hoạch §T6].

BẢNG BA CỘT [quy ước đã chốt]: naive · bộ đếm · mô hình, kèm RMSE tuyệt đối và
cột pipeline. Mọi cấu hình sEMG có **control nhãn xáo** đi kèm.

HỌ GIẢ THUYẾT H-COUNT-W, m = 3, Holm step-down trong họ [T0 §3]:
  C1 = RMSE(count_k_load) − RMSE(G-sel)      expected_sign = −1 (bộ đếm thắng)
  C2 = RMSE(count_k)      − RMSE(count_time) khoảng tương đương ±0.5pp
  C3 = RMSE(naive)        − RMSE(G-sel)      expected_sign = +1

QUYẾT ĐỊNH MỚI
--------------
**D12 — control nhãn xáo: xáo TRONG TRIAL, chỉ ở TẬP TRAIN.** Nhãn test giữ
nguyên. Xáo trong trial (không xáo toàn cục) giữ nguyên phân bố FCF của từng
trial nên phá đúng liên kết đặc trưng↔nhãn mà không phá cấu trúc khác. Seed 42.
Control này chứng minh **không rò rỉ vị trí**; nó **không** chứng minh sEMG hơn
được một bộ đếm — đó là hai câu hỏi khác nhau, và C1 mới trả lời câu thứ hai.

**D13 — `G-sel` chọn 12 NHÓM trong fold trên không gian N1-A.** 54 cột = 18
nhóm × 3 thống kê (max/min/mean). mRMR chọn 12 nhóm trên tập train của fold,
lấy cả 3 thống kê của nhóm được chọn → 36 cột. N1-A là cấu hình chính [T0 §2.2].

**D14 — lọc IQR đổi TẬP HÀNG, nên naive phải tính lại.** Lọc theo `N_total`
per-muscle, `min_reps=10`, hàng rào Tukey 1.5·IQR — đúng hàm đã dùng trên
Zenodo, chỉ đổi khoá trial từ `trial` sang `task_code`. Lọc áp **như nhau cho
mọi cấu hình** kể cả bộ đếm, nên §7.1 được giữ.

KHÔNG có gì ở T5 cấp phép đổi cấu hình sEMG. Không đổi.

Output: data/results/wsd_w1_t6_folds.csv  (KHÔNG ghi đè)
"""
import os
import re
import sys
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_row_mask, ROW_USABLE_GT2_N            # noqa: E402
from wsd_features_v3 import ALL54                                  # noqa: E402
from wsd_competitors import (build_competitors, loso_folds, inference_view,  # noqa: E402
                             selftest, CADENCE_S, PIPELINE)
from feature_selection import select_mrmr                          # noqa: E402
from stats_utils import holm_bonferroni                            # noqa: E402
from verdict import verdict, EXPECT_POSITIVE, EXPECT_NEGATIVE      # noqa: E402

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_w1_t6_folds.csv"
SEED = 42
N_BOOT = 10_000
K_GROUPS = 12
MIN_REPS = 10
TARGET = "FCF"
EQUIV_PP = 0.5          # khoảng tương đương của C2 [T0 §4.1]

META = ["subject", "task_code", "muscle", "rep_idx", "rep_start_s", "load_pct",
        "load_N", "movement", "group", "task_position", "N_total",
        "FCF", "RIR", "RIR_clipped", "gt2_scored"]
GROUPS = sorted({re.sub(r"_(max|min|mean)$", "", c) for c in ALL54})
assert len(GROUPS) == 18


def cols_for(space):
    if space == "F0":
        return list(ALL54)
    return [c + space for c in ALL54]


def group_cols(bases, space):
    out = []
    for b in bases:
        for st in ("max", "min", "mean"):
            c = f"{b}_{st}" + ("" if space == "F0" else space)
            out.append(c)
    return out


def iqr_filter(df, min_reps=MIN_REPS):
    """D14 — IQR Tukey per-muscle trên N_total, khoá trial = (subject, task_code)."""
    tn = df.groupby(["subject", "task_code"])[["N_total", "muscle"]].first().reset_index()
    keep = set()
    fences = {}
    for mus, g in df.groupby("muscle"):
        t = g.groupby(["subject", "task_code"]).N_total.first()
        q1, q3 = t.quantile(.25), t.quantile(.75)
        lo, hi = max(min_reps, q1 - 1.5 * (q3 - q1)), q3 + 1.5 * (q3 - q1)
        fences[mus] = (lo, hi)
        for (s, tc), n in t.items():
            if lo <= n <= hi:
                keep.add((s, tc, mus))
    m = np.array([(s, tc, mu) in keep for s, tc, mu
                  in zip(df.subject, df.task_code, df.muscle)])
    return df[m].copy(), fences, len(tn)


def rmse(y, p):
    return float(np.sqrt(np.mean((np.asarray(y) - np.asarray(p)) ** 2)))


def boot_diff(a, b, n_boot=N_BOOT, seed=SEED):
    """Cluster bootstrap theo subject của hiệu hai vector per-fold. Trả CI và p hai phía."""
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    m = d[idx].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    p = 2 * min((m <= 0).mean(), (m >= 0).mean())
    return float(d.mean()), float(lo), float(hi), float(min(max(p, 1 / n_boot), 1.0))


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")
    assert selftest(verbose=False)
    t0 = time.time()

    use = META + list(ALL54) + [c + s for c in ALL54 for s in ("_lnA", "_lnB", "_N1")]
    d = pd.read_csv(FEAT, float_precision="round_trip", usecols=lambda c: c in set(use))
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N
    n_before = len(d)
    d, fences, n_trials = iqr_filter(d)
    print("=== T6 — W1 ===")
    print(f"  tập chấm trước lọc IQR: {n_before} hàng | sau lọc: {len(d)} hàng"
          f" ({100*len(d)/n_before:.2f}%)")
    print(f"  trial còn lại: {d.groupby(['subject','task_code']).ngroups} / {n_trials}"
          f" | subject {d.subject.nunique()} | cơ {d.muscle.nunique()}")
    fl = list(fences.values())[0]
    print(f"  hàng rào N_total (như nhau ở cả 6 cơ vì N lấy từ gyro chung):"
          f" [{fl[0]:.1f}, {fl[1]:.1f}]")
    print(f"  naive giải tích trên tập MỚI = {100*d[TARGET].std():.2f}%"
          f"  (trước lọc {25.48:.2f}%)  [D14]")
    print(f"  LOSO {d.subject.nunique()} fold | RF(200, depth 10, seed {SEED})"
          f" | mRMR in-fold {K_GROUPS} nhóm | boot {N_BOOT}")
    print(f"  pipeline: {PIPELINE} + w1_t6")

    spaces = {"F0": "F0", "N1-A": "_lnA", "N1-B": "_lnB", "N1-B-z": "_N1"}
    rows = []
    rng_master = np.random.default_rng(SEED)
    for s, tr, te in loso_folds(d):
        yte = te[TARGET].to_numpy(float)
        view = inference_view(te)

        for c in build_competitors():                       # đối thủ
            c.fit(tr, TARGET)
            rows.append(dict(subject_test=s, config=c.name, kind="counter",
                             rmse=rmse(yte, c.predict(view)),
                             fallback_frac=c.fallback_frac_, n_feat=0,
                             n_train=len(tr), n_test=len(te)))

        # nhãn xáo trong trial, chỉ ở train [D12]
        tr_sh = tr.copy()
        y_sh = tr_sh.groupby(["subject", "task_code"])[TARGET].transform(
            lambda x: rng_master.permutation(x.to_numpy()))
        tr_sh[TARGET] = y_sh

        for name, suf in spaces.items():                    # cấu hình sEMG
            cols = cols_for(suf)
            for tag, trd in (("", tr), ("_shuf", tr_sh)):
                m = RandomForestRegressor(n_estimators=200, max_depth=10,
                                          random_state=SEED, n_jobs=-1)
                m.fit(trd[cols].to_numpy(float), trd[TARGET].to_numpy(float))
                rows.append(dict(subject_test=s, config=name + tag,
                                 kind="model_control" if tag else "model",
                                 rmse=rmse(yte, m.predict(te[cols].to_numpy(float))),
                                 fallback_frac=np.nan, n_feat=len(cols),
                                 n_train=len(trd), n_test=len(te)))

        # G-sel: mRMR 12 nhóm in-fold trên N1-A [D13]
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
        print(f"    fold S{s:<2d} xong  ({time.time()-t0:.0f}s)")

    r = pd.DataFrame(rows)
    r["pipeline"] = PIPELINE + " + w1_t6"
    r.to_csv(OUT, index=False)

    # ---------------------------------------------------------------- bảng
    piv = r.pivot_table(index="subject_test", columns="config", values="rmse")
    ORDER = ["naive", "count_k", "count_time", "count_k_load", "count_k_load_mv",
             "count_extrap", "F0", "N1-A", "N1-B", "N1-B-z", "G-sel"]
    print("\n=== BẢNG BA CỘT — FCF, RMSE trung bình không trọng số qua 34 fold ===")
    hdr = f"  {'cấu hình':<16} {'loại':<9} {'RMSE':>7} {'hơn naive':>10} {'control xáo':>12} {'thật−xáo':>9} {'fallback max':>13}"
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))
    nv = piv["naive"]
    for name in ORDER:
        v = piv[name]
        kind = "bộ đếm" if name.startswith(("naive", "count")) else "mô hình"
        gain = float(((nv - v) / nv * 100).mean())
        if name + "_shuf" in piv.columns:
            sh = float(piv[name + "_shuf"].mean())
            shtxt, dtxt = f"{100*sh:10.2f}%", f"{100*(sh - v.mean()):+8.2f}pp"
        else:
            shtxt, dtxt = f"{'—':>11}", f"{'—':>9}"
        fb = r[r.config == name].fallback_frac
        fbt = f"{100*fb.max():11.2f}%" if fb.notna().any() else f"{'—':>12}"
        print(f"  {name:<16} {kind:<9} {100*v.mean():6.2f}% {gain:9.2f}% {shtxt} {dtxt} {fbt}")

    # ---------------------------------------------------------------- họ H-COUNT-W
    print("\n=== HỌ H-COUNT-W (m=3, Holm step-down trong họ) ===")
    tests = [
        ("C1", "RMSE(count_k_load) − RMSE(G-sel)", piv["count_k_load"], piv["G-sel"],
         EXPECT_NEGATIVE, "bộ đếm biết tải thắng sEMG (K1)"),
        ("C3", "RMSE(naive) − RMSE(G-sel)", piv["naive"], piv["G-sel"],
         EXPECT_POSITIVE, "sEMG hơn naive"),
    ]
    res = []
    for tag, claim, a, b, sign, desc in tests:
        delta, lo, hi, p = boot_diff(a.to_numpy(), b.to_numpy())
        res.append((tag, claim, delta, lo, hi, p, sign, desc))
    d2, lo2, hi2, p2 = boot_diff(piv["count_k"].to_numpy(), piv["count_time"].to_numpy())

    pvals = [x[5] for x in res] + [p2]
    rej, adj = holm_bonferroni(pvals, alpha=0.05)
    for i, (tag, claim, delta, lo, hi, p, sign, desc) in enumerate(res):
        v = verdict(adj[i], delta, sign, alpha=0.05, claim=f"{tag}: {desc}")
        print(f"  {tag} = {claim}")
        print(f"     delta {100*delta:+.2f}pp  CI [{100*lo:+.2f}, {100*hi:+.2f}]pp"
              f"  p {p:.4g} -> Holm {adj[i]:.4g}   {v.state}")
    print(f"  C2 = RMSE(count_k) − RMSE(count_time)")
    print(f"     delta {100*d2:+.2f}pp  CI [{100*lo2:+.2f}, {100*hi2:+.2f}]pp"
          f"  p {p2:.4g} -> Holm {adj[2]:.4g}")
    inside = abs(100 * d2) < EQUIV_PP and abs(100 * lo2) < EQUIV_PP and abs(100 * hi2) < EQUIV_PP
    fb_k = 100 * r[r.config == "count_k"].fallback_frac
    fb_t = 100 * r[r.config == "count_time"].fallback_frac
    print(f"     khoảng tương đương ±{EQUIV_PP}pp -> "
          f"{'TRONG khoảng' if inside else 'NGOÀI khoảng'}")
    print(f"     fallback count_k tv {fb_k.median():.2f}% max {fb_k.max():.2f}%"
          f" | count_time tv {fb_t.median():.2f}% max {fb_t.max():.2f}%   [§9.8(1)]")
    if not inside:
        print("     PHÁT BIỂU BẮT BUỘC: chưa loại trừ được chênh lệch độ phủ ô tra.")

    # ---------------------------------------------------------------- đối thủ mạnh nhất
    print("\n=== §9.8(3) — SO VỚI BỘ ĐẾM MẠNH NHẤT (so sánh thứ cấp, khai rõ) ===")
    dmv, lomv, himv, pmv = boot_diff(piv["count_k_load_mv"].to_numpy(), piv["G-sel"].to_numpy())
    print(f"  RMSE(count_k_load_mv) − RMSE(G-sel) = {100*dmv:+.2f}pp"
          f"  CI [{100*lomv:+.2f}, {100*himv:+.2f}]pp  p {pmv:.4g}")
    if dmv < 0:
        print("  => G-sel THUA bộ đếm mạnh nhất. Theo §9.8(3): ở tác vụ này thiết bị sEMG")
        print("     không có lý do tồn tại — bộ đếm biết tải và động tác chạy trên IMU.")

    print(f"\n  đã ghi: {OUT}  ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
