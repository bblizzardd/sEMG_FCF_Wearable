"""
HW-1 — Chẩn đoán sau khoá: 1000 SPS hạ mẫu bằng lọc lý tưởng thay cho Sinc3
===========================================================================
Khai trước ở handoff/DECISION_NOTES_hw1_acq.md §11.7 (viết sau khi khoá note và
đã thấy kết quả chính, nhưng trước khi chạy chẩn đoán này). Không thuộc họ
H-ACQ-DR, không đổi phán quyết nào, chỉ có một cấu hình.

Mỗi chuỗi tính lại ba cấu hình ở M = 1, cùng nhiễu và cùng seed như hw1_acq_sim:
  2000_M1     tham chiếu (Sinc3 ở 2000 SPS)   — phải trùng bit với hw1_acq_chains.csv
  1000_M1     Sinc3 ở 1000 SPS                 — phải trùng bit với hw1_acq_chains.csv
  1000_ideal  thay Sinc3 bằng FIR "lý tưởng" ở 1000 SPS: |H| = 1 tới 460 Hz, giảm
              tuyến tính về 0 ở 500 Hz (phẳng trong 20–450 Hz), bằng 0 từ 500 Hz trở lên (không chồng phổ);
              mọi bước khác (lọc RC, hạ mẫu, nhiễu σ của 1000 SPS, lượng tử, lọc
              bước 7, trích đặc trưng) giữ nguyên.
cùng dòng "orig" để dùng lại nguyên hàm summarize của bản chạy chính.

  python preprocessing/hw1_acq_diag_ideal.py --check
  python preprocessing/hw1_acq_diag_ideal.py --smoke
      Chạy 1 trial mỗi dataset; chỉ kiểm cấu trúc và kiểm trùng bit với bản chạy
      chính; KHÔNG in độ dốc hay R.
  python preprocessing/hw1_acq_diag_ideal.py \\
      --noise-csv data/bench_hw1/B1_noise_summary.csv --twake-csv data/bench_hw1/B3_wake.csv
      Chạy đủ. Dừng nếu §11.7 của note chưa ghi "DUYỆT", hoặc nếu file kết quả đã có.
"""

import argparse
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy.signal import firwin2, freqz, oaconvolve, sosfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hw1_acq_sim as H  # noqa: E402

FDR = 1000
PASS_HZ = 460.0          # mép dải thông khi thiết kế; dải đặc trưng tới 450 Hz phẳng ±0.001 dB
FEAT_HI = 450.0
STOP_HZ = FDR / 2.0
KEY_IDEAL = (FDR, 1, "ideal")
CFG_IDEAL = "1000_ideal"
CFG_SINC3 = "1000_M1"
CFG_REF = f"{H.REF[0]}_M{H.REF[1]}"
MARKER = "CHẨN ĐOÁN LỌC LÝ TƯỞNG — TRẠNG THÁI KHAI TRƯỚC"
MIN_DEFICIT = 0.03        # §11.7: chỉ tính phần hồi phục khi |1 − R_sinc3| ≥ 0.03

OUT_CHAINS = os.path.join(H.BASE, "data", "results", "hw1_acq_diag_ideal_chains.csv")
OUT_SUMMARY = os.path.join(H.BASE, "data", "results", "hw1_acq_diag_ideal_summary.csv")
OUT_DECOMP = os.path.join(H.BASE, "data", "results", "hw1_acq_diag_ideal_decomp.csv")

# Nhãn cấu hình: (1000, 1, "ideal") → "1000_ideal". Hàm chain_rows của bản chính
# gọi H.cfg_name lúc chạy, nên thay ở đây là đủ; mọi cấu hình khác giữ tên cũ.
_main_cfg_name = H.cfg_name
H.cfg_name = lambda cfg: CFG_IDEAL if cfg == KEY_IDEAL else _main_cfg_name(cfg)

_IDEAL = {}


def ideal_fir():
    """FIR pha tuyến tính cùng số tap và cùng cách cài như sinc3_fir."""
    if "h" not in _IDEAL:
        _IDEAL["h"] = firwin2(H.FIR_TAPS, [0.0, PASS_HZ, STOP_HZ, H.F_GRID / 2],
                              [1.0, 1.0, 0.0, 0.0], fs=H.F_GRID)
    return _IDEAL["h"]


