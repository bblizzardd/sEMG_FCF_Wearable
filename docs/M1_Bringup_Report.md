# Báo cáo M1: Bring-up ADS1292R Đầy Đủ (Tầng 0 đến Tầng 4)

## 1. Thông tin chung & Bảng cấu hình Pipeline (Theo Mục 2 & Mục 4.3 — `hardware_plan.pdf`)

| Hạng mục Pipeline | Giá trị thực tế đã khoá và chạy đo | Ghi chú nguồn gốc |
| :--- | :--- | :--- |
| **Mã công việc** | `M1` — Bring-up ADS1292R, tầng 0 đến tầng 4 | `hardware_plan.pdf`, Mục 8 |
| **Người thực hiện** | Moi | Phụ trách phần cứng & bàn đo |
| **Thời gian thực hiện** | M0: `19/11/2026` \| Tầng 1: `27/11/2026` \| Tầng 4: `30/11/2026` \| Tầng 2 & Tầng 3 (rút sạc chạy pin chính thức): `01/12/2026` | Đầy đủ dữ liệu & log lưu trong repo |
| **Board MCU** | `ESP32-S3-WROOM-1-N16R8` (PlatformIO env: `bringup_m1`) | Xung nhịp cố định **240 MHz**, **Wi-Fi & BLE TẮT** (`btStop()`, `esp_wifi_stop()`) |
| **Board AFE** | **ProtoCentral ADS1292R Breakout v4** (`v4 9/26`, `VCC & LOGIC: 3.3 to 5V`) | Xác nhận ở `M0` (khác bản sao CJMCU-1292/v3) |
| **Bản build firmware** | `m1_bringup_v1_20261119` — [`src/ads1292r_bringup.cpp`](../src/ads1292r_bringup.cpp) | Biên dịch Release, `RAM 8.9%`, `Flash 5.3%` |
| **Script thu & phân tích** | [`scripts/bringup_analysis.py`](../scripts/bringup_analysis.py) | Kết nối UART `COM13 @ 2,000,000 baud` |
| **Kênh sEMG** | **Kênh 2** (`CH2SET`), **Kênh 1 TẮT & ngắn mạch nội** (`CH1SET = 0x81`) | Khớp Mục 4.3 & 6.1 |
| **Gain PGA** | Mặc định **6** (`0x00`); Tầng 3 quét đủ **4 (`0x40`), 6 (`0x00`), 12 (`0x60`)** | Khớp Mục 4.3 & M1 |
| **Tốc độ dữ liệu (ODR)** | **2000 SPS** (`CONFIG1 = 0x04`), chưa hạ mẫu (bước hạ mẫu 2:1 thuộc `B1`) | $F_s$ đo thực tế: `2002.306 – 2002.316 Hz` (dao động nội 512 kHz) |
| **Lead-Off & RLD** | **Lead-Off TẮT** (`CONFIG2 = 0xA0`, `LOFFSENS = 0x00`); **RLD BẬT** (`RLDSENS = 0x2C`, `RESP2 = 0x03`, tham chiếu nội) | Khớp Mục 4.3 |
| **Lọc hiển thị / Lọc số** | **TẮT hoàn toàn trên firmware** (xuất mẫu thô 24-bit nguyên bản); chẩn đoán Tầng 3 trên Python dùng Butterworth bậc 4 nhân quả `20–450 Hz` (`scipy.signal.sosfilt`), bỏ 1 giây đầu (2000 mẫu) quá độ | File CSV thô 24-bit nộp Trí phân tích chính thức theo `A2` |
| **Điều kiện nguồn khi đo Tầng 2 & Tầng 3** | **Rút sạc laptop hoàn toàn (chạy bằng pin)** ngày `01/12/2026`; Radio ESP32-S3 TẮT | Đúng nguyên tắc M1, không dùng dữ liệu lúc cắm sạc |

---

## 2. Tóm tắt kết quả nghiệm thu M1 (Tầng 0 → Tầng 4)

