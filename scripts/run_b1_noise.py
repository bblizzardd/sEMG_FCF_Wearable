#!/usr/bin/env python3
"""
scripts/run_b1_noise.py
================================================================================
CÔNG CỤ THU THẬP & PHÂN TÍCH PHÉP ĐO B-1 (NHIỄU NỀN QUY VỀ ĐẦU VÀO ADS1292R)
Theo DECISION_NOTES_hw1_acq (§9, §10) & KeHoach_HoiNghi_HW1.pdf

Quy trình B-1:
  - Ngắn mạch đầu vào (MUX=0x01 nội và/hoặc MUX=0x00 ngoài chập LA+RA+RL)
  - Thu 60 giây ổn định (thu 61 s, bỏ 1 s đầu quá độ khởi động) x 3 lần lặp
  - Lưới cấu hình: {500, 1000, 2000} SPS x Gain {6, 12}
  - RÚT SẠC LAPTOP (chạy pin), tắt toàn bộ Wi-Fi/BLE trên ESP32-S3
  - Tuyệt đối KHÔNG gắn điện cực lên người

Đầu ra:
  - File thô từng lần đo  : evaluation/hw1_b1/runs/<mode>_<fdr>sps_g<gain>_rep<r>.csv
  - Bảng chi tiết B-1     : data/bench_hw1/B1_noise_detail.csv (từng lần lặp)
  - Bảng tổng hợp mean±SD : data/bench_hw1/B1_noise_summary.csv (cho Bảng 1)
  - File chuẩn script Trí : data/bench_hw1/B1_noise.csv (cột: fdr_sps,gain,sigma_uV)
  - Biên bản tóm tắt      : docs/B1_Noise_Report.md

Ví dụ sử dụng:
  1. Thu cả ngắn mạch nội (hoặc ngoài):
       python scripts/run_b1_noise.py --port COM13 --mode int --temp 25.0
       python scripts/run_b1_noise.py --port COM13 --mode ext --export-source ext --temp 25.0
  2. Tổng hợp lại (hoặc đổi nguồn xuất int/ext cho B1_noise.csv) từ dữ liệu thô đã đo:
       python scripts/run_b1_noise.py --reanalyze --export-source ext --force
================================================================================
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import numpy as np

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

try:
    from scipy.signal import butter, sosfilt
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

VREF_V = 2.42
FULL_SCALE_COUNTS = float((1 << 23) - 1)  # 8388607 (SBAS502C tr. 29)

ODRS_SPS = [500, 1000, 2000]
GAINS = [6, 12]

# Mốc nhiễu toàn băng quy về đầu vào theo datasheet TI ADS1292R (SBAS502C, Bảng 3 & 4, tr. 16)
# Điều kiện datasheet: 3-V analog supply, VREF = 2.42 V, inputs shorted
DATASHEET_SIGMA_UV = {
    (500, 6): 0.9,
    (1000, 6): 1.3,
    (2000, 6): 2.2,
    (500, 12): 0.8,
    (1000, 12): 1.1,
    (2000, 12): 1.7,
}

# Thời gian quá độ IIR (ngưỡng 1% đỉnh) đã khoá ở DECISION_NOTES §3 bước 6
TIIR_MS = {500: 112.0, 1000: 52.0, 2000: 50.5}

RAW_DIR = os.path.join("evaluation", "hw1_b1", "runs")
BENCH_DIR = os.path.join("data", "bench_hw1")
OUT_B1_CSV = os.path.join(BENCH_DIR, "B1_noise.csv")
OUT_DETAIL_CSV = os.path.join(BENCH_DIR, "B1_noise_detail.csv")
OUT_SUMMARY_CSV = os.path.join(BENCH_DIR, "B1_noise_summary.csv")
OUT_REPORT_MD = os.path.join("docs", "B1_Noise_Report.md")


def set_windows_keep_awake(enable=True):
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


def ac_power_online():
    """True nếu laptop đang cắm sạc (Windows). Không xác định được thì trả False."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                        ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                        ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]

        st = SYSTEM_POWER_STATUS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            return st.ACLineStatus == 1
    except Exception:
        pass
    return False


