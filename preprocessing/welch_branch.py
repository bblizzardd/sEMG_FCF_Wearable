"""
Điểm 3: ZC có thật sự hơn MNF, hay chỉ hơn một MNF bị ước lượng tồi?
=====================================================================
MNF trong pipeline được tính từ periodogram FFT KHÔNG CỬA SỔ — ước lượng phổ
có phương sai cao và không nhất quán (phương sai không giảm khi tăng độ dài
đoạn). ZC thì không phụ thuộc vào bất kỳ lựa chọn ước lượng phổ nào.

Vậy rho −0.615 của ZC so với −0.551 của MNF có hai cách giải thích:
  (a) ZC thật sự mang thông tin tốt hơn, hoặc
  (b) MNF đang bị ước lượng tồi và ZC chỉ đang thắng một MNF yếu.

Script chạy lại toàn bộ đặc trưng miền tần số bằng Welch (Hamming 256 ms,
overlap 50% — đúng đặc tả mục 5.3) rồi so ba thứ:

  1. rho per-trial: ZC vs MNF-FFT vs MNF-Welch
  2. ĐỘ GỒ GHỀ của chuỗi đặc trưng qua các rep: std(diff)/std. Đây là phép
     kiểm TRỰC TIẾP cho giả thuyết (b) — một ước lượng nhiều phương sai sẽ
     nhảy mạnh giữa hai rep liền kề dù trạng thái cơ thay đổi chậm. Nếu
     Welch làm giảm độ gồ ghề thì (b) có cơ sở.
  3. LOSO A4: FD-classic dưới FFT vs dưới Welch, so với TD-cheap.

Đánh đổi của Welch ở đây: nperseg = 322 mẫu → phân giải tần số ~3.9 Hz, so
với ~1.5 Hz của FFT trên cả đoạn. Tức Welch đổi phân giải lấy phương sai
thấp hơn. Chính sự đánh đổi đó là thứ đang được kiểm.

Output: data/processed/welch_spectral_features.csv   (giữ v2 nguyên vẹn)
        data/results/welch_branch_comparison.csv

Usage:
    python welch_branch.py              # tính feature + phân tích
    python welch_branch.py --analyze    # chỉ phân tích (dùng file đã có)
"""

import argparse
import os
import re
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import signal
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from eval_protocols import compare_paired, run_loso
from extra_features import EXTRA_BASE_COLS, compute_psd, spectral_features
from iqr_filter import filter_outlier_trials
from n1_features import apply_N1_zscore
from rep_segmentation import segment_reps

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMG_DIR = os.path.join(BASE, "dataset", "sEMG_data")
V2_CSV = os.path.join(BASE, "data", "processed", "per_cycle_features_v2.csv")
WELCH_CSV = os.path.join(BASE, "data", "processed", "welch_spectral_features.csv")
RESULTS_DIR = os.path.join(BASE, "data", "results")

EMG_INDEX = [1, 3, 5, 7]
TIME_INDEX = [0, 2, 4, 6]
SAMPLE_FREQ = 1259
PRIME_MOVER = {1: 1, 2: 0, 3: 3, 4: 2, 5: 0, 6: 1, 7: 2, 8: 3, 9: 1, 10: 0, 11: 3, 12: 2}

FD_NAMES = ["MNF", "MDF", "TP", "PKF", "LFHF", "FInsm5", "SpecEnt", "SM1", "SM2", "SM3"]
STATS = ("max", "min", "mean")
TARGET = "FCF"
RF_KWARGS = {"n_estimators": 200, "max_depth": 10, "n_jobs": -1, "random_state": 42}

# Cột Welch mang hậu tố _W để không bao giờ lẫn với cột FFT của v2
WELCH_COLS = [f"{n}_{s}_W" for n in FD_NAMES for s in STATS]


def extract_welch_per_rep(filtered, time_arr, fs, segments, subject, trial):
    """
    Tính 10 đặc trưng miền tần số bằng Welch cho từng rep.

    Tái hiện CHÍNH XÁC sơ đồ chia rep của notebook (cùng điều kiện bỏ rep,
    cùng cách chia 3 phần, cùng `rep_idx = k+1` theo enumerate trên toàn bộ
    segments) để ghép 1:1 với v2 theo (subject, trial, rep_idx).
    """
    rows = []
    for k, (s, e) in enumerate(segments):
        seg = filtered[s:e]
        if len(seg) < int(fs * 0.5):
            continue
        third = len(seg) // 3
        if third < 16:
            continue
        thirds = [seg[:third], seg[third : 2 * third], seg[2 * third :]]

        collected = {n: [] for n in FD_NAMES}
        for part in thirds:
            if len(part) < 16:
                continue
            freqs, pxx = compute_psd(part, fs, psd_method="welch", density=True)
            feats = spectral_features(freqs, pxx)
            for n in FD_NAMES:
                if np.isfinite(feats[n]):
                    collected[n].append(feats[n])

        row = {}
        for n, vals in collected.items():
            if vals:
                row[f"{n}_max_W"] = float(np.max(vals))
                row[f"{n}_min_W"] = float(np.min(vals))
                row[f"{n}_mean_W"] = float(np.mean(vals))
        if not row:
            continue
        row.update({"subject": subject, "trial": trial, "rep_idx": k + 1})
        rows.append(row)

    return pd.DataFrame(rows)


