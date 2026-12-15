# DECISION NOTE — KÊNH THU sEMG TỐI THIỂU CHO THEO DÕI MỎI (H-ACQ, bài hội nghị HW-1)

| | |
|---|---|
| Ngày viết nháp | 2026-12-02 |
| Hạn khoá | CN 2026-12-06; khoá thật 2026-12-11 |
| Nhánh | `tri` |
| Người yêu cầu | trưởng nhóm |
| Người viết | agent |
| Script | `preprocessing/hw1_acq_sim.py` — đã viết 4/12; sửa 11/12 (σ theo nhiễu trong dải, thêm dòng phụ power-down); `--check` và `--smoke` đạt lại 11/12 |
| Cập nhật 4/12 (tối) | Đối chiếu với M0, M1, M2 của Moi (nhánh `moi_dev`, commit `f3eae87`, đo 19/11–1/12) và nhánh `sEMG` (`29a5001`). Các chỗ đổi: §1, §3 bước 1b, bước 2 và bước 4, §7 dòng đầu, §9, §10 |
| Cập nhật 11/12 | Đưa số đo B-1, B-2, B-3, B-4, B-6 vào note (Moi và Bình; nhánh `moi_dev`, commit `848e9ac`, đo 8–10/12). Bản nháp ngay trước lần cập nhật này là commit `9ed0a76` trên nhánh `tri`. Quyết định mới của trưởng nhóm: (1) σ tính theo nhiễu trong dải (§3 bước 4); (2) standby là chế độ nghỉ chính, power-down là dòng phụ (§9); (3) T_fifo = 0.5 s; (4) thêm một dòng dự đoán cho dòng phụ power-down (§7). Các chỗ đổi: §3 bước 4 và bước 6, §5, §7 (chỉ thêm ghi chú, không sửa dòng nào), §9, §10 |

> **TRẠNG THÁI: KHOÁ 2026-12-11.**
> - Khoá trễ 5 ngày so với hạn CN 6/12. Lúc khoá đã biết số đo B-1 đến B-6 và kết quả cổng điện 5% (§9). Chưa chạy cấu hình suy giảm nào, kể cả trên một trial; `--smoke` không in độ dốc, R hay E.
> - Lịch sử trên nhánh `tri`: bản nháp 4/12 là commit `9ed0a76`; nạp số đo bàn là commit `462f043`; commit khoá ngay sau đó.
>
> *Trước khi khoá, dòng trên ghi "bản nháp" và đi kèm hai quy tắc sau. Quy tắc thứ hai vẫn áp dụng từ nay:*
> - Nhóm đọc và sửa §1–§9 tới hết **CN 6/12**. Khoá bằng cách đổi dòng này thành "KHOÁ" kèm ngày.
> - Sau khi khoá, chỉ được nối thêm §11 (kết quả). Không sửa §1–§10. Phần khai trước nào sai thì ghi chỗ sai ở §11.
>
> **Tại thời điểm viết nháp, chưa có cấu hình suy giảm nào được chạy, kể cả trên một trial.**
> - Những gì đã biết đều nằm ở §6. Đó là các probe trên tín hiệu và đặc trưng **tham chiếu**, hoặc số đã khoá từ các note trước.
> - Lần chạy thử trên 1 trial mỗi dataset (mốc CN 6/12) chỉ dùng để kiểm code, **không in RMSE, R hay E**. Script phải có cờ `--smoke` để chặn in các số đó.

Kế hoạch tổng của bài nằm trong `KeHoach_HoiNghi_HW1.pdf` (bản đã gửi nhóm) và `CONTEXT_HANDOFF_v8.md` §10. Note này là bản đặc tả chính thức. Hai nơi kia khác note ở đâu thì **note thắng**.

---

## §1. CÂU HỎI, PHẠM VI, VÀ VÌ SAO HỎI LÚC NÀY

**Bối cảnh (2/12):**
- Thầy yêu cầu một bài hội nghị; bản thảo nộp thầy CN 20/12.
- Hồ sơ đạo đức tạm ngưng vô thời hạn, nên bài chỉ dùng dữ liệu công khai và đo trên bàn.
- Bài này phải tách khỏi bài tạp chí Q2: không ước lượng FCF hay RIR, không có rep-count baseline, không có HIL hay G3.
- Các bản ghi sEMG trên người tháng 10 (`data/Session_*`, `data/sEMG_2000SPS_*` ở nhánh `sEMG` và `moi_dev`) **không dùng** trong bài, vì được ghi khi hồ sơ đạo đức chưa được duyệt. Bảng benchmark trên chip của bài WP2 (`evaluation/benchmark_results_onchip.md`) dùng các bản ghi này, nên số của nó cũng không đưa vào bài.

Ba câu hỏi:

- **RQ1 (tốc độ dữ liệu, kiểm định chính thức).** So với cấu hình tham chiếu (2000 SPS), hạ tốc độ dữ liệu của ADS1292R xuống 1000 hoặc 500 SPS làm thay đổi bao nhiêu **độ dốc** xu hướng mỏi của 5 chỉ số chính? Ở tốc độ đó, bộ lọc Sinc3 dời điểm −3 dB về khoảng 0.262 × tốc độ. Ngoài Sinc3, chuỗi thu chỉ có một lọc RC tương tự ở khoảng 840 Hz (§3 bước 1b), nên không có lọc chống chồng phổ nào ở f_DR/2.
- **RQ2 (thu ngắt quãng theo rep, báo cáo mô tả).** Ở tốc độ khuyến nghị f\*, chỉ thu 1/2 hoặc 1/4 số rep, có cắt đầu mỗi rep được đánh thức, làm sai số ước lượng độ dốc tăng bao nhiêu?
- **RQ3 (năng lượng, đo trên bàn).** Dòng tiêu thụ của riêng AFE và của toàn hệ thay đổi thế nào theo tốc độ và theo mức thu ngắt quãng?

**Loại trừ có chủ đích (lý do viết trước, độc lập với kết quả):**

| Loại trừ | Lý do |
|---|---|
| Trục số bit | ADS1292R luôn xuất khung 24 bit mỗi kênh (Moi kiểm datasheet trước T6 4/12; trên board, M2 đọc 9 byte mỗi DRDY, tức 24 bit trạng thái cộng 2 × 24 bit) và radio tắt, nên mọi mức bit tốn cùng một dòng. Kết quả lại đã biết bằng số học: ở gain 6, LSB 16 bit là 12.3 µV, LSB 12 bit là 197 µV, trong khi RMS trung vị của tín hiệu là 88 µV (Zenodo) và 29 µV (WSD). Chỉ giữ một đoạn tính số học ở Discussion |
| 4000 SPS | Dữ liệu gốc chỉ có 1000 và 1259 Hz, nên mức này không thêm nội dung tần số |
| Cửa sổ trong rep (50% hoặc 25% đặt giữa rep) | Không nhân quả với nhịp tự do (Zenodo), và mỗi cửa sổ còn phải chịu quá độ của bộ lọc |
| GT2 | Không áp dụng, vì không có nhãn và không có mô hình. 3 rep đầu là dữ liệu đo được và nằm trong phép tính độ dốc |

---

## §2. DỮ LIỆU VÀ TẬP CHUỖI

Một **chuỗi** là một kênh cơ trong một set. Mọi cấu hình được chấm trên **cùng một danh sách chuỗi**.

| | Zenodo 14182446 | WSD4FEDSRM |
|---|---|---|
| Tập | `per_cycle_features_v2b.csv` → `filter_outlier_trials(min_reps=10)` | `wsd_row_usable_v3` = True và hàng rào N_total [10.0, 41.9] |
| Số lượng (probe 2/12) | **141 set, 10 741 rep**, 13 người. Mỗi set một cơ đích, nên 141 chuỗi | **182 trial, 1 090 chuỗi (trial × kênh), 22 317 rep**, 34 người |
| N_total | 12–376, trung vị 55 | 10–41, trung vị 19 |
| Độ dài rep | trung vị 2.87 s, P5–P95 1.32–4.26 s | trung vị 3.01 s, P5–P95 2.50–3.74 s |
| Tần số gốc | 1259 Hz | 1000 Hz |
| Đơn vị lưu | V (RMS_mean trung vị 8.8e-5, tức 88 µV) | mV (RMS_mean trung vị 0.029, tức 29 µV) |
| Biên rep | Theo pipeline Zenodo: `rep_start_s`, `rep_duration_s` trong v2b | `data/processed/wsd_rep_boundaries.csv` |

- Biên rep lấy từ pipeline đã khoá và **giữ cố định** cho mọi cấu hình.
- Ghi vào Limitations: biên rep của Zenodo đến từ đường bao sEMG của cả trial, không nhân quả. Mô phỏng giả định thiết bị biết biên rep (do IMU hoặc do nhịp ổn định) và **không** mô hình hoá độ trễ phát hiện.
- Số 154 set trong bảng phân tích ngày 2/12 là probe trên tập **chưa** lọc IQR (156 set, lấy những set ≥ 10 rep). Bỏ số đó; tập chính thức là 141 set.

---

## §3. MÔ HÌNH KÊNH THU (thứ tự đúng như trên chip)

1. **Đưa về lưới 4000 Hz.** Zenodo dùng `resample_poly(x, 4000, 1259)`, WSD dùng `resample_poly(x, 4, 1)`. Bước nâng mẫu này không thêm nội dung trên Nyquist gốc.

   **Bước 1b. Lọc RC tương tự sau PGA (bổ sung 4/12; tụ đã xác nhận theo file thiết kế board v4).**
   - Datasheet: điện trở nội R_S = 2 kΩ và tụ ngoài C_FILTER nối giữa hai chân PGAxP/PGAxN tạo lọc thông thấp bậc 1; với C_FILTER = 4.7 nF thì −3 dB ở 8.4 kHz (R hiệu dụng khoảng 4 kΩ).
   - Schematic CJMCU-1292 (C56, C57) ghi **47 nF**, nên −3 dB ở khoảng **840 Hz** (730–990 Hz do R_S sai số ±15%). Mức sụt: 0.33 dB ở 237.5 Hz, 0.40 dB ở 262 Hz, **1.10 dB ở 450 Hz**.
   - **Board thật là ProtoCentral ADS1292R Breakout v4** (M0, 19/11: in "v4 9/26", có LDO và IC dịch mức TXB0108), không phải CJMCU-1292 (bản sao v3). File thiết kế v4 của ProtoCentral ghi **C30 = 47n nối PGA2N–PGA2P** (kênh 2, kênh đang dùng) và C29 = 47n nối PGA1N–PGA1P, tức cùng giá trị với v3. Nguồn: `hardware/breakout/v4/brk_ads1292r_v4.kicad_pcb` trong repo GitHub `Protocentral/ADS1292rShield_Breakout`, tải 4/12, SHA-256 bắt đầu bằng `aa7910a31fea0986`. File cùng ghi U6 = AP2112K-3.3 và U5 = TXB0108PW, khớp board Moi mô tả. **Giữ bước 1b.**
   - Cài bằng lọc IIR bậc 1 nhân quả trên lưới 4000 Hz (biến đổi song tuyến, có prewarp), áp như nhau cho **mọi** cấu hình, kể cả tham chiếu.
   - Tụ dán không đọc được giá trị khi còn trên board, nên không cần Moi đo. Nếu B-5 được làm và cho sụt ở 450 Hz khác xa mô hình, ghi ở §11, không sửa bước này.

2. **Sinc3 ở tốc độ f_DR.** Áp đáp ứng biên độ đầy đủ:

   ```
   |H(f)| = | sin(π N f / f_MOD) / (N · sin(π f / f_MOD)) |^3,   N = f_MOD / f_DR
   ```

   - **f_MOD = 128 kHz** (datasheet SBAS502C, bản Rev C 4/2020, trùng SBAS502A ở mọi thông số dùng trong note: f_MOD = f_CLK/4 với f_CLK = 512 kHz, CLK_DIV = 0; bộ điều chế luôn chạy 128 kHz). Theo CONFIG1.DR[2:0]: **N = 256 / 128 / 64** ở 500 / 1000 / 2000 SPS. Công thức trên trùng Equation 9 của datasheet.
   - Đã kiểm (4/12): điểm −3 dB là 130.97 / 261.95 / 523.94 Hz, tức 0.2619–0.2620 f_DR (datasheet: 0.262 f_DR). Tại 450 Hz ở 2000 SPS sụt **−2.21 dB**; ở 1000 SPS sụt −9.34 dB.
   - Cài bằng FIR pha tuyến tính thiết kế theo lấy mẫu tần số trên lưới 4000 Hz. Bù trễ nhóm để biên rep không dời.
   - **Clock thật (M1):** ở cấu hình 2000 SPS, tốc độ đo được là 2002.306–2002.316 Hz, tức lệch **+0.115%**, ổn định trong 5 phút (datasheet cho dao động nội ±0.5% ở 25 °C). Mô phỏng dùng giá trị danh định. Vì f_MOD, f_DR và các điểm không của Sinc3 cùng tỉ lệ với f_CLK, lệch này chỉ dời đáp ứng 0.115% trên trục tần số. Mức sụt tại 450 Hz đổi 0.005 dB ở 2000 SPS và 0.023 dB ở 1000 SPS; ở 500 SPS, trong dải 20–237.5 Hz, đổi không quá 0.026 dB. Bỏ qua được.
