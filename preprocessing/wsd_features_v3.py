"""
T3 — Bộ đặc trưng v3 cho WSD4FEDSRM (module trích xuất)
========================================================
54 đại lượng nền = 12 F0 + 42 EXTRA_BASE_COLS, lọc IIR NHÂN QUẢ, ngưỡng từ rep neo.

Khoá bởi T0 §2.2 + `DECISION_NOTES_wsd_n1a_ratio.md`:
  - bandpass 20-450 Hz bằng `sosfilt` (NHÂN QUẢ, KHÔNG filtfilt)
  - ngưỡng ZC/SSC/WAMP từ `compute_baseline_thresholds` (3 rep neo), KHÔNG từ cả trial
  - N1-A-ratio : x / mu_MVIC   (mu = trung bình CỦA CẢ HAI lần đo MVIC)
  - N1-B-ratio : x / xbar_{1:3}
  - N1-B z-score giữ làm cấu hình phụ (nối với kết quả Zenodo)

CẢNH BÁO THỨ TỰ ĐỐI SỐ — lỗi im lặng cùng họ với bug epsilon 1e-9:
    notebook   : mean_frequency(power_spectrum, frequencies)   <- POWER TRƯỚC
    extra_features: mean_frequency(freqs, pxx)                 <- FREQS TRƯỚC
Module này dùng đúng quy ước NOTEBOOK. `selftest_mnf()` kiểm bằng tín hiệu tổng
hợp có MNF biết trước và PHẢI chạy trước khi sinh file v3 [T0 §7].

Pipeline: wsd_v3_features / T0-2026-09-18 + n1a_ratio
"""

import os
import sys

import numpy as np
import pandas as pd
from scipy.fft import fft, fftfreq
from scipy.signal import butter, sosfilt

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wsd_loader import (  # noqa: E402
    BASE, MUSCLES, SIGNAL_DIR, FS_EMG, TASK_MAP, read_emg,
)
from extra_features import (  # noqa: E402
    EXTRA_BASE_COLS, compute_baseline_thresholds, extract_extra_per_rep,
)
from n1_features import F0_COLS  # noqa: E402

PIPELINE = "wsd_v3_features / T0-2026-09-18 + n1a_ratio"

BAND = (20.0, 450.0)
BUTTER_ORDER = 4
BASELINE_N = 3
MVIC_WIN_S = 3.0          # khớp độ dài rep đo được (3.010 s)

TASK_CODE_TO_INT = {c: i + 1 for i, (c, _, _) in enumerate(TASK_MAP.values())}

MVIC_FOLDERS = {
    "IR": ["MVIC force internal rotation first", "MVIC force internal rotation second"],
    "ER": ["MVIC force external rotation first", "MVIC force external rotation second"],
}

_SOS = butter(BUTTER_ORDER, [BAND[0] / (FS_EMG / 2), BAND[1] / (FS_EMG / 2)],
              btype="band", output="sos")


def causal_filter(x):
    """Lọc NHÂN QUẢ [T0 §2.2]. sosfilt, không sosfiltfilt."""
    return sosfilt(_SOS, np.nan_to_num(np.asarray(x, dtype=float), nan=0.0))


# ── Helper phổ — ĐÚNG quy ước notebook (power trước, freqs sau) ──────────────
def mean_frequency(power_spectrum, frequencies):
    if len(power_spectrum) == 0:
        return np.nan
    tp = float(np.sum(power_spectrum))
    if tp == 0:
        return np.nan
    return float(np.sum(frequencies * power_spectrum) / tp)


def median_frequency(power_spectrum, frequencies):
    if len(power_spectrum) == 0:
        return np.nan
    cum = np.cumsum(power_spectrum)
    if cum[-1] == 0:
        return np.nan
    idx = int(np.where(cum >= cum[-1] / 2.0)[0][0])
    return float(frequencies[idx])


def total_power(power_spectrum):
    return float(np.sum(power_spectrum))


def selftest_mnf():
    """
    [T0 §7] Test đơn vị chặn lỗi thứ tự đối số.

    Tín hiệu tổng hợp: hai sine 100 Hz và 300 Hz biên độ bằng nhau -> MNF phải
    bằng 200 Hz. Gọi NHẦM thứ tự sẽ ra một con số khác hẳn và test dừng script.
    """
    fs = FS_EMG
    t = np.arange(0, 2.0, 1.0 / fs)
    x = np.sin(2 * np.pi * 100 * t) + np.sin(2 * np.pi * 300 * t)
    fv = fft(x - x.mean())
    fr = fftfreq(len(x), 1.0 / fs)
    band = (fr >= BAND[0]) & (fr <= BAND[1])
    pf, pp = fr[band], np.abs(fv[band]) ** 2
    mnf = mean_frequency(pp, pf)
    swapped = mean_frequency(pf, pp)      # cố ý gọi sai để chứng minh test phân biệt được
    assert abs(mnf - 200.0) < 1.0, f"MNF selftest FAIL: {mnf} (cần ~200 Hz)"
    assert abs(swapped - 200.0) > 10.0, (
        "MNF selftest vô dụng: gọi sai thứ tự vẫn ra ~200 Hz")
    return mnf, swapped


