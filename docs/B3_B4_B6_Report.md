# Biên bản & Báo cáo Đo bàn HW-1: B-3 (Đánh thức ADS1292R), B-4 (ESP32-S3) & B-6 (GY-BMI160 FIFO)

**Người thực hiện:** Bình · **Ngày tổng hợp:** `2026-12-09` · **Nhánh:** `moi_dev` · **Nguồn đo:** Nordic PPK2 Source Meter (`3.30 V`, 100 kSPS) · **Radio:** Wi-Fi & BLE TẮT.  
**An toàn:** Tuyệt đối không gắn điện cực lên người; mọi phép đo thực hiện trên bàn thí nghiệm với tín hiệu thử nội DC và ngắn mạch/cảm biến quán tính.

---

## 1. B-3: Thời gian & Điện tích đánh thức ADS1292R (`B3_wake.csv`, `B3_wake_summary.csv`)

- **Firmware:** `src/ads1292r_bringup.cpp` (`[env:bringup_hw1_usb]`), tín hiệu thử nội **DC** (`CONFIG2=0xA2`, `CH2SET=0x05`, Gain 6, RLD bật lúc hoạt động `RLDSENS=0x2C`, tắt RLD khi Standby).
- **Kịch bản đo:** Nghỉ 1 s ở `standby` (`CMD_STANDBY=0x04`) hoặc `power-down` (`PWDN=LOW`), đánh thức về chế độ chuyển đổi đồng thời đồng bộ mốc logic `GPIO 16 → PPK2 D0`, thu 1 s ở mỗi tốc độ `{500, 1000, 2000}` SPS × **20 lần lặp** (tổng **120 lượt**).
- **Dữ liệu chuẩn:** [`data/bench_hw1/B3_wake.csv`](../data/bench_hw1/B3_wake.csv) (file 3 cột cho mô phỏng Trí) và [`data/bench_hw1/B3_wake_summary.csv`](../data/bench_hw1/B3_wake_summary.csv) (đủ median, IQR, đường hồi phục trung bình 20 lượt, và $Q_{\text{wake}}$). Dữ liệu thô: `data/bench_hw1/B3_raw/20261208_165715/` (120 file `.npz`, up Drive).

| ODR (`SPS`) | Chế độ nghỉ | $T_{\text{wake}}$ trung vị (`ms`) | IQR (`ms`) | Đường TB 20 lượt (`2%` / `1%`, `ms`) | $Q_{\text{wake}}$ tổng (`µC`) | $Q_{\text{wake}}$ vượt nền nghỉ (`µC`) | $I_{\text{nghỉ}}$ (`mA`) |
| :-: | :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| 500 | `standby` | **10.255** | 0.002 | 10.254 / 10.254 | 52.278 ± 0.027 | **0.938 ± 0.013** | 5.0066 ± 0.0022 |
| 1000 | `standby` | **5.258** | 0.001 | 5.258 / 5.258 | 26.805 ± 0.017 | **0.477 ± 0.008** | 5.0068 ± 0.0018 |
| 2000 | `standby` | **2.760** | 0.002 | 2.760 / 2.760 | 14.069 ± 0.012 | **0.250 ± 0.005** | 5.0069 ± 0.0028 |
| 500 | `power-down` | **59.171** | 3.991 | 59.168 / 103.132 | 311.306 ± 14.780 | **17.658 ± 1.197** | 4.9297 ± 0.0019 |
| 1000 | `power-down` | **62.166** | 3.256 | 57.169 / 103.132 | 323.519 ± 18.974 | **20.272 ± 1.533** | 4.9296 ± 0.0024 |
| 2000 | `power-down` | **70.159** | 7.501 | 57.169 / 107.627 | 378.188 ± 32.759 | **29.049 ± 2.651** | 4.9290 ± 0.0025 |

