"""
HW-1 — Mô hình năng lượng và thời lượng pin chính thức từ số đo trên bàn
========================================================================
Khoá bởi: handoff/DECISION_NOTES_hw1_acq.md (§5, §9, §10)
Đọc trực tiếp từ các file CSV đo bàn trong `data/bench_hw1/`:
  - B2_afe_current.csv   (dòng board ADS1292R ở 5 trạng thái; tách lớp Board / Chip)
  - B3_wake_summary.csv  (T_wake, Q_wake vượt nền nghỉ cho standby và power-down)
  - B4_mcu_current.csv   (dòng ESP32-S3 @ 80 MHz: active 500/1000/2000 SPS và sleep_fifo)
  - B6_imu_current.csv   (dòng IMU GY-BMI160: dùng dòng chip datasheet 0.900 mA + độ nhạy 0–1.8 mA)

Xuất:
  - data/results/hw1_energy.csv
    Chứa đầy đủ cổng điện 5% (M = 1), so sánh năng lượng chế độ nghỉ theo §9
    (I_nghỉ · T_rep + Q_wake), và dòng trung bình cùng thời lượng pin LiPo 500 mAh
    theo lưới dataset × layer × rest_mode × f_DR × M.

Chạy:
  python preprocessing/hw1_energy_model.py
"""

import argparse
import os
import sys

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(BASE, "data", "bench_hw1")
B2_CSV = os.path.join(BENCH, "B2_afe_current.csv")
B3_CSV = os.path.join(BENCH, "B3_wake_summary.csv")
B4_CSV = os.path.join(BENCH, "B4_mcu_current.csv")
B6_CSV = os.path.join(BENCH, "B6_imu_current.csv")
OUT_CSV = os.path.join(BASE, "data", "results", "hw1_energy.csv")

# Hằng số khoá trong DECISION_NOTES_hw1_acq.md (§2, §5, §9)
FDRS = (500, 1000, 2000)
MS = (1, 2, 4)
LAYERS = ("board", "chip")
REST_MODES = ("standby", "power-down")
BATTERY_MAH = 500.0
GATE_PCT = 5.0
IMU_SENS = (0.0, 1.8)

# Tập dữ liệu: (tên, N trung vị, T_rep trung vị [s]) — §2 và §9
DATASETS = (
    ("wsd", 19, 3.01),
    ("zenodo", 55, 2.87),
    ("asymp", None, 3.01),  # N -> ∞ (d_on = 1/M, n_wake/N = 1/M khi M >= 2)
)


def schedule_stats(n_med, m):
    """Quy ước B (§3 bước 6, §9): k <= 3 hoặc (k >= 4 và (k - 4) mod M == 0)."""
    if n_med is None:
        if m == 1:
            return None, 1.0, 0.0  # (N_on, d_on, wake_per_rep)
        return None, 1.0 / m, 1.0 / m
    k = np.arange(1, n_med + 1)
    act = (k <= 3) | ((k >= 4) & ((k - 4) % m == 0))
    n_on = int(act.sum())
    # Rep 1..4 nối liền nên không đánh thức; mọi rep bật k >= 5 ngay sau rep bị bỏ là đánh thức
    n_wake = int(np.sum(act[1:] & (~act[:-1])))
    return n_on, n_on / n_med, n_wake / n_med


def load_bench(b2_path, b3_path, b4_path, b6_path):
    b2 = pd.read_csv(b2_path)
    b3 = pd.read_csv(b3_path)
    b4 = pd.read_csv(b4_path)
    b6 = pd.read_csv(b6_path)

    # Kiểm tra các hàng bắt buộc
    req_b2 = {"power-down", "standby", "active_500", "active_1000", "active_2000"}
    assert req_b2.issubset(set(b2["state"])), f"B-2 thiếu trạng thái: {req_b2 - set(b2['state'])}"
    assert (b2["n_repeats"] == 3).all(), "B-2 phải có n_repeats = 3"

    req_b4 = {"active_500", "active_1000", "active_2000", "sleep_fifo"}
    assert req_b4.issubset(set(b4["state"])), f"B-4 thiếu trạng thái: {req_b4 - set(b4['state'])}"
    assert (b4["cpu_mhz"] == 80).all(), "B-4 phải ở CPU 80 MHz (§9)"
    assert (b4["n_repeats"] == 3).all(), "B-4 phải có n_repeats = 3"

    b2_idx = b2.set_index("state")
    b4_idx = b4.set_index("state")
    b6_idx = b6.set_index("state")
    assert "gyro_100hz_fifo_chip" in b6_idx.index, "B-6 thiếu dòng gyro_100hz_fifo_chip"

    b3_map = {}
    for r in b3.itertuples():
        b3_map[(int(r.fdr_sps), str(r.rest_mode))] = r
    for fdr in FDRS:
        for rm in REST_MODES:
            assert (fdr, rm) in b3_map, f"B-3 thiếu ({fdr}, {rm})"

    return b2_idx, b3_map, b4_idx, b6_idx


