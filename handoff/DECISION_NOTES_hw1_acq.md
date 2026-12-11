# DECISION NOTE — KÊNH THU sEMG TỐI THIỂU CHO THEO DÕI MỎI (H-ACQ, bài hội nghị HW-1)

| | |
|---|---|
| Ngày viết nháp | 2026-12-02 |
| Hạn khoá | CN 2026-12-06 |
| Nhánh | `tri` |
| Người yêu cầu | trưởng nhóm |
| Người viết | agent |
| Script | `preprocessing/hw1_acq_sim.py` — đã viết 4/12; `--check` và `--smoke` đạt |
| Cập nhật 4/12 (tối) | Đối chiếu với M0, M1, M2 của Moi (nhánh `moi_dev`, commit `f3eae87`, đo 19/11–1/12) và nhánh `sEMG` (`29a5001`). Các chỗ đổi: §1, §3 bước 1b, bước 2 và bước 4, §7 dòng đầu, §9, §10 |

> **TRẠNG THÁI: BẢN NHÁP, CHƯA KHOÁ.**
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
   - Nhiễu Gaussian trắng, seed cố định theo chuỗi. σ bằng độ lệch chuẩn của mẫu thô khi ngắn mạch đầu vào, đo ở **B-1** cùng f_DR và gain 6, quy về đầu vào.
   - Dữ liệu gốc vốn đã có nhiễu của thiết bị gốc, nên phần nhiễu cộng thêm làm kết quả nghiêng về phía xấu (thận trọng).
   - Trước khi có B-1, chỉ chạy `--smoke` với σ tạm 1 µV.
   - Số đo sơ bộ ở 2000 SPS (M1, §9) cho thấy phổ nhiễu gần trắng, nên mô hình nhiễu trắng hợp lý: ở gain 6, ngắn mạch nội, σ trong 20–450 Hz chia σ toàn băng là 0.67; nhiễu trắng cho √(430/1000) = 0.66.
   - **Chưa chốt:** σ lấy từ ngắn mạch nội hay ngắn mạch ngoài (§10). Ở gain 6, hai số lệch nhau 22%.
5. **Lượng tử hoá** 24 bit ở gain 6, V_REF = 2.42 V (LSB 48 nV), kèm cắt biên ±V_REF/6. Bước này giữ cho đúng chuỗi thu; ảnh hưởng gần như bằng 0.
6. **Lịch thu theo rep. Quy ước B:** rep k được thu khi k ∈ {1, 2, 3} hoặc (k ≥ 4 và (k − 4) mod M = 0).
   - Với M = 1 thì thu mọi rep. Với M = 2 thu 4, 6, 8, …; với M = 4 thu 4, 8, 12, …
   - Rep 1–3 bật liên tục để đặt ngưỡng ZC/SSC. Rep 4 nối liền rep 3 nên **không** cắt đầu.
   - **Mỗi rep được thu ngay sau một rep bị bỏ** coi là được đánh thức. Phần dữ liệu trong T_wake đầu tiên bị mất (AFE chưa sẵn sàng), trạng thái bộ lọc IIR đặt về 0 tại điểm bắt đầu có dữ liệu, rồi bỏ thêm T_IIR đầu ra.
   - Định nghĩa thời gian:
     - T_wake(f_DR) là trung vị đo ở **B-3**, trong chế độ nghỉ được chọn theo §9.
     - T_IIR là thời điểm mà sau đó |đáp ứng xung| của bộ lọc 20–450 Hz (hoặc dải đã cắt, xem bước 7) không bao giờ vượt quá 1% đỉnh. Tính từ hệ số lọc, **không** từ dữ liệu.
     - Đã tính (4/12, `butter(4, …, btype="band", output="sos")` như `wsd_features_v3.py`, chạy ở f_DR): **T_IIR = 112.0 ms ở 500 SPS** (dải 20–237.5 Hz), **52.0 ms ở 1000 SPS**, **50.5 ms ở 2000 SPS**. 500 SPS dài gấp đôi vì cận trên 237.5 Hz sát Nyquist, cặp cực ở 238 Hz tắt chậm (hằng số thời gian 34 ms).
     - Rep ngắn nhất trong dữ liệu là 1.20 s (Zenodo) và 2.01 s (WSD). Với T_wake cỡ 10 ms (datasheet), phần bị cắt chiếm tối đa khoảng 10% rep ngắn nhất, nên dự kiến không rep nào bị mất hẳn.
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
| B-1 | Mẫu thô khi ngắn mạch đầu vào, 60 s, ở 500/1000/2000 SPS × gain 6 và 12. Báo σ toàn băng (cho mô phỏng) và µV rms trong 20–450 Hz (cho Bảng 1). Mốc so sánh (datasheet, nguồn analog 3 V, V_REF 2.42 V, gain 6): 0.9 / 1.3 / 2.2 µV rms ở 500 / 1000 / 2000 SPS; số đo lệch xa mốc này thì kiểm lại bàn đo | §3 bước 4 (chỉ gain 6); Bảng 1 |
| B-2 | Dòng của board ADS1292R ở 3 tốc độ đang chuyển đổi, standby, power-down; tách dòng nền LDO/LED bằng số ở power-down. "Đang chuyển đổi" là trạng thái vận hành thật: RLD bật và MCU đọc SPI theo DRDY (trạng thái 3B của M2) | Mô hình năng lượng; Bảng 1 |
| B-3 | Thời gian **và điện tích** đánh thức: từ lệnh thoát standby hoặc power-down tới khi mẫu trên tín hiệu thử nội ổn định; tích phân dòng trong khoảng đó; lặp 20 lần. Datasheet (gắn nhãn "datasheet"): 10 ms từ standby hoặc power-down tới DRDY, cộng 260 / 516 / 1028 chu kỳ t_MOD (2.0 / 4.0 / 8.0 ms) cho bộ lọc số ổn định ở 2000 / 1000 / 500 SPS. **Power-down bằng chân PWDN reset toàn bộ thanh ghi**, nên phép đo power-down phải tính cả thời gian và điện tích MCU ghi lại cấu hình qua SPI | §3 bước 6 (T_wake); Q_wake |
| B-4 | Dòng ESP32-S3, radio tắt: **(a)** thức liên tục phục vụ DRDY ở 3 tốc độ; **(b)** ngủ giữa các rep bị bỏ, có thức định kỳ đọc FIFO của IMU với chu kỳ T_fifo khai trước (đề xuất 0.5 s) | Mô hình năng lượng |
| B-5 (tuỳ chọn) | Quét sin 8–10 tần số ở 1000 và 2000 SPS, so với \|H(f)\| nhân với đáp ứng lọc RC bước 1b (đo trên board sẽ thấy cả hai) | Hình 2 |
| B-6 | Dòng IMU ở chế độ dùng để bắt biên rep (gyro 100 Hz, có FIFO). Không có module thì lấy datasheet, gắn nhãn "datasheet", và báo độ nhạy | Mô hình năng lượng |