| Tầng | Hạng mục kiểm tra | Tiêu chí "Đạt khi" (M1) | Kết quả đo thực tế | Trạng thái |
| :-: | :--- | :--- | :--- | :-: |
| **Tầng 0** | Kiểm thông mạch trên board thật (`M0`) | Xác nhận từng mục 6.1 hoặc ghi rõ điểm khác sơ đồ | Xác nhận board thật **ProtoCentral ADS1292R v4**; `LA/RA` ghép DC, không tự phân cực; `CLK SEL` nối dao động nội; chốt cáp màu & bộ phát ESP32 | **ĐẠT** *(2 mục nội chân QFN-32 chờ schematic v4)* |
| **Tầng 1** | Đọc ID & đối chiếu 11 thanh ghi | `ID = 0x73`, đọc lại thanh ghi khớp hết | `DEVICE_ID = 0x73`; **9/9 thanh ghi cấu hình khớp bit-for-bit** | **ĐẠT (PASS)** |
| **Tầng 2** | Tín hiệu Test nội 1 Hz (`Gain = 6`, chạy pin) | Biên độ lệch $\le 5\%$ (ngưỡng đề xuất A2), tần số ~1 Hz | `Vpp = 2.0208 mV` vs chuẩn `2.0167 mV` (**lệch `+0.21%`**); `f = 0.9777 Hz` (chuẩn $f_{\text{CLK}}/2^{19} = 0.9766\text{ Hz}$, **lệch `+0.11%`**); `0` mẫu mất | **ĐẠT (PASS)** |
| **Tầng 3** | Nhiễu ngắn mạch Nội & Ngoài (`Gain 4, 6, 12`, chạy pin) | Thu đủ 6 file thô 24-bit theo quy trình A2 (rút sạc), đạt tiêu chí A2 | Thu đủ **6/6 file CSV 24-bit** (`30,000` mẫu/file, `0` gaps, `REG_OK=1`):<br>• Nội (20–450 Hz): `1.786 / 1.467 / 1.219 µVrms`<br>• Ngoài (20–450 Hz): `2.027 / 1.743 / 1.515 µVrms`<br>• Không có đỉnh nhiễu 50 Hz | **ĐỦ DỮ LIỆU** *(Chờ Trí chấm ngưỡng khoá `A2`)* |
| **Tầng 4** | Đếm mẫu mất sau 5 phút @ 2000 SPS | `0 mẫu mất` ở 2000 SPS | **`600,000 / 600,000` mẫu** trong `299.653 s` (`FS = 2002.316 Hz`), **`MISSED = 0, BAD = 0, QDROP = 0, SDROP = 0`** | **ĐẠT (PASS)** |

---

## 3. Tầng 0: Tóm tắt kiểm thông mạch & khảo sát phần cứng (Lấy từ M0)

Chi tiết đầy đủ nằm tại [`docs/M0_Board_Continuity_Report.md`](M0_Board_Continuity_Report.md) và [`docs/M0_Bao_Cao_Kiem_Thong_Mach_Chot.xlsx`](M0_Bao_Cao_Kiem_Thong_Mach_Chot.xlsx). Các kết luận cốt lõi chuyển sang Tầng 1–4 và thiết kế `A1`:

1. **Định danh phần cứng thực tế:** Board AFE là **ProtoCentral ADS1292R Breakout v4** (`v4 9/26`, tích hợp LDO 3.3V, IC dịch mức logic `TXB0108` hỗ trợ 3.3–5V, có đèn LED nguồn, không in ký hiệu `R20..R27` trên silkscreen) — khác bản sao CJMCU-1292 (v3) trong giả thiết ban đầu của Mục 6.1.
2. **Sơ đồ đấu dây thực tế đã kiểm thông mạch (10/10 đường đạt):**
   - **ADS1292R (FSPI):** `CSB=GPIO 10`, `SCK=GPIO 12`, `MOSI=GPIO 11`, `MISO=GPIO 13`, `DRDY=GPIO 4`, `START=GPIO 8`, `RST/PWDN=GPIO 9`, `VCC=3.3V`, `GND=GND`.
   - **Cáp điện cực 3.5mm:** **Vàng** = `LA`, **Xanh** = `RA`, **Đỏ** = `RL` (`RLD`).
