# Biên bản & Báo cáo Đo B-1: Nhiễu nền quy về đầu vào ADS1292R

## 1. Thông tin buổi đo & Cấu hình chuẩn
- **Thời gian xuất:** `2026-12-08 10:05:29`
- **Lần đo:** `final` | **Git commit:** `c8999df-dirty` | **Firmware:** `hw1_b1_v2_20261207` (`[env:bringup_hw1_usb]`, USB-CDC)
- **Nguồn cấp & An toàn:** Laptop **rút sạc (chạy pin)**; Radio Wi-Fi/BLE **TẮT**; CPU cố định `240 MHz`; không gắn điện cực lên người.
- **Điều kiện môi trường ghi nhận:** `VCC = 3.30 V`, Nhiệt độ phòng = `25.0 °C`
- **Thanh ghi khoá (DECISION_NOTES §9):** `CONFIG2=0xA0` ($V_\text{REF}=2.42\text{ V}$, LOFF tắt), `CH1SET=0x81`, `RLDSENS=0x2C`, `RESP2=0x03` (RLD bật, tham chiếu nội), `LOFFSENS=0x00`.
- **Nguồn xuất chính thức vào [`data/bench_hw1/B1_noise.csv`](../data/bench_hw1/B1_noise.csv):** **`ext`** (`Ngắn mạch ngoài chập LA+RA+RL, MUX=0x00`).

## 2. Bảng tổng hợp B-1 (Mean ± SD qua các lần lặp 60 s)

| Chế độ ngắn mạch | ODR (`SPS`) | Gain | Số lần lặp | Toàn băng $\sigma$ (`µVrms`) | Dải lọc IIR (`Hz`) | Trong dải lọc (`µVrms`) | Mốc Datasheet (`"datasheet"`, `µVrms`) | Tỉ số đo / Datasheet |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Ngoài (`LA+RA+RL`) | 500 | 6 | 3 | 0.984 ± 0.076 | `20-237.5` | 0.855 ± 0.009 | 0.9 | 1.093× |
| Ngoài (`LA+RA+RL`) | 500 | 12 | 3 | 1.471 ± 1.088 | `20-237.5` | 0.866 ± 0.198 | 0.8 | 1.838× |
| Ngoài (`LA+RA+RL`) | 1000 | 6 | 3 | 1.360 ± 0.003 | `20-450.0` | 1.268 ± 0.001 | 1.3 | 1.046× |
| Ngoài (`LA+RA+RL`) | 1000 | 12 | 3 | 1.595 ± 0.776 | `20-450.0` | 1.148 ± 0.135 | 1.1 | 1.45× |
| Ngoài (`LA+RA+RL`) | 2000 | 6 | 3 | 2.265 ± 0.007 | `20-450.0` | 1.537 ± 0.005 | 2.2 | 1.03× |
| Ngoài (`LA+RA+RL`) | 2000 | 12 | 3 | 1.664 ± 0.003 | `20-450.0` | 1.286 ± 0.006 | 1.7 | 0.979× |
| Nội (`MUX=0x01`) | 500 | 6 | 3 | 0.906 ± 0.002 | `20-237.5` | 0.829 ± 0.004 | 0.9 | 1.006× |
| Nội (`MUX=0x01`) | 500 | 12 | 3 | 0.766 ± 0.004 | `20-237.5` | 0.702 ± 0.004 | 0.8 | 0.957× |
| Nội (`MUX=0x01`) | 1000 | 6 | 3 | 1.286 ± 0.000 | `20-450.0` | 1.214 ± 0.001 | 1.3 | 0.989× |
| Nội (`MUX=0x01`) | 1000 | 12 | 3 | 1.070 ± 0.002 | `20-450.0` | 1.014 ± 0.001 | 1.1 | 0.973× |
| Nội (`MUX=0x01`) | 2000 | 6 | 3 | 2.194 ± 0.002 | `20-450.0` | 1.475 ± 0.004 | 2.2 | 0.997× |
| Nội (`MUX=0x01`) | 2000 | 12 | 3 | 1.581 ± 0.005 | `20-450.0` | 1.219 ± 0.004 | 1.7 | 0.93× |