# ── 12 đại lượng F0, tái hiện chính xác cell 11 của notebook ────────────────
def f0_per_rep(filtered, time_arr, fs, rep_segments):
    """
    Trả về list[dict] 12 cột F0 + rep_idx, theo ĐÚNG logic notebook:
      - bỏ rep nếu len(seg) < fs*0.5 hoặc L = len(seg)//3 < 16
      - chia 3 phần, phần thứ ba nhận phần dư
      - rep_idx = k+1 theo enumerate trên TOÀN BỘ rep_segments
    """
    rows = []
    for k, (s, e) in enumerate(rep_segments):
        seg = filtered[s:e]
        tseg = time_arr[s:e]
        if len(seg) < int(fs * 0.5):
            continue
        L = len(seg) // 3
        if L < 16:
            continue
        thirds = [seg[:L], seg[L:2 * L], seg[2 * L:]]

        feat = {}
        for fname in ("MNF", "MDF", "TP", "RMS"):
            vals = []
            for th in thirds:
                if len(th) < 16:
                    continue
                if fname == "RMS":
                    vals.append(float(np.sqrt(np.mean(th ** 2))))
                    continue
                fv = fft(th - np.mean(th))
                fr = fftfreq(len(th), 1.0 / fs)
                band = (fr >= BAND[0]) & (fr <= BAND[1])
                pf, pp = fr[band], np.abs(fv[band]) ** 2
                if len(pp) == 0:
                    continue
                if fname == "TP":
                    vals.append(total_power(pp))
                elif fname == "MNF":
                    vals.append(mean_frequency(pp, pf))
                elif fname == "MDF":
                    vals.append(median_frequency(pp, pf))
            if vals:
                feat[f"{fname}_max"] = float(np.max(vals))
                feat[f"{fname}_min"] = float(np.min(vals))
                feat[f"{fname}_mean"] = float(np.mean(vals))
        if not feat:
            continue
        feat["rep_idx"] = k + 1
        feat["rep_duration_s"] = float(tseg[-1] - tseg[0])
        feat["rep_start_s"] = float(tseg[0])
        rows.append(feat)
    return rows


def all54_on_segments(filtered, time_arr, fs, seg_idx, subject, trial_int,
                      thresholds=None):
    """
    12 F0 + 42 EXTRA trên cùng một danh sách segment.

    `thresholds=None` → tính từ BASELINE_N rep neo của chính chuỗi này.
    Truyền `thresholds` vào khi cần ĐẾM ZC/SSC/WAMP BẰNG CÙNG MỘT NGƯỠNG với một
    chuỗi khác — bắt buộc cho neo MVIC. Xem DECISION D8 ở cuối file.
    """
    f0 = pd.DataFrame(f0_per_rep(filtered, time_arr, fs, seg_idx))
    if f0.empty:
        return pd.DataFrame()
    thr = (compute_baseline_thresholds(filtered, seg_idx, baseline_n=BASELINE_N)
           if thresholds is None else thresholds)
    ex = extract_extra_per_rep(filtered, time_arr, fs, seg_idx,
                               subject=subject, trial=trial_int, thresholds=thr)
    if ex.empty:
        return pd.DataFrame()
    out = f0.merge(ex.drop(columns=[c for c in ("subject", "trial") if c in ex.columns]),
                   on="rep_idx", how="inner")
    out["sigma_baseline"] = thr.get("sigma", np.nan)
    return out


# ── Neo MVIC cho N1-A-ratio ─────────────────────────────────────────────────
def _plateau_window(env, fs, win_s=MVIC_WIN_S):
    """Chỉ số bắt đầu của cửa sổ win_s giây có RMS trung bình lớn nhất."""
    n = int(win_s * fs)
    if len(env) < n:
        return 0, len(env)
    c = np.convolve(env, np.ones(n) / n, mode="valid")
    i = int(np.argmax(c))
    return i, i + n