3. **Kết quả đo nguội & đo nóng M0:**
   - Thang $\text{M}\Omega$: `LA–GND`, `RA–GND`, `LA–RA` đều = **`OL`** $\rightarrow$ Kênh 2 **không có mạng trở phân cực DC tĩnh** (Rig `A1` bắt buộc tự cấp áp phân cực common-mode).
   - Thang Diode (`GND → pad`): `LA = 0.8 V`, `RA = 0.8 V`, `RL = OL` $\rightarrow$ chứng minh `LA` & `RA` **ghép DC** trực tiếp vào đầu vào chip ADS1292R.
   - Jumper **`CLK SEL`:** đo thông mạch (`~0 Ω`) $\rightarrow$ đang chạy **dao động nội 512 kHz**.
   - Đo nóng (`DCV` so với `GND`): `VCC = 3.3 V`; khi chạy firmware cũ có bật Lead-Off và hở jack: `RL = 2.0 V`, `LA = 0.6 V`, `RA = 0.7 V`.
   - Ảnh PCB mặt trên/dưới lưu tại [`docs/images/M0_protocentral_v4_top.jpg`](images/M0_protocentral_v4_top.jpg) và [`docs/images/M0_protocentral_v4_bottom.jpg`](images/M0_protocentral_v4_bottom.jpg).

---

## 4. Tầng 1: Log Device ID (`0x73`) và bảng đọc lại thanh ghi

### 4.1. Bảng đối chiếu 12 thanh ghi ADS1292R theo cấu hình khoá Mục 4.3

| Địa chỉ | Tên thanh ghi | Giá trị ghi (`WRITTEN`) | Giá trị đọc lại (`READBACK`) | Ý nghĩa cấu hình (Mục 4.3) | Kết quả |
| :-: | :--- | :-: | :-: | :--- | :-: |
| `0x00` | `ID` | *(Read-Only)* | **`0x73`** | Định danh phần cứng chip **TI ADS1292R** (kỳ vọng `0x73`) | **PASS** |
| `0x01` | `CONFIG1` | `0x04` | **`0x04`** | Continuous conversion mode, **ODR = 2000 SPS** (`DR[2:0] = 100`) | **PASS** |
| `0x02` | `CONFIG2` | `0xA0` | **`0xA0`** | Bật đệm tham chiếu nội `VREF = 2.42 V`, **TẮT Lead-Off Comparator** (`bit6 = 0`) | **PASS** |
| `0x03` | `LOFF` | `0x10` | **`0x10`** | Mặc định (Lead-Off tắt) | **PASS** |
| `0x04` | `CH1SET` | `0x81` | **`0x81`** | **Kênh 1 TẮT** (`PD1 = 1`) + ngắn mạch đầu vào (`MUX1 = 001`) chống nhiễu ký sinh | **PASS** |
| `0x05` | `CH2SET` | `0x00` | **`0x00`** | **Kênh 2 BẬT**, **Gain = 6** (`GAIN2 = 000`), đầu vào điện cực bình thường (`MUX2 = 0000`) | **PASS** |
| `0x06` | `RLDSENS` | `0x2C` | **`0x2C`** | **Bật bộ đệm RLD** (`PDB_RLD = 1`), lấy mẫu common-mode từ `IN2P` và `IN2N` | **PASS** |
| `0x07` | `LOFFSENS` | `0x00` | **`0x00`** | **TẮT hoàn toàn nguồn dòng Lead-Off 6 nA** trên cả 2 kênh | **PASS** |
| `0x08` | `LOFFSTAT` | *(Read-Only)* | **`0x00`** | Trạng thái Lead-Off & đồng hồ nội (`CLK_DIV = 0`, `RLD_STAT = 0`) | INFO |
| `0x09` | `RESP1` | `0x02` | **`0x02`** | Tắt hoàn toàn mạch điều chế/giải điều chế hô hấp | **PASS** |
| `0x0A` | `RESP2` | `0x03` | **`0x03`** | **`RLDREF_INT = 1`** (tham chiếu RLD nội `(AVDD + AVSS) / 2`) | **PASS** |
| `0x0B` | `GPIO` | *(Info)* | **`0x0C`** | Trạng thái mặc định các chân GPIO của ADS1292R | INFO |

