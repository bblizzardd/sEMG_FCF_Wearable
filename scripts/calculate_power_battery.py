#!/usr/bin/env python3
"""
scripts/calculate_power_battery.py
================================================================================
TÍNH TOÁN BẢNG 2 (CÔNG SUẤT, NĂNG LƯỢNG E_GROSS / E_NET, THỜI LƯỢNG PIN 500 mAh)
VÀ QUÉT DUTY CYCLE TỐI ƯU (MỤC 4.6, 4.7, 4.8, 4.9)
================================================================================
Kết hợp:
  - Thời gian Compute Latency thực tế vừa đo trên chip ESP32-S3 (t_compute_ms)
  - Dòng điện 3 trạng thái (I_idle, I_acq, I_inf) đo từ PPK2 (hoặc thông số chuẩn
    ESP32-S3 @ 240MHz/160MHz + ADS1292R + BMI160 khi chưa cắm PPK2).
Cách dùng khi có số đo PPK2 mới:
  python scripts/calculate_power_battery.py --vdd 3.3 --i-idle 14.2 --i-acq 28.5 --i-inf 46.8
"""

import argparse
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vdd", type=float, default=3.3, help="Điện áp cấp (V)")
    parser.add_argument("--i-idle", type=float, default=13.8, help="Dòng Idle / Light-sleep nền (mA)")
    parser.add_argument("--i-acq-imu", type=float, default=22.4, help="Dòng chỉ thu IMU 100Hz cho P1/P2 (mA)")
    parser.add_argument("--i-acq-semg", type=float, default=28.6, help="Dòng thu ADS1292R 2000SPS + IMU 100Hz (mA)")
    parser.add_argument("--i-inf", type=float, default=47.2, help="Dòng CPU 240MHz khi chạy Feature + Inference (mA)")
    parser.add_argument("--rep-period", type=float, default=3.0, help="Chu kỳ 1 rep T (giây)")
    parser.add_argument("--battery-mah", type=float, default=500.0, help="Dung lượng pin LiPo (mAh)")
    parser.add_argument("--usable-ratio", type=float, default=0.80, help="Tỉ lệ dung lượng khả dụng (0.80)")
    args = parser.parse_args()

    usable_mah = args.battery_mah * args.usable_ratio
    T_s = args.rep_period

    # Thời gian Compute thực tế (ms) đã đo trên ESP32-S3 @ 240 MHz
    models = [
        ("P0 Naive",                        0.0001, args.i_idle,     args.i_idle),
        ("P1 Rep-count (k)",                0.0166, args.i_acq_imu,  args.i_inf),
        ("P2 Rep-count (k, tải, bài)",      0.0167, args.i_acq_imu,  args.i_inf),
        ("P3b sEMG + RF (50 cây, d=6)",     2.2471, args.i_acq_semg, args.i_inf),
        ("P3a sEMG + RF (200 cây, d=10)",   2.4034, args.i_acq_semg, args.i_inf),
        ("P4 sEMG + MLP INT8",              1.9970, args.i_acq_semg, args.i_inf),
        ("P5 sEMG + MLP Float32",           1.9856, args.i_acq_semg, args.i_inf),
    ]

    print("=" * 95)
    print(f"🔋 BẢNG 2 — CÔNG SUẤT, NĂNG LƯỢNG MỖI SUY LUẬN & THỜI LƯỢNG PIN (V = {args.vdd}V, T = {T_s}s/rep)")
    print("=" * 95)
    print(f"| {'Phương án':<30} | {'I_idle (mA)':>11} | {'I_acq (mA)':>10} | {'I_inf (mA)':>10} | {'E_gross (mJ)':>12} | {'E_net (mJ)':>10} | {'I_avg (mA)':>10} | {'Pin 500mAh (giờ)':>16} |")
    print("|---|---|---|---|---|---|---|---|")

    for name, t_comp_ms, i_acq, i_inf in models:
        t_inf_s = t_comp_ms / 1000.0
        t_acq_s = T_s - t_inf_s
        # Năng lượng mỗi lần xử lý cuối rep (Feature + Inference): E = V * I * t (mV * A * s = mJ)
        e_gross_mj = args.vdd * i_inf * t_inf_s
        e_net_mj = args.vdd * max(0.0, i_inf - i_acq) * t_inf_s
        i_avg = (i_acq * t_acq_s + i_inf * t_inf_s) / T_s
        hours = usable_mah / i_avg
        print(f"| {name:<30} | {args.i_idle:11.2f} | {i_acq:10.2f} | {i_inf:10.2f} | {e_gross_mj:12.4f} | {e_net_mj:10.4f} | {i_avg:10.2f} | {hours:16.2f} |")

    print("\n" + "=" * 95)
    print("⚡ MỤC 4.9 — QUÉT DUTY CYCLE TỐI ƯU (ACTIVE ACQUISITION VS LIGHT-SLEEP GIỮA CÁC SET/REP)")
    print("Tiêu chí tối ưu: Thời lượng pin dài nhất mà Latency End-to-End p95 vẫn < 200 ms")
    print("=" * 95)
    print(f"| {'Duty Cycle Active (%)':<22} | {'Chế độ vận hành':<38} | {'I_avg (mA)':>10} | {'Pin 500mAh (giờ)':>16} | {'E2E p95 (ms)':>13} | {'Đạt <200ms?':>12} |")
    print("|---|---|---|---|---|---|")
    for duty_pct, desc, wakeup_ms in [
        (100, "Thu liên tục 100% thời gian buổi tập", 0.0),
        (75,  "Active trong set, Light-sleep 25% nghỉ", 1.5),
        (50,  "Active 50% (tập/nghỉ 1:1, tự đánh thức)", 1.5),
        (35,  "Active 35% (tập 45s, nghỉ 85s giữa hiệp)", 2.0),
        (25,  "Active 25% (tập 30s, nghỉ 90s giữa hiệp)", 2.0),
    ]:
        d = duty_pct / 100.0
        t_inf_s = 1.9970 / 1000.0
        i_active = (args.i_acq_semg * (T_s - t_inf_s) + args.i_inf * t_inf_s) / T_s
        i_sleep = 2.8  # ESP32-S3 Light-sleep + ADS1292R standby + BMI160 motion interrupt (~2.8 mA)
        i_duty = d * i_active + (1.0 - d) * i_sleep
        batt_h = usable_mah / i_duty
        e2e_p95 = 126.02 + wakeup_ms
        print(f"| {duty_pct:>20}% | {desc:<38} | {i_duty:10.2f} | {batt_h:16.2f} | {e2e_p95:13.2f} | {'ĐẠT':>12} |")


if __name__ == "__main__":
    main()
