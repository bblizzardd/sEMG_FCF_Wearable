# KẾ HOẠCH TRIỂN KHAI — PHẦN CỦA TRÍ (xử lý dữ liệu + AI + thống kê)

**Dataset:** WSD4FEDSRM · **Giai đoạn:** 10 tuần · **Bản:** v2, 2026-09-18 · **Nhánh:** `tri`
**Căn cứ:** `Kế hoạch giai đoạn tiếp theo WSD4FEDSRM + HIL.md`, `TONG_HOP_NOI_BO_giai_doan_Zenodo.md`
**Trạng thái:** BẢN NHÁP — chưa khoá. Mọi con số dưới đây là **khảo sát cấu trúc**, chưa có mô hình nào chạy trên tín hiệu sEMG.

**Nhật ký sửa.** v2 sửa theo phản hồi 2026-09-18: W2b được định lượng lực và có luật rẽ nhánh (§4/T7); phát biểu về biến trung gian đưa vào T0 (§2.4); N1-A khai đủ ba rủi ro thay vì một (§2.3); **T11 cross-dataset bị BỎ**, không để ngỏ (§4); W6 synergy lùi sau tuần 7 và nằm ngoài điều khoản dừng; thêm **T2b** — giả thuyết trôi nhịp làm proxy velocity loss (§2.5).

---

## §0. Tài liệu này là gì

Kế hoạch cho riêng phần ML/thống kê. Phần nhúng (Bình) và phần cứng (Moi) chỉ xuất hiện ở chỗ có giao diện với tôi.

Trước khi viết, tôi chạy một lượt **khảo sát cấu trúc** trên toàn bộ 204 trial. Khảo sát này **không** đụng tới quan hệ đặc trưng ↔ nhãn: nó chỉ đo thuộc tính cơ học của dữ liệu (số rep, thời lượng, toàn vẹn file, sàn naive, cỡ mẫu còn lại của từng thiết kế). Theo §10.2 mục 5, đây là các đại lượng **"bị ép cơ học"** — buộc phải ra như vậy bất kể giả thuyết nào đúng, nên biết trước không tiêu bậc tự do nào.

**Ranh giới đã giữ:** không có phép đo nào dưới đây liên hệ đặc trưng với FCF/RIR. Riêng giả thuyết trôi nhịp (§2.5) **đã chạm vào ranh giới đó**, nên nó chỉ được mô tả như thiết kế, chưa chạy, và phải nằm trong T0 trước khi chạy.

---

## §1. KHẢO SÁT CẤU TRÚC

### 1.1. Toàn vẹn dữ liệu: sạch bất thường

| Kiểm tra | Kết quả |
|---|---|
| Số trial | **204/204** (34 subject × 6 task) |
| File EMG thiếu | **0** trên 1 224 file |
| Độ dài 6 kênh EMG trong cùng trial | lệch đúng **0 mẫu** ở cả 204 trial |
| Đồng bộ EMG (1 kHz) ↔ IMU (100 Hz) ↔ PPG (200 Hz) | lệch **≤ 10 ms**, trung vị 0 |
| Thời lượng file vs `length_of_trial` (Borg) | trung vị +1.02 s; 3 trial > 5 s; **1 trial −41.1 s** (task3_55i, subject 27) |

Không cần resample, không cần căn chỉnh chéo cảm biến.

### 1.2. Một rep dài 3.0 giây — hai cảm biến độc lập

| Phép đo | Kết quả |
|---|---|
| Tự tương quan trục gyro **có dấu**, 204 trial | **T = 2.99 s** (IQR 2.96–3.05) |
| Chu kỳ đường bao EMG, 4 cơ độc lập, 20 trial | **2.990 / 2.995 / 3.005 / 3.000 s** |
| Tỉ số đỉnh-\|ω\| / đỉnh-có-dấu | **2.000** |

Một rep = 3.0 s = **20 rep/phút**. Metronome 40 bpm đập **2 nhịp một rep**.