3. **Hạ mẫu xuống f_DR bằng cách lấy mỗi mẫu thứ 4000/f_DR, KHÔNG thêm lọc chống chồng phổ.** Ngoài Sinc3, chip chỉ có lọc RC ở bước 1b (sụt khoảng 1 dB ở 450 Hz), không đủ chống chồng phổ ở 500 SPS, nên phần chồng phổ ở 500 SPS là một phần của hiện tượng cần đo. Dùng `resample_poly` ở bước này là sai, vì nó tự thêm một lọc chống chồng phổ.
4. **Cộng nhiễu nền.**
   - Nhiễu Gaussian trắng, seed cố định theo chuỗi, cộng ở f_DR ngay sau bước 3, quy về đầu vào, gain 6.
   - **σ chỉnh theo nhiễu trong dải (sửa 11/12):** σ_sim(f_DR) = n_dải(f_DR) / g(f_DR).
     - n_dải là µV rms trong dải của bước 7 (20–450 Hz; 20–237.5 Hz ở 500 SPS), đo ở **B-1** khi ngắn mạch ngoài, trung bình 3 lần. Script đo của Moi lọc bằng đúng bộ lọc nhân quả của bước 7 và bỏ T_IIR đầu.
     - g là hệ số khuếch đại nhiễu trắng của chính bộ lọc đó, √Σh², tính từ hệ số lọc: **0.931 / 0.926 / 0.657** ở 500 / 1000 / 2000 SPS. `--check` đối chiếu g với 600 s nhiễu Gaussian đã lọc, lệch dưới 0.2%.
     - Kết quả: σ_sim = **0.929 / 1.355 / 2.317 µV**. Với σ này, nhiễu trong dải mà mô phỏng cộng vào bằng đúng số đo ở cả ba tốc độ.
   - **Lý do đổi.** Lý do không phụ thuộc kết quả mô phỏng; tới 11/12 chưa có cấu hình suy giảm nào được chạy.
     - Nhiễu được cộng trước bộ lọc của bước 7, nên đặc trưng chỉ chịu phần nhiễu trong dải.
     - Bản nháp 4/12 dùng σ toàn băng. Cách đó chỉ đúng khi nhiễu trắng. Theo B-1, nhiễu ngắn mạch ngoài không trắng: tỉ số trong dải / toàn băng là 0.86 / 0.91 / 0.59 ở 500 / 1000 / 2000 SPS (2000 SPS lấy lần 1 và 3), trong khi nhiễu trắng cho 0.93 / 0.93 / 0.66. Với ngắn mạch nội, phần nhiễu trong dải mà mô hình trắng cộng vào khớp số đo trong ±2%.
     - Nếu dùng σ toàn băng, mô phỏng sẽ cộng thừa nhiễu trong dải +8% / +2% / +36% (σ trung bình 3 lần; +10% nếu lấy trung vị). Phần thừa lệch không đều giữa các tốc độ, và lớn nhất ở tham chiếu, tức mẫu số của R_slope.
   - Dữ liệu gốc vốn đã có nhiễu của thiết bị gốc, nên tổng nhiễu trong mô phỏng vẫn cao hơn một bản ghi thật trên board này. Chiều tác động lên R_slope tuỳ chỉ số (với RMS, nhiễu nén độ dốc), nên **không** coi phần này là thận trọng. Bản nháp 4/12 ghi "nghiêng về phía xấu (thận trọng)"; câu đó bỏ.
   - **Ngắn mạch ngoài**, vì nó gồm PCB, jack và cáp như chuỗi thu thật. Tính theo nhiễu trong dải, ngắn mạch ngoài chỉ cao hơn nội 3–4%, nên lựa chọn này gần như không ảnh hưởng kết quả. (Bản nháp 4/12 ghi hai số lệch nhau 22%; đó là σ toàn băng.)
   - **Lần đo bất thường.** Lần 2 ở 2000 SPS, ngắn mạch ngoài, có σ toàn băng 4.36 µV, trong khi lần 1 và lần 3 là 2.54 và 2.55 µV. Nhiễu trong dải của lần đó vẫn bình thường (1.538 µV, hai lần kia 1.506 và 1.522), nên cách tính trên không bị ảnh hưởng, và giữ cả 3 lần. Ghi lại để tra cứu: tốc độ mẫu do thiết bị báo ở lần đó là 2001.242 Hz, trong khi 11 lần đo khác ở 2000 SPS đều nằm trong 2001.83–2001.90 Hz.
   - `--smoke` vẫn dùng σ tạm 1 µV.
5. **Lượng tử hoá** 24 bit ở gain 6, V_REF = 2.42 V (LSB 48 nV), kèm cắt biên ±V_REF/6. Bước này giữ cho đúng chuỗi thu; ảnh hưởng gần như bằng 0.
6. **Lịch thu theo rep. Quy ước B:** rep k được thu khi k ∈ {1, 2, 3} hoặc (k ≥ 4 và (k − 4) mod M = 0).
   - Với M = 1 thì thu mọi rep. Với M = 2 thu 4, 6, 8, …; với M = 4 thu 4, 8, 12, …
   - Rep 1–3 bật liên tục để đặt ngưỡng ZC/SSC. Rep 4 nối liền rep 3 nên **không** cắt đầu.
   - **Mỗi rep được thu ngay sau một rep bị bỏ** coi là được đánh thức. Phần dữ liệu trong T_wake đầu tiên bị mất (AFE chưa sẵn sàng), trạng thái bộ lọc IIR đặt về 0 tại điểm bắt đầu có dữ liệu, rồi bỏ thêm T_IIR đầu ra.
   - Định nghĩa thời gian:
     - T_wake(f_DR) là trung vị 20 lần đo ở **B-3**. Nghỉ standby (dòng chính): **10.255 / 5.258 / 2.760 ms** ở 500 / 1000 / 2000 SPS. Nghỉ power-down (dòng phụ): **59.171 / 62.166 / 70.159 ms**. Cách chọn chế độ nghỉ xem §9.
     - T_IIR là thời điểm mà sau đó |đáp ứng xung| của bộ lọc 20–450 Hz (hoặc dải đã cắt, xem bước 7) không bao giờ vượt quá 1% đỉnh. Tính từ hệ số lọc, **không** từ dữ liệu.
     - Đã tính (4/12, `butter(4, …, btype="band", output="sos")` như `wsd_features_v3.py`, chạy ở f_DR): **T_IIR = 112.0 ms ở 500 SPS** (dải 20–237.5 Hz), **52.0 ms ở 1000 SPS**, **50.5 ms ở 2000 SPS**. 500 SPS dài gấp đôi vì cận trên 237.5 Hz sát Nyquist, cặp cực ở 238 Hz tắt chậm (hằng số thời gian 34 ms).
     - Rep ngắn nhất trong dữ liệu là 1.20 s (Zenodo) và 2.01 s (WSD). Với T_wake cỡ 10 ms (datasheet), phần bị cắt chiếm tối đa khoảng 10% rep ngắn nhất, nên dự kiến không rep nào bị mất hẳn.
     - Cập nhật 11/12 theo B-3: T_wake + T_IIR lớn nhất là 122 ms khi nghỉ standby và 171 ms khi nghỉ power-down (đều ở 500 SPS), tức 10% và 14% rep ngắn nhất.
   - Nếu T_wake + T_IIR ≥ độ dài rep, rep đó tính là không thu được và được ghi đếm riêng.
   - Bảng N_on (số rep thu được) theo quy ước B ở §6.
7. **Lọc nhân quả và trích đặc trưng** bằng code đã khoá của từng dataset:
   - Lọc `sosfilt` Butterworth bậc 4, dải 20 Hz tới min(450 Hz, 0.95 · f_DR / 2), cho **cả hai dataset**. Ở 500 SPS cận trên là 237.5 Hz.
   - Pipeline Zenodo đã khoá dùng `filtfilt` (không nhân quả). HW-1 cố ý đổi sang lọc nhân quả, vì bài mô phỏng thiết bị thật. Hệ quả: đặc trưng Zenodo trong HW-1 **không** phải các cột của v2b, và không được so trực tiếp với số của các note Zenodo.
   - Ngưỡng ZC/SSC lấy từ 3 rep đầu **của chính cấu hình đó**.
   - **Bộ trích đặc trưng phải nhận fs làm tham số.** Nếu đang hard-code fs, thêm tham số với mặc định giữ nguyên hành vi cũ (quy tắc sửa hàm dùng chung). Trước khi dùng, kiểm code ở fs gốc, với đúng chế độ lọc của pipeline gốc:
     - WSD: so **bit-identical** với golden vectors.
     - Zenodo: **không có golden vectors**. So với các cột v2b, sai lệch tương đối phải ≤ 1e-9, như H-ZMVC §5a. Không đòi bit-identical, vì 12 cột F0 của v2b sinh từ notebook nên thứ tự cộng khác nhau ở mức ulp.
     - Đã kiểm (4/12): `f0_per_rep` và `extract_extra_per_rep` vốn đã nhận fs; chỉ `causal_filter` cố định 1000 Hz. Script tự dựng bộ lọc theo f_DR bằng đúng lời gọi `butter`, và hệ số ở 1000 Hz trùng bit với `wsd_features_v3._SOS`. **Không sửa hàm dùng chung nào.** WSD: bit-identical trên 3 trial golden × 6 cơ × 8 cột. Zenodo: lệch tương đối lớn nhất 9.3e-13 trên 3 set đầu; lần chạy đầy đủ kiểm cả 141 set.
   - FFT theo từng phần ba rep dùng **độ dài tự nhiên** của đoạn, không zero-pad, đúng như code đã khoá (`compute_psd`, `f0_per_rep`). Sửa 4/12: bản nháp trước ghi nfft là luỹ thừa 2; làm vậy sẽ khác code đã khoá và phép kiểm bit-identical ở trên không thể đạt.
8. **Dòng tham chiếu phụ "tham chiếu so với tín hiệu gốc".** Tính đặc trưng trên tín hiệu gốc ở fs gốc (bỏ bước 1–6) để thấy cái giá của chính chuỗi thu hiện tại. Dòng này chỉ báo cáo.

**Cấu hình:** f_DR ∈ {500, 1000, 2000} × M ∈ {1, 2, 4}, tức 9 tổ hợp, gain 6. **Tham chiếu là (2000, M = 1)** sau đúng các bước 1–7.

**Dòng phụ power-down (thêm 11/12):**
- Ở M = 2 và M = 4, mỗi tốc độ chạy thêm một lần với T_wake của power-down. Tên cấu hình có hậu tố `_pd`, ví dụ `1000_M2_pd`. Tổng cộng có 15 cấu hình, cộng thêm dòng "gốc".
- Cả hai chế độ dùng chung tín hiệu đã thu ở mỗi f_DR (cùng nhiễu), chỉ khác T_wake.
- M = 1 không có lần đánh thức nào, nên chế độ nghỉ không ảnh hưởng tới các cấu hình M = 1.

---

## §4. ĐẠI LƯỢNG VÀ THƯỚC ĐO

- **Chỉ số chính (5):** MDF, MNF, ZC, SSC, RMS, đều dùng biến thể `_mean`. **Chỉ số phụ, chỉ báo cáo:** FL1, FInsm5.
- **Độ dốc của một chuỗi c:** s_c là hệ số OLS của ln(x_k) theo u_k = k / N_total, chỉ trên các rep được thu. Đơn vị là "thay đổi log trên cả set", nên so được giữa set dài và set ngắn. Dùng N_total ở đây không gây rò rỉ, vì đây là phép đánh giá ngoại tuyến, không có mô hình.
- **Giá trị x ≤ 0 hoặc không hữu hạn:**
  - Probe trên đặc trưng pipeline cũ: **0 rep** ≤ 0 ở cả 8 chỉ số, trên cả hai dataset (§6).
  - Tham chiếu: chuỗi nào có giá trị như vậy thì loại khỏi chỉ số đó ở **mọi** cấu hình. Số chuỗi bị loại được in ra.
  - Cấu hình suy giảm: chuỗi nào có giá trị như vậy thì **gán s_cfg = 0**, coi như mất hoàn toàn xu hướng, và in tỉ lệ chuỗi bị gán. Quy tắc này phạt cấu hình xấu thay vì giấu nó, và không cần chọn ε tuỳ ý.