### 4.2. Log gốc Tầng 1 ([`evaluation/m1_bringup/tier1_registers.txt`](../evaluation/m1_bringup/tier1_registers.txt))
```text
# === TIER1_BEGIN ===
# BUILD=m1_bringup_v1_20261119 | CPU_MHZ=240 | RADIO=OFF | ODR=2000SPS | GAIN=6 | MUX=0x00 | TEST1HZ=0
# DEVICE_ID=0x73 | EXPECTED=0x73 | STATUS=PASS
# REG_ADDR | REG_NAME | WRITTEN | READBACK | MATCH
# 0x01     | CONFIG1  | 0x04    | 0x04     | PASS
# 0x02     | CONFIG2  | 0xA0    | 0xA0     | PASS
# 0x03     | LOFF     | 0x10    | 0x10     | PASS
# 0x04     | CH1SET   | 0x81    | 0x81     | PASS
# 0x05     | CH2SET   | 0x00    | 0x00     | PASS
# 0x06     | RLDSENS  | 0x2C    | 0x2C     | PASS
# 0x07     | LOFFSENS | 0x00    | 0x00     | PASS
# 0x09     | RESP1    | 0x02    | 0x02     | PASS
# 0x0A     | RESP2    | 0x03    | 0x03     | PASS
# 0x08     | LOFFSTAT | (RO)    | 0x00     | INFO
# 0x0B     | GPIO     | (INFO)  | 0x0C     | INFO
# TIER1_SUMMARY=PASS
# === TIER1_END ===
```

---

## 5. Tầng 2: Tín hiệu Test nội 1 Hz (Kiểm chứng quy đổi đơn vị µV & Gain 6 — Chạy pin)

### 5.1. Công thức quy đổi đơn vị 24-bit được kiểm chứng
$$V_{\text{in}}(\mu\text{V}) = \text{raw}_{24} \times \frac{V_{\text{REF}} \times 10^6}{\text{Gain} \times (2^{23} - 1)}, \quad V_{\text{REF}} = 2.42\text{ V},\; \text{Gain} = 6 \implies 1\text{ LSB} = 0.048078\,\mu\text{V}$$

Theo datasheet TI ADS1292R, khi bật `CONFIG2 = 0xA3` (`INT_TEST = 1`, `TEST_FREQ = 1`) và `CH2SET = 0x05` (`Gain = 6`, `MUX2 = 0101`), chip tạo sóng vuông nội quy về đầu vào có:
- Biên độ chuẩn: $\pm (V_{\text{REF}} / 2400) = \pm 1.00833\text{ mV} \implies V_{\text{pp, chuẩn}} = \mathbf{2.0167\text{ mV}}$.
- Tần số chuẩn theo dao động nội $f_{\text{CLK}} = 512\text{ kHz}$: $f_{\text{test, chuẩn}} = f_{\text{CLK}} / 2^{19} = 512,000 / 524,288 = \mathbf{0.9766\text{ Hz}}$ ($\approx 1\text{ Hz}$).

### 5.2. Bảng kết quả đo Tầng 2 (Chính thức ngày `01/12/2026` — Đã rút sạc laptop)

| Thông số đo Tầng 2 | Giá trị thực tế | Giá trị chuẩn (Datasheet TI) | Sai lệch / Đánh giá |
| :--- | :---: | :---: | :---: |
| **Số mẫu thu được** | `20,000 / 20,000` (`seq` liên tục `1 → 20000`) | `20,000` mẫu (~10 s) | `0` gaps, `MISSED=0, BAD=0, QDROP=0, SDROP=0` (**PASS**) |
| **Thời gian đo & $F_s$ thực tế** | `9.988 s` \| **`2002.309 Hz`** | `2000.000 Hz` | Độ lệch dao động nội **`+0.115%`** |
| **Biên độ đỉnh-đỉnh đo được ($V_{\text{pp}}$)** | **`2.0208 mV`** | `2.0167 mV` | **Sai lệch `+0.21%`** ($\ll 5\%$ — **PASS**) |
| **Tần số sóng vuông đo được** | **`0.9777 Hz`** | `0.9766 Hz` ($f_{\text{CLK}}/2^{19} \approx 1\text{ Hz}$) | **Sai lệch `+0.11%`** (khớp `+0.115%` clock nội — **PASS**) |
| **File dữ liệu thô 24-bit** | [`evaluation/m1_bringup/tier2_test_signal_g6.csv`](../evaluation/m1_bringup/tier2_test_signal_g6.csv) | — | `REG_OK=1` |

