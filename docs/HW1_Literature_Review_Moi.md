# Tổng hợp Y văn Mục tiêu & Kiểm chứng Datasheet cho Bài Hội nghị HW-1 (Phần việc của Moi)

- **Bám sát đặc tả chuẩn:** `DECISION_NOTES_hw1_acq` (bản cập nhật tối `04/12/2026` — văn bản thắng mọi tài liệu khác khi có khác biệt) và `KeHoach_HoiNghi_HW1.pdf`.
- **File BibTeX đi kèm (dùng thẳng cho Overleaf IEEEtran):** [`docs/hw1_references.bib`](hw1_references.bib) (gồm **15 bài báo khoa học thật** đã xác thực qua Crossref / PubMed Central + **1 tài liệu kỹ thuật hãng TI ADS1292R `SBAS502C`** gắn nhãn `"datasheet"`).
- **Tuân thủ ranh giới cứng HW-1:** Không chạm tới bài toán ước lượng `FCF/RIR`, `rep-count baseline` hay `HIL/G3` (giữ riêng cho bài tạp chí Q2); mọi thông số từ tài liệu hãng đều gắn nhãn `"datasheet"`.

---

## 1. Bốn điểm xác nhận từ Datasheet TI ADS1292R (`SBAS502C`, Rev. C 04/2020 — gắn nhãn `"datasheet"`)

Đối chiếu trực tiếp trên file hãng `SBAS502C` (tháng 12/2011, sửa đổi tháng 04/2020) và `DECISION_NOTES_hw1_acq` (§1, §3, §9):

1. **Không có bộ đệm mẫu phần cứng (No internal sample FIFO) [`datasheet`, Mục 8.5.1.5 & 8.5.2.7–8.5.2.9, tr. 42, 48–49]:**
   - Khối giao tiếp SPI của `ADS1292R` chỉ giữ mẫu chuyển đổi mới nhất trong thanh ghi đầu ra (*output shift register*) và báo bằng sườn xuống `DRDY`, đọc qua `RDATAC` hoặc `RDATA` (có vùng cấm đọc $t_{\text{UPDATE}} = 4\,t_{\text{CLK}}$ sát sườn `DRDY` khi chạy `RDATAC`, Hình 52 tr. 48 [`datasheet`]). Chip **không có bộ đệm FIFO nhiều mẫu** như `BMI160` (`1024 byte`).
   - **Hệ quả phần cứng:** Khi thu liên tục (`M = 1`), dù hạ tốc độ dữ liệu $f_{\text{DR}}$ từ `2000 SPS` xuống `1000` hay `500 SPS`, `ESP32-S3` vẫn phải thức phục vụ từng ngắt `DRDY` (`500–2000 lần/giây`).

2. **Định dạng khung xuất luôn cố định `24 bit/kênh` ở dải `125–4000 SPS` [`datasheet`, Mục 8.3.8 tr. 29, Mục 8.5.1.5 tr. 42, Bảng 18 tr. 52]:**
   - Với `ADS1292R` (2 kênh), mỗi khung dữ liệu trên chân `DOUT` cố định dài **`72 bit` = `24 status bits + 24 bits × 2 channels`** (`9 byte`, bù 2 MSB-first); ngay cả khi tắt kênh 1 bằng `PD1 = 1` (`CH1SET = 0x81`), kênh tắt vẫn xuất `24 bit '0'` để giữ nguyên độ dài khung `72 bit` (Mục 8.5.1.5 tr. 42 [`datasheet`]).
   - Tại `Gain = 6` và $V_{\text{REF}} = 2.42\text{ V}$ [`datasheet`, tr. 9, 29], trọng số bit sau khuếch đại là $1\text{ LSB} = (2.42\text{ V}/6)/(2^{23}-1) \approx 48.1\text{ nV}$ [`datasheet`]. Khi tắt radio, việc giảm xuống `16 bit` (`LSB = 12.3 µV`) hay `12 bit` (`LSB = 197 µV`) không bớt byte SPI nào mà còn làm hỏng tín hiệu sEMG trung vị (`29 µV` trên WSD, `88 µV` trên Zenodo).