## 3. Chi tiết từng file đo thô 60 s

| Mode | ODR | Gain | Rep | Tổng mẫu | Mẫu ổn định (60s) | `FS_HZ` thực đo | `STATUS` | $\sigma$ toàn băng (`µVrms`) | Lọc nhân quả (`µVrms`) | File thô |
| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| `ext` | 1000 | 12 | 1 | 61000 | 60000 | 1000.591 | `PASS` | 1.153 | 1.076 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g12_rep1.csv` |
| `ext` | 1000 | 12 | 2 | 61000 | 60000 | 1000.589 | `PASS` | 2.491 | 1.304 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g12_rep2.csv` |
| `ext` | 1000 | 12 | 3 | 61000 | 60000 | 1000.590 | `PASS` | 1.141 | 1.065 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g12_rep3.csv` |
| `ext` | 1000 | 6 | 1 | 61000 | 60000 | 1000.588 | `PASS` | 1.361 | 1.268 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g6_rep1.csv` |
| `ext` | 1000 | 6 | 2 | 61000 | 60000 | 1000.590 | `PASS` | 1.356 | 1.267 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g6_rep2.csv` |
| `ext` | 1000 | 6 | 3 | 61000 | 60000 | 1000.591 | `PASS` | 1.362 | 1.270 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g6_rep3.csv` |
| `ext` | 2000 | 12 | 1 | 122000 | 120000 | 2001.176 | `PASS` | 1.666 | 1.292 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g12_rep1.csv` |
| `ext` | 2000 | 12 | 2 | 122000 | 120000 | 2001.177 | `PASS` | 1.666 | 1.286 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g12_rep2.csv` |
| `ext` | 2000 | 12 | 3 | 122000 | 120000 | 2001.183 | `PASS` | 1.661 | 1.281 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g12_rep3.csv` |
| `ext` | 2000 | 6 | 1 | 122000 | 120000 | 2001.181 | `PASS` | 2.271 | 1.543 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g6_rep1.csv` |
| `ext` | 2000 | 6 | 2 | 122000 | 120000 | 2001.182 | `PASS` | 2.258 | 1.535 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g6_rep2.csv` |
| `ext` | 2000 | 6 | 3 | 122000 | 120000 | 2001.183 | `PASS` | 2.268 | 1.532 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g6_rep3.csv` |
| `ext` | 500 | 12 | 1 | 30500 | 30000 | 500.296 | `PASS` | 0.837 | 0.747 | `evaluation/hw1_b1/runs/b1_ext_500sps_g12_rep1.csv` |
| `ext` | 500 | 12 | 2 | 30500 | 30000 | 500.297 | `PASS` | 0.848 | 0.755 | `evaluation/hw1_b1/runs/b1_ext_500sps_g12_rep2.csv` |
| `ext` | 500 | 12 | 3 | 30500 | 30000 | 500.296 | `PASS` | 2.727 | 1.095 | `evaluation/hw1_b1/runs/b1_ext_500sps_g12_rep3.csv` |
| `ext` | 500 | 6 | 1 | 30500 | 30000 | 500.306 | `PASS` | 0.942 | 0.851 | `evaluation/hw1_b1/runs/b1_ext_500sps_g6_rep1.csv` |
| `ext` | 500 | 6 | 2 | 30500 | 30000 | 500.306 | `PASS` | 0.938 | 0.847 | `evaluation/hw1_b1/runs/b1_ext_500sps_g6_rep2.csv` |
| `ext` | 500 | 6 | 3 | 30500 | 30000 | 500.301 | `PASS` | 1.072 | 0.865 | `evaluation/hw1_b1/runs/b1_ext_500sps_g6_rep3.csv` |
| `int` | 1000 | 12 | 1 | 61000 | 60000 | 1000.612 | `PASS` | 1.071 | 1.014 | `evaluation/hw1_b1/runs/b1_int_1000sps_g12_rep1.csv` |
| `int` | 1000 | 12 | 2 | 61000 | 60000 | 1000.613 | `PASS` | 1.071 | 1.014 | `evaluation/hw1_b1/runs/b1_int_1000sps_g12_rep2.csv` |
| `int` | 1000 | 12 | 3 | 61000 | 60000 | 1000.614 | `PASS` | 1.068 | 1.012 | `evaluation/hw1_b1/runs/b1_int_1000sps_g12_rep3.csv` |
| `int` | 1000 | 6 | 1 | 61000 | 60000 | 1000.613 | `PASS` | 1.286 | 1.214 | `evaluation/hw1_b1/runs/b1_int_1000sps_g6_rep1.csv` |
| `int` | 1000 | 6 | 2 | 61000 | 60000 | 1000.613 | `PASS` | 1.285 | 1.215 | `evaluation/hw1_b1/runs/b1_int_1000sps_g6_rep2.csv` |
| `int` | 1000 | 6 | 3 | 61000 | 60000 | 1000.613 | `PASS` | 1.286 | 1.213 | `evaluation/hw1_b1/runs/b1_int_1000sps_g6_rep3.csv` |
| `int` | 2000 | 12 | 1 | 122000 | 120000 | 2001.226 | `PASS` | 1.585 | 1.223 | `evaluation/hw1_b1/runs/b1_int_2000sps_g12_rep1.csv` |
| `int` | 2000 | 12 | 2 | 122000 | 120000 | 2001.226 | `PASS` | 1.576 | 1.216 | `evaluation/hw1_b1/runs/b1_int_2000sps_g12_rep2.csv` |
| `int` | 2000 | 12 | 3 | 122000 | 120000 | 2001.222 | `PASS` | 1.583 | 1.217 | `evaluation/hw1_b1/runs/b1_int_2000sps_g12_rep3.csv` |
| `int` | 2000 | 6 | 1 | 122000 | 120000 | 2001.224 | `PASS` | 2.192 | 1.471 | `evaluation/hw1_b1/runs/b1_int_2000sps_g6_rep1.csv` |
| `int` | 2000 | 6 | 2 | 122000 | 120000 | 2001.221 | `PASS` | 2.194 | 1.476 | `evaluation/hw1_b1/runs/b1_int_2000sps_g6_rep2.csv` |
| `int` | 2000 | 6 | 3 | 122000 | 120000 | 2001.222 | `PASS` | 2.195 | 1.479 | `evaluation/hw1_b1/runs/b1_int_2000sps_g6_rep3.csv` |
| `int` | 500 | 12 | 1 | 30500 | 30000 | 500.306 | `PASS` | 0.761 | 0.698 | `evaluation/hw1_b1/runs/b1_int_500sps_g12_rep1.csv` |
| `int` | 500 | 12 | 2 | 30500 | 30000 | 500.306 | `PASS` | 0.768 | 0.706 | `evaluation/hw1_b1/runs/b1_int_500sps_g12_rep2.csv` |
| `int` | 500 | 12 | 3 | 30500 | 30000 | 500.305 | `PASS` | 0.768 | 0.702 | `evaluation/hw1_b1/runs/b1_int_500sps_g12_rep3.csv` |
| `int` | 500 | 6 | 1 | 30500 | 30000 | 500.306 | `PASS` | 0.908 | 0.834 | `evaluation/hw1_b1/runs/b1_int_500sps_g6_rep1.csv` |
| `int` | 500 | 6 | 2 | 30500 | 30000 | 500.307 | `PASS` | 0.904 | 0.827 | `evaluation/hw1_b1/runs/b1_int_500sps_g6_rep2.csv` |
| `int` | 500 | 6 | 3 | 30500 | 30000 | 500.307 | `PASS` | 0.906 | 0.826 | `evaluation/hw1_b1/runs/b1_int_500sps_g6_rep3.csv` |