> **Cảnh báo:** phân đoạn trên **độ lớn** gyro (`norm`) sẽ đếm **gấp đôi**, vì \|ω\| đạt đỉnh ở cả pha đi lẫn pha về. Lần đo đầu của tôi bị đúng lỗi này. Phải dùng **trục có dấu** hoặc đường bao EMG.

### 1.3. N_total: set ngắn theo rep, dài theo giây

| | WSD | Zenodo (v2b/GT2) |
|---|---|---|
| N_total trung vị | **20.5 rep** | 59 rep |
| N_total dải | **5 – 79** | 5 – 493 |
| Thời lượng trial | 18 – 250 s | — |
| Nhịp | **metronome, khoá 3.0 s/rep** | tự chọn, CV nội trial 0.256 |

Phân bố N: `≤10`: 7 trial · `10–15`: 31 · `15–20`: 64 · `20–30`: 58 · `30–50`: 33 · `>50`: 11.

**N_total giảm đơn điệu theo tải** (trung vị): IR 37.5 / 26.0 / 22.0 · ER 20.5 / 17.5 / 14.0 (35/45/55%).

### 1.4. Sàn naive — mẫu số chính, và nó trôi theo N

| giao thức | số hàng | **naive RMSE(FCF)** | % hàng chạm trần RIR 10 |
|---|---|---|---|
| GT1 (mọi rep) | 29 520 | 28.85% | 58.7% |
| **GT2 (bỏ k ≤ 3)** | **25 848** | **25.66%** | **53.6%** |
| *Zenodo GT2* | *10 318* | *27.76%* | *88.5%* |

naive theo N (GT2): `≤10` → **17.70%** · `10–15` → 22.25% · `15–20` → 23.99% · `20–30` → 25.24% · `30–50` → 26.48% · `>50` → 27.37%.

### 1.5. Nguồn dữ liệu khác, đã kiểm tra tồn tại

| Nguồn | Trạng thái | Dùng để |
|---|---|---|
| **MVIC: 4 trial/subject** | **34/34, đủ 6 cơ, ~10 s**, có IMU | **neo ngoài set** (§2.3) |
| MVIC lực (N) | đủ 34 | tải tuyệt đối = %MVIC × MVIC_N |
| Borg mỗi 10 s | 4–10.5 lần/trial, mọi trial kết ở 20 | nhãn phụ, và là quá trình sinh N_total |
| `group` 1/2/3 | 12 / 10 / 12 subject | thứ tự task — biến gây nhiễu |
| PPG 200 Hz | đủ (trừ MVIC) | ngoài phạm vi; ghi Limitations |

*(README liệt kê 5 cơ nhưng thực tế có 6 file — có `pectoralis_major`. Dùng con số 6.)*

---

## §2. TIỀN ĐỀ PHẢI SỬA

### 2.1. Trần RIR **nhẹ hơn** Zenodo, không nặng hơn

| | % chạm trần | % **dùng được** |
|---|---|---|
| Zenodo GT2 | 88.5% | 11.5% |
| **WSD GT2** | **53.6%** | **46.4%** |

Set WSD dài theo **giây** nhưng ngắn theo **rep**. §9 đã KHOÁ tiêu chí WP4 là MAE(RIR) bằng rep mà Zenodo gần như không đo được. **RIR lên đồng-chính với FCF.**

### 2.2. Nhịp bị khoá → bộ đếm rep **chính là đồng hồ**

`k ≈ t / 3.0`. Đây đúng là bộ dự đoán `RF(rep_idx, elapsed_time)` từng bị gọi nhầm là "leakage", RMSE 20.02% (A13, §4) — nay không còn là hai biến mà là một.
→ **`count_time`** (giây đã trôi) là đối thủ khai trước, cạnh `count_k`.
→ Mọi đặc trưng kiểu velocity-loss chết **như một đặc trưng sEMG**. Nhưng xem §2.5: phần *lệch khỏi* nhịp có thể còn sống, và nó không phải sEMG.

### 2.3. Neo trong set được dự báo hỏng — MVIC cứu được, với **ba** điều phải khai