3. **Đáp ứng bộ lọc số $\text{Sinc}^3$ nội + Lọc RC sau PGA [`datasheet`, Mục 6.5 tr. 8, Mục 8.3.4 tr. 23, Mục 8.3.5.1 Eq. 8 tr. 25]:**
   - Bộ điều chế $\Sigma\Delta$ bậc 2 lấy mẫu ở $f_{\text{MOD}} = f_{\text{CLK}}/4 = 128\text{ kHz}$ ($f_{\text{CLK}} = 512\text{ kHz}$, `CLK_DIV = 0`, tr. 25, 28 [`datasheet`]), đi qua bộ lọc decimation bậc ba $\text{Sinc}^3$ (Eq. 8, tr. 25 [`datasheet`]):
     $$|H(f)| = \left|\frac{\sin(\pi N f / f_{\text{MOD}})}{N \sin(\pi f / f_{\text{MOD}})}\right|^3, \quad N = \frac{f_{\text{MOD}}}{f_{\text{DR}}} \in \{256, 128, 64\} \text{ tại } \{500, 1000, 2000\}\text{ SPS}$$
   - Điểm `-3 dB` của $\text{Sinc}^3$ nằm tại **$0.262 \times f_{\text{DR}}$** (Mục 6.5 tr. 8 & Bảng 1–4 tr. 15–16 [`datasheet`]): `~524 Hz` ở `2000 SPS` (`-2.21 dB` tại `450 Hz`), `~262 Hz` ở `1000 SPS` (`-9.34 dB` tại `450 Hz`), và `~131 Hz` ở `500 SPS`.
   - Ngoài $\text{Sinc}^3$, ngõ ra PGA chỉ có lọc thông thấp RC bậc 1 tạo bởi hai điện trở nội $R_S = 2\text{ k}\Omega$ ($\pm 15\%$, $R_{\text{eff}} \approx 4\text{ k}\Omega$, Hình 22 tr. 23 [`datasheet`]) ghép với tụ ngoài $C_{\text{FILTER}}$. Với $C_{\text{FILTER}} = 4.7\text{ nF}$ điển hình thì $f_{-3\text{dB}} \approx 8.4\text{ kHz}$ [`datasheet`]; trên board **ProtoCentral ADS1292R Breakout v3.1** (`C56 = 47 nF` trên kênh 2), $f_{-3\text{dB}} \approx 840\text{ Hz}$ (`-1.10 dB` tại `450 Hz`) — hoàn toàn **không tạo bộ lọc chống chồng phổ ở $f_{\text{DR}}/2 = 250\text{ Hz}$ hay $500\text{ Hz}$**.

4. **Mốc nhiễu nền & Thời gian đánh thức chuẩn để kiểm bàn đo B-1, B-3 [`datasheet`, tr. 9, Bảng 3–4 tr. 16, tr. 43–44, 65]:**
   - **Nhiễu quy về đầu vào (`AVDD = 3 V`, $V_{\text{REF}} = 2.42\text{ V}$, ngắn mạch đầu vào) [`datasheet`, Bảng 3 & Bảng 4 tr. 16]:**
     - Tại **`Gain = 6`**: `0.9 µVrms` (`500 SPS`), `1.3 µVrms` (`1000 SPS`), `2.2 µVrms` (`2000 SPS`).
     - Tại **`Gain = 12`**: `0.8 µVrms` (`500 SPS`), `1.1 µVrms` (`1000 SPS`), `1.7 µVrms` (`2000 SPS`).
   - **Đánh thức & ổn định bộ lọc số [`datasheet`, Mục 6.5 tr. 9, Mục 8.5.1.8 tr. 43, Bảng 13 tr. 44, Bảng 29 tr. 65]:**
     - Từ `STANDBY` hoặc `Power-down` tới `DRDY` thấp: `10 ms` (tr. 9 [`datasheet`]); từ cấp nguồn POR tới `DRDY`: $t_{\text{POR}} = 2^{12}\,t_{\text{MOD}} = 32\text{ ms}$ (tr. 9, 65 [`datasheet`]).
     - Thời gian ổn định lọc số $t_{\text{SETTLE}}$ sau `START`: `260 / 516 / 1028` chu kỳ $t_{\text{MOD}}$ = `2.03 / 4.03 / 8.03 ms` tại `2000 / 1000 / 500 SPS` (Bảng 13 tr. 44 [`datasheet`]).
     - Kéo chân `PWDN/RESET` thấp quá $2^9\,t_{\text{MOD}}$ (`4 ms`) sẽ **reset toàn bộ thanh ghi về mặc định** (Mục 8.5.1.8 tr. 43 [`datasheet`]), nên đánh thức từ `Power-down` ở phép đo **B-3** bắt buộc phải tính cả thời gian và điện tích MCU cấu hình lại thanh ghi qua SPI.

---

## 2. Trả lời ngắn gọn 3 câu hỏi y văn HW-1 (Tóm tắt 1 phút để báo cáo nhóm)

1. **Câu 1 — Hệ sEMG đeo người dùng họ chip `ADS129x` thường chạy tốc độ lấy mẫu nào và vì sao?**
   - Y văn phân thành **3 mức rõ rệt** tuỳ mục tiêu thiết kế:
     - **`500 SPS` (`Liu_2022` — dùng đúng `ADS1292R`):** Chọn để vừa khít băng thông truyền BLE giá rẻ và lập luận phần lớn năng lượng lực cơ nằm dưới `250 Hz`.
     - **`1000 SPS` (`Ngo_2022` trên `ADS1298`; `Pires_2019` trên `ADS1299`):** Chọn theo ngưỡng Nyquist tối thiểu cho phổ sEMG `0–500 Hz` hoặc giới hạn dải quan tâm ở `20–150 Hz` để giảm tải truyền không dây nhiều kênh.
     - **`2000 SPS` đến `4000 SPS` (`Favretto_2018`, `Gama_2026`, và hệ trích dẫn trong `Sun_2022` trên `ADS1298`):** Chọn khi cần tính các đặc trưng phổ chuẩn (`MNF`, `MDF`) hoặc tuân thủ đánh giá toàn vẹn tín hiệu `IEC 60601-2-40`.