### 5.3. Hình đồ thị sóng vuông Test nội 1 Hz (Rút sạc chạy pin)

![M1 Tầng 2 — Sóng vuông Test nội 1 Hz trên ADS1292R CH2 Gain 6](../evaluation/m1_bringup/tier2_test_signal.png)

---

## 6. Tầng 3: Đo nhiễu quy về đầu vào ở Gain 4, 6, 12 (Ngắn mạch Nội & Ngoài — Chạy pin)

### 6.1. Thiết lập đo
- **Điều kiện đo chính thức (`01/12/2026`):** Laptop **đã rút sạc AC (chạy bằng pin hoàn toàn)**, Wi-Fi & BLE trên ESP32-S3 tắt, `Lead-Off` tắt (`LOFFSENS = 0x00`), `RLD` bật tham chiếu nội, `ODR = 2000 SPS`, mỗi cấu hình thu **15 giây = `30,000` mẫu thô 24-bit**.
- **Ngắn mạch Nội (`MUX = 0x01`):** Bật khóa ngắn mạch nội bên trong chip ADS1292R (`CH2SET = 0x41 / 0x01 / 0x61`).
- **Ngắn mạch Ngoài (`MUX = 0x00`):** Cắm cáp điện cực vào ổ jack và nối chập chung cả 3 đầu **`LA` (Vàng) + `RA` (Xanh) + `RL` (Đỏ)** lại với nhau tại cùng một điểm trên breadboard (đặt yên trên bàn, không chạm tay) để vừa ngắn mạch vi sai ($V_{\text{IN2P}} = V_{\text{IN2N}}$) vừa kéo điện thế chung về đúng mức phân cực nội `RLDOUT`.

### 6.2. Bảng tổng hợp kết quả chẩn đoán Tầng 3 (6 cấu hình — 180,000 mẫu, `0` lỗi)

| Chế độ ngắn mạch | Gain | `REG_OK` | Số mẫu (`Mất/Lỗi`) | $F_s$ thực tế (Hz) | Nhiễu 20–450 Hz (µVrms) | Nhiễu 20–450 Hz (µVpp) | Nhiễu toàn băng AC (µVrms) | Nhiễu toàn băng AC (µVpp) | ASD @ 50 Hz (µV/√Hz) | Median ASD 20–450 Hz (µV/√Hz) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **Ngắn mạch Nội (`MUX=0x01`)** | **4** | `1` | `30,000` (`0/0`) | `2002.310` | **`1.786`** | `14.627` | `2.916` | `33.537` | `0.0762` | `0.0845` |
| **Ngắn mạch Nội (`MUX=0x01`)** | **6** | `1` | `30,000` (`0/0`) | `2002.309` | **`1.467`** | `13.013` | `2.183` | `27.406` | `0.0916` | `0.0690` |
| **Ngắn mạch Nội (`MUX=0x01`)** | **12** | `1` | `30,000` (`0/0`) | `2002.306` | **`1.219`** | `9.557` | `1.578` | `14.785` | `0.0647` | `0.0576` |
| **Ngắn mạch Ngoài (`MUX=0x00`)** | **4** | `1` | `30,000` (`0/0`) | `2002.307` | **`2.027`** | `17.117` | `3.318` | `36.421` | `0.0852` | `0.0904` |
| **Ngắn mạch Ngoài (`MUX=0x00`)** | **6** | `1` | `30,000` (`0/0`) | `2002.309` | **`1.743`** | `16.489` | `2.663` | `25.964` | `0.1015` | `0.0769` |
| **Ngắn mạch Ngoài (`MUX=0x00`)** | **12** | `1` | `30,000` (`0/0`) | `2002.310` | **`1.515`** | `13.659` | `2.152` | `18.511` | `0.0721` | `0.0649` |