Độ phủ 3/N trên WSD: trung vị **0.146**, IQR 0.107–0.176, max **0.600**, và **67.2% trial ≥ 0.119** — mức dải-S Zenodo nơi lợi ích của neo có CI chứa 0. WSD nằm gọn trong vùng §7 dự báo neo trong set sẽ hỏng.

MVIC (34/34 subject, đủ 6 cơ) là **phương án A** mà §7 đã khoá cho WP4 nhưng chưa kiểm được trên dữ liệu thật.

**Ba rủi ro của N1-A, cả ba vào T0:**

1. **Đẳng trường vs động.** MVIC là co đẳng trường, working set là động. Neo có thể lệch hệ thống.
2. **Độ cũ của neo trộn với vị trí task.** MVIC đo **một lần đầu buổi** rồi dùng chung cho cả 6 task cách nhau 10 phút nghỉ. Độ cũ tăng theo `task_position`, mà `task_position` lại trộn với mức tải theo thiết kế `group`. Vậy **N1-A có thể mã hoá gián tiếp vị trí task**. Không phải leakage (thiết bị biết thời gian kể từ neo), nhưng **phải khai và phải kiểm** — thêm một nhánh có `time_since_anchor` làm biến, và một nhánh control.
3. **Khác loại với neo WP4.** Phương án A đã khoá cho WP4 là **set neo chuẩn hoá ở mức dưới cực đại**, không phải MVIC. W0 thắng chỉ chứng minh **"neo ngoài set có lý"**, chưa chứng minh chính giao thức neo của WP4. Không được viết mạnh hơn mức đó.

### 2.4. Tải dính chặt với N_total — và ghép cặp là **điều kiện hoá trên biến trung gian**

Tải nặng → tới Borg 20 sớm hơn → N nhỏ hơn. Mức độ dính, đo được:

> **Khoảng tứ phân vị N_total của ba mức tải KHÔNG giao nhau.** Band P25–P75 chung là **rỗng** ở cả IR lẫn ER.

Nên W2a ("train 35+45, test 55") đồng thời là dịch chuyển tải **và** dịch chuyển N_total, mà §6 đã chứng minh bộ đếm sập dưới dịch chuyển N_total. W2a một mình sẽ lặp lại K2 **vì lý do cũ**.

**Nhưng ghép cặp N_total không phải phép sửa trung tính.** Tải tác động lên FCF **phần lớn thông qua** N_total, nên giữ N cố định là cắt luôn cơ chế. Câu phát biểu sau phải nằm trong T0, **trước khi chạy**, kèm `expected_sign`:

> Nếu W2b phẳng, kết luận là **"trên dataset này không tách được hiệu ứng tải khỏi hiệu ứng độ dài set"**. KHÔNG được viết "không có hiệu ứng của mức tải".

### 2.5. Điểm bỏ sót ở v1: trôi khỏi nhịp có thể là velocity loss còn sót lại

v1 kết luận velocity loss chết vì nhịp bị khoá. Nhưng IQR chu kỳ rep ≤ 0.40 s chỉ đạt ở **63.2%** trial — với metronome khoá cứng, phần lệch đó khó mà toàn là lỗi phân đoạn. Giả thuyết: **gần kiệt sức người tập tụt khỏi nhịp**, nên `|T_rep(k) − 3.0|` là proxy cơ học còn sót lại, vai trò giống velocity loss. Nếu đúng thì đáng giá, vì trên WSD nhóm đang **không có N3 nào khác** để trả lời "mô hình chỉ học đếm rep".

**Nhưng phép đo hiện tại chưa đủ độ phân giải để hỏi câu đó.** Tôi đã thử ước lượng sàn nhiễu bằng cách so ranh giới rep giữa gyro và EMG (label-free):

