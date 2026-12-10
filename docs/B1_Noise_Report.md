# Biên bản & Báo cáo Đo B-1: Nhiễu nền quy về đầu vào ADS1292R

## 1. Thông tin buổi đo & Cấu hình chuẩn
- **Thời gian xuất:** `2026-12-09 13:22:58`
- **Lần đo:** `final_v2` | **Git commit:** `8574394-dirty` | **Firmware:** `hw1_b1_v2_20261207` (`[env:bringup_hw1_usb]`, USB-CDC)
- **Nguồn cấp & An toàn:** Laptop **rút sạc (chạy pin)**; Radio Wi-Fi/BLE **TẮT**; CPU cố định `240 MHz`; không gắn điện cực lên người.
- **Điều kiện môi trường ghi nhận:** `VCC = 3.30 V`, Nhiệt độ phòng = `25.0 °C`
- **Thanh ghi khoá (DECISION_NOTES §9):** `CONFIG2=0xA0` ($V_\text{REF}=2.42\text{ V}$, LOFF tắt), `CH1SET=0x81`, `RLDSENS=0x2C`, `RESP2=0x03` (RLD bật, tham chiếu nội), `LOFFSENS=0x00`.
- **Nguồn xuất chính thức vào [`data/bench_hw1/B1_noise.csv`](../data/bench_hw1/B1_noise.csv):** **`ext`** (`Ngắn mạch ngoài chập LA+RA+RL, MUX=0x00`).

## 2. Bảng tổng hợp B-1 (Mean ± SD qua các lần lặp 60 s)

| Chế độ ngắn mạch | ODR (`SPS`) | Gain | Số lần lặp | Toàn băng $\sigma$ (`µVrms`) | Dải lọc IIR (`Hz`) | Trong dải lọc (`µVrms`) | Mốc Datasheet (`"datasheet"`, `µVrms`) | Tỉ số đo / Datasheet |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| Ngoài (`LA+RA+RL`) | 500 | 6 | 3 | 1.006 ± 0.015 | `20-237.5` | 0.865 ± 0.002 | 0.9 | 1.117× |
| Ngoài (`LA+RA+RL`) | 500 | 12 | 3 | 0.877 ± 0.004 | `20-237.5` | 0.739 ± 0.003 | 0.8 | 1.096× |
| Ngoài (`LA+RA+RL`) | 1000 | 6 | 3 | 1.385 ± 0.006 | `20-450.0` | 1.255 ± 0.005 | 1.3 | 1.065× |
| Ngoài (`LA+RA+RL`) | 1000 | 12 | 3 | 1.201 ± 0.013 | `20-450.0` | 1.063 ± 0.006 | 1.1 | 1.092× |
| Ngoài (`LA+RA+RL`) | 2000 | 6 | 3 | 3.150 ± 1.048 | `20-450.0` | 1.522 ± 0.016 | 2.2 | 1.432× |
| Ngoài (`LA+RA+RL`) | 2000 | 12 | 3 | 2.053 ± 0.002 | `20-450.0` | 1.274 ± 0.002 | 1.7 | 1.208× |
| Nội (`MUX=0x01`) | 500 | 6 | 3 | 0.911 ± 0.002 | `20-237.5` | 0.832 ± 0.004 | 0.9 | 1.013× |
| Nội (`MUX=0x01`) | 500 | 12 | 3 | 0.761 ± 0.004 | `20-237.5` | 0.696 ± 0.004 | 0.8 | 0.951× |
| Nội (`MUX=0x01`) | 1000 | 6 | 3 | 1.289 ± 0.009 | `20-450.0` | 1.217 ± 0.009 | 1.3 | 0.991× |
| Nội (`MUX=0x01`) | 1000 | 12 | 3 | 1.066 ± 0.004 | `20-450.0` | 1.011 ± 0.004 | 1.1 | 0.969× |
| Nội (`MUX=0x01`) | 2000 | 6 | 3 | 2.190 ± 0.004 | `20-450.0` | 1.473 ± 0.002 | 2.2 | 0.995× |
| Nội (`MUX=0x01`) | 2000 | 12 | 3 | 1.578 ± 0.002 | `20-450.0` | 1.214 ± 0.005 | 1.7 | 0.928× |

