# -*- coding: utf-8 -*-
"""
T5 — MÔ PHỎNG CHỈ NHÃN (WSD4FEDSRM)
====================================
Chạy trên phân bố N thật. **KHÔNG ĐỤNG sEMG.** [kế hoạch §T5]

Đây là lần đầu thấy đối thủ mạnh cỡ nào. T5 **không cấp phép đổi bất cứ thứ gì
ở phía sEMG** — nó chỉ là mẫu số phụ. Mọi cấu hình sEMG giữ nguyên như đã khoá.

KHÔNG CHẤM PHÁN QUYẾT Ở ĐÂY. C1 và C2 thuộc họ H-COUNT-W, được chấm ở W1 (T6)
qua `verdict()` với `expected_sign`. T5 chỉ in số và khoảng tin, không kết luận.

PHÉP ĐO CỐ Ý KHÔNG CHẠY
-----------------------
Phân bố `time_bin − (k−1)` **cắt theo bin FCF** là đúng đại lượng T2b(b) muốn
đo. T2b đang INCONCLUSIVE theo thiết kế [T0 §8.3] nên không mở lại ở đây. Script
chỉ in phân bố **tổng** của đại lượng đó, đủ để nói hai biến lệch nhau bao
nhiêu mà không liên hệ nó với nhãn.

Output: data/results/wsd_t5_label_sim.csv  (KHÔNG ghi đè)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_row_mask, ROW_USABLE_GT2_N          # noqa: E402
from wsd_competitors import (build_competitors, loso_folds, inference_view,  # noqa: E402
                             selftest, CADENCE_S, PIPELINE)

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_t5_label_sim.csv"
META = ["subject", "task_code", "muscle", "rep_idx", "rep_start_s", "load_pct",
        "load_N", "movement", "group", "task_position", "N_total",
        "FCF", "RIR", "RIR_clipped", "gt2_scored"]
SEED = 42
N_BOOT = 10_000
ORDER = ["naive", "count_k", "count_time", "count_k_load",
         "count_k_load_mv", "count_extrap"]


def rmse(y, p):
    return float(np.sqrt(np.mean((y - p) ** 2)))


def mae(y, p):
    return float(np.mean(np.abs(y - p)))


def cluster_boot_ci(per_subject, n_boot=N_BOOT, seed=SEED):
    """Cluster bootstrap theo subject trên các giá trị per-fold [T0 §2.3]."""
    v = np.asarray(per_subject, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), size=(n_boot, len(v)))
    m = v[idx].mean(axis=1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")
    assert selftest(verbose=False)

    d = pd.read_csv(FEAT, float_precision="round_trip", usecols=META)
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N
    print("=== T5 — MÔ PHỎNG CHỈ NHÃN ===")
    print(f"  hàng chấm {len(d)} | trial {d.groupby(['subject','task_code']).ngroups}"
          f" | cơ {d.muscle.nunique()} | subject {d.subject.nunique()}"
          f" | LOSO 34 fold | seed {SEED} | boot {N_BOOT}")
    print(f"  pipeline: {PIPELINE}")
    print(f"  phân bố N_total qua trial: trung vị {d.groupby(['subject','task_code']).N_total.first().median():.0f}"
          f" | dải [{d.N_total.min()}, {d.N_total.max()}]")

    rows, nhat = [], []
    for s, tr, te in loso_folds(d):
        view = inference_view(te)
        for lab, metric, mname in (("FCF", rmse, "RMSE"),
                                   ("RIR", mae, "MAE"),
                                   ("RIR_clipped", mae, "MAE")):
            y = te[lab].to_numpy(dtype=float)
            for c in build_competitors():
                c.fit(tr, lab)
                p = c.predict(view)
                rows.append(dict(subject_test=s, label=lab, metric=mname,
                                 competitor=c.name, value=metric(y, p),
                                 fallback_frac=c.fallback_frac_,
                                 n_test=len(te), n_train=len(tr)))
        # sai số ngoại suy của count_extrap — đại lượng thay cho "thiếu ô"
        ce = [c for c in build_competitors() if c.name == "count_extrap"][0]
        ce.fit(tr, "FCF")
        n_hat = ce._n_hat(view)
        tt = te.drop_duplicates(subset=["subject", "task_code"]).index
        pos = te.index.get_indexer(tt)
        for j, i in zip(pos, tt):
            nhat.append(dict(subject_test=s, task_code=te.loc[i, "task_code"],
                             movement=te.loc[i, "movement"],
                             load_pct=int(te.loc[i, "load_pct"]),
                             N_true=int(te.loc[i, "N_total"]),
                             N_hat=float(n_hat[j])))

    r = pd.DataFrame(rows)
    r.to_csv(OUT, index=False)
    nh = pd.DataFrame(nhat)
    nh["rel_err"] = (nh.N_hat - nh.N_true) / nh.N_true

    # ---------------------------------------------------------------- bảng 1
    print("\n=== BẢNG 1 — FCF, RMSE trung bình không trọng số qua 34 fold ===")
    print("  (chưa phán quyết: C1/C2 được chấm ở W1 qua verdict())")
    base = r[(r.label == "FCF")]
    nv = base[base.competitor == "naive"].set_index("subject_test").value
    hdr = f"  {'đối thủ':<16} {'RMSE':>7} {'CI 95%':>18} {'hơn naive':>10} {'CI':>16} {'fallback %':>12}"
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))
    for name in ORDER:
        g = base[base.competitor == name].set_index("subject_test")
        v = g.value.reindex(nv.index)
        lo, hi = cluster_boot_ci(v.to_numpy())
        gain = (nv - v) / nv * 100.0
        glo, ghi = cluster_boot_ci(gain.to_numpy())
        fb = g.fallback_frac.reindex(nv.index) * 100
        print(f"  {name:<16} {100*v.mean():6.2f}% [{100*lo:5.2f}, {100*hi:5.2f}]%"
              f" {gain.mean():8.2f}% [{glo:5.2f}, {ghi:5.2f}]%"
              f"   tv {fb.median():4.2f} max {fb.max():5.2f}")
    print(f"  naive giải tích trên cùng tập hàng = {100*d.FCF.std():.2f}%"
          f" | naive theo fold, dải [{100*nv.min():.2f}%, {100*nv.max():.2f}%]")

    # ---------------------------------------------------------------- bảng 2
    print("\n=== BẢNG 2 — RIR (MAE, rep) và RIR_clipped (MAE, rep) ===")
    for lab in ("RIR", "RIR_clipped"):
        b = r[r.label == lab]
        nvl = b[b.competitor == "naive"].set_index("subject_test").value
        print(f"  -- {lab} --")
        for name in ORDER:
            g = b[b.competitor == name].set_index("subject_test").value.reindex(nvl.index)
            lo, hi = cluster_boot_ci(g.to_numpy())
            print(f"     {name:<16} {g.mean():6.3f} rep  [{lo:5.3f}, {hi:5.3f}]"
                  f"   hơn naive {(nvl.mean()-g.mean()):+6.3f} rep")

    # ---------------------------------------------------------------- bảng 3
    print("\n=== BẢNG 3 — SAI SỐ NGOẠI SUY của count_extrap (thay cho 'thiếu ô') ===")
    print("  N̂ so với N_total thật của trial test. CHẾ ĐỘ NỘI SUY: mọi mức tải")
    print("  của test đều có trong train (LOSO thường). W2 sẽ là NGOẠI SUY ngoài dải.")
    t = nh.groupby(["movement", "load_pct"]).agg(
        n_trial=("N_true", "size"), N_true_median=("N_true", "median"),
        N_hat_median=("N_hat", "median"),
        rel_err_median=("rel_err", "median"),
        rel_err_p90_abs=("rel_err", lambda x: np.percentile(np.abs(x), 90)))
    t[["rel_err_median", "rel_err_p90_abs"]] *= 100
    print(t.round(3).to_string())
    print(f"  |sai số tương đối| toàn bộ: trung vị {100*nh.rel_err.abs().median():.1f}%"
          f" | p90 {100*np.percentile(nh.rel_err.abs(),90):.1f}%"
          f" | max {100*nh.rel_err.abs().max():.1f}%")
    ff = nh.groupby("subject_test").rel_err.apply(lambda x: np.abs(x).median()) * 100
    print(f"  theo fold, |sai số| trung vị: min {ff.min():.1f}% | trung vị {ff.median():.1f}%"
          f" | max {ff.max():.1f}% (fold S{int(ff.idxmax())})")

    # ---------------------------------------------------------------- bảng 4
    print("\n=== BẢNG 4 — ĐỘ LỆCH count_time so với count_k: time_bin − (k−1) ===")
    print("  CỐ Ý KHÔNG cắt theo bin FCF: đó là T2b(b), đang INCONCLUSIVE [T0 §8.3].")
    dd = np.floor(d.rep_start_s / CADENCE_S).astype(int) - (d.rep_idx - 1)
    print(f"  % hàng lệch 0 bin : {100*(dd == 0).mean():.2f}%")
    print(f"  phân vị: p1 {np.percentile(dd,1):.0f} | p25 {np.percentile(dd,25):.0f}"
          f" | p50 {np.percentile(dd,50):.0f} | p75 {np.percentile(dd,75):.0f}"
          f" | p99 {np.percentile(dd,99):.0f} | dải [{dd.min()}, {dd.max()}]")
    print(f"  => hai biến KHÔNG đồng nhất: chỉ {100*(dd==0).mean():.1f}% hàng có time_bin = k−1.")

    print(f"\n  đã ghi: {OUT}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
