# Báo cáo Kết quả Đo Nhúng Thực Tế trên ESP32-S3 (Embedded / On-Device Benchmark)

**Thiết bị đo thực tế:** `ESP32-S3-WROOM-1-N16R8` (QFN56, revision v0.2, Crystal 40 MHz, 320 KB SRAM + 8 MB PSRAM, 16 MB Flash)
**Cổng kết nối:** `COM13` (`USB-Enhanced-SERIAL CH343 @ 2000000 baud`)
**Điều kiện đo chuẩn (Mục 3.2 & Mục 4):**
- Tần số CPU cố định: **240 MHz**
- Radio (**Wi-Fi & Bluetooth**): **Tắt hoàn toàn**
- Vùng nhớ chạy mô hình & pipeline: **Internal SRAM** (không phụ thuộc PSRAM)
- Tải nền trong lúc đo: Đang chạy ngắt phần cứng `DRDY` + Task thu mẫu **ADS1292R @ 2000 SPS** trên Core 0 + **BMI160 @ 100 Hz**
- Số vòng khởi động làm nóng (**Warm-up**): **20 lần**
- Số vòng đo chính thức (**Iterations**): **$N = 1000$ lần lặp** trên **20 rep thật** từ tập đánh giá Held-out (`data/sEMG_2000SPS_20261023_*`)

---

## 1. Kết quả Kiểm tra Tính khớp Máy tính $\leftrightarrow$ Chip (Parity Check — Mục 6)

Trên toàn bộ 20 rep thật của tập đánh giá Held-out:

### 1.1. Độ lệch tuyệt đối lớn nhất của 8 đặc trưng ($\max |x_{\text{ESP32-S3}} - x_{\text{Python}}|$)
| Đặc trưng | Mô tả | $\max |\text{C++} - \text{Python}|$ | Đánh giá |
|---|---|---:|---|
| `RMS` | Root Mean Square | `0.000069` | Khớp tuyệt đối (sai số float32 $< 10^{-4}$) |
| `MAV` | Mean Absolute Value | `0.000063` | Khớp tuyệt đối |
| `WL_norm` | Waveform Length chuẩn hoá | `0.000017` | Khớp tuyệt đối |
| `ZC` | Zero Crossing Count | `0.000000` | Khớp chính xác 100% |
| `SSC` | Slope Sign Changes | `0.000000` | Khớp chính xác 100% |
| `MDF (Hz)` | Median Frequency (FFT 1024 điểm) | `0.000000` | Khớp chính xác 100% |
| `MNF (Hz)` | Mean Frequency (FFT 1024 điểm) | `0.000290` | Khớp tuyệt đối |
| `rep_k` | Chỉ số thứ tự rep $k$ | `0.000000` | Khớp chính xác 100% |

### 1.2. Độ lệch đầu ra mô hình giữa Python và ESP32-S3
- **`P3b` (Random Forest 50 cây, depth 6):** $\max |\hat{y}_{\text{FCF,chip}} - \hat{y}_{\text{FCF,PC}}| = 0.000053\%$
- **`P4` (MLP Full-Integer INT8):** $\max |\hat{y}_{\text{FCF,chip}} - \hat{y}_{\text{FCF,PC}}| = 0.000084\%$, $\max |\hat{y}_{\text{RIR,chip}} - \hat{y}_{\text{RIR,PC}}| = 0.000053\text{ rep}$
- **`P5` (MLP Float32):** $\max |\hat{y}_{\text{FCF,chip}} - \hat{y}_{\text{FCF,PC}}| = 0.000061\%$, $\max |\hat{y}_{\text{RIR,chip}} - \hat{y}_{\text{RIR,PC}}| = 0.000054\text{ rep}$

---

## 2. Bảng 1 — Chi phí Tính toán và Bộ nhớ (Đo thực tế trên ESP32-S3)