| Đại lượng | Kết quả |
|---|---|
| Khớp **số rep** gyro ↔ EMG, `\|n_e−n_g\|/n_g` | trung vị **2.7%**, **93.8% trial ≤ 10%** |
| Lệch **thời điểm** ranh giới giữa hai cảm biến (sau khi bỏ lệch pha) | IQR trung vị **0.50 s** |
| IQR chu kỳ rep trong trial | **0.30 s** (gyro), 0.45 s (EMG) |
| Tương quan IQR chu kỳ giữa hai cảm biến | Pearson **−0.11**, Spearman 0.06 |

**Đọc:** số rep thì hai cảm biến khớp rất tốt, nên **N_total đáng tin**. Nhưng *thời điểm* thì bất định lớn hơn chính biến thiên cần đo, và hai cảm biến **không đồng ý** trial nào có nhịp biến thiên. Nguyên nhân: đỉnh hoạt hoá EMG và đỉnh vận tốc góc là hai sự kiện vật lý khác nhau, lệch pha nhau và độ lệch đó thay đổi — nên **so chéo cảm biến không dùng để ước lượng sàn nhiễu được**.

→ Giả thuyết **giữ lại**, nhưng T2b phải (a) đo sàn nhiễu **trong cùng một cảm biến** (nhất quán hai trục, hoặc split-half), (b) dùng ranh giới theo **pha/zero-crossing** thay vì đỉnh, (c) khai **mức trôi nhỏ nhất phát hiện được** trong T0. Nếu sàn nhiễu vẫn lớn hơn hiệu ứng giả định thì T2b là INCONCLUSIVE **theo thiết kế**, ghi vào bài như vậy.

→ Và theo đúng đề nghị: nếu sống, nó là **đối thủ riêng `count_time_drift`** cạnh `count_time`, **không** trộn vào nhóm đặc trưng sEMG. Nó lấy từ IMU, thiết bị có sẵn, nên là đối thủ hợp lệ chứ không phải công của sEMG.

---

## §3. CÂU HỎI NGHIÊN CỨU

| Mã | Câu hỏi | Thiết kế | Chiều dự đoán (viết trước) |
|---|---|---|---|
| **W0** | Neo ngoài set (MVIC) có hơn neo trong set không | LOSO 34 fold, N1-A vs N1-B vs thô | **N1-A hơn N1-B**, khoảng cách rộng ra khi 3/N tăng (§7) |
| **W1** | Điều kiện bình thường: sEMG có hơn bộ đếm biết tải không | LOSO, G-sel vs naive / count_k / count_time / count_k_load | **Bộ đếm thắng** (K1) |
| **W2a** | Train thiếu mức tải của test | lồng LOSO × bỏ tải (35+45 → 55) | Bộ đếm dưới naive, sEMG trên naive (K2) |
| **W2b** | Sau khi ghép cặp N_total, hiệu ứng còn không | caliper ±20%, có nhánh khớp cỡ train | **Khoảng cách co lại**; phẳng ⇒ "không tách được", xem §2.4 |
| **W3** | Cơ chế K3 có lặp lại không | sEMG−count_k vs sEMG−count_k_load, ở W1 và W2 | Co lại khi bộ đếm biết tải |
| **W5** | RIR: sEMG có hơn bộ đếm biết tải không | tiêu chí §9, test cố định, chỉ đổi train | khai trước ở T0 |
| **T2b** | Trôi khỏi nhịp có mang thông tin mỏi không | xem §2.5 | khai trước ở T0, kèm mức phát hiện tối thiểu |
| **W6** *(thăm dò, sau tuần 7)* | Synergy 6 cơ có thêm gì không | **ngoài mọi họ, ngoài điều khoản dừng** | khai trước ở T0 |

Quy tắc chung: bảng **ba cột naive / bộ đếm / mô hình**, kèm RMSE tuyệt đối và cột pipeline · mẫu số chính là **naive**, **phân tầng theo N_total** ở mọi phép so xuyên tải · mọi kiểm định qua `verdict()` với `expected_sign`, Holm trong họ · chọn đặc trưng **in-fold**.

---

## §4. GÓI CÔNG VIỆC

### T0 — `DECISION_NOTES_wsd_scope.md` · **chặn mọi thứ khác** · tuần 1

