# -*- coding: utf-8 -*-
"""
W0 — CHAM CHINH THUC ho H-ANCHOR tren CA HAI NHANH (chi doc)
=============================================================
Nhanh chinh  : data/results/wsd_w1_t6_folds.csv   (artifact dong bang cua T6)
Nhanh do nhay: data/results/wsd_w0_sens_folds.csv (row_usable_v3_sens)

Ho H-ANCHOR, m = 2, Holm step-down TRONG HO, cham RIENG tung nhanh [T0 §3]:
  A1 = RMSE(N1-B) - RMSE(N1-A)   expected_sign = +1  (neo MVIC thang neo trong set)
  A2 = RMSE(F0)   - RMSE(N1-A)   expected_sign = +1  (neo hon dac trung tho)

Luat doc khi hai nhanh nguoc chieu: bang bon o, note channel_qc §6.2. Con so
chinh LUON la nhanh chinh; nhanh do nhay chi tra loi "ket luan co ben khong".
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from stats_utils import holm_bonferroni                            # noqa: E402
from verdict import verdict, EXPECT_POSITIVE                       # noqa: E402

MAIN = "data/results/wsd_w1_t6_folds.csv"
SENS = "data/results/wsd_w0_sens_folds.csv"
SEED, N_BOOT = 42, 10_000
ORDER = ["naive", "count_k", "count_time", "count_k_load", "count_k_load_mv",
         "count_extrap", "F0", "N1-A", "N1-B", "N1-B-z", "G-sel"]


def boot_diff(a, b, n_boot=N_BOOT, seed=SEED):
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    m = d[idx].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    p = 2 * min((m <= 0).mean(), (m >= 0).mean())
    return float(d.mean()), float(lo), float(hi), float(min(max(p, 1 / n_boot), 1.0))


def load(path, name):
    r = pd.read_csv(path, float_precision="round_trip")
    piv = r.pivot_table(index="subject_test", columns="config", values="rmse")
    assert len(piv) == 34, f"{name}: {len(piv)} fold, ky vong 34"
    nt = r.groupby("subject_test").n_test.nunique()
    assert (nt == 1).all(), f"{name}: so hang test khac nhau trong cung fold -> vi pham T0 §7.1"
    n_rows = int(r.n_test.groupby(r.subject_test).first().sum())
    return r, piv, n_rows


def table(piv, r, name, n_rows):
    print(f"\n--- BANG BA COT, nhanh {name}: {n_rows} hang cham, 34 fold ---")
    hdr = f"  {'cau hinh':<16} {'loai':<8} {'RMSE':>7} {'hon naive':>10} {'that-xao':>10}"
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    nv = piv["naive"]
    for c in ORDER:
        if c not in piv.columns:
            continue
        v = piv[c]
        kind = "bo dem" if c.startswith(("naive", "count")) else "mo hinh"
        gain = float(((nv - v) / nv * 100).mean())
        sh = (f"{100*(piv[c+'_shuf'].mean() - v.mean()):+9.2f}pp"
              if c + "_shuf" in piv.columns else f"{'—':>10}")
        print(f"  {c:<16} {kind:<8} {100*v.mean():6.2f}% {gain:9.2f}% {sh}")


def anchor_family(piv, name):
    specs = [("A1", "RMSE(N1-B) - RMSE(N1-A)", "N1-B", "N1-A",
              "neo MVIC thang neo trong set", "+0.5pp [-1.5, +2.5]"),
             ("A2", "RMSE(F0) - RMSE(N1-A)", "F0", "N1-A",
              "neo MVIC hon dac trung tho", "+1.5pp [-0.5, +4.0]")]
    st = {}
    for tag, claim, a, b, desc, pred in specs:
        st[tag] = boot_diff(piv[a].to_numpy(), piv[b].to_numpy()) + (claim, desc, pred)
    adj = holm_bonferroni({t: st[t][3] for t in st}, alpha=0.05).set_index("comparison")
    print(f"\n=== HO H-ANCHOR (m=2, Holm trong ho) — nhanh {name} ===")
    out = {}
    for tag in ("A1", "A2"):
        delta, lo, hi, p, claim, desc, pred = st[tag]
        pa = float(adj.loc[tag, "p_adjusted"])
        v = verdict(pa, delta, EXPECT_POSITIVE, alpha=0.05, claim=f"{tag}: {desc}")
        print(f"  {tag} = {claim}")
        print(f"     delta {100*delta:+.2f}pp  CI95 [{100*lo:+.2f}, {100*hi:+.2f}]pp"
              f"  p {p:.4g} -> Holm {pa:.4g}")
        print(f"     expected_sign +1 | du doan {pred}  ->  **{v.state}**")
        out[tag] = (delta, lo, hi, pa, v.state)
    return out


def four_cell(tag, main, sens):
    dm, _, _, _, sm = main[tag]
    ds, _, _, _, ss = sens[tag]
    pos_m, pos_s = dm > 0, ds > 0
    if sm == "INCONCLUSIVE" and ss == "INCONCLUSIVE":
        # Khong doc chieu cua mot hieu khong phan biet duoc voi 0: bang bon o
        # noi ve CHIEU cua ket luan, ma o day chua co ket luan nao [T0 §6.2(4)].
        print(f"  {tag} INCONCLUSIVE o CA HAI nhanh (chinh {100*dm:+.2f}pp,"
              f" do nhay {100*ds:+.2f}pp) -> khong doc chieu.")
        print("     'chua du bang chung', KHONG duoc viet la 'bang nhau'.")
        return
    if pos_m == pos_s:
        head = (f"{tag} CUNG CHIEU o ca hai nhanh ({'duong' if pos_m else 'am'};"
                f" chinh {sm}, do nhay {ss}) -> KET LUAN BEN truoc chat luong neo")
        extra = ("" if pos_m or tag != "A1" else
                 "     phat bieu duoc phep [note N1-A §5]: 'neo MVIC nhu do duoc o dataset\n"
                 "     nay qua nhieu de hon neo trong set'. CAM: 'neo ngoai set khong co tac dung'.")
    else:
        head = (f"{tag} NGUOC CHIEU giua hai nhanh (chinh {100*dm:+.2f}pp,"
                f" do nhay {100*ds:+.2f}pp) -> **KET LUAN KHONG BEN**")
        extra = ("     phat bieu bat buoc: 'ket luan khong ben truoc chat luong neo MVIC'.\n"
                 "     Con so chinh VAN la nhanh chinh; nhanh do nhay KHONG duoc nang len thay the.")
    print(f"  {head}")
    if extra:
        print(extra)


def main_fn():
    for p in (MAIN, SENS):
        assert os.path.exists(p), f"thieu {p}"
    rm, pm, nm = load(MAIN, "chinh")
    rs, ps, ns = load(SENS, "do nhay")

    print("=== W0 — CHAM CHINH THUC, HAI NHANH ===")
    print(f"  nhanh chinh  : {MAIN}  ({nm} hang cham)")
    print(f"  nhanh do nhay: {SENS}  ({ns} hang cham, bo 19 khoi neo nhieu)")
    print(f"  LOSO 34 fold | cluster bootstrap theo subject {N_BOOT} lan | seed {SEED}")
    print(f"  pipeline chinh   : {rm.pipeline.iloc[0]}")
    print(f"  pipeline do nhay : {rs.pipeline.iloc[0]}")
    assert set(("F0", "N1-A", "N1-B")) <= set(pm.columns) & set(ps.columns)

    table(pm, rm, "chinh", nm)
    table(ps, rs, "do nhay", ns)

    main_res = anchor_family(pm, "CHINH (con so chinh thuc)")
    sens_res = anchor_family(ps, "DO NHAY (chi tra loi 'co ben khong')")

    print("\n=== LUAT BON O [note channel_qc §6.2] ===")
    four_cell("A1", main_res, sens_res)
    four_cell("A2", main_res, sens_res)

    print("\n=== CHAN DOAN DI KEM: C1 co ben khong (pham vi mat na do nhay gom ca W1) ===")
    for nm_, piv in (("chinh", pm), ("do nhay", ps)):
        if "G-sel" in piv.columns and "count_k_load" in piv.columns:
            d, lo, hi, p = boot_diff(piv["count_k_load"].to_numpy(), piv["G-sel"].to_numpy())
            d3, lo3, hi3, _ = boot_diff(piv["G-sel_shuf"].to_numpy(), piv["G-sel"].to_numpy())
            print(f"  {nm_:<8} C1 = {100*d:+.2f}pp CI [{100*lo:+.2f}, {100*hi:+.2f}]pp"
                  f" p {p:.4g}   | C3 = {100*d3:+.2f}pp CI [{100*lo3:+.2f}, {100*hi3:+.2f}]pp")
    print("  (bang nay KHONG thay the §9.9; no chi tra loi cau 'ket luan co ben khong')")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main_fn()