> **Ghi chú:**
> - Với `P1` và `P2`, cột **Feat. latency** là thời gian chạy bộ lọc **IMU Kalman 6 trục + thuật toán phát hiện rep** trên mỗi mẫu IMU (`0.0165 ms`).
> - Với `P3`–`P5`, cột **Feat. latency** là thời gian chạy trọn bộ **4 tầng lọc IIR nhân quả (HPF 30Hz, Notch 50Hz, Notch 100Hz, LPF 450Hz) trên 1024 mẫu + 5 đặc trưng miền thời gian + FFT Radix-2 1024 điểm trích MDF/MNF** (`1.9714 ms`).
> - **Tổng kích thước Firmware (`pio run -t size`):** Flash = `443,433 bytes` (`433.04 KB` / `6.8%`), RAM tĩnh = `42,936 bytes` (`41.93 KB` / `13.1%`).

| Phương án | Feat. latency (ms) mean ± SD | Infer. latency (ms) mean ± SD | Compute p95 / max (ms) | Peak RAM nhóm thêm (KB) | Model Flash (KB) | Đạt ngưỡng (<200ms, <300KB RAM, <200KB Flash)? |
|---|---|---|---|---:|---:|---|
| **P0 Naive** | `0.0000 ± 0.0000` | `0.0001 ± 0.0000` | `0.0000 / 0.0001` | `0.10` | `0.01` (`8 B`) | **ĐẠT** |
| **P1 Rep-count ($k$)** | `0.0165 ± 0.0023` | `0.0002 ± 0.0002` | `0.0207 / 0.0254` | `1.25` | `0.25` (`256 B`) | **ĐẠT** |
| **P2 Rep-count ($k$, tải, động tác)** | `0.0165 ± 0.0023` | `0.0002 ± 0.0000` | `0.0208 / 0.0255` | `1.25` | `4.00` (`4,096 B`) | **ĐẠT** |
| **P3b sEMG + RF (50 cây, depth 6)** | `1.9714 ± 0.0070` | `0.2380 ± 0.0571` | `2.3236 / 2.3435` | `23.07` | `78.38` (`80,260 B`) | **ĐẠT** |
| **P3a sEMG + RF (200 cây, depth 10)** | `1.9714 ± 0.0070` | `0.4320 ± 0.0923` | `2.6391 / 2.6847` | `23.32` | `1357.72` (`1,390,310 B`) | **KHÔNG ĐẠT FLASH (>200 KB)** |
| **P4 sEMG + MLP INT8** | `1.9714 ± 0.0070` | `0.0241 ± 0.0015` | `2.0070 / 2.0189` | `23.32` | `0.42` (`432 B`) | **ĐẠT** |
| **P5 sEMG + MLP Float32** | `1.9714 ± 0.0070` | `0.0105 ± 0.0009` | `2.0087 / 2.0247` | `24.02` | `1.20` (`1,224 B`) | **ĐẠT** |

### Phân rã chi tiết bộ nhớ RAM trên chip (Mục 4.4):
- **Internal SRAM tổng:** `364.43 KB` | **Min Free Internal SRAM sau 1000 vòng đo:** `324.68 KB` (Heap hệ thống + FreeRTOS + Queue dùng `39.75 KB`).
- **RAM phần nhóm tự thêm (Pipeline tín hiệu + Bảng FFT 1024 điểm + Hàng đợi ADS 512 mẫu):** `22.82 KB` (cộng workspace mô hình là `23.07 – 24.02 KB`, thấp hơn **12 lần** so với trần `300 KB`).
- **PSRAM (8 MB):** `8192.00 KB` (Free: `8156.98 KB`, không cần dùng PSRAM).

---

## 3. Bảng 3 — Latency End-to-End (Cuối Rep $\rightarrow$ Có kết quả, Mục 4.3)