Đủ 8 mục §10.2 cho W0–W3, W5, T2b, W6. Khoá **trước** mô hình đầu tiên.

Ngoài 8 mục chuẩn, phải khoá:
- Rep = **1 chu kỳ 3.0 s**, phân đoạn trên **trục gyro có dấu**; `min_rep_s=2.0`, `max_rep_s=4.5` (lấy từ metronome, không từ dữ liệu).
- Loại trial khi `|dur_EMG − borg_len| > 10 s`. Ngưỡng suy từ **cơ chế** (Borg lấy mẫu mỗi 10 s). *(Khai minh bạch: tôi đã biết trước có đúng 1 trial vượt ngưỡng — task3_55i subject 27.)*
- **GT2** (bỏ k ≤ 3 khỏi cả train lẫn test).
- Phạm vi cơ: **cả 6 cơ, không chọn lọc** — đóng sẵn đường thoát §2.
- `expected_sign` từng kiểm định; ngưỡng **dịch tương đối tối đa** của jackknife 34 (§10.7 mục 2).
- Họ: **H-ANCHOR** (W0), **H-COUNT-W** (W1), **H-LOAD** (W2a, W2b), **H-RIR** (W5), **H-DRIFT** (T2b). W6 ngoài mọi họ.
- **Câu phát biểu biến trung gian** của §2.4, nguyên văn.
- **Ngưỡng lực tối thiểu của W2b** và **luật rẽ nhánh G2** — xem T7.
- **Mức trôi nhỏ nhất phát hiện được** của T2b — xem §2.5.
- Điều khoản dừng: sau W0–W3 cộng **tối đa một** lát cắt đủ 5 điều kiện §10.5, WSD đóng. **W6 nằm ngoài điều khoản này.**

---

### T1 — Loader + inventory · tuần 1

`wsd_loader.py`, `wsd_inventory.py` → `data/processed/wsd_trial_inventory.csv` (204 hàng).

Schema khớp `per_cycle_features_v2b.csv`: `subject, trial, muscle, movement_type, rep_idx, N_total, FCF, RIR, RIR_clipped, rep_duration_s, rep_start_s` + đặc trưng. Cột riêng WSD: `load_pct`, `load_N`, `movement`, `group`, `task_position`, `time_since_anchor`.

**Assert:** 204 trial · 0 file thiếu · 6 kênh cùng độ dài · `|dur_EMG − dur_IMU| ≤ 0.02 s` · file output **chưa tồn tại**.

---

### T2 — Phân đoạn rep · tuần 1–2 · **cổng G1**

`wsd_rep_segmentation.py`. Trục gyro cánh tay trên phương sai lớn nhất → bandpass 0.08–2.5 Hz → đỉnh `distance=2.0 s`, `prominence=0.5·std`. **Không dùng `norm`.**

**G1, khai bằng số:**
1. `|N_gyro − N_EMG|/N ≤ 0.10` ở **≥ 90%** trial. *(Đo sơ bộ 48 trial: **93.8% đạt**, trung vị 2.7% — ngưỡng này khả thi.)*
2. IQR chu kỳ rep trong trial ≤ 0.40 s. *(Sơ bộ 63.2%. Xem §2.5 — phần lớn phần trượt có thể là nhiễu ước lượng; nếu nới thì ghi lý do vào note **trước** khi chạy bản chính.)*

Kiểm mắt 10% trial (21 trial), **seed cố định**, lưu `data/results/wsd_repseg_check/`.

**Dự phòng nếu G1 trượt:** **lưới thời gian cố định 3.0 s** neo từ đầu trial. Giữ nguyên thiết kế theo rep, rẻ hơn phương án hạ xuống mức trial của kế hoạch tổng. Khai trước, và nếu dùng thì ghi vào cột pipeline.

### T2b — Trôi khỏi nhịp · tuần 2 · **chỉ sau khi T0 khoá**