def mvic_anchor_mu(subject, movement, muscle, cols, thresholds):
    """
    mu của neo MVIC = TRUNG BÌNH của hai lần đo MVIC.

    `thresholds` BẮT BUỘC và phải là ngưỡng của chính working set đang chuẩn hoá
    (D8): ZC/SSC/WAMP là phép ĐẾM phụ thuộc ngưỡng, nên x/mu chỉ có nghĩa khi tử
    và mẫu đếm bằng cùng một luật.

    Mỗi lần đo: lấy cửa sổ plateau 3.0 s (RMS trung bình lớn nhất) — đúng thông
    lệ chuẩn hoá MVC của y văn, vốn lấy mức co cơ tối đa chứ không lấy trung
    bình cả trial (trial có pha nghỉ, thấp hơn plateau ~2.03 lần).

    Chỉ cần mu; KHÔNG dùng sigma, vì vùng co cơ chỉ chứa trung vị 1 cửa sổ 3 s
    nên sigma không ước lượng được (xem DECISION_NOTES_wsd_n1a_ratio.md §1).
    """
    per_trial = []
    for folder in MVIC_FOLDERS[movement]:
        p = os.path.join(SIGNAL_DIR, folder, f"Subject {subject}", "EMG data", f"{muscle}.csv")
        x = pd.read_csv(p).values[:, 0].astype(float)
        xf = causal_filter(x)
        w = int(0.2 * FS_EMG)
        env = np.sqrt(np.convolve(xf ** 2, np.ones(w) / w, mode="same"))
        s, e = _plateau_window(env, FS_EMG)
        t = np.arange(len(xf)) / FS_EMG
        df = all54_on_segments(xf, t, FS_EMG, [(s, e)], subject=subject, trial_int=0,
                               thresholds=thresholds)
        if not df.empty:
            per_trial.append(df.iloc[0])
    if not per_trial:
        return {c: np.nan for c in cols}
    m = pd.DataFrame(per_trial)
    return {c: (float(m[c].mean()) if c in m.columns else np.nan) for c in cols}


ALL54 = F0_COLS + list(EXTRA_BASE_COLS)