### 6.3. Phân tích chênh lệch Nội vs Ngoài & Phổ mật độ nhiễu (ASD)

- **Chênh lệch nhiễu do mạch ngoài (PCB + jack 3.5mm + cáp điện cực + mối nối chập breadboard) trong dải 20–450 Hz:**
  - **Gain 4:** `2.027 - 1.786 = +0.241 µVrms`
  - **Gain 6 (cấu hình khoá):** `1.743 - 1.467 = +0.276 µVrms`
  - **Gain 12:** `1.515 - 1.219 = +0.296 µVrms`
- **Hiệu quả rút sạc laptop (chạy pin):** Nhiễu toàn băng AC ở ngắn mạch ngoài giảm rõ rệt (Gain 6 giảm về `2.663 µVrms`, Gain 12 giảm về `2.152 µVrms`), mật độ phổ tại `50 Hz` (`0.0647 – 0.1015 µV/√Hz`) bám sát sàn nhiễu trắng trung vị (`0.0576 – 0.0904 µV/√Hz`) $\rightarrow$ **không xuất hiện đỉnh nhiễu điện lưới 50 Hz**.
- **Trạng thái nghiệm thu Tầng 3:** Các số liệu trên là kết quả chẩn đoán nhanh bằng Butterworth bậc 4 `20–450 Hz`. **Quyết định ĐẠT/TRƯỢT chính thức của Tầng 3 sẽ do Trí chấm bằng script `A2` trên đúng 6 file CSV thô 24-bit bên dưới với hệ số `sos v3` và ngưỡng datasheet đã khoá.**

![M1 Tầng 3 — Phổ mật độ nhiễu quy về đầu vào ASD ở Gain 4, 6, 12](../evaluation/m1_bringup/tier3_noise_psd.png)

### 6.4. Danh sách 6 file CSV thô 24-bit nộp Trí (Đầu vào cho `A2`, đo chạy pin ngày `01/12/2026`)
1. [`evaluation/m1_bringup/tier3_internal_short_g4.csv`](../evaluation/m1_bringup/tier3_internal_short_g4.csv) (`30,000` dòng, `0` gaps)
2. [`evaluation/m1_bringup/tier3_internal_short_g6.csv`](../evaluation/m1_bringup/tier3_internal_short_g6.csv) (`30,000` dòng, `0` gaps)
3. [`evaluation/m1_bringup/tier3_internal_short_g12.csv`](../evaluation/m1_bringup/tier3_internal_short_g12.csv) (`30,000` dòng, `0` gaps)
4. [`evaluation/m1_bringup/tier3_external_short_g4.csv`](../evaluation/m1_bringup/tier3_external_short_g4.csv) (`30,000` dòng, `0` gaps)
5. [`evaluation/m1_bringup/tier3_external_short_g6.csv`](../evaluation/m1_bringup/tier3_external_short_g6.csv) (`30,000` dòng, `0` gaps)
6. [`evaluation/m1_bringup/tier3_external_short_g12.csv`](../evaluation/m1_bringup/tier3_external_short_g12.csv) (`30,000` dòng, `0` gaps)

---

## 7. Tầng 4: Phép thử đếm mẫu mất sau 5 phút ở 2000 SPS (`600,000` mẫu)

### 7.1. Bảng tổng kết Tầng 4