Theo §2.5. Ba việc, đúng thứ tự: (a) đo sàn nhiễu **trong cùng một cảm biến**; (b) nếu sàn nhiễu < mức khai trước, mới đo `|T_rep(k) − 3.0|` theo FCF; (c) nếu sống, đóng gói thành **`count_time_drift`**, một đối thủ riêng, **không** trộn vào đặc trưng sEMG.

**Nghĩa vụ giao diện:** `count_time_drift` lấy từ IMU nên nó là đại lượng **phải chạy trên chip**. Nếu T2b qua cổng thì Bình phải cài thêm phần này và **nội dung golden vectors đổi** — phải báo **ngay tại thời điểm qua cổng**, không đợi lúc viết bài, để không sửa firmware muộn. (T0 §6.4.)

---

### T3 — Bộ đặc trưng v3 (IIR nhân quả) · tuần 2

`build_features_wsd_v3.py` → `data/processed/wsd_per_rep_features_v3.csv` (**file mới**).

- 54 đại lượng như v2b: 12 `F0_COLS` + 42 `EXTRA_BASE_COLS`.
- **IIR nhân quả** (`sosfilt`, **không** `filtfilt`) 20–450 Hz.
- **Ngưỡng ZC/SSC/WAMP lấy từ rep neo, không từ cả trial.** Trên Zenodo `compute_trial_thresholds` dùng σ toàn trial; biên độ tăng khi mỏi nên σ_trial mang thông tin về N_total — kênh rò rỉ. Làm đúng ngay từ đầu, ghi là khác biệt có chủ ý so với v2b.
- N1-A: ngưỡng và neo lấy từ **trial MVIC**.

**Assert:** tái chạy khớp 1e-9 từng fold · so với CSV dùng `float_precision="round_trip"` · output chưa tồn tại.

**Giao Bình:** golden vectors — raw kèm **toàn bộ 54** đại lượng (nhóm đổi theo fold).

---

### T4 — Nhãn và đối thủ · tuần 2

`FCF = rep_idx/N_total`; `RIR = N_total − rep_idx`; `RIR_clipped = min(·,10)`.

Đối thủ khai trước, tất cả tính được lúc suy luận: **naive · count_k · count_time · count_k_load · count_k_load_mv · count_extrap** (ngoại suy N_total theo tải từ train — thiếu nó thì W2 thắng quá dễ) · **count_time_drift** nếu T2b sống.

naive tính **riêng từng fold** và **trên đúng tập hàng đang chấm**.

---

### T5 — Mô phỏng chỉ nhãn · tuần 2 · **sau khi T0 khoá**

`sim_wsd_labels.py`. Chạy trên phân bố N thật, **không đụng sEMG**. *(Tôi đã dừng ở sàn naive §1.4 và cố ý không tính trước count_k/count_k_load, vì đó thuộc chính câu hỏi nghiên cứu.)*

---

### T6 — W1 · tuần 3

LOSO **34 fold**. Bảng ba cột, phân tầng N_total. mRMR **in-fold**. RF(200, 10, seed=42), lọc IQR per-muscle — giữ nguyên để so được với Zenodo.

Cấu hình: naive · count_k · count_time · count_k_load · **F0** · **N1-A** · **N1-B** · **G-sel** · **control nhãn xáo** cho mọi cấu hình sEMG.

---

### T7 — W2a + W2b · tuần 3–4 · **cổng G2**

**W2a:** lồng LOSO × bỏ mức tải, train 35+45, test 55.

**W2b — cỡ mẫu đã đo, và nó quyết định thiết kế.** Ba phương án ghép cặp, đo trên dữ liệu thật:

| phương án | fold test được (IR / ER) | trial giữ lại | hàng train/fold |
|---|---|---|---|
| band P25–P75 | **0 / 0** | **rỗng** | — |
| band P10–P90 | 12 / 13 | 29% / 50% | — |
| band min–max | 23 / 25 | 83% / 85% | lớn, nhưng band phụ thuộc 1 trial cực trị (q=0.05 → còn 16/18) |
| **caliper ±20% N** | **31 / 30** | — | **trung vị 2 316** (IR), 2 100 (ER) |