def build_welch_table():
    print("=" * 74)
    print("Tính đặc trưng miền tần số bằng Welch (Hamming 256 ms, overlap 50%)")
    print("=" * 74)

    b, a = signal.butter(4, [20, 450], btype="bandpass", fs=SAMPLE_FREQ)
    frames = []

    for subj in range(1, 14):
        subj_dir = os.path.join(EMG_DIR, f"subject_{subj}")
        if not os.path.exists(subj_dir):
            continue
        files = sorted(
            [f for f in os.listdir(subj_dir) if f.endswith(".csv")],
            key=lambda x: int(re.findall(r"\d+", x)[-1]),
        )
        n = 0
        for fname in files:
            trial = int(re.findall(r"\d+", fname)[0])
            if trial not in PRIME_MOVER:
                continue
            idx = PRIME_MOVER[trial]
            raw = pd.read_csv(os.path.join(subj_dir, fname)).values
            t = raw[:, TIME_INDEX[idx]].astype(float)
            emg = raw[:, EMG_INDEX[idx]].astype(float)
            filtered = signal.filtfilt(b, a, np.nan_to_num(emg, nan=0.0))
            segments, _, _, _ = segment_reps(filtered, t, SAMPLE_FREQ)
            if len(segments) < 3:
                continue
            w = extract_welch_per_rep(filtered, t, SAMPLE_FREQ, segments, subj, trial)
            if not w.empty:
                frames.append(w)
                n += len(w)
        print(f"  subject_{subj}: {n} reps")

    out = pd.concat(frames, ignore_index=True)
    out.to_csv(WELCH_CSV, index=False)
    print(f"\nĐã ghi → {WELCH_CSV}  ({len(out)} reps × {len(out.columns)} cột)")
    return out


def roughness(series):
    """
    std(hiệu liên tiếp) / std(chuỗi) — đo độ gồ ghề của chuỗi đặc trưng.

    Trạng thái mỏi của cơ thay đổi CHẬM, nên một ước lượng tốt phải cho chuỗi
    trơn. Giá trị cao = ước lượng nhiều phương sai (nhảy mạnh giữa hai rep
    liền kề). Đây là phép kiểm trực tiếp cho giả thuyết "MNF bị ước lượng tồi",
    độc lập hoàn toàn với tương quan so target.
    """
    v = np.asarray(series, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) < 3:
        return np.nan
    sd = np.std(v)
    if sd <= 1e-12:
        return np.nan
    return float(np.std(np.diff(v)) / sd)