**Đối chiếu với số đo đã có (M0, M1, M2 của Moi; nhánh `moi_dev`, commit `f3eae87`; đo 19/11–1/12).** Các phép đo này làm cho kế hoạch phần cứng, trước khi có note này, nên chỉ phủ một phần B-1 đến B-6.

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

**Quy tắc chọn trước (chỉ theo số đo trên bàn, không theo mô phỏng):**
- **Tần số CPU:** thấp nhất trong {80, 160, 240} MHz mà ở 2000 SPS không mất mẫu nào trong 10 phút (kiểm bằng bộ đếm mẫu). Dùng tần số này cho mọi cấu hình.
- **Chế độ nghỉ của AFE:** chọn giữa standby và power-down theo năng lượng nhỏ hơn trên mỗi rep bị bỏ:

  ```
  I_nghỉ · T_rep + Q_wake
  ```

  tính ở T_rep trung vị của từng dataset (WSD 3.01 s, Zenodo 2.87 s).

**Mô hình năng lượng, báo hai lớp:**

```
Lớp AFE:   I_AFE,tb = d_on · I_AFE,bật + (1 − d_on) · I_AFE,nghỉ + n_wake · Q_wake,AFE / T_set
Toàn hệ:   I_sys,tb = d_on · (I_AFE,bật + I_MCU,bật(f_DR)) + (1 − d_on) · (I_AFE,nghỉ + I_MCU,ngủ+FIFO)
                      + n_wake · Q_wake / T_set + I_IMU
Giờ pin = 500 mAh / I_sys,tb
```

- d_on và n_wake tính theo N trung vị của từng dataset (WSD 19, Zenodo 55), theo quy ước B.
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
- Script dừng nếu file kết quả đã tồn tại. Chế độ chạy đầy đủ còn dừng nếu dòng TRẠNG THÁI của note chưa là KHOÁ.
- Định dạng file đo bàn mà script đọc:
  - `data/bench_hw1/B1_noise.csv`: cột `fdr_sps, gain, sigma_uV` (σ toàn băng quy về đầu vào, trung bình 3 lần).
  - `data/bench_hw1/B3_wake.csv`: cột `fdr_sps, rest_mode, t_wake_ms` (trung vị 20 lần; `rest_mode` là `standby` hoặc `power-down`).
- Nếu phải sửa bộ trích đặc trưng để nhận fs, ghi rõ commit, và kết quả kiểm bit-identical trên golden vectors ở fs gốc. (4/12: không phải sửa, xem §3 bước 7.)

**Đã chốt (4/12):**
- f_MOD = 128 kHz và công thức Sinc3 (§3 bước 2).
- T_IIR = 112.0 / 52.0 / 50.5 ms (§3 bước 6).
- C_FILTER = 47 nF theo file thiết kế board v4; giữ §3 bước 1b.
- Có module IMU: GY-BMI160. Firmware còn phải bật FIFO (§9, B-6).

**Còn mở, phải chốt trước CN 6/12:**
- σ cho §3 bước 4 lấy từ ngắn mạch nội hay ngoài. Đây là quyết định của nhóm. Agent đề xuất ngắn mạch ngoài, vì nó gồm PCB, jack và cáp như chuỗi thu thật, và nghiêng về phía thận trọng.
- T_fifo.
- Nhóm duyệt bảng dự đoán ở §7.

---

## §11. KẾT QUẢ (chỉ nối thêm sau khi khoá)

*(trống)*