| Thông số Tầng 4 | Giá trị đo thực tế | Tiêu chí M1 | Đánh giá |
| :--- | :---: | :---: | :-: |
| **Cấu hình chạy** | Kênh 2, `Gain = 6`, `MUX = 0x00`, `ODR = 2000 SPS`, `Lead-Off TẮT`, `RLD BẬT`, `REG_OK = 1` | Đúng Mục 4.3 | **PASS** |
| **Tổng số mẫu thu liên tục** | **`600,000 / 600,000` mẫu** | $\ge 5$ phút @ 2000 SPS | **PASS** |
| **Thời gian thực đo (`esp_timer`)** | **`299.653 giây`** (4 phút 59.65 giây) | ~300 s | **PASS** |
| **Tần số lấy mẫu trung bình ($F_s$)** | **`2002.316 Hz`** (ổn định từ `2002.33 → 2002.32 Hz`, độ trôi `< 0.01 Hz` suốt 5 phút) | Ghi nhận cho Mục 6.5 | **PASS** |
| **Số khung bỏ lỡ (`MISSED`)** | **`0`** | `0` | **PASS** |
| **Số khung sai header/overrun (`BAD`)** | **`0`** | `0` | **PASS** |
| **Số mẫu tràn hàng đợi (`QDROP`)** | **`0`** | `0` | **PASS** |
| **Số mẫu tràn Serial (`SDROP`)** | **`0`** | `0` | **PASS** |

### 7.2. Toàn văn Log Tầng 4 ([`evaluation/m1_bringup/tier4_drop_test_5min.txt`](../evaluation/m1_bringup/tier4_drop_test_5min.txt))
```text
# === RUN_BEGIN | LABEL=tier4_drop_test_5min_g6 | GAIN=6 | MUX=0x00 | TEST1HZ=0 | TARGET=600000 | REG_OK=1 ===
# T4_PROGRESS | SAMPLES=9988/600000 | ELAPSED_S=5.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=19999/600000 | ELAPSED_S=10.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=30011/600000 | ELAPSED_S=15.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=40023/600000 | ELAPSED_S=20.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=50034/600000 | ELAPSED_S=25.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=60046/600000 | ELAPSED_S=30.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=70058/600000 | ELAPSED_S=35.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=80069/600000 | ELAPSED_S=40.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=90081/600000 | ELAPSED_S=45.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=100092/600000 | ELAPSED_S=50.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=110104/600000 | ELAPSED_S=55.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=120116/600000 | ELAPSED_S=60.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=130127/600000 | ELAPSED_S=65.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=140139/600000 | ELAPSED_S=70.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=150151/600000 | ELAPSED_S=75.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=160162/600000 | ELAPSED_S=80.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=170174/600000 | ELAPSED_S=85.0 | FS_HZ=2002.33 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=180185/600000 | ELAPSED_S=90.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=190197/600000 | ELAPSED_S=95.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=200209/600000 | ELAPSED_S=100.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=210220/600000 | ELAPSED_S=105.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=220232/600000 | ELAPSED_S=110.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=230243/600000 | ELAPSED_S=115.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=240255/600000 | ELAPSED_S=120.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=250267/600000 | ELAPSED_S=125.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=260278/600000 | ELAPSED_S=130.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=270290/600000 | ELAPSED_S=135.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=280301/600000 | ELAPSED_S=140.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=290313/600000 | ELAPSED_S=145.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=300325/600000 | ELAPSED_S=150.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=310336/600000 | ELAPSED_S=155.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=320348/600000 | ELAPSED_S=160.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=330359/600000 | ELAPSED_S=165.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=340371/600000 | ELAPSED_S=170.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=350382/600000 | ELAPSED_S=175.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=360394/600000 | ELAPSED_S=180.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=370405/600000 | ELAPSED_S=185.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=380417/600000 | ELAPSED_S=190.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=390429/600000 | ELAPSED_S=195.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=400440/600000 | ELAPSED_S=200.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=410452/600000 | ELAPSED_S=205.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=420463/600000 | ELAPSED_S=210.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=430475/600000 | ELAPSED_S=215.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=440486/600000 | ELAPSED_S=220.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=450498/600000 | ELAPSED_S=225.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=460510/600000 | ELAPSED_S=230.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=470521/600000 | ELAPSED_S=235.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=480533/600000 | ELAPSED_S=240.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=490544/600000 | ELAPSED_S=245.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=500556/600000 | ELAPSED_S=250.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=510567/600000 | ELAPSED_S=255.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=520579/600000 | ELAPSED_S=260.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=530590/600000 | ELAPSED_S=265.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=540602/600000 | ELAPSED_S=270.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=550613/600000 | ELAPSED_S=275.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=560625/600000 | ELAPSED_S=280.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=570636/600000 | ELAPSED_S=285.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=580648/600000 | ELAPSED_S=290.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# T4_PROGRESS | SAMPLES=590659/600000 | ELAPSED_S=295.0 | FS_HZ=2002.32 | MISSED=0 | BAD=0 | QDROP=0
# === RUN_END | LABEL=tier4_drop_test_5min_g6 | SAMPLES=600000 | DUR_S=299.653 | FS_HZ=2002.316 | MISSED=0 | BAD=0 | QDROP=0 | SDROP=0 | STATUS=PASS ===
```

