# Báo cáo M2: Đo dòng tiêu thụ của AFE (ADS1292R) theo trạng thái bằng PPK2

- **Mã công việc:** `M2` (Cột công suất cảm biến AFE cho Bảng Pareto 1B)
- **Người thực hiện:** Moi
- **Ngày đo:** `01/12/2026`
- **Board AFE được đo:** **ProtoCentral ADS1292R Breakout v4** (`v4 9/26`, có IC ổn áp LDO 3.3V, IC dịch mức logic `TXB0108`, đèn LED nguồn)
- **Bản build firmware điều khiển trạng thái:** `bringup_m1` ([`src/ads1292r_bringup.cpp`](../src/ads1292r_bringup.cpp)) — CPU cố định **240 MHz**, Radio Wi-Fi & BLE **TẮT**
- **Thiết bị đo:** Nordic Power Profiler Kit II (**PPK2**), chế độ **Source Meter**
- **Điện áp cấp & điểm đo:** **`VOUT = 3.30 V`** (`3300 mV`) cấp trực tiếp vào **chân header `VCC` (trước LDO)** của board ProtoCentral v4 (đã rút hoàn toàn dây `3V3` từ ESP32-S3, nối chung `GND` giữa PPK2 $\leftrightarrow$ ESP32-S3 $\leftrightarrow$ board AFE)
- **Trạng thái LED nguồn trên board:** **Chưa xả hàn LED** *(vì board v4 dùng linh kiện dán rất nhỏ và cần giữ nguyên vẹn board cho `M3/M5`)*. Đã đo thêm **mốc `M2-0` (`RST/PWDN = LOW`)** để đo chính xác dòng nền tĩnh của `LED nguồn + LDO + TXB0108` và tách riêng dòng thuần của chip ADS1292R.
- **Cấu hình ADS1292R khoá (Mục 4.3):** Kênh 2 `Gain = 6` (`0x00`), Kênh 1 tắt & shorted (`0x81`), `ODR = 2000 SPS` (`0x04`), `Lead-Off = TẮT` (`CONFIG2 = 0xA0`, `LOFFSENS = 0x00`).

---

## 1. Bảng kết quả đo dòng & công suất board AFE (PPK2 @ `3.30 V`, `2000 SPS`, `Gain = 6`)

| Mã lệnh | Trạng thái ADS1292R | Cấu hình thanh ghi / chân điều khiển | Dòng cả board $I_{\text{board}}$ (mA) | Công suất cả board $P_{\text{board}}$ (mW) | Hiệu dòng so với `PWDN` $\Delta I = I_{\text{board}} - 4.87$ (mA) | Công suất thuần ADS1292R $\Delta P = \Delta I \times 3.30\text{ V}$ (mW) |
| :-: | :--- | :--- | :-: | :-: | :-: | :-: |
| **`w`** | **0. Hardware Power-Down** *(mốc sàn tĩnh board)* | `RST/PWDN = LOW`, `START = LOW` *(chip ADS ngủ ~10 µA $\rightarrow$ đo sàn LED + LDO + TXB0108)* | **`4.87 mA`** | **`16.07 mW`** | `0.00 mA` *(mốc 0; chip $\approx 0.01\text{ mA}$)* | `~0.03 mW` |
| **`x`** | **1. Standby** *(bắt buộc M2)* | `CMD_STANDBY (0x04)`, `START = LOW`, `VREF_INT = ON`, `RLD = OFF`, `LOFF = OFF` | **`5.04 mA`** | **`16.63 mW`** | **`0.17 mA`** (`170 µA`) | **`0.56 mW`** |
| **`y`** | **2. Đang chuyển đổi 2000 SPS — TẮT RLD** *(bắt buộc M2)* | `2000 SPS`, `CH2 Gain=6`, `CH1=OFF`, `RLDSENS=0x00`, `LOFF=OFF`, `START=HIGH`, SPI idle | **`5.08 mA`** | **`16.76 mW`** | **`0.21 mA`** (`210 µA`) | **`0.69 mW`** |
| **`z`** | **3A. Đang chuyển đổi 2000 SPS — BẬT RLD** *(bắt buộc M2)* | `2000 SPS`, `CH2 Gain=6`, `CH1=OFF`, `RLDSENS=0x2C`, `RESP2=0x03`, `LOFF=OFF`, `START=HIGH`, SPI idle | **`5.14 mA`** | **`16.96 mW`** | **`0.27 mA`** (`270 µA`) | **`0.89 mW`** |
| **`v`** | **3B. Đang chuyển đổi 2000 SPS — BẬT RLD + Đọc SPI 2000 Hz** *(thu thực tế)* | Giống `3A`, thêm ESP32-S3 đọc 9 byte SPI mỗi ngắt `DRDY` (2000 Hz) qua IC `TXB0108` | **`5.30 mA`** | **`17.49 mW`** | **`0.43 mA`** (`430 µA`) | **`1.42 mW`** |