- **Gộp theo người:** với mỗi người p, lấy trung bình qua các chuỗi của người đó, rồi trung bình qua người. Ký hiệu E_p[·].

  ```
  R_slope = E_p[ sign(s_ref) · s_cfg ] / E_p[ |s_ref| ]       (méo hệ thống; 1 là không đổi)
  E_rel   = E_p[ |s_cfg − s_ref| ]      / E_p[ |s_ref| ]       (sai số tổng: méo cộng phương sai)
  ```

- **Báo cáo kèm:**
  - Δρ_dir = E_p[ sign(ρ_ref) · (ρ_cfg − ρ_ref) ], với ρ là Spearman(x, k) trên các rep được thu. Đại lượng này dùng để **chứng minh** điều đã dự đoán, rằng Spearman không thấy méo tất định.
  - Độ lệch tuyệt đối của MDF và MNF theo Hz (trung vị và IQR qua rep).
  - Đường chuẩn SE_rel = E_p[SE(s_ref)] / E_p[|s_ref|], và đường dự đoán lý thuyết của E_rel chỉ do lấy mẫu con (§7). Cả hai đều là **tỉ số của hai trung bình**, không phải trung bình của các tỉ số, để không chia cho độ dốc gần 0.
- **CI:** bootstrap theo người 10 000 lần, seed 42, tính lại cả tử lẫn mẫu trong mỗi lần lấy mẫu lại, lấy CI phân vị 95%. Assert số người, số chuỗi, số rep trước khi in.

---

## §5. HỌ GIẢ THUYẾT VÀ QUY TẮC QUYẾT ĐỊNH

**Họ H-ACQ-DR (RQ1): tương đương theo R_slope, ở M = 1, hai phép kiểm theo thứ tự cố định.**

1. **DR1000:** (1000, M=1) so với (2000, M=1).
2. **DR500:** (500, M=1) so với (2000, M=1). **Chỉ được kiểm khi DR1000 đạt.** Ước lượng và CI của 500 SPS vẫn luôn được báo, nhưng không gắn phán quyết nếu DR1000 không đạt.

Định nghĩa phán quyết:
- **Đạt một mức:** CI 95% của R_slope nằm trọn trong **[0.90, 1.10]** cho **cả 5 chỉ số chính, trên cả 2 dataset**. Đây là phép kiểm giao (intersection–union), nên không chia α. Thứ tự cố định giữ FWER ≤ 0.05.
- **Trạng thái của từng ô (chỉ số × dataset):**
  - TƯƠNG ĐƯƠNG: CI nằm trong khoảng.
  - KHÁC: CI nằm hẳn ngoài khoảng.
  - INCONCLUSIVE: CI cắt qua biên.
  - Mức tốc độ chỉ đạt khi cả 10 ô đều TƯƠNG ĐƯƠNG.
  - INCONCLUSIVE **không** được viết là "tương đương".
- **Vì sao không dùng `verdict()` cho phán quyết đạt:** `verdict()` là kiểm định có hướng (p, delta, expected_sign) và không có chế độ tương đương. Phán quyết tương đương dùng đúng quy tắc của C2 ở WSD (`wsd_w1_t6_stats.py`: cả CI phải nằm trong khoảng), qua một hàm `equiv_state(lo, hi, lo_margin, hi_margin)` viết trong script, có in ra. `verdict()` dùng cho các phép so có hướng ở mục báo cáo kèm, nếu có.
- **CI 95%** thận trọng hơn TOST chuẩn (CI 90%). Chọn 95% để nhất quán với C2 và các note trước.

**Chọn f\* (quy tắc khuyến nghị, không phải kiểm định):**
- f\* là tốc độ thấp nhất thoả **đồng thời** hai điều kiện:
  - đạt trong họ H-ACQ-DR;
  - dòng toàn hệ đo được ở M = 1 giảm **ít nhất 5%** so với 2000 SPS (theo B-2 cộng B-4, cùng chế độ CPU).
- Nếu không có tốc độ nào thoả, f\* = 2000 SPS.
- Cổng điện là một hàm chỉ của số đo trên bàn, vốn độc lập với mô phỏng, nên không cần quy định số đo nào phải có trước.

**RQ2 (thu ngắt quãng ở f\*): mô tả, KHÔNG có phán quyết đạt/trượt.**
- Báo E_rel và R_slope kèm CI ở M ∈ {1, 2, 4}, đặt cạnh giờ pin toàn hệ đo thật, cùng đường SE_rel và đường dự đoán lý thuyết.
- Lý do không chấm: phần lớn sai số ở trục này đến từ lấy mẫu con, mà độ lớn của nó lý thuyết đã xác định trước (§7). Mọi biên chọn ra sẽ quyết định kết quả thay cho dữ liệu.
- Phần đặc thù phần cứng của trục này là **méo do cắt đầu rep** (T_wake + T_IIR), đọc từ R_slope ở M = 2 và M = 4.
- Báo cả hai chế độ nghỉ (thêm 11/12): standby là dòng chính, power-down là dòng phụ (§3, §9). So sánh hai chế độ cũng chỉ là mô tả.
- Chế độ nghỉ **không** ảnh hưởng họ H-ACQ-DR và f\*, vì cả hai chỉ dùng M = 1.

**Các ô còn lại trong lưới 3 × 3** chỉ báo cáo mô tả (điểm phụ trên Hình 4).

---

## §6. PROBE ĐÃ CHẠY TRƯỚC KHI KHOÁ

Không probe nào dùng cấu hình suy giảm.

**(a) Dấu của ρ tham chiếu.** Probe gần đúng trên đặc trưng pipeline cũ: Zenodo 154 set chưa lọc IQR; WSD 1 212 chuỗi chưa áp mặt nạ. Tỉ lệ % set có ρ âm / dương / |ρ| < 0.2:

| Chỉ số | Zenodo | WSD |
|---|---|---|
| MDF | 88 / 12 / 18 | 85 / 14 / 12 |
| MNF | 89 / 11 / 16 | 88 / 12 / 9 |
| ZC | 92 / 8 / 17 | 90 / 10 / 8 |
| SSC | 92 / 8 / 15 | 84 / 16 / 11 |
| RMS | **40 / 60 / 34** | 21 / 79 / 13 |

Đây là lý do mọi thước đo phải gắn dấu theo tham chiếu. Script tính lại bảng này trên đúng tập ở §2.

**(b) Số set Zenodo:** 156 trước khi lọc; **141 sau `filter_outlier_trials(min_reps=10)`** (10 741 rep).

**(c) Giá trị ≤ 0:** 0 rep ở MDF, MNF, ZC, SSC, RMS, WL, MAV, FInsm5 (biến thể `_mean`), trên cả hai tập chính thức.

**(d) Đơn vị:** Zenodo theo V (RMS trung vị 88 µV), WSD theo mV (RMS trung vị 29 µV). Với WSD, nhiễu nền vài µV chỉ nhỏ hơn tín hiệu khoảng 10–30 lần, không phải 100 lần, nên mô hình nhiễu (bước 4) có ý nghĩa ở các kênh yếu.

**(e) Số rep được thu.** Quy ước A ngủ ngay sau rep 3; quy ước B (được chọn) thu rep 4 nối tiếp. d_on = N_on / N.

| | M | Quy ước | N_on nhỏ nhất | N_on trung vị | % chuỗi N_on < 6 | d_on trung vị |
|---|---|---|---|---|---|---|
| WSD | 2 | A | 6 | 11 | 0 | 0.56 |
| WSD | 2 | **B** | 7 | 11 | 0 | 0.59 |
| WSD | 4 | A | 4 | 7 | 20.9 | 0.35 |
| WSD | 4 | **B** | 5 | 7 | 5.5 | 0.39 |
| Zenodo | 2 | B | 8 | 29 | 0 | 0.53 |
| Zenodo | 4 | B | 6 | 16 | 0 | 0.29 |

Chọn quy ước B vì nó giữ ít nhất 5 điểm cho mỗi chuỗi WSD. Có một hệ quả cần nói rõ trong bài: trên set ngắn của WSD, 4 rep đầu bật liên tục ăn mất phần lớn mức tiết kiệm. Ở M = 4, d_on trung vị là 0.39, không phải 0.25.

**(f) Dự đoán lý thuyết của E_rel chỉ do lấy mẫu con** (xem §7). Tính từ phương sai phần dư OLS của chuỗi tham chiếu (đặc trưng pipeline cũ):

```
Var(s_sub − s_full) = σ²(1/Sxx_sub − 1/Sxx_full),    E|·| = √(2/π) · SD
```

**Độ lệch thực nghiệm của tập con (lấy rep thật ra rồi tính lại độ dốc) chưa được tính**, vì đó chính là kết quả của RQ2.

---

## §7. DỰ ĐOÁN, viết TRƯỚC khi chạy

Agent viết, nhóm sửa trước khi khoá. Với tỉ số, dự đoán cả hai phần: mẫu số E_p|s_ref| là tham chiếu, chưa tính trên chuỗi mô phỏng; tử số là phần dự đoán dưới đây.

| Đại lượng | Dự đoán | Độ tin | Cơ chế |
|---|---|---|---|
| Tham chiếu so với tín hiệu gốc: R_slope | 0.97–1.01 cho mọi chỉ số | trung bình | Sinc3 ở 2000 SPS chỉ sụt −2.21 dB tại 450 Hz (cộng lọc RC bước 1b là −3.3 dB; dự đoán viết trước khi biết lọc RC, nhóm xem lại khi duyệt; tụ 47 nF đã xác nhận trên board v4 ngày 4/12) |
| DR1000: R_slope của MDF, MNF, ZC, SSC | 0.88–0.99, nghiêng về dưới 1 | **thấp** | −3 dB ở 262 Hz: bộ lọc thông thấp nén phần thay đổi tương đối khi phổ dời xuống |
| DR1000: R_slope của RMS | 0.95–1.10 | thấp | Khi mỏi, năng lượng dời vào vùng ít bị sụt, có thể bù lại |
| DR1000: phán quyết họ | **INCONCLUSIVE hoặc trượt ở ít nhất một ô** (do Zenodo chỉ 13 người, cộng biên hẹp) | thấp | Phép kiểm giao 10 ô rất khắt khe |
| DR500: R_slope của MDF, MNF | 0.60–0.85, nằm hẳn ngoài khoảng | trung bình | −3 dB ở 131 Hz cộng chồng phổ từ 250–500 Hz |
| DR500: R_slope của RMS | > 1.0 | thấp | Như trên, mạnh hơn |
| Δρ_dir ở DR1000 và DR500, các chỉ số phổ | \|Δρ_dir\| < 0.05 | trung bình | Bộ lọc tuyến tính cố định gần như giữ nguyên thứ hạng của các rep (lỗ A) |
| Dòng toàn hệ, 2000 → 1000 → 500 SPS ở M = 1 | Giảm **dưới 5%**, nên f\* = 2000 | trung bình | AFE tốn dòng nhỏ và gần như không đổi theo tốc độ. Không có FIFO nên MCU phải thức theo DRDY |
| E_rel chỉ do lấy mẫu con, M = 2 (lý thuyết, §6f) | Zenodo: MDF 0.13, MNF 0.11, ZC 0.12, SSC 0.11, RMS 0.24. WSD: MDF 0.12, MNF 0.09, ZC 0.10, SSC 0.11, RMS 0.13 | — | Số tính được, không phải phán đoán |
| E_rel chỉ do lấy mẫu con, M = 4 (lý thuyết) | Zenodo: 0.20 / 0.18 / 0.19 / 0.18 / 0.39. WSD: 0.19 / 0.14 / 0.17 / 0.19 / 0.20 | — | như trên |
| E_rel đo thật ở M = 2 và M = 4 | **Cao hơn** mức lý thuyết, khoảng 1.1–1.5 lần | thấp | Phần dư của chuỗi mỏi có tự tương quan, và cắt đầu rep thêm méo |
| R_slope ở M = 2 và M = 4 (méo do cắt đầu rep) | 0.95–1.05 | thấp | Phần bị cắt ngắn so với rep trung vị khoảng 3 s. Zenodo có rep ngắn tới 1.3 s (P5), nên ở các rep đó ảnh hưởng lớn hơn |
| Dòng toàn hệ ở M = 2 và M = 4 | Giảm 25–50% so với M = 1, ít hơn tỉ lệ 1 − d_on | thấp | IMU bật liên tục, MCU thức định kỳ đọc FIFO của IMU, và mỗi lần đánh thức tốn thêm điện |
| R_slope ở M = 2 và M = 4, **dòng phụ power-down** (thêm 11/12: sau khi có B-3, trước khi chạy cấu hình suy giảm nào) | \|R_slope − 1\| của power-down lớn hơn của standby ở cùng f\*, M, chỉ số và dataset, ở **ít nhất 11 trong 20 ô** (5 chỉ số chính × 2 dataset × M ∈ {2, 4}; so ước lượng điểm). Không dự đoán chiều lệch | thấp | Mỗi rep được đánh thức bị cắt đầu T_wake + T_IIR: 114–171 ms với power-down, 53–122 ms với standby, tuỳ f_DR. Rep 1–4 không bị cắt, nên các rep bị cắt lệch một bậc so với 4 rep đầu, và bậc lệch lớn dần theo phần bị cắt |

