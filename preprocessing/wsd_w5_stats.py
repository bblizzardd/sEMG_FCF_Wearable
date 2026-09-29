# -*- coding: utf-8 -*-
"""
W5 — CHAM CHINH THUC ho H-RIR (chi doc)
========================================
Nguon: data/results/wsd_w5_t9_folds.csv (artifact dong bang cua T9).

Ho H-RIR, m = 2, Holm step-down TRONG HO [T0 §3]:
  R1 = MAE(count_k_load) - MAE(G-sel)   expected_sign = +1
  R2 = MAE(count_k)      - MAE(G-sel)   expected_sign = +1

MUC QUYET DINH [T0 §4.5]: R1 >= +0.25 rep VA CI 95% khong chua 0.
Muc nay la mot HIEU, nen no khong doi khi tap hang doi — khac voi cac muc
tuyet doi cua §4.5, von khai tren tap hang truoc phan doan [§9.13(4)].
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from stats_utils import holm_bonferroni                              # noqa: E402
from verdict import verdict, EXPECT_POSITIVE                         # noqa: E402

SRC = "data/results/wsd_w5_t9_folds.csv"
SEED, N_BOOT = 42, 10_000
LEVEL = 0.25                     # rep, T0 §4.5
ORDER = ["naive", "count_k", "count_time", "count_k_load", "count_k_load_mv",
         "count_extrap", "F0", "N1-A", "N1-B", "N1-B-z", "G-sel"]
NOTE = {"N1-A": "cau hinh CHINH da khai truoc [T0 §2.2]",
        "N1-B": "cau hinh sEMG tot nhat do duoc — KHONG phai cau hinh chinh"}


def boot_diff(a, b, n_boot=N_BOOT, seed=SEED):
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    m = d[idx].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    p = 2 * min((m <= 0).mean(), (m >= 0).mean())
    return float(d.mean()), float(lo), float(hi), float(min(max(p, 1 / n_boot), 1.0))


def main():
    assert os.path.exists(SRC), f"thieu {SRC}"
    r = pd.read_csv(SRC, float_precision="round_trip")
    piv = r.pivot_table(index="subject_test", columns="config", values="mae")

    # ----------------------------------------------- assert cau truc [T0 §7.1]
    assert len(piv) == 34, f"{len(piv)} fold, ky vong 34"
    nt = r.groupby("subject_test").n_test.nunique()
    assert (nt == 1).all(), "so hang test khac nhau trong cung fold -> vi pham §7.1"
    n_rows = int(r.n_test.groupby(r.subject_test).first().sum())
    missing = [c for c in ORDER if c not in piv.columns]
    assert not missing, f"thieu cau hinh: {missing}"

    print("=== W5 — RIR_clipped, MAE tinh bang REP, 34 fold LOSO ===")
    print(f"  nguon: {SRC} | {n_rows} hang cham")
    print(f"  pipeline: {r.pipeline.iloc[0]}")
    print(f"  cluster bootstrap theo subject {N_BOOT} lan | seed {SEED}")
    nf = r[r.config == "G-sel"].n_feat
    assert (nf == 36).all(), nf.unique()
    print(f"  G-sel: {int(nf.iloc[0])} cot (12 nhom x 3 thong ke), mRMR in-fold")

    # ---------------------------------------------------------- bang ba cot
    print("\n=== BANG BA COT — MAE(RIR_clipped), trung binh khong trong so ===")
    hdr = (f"  {'cau hinh':<16} {'loai':<9} {'MAE rep':>8} {'hon naive':>10}"
           f" {'control xao':>12} {'that-xao':>10} {'fallback max':>13}")
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    nv = piv["naive"]
    for name in ORDER:
        v = piv[name]
        kind = "bo dem" if name.startswith(("naive", "count")) else "mo hinh"
        gain = float(((nv - v) / nv * 100).mean())
        if name + "_shuf" in piv.columns:
            sh = float(piv[name + "_shuf"].mean())
            shtxt, dtxt = f"{sh:11.3f}", f"{sh - v.mean():+9.3f}"
        else:
            shtxt, dtxt = f"{'—':>11}", f"{'—':>10}"
        fb = r[r.config == name].fallback_frac
        fbt = f"{100*fb.max():11.2f}%" if fb.notna().any() else f"{'—':>12}"
        print(f"  {name:<16} {kind:<9} {v.mean():8.3f} {gain:9.2f}% {shtxt}"
              f" {dtxt} {fbt}")
    for k, t in NOTE.items():
        print(f"    [{k}] {t}")

    # ------------------------------------------- §9.2: do phu o cua count_k_load
    fb = 100 * r[r.config == "count_k_load"].fallback_frac
    print(f"\n  [§9.2 NGHIA VU] `count_k_load` lui ve naive:"
          f" trung vi {fb.median():.2f}%, max {fb.max():.2f}%,"
          f" min {fb.min():.2f}%")
    print("    Neu ti le nay cao thi mot R1 DUONG co the chi la artefact cua"
          " bang tra thua,")
    print("    khong phai bang chung sEMG mang thong tin.")

    # ------------------------------------------------------------ ho H-RIR
    specs = [("R1", "MAE(count_k_load) - MAE(G-sel)", "count_k_load",
              "sEMG hon bo dem biet tai", "-0.1 den +0.3 rep"),
             ("R2", "MAE(count_k) - MAE(G-sel)", "count_k",
              "sEMG hon bo dem chi biet k", "(khong khai dai o §4.5)")]
    st = {}
    for tag, claim, a, desc, pred in specs:
        st[tag] = boot_diff(piv[a].to_numpy(), piv["G-sel"].to_numpy()) + (claim, desc, pred)
    adj = holm_bonferroni({t: st[t][3] for t in st}, alpha=0.05).set_index("comparison")

    print("\n=== HO H-RIR (m=2, Holm step-down trong ho) ===")
    res = {}
    for tag in ("R1", "R2"):
        delta, lo, hi, p, claim, desc, pred = st[tag]
        pa = float(adj.loc[tag, "p_adjusted"])
        v = verdict(pa, delta, EXPECT_POSITIVE, alpha=0.05, claim=f"{tag}: {desc}")
        print(f"  {tag} = {claim}")
        print(f"     delta {delta:+.3f} rep  CI95 [{lo:+.3f}, {hi:+.3f}] rep"
              f"  p {p:.4g} -> Holm {pa:.4g}")
        print(f"     expected_sign +1 | du doan {pred}  ->  **{v.state}**")
        res[tag] = (delta, lo, hi, pa, v.state)

    # -------------------------------------------- MUC QUYET DINH [T0 §4.5]
    d1, lo1, hi1, _, _ = res["R1"]
    ci_excl = (lo1 > 0) or (hi1 < 0)
    passed = (d1 >= LEVEL) and ci_excl
    print(f"\n=== MUC QUYET DINH [T0 §4.5, KHOA] ===")
    print(f"  dieu kien: R1 >= +{LEVEL:.2f} rep VA CI khong chua 0")
    print(f"  do duoc  : R1 = {d1:+.3f} rep, CI [{lo1:+.3f}, {hi1:+.3f}]"
          f" -> {'CI khong chua 0' if ci_excl else 'CI CHUA 0'}")
    print(f"  ==> **{'VUOT MUC' if passed else 'KHONG VUOT MUC'}**")
    if passed:
        print("  Cap phep [§6.1]: duoc dua RIR len lam ket qua chinh cua bai.")
    else:
        print("  KHONG duoc dua RIR len lam ket qua chinh [§6.1 khong kich hoat].")
    print("  Nhac [§6.2 muc 2]: W5 KHONG lat duoc phan quyet W1/W2 o muc tong,")
    print("  va mot W5 vuot muc chi cho phat bieu HEP ve vung gan failure.")

    # ------------------------------ §9.7: bo dem manh nhat, in CANH R1
    dmv, lomv, himv, pmv = boot_diff(piv["count_k_load_mv"].to_numpy(),
                                     piv["G-sel"].to_numpy())
    print(f"\n=== [§9.7 NGHIA VU] BO DEM TOT NHAT, in CANH R1 ===")
    print(f"  MAE(count_k_load)    = {piv['count_k_load'].mean():.3f} rep"
          f"   <- moc cua R1")
    print(f"  MAE(count_k_load_mv) = {piv['count_k_load_mv'].mean():.3f} rep")
    print(f"  MAE(count_extrap)    = {piv['count_extrap'].mean():.3f} rep")
    print(f"  MAE(G-sel)           = {piv['G-sel'].mean():.3f} rep")
    print(f"  MAE(count_k_load_mv) - MAE(G-sel) = {dmv:+.3f} rep"
          f"  CI [{lomv:+.3f}, {himv:+.3f}]  p {pmv:.4g}")
    best_c = min(("count_k", "count_time", "count_k_load", "count_k_load_mv",
                  "count_extrap"), key=lambda c: piv[c].mean())
    best_m = min(("F0", "N1-A", "N1-B", "N1-B-z", "G-sel"),
                 key=lambda c: piv[c].mean())
    db, lob, hib, pb = boot_diff(piv[best_c].to_numpy(), piv[best_m].to_numpy())
    print(f"\n  doi thu manh nhat = {best_c} ({piv[best_c].mean():.3f} rep)"
          f" | sEMG tot nhat = {best_m} ({piv[best_m].mean():.3f} rep)")
    print(f"  hieu = {db:+.3f} rep  CI [{lob:+.3f}, {hib:+.3f}]  p {pb:.4g}"
          f"   (so sanh THU CAP, hau nghiem, khai ro)")
    if db < 0:
        print("  => sEMG tot nhat VAN THUA bo dem tot nhat o nhan RIR.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
