"""
Mô phỏng NHÃN cho thiết kế WP4 — trước khi thu dữ liệu
======================================================
Khai báo đầy đủ (viết TRƯỚC khi chạy) ở handoff/DECISION_NOTES_go_criterion_scope.md
mục 4.7. Chỉ mô phỏng N_total và FCF = k/N_total, không mô phỏng tín hiệu, không dùng
dữ liệu thật.

Thiết kế: 24 subject × 2 buổi × 3 mức tải (60/75/85% 1RM) × 2 set = 12 set biceps/subject.
  N set 1 = round(μ_L · s_subj + N(0, σ_L)), s_subj = exp(N(0, 0.15)), chặn dưới 2
  N set 2 = round(0.8 · N set 1 + N(0, 1)), chặn dưới 2
Kịch bản TRUNG TÂM (17/11/6), NGẮN (14/8/4), DÀI (20/13/8); σ = 3/2/1.5. 500 cohort.

Phương án chấm: A (mọi rep), B3 (k ≥ 4), B3_N6, B3_N10, B2 (k ≥ 3).
Bộ dự đoán không dùng sEMG, LOSO: naive_pool, naive_load, count_k, count_k_load.
A10: train 60+75, test 85 → naive_pool và count_k (naive_load không định nghĩa).

Quy tắc đọc R1–R3 khai ở mục 4.7.

Output (file mới): data/results/sim_wp4_labels.csv, data/results/sim_wp4_labels_fixedN.csv

Usage:
    python sim_wp4_labels.py
"""

import os

import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE, "data", "results")
OUT = os.path.join(RESULTS_DIR, "sim_wp4_labels.csv")
OUT_FIXED = os.path.join(RESULTS_DIR, "sim_wp4_labels_fixedN.csv")

N_SUBJ, N_SESS, N_SETS = 24, 2, 2
LOADS = ["60", "75", "85"]
SIGMA = [3.0, 2.0, 1.5]
SCENARIOS = {"TRUNG_TAM": [17, 11, 6], "NGAN": [14, 8, 4], "DAI": [20, 13, 8]}
N_REP = 500
SEED = 20260913
OPTIONS = {  # (bỏ k ≤ b, N tối thiểu)
    "A": (0, 0), "B3": (3, 0), "B3_N6": (3, 6), "B3_N10": (3, 10), "B2": (2, 0),
}
K_MAX = 64


def gen_cohort(rng, mu):
    """Trả về bảng set: subject, load, N."""
    sets = []
    for s in range(N_SUBJ):
        mult = np.exp(rng.normal(0, 0.15))
        for _ in range(N_SESS):
            for li in range(3):
                n1 = max(2, int(round(mu[li] * mult + rng.normal(0, SIGMA[li]))))
                n2 = max(2, int(round(0.8 * n1 + rng.normal(0, 1.0))))
                sets += [(s, li, n1), (s, li, n2)]
    return np.array(sets, dtype=int)


def expand(sets, drop_k, min_n):
    keep = sets[sets[:, 2] >= max(min_n, drop_k + 1)]
    n = keep[:, 2]
    reps = n - drop_k
    subj = np.repeat(keep[:, 0], reps)
    load = np.repeat(keep[:, 1], reps)
    nn = np.repeat(n, reps)
    start = np.repeat(np.cumsum(reps) - reps, reps)
    k = np.arange(len(subj)) - start + drop_k + 1
    y = k / nn
    return subj, load, k, y, keep


def loso_cell_pred(subj, cell, y, n_cell, fallback=None):
    tot = np.bincount(cell, y, minlength=n_cell)
    cnt = np.bincount(cell, minlength=n_cell).astype(float)
    sid = subj * n_cell + cell
    ssum = np.bincount(sid, y, minlength=N_SUBJ * n_cell)
    scnt = np.bincount(sid, minlength=N_SUBJ * n_cell).astype(float)
    num = tot[cell] - ssum[sid]
    den = cnt[cell] - scnt[sid]
    pred = np.full(len(y), np.nan)
    ok = den > 0
    pred[ok] = num[ok] / den[ok]
    if fallback is not None:
        pred[~ok] = fallback[~ok]
    return pred


