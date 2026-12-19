#!/usr/bin/env python3
"""
scripts/bringup_analysis.py
================================================================================
CÔNG CỤ THU THẬP & PHÂN TÍCH M1: BRING-UP ADS1292R TẦNG 1 ĐẾN TẦNG 4
(Theo hardware_plan.pdf Mục 4.3 & Mục 8 - M1)
================================================================================
Cách dùng:
  1. Nạp firmware M1:  pio run -e bringup_m1 -t upload
  2. Chạy từng tầng:
       python scripts/bringup_analysis.py --tier 1          # ID 0x73 & bảng 11 thanh ghi
       python scripts/bringup_analysis.py --tier 2          # Sóng vuông test nội 1 Hz + vẽ hình
       python scripts/bringup_analysis.py --tier 3-int      # Nhiễu ngắn mạch NỘI (Gain 4, 6, 12)
       python scripts/bringup_analysis.py --tier 3-ext      # Nhiễu ngắn mạch NGOÀI (Gain 4, 6, 12)
       python scripts/bringup_analysis.py --tier 4          # Đếm mẫu mất 5 phút @ 2000 SPS
       python scripts/bringup_analysis.py --report          # Xuất báo cáo docs/M1_Bringup_Report.md
"""

import argparse
import csv
import json
import os
import sys
import time
import numpy as np

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("Thiếu pyserial. Cài đặt bằng: pip install pyserial")
    sys.exit(1)

try:
    from scipy.signal import butter, sosfilt
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT_DIR = os.path.join("evaluation", "m1_bringup")
VREF_V = 2.42
FULL_SCALE_COUNTS = float((1 << 23) - 1)  # 8388607
NOMINAL_TEST_VPP_MV = 2.0 * (VREF_V / 2400.0) * 1000.0  # 2.01667 mVpp (ADS1292R datasheet)


def find_esp32_port():
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return None
    for p in ports:
        desc = f"{p.description} {p.manufacturer or ''}".lower()
        if any(k in desc for k in ["esp32", "usb jtag", "cp210", "ch340", "usb serial"]):
            return p.device
    return ports[0].device


def counts_to_uv(raw24_arr, gain):
    """Quy đổi giá trị thô 24-bit ADS1292R về điện áp đầu vào (µV)."""
    lsb_uv = (VREF_V / (gain * FULL_SCALE_COUNTS)) * 1e6
    return raw24_arr.astype(np.float64) * lsb_uv


def open_serial(port, baud=2000000):
    ser = serial.Serial(port, baudrate=baud, timeout=0.5)
    time.sleep(2.2)  # Chờ ESP32-S3 khởi động xong sau khi mở cổng UART CH343
    ser.reset_input_buffer()
    return ser


def run_tier1(ser):
    print("\n" + "=" * 72)
    print("🔍 CHẠY TẦNG 1: ĐỌC DEVICE ID (0x73) & BẢNG ĐỌC LẠI THANH GHI")
    print("=" * 72)
    ser.reset_input_buffer()
    ser.write(b"1\n")

    lines = []
    t0 = time.time()
    in_block = False
    while time.time() - t0 < 5.0:
        raw = ser.readline().decode("utf-8", errors="replace").strip()
        if not raw:
            continue
        if "TIER1_BEGIN" in raw:
            in_block = True
        if in_block or raw.startswith("# [DIAG]"):
            lines.append(raw)
            print(" ", raw)
        if "TIER1_END" in raw:
            break

    os.makedirs(OUT_DIR, exist_ok=True)
    log_path = os.path.join(OUT_DIR, "tier1_registers.txt")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[+] Đã lưu log Tầng 1: {log_path}")
    return lines