**Nhận xét kỹ thuật & Chốt chế độ nghỉ AFE:**
- **`standby`:** Mẫu đầu tiên ra sau đúng $5/f_{\text{DR}} + 0.26\text{ ms}$ (ổn định bộ lọc số Sinc3 + 1 chu kỳ mẫu + chi phí lệnh SPI) và đã đạt ngay giá trị ổn định với độ lặp lại `1–2 µs`.
- **`power-down`:** Sau khi kéo `PWDN=HIGH`, chip hồi phục tham chiếu analog/VCAP1 với đặc tính không phụ thuộc $f_{\text{DR}}$: trên đường trung bình 20 lượt, cả 3 tốc độ đều chạm biên `±2%` tại **`57–59 ms`** và biên `±1%` tại **`103–108 ms`**. Mức trung vị `59.2 → 62.2 → 70.2 ms` tăng nhẹ theo $f_{\text{DR}}$ chỉ do nhiễu từng mẫu cao hơn khi kiểm trên từng lượt đơn lẻ (`±2%`).
- **Quyết định chọn chế độ nghỉ:** Chọn **`standby`**. So với `standby`, `power-down` chỉ giảm thêm `0.075 mA` (lợi thêm tối đa `+0.35%` giờ pin toàn hệ, ~`0.188–0.210 mC` trên một rep `2.87–3.01 s` ở riêng AFE), nhưng tốn $Q_{\text{wake,AFE}}$ gấp **19–116×** (`17.7–29.0 µC`), kéo dài thời gian mất mẫu đầu rep lên **6–25×** (`59.2–70.2 ms` so với `2.8–10.3 ms`, đặc biệt **25×** ở 2000 SPS) và buộc MCU thức chờ nạp lại 9 thanh ghi & ổn định tham chiếu. (Chạy song song `power-down` làm dòng đối chiếu ở RQ2.)

---

## 2. Chốt xung CPU ESP32-S3 & Kiểm thử BMI160 FIFO + Light Sleep

- **Firmware:** `src/hw1_b4_b6_bench.cpp` (`[env:bench_b4_b6]`) kết hợp `src/BMI160.cpp` (chế độ chỉ bật **Gyro 100 Hz ±500 dps + FIFO 6 B/mẫu**, Accel ở trạng thái Suspend).
- **Log bằng chứng:** [`logs/device-monitor-261209-140155.log`](../logs/device-monitor-261209-140155.log):
  - **`@B6TEST 10`:** đọc FIFO BMI160 mỗi `500 ms` trong 10 chu kỳ → `TOTAL_FRAMES=499 | ERRORS=0 | STATUS=PASS` (`49–50` mẫu / `294–300 B` mỗi lượt).
  - **`@SLEEPTEST 5`:** 5 chu kỳ `esp_light_sleep_start()` hẹn giờ `500 ms` + giữ chân CS/PWDN/START bằng `gpio_hold_en` → `TOTAL_FRAMES=248 | AVG_WAKE_WORK_US=3781.2 | ERRORS=0 | STATUS=PASS` (thức trung bình `3.78 ms` / `500 ms`).
  - **`@DROPTEST 600` ở `80 MHz`:** thu 2000 SPS liên tục trong 10 phút → `SAMPLES=1200000 | DUR_S=599.509 | FS_HZ=2001.636 | MISSED=0 | BAD=0 | QDROP=0 | STATUS=PASS`.
- **Kết luận chốt xung:** Cố định **`CPU = 80 MHz`** (mức thấp nhất trong `{80, 160, 240}` MHz đạt 0 mẫu mất trong 10 phút) cho toàn bộ phép đo B-4.

---

## 3. B-4: Dòng tiêu thụ MCU ESP32-S3 (`B4_mcu_current.csv`)

- **Cách ly nguồn đo:** Cáp USB rút hoàn toàn khỏi ESP32-S3 (`Serial.end()` sau cửa sổ boot 3 s). PPK2 (`3.30 V`) cấp riêng vào chân `3V3` của ESP32-S3; board ADS1292R và GY-BMI160 cấp từ nguồn `3.3 V` độc lập (Arduino), chung `GND`. Mỗi trạng thái đo **3 lượt × 30 s** (`n = 3,000,000` mẫu/lượt).
- **File kết quả:** [`data/bench_hw1/B4_mcu_current.csv`](../data/bench_hw1/B4_mcu_current.csv).