# ── Chế độ chẩn đoán: log(x/mu) có dùng được không ──────────────────────────
def diagnose(n_trials=12, seed=42):
    rb = pd.read_csv(os.path.join(BASE, "data", "processed", "wsd_rep_boundaries.csv"))
    keys = rb[["subject", "task_code", "movement"]].drop_duplicates().reset_index(drop=True)
    rng = np.random.default_rng(seed)
    pick = keys.iloc[rng.choice(len(keys), size=min(n_trials, len(keys)), replace=False)]

    print(f"CHẨN ĐOÁN log-ratio — {len(pick)} trial × {len(MUSCLES)} cơ | seed {seed}")
    print(f"pipeline: {PIPELINE}\n")
    mnf, swapped = selftest_mnf()
    print(f"selftest MNF: đúng thứ tự = {mnf:.2f} Hz (cần ~200) | "
          f"sai thứ tự = {swapped:.4f} → test phân biệt được\n")

    xs, mus = [], []
    for _, r in pick.iterrows():
        subj, tc, mv = int(r.subject), r.task_code, r.movement
        sub = rb[(rb.subject == subj) & (rb.task_code == tc)]
        seg = [(int(round(a * FS_EMG)), int(round(b * FS_EMG)))
               for a, b in zip(sub.rep_start_s, sub.rep_end_s)]
        for m in MUSCLES:
            xf = causal_filter(read_emg(tc, subj, m))
            t = np.arange(len(xf)) / FS_EMG
            # D8: MỘT ngưỡng duy nhất, từ rep neo của working set, dùng cho CẢ
            # tử số (rep) lẫn mẫu số (neo MVIC).
            thr = compute_baseline_thresholds(xf, seg, baseline_n=BASELINE_N)
            d = all54_on_segments(xf, t, FS_EMG, seg, subj, TASK_CODE_TO_INT[tc],
                                  thresholds=thr)
            if d.empty:
                continue
            xs.append(d[[c for c in ALL54 if c in d.columns]])
            mus.append(pd.Series(mvic_anchor_mu(subj, mv, m, ALL54, thresholds=thr)))
    X = pd.concat(xs, ignore_index=True)
    MU = pd.DataFrame(mus)
    cols = [c for c in ALL54 if c in X.columns]

    # Tỉ số tính THEO TỪNG (trial, cơ): mỗi nhóm có neo MVIC riêng của nó.
    R = pd.concat([g[cols].div(pd.Series(mu).reindex(cols)) for g, mu in zip(xs, mus)],
                  ignore_index=True)

    print(f"{len(X)} hàng rep × {len(cols)} cột | {len(MU)} neo MVIC\n")

    # ── Bảng 1: điều kiện dùng log, đo trên CHÍNH TỈ SỐ ─────────────────────
    print("BẢNG 1 — điều kiện log, đo trên tỉ số r = x/mu (không phải trên x, mu riêng lẻ)")
    print(f"{'cột':14s} {'%x<=0':>7s} {'%mu<=0':>7s} {'min(r)':>10s} {'p1(r)':>9s} "
          f"{'median':>9s} {'max(r)':>10s} {'%r<=0':>7s}  log?")
    bad = []
    for c in cols:
        xv, mv_ = X[c].values, MU[c].values
        rv = R[c].replace([np.inf, -np.inf], np.nan).dropna().values
        fx = 100.0 * np.mean(xv <= 0)
        fm = 100.0 * np.mean(mv_ <= 0)
        fr = 100.0 * np.mean(rv <= 0) if len(rv) else 100.0
        ok = (fx == 0) and (fm == 0) and (fr == 0) and len(rv) == len(R)
        if not ok:
            bad.append(c)
        print(f"{c:14s} {fx:6.2f}% {fm:6.2f}% {np.nanmin(rv):10.4g} "
              f"{np.nanpercentile(rv,1):9.4g} {np.nanmedian(rv):9.4g} "
              f"{np.nanmax(rv):10.4g} {fr:6.2f}%  {'OK' if ok else 'KHÔNG'}")

    print(f"\nSố cột KHÔNG dùng log được: {len(bad)}/{len(cols)}")
    if bad:
        print("  " + ", ".join(bad))
    print("QUY TẮC (khai trước): có giá trị ≤ 0 ở x, mu, HOẶC ở tỉ số r → log KHÔNG dùng được.")
    print(f"KẾT LUẬN: {'log(x/mu) DÙNG ĐƯỢC' if not bad else 'DÙNG RATIO THÔ'}")

    # ── Bảng 2: kiểm bão hoà 9 cột ngưỡng (cam kết trong D8) ───────────────
    thr_cols = [f"{n}_{s}" for n in ("ZC", "SSC", "WAMP") for s in ("max", "min", "mean")]
    n_third = int(np.nanmedian(X["rep_duration_s"]) * FS_EMG / 3) if "rep_duration_s" in X else 1000
    print(f"\nBẢNG 2 — bão hoà 9 cột ngưỡng [D8]. Trần xấp xỉ = {n_third} mẫu/phần-ba")
    print(f"{'cột':14s} {'max(x)':>10s} {'%trần(x)':>9s} {'max(mu)':>10s} {'%trần(mu)':>10s}")
    for c in thr_cols:
        if c not in X.columns:
            continue
        print(f"{c:14s} {np.nanmax(X[c]):10.1f} {100*np.nanmax(X[c])/n_third:8.1f}% "
              f"{np.nanmax(MU[c]):10.1f} {100*np.nanmax(MU[c])/n_third:9.1f}%")
    print("  (SSC so với tích hai độ dốc nên trần của nó không cùng thang — đọc ZC/WAMP là chính)")
    return X, MU, R, bad


if __name__ == "__main__":
    diagnose()

# ── DECISION D8 — CẦN PHÊ CHUẨN ─────────────────────────────────────────────
# Câu hỏi mà T0 §2.2 và note N1-A-ratio đều không nói: khi tính 54 đại lượng
# trên cửa sổ neo MVIC, ZC/SSC/WAMP đếm theo NGƯỠNG NÀO?
#
# ZC/SSC/WAMP là phép đếm số lần vượt ngưỡng, nên giá trị của chúng phụ thuộc
# trực tiếp vào ngưỡng. Neo MVIC là co cơ tối đa nên biên độ lớn hơn hẳn working
# set; nếu mỗi bên tự lấy ngưỡng theo sigma của chính mình thì tử số và mẫu số
# được đếm bằng HAI luật khác nhau và tỉ số x/mu của 9 cột đó không còn diễn
# giải được. Đây là lỗi về tính nhất quán đơn vị, không phải lựa chọn sở thích.
#
# Đã chọn: MỘT ngưỡng duy nhất cho cả tử lẫn mẫu, lấy từ 3 rep neo của WORKING
# SET (`compute_baseline_thresholds`). Thoả §2.2 (ngưỡng từ rep neo, không từ cả
# trial) và thoả quy tắc "mọi đại lượng phải tính được tại thời điểm suy luận":
# thiết bị có cả rep neo lẫn bản ghi MVIC đầu buổi.
#
# Hệ quả phải khai: ngưỡng đặt theo biên độ working set, áp lên tín hiệu MVIC
# biên độ lớn hơn, nên ZC/SSC/WAMP của neo sẽ bão hoà cao. Phải kiểm phân bố 9
# cột này trước khi đưa vào cấu hình headline.