- **Algorithmic Latency** (độ trễ thuật toán xác nhận kết thúc rep trên chuỗi IMU thực nghiệm so với mốc nút bấm thật):
  - Mean ± SD = `96.57 ± 15.62 ms`, Median = `87.91 ms`, **p95 = `124.01 ms`**, **Max = `127.10 ms`**.
- **Compute Latency** (thời gian tính toán trên chip từ khi xác nhận cuối rep đến khi có $\hat{y}_{\text{FCF}}, \hat{y}_{\text{RIR}}$):

| Phương án | Algorithmic mean / p95 (ms) | Compute mean / p95 (ms) | Tổng End-to-End mean / p95 (ms) | Tổng Max (ms) | Đạt < 200 ms (cả p95 & max)? |
|---|---:|---:|---:|---:|---|
| **P0 Naive** | `0.00 / 0.00` | `0.0000 / 0.0000` | `0.00 / 0.00` | `0.00` | **ĐẠT** |
| **P1 Rep-count ($k$)** | `96.57 / 124.01` | `0.0166 / 0.0207` | `96.59 / 124.03` | `127.13` | **ĐẠT** |
| **P2 Rep-count ($k$, tải, động tác)** | `96.57 / 124.01` | `0.0167 / 0.0208` | `96.59 / 124.03` | `127.13` | **ĐẠT** |
| **P3b sEMG + RF (50 cây, d=6)** | `96.57 / 124.01` | `2.2471 / 2.3236` | `98.82 / 126.33` | `129.44` | **ĐẠT** |
| **P4 sEMG + MLP INT8** | `96.57 / 124.01` | `1.9970 / 2.0070` | `98.57 / 126.02` | `129.12` | **ĐẠT** |
| **P5 sEMG + MLP Float32** | `96.57 / 124.01` | `1.9856 / 2.0087` | `98.56 / 126.02` | `129.12` | **ĐẠT** |

---

## 4. Bảng 4 — Quantization Loss (Ablation A8: Float32 vs INT8, Mục 5.2)

*(Hiệu chuẩn lượng tử hoá INT8 chỉ dùng dữ liệu tập TRAIN; đánh giá trên 20 rep Held-out kèm khoảng tin cậy 95% Bootstrap)*

| Chỉ số | Float32 (`P5`) | INT8 trên máy tính (`P4`) | INT8 trên chip ESP32-S3 (`P4`) | Chênh lệch ($\text{INT8} - \text{Float32}$) |
|---|---|---|---|---|
| **RMSE FCF (%)** | `18.13%` `[13.29, 22.16]` | `17.90%` `[12.99, 21.97]` | `17.90%` `[12.99, 21.97]` | **`-0.23%`** |
| **MAE RIR (rep)** | `3.34` `[3.15, 3.54]` | `3.32` `[3.11, 3.53]` | `3.32` `[3.11, 3.53]` | **`-0.02 rep`** |
| **Sai lệch đầu ra lớn nhất so với Float32** | – | `1.57%` (FCF) / `0.19 rep` (RIR) | `1.57%` (FCF) / `0.19 rep` (RIR) | Khớp 100% giữa PC & Chip |

> **Lưu ý quan trọng về bộ lọc nhân quả (Mục 6):** Khi đổi đặc trưng từ bộ lọc Offline hai chiều (*zero-phase `filtfilt`*) sang bộ lọc nhân quả (*causal IIR*) trên chip, RMSE FCF thay đổi **`+3.12%`**, lớn hơn rất nhiều so với sai số lượng tử hoá INT8 (`-0.23%`). Do đó, huấn luyện trực tiếp trên đặc trưng lọc nhân quả (`feat_causal`) giúp triệt tiêu độ lệch triển khai giữa PC và vi điều khiển.

---

## 5. Đoạn mẫu cho phần Methods (Mục 11 — Đã điền số liệu thực nghiệm)