def compute_table(b2, b3, b4, b6):
    i_pd_board = float(b2.loc["power-down", "current_mean_ma"])
    i_imu = float(b6.loc["gyro_100hz_fifo_chip", "current_mean_ma"])
    i_mcu_sleep = float(b4.loc["sleep_fifo", "current_mean_ma"])

    # Mốc tham chiếu 2000 SPS ở M = 1 cho cổng điện 5% (§5) và tỉ lệ giảm
    m1_ref = {}
    for layer in LAYERS:
        off = i_pd_board if layer == "chip" else 0.0
        i_afe_2000 = float(b2.loc["active_2000", "current_mean_ma"]) - off
        i_mcu_2000 = float(b4.loc["active_2000", "current_mean_ma"])
        m1_ref[layer] = {
            "no_imu": i_afe_2000 + i_mcu_2000,
            "with_imu": i_afe_2000 + i_mcu_2000 + i_imu,
        }

    # Mốc M = 1 tại từng f_DR (dùng để tính % giảm của M = 2, 4 so với M = 1 ở cùng f_DR)
    m1_by_fdr = {}
    for layer in LAYERS:
        off = i_pd_board if layer == "chip" else 0.0
        for fdr in FDRS:
            i_afe = float(b2.loc[f"active_{fdr}", "current_mean_ma"]) - off
            i_mcu = float(b4.loc[f"active_{fdr}", "current_mean_ma"])
            m1_by_fdr[(layer, fdr)] = i_afe + i_mcu + i_imu

    rows = []
    for ds, n_med, t_rep in DATASETS:
        for layer in LAYERS:
            off = i_pd_board if layer == "chip" else 0.0
            for rm in REST_MODES:
                i_afe_rest = float(b2.loc[rm, "current_mean_ma"]) - off
                for fdr in FDRS:
                    i_afe_on = float(b2.loc[f"active_{fdr}", "current_mean_ma"]) - off
                    i_mcu_on = float(b4.loc[f"active_{fdr}", "current_mean_ma"])
                    q_wake_uc = float(b3[(fdr, rm)].q_wake_above_rest_mean_uc)
                    t_wake_ms = float(b3[(fdr, rm)].t_wake_median_ms)

                    # Quy tắc chế độ nghỉ §9: điện tích trên mỗi rep bị bỏ (mC)
                    # Dùng dòng AFE nghỉ (Board hoặc Chip tùy lớp) + Q_wake vượt nền
                    q_skip_afe_mc = i_afe_rest * t_rep + q_wake_uc * 1e-3

                    for m in MS:
                        n_on, d_on, wake_per_rep = schedule_stats(n_med, m)
                        n_wake = None if n_med is None else int(round(wake_per_rep * n_med))
                        # n_wake * Q_wake / T_set = (n_wake / N) * Q_wake / T_rep
                        # Đơn vị: µC / s = µA = 1e-3 mA
                        i_wake_ma = wake_per_rep * (q_wake_uc * 1e-3) / t_rep

                        i_afe_avg = d_on * i_afe_on + (1.0 - d_on) * i_afe_rest + i_wake_ma
                        i_mcu_avg = d_on * i_mcu_on + (1.0 - d_on) * i_mcu_sleep
                        i_sys_no_imu = i_afe_avg + i_mcu_avg
                        i_sys = i_sys_no_imu + i_imu

                        # % giảm so với M = 1 ở cùng f_DR (cả hệ gồm IMU)
                        drop_vs_m1 = 100.0 * (1.0 - i_sys / m1_by_fdr[(layer, fdr)])

                        # Cổng điện 5% ở M = 1: so với (2000 SPS, M = 1)
                        if m == 1:
                            drop_2000_no_imu = 100.0 * (1.0 - i_sys_no_imu / m1_ref[layer]["no_imu"])
                            drop_2000_imu = 100.0 * (1.0 - i_sys / m1_ref[layer]["with_imu"])
                            gate_pass = (drop_2000_no_imu >= GATE_PCT) if fdr < 2000 else None
                        else:
                            drop_2000_no_imu = np.nan
                            drop_2000_imu = np.nan
                            gate_pass = None

                        rows.append({
                            "dataset": ds,
                            "N_med": n_med if n_med is not None else np.nan,
                            "T_rep_s": t_rep,
                            "layer": layer,
                            "rest_mode": rm,
                            "fdr_sps": fdr,
                            "M": m,
                            "N_on": n_on if n_on is not None else np.nan,
                            "d_on": d_on,
                            "n_wake": n_wake if n_wake is not None else np.nan,
                            "t_wake_ms": t_wake_ms,
                            "q_wake_above_rest_uc": q_wake_uc,
                            "q_skip_afe_mc": q_skip_afe_mc,
                            "I_afe_avg_ma": i_afe_avg,
                            "I_mcu_avg_ma": i_mcu_avg,
                            "I_wake_avg_ma": i_wake_ma,
                            "I_imu_ma": i_imu,
                            "I_sys_no_imu_ma": i_sys_no_imu,
                            "I_sys_ma": i_sys,
                            "drop_vs_m1_pct": drop_vs_m1,
                            "one_minus_don_pct": 100.0 * (1.0 - d_on),
                            "drop_vs_2000_no_imu_pct": drop_2000_no_imu,
                            "drop_vs_2000_with_imu_pct": drop_2000_imu,
                            "gate_5pct_pass": gate_pass,
                            "battery_h_500mah": BATTERY_MAH / i_sys,
                            "battery_h_imu0": BATTERY_MAH / (i_sys_no_imu + IMU_SENS[0]),
                            "battery_h_imu1p8": BATTERY_MAH / (i_sys_no_imu + IMU_SENS[1]),
                        })

    return pd.DataFrame(rows)