*(Đối chiếu: W2a không ghép cặp có **12 450** hàng train/fold ở IR.)*

→ **Chọn caliper ±20% làm thiết kế chính** (giữ được 31/30 fold). Nhưng nó làm tập train co **~5.4 lần**, nên bắt buộc có **nhánh đối chứng khớp cỡ train**: chạy lại W2a với tập train **lấy mẫu con về đúng cỡ** của caliper. Không có nhánh này thì hiệu ứng khử nhiễu lẫn với hiệu ứng ít dữ liệu — đúng cái bẫy của phép tách A/B/C ở §2.

→ **Ngưỡng lực tối thiểu, khai trong T0: ≥ 25 fold test mỗi động tác.** Dưới ngưỡng ⇒ W2b **INCONCLUSIVE theo thiết kế**, ghi vào bài như vậy, không diễn giải tiếp.

**Luật rẽ nhánh G2** (kín cả ba trường hợp, không để khoảng trống):

| W2a | W2b | Nhánh bài |
|---|---|---|
| CONFIRMED | CONFIRMED | **Bài độ bền.** sEMG bền trước dịch chuyển tải; lặp lại K2 với cơ chế đã tách |
| CONFIRMED | phẳng / REVERSED | **Bài phương pháp.** Phát biểu: hiệu ứng là về **độ dài set**, không tách được khỏi tải trên dataset này (§2.4) |
| CONFIRMED | **INCONCLUSIVE do thiếu lực** | **Bài phương pháp**, và ghi rõ W2b thiếu lực **theo thiết kế**, kèm bảng cỡ mẫu ở trên. Không được đọc như ủng hộ W2a |
| không CONFIRMED | — | **Bài phương pháp** |

Nhánh **control chạy song song ở mọi tầng** (§10.5 điều kiện 5). Báo cả RMSE tuyệt đối lẫn "hơn naive", naive tính lại **trong từng tầng**. Đưa `group` và `task_position` vào phân tích.

---

### T8 — W3, cơ chế K3 · tuần 4

Khoảng cách sEMG − count_k so với sEMG − count_k_load, ở W1 và W2. Dự đoán §10: nếu K3 đúng thì khoảng cách **co lại** khi bộ đếm biết tải.

---

### T9 — W5, RIR · tuần 4 · **đồng-chính**

Thiết kế kiểu §8: **test cố định, chỉ đổi tập train** — không cắt bin theo biến mục tiêu (bài học §5). Tiêu chí §9: MAE(RIR) bằng rep, sEMG vs mô hình chỉ có k + tải, **cùng learner**, ghép cặp theo subject, CI cluster. Mức ngưỡng khai trong T0, không lấy từ số Zenodo.

---

### ~~T11 — Cross-dataset 2 cơ delta~~ · **BỎ**

Không làm, và không để ngỏ. Lý do: mô hình sẽ train trên đặc trưng **lọc nhân quả, ngưỡng từ neo, 1000 Hz**, rồi chấm lên artifact đóng băng **lọc `filtfilt`, ngưỡng từ cả trial, 1259 Hz**. Thất bại sẽ **không phân biệt được** "mô hình không tổng quát" với "hai pipeline khác nhau". Một phép thử mà kết quả âm không diễn giải được thì không đáng tiêu một suất của điều khoản dừng.

*(Giữ ghi chú này trong bài ở phần Limitations: hai dataset có chung delta trước/sau, nhưng khác fs, khác bộ lọc, và delta đổi vai trò giữa cuốn tạ và xoay vai.)*

---

### T10 — W6, synergy 6 cơ · **sau tuần 7** · ngoài mọi họ, **ngoài điều khoản dừng**

Lùi khỏi tuần 5 vì trùng lúc HIL cần hỗ trợ, mà synergy **không chạy được trên thiết bị đích**.

Ba ràng buộc khai trước: (1) trọng số synergy fit **in-fold trên subject train** hoặc chỉ trên rep neo — fit cả trial là dùng dữ liệu tương lai; (2) **ADS1292R có 2 kênh**, synergy cần 6 ⇒ **thăm dò cơ chế / cận trên**, không phải đặc trưng thiết bị; (3) vẫn qua **bảng ba cột**.

