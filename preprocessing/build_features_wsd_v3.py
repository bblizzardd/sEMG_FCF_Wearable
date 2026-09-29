"""
T3 — Sinh `data/processed/wsd_per_rep_features_v3.csv` (CHẠY MỘT LẦN, ĐẦY ĐỦ)
=============================================================================
Khoá bởi: `DECISION_NOTES_wsd_scope.md` (T0) §2.2, §7
          `DECISION_NOTES_wsd_n1a_ratio.md` (dạng ratio, log, A1, D8)

Nội dung file:
  54 đại lượng nền  : 12 F0 + 42 EXTRA_BASE_COLS, lọc IIR NHÂN QUẢ (sosfilt)
  ngưỡng ZC/SSC/WAMP: từ 3 rep neo của working set, KHÔNG từ cả trial [T0 §2.2]
  _lnA              : ln(x / mu_MVIC)      N1-A-ratio, neo ngoài set  [CHÍNH]
  _lnB              : ln(x / xbar_{1:3})   N1-B-ratio, neo trong set
  _N1               : (x - mu_{1:3})/sigma_{1:3}  N1-B z-score, cấu hình PHỤ
  nhãn              : FCF, RIR, RIR_clipped; cờ gt2_scored = rep_idx > 3

mu_MVIC = TRUNG BÌNH của hai lần đo MVIC, mỗi lần lấy cửa sổ plateau 3.0 s,
đếm ZC/SSC/WAMP bằng CÙNG ngưỡng với working set [D8].

KHÔNG ghi đè: script dừng nếu file output đã tồn tại.

Pipeline: wsd_v3 / T0-2026-09-18 + n1a_ratio
"""

import os
import sys

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wsd_loader import BASE, MUSCLES, FS_EMG, SIGNAL_DIR, read_emg  # noqa: E402
from extra_features import compute_baseline_thresholds  # noqa: E402
from wsd_features_v3 import (  # noqa: E402
    ALL54, BASELINE_N, MVIC_FOLDERS, MVIC_WIN_S, PIPELINE, TASK_CODE_TO_INT,
    all54_on_segments, causal_filter, selftest_mnf, _plateau_window,
)

SEED = 42
INV = os.path.join(BASE, "data", "processed", "wsd_trial_inventory.csv")
RB = os.path.join(BASE, "data", "processed", "wsd_rep_boundaries.csv")
OUT = os.path.join(BASE, "data", "processed", "wsd_per_rep_features_v3.csv")
GOLDEN = os.path.join(BASE, "data", "results", "wsd_golden_vectors")

META = ["subject", "task_code", "muscle", "movement", "load_pct", "load_N",
        "group", "task_position", "time_since_anchor_s"]

_MVIC_CACHE = {}


def mvic_signal(subject, movement, muscle):
    """(filtered, plateau_slice) cho hai lần đo MVIC. Cache theo khoá."""
    key = (subject, movement, muscle)
    if key in _MVIC_CACHE:
        return _MVIC_CACHE[key]
    out = []
    for folder in MVIC_FOLDERS[movement]:
        p = os.path.join(SIGNAL_DIR, folder, f"Subject {subject}", "EMG data",
                         f"{muscle}.csv")
        xf = causal_filter(pd.read_csv(p).values[:, 0].astype(float))
        w = int(0.2 * FS_EMG)
        env = np.sqrt(np.convolve(xf ** 2, np.ones(w) / w, mode="same"))
        out.append((xf, _plateau_window(env, FS_EMG, MVIC_WIN_S)))
    _MVIC_CACHE[key] = out
    return out


def mvic_mu(subject, movement, muscle, thresholds):
    """mu = trung bình 54 đại lượng qua HAI lần đo MVIC, cùng ngưỡng [D8]."""
    vals = []
    for xf, (s, e) in mvic_signal(subject, movement, muscle):
        t = np.arange(len(xf)) / FS_EMG
        d = all54_on_segments(xf, t, FS_EMG, [(s, e)], subject=subject,
                              trial_int=0, thresholds=thresholds)
        if not d.empty:
            vals.append(d.iloc[0])
    if not vals:
        return pd.Series({c: np.nan for c in ALL54})
    m = pd.DataFrame(vals)
    return pd.Series({c: (float(m[c].mean()) if c in m.columns else np.nan)
                      for c in ALL54})