**Ghi chú 11/12 (trước khi khoá; không sửa dòng nào có từ 4/12, chỉ thêm dòng cuối):**
- Hai dòng về dòng toàn hệ (ở M = 1, và ở M = 2, M = 4) được viết 2/12, trước khi có số đo B-2 và B-4 (8–10/12).
- Số đo của hai dòng này đã có trước khi note khoá. Vì vậy hai dòng giữ nguyên câu chữ, không đưa vào lượt nhóm duyệt, và được chấm ở §11.
- Dòng M = 1 đã biết là sai (§9). Dòng M = 2, M = 4 chỉ chấm được khi có f\*.
- Dòng "R_slope ở M = 2 và M = 4 (méo do cắt đầu rep)" viết với giả định T_wake cỡ 10 ms. Vì vậy dòng đó chỉ áp cho nghỉ standby. Dòng phụ power-down có dự đoán riêng ở dòng cuối bảng. Trưởng nhóm duyệt dòng này ngày 11/12.
- Các dòng còn lại chưa bị số liệu nào chạm tới. Số đo B-1 và B-3 là đầu vào của mô phỏng, không phải kết quả.

**Duyệt 11/12 (trưởng nhóm, ngay trước khi khoá):**
- Giữ nguyên mọi dòng có từ 4/12.
- Dòng "Tham chiếu so với tín hiệu gốc" vẫn giữ 0.97–1.01. Từ 4/12 đã biết thêm hai cơ chế cùng có thể kéo R_slope xuống dưới 1: lọc RC (tổng mức sụt −3.3 dB ở 450 Hz) và nhiễu cộng vào tham chiếu (1.52 µV trong dải). Nhóm ước lượng cả hai nhỏ, nên không sửa khoảng.
- Dòng power-down giữ ngưỡng "ít nhất 11 trong 20 ô".

---

## §8. CÁCH ĐỌC KẾT QUẢ, viết trước để không thành diễn giải cứu vãn

- **DR1000 INCONCLUSIVE hoặc trượt:**
  - f\* = 2000; không kiểm DR500 (vẫn báo ước lượng).
  - Phát biểu được phép: *"ở tốc độ 1000 SPS, độ dốc xu hướng mỏi không được chứng minh là giữ nguyên trong biên ±10%"*.
  - **Không** viết "1000 SPS làm hỏng chỉ số mỏi" nếu trạng thái chỉ là INCONCLUSIVE.
- **DR500 KHÁC trong khi |Δρ_dir| < 0.05:** được viết *"thước đo dựa trên thứ hạng (Spearman) không phát hiện được méo này"*. Đó là bằng chứng cho lập luận phương pháp của bài.
- **Tên bài:** chỉ dùng "Sinc3 trap" hay ý tương đương khi DR500 **hoặc** DR1000 ra KHÁC ở ít nhất một chỉ số phổ. Nếu mọi mức đều TƯƠNG ĐƯƠNG, tên bài và thông điệp đổi thành "hạ tốc độ an toàn trong phạm vi này". Không tìm thêm chỉ số hay tập con để cứu thông điệp.
- **Cổng điện:** nếu dự đoán sai (giảm ≥ 5%), quy tắc tự cho f\* thấp hơn khi đạt độ trung thực. Không đổi ngưỡng 5%.
- **RQ2:** chỉ mô tả đường cong. Không viết "M = 2 là đủ" hay "chấp nhận được". Bảng 2 đưa ra các điểm vận hành kèm giờ pin và E_rel, để người thiết kế tự chọn theo yêu cầu.
- **Cấm** mọi phát biểu về khả năng dự đoán mỏi hay kiệt sức. Bài chỉ nói về việc chuỗi thu giữ xu hướng của chỉ số **so với tham chiếu**.

---

## §9. ĐO TRÊN BÀN NUÔI MÔ PHỎNG VÀ MÔ HÌNH NĂNG LƯỢNG

Không gắn điện cực lên người. Mỗi phép đo lặp 3 lần. CSV tóm tắt để ở `data/bench_hw1/`, file thô PPK2 để trên Drive, đường dẫn ghi trong biên bản.

| Mã | Đo | Nuôi vào |
|---|---|---|
| B-1 | Mẫu thô khi ngắn mạch đầu vào, 60 s, ở 500/1000/2000 SPS × gain 6 và 12. Báo σ toàn băng và µV rms trong dải của §3 bước 7. Mô phỏng dùng số trong dải (sửa 11/12, §3 bước 4); Bảng 1 báo cả hai. Mốc so sánh (datasheet, nguồn analog 3 V, V_REF 2.42 V, gain 6): 0.9 / 1.3 / 2.2 µV rms ở 500 / 1000 / 2000 SPS; số đo lệch xa mốc này thì kiểm lại bàn đo | §3 bước 4 (chỉ gain 6); Bảng 1 |
| B-2 | Dòng của board ADS1292R ở 3 tốc độ đang chuyển đổi, standby, power-down; tách dòng nền LDO/LED bằng số ở power-down. "Đang chuyển đổi" là trạng thái vận hành thật: RLD bật và MCU đọc SPI theo DRDY (trạng thái 3B của M2) | Mô hình năng lượng; Bảng 1 |
| B-3 | Thời gian **và điện tích** đánh thức: từ lệnh thoát standby hoặc power-down tới khi mẫu trên tín hiệu thử nội ổn định; tích phân dòng trong khoảng đó; lặp 20 lần. Datasheet (gắn nhãn "datasheet"): 10 ms từ standby hoặc power-down tới DRDY, cộng 260 / 516 / 1028 chu kỳ t_MOD (2.0 / 4.0 / 8.0 ms) cho bộ lọc số ổn định ở 2000 / 1000 / 500 SPS. **Power-down bằng chân PWDN reset toàn bộ thanh ghi**, nên phép đo power-down phải tính cả thời gian và điện tích MCU ghi lại cấu hình qua SPI | §3 bước 6 (T_wake); Q_wake |
| B-4 | Dòng ESP32-S3, radio tắt: **(a)** thức liên tục phục vụ DRDY ở 3 tốc độ; **(b)** ngủ giữa các rep bị bỏ, có thức định kỳ đọc FIFO của IMU với chu kỳ T_fifo khai trước (đề xuất 0.5 s; chốt 0.5 s ngày 11/12) | Mô hình năng lượng |
| B-5 (tuỳ chọn) | Quét sin 8–10 tần số ở 1000 và 2000 SPS, so với \|H(f)\| nhân với đáp ứng lọc RC bước 1b (đo trên board sẽ thấy cả hai) | Hình 2 |
| B-6 | Dòng IMU ở chế độ dùng để bắt biên rep (gyro 100 Hz, có FIFO). Không có module thì lấy datasheet, gắn nhãn "datasheet", và báo độ nhạy | Mô hình năng lượng |

**Đối chiếu với số đo đã có (M0, M1, M2 của Moi; nhánh `moi_dev`, commit `f3eae87`; đo 19/11–1/12).** Các phép đo này làm cho kế hoạch phần cứng, trước khi có note này, nên chỉ phủ một phần B-1 đến B-6. Mục này giữ nguyên tình trạng ngày 4/12; số đo đủ của HW-1 nằm ở mục "Số đo HW-1" ngay sau.

- **Cấu hình trên board** (M1 tầng 1, đọc lại khớp 9/9 thanh ghi):
  - CONFIG1 = 0x04 (2000 SPS); CONFIG2 = 0xA0 (V_REF nội 2.42 V, lead-off tắt);
  - CH1SET = 0x81 (kênh 1 tắt, ngắn mạch); CH2SET = 0x00 (kênh 2, gain 6);
  - RLDSENS = 0x2C, RESP2 = 0x03 (RLD bật, tham chiếu nội); LOFFSENS = 0x00.

  Khớp gain 6 và V_REF ở §3 bước 5. Mọi phép đo B phải làm ở đúng cấu hình này, với RLD bật. Firmware thu trên người tháng 10 (nhánh `sEMG`) dùng gain 4 và bật lead-off, nên không phải cấu hình của bài.
- **B-1, đã có một phần** (M1 tầng 3, 1/12, chạy pin, chỉ 2000 SPS, 15 s mỗi file, 1 lần). Agent tính lại từ 6 file thô (`evaluation/m1_bringup/tier3_*_short_g*.csv`, bỏ 1 s đầu), khớp số của Moi tới 3 chữ số. Hai nửa giây chẵn/lẻ lệch nhau dưới 1%.

  | σ toàn băng (µV rms), 2000 SPS | gain 4 | gain 6 | gain 12 |
  |---|---|---|---|
  | Datasheet (Bảng 2–4, nguồn 3 V) | 2.9 | 2.2 | 1.7 |
  | Ngắn mạch nội (MUX = 001) | 2.92 (×1.01) | 2.18 (×0.99) | 1.58 (×0.93) |
  | Ngắn mạch ngoài (cắm cáp, chập LA + RA + RL) | 3.32 (×1.14) | 2.66 (×1.21) | 2.15 (×1.27) |
  | Trong 20–450 Hz, nội / ngoài | 1.79 / 2.03 | 1.47 / 1.74 | 1.22 / 1.52 |

  Ngắn mạch nội khớp datasheet trong ±7%, nên bàn đo đạt mốc kiểm của B-1. Không có đỉnh 50 Hz. **Còn thiếu:** 500 và 1000 SPS; 60 s; 3 lần lặp.
- **B-2, đã có một phần** (M2, 1/12; PPK2 cấp 3.30 V vào chân VCC, trước LDO; LED chưa tháo, dòng nền tách bằng power-down; chỉ 2000 SPS).

  | Trạng thái | Dòng cả board (mA) | Trừ nền power-down (mA) |
  |---|---|---|
  | Power-down (PWDN thấp) | 4.87 | 0 |
  | Standby (RLD tắt) | 5.04 | 0.17 |
  | Đang chuyển đổi, RLD tắt | 5.08 | 0.21 |
  | Đang chuyển đổi, RLD bật | 5.14 | 0.27 |
  | Đang chuyển đổi, RLD bật, đọc SPI 2000 Hz (3B) | 5.30 | 0.43 |

  - Dòng nền (LED, LDO, TXB0108) chiếm 92% dòng board ở trạng thái 3B. So với 3B, standby chỉ bớt 0.26 mA, power-down bớt 0.43 mA.
  - Datasheet (nguồn 3 V, RLD tắt, cả chip): bình thường 670 µW, standby 160 µW, power-down 1–4 µW. Số standby đo được sau khi trừ nền (0.56 mW) gấp khoảng 3.5 lần datasheet. Chưa rõ vì sao; phép trừ nền có thể lẫn thay đổi dòng của LDO hoặc TXB0108.
  - **Còn thiếu:** 500 và 1000 SPS ở trạng thái 3B; lặp 3 lần.
- **B-3, chưa đo.** Theo datasheet Rev C:
  - từ power-down hoặc standby tới DRDY: 10 ms;
  - từ lúc cấp nguồn tới DRDY: 32 ms (t_POR = 2^12 t_MOD).

  Firmware bring-up chờ **200 ms** sau reset, vì chờ 100 ms thì đọc ID ra 0x00. M1 ghi datasheet đòi ít nhất 131 ms; Rev C không có số đó. Đây là lúc cấp nguồn. Đánh thức từ power-down bằng chân PWDN có cần chờ như vậy không thì B-3 phải đo trên đúng đường firmware sẽ dùng. Nếu cần khoảng 200 ms, cộng thời gian ghi lại 9 thanh ghi, thì T_wake ở power-down cắt khoảng 7% rep 3 s và khoảng 17% rep ngắn nhất 1.2 s, lớn hơn nhiều so với mức 10 ms giả định ở §3 bước 6.