def acquire_with(y_grid, fdr, h, sigma_v, rng):
    """Đúng H.acquire, chỉ thay đáp ứng của bộ lọc hạ mẫu."""
    d = (len(h) - 1) // 2
    z = oaconvolve(y_grid, h, mode="full")[d:d + len(y_grid)]
    z = z[::H.F_GRID // fdr]
    z = z + rng.normal(0.0, sigma_v, size=len(z))
    code = np.clip(np.round(np.clip(z, -H.CLIP, H.CLIP) / H.LSB), -2 ** 23, 2 ** 23 - 1)
    return code * H.LSB


def check_ideal():
    w, r = freqz(ideal_fir(), worN=np.linspace(1, H.F_GRID / 2, 8000), fs=H.F_GRID)
    a = np.abs(r)
    pb = (w >= H.BAND_LO) & (w <= FEAT_HI)
    ripple = float(np.max(np.abs(20 * np.log10(a[pb]))))
    sb500 = float(20 * np.log10(np.max(a[w >= STOP_HZ])))
    sb520 = float(20 * np.log10(np.max(a[w >= STOP_HZ + 20])))
    s3 = 20 * np.log10(H.sinc3_mag(FEAT_HI, FDR)[0])
    assert ripple <= 0.001 and sb520 <= -60, (ripple, sb500, sb520)
    print(f"  FIR lý tưởng {H.FIR_TAPS} tap: lệch ≤ {ripple:.4f} dB trong {H.BAND_LO:g}–{FEAT_HI:g} Hz; "
          f"≤ {sb500:.1f} dB từ {STOP_HZ:g} Hz, ≤ {sb520:.1f} dB từ {STOP_HZ + 20:g} Hz "
          f"(Sinc3 1000 SPS tại 450 Hz: {s3:.2f} dB)")


def simulate_diag(x_native, fs_native, unit_to_v, segs_native, sigma, rc, seed_key):
    feats = {}
    xn = np.nan_to_num(np.asarray(x_native, dtype=float), nan=0.0)
    fo = sosfilt(H.sos_for(fs_native), xn)
    thr = H.compute_baseline_thresholds(fo, segs_native[:H.BASELINE_N],
                                        baseline_n=H.BASELINE_N)
    feats[("orig",)] = H.extract(fo, fs_native, segs_native,
                                 list(range(1, len(segs_native) + 1)), thr)
    y_grid = H.to_grid(xn * unit_to_v, fs_native, rc)
    for fdr, key, h in ((2000, (2000, 1), None), (FDR, (FDR, 1), None),
                        (FDR, KEY_IDEAL, ideal_fir())):
        # Cùng SeedSequence như H.simulate_chain → cùng một chuỗi nhiễu ở mỗi f_DR.
        rng = np.random.default_rng(np.random.SeedSequence(list(seed_key) + [fdr]))
        y = (H.acquire(y_grid, fdr, sigma[fdr], rng) if h is None
             else acquire_with(y_grid, fdr, h, sigma[fdr], rng))
        segs = H.map_segs(segs_native, fs_native, fdr, len(y))
        feats[key], _ = H.run_schedule(y, fdr, segs, 1, 0, H.t_iir_samples(fdr),
                                       H.sos_for(fdr))
    lost = {k: 0 for k in feats}
    return feats, lost


def run(mode, sigma, rc):
    rows = []
    t0 = time.time()
    an = H.zenodo_sets()
    keys = an[["subject", "trial", "N_total"]].drop_duplicates(["subject", "trial"])
    if mode == "smoke":
        keys = keys.head(1)
    for i, k in enumerate(keys.itertuples()):
        s, tr, n_total = int(k.subject), int(k.trial), int(k.N_total)
        _, x, _, segs = H.zenodo_native(s, tr)
        feats, lost = simulate_diag(x, H.FS_ZEN, 1.0, segs, sigma, rc, (H.SEED, 1, s, tr, 0))
        rows += H.chain_rows("zenodo", f"Z_S{s:02d}_T{tr:02d}", s, n_total,
                             range(1, n_total + 1), feats, lost)
        if mode != "smoke" and (i + 1) % 20 == 0:
            print(f"  Zenodo {i + 1}/{len(keys)} set ({time.time() - t0:.0f} s)")
    rb, u = H.wsd_sets()
    trials = u[["subject", "task_code"]].drop_duplicates().sort_values(["subject", "task_code"])
    if mode == "smoke":
        trials = trials.head(1)
    for i, tr in enumerate(trials.itertuples()):
        s, tc = int(tr.subject), tr.task_code
        segs = H.wsd_segs(rb, s, tc)
        ut = u[(u.subject == s) & (u.task_code == tc)]
        for m in sorted(ut.muscle.unique()):
            reps = ut[ut.muscle == m]["rep_idx"].astype(int).values
            feats, lost = simulate_diag(H.read_emg(tc, s, m), H.FS_WSD, 1e-3, segs, sigma, rc,
                                        (H.SEED, 2, s, H.TASK_CODES.index(tc) + 1,
                                         H.MUSCLES.index(m) + 1))
            rows += H.chain_rows("wsd", f"W_S{s:02d}_{tc}_{m}", s, len(segs), reps, feats, lost)
        if mode != "smoke" and (i + 1) % 40 == 0:
            print(f"  WSD {i + 1}/{len(trials)} trial ({time.time() - t0:.0f} s)")
    print(f"  Thời gian chạy chuỗi: {time.time() - t0:.0f} s")
    return pd.DataFrame(rows)


def check_against_main(chains):
    """2000_M1 và 1000_M1 tính lại phải trùng bit với bản chạy chính."""
    main = pd.read_csv(H.OUT_CHAINS, usecols=["dataset", "chain", "index", "cfg", "s", "se", "rho"],
                       float_precision="round_trip")
    n = 0
    for cfg in (CFG_REF, CFG_SINC3):
        a = chains[chains.cfg == cfg].set_index(["dataset", "chain", "index"])[["s", "se", "rho"]]
        b = main[main.cfg == cfg].set_index(["dataset", "chain", "index"])[["s", "se", "rho"]]
        b = b.loc[a.index]
        for c in ("s", "se", "rho"):
            assert np.array_equal(a[c].values, b[c].values, equal_nan=True), f"{cfg}/{c} lệch bản chính"
        n += len(a)
    print(f"  {CFG_REF} và {CFG_SINC3} trùng bit với {os.path.relpath(H.OUT_CHAINS, H.BASE)} "
          f"({n} hàng × s, SE, ρ)")


def decomp(summ):
    """§11.7: phần hụt của Sinc3 được lọc lý tưởng hồi phục, chỉ số chính."""
    out = []
    for (ds, c), g in summ[summ["index"].isin(H.PRIMARY)].groupby(["dataset", "index"]):
        rs = float(g[g.cfg == CFG_SINC3].R_slope.iloc[0])
        gi = g[g.cfg == CFG_IDEAL].iloc[0]
        frac = (gi.R_slope - rs) / (1 - rs) if abs(1 - rs) >= MIN_DEFICIT else np.nan
        if np.isnan(frac):
            read = "không tính (|1 − R_sinc3| < 0.03)"
        elif frac >= 2 / 3:
            read = "chủ yếu do Sinc3"
        elif frac <= 1 / 3:
            read = "chủ yếu không do Sinc3"
        else:
            read = "cả hai"
        out.append(dict(dataset=ds, index=c, R_sinc3=rs, R_ideal=gi.R_slope,
                        R_ideal_lo=gi.R_lo, R_ideal_hi=gi.R_hi, frac_recovered=frac,
                        reading=read))
    return pd.DataFrame(out)


def prereg_approved():
    with open(H.NOTE, encoding="utf-8") as fh:
        for line in fh:
            if MARKER in line:
                return "DUYỆT" in line and "CHỜ DUYỆT" not in line
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--noise-csv")
    ap.add_argument("--twake-csv")
    a = ap.parse_args()
    rc = H.rc_ba(47.0)
    print(f"HW-1 chẩn đoán lọc lý tưởng | {FDR} SPS | seed {H.SEED}\n")
    check_ideal()
    if a.check:
        return 0
    if not (a.noise_csv and a.twake_csv):
        raise SystemExit("Cần --noise-csv và --twake-csv (σ dùng đúng như bản chạy chính).")
    sigma, _ = H.load_bench(a.noise_csv, a.twake_csv)

    if a.smoke:
        chains = run("smoke", sigma, rc)
        assert sorted(chains.cfg.unique()) == sorted(["orig", CFG_REF, CFG_SINC3, CFG_IDEAL])
        check_against_main(chains)
        theory = pd.DataFrame(columns=["dataset", "chain", "subject", "index", "M",
                                       "e_abs", "abs_s_ref"])
        summ = H.summarize(chains, theory, n_boot=200)
        assert len(decomp(summ)) == len(H.PRIMARY) * 2
        print("── SMOKE OK (không in độ dốc hay R) ──")
        return 0

    if not prereg_approved():
        raise SystemExit("DỪNG: §11.7 của note chưa ghi DUYỆT. Duyệt dự đoán trước, chạy sau.")
    for p in (OUT_CHAINS, OUT_SUMMARY, OUT_DECOMP):
        if os.path.exists(p):
            raise FileExistsError(f"DỪNG: {p} đã tồn tại. Không ghi đè.")
    chains = run("full", sigma, rc)
    check_against_main(chains)
    theory = pd.DataFrame(columns=["dataset", "chain", "subject", "index", "M",
                                   "e_abs", "abs_s_ref"])
    summ = H.summarize(chains, theory, n_boot=H.N_BOOT)
    dec = decomp(summ)
    print("\n── Chẩn đoán (mô tả, không phán quyết): R_slope so với 2000_M1 ──")
    for r in dec.itertuples():
        f = "—" if np.isnan(r.frac_recovered) else f"{r.frac_recovered:+.2f}"
        print(f"  {r.dataset:7s} {r.index:9s} Sinc3 {r.R_sinc3:.3f} | lý tưởng {r.R_ideal:.3f} "
              f"[{r.R_ideal_lo:.3f}, {r.R_ideal_hi:.3f}] | phần hồi phục {f} | {r.reading}")
    chains.to_csv(OUT_CHAINS, index=False)
    summ.to_csv(OUT_SUMMARY, index=False)
    dec.to_csv(OUT_DECOMP, index=False)
    print(f"\nĐã ghi:\n  {OUT_CHAINS}\n  {OUT_SUMMARY}\n  {OUT_DECOMP}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