## 3. Chi tiết từng file đo thô 60 s

| Mode | ODR | Gain | Rep | Tổng mẫu | Mẫu ổn định (60s) | `FS_HZ` thực đo | `STATUS` | $\sigma$ toàn băng (`µVrms`) | Lọc nhân quả (`µVrms`) | File thô |
| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| `ext` | 1000 | 12 | 1 | 61000 | 60000 | 1000.936 | `PASS` | 1.188 | 1.060 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g12_rep1.csv` |
| `ext` | 1000 | 12 | 2 | 61000 | 60000 | 1000.944 | `PASS` | 1.214 | 1.059 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g12_rep2.csv` |
| `ext` | 1000 | 12 | 3 | 61000 | 60000 | 1000.952 | `PASS` | 1.201 | 1.070 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g12_rep3.csv` |
| `ext` | 1000 | 6 | 1 | 61000 | 60000 | 1000.944 | `PASS` | 1.383 | 1.252 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g6_rep1.csv` |
| `ext` | 1000 | 6 | 2 | 61000 | 60000 | 1000.944 | `PASS` | 1.392 | 1.261 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g6_rep2.csv` |
| `ext` | 1000 | 6 | 3 | 61000 | 60000 | 1000.937 | `PASS` | 1.379 | 1.251 | `evaluation/hw1_b1/runs/b1_ext_1000sps_g6_rep3.csv` |
| `ext` | 2000 | 12 | 1 | 122000 | 120000 | 2001.898 | `PASS` | 2.052 | 1.272 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g12_rep1.csv` |
| `ext` | 2000 | 12 | 2 | 122000 | 120000 | 2001.886 | `PASS` | 2.055 | 1.276 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g12_rep2.csv` |
| `ext` | 2000 | 12 | 3 | 122000 | 120000 | 2001.872 | `PASS` | 2.053 | 1.275 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g12_rep3.csv` |
| `ext` | 2000 | 6 | 1 | 122000 | 120000 | 2001.872 | `PASS` | 2.537 | 1.506 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g6_rep1.csv` |
| `ext` | 2000 | 6 | 2 | 122000 | 120000 | 2001.242 | `PASS` | 4.360 | 1.538 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g6_rep2.csv` |
| `ext` | 2000 | 6 | 3 | 122000 | 120000 | 2001.846 | `PASS` | 2.552 | 1.522 | `evaluation/hw1_b1/runs/b1_ext_2000sps_g6_rep3.csv` |
| `ext` | 500 | 12 | 1 | 30500 | 30000 | 500.461 | `PASS` | 0.878 | 0.741 | `evaluation/hw1_b1/runs/b1_ext_500sps_g12_rep1.csv` |
| `ext` | 500 | 12 | 2 | 30500 | 30000 | 500.461 | `PASS` | 0.879 | 0.740 | `evaluation/hw1_b1/runs/b1_ext_500sps_g12_rep2.csv` |
| `ext` | 500 | 12 | 3 | 30500 | 30000 | 500.465 | `PASS` | 0.873 | 0.735 | `evaluation/hw1_b1/runs/b1_ext_500sps_g12_rep3.csv` |
| `ext` | 500 | 6 | 1 | 30500 | 30000 | 500.456 | `PASS` | 1.023 | 0.867 | `evaluation/hw1_b1/runs/b1_ext_500sps_g6_rep1.csv` |
| `ext` | 500 | 6 | 2 | 30500 | 30000 | 500.465 | `PASS` | 0.999 | 0.864 | `evaluation/hw1_b1/runs/b1_ext_500sps_g6_rep2.csv` |
| `ext` | 500 | 6 | 3 | 30500 | 30000 | 500.468 | `PASS` | 0.994 | 0.864 | `evaluation/hw1_b1/runs/b1_ext_500sps_g6_rep3.csv` |
| `int` | 1000 | 12 | 1 | 61000 | 60000 | 1000.926 | `PASS` | 1.071 | 1.015 | `evaluation/hw1_b1/runs/b1_int_1000sps_g12_rep1.csv` |
| `int` | 1000 | 12 | 2 | 61000 | 60000 | 1000.919 | `PASS` | 1.062 | 1.007 | `evaluation/hw1_b1/runs/b1_int_1000sps_g12_rep2.csv` |
| `int` | 1000 | 12 | 3 | 61000 | 60000 | 1000.919 | `PASS` | 1.066 | 1.010 | `evaluation/hw1_b1/runs/b1_int_1000sps_g12_rep3.csv` |
| `int` | 1000 | 6 | 1 | 61000 | 60000 | 1000.905 | `PASS` | 1.280 | 1.209 | `evaluation/hw1_b1/runs/b1_int_1000sps_g6_rep1.csv` |
| `int` | 1000 | 6 | 2 | 61000 | 60000 | 1000.910 | `PASS` | 1.299 | 1.226 | `evaluation/hw1_b1/runs/b1_int_1000sps_g6_rep2.csv` |
| `int` | 1000 | 6 | 3 | 61000 | 60000 | 1000.912 | `PASS` | 1.287 | 1.215 | `evaluation/hw1_b1/runs/b1_int_1000sps_g6_rep3.csv` |
| `int` | 2000 | 12 | 1 | 122000 | 120000 | 2001.846 | `PASS` | 1.578 | 1.216 | `evaluation/hw1_b1/runs/b1_int_2000sps_g12_rep1.csv` |
| `int` | 2000 | 12 | 2 | 122000 | 120000 | 2001.851 | `PASS` | 1.581 | 1.217 | `evaluation/hw1_b1/runs/b1_int_2000sps_g12_rep2.csv` |
| `int` | 2000 | 12 | 3 | 122000 | 120000 | 2001.836 | `PASS` | 1.577 | 1.207 | `evaluation/hw1_b1/runs/b1_int_2000sps_g12_rep3.csv` |
| `int` | 2000 | 6 | 1 | 122000 | 120000 | 2001.830 | `PASS` | 2.194 | 1.471 | `evaluation/hw1_b1/runs/b1_int_2000sps_g6_rep1.csv` |
| `int` | 2000 | 6 | 2 | 122000 | 120000 | 2001.846 | `PASS` | 2.190 | 1.474 | `evaluation/hw1_b1/runs/b1_int_2000sps_g6_rep2.csv` |
| `int` | 2000 | 6 | 3 | 122000 | 120000 | 2001.849 | `PASS` | 2.186 | 1.475 | `evaluation/hw1_b1/runs/b1_int_2000sps_g6_rep3.csv` |
| `int` | 500 | 12 | 1 | 30500 | 30000 | 500.462 | `PASS` | 0.761 | 0.696 | `evaluation/hw1_b1/runs/b1_int_500sps_g12_rep1.csv` |
| `int` | 500 | 12 | 2 | 30500 | 30000 | 500.466 | `PASS` | 0.757 | 0.692 | `evaluation/hw1_b1/runs/b1_int_500sps_g12_rep2.csv` |
| `int` | 500 | 12 | 3 | 30500 | 30000 | 500.465 | `PASS` | 0.764 | 0.700 | `evaluation/hw1_b1/runs/b1_int_500sps_g12_rep3.csv` |
| `int` | 500 | 6 | 1 | 30500 | 30000 | 500.435 | `PASS` | 0.913 | 0.837 | `evaluation/hw1_b1/runs/b1_int_500sps_g6_rep1.csv` |
| `int` | 500 | 6 | 2 | 30500 | 30000 | 500.443 | `PASS` | 0.910 | 0.830 | `evaluation/hw1_b1/runs/b1_int_500sps_g6_rep2.csv` |
| `int` | 500 | 6 | 3 | 30500 | 30000 | 500.449 | `PASS` | 0.912 | 0.830 | `evaluation/hw1_b1/runs/b1_int_500sps_g6_rep3.csv` |
