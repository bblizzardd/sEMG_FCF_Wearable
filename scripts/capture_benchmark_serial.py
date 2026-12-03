#!/usr/bin/env python3
"""
scripts/capture_benchmark_serial.py
================================================================================
Tự động kết nối cổng Serial của ESP32-S3 (@ 2000000 baud), gửi lệnh 'b' để chạy
Parity Check + Embedded Benchmark (1000 vòng lặp), in trực tiếp ra màn hình và
lưu toàn bộ Bảng 1, Bảng 3, Bảng 4 vào evaluation/benchmark_results_onchip.md
================================================================================
Cách dùng:
    python scripts/capture_benchmark_serial.py          # Tự động dò cổng COM
    python scripts/capture_benchmark_serial.py COM5     # Chỉ định cổng COM cụ thể
"""

import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("[!] Chưa cài pyserial. Cài đặt bằng: pip install pyserial")
    sys.exit(1)


def find_esp32_port():
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        desc = (p.description or "").lower()
        if any(k in desc for k in ["usb", "jtag", "serial", "cp210", "ch340", "esp32"]):
            return p.device
    return ports[0].device if ports else None


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else find_esp32_port()
    if not port:
        print("[!] Không tìm thấy cổng COM nào của ESP32-S3. Hãy kiểm tra cáp USB!")
        sys.exit(1)

    baud = 2000000
    print(f"[*] Đang mở cổng {port} @ {baud} baud...")
    os.makedirs("evaluation", exist_ok=True)
    out_path = os.path.join("evaluation", "benchmark_results_onchip.md")

    captured_lines = []
    with serial.Serial(port, baud, timeout=0.5) as ser:
        time.sleep(0.5)
        ser.reset_input_buffer()
        # Gửi lệnh 'b' để kích hoạt lại trọn bộ Parity Check & Benchmark 1000 vòng
        ser.write(b"b")
        ser.flush()
        print("[*] Đã gửi lệnh 'b' tới ESP32-S3. Đang thu kết quả đo (khoảng 5-10 giây)...\n")

        start_t = time.time()
        done = False
        while time.time() - start_t < 30.0:
            raw = ser.readline()
            if not raw:
                if done:
                    break
                continue
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            # Bỏ qua các dòng telemetry cảm biến nếu có
            if line.startswith("$D,") or line.startswith("Raw:"):
                continue
            print(line)
            captured_lines.append(line)
            if "HƯỚNG DẪN ĐIỀU KHIỂN QUA SERIAL MONITOR" in line:
                done = True
                start_t = time.time() - 28.5  # Đọc nốt phần menu cuối trong 1.5s

    if captured_lines:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("# Kết quả Đo Nhúng Thực Tế trên ESP32-S3 (On-Device Benchmark)\n\n")
            f.write("```text\n")
            f.write("\n".join(captured_lines))
            f.write("\n```\n")
        print(f"\n[+] Đã lưu toàn bộ kết quả đo từ chip vào: {out_path}")
    else:
        print("\n[!] Chưa nhận được phản hồi từ ESP32-S3. Hãy chắc chắn bạn đã nạp môi trường [env:benchmark_esp32s3]!")


if __name__ == "__main__":
    main()
