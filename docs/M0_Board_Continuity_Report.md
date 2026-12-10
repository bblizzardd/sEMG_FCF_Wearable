# Báo cáo M0: Kiểm thông mạch và khảo sát phần cứng trên Board thật

- **Mã công việc:** `M0` (Tầng 0 của `M1`, đầu vào bắt buộc cho `A1` của Trí và `L1` thu thử lab)
- **Người thực hiện:** Moi
- **Ngày đo:** `19/11/2026` *(Đúng hạn cứng Thứ Năm 19/11/2026)*
- **Trạng thái:** ✅ Đã hoàn thành đo thực tế M0 (bàn giao cho `A1`)

---

## 0. Xác nhận sơ đồ chân cắm thực tế đang dùng (Theo `src/main.cpp` & `platformio.ini`)

| Thiết bị | Chân trên Module | Chân cắm ESP32-S3 | Kết quả đo thông mạch | Đánh giá |
| :--- | :--- | :---: | :---: | :---: |
| **ADS1292R (FSPI)** | `3V3` & `GND` | `3V3` & `GND` | Thông | Đạt |
| | `CSB` (`CS`) | **GPIO 10** | Thông | Đạt |
| | `SCK` | **GPIO 12** | Thông | Đạt |
| | `MOSI` | **GPIO 11** | Thông | Đạt |
| | `MISO` | **GPIO 13** | Thông | Đạt |
| | `DRDY` | **GPIO 4** | Thông | Đạt |
| | `START` | **GPIO 8** | Thông | Đạt |
| | `RST` (`PWDN`) | **GPIO 9** | Thông | Đạt |
| **GY-BMI160 (HSPI)** | `CS / SCL / SDA / SAO` | **GPIO 15 / 6 / 5 / 7** | Thông | Đạt |
| **Nút nhấn Rep** | `BTN` $\leftrightarrow$ `GND` | **GPIO 3** *(code `src/main.cpp:55`)* | Đúng | Đạt |

---

## 1. Thông tin định danh phần cứng (Đóng điểm mở Mục 14 & Khác biệt so với Mục 6.1)