- **B-4, chưa đo.** M1 tầng 4: ở 240 MHz, radio tắt, 2000 SPS, thu 5 phút được 600 000/600 000 mẫu, không mất mẫu nào. Quy tắc chọn tần số CPU dưới đây cần 10 phút và cần thử 80 và 160 MHz, nên chưa đủ. Bảng 2 (công suất) trong `evaluation/benchmark_results_onchip.md` dùng dòng giả định (13.8 / 22.4 / 28.6 / 47.2 mA), không phải số đo, nên không dùng cho B-4.
- **B-5, chưa đo.**
- **B-6:** có module GY-BMI160, nối HSPI (GPIO 15/6/5/7). Firmware nhánh `sEMG` đọc 100 Hz bằng polling, chưa dùng FIFO. BMI160 có FIFO phần cứng 1024 byte, nên phép đo B-6 và chế độ (b) của B-4 cần firmware bật FIFO trước.

**Số đo HW-1 (thêm 11/12).**
- Moi và Bình đo 8–10/12. Nguồn: nhánh `moi_dev`, commit `848e9ac`.
- CSV chép nguyên vào `data/bench_hw1/` trên nhánh `tri`. File thô nằm ngoài git (`data/bench_hw1/*_raw/`, `evaluation/hw1_b1/runs/`) và **chưa có đường dẫn Drive**.
- Mọi phép đo dùng PPK2 ở 3.30 V, radio tắt, không gắn điện cực lên người.

- **B-1** (`B1_noise_summary.csv`, `B1_noise_detail.csv`). Đo 60 s × 3 lần, ngắn mạch ngoài (chập LA + RA + RL) và ngắn mạch nội, CPU 240 MHz, máy tính chạy pin. Số dưới đây ở gain 6, đơn vị µV rms:

  | | 500 SPS | 1000 SPS | 2000 SPS |
  |---|---|---|---|
  | Toàn băng, ngắn mạch ngoài | 1.006 | 1.385 | 3.150 (từng lần: 2.54 / 4.36 / 2.55) |
  | Toàn băng, ngắn mạch nội | 0.911 | 1.289 | 2.190 |
  | Trong dải, ngắn mạch ngoài (**mô phỏng dùng**) | 0.865 | 1.255 | 1.522 |
  | Trong dải, ngắn mạch nội | 0.832 | 1.217 | 1.473 |
  | Datasheet (toàn băng) | 0.9 | 1.3 | 2.2 |

  - Ngắn mạch nội khớp datasheet trong ±2%, nên bàn đo đạt mốc kiểm.
  - Không lần đo nào bị loại; lần 2 ở 2000 SPS xem §3 bước 4.
- **B-2** (`docs/B2_AFE_Current_Report.md` trên `moi_dev`). PPK2 cấp vào VCC của board, đo 3 lần × 30 s. Dòng của cả board ADS1292R:
  - power-down 4.9315 mA, standby 5.0103 mA;
  - đang chuyển đổi (3B): 5.1586 / 5.2083 / 5.3042 mA ở 500 / 1000 / 2000 SPS.

  **File `data/bench_hw1/B2_afe_current.csv` mà báo cáo trích chưa có trong repo.** File không bị `.gitignore` chặn, chỉ chưa được thêm vào. Số ở đây chép từ báo cáo; phải thay bằng file trước khi chạy mô hình năng lượng.
- **B-3** (`B3_wake.csv`, `B3_wake_summary.csv`). Tín hiệu thử nội một chiều, RLD tắt trong lúc standby, đo 20 lần.
  - T_wake trung vị như §3 bước 6.
  - Q_wake vượt dòng nghỉ: standby 0.25–0.94 µC, power-down 17.7–29.0 µC.
  - Power-down hồi phục cùng một kiểu ở cả ba tốc độ: đường trung bình chạm biên ±2% ở 57–59 ms.
  - **Limitations:** trên người, mạch RLD phải ổn định lại qua trở kháng điện cực, nên T_wake thật có thể dài hơn số đo trên bàn.
- **B-4** (`B4_mcu_current.csv`). ESP32-S3 được cấp nguồn riêng, đo 3 lần × 30 s.
  - **CPU 80 MHz** theo quy tắc ở dưới.
  - Đang thu: 28.366 / 30.652 / 32.552 mA ở 500 / 1000 / 2000 SPS.
  - Ngủ có thức đọc FIFO của IMU mỗi T_fifo = 0.5 s: 6.011 mA.
- **B-6** (`B6_imu_current.csv`).
  - Module GY-BMI160 đo được 9.233 mA, vì đèn LED nguồn hỏng và rò khoảng 8.3 mA.
  - Mô hình pin dùng số datasheet **0.9 mA** (gyro 100 Hz), gắn nhãn "datasheet", và báo độ nhạy trong khoảng 0–1.8 mA.
  - FIFO đã chạy thật trên module: B6TEST 10/10, SLEEPTEST 5/5.
- **B-5:** chưa đo. Đây là phép đo tuỳ chọn; đã có script.

**Cổng điện 5% (§5): tính 11/12, đã biết trước khi khoá.** Lấy B-2 cộng B-4, ở M = 1 và 80 MHz:

| | Cả board | Đã trừ dòng nền power-down |
|---|---|---|
| 2000 SPS | 37.856 mA | 32.925 mA |
| 1000 SPS | 35.860 mA (giảm **5.27%**) | 30.929 mA (giảm **6.06%**) |
| 500 SPS | 33.525 mA (giảm **11.44%**) | 28.593 mA (giảm **13.16%**) |

- Cả hai lớp đều đạt ở 1000 và 500 SPS. Nếu cộng IMU 0.9 mA vào cả hai phía (cách tính trong báo cáo của Bình), mức giảm là 5.15% và 11.18% ở lớp board, vẫn đạt. Vì vậy §5 không cần nói rõ lớp nào.
- Ở 1000 SPS, lớp board, phần vượt ngưỡng là 0.10 mA, cỡ 1.5 lần sai số chuẩn của hiệu hai số đo B-4. Quy tắc chấm trên giá trị trung bình nên vẫn đạt, nhưng bài phải báo khoảng dư này.
- Hệ quả: f\* chỉ còn phụ thuộc vào H-ACQ-DR. Dự đoán ở §7 ("giảm dưới 5%, nên f\* = 2000") sai, và được chấm ở §11.
- Các số trên là tính tay từ báo cáo B-2 và `B4_mcu_current.csv`. `preprocessing/hw1_energy_model.py` (§10) sẽ tính lại khi `B2_afe_current.csv` vào repo.

**Quy tắc chọn trước (chỉ theo số đo trên bàn, không theo mô phỏng):**
- **Tần số CPU:** thấp nhất trong {80, 160, 240} MHz mà ở 2000 SPS không mất mẫu nào trong 10 phút (kiểm bằng bộ đếm mẫu). Dùng tần số này cho mọi cấu hình.
  - Kết quả (Bình, 9/12): **80 MHz đạt**. DROPTEST 600 s ở 2000 SPS cho 1 200 000 mẫu, không mất mẫu nào.
- **Chế độ nghỉ của AFE:** chọn giữa standby và power-down theo năng lượng nhỏ hơn trên mỗi rep bị bỏ:

  ```
  I_nghỉ · T_rep + Q_wake
  ```

  tính ở T_rep trung vị của từng dataset (WSD 3.01 s, Zenodo 2.87 s).

  **Sửa 11/12.** Sửa sau khi có B-2 và B-3, trước khi khoá, và trước khi chạy cấu hình suy giảm nào.
  - **Áp đúng công thức trên:** dùng I_nghỉ từ B-2, Q_wake vượt dòng nghỉ từ B-3, và T_rep = 3.01 s. Power-down tốn ít hơn standby 0.21–0.22 mC mỗi rep bị bỏ (khoảng 1.4%), ở cả ba tốc độ. **Theo quy tắc, power-down thắng.**
  - **Lập luận MCU không đổi kết quả.** Báo cáo của Bình chọn standby với lý do MCU phải thức chờ 60–100 ms khi đánh thức từ power-down. Lập luận này không đổi kết quả trên, vì mô hình năng lượng ở dưới đã tính trọn rep được đánh thức là "bật", kể cả dòng MCU. Mô phỏng cũng đánh thức đúng lúc rep bắt đầu, nên thời gian chờ nằm trong rep đó và đã được tính.
  - **Vì sao quy tắc chưa đủ.** Quy tắc được viết khi còn tin T_wake của hai chế độ đều khoảng 10 ms (datasheet), nên năng lượng là thứ duy nhất phân biệt chúng. B-3 cho thấy power-down làm mất đầu mỗi rep được đánh thức lâu gấp 6–25 lần (59–70 ms so với 2.8–10.3 ms). Trong khi đó, phần điện tiết kiệm chỉ làm dòng trung bình toàn hệ đổi dưới 0.5% (lớn nhất 0.38%, ở Zenodo, M = 4, lớp chip). Quy tắc không tính tới cái giá mất dữ liệu này.
  - **Quyết định (trưởng nhóm, 11/12): standby là chế độ nghỉ chính.** Đây là **đổi quy tắc**, không phải kết quả của quy tắc.
  - Power-down được chạy làm dòng phụ ở M = 2 và M = 4 (§3), và cả hai chế độ được báo ở RQ2. Vì vậy lựa chọn này không che kết quả nào.
  - Chế độ nghỉ không ảnh hưởng H-ACQ-DR và f\* (§5).

**Mô hình năng lượng, báo hai lớp:**

```
Lớp AFE:   I_AFE,tb = d_on · I_AFE,bật + (1 − d_on) · I_AFE,nghỉ + n_wake · Q_wake,AFE / T_set
Toàn hệ:   I_sys,tb = d_on · (I_AFE,bật + I_MCU,bật(f_DR)) + (1 − d_on) · (I_AFE,nghỉ + I_MCU,ngủ+FIFO)
                      + n_wake · Q_wake / T_set + I_IMU
Giờ pin = 500 mAh / I_sys,tb
```

- d_on và n_wake tính theo N trung vị của từng dataset (WSD 19, Zenodo 55), theo quy ước B.
  - Kết quả (11/12): WSD có d_on = 0.579 ở M = 2 và 0.368 ở M = 4; Zenodo có 0.527 và 0.291.
  - Bảng 5b trong báo cáo của Bình dùng 0.59 và 0.39 cho WSD. Đó là trung vị d_on qua các chuỗi (§6e), không phải d_on ở N trung vị. Mô hình dùng số theo dòng trên.
- Q_wake là điện tích vượt dòng nghỉ trong cửa sổ đánh thức (B-3, cột `q_wake_above_rest_mean_uc`), lấy theo chế độ nghỉ của từng dòng.
  - Cửa sổ này nằm trong rep được đánh thức, vốn đã tính là "bật", nên phần này hơi thừa.
  - Phần thừa nhỏ: lớn nhất 29 µC, chưa tới 0.03% điện tích của một rep.
- Báo kèm giới hạn khi N → ∞.
- Số của cả board và số đã trừ dòng nền được báo riêng.

---

## §10. ARTIFACT VÀ ĐÓNG BĂNG

- Không đổi file nào trong `data/processed/`.
- File mới:
  - `data/results/hw1_acq_chains.csv`: mỗi chuỗi × cấu hình × chỉ số, gồm s, SE, ρ, n_on, cờ gán s = 0.
  - `data/results/hw1_acq_summary.csv`: R_slope, E_rel, Δρ_dir kèm CI, và trạng thái tương đương.
  - `data/results/hw1_acq_theory.csv`: đường lý thuyết.
  - `data/bench_hw1/*.csv`: số đo trên bàn.
  - `preprocessing/hw1_energy_model.py` → `data/results/hw1_energy.csv` (thêm 11/12; chưa viết, chờ `B2_afe_current.csv`). File này chứa cổng điện 5%, so sánh chế độ nghỉ, và dòng trung bình cùng giờ pin theo f_DR × M, cho hai lớp (cả board và đã trừ nền) và hai chế độ nghỉ.