---

## 8. Phát hiện kỹ thuật quan trọng trong quá trình Bring-up (Bàn giao cho `B1`, `A2`, `M2`, `M5`)

1. **Khắc phục triệt để 2 lỗi timing SPI của thư viện gốc `protocentralAds1292r.cpp` (bắt buộc áp dụng vào `B1`):**
   - **Thời gian chờ POR sau reset (`t_POR`):** Datasheet ADS1292R yêu cầu $\ge 131\text{ ms}$, trong khi `ads1292Reset()` gốc chỉ đợi `100 ms` (gây đọc `DEVICE_ID = 0x00`). Đã nâng lên `200 ms` + gửi 2 lần `SDATAC` $\rightarrow$ nhận `0x73` ổn định 100%.
   - **Thời gian giữ `CS = LOW` sau lệnh SPI (`t_SCCS` & `t_SDECODE`):** Với dao động nội $512\text{ kHz}$ ($t_{\text{CLK}} = 1.953\,\mu\text{s}$), datasheet bắt buộc $t_{\text{SCCS}} \ge 4 \times t_{\text{CLK}} = 7.81\,\mu\text{s}$. Thư viện gốc chỉ để `delayMicroseconds(2)` khiến lệnh `RDATAC (0x10)` và lệnh đổi thanh ghi `WREG` bị huỷ ngầm (đọc về toàn `00 00 00` hoặc `REG_OK = 0` khi đổi Gain 4/12). Đã thay bằng `sendAdsCmdSafe`, `regWriteSafe`, `regReadSafe` với `delayMicroseconds(16)` $\rightarrow$ đạt `REG_OK = 1` và `0` lỗi khung trên toàn bộ `800,000` mẫu (`Tầng 2 + Tầng 3 + Tầng 4`).
2. **Tương thích IC dịch mức `TXB0108` trên board ProtoCentral v4:**
   - Chân `DRDY (GPIO 4)` cấu hình `pinMode(PIN_ADS_DRDY, INPUT)` thay vì `INPUT_PULLUP` (điện trở kéo lên nội ~45 kΩ của ESP32 dễ xung đột với tầng xuất tự động của `TXB0108`).
3. **Sai lệch tần số lấy mẫu thực tế (`Mục 6.5` — gửi Trí cho `A2` & `M5`):**
   - Xuyên suốt tất cả các phép đo từ 10 s đến 300 s, tốc độ lấy mẫu thực tế đo được ổn định ở **`2002.306 – 2002.316 Hz`** (lệch **`+0.115%`** so với danh định `2000 Hz`, vượt nhẹ tiêu chí cũ `≤ 0.1%` đúng như dự đoán ở Mục 6.5 của `hardware_plan.pdf`). Điều này xác nhận việc dùng **marker đầu & cuối mỗi trial** để bù trôi clock trong `M5/G3` là hoàn toàn cần thiết.
4. **Chống Sleep Windows khi chạy phép đo dài (`B1` 30 phút & `M5` 4 giờ):**
   - Đã tích hợp `SetThreadExecutionState` vào [`scripts/bringup_analysis.py`](../scripts/bringup_analysis.py) sau khi lần chạy Tầng 4 đầu tiên bị ngắt ở giây 285 do laptop tự ngủ. Cần giữ cơ chế này trong script thu dữ liệu cho bài thử 30 phút của `B1` và phiên phát lại HIL `M5`.