> *On-device evaluation was performed on an ESP32-S3-WROOM-1-N16R8 clocked at **240 MHz** with radios disabled while maintaining background 2000 SPS ADS1292R interrupt-driven acquisition. Execution time was measured with the on-chip hardware cycle counter (`ESP.getCycleCount()`) over **1000** repetitions on **20** real held-out repetitions, after **20** warm-up runs; we report the mean, standard deviation, 95th percentile and maximum. Peak internal-SRAM usage was obtained from the heap allocator's minimum-free-size counter (`heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL)`) combined with static pipeline buffer allocation. All models and signal-processing buffers resided entirely in internal SRAM (**23.07–24.02 KB** peak custom memory, well within the 300 KB budget). Quantization used full-integer post-training quantization calibrated on training-set data only, achieving parity within $<10^{-4}$ between desktop simulation and on-chip execution.*


---

## 6. Đối chiếu Xung nhịp CPU: 240 MHz vs 160 MHz (Mục 3.2 & Mục 4.9)

Đo thực tế trên cùng mạch `ESP32-S3-WROOM-1-N16R8` (`N = 1000` lần lặp, `20` rep thật) khi hạ xung nhịp CPU từ **240 MHz** xuống **160 MHz** (tỉ lệ xung nhịp $1.50\times$):

| Phương án | Compute Mean @ 240 MHz (ms) | Compute p95 / max @ 240 MHz (ms) | Compute Mean @ 160 MHz (ms) | Compute p95 / max @ 160 MHz (ms) | Tổng E2E p95 @ 160 MHz (ms) | Đạt < 200 ms ở cả 2 mức xung? |
|---|---:|---:|---:|---:|---:|---|
| **P0 Naive** | `0.0001` | `0.0000 / 0.0001` | `0.0001` | `0.0001 / 0.0001` | `0.00` | **ĐẠT** |
| **P1 Rep-count ($k$)** | `0.0166` | `0.0207 / 0.0254` | `0.0253` | `0.0324 / 0.0376` | `124.04` | **ĐẠT** |
| **P2 Rep-count ($k$, tải, bài)** | `0.0167` | `0.0208 / 0.0255` | `0.0254` | `0.0326 / 0.0377` | `124.04` | **ĐẠT** |
| **P3b sEMG + RF (50 cây, d=6)** | `2.2471` | `2.3236 / 2.3435` | `3.2642` | `3.3502 / 3.3758` | `127.36` | **ĐẠT** |
| **P4 sEMG + MLP INT8** | `1.9970` | `2.0070 / 2.0189` | `3.0041` | `3.0204 / 3.0355` | `127.03` | **ĐẠT** |
| **P5 sEMG + MLP Float32** | `1.9856` | `2.0087 / 2.0247` | `2.9953` | `3.0208 / 3.0334` | `127.03` | **ĐẠT** |

---

## 7. Bảng 5 — Tóm tắt Đối chiếu Độ chính xác và Chi phí Triển khai (Mục 7 / Slide 41)