def main():
    if os.path.exists(OUT):
        raise FileExistsError(
            f"ASSERT THẤT BẠI [T0 §7.3]: output đã tồn tại: {OUT}. Không ghi đè.")
    os.makedirs(GOLDEN, exist_ok=True)

    # ── ASSERT [T0 §7]: test đơn vị thứ tự đối số MNF, chạy TRƯỚC khi sinh file
    mnf, swapped = selftest_mnf()
    print(f"selftest MNF: đúng thứ tự {mnf:.2f} Hz (cần ~200) | "
          f"sai thứ tự {swapped:.2f} → guard phân biệt được\n")

    inv = pd.read_csv(INV)
    rb = pd.read_csv(RB)
    active = inv[~inv["excluded"]].reset_index(drop=True)
    print(f"Trial: {len(active)} | cơ: {len(MUSCLES)} | seed: {SEED}")
    print(f"pipeline: {PIPELINE}\n")

    frames = []
    for i, r in active.iterrows():
        subj, tc, mv = int(r["subject"]), r["task_code"], r["movement"]
        sub = rb[(rb.subject == subj) & (rb.task_code == tc)].sort_values("rep_idx")
        if sub.empty:
            continue
        seg = [(int(round(a * FS_EMG)), int(round(b * FS_EMG)))
               for a, b in zip(sub.rep_start_s, sub.rep_end_s)]
        n_total = int(sub["N_total"].iloc[0])

        for m in MUSCLES:
            xf = causal_filter(read_emg(tc, subj, m))
            t = np.arange(len(xf)) / FS_EMG
            thr = compute_baseline_thresholds(xf, seg, baseline_n=BASELINE_N)
            d = all54_on_segments(xf, t, FS_EMG, seg, subj,
                                  TASK_CODE_TO_INT[tc], thresholds=thr)
            if d.empty:
                continue
            cols = [c for c in ALL54 if c in d.columns]

            # ── N1-A: ln(x / mu_MVIC) ────────────────────────────────────
            mu_a = mvic_mu(subj, mv, m, thr)
            for c in cols:
                d[f"{c}_lnA"] = np.log(d[c] / mu_a[c])

            # ── N1-B: ln(x / xbar_{1:3}) và z-score ──────────────────────
            base = d[d["rep_idx"] <= BASELINE_N]
            for c in cols:
                mub = base[c].mean()
                sgb = base[c].std()
                d[f"{c}_lnB"] = np.log(d[c] / mub)
                floor = 1e-9 * abs(mub) if np.isfinite(mub) else 0.0
                den = sgb if (np.isfinite(sgb) and sgb > floor) else (
                    floor if floor > 0 else np.nan)
                d[f"{c}_N1"] = (d[c] - mub) / den

            # ── metadata + nhãn ─────────────────────────────────────────
            d["subject"] = subj
            d["task_code"] = tc
            d["muscle"] = m
            d["movement"] = mv
            for k in ("load_pct", "load_N", "group", "task_position",
                      "time_since_anchor_s"):
                d[k] = r[k]
            d["N_total"] = n_total
            d["FCF"] = d["rep_idx"] / n_total
            d["RIR"] = n_total - d["rep_idx"]
            d["RIR_clipped"] = np.minimum(d["RIR"], 10)
            d["gt2_scored"] = d["rep_idx"] > BASELINE_N
            d["pipeline"] = PIPELINE
            frames.append(d)

        if (i + 1) % 20 == 0:
            print(f"  ... {i+1}/{len(active)} trial")

    feat = pd.concat(frames, ignore_index=True)

    # ── ASSERT: 6 cơ cùng task phải có ĐÚNG cùng rep và cùng mốc biên ────
    bad = []
    for (s, tc), g in feat.groupby(["subject", "task_code"]):
        if g["muscle"].nunique() != len(MUSCLES):
            bad.append((s, tc, "thiếu cơ", g["muscle"].nunique()))
            continue
        ref = None
        for m, gm in g.groupby("muscle"):
            key = (tuple(gm["rep_idx"].tolist()),
                   tuple(np.round(gm["rep_start_s"].values, 6).tolist()))
            if ref is None:
                ref = key
            elif key != ref:
                bad.append((s, tc, "lệch biên/rep", m))
    assert not bad, (
        f"ASSERT: 6 cơ dùng CHUNG phân đoạn từ gyro nên phải trùng tuyệt đối; "
        f"lệch ở {bad[:10]}")
    print(f"\nASSERT OK — 6 cơ trùng rep_idx và mốc biên ở cả "
          f"{feat.groupby(['subject','task_code']).ngroups} trial")

    # ── ASSERT tái lập: trích lại 3 (trial, cơ) phải khớp bit-identical ──
    rng = np.random.default_rng(SEED)
    keys = feat[["subject", "task_code", "muscle"]].drop_duplicates()
    for _, k in keys.iloc[rng.choice(len(keys), size=3, replace=False)].iterrows():
        sub = rb[(rb.subject == k.subject) & (rb.task_code == k.task_code)] \
            .sort_values("rep_idx")
        seg = [(int(round(a * FS_EMG)), int(round(b * FS_EMG)))
               for a, b in zip(sub.rep_start_s, sub.rep_end_s)]
        xf = causal_filter(read_emg(k.task_code, int(k.subject), k.muscle))
        t = np.arange(len(xf)) / FS_EMG
        thr = compute_baseline_thresholds(xf, seg, baseline_n=BASELINE_N)
        d2 = all54_on_segments(xf, t, FS_EMG, seg, int(k.subject),
                               TASK_CODE_TO_INT[k.task_code], thresholds=thr)
        ref = feat[(feat.subject == k.subject) & (feat.task_code == k.task_code)
                   & (feat.muscle == k.muscle)]
        for c in [c for c in ALL54 if c in d2.columns]:
            assert np.allclose(d2[c].values, ref[c].values, rtol=0, atol=1e-9,
                               equal_nan=True), f"tái lập lệch ở {c} / {tuple(k)}"
    print("ASSERT OK — trích lại 3 (trial, cơ) khớp 1e-9")

    feat.to_csv(OUT, index=False)

    # ── ASSERT round_trip: so giá trị VỪA TÍNH với giá trị ĐỌC TỪ CSV ───
    back = pd.read_csv(OUT, float_precision="round_trip")
    assert back.shape == feat.shape, (back.shape, feat.shape)
    chk = [c for c in ALL54 if c in feat.columns][:12]
    for c in chk:
        assert np.array_equal(back[c].values, feat[c].values, equal_nan=True), \
            f"round_trip lệch ở {c}"
    print(f"ASSERT OK — đọc lại round_trip khớp bit-identical ({len(chk)} cột kiểm)")

    # ── Golden vectors cho Bình ─────────────────────────────────────────
    gk = keys.iloc[rng.choice(len(keys), size=3, replace=False)]
    for _, k in gk.iterrows():
        xf = causal_filter(read_emg(k.task_code, int(k.subject), k.muscle))
        sub = rb[(rb.subject == k.subject) & (rb.task_code == k.task_code)] \
            .sort_values("rep_idx").head(5)
        s0 = int(round(sub.rep_start_s.iloc[0] * FS_EMG))
        e0 = int(round(sub.rep_end_s.iloc[-1] * FS_EMG))
        tag = f"S{int(k.subject):02d}_{k.task_code}_{k.muscle}"
        pd.DataFrame({"emg_filtered_causal_mV": xf[s0:e0]}).to_csv(
            os.path.join(GOLDEN, f"{tag}_raw.csv"), index=False)
        ref = feat[(feat.subject == k.subject) & (feat.task_code == k.task_code)
                   & (feat.muscle == k.muscle)].head(5)
        ref[["rep_idx"] + [c for c in ALL54 if c in ref.columns]].to_csv(
            os.path.join(GOLDEN, f"{tag}_features.csv"), index=False)

    # ── Báo cáo ─────────────────────────────────────────────────────────
    n_tr = feat.groupby(["subject", "task_code"]).ngroups
    print("\n" + "=" * 74)
    print(f"T3 XONG — pipeline: {PIPELINE}")
    print("=" * 74)
    print(f"  hàng            : {len(feat)}")
    print(f"  hàng GT2        : {int(feat.gt2_scored.sum())}")
    print(f"  trial / cơ      : {n_tr} / {feat.muscle.nunique()}")
    print(f"  subject         : {feat.subject.nunique()}")
    print(f"  cột             : {feat.shape[1]}  "
          f"(54 nền + {len(ALL54)}×3 chuẩn hoá + nhãn/metadata)")
    print(f"  NaN ở _lnA      : {int(feat[[f'{c}_lnA' for c in ALL54]].isna().sum().sum())}")
    print(f"  NaN ở _lnB      : {int(feat[[f'{c}_lnB' for c in ALL54]].isna().sum().sum())}")
    print(f"  NaN ở _N1       : {int(feat[[f'{c}_N1' for c in ALL54]].isna().sum().sum())}")
    print(f"\n  naive GT2 (std FCF trên hàng GT2): "
          f"{100*feat.loc[feat.gt2_scored,'FCF'].std():.2f}%")
    print(f"\n  đã ghi: {OUT}")
    print(f"  golden vectors: {GOLDEN}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