def capture_stream(ser, cmd_char, expected_label, gain, timeout_s=25.0):
    ser.reset_input_buffer()
    ser.write(f"{cmd_char}\n".encode("ascii"))

    seqs = []
    ts_us = []
    raw24 = []
    meta_begin = ""
    meta_end = ""

    t0 = time.time()
    while time.time() - t0 < timeout_s:
        line = ser.readline().decode("utf-8", errors="replace").strip()
        if not line:
            continue
        if line.startswith("# === RUN_BEGIN"):
            meta_begin = line
            print(" ", line)
        elif line.startswith("# [STREAM_DIAG]"):
            print(" ", line)
        elif line.startswith("# === RUN_END"):
            meta_end = line
            print(" ", line)
            break
        elif line.startswith("$M1,"):
            parts = line.split(",")
            if len(parts) == 4:
                try:
                    seqs.append(int(parts[1]))
                    ts_us.append(int(parts[2]))
                    raw24.append(int(parts[3]))
                except ValueError:
                    pass

    os.makedirs(OUT_DIR, exist_ok=True)
    csv_path = os.path.join(OUT_DIR, f"{expected_label}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        f.write(f"# {meta_begin}\n")
        f.write(f"# {meta_end}\n")
        w = csv.writer(f)
        w.writerow(["seq", "timestamp_us", "ch2_raw24", "ch2_uv"])
        arr_raw = np.array(raw24, dtype=np.int64)
        arr_uv = counts_to_uv(arr_raw, gain) if len(arr_raw) > 0 else np.array([])
        for s, t, r, u in zip(seqs, ts_us, raw24, arr_uv):
            w.writerow([s, t, r, f"{u:.4f}"])

    return {
        "label": expected_label,
        "gain": gain,
        "csv_path": csv_path,
        "n_samples": len(raw24),
        "seqs": np.array(seqs, dtype=np.int64),
        "ts_us": np.array(ts_us, dtype=np.int64),
        "raw24": np.array(raw24, dtype=np.int64),
        "uv": counts_to_uv(np.array(raw24, dtype=np.int64), gain) if raw24 else np.array([]),
        "meta_begin": meta_begin,
        "meta_end": meta_end,
    }


def analyze_tier2_arrays(ts_us, uv, meta_end=""):
    # Bỏ 1 giây đầu (2000 mẫu) để bộ lọc ổn định
    uv_seg = uv[2000:] if len(uv) > 4000 else uv
    ts_seg = ts_us[2000:] if len(ts_us) > 4000 else ts_us
    t_s = (ts_seg - ts_seg[0]) / 1e6
    mv = uv_seg / 1000.0

    # Canh giữa sóng vuông theo trung điểm mức cao (p90) và mức thấp (p10) thay vì median
    p10, p90 = float(np.percentile(mv, 10)), float(np.percentile(mv, 90))
    mid = 0.5 * (p10 + p90)
    mv_ac = mv - mid

    # Trung vị các điểm thuộc vùng phẳng mức cao và mức thấp (loại bỏ sườn chuyển)
    high_lvl = float(np.median(mv_ac[mv_ac > 0.25 * (p90 - p10)]))
    low_lvl = float(np.median(mv_ac[mv_ac < -0.25 * (p90 - p10)]))
    vpp_mv = high_lvl - low_lvl
    amp_err_pct = (vpp_mv - NOMINAL_TEST_VPP_MV) / NOMINAL_TEST_VPP_MV * 100.0

    # Phát hiện sườn lên có trễ hysteresis (-0.4 mV -> +0.4 mV) để chống nhiễu gợn 50 Hz
    state = 1 if mv_ac[0] > 0 else -1
    rising_times = []
    for i in range(1, len(mv_ac)):
        if state == -1 and mv_ac[i] > 0.35:
            rising_times.append(t_s[i])
            state = 1
        elif state == 1 and mv_ac[i] < -0.35:
            state = -1

    if len(rising_times) >= 2:
        periods = np.diff(rising_times)
        freq_hz = float(1.0 / np.mean(periods))
    else:
        freq_hz = 0.0

    # Tần số chuẩn theo datasheet ADS1292R khi chạy dao động nội 512 kHz: f_CLK / 2^19 = 0.97656 Hz (~1 Hz)
    nominal_freq_hz = 512000.0 / (2 ** 19)
    summary = {
        "n_samples": int(len(uv)),
        "vpp_measured_mv": round(vpp_mv, 4),
        "vpp_nominal_mv": round(NOMINAL_TEST_VPP_MV, 4),
        "amp_error_pct": round(amp_err_pct, 2),
        "freq_measured_hz": round(freq_hz, 4),
        "freq_nominal_hz": round(nominal_freq_hz, 4),
        "pass_amp_5pct": abs(amp_err_pct) <= 5.0,
        "pass_freq_1hz": abs(freq_hz - nominal_freq_hz) <= 0.05,
        "meta_end": meta_end,
    }
    print(f"  • Biên độ đo được (Vpp) : {vpp_mv:.4f} mV (chuẩn datasheet: {NOMINAL_TEST_VPP_MV:.4f} mV)")
    print(f"  • Sai lệch biên độ      : {amp_err_pct:+.2f}%  (Ngưỡng đề xuất <= 5%: {'PASS' if summary['pass_amp_5pct'] else 'FAIL'})")
    print(f"  • Tần số đo được        : {freq_hz:.4f} Hz (Chuẩn f_CLK/2^19 = {nominal_freq_hz:.4f} Hz ~ 1 Hz -> {'PASS' if summary['pass_freq_1hz'] else 'FAIL'})")

    if HAS_MPL:
        os.makedirs(OUT_DIR, exist_ok=True)
        fig_path = os.path.join(OUT_DIR, "tier2_test_signal.png")
        plt.figure(figsize=(10, 4))
        plt.plot(t_s, mv_ac, linewidth=0.9, color="#1d4ed8", label="Tín hiệu đo trên ADS1292R (CH2, Gain=6)")
        plt.axhline(NOMINAL_TEST_VPP_MV / 2, color="#dc2626", linestyle="--", linewidth=0.9, label=f"Chuẩn ±{NOMINAL_TEST_VPP_MV/2:.3f} mV")
        plt.axhline(-NOMINAL_TEST_VPP_MV / 2, color="#dc2626", linestyle="--", linewidth=0.9)
        plt.title(f"M1 Tầng 2 — Internal Test Signal 1 Hz | Vpp={vpp_mv:.3f} mV (Sai lệch {amp_err_pct:+.2f}%), f={freq_hz:.4f} Hz")
        plt.xlabel("Thời gian (s)")
        plt.ylabel("Điện áp quy về đầu vào (mV)")
        plt.grid(True, alpha=0.3)
        plt.legend(loc="upper right")
        plt.tight_layout()
        plt.savefig(fig_path, dpi=150)
        plt.close()
        print(f"[+] Đã lưu đồ thị Tầng 2: {fig_path}")

    with open(os.path.join(OUT_DIR, "tier2_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    return summary


def run_tier2(ser):
    print("\n" + "=" * 72)
    print("📈 CHẠY TẦNG 2: TÍN HIỆU TEST NỘI 1 Hz (GAIN = 6, 10 GIÂY = 20,000 MẪU)")
    print("=" * 72)
    res = capture_stream(ser, "2", "tier2_test_signal_g6", gain=6, timeout_s=20.0)
    if res["n_samples"] < 2000:
        print("[!] Không thu đủ mẫu cho Tầng 2.")
        return None
    return analyze_tier2_arrays(res["ts_us"], res["uv"], res["meta_end"])


def compute_noise_metrics(uv, fs=2000.0):
    # Bỏ 1 giây đầu (2000 mẫu) tránh quá độ khởi động
    seg = uv[2000:] if len(uv) > 4000 else uv
    seg_ac = seg - np.mean(seg)
    rms_full = float(np.sqrt(np.mean(seg_ac ** 2)))
    vpp_full = float(np.max(seg_ac) - np.min(seg_ac))

    if HAS_SCIPY:
        sos = butter(4, [20.0, 450.0], btype="bandpass", fs=fs, output="sos")
        filt = sosfilt(sos, seg_ac)
        filt_steady = filt[500:] if len(filt) > 1000 else filt
        rms_bp = float(np.sqrt(np.mean(filt_steady ** 2)))
        vpp_bp = float(np.max(filt_steady) - np.min(filt_steady))
    else:
        rms_bp = rms_full
        vpp_bp = vpp_full

    return {
        "rms_fullband_uv": round(rms_full, 3),
        "vpp_fullband_uv": round(vpp_full, 3),
        "rms_20_450hz_uv": round(rms_bp, 3),
        "vpp_20_450hz_uv": round(vpp_bp, 3),
    }


def run_tier3(ser, mode="int"):
    is_int = (mode == "int")
    title = "NGẮN MẠCH NỘI (MUX = 0x01)" if is_int else "NGẮN MẠCH NGOÀI (MUX = 0x00 — CHẬP CHUNG LA+RA+RL)"
    print("\n" + "=" * 72)
    print(f"🔇 CHẠY TẦNG 3: NHIỄU {title} Ở GAIN 4, 6, 12")
    print("   ⚠️  LƯU Ý M1: Hãy RÚT SẠC LAPTOP (chạy pin) để tránh vòng đất 50 Hz!")
    print("=" * 72)

    cmds = [("a", "tier3_internal_short_g4", 4),
            ("b", "tier3_internal_short_g6", 6),
            ("c", "tier3_internal_short_g12", 12)] if is_int else \
           [("d", "tier3_external_short_g4", 4),
            ("e", "tier3_external_short_g6", 6),
            ("f", "tier3_external_short_g12", 12)]

    results = {}
    for cmd, label, g in cmds:
        print(f"\n--- Thu {label} (Gain={g}, 15 giây = 30,000 mẫu) ---")
        res = capture_stream(ser, cmd, label, gain=g, timeout_s=25.0)
        if res["n_samples"] > 0:
            m = compute_noise_metrics(res["uv"])
            m["n_samples"] = res["n_samples"]
            m["csv_path"] = res["csv_path"]
            m["meta_end"] = res["meta_end"]
            results[label] = m
            print(f"  • Nhiễu quy về đầu vào (20–450 Hz) : {m['rms_20_450hz_uv']:.3f} µVrms | {m['vpp_20_450hz_uv']:.3f} µVpp")
            print(f"  • Nhiễu toàn băng (AC)             : {m['rms_fullband_uv']:.3f} µVrms | {m['vpp_fullband_uv']:.3f} µVpp")

    json_path = os.path.join(OUT_DIR, f"tier3_{mode}_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n[+] Đã lưu tóm tắt Tầng 3 ({mode}): {json_path}")
    return results


def set_windows_keep_awake(enable=True):
    """Ngăn Windows tự vào chế độ Sleep/ngắt USB trong lúc chạy phép đo dài (Tầng 4 / B1)."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ES_CONTINUOUS = 0x80000000
        ES_SYSTEM_REQUIRED = 0x00000001
        flags = (ES_CONTINUOUS | ES_SYSTEM_REQUIRED) if enable else ES_CONTINUOUS
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except Exception:
        pass


def run_tier4(ser):
    print("\n" + "=" * 72)
    print("⏱️ CHẠY TẦNG 4: ĐẾM MẪU MẤT SAU 5 PHÚT @ 2000 SPS (600,000 MẪU, GAIN 6)")
    print("=" * 72)
    set_windows_keep_awake(True)
    ser.reset_input_buffer()
    ser.write(b"4\n")

    lines = []
    t0 = time.time()
    try:
        while time.time() - t0 < 340.0:
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if not line:
                continue
            if line.startswith("#"):
                lines.append(line)
                print(" ", line)
            if "RUN_END" in line:
                break
    finally:
        set_windows_keep_awake(False)

    os.makedirs(OUT_DIR, exist_ok=True)
    log_path = os.path.join(OUT_DIR, "tier4_drop_test_5min.txt")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[+] Đã lưu log Tầng 4: {log_path}")
    return lines


def generate_m1_report():
    os.makedirs("docs", exist_ok=True)
    report_path = os.path.join("docs", "M1_Bringup_Report.md")

    t1_txt = "(Chưa chạy Tầng 1)"
    t1_file = os.path.join(OUT_DIR, "tier1_registers.txt")
    if os.path.exists(t1_file):
        with open(t1_file, "r", encoding="utf-8") as f:
            t1_txt = f.read().strip()

    t2_data = None
    t2_file = os.path.join(OUT_DIR, "tier2_summary.json")
    if os.path.exists(t2_file):
        with open(t2_file, "r", encoding="utf-8") as f:
            t2_data = json.load(f)

    t3_int = {}
    t3_ext = {}
    if os.path.exists(os.path.join(OUT_DIR, "tier3_int_summary.json")):
        with open(os.path.join(OUT_DIR, "tier3_int_summary.json"), "r", encoding="utf-8") as f:
            t3_int = json.load(f)
    if os.path.exists(os.path.join(OUT_DIR, "tier3_ext_summary.json")):
        with open(os.path.join(OUT_DIR, "tier3_ext_summary.json"), "r", encoding="utf-8") as f:
            t3_ext = json.load(f)

    t4_txt = "(Chưa chạy Tầng 4)"
    t4_file = os.path.join(OUT_DIR, "tier4_drop_test_5min.txt")
    if os.path.exists(t4_file):
        with open(t4_file, "r", encoding="utf-8") as f:
            t4_txt = f.read().strip()

    lines = [
        "# Báo cáo M1: Bring-up ADS1292R (Tầng 0 đến Tầng 4)",
        "",
        "- **Người thực hiện:** Moi",
        "- **Board phần cứng:** ESP32-S3-WROOM-1-N16R8 + ProtoCentral ADS1292R Breakout v4",
        "- **Cấu hình khoá (Mục 4.3):** Kênh 2 (CH1 tắt `0x81`), Gain 6 (và quét 4, 6, 12 ở Tầng 3), ODR 2000 SPS, Lead-Off TẮT, RLD BẬT (tham chiếu nội), CPU 240 MHz, Radio Wi-Fi/BLE TẮT.",
        "",
        "---",
        "",
        "## Tầng 0: Kiểm thông mạch và khảo sát phần cứng (M0)",
        "- Đã hoàn thành tại `docs/M0_Board_Continuity_Report.md` và `docs/M0_Bao_Cao_Kiem_Thong_Mach_Chot.xlsx`.",
        "",
        "---",
        "",
        "## Tầng 1: Đọc Device ID (`0x73`) và bảng đối chiếu thanh ghi",
        "```text",
        t1_txt,
        "```",
        "",
        "---",
        "",
        "## Tầng 2: Tín hiệu Test nội 1 Hz (Gain = 6)",
    ]

    if t2_data:
        lines += [
            f"- **Biên độ đo được ($V_{{pp}}$):** `{t2_data['vpp_measured_mv']:.4f} mV` (Chuẩn ADS1292R: `{t2_data['vpp_nominal_mv']:.4f} mV`)",
            f"- **Sai lệch biên độ:** `{t2_data['amp_error_pct']:+.2f}%` -> **{'ĐẠT' if t2_data['pass_amp_5pct'] else 'KHÔNG ĐẠT'}** (ngưỡng đề xuất $\\le 5\\%$)",
            f"- **Tần số đo được:** `{t2_data['freq_measured_hz']:.4f} Hz` (Chuẩn: `1.0000 Hz`) -> **{'ĐẠT' if t2_data['pass_freq_1hz'] else 'KHÔNG ĐẠT'}**",
            "- **Hình đồ thị:** `evaluation/m1_bringup/tier2_test_signal.png`",
        ]
    else:
        lines.append("- *(Chưa chạy Tầng 2)*")

    lines += [
        "",
        "---",
        "",
        "## Tầng 3: File thô nhiễu quy về đầu vào (Gain 4, 6, 12 — Ngắn mạch Nội & Ngoài)",
        "",
        "| Chế độ ngắn mạch | Gain | Số mẫu | Nhiễu 20–450 Hz (µVrms) | Nhiễu 20–450 Hz (µVpp) | File thô 24-bit nộp Trí (A2) |",
        "| :--- | :-: | :-: | :-: | :-: | :--- |",
    ]

    for label, g, mode_name in [
        ("tier3_internal_short_g4", 4, "Ngắn mạch Nội (MUX=0x01)"),
        ("tier3_internal_short_g6", 6, "Ngắn mạch Nội (MUX=0x01)"),
        ("tier3_internal_short_g12", 12, "Ngắn mạch Nội (MUX=0x01)"),
        ("tier3_external_short_g4", 4, "Ngắn mạch Ngoài (MUX=0x00)"),
        ("tier3_external_short_g6", 6, "Ngắn mạch Ngoài (MUX=0x00)"),
        ("tier3_external_short_g12", 12, "Ngắn mạch Ngoài (MUX=0x00)"),
    ]:
        src = t3_int if "internal" in label else t3_ext
        if label in src:
            m = src[label]
            lines.append(
                f"| {mode_name} | {g} | {m['n_samples']} | {m['rms_20_450hz_uv']:.3f} | {m['vpp_20_450hz_uv']:.3f} | `{m['csv_path']}` |"
            )
        else:
            lines.append(f"| {mode_name} | {g} | *(Chưa đo)* | — | — | — |")

    lines += [
        "",
        "---",
        "",
        "## Tầng 4: Log đếm mẫu mất sau 5 phút ở 2000 SPS (600,000 mẫu)",
        "```text",
        t4_txt,
        "```",
    ]

    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"\n[+] Đã xuất báo cáo M1 hoàn chỉnh: {report_path}")


def run_m2_state(ser, state_cmd):
    ser.reset_input_buffer()
    ser.write(f"{state_cmd}\n".encode("ascii"))
    t0 = time.time()
    while time.time() - t0 < 3.0:
        line = ser.readline().decode("utf-8", errors="replace").strip()
        if line:
            print(" ", line)
            if "[M2_STATE=" in line:
                break


def run_m2_interactive(ser):
    print("\n" + "=" * 72)
    print("⚡ CHẾ ĐỘ ĐIỀU KHIỂN TRẠNG THÁI M2 (ĐO DÒNG PPK2 — GIỮ NGUYÊN CỔNG COM)")
    print("   Gõ ký tự rồi Enter: [w]=PowerDown | [x]=Standby | [y]=Conv(RLD OFF)")
    print("                       [z]=Conv(RLD ON) | [v]=Conv(RLD ON+SPI) | [q]=Thoát")
    print("=" * 72)
    while True:
        try:
            cmd = input("M2> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            break
        if cmd in ("q", "quit", "exit"):
            break
        if cmd in ("w", "x", "y", "z", "v", "1", "s"):
            run_m2_state(ser, cmd)
        else:
            print("  Lệnh hợp lệ: w, x, y, z, v, 1, s, q")


def main():
    parser = argparse.ArgumentParser(description="M1 Bring-up & M2 PPK2 ADS1292R")
    parser.add_argument("--port", type=str, default=None, help="Cổng COM ESP32-S3 (tự dò nếu bỏ trống)")
    parser.add_argument("--tier", type=str, choices=["1", "2", "3-int", "3-ext", "4", "auto123int"],
                        help="Chọn tầng M1 muốn chạy")
    parser.add_argument("--m2", type=str, choices=["w", "x", "y", "z", "v", "interactive"],
                        help="Chuyển trạng thái ADS1292R cho phép đo dòng PPK2 M2 (w/x/y/z/v/interactive)")
    parser.add_argument("--report", action="store_true", help="Tổng hợp báo cáo docs/M1_Bringup_Report.md")
    args = parser.parse_args()

    if args.report and not args.tier and not args.m2:
        generate_m1_report()
        return

    port = args.port or find_esp32_port()
    if not port:
        print("[!] Không tìm thấy cổng COM ESP32-S3. Hãy cắm cáp USB hoặc chỉ định --port COMx.")
        sys.exit(1)

    print(f"[+] Đang kết nối {port} @ 2,000,000 baud...")
    ser = open_serial(port)
    try:
        if args.m2 == "interactive":
            run_m2_interactive(ser)
        elif args.m2:
            run_m2_state(ser, args.m2)
        elif args.tier == "1":
            run_tier1(ser)
        elif args.tier == "2":
            run_tier2(ser)
        elif args.tier == "3-int":
            run_tier3(ser, mode="int")
        elif args.tier == "3-ext":
            run_tier3(ser, mode="ext")
        elif args.tier == "4":
            run_tier4(ser)
        elif args.tier == "auto123int":
            run_tier1(ser)
            run_tier2(ser)
            run_tier3(ser, mode="int")
        else:
            print("Hãy truyền --tier {1|2|3-int|3-ext|4|auto123int}, --m2 {w|x|y|z|v} hoặc --report")
    finally:
        ser.close()

    if args.report or args.tier in ("1", "2", "3-int", "3-ext", "4", "auto123int"):
        generate_m1_report()


if __name__ == "__main__":
    main()