2. **Câu 2 — Đã có ai lượng hoá độ méo lọc $\text{Sinc}^3$ (và chồng phổ phần cứng khi hạ xuống `1000` / `500 SPS`) lên độ dốc xu hướng mỏi cơ chưa?**
   - **Chưa.** Hai nghiên cứu sát nhất về hạ tốc độ lấy mẫu sEMG là `Lariviere_2005` (chỉ xét biên độ `RMS` miền thời gian khi tái lấy mẫu số lý tưởng `1024 → 512, 256, 128, 64 Hz`) và `Kahl_2015` (xét `MDF`, `MNF`, *spectral moment ratio*, entropy trên co đẳng trường nhưng **chỉ hạ mẫu số học trên máy tính từ bản ghi gốc**). Các bài phần cứng `ADS129x` như `Liu_2022` (`500 SPS`) và `Ngo_2022` (`1000 SPS`) dù dùng trực tiếp ADC $\Sigma\Delta$ nội vẫn chưa hề định lượng sai số độ dốc mỏi phổ/đếm (`MDF`, `MNF`, `ZC`, `SSC`, `RMS`) do độ sụt dải thông $\text{Sinc}^3$ ($0.262 f_{\text{DR}}$) gây ra.
3. **Câu 3 — Đã có ai làm thu ngắt quãng theo rep (cho AFE + MCU cùng ngủ ở các rep bỏ qua $M \in \{1, 2, 4\}$, tính cả hao hụt quá độ đánh thức $T_{\text{wake}} + T_{\text{IIR}}$ và $Q_{\text{wake}}$) để theo dõi mỏi cơ chưa?**
   - **Chưa.** Các thiết kế sEMG đeo tiết kiệm năng lượng hiện nay đi theo hai hướng khác: (i) **tối ưu xung nhịp MCU / bộ đệm ping-pong BLE nhưng vẫn thu mẫu liên tục `100%` thời gian** (`Wu_2021` @ `2.049 kHz`, `Liu_2019` tính `MDF` thời gian thực liên tục trên `Cortex-M4`), hoặc (ii) **nén cảm biến tương tự trước ADC (*Analog-Compressed Sensing*)** (`Balouchestani_2014` giảm xuống `25%` Nyquist nhưng đòi hỏi phần cứng trộn CS chuyên dụng và giải thuật khôi phục $\ell_1$/BSBL nặng ở máy thu, không áp dụng trực tiếp cho chip thương mại `ADS1292R`). Chưa có công trình nào định lượng đường đánh đổi **sai số độ dốc mỏi vs. giờ pin thực đo (PPK2)** khi ngủ đồng bộ `ADS1292R + MCU` theo chu kỳ rep tập.

---

## 3. Bảng tổng hợp đối chiếu 15 bài báo theo 4 cột