def fold_rmse(subj, err, mask):
    """RMSE theo fold (subject), trung bình không trọng số, trên hàng `mask`."""
    se = np.bincount(subj[mask], err[mask] ** 2, minlength=N_SUBJ)
    c = np.bincount(subj[mask], minlength=N_SUBJ)
    r = np.sqrt(se[c > 0] / c[c > 0]) * 100
    return r.mean() if len(r) else np.nan


def one_option(sets, drop_k, min_n):
    subj, load, k, y, keep = expand(sets, drop_k, min_n)
    out = {}
    n85_all = (sets[:, 1] == 2).sum()
    out["pct_sets_lost"] = (1 - len(keep) / len(sets)) * 100
    out["pct_85_sets_kept"] = (keep[:, 1] == 2).sum() / n85_all * 100
    out["reps_scored"] = len(y)
    out["pct_reps_scored"] = len(y) / sets[:, 2].sum() * 100
    if len(y) == 0:
        return out
    naive_pool = loso_cell_pred(subj, np.zeros(len(y), int), y, 1)
    naive_load = loso_cell_pred(subj, load, y, 3, fallback=naive_pool)
    kc = np.minimum(k, K_MAX) - 1
    count_k = loso_cell_pred(subj, kc, y, K_MAX, fallback=naive_pool)
    count_kl = loso_cell_pred(subj, kc * 3 + load, y, K_MAX * 3, fallback=count_k)
    preds = {"naive_pool": naive_pool, "naive_load": naive_load,
             "count_k": count_k, "count_k_load": count_kl}
    for si, sname in enumerate(LOADS + ["gop"]):
        mask = np.ones(len(y), bool) if sname == "gop" else (load == si)
        if mask.sum() == 0:
            continue
        for pn, p in preds.items():
            out[f"{sname}_{pn}"] = fold_rmse(subj, y - p, mask)
        nl = out[f"{sname}_naive_load"]
        for pn in ["naive_pool", "count_k", "count_k_load"]:
            out[f"{sname}_gain_{pn}_vs_naive_load"] = (nl - out[f"{sname}_{pn}"]) / nl * 100
        out[f"{sname}_rmse_can_dat_15pct"] = 0.85 * nl
    # A10: train 60+75 (subject khác), test 85 của subject test
    tr = load < 2
    te = load == 2
    if tr.any() and te.any():
        se_np, se_ck, cnt = np.zeros(N_SUBJ), np.zeros(N_SUBJ), np.zeros(N_SUBJ)
        for s in range(N_SUBJ):
            t = tr & (subj != s)
            q = te & (subj == s)
            if not q.any():
                continue
            mu = y[t].mean()
            ks = np.bincount(kc[t], y[t], minlength=K_MAX)
            kn = np.bincount(kc[t], minlength=K_MAX)
            ck = np.where(kn[kc[q]] > 0, ks[kc[q]] / np.maximum(kn[kc[q]], 1), mu)
            se_np[s] = np.mean((y[q] - mu) ** 2)
            se_ck[s] = np.mean((y[q] - ck) ** 2)
            cnt[s] = 1
        ok = cnt > 0
        out["A10_naive_pool"] = np.mean(np.sqrt(se_np[ok])) * 100
        out["A10_count_k"] = np.mean(np.sqrt(se_ck[ok])) * 100
        out["A10_gain_count_k_vs_naive_pool"] = (
            (out["A10_naive_pool"] - out["A10_count_k"]) / out["A10_naive_pool"] * 100)
    return out


