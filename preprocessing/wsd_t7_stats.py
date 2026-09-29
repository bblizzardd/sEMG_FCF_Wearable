# -*- coding: utf-8 -*-
"""
T7 — CHAM W2a + W2b tu hai artifact dong bang (chi doc)
========================================================
  data/results/wsd_w2a_t7_trials.csv   (dong A + moi cau hinh sEMG)
  data/results/wsd_w2b_t7_trials.csv   (dong B: 20 seed | dong C: 3 caliper)

HO H-LOAD, m = 5, Holm step-down TRONG HO [T0 §3 mo rong o §9.10(6)]:
  L1  = RMSE(count_k_load)  - RMSE(G-sel)        +1   (da khoa; chieu BI EP)
  L1' = RMSE(count_extrap)  - RMSE(G-sel)        +1   (doi thu KHONG suy bien)
  L1" = RMSE(count_k)       - RMSE(G-sel)        +1   (doi thu re nhat van song)
  L2  = adv(C) - adv(B)   thu hep phan bo N      -1
  L3  = adv(B) - adv(A)   co tap train           -1

Don vi = MOT TRIAL TEST (61). Cluster bootstrap theo SUBJECT (34 cum): lay mau
subject roi lay TAT CA trial cua subject do, vi hai trial cua cung mot nguoi
khong doc lap. CAM quy tac "thang o x/y fold" [T0 §2.5 muc 4].
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from stats_utils import holm_bonferroni                                  # noqa: E402
from verdict import verdict, EXPECT_POSITIVE, EXPECT_NEGATIVE            # noqa: E402

W2A = "data/results/wsd_w2a_t7_trials.csv"
W2B = "data/results/wsd_w2b_t7_trials.csv"
SEED, N_BOOT, MAIN_CAL = 42, 10_000, 0.20
COUNTERS = ["naive", "count_k", "count_time", "count_k_load",
            "count_k_load_mv", "count_extrap"]
MODELS = ["F0", "N1-A", "N1-B", "N1-B-z", "G-sel"]
# so lieu §9.9 (W1, khong bo tai) de dat canh -- MO TA, khong phai phep kiem
W1 = {"naive": 24.80, "count_k": 15.50, "count_time": 14.92, "count_k_load": 15.06,
      "count_k_load_mv": 12.67, "count_extrap": 13.90, "F0": 22.99, "N1-A": 23.32,
      "N1-B": 20.62, "N1-B-z": 21.43, "G-sel": 23.32}


def cluster_boot(vals, subj, n_boot=N_BOOT, seed=SEED):
    """Bootstrap theo cum subject tren vector gia tri per-trial."""
    v = np.asarray(vals, float)
    s = np.asarray(subj)
    groups = [np.where(s == u)[0] for u in np.unique(s)]
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(groups), size=(n_boot, len(groups)))
    means = np.empty(n_boot)
    for i in range(n_boot):
        idx = np.concatenate([groups[j] for j in pick[i]])
        means[i] = v[idx].mean()
    lo, hi = np.percentile(means, [2.5, 97.5])
    p = 2 * min((means <= 0).mean(), (means >= 0).mean())
    return float(v.mean()), float(lo), float(hi), float(min(max(p, 1 / n_boot), 1.0))


def pivot(df, index=("subject_test", "task_code")):
    return df.pivot_table(index=list(index), columns="config", values="rmse")


def key_subj(piv):
    return piv.index.get_level_values("subject_test").to_numpy()


def three_col(piv, title, movement=None, mv_map=None):
    sub = piv if movement is None else piv[mv_map == movement]
    s = key_subj(sub)
    print(f"\n--- {title} ---   {len(sub)} trial test")
    hdr = (f"  {'cau hinh':<16} {'loai':<8} {'RMSE':>7} {'CI95':>18}"
           f" {'hon naive':>10} {'W1 (§9.9)':>10} {'doi':>8}")
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    nv = sub["naive"].to_numpy()
    for c in COUNTERS + MODELS + ["G-sel_shuf"]:
        if c not in sub.columns:
            continue
        v = sub[c].to_numpy()
        m, lo, hi, _ = cluster_boot(v, s)
        gain = float(np.mean((nv - v) / nv * 100))
        w1 = W1.get(c)
        w1t = f"{w1:9.2f}%" if w1 else f"{'—':>10}"
        dt = f"{100*m - w1:+7.2f}pp" if w1 else f"{'—':>8}"
        kind = "bo dem" if c.startswith(("naive", "count")) else "mo hinh"
        print(f"  {c:<16} {kind:<8} {100*m:6.2f}% [{100*lo:6.2f}, {100*hi:6.2f}]%"
              f" {gain:9.2f}% {w1t} {dt}")


def diff(piv, a, b):
    s = key_subj(piv)
    return cluster_boot(piv[a].to_numpy() - piv[b].to_numpy(), s)


def adv_vec(piv, ref):
    return piv[ref].to_numpy() - piv["G-sel"].to_numpy()


def main():
    for p in (W2A, W2B):
        assert os.path.exists(p), f"thieu {p}"
    a = pd.read_csv(W2A, float_precision="round_trip")
    b = pd.read_csv(W2B, float_precision="round_trip")
    b = b[b.config != "__invalid__"]

    pa = pivot(a)
    assert len(pa) == 61, f"{len(pa)} trial test trong W2a, ky vong 61"
    mv = a.groupby(["subject_test", "task_code"]).movement.first().reindex(pa.index).to_numpy()
    ntest = a.groupby(["subject_test", "task_code"]).n_test.first().reindex(pa.index)

    print("=== T7 — W2a / W2b ===")
    print(f"  don vi: {len(pa)} trial test (IR {int((mv=='IR').sum())}"
          f" | ER {int((mv=='ER').sum())}) | hang cham {int(ntest.sum())}")
    print(f"  subject lam cum bootstrap: {len(np.unique(key_subj(pa)))}"
          f" | boot {N_BOOT} | seed {SEED}")
    print(f"  train: {int(a.n_train.iloc[0])}-{int(a.n_train.max())} hang, tai 35/45%"
          f" | pipeline {a.pipeline.iloc[0]}")

    three_col(pa, "W2a — BANG BA COT, bo tai (train 35/45%, test 55%)")
    three_col(pa, "W2a — chi IR", "IR", mv)
    three_col(pa, "W2a — chi ER", "ER", mv)

    # ---------------------------------------------------------- N^ ngoai suy
    if "n_hat" in a.columns:
        nh = a[a.config == "G-sel"][["subject_test", "task_code", "N_test", "n_hat", "movement"]].dropna()
        nh["rel"] = (nh.n_hat - nh.N_test).abs() / nh.N_test
        print(f"\n--- SAI SO NGOAI SUY cua count_extrap (che do NGOAI SUY) ---")
        print(f"  |N^-N|/N: trung vi {100*nh.rel.median():.1f}% | p90"
              f" {100*np.percentile(nh.rel,90):.1f}% | max {100*nh.rel.max():.1f}%")
        print(f"  moc NOI SUY o §9.7: trung vi 19.5% | p90 55.6%")
        print("  " + nh.groupby("movement").rel.median().mul(100).round(1).to_string().replace("\n", "\n  "))

    # ---------------------------------------------------------- dong B va C
    bB = b[(b.line == "B") & (b.caliper == MAIN_CAL)]
    pB_seed = bB.pivot_table(index=["subject_test", "task_code", "seed"],
                             columns="config", values="rmse")
    pB = pB_seed.groupby(level=[0, 1]).mean()
    spread = pB_seed.groupby(level=[0, 1]).std().mean() * 100
    pC = pivot(b[(b.line == "C") & (b.caliper == MAIN_CAL)])
    common = pa.index.intersection(pB.index).intersection(pC.index)
    print(f"\n--- BO BA A/B/C (caliper ±{100*MAIN_CAL:.0f}%) ---   {len(common)} trial chung")
    print(f"  hang train trung vi: A {a[a.config=='G-sel'].n_train.median():.0f}"
          f" | B {bB[bB.config=='G-sel'].n_train.median():.0f}"
          f" | C {b[(b.line=='C')&(b.caliper==MAIN_CAL)&(b.config=='G-sel')].n_train.median():.0f}")
    print(f"  do tan 20 seed cua B (SD trung binh qua trial): G-sel {spread.get('G-sel', np.nan):.2f}pp"
          f" | naive {spread.get('naive', np.nan):.2f}pp")
    A, Bp, C = pa.loc[common], pB.loc[common], pC.loc[common]
    s_common = A.index.get_level_values("subject_test").to_numpy()

    hdr = f"  {'dong':<5} {'naive':>8} {'count_k':>9} {'count_extrap':>13} {'count_k_load':>13} {'G-sel':>8} {'G-sel_shuf':>11}"
    print("\n  RMSE tho tung dong (khong giau so nao):")
    print(hdr + "\n  " + "-" * (len(hdr) - 2))
    for nm, P in (("A", A), ("B", Bp), ("C", C)):
        cells = []
        for c in ("naive", "count_k", "count_extrap", "count_k_load", "G-sel", "G-sel_shuf"):
            cells.append(f"{100*P[c].mean():.2f}%" if c in P.columns else "—")
        print(f"  {nm:<5} {cells[0]:>8} {cells[1]:>9} {cells[2]:>13} {cells[3]:>13}"
              f" {cells[4]:>8} {cells[5]:>11}")

    print("\n  loi the adv = RMSE(moc) - RMSE(G-sel), theo ba moc:")
    print(f"  {'moc':<16} {'adv(A)':>9} {'adv(B)':>9} {'adv(C)':>9}"
          f" {'L3 = B-A':>10} {'L2 = C-B':>10}")
    advs = {}
    for ref, tag in (("count_k_load", ""), ("count_extrap", "'"), ("count_k", '"')):
        vA, vB, vC = adv_vec(A, ref), adv_vec(Bp, ref), adv_vec(C, ref)
        advs[tag] = (vA, vB, vC)
        print(f"  {ref:<16} {100*vA.mean():+8.2f}pp {100*vB.mean():+8.2f}pp"
              f" {100*vC.mean():+8.2f}pp {100*(vB-vA).mean():+9.2f}pp"
              f" {100*(vC-vB).mean():+9.2f}pp")

    # ---------------------------------------------------------- ho H-LOAD
    vA0, vB0, vC0 = advs[""]
    tests = [
        ("L1", "RMSE(count_k_load) - RMSE(G-sel) | bo tai", diff(pa, "count_k_load", "G-sel"),
         EXPECT_POSITIVE, "chieu BI EP: count_k_load suy bien thanh naive [§9.10(6)]",
         "duong, +3 den +8pp"),
        ("L1'", "RMSE(count_extrap) - RMSE(G-sel)", diff(pa, "count_extrap", "G-sel"),
         EXPECT_POSITIVE, "doi thu KHONG suy bien -> phep thu that cua K2",
         "duong, +1 den +5pp"),
        ("L1\"", "RMSE(count_k) - RMSE(G-sel)", diff(pa, "count_k", "G-sel"),
         EXPECT_POSITIVE, "bo dem re nhat van song khi tai doi",
         "am, -2 den -8pp"),
        ("L2", "adv(C) - adv(B)  [thu hep phan bo N]", cluster_boot(vC0 - vB0, s_common),
         EXPECT_NEGATIVE, "dai luong tra loi W2b", "am, |L2| >= mot nua L1"),
        ("L3", "adv(B) - adv(A)  [co tap train]", cluster_boot(vB0 - vA0, s_common),
         EXPECT_NEGATIVE, "hieu ung co train", "am, -1 den -4pp"),
    ]
    adj = holm_bonferroni({t[0]: t[2][3] for t in tests}, alpha=0.05).set_index("comparison")
    print(f"\n=== HO H-LOAD (m={len(tests)}, Holm step-down trong ho) ===")
    states = {}
    for tag, claim, (delta, lo, hi, p), sign, desc, pred in tests:
        pad = float(adj.loc[tag, "p_adjusted"])
        v = verdict(pad, delta, sign, alpha=0.05, claim=f"{tag}: {desc}")
        states[tag] = v.state
        print(f"  {tag} = {claim}")
        print(f"     delta {100*delta:+.2f}pp  CI95 [{100*lo:+.2f}, {100*hi:+.2f}]pp"
              f"  p {p:.4g} -> Holm {pad:.4g}")
        print(f"     expected_sign {sign:+d} | du doan {pred}  ->  **{v.state}**")
        print(f"     {desc}")

    print("\n  chan doan bat buoc di kem [§9.10(7)] — L2/L3 tren moc KHONG suy bien:")
    for tag in ("'", '"'):
        vA_, vB_, vC_ = advs[tag]
        d2 = cluster_boot(vC_ - vB_, s_common)
        d3 = cluster_boot(vB_ - vA_, s_common)
        ref = "count_extrap" if tag == "'" else "count_k"
        print(f"    L2{tag} ({ref}) = {100*d2[0]:+.2f}pp CI [{100*d2[1]:+.2f},"
              f" {100*d2[2]:+.2f}]pp | L3{tag} = {100*d3[0]:+.2f}pp"
              f" CI [{100*d3[1]:+.2f}, {100*d3[2]:+.2f}]pp")
    print("    (chan doan, KHONG thay the L2/L3; cam dung de chon phat bieu thuan hon)")

    # ---------------------------------------------------------- do nhay caliper
    print("\n--- DO NHAY CALIPER (ket luan chinh CHI lay tu ±20% [T0 §2.5]) ---")
    for w in sorted(b.caliper.unique()):
        cw = b[(b.line == "C") & (b.caliper == w)]
        if cw.empty:
            continue
        P = pivot(cw)
        idx = pa.index.intersection(P.index)
        if len(idx) == 0:
            continue
        vC_ = adv_vec(P.loc[idx], "count_k_load")
        vB_ = adv_vec(pB.loc[pB.index.intersection(idx)], "count_k_load")
        n_ir = int((cw.groupby(["subject_test", "task_code"]).movement.first() == "IR").sum())
        n_er = int((cw.groupby(["subject_test", "task_code"]).movement.first() == "ER").sum())
        print(f"  ±{100*w:.0f}%: {len(P)} trial (IR {n_ir} | ER {n_er})"
              f" | RMSE(G-sel) {100*P['G-sel'].mean():.2f}%"
              f" | RMSE(count_k) {100*P['count_k'].mean():.2f}%"
              f" | adv(C) {100*vC_.mean():+.2f}pp"
              + (f" | L2 = {100*(vC_.mean()-vB_.mean()):+.2f}pp" if len(vB_) == len(vC_) else ""))

    # ---------------------------------------------------------- bang G2
    print("\n=== LUAT RE NHANH G2 [T0 §6.3] ===")
    l1 = states["L1"]
    l2 = states["L2"]
    # O 3 cua bang G2 chi ap khi CONG LUC TRUOT (< 25 fold/dong tac). O day
    # cong DAT (31/30 [§9.10(3)]), nen mot L2 khong bac bo duoc la "PHANG",
    # khong phai "thieu luc" -> o 2. Hai o cung ra bai phuong phap nhung nghia
    # vu cau chu khac nhau, nen khong duoc lan.
    n_ir = int((mv == "IR").sum())
    n_er = int((mv == "ER").sum())
    gate_ok = min(n_ir, n_er) >= 25
    if l1 != "CONFIRMED":
        branch = "BAI PHUONG PHAP (o 4: L1 khong CONFIRMED)"
    elif l2 == "CONFIRMED":
        branch = "BAI DO BEN (o 1)"
    elif l2 == "INCONCLUSIVE" and not gate_ok:
        branch = "BAI PHUONG PHAP (o 3), ghi ro W2b thieu luc theo thiet ke"
    else:
        branch = "BAI PHUONG PHAP (o 2): hieu ung la ve DO DAI SET, khong tach duoc khoi tai"
    print(f"  L1 = {l1} | L2 = {l2} | cong luc IR {n_ir} / ER {n_er}"
          f" -> {'DAT' if gate_ok else 'TRUOT'}")
    print(f"  ->  {branch}")
    print("  Nhac [T0 §6.2 muc 3]: W2b phang KHONG co nghia la 'khong co hieu ung muc tai'.")
    print("  Phat bieu dung, nguyen van: 'Tren dataset nay khong tach duoc hieu ung muc tai")
    print("  khoi hieu ung do dai set.'")
    print("  Nhac [T0 §9.10(2)]: loc IQR cat duoi dai phia train nhieu hon phia test,")
    print("  tuc lam W2a DE HON cho bo dem. L1' / L1\" am khong duoc doc thanh 'sEMG khong ben'.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