---

### T12 — Thống kê · xuyên suốt

CI **cluster bootstrap theo subject 10 000 lần** · **jackknife đủ 34**, khai trước ngưỡng **dịch tương đối tối đa** (§10.7) · **Holm trong họ** · mọi phán quyết qua `verdict()` kèm **REVERSED** · ưu tiên **cặp số thật-vs-control** hơn p-value, phần trừ control gọi là **ước lượng cận trên** · **assert số hàng, số cột, số fold của mọi cấu hình trước khi in phán quyết**.

### T13 — `TRANSFER_CHECKLIST.md` · tuần 1

Mỗi quyết định đã khoá ở Zenodo → *chuyển nguyên vẹn / chạy lại / không áp dụng*, thêm cột **"áp dụng cho WSD"**.

---

## §5. LỊCH

| Tuần | Việc |
|---|---|
| 1 | T0, T1, T13 |
| 1–2 | T2 (**G1**) → **T2b** *(bắt buộc sau khi T0 khoá — xem §8.5 của T0)* → T3 |
| 2 | T4, T5 |
| 3 | T6 (W1) |
| 3–4 | T7 (**G2**: W2a + W2b + nhánh khớp cỡ train), T8 |
| 4 | T9 (W5, RIR) |
| 5–7 | hỗ trợ HIL (W4) |
| sau 7 | T10 (W6, nếu còn thời gian) |
| 8–10 | viết bài |

**Đường găng:** T0 → T2/G1 → T3 → T7/G2.

**Chi phí:** 25 848 hàng GT2 × 34 fold ≈ **6–7× mỗi cấu hình** so với Zenodo. mRMR in-fold × 34 fold là phần đắt nhất; cache theo fold vào `data/results/cache/`.

---

## §6. RỦI RO

| Rủi ro | Hệ quả | Xử lý |
|---|---|---|
| **W2b thiếu lực** | G2 treo vào một phép thử không kết luận được | Ngưỡng ≥25 fold + **luật rẽ nhánh G2 kín ba trường hợp** (T7) |
| **Ghép cặp cắt luôn cơ chế** | Đọc nhầm "phẳng" thành "không có hiệu ứng tải" | Câu phát biểu §2.4 khoá trong T0 **trước** khi chạy |
| Caliper làm train co 5.4 lần | Hiệu ứng khử nhiễu lẫn với ít dữ liệu | Nhánh đối chứng **khớp cỡ train** |
| N1-A mã hoá vị trí task | W0 thắng vì lý do sai | Nhánh có `time_since_anchor` + control (§2.3 mục 2) |
| N1-A ≠ neo WP4 | Kết luận bị viết mạnh hơn bằng chứng | §2.3 mục 3, giới hạn phát biểu |
| T2b sàn nhiễu > hiệu ứng | Mất N3 duy nhất trên WSD | INCONCLUSIVE **theo thiết kế**, khai trước (§2.5) |
| G1 trượt | Chậm đường găng | Lưới thời gian 3.0 s |
| Failure = Borg 20 chủ quan | Nhãn khác định nghĩa nhóm | Nêu rõ Methods; **không gộp nhãn hai dataset** |
| `group` trộn với tải | W2 đo mỏi tích luỹ | `task_position` vào mọi mô hình T7 |
| Muốn thêm lát cắt sau khi thua | Đường thoát | **Tối đa một** lát cắt, đủ 5 điều kiện §10.5 |

---

## §7. VIỆC ĐẦU TIÊN

Viết `DECISION_NOTES_wsd_scope.md` (T0) và khoá. Mọi con số ở §1 thuộc loại "bị ép cơ học" nên được phép biết trước, nhưng **không** con số nào nói gì về quan hệ sEMG ↔ nhãn. Riêng T2b đã chạm ranh giới đó nên chưa chạy. Giữ ranh giới cho tới khi note khoá.