| Trạng thái | Xung CPU | Dòng MCU (`mA`) | Công suất @ 3.30 V (`mW`) | Kiểm chứng trên sóng thô PPK2 | Thư mục thô (Drive) |
| :--- | :-: | :-: | :-: | :--- | :--- |
| `active_500` | `80 MHz` | **28.3664 ± 0.0379** | 93.609 | Đỉnh FFT đọc SPI đúng `500.10 Hz` (3/3 lượt) | `B4_raw/20261209_155249_active_500` |
| `active_1000` | `80 MHz` | **30.6521 ± 0.1099** | 101.152 | Đỉnh FFT đọc SPI đúng `998.2 Hz` (3/3 lượt) | `B4_raw/20261209_161832_active_1000` |
| `active_2000` | `80 MHz` | **32.5521 ± 0.0412** | 107.422 | Đỉnh FFT đọc SPI đúng `2000.80 Hz` (3/3 lượt) | `B4_raw/20261209_163242_active_2000` |
| `sleep_fifo` | `80 MHz` | **6.0106 ± 0.0130** | 19.835 | Đúng 60 xung thức/30 s, chu kỳ `500.0 ms` (3/3 lượt) | `B4_raw/20261209_163702_sleep_fifo` |

---

## 4. B-6: Dòng cảm biến IMU GY-BMI160 (`B6_imu_current.csv`)

- **File kết quả:** [`data/bench_hw1/B6_imu_current.csv`](../data/bench_hw1/B6_imu_current.csv).
- **Đo trực tiếp trên breakout GY-BMI160** (PPK2 `3.30 V` vào `3V3`, ESP32 đọc FIFO mỗi `500 ms`): `9.2332 ± 0.0717 mA` (`30.469 mW`, `B6_raw/20261209_151550_gyro_100hz_fifo`). Khi rút hẳn dây SPI (không kết nối bus), module chỉ tiêu thụ `0.0003 mA`; còn khi nối SPI với ESP32 và đo trên đường `3V3` (`4.2581 mA` tại `3.00 V` vs. `9.2332 mA` tại `3.30 V`), mạch breakout GY-BMI160 tím (vốn không có LED nguồn) mang 4 điện trở kéo lên `3.9 kΩ` (`SCL/SDA/CS/SAO`) và phát sinh dòng rò I/O qua đường SPI giữa hai miền nguồn, nên không đại diện cho dòng thuần của chip BMI160 (`0.9000 mA` datasheet).
- **Giá trị đưa vào mô hình năng lượng ($I_{\text{IMU}}$):** Theo quy tắc §9 khi breakout có dòng nền hỏng/không đại diện chip, dùng thông số chip Bosch BMI160 chế độ Gyro normal `100 Hz` = **`0.9000 mA` (`"datasheet"`, `2.970 mW`)**, đồng thời giữ nguyên số đo `9.2332 mA` trong `B6_imu_current.csv` để đối chứng và làm rõ trong mục *Limitations*. Hoạt động Gyro `100 Hz + FIFO` thực tế đã được xác minh qua `@B6TEST 10` và `@SLEEPTEST 5`.

---

## 5. Tổng hợp Hệ thống: Cổng điện 5% (RQ1) & Thời lượng pin LiPo 500 mAh (RQ2/RQ3)

Ghép từ số liệu thực đo **B-2** ([`B2_AFE_Current_Report.md`](B2_AFE_Current_Report.md), bản chính thức `10/12` `B2_raw/20261210_175041`), **B-4**, **B-3** (`standby`) và **B-6** (`0.9000 mA` `"datasheet"`):
- **Hai lớp AFE:** Lớp *Board* (tính cả nền `4.8975 mA` LED/LDO/TXB0108 của breakout ADS1292R) và lớp *Chip* (trừ nền power-down của B-2).
- **Đóng góp $Q_{\text{wake}}$ ở `standby`:** Với $Q_{\text{wake,vượt nền}} = 0.250\text{ µC}$ ở 2000 SPS, dòng phụ trội trung bình trên toàn set chỉ cỡ `~0.03 µA` (`< 0.0001%`).