def analyze():
    print("\n" + "=" * 74)
    print("PHÂN TÍCH: ZC vs MNF-FFT vs MNF-Welch")
    print("=" * 74)

    v2 = pd.read_csv(V2_CSV)
    welch = pd.read_csv(WELCH_CSV)
    df = v2.merge(welch, on=["subject", "trial", "rep_idx"], how="left")
    if len(df) != len(v2):
        raise SystemExit(f"Merge làm đổi số hàng: {len(v2)} → {len(df)}")

    n_gap = int(df[WELCH_COLS].isna().all(axis=1).sum())
    print(f"\nGhép: {len(df)} hàng, {n_gap} hàng thiếu cột Welch "
          f"({n_gap / len(df) * 100:.2f}%)")

    df = filter_outlier_trials(df, min_reps=10, verbose=False)
    groups = [g for _, g in df.groupby(["subject", "trial"])]
    print(f"Sau IQR filter: {len(df)} reps, {len(groups)} trials")

    # ── 1. rho per-trial ───────────────────────────────────────────────────
    print("\n--- 1. Spearman rho per-trial với FCF (trung vị) ---")
    compare_cols = [
        "ZC_mean", "SSC_mean",
        "MNF_mean", "MNF_mean_W",
        "MDF_mean", "MDF_mean_W",
        "PKF_mean", "PKF_mean_W",
        "SpecEnt_mean", "SpecEnt_mean_W",
    ]
    rows = []
    for col in compare_cols:
        if col not in df.columns:
            continue
        rhos, roughs = [], []
        for g in groups:
            if g[col].notna().sum() < 10 or g[col].nunique() < 3:
                continue
            r, _ = spearmanr(g[col], g[TARGET], nan_policy="omit")
            if np.isfinite(r):
                rhos.append(r)
            rg = roughness(g.sort_values("rep_idx")[col])
            if np.isfinite(rg):
                roughs.append(rg)
        if not rhos:
            continue
        rows.append({
            "feature": col,
            "estimator": "Welch" if col.endswith("_W") else ("n/a" if "ZC" in col or "SSC" in col else "FFT"),
            "rho_median": float(np.median(rhos)),
            "rho_q1": float(np.percentile(rhos, 25)),
            "rho_q3": float(np.percentile(rhos, 75)),
            "roughness_median": float(np.median(roughs)) if roughs else np.nan,
            "n_trials": len(rhos),
        })

    res = pd.DataFrame(rows)
    print(f"\n{'feature':18s}{'ước lượng':>11s}{'rho_median':>12s}{'IQR':>17s}{'gồ ghề':>9s}")
    print("-" * 70)
    for _, r in res.iterrows():
        iqr = f"[{r['rho_q1']:+.2f},{r['rho_q3']:+.2f}]"
        print(f"{r['feature']:18s}{r['estimator']:>11s}{r['rho_median']:+12.3f}"
              f"{iqr:>17s}{r['roughness_median']:>9.3f}")

    res.to_csv(os.path.join(RESULTS_DIR, "welch_branch_comparison.csv"), index=False)

    # ── 2. Kết luận về giả thuyết "MNF bị ước lượng tồi" ───────────────────
    print("\n--- 2. Welch có làm MNF trơn hơn và mạnh hơn? ---")

    def get(col, field):
        hit = res[res["feature"] == col]
        return float(hit.iloc[0][field]) if not hit.empty else np.nan

    for base in ["MNF_mean", "MDF_mean", "PKF_mean", "SpecEnt_mean"]:
        rf, rw = get(base, "rho_median"), get(base + "_W", "rho_median")
        gf, gw = get(base, "roughness_median"), get(base + "_W", "roughness_median")
        if not np.isfinite(rw):
            continue
        print(f"  {base:14s} rho: {rf:+.3f} (FFT) -> {rw:+.3f} (Welch)  "
              f"| gồ ghề: {gf:.3f} -> {gw:.3f}")

    zc = get("ZC_mean", "rho_median")
    mnf_f, mnf_w = get("MNF_mean", "rho_median"), get("MNF_mean_W", "rho_median")
    print(f"\n  ZC_mean rho = {zc:+.3f}")
    print(f"  MNF-FFT     = {mnf_f:+.3f} | MNF-Welch = {mnf_w:+.3f}")
    if abs(mnf_w) >= abs(zc):
        print("  -> MNF-Welch ĐUỔI KỊP/VƯỢT ZC: vấn đề nằm ở ƯỚC LƯỢNG PHỔ,")
        print("     không phải ở loại đặc trưng. Luận điểm 'ZC hơn MNF' KHÔNG đứng;")
        print("     phải phát biểu lại thành 'ZC đạt mức MNF ước lượng tốt, với chi phí thấp hơn'.")
    else:
        print("  -> ZC VẪN hơn MNF ngay cả khi MNF được ước lượng bằng Welch.")
        print("     Luận điểm N5 đứng được: ưu thế của ZC không phải do MNF bị ước lượng tồi.")

    # ── 3. LOSO A4: FD-classic FFT vs Welch vs TD-cheap ────────────────────
    print("\n--- 3. LOSO: FD-classic (FFT) vs FD-classic (Welch) vs TD-cheap ---")
    # Phải chuẩn hoá N1 cho CẢ 42 cột mới LẪN 30 cột Welch.
    # v2.csv chỉ mang sẵn _N1 của 12 cột cũ (do notebook sinh ra); nếu chỉ N1
    # các cột Welch thì nhóm TD-cheap chỉ còn đúng 3 cột RMS_*_N1 tồn tại và
    # phép so "TD-cheap vs FD" biến thành "RMS vs 9 đặc trưng phổ" — sai hẳn
    # câu hỏi. 12 cột cũ KHÔNG tính lại để giữ trùng khít với v1.
    need_n1 = [c for c in EXTRA_BASE_COLS + WELCH_COLS if c in df.columns]
    df = apply_N1_zscore(df, cols=need_n1, baseline_n=3, report=False)

    missing = [c for c in ([f"{n}_{s}_N1" for n in FD_NAMES for s in STATS]
                           + [f"{n}_{s}_N1" for n in
                              ["RMS", "MAV", "ZC", "SSC", "WAMP", "DASDV"] for s in STATS])
               if c not in df.columns]
    if missing:
        raise SystemExit(f"Thiếu cột _N1 sau chuẩn hoá: {missing[:8]}")

    fd_fft = [f"{n}_{s}_N1" for n in ["MNF", "MDF", "TP"] for s in STATS]
    fd_w = [f"{n}_{s}_W_N1" for n in ["MNF", "MDF", "TP"] for s in STATS]
    td_cheap = [f"{n}_{s}_N1" for n in ["RMS", "MAV", "ZC", "SSC", "WAMP", "DASDV"] for s in STATS]
    fd_w_full = [f"{n}_{s}_W_N1" for n in FD_NAMES for s in STATS]

    configs = {
        "FD-classic FFT": fd_fft,
        "FD-classic Welch": fd_w,
        "FD-full Welch": fd_w_full,
        "TD-cheap (khong FFT)": td_cheap,
    }

    results = {}
    for name, cols in configs.items():
        cols = [c for c in cols if c in df.columns]
        if not cols:
            print(f"  {name}: thiếu cột, bỏ qua")
            continue
        r = run_loso(RandomForestRegressor, cols, TARGET, df, model_kwargs=RF_KWARGS)
        results[name] = r
        print(f"  {name:24s} {len(cols):3d} feat  RMSE = {r['rmse'].mean():6.2f}% "
              f"± {r['rmse'].std():.2f}")

    if "FD-classic FFT" in results and "FD-classic Welch" in results:
        print("\n  Welch có cải thiện bộ phổ kinh điển không?")
        compare_paired(results["FD-classic FFT"], results["FD-classic Welch"],
                       "FD-FFT", "FD-Welch")
    if "TD-cheap (khong FFT)" in results and "FD-classic Welch" in results:
        print("\n  TD-cheap so với bộ phổ ước lượng TỐT (Welch):")
        cmp = compare_paired(results["FD-classic Welch"], results["TD-cheap (khong FFT)"],
                             "FD-Welch", "TD-cheap")
        td = results["TD-cheap (khong FFT)"]["rmse"].mean()
        fw = results["FD-classic Welch"]["rmse"].mean()
        if td < fw and cmp["significant"]:
            print(f"  -> TD-cheap THẮNG bộ phổ Welch {fw - td:.2f}pp có ý nghĩa"
                  " — NHƯNG nó có 18 feature so với 9, nên xem mục 4 trước khi kết luận.")
        elif not cmp["significant"]:
            print("  -> Không khác biệt có ý nghĩa: TD-cheap tương đương bộ phổ Welch.")
        else:
            print("  -> TD-cheap KÉM bộ phổ Welch có ý nghĩa → luận điểm bỏ FFT YẾU ĐI.")

    # ── 4. Cùng số chiều: 9 feature TD vs 9 feature FD ─────────────────────
    # Bẫy số chiều đã gặp ở điểm 1 áp dụng y nguyên ở đây: TD-cheap có 18 cột
    # còn FD-classic chỉ 9. Random Forest gần như luôn lợi khi tăng số chiều,
    # nên phải khớp số chiều trước khi nói "bỏ được FFT".
    print("\n--- 4. CÙNG SỐ CHIỀU: 9 TD vs 9 FD (chọn trong fold) ---")
    from feature_selection import run_loso_in_fold_selection

    res_td9, log_td9 = run_loso_in_fold_selection(
        RandomForestRegressor, td_cheap, TARGET, df, k=9, model_kwargs=RF_KWARGS
    )
    print(f"  TD top-9 (trong fold)    RMSE = {res_td9['rmse'].mean():6.2f}% "
          f"± {res_td9['rmse'].std():.2f}")
    for name in ["FD-classic FFT", "FD-classic Welch"]:
        if name in results:
            print(f"  {name:24s} RMSE = {results[name]['rmse'].mean():6.2f}% "
                  f"± {results[name]['rmse'].std():.2f}")

    for name in ["FD-classic FFT", "FD-classic Welch"]:
        if name in results:
            c = compare_paired(results[name], res_td9, name, "TD-top9")
            d = results[name]["rmse"].mean() - res_td9["rmse"].mean()
            if d > 0 and c["significant"]:
                print(f"    -> TD-top9 thắng {name} {d:.2f}pp ở CÙNG số chiều.")
            elif not c["significant"]:
                print(f"    -> TD-top9 TƯƠNG ĐƯƠNG {name} ở cùng số chiều.")
            else:
                print(f"    -> TD-top9 kém {name} {-d:.2f}pp ở cùng số chiều.")

    print("\n  Feature TD được chọn ổn định nhất:")
    print(log_td9.head(10).to_string(index=False))

    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyze", action="store_true",
                    help="chỉ phân tích, dùng welch_spectral_features.csv đã có")
    args = ap.parse_args()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    if not args.analyze or not os.path.exists(WELCH_CSV):
        build_welch_table()
    return analyze()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