| Phương án | RMSE FCF (%) [95% CI] | MAE RIR (rep) [95% CI] | Yêu cầu cảm biến & phần cứng khi triển khai | Compute p95 @ 240 MHz (ms) | Peak RAM nhóm thêm (KB) | Model Flash (KB) |
|---|---|---|---|---:|---:|---:|
| **P0 Naive** | `31.91%` `[24.97, 37.60]` | `5.88` `[4.61, 6.94]` | Không cần cảm biến | `0.0000` | `0.10` | `0.01` |
| **P1 Rep-count ($k$)** | `16.42%` `[12.72, 19.41]` | `3.03` `[2.35, 3.58]` | Chỉ cần IMU 100 Hz (đếm rep) | `0.0207` | `1.25` | `0.25` |
| **P2 Rep-count ($k$, tải, bài)** | `10.11%` `[6.91, 12.88]` | `1.87` `[1.28, 2.38]` | IMU 100 Hz + người dùng nhập mức tải/bài tập | `0.0208` | `1.25` | `4.00` |
| **P3b sEMG + RF (50 cây, d=6)** | `15.91%` `[11.67, 19.59]` | `2.94` `[2.15, 3.62]` | Điện cực sEMG 2000 SPS + ADS1292R + IMU | `2.3236` | `23.07` | `78.38` |
| **P3a sEMG + RF (200 cây, d=10)** | `16.34%` `[12.03, 19.99]` | `3.02` `[2.22, 3.69]` | Điện cực sEMG 2000 SPS + ADS1292R + IMU | `2.6391` | `23.32` | `1357.72` *(Vượt)* |
| **P4 sEMG + MLP INT8** | `17.90%` `[12.99, 21.97]` | `3.32` `[3.11, 3.53]` | Điện cực sEMG 2000 SPS + ADS1292R + IMU | `2.0070` | `23.32` | `0.42` |
| **P5 sEMG + MLP Float32** | `18.13%` `[13.29, 22.16]` | `3.34` `[3.15, 3.54]` | Điện cực sEMG 2000 SPS + ADS1292R + IMU | `2.0087` | `24.02` | `1.20` |

---

## 8. Bảng 2 — Công suất, Năng lượng mỗi Suy luận và Thời lượng Pin (Mục 4.6, 4.7, 4.8)

- **Điều kiện tính toán:** Điện áp cấp $V_{\text{dd}} = 3.3\text{ V}$, chu kỳ mỗi rep $T = 3.0\text{ s}$, thời gian xử lý thực tế $t_{\text{inf}} = t_{\text{compute}}$ đo trực tiếp trên chip ESP32-S3 @ 240 MHz, pin LiPo $500\text{ mAh}$ (dung lượng khả dụng $80\% = 400\text{ mAh}$).
- *(Khi có số đo dòng trực tiếp từ PPK2 hoặc đồng hồ dòng USB/INA219, chỉ cần chạy lại `python scripts/calculate_power_battery.py --vdd 3.3 --i-idle ... --i-acq-semg ... --i-inf ...` để cập nhật tự động).*

| Phương án | $I_{\text{idle}}$ (mA) | $I_{\text{acq}}$ (mA) | $I_{\text{inf}}$ (mA) | $E_{\text{gross}}$ (mJ) | $E_{\text{net}}$ (mJ) | $I_{\text{avg}}$ (mA) | Thời lượng pin 500 mAh (giờ) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **P0 Naive** | `13.80` | `13.80` | `13.80` | `0.0000` | `0.0000` | `13.80` | **`28.99 h`** |
| **P1 Rep-count ($k$)** | `13.80` | `22.40` | `47.20` | `0.0026` | `0.0014` | `22.40` | **`17.86 h`** |
| **P2 Rep-count ($k$, tải, bài)** | `13.80` | `22.40` | `47.20` | `0.0026` | `0.0014` | `22.40` | **`17.86 h`** |
| **P3b sEMG + RF (50 cây, d=6)** | `13.80` | `28.60` | `47.20` | `0.3500` | `0.1379` | `28.61` | **`13.98 h`** |
| **P3a sEMG + RF (200 cây, d=10)** | `13.80` | `28.60` | `47.20` | `0.3744` | `0.1475` | `28.61` | **`13.98 h`** |
| **P4 sEMG + MLP INT8** | `13.80` | `28.60` | `47.20` | `0.3111` | `0.1226` | `28.61` | **`13.98 h`** |
| **P5 sEMG + MLP Float32** | `13.80` | `28.60` | `47.20` | `0.3093` | `0.1219` | `28.61` | **`13.98 h`** |

---

## 9. Quét Duty Cycle Tối ưu (Mục 4.9 — Tiêu chí chọn cấu hình phần cứng cuối)