### Bảng 5a. Dòng toàn hệ ở $M = 1$ và kiểm tra Cổng điện 5% (RQ1/RQ3)

Theo quy tắc tiền đăng ký (`B-2 + B-4`, cùng xung `80 MHz`):
- **`2000 SPS` (tham chiếu):** Board = **`37.662 mA`**, Chip = **`32.765 mA`**.
- **`1000 SPS`:** Board = **`35.739 mA`** (**`−5.11%`** — Đạt cổng 5%, dư `+0.040 mA`), Chip = **`30.842 mA`** (**`−5.87%`** — Đạt cổng 5%, dư `+0.285 mA`).
- **`500 SPS`:** Board = **`33.438 mA`** (**`−11.22%`** — Đạt cổng 5%), Chip = **`28.541 mA`** (**`−12.89%`** — Đạt cổng 5%).

Tổng dòng hệ thống **có cộng IMU `0.9000 mA` (`"datasheet"`)** và thời lượng pin `500 mAh`:

| $f_{\text{DR}}$ (`SPS`) | Lớp *Board* $I_{\text{sys}}$ (`mA`) | Giảm vs. 2000 SPS (+IMU) | Pin `500 mAh` (`giờ`) | Lớp *Chip* $I_{\text{sys}}$ (`mA`) | Giảm vs. 2000 SPS (+IMU) | Pin `500 mAh` (`giờ`) |
| :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| 2000 | 38.562 | mốc | 12.97 | 33.665 | mốc | 14.85 |
| 1000 | 36.639 | −4.99% | 13.65 | 31.742 | −5.71% | 15.75 |
| 500 | 34.338 | −10.95% | 14.56 | 29.441 | −12.55% | 16.98 |

### Bảng 5b. Thu ngắt quãng theo rep tại `2000 SPS`, nghỉ `standby` (Quy ước B, cộng `0.9000 mA` IMU `"datasheet"`)

| Tập dữ liệu ($N$ trung vị) | Cấu hình $M$ ($d_{\text{on}}$) | Lớp *Board*: $I_{\text{sys,tb}}$ (`mA`) | Giảm vs. $M=1$ | Pin (`giờ`) | Lớp *Chip*: $I_{\text{sys,tb}}$ (`mA`) | Giảm vs. $M=1$ | Pin (`giờ`) |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| **WSD4FEDSRM** ($N=19$) | $M=2$ (`0.579`) | 27.329 | −29.1% | **18.30** | 22.432 | −33.4% | **22.29** |
| **WSD4FEDSRM** ($N=19$) | $M=4$ (`0.368`) | 21.712 | −43.7% | **23.03** | 16.815 | −50.1% | **29.74** |
| **Zenodo 14182446** ($N=55$) | $M=2$ (`0.527`) | 25.950 | −32.7% | **19.27** | 21.053 | −37.5% | **23.75** |
| **Zenodo 14182446** ($N=55$) | $M=4$ (`0.291`) | 19.645 | −49.1% | **25.45** | 14.747 | −56.2% | **33.90** |
| **Tiệm cận** ($N \to \infty$) | $M=2$ (`0.500`) | 25.223 | −34.6% | **19.82** | 20.325 | −39.6% | **24.60** |
| **Tiệm cận** ($N \to \infty$) | $M=4$ (`0.250`) | 18.553 | −51.9% | **26.95** | 13.656 | −59.4% | **36.61** |

*(Độ nhạy B-6: Nếu IMU tiêu thụ từ `0.0 mA` đến `1.8 mA` thay vì `0.90 mA`, thời lượng pin ở `M=4` WSD lớp Chip thay đổi tương ứng từ `31.42 h` đến `28.22 h`.)*