def get_git_commit():
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        dirty = subprocess.check_output(
            ["git", "status", "--porcelain"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return f"{out}{'-dirty' if dirty else ''}"
    except Exception:
        return "unknown"


def counts_to_uv(raw24_arr, gain):
    lsb_uv = (VREF_V / (gain * FULL_SCALE_COUNTS)) * 1e6
    return raw24_arr.astype(np.float64) * lsb_uv


def compute_b1_metrics(uv, fdr_sps, trim_start_sec=1.0, target_steady_sec=60.0):
    trim_n = int(round(trim_start_sec * fdr_sps))
    steady_n = int(round(target_steady_sec * fdr_sps))

    if len(uv) >= trim_n + steady_n:
        seg = uv[trim_n:trim_n + steady_n]
    elif len(uv) > trim_n + fdr_sps:
        seg = uv[trim_n:]
    else:
        seg = uv

    seg_ac = seg - np.mean(seg)
    sigma_full = float(np.std(seg_ac, ddof=1)) if len(seg_ac) > 1 else 0.0
    vpp_full = float(np.max(seg_ac) - np.min(seg_ac)) if len(seg_ac) > 0 else 0.0

    # Dải lọc nhân quả đúng §3 bước 7 của DECISION_NOTES: 20 Hz đến min(450, 0.95 * f_DR / 2)
    f_high = min(450.0, 0.95 * (fdr_sps / 2.0))
    if not HAS_SCIPY:
        raise RuntimeError("Thiếu scipy, không tính được nhiễu trong dải lọc 20–450 Hz")
    if len(seg_ac) <= 32:
        raise ValueError(f"Không đủ mẫu ổn định ({len(seg_ac)}) để lọc thông dải B-1")
    sos = butter(4, [20.0, f_high], btype="bandpass", fs=float(fdr_sps), output="sos")
    filt = sosfilt(sos, seg_ac)
    tiir_n = int(np.ceil((TIIR_MS[fdr_sps] / 1000.0) * fdr_sps))
    filt_steady = filt[tiir_n:] if len(filt) > tiir_n + fdr_sps else filt
    rms_bp = float(np.sqrt(np.mean(filt_steady ** 2)))
    vpp_bp = float(np.max(filt_steady) - np.min(filt_steady))

    return {
        "n_steady": int(len(seg_ac)),
        "f_high_hz": f_high,
        "sigma_fullband_uv": sigma_full,
        "vpp_fullband_uv": vpp_full,
        "rms_bandpass_uv": rms_bp,
        "vpp_bandpass_uv": vpp_bp,
    }


def find_esp32_port():
    if serial is None:
        return None
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return None
    for p in ports:
        desc = f"{p.description} {p.manufacturer or ''}".lower()
        if any(k in desc for k in ["ch343", "ch340", "cp210", "wch"]):
            return p.device
    for p in ports:
        desc = f"{p.description} {p.manufacturer or ''}".lower()
        if any(k in desc for k in ["usb serial", "esp32", "jtag"]):
            return p.device
    return ports[0].device


def open_serial(port, baud=2000000):
    ser = serial.Serial(port, baudrate=baud, timeout=0.5)
    time.sleep(2.4)
    ser.reset_input_buffer()
    return ser


def parse_kv(meta_line):
    out = {}
    for tok in meta_line.split("|"):
        tok = tok.strip().strip("#").strip("=").strip()
        if "=" in tok:
            k, v = tok.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def capture_one_run(ser, mode_str, fdr_sps, gain, rep_idx, duration_sec=61):
    cmd = f"@B1 {fdr_sps} {gain} {mode_str} {duration_sec}\n"
    expected_label = f"b1_{mode_str}_{fdr_sps}sps_g{gain}"
    timeout_s = duration_sec + 20.0

    ser.reset_input_buffer()
    ser.write(cmd.encode("ascii"))

    seqs, ts_us, raw24 = [], [], []
    meta_begin, meta_end = "", ""
    t0 = time.time()

    while time.time() - t0 < timeout_s:
        line = ser.readline().decode("utf-8", errors="replace").strip()
        if not line:
            continue
        if line.startswith("# === RUN_BEGIN"):
            meta_begin = line
            print("  ", line)
        elif line.startswith("# [ERR]") or line.startswith("# [STREAM_DIAG]"):
            print("  ", line)
        elif line.startswith("# === RUN_END"):
            meta_end = line
            print("  ", line)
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

    if not meta_end:
        raise RuntimeError(f"Timeout chờ RUN_END cho {expected_label} rep {rep_idx}")

    kv_begin = parse_kv(meta_begin)
    kv_end = parse_kv(meta_end)
    if kv_begin.get("REG_OK") != "1":
        raise RuntimeError(f"REG_OK != 1 ở {expected_label} rep {rep_idx}: {meta_begin}")
    if kv_end.get("STATUS") != "PASS":
        raise RuntimeError(f"STATUS != PASS ở {expected_label} rep {rep_idx}: {meta_end}")

    os.makedirs(RAW_DIR, exist_ok=True)
    raw_csv = os.path.join(RAW_DIR, f"b1_{mode_str}_{fdr_sps}sps_g{gain}_rep{rep_idx}.csv")
    arr_raw = np.array(raw24, dtype=np.int64)
    arr_uv = counts_to_uv(arr_raw, gain)
    with open(raw_csv, "w", newline="", encoding="utf-8") as f:
        f.write(f"# {meta_begin}\n")
        f.write(f"# {meta_end}\n")
        w = csv.writer(f)
        w.writerow(["seq", "timestamp_us", "ch2_raw24", "ch2_uv"])
        for s, t, r, u in zip(seqs, ts_us, raw24, arr_uv):
            w.writerow([s, t, r, f"{u:.4f}"])

    return raw_csv, arr_uv, kv_end


def load_raw_run_file(raw_csv):
    meta_begin, meta_end = "", ""
    uv_vals = []
    with open(raw_csv, "r", encoding="utf-8") as f:
        for line in f:
            if "=== RUN_BEGIN" in line:
                meta_begin = line.strip()
            elif "=== RUN_END" in line:
                meta_end = line.strip()
            elif line.startswith("#"):
                continue
            else:
                break
        f.seek(0)
        lines = (ln for ln in f if not ln.startswith("#"))
        reader = csv.DictReader(lines)
        for row in reader:
            uv_vals.append(float(row["ch2_uv"]))
    return np.array(uv_vals, dtype=np.float64), parse_kv(meta_begin), parse_kv(meta_end)


def analyze_and_export(export_source, meta_info, force=False):
    if not force:
        for p in (OUT_B1_CSV, OUT_DETAIL_CSV, OUT_SUMMARY_CSV):
            if os.path.exists(p):
                print(f"[DỪNG AN TOÀN] File đích đã tồn tại ({p}). Dùng --force nếu muốn ghi đè có chủ đích.")
                sys.exit(2)

    if not os.path.isdir(RAW_DIR):
        raise FileNotFoundError(f"Chưa có thư mục dữ liệu thô: {RAW_DIR}")

    pat = re.compile(r"^b1_(int|ext)_(\d+)sps_g(\d+)_rep(\d+)\.csv$")
    detail_rows = []
    grouped = {}  # (mode, fdr, gain) -> list of metric dicts

    for fn in sorted(os.listdir(RAW_DIR)):
        m = pat.match(fn)
        if not m:
            continue
        mode_str, fdr_s, gain_s, rep_s = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
        raw_path = os.path.join(RAW_DIR, fn)
        uv, kv_b, kv_e = load_raw_run_file(raw_path)
        if kv_e.get("STATUS") != "PASS":
            raise RuntimeError(f"File đo thô không đạt STATUS=PASS ({raw_path}): {kv_e}")
        met = compute_b1_metrics(uv, fdr_s, trim_start_sec=1.0, target_steady_sec=60.0)
        ds_uv = DATASHEET_SIGMA_UV.get((fdr_s, gain_s), np.nan)
        ratio = (met["sigma_fullband_uv"] / ds_uv) if ds_uv and not np.isnan(ds_uv) else np.nan
        row = {
            "mode": mode_str,
            "fdr_sps": fdr_s,
            "gain": gain_s,
            "rep": rep_s,
            "n_total": int(len(uv)),
            "n_steady": met["n_steady"],
            "fs_actual_hz": kv_e.get("FS_HZ", ""),
            "status": kv_e.get("STATUS", ""),
            "sigma_fullband_uv": round(met["sigma_fullband_uv"], 4),
            "vpp_fullband_uv": round(met["vpp_fullband_uv"], 3),
            "bp_high_hz": met["f_high_hz"],
            "rms_bandpass_uv": round(met["rms_bandpass_uv"], 4),
            "vpp_bandpass_uv": round(met["vpp_bandpass_uv"], 3),
            "datasheet_uv": ds_uv,
            "ratio_vs_datasheet": round(ratio, 3) if not np.isnan(ratio) else "",
            "raw_file": raw_path.replace("\\", "/"),
        }
        detail_rows.append(row)
        grouped.setdefault((mode_str, fdr_s, gain_s), []).append(row)

    if not detail_rows:
        raise RuntimeError(f"Không tìm thấy file đo b1_*.csv nào trong {RAW_DIR}")

    os.makedirs(BENCH_DIR, exist_ok=True)
    with open(OUT_DETAIL_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(detail_rows[0].keys()))
        w.writeheader()
        w.writerows(detail_rows)

    summary_rows = []
    b1_rows = []
    for (mode_str, fdr_s, gain_s), items in sorted(grouped.items()):
        sigmas = [it["sigma_fullband_uv"] for it in items]
        bps = [it["rms_bandpass_uv"] for it in items]
        ds_uv = DATASHEET_SIGMA_UV.get((fdr_s, gain_s), np.nan)
        s_mean = float(np.mean(sigmas))
        s_sd = float(np.std(sigmas, ddof=1)) if len(sigmas) > 1 else 0.0
        bp_mean = float(np.mean(bps))
        bp_sd = float(np.std(bps, ddof=1)) if len(bps) > 1 else 0.0
        srow = {
            "mode": mode_str,
            "fdr_sps": fdr_s,
            "gain": gain_s,
            "n_repeats": len(items),
            "sigma_fullband_mean_uv": round(s_mean, 4),
            "sigma_fullband_sd_uv": round(s_sd, 4),
            "bp_band_hz": f"20-{items[0]['bp_high_hz']}",
            "rms_bandpass_mean_uv": round(bp_mean, 4),
            "rms_bandpass_sd_uv": round(bp_sd, 4),
            "datasheet_uv": ds_uv,
            "ratio_vs_datasheet": round(s_mean / ds_uv, 3) if ds_uv else "",
        }
        summary_rows.append(srow)
        if mode_str == export_source:
            b1_rows.append({
                "fdr_sps": fdr_s,
                "gain": gain_s,
                "sigma_uV": f"{s_mean:.4f}",
            })

    with open(OUT_SUMMARY_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        w.writeheader()
        w.writerows(summary_rows)

    # Nếu chưa có đủ dữ liệu của export_source, báo rõ thay vì xuất file rỗng
    if not b1_rows:
        available_modes = sorted({r["mode"] for r in summary_rows})
        raise RuntimeError(
            f"Chưa có dữ liệu cho --export-source {export_source}. Hiện chỉ có: {available_modes}"
        )

    b1_rows.sort(key=lambda r: (r["gain"], r["fdr_sps"]))
    with open(OUT_B1_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["fdr_sps", "gain", "sigma_uV"])
        w.writeheader()
        w.writerows(b1_rows)

    # Xuất báo cáo docs/B1_Noise_Report.md
    os.makedirs("docs", exist_ok=True)
    md = [
        "# Biên bản & Báo cáo Đo B-1: Nhiễu nền quy về đầu vào ADS1292R",
        "",
        "## 1. Thông tin buổi đo & Cấu hình chuẩn",
        f"- **Thời gian xuất:** `{dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`",
        f"- **Lần đo:** `{meta_info.get('take', 'take1')}` | **Git commit:** `{meta_info.get('commit', 'unknown')}` | **Firmware:** `hw1_b1_v2_20261207` (`[env:{meta_info.get('fw_env', 'bringup_hw1_usb')}]`, USB-CDC)",
        f"- **Nguồn cấp & An toàn:** Laptop **rút sạc (chạy pin)**; Radio Wi-Fi/BLE **TẮT**; CPU cố định `240 MHz`; không gắn điện cực lên người.",
        f"- **Điều kiện môi trường ghi nhận:** `VCC = {meta_info.get('vcc', '3.30 V')}`, Nhiệt độ phòng = `{meta_info.get('temp', 'chưa nhập')} °C`",
        f"- **Thanh ghi khoá (DECISION_NOTES §9):** `CONFIG2=0xA0` ($V_\\text{{REF}}=2.42\\text{{ V}}$, LOFF tắt), `CH1SET=0x81`, `RLDSENS=0x2C`, `RESP2=0x03` (RLD bật, tham chiếu nội), `LOFFSENS=0x00`.",
        f"- **Nguồn xuất chính thức vào [`data/bench_hw1/B1_noise.csv`](../data/bench_hw1/B1_noise.csv):** **`{export_source}`** (`{'Ngắn mạch nội MUX=0x01' if export_source == 'int' else 'Ngắn mạch ngoài chập LA+RA+RL, MUX=0x00'}`).",
        "",
        "## 2. Bảng tổng hợp B-1 (Mean ± SD qua các lần lặp 60 s)",
        "",
        "| Chế độ ngắn mạch | ODR (`SPS`) | Gain | Số lần lặp | Toàn băng $\\sigma$ (`µVrms`) | Dải lọc IIR (`Hz`) | Trong dải lọc (`µVrms`) | Mốc Datasheet (`\"datasheet\"`, `µVrms`) | Tỉ số đo / Datasheet |",
        "| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |",
    ]
    for r in summary_rows:
        mode_lbl = "Nội (`MUX=0x01`)" if r["mode"] == "int" else "Ngoài (`LA+RA+RL`)"
        md.append(
            f"| {mode_lbl} | {r['fdr_sps']} | {r['gain']} | {r['n_repeats']} | "
            f"{r['sigma_fullband_mean_uv']:.3f} ± {r['sigma_fullband_sd_uv']:.3f} | "
            f"`{r['bp_band_hz']}` | {r['rms_bandpass_mean_uv']:.3f} ± {r['rms_bandpass_sd_uv']:.3f} | "
            f"{r['datasheet_uv']:.1f} | {r['ratio_vs_datasheet']}× |"
        )

    md += [
        "",
        "## 3. Chi tiết từng file đo thô 60 s",
        "",
        "| Mode | ODR | Gain | Rep | Tổng mẫu | Mẫu ổn định (60s) | `FS_HZ` thực đo | `STATUS` | $\\sigma$ toàn băng (`µVrms`) | Lọc nhân quả (`µVrms`) | File thô |",
        "| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- |",
    ]
    for d in detail_rows:
        md.append(
            f"| `{d['mode']}` | {d['fdr_sps']} | {d['gain']} | {d['rep']} | {d['n_total']} | {d['n_steady']} | "
            f"{d['fs_actual_hz']} | `{d['status']}` | {d['sigma_fullband_uv']:.3f} | {d['rms_bandpass_uv']:.3f} | `{d['raw_file']}` |"
        )

    with open(OUT_REPORT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")

    print("\n" + "=" * 72)
    print(f"[+] Đã xuất B1_noise.csv (nguồn={export_source}): {OUT_B1_CSV}")
    print(f"[+] Đã xuất B1_noise_summary.csv            : {OUT_SUMMARY_CSV}")
    print(f"[+] Đã xuất B1_noise_detail.csv             : {OUT_DETAIL_CSV}")
    print(f"[+] Đã xuất biên bản B-1                    : {OUT_REPORT_MD}")
    print("=" * 72)


def main():
    parser = argparse.ArgumentParser(description="Chạy và phân tích phép đo B-1 (HW-1 ADS1292R)")
    parser.add_argument("--port", type=str, default=None, help="Cổng COM UART của ESP32-S3 (vd COM13)")
    parser.add_argument("--mode", choices=["int", "ext", "both"], default="int",
                        help="Chế độ ngắn mạch cần thu: int (MUX nội), ext (chập LA+RA+RL), both")
    parser.add_argument("--repeats", type=int, default=3, help="Số lần lặp mỗi cấu hình (mặc định 3)")
    parser.add_argument("--duration", type=int, default=61,
                        help="Thời lượng thu mỗi lần (giây). Mặc định 61 s để bỏ 1 s đầu còn trọn 60 s.")
    parser.add_argument("--export-source", choices=["int", "ext"], default=None,
                        help="Chọn nguồn ('int' hay 'ext') xuất vào data/bench_hw1/B1_noise.csv")
    parser.add_argument("--temp", type=str, default="chưa ghi", help="Nhiệt độ phòng (°C) ghi vào biên bản")
    parser.add_argument("--vcc", type=str, default="3.30 V", help="Điện áp cấp board ADS1292R")
    parser.add_argument("--reanalyze", action="store_true",
                        help="Chỉ tính lại từ các file thô sẵn có trong evaluation/hw1_b1/runs/")
    parser.add_argument("--no-pause", action="store_true",
                        help="Không dừng chờ Enter giữa pha int và ext khi chạy --mode both")
    parser.add_argument("--skip-existing", action="store_true",
                        help="Bỏ qua những cặp (mode, odr, gain, rep) đã có file thô hợp lệ trong runs/")
    parser.add_argument("--force", action="store_true",
                        help="Cho phép ghi đè nếu file trong data/bench_hw1/ đã tồn tại")
    parser.add_argument("--raw-dir", type=str, default=None,
                        help="Thư mục lưu file thô (mặc định evaluation/hw1_b1/runs)")
    parser.add_argument("--out-dir", type=str, default=None,
                        help="Thư mục xuất B1_noise*.csv (mặc định data/bench_hw1)")
    parser.add_argument("--report", type=str, default=None,
                        help="Đường dẫn biên bản .md (mặc định docs/B1_Noise_Report.md)")
    parser.add_argument("--take", type=str, default="take1", help="Nhãn lần đo ghi vào biên bản")
    parser.add_argument("--fw-env", type=str, default="bringup_hw1_usb",
                        help="Tên môi trường PlatformIO đã nạp (ghi vào biên bản)")
    parser.add_argument("--allow-ac", action="store_true",
                        help="Cho phép đo khi laptop đang cắm sạc (KHÔNG khuyến nghị cho B-1)")
    args = parser.parse_args()

    global RAW_DIR, BENCH_DIR, OUT_B1_CSV, OUT_DETAIL_CSV, OUT_SUMMARY_CSV, OUT_REPORT_MD
    if args.raw_dir:
        RAW_DIR = args.raw_dir
    if args.out_dir:
        BENCH_DIR = args.out_dir
        OUT_B1_CSV = os.path.join(BENCH_DIR, "B1_noise.csv")
        OUT_DETAIL_CSV = os.path.join(BENCH_DIR, "B1_noise_detail.csv")
        OUT_SUMMARY_CSV = os.path.join(BENCH_DIR, "B1_noise_summary.csv")
    if args.report:
        OUT_REPORT_MD = args.report

    export_src = args.export_source or ("ext" if args.mode in ("ext", "both") else "int")
    meta_info = {"commit": get_git_commit(), "temp": args.temp, "vcc": args.vcc,
                 "fw_env": args.fw_env, "take": args.take}

    if not args.force:
        for p in (OUT_B1_CSV, OUT_DETAIL_CSV, OUT_SUMMARY_CSV):
            if os.path.exists(p):
                print(f"[DỪNG AN TOÀN] File đích đã tồn tại ({p}). Hãy kiểm tra trước hoặc truyền --force.")
                sys.exit(2)

    if args.reanalyze:
        analyze_and_export(export_src, meta_info, force=args.force)
        return

    if serial is None:
        print("[!] Thiếu pyserial. Cài đặt bằng: pip install pyserial")
        sys.exit(1)

    port = args.port or find_esp32_port()
    if not port:
        print("[!] Không tìm thấy cổng COM ESP32-S3.")
        sys.exit(1)

    if not args.allow_ac and ac_power_online():
        print("[DỪNG AN TOÀN] Laptop đang CẮM SẠC. B-1 phải đo khi chạy pin. Rút sạc rồi chạy lại.")
        sys.exit(3)

    modes_to_run = ["int", "ext"] if args.mode == "both" else [args.mode]
    print("=" * 72)
    print(f"BẮT ĐẦU PHÉP ĐO B-1 TRÊN {port} @ 2,000,000 BAUD")
    print(f"Cấu hình: ODR={ODRS_SPS} x Gain={GAINS} x {args.repeats} lặp x {args.duration}s | Mode={modes_to_run}")
    print("⚠️  NHẮC AN TOÀN: RÚT SẠC LAPTOP (chạy pin) & KHÔNG gắn điện cực lên người!")
    print("=" * 72)

    set_windows_keep_awake(True)
    ser = open_serial(port)
    try:
        for m_idx, mode_str in enumerate(modes_to_run):
            if m_idx > 0 and mode_str == "ext":
                if not args.no_pause:
                    print("\n>>> Hãy cắm jack 3.5mm và chập chung 3 dây LA + RA + RL lại với nhau.")
                    input(">>> Sau khi chập xong, bấm Enter để bắt đầu chuỗi ngắn mạch NGOÀI...")
                else:
                    print("\n>>> Chuyển tiếp sang chuỗi NGẮN MẠCH NGOÀI (--no-pause)...")
            elif mode_str == "ext" and args.mode == "ext":
                print("\n>>> Đang chuẩn bị chạy chuỗi NGẮN MẠCH NGOÀI (đảm bảo đã chập LA + RA + RL).")

            for gain in GAINS:
                for fdr in ODRS_SPS:
                    for rep in range(1, args.repeats + 1):
                        raw_path = os.path.join(RAW_DIR, f"b1_{mode_str}_{fdr}sps_g{gain}_rep{rep}.csv")
                        if args.skip_existing and os.path.exists(raw_path):
                            print(f"\n--- [{mode_str.upper()}] ODR={fdr} SPS | Gain={gain} | Lần {rep}/{args.repeats} (ĐÃ CÓ -> BỎ QUA) ---")
                            continue
                        print(f"\n--- [{mode_str.upper()}] ODR={fdr} SPS | Gain={gain} | Lần {rep}/{args.repeats} ---")
                        _, uv, kv_e = capture_one_run(ser, mode_str, fdr, gain, rep, duration_sec=args.duration)
                        met = compute_b1_metrics(uv, fdr, trim_start_sec=1.0, target_steady_sec=60.0)
                        ds_uv = DATASHEET_SIGMA_UV[(fdr, gain)]
                        print(
                            f"  => Toàn băng σ={met['sigma_fullband_uv']:.3f} µVrms "
                            f"(datasheet={ds_uv:.1f} µVrms, tỉ số {met['sigma_fullband_uv']/ds_uv:.2f}×) | "
                            f"Trong dải 20–{met['f_high_hz']} Hz={met['rms_bandpass_uv']:.3f} µVrms | "
                            f"STATUS={kv_e.get('STATUS')}"
                        )
    finally:
        ser.close()
        set_windows_keep_awake(False)

    analyze_and_export(export_src, meta_info, force=args.force)


if __name__ == "__main__":
    main()