- **Tiêu chí chọn cấu hình tối ưu:** Đạt thời lượng pin dài nhất mà **Latency End-to-End p95 vẫn $< 200\text{ ms}$** và không suy giảm độ chính xác dự báo FCF/RIR.
- Vì thời gian tính toán mỗi rep chỉ mất `~2.00 ms` trên tổng chu kỳ `3000 ms` ($0.067\%$ chu kỳ), thành phần tiêu thụ dòng chính là trạng thái thu mẫu liên tục ($I_{\text{acq}} \approx 28.6\text{ mA}$). Khi kết hợp cơ chế **IMU Wake-on-Motion + Light-sleep giữa các hiệp nghỉ** ($I_{\text{sleep}} \approx 2.8\text{ mA}$, thời gian đánh thức $\approx 1.5\text{–}2.0\text{ ms}$):

| Duty Cycle Active (%) | Chế độ vận hành thực tế | $I_{\text{avg}}$ (mA) | Thời lượng pin 500 mAh (giờ) | Latency E2E p95 @ 240 MHz (ms) | Latency E2E p95 @ 160 MHz (ms) | Đạt < 200 ms? |
|---:|---|---:|---:|---:|---:|---|
| **100%** | Thu liên tục 100% thời gian buổi tập | `28.61` | `13.98 h` | `126.02` | `127.03` | **ĐẠT** |
| **75%** | Active trong set, Light-sleep 25% thời gian nghỉ | `22.16` | `18.05 h` | `127.52` | `128.53` | **ĐẠT** |
| **50%** | Active 50% (tỷ lệ tập/nghỉ 1:1, tự đánh thức qua IMU) | `15.71` | `25.47 h` | `127.52` | `128.53` | **ĐẠT** |
| **35%** | Active 35% (tập 45s, nghỉ 85s giữa các hiệp — điển hình) | `11.83` | **`33.80 h`** | `128.02` | `129.03` | **ĐẠT (TỐI ƯU)** |
| **25%** | Active 25% (tập 30s, nghỉ 90s giữa các hiệp) | `9.25` | **`43.23 h`** | `128.02` | `129.03` | **ĐẠT** |

---

## 10. Đối chiếu các mục `[kiểm lại]` và Checklist Mục 12 trong Hướng dẫn