def print_report(df, b2, b4):
    raw_dir = str(b2["raw_dir"].iloc[0])
    print(f"HW-1 Energy Model | B-2 source: {raw_dir} | Pin: {BATTERY_MAH:.0f} mAh\n")

    # 1. Cổng điện 5% ở M = 1 (theo §5: B-2 + B-4; kèm đối chiếu + IMU)
    print("── 1. CỔNG ĐIỆN 5% Ở M = 1 (CPU 80 MHz) ──")
    m1 = df[(df["dataset"] == "wsd") & (df["rest_mode"] == "standby") & (df["M"] == 1)]
    # Sai số chuẩn của hiệu (I_2000 - I_1000) với n = 3 cho B-2 và B-4
    se_diff_1000 = np.sqrt(
        (b2.loc["active_2000", "current_sd_ma"] ** 2 + b2.loc["active_1000", "current_sd_ma"] ** 2
         + b4.loc["active_2000", "current_sd_ma"] ** 2 + b4.loc["active_1000", "current_sd_ma"] ** 2) / 3.0
    )
    for layer in LAYERS:
        sub = m1[m1["layer"] == layer].sort_values("fdr_sps", ascending=False)
        i2000_no_imu = float(sub[sub["fdr_sps"] == 2000]["I_sys_no_imu_ma"].iloc[0])
        print(f"  Lớp {layer.upper()}:")
        for r in sub.itertuples():
            if r.fdr_sps == 2000:
                print(f"    2000 SPS: B2+B4 = {r.I_sys_no_imu_ma:.4f} mA | +IMU = {r.I_sys_ma:.4f} mA "
                      f"({r.battery_h_500mah:.2f} h) [mốc]")
            else:
                margin_ma = (i2000_no_imu - r.I_sys_no_imu_ma) - 0.05 * i2000_no_imu
                st = "ĐẠT" if r.gate_5pct_pass else "KHÔNG ĐẠT"
                extra = f" | dư = {margin_ma:+.4f} mA ({margin_ma / se_diff_1000:.2f}×SE)" if r.fdr_sps == 1000 else ""
                print(f"    {r.fdr_sps:4d} SPS: B2+B4 = {r.I_sys_no_imu_ma:.4f} mA "
                      f"(giảm {r.drop_vs_2000_no_imu_pct:.2f}%, {st}{extra}) | "
                      f"+IMU giảm {r.drop_vs_2000_with_imu_pct:.2f}% ({r.battery_h_500mah:.2f} h)")

    # 2. Quy tắc chế độ nghỉ §9: I_rest * T_rep + Q_wake
    print("\n── 2. SO SÁNH CHẾ ĐỘ NGHỈ (§9: Q_skip = I_AFE,nghỉ · T_rep + Q_wake) ──")
    for ds in ("wsd", "zenodo"):
        t_rep = float(df[df["dataset"] == ds]["T_rep_s"].iloc[0])
        sub = df[(df["dataset"] == ds) & (df["layer"] == "board") & (df["M"] == 2)]
        print(f"  {ds.upper()} (T_rep = {t_rep:.2f} s, lớp Board):")
        for fdr in FDRS:
            q_st = float(sub[(sub["fdr_sps"] == fdr) & (sub["rest_mode"] == "standby")]["q_skip_afe_mc"].iloc[0])
            q_pd = float(sub[(sub["fdr_sps"] == fdr) & (sub["rest_mode"] == "power-down")]["q_skip_afe_mc"].iloc[0])
            diff = q_st - q_pd
            print(f"    {fdr:4d} SPS: standby = {q_st:.4f} mC | power-down = {q_pd:.4f} mC "
                  f"| PD ít hơn {diff:.4f} mC ({100.0 * diff / q_st:.2f}%)")

    # Độ chênh lớn nhất về giờ pin toàn hệ giữa standby và power-down ở 2000 SPS
    s2000 = df[(df["fdr_sps"] == 2000) & (df["M"] > 1) & (df["dataset"].isin(["wsd", "zenodo"]))]
    piv = s2000.pivot(index=["dataset", "layer", "M"], columns="rest_mode", values="battery_h_500mah")
    rel_pct = 100.0 * (piv["power-down"] - piv["standby"]) / piv["standby"]
    idx_max = rel_pct.idxmax()
    print(f"  Chênh giờ pin toàn hệ lớn nhất (PD vs standby @ 2000 SPS): "
          f"+{rel_pct.loc[idx_max]:.2f}% tại {idx_max}")

    # 3. Bảng tổng hợp ở f* = 2000 SPS, nghỉ standby (RQ2/RQ3) + chấm dự đoán §7
    print("\n── 3. DÒNG TOÀN HỆ & GIỜ PIN TẠI f* = 2000 SPS (NGHỈ STANDBY, +IMU 0.9 mA datasheet) ──")
    sub2k = df[(df["fdr_sps"] == 2000) & (df["rest_mode"] == "standby")]
    for layer in LAYERS:
        print(f"  Lớp {layer.upper()}:")
        sl = sub2k[sub2k["layer"] == layer]
        for ds in ("wsd", "zenodo", "asymp"):
            for m in MS:
                if ds != "wsd" and m == 1:
                    continue
                r = sl[(sl["dataset"] == ds) & (sl["M"] == m)].iloc[0]
                lbl = f"{ds:6s} M={m} (d_on={r.d_on:.3f})"
                print(f"    {lbl:24s}: I_AFE={r.I_afe_avg_ma:.3f} mA | I_sys={r.I_sys_ma:.3f} mA "
                      f"(giảm {r.drop_vs_m1_pct:4.1f}% vs 1−d_on={r.one_minus_don_pct:4.1f}%) | "
                      f"Pin={r.battery_h_500mah:.2f} h [IMU 0–1.8 mA: {r.battery_h_imu1p8:.2f}–{r.battery_h_imu0:.2f} h]")

    # 4. Chấm chính thức dòng dự đoán §7 (M = 2, 4 giảm 25–50%, ít hơn 1 − d_on)
    print("\n── 4. CHẤM DỰ ĐOÁN §7: DÒNG TOÀN HỆ Ở M = 2, 4 GIẢM 25–50% VÀ ÍT HƠN (1 − d_on) ──")
    chk = sub2k[(sub2k["dataset"].isin(["wsd", "zenodo"])) & (sub2k["M"].isin([2, 4]))]
    for layer in LAYERS:
        sl = chk[chk["layer"] == layer]
        in_rng = ((sl["drop_vs_m1_pct"] >= 25.0) & (sl["drop_vs_m1_pct"] <= 50.0)).sum()
        less_don = (sl["drop_vs_m1_pct"] < sl["one_minus_don_pct"]).sum()
        vals = ", ".join(f"{r.dataset} M={r.M}: {r.drop_vs_m1_pct:.1f}%" for r in sl.itertuples())
        print(f"  Lớp {layer.upper()}: trong [25, 50]% = {in_rng}/4 | < (1−d_on) = {less_don}/4 | {vals}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--b2", default=B2_CSV)
    ap.add_argument("--b3", default=B3_CSV)
    ap.add_argument("--b4", default=B4_CSV)
    ap.add_argument("--b6", default=B6_CSV)
    ap.add_argument("--out", default=OUT_CSV)
    ap.add_argument("--force", action="store_true", help="cho phép ghi đè file kết quả đã có")
    args = ap.parse_args()

    if os.path.exists(args.out) and not args.force:
        raise FileExistsError(f"DỪNG: {args.out} đã tồn tại. Dùng --force nếu cố ý ghi đè.")

    b2, b3, b4, b6 = load_bench(args.b2, args.b3, args.b4, args.b6)
    df = compute_table(b2, b3, b4, b6)

    # Assert kích thước lưới: 3 dataset × 2 lớp × 2 chế độ nghỉ × 3 tốc độ × 3 mức M = 108 hàng
    assert len(df) == len(DATASETS) * len(LAYERS) * len(REST_MODES) * len(FDRS) * len(MS), len(df)
    assert np.isfinite(df[["I_afe_avg_ma", "I_mcu_avg_ma", "I_sys_ma", "battery_h_500mah"]].values).all()

    print_report(df, b2, b4)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    df.to_csv(args.out, index=False)
    print(f"\nĐã ghi {len(df)} hàng -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