def main():
    assert not os.path.exists(OUT) and not os.path.exists(OUT_FIXED), "không ghi đè"
    rng = np.random.default_rng(SEED)

    # Bảng kiểm tra với N cố định (std của k/N trên các rep được chấm, ddof = 0)
    fixed = []
    for n in [60, 20, 10, 6, 5, 4]:
        for opt, (b, _) in [("A", (0, 0)), ("B3", (3, 0)), ("B2", (2, 0))]:
            kk = np.arange(b + 1, n + 1)
            fixed.append({"N_total": n, "option": opt, "n_scored": len(kk),
                          "fcf_min": kk.min() / n if len(kk) else np.nan,
                          "naive_within_set_pct": (kk / n).std() * 100 if len(kk) else np.nan})
    fixed = pd.DataFrame(fixed)

    rows = []
    for scen, mu in SCENARIOS.items():
        for rep in range(N_REP):
            sets = gen_cohort(rng, mu)
            # assert cấu trúc
            assert len(sets) == N_SUBJ * N_SESS * 3 * N_SETS
            assert (np.bincount(sets[:, 0]) == N_SESS * 3 * N_SETS).all()
            nmed = {LOADS[li]: np.median(sets[sets[:, 1] == li, 2]) for li in range(3)}
            for opt, (b, mn) in OPTIONS.items():
                if rep == 0:
                    subj, load, k, y, keep = expand(sets, b, mn)
                    assert np.all((y > 0) & (y <= 1))
                    assert np.isclose((y == 1).sum(), len(keep))
                    assert len(y) == (keep[:, 2] - b).sum()
                r = one_option(sets, b, mn)
                r.update({"scenario": scen, "rep": rep, "option": opt,
                          **{f"N_median_{l}": v for l, v in nmed.items()}})
                rows.append(r)
    df = pd.DataFrame(rows)
    assert len(df) == len(SCENARIOS) * N_REP * len(OPTIONS)

    num = [c for c in df.columns if c not in ("scenario", "rep", "option")]
    g = df.groupby(["scenario", "option"])[num]
    summ = pd.concat({"mean": g.mean(), "lo": g.quantile(0.025), "hi": g.quantile(0.975)},
                     axis=1)
    summ.columns = [f"{c}__{s}" for s, c in summ.columns]
    summ = summ.reset_index()
    summ.to_csv(OUT, index=False)
    fixed.to_csv(OUT_FIXED, index=False)

    pd.set_option("display.width", 220, "display.max_columns", 40)
    print("=== N cố định: naive trong một set ===")
    print(fixed.round(2).to_string(index=False))

    def show(cols, title):
        print(f"\n=== {title} (trung bình qua {N_REP} cohort) ===")
        t = summ[["scenario", "option"] + [f"{c}__mean" for c in cols]].copy()
        t.columns = ["scenario", "option"] + cols
        print(t.round(2).to_string(index=False))

    show(["N_median_60", "N_median_75", "N_median_85", "pct_sets_lost", "pct_85_sets_kept",
          "pct_reps_scored"], "Mất set / rep")
    for sname in LOADS + ["gop"]:
        show([f"{sname}_naive_pool", f"{sname}_naive_load", f"{sname}_count_k",
              f"{sname}_count_k_load", f"{sname}_rmse_can_dat_15pct"],
             f"RMSE tầng {sname}")
        show([f"{sname}_gain_naive_pool_vs_naive_load", f"{sname}_gain_count_k_vs_naive_load",
              f"{sname}_gain_count_k_load_vs_naive_load"], f"Cải thiện so với naive_load, tầng {sname}")
    show(["A10_naive_pool", "A10_count_k", "A10_gain_count_k_vs_naive_pool"], "A10")

    print("\n=== Khoảng [2.5, 97.5] cho các đại lượng của R1 (TRUNG_TAM) ===")
    tt = summ[summ.scenario == "TRUNG_TAM"]
    for sname in LOADS + ["gop"]:
        c = f"{sname}_gain_count_k_load_vs_naive_load"
        for _, r in tt.iterrows():
            if f"{c}__mean" in r and pd.notna(r[f"{c}__mean"]):
                print(f"  {r.option:7s} {sname:4s} count_k_load vs naive_load: "
                      f"{r[f'{c}__mean']:6.2f} [{r[f'{c}__lo']:6.2f}, {r[f'{c}__hi']:6.2f}]")
    print(f"\nghi: {OUT}\n     {OUT_FIXED}")


if __name__ == "__main__":
    main()