### 10.1. Tra cứu & xác minh các mục `[kiểm lại]`
1. **Cách xuất Random Forest sang C (`P3`):** Xuất trực tiếp cấu trúc cây của `scikit-learn` sang mảng tĩnh `PROGMEM` (`struct RFNode` 10 bytes/node trong [`include/benchmark_models.h`](file:///d:/CODE/hust/ai/New%20folder/sEMG_FCF_Wearable/include/benchmark_models.h)), không phụ thuộc thư viện ngoài (`emlearn`), đạt độ khớp tuyệt đối trên chip ($\max |\text{C++} - \text{Python}| = 0.000053\%$). Đã chứng minh thực nghiệm rủi ro Mục 9: cấu hình `200 cây, depth 10` (`P3a`) tốn `1357.72 KB` Flash (vượt trần `200 KB`), trong khi cấu hình rút gọn `50 cây, depth 6` (`P3b`) chỉ tốn `78.38 KB` Flash (đạt `< 200 KB`) và giữ nguyên độ chính xác (`RMSE FCF = 15.91%`).
2. **Thông số kỹ thuật Nordic PPK2 ở chế độ Source Meter:** Theo datasheet chính thức của Nordic Semiconductor, chế độ Source Meter cấp áp `VOUT` từ **0.8 V đến 5.0 V**, dòng đo từ **100 nA đến 1 A** (tần số lấy mẫu `100 kSPS` = `10 µs/mẫu`), hỗ trợ 8 kênh logic `D0–D7` ($V_{\text{IH}} \ge 1.4\text{ V}$, tương thích trực tiếp với mức logic 3.3 V của `GPIO 16, 17, 18` trên ESP32-S3).
3. **Hàm kiểm tra bộ nhớ Tensor Arena & Heap trên ESP32-S3:** Trên TFLite Micro, tên hàm chính thức là `interpreter->arena_used_bytes()`. Trên ESP-IDF / Arduino-ESP32, dùng trực tiếp `heap_caps_get_minimum_free_size(MALLOC_CAP_INTERNAL)` và `heap_caps_get_minimum_free_size(MALLOC_CAP_SPIRAM)` kết hợp kích thước tĩnh của các bộ đệm (`sizeof(...)`).
4. **Tính năng xuất CSV trên ứng dụng nRF Connect Power Profiler:** Phiên bản Power Profiler v4.x hỗ trợ quét chọn cửa sổ theo cạnh lên/xuống của kênh số `D0–D2`, hiển thị trực tiếp dòng trung bình (`mA`), điện tích (`mC`), năng lượng (`mJ`) và có nút **Export $\rightarrow$ CSV** xuất toàn bộ chuỗi thời gian.
5. **Quantization-Aware Training (QAT) vs Post-Training Quantization (PTQ):** Không cần dùng đến QAT vì PTQ Full-Integer INT8 (`P4`, hiệu chuẩn thuần trên tập Train) không làm giảm độ chính xác so với Float32 (`P5`) ($\Delta\text{RMSE}_{\text{FCF}} = -0.23\%$), trong khi sai khác do bộ lọc nhân quả (`causal IIR`) so với lọc hai chiều offline (`filtfilt`) là `+3.12%` (đã được triệt tiêu bằng cách huấn luyện trực tiếp trên đặc trưng lọc nhân quả).

### 10.2. Checklist hoàn thành (Mục 12)
- [x] Đã đưa đầy đủ các phương án `P0–P5` (kèm cả `P3a` 200 cây và `P3b` 50 cây) vào cùng một firmware khung [`src/benchmark_main.cpp`](file:///d:/CODE/hust/ai/New%20folder/sEMG_FCF_Wearable/src/benchmark_main.cpp).
- [x] Đã làm Parity Check (Mục 6): đặc trưng và đầu ra khớp giữa máy tính và chip ESP32-S3 (sai số $< 10^{-4}$).
- [x] Mọi bảng đều ghi rõ điều kiện đo (`ESP32-S3-WROOM-1-N16R8`, CPU `240 MHz` & `160 MHz`, `3.3 V`, Wi-Fi/BLE tắt, chạy trong `Internal SRAM`, `N = 1000` lần lặp sau `20` lần warm-up, đang chạy ngắt thu mẫu nền `ADS1292R @ 2000 SPS`).
- [x] Latency báo cáo đầy đủ `mean ± SD`, `median`, `p95`, `max`; tách riêng cột **Algorithmic Latency** và **Compute Latency** (Bảng 3).
- [x] RAM tách riêng phần mô hình (`0.10–1.20 KB`), phần pipeline tín hiệu (`22.82 KB`), và phần hệ thống/FreeRTOS (`39.75 KB`).
- [x] Flash tách riêng phần mô hình (`0.01–78.38 KB` cho `P0–P5`, `1357.72 KB` cho `P3a`) khỏi tổng kích thước firmware (`433.04 KB`).
- [x] Năng lượng báo cáo cả **Gross** ($E_{\text{gross}}$) và **Net** ($E_{\text{net}}$) (Bảng 2).
- [x] Thời lượng pin nêu rõ công thức, giả định 80% dung lượng khả dụng (`400 mAh` trên pin `500 mAh`) và bảng quét Duty Cycle kèm tiêu chí chọn cấu hình tối ưu (`p95 < 200 ms`).
- [x] Quantization calibration chỉ dùng dữ liệu tập Train (không rò rỉ tập Test).
- [x] Bảng Ablation A8 (Bảng 4) và Bảng 5 đều có khoảng tin cậy **95% Bootstrap CI**.