| # | Mã `.bib` & Bài báo (Link mở trực tiếp) | Câu 1: Chip AFE & Tốc độ lấy mẫu (`SPS` / `Hz`) | Câu 2: Đã lượng hoá méo $\text{Sinc}^3$ / chồng phổ lên chỉ số mỏi? | Câu 3: Có thu ngắt quãng theo rep (ngủ AFE + MCU)? |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **`Liu_2022`** — Liu et al. (*Micromachines*, 2022)<br>[DOI: 10.3390/mi13122047](https://doi.org/10.3390/mi13122047) \| [PMC9782516](https://pmc.ncbi.nlm.nih.gov/articles/PMC9782516/) | **TI ADS1292R** (1 kênh, 24-bit, $V_{\text{REF}}=2.42\text{ V}$) chạy ở **`500 Hz`** do giới hạn BLE giá rẻ và giả định phổ lực cơ chính `< 250 Hz`. | **Không.** Không xét điểm `-3 dB ≈ 131 Hz` của $\text{Sinc}^3$ ở `500 SPS`, không xét chồng phổ `> 250 Hz`, không tính độ dốc mỏi `MDF`/`MNF`. | **Không.** Thu liên tục khi đánh giá lực nắm tay. |
| **2** | **`Ngo_2022`** — Ngo et al. (*Sensors*, 2022)<br>[DOI: 10.3390/s22051941](https://doi.org/10.3390/s22051941) \| [PMC8914780](https://pmc.ncbi.nlm.nih.gov/articles/PMC8914780/) | **TI ADS1298** (+ `AFE4300`, `Cortex-M3`) chạy ở **`1000 Hz` (`1 kSPS`)**, chỉ thu dải `20–150 Hz` kèm lọc thông thấp thụ động `500 Hz`. | **Nhắc định tính, không lượng hoá.** Có ghi tần số cắt trên bị giới hạn bởi $\Sigma\Delta$ ADC nội của `ADS1298`, nhưng không đo sai số lên chỉ số mỏi. | **Không.** MCU đọc và truyền RF liên tục mỗi `1 ms`. |
| **3** | **`Pires_2019`** — Pires et al. (*JAIC*, 2019)<br>[DOI: 10.3895/jaic.v6n1.9163](https://doi.org/10.3895/jaic.v6n1.9163) \| [PDF](https://periodicos.utfpr.edu.br/bjic/article/download/9163/5947) | **TI ADS1299** (8 kênh không dây, cơ nhị đầu & tam đầu) chạy ở **`1000 Hz`** để giảm kích thước gói truyền không dây 8 kênh. | **Không.** Chỉ kiểm chứng dạng sóng sin và phổ co cơ tĩnh đơn lẻ; không xét suy hao $\text{Sinc}^3$ (`~262 Hz`) lên xu hướng mỏi. | **Không.** Thu đồng thời liên tục 8 kênh. |
| **4** | **`Favretto_2018`** — Favretto et al. (*IEEE Latin Am. Trans.*, 2018)<br>[DOI: 10.1109/tla.2018.8444157](https://doi.org/10.1109/tla.2018.8444157) | **TI ADS1298** (32 kênh HD-sEMG, Gain `1–12`, `IRN ≈ 1 µVrms`) chạy tới **`2000 Hz/kênh` (`2 kHz`)** để trích chuẩn `RMS` và `MNF`. | **Không.** Giữ ở mức cao `2 kHz` (`MNF = 110.0 ± 12.6 Hz`), không hạ xuống `1000` hay `500 SPS` để đo độ méo. | **Không.** Hệ HD-sEMG 32 kênh thu liên tục. |
| **5** | **`Gama_2026`** — Gama et al. (*Algorithms*, 2026)<br>[DOI: 10.3390/a19070579](https://doi.org/10.3390/a19070579) | **TI ADS1298 + STM32H743** chạy ở **`2000 Hz` (`2 kHz`)**, đánh giá chất lượng tín hiệu dựa theo `IEC 60601-2-40` (`SNR`, `PLI`, `RMS`, `MDF`). | **Không.** Chỉ khảo sát tại `2 kHz`, không kiểm định tương đương khi hạ $f_{\text{DR}}$ hay mô hình hoá $\text{Sinc}^3$. | **Không.** Thu liên tục các pha co đẳng trường & đẳng trương. |
| **6** | **`Al_Ayyad_2023`** — Al-Ayyad et al. (*Electronics*, 2023)<br>[DOI: 10.3390/electronics12071520](https://doi.org/10.3390/electronics12071520) | **Tổng quan hệ đeo sEMG:** Khảo sát các thiết bị đeo thương mại & nghiên cứu (bao gồm nhánh dùng AFE tích hợp TI `ADS129x`), dải lấy mẫu phổ biến `500 Hz – 2 kHz`. | **Không.** Tổng hợp thông số phần cứng nhưng không phân tích tương tác giữa bộ lọc decimation $\Sigma\Delta$ và độ dốc mỏi cơ. | **Không.** Không ghi nhận kiến trúc duty-cycling theo rep tập. |
| **7** | **`Kahl_2015`** — Kahl et al. (*Curr. Dir. Biomed. Eng.*, 2015)<br>[DOI: 10.1515/cdbme-2015-0021](https://doi.org/10.1515/cdbme-2015-0021) | Dữ liệu sEMG co đẳng trường cánh tay, hạ mẫu bằng phần mềm xuống các tần số lấy mẫu thấp hơn để thử thuật toán mỏi. | **Chỉ hạ mẫu số học, thiếu $\text{Sinc}^3$ phần cứng.** Có đánh giá `MNF`, `MDF`, *spectral moment ratio*, entropy theo tốc độ lấy mẫu, nhưng suy ra bằng tính toán số từ bản ghi gốc, không có méo $\text{Sinc}^3$ + chồng phổ thật của chip $\Sigma\Delta$. | **Không.** Phân tích trên chuỗi co đẳng trường liên tục. |
| **8** | **`Lariviere_2005`** — Larivière et al. (*J. Electromyogr. Kinesiol.*, 2005)<br>[DOI: 10.1016/j.jelekin.2004.08.009](https://doi.org/10.1016/j.jelekin.2004.08.009) | Thu gốc ở **`1024 Hz`** (20 người, 4 cơ), tái lấy mẫu số xuống **`512, 256, 128, 64 Hz`**. | **Chỉ xét `RMS` miền thời gian.** Kết luận `512 Hz` an toàn cho `RMS`, `256 Hz` là giới hạn thấp nhất cho một số chỉ số biên độ; **không xét `MDF`/`MNF`/`ZC`/`SSC` hay lọc $\text{Sinc}^3$**. | **Không.** Ghi liên tục suốt `20 phút` làm việc. |
| **9** | **`Muceli_2024`** — Muceli & Merletti (*J. Electromyogr. Kinesiol.*, 2024)<br>[DOI: 10.1016/j.jelekin.2024.102937](https://doi.org/10.1016/j.jelekin.2024.102937) | **Tutorial chuẩn 2024:** Quy chuẩn lấy mẫu Nyquist, lọc chống chồng phổ, chọn cửa sổ *epoch* và tính chỉ số mỏi phổ (`MDF`, `MNF`). | **Nền tảng lý thuyết.** Giải thích rõ cơ chế chồng phổ (*aliasing*) và ước lượng phổ `MDF`/`MNF`, nhưng không mô hình hoá riêng bộ lọc $\text{Sinc}^3$ của AFE $\Sigma\Delta$ giá rẻ. | **Không.** Xét phân đoạn *epoch* tín hiệu đã thu liên tục. |
| **10** | **`Sun_2022`** — Sun et al. (*Front. Syst. Neurosci.*, 2022)<br>[DOI: 10.3389/fnsys.2022.893275](https://doi.org/10.3389/fnsys.2022.893275) \| [PMC9406287](https://pmc.ncbi.nlm.nih.gov/articles/PMC9406287/) | **Tổng quan mỏi cơ vận động:** Ghi nhận các hệ thực tế trải rộng từ điện cực đeo **`200 Hz`**, `1000–2000 Hz`, tới **`ADS1298 + Cortex-M4` @ `4000 Hz`** và `5000 Hz`. | **Không.** Khẳng định `MDF` và `MNF` giảm tuyến tính theo tiến trình mỏi (nhạy với vận tốc dẫn truyền sợi cơ), nhưng chưa đối chiếu sai số độ dốc khi hạ SPS. | **Không.** Tổng hợp các hệ thu liên tục trong suốt bài tập. |
| **11** | **`Al_Mulla_2011`** — Al-Mulla et al. (*Sensors*, 2011)<br>[DOI: 10.3390/s110403545](https://doi.org/10.3390/s110403545) \| [PMC3231314](https://pmc.ncbi.nlm.nih.gov/articles/PMC3231314/) | **Tổng quan phát hiện mỏi cơ cục bộ:** Đối chiếu các đặc trưng `MDF`, `MNF`, `RMS`, `ZC` cho cả co đẳng trường và co động thời gian thực. | **Không.** Nhấn mạnh nhu cầu hệ tự hành đeo người nhưng chưa xét méo phần cứng AFE $\Sigma\Delta$ khi ép xung lấy mẫu thấp. | **Không.** Không có cơ chế ngủ theo chu kỳ lặp động tác. |
| **12** | **`Hermens_2000`** — Hermens et al. (*J. Electromyogr. Kinesiol.*, 2000)<br>[DOI: 10.1016/S1050-6411(00)00027-4](https://doi.org/10.1016/S1050-6411(00)00027-4) | **Khuyến nghị chuẩn SENIAM:** Đặt chuẩn cảm biến, vị trí đặt điện cực và dải tần tín hiệu sEMG bề mặt (`10–500 Hz` / lọc chuẩn `20–450 Hz`). | **Chuẩn tham chiếu.** Là cơ sở chọn dải băng thông `20–450 Hz` và cấu hình tham chiếu `2000 SPS` trong bài HW-1. | **Không.** Quy chuẩn thu tín hiệu phòng thí nghiệm liên tục. |
| **13** | **`Wu_2021`** — Wu et al. (*Biosensors*, 2021)<br>[DOI: 10.3390/bios11110411](https://doi.org/10.3390/bios11110411) \| [PMC8615488](https://pmc.ncbi.nlm.nih.gov/articles/PMC8615488/) | Mạch rời (`INA333` + lọc Sallen–Key/MFB `20–500 Hz`) + MCU + BLE chạy ở **`2.049 kHz`**, đạt công suất **`4.735 mW`** (`63.4 giờ` pin). | **Không.** Dùng bộ lọc analog `Fc = 500 Hz` rời và lấy mẫu `2.049 kHz`, không dùng $\Sigma\Delta$ `ADS129x` và không xét chỉ số mỏi. | **Không (thu liên tục).** Tiết kiệm điện nhờ **2 xung nhịp MCU + bộ đệm ping-pong BLE**, không ngủ theo rep. |
| **14** | **`Balouchestani_2014`** — Balouchestani & Krishnan (*Sensors*, 2014)<br>[DOI: 10.3390/s141224305](https://doi.org/10.3390/s141224305) \| [PMC4299112](https://pmc.ncbi.nlm.nih.gov/articles/PMC4299112/) | Cảm biến sEMG không dây công suất thấp dùng **Analog-Compressed Sensing (CS)** trước ADC, hạ lấy mẫu xuống **`25%` tốc độ Nyquist**. | **Không.** Đánh giá sai số khôi phục dạng sóng (`PRD = 24%`, `RMSE = 2%`), không đánh giá độ dốc xu hướng mỏi cơ theo rep. | **Không ngủ theo rep.** Giảm tiêu thụ còn `40%` bằng nén tương tự CS + khôi phục $\ell_1$/BSBL tốn `9.01 s` ở máy thu; không áp dụng trực tiếp cho chip `ADS1292R`. |
| **15** | **`Liu_2019`** — Liu et al. (*Sensors*, 2019)<br>[DOI: 10.3390/s19143108](https://doi.org/10.3390/s19143108) | Miếng dán EMG 2 điện cực + **`ARM Cortex-M4`** tính **`MDF` thời gian thực** trên cơ bắp chân khi đạp xe (20 người, tiêu thụ tối đa `~39.5 mAh`). | **Không.** Đối chiếu `MDF` thời gian thực với máy tính (`RMS error ≈ 2.56–2.86 Hz`), không khảo sát méo $\text{Sinc}^3$ theo SPS. | **Không (thu liên tục).** Dù theo dõi mỏi thời gian thực trên MCU nhúng, mạch vẫn thu và chạy EMD + `MDF` liên tục mọi chu kỳ, không ngủ AFE + MCU theo rep. |

---

## 4. Hướng dẫn kiểm chứng nhanh trong 30 phút (Mở đúng vị trí & Câu trích nguyên văn)

> [!TIP]
> Bạn không cần đọc toàn bộ 15 bài từ đầu đến cuối. Chỉ cần mở các bài có nhãn **[ƯU TIÊN KIỂM CHỨNG]** (đều là bài Open Access trên PubMed Central hoặc có sẵn ngay trong Abstract) theo đúng vị trí chỉ dẫn bên dưới để xác thực 100% lập luận trước khi đưa vào Overleaf.

### Nhóm A — Câu 1: Vì sao các nhóm dùng `ADS129x` chọn `500`, `1000`, `2000` hay `4000 SPS`?

1. **`Liu_2022` [ƯU TIÊN KIỂM CHỨNG — Dùng đúng chip `ADS1292R` ở `500 Hz`]**
   - **Link mở nhanh:** [PMC9782516](https://pmc.ncbi.nlm.nih.gov/articles/PMC9782516/) (Ctrl+F cụm `ADS1292R` hoặc `2.42 V` trong mục *Hardware Design*).
   - **Câu nguyên văn đã trích xuất:**
     > *"The surface EMG signal frequency is 0–500 Hz, since most of our concern and useful EMG signal for muscle strength is within 250 Hz. The chosen low-cost low-power Bluetooth data transmission method is limited to 500 Hz for sampling frequency; therefore, TI’s ADS1292R is selected as the single-channel EMG acquisition amplifier chip, with sampling frequency set to 500 Hz, 24-bit analog-to-digital conversion, reference voltage of 2.42 V..."*
   - **Điểm đắt giá cho bài HW-1:** Chứng minh thực tế có nhóm nghiên cứu hạ `ADS1292R` xuống thẳng `500 Hz` để tiết kiệm băng thông không dây với giả định phổ dưới `250 Hz` là đủ, mà bỏ qua việc bộ lọc $\text{Sinc}^3$ nội đã kéo điểm `-3 dB` xuống `~131 Hz` [`datasheet`] và không có lọc chống chồng phổ ở `250 Hz`.

2. **`Ngo_2022` [ƯU TIÊN KIỂM CHỨNG — `ADS1298` ở `1000 Hz`, có nhắc giới hạn $\Sigma\Delta$ ADC]**
   - **Link mở nhanh:** [PMC8914780](https://pmc.ncbi.nlm.nih.gov/articles/PMC8914780/) (kiểm tra *Abstract* và mục *Hardware Design — EMG Module*, Ctrl+F `sigma-delta`).
   - **Câu nguyên văn đã trích xuất:**
     > *Abstract:* *"The EMG module captures the spectrum of the EMG signal between 20-150 Hz at 1 kSPS with an SNR of 67 dB."*
     > *Body:* *"...cut-off frequency is limited by the sigma-delta ADC built in the ADS1298 and can be raised by increasing the sampling frequency of the ADC."*
   - **Điểm đắt giá cho bài HW-1:** Tác giả nhận ra bộ ADC $\Sigma\Delta$ nội của họ `ADS129x` làm giới hạn tần số cắt trên khi lấy mẫu thấp (`1 kSPS`), nhưng chỉ thu hẹp dải khảo sát về `20–150 Hz` thay vì định lượng mức độ méo lên các chỉ số mỏi cơ (`MDF`, `MNF`, `ZC`, `SSC`).

3. **`Pires_2019` (`ADS1299` @ `1000 Hz`), `Favretto_2018` (`ADS1298` @ `2000 Hz`), `Gama_2026` (`ADS1298` @ `2000 Hz`), `Al_Ayyad_2023` (Review)**
   - **Chỗ kiểm nhanh:** Tất cả thông số chip (`ADS1299`, `ADS1298`), tốc độ lấy mẫu (`1000 Hz`, `2 kHz/channel`, `2 kHz`), nhiễu (`IRN ≈ 1 µVrms`) và chỉ số (`RMS`, `MNF`, `MDF`) đều nằm **ngay trong Abstract** tại link DOI ở Bảng Mục 3 (kiểm mỗi bài chỉ mất 30 giây).

---

### Nhóm B — Câu 2: Ai đã thử hạ tốc độ lấy mẫu sEMG và còn thiếu gì so với mô hình vật lý `ADS1292R`?

4. **`Kahl_2015` [ƯU TIÊN KIỂM CHỨNG — Bài sát nhất về hạ tốc độ lấy mẫu trên chỉ số mỏi]**
   - **Link mở nhanh:** [DOI: 10.1515/cdbme-2015-0021](https://doi.org/10.1515/cdbme-2015-0021) (đọc ngay *Abstract* 6 câu).
   - **Câu nguyên văn đã trích xuất:**
     > *"Subsampled signals resulting in technically relevant sampling rates were computationally deduced from the original recordings. The spectral based fatigue recognition methods mean and median frequency as well as spectral moment ratio were included in this investigation, as well as the sample and the fuzzy approximate entropy."*
   - **Điểm đắt giá cho bài HW-1:** Phân biệt rạch ròi đóng góp của nhóm ta: `Kahl_2015` chỉ hạ mẫu bằng thuật toán số từ bản ghi sẵn có trên co đẳng trường, chưa mô hình hoá chuỗi vật lý thực của chip $\Sigma\Delta$ `ADS1292R` (**lọc $\text{Sinc}^3$ pha tuyến tính + hạ mẫu thô không lọc chống chồng phổ + cộng nhiễu nền đo thật B-1**) trên dữ liệu tập lặp động nhiều rep.

5. **`Lariviere_2005` [Kiểm ngay Abstract — Hạ mẫu `1024 → 512, 256, 128, 64 Hz` cho `RMS`]**
   - **Link mở nhanh:** [DOI: 10.1016/j.jelekin.2004.08.009](https://doi.org/10.1016/j.jelekin.2004.08.009) (*Abstract*).
   - **Câu nguyên văn đã trích xuất:**
     > *"...a decrease of the sampling frequency significantly changed the EMG measures (relative to the 1024 Hz sampling condition) most of the time at 64 and 128 Hz, occasionally at 256 Hz, but practically never at 512 Hz."*
   - **Điểm đắt giá cho bài HW-1:** Giải thích tại sao nhiều kỹ sư lầm tưởng `500 Hz` là "đủ an toàn": `512 Hz` bảo toàn tốt biên độ `RMS` miền thời gian, nhưng hoàn toàn không đảm bảo tính tương đương cho độ dốc các chỉ số phổ/đếm (`MDF`, `MNF`, `ZC`, `SSC`) khi đi qua bộ lọc $\text{Sinc}^3$ của `ADS1292R`.

6. **`Sun_2022` ([PMC9406287](https://pmc.ncbi.nlm.nih.gov/articles/PMC9406287/)), `Muceli_2024`, `Al_Mulla_2011` ([PMC3231314](https://pmc.ncbi.nlm.nih.gov/articles/PMC3231314/)), `Hermens_2000`**
   - **Chỗ kiểm nhanh:** Trong `Sun_2022` (PMC9406287, Ctrl+F `ADS1298` và `median frequency`), kiểm tra đoạn ghi nhận hệ dùng `ADS1298 + ARM Cortex-M4` chạy tới `4,000 Hz` đặt cạnh hệ điện cực đeo chỉ chạy `200 Hz`, cùng nhận định `MDF`/`MNF` giảm tuyến tính theo mức độ mỏi. `Hermens_2000` và `Muceli_2024` dùng làm trích dẫn chuẩn cho băng thông `20–450 Hz` và phương pháp ước lượng phổ sEMG.

---

### Nhóm C — Câu 3: Các hướng tiết kiệm pin hiện có vs. Thu ngắt quãng theo rep ($M \in \{1, 2, 4\}$)

7. **`Wu_2021` [ƯU TIÊN KIỂM CHỨNG — Tối ưu MCU + BLE nhưng vẫn thu liên tục `2.049 kHz`]**
   - **Link mở nhanh:** [PMC8615488](https://pmc.ncbi.nlm.nih.gov/articles/PMC8615488/) (đọc *Abstract* và bảng so sánh công suất Ctrl+F `4.735 mW`).
   - **Câu nguyên văn đã trích xuất:**
     > *"...In this paper, the MCU was designed to acquire a single channel of 2.049 kHz... Regarding the MCU power saving method, the system uses two different frequency MCU clock sources and we proposed a ping-pong buffer as the memory architecture to achieve the best power saving effect."* (Tổng công suất `4.735 mW`, thời lượng pin `63.4 h`).

8. **`Balouchestani_2014` [ƯU TIÊN KIỂM CHỨNG — Nén cảm biến Analog-CS trước ADC]**
   - **Link mở nhanh:** [PMC4299112](https://pmc.ncbi.nlm.nih.gov/articles/PMC4299112/) (đọc ngay *Abstract*).
   - **Câu nguyên văn đã trích xuất:**
     > *"The proposed architecture allows reducing the sampling rate to 25% of Nyquist Rate (NR). In addition, the proposed architecture reduces the power consumption to 40%, Percentage Residual Difference (PRD) to 24%, Root Mean Squared Error (RMSE) to 2%, and the computation time from 22 s to 9.01 s..."*

9. **`Liu_2019` [Kiểm ngay Abstract — Miếng dán theo dõi mỏi cơ `MDF` thời gian thực]**
   - **Link mở nhanh:** [DOI: 10.3390/s19143108](https://doi.org/10.3390/s19143108) (*Abstract*).
   - **Câu nguyên văn đã trích xuất:**
     > *"A micro controller unit (MCU) in the EMG patch is part of an ARM Cortex-M4 processor, which is used to measure the median frequency (MF) of an EMG signal in real time... The maximum power consumption of the EMG patch was about 39.5 mAh."*
   - **Điểm chốt gộp 3 bài (`Wu_2021`, `Balouchestani_2014`, `Liu_2019`) cho bài HW-1:** Các công trình trước hoặc tối ưu kiến trúc xung nhịp/bộ đệm trong khi vẫn giữ AFE thức liên tục (`Wu_2021`, `Liu_2019`), hoặc cần phần cứng trộn Analog-CS chuyên dụng kèm khôi phục $\ell_1$/BSBL nặng (`Balouchestani_2014`). Khi dùng chip thương mại giá rẻ `ADS1292R` (vốn không có FIFO mẫu nội bộ [`datasheet`]) ghép với `ESP32-S3` cho các bài tập lặp theo rep, việc **cho cả AFE lẫn MCU cùng ngủ ở các rep bỏ qua ($M \in \{2, 4\}$)** là hướng tiết kiệm năng lượng tự nhiên ở cấp hệ thống nhưng phải trả giá bằng hao hụt đoạn đầu rep do đánh thức chip ($T_{\text{wake}}, Q_{\text{wake}}$) và quá độ bộ lọc IIR ($T_{\text{IIR}}$) — đường đánh đổi này đến nay chưa được định lượng.

---

## 5. Khung dàn ý 3 đoạn cho Mục `I. Introduction` (0.5 trang IEEE — Hạn viết T4 16/12)

Khi viết trên Overleaf (dùng file [`docs/hw1_references.bib`](hw1_references.bib)), Moi có thể triển khai gọn trong **3 đoạn (~320–380 từ tiếng Anh, vừa khít 0.5 trang chuẩn IEEE 2 cột)**:

- **Đoạn 1 — Bối cảnh & Bài toán phần cứng đeo theo dõi mỏi cơ (~100 từ):**
  - Theo dõi mỏi cơ cục bộ thông qua độ dốc suy giảm tần số đặc trưng (`MDF`, `MNF`), tốc độ đổi dấu/đỉnh (`ZC`, `SSC`) và biên độ (`RMS`) của tín hiệu sEMG bề mặt là công cụ cốt lõi trong phục hồi chức năng và huấn luyện thể thao `\cite{Al_Mulla_2011, Sun_2022, Al_Ayyad_2023}`.
  - Trong khi các hướng dẫn chuẩn phòng thí nghiệm khuyến nghị băng thông `20–450 Hz` và tốc độ lấy mẫu $\ge 1000\text{–}2000\text{ Hz}$ kèm bộ lọc chống chồng phổ chặt chẽ `\cite{Hermens_2000, Muceli_2024}`, các nút cảm biến đeo người chạy pin nhỏ buộc phải cắt giảm công suất thu nhận và xử lý trên vi điều khiển nhúng `\cite{Liu_2019, Wu_2021}`.

- **Đoạn 2 — Hai khoảng trống kỹ thuật trên kênh thu $\Sigma\Delta$ giá rẻ (`ADS129x` + MCU) (~140 từ):**
  - *Nút vặn 1 (Hạ tốc độ lấy mẫu):* Các thiết kế sEMG nhúng dùng họ chip AFE $\Sigma\Delta$ tích hợp của Texas Instruments (`ADS1292R`, `ADS1298`, `ADS1299`) hiện chọn tốc độ lấy mẫu rất khác nhau, từ `2000–4000 SPS` `\cite{Favretto_2018, Gama_2026, Sun_2022}` xuống `1000 SPS` `\cite{Ngo_2022, Pires_2019}` và thậm chí `500 SPS` trên `ADS1292R` `\cite{Liu_2022}`. Dù hạ xuống `~500 Hz` từng được chứng minh ít ảnh hưởng tới biên độ `RMS` khi tái lấy mẫu số lý tưởng `\cite{Lariviere_2005}` hoặc chỉ được khảo sát bằng hạ mẫu phần mềm trên co đẳng trường `\cite{Kahl_2015}`, bộ lọc decimation $\text{Sinc}^3$ nội của `ADS1292R` thực tế kéo điểm `-3 dB` xuống $0.262 f_{\text{DR}}$ (`~262 Hz` ở `1000 SPS`, `~131 Hz` ở `500 SPS`, datasheet `\cite{TI_ADS1292R_2020}`) mà không có lọc chống chồng phổ bậc cao tại $f_{\text{DR}}/2$ (ngoài lọc RC bậc 1 sau PGA ở `~840 Hz`); hơn nữa, vì `ADS1292R` không có FIFO mẫu nội bộ và luôn xuất khung `24-bit` cố định (datasheet `\cite{TI_ADS1292R_2020}`), hạ tốc độ lấy mẫu chưa chắc giảm đáng kể dòng toàn hệ thống khi MCU vẫn phải thức đọc từng xung `DRDY`.
  - *Nút vặn 2 (Thu ngắt quãng theo rep):* Các kiến trúc sEMG công suất thấp trước đây hoặc thu liên tục kết hợp đổi xung nhịp MCU `\cite{Wu_2021, Liu_2019}`, hoặc dùng nén tương tự CS đòi hỏi mạch trộn chuyên dụng và giải thuật khôi phục nặng `\cite{Balouchestani_2014}`, chứ chưa lượng hoá cơ chế ngủ đồng bộ AFE + MCU qua các rep bỏ qua ($M \in \{1, 2, 4\}$) cùng tổn hao quá độ đánh thức ($T_{\text{wake}} + T_{\text{IIR}}, Q_{\text{wake}}$).

- **Đoạn 3 — Mục tiêu & Ba đóng góp cụ thể của bài HW-1 (~100 từ):**
  - Bài báo giải quyết trực tiếp câu hỏi thiết kế kênh thu tối thiểu trên nền tảng `ADS1292R + ESP32-S3` thông qua **3 đóng góp** (khớp Mục 5 `KeHoach_HoiNghi_HW1.pdf`):
    1. Xây dựng mô hình vật lý kênh thu `ADS1292R` (lọc $\text{Sinc}^3$, hạ mẫu không lọc chống chồng phổ, nhiễu nền đo thật trên bàn và cắt quá độ đánh thức) đánh giá trên hai tập dữ liệu mỏi cơ công khai (`Zenodo 14182446` và `WSD4FEDSRM`).
    2. Thực hiện bộ phép đo dòng điện thực tế (AFE, MCU, IMU) và thời gian/điện tích đánh thức ($T_{\text{wake}}, Q_{\text{wake}}$) bằng `Nordic PPK2`, tách bạch rõ dòng toàn board và dòng đã trừ nền LDO/LED.
    3. Thiết lập quy tắc quyết định hai tầng được khoá trước để chọn tốc độ lấy mẫu khuyến nghị $f^*$ và định lượng đường đánh đổi **sai số độ dốc mỏi ($E_{\text{rel}}, R_{\text{slope}}$) – thời lượng pin (`500 mAh`)** khi thu ngắt quãng theo rep.
  - *(Lưu ý kỷ luật Mục 2 `KeHoach_HoiNghi_HW1.pdf`: Chỉ dùng cụm `"Sinc3 trap"` ở Introduction/Title sau khi kết quả RQ1 của Trí xác nhận `1000` hoặc `500 SPS` rơi ra ngoài biên tương đương `[0.90, 1.10]`; nếu mọi mức đều đạt thì đổi thông điệp sang hạ tốc độ an toàn trong dải khảo sát.)*
