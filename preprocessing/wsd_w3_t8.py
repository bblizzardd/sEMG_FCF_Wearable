# -*- coding: utf-8 -*-
"""
T8 — W3: CO CHE K3 CO LAP LAI TREN DATASET THU HAI KHONG
=========================================================
W3 nam NGOAI moi ho gia thuyet, khong hieu chinh, KHONG ke nhu phat hien
[T0 §3]. No la mo ta co che.

HAI PHAN, tach han nhau:

 (a) DAI LUONG DA KHOA — "khoang cach co lai khi bo dem biet them bien".
     Cach doc khai o §9.13(3), vi bieu thuc o §9.8(2) tu mau thuan ve dau:
        gap(X) = RMSE(X) - RMSE(G-sel)       (loi the cua sEMG so voi X)
        S_load = gap(count_k)      - gap(count_k_load)
        S_mv   = gap(count_k_load) - gap(count_k_load_mv)
     Du doan: ca hai DUONG (co lai), va |S_mv| > |S_load|.
     **DISCLOSURE, khai truoc khi chay:** ve dai so `gap(A) - gap(B)` =
     `RMSE(A) - RMSE(B)`; so hang G-sel TRIET TIEU. Nen (a) la mot phep so
     BO DEM voi BO DEM va KHONG mang thong tin nao ve sEMG. Script assert
     dang thuc nay bang so de nguoi doc thay, chu khong chi doc loi van.

 (b) PHEP THU KHONG TRIET TIEU — chinh noi dung cua K3.
     K3 = "thong tin sEMG gan trung voi 'day la bai tap nao'". Phep thu truc
     tiep: dung DUNG 36 cot ma G-sel da chon in-fold o T6 (doc lai tu artifact
     dong bang, KHONG chon lai), phan loai `movement` va `load_pct` bang RF,
     LOSO 34 fold. Moc so sanh = lop da so cua train.
     Nhanh control chay song song [§10.5 dk 5]: hoan vi nhan o MUC TRIAL trong
     train (xao trong trial la vo nghia vi nhan la hang so trong trial).

Output: data/results/wsd_w3_t8_folds.csv  (KHONG ghi de)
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
from wsd_w1_t6 import (iqr_filter, group_cols, boot_diff, SEED,      # noqa: E402
                       META)

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
W1 = "data/results/wsd_w1_t6_folds.csv"
W2A = "data/results/wsd_w2a_t7_trials.csv"
OUT = "data/results/wsd_w3_t8_folds.csv"
LABELS_CLS = ["movement", "load_pct"]


# --------------------------------------------------------------- phan (a) ---
def shrink_block(piv, name, unit):
    """Dai luong W3 da khoa, doc theo §9.13(3). In ca RMSE tho cua moi dong."""
    print(f"\n--- W3(a) tren {name}: {len(piv)} {unit} ---")
    for c in ("count_k", "count_k_load", "count_k_load_mv", "G-sel"):
        if c in piv.columns:
            print(f"    RMSE({c:<17}) = {100*piv[c].mean():6.2f}%")

    out = {}
    for tag, a, b in (("S_load", "count_k", "count_k_load"),
                      ("S_mv", "count_k_load", "count_k_load_mv")):
        if a not in piv.columns or b not in piv.columns:
            continue
        gap_a = (piv[a] - piv["G-sel"]).to_numpy()
        gap_b = (piv[b] - piv["G-sel"]).to_numpy()
        d_gap, lo, hi, p = boot_diff(gap_a, gap_b)
        d_raw, _, _, _ = boot_diff(piv[a].to_numpy(), piv[b].to_numpy())
        # DISCLOSURE bang so: so hang G-sel triet tieu.
        assert abs(d_gap - d_raw) < 1e-12, (d_gap, d_raw)
        print(f"    {tag} = gap({a}) - gap({b}) = {100*d_gap:+.2f}pp"
              f"  CI [{100*lo:+.2f}, {100*hi:+.2f}]pp  p {p:.4g}")
        print(f"          == RMSE({a}) - RMSE({b}) = {100*d_raw:+.2f}pp"
              f"   <- G-sel TRIET TIEU, khop toi 1e-12")
        out[tag] = (d_gap, lo, hi, p)
    return out


def coverage_block(r, name):
    """§9.8(1)/§9.2: mot 'co lai' co the la artefact cua bang tra thua."""
    print(f"    do phu o tra ({name}) — fallback_frac, trung vi / max:")
    for c in ("count_k", "count_k_load", "count_k_load_mv", "count_extrap"):
        f = r[r.config == c].fallback_frac.dropna()
        if len(f):
            print(f"      {c:<17} {100*f.median():6.2f}% / {100*f.max():6.2f}%")


def perm_trial(tr, lab, rng):
    """Hoan vi nhan o MUC TRIAL trong train. Nhan la hang so trong trial nen
    xao theo hang khong pha duoc gi; phai xao theo trial."""
    per = tr.groupby(["subject", "task_code"])[lab].first()
    shuffled = pd.Series(rng.permutation(per.to_numpy()), index=per.index)
    key = pd.MultiIndex.from_arrays([tr.subject.to_numpy(), tr.task_code.to_numpy()])
    return shuffled.reindex(key).to_numpy()


# --------------------------------------------------------------- phan (b) ---
def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: da ton tai {OUT}")
    t0 = time.time()
    print("=== T8 — W3, co che K3 (NGOAI moi ho, khong ke nhu phat hien) ===")

    # ---- (a) tu artifact dong bang, khong chay mo hinh nao
    r1 = pd.read_csv(W1, float_precision="round_trip")
    p1 = r1.pivot_table(index="subject_test", columns="config", values="rmse")
    assert len(p1) == 34, len(p1)
    shrink_block(p1, "W1 (T6, 34 fold LOSO)", "fold")
    coverage_block(r1, "W1")

    r2 = pd.read_csv(W2A, float_precision="round_trip")
    p2 = r2.pivot_table(index=["subject_test", "task_code"], columns="config",
                        values="rmse")
    assert len(p2) == 61, len(p2)
    shrink_block(p2, "W2a (T7, 61 trial, tai 55% chua gap)", "trial")
    coverage_block(r2, "W2a")
    print("    PHAT BIEU BAT BUOC [§9.13(3)]: o W2a ca `count_k_load` lan")
    print("    `count_k_load_mv` deu truot o 100% hang test va BANG naive, nen")
    print("    S_load va S_mv o W2a KHONG doc duoc. Cot nay in de cho thay su")
    print("    suy bien, khong phai de doc nhu ket qua.")
    d_ex, lo_ex, hi_ex, p_ex = boot_diff(p2["count_k"].to_numpy(),
                                         p2["count_extrap"].to_numpy())
    print("    THAY THE MO TA (khai truoc, KHONG phai dai luong W3 da khoa):")
    print(f"      RMSE(count_k) - RMSE(count_extrap) = {100*d_ex:+.2f}pp"
          f"  CI [{100*lo_ex:+.2f}, {100*hi_ex:+.2f}]pp  p {p_ex:.4g}")

    # ---- (b) phan loai movement / load_pct tren DUNG 36 cot G-sel cua T6
    sel = (r1[r1.config == "G-sel"][["subject_test", "sel_bases"]]
           .set_index("subject_test").sel_bases)
    assert len(sel) == 34 and sel.notna().all()

    use = META + list(ALL54) + [c + "_lnA" for c in ALL54]
    d = pd.read_csv(FEAT, float_precision="round_trip",
                    usecols=lambda c: c in set(use))
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N, len(d)
    d, _, _ = iqr_filter(d)
    n_rows = len(d)
    n_t6 = int(r1.n_test.groupby(r1.subject_test).first().sum())
    assert n_rows == n_t6, f"tap hang W3(b) {n_rows} khac T6 {n_t6}"
    print(f"\n--- W3(b): {n_rows} hang, {d.subject.nunique()} subject,"
          f" {d.groupby(['subject','task_code']).ngroups} trial ---")
    print("    dung DUNG 36 cot G-sel da chon in-fold o T6 (doc lai, khong chon lai)")
    print(f"    RF classifier(200, depth 10, seed {SEED}) | LOSO 34 fold")

    rows = []
    rng = np.random.default_rng(SEED)
    for s, tr, te in loso_folds(d):
        bases = sel.loc[s].split("|")
        gcols = group_cols(bases, "_lnA")
        assert len(gcols) == 36, len(gcols)
        Xtr = tr[gcols].to_numpy(float)
        Xte = te[gcols].to_numpy(float)
        for lab in LABELS_CLS:
            ytr = tr[lab].to_numpy()
            yte = te[lab].to_numpy()
            maj = pd.Series(ytr).value_counts().idxmax()
            base_acc = float((yte == maj).mean())
            arms = (("real", ytr), ("shuf", perm_trial(tr, lab, rng)))
            for arm, yy in arms:
                m = RandomForestClassifier(n_estimators=200, max_depth=10,
                                           random_state=SEED, n_jobs=-1)
                m.fit(Xtr, yy)
                pr = m.predict(Xte)
                acc = float((pr == yte).mean())
                # phieu da so trong tung trial test -> do chinh xac MUC TRIAL
                tv = (pd.DataFrame({"tc": te.task_code.to_numpy(), "p": pr, "y": yte})
                      .groupby("tc")
                      .agg(p=("p", lambda x: x.value_counts().idxmax()),
                           y=("y", "first")))
                rows.append(dict(subject_test=s, label=lab, arm=arm,
                                 acc_row=acc, acc_trial=float((tv.p == tv.y).mean()),
                                 acc_major=base_acc, n_test=len(te),
                                 n_trial_test=len(tv), n_feat=len(gcols),
                                 sel_bases=sel.loc[s]))
        print(f"    fold S{s:<2d} xong  ({time.time()-t0:.0f}s)", flush=True)

    out = pd.DataFrame(rows)
    out["pipeline"] = PIPELINE + " + w3_t8"
    out.to_csv(OUT, index=False)
    print(f"\n  da ghi: {OUT}  ({time.time()-t0:.0f}s)")

    print("\n=== W3(b) — do chinh xac trung binh khong trong so qua 34 fold ===")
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
        a = out[(out.label == lab) & (out.arm == "real")].acc_row.to_numpy()
        b = out[(out.label == lab) & (out.arm == "shuf")].acc_row.to_numpy()
        d_, lo_, hi_, p_ = boot_diff(a, b)
        print(f"  that-xao [{lab}] = {d_:+.4f}  CI [{lo_:+.4f}, {hi_:+.4f}]  p {p_:.4g}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