- Script dừng nếu file kết quả đã tồn tại. Chế độ chạy đầy đủ còn dừng nếu dòng TRẠNG THÁI của note chưa là KHOÁ.
- Định dạng file đo bàn mà script đọc (sửa 11/12):
  - `data/bench_hw1/B1_noise_summary.csv`, các cột `mode, fdr_sps, gain, n_repeats, bp_band_hz, rms_bandpass_mean_uv`.
    - Script lấy các hàng `mode = ext` và `gain = 6`.
    - Script kiểm `n_repeats = 3`, và kiểm `bp_band_hz` trùng dải của §3 bước 7.
    - Script đặt σ_sim = `rms_bandpass_mean_uv` / g(f_DR) (§3 bước 4).
    - Bản nháp 4/12 đọc `B1_noise.csv` (σ toàn băng); file đó vẫn giữ trong repo nhưng script không dùng.
  - `data/bench_hw1/B3_wake.csv`, các cột `fdr_sps, rest_mode, t_wake_ms` (trung vị 20 lần). Script dùng cả `standby` (dòng chính) và `power-down` (dòng phụ); bỏ tham số `--rest-mode`.
  - Lệnh chạy đầy đủ: `python preprocessing/hw1_acq_sim.py --noise-csv data/bench_hw1/B1_noise_summary.csv --twake-csv data/bench_hw1/B3_wake.csv`.
- Nếu phải sửa bộ trích đặc trưng để nhận fs, ghi rõ commit, và kết quả kiểm bit-identical trên golden vectors ở fs gốc. (4/12: không phải sửa, xem §3 bước 7.)

**Đã chốt (4/12):**
- f_MOD = 128 kHz và công thức Sinc3 (§3 bước 2).
- T_IIR = 112.0 / 52.0 / 50.5 ms (§3 bước 6).
- C_FILTER = 47 nF theo file thiết kế board v4; giữ §3 bước 1b.
- Có module IMU: GY-BMI160. Firmware còn phải bật FIFO (§9, B-6).

**Còn mở, phải chốt trước CN 6/12** (tình trạng 4/12; cập nhật ở mục ngay sau):
- σ cho §3 bước 4 lấy từ ngắn mạch nội hay ngoài. Đây là quyết định của nhóm. Agent đề xuất ngắn mạch ngoài, vì nó gồm PCB, jack và cáp như chuỗi thu thật, và nghiêng về phía thận trọng.
- T_fifo.
- Nhóm duyệt bảng dự đoán ở §7.

**Đã chốt (11/12):**
- σ tính theo nhiễu trong dải khi ngắn mạch ngoài: 0.929 / 1.355 / 2.317 µV (§3 bước 4). Giữ cả 3 lần đo của B-1.
- Standby là chế độ nghỉ chính, power-down là dòng phụ ở M = 2 và M = 4 (§9, đổi quy tắc).
- CPU 80 MHz (§9). I_IMU = 0.9 mA, theo datasheet (B-6).
- Cổng điện 5% đạt ở 1000 và 500 SPS (§9).
- T_fifo = 0.5 s, đúng giá trị B-4 đã đo.
- Dự đoán cho dòng phụ power-down: dòng cuối bảng §7.

**Còn mở, phải chốt trước khi khoá:**
- Nhóm duyệt bảng dự đoán ở §7, trừ hai dòng về dòng toàn hệ (xem ghi chú dưới bảng). **Đã duyệt 11/12** (§7).

**Việc còn treo, không chặn việc khoá** (không đụng tới mô phỏng):
- Moi đưa `data/bench_hw1/B2_afe_current.csv` vào repo. Sau đó mới viết `hw1_energy_model.py`.
- Ghi đường dẫn Drive của file thô B-1 đến B-6 vào biên bản đo.

---

## §11. KẾT QUẢ (chỉ nối thêm sau khi khoá)

### §11.1 Lần chạy

- **Thời điểm:** 2026-12-11, sau commit khoá `1b8fcfb`.
- **Lệnh:** `python preprocessing/hw1_acq_sim.py --noise-csv data/bench_hw1/B1_noise_summary.csv --twake-csv data/bench_hw1/B3_wake.csv`. Phần chạy chuỗi mất 818 s.
- **Kiểm tra:** mọi phép kiểm (a)–(f) đạt. Đặc trưng chế độ v2b khớp v2b trên cả 141 set, lệch tương đối lớn nhất 9.9e-13.
- **ASSERT §2 khớp:** Zenodo 13 người / 141 chuỗi / 10 741 rep; WSD 34 / 1 090 / 22 317.
- Không chuỗi nào bị gán s = 0 (`frac_s0` = 0 ở mọi ô). Không rep nào bị mất do đánh thức (`n_lost` = 0 ở mọi cấu hình).
- **File kết quả:** `data/results/hw1_acq_chains.csv`, `hw1_acq_summary.csv`, `hw1_acq_theory.csv`.
- **Ghi chú về cột `equiv_state`:** trong `hw1_acq_summary.csv`, cột này có giá trị ở cả các hàng `500_M1`, và log in "KHÁC" cạnh các ô 500 SPS. Đó là hàm tính trạng thái chạy máy móc cho mọi hàng M = 1. Theo §5, DR500 không có phán quyết vì DR1000 không đạt.

### §11.2 RQ1, họ H-ACQ-DR

R_slope so với (2000, M = 1), kèm CI 95% bootstrap theo người:

| | WSD 1000 | Zenodo 1000 | WSD 500 (chỉ ước lượng) | Zenodo 500 (chỉ ước lượng) |
|---|---|---|---|---|
| MDF | 0.923 [0.916, 0.929] | 0.943 [0.931, 0.954] | 0.719 [0.700, 0.738] | 0.783 [0.752, 0.814] |
| MNF | 0.933 [0.926, 0.939] | 0.958 [0.946, 0.973] | 0.734 [0.713, 0.753] | 0.804 [0.764, 0.843] |
| ZC | 0.920 [0.905, 0.935] | **0.860 [0.829, 0.886]** | 0.715 [0.685, 0.745] | 0.743 [0.696, 0.788] |
| SSC | 0.960 [0.934, 0.986] | **0.654 [0.584, 0.720]** | 0.765 [0.701, 0.829] | 0.613 [0.538, 0.684] |
| RMS | 1.016 [1.013, 1.019] | 1.009 [1.001, 1.016] | 1.053 [1.041, 1.066] | 1.034 [1.002, 1.064] |

- **DR1000: KHÔNG ĐẠT.** 8/10 ô TƯƠNG ĐƯƠNG. Hai ô **KHÁC**, đều là Zenodo: ZC và SSC. Không ô nào INCONCLUSIVE.
- **DR500: không kiểm** (§5). Ước lượng và CI báo ở bảng trên, không gắn phán quyết.
- **f\* = 2000 SPS** (§5): không có tốc độ thấp hơn nào đạt H-ACQ-DR. Cổng điện đạt ở 1000 và 500 SPS (§9), nhưng không còn tác dụng.
- **R_slope cạnh Δρ_dir ở DR1000** (quyết định trưởng nhóm 11/12: đặt cạnh nhau, không rút kết luận chung):

  | DR1000 | WSD: R / Δρ_dir | Zenodo: R / Δρ_dir |
  |---|---|---|
  | MDF | 0.923 / −0.017 | 0.943 / −0.008 |
  | MNF | 0.933 / −0.009 | 0.958 / +0.004 |
  | ZC | 0.920 / −0.005 | 0.860 / −0.019 |
  | SSC | 0.960 / −0.007 | 0.654 / −0.043 |
- **Lệch MDF theo Hz** (\|cấu hình − tham chiếu\| qua rep, trung vị [IQR]):
  - 1000 SPS: WSD 1.32 [0.63, 2.52], Zenodo 1.60 [0.70, 3.04].
  - 500 SPS: WSD 5.04 [2.85, 8.54], Zenodo 6.46 [3.36, 11.25].
  - MNF lớn hơn khoảng 2 lần (xem `hw1_acq_summary.csv`).
- **Chỉ số phụ** (chỉ báo cáo), R_slope ở 1000 / 500 SPS:
  - FL1: WSD 0.906 / 0.670; Zenodo 0.937 / 0.749.
  - FInsm5: WSD 0.981 / 0.898; Zenodo 0.982 / 0.865.

### §11.3 Tham chiếu so với tín hiệu gốc (§3 bước 8, chỉ báo cáo)

R_slope của (2000, M = 1) so với tín hiệu gốc ở fs gốc:

| | MDF | MNF | ZC | SSC | RMS |
|---|---|---|---|---|---|
| WSD | 0.966 | 0.967 | 0.999 | 1.039 | 1.003 |
| Zenodo | 0.964 | 0.972 | **0.842 [0.766, 0.911]** | 1.040 | 1.005 |

Ngay ở 2000 SPS, chuỗi thu đã nén độ dốc ZC của Zenodo 16% so với tín hiệu gốc.

### §11.4 RQ2 ở f\* = 2000 SPS (mô tả, không phán quyết)

R_slope [CI] và E_rel, kèm mức E_rel lý thuyết chỉ do lấy mẫu con (trong ngoặc). Nghỉ standby (dòng chính):

| | M = 2: R | M = 2: E_rel | M = 4: R | M = 4: E_rel | SE_rel |
|---|---|---|---|---|---|
| WSD MDF | 1.023 [1.011, 1.034] | 0.129 (0.118) | 1.020 [0.999, 1.039] | 0.211 (0.193) | 0.209 |
| WSD MNF | 1.017 [1.006, 1.028] | 0.099 (0.087) | 1.024 [1.005, 1.044] | 0.163 (0.143) | 0.154 |
| WSD ZC | 1.020 [1.007, 1.033] | 0.112 (0.102) | 1.037 [1.014, 1.058] | 0.187 (0.168) | 0.180 |
| WSD SSC | 1.014 [1.004, 1.024] | 0.125 (0.112) | 1.018 [0.999, 1.037] | 0.216 (0.183) | 0.196 |
| WSD RMS | 1.002 [0.988, 1.015] | 0.134 (0.125) | 1.004 [0.983, 1.024] | 0.234 (0.203) | 0.219 |
| Zenodo MDF | 1.030 [0.989, 1.076] | 0.152 (0.130) | 1.050 [0.990, 1.111] | 0.224 (0.208) | 0.196 |
| Zenodo MNF | 1.012 [0.988, 1.036] | 0.135 (0.111) | 1.036 [0.979, 1.091] | 0.218 (0.178) | 0.168 |
| Zenodo ZC | 1.040 [1.007, 1.070] | 0.146 (0.125) | 1.080 [1.029, 1.122] | 0.223 (0.199) | 0.187 |
| Zenodo SSC | 1.031 [0.993, 1.068] | 0.153 (0.126) | 1.092 [1.020, 1.157] | 0.238 (0.202) | 0.191 |
| Zenodo RMS | 1.062 [1.001, 1.124] | 0.268 (0.240) | 1.109 [0.987, 1.241] | 0.472 (0.384) | 0.362 |

- E_rel đo được cao hơn mức lý thuyết 1.08–1.23 lần ở cả 20 ô.
- R_slope lớn hơn 1 ở cả 20 ô. Cơ chế của hiện tượng này không được khai trước, nên không diễn giải ở đây.
- **Dòng phụ power-down:** R_slope khác standby tối đa 0.024 (Zenodo SSC, M = 2). E_rel của power-down cao hơn ở 18/20 ô, nhiều nhất +0.014.
- Mức E_rel lý thuyết do script tính lại trên tham chiếu mô phỏng, lệch tối đa 0.02 so với số ở §7 (vốn tính trên đặc trưng của pipeline cũ).
- Giờ pin cho Bảng 2 chờ `hw1_energy_model.py` (§10).

### §11.5 Chấm dự đoán §7

Chấm cả 14 dòng ở bảng §7, kể cả hai dòng E_rel lý thuyết (là số tính được, không phải phán đoán) và dòng power-down thêm ngày 11/12.