| Hạng mục | Tài liệu cũ (`hardware_plan.pdf` Mục 6.1) | Thực tế trên board thật | Ghi chú |
| :--- | :--- | :--- | :--- |
| **Board AFE** | CJMCU-1292 (bản sao ProtoCentral v3) | **ProtoCentral ADS1292R Breakout v4** (`v4 9/26`, `VCC: 3.3 to 5V`, `LOGIC: 3.3 to 5V`) | **Khác bản v3/CJMCU-1292:** Board v4 dùng PCB đen, không in ký hiệu `R20–R27` trên silkscreen, có IC ổn áp & IC dịch mức logic tích hợp trên board. |
| **Board MCU** | `4d_systems_esp32s3_gen4_r8n16` (`platformio.ini`) / `ESP32-S3-WROOM-1 N16R8` | `ESP32-S3-WROOM-1-N16R8` *(đã đánh dấu đạt ở Mục 1.2)* | Ghi đúng tên board thật vào metadata |
| **Quy ước màu dây cáp điện cực 3.5mm** | — | • **Vàng** = `LA` (pad trên-trái jack)<br>• **Xanh** = `RA` (pad dưới jack)<br>• **Đỏ** = `RL` / `RLD` (pad trên-phải jack) | Đã đo thông mạch xác nhận trực tiếp từ 3 pad `LA / RA / RL` trên PCB |
| **Ảnh chụp PCB** | — | • Mặt trên: [`docs/images/M0_protocentral_v4_top.jpg`](file:///d:/CODE/hust/ai/New%20folder/sEMG_FCF_Wearable/docs/images/M0_protocentral_v4_top.jpg)<br>• Mặt dưới: [`docs/images/M0_protocentral_v4_bottom.jpg`](file:///d:/CODE/hust/ai/New%20folder/sEMG_FCF_Wearable/docs/images/M0_protocentral_v4_bottom.jpg) | Đã lưu trong repo |

---

## 2. Kết quả đo nguội bằng VOM (Rút nguồn)

> **Lưu ý về phương pháp đo:** Vì chip ADS1292R đóng gói QFN-32 chân quá bé ($0.5\text{ mm}$) không an toàn để chọc que đo VOM trực tiếp và board ProtoCentral v4 không in ký hiệu `R20..R27`, các phép đo nguội được thực hiện trực tiếp trên 3 pad hàn lớn `LA`, `RA`, `RL`, hàng header `GND`/`VCC`, và jumper `CLK SEL`.

| STT | Hạng mục kiểm tra | Cách đo thực tế | Số đo thực tế | Kết luận đối chiếu Mục 6.1 |
| :-: | :--- | :--- | :---: | :--- |
| **1** | **Phân cực tĩnh Kênh 2 (`LA`, `RA`)** | Thang điện trở ($\text{M}\Omega$): đo 3 cặp `LA–GND`, `RA–GND`, `LA–RA` | **Cả 3 cặp = `OL`** | **Khớp Mục 6.1:** Không có mạng điện trở phân cực DC kéo xuống GND hay nối ngang giữa 2 đầu vào $\rightarrow$ Rig `A1` phải tự cấp áp phân cực common-mode. |
| **2** | **Kiểm tra ghép DC của `LA`, `RA`, `RL` (Thang Diode)** | Thang Diode (`→|`): que ĐỎ ở `GND`, que ĐEN chạm lần lượt `LA` (vàng), `RA` (xanh), `RL` (đỏ) | • **`LA` (vàng): `0.8 V`**<br>• **`RA` (xanh): `0.8 V`**<br>• **`RL` (đỏ): `OL`** | **`LA` & `RA` ghép DC** (thông qua diode ESD nội của ADS1292R); đường `RL` cho `OL` ở thang diode (cần đối chiếu giá trị điện trở bảo vệ nối tiếp trong schematic gốc ProtoCentral v4). |
| **3** | **Jumper `CLK SEL` (Mục 6.5)** | Thang thông mạch ($\Omega$): đo giữa 2 miếng đồng `CLK SEL (Def: Internal Clock)` ở mép trên board | **Có thông (`~0 Ω`)** | **Xác nhận:** Board đang chạy ở chế độ mặc định **Dao động nội 512 kHz (`CLKSEL = HIGH`)**. |
| **4** | **Mạng Kênh 1 (`IN1P`, `IN1N`, `RESP_MOD`)** | Không chạm trực tiếp chân QFN-32 | *Chưa đo trực tiếp trên chân chip* | Cần đối chiếu thêm file schematic gốc `hardware/breakout/v4` của ProtoCentral; firmware đang tắt Kênh 1 (`CH1SET = 0x81`). |
| **5** | **LED nguồn & trở hạn dòng (Mục 6.7)** | Quan sát khi cấp nguồn 3.3V | **Có đèn LED sáng trên board** | **Lưu ý cho M2:** Board ProtoCentral v4 có LED nguồn sáng khi cấp điện; cần tra vị trí trở hạn dòng LED trên schematic v4 để tháo/ngắt trước khi đo dòng AFE bằng PPK2. |

---

## 3. Kết quả đo nóng bằng VOM (Cấp nguồn 3.3V từ ESP32-S3, chạy firmware hiện tại — Thang `DCV`, que ĐEN ở `GND`)

| STT | Điểm đo | Điện áp đo thực tế (V) | Ghi chú kỹ thuật |
| :-: | :--- | :---: | :--- |
| **1** | **Chân nguồn `VCC` trên header** | **`3.3 V`** | Đạt mức nguồn cấp 3.3V từ ESP32-S3 |
| **2** | **Pad `RL` (dây đỏ — `RLD`)** | **`2.0 V`** | Đo khi firmware `src/main.cpp` đang chạy (`RLDSENS=0x2C`, `RESP2=0x83`, Lead-Off đang bật, đầu vào `LA/RA` để hở). Lưu ý cho `A1`: sẽ đo lại khi tắt Lead-Off theo cấu hình khoá mục 4.3. |
| **3** | **Pad `LA` (dây vàng)** | **`0.6 V`** | Điện áp tĩnh khi để hở jack |
| **4** | **Pad `RA` (dây xanh)** | **`0.7 V`** | Điện áp tĩnh khi để hở jack |
| **5** | **Các rail nội (`AVDD`, `DVDD`, `VREFP`, `VCAP1`)** | *Chưa đo trực tiếp* | Không chọc trực tiếp chân QFN-32; sẽ đo trên tụ lọc ngoài sau khi đối chiếu vị trí linh kiện trong schematic ProtoCentral v4. |

---

## 4. Thông tin Mô-đun DAC & Bộ phát cho Rig HIL (Bàn giao cho Trí thiết kế `A1`)

- **Loại mô-đun DAC đang có:** Chưa có mô-đun DAC rời (chờ Trí chốt mã mô-đun DAC I2S cụ thể trong `HARDWARE_HIL_SPEC_v2.md` để mua/dựng cho `M4`).
- **Phương án Bộ phát dự kiến:** **Một board ESP32 riêng**.