---

## 2. Phân tích đối chiếu với Datasheet ADS1292R & Dự đoán Mục 6.7 (`hardware_plan.pdf`)

1. **Xác nhận hoàn toàn cảnh báo của Trí ở Mục 6.7 về LED nguồn:**
   - Khi kéo `RST/PWDN = LOW` (tắt hẳn chip ADS1292R), cả board ProtoCentral v4 vẫn tiêu thụ **`4.87 mA` (`16.07 mW`)** — chủ yếu là dòng của **đèn LED nguồn** cộng với dòng tĩnh của LDO và IC dịch mức `TXB0108`.
   - Con số `16.07 mW` này **lớn gấp ~18 lần** công suất hoạt động thực của riêng chip ADS1292R (`0.89 mW`). Nhờ đo kèm mốc **`w` (`PWDN = LOW`)**, ta tách bạch hoàn toàn được cả **công suất board breakout thương mại** (`16.96 – 17.49 mW`) lẫn **công suất thuần của riêng chip AFE ADS1292R** (`0.89 – 1.42 mW`) mà không phải mạo hiểm tháo hàn linh kiện dán trên board v4.
2. **Độ khớp cực cao của dòng thuần chip ADS1292R với đặc tính từng khối mạch:**
   - **Standby (`x`):** $\Delta I = \mathbf{0.17\text{ mA}}$ (`0.56 mW`) — khớp mức tiêu thụ bộ đệm tham chiếu nội `VREF 2.42 V` + dao động nội trong chế độ Standby.
   - **Bật chuyển đổi 1 kênh CH2 @ 2000 SPS (`y` vs `x`):** tăng thêm `+0.04 mA` $\rightarrow$ tổng $\Delta I = \mathbf{0.21\text{ mA}}$ (**`0.69 mW`**).
   - **Bật thêm mạch RLD (`z` vs `y`):** tăng thêm **`+0.06 mA` (`60 µA` = `+0.20 mW`)** $\rightarrow$ tổng $\Delta I = \mathbf{0.27\text{ mA}}$ (**`0.89 mW < 1 mW`** — khớp hoàn toàn nhận định *"ADS1292R dưới 1 mW cho cả chip"* ở Mục 6.7!).
   - **Thêm giao tiếp đọc SPI 2000 Hz thực tế (`v` vs `z`):** tăng thêm **`+0.16 mA` (`+0.53 mW`)** do đóng cắt các đường số `SCK/MISO/DRDY` qua IC dịch mức `TXB0108` $\rightarrow$ tổng dòng phần hoạt động (ADS1292R + I/O SPI) là **`0.43 mA` (`1.42 mW`)**.
3. **Khuyến nghị khi đưa vào Bảng Pareto 1B (`T9` / `M6`):**
   - Trong cột **Công suất cảm biến AFE** của Bảng 1B, đề xuất Trí ghi rõ cả hai con số (hoặc chọn 1 quy ước thống nhất trong `T9`):
     - **AFE thuần (ADS1292R @ 2000 SPS, RLD ON + SPI, đã trừ sàn LED/LDO tĩnh):** **`1.42 mW`** (`0.89 mW` lõi ADC+RLD + `0.53 mW` I/O SPI).
     - **Board breakout ProtoCentral v4 nguyên bản (gồm LED nguồn + LDO + TXB0108):** **`17.49 mW`** (`5.30 mA @ 3.30 V`).
   - *(Lưu ý: Nếu Trí yêu cầu thêm số đo vật lý sau khi xả hẳn đèn LED nguồn để đối chiếu chéo với phép trừ `PWDN=LOW`, Moi có thể thực hiện sau khi hoàn tất thu dữ liệu `M3/M5` để tránh rủi ro hỏng board v4 trong giai đoạn đo HIL).*