| Dự đoán | Kết quả | Chấm |
|---|---|---|
| Tham chiếu so với gốc: 0.97–1.01 cho mọi chỉ số | 4/10 ô chính trong khoảng. MDF và MNF thấp hơn một chút (0.964–0.972), Zenodo ZC thấp xa (0.842), SSC trên khoảng (1.04) | **Sai** |
| DR1000, MDF/MNF/ZC/SSC: 0.88–0.99, nghiêng về dưới 1 | 8/8 ô dưới 1; 6/8 trong khoảng; Zenodo ZC 0.860 và SSC 0.654 thấp hơn khoảng | Đúng một phần (đúng chiều; đánh giá thấp méo ở ZC/SSC trên Zenodo) |
| DR1000, RMS: 0.95–1.10 | 1.016 và 1.009 | Đúng |
| DR1000, phán quyết họ: INCONCLUSIVE hoặc trượt ít nhất một ô (do chỉ 13 người, biên hẹp) | Trượt ở 2 ô KHÁC, CI hẹp; không ô nào INCONCLUSIVE | Đúng kết quả, sai cơ chế |
| DR500, MDF/MNF: 0.60–0.85, nằm hẳn ngoài khoảng | 0.719–0.804, CI cả 4 ô nằm hẳn dưới 0.90 | Đúng |
| DR500, RMS > 1.0 | 1.053 và 1.034 | Đúng |
| \|Δρ_dir\| < 0.05 ở DR1000 và DR500, các chỉ số phổ | DR1000: 8/8 ô đạt. DR500: Zenodo 4/4 đạt; WSD 0/4 (−0.067 đến −0.100) | Sai một phần |
| Dòng toàn hệ 2000 → 1000 → 500 ở M = 1: giảm dưới 5% | Giảm 5.27% / 6.06% và 11.44% / 13.16% (§9) | **Sai** |
| E_rel lý thuyết, M = 2 và M = 4 | Script tính lại, lệch tối đa 0.02 | Số tính được, không chấm |
| E_rel đo thật gấp 1.1–1.5 lần lý thuyết | 20/20 ô cao hơn lý thuyết; 15/20 trong khoảng, 5 ô ở 1.075–1.093 | Đúng chiều; độ lớn nhỏ hơn dự đoán ở 5 ô |
| R_slope ở M = 2, 4 với standby: 0.95–1.05 | 16/20 ô; 4 ô Zenodo nằm ngoài (1.06–1.11), đều lớn hơn 1 | Đúng một phần |
| Dòng toàn hệ ở M = 2, 4: giảm 25–50%, ít hơn 1 − d_on | Số tạm, B-2 lấy từ báo cáo. Lớp board: 29.2 / 43.7 / 32.7 / 49.1%, đạt 4/4. Lớp chip: 33.4 / 50.1 / 37.5 / 56.3%, đạt 2/4. Cả 8 số đều nhỏ hơn 1 − d_on | Dòng không nói lớp nào; chấm chính thức khi có `hw1_energy_model.py` |
| Power-down lệch xa 1 hơn standby ở ít nhất 11/20 ô | 9/20 | **Sai** |

Kiểu sai lặp lại: hai lần đánh giá thấp méo của chuỗi thu với ZC và SSC trên Zenodo (dòng tham chiếu so với gốc và dòng DR1000), và đánh giá quá cao ảnh hưởng của thời gian cắt đầu rep (dòng power-down và cận dưới 1.1 của dòng E_rel).

### §11.6 Cách đọc theo §8, và các chỗ note không phủ

- **DR1000 trượt**, nên f\* = 2000, không kiểm DR500, và vẫn báo ước lượng của 500 SPS.
  - Phát biểu cho họ: *"ở 1000 SPS, độ dốc xu hướng mỏi không được chứng minh là giữ nguyên trong biên ±10% cho cả 5 chỉ số trên cả 2 dataset"*.
  - Theo từng ô: 8 ô tương đương trong ±10%. Ở Zenodo, độ dốc ZC và SSC khác tham chiếu, CI nằm hẳn ngoài biên ±10%.
  - Không viết "1000 SPS làm hỏng chỉ số mỏi" như một nhận định chung.
- **Không dùng tên "Sinc3 trap"** (quyết định trưởng nhóm 11/12). Note không phủ tình huống này: §8 chỉ cho dùng tên đó khi có ô KHÁC ở một "chỉ số phổ", nhưng không định nghĩa ZC và SSC có thuộc nhóm đó hay không, và DR500 không có phán quyết. Mặc định khi note không phủ là không cấp phép. Thêm một lý do cơ chế: ngay ở 2000 SPS, ZC của Zenodo đã lệch 16% so với tín hiệu gốc (§11.3), nên méo của ZC và SSC có thể không chỉ do Sinc3.
- **Câu "Spearman không phát hiện được méo này" không dùng.** §8 chỉ gắn câu đó với DR500 KHÁC. Các ô DR1000 được báo R_slope cạnh Δρ_dir (§11.2), không kèm kết luận chung (quyết định trưởng nhóm 11/12).
- **RQ2:** chỉ mô tả. Không viết "M = 2 là đủ" hay "chấp nhận được".
- Không có phát biểu nào về khả năng dự đoán mỏi hay kiệt sức.

### §11.7 Chẩn đoán lọc lý tưởng ở 1000 SPS: khai trước khi chạy

> **CHẨN ĐOÁN LỌC LÝ TƯỞNG — TRẠNG THÁI KHAI TRƯỚC: DUYỆT 2026-12-11.**
> - Viết 11/12, sau khi đã thấy §11.2–§11.6 và trước khi chạy chẩn đoán. Trưởng nhóm duyệt nguyên văn dự đoán và quy tắc đọc ngày 11/12, không sửa dòng nào.
> - Phép đo này nằm ngoài phần khai trước của §1–§10. Trưởng nhóm cho chạy ngày 11/12.
> - Script chỉ chạy đủ khi dòng trên ghi "DUYỆT".

- **Câu hỏi.** Ở 1000 SPS, phần độ dốc bị lệch so với 2000 SPS đến từ đáp ứng của Sinc3 (−3 dB ở 262 Hz, −9.34 dB ở 450 Hz, chồng phổ trên 500 Hz), hay từ chính việc lấy mẫu ở 1000 SPS? ZC và SSC là phép đếm giữa các mẫu liền nhau, nên có thể phụ thuộc vào tốc độ lấy mẫu.
- **Thiết kế: một cấu hình `1000_ideal`.**
  - Thay Sinc3 bằng FIR pha tuyến tính 1023 tap: phẳng trong ±0.0002 dB ở 20–450 Hz; ≤ −32 dB từ 500 Hz; ≤ −88 dB từ 520 Hz.
  - Mọi bước khác giữ nguyên như (1000, M = 1): lọc RC, hạ mẫu, σ = 1.355 µV với **cùng một chuỗi nhiễu** (cùng seed), lượng tử, lọc bước 7, trích đặc trưng.
  - Tham chiếu và (1000, M = 1) được tính lại; script kiểm chúng trùng bit với `hw1_acq_chains.csv`. Bản smoke đã đạt kiểm này.
  - Script: `preprocessing/hw1_acq_diag_ideal.py`. Kết quả: `data/results/hw1_acq_diag_ideal_{chains,summary,decomp}.csv`.
  - Bootstrap 10 000 lần theo người, seed 42.
- **Thước đo.**
  - R_ideal = R_slope của `1000_ideal` so với (2000, M = 1), kèm CI. Mẫu số E_p\|s_ref\| đã biết từ bản chạy chính; chỉ tử số là mới.
  - Phần hụt được hồi phục: f = (R_ideal − R_sinc3) / (1 − R_sinc3). Chỉ tính f ở ô có \|1 − R_sinc3\| ≥ 0.03, tức 8 ô MDF, MNF, ZC, SSC × 2 dataset; RMS không tính f.
- **Quy tắc đọc.** f ≥ 2/3: "chủ yếu do Sinc3". f ≤ 1/3: "chủ yếu không do Sinc3". Ở giữa: "cả hai". Không gắn trạng thái tương đương.
- **Phạm vi cấp phép.**
  - Phép đo này không đổi phán quyết DR1000, không đổi f\*, và không mở lại tên bài.
  - ADS1292R không có tuỳ chọn lọc nào như vậy, nên kết quả không phải khuyến nghị thiết kế.
  - Kết quả vào bài (một đoạn hoặc một bảng nhỏ ở Discussion) bất kể ra chiều nào.
- **Điều khoản dừng.** Chỉ chạy một cấu hình này. Không chạy thêm biến thể nào (500 SPS lý tưởng, bậc lọc khác, M khác), dù kết quả ra sao.
- **Dự đoán** (agent đề xuất, trưởng nhóm duyệt 11/12):

| Ô | Dự đoán | Độ tin | Cơ chế |
|---|---|---|---|
| MDF, MNF × 2 dataset (4 ô) | f ≥ 2/3, "chủ yếu do Sinc3" | trung bình | Lọc lý tưởng phẳng tới 450 Hz và không chồng phổ, nên phổ trong 20–450 Hz ở 1000 SPS gần như trùng 2000 SPS |
| RMS × 2 dataset | R_ideal trong [0.98, 1.02] | trung bình | Phần RMS lệch hiện tại (1.009–1.016) đến từ việc Sinc3 làm sụt 262–450 Hz |
| Zenodo SSC | f ≤ 1/3, "chủ yếu không do Sinc3"; R_ideal ≤ 0.80 | thấp | Ở 1000 SPS, với nội dung tới 450 Hz, gần như mẫu nào cũng đổi dấu độ dốc, nên số đếm bão hoà và kém nhạy với dịch phổ. Bỏ Sinc3 giữ lại nhiều tần cao hơn, nên bão hoà không giảm. Ủng hộ: ở 2000 SPS, SSC không bị nén so với tín hiệu gốc (1.04, §11.3) |
| Zenodo ZC | 1/3 < f < 2/3, "cả hai" | thấp | ZC nhạy với phần sụt gần 450 Hz (ở 2000 SPS đã lệch 16% so với gốc, §11.3), và cũng bỏ sót khi hai lần qua 0 nằm trong cùng 1 ms |
| WSD ZC, SSC | f ≥ 2/3, "chủ yếu do Sinc3" | thấp | WSD ít nội dung tần cao: ở 1000 SPS với Sinc3, SSC chỉ lệch tới 0.96, so với 0.65 ở Zenodo. Vì vậy số đếm ít bão hoà, và phần hụt còn lại chủ yếu do Sinc3 |

### §11.8 Chẩn đoán lọc lý tưởng: kết quả

- **Lần chạy:** 2026-12-11, sau commit `b5ac48c` (commit đó chứa §11.7 đã duyệt và script). Lệnh: `python preprocessing/hw1_acq_diag_ideal.py --noise-csv data/bench_hw1/B1_noise_summary.csv --twake-csv data/bench_hw1/B3_wake.csv`. Phần chạy chuỗi mất 401 s.
- **Kiểm tra:**
  - FIR lý tưởng lệch ≤ 0.0002 dB trong 20–450 Hz; ≤ −31.9 dB từ 500 Hz; ≤ −88.7 dB từ 520 Hz.
  - 2000_M1 và 1000_M1 tính lại trùng bit với `hw1_acq_chains.csv` (17 234 hàng × s, SE, ρ).
  - R_slope và CI của 1000_M1 trong file chẩn đoán trùng hẳn `hw1_acq_summary.csv`, vì bootstrap cùng seed.
  - `frac_s0` = 0 ở mọi ô của `1000_ideal`.
- **Đính chính câu chữ ở §11.7:** §11.7 ghi "≤ −32 dB từ 500 Hz"; số đúng là ≤ −31.9 dB (làm tròn sai chiều). Thiết kế không đổi, và từ 520 Hz vẫn ≤ −88.7 dB như đã ghi.
- **Cột `equiv_state`** trong `hw1_acq_diag_ideal_summary.csv` có giá trị ở hàng `1000_ideal` vì hàm tính chạy máy móc. Theo §11.7, không gắn trạng thái tương đương nào; cột này không được dùng.
- **File kết quả:** `data/results/hw1_acq_diag_ideal_chains.csv`, `hw1_acq_diag_ideal_summary.csv`, `hw1_acq_diag_ideal_decomp.csv`.

R_slope so với (2000, M = 1); f = (R_ideal − R_sinc3) / (1 − R_sinc3). Cột Δρ_dir của `1000_ideal` chỉ báo cáo, không khai trước và không đọc.

| Ô | R_sinc3 (§11.2) | R_ideal [CI 95%] | f | Đọc theo §11.7 | Δρ_dir `1000_ideal` |
|---|---|---|---|---|---|
| WSD MDF | 0.923 | 1.026 [1.022, 1.030] | +1.34 | chủ yếu do Sinc3 | +0.001 |
| WSD MNF | 0.933 | 1.027 [1.024, 1.031] | +1.41 | chủ yếu do Sinc3 | −0.001 |
| WSD ZC | 0.920 | 0.987 [0.980, 0.995] | +0.84 | chủ yếu do Sinc3 | −0.002 |
| WSD SSC | 0.960 | 0.929 [0.905, 0.953] | −0.76 | chủ yếu không do Sinc3 | −0.010 |
| WSD RMS | 1.016 | 0.995 [0.994, 0.996] | không tính | — | −0.002 |
| Zenodo MDF | 0.943 | 1.022 [1.015, 1.029] | +1.39 | chủ yếu do Sinc3 | +0.005 |
| Zenodo MNF | 0.958 | 1.010 [1.002, 1.018] | +1.25 | chủ yếu do Sinc3 | −0.005 |
| Zenodo ZC | 0.860 | 0.922 [0.884, 0.957] | +0.44 | cả hai | −0.006 |
| Zenodo SSC | 0.654 | 0.585 [0.504, 0.659] | −0.20 | chủ yếu không do Sinc3 | −0.068 |
| Zenodo RMS | 1.009 | 0.996 [0.993, 0.999] | không tính | — | −0.002 |

**Mô tả, không diễn giải cơ chế:**
- **MDF, MNF (4 ô): f > 1.** Với lọc lý tưởng, độ dốc ở 1000 SPS lớn hơn tham chiếu 1–3% (R_ideal 1.010–1.027, CI cả 4 ô nằm trên 1).
  - §11.7 không lường trước f > 1. Theo đúng chữ của quy tắc (f ≥ 2/3), cả 4 ô đọc là "chủ yếu do Sinc3"; giữ cách đọc đó, không thêm nhãn hậu nghiệm.
  - Đặt cạnh để đối chiếu, không kiểm cơ chế: tham chiếu 2000 SPS tự nó không phẳng tới 450 Hz (§3: Sinc3 −2.21 dB, RC −1.10 dB ở 450 Hz), và §11.3 đo được R của tham chiếu so với tín hiệu gốc là 0.964–0.972 cho MDF và MNF.
- **SSC (2 ô): f < 0 ở cả hai dataset.** Lọc lý tưởng làm độ dốc SSC lệch xa 1 hơn Sinc3: WSD 0.960 → 0.929, Zenodo 0.654 → 0.585.
- **ZC:** WSD gần như về 1 (0.987). Zenodo hồi phục khoảng một nửa (0.860 → 0.922), CI vẫn nằm hẳn dưới 1.
- **RMS:** cả hai dataset về 0.995–0.996.

**Chấm dự đoán §11.7** (5 dòng, 10 ô):

| Dự đoán | Kết quả | Chấm |
|---|---|---|
| MDF, MNF × 2 dataset: f ≥ 2/3 | f = 1.25–1.41 | Đúng (4/4). Không dự đoán f > 1 |
| RMS × 2 dataset: R_ideal trong [0.98, 1.02] | 0.995 và 0.996 | Đúng (2/2) |
| Zenodo SSC: f ≤ 1/3 và R_ideal ≤ 0.80 | f = −0.20; R_ideal = 0.585 | Đúng |
| Zenodo ZC: 1/3 < f < 2/3 | f = 0.44 | Đúng |
| WSD ZC, SSC: f ≥ 2/3 | ZC f = 0.84; SSC f = −0.76 | Đúng một phần (1/2): sai ở WSD SSC |

- Tổng: 9/10 ô đúng. Ô sai duy nhất là WSD SSC. Dự đoán cho rằng WSD ít bão hoà nên SSC sẽ hồi phục, nhưng SSC lại lệch xa 1 hơn, cùng chiều với Zenodo SSC.
- Hai dự đoán độ tin "thấp" (Zenodo SSC, Zenodo ZC) đều đúng; dự đoán sai cũng nằm trong nhóm độ tin "thấp".

**Phạm vi (giữ đúng §11.7):**
- Không đổi phán quyết DR1000 (KHÔNG ĐẠT), không đổi f\* = 2000 SPS, không mở lại tên bài.
- ADS1292R không có tuỳ chọn lọc như vậy, nên kết quả không phải khuyến nghị thiết kế.
- Kết quả vào bài (một đoạn hoặc một bảng nhỏ ở Discussion), kể cả ô dự đoán sai.
- Điều khoản dừng giữ nguyên: không chạy thêm biến thể nào (500 SPS lý tưởng, lọc lý tưởng ở 2000 SPS, bậc lọc khác, M khác). Vì vậy phần đối chiếu với tham chiếu không phẳng ở trên chỉ là đặt cạnh, không phải kết luận.


### §11.9 Mô hình năng lượng chính thức (`hw1_energy_model.py`) và ghi nhận cập nhật B-1/B-2 (15/12)

- **Nguồn B-2 chính thức (trưởng nhóm chốt ngày 15/12):** `data/bench_hw1/B2_afe_current.csv`, chép nguyên từng byte từ `origin/moi_dev` commit `58604a3` (lượt đo `20261210_175041`, 3 lượt × 30 s, đo bằng script tự động `run_b2_afe_current.py` kiểm `M2_STATE=3B` và `REG_OK=1`).
- **Đối chiếu với số B-2 trong §9:** §9 trước đó chép tay từ báo cáo `docs/B2_AFE_Current_Report.md` (lượt đo `20261208_131602`). Bảng đối chiếu hai lượt đo (mA, toàn board):

  | Trạng thái | Lượt 08/12 (trong §9) | Lượt 10/12 (`B2_afe_current.csv`, chính thức) | Chênh lệch |
  |---|---|---|---|
  | power-down | 4.9315 ± 0.0007 | 4.8975 ± 0.0006 | −0.0340 |
  | standby | 5.0103 ± 0.0006 (Δ 0.0788) | 4.9729 ± 0.0014 (Δ 0.0754) | −0.0374 |
  | active_500 (3B) | 5.1586 ± 0.0021 (Δ 0.2271) | 5.0718 ± 0.0018 (Δ 0.1743) | −0.0868 |
  | active_1000 (3B) | 5.2083 ± 0.0034 (Δ 0.2768) | 5.0873 ± 0.0015 (Δ 0.1898) | −0.1210 |
  | active_2000 (3B) | 5.3042 ± 0.0080 (Δ 0.3727) | 5.1101 ± 0.0019 (Δ 0.2126) | −0.1941 |

  - Dòng nền board (`power-down`) chiếm 95.8% dòng board ở 2000 SPS (`4.8975 / 5.1101 mA`). Phần công suất tăng ở 2000 SPS là 0.702 mW (so với 0.670 mW của datasheet ở trạng thái RLD tắt).
  - Nhắc nhóm đồng bộ lại `docs/B2_AFE_Current_Report.md` trên `moi_dev` theo lượt 10/12 để báo cáo và CSV khớp nhau.
- **Lần chạy mô hình năng lượng:** `python preprocessing/hw1_energy_model.py` (2026-12-15), đọc `B2_afe_current.csv`, `B3_wake_summary.csv`, `B4_mcu_current.csv`, `B6_imu_current.csv` (`I_IMU = 0.900 mA`, `"datasheet"`). Xuất `data/results/hw1_energy.csv` (108 hàng).
- **Cổng điện 5% ở M = 1 (CPU 80 MHz, đúng công thức §5: B-2 + B-4):**

  | f_DR | Lớp Board: B-2 + B-4 (giảm vs 2000) | Lớp Chip: B-2 + B-4 (giảm vs 2000) | Đối chiếu + IMU 0.9 mA (Board / Chip) |
  |---|---|---|---|
  | 2000 SPS | 37.662 mA (mốc) | 32.765 mA (mốc) | 38.562 / 33.665 mA (12.97 / 14.85 h) |
  | 1000 SPS | 35.739 mA (**−5.11%**, ĐẠT; dư +0.040 mA = 0.59×SE) | 30.842 mA (**−5.87%**, ĐẠT; dư +0.285 mA = 4.20×SE) | −4.99% / −5.71% (13.65 / 15.75 h) |
  | 500 SPS | 33.438 mA (**−11.22%**, ĐẠT) | 28.541 mA (**−12.89%**, ĐẠT) | −10.95% / −12.55% (14.56 / 16.98 h) |

  - Cả hai lớp vẫn ĐẠT cổng điện 5% theo công thức §5 ở 1000 và 500 SPS (nhưng f\* vẫn là 2000 SPS vì DR1000 trượt RQ1). Riêng ở 1000 SPS lớp Board, nếu cộng thêm IMU 0.9 mA thì mức giảm còn 4.99% (dưới 5% đúng 0.01 điểm phần trăm), và phần dư theo công thức §5 chỉ bằng 0.59 lần sai số chuẩn — cần báo minh bạch trong bài.
- **So sánh chế độ nghỉ (§9: `I_AFE,nghỉ · T_rep + Q_wake`):**
  - Power-down vẫn tiết kiệm hơn standby 0.198–0.210 mC (1.32–1.40%) mỗi rep bỏ qua trên WSD (3.01 s) và 0.188–0.200 mC (1.31–1.40%) trên Zenodo (2.87 s).
  - Mức tăng giờ pin toàn hệ lớn nhất của power-down so với standby ở 2000 SPS là **+0.35%** (Zenodo, M = 4, lớp Chip), giữ nguyên nhận định "< 0.5%" ở §9.
- **Bảng dòng trung bình và giờ pin LiPo 500 mAh tại f\* = 2000 SPS (nghỉ standby, cộng IMU 0.900 mA `"datasheet"`):**

  | Tập (N trung vị) | M (d_on) | Lớp Board: I_sys (giảm vs M=1) | Pin Board [độ nhạy IMU 0–1.8 mA] | Lớp Chip: I_sys (giảm vs M=1) | Pin Chip [độ nhạy IMU 0–1.8 mA] |
  |---|---|---|---|---|---|
  | Chung | 1 (1.000) | 38.562 mA (mốc) | **12.97 h** [12.67–13.28] | 33.665 mA (mốc) | **14.85 h** [14.47–15.26] |
  | WSD (19) | 2 (0.579) | 27.329 mA (−29.1%) | **18.30 h** [17.71–18.92] | 22.432 mA (−33.4%) | **22.29 h** [21.43–23.22] |
  | WSD (19) | 4 (0.368) | 21.713 mA (−43.7%) | **23.03 h** [22.11–24.02] | 16.815 mA (−50.1%) | **29.74 h** [28.22–31.42] |
  | Zenodo (55) | 2 (0.527) | 25.950 mA (−32.7%) | **19.27 h** [18.62–19.96] | 21.053 mA (−37.5%) | **23.75 h** [22.78–24.81] |
  | Zenodo (55) | 4 (0.291) | 19.645 mA (−49.1%) | **25.45 h** [24.34–26.67] | 14.747 mA (−56.2%) | **33.90 h** [31.95–36.11] |
  | Tiệm cận (∞) | 2 (0.500) | 25.223 mA (−34.6%) | **19.82 h** [19.14–20.56] | 20.325 mA (−39.6%) | **24.60 h** [23.56–25.74] |
  | Tiệm cận (∞) | 4 (0.250) | 18.553 mA (−51.9%) | **26.95 h** [25.70–28.32] | 13.656 mA (−59.4%) | **36.61 h** [34.35–39.20] |

- **Chấm chính thức dòng dự đoán §7 ("Dòng toàn hệ ở M = 2 và M = 4: giảm 25–50%, ít hơn 1 − d_on"):**
  - **Lớp Board:** 4/4 ô trong [25%, 50%] (`29.1% / 43.7% / 32.7% / 49.1%`) và 4/4 nhỏ hơn `1 − d_on` (`42.1% / 63.2% / 47.3% / 70.9%`) → **Đúng**.
  - **Lớp Chip:** 2/4 ô trong [25%, 50%] (`33.4% / 50.1% / 37.5% / 56.2%`, hai ô M = 4 vượt trần 50%) và 4/4 nhỏ hơn `1 − d_on` → **Đúng một phần**.
  - Vì dòng §7 không chỉ định lớp nào, ghi nhận kết quả chấm theo cả hai lớp (giống nhận định tạm ở §11.5; số liệu thay đổi không quá 0.1 điểm phần trăm so với bản 08/12).
- **Ghi nhận cập nhật B-1 trên `moi_dev` (commit `479637c`, 14/12):**
  - Bình đã đo lại lần 2 bất thường ở `ext 2000 SPS gain 6` (`fs_actual = 2001.862 Hz`, hết lệch clock): σ toàn băng giảm từ `3.150 ± 1.048` xuống **`2.443 ± 0.176 µV`** (`1.11×` datasheet), còn nhiễu trong dải `20–450 Hz` chỉ đổi từ `1.5223` xuống **`1.5141 ± 0.0081 µV`** (lệch **`−0.54%`**, tương đương `0.008 µV`).
  - Các file `B1_noise*.csv` trên nhánh `tri` được **giữ nguyên đóng băng** để khớp tuyệt đối với lần chạy mô phỏng đã khoá ngày 11/12 (§11.1, §11.8). Không cần chạy lại mô phỏng vì mức lệch `0.54%` trên nền `1.5 µV` là không đáng kể so với biên độ sEMG `29–88 µV`. Trong Bảng 1 của bài báo, báo số đo lại sạch `2.443 / 1.514 µV` kèm chú thích minh bạch về mốc `1.522 µV` đã dùng trong mô phỏng khoá.
