# DECISION NOTE — PHẠM VI WSD4FEDSRM (W0, W1, W2a, W2b, W3, W5, T2b, W6)

**Ngày khoá:** 2026-09-18 · **Nhánh:** `tri` · **Người viết:** Trí
**Kế hoạch nguồn:** `KE_HOACH_TRIEN_KHAI_WSD_tri.md` v2
**Khuôn:** §10.2 của `TONG_HOP_NOI_BO_giai_doan_Zenodo.md`, đủ 8 mục

> **TRẠNG THÁI: KHOÁ.** Từ thời điểm này, chỉ được **nối thêm** mục §9 (kết quả). Không sửa §1–§8. Nếu phần khai trước hoá ra sai, **ghi lại chỗ sai** ở §9 thay vì sửa §1–§8 (bài học §5 Zenodo).
>
> **Chưa có mô hình nào chạy trên tín hiệu sEMG của WSD tại thời điểm khoá.** Các con số đã biết trước đều thuộc §5 (bị ép cơ học).

**Nhật ký sửa:** *(chỉ ghi, không xoá)*
- 2026-09-18 — bản khoá đầu tiên.

---

## §1. CÂU HỎI, VÀ VÌ SAO ĐÁNG HỎI LÚC NÀY

Giai đoạn Zenodo đóng với năm kết luận K1–K5. Cái còn sống là **K2** (sEMG bền hơn bộ đếm khi phân bố độ dài set dịch chuyển) và cái chặn đường là **K1** (không cấu hình sEMG nào hơn bảng tra theo (k, cơ) ở điều kiện bình thường) cùng **K3** (thông tin sEMG gần trùng với "đây là bài tập nào").

WSD4FEDSRM đáng hỏi lúc này vì ba lý do độc lập với mọi con số sẽ thấy:

1. **Mức tải là biến có kiểm soát**, mỗi người tập cả 3 mức với cùng 6 cơ — trên Zenodo, dịch chuyển dải N_total bị trộn không gỡ được với dịch chuyển cơ (§6, ràng buộc 3).
2. **Có trial MVIC cho cả 34 subject**, tức lần đầu nhóm kiểm được **neo ngoài set** (phương án A) mà §7 đã khoá cho WP4 nhưng chưa từng đo trên dữ liệu thật.
3. **Trần RIR nhẹ hơn hẳn Zenodo** (53.6% so với 88.5% chạm trần), nên đây là lần đầu nhóm chấm được **chính tiêu chí quyết định mà §9 đã khoá** là MAE(RIR) tính bằng rep.

Câu hỏi chính **không** còn là "N1 có lặp lại không", mà là: **sEMG có bền hơn bộ đếm khi mức tải dịch chuyển không, và phần bền đó có tách được khỏi việc set ngắn đi không.**

---

## §2. THIẾT KẾ ĐẦY ĐỦ

### 2.1. Dữ liệu và đơn vị

| Hạng mục | Giá trị khoá |
|---|---|
| Dataset | WSD4FEDSRM, 34 subject × 6 task = 204 trial |
| Cơ | **cả 6, không chọn lọc** (pectoralis major, anterior deltoid, infraspinatus, posterior deltoid, upper trapezius, latissimus dorsi) |
| Rep | **1 chu kỳ đầy đủ = 3.0 s**; phân đoạn trên **trục gyro cánh tay trên có dấu** (trục phương sai lớn nhất), bandpass 0.08–2.5 Hz, `distance=2.0 s`, `prominence=0.5·std`, `min_rep_s=2.0`, `max_rep_s=4.5` |
| **Cấm** | **không phân đoạn trên `norm` gyro** — \|ω\| có 2 đỉnh mỗi rep, sẽ đếm gấp đôi |
| Loại trial | `\|dur_EMG − length_of_trial(Borg)\| > 10 s`. Ngưỡng suy từ **cơ chế** (Borg lấy mẫu mỗi 10 s). *Khai minh bạch: đã biết trước có đúng 1 trial vượt — task3_55i subject 27, lệch −41.1 s.* |
| Giao thức chấm | **GT2** — bỏ rep `k ≤ 3` khỏi **cả train lẫn test** |
| Nhãn | `FCF = rep_idx/N_total`; `RIR = N_total − rep_idx`; `RIR_clipped = min(·, 10)` |
| Đơn vị độc lập | **subject** (34), không phải rep |

### 2.2. Đặc trưng

Bộ **v3**: 54 đại lượng nền như v2b (12 `F0_COLS` + 42 `EXTRA_BASE_COLS`), nhưng:
- **Lọc IIR nhân quả** (`sosfilt`, **không** `filtfilt`) 20–450 Hz.
- **Ngưỡng ZC/SSC/WAMP lấy từ rep neo, không từ cả trial.** (Trên Zenodo `compute_trial_thresholds` dùng σ toàn trial; biên độ tăng khi mỏi nên σ_trial mang thông tin về N_total — kênh rò rỉ. Khác biệt có chủ ý so với v2b, ghi vào cột pipeline.)

Biến thể neo:
- **N1-A** — neo từ **trial MVIC** của đúng động tác (ngoài working set). **Cấu hình chính.**
- **N1-B** — neo từ 3 rep đầu của chính trial. **Đối chứng.**
- **F0** — thô, không neo.
- **G-sel** — nhóm chọn **in-fold** bằng mRMR trên tập train của fold.

### 2.3. Learner, mẫu số, bất định

| Hạng mục | Giá trị khoá |
|---|---|
| Learner | `RandomForestRegressor(n_estimators=200, max_depth=10, random_state=42)` |
| Lọc ngoại lai | IQR Tukey per-muscle, `min_reps=10` |
| Chọn đặc trưng | **in-fold**, mRMR, k=12 nhóm |
| Đánh giá | LOSO **34 fold**; RMSE theo fold; trung bình **không trọng số** |
| **Mẫu số chính** | **naive**, tính **riêng từng fold** và **trên đúng tập hàng đang được chấm** |
| Mẫu số phụ | bộ đếm (bắt buộc có mặt ở mọi bảng) |
| CI | **cluster bootstrap theo subject, 10 000 lần**, seed 42 |
| Jackknife | **đủ 34 subject** |
| Hiệu chỉnh đa so sánh | **Holm step-down trong họ** |

### 2.4. Đối thủ — tất cả tính được tại thời điểm suy luận

`naive` · `count_k` · **`count_time`** (giây đã trôi) · `count_k_load` · `count_k_load_mv` · **`count_extrap`** (ngoại suy N_total theo tải, học từ train) · `count_time_drift` (**chỉ nếu T2b qua cổng**).

`count_time` bắt buộc có mặt vì nhịp bị metronome khoá nên `k ≈ t/3.0` — bộ đếm và đồng hồ là **cùng một biến** (xem §5).

### 2.5. **KHOÁ Q1 — caliper ghép cặp ở mức nào, quanh N nào**

> **Caliper là ±20% quanh N_total của TỪNG TRIAL TEST**, không phải quanh trung vị dải.

Cụ thể, cho mỗi trial ở mức tải 55% của subject *s*:
- `caliper = [0.8·N_test, 1.2·N_test]`
- `train = {trial ở mức 35% hoặc 45%} ∩ {subject ≠ s} ∩ {N ∈ caliper}`
- Điều kiện hợp lệ: train phải có **≥1 trial ở 35% VÀ ≥1 trial ở 45%**.

**Bốn hệ quả, khoá cùng:**

1. **Mỗi trial test có một mô hình riêng** → đây là **leave-one-trial-out**, không phải LOSO thường. Số mô hình = số trial test hợp lệ = **31 (IR) + 30 (ER) = 61**.
2. **`naive` phải tính lại cho từng caliper**, vì tập train đổi theo từng trial test. Cột naive trong bảng là trung bình **không trọng số** qua các trial test.
3. **Chi phí đã đo, và nó RẺ HƠN W2a:** 61 mô hình so với 68; **139 566** hàng-train tích luỹ so với **628 650** của W2a, tức **0.22×**. Cái tăng là **số lần chạy mRMR** (61 thay vì 68 — vẫn không tăng), nhưng mỗi lần trên dữ liệu nhỏ hơn ~5 lần. *Dự đoán "chi phí cao hơn nhiều" là sai, và điều đó được ghi ở đây trước khi chạy.*
4. **Điểm yếu phải in kèm:** tập test mỗi fold chỉ còn trung vị **136 hàng (IR)** và **77 hàng (ER)**, nên RMSE từng fold rất nhiễu. Kết luận **chỉ** đọc ở mức gộp qua cluster bootstrap theo subject (31/30 cụm), **không** đọc theo fold lẻ, và **không** dùng quy tắc đếm fold kiểu "thắng ở x/y fold" (bài học §10.7 mục 1).

**Độ nhạy khai trước:** chạy thêm **±15%** và **±25%**, báo cả ba. **Kết luận chính chỉ lấy từ ±20%.** Ba mức đã biết trước cho 27/26, 31/30, 31/30 fold — biết trước vì đó là đếm cỡ mẫu, thuộc §5.

### 2.6. **KHOÁ Q2 — nhánh đối chứng là một BỘ BA, không phải một cặp**

Đo trong **không gian RMSE** vì RMSE cộng được (GO và "hơn naive" thì không — §2 Zenodo). Dùng lại đúng công cụ tách A/B/C.

| dòng | cấu hình | cỡ train | phân bố N của train |
|---|---|---|---|
| **A** | W2a đầy đủ | ~12 450 hàng/fold | **rộng** (nguyên vẹn) |
| **B** | W2a **lấy mẫu con về đúng cỡ caliper** | ~2 316 hàng/fold | **rộng** (giữ nguyên histogram N của A) |
| **C** | caliper ±20% | ~2 316 hàng/fold | **hẹp** (theo caliper) |

- **B − A = hiệu ứng cỡ tập train.**
- **C − B = hiệu ứng thu hẹp phân bố N** — đây mới là đại lượng trả lời câu hỏi W2b.
- `C − A` chỉ là phép cộng kiểm tra, **không** đọc như một kiểm định (bài học §2 Zenodo).

**B phải lấy mẫu con có phân tầng để giữ nguyên histogram N của A**, không lấy mẫu ngẫu nhiên đơn giản. Chạy **20 seed** cho B, báo trung bình và độ tán, để một lần bốc xui không thành kết luận.

### 2.7. **KHOÁ Q3 — `time_since_anchor`**

`time_since_anchor` tăng đơn điệu theo `task_position`, mà `task_position` lại tương quan với mức tải theo thiết kế `group`. Nên nó **vừa là biến kiểm, vừa tự nó dự đoán được** — nếu đưa vào mô hình sEMG nó có thể thành một `count_time` cấp buổi.

Khoá:
1. Nó **chỉ xuất hiện ở nhánh chẩn đoán** để kiểm rủi ro 2 của N1-A. **Không** nằm trong cấu hình headline.
2. Nếu bất kỳ lúc nào nó được đưa vào một mô hình, **bắt buộc chạy kèm một phiên bản bộ đếm dùng chính nó** (`count_time_session`), và so với nó.
3. Mọi bảng có nó phải ghi rõ ở cột pipeline.

### 2.8. Biến đưa vào phân tích bắt buộc

`group`, `task_position` (các mức tải làm trong cùng buổi, nghỉ 10 phút → mỏi tích luỹ trộn với mức tải), `movement` (IR/ER), `load_pct`, `load_N` (= %MVIC × MVIC_mean của đúng động tác).

---

## §3. HỌ GIẢ THUYẾT, `expected_sign`, HIỆU CHỈNH

Holm step-down **trong từng họ**. Mọi phán quyết đi qua `verdict()` với `expected_sign` khai rõ, không có giá trị mặc định, và trạng thái **REVERSED** phải được in ra chứ không nuốt.

Quy ước dấu: `delta = RMSE(đối thủ) − RMSE(mô hình)`, nên **dương = mô hình tốt hơn**.

| Họ | m | Kiểm định | `expected_sign` |
|---|---|---|---|
| **H-ANCHOR** (W0) | 2 | A1: `RMSE(N1-B) − RMSE(N1-A)` | **+1** |
| | | A2: `RMSE(F0) − RMSE(N1-A)` | **+1** |
| **H-COUNT-W** (W1) | 3 | C1: `RMSE(count_k_load) − RMSE(G-sel)` | **−1** *(dự đoán bộ đếm thắng, K1)* |
| | | C2: `RMSE(count_k) − RMSE(count_time)` | **0 → dùng khoảng tương đương**, xem §4 |
| | | C3: `RMSE(G-sel_ctrl) − RMSE(G-sel)` | **+1** |
| **H-LOAD** (W2a, W2b) | 3 | L1: `RMSE(count_k_load) − RMSE(G-sel)`, điều kiện bỏ tải | **+1** *(K2)* |
| | | L2: `C − B` (hiệu ứng thu hẹp N) | **−1** *(thu hẹp N làm mất lợi thế)* |
| | | L3: `B − A` (hiệu ứng cỡ train) | **−1** |
| **H-RIR** (W5) | 2 | R1: `MAE(count_k_load) − MAE(G-sel)` | **+1** |
| | | R2: `MAE(count_k) − MAE(G-sel)` | **+1** |
| **H-DRIFT** (T2b) | 1 | D1: độ dốc `\|T_rep − 3.0\|` theo FCF | **+1** |

**Ngoài mọi họ, không hiệu chỉnh, không kể như phát hiện:** W3 (mô tả cơ chế K3), W6 (synergy), mọi nhánh chẩn đoán, mọi độ nhạy caliper ±15%/±25%.

**C2 không có chiều kỳ vọng** vì `count_k` và `count_time` được dự đoán là **cùng một biến**. Nó được chấm bằng **khoảng tương đương** khai ở §4, không bằng kiểm định một chiều.

---

## §4. DỰ ĐOÁN — cả tử lẫn mẫu, cho mọi cấu hình có nhiều đầu vào

> Quy tắc đã làm sai hai lần ở Zenodo (§6, §9): **dự đoán một tỉ số phải dự đoán cả tử lẫn mẫu**, và **dự đoán cho một cấu hình có nhiều đầu vào phải tính đến mọi đầu vào**.

Thang độ tin: **cao** = ngạc nhiên nếu sai · **trung bình** = nghiêng hẳn một bên · **thấp** = hơn tung đồng xu một chút.

### 4.1. Mẫu số (dự đoán riêng, vì nó đổi theo tập hàng)

| Đại lượng | Dự đoán | Độ tin |
|---|---|---|
| `naive` gộp, GT2, 6 cơ | **25.7%** (đã tính giải tích, §5) | ép cơ học |
| `naive` trên tập 55% (N nhỏ hơn) | **23–25%**, **thấp hơn** naive gộp | cao |
| `naive` trong caliper | **24–26%**, và **đổi theo từng caliper** | trung bình |

### 4.2. W0 — neo ngoài set

| Đại lượng | Dự đoán | Độ tin |
|---|---|---|
| `RMSE(F0)` | 25–27% (≈ naive hoặc nhỉnh hơn chút) | trung bình |
| `RMSE(N1-B)` | **24–26%**, hơn naive **0–2pp**; neo gần như không giúp vì độ phủ 3/N trung vị 0.146 | trung bình |
| `RMSE(N1-A)` | **22–25%** | thấp |
| **A1** = `N1-B − N1-A` | **+1.5pp**, khoảng [−0.5, +4.0] | trung bình |
| A2 = `F0 − N1-A` | +2.0pp, [0, +5] | trung bình |

*Cơ sở:* §7 Zenodo đo lợi ích của neo sụt còn `+1.69pp [−1.45, +3.56]` ở độ phủ 0.119. WSD có 67.2% trial ở hoặc trên mức phủ đó.

### 4.3. W1 — điều kiện bình thường

| Đại lượng | Dự đoán | Độ tin |
|---|---|---|
| `RMSE(count_k)` | 20–23% | trung bình |
| `RMSE(count_time)` | **trong ±0.5pp của `count_k`** — đây là **khoảng tương đương của C2** | **cao** |
| `RMSE(count_k_load)` | 18–21% | trung bình |
| `RMSE(G-sel)` | 23–26% | trung bình |
| **C1** = `count_k_load − G-sel` | **âm, −2 đến −6pp** (bộ đếm thắng) | **cao** (K1) |
| C3 = `G-sel_ctrl − G-sel` | dương, +1 đến +3pp | trung bình |

### 4.4. W2a / W2b — dịch chuyển tải

| Đại lượng | Dự đoán | Độ tin |
|---|---|---|
| `count_k_load` hơn naive, điều kiện bỏ tải | **âm, −5 đến −20%** | trung bình |
| `G-sel` hơn naive, điều kiện bỏ tải | **dương, 0 đến +10%** | trung bình |
| **L1** (W2a) | **dương, +3 đến +8pp** | trung bình |
| **L3** = `B − A` (cỡ train) | **âm, −1 đến −4pp** | trung bình |
| **L2** = `C − B` (thu hẹp N) | **âm, và độ lớn ≥ một nửa L1** | **thấp** |
| L1 đo lại trong caliper (tức ở C) | **≤ một nửa L1 ở W2a** | thấp |

**Dự đoán nêu rõ:** phần lớn hiệu ứng W2a là **dịch chuyển độ dài set**, không phải dịch chuyển tải. Nếu L2 nhỏ và L1-trong-caliper vẫn lớn thì dự đoán này **sai**, và đó là bằng chứng mạnh cho hiệu ứng tải thật.

### 4.5. W5 — RIR, và **MỨC QUYẾT ĐỊNH**

| Đại lượng | Dự đoán | Độ tin |
|---|---|---|
| `MAE(naive)` | 2.3–2.8 rep | ép cơ học |
| `MAE(count_k_load)` | 1.8–2.4 rep | trung bình |
| `MAE(G-sel)` | 1.9–2.5 rep | thấp |
| **R1** = `count_k_load − G-sel` | **−0.1 đến +0.3 rep** | thấp |

> **MỨC QUYẾT ĐỊNH, khoá tại đây:** sEMG được coi là **vượt** đối chứng bộ đếm biết tải khi **R1 ≥ +0.25 rep VÀ CI 95% không chứa 0**.
>
> **Mức này lấy từ tính khả dụng, không lấy từ số Zenodo** (§9 cấm lấy từ Zenodo): đơn vị hành động nhỏ nhất của người tập là **1 rep** (dừng set sớm/muộn một rep), và 0.25 rep là một phần tư đơn vị đó — đủ nhỏ để không phải mức trang trí, đủ lớn để không phải nhiễu. Đây là **một phán đoán**, được ghi ra để sau này phê phán được, chứ không phải một đại lượng suy ra được.

### 4.6. T2b — trôi khỏi nhịp

| Cổng | Mức khoá |
|---|---|
| **Cổng sàn nhiễu** | IQR phần dư chu kỳ rep, đo **trong cùng một cảm biến** (nhất quán hai trục hoặc split-half), phải **≤ 0.05 s** |
| **Hiệu ứng tối thiểu** | `\|T_rep − 3.0\|` chênh **≥ 0.10 s** giữa ngũ phân vị FCF đầu và cuối |
| Nếu cổng sàn nhiễu trượt | **INCONCLUSIVE theo thiết kế**, dừng, ghi vào bài như vậy |

*Cơ sở:* phép so chéo gyro↔EMG cho IQR lệch thời điểm **0.50 s**, lớn hơn cả biến thiên cần đo (0.30 s), vì đỉnh hoạt hoá EMG và đỉnh vận tốc góc là hai sự kiện vật lý khác nhau lệch pha nhau. Phép đó **không dùng làm sàn nhiễu được**, nên cổng phải đo trong cùng một cảm biến.

### 4.7. Dự đoán có thể sai và tôi chấp nhận trước

Bảng điểm §10.8 Zenodo cho thấy tỉ lệ dự đoán đúng của cả nhóm lẫn agent đều thấp. Dự đoán ở §4 này **không** phải điều kiện để kết quả được công bố; chúng tồn tại để đo mức độ trực giác của nhóm và để chặn việc đọc kết quả theo chiều có lợi.

---

## §5. ĐẠI LƯỢNG BỊ ÉP CƠ HỌC — loại khỏi mọi họ, không kể như phát hiện

Đã biết trước khi khoá note. Chúng buộc phải ra như vậy bất kể giả thuyết nào đúng.

| # | Đại lượng | Giá trị | Vì sao bị ép |
|---|---|---|---|
| 1 | Rep = 3.0 s, cadence 20 rep/phút | T=2.99 s | metronome 40 bpm, 2 nhịp/rep |
| 2 | `N_total ≈ dur/3.0` | — | hệ quả của (1) |
| 3 | `count_time ≈ count_k` | — | hệ quả của (1); **sự gần bằng nhau của chúng KHÔNG phải phát hiện** |
| 4 | `naive` GT2 gộp | 25.66% | số học trên phân bố N |
| 5 | `naive` tăng theo N | 17.70% (N≤10) → 27.37% (N>50) | số học |
| 6 | % chạm trần RIR | 53.6% | số học |
| 7 | Độ phủ neo 3/N | trung vị 0.146, max 0.600 | số học |
| 8 | N_total giảm theo mức tải | IR 37.5→26→22; ER 20.5→17.5→14 | giao thức: tải nặng → Borg 20 sớm hơn |
| 9 | IQR N_total ba mức tải **không giao nhau** | band P25–P75 rỗng | hệ quả của (8) |
| 10 | Caliper làm tập train co ~5.4 lần | 12 450 → 2 316 hàng/fold | hệ quả của (9) |
| 11 | Số fold caliper theo độ rộng | 27/26, 31/30, 31/30 | đếm cỡ mẫu |
| 12 | Toàn vẹn dữ liệu | 204/204 trial, 0 file thiếu, đồng bộ ≤10 ms | kiểm tra file |

**Hệ quả phát biểu, khoá:** không được viết "phát hiện rằng bộ đếm rep và đồng hồ tương đương trên WSD" — đó là (3), bị ép bởi metronome. Không được viết "phát hiện rằng set ngắn lại khi tải nặng" — đó là (8), thuộc giao thức.

---

## §6. PHẠM VI CẤP PHÉP — kết quả này được đổi cái gì

### 6.1. Được phép đổi

| Kết quả | Được đổi |
|---|---|
| W0 CONFIRMED | Chọn N1-A làm bộ đặc trưng chính cho mọi phân tích WSD sau đó; **và chỉ được phát biểu ở mức "neo ngoài set có lý"** |
| W2b (L2) | Chọn nhánh bài theo bảng G2 ở §6.3 |
| W5 vượt mức §4.5 | Đưa RIR lên làm kết quả chính của bài |
| T2b qua cả hai cổng | Thêm `count_time_drift` vào cột bộ đếm của **mọi** bảng |

### 6.2. **KHÔNG** được đổi

1. **W0 thắng KHÔNG chứng minh giao thức neo của WP4.** Phương án A đã khoá cho WP4 là **set neo chuẩn hoá ở mức dưới cực đại**, còn MVIC là co đẳng trường tối đa. Khác loại. Được viết: "neo ngoài set có lý". **Không** được viết: "giao thức neo WP4 đã được xác nhận".
2. **Thắng ở W2b hay ở bất kỳ lát cắt nào KHÔNG khôi phục con số headline** và **không lật** phán quyết W1 ở mức tổng (§10.5 điều kiện 3).
3. **W2b phẳng KHÔNG có nghĩa là "không có hiệu ứng mức tải".** Ghép cặp N_total là **điều kiện hoá trên biến bị treatment tác động**: tải tác động lên FCF phần lớn **thông qua** N_total, nên giữ N cố định là cắt luôn cơ chế. Phát biểu đúng, nguyên văn:
   > **"Trên dataset này không tách được hiệu ứng mức tải khỏi hiệu ứng độ dài set."**
4. **INCONCLUSIVE không đồng nghĩa "bằng nhau".** Viết "chưa đủ bằng chứng", không viết "không có tác dụng". Với C3/H3 kiểu Zenodo: viết "không phân biệt được với sEMG xáo trộn khi đã có k", **không bao giờ** viết "sEMG không mang thông tin".
5. **Không mở lại Zenodo.** Cross-dataset 2 cơ delta đã **BỎ** (không phải để ngỏ): mô hình train trên đặc trưng lọc nhân quả / ngưỡng từ neo / 1000 Hz, chấm lên artifact đóng băng lọc `filtfilt` / ngưỡng cả trial / 1259 Hz — thất bại sẽ không phân biệt được "không tổng quát" với "hai pipeline khác nhau".
6. **Không đưa số P1/P2 (dual-head) vào bất kỳ bảng nào** cho tới khi nested LOSO được xác nhận.
7. **Danh sách đặc trưng nạp firmware không được báo kèm RMSE chạy lại trên chính nó.**

### 6.3. Luật rẽ nhánh G2 — khoá trước, kín cả bốn ô

| W2a (L1) | W2b (L2) | Nhánh bài |
|---|---|---|
| CONFIRMED | CONFIRMED | **Bài độ bền** — sEMG bền trước dịch chuyển tải, cơ chế đã tách |
| CONFIRMED | phẳng / REVERSED | **Bài phương pháp** — hiệu ứng là về **độ dài set**, không tách được khỏi tải (§6.2 mục 3) |
| CONFIRMED | **INCONCLUSIVE do thiếu lực** (< 25 fold/động tác) | **Bài phương pháp**, ghi rõ W2b thiếu lực **theo thiết kế** kèm bảng cỡ mẫu. **Không** được đọc như ủng hộ W2a |
| không CONFIRMED | — | **Bài phương pháp** |

### 6.4. Nghĩa vụ giao diện — báo ngay, không để muộn

**Nếu T2b qua cổng**, `count_time_drift` lấy từ IMU nên nó **là một đại lượng phải chạy trên chip**. Hệ quả: Bình phải cài thêm phần này và **nội dung golden vectors đổi**. Nghĩa vụ: **báo cho Bình ngay tại thời điểm T2b qua cổng**, không đợi tới lúc viết bài, để không phải sửa firmware muộn.

---

## §7. ASSERT BẮT BUỘC — phải đạt TRƯỚC khi in bất kỳ con số nào

> Ba bug diễn giải của phiên WP1b đều nằm ở đoạn **in kết quả**, không ở đoạn tính.

1. **Assert cấu trúc trước mọi phán quyết:** số hàng, số cột đặc trưng, số fold của **mọi** cấu hình đang so, in ra cạnh nhau. Hai cấu hình khác số hàng thì **không** được đặt cạnh nhau.
2. **`verdict()` bắt buộc**, `expected_sign` khai rõ, không mặc định; trạng thái **REVERSED** phải in.
3. **File output chưa tồn tại** — mọi script assert điều này trước khi ghi.
4. **Không ghi đè dữ liệu dẫn xuất đã có kết quả neo vào.** Đặc trưng WSD ghi ra `wsd_per_rep_features_v3.csv`; muốn đổi thì ghi bản mới.
5. **`float_precision="round_trip"`** khi so giá trị vừa tính với giá trị đọc từ CSV.
6. **Tái lập từng fold khớp 1e-9**; không khớp thì **dừng**, chẩn đoán, không nới thành dung sai.
7. **Nhánh control chạy song song ở MỌI tầng** của mọi lát cắt (§10.5 điều kiện 5).
8. **Kiểm neo:** với N1-A, assert không có rep nào của working set lọt vào cửa sổ neo; với N1-B, assert rep `k ≤ 3` bị loại khỏi cả train lẫn test.
9. **Jackknife đủ 34**, và khai kèm **dịch tương đối tối đa**.

> **NGƯỠNG JACKKNIFE, khoá:** một thành phần được gọi là **bền** khi bỏ bất kỳ subject nào cũng **giữ dấu VÀ dịch tương đối của điểm ước lượng ≤ 30%**. Dịch 30–50% → **bền có điều kiện**, phải ghi kèm subject gây ảnh hưởng nhất. Dịch > 50% → **không bền**, hạ mức claim.
>
> *Cơ sở:* trên Zenodo 13 subject, `C − B` mất **57%** điểm ước lượng khi bỏ riêng S7 mà quy tắc chỉ-xét-dấu vẫn gọi là "bền" (§10.7 mục 2). WSD có 34 subject nên đòn bẩy mỗi subject nhỏ hơn ~2.6 lần, vì vậy ngưỡng chặt hơn là hợp lý.

---

## §8. ĐIỀU KHOẢN DỪNG

1. Phạm vi WSD gồm đúng: **W0, W1, W2a, W2b, W3, W5, T2b**, cộng **tối đa MỘT** lát cắt bổ sung khai đủ **năm** điều kiện §10.5 (lý do viết trước và độc lập với kết quả đã thấy · vào bài bất kể chiều · thắng không khôi phục headline · dự đoán chiều cho cả hai phần · nhánh control ở mọi tầng). **Không có vòng tìm lát cắt thứ hai.** Sau đó WSD đóng như Zenodo.
2. **W6 (synergy) nằm NGOÀI điều khoản này** — thăm dò, ngoài mọi họ, chạy sau tuần 7, không tiêu suất lát cắt. Ba ràng buộc: trọng số fit **in-fold trên subject train** hoặc chỉ trên rep neo; **ADS1292R 2 kênh không chạy được synergy 6 cơ** nên đây là **thăm dò cơ chế/cận trên**, không phải đặc trưng thiết bị; vẫn qua bảng ba cột.
3. **T2b dừng ngay** nếu cổng sàn nhiễu (§4.6) trượt.
4. **W2b dừng ngay** nếu < 25 fold hợp lệ mỗi động tác, và rẽ theo ô 3 của bảng §6.3.
5. Thứ tự bắt buộc: **T0 (note này) → T1 → T2/G1 → T2b → T3 → T4/T5 → T6 → T7/G2 → T9**. T2b **không** được chạy trước khi note này khoá.

---

## §9. KẾT QUẢ — *chỉ nối thêm, không sửa §1–§8*

### §9.1 — T1, T2, T2b(a) · 2026-09-18 · pipeline `wsd_v3_* / T0-2026-09-18`

**T1.** 204 trial, 34 subject, 6 cơ. Đủ 4 assert §7: 0 file EMG thiếu; 6 kênh EMG lệch đúng 0 mẫu; `|dur_EMG − dur_IMU|` max 0.010 s; output chưa tồn tại. Loại 1 trial theo §2.1: **subject 27 task3_55i**, dur_EMG 80.91 s vs borg 122 s, lệch **−41.09 s**. Khớp điều đã khai trước. Còn **203 trial**.

**T2 — G1.** 203 trial, **4 530 rep**, seed 42.
- **ĐK1** `|N_gyro − N_EMG|/N ≤ 0.10`: **91.13% (185/203)**, ngưỡng ≥90% → **ĐẠT**, biên đúng **2 trial**. Wilson CI 95% **[86.42%, 94.32%]** — cận dưới **nằm dưới 90%**. rel_err trung vị **2.94%**, IQR [0.00%, 6.11%], p90 10.00%.
- **ĐK2** IQR chu kỳ rep ≤ 0.40 s: **69.0%**, IQR trung vị 0.330 s. **Không chấm được tại thời điểm chạy: §1–§8 không khoá ngưỡng tỉ lệ trial cho ĐK2.** Đây là lỗ hổng của phần khai trước, ghi lại thay vì sửa chỗ khai. **Đã xử lý bằng note riêng: `DECISION_NOTES_wsd_g1_dk2.md` — ĐK2 BỎ HẲN, G1 từ nay chỉ gồm ĐK1.**
- N_total trung vị **19.0**, dải [4, 67]. T_rep trung vị **3.010 s**.
- 18 trial trượt ĐK1 nghiêng về trial ngắn (N trung vị 13.5 so với 19.0 toàn bộ).
- **Biên 2 trial của ĐK1 phụ thuộc một subject:** subject 30 chiếm **5/18** trial trượt; nếu riêng subject này sạch thì tỉ lệ thành 93.6%. **KHÔNG loại subject 30 — đó là chọn sau khi thấy số.** Ghi vào đây để người đọc sau biết cổng đang mỏng ở chỗ nào.

**T2b(a) — cổng sàn nhiễu.** Nhất quán hai trục cùng một gyro, 4 297 rep ghép được. IQR phần dư **gộp 0.3400 s**, **trung vị theo trial 0.3800 s**; cổng §4.6 là ≤ 0.05 s. **TRƯỢT ở cả hai cách đọc**; chỉ 0.5% trial đạt.
→ **T2b INCONCLUSIVE theo thiết kế [§8.3].** Giả thuyết trôi nhịp **không được kiểm**, và **không được phát biểu là đã bác bỏ**.

**Khiếm khuyết của chính phép đo sàn nhiễu — phải ghi, không được lờ.** Phần dư hai trục đo sự bất đồng giữa trục phương sai lớn nhất và một trục **kém hơn**, nên sai số của trục kém nằm trọn trong con số. Bằng chứng nội tại: biến thiên quan sát được (0.330 s) **nhỏ hơn** sàn nhiễu ước lượng (0.380 s), trong khi về nguyên tắc biến thiên quan sát = biến thiên thật + nhiễu. Vậy **0.38 s là CẬN TRÊN của jitter trục chính, không phải ước lượng đúng của nó**. T2b vẫn DỪNG theo §8.3 và **không được cứu trong phạm vi note này**.

Đây là **lần thứ hai liên tiếp** phép đo sàn nhiễu hỏng vì chọn sai cái để so (lần trước: cross-sensor EMG↔gyro, §4.6 cơ sở). Thiết kế đúng là **hai ước lượng của cùng một đại lượng với cùng chất lượng** — ví dụ split-half theo rep chẵn/lẻ trên đúng trục chính. Nếu sau này muốn mở lại T2b thì đó là thiết kế phải **khai trước trong một note mới**, và **nó tiêu một suất lát cắt** của §8.1.

**Naive tính lại trên phân bố N thật — mẫu số đã dịch.** Đếm segment (D4) cho N trung vị 19.0 thay vì 20.5 của khảo sát trước phân đoạn, nên sàn naive dịch theo:

| | trước phân đoạn (§4.1, §5 mục 4) | **sau phân đoạn — dùng từ nay** |
|---|---|---|
| naive GT2 | 25.66%, 25 848 hàng | **25.49%**, **23 526 hàng** |
| naive GT1 | 28.85%, 29 520 hàng | **28.85%**, 27 180 hàng |
| naive kiểu LOSO 34 fold | — | **25.23%**, dải fold [23.38%, 27.13%] |

Trial có N ≤ 3 (GT2 cho 0 hàng): **0**. N ≤ 5: 1. N ≤ 10: 13.
**Con số 25.66% ở §4.1 và §5 mục 4 là ƯỚC LƯỢNG TRƯỚC PHÂN ĐOẠN.** Đây là dịch chuyển cơ học, không phải phát hiện, không tiêu bậc tự do nào — nhưng dùng nhầm số cũ làm mẫu số sẽ là **lỗi §3 lần thứ mười một**. Từ T6 trở đi, mẫu số là **25.49%** (giải tích) hoặc naive theo fold, ghi rõ dùng cái nào.

**Dự đoán sai, ghi lại theo §10.2:**
1. §4.6 kỳ vọng sàn nhiễu trong-một-cảm-biến ≤ 0.05 s; thực tế **0.34–0.38 s**, lệch ~7 lần.
2. Cơ sở §4.6 quy nguyên nhân nhiễu 0.50 s của phép cross-sensor cho **lệch pha EMG↔gyro**; **sai**. Trong cùng một cảm biến chỉ đỡ 1.3 lần, nên thủ phạm chính là **bất định phát hiện đỉnh** ở nhịp 3 s với gyro 100 Hz.

**Dự đoán đúng:** rep = 3.0 s (đo 3.010 s); N_total giảm đơn điệu theo tải (IR 35.5→24.5→20.0; ER 19.5→16.0→12.0).

### §9.2 — NGHĨA VỤ BÁO CÁO BỔ SUNG cho W5 (nối thêm 2026-09-18)

Khi chấm **R1**, bắt buộc in **tỉ lệ hàng test phải lùi về naive** của `count_k_load` **cạnh MAE**, trong cùng bảng.

Lý do: trên Zenodo, `count_k_cơ` xấu đi ở mức lọc train chặt vì **20.4% hàng thiếu ô tra**, không phải vì thiếu thông tin (§8 bản tổng hợp). Không có cột đó thì **R1 dương có thể chỉ là artefact của một bảng tra thưa**, chứ không phải bằng chứng sEMG mang thông tin.

### §9.3 — T3 · 2026-09-18 · pipeline `wsd_v3_features / T0-2026-09-18 + n1a_ratio`

**Đã sinh** `data/processed/wsd_per_rep_features_v3.csv`: **27 180 hàng** (23 526 hàng GT2) × **235 cột**, 203 trial × 6 cơ × 34 subject. naive GT2 đo lại trên chính file = **25.49%**, khớp con số giải tích ở §9.1.

**Assert đã đạt:** selftest thứ tự đối số MNF (200.00 Hz đúng thứ tự so với 1 976.92 khi gọi sai — guard phân biệt được); 6 cơ trùng tuyệt đối `rep_idx` và mốc biên ở cả 203 trial; trích lại 3 (trial, cơ) khớp 1e-9; đọc lại `round_trip` bit-identical.

**KẾT LUẬN SAI CỦA TÔI, ghi lại theo §10.2.** Trong chẩn đoán trước khi khoá `DECISION_NOTES_wsd_n1a_ratio.md` §2, tôi báo **"0/54 cột có giá trị ≤ 0 → log dùng được"**. Con số đó đo trên mẫu **12 trial (1 908 hàng)**. Trên đủ **27 180 hàng** thì **16 cột nền có giá trị đúng bằng 0**, sinh ra **478 giá trị −inf ở `_lnB`** và **22 ở `_lnA`**. Lỗi quy trình: điều kiện dùng log là một tính chất của **toàn bộ dữ liệu**, nên đáng lẽ phải kiểm trên toàn bộ trước khi khoá, không kiểm trên mẫu. Note đã khoá nên **không sửa §2 của nó**; bản ghi đúng là mục này.

**Nguyên nhân gốc: 2 kênh hỏng trong 1 218 kênh.** Quét biên độ toàn bộ 1 218 kênh (203 trial × 6 cơ):

| | subject 3, task2_45i, anterior_deltoid | subject 3, task2_45i, infraspinatus | toàn bộ kênh còn lại |
|---|---|---|---|
| `max\|x\|` | **3.92 × 10³⁴** mV | **7.97 × 10³³** mV | p99 = **2.93** mV |
| `std` | 1.42 × 10³² | 3.05 × 10³¹ | trung vị 0.0345 |
| % mẫu bằng 0 | **92.4%** | **83.9%** | trung vị 1.82%, cao thứ ba 16.9% |

Tách biệt hoàn toàn, **đúng 2 kênh ngoại lai**, không có vùng xám. Không file thô nào chứa NaN/inf (0/1 218), nên hỏng ở dạng **giá trị hữu hạn cực lớn**.

**Hệ quả phải khai:** giá trị 10³⁴ đi qua bộ lọc nhân quả và FFT vẫn cho đặc trưng **hữu hạn** ở phần lớn hàng, nên **80 hàng của subject 3 / task2_45i (2 cơ) chứa rác nhưng vượt qua mọi assert**. Chỉ 40 + 40 hàng bị cờ nhờ tình cờ có cột bằng 0. **Quy tắc loại trial ở §2.1 chỉ kiểm thời lượng nên không bắt được dạng hỏng này.**

**Trường hợp KHÔNG phải hỏng:** subject 2 / task4_35e / pectoralis_major, 1 hàng có cột bằng 0, nhưng biên độ bình thường (std 0.0141, max 0.10 mV) và 11.98% mẫu bằng 0 nằm trong dải liên tục với nhiều kênh khác (16.9%, 9.5%, 9.3%…). Không có ngưỡng tự nhiên tách nó khỏi kênh bình thường → **coi là kênh im lặng thật, không phải hỏng**.

**Trạng thái:** file v3 đã ghi và **ĐÓNG BĂNG**. Cách xử lý 2 kênh hỏng **chưa quyết**, chờ quyết định; mọi sửa đổi phải là bản **v3b** kèm note riêng, theo đúng tiền lệ v2 → v2b.

### §9.4 — QC KÊNH, MẶT NẠ HÀNG · 2026-09-18 · pipeline `wsd_v3_features / T0-2026-09-18 + n1a_ratio + channel_qc`

Quyết định đầy đủ nằm ở `DECISION_NOTES_wsd_channel_qc.md`. Ghi ở đây các con số mà §9.1–§9.3 phải được đọc lại theo.

**Quét đã phủ MVIC.** §9.3 chỉ quét 1 218 kênh task; μ_MVIC đi vào `_lnA` của mọi hàng nên lỗ hổng đó có thể làm hỏng trọn một khối (subject, cơ, động tác) mà không sinh ra NaN/inf. Đã quét thêm **816 kênh MVIC** (34 × 6 × 4): **0 giá trị không hữu hạn, max|x| = 3.208 mV, không kênh nào vượt 10 mV — sạch.** Artifact `data/results/wsd_channel_amplitude_scan.csv` (2 034 kênh). Vì MVIC sạch nên **v3 giữ nguyên, không sinh v3b**; 2 kênh hỏng của §9.3 được xử lý bằng mặt nạ hàng.

**ĐK1 tính lại bằng 4 cơ lành — KHÔNG ĐỔI.** D2 lấy trung vị 6 cơ, mà `S3/task2_45i` có 2 trong 6 giá trị đến từ kênh rác. Trung vị 6 cơ = 37 (rel_err 0.0750), trung vị 4 cơ lành = 39 (rel_err 0.0250); cả hai đều đạt, `c1_pass` không đổi. **185/203 = 91.13%, Wilson [86.42%, 94.32%], G1 ĐẠT, biên 2 trial** — con số ở §9.1 **đúng**. Gyro của chính trial đó đã kiểm và còn lành (std 0.623, max|ω| 2.205 rad/s, 0.000% mẫu bằng 0, đồng hạng với 5 trial còn lại của S3).

**`row_usable_v3` — mặt nạ hàng dùng chung, bắt buộc theo §7.1.** `data/processed/wsd_row_usable_v3.csv`.

| | số hàng |
|---|---|
| tổng v3 | 27 180 |
| loại do biên độ | 80 |
| loại do không hữu hạn ở ≥1 nhánh (F0/`_lnA`/`_lnB`/`_N1`) | 81 (giao với nhóm trên: 80) |
| **`row_usable_v3`** | **27 099** (99.702%) |
| **`row_usable_v3` ∧ `gt2_scored`** | **23 451** / 23 526 |

**MẪU SỐ DỊCH: naive GT2 = 25.48%** (trên 23 451 hàng), thay cho 25.49% ở §9.3 (trên 23 526 hàng). Dịch chuyển cơ học do đổi tập hàng, **không phải phát hiện**. Từ T4 trở đi mọi bảng dùng 25.48% hoặc naive theo fold tính trên chính tập này, và ghi rõ dùng cái nào.

**CÒN MỞ, chặn T4:** μ_MVIC của khối S8 × `anterior_deltoid` × ER bất ổn — tỉ số giữa hai lần đo MVIC trên 54 cột có IQR [0.540, 2.685] so với [0.885, 0.975] của kênh đối chiếu cùng buổi, rộng ~7 lần scatter MVIC bình thường. **Không hành động**, vì loại nó sẽ là tạo tiêu chí mới sau khi thấy số. Chờ chọn giữa (a) không làm gì và (b) khai trước một phép kiểm độ nhạy cho W0. Cho tới lúc đó khối này **nằm trong** `row_usable_v3`.

### §9.5 — ĐỘ NHIỄU NEO MVIC TRÊN 408 KHỐI · 2026-09-18 · pipeline `wsd_v3 / T0-2026-09-18 + channel_qc`

Giải quyết mục "CÒN MỞ" của §9.4. Quyết định đầy đủ ở `DECISION_NOTES_wsd_channel_qc.md` §6.2.

Quan sát riêng lẻ ở §9.4 (khối S8 × `anterior_deltoid` × ER) đã được thay bằng một **quy tắc** áp cho cả **408 khối** `(subject, cơ, động tác)`: `width = Q3(q2/q1) − Q1(q2/q1)` trên 54 cột giữa hai lần đo MVIC, ngưỡng `X = Q3 + 3·IQR` **khai trước khi chạy**. Script `preprocessing/wsd_anchor_noise_scan.py`, artifact `data/results/wsd_anchor_noise_blocks.csv`.

**X = 1.4576. Vượt ngưỡng: 19/408 = 4.66%** — cổng khai trước (≤ 5%) **đạt, biên 1 khối**.

**Quy tắc cho kết quả khác tên riêng:** S8 × `anterior_deltoid` × ER chỉ đứng **thứ 7/19** (`width` 2.473 so với 4.706 của S12 × `posterior_deltoid` × IR). Loại theo tên riêng sẽ bỏ sót 18 khối nhiễu hơn hoặc tương đương.

**Phát hiện đi kèm, quan trọng hơn cả mặt nạ:** độ lệch giữa hai lần đo MVIC **một chiều** — trung vị tỉ số lần2/lần1 là **1.882** ở 19 khối vượt ngưỡng (95% có tỉ số > 1) và **1.042** trên cả 408 khối (63.7% > 1); **16/19** khối vượt thuộc động tác **IR**; ba subject chiếm 9 khối. Phát biểu được phép: *"lần đo MVIC thứ hai hệ thống cao hơn lần thứ nhất trên dataset này"*. **Không** được phát biểu thành "hiệu ứng làm quen" — dữ liệu không tách được nguyên nhân. Cách lấy μ **giữ nguyên** (trung bình hai lần, note N1-A §5).

**Mặt nạ độ nhạy:** `row_usable_v3_sens` = `row_usable_v3` trừ 1 507 hàng thuộc 19 khối → **25 592 hàng** (**22 115** hàng GT2), naive GT2 **25.46%**. Artifact `data/processed/wsd_row_usable_v3_sens.csv`. Áp cho **toàn bộ W0 và W1**, gồm A1 và A2, **báo kèm** chứ không thay thế con số chính trên `row_usable_v3`.

**T4 hết bị chặn.**

### §9.6 — T4 · 2026-09-18 · pipeline `wsd_v3_competitors / T0-2026-09-18 + channel_qc`

Module `preprocessing/wsd_competitors.py`, kiểm `preprocessing/wsd_t4_labels_competitors.py`, artifact `data/results/wsd_t4_competitor_coverage.csv`. **Chưa chấm RMSE** — đó là T5.

**Đối thủ đã cài, đúng danh sách §2.4:** `naive`, `count_k`, `count_time`, `count_k_load`, `count_k_load_mv`, `count_extrap`. `count_time_drift` **không** được cài; gọi tới nó raise, vì T2b giữ INCONCLUSIVE theo thiết kế [§8.3].

**Chống rò rỉ cưỡng chế bằng CẤU TRÚC, không bằng kỷ luật.** `predict()` chỉ nhận 10 cột thiết bị biết được tại thời điểm suy luận; `N_total`, `FCF`, `RIR`, `RIR_clipped`, `time_since_anchor_s` bị chặn ở mức chữ ký hàm nên không đối thủ nào chạm tới được, kể cả khi viết sai. Điều này quan trọng nhất với `count_extrap`: nó ngoại suy `N_total` theo tải, mà `FCF = rep_idx/N_total`, nên một lần đọc nhầm `N_total` của trial test sẽ biến đối thủ mạnh nhất thành đối thủ rò rỉ và làm hỏng luôn W2.

**Đã kiểm bất biến trên đủ 34 fold, dữ liệu thật:** xáo nhãn và xáo `N_total` của fold test thì **612/612** cặp (fold × nhãn × đối thủ) cho dự đoán **y hệt**.

**Ba quyết định mới:** **D9** `count_time` rời rạc hoá theo `floor(rep_start_s/3.0)` (chu kỳ nhịp đã khoá ở §2.1); **D10** cắt biên theo miền định nghĩa của nhãn, chỉ cho `count_extrap`; **D11** `count_extrap` là bộ dự đoán cấu trúc, khớp `ln(N_total)` theo `load_pct` trong từng động tác, **một trial một điểm**.

**ĐỘ PHỦ Ô TRA qua 34 fold** (tỉ lệ hàng test phải lùi về naive, %):

| đối thủ | trung vị | max | 
|---|---|---|
| `count_k` | 0.00 | 3.86 |
| **`count_time`** | 0.00 | **16.91** |
| `count_k_load` | 0.00 | 10.63 |
| `count_k_load_mv` | 0.00 | 10.63 |
| `count_extrap` | 0.00 | **0.00** |

**NGHĨA VỤ BÁO CÁO BỔ SUNG cho C2 — khai TRƯỚC khi chạy T5.** `count_time` có độ phủ ô **kém hơn** `count_k` (max 16.91% so với 3.86%), vì `floor(t/3.0)` trôi khỏi `k` khi thời lượng rep dao động quanh 3.0 s. Hệ quả: một chênh lệch `RMSE(count_k) − RMSE(count_time)` **có thể là artefact của bảng tra thưa**, đúng cơ chế đã làm hỏng `count_k_cơ` trên Zenodo (§9.2). Vì vậy **C2 bắt buộc in `fallback_frac` của cả hai đối thủ cạnh RMSE, trong cùng bảng**, và nếu C2 rơi ra ngoài khoảng tương đương ±0.5pp thì **không** được đọc là "đồng hồ khác bộ đếm" chừng nào chênh lệch độ phủ chưa bị loại trừ.

**Con số dịch, không phải phát hiện:** tỉ lệ hàng chạm trần `RIR_clipped` trên **đúng tập chấm điểm** (23 451 hàng, GT2 ∧ `row_usable_v3`) là **50.1%**, thay cho **53.6%** ghi ở §1 mục 3 và §5 dòng 6 — con số cũ tính trước khi có phân đoạn, mặt nạ và GT2. Kết luận định tính **không đổi**: WSD nhẹ hơn hẳn Zenodo (88.5%). Từ T5 trở đi dùng **50.1%**.

**Phân bố nhãn trên tập chấm điểm:** `FCF` trung vị 0.588, sd 0.2548 (khớp naive giải tích 25.48%); `RIR` trung vị 10, max 63; `RIR_clipped` sd 3.4525.

### §9.7 — T5 · 2026-09-18 · pipeline `wsd_v3_competitors / T0-2026-09-18 + channel_qc`

`preprocessing/sim_wsd_labels.py` → `data/results/wsd_t5_label_sim.csv`. LOSO 34 fold, 23 451 hàng, cluster bootstrap theo subject 10 000 lần, seed 42. **Không đụng sEMG. Không chấm phán quyết** — C1/C2 thuộc W1.

**BẢNG — FCF, RMSE trung bình không trọng số qua 34 fold**

| đối thủ | RMSE | CI 95% | hơn naive | `fallback` trung vị / max |
|---|---|---|---|---|
| `naive` | 25.23% | [24.93, 25.53] | — | 0.00 / 0.00 |
| `count_k` | **18.09%** | [16.99, 19.34] | 28.21% | 0.00 / 3.86 |
| `count_time` | **17.75%** | [16.63, 19.08] | 29.68% | 0.00 / 16.91 |
| `count_k_load` | **17.18%** | [15.83, 18.72] | 31.83% | 0.00 / 10.63 |
| `count_k_load_mv` | **14.54%** | [12.88, 16.44] | **42.13%** | 0.00 / 10.63 |
| `count_extrap` | 15.58% | [13.44, 17.88] | 38.27% | 0.00 / 0.00 |

**DỰ ĐOÁN SAI, ghi lại theo §10.2 — cả ba đều sai CÙNG MỘT CHIỀU: bộ đếm mạnh hơn tôi tưởng.**

| đại lượng | khai ở §4.1 / §4.5 | đo được | |
|---|---|---|---|
| `RMSE(count_k)` | 20–23% | **18.09%** | **SAI**, thấp hơn dải |
| `RMSE(count_k_load)` | 18–21% | **17.18%** | **SAI**, thấp hơn dải |
| `MAE(naive)` trên `RIR_clipped` (khai là "ép cơ học") | 2.3–2.8 rep | **3.087 rep** | **SAI**, cao hơn dải |
| `MAE(count_k_load)` trên `RIR_clipped` | 1.8–2.4 rep | **2.689 rep** | **SAI**, cao hơn dải |
| `RMSE(count_time)` trong ±0.5pp của `count_k` | khoảng tương đương | lệch **−0.34pp** | **ĐÚNG** (chưa chấm C2) |

Cơ chế của hai dòng FCF: `N_total` ở WSD tập trung hơn Zenodo nhiều (trung vị 19, dải 4–67, so với 59 và 5–493), nên cùng một `k` ứng với `FCF` ít biến động hơn và bảng tra theo `k` mạnh lên. Cơ chế của hai dòng RIR: hai dự đoán đó tính trước khi có phân đoạn, mặt nạ và GT2, tức trên tỉ lệ chạm trần cũ 53.6% thay vì 50.1% (§9.6). Dòng `MAE(naive)` được khai là **"ép cơ học"** mà vẫn sai — bài học là **"ép cơ học" chỉ đúng khi tập hàng đã cố định**, và ở đây tập hàng còn đổi sau đó.

**HỆ QUẢ CHO C1, khai TRƯỚC W1:** bộ đếm mạnh hơn khai báo nên `C1 = RMSE(count_k_load) − RMSE(G-sel)` **có khả năng âm sâu hơn dải −2 đến −6pp** đã khai ở §4.1. Nếu vậy thì W1 **khẳng định K1 mạnh hơn** kết quả Zenodo, chứ không phải yếu đi. Dải −2 đến −6pp **giữ nguyên**, không nới; nếu trượt thì đó là kết quả.

**ĐỐI THỦ MẠNH NHẤT KHÔNG PHẢI ĐỐI THỦ CỦA C1 — phải khai, kẻo thành lựa chọn hậu nghiệm.** `count_k_load_mv` (14.54%) mạnh hơn `count_k_load` (17.18%) **2.64pp**, và nó triển khai được y hệt (thiết bị biết cả tải lẫn động tác). C1 được khai với `count_k_load` nên **C1 giữ nguyên định nghĩa**. Nhưng mọi bảng W1 **bắt buộc in cả `count_k_load_mv`**, và nếu bài muốn phát biểu "sEMG hơn bộ đếm" ở dạng mạnh thì phải so với **`count_k_load_mv`**, khai rõ đó là **so sánh thứ cấp chọn sau khi thấy số**. Cấm lặng lẽ để `count_k_load` thành "bộ đếm" trong lời văn.

**CÙNG VẤN ĐỀ VỚI MỨC QUYẾT ĐỊNH R1 của §4.5.** `MAE(count_k_load)` trên `RIR_clipped` = **2.689 rep**, nên R1 ≥ +0.25 rep nghĩa là G-sel phải đạt **≤ 2.439 rep**. Nhưng `count_k_load_mv` **đã đạt 2.264 rep** — tức một bộ đếm khác, cũng triển khai được, đã tốt hơn cả ngưỡng mà sEMG cần vượt. Mức R1 ≥ +0.25 rep **giữ nguyên** (đã khoá, và lý do của nó là tính khả dụng chứ không phải so sánh tương đối). Nhưng khi báo R1, **bắt buộc in `MAE(count_k_load_mv)` cạnh**, để người đọc thấy vượt `count_k_load` **không** đồng nghĩa với vượt bộ đếm tốt nhất.

**SAI SỐ NGOẠI SUY của `count_extrap` — đại lượng thay cho "thiếu ô".** `fallback_frac = 0.00%` ở mọi fold là **tất yếu** (bộ dự đoán cấu trúc luôn cho ra một số), không phải dấu hiệu tốt. Đại lượng đúng là sai số của `N̂`:

| | trung vị | p90 | max |
|---|---|---|---|
| `\|N̂ − N\| / N` toàn bộ 203 trial | **19.5%** | 55.6% | 221.3% |
| theo fold (trung vị trong fold) | 21.1% | — | **76.8%** (S30) |

Sai số theo mức tải: trung vị lệch −4.6% đến +6.6%, tức **không lệch hệ thống**, nhưng **p90 tuyệt đối 35–63%** ở mọi ô. Vậy `count_extrap` đạt 15.58% **dù `N̂` sai trung vị 19.5%** — vì `FCF̂ = k/N̂` giữ đúng thứ tự trong trial ngay cả khi thang sai. Đây là **chế độ NỘI SUY** (mọi mức tải của test đều có trong train). **W2 sẽ là chế độ NGOẠI SUY ngoài dải**, khác hẳn, và bảng này là mốc để so hai chế độ.

**ĐỘ LỆCH `count_time` so với `count_k`.** `time_bin − (k−1)`: chỉ **61.44%** hàng bằng 0; phân vị p1 = −2, p50 = 0, p75 = +1, p99 = **+13**, dải [−3, +16]. Hai biến **không đồng nhất**, và độ lệch **lệch dương** — `time_bin` chạy **nhanh hơn** `k`. Điều này **nhất quán với** giả thuyết người tập tụt khỏi nhịp, nhưng **KHÔNG** phải bằng chứng cho nó: phép kiểm là T2b(b), chưa chạy.

**THIẾT KẾ ĐO TỐT HƠN CHO T2b, ghi lại để dùng nếu sau này mở lại.** `time_bin − (k−1)` lấy từ **ranh giới rep**, không từ phép phát hiện đỉnh, nên nó **không dính sàn nhiễu 0.34 s** đã làm T2b trượt cổng §4.6. Nếu T2b được mở lại thì **đây là thiết kế đo tốt hơn thiết kế cũ**. **KHÔNG chạy bây giờ:** cắt đại lượng này theo bin FCF chính là T2b(b), và T2b giữ **INCONCLUSIVE theo thiết kế** [§8.3].

**CÒN MỞ, cần quyết trước T6:** nghĩa vụ báo cáo của C2 ở §9.6 yêu cầu chẩn đoán độ lệch `count_time` ↔ `count_k` **theo vùng của set**, nhưng cắt theo bin FCF là mở T2b. Hai lối: (a) C2 chỉ in phân bố tổng như bảng trên — mặc định hiện tại; (b) mở T2b bằng thiết kế mới ở trên, kèm note riêng. **Chưa chọn.**

**Không có gì ở T5 cấp phép đổi cấu hình sEMG.** T5 là mẫu số phụ.

### §9.8 — BỐN ĐIỀU KHOẢN KHAI TRƯỚC T6 · 2026-09-18

#### (1) Nghĩa vụ C2 ở §9.6 bị HẠ XUỐNG, không phải điều khoản dừng bị nới

§9.6 buộc C2 chẩn đoán độ lệch `count_time` ↔ `count_k` **theo vùng của set**. Cắt `time_bin − (k−1)` theo bin FCF chính là **T2b(b)**, mà T2b giữ INCONCLUSIVE theo thiết kế [§8.3]. Khi một nghĩa vụ báo cáo đòi một thứ mà điều khoản dừng cấm, **nghĩa vụ phải hạ xuống**.

> **C2 báo đúng ba thứ:** `RMSE`, `fallback_frac` của **cả hai** đối thủ, và **phân bố tổng** của `time_bin − (k−1)` (§9.7). Dừng ở đó.
>
> **Phát biểu bắt buộc nếu C2 rơi ra ngoài khoảng tương đương ±0.5pp:** *"chưa loại trừ được chênh lệch độ phủ ô tra"*. **Cấm** phát biểu *"đã loại trừ"*, và **cấm** phát biểu *"đồng hồ khác bộ đếm"*.

**Lý do không mở T2b, ghi để sau này kiểm được động cơ:** lát cắt còn lại dành cho một câu hỏi có giá trị khoa học riêng, không dành cho một chẩn đoán phụ trợ của C2. Mở T2b **bây giờ** để phục vụ C2 sẽ gắn động cơ mở với một kết quả đang chờ — đúng dạng mà **§10.5 điều kiện 1** chặn.

#### (2) K3 XUẤT HIỆN LẠI TRÊN DATASET THỨ HAI — dự đoán khai TRƯỚC W3

Chuỗi ở §9.7: `count_k` 18.09% → `count_k_load` 17.18% → `count_k_load_mv` 14.54%. Thêm **mức tải** chỉ được **0.91pp**; thêm **động tác** được tiếp **2.64pp**. Vậy biến mạnh **không phải tải mà là động tác**. Mà IR và ER khác nhau chủ yếu ở `N_total` (trung vị 35.5 so với 19.5 ở mức tải 35%). Nghĩa là `movement` đang làm đúng việc mà **cơ** đã làm trên Zenodo: **biến thay thế cho `N_total`**. Đây là **K3 xuất hiện lại trên dataset thứ hai**, trước cả khi chạy W3.

> **DỰ ĐOÁN, khai trước T6 và trước W3:** nếu cơ chế là vậy thì ở W3, khoảng cách `sEMG − count_k_load_mv` sẽ **co lại nhiều hơn** khoảng cách `sEMG − count_k_load`, đúng kiểu `count_k` → `count_k_cơ` trên Zenodo. `expected_sign` của phép so: co lại, tức `(sEMG − count_k_load) − (sEMG − count_k_load_mv) > 0`.

Khai bây giờ thì đây là **dự đoán kiểm được**; khai sau khi thấy W3 thì chỉ là **kể lại**.

#### (3) CÂU HỎI ĐẦU TIÊN CỦA REVIEWER VỀ R1 — viết trước, để lúc đó khỏi tranh luận có nên viết

Mức R1 ≥ +0.25 rep **giữ nguyên** (§4.5; lý do là tính khả dụng, không phải so tương đối). Nhưng phải viết thẳng vào bài:

> **Nếu G-sel vượt `count_k_load` nhưng thua `count_k_load_mv`, thì thiết bị sEMG KHÔNG CÓ LÝ DO TỒN TẠI ở tác vụ này.** Bộ đếm biết tải và động tác chạy được **trên IMU**, vài trăm byte, không cần điện cực, không cần chuẩn hoá neo, không cần MVIC đầu buổi.

Câu này được khai **trước khi biết kết quả**, nên nếu nó xảy ra thì nó đã là một phần của thiết kế, không phải một nhượng bộ muộn.

#### (4) BẢNG `RIR` THÔ XUỐNG PHỤ LỤC; `RIR_clipped` LÀ BẢNG CHÍNH

`MAE(naive)` trên `RIR` thô = **7.996 rep**, và mọi bộ đếm chỉ hơn được **0.05 đến 1.88 rep** (§9.7). Con số đó gần như vô dụng vì phân bố `RIR` có đuôi dài tới **63**, nên MAE bị đuôi chi phối và không nói gì về vùng người dùng quan tâm.

> `RIR_clipped` là **bảng chính**, đúng tiêu chí đã khoá ở §9 bản tổng hợp Zenodo. `RIR` thô xuống **phụ lục**. **Cấm trích dòng 7.996 rep** như một con số hiệu năng.

### §9.9 — T6 / W1 · 2026-09-18 · pipeline `wsd_v3_competitors / T0-2026-09-18 + channel_qc + w1_t6`

`preprocessing/wsd_w1_t6.py` (huấn luyện, ~80 phút) → `data/results/wsd_w1_t6_folds.csv`; `preprocessing/wsd_w1_t6_stats.py` (chấm, chỉ đọc). LOSO 34 fold, RF(200, depth 10, seed 42), mRMR in-fold 12 nhóm, cluster bootstrap theo subject 10 000 lần.

**TẬP HÀNG — lọc IQR cắt mạnh hơn ý định ban đầu [D14].** 23 451 → **19 047 hàng** (81.2%), 203 → **182 trial**. Hàng rào `N_total` = **[10.0, 41.9]** và **giống hệt nhau ở cả 6 cơ**, vì ở WSD cả 6 cơ dùng chung phân đoạn từ gyro — khác Zenodo nơi mỗi cơ có `N_total` riêng. Nghĩa là **"per-muscle" ở đây suy biến thành một hàng rào duy nhất**, nên phép lọc mạnh hơn thiết kế gốc. Giữ nguyên hàm để so được với Zenodo; ghi lại để người đọc sau biết.

**MẪU SỐ DỊCH LẦN THỨ BA:** `naive` = **24.96%** (giải tích, tập sau lọc) / **24.80%** (trung bình theo fold). Ba con số phải phân biệt: **25.49%** (§9.3, 23 526 hàng) → **25.48%** (§9.4, 23 451 hàng) → **24.96%** (ở đây, 19 047 hàng).

**BẢNG BA CỘT — FCF, RMSE trung bình không trọng số qua 34 fold**

| cấu hình | loại | RMSE | hơn naive | control xáo | thật − xáo | fallback max |
|---|---|---|---|---|---|---|
| `naive` | bộ đếm | 24.80% | — | — | — | 0.00% |
| `count_k` | bộ đếm | **15.50%** | 37.36% | — | — | 1.32% |
| `count_time` | bộ đếm | **14.92%** | 39.82% | — | — | 0.00% |
| `count_k_load` | bộ đếm | **15.06%** | 39.15% | — | — | 2.23% |
| **`count_k_load_mv`** | bộ đếm | **12.67%** | **48.65%** | — | — | 6.62% |
| `count_extrap` | bộ đếm | 13.90% | 43.80% | — | — | 0.00% |
| `F0` | mô hình | 22.99% | 7.30% | 24.80% | +1.82pp | — |
| `N1-A` | mô hình | 23.32% | 5.91% | 24.73% | +1.41pp | — |
| `N1-B` | mô hình | **20.62%** | 16.78% | 24.87% | +4.25pp | — |
| `N1-B-z` | mô hình | 21.43% | 13.56% | 24.73% | +3.31pp | — |
| `G-sel` | mô hình | 23.32% | 5.93% | 24.73% | +1.41pp | — |

**HỌ H-COUNT-W — Holm step-down trong họ, m = 3**

| | đại lượng | delta | CI 95% | p → Holm | phán quyết |
|---|---|---|---|---|---|
| **C1** | `RMSE(count_k_load) − RMSE(G-sel)` | **−8.26pp** | [−9.38, −7.09] | 0.0001 → 0.0003 | **CONFIRMED** (`expected_sign` −1) |
| **C2** | `RMSE(count_k) − RMSE(count_time)` | **+0.58pp** | [+0.04, +1.31] | 0.031 → 0.031 | **NGOÀI** khoảng tương đương ±0.5pp |
| **C3** | `RMSE(G-sel_ctrl) − RMSE(G-sel)` | **+1.41pp** | [+0.82, +2.00] | 0.0001 → 0.0003 | **CONFIRMED** (`expected_sign` +1) |

**C2 — phát biểu bắt buộc theo §9.8(1):** *chưa loại trừ được chênh lệch độ phủ ô tra*. Độ phủ ở T6 đổi chiều so với T5: sau lọc IQR, `count_time` **không lùi về naive hàng nào** (max 0.00%) trong khi `count_k` lùi tới 1.32%, nên phần lợi thế +0.58pp của `count_time` có thể đến từ chính chỗ đó. **KHÔNG** được nói "đã loại trừ", **KHÔNG** được nói "đồng hồ khác bộ đếm".

**BẢNG ĐIỂM DỰ ĐOÁN §4.3 — 3 sai / 3 đúng, và cả ba cái sai cùng một chiều**

| đại lượng | khai trước | đo được | |
|---|---|---|---|
| `RMSE(count_k)` | 20–23% | **15.50%** | **SAI**, thấp hơn nhiều |
| `RMSE(count_k_load)` | 18–21% | **15.06%** | **SAI**, thấp hơn nhiều |
| `RMSE(G-sel)` | 23–26% | 23.32% | **ĐÚNG** |
| `RMSE(count_time)` trong ±0.5pp của `count_k` (độ tin **cao**) | tương đương | lệch **+0.58pp** | **SAI** |
| **C1** | −2 đến −6pp | **−8.26pp** | **SAI**, âm sâu hơn |
| C3 | +1 đến +3pp | +1.41pp | **ĐÚNG** |

Cả ba cái sai về phía bộ đếm đều **cùng một chiều: bộ đếm mạnh hơn nhóm tưởng**. §9.7 đã khai trước khả năng này sau khi thấy T5, nên C1 âm sâu **không phải phát hiện mới ở T6** — nó là hệ quả đã dự báo của T5.

**KẾT LUẬN KHÔNG PHỤ THUỘC VÀO VIỆC CHỌN CẤU HÌNH.** Chọn **cấu hình sEMG tốt nhất** (`N1-B`, 20.62%) so với **bộ đếm yếu nhất** (`count_k`, 15.50%): **−5.12pp**, CI [−6.17, −4.06], p 0.0001. Đây là lựa chọn hậu nghiệm nhưng theo chiều **bất lợi cho giả thuyết của nhóm**, nên nó là phát biểu **bảo thủ**: **không cấu hình sEMG nào thắng bất kỳ bộ đếm nào.**

**§9.8(3) KÍCH HOẠT.** `RMSE(count_k_load_mv) − RMSE(G-sel)` = **−10.65pp**, CI [−12.08, −9.05], p 0.0001. Phát biểu đã khai **trước khi biết kết quả** vì thế có hiệu lực:

> **Ở tác vụ ước lượng FCF trên dataset này, thiết bị sEMG không có lý do tồn tại.** Bộ đếm biết tải và động tác chạy trên IMU, vài trăm byte, không cần điện cực, không cần chuẩn hoá neo, không cần MVIC đầu buổi — và nó tốt hơn cấu hình sEMG tốt nhất **5.12pp**, tốt hơn `G-sel` **10.65pp**.

**CONTROL NHÃN XÁO [D12] — mô hình CÓ học tín hiệu thật.** Xáo − thật dương và CI không chứa 0 ở cả 5 cấu hình: `F0` +1.82pp, `N1-A` +1.41pp, `N1-B` **+4.25pp**, `N1-B-z` +3.31pp, `G-sel` +1.41pp. Vậy kết quả trên **không** phải "sEMG vô dụng" theo nghĩa không mang thông tin; nó là "thông tin sEMG mang theo **ít hơn nhiều** so với thông tin có sẵn từ một bộ đếm". Hai phát biểu khác nhau, không được trộn.

**A1/A2 đọc được từ chính bảng này, CHƯA chấm chính thức** (W0 chấm riêng kèm nhánh `row_usable_v3_sens`):

| | delta | CI 95% | p | khai trước |
|---|---|---|---|---|
| **A1** = `RMSE(N1-B-ratio) − RMSE(N1-A-ratio)` | **−2.70pp** | [−3.28, −2.05] | 0.0001 | +0.5pp, [−1.5, +2.5] → **SAI, ngược chiều** |
| A2 = `RMSE(F0) − RMSE(N1-A-ratio)` | −0.33pp | [−0.79, +0.12] | 0.142 | +1.5pp, [−0.5, +4.0] → **SAI** |

A1 ngược chiều và ra ngoài dải. **Phát biểu được phép** theo `DECISION_NOTES_wsd_n1a_ratio.md` §5 hệ quả 2: *"neo MVIC như đo được ở dataset này quá nhiễu để hơn neo trong set"*. **Phát biểu KHÔNG được dùng:** *"neo ngoài set không có tác dụng"*. A2 ≈ 0 nghĩa là neo MVIC **không hơn được đặc trưng thô**.

**MỘT ĐỘ NHẠY PHẢI GHI:** `G-sel` [D13] xây trên không gian **N1-A**, mà N1-A là cấu hình yếu nhất trong ba. Nếu `G-sel` xây trên N1-B (20.62%) thì C1 sẽ là **−5.56pp** thay vì −8.26pp — **vẫn CONFIRMED, không đổi kết luận**. Ghi ra để không ai nghĩ C1 là artefact của việc chọn không gian.

**LỖI CỦA TÔI, ghi lại theo §10.2:** lần chấm đầu tôi tính C3 là `RMSE(naive) − RMSE(G-sel)` (+1.49pp) trong khi §3 định nghĩa C3 = `RMSE(G-sel_ctrl) − RMSE(G-sel)` (+1.41pp). Đã sửa trước khi ghi note; hai con số gần nhau nên phán quyết không đổi, nhưng đại lượng thì khác hẳn — một cái hỏi "hơn naive không", cái kia hỏi "có rò rỉ vị trí không". Con số `naive − G-sel` = **+1.49pp**, CI [+0.87, +2.10], vẫn được in trong bảng vì quy ước ba cột bắt buộc nó có mặt.

### §9.10 — NĂM ĐIỀU KHOẢN KHAI TRƯỚC T7 · 2026-09-19 · `preprocessing/wsd_t7_pre_checks.py` → `data/results/wsd_t7_filter_bias.csv`

Ghi **trước khi chạy** W2a/W2b. Hai mục đầu là phép đếm phía nhãn (`N_total`, `load_pct`, `movement`) nên không tiêu bậc tự do nào.

#### (1) MỘT PHẦN LỢI THẾ CỦA BỘ ĐẾM Ở W1 LÀ DO PHÉP LỌC IQR TẠO RA

So §9.7 (T5, 23 451 hàng, **không** lọc IQR) với §9.9 (T6, 19 047 hàng, **có** lọc). Hai con số đã có sẵn, đây không phải phép đo mới.

| đối thủ | T5 (chưa lọc) | T6 (đã lọc) | đổi | lợi thế so với `naive` T5 → T6 |
|---|---|---|---|---|
| `naive` | 25.23% | 24.80% | −0.43pp | — |
| `count_k` | 18.09% | **15.50%** | **−2.59pp** | 7.14pp → **9.30pp** |
| `count_time` | 17.75% | 14.92% | −2.83pp | 7.48pp → 9.88pp |
| `count_k_load` | 17.18% | **15.06%** | **−2.12pp** | 8.05pp → **9.74pp** |
| `count_k_load_mv` | 14.54% | 12.67% | −1.87pp | 10.69pp → 12.13pp |
| `count_extrap` | 15.58% | 13.90% | −1.68pp | 9.65pp → 10.90pp |

`naive` gần như không đổi còn mọi bộ đếm mạnh lên 1.7–2.8pp. Cơ chế: hàng rào `[10.0, 41.9]` cắt hai đuôi của phân bố `N_total`, mà bảng tra theo `k` mạnh lên khi `N` tập trung — **cùng cơ chế đã ghi ở §9.7** giải thích vì sao bộ đếm trên WSD mạnh hơn trên Zenodo.

> **Phát biểu khoá:** khoảng **17%** lợi thế của `count_k_load` so với `naive` (1.69pp trong 9.74pp) **chỉ xuất hiện sau khi lọc**. `C1 = −8.26pp` **không** phân rã được trực tiếp vì `G-sel` không tồn tại ở T5, nên đây là **mô tả**, không phải phép tách có đối chứng. Nhưng mọi phát biểu về C1 phải kèm câu: *con số này gắn với tập hàng đã lọc IQR; trên tập chưa lọc, bộ đếm yếu hơn.*

#### (2) 21 TRIAL BỊ CẮT KHÔNG LỆCH VỀ PHÍA TẢI NẶNG — LỆCH VỀ PHÍA TẢI NHẸ

Dự đoán trước khi đếm (của trưởng nhóm, ghi lại nguyên chiều): *13 trial rơi vì `N < 10`, tức các set ngắn nhất, tức tải nặng nhất; nếu 55% mất nhiều trial hơn 35% thì W2a chạy trên tập đã thiên lệch theo đúng biến nó nghiên cứu.* **Đo được: ngược chiều.**

| động tác | tải | bị cắt / tổng | lý do | `N` trung vị trước → sau |
|---|---|---|---|---|
| IR | 35% | **10 / 34 (29.4%)** | **cả 10 vì `N > 41.9`** | 35.5 → 32.0 |
| IR | 45% | 3 / 34 | cả 3 vì `N > 41.9` | 24.5 → 22.0 |
| IR | 55% | 2 / 33 | 1 nhỏ + 1 lớn | 20.0 → 20.0 |
| ER | 35% | 0 / 34 | — | 19.5 → 19.5 |
| ER | 45% | 2 / 34 | cả 2 vì `N < 10` | 16.0 → 16.0 |
| ER | 55% | 4 / 34 (11.8%) | cả 4 vì `N < 10` | 12.0 → 14.0 |

Tổng: **14 trial rơi vì `N` quá lớn, 7 vì `N` quá nhỏ.** Tỉ lệ cắt theo tải: 35% → **14.7%**, 45% → 7.4%, 55% → 9.0%.

> **HỆ QUẢ CHO W2a, khoá trước khi chạy.** W2a train trên 35/45% và test trên 55%. Phép lọc cắt **đuôi dài của phía train** (10 trial IR-35% dài nhất) nhiều hơn phía test, nên nó **thu hẹp đúng khoảng dịch chuyển mà W2a tồn tại để tạo ra**. Chiều của thiên lệch này là **làm W2a DỄ HƠN cho bộ đếm**, tức **chống lại** giả thuyết K2.
>
> Vậy: nếu **L1 không CONFIRMED**, một phần có thể do phép lọc, và phải viết đúng như vậy — **không** được đọc thành "sEMG không bền". Nếu **L1 CONFIRMED bất chấp phép lọc**, kết luận **mạnh hơn** mức danh nghĩa. Cả hai chiều đều được ghi ở đây **trước** khi thấy số.
>
> Vẫn có một thiên lệch nhỏ theo chiều ngược ở ER: 4/34 trial ER-55% bị cắt vì quá ngắn, nên `N` trung vị của test ER nhích từ 12.0 lên 14.0. Phải in bảng này cạnh mọi kết quả ER.

#### (3) CỠ MẪU W2a / W2b SAU LỌC — và một con số §5 khai sai

`W2a`: **61 trial test** (IR 31 | ER 30), 5 478 hàng test; 121 trial train (35/45%), 13 569 hàng. **Không phải 68** như §2.5 ước tính, vì 7 trial 55% đã rơi (6 do lọc IQR, 1 do quy tắc lệch Borg ở §2.1).

Cổng §10.4 (`< 25 fold/động tác` thì W2b dừng): **ĐẠT ở cả ba độ rộng.**

| caliper | fold hợp lệ IR / ER | hàng train trung vị | §5 mục 11 khai trước |
|---|---|---|---|
| ±15% | 31 / **29** | 2 874 | 27 / 26 — **SAI** |
| ±20% | 31 / 30 | 3 690 | 31 / 30 — ĐÚNG |
| ±25% | 31 / 30 | 4 830 | 31 / 30 — ĐÚNG |

Dòng ±15% là một đại lượng §5 khai là **"đếm cỡ mẫu, biết trước"** mà vẫn sai. **Cùng bài học với `MAE(naive)` ở §9.7:** *"ép cơ học" chỉ đúng khi tập hàng đã cố định*, và ở đây tập hàng còn đổi hai lần sau khi khoá note (mặt nạ QC kênh, rồi lọc IQR). Đây là lần **thứ hai** bài học này xuất hiện; ghi lại theo §10.2.

Hệ quả kỹ thuật: ở ±20% và ±25%, tập test của W2b **trùng** tập test của W2a (61 trial) nên A/B/C so được trực tiếp. Ở ±15% thiếu 1 fold ER, phải chấm trên đúng tập con hợp lệ của chính nó và in rõ.

#### (4) CÁCH ĐỌC L2 / L3 — khai trước vì §2.6 và §3 mâu thuẫn nhau về dấu

§2.6 định nghĩa `B − A` và `C − B` "trong không gian RMSE"; §3 khai `expected_sign = −1` cho cả L2 và L3; §4.4 đòi `|L2| ≥ một nửa L1`. Ba câu này **không đồng thời đúng** nếu đọc `B − A` là `RMSE(B) − RMSE(A)`: train nhỏ đi thì RMSE **tăng**, tức dấu dương, ngược với `−1` đã khai; và một hiệu RMSE thuần **không** so được độ lớn với L1, vốn là một hiệu giữa đối thủ và mô hình.

> **Cách đọc khoá tại đây, trước khi chạy:** mọi dòng A/B/C đo bằng **lợi thế trong không gian RMSE**
> `adv(X) = RMSE(count_k_load | X) − RMSE(G-sel | X)`,
> rồi `L3 = adv(B) − adv(A)` và `L2 = adv(C) − adv(B)`. Cách đọc này làm cả ba câu trên đồng thời đúng: dấu âm nghĩa là "thu hẹp làm mất lợi thế của mô hình", và độ lớn so được với L1 vì cùng đơn vị.
>
> **Nghĩa vụ in kèm:** bảng vẫn phải in `RMSE` thô của **cả** `G-sel`, `naive` và **mọi** bộ đếm ở cả ba dòng A/B/C, để người đọc tự dựng được cách đọc kia nếu muốn. Không giấu số nào.
>
> §1–§8 **không sửa**; đây là ghi chỗ mâu thuẫn vào §9 theo đúng quy tắc của bản khoá.

#### (5) A1 NGƯỢC CHIỀU ĐỤNG TỚI MỘT QUYẾT ĐỊNH ĐÃ KHOÁ CHO WP4 — hạ mức tin, không bác

§7 Zenodo dự báo **neo trong set hỏng khi độ phủ `3/N` cao**, và **phương án A (neo ngoài set)** được khoá cho WP4 trên cơ sở đó. WSD có độ phủ trung vị **0.146** (§5 mục 7), đúng vùng được dự báo hỏng — vậy mà `N1-B` (neo trong set) **thắng** `N1-A` (neo MVIC) **2.70pp**, CI [−3.28, −2.05] không chứa 0 (§9.9).

Đây là lần **đầu tiên** dự báo đó được kiểm trên dữ liệu thật, và nó **không đứng vững**.

> **Được ghi:** mức tin vào phương án A **hạ xuống**; neo ngoài set **không còn là lựa chọn hiển nhiên** cho WP4, và nếu WP4 chạy thì phải kiểm lại thay vì kế thừa.
> **KHÔNG được ghi:** "phương án A đã bị bác". §6.2 mục 1 vẫn có hiệu lực theo chiều ngược lại: MVIC là **co đẳng trường tối đa**, còn phương án A là **set neo chuẩn hoá dưới cực đại** — khác loại, nên một thất bại của MVIC **không** kết luận thay cho nó.
>
> Vì vậy **nhánh độ nhạy của W0 giờ là phép thử có nội dung**: nếu `A1` vẫn âm sau khi loại 19 khối neo nhiễu (`row_usable_v3_sens`, note `channel_qc` §6.2), thì lời giải thích "tại neo MVIC nhiễu" mất chỗ đứng và kết quả phải đọc là tính chất của **neo ngoài set nói chung trên dataset này**. Chạy cùng T7. Quy tắc đọc khi hai nhánh lệch chiều đã khoá ở bảng bốn ô của note `channel_qc` §6.2 — **"KẾT LUẬN KHÔNG BỀN"**.

#### (6) CHIỀU CỦA L1 BỊ ÉP VỀ MẶT CƠ HỌC — chuyển câu hỏi có thông tin sang đại lượng khác

`L1 = RMSE(count_k_load) − RMSE(G-sel)` **ở điều kiện bỏ tải**. Nhưng `count_k_load` là bảng tra khoá `(rep_idx, load_pct)`, mà train chỉ có tải 35/45% còn test toàn tải 55% — nên **mọi hàng test đều trượt ô**, `fallback_frac = 100%`, và dự đoán của nó **bằng đúng `naive`**. Điều này đúng theo cấu trúc, không phụ thuộc dữ liệu.

> **Hệ quả:** `L1` ở W2a **là** `RMSE(naive) − RMSE(G-sel)` đội tên khác. Nó dương gần như chắc chắn, và **việc nó dương không mang thông tin mới** về K2 — đúng dạng cảnh báo đã ghi trong quy tắc lát cắt: *khi chiều của một phép so bị ép về mặt cơ học thì kết quả đúng chiều không phải bằng chứng*.

`L1` **giữ nguyên định nghĩa và vẫn được chấm** (đã khoá ở §3, không nới). Nhưng câu hỏi có thông tin được chuyển sang hai đại lượng khai ngay tại đây, **trước khi chạy**:

| | định nghĩa | vì sao đây mới là phép thử | `expected_sign` |
|---|---|---|---|
| **L1′** | `RMSE(count_extrap) − RMSE(G-sel)` | `count_extrap` **không suy biến**: nó ngoại suy `ln(N)` theo tải nên vẫn dự đoán được ở tải chưa gặp. Đây là đối thủ thật của K2. | **+1** |
| **L1″** | `RMSE(count_k) − RMSE(G-sel)` | `count_k` khoá theo `rep_idx` nên **mọi ô đều có mặt** kể cả khi tải đổi; nó là bộ đếm rẻ nhất mà vẫn sống. | **+1** |

Cả hai vào họ **H-LOAD** cùng L1/L2/L3, nên **m = 5**, Holm step-down trong họ. Mở rộng họ **làm ngưỡng chặt hơn**, không lỏng hơn, nên đây không phải nới điều kiện.

**Dự đoán khai trước, kèm lý do cơ học** — `count_extrap` ở T5 đạt 15.58% trong **chế độ nội suy** với `|N̂ − N|/N` trung vị 19.5% (§9.7). Ở W2a nó phải **ngoại suy ra ngoài dải tải đã thấy**, mà quan hệ `ln(N) ~ load_pct` khớp trên đúng hai điểm (35, 45) rồi bắn tới 55 — sai số ngoại suy sẽ lớn hơn hẳn. Vậy:

> `L1′` **dương, +1 đến +5pp**, độ tin **thấp**. `L1″` **âm, −2 đến −8pp** (bộ đếm theo `k` vẫn thắng), độ tin **trung bình** — vì `count_k` không phụ thuộc tải chút nào nên nó chỉ mất đúng phần do phân bố `N` dịch, và ở §9.9 nó đã hơn `G-sel` tới 7.82pp.
> **Nếu `L1″` dương thì K2 sống ở dạng mạnh nhất có thể trên dataset này.** Nếu `L1′` âm thì K2 chết cả ở dạng yếu.

Và phải in `|N̂ − N|/N` của `count_extrap` ở chế độ ngoại suy cạnh bảng, để so với mốc nội suy 19.5% của §9.7 — đó là phép kiểm xem cơ chế có đúng như giải thích không.

#### (7) CÙNG BẪY ĐÓ LẶP LẠI Ở W2b — và một phép kiểm mã đã thấy số của 2 đơn vị

**Khai minh bạch trước:** để kiểm đường chạy của `wsd_w2b_t7.py` tôi đã chạy thử **2 đơn vị** (S1 `task3_55i`, S1 `task6_55e`), một dòng B và một dòng C mỗi đơn vị, không ghi artifact nào. Vậy mục này được viết **sau khi đã thấy 2 con số**, không phải trước. Ghi ra để sau này kiểm được, theo §10.2.

Hai điều thấy ở phép kiểm mã đó, cả hai đều là **hệ quả cấu trúc**, không phải kết quả:

1. `RMSE(count_k_load) = RMSE(count_k_load_mv) = RMSE(naive)` **trùng tới từng chữ số** ở cả dòng B lẫn dòng C — đúng như §9.10(6): bảng khoá theo `load_pct` trượt 100% ô ở tải chưa gặp. Vậy `adv(X)` như định nghĩa ở §9.10(4) **là** `RMSE(naive|X) − RMSE(G-sel|X)`, và **L2/L3 đang đo "mô hình hơn naive bao nhiêu", không đo "mô hình hơn bộ đếm bao nhiêu"**.
2. Trong dòng **C**, `count_k` mạnh lên **rất nhiều** (ở đơn vị S1 IR: 0.0292 so với 0.1184 ở dòng B). Đây cũng bị ép cơ học: caliper chọn train có `N ≈ N_test`, nên bảng tra theo `k` cho ra gần đúng `k/N_test`. **Việc bộ đếm thắng trong C không mang thông tin** — nó là cùng một vấn đề mà §6.2 mục 3 đã khoá: ghép cặp `N_total` là điều kiện hoá trên biến trung gian.

> **Mở rộng, cùng lý lẽ với §9.10(6), khai trước khi chạy bản đầy đủ:** mọi dòng A/B/C in thêm `adv′` và `adv″` dùng **mốc không suy biến**:
> `adv′(X) = RMSE(count_extrap|X) − RMSE(G-sel|X)` và `adv″(X) = RMSE(count_k|X) − RMSE(G-sel|X)`,
> kèm `L2′ = adv′(C) − adv′(B)`, `L3′ = adv′(B) − adv′(A)` và bản `″` tương ứng.
>
> **L2 và L3 theo định nghĩa đã khoá vẫn là con số chính** và vẫn đi qua `verdict()` với `expected_sign = −1`. Các bản `′`/`″` là **chẩn đoán đi kèm bắt buộc**, không thay thế, và **không** được dùng để chọn phát biểu thuận hơn.
>
> **Dự đoán khai trước cho bản `″`:** `L2″` **âm và rất lớn** (≫ |L2|), vì `count_k` được caliper tặng cho đúng `N_test`. Nếu điều đó xảy ra thì nó **không** là bằng chứng chống K2; phát biểu đúng đã khoá sẵn ở §6.2 mục 3: *"trên dataset này không tách được hiệu ứng mức tải khỏi hiệu ứng độ dài set"*.

### §9.11 — W0 CHẤM CHÍNH THỨC, HAI NHÁNH · 2026-09-19 · `preprocessing/wsd_w0_sens.py` + `wsd_w0_stats.py`

Nhánh chính đọc từ artifact đóng băng `wsd_w1_t6_folds.csv` (**không** huấn luyện lại). Nhánh độ nhạy: `data/results/wsd_w0_sens_folds.csv`, 17 770 hàng chấm (mặt nạ `row_usable_v3_sens` + lọc IQR, hàng rào `[10.0, 42.5]`), LOSO 34 fold, RF(200, depth 10, seed 42), cluster bootstrap theo subject 10 000 lần. Họ **H-ANCHOR, m = 2, Holm trong họ**, chấm **riêng từng nhánh**.

| | nhánh chính (19 047 hàng) | nhánh độ nhạy (17 770 hàng) | khai trước §4 |
|---|---|---|---|
| **A1** = `RMSE(N1-B) − RMSE(N1-A)` | **−2.70pp** CI [−3.28, −2.05], Holm 0.0002 → **REVERSED** | **−2.63pp** CI [−3.22, −1.97], Holm 0.0002 → **REVERSED** | +0.5pp [−1.5, +2.5] — **SAI, ngược chiều** |
| **A2** = `RMSE(F0) − RMSE(N1-A)` | −0.33pp CI [−0.79, +0.12], Holm 0.1416 → **INCONCLUSIVE** | −0.25pp CI [−0.73, +0.23], Holm 0.2976 → **INCONCLUSIVE** | +1.5pp [−0.5, +4.0] — **SAI** |
| `naive` | 24.80% | 24.73% | — |
| C1 (chẩn đoán) | −8.26pp [−9.38, −7.09] | −8.36pp [−9.38, −7.29] | — |
| C3 (chẩn đoán) | +1.41pp [+0.82, +2.00] | +1.50pp [+0.87, +2.12] | — |

**BẢNG BỐN Ô [note `channel_qc` §6.2]:** A1 **âm ở cả hai nhánh** → ô 2 → **kết luận BỀN trước chất lượng neo**. A2 **INCONCLUSIVE ở cả hai nhánh** → không đọc chiều; viết *"chưa đủ bằng chứng"*, **không** viết *"bằng nhau"*.

> **ĐIỂM QUAN TRỌNG NHẤT CỦA PHÉP THỬ NÀY.** Loại **19 khối neo nhiễu nhất** (5.6% số hàng) làm A1 dịch **0.07pp**, tức **2.6%** độ lớn hiệu ứng, và CI hai nhánh chồng gần như hoàn toàn. Vậy lời giải thích *"neo MVIC thua vì nó nhiễu"* **không đứng được**: loại đúng phần nhiễu nhất mà kết quả không nhúc nhích. Phát biểu được phép nâng lên một bậc so với §9.9: **neo MVIC thua neo trong set trên dataset này không phải do chất lượng đo của neo.**
>
> Vẫn **cấm** phát biểu *"neo ngoài set không có tác dụng"* — phạm vi phép đo chỉ phủ **MVIC**, và A2 cho thấy nó cũng **không hơn được đặc trưng thô**, tức phần "chuẩn hoá theo neo" đang không đóng góp gì đo được, chứ không phải neo ngoài set nói chung bị bác.

**PHẠM VI CẤP PHÉP — KHÔNG có gì được đổi.** §6.1 chỉ cấp phép khi **W0 CONFIRMED**; ở đây W0 **REVERSED**, nên điều khoản đó **không kích hoạt**. T0 §2.2 khoá `N1-A` là cấu hình chính như một **quyết định thiết kế**, không phải hệ quả của W0, nên nó **giữ nguyên** cho W1/W2 (vốn đã chạy như vậy). Đổi cấu hình chính sang `N1-B` **sau khi thấy A1** sẽ là chọn cấu hình theo kết quả — **T0 không phủ ô "W0 REVERSED"**, nên việc này **để mở, cần người quyết**, không tự quyết ở đây.

**Hệ quả cho WP4** đã ghi ở §9.10(5): hạ mức tin vào phương án A, **không** bác nó. Nhánh độ nhạy vừa làm hệ quả đó **chắc hơn**: nó loại bỏ được cách bào chữa dễ nhất.

### §9.12 — T7 / W2a + W2b · 2026-09-20 · pipeline `wsd_v3_competitors / T0-2026-09-18 + channel_qc + w2a_t7 / + w2b_t7`

`preprocessing/wsd_w2a_t7.py` → `data/results/wsd_w2a_t7_trials.csv` (30 phút); `preprocessing/wsd_w2b_t7.py` → `data/results/wsd_w2b_t7_trials.csv` (41 phút); `preprocessing/wsd_t7_stats.py` (chấm, chỉ đọc).

**Đơn vị = 1 trial test**, 61 trial (IR 31 | ER 30) thuộc **33 subject**, 5 478 hàng chấm. Cluster bootstrap theo **subject** 10 000 lần, seed 42. Train W2a 13 011–13 413 hàng (tải 35/45%, `subject ≠ s`). **CẤM** quy tắc "thắng ở x/y fold" [§2.5(4)].

#### W2a — BẢNG BA CỘT, điều kiện bỏ tải

| cấu hình | loại | RMSE | CI 95% | hơn `naive` | W1 (§9.9) | đổi |
|---|---|---|---|---|---|---|
| `naive` | bộ đếm | 24.00% | [23.76, 24.24] | — | 24.80% | −0.80pp |
| `count_k` | bộ đếm | 18.00% | [16.09, 20.03] | 23.76% | 15.50% | **+2.50pp** |
| `count_time` | bộ đếm | 17.65% | [15.75, 19.71] | 25.29% | 14.92% | +2.73pp |
| `count_k_load` | bộ đếm | **24.00%** | [23.76, 24.24] | **0.00%** | 15.06% | **+8.94pp** |
| `count_k_load_mv` | bộ đếm | **24.00%** | [23.76, 24.24] | **0.00%** | 12.67% | +11.33pp |
| **`count_extrap`** | bộ đếm | **13.08%** | [11.34, 14.84] | **46.18%** | 13.90% | **−0.82pp** |
| `F0` | mô hình | 22.19% | [21.70, 22.69] | 7.58% | 22.99% | −0.80pp |
| `N1-A` | mô hình | 22.57% | [21.97, 23.17] | 5.98% | 23.32% | −0.75pp |
| **`N1-B`** | mô hình | **19.64%** | [18.72, 20.67] | 18.18% | 20.62% | −0.98pp |
| `N1-B-z` | mô hình | 20.43% | [19.67, 21.24] | 14.93% | 21.43% | −1.00pp |
| `G-sel` | mô hình | 22.57% | [21.97, 23.17] | 6.00% | 23.32% | −0.75pp |
| `G-sel_shuf` | control | 23.93% | [23.66, 24.19] | 0.34% | — | — |

`fallback_frac` của `count_k_load` và `count_k_load_mv` = **100.00% ở cả 61 trial**, và RMSE của chúng **bằng `naive` tới từng chữ số** — đúng như §9.10(6) khai trước.

**Theo động tác** (cổng lực G2: IR 31 | ER 30, **ĐẠT**):

| | `naive` | `count_k` | `count_extrap` | `N1-B` | `G-sel` |
|---|---|---|---|---|---|
| IR (31) | 24.68% | **13.76%** | 14.66% | 20.42% | 23.56% |
| ER (30) | 23.30% | 22.39% | **11.45%** | 18.84% | 21.54% |

#### HỌ H-LOAD (m = 5, Holm step-down trong họ)

| | đại lượng | delta | CI 95% | Holm | khai trước §4.4 / §9.10(6) | trạng thái |
|---|---|---|---|---|---|---|
| **L1** | `count_k_load − G-sel` | **+1.44pp** | [+0.89, +1.96] | 0.0005 | +3 đến +8pp — **SAI, nhỏ hơn** | **CONFIRMED** *(chiều bị ép)* |
| **L1′** | `count_extrap − G-sel` | **−9.49pp** | [−11.22, −7.72] | 0.0005 | +1 đến +5pp — **SAI, ngược chiều** | **REVERSED** |
| **L1″** | `count_k − G-sel` | **−4.57pp** | [−6.78, −2.22] | 0.0005 | −2 đến −8pp — **ĐÚNG** | **REVERSED** |
| **L2** | `adv(C) − adv(B)` | **+0.11pp** | [−0.26, +0.47] | 0.5764 | âm, ≥ nửa L1 — **SAI** | **INCONCLUSIVE** |
| **L3** | `adv(B) − adv(A)` | **−0.58pp** | [−0.75, −0.40] | 0.0005 | −1 đến −4pp — **SAI về độ lớn**, đúng chiều | **CONFIRMED** |

`adv(X) = RMSE(count_k_load|X) − RMSE(G-sel|X)` theo cách đọc khoá ở §9.10(4); vì `count_k_load` suy biến nên đây **là** `naive − G-sel`.

#### W2b — BỘ BA A/B/C, caliper ±20%

Hàng train trung vị: **A 13 131 | B 3 830 | C 3 690** (C: 40 trial train trung vị, dải 312–6 006 hàng). Độ tán 20 seed của B, SD trung bình qua trial: `G-sel` **1.11pp**, `naive` 0.04pp.

| dòng | `naive` | `count_k` | `count_extrap` | `count_k_load` | `G-sel` | `G-sel_shuf` |
|---|---|---|---|---|---|---|
| **A** | 24.00% | 18.00% | 13.08% | 24.00% | 22.57% | 23.93% |
| **B** | 24.01% | 18.19% | 15.73% | 24.01% | 23.15% | — |
| **C** | 23.39% | **4.00%** | 5.54% | 23.39% | 22.42% | 23.66% |

| mốc | adv(A) | adv(B) | adv(C) | L3 = B−A | L2 = C−B |
|---|---|---|---|---|---|
| `count_k_load` *(đã khoá)* | +1.44pp | +0.85pp | +0.96pp | **−0.58pp** | **+0.11pp** |
| `count_extrap` | −9.49pp | −7.43pp | −16.89pp | +2.06pp [+1.27, +2.87] | −9.46pp [−11.03, −7.91] |
| `count_k` | −4.57pp | −4.96pp | −18.42pp | −0.40pp [−0.65, −0.15] | **−13.46pp** [−15.11, −11.90] |

**Độ nhạy caliper** (kết luận chính chỉ lấy từ ±20%): ±15% → 60 trial (1 trial không đủ hai mức tải), `G-sel` 22.46%, `count_k` **2.40%**, L2 +0.09pp; ±20% → 61 trial, `count_k` 4.00%, L2 +0.11pp; ±25% → 61 trial, `count_k` 4.96%, L2 +0.16pp. **L2 phẳng ở cả ba độ rộng.**

`count_k` đạt **4.00%** ở dòng C đúng như §9.10(7) dự đoán, và **không mang thông tin**: caliper chọn train có `N ≈ N_test` nên bảng tra theo `k` cho ra gần đúng `k/N_test`. Đây là điều kiện hoá trên biến trung gian [§6.2 mục 3].

#### RẼ NHÁNH G2 — **Ô 2**

`L1 = CONFIRMED`, `L2 = phẳng` (CI [−0.26, +0.47]pp, **hẹp**), cổng lực IR 31 / ER 30 **ĐẠT** → **không** phải ô 3 ("INCONCLUSIVE do thiếu lực"), mà là **ô 2**.

> **Nhánh bài: BÀI PHƯƠNG PHÁP.** Phát biểu bắt buộc, nguyên văn [§6.2 mục 3]: *"Trên dataset này không tách được hiệu ứng mức tải khỏi hiệu ứng độ dài set."*

#### K2 — kết luận

`G-sel` thua **mọi** bộ đếm không suy biến ở tải chưa gặp: `count_extrap` **−9.49pp**, `count_k` **−4.57pp**, `count_time` −4.92pp. Kể cả cấu hình sEMG tốt nhất `N1-B` (19.64%) vẫn thua `count_extrap` (13.08%) **6.56pp** và thua `count_k` (18.00%) 1.64pp.

> **K2 không sống trên dataset này.** sEMG **không** bền hơn bộ đếm khi mức tải dịch chuyển. Phát biểu phải kèm ba điều kiện phạm vi: (a) chỉ đúng cho **dịch chuyển tải trong giao thức WSD**, không phải mọi dịch chuyển phân bố; (b) lọc IQR đã làm bài toán **dễ hơn** cho bộ đếm [§9.10(2)], nên đây là **cận dưới** của khoảng cách; (c) control nhãn xáo vẫn dương (`G-sel_shuf − G-sel` = **+1.36pp**), nên mô hình **vẫn học tín hiệu thật** — cấm viết "sEMG không mang thông tin".

**DỰ ĐOÁN CƠ CHẾ SAI, ghi theo §10.2.** §9.10(6) dự đoán sai số ngoại suy `N̂` của `count_extrap` sẽ **lớn hơn hẳn** chế độ nội suy. Đo được: `|N̂ − N|/N` trung vị **19.6%** ở chế độ ngoại suy so với **19.5%** ở chế độ nội suy (§9.7) — **gần như không đổi**; p90 còn **giảm** (40.7% so với 55.6%). Theo động tác: ER 15.3%, IR 23.7%. Vậy quan hệ `ln(N) ~ load_pct` **ngoại suy tốt ra ngoài dải**, và đó là lý do cơ học vì sao `count_extrap` không suy yếu. Cơ chế tôi đưa ra để biện minh cho dự đoán L1′ là **sai**, ghi lại thay vì sửa dự đoán.

**QUYẾT ĐỊNH MỚI — D15 (dòng B, điều kiện hợp lệ).** Một lần bốc mẫu con của B có thể thiếu hẳn một mức tải (đã xảy ra thật, đơn vị 26/61, làm hỏng cả run đầu). Điều kiện hợp lệ của C (**≥ 1 trial ở mỗi mức tải**, §2.5) áp luôn cho B; lần bốc thiếu tải là **lần bốc hỏng**, bốc lại với seed con tăng dần, **không nới điều kiện**, và số lần bốc lại ghi vào output: **19 lần trên 1 220 lượt, tối đa 3**. Phân tầng vẫn **chỉ theo bin `N`** đúng như §2.6 khoá; **không** thêm phân tầng theo tải vì đó là đổi thiết kế.

### §9.13 — BỐN ĐIỀU KHOẢN KHAI TRƯỚC W3 / W5 · 2026-09-20

*Cả bốn điều khoản dưới đây viết **trước** khi chạy bất kỳ mô hình nào của W3 hay W5.*

#### (1) QUYẾT ĐỊNH — GIỮ `N1-A` LÀM CẤU HÌNH CHÍNH, và nghĩa vụ báo cáo `N1-B`

§9.11 để mở câu hỏi "W0 ra REVERSED thì có đổi cấu hình chính không", vì T0 §6.1 chỉ phủ ô **CONFIRMED**. Trưởng nhóm quyết ngày 2026-09-20: **giữ `N1-A`**.

Lý do, ghi nguyên văn để sau này phê phán được:

> Đổi cấu hình chính sau khi đã thấy A1 là **chọn cấu hình theo kết quả**. Và một ô **không được T0 phủ thì không phải giấy phép để tự quyết — nó là lý do phải giữ nguyên.**

Việc ô "W0 REVERSED" để trống trong T0 là một **khiếm khuyết của phần khai trước**. Cách xử lý đúng với khiếm khuyết đó là **ghi nhận nó ở đây**, không phải lấp nó bằng một lựa chọn hậu nghiệm. Đây cũng là hệ quả đúng của §2.2 (lock thiết kế) và của nguyên tắc "lựa chọn hậu nghiệm phải khai rõ, không được lặng lẽ thay con số đã khai trước".

**Nghĩa vụ đi kèm, bắt buộc từ đây trở đi:** `N1-B` **phải xuất hiện đầy đủ trong mọi bảng** của bài, với nhãn rõ ràng — *"cấu hình sEMG tốt nhất đo được trên dataset này"* — và kèm câu *"không phải cấu hình chính đã khai trước"*. Giữ nguyên lựa chọn đã khoá **không** có nghĩa là giấu con số tốt hơn; người đọc cần thấy cả hai.

**Kết luận K2 không phụ thuộc lựa chọn này**, và đó là lý do lựa chọn bảo thủ hơn cũng an toàn: ở W2a, `N1-B` đạt **19.64%** và vẫn thua `count_extrap` **13.08%** (−6.56pp) lẫn `count_k` **18.00%** (−1.64pp).

#### (2) BẢNG ĐIỂM DỰ ĐOÁN TOÀN PHẠM VI WSD — đếm lại, và hai lỗi đếm ở §9.7 / §9.9

Đếm từ **chính các mục §9 đã khoá**, không hồi tố thêm dự đoán nào, không đọc lại Zenodo. Đơn vị đếm = một dự đoán đã khai trước và đã được chấm.

| nguồn | số dự đoán | đúng | sai |
|---|---|---|---|
| §9.1 (T1/T2/T2b) | 4 | 2 | 2 |
| §9.3 (T3) | 1 | 0 | 1 |
| §9.7 (T5) | 5 | 1 | 4 |
| §9.9 (T6 / W1) | 6 | 2 | 4 |
| §9.10 (khai trước T7) | 2 | 0 | 2 |
| §9.11 (W0) | 2 | 0 | 2 |
| §9.12 (T7 / W2a+W2b) | 6 | 1 | 5 |
| **tổng** | **26** | **6** | **20** |

**Hai lỗi đếm trong chính §9, ghi lại chứ không sửa** (theo §10.2 và tiền lệ "artifact đã đóng gói thì cập nhật kết luận, không sửa lịch sử"):

1. §9.9 mở đầu bằng *"BẢNG ĐIỂM DỰ ĐOÁN §4.3 — 3 sai / 3 đúng"*, nhưng bảng ngay dưới nó có **4 SAI / 2 ĐÚNG**. Con số đúng là 4/6 sai.
2. §9.7 mở đầu bằng *"cả ba đều sai CÙNG MỘT CHIỀU: bộ đếm mạnh hơn tôi tưởng"*, nhưng bảng có **4 dòng SAI**, và một trong bốn dòng đó (`MAE(count_k_load)` = 2.689 rep so với dải 1.8–2.4) sai theo chiều **bộ đếm YẾU hơn** dự đoán, không mạnh hơn. Câu tóm tắt đó rộng hơn số liệu.

**Phân loại chiều của 20 dự đoán sai.** Trục có nghĩa duy nhất là *"phần phức tạp của sEMG mua được bao nhiêu so với một phương án đơn giản hơn"* — bộ đếm, đặc trưng thô, hoặc neo trong set. Mười một dự đoán sai nằm trên trục đó:

| chiều | số | các dự đoán |
|---|---|---|
| **đánh giá CAO quá phần sEMG mua được** | **10** | `count_k` và `count_k_load` thấp hơn dải ở cả T5 lẫn T6 (4); C1 âm sâu hơn dải (1); A1 ngược chiều và A2 sai (2); L1 nhỏ hơn dải, L1′ ngược chiều (2); cơ chế "sai số ngoại suy của `count_extrap` sẽ lớn hơn hẳn" (1) |
| đánh giá THẤP quá | 1 | `MAE(count_k_load)` cao hơn dải ở T5 — và ngay cả dòng này, `MAE(naive)` cũng cao hơn dải cùng lúc, nên phần lớn là **dịch mức của cả nhãn** do đổi tập hàng, không phải chiều thật |
| không nằm trên trục | 9 | sàn nhiễu T2b, cơ chế lệch pha EMG↔gyro, "0/54 cột ≤ 0", `MAE(naive)` T5, khoảng tương đương `count_time` ở T6, phân bố 21 trial bị cắt, cỡ mẫu ±15%, L2, L3 (độ lớn) |

> **Vậy: trong 11 dự đoán sai có liên quan tới trục "sEMG so với phương án đơn giản hơn", 10 lệch cùng một chiều.**

**Phạm vi phát biểu, khoá tại đây.** §10.8 của bản tổng hợp Zenodo ghi tỉ lệ đúng/sai nhưng **không ghi chiều của từng dự đoán**; đọc lại chiều đó sẽ phải mở lại các note Zenodo từng mục, nên **không làm**, và **không được phát biểu** rằng thiên lệch này đã được đo trên hai dataset ở cùng một mức chi tiết. Con số Zenodo được dùng **chỉ ở mức tổng**, đúng như §10.8 ghi: phía agent **9 đúng / 15 sai** trên 24 dự đoán; phía trưởng nhóm **2 đúng / 3 sai** trên 5. Phát biểu được phép trong bài:

> Trên WSD4FEDSRM, nơi chiều của từng dự đoán được ghi trước khi chạy, 20/26 dự đoán sai, và 10 trong 11 dự đoán sai có liên quan tới so sánh sEMG-với-phương-án-đơn-giản đều lệch cùng một chiều: **đánh giá cao quá phần mà sEMG mua được**. Trên Zenodo, tỉ lệ sai cũng cao (15/24 ở phía agent) nhưng chiều không được ghi ở mức từng dự đoán nên không gộp vào con số này.

**Dùng làm gì.** Bảng này vào bài như **một bảng hoặc một hình trong phần kết quả**, không phải một câu trong Discussion. Lý do: nó là bằng chứng bằng số cho chính luận điểm phương pháp của bài — cột đối chứng bộ đếm bị bỏ qua trong y văn *vì trực giác nói rằng không cần*, và trực giác đó sai có hệ thống. Nó biến "chúng tôi đề xuất một chuẩn mực" thành "chúng tôi đo được vì sao chuẩn mực đó cần thiết".

#### (3) W3 — cách đọc dấu đã khai, và một DISCLOSURE đại số

**Mâu thuẫn dấu, lần thứ ba trong tài liệu khoá.** Kế hoạch §T8 và §9.8(2) đều mô tả W3 bằng chữ *"khoảng cách **co lại** khi bộ đếm biết thêm biến"*, nhưng biểu thức ở §9.8(2) viết `(sEMG − count_k_load) − (sEMG − count_k_load_mv) > 0`, mà biểu thức đó rút gọn thành `RMSE(count_k_load_mv) − RMSE(count_k_load) > 0`, tức bộ đếm biết động tác phải **xấu đi** — ngược hẳn với chữ "co lại" và ngược với §9.7 (17.18% → 14.54%). Không sửa §9.8; **khai cách đọc** như §9.10(4) đã làm với L2/L3:

> `gap(X) = RMSE(X) − RMSE(G-sel)` (lợi thế của sEMG so với đối thủ X)
> `S_load = gap(count_k) − gap(count_k_load)` · `S_mv = gap(count_k_load) − gap(count_k_load_mv)`
> **Dự đoán:** cả hai **dương** (lợi thế của sEMG co lại khi bộ đếm biết thêm biến), và `|S_mv| > |S_load|` (§9.8(2): biến mạnh là động tác, không phải tải). RMSE thô của mọi dòng vẫn in đầy đủ.

**DISCLOSURE, khai trước khi chạy — đại lượng W3 đã khoá không mang thông tin về sEMG.** Về đại số, `gap(A) − gap(B) = RMSE(A) − RMSE(B)`: **số hạng `G-sel` triệt tiêu**. Nghĩa là W3(a) là một phép so **bộ đếm với bộ đếm**, và nó sẽ cho cùng một câu trả lời dù mô hình sEMG tốt hay tệ. Script assert đẳng thức này bằng số tới 1e-12 để người đọc thấy, chứ không chỉ đọc lời văn. Hệ quả phải viết trong bài: **W3(a) mô tả được `movement`/`load_pct` giải thích bao nhiêu phương sai FCF cho một bảng tra, nhưng không kiểm được câu "thông tin sEMG gần trùng với thông tin bài tập"**. Đây là **lần thứ ba** một đại lượng khai trước hoá ra không hỏi được câu nó định hỏi (sau L1 ở §9.10(6) và dòng C `count_k` ở §9.10(7)).

**W3(b) — phép thử không triệt tiêu, thêm vào vì (a) rỗng.** K3 nói *thông tin sEMG gần trùng với "đây là bài tập nào"*. Phép thử trực tiếp: lấy **đúng 36 cột mà `G-sel` đã chọn in-fold ở T6** (đọc lại từ artifact đóng băng, **không chọn lại**, nên không tiêu bậc tự do chọn đặc trưng), phân loại `movement` và `load_pct` bằng RF, LOSO 34 fold, mốc so = lớp đa số của train. Nhánh control chạy song song: hoán vị nhãn **ở mức trial** trong train (xáo trong trial vô nghĩa vì nhãn là hằng số trong trial).

| đại lượng | dự đoán | độ tin |
|---|---|---|
| acc `movement`, mức hàng (đa số ≈ 0.50) | **≥ 0.90** | **cao** — IR và ER hoạt hoá infraspinatus so với pectoralis/lat theo hai chiều khác hẳn |
| acc `load_pct`, mức hàng (đa số ≈ 0.33) | **0.45–0.65** | trung bình — `N1-A` chia cho neo MVIC độc lập tải nên biên độ tuyệt đối còn lại, nhưng biến thiên giữa người lớn |
| acc nhánh xáo, cả hai nhãn | ≈ mức đa số | cao |

**Cách đọc khai trước:** acc `movement` cao **xác nhận cơ chế K3 ở mức mô tả** — không gian đặc trưng sEMG mang "động tác nào" gần như cho không, nên một bộ đếm được cho biết động tác đang lấy cùng thông tin đó bằng đường rẻ hơn. Nó **không** cho phép viết "sEMG chỉ mang thông tin động tác": đó là một phát biểu mạnh hơn số liệu.

**Một cấu hình ĐÃ CÂN NHẮC VÀ KHÔNG CHẠY, ghi trước khi thấy số W3.** Bản lai `G-sel + k` (đưa `rep_idx` vào mô hình, kiểu A8 của Zenodo) là câu hỏi hay và sẽ là câu hỏi đầu của reviewer, nhưng nó là **một cấu hình mới**, tức tiêu **suất lát cắt bổ sung duy nhất** của §8.1. Quyết định: **không chạy trong phiên này**, và ghi lại ở đây để sau này không ai chạy nó rồi mô tả như một phần của W3.

#### (4) W5 — tập hàng, nghĩa vụ, và phát biểu tối đa viết TRƯỚC khi chạy

**Tập hàng.** W5 chạy trên **đúng tập hàng của T6/W1** (mặt nạ QC kênh ∧ GT2 ∧ lọc IQR), để W1 và W5 đặt cạnh nhau được [§7.1]. Các con số tuyệt đối của §4.5 (`MAE(naive)` 2.3–2.8 rep, `MAE(count_k_load)` 1.8–2.4 rep) khai **trước phân đoạn, trước mặt nạ, trước GT2**, và §9.7 đã chấm chúng SAI trên một tập hàng khác nữa. Chúng **sẽ dịch tiếp** ở W5, và điều đó **không phải phát hiện** — đây là lần thứ ba của bài học *"ép cơ học chỉ đúng khi tập hàng đã cố định"*. In `MAE(naive)` của cả hai tập để người đọc thấy.

**Mức quyết định không đổi.** `R1 ≥ +0.25 rep` là một **hiệu**, không phải một mức tuyệt đối, nên nó không trôi theo tập hàng. Giữ nguyên [§4.5].

**Ba nghĩa vụ báo cáo, đều đã khoá trước:** (i) §9.2 — in tỉ lệ hàng test lùi về naive của `count_k_load` **cạnh** MAE, vì một `R1` dương có thể chỉ là artefact của bảng tra thưa; (ii) §9.7 — in `MAE(count_k_load_mv)` **cạnh** `R1`, vì vượt `count_k_load` không đồng nghĩa với vượt bộ đếm tốt nhất; (iii) §9.13(1) — `N1-B` có mặt trong bảng với nhãn đầy đủ.

**Phát biểu tối đa, viết TRƯỚC khi thấy số.** Điều này đúng dù W5 ra sao, nên viết bây giờ để lúc đó khỏi tranh luận:

> **W5 không lật được kết luận của W1 và W2** [§6.2 mục 2]. Nếu `R1` vượt mức §4.5 thì phát biểu tối đa là: *"sEMG có đóng góp đo được ở vùng gần failure, trong khi không có đóng góp ở FCF toàn dải."* Đó là một phát biểu **hẹp**, và nó **không khôi phục con số headline**.


### §9.14 — T8 / T9 · W3 + W5 · 2026-09-20 · pipeline `wsd_v3_competitors / T0-2026-09-18 + channel_qc + w3_t8 / + w3_fullspace / + w5_t9`

Script: `preprocessing/wsd_w3_t8.py` → `data/results/wsd_w3_t8_folds.csv` · `preprocessing/wsd_w3_fullspace.py` → `data/results/wsd_w3_fullspace_folds.csv` · `preprocessing/wsd_w5_t9.py` → `data/results/wsd_w5_t9_folds.csv` · chấm ở `preprocessing/wsd_w5_stats.py` (chỉ đọc).

#### (1) W3(a) — đại lượng đã khoá, và nó RỖNG đúng như §9.13(3) khai trước

Trên tập hàng W1 (34 fold LOSO, 19 047 hàng):

| dòng | RMSE |
|---|---|
| `count_k` | 15.50% |
| `count_k_load` | 15.06% |
| `count_k_load_mv` | **12.67%** |
| `G-sel` | 23.32% |

| đại lượng | giá trị | CI 95% | p | dự đoán §9.13(3) |
|---|---|---|---|---|
| `S_load` = gap(`count_k`) − gap(`count_k_load`) | **+0.45pp** | [−0.06, +0.93] | 0.0818 | dương — **SAI**, không phân biệt được với 0 (điểm ước lượng đúng chiều) |
| `S_mv` = gap(`count_k_load`) − gap(`count_k_load_mv`) | **+2.39pp** | [+1.44, +3.27] | 0.0001 | \|S_mv\| > \|S_load\| — **ĐÚNG** |

**Đẳng thức triệt tiêu đã kiểm bằng số:** `gap(A) − gap(B)` khớp `RMSE(A) − RMSE(B)` tới **1e-12** ở cả bốn dòng. `G-sel` biến mất khỏi đại lượng, đúng như khai trước. Vậy W3(a) **không** kiểm được K3; nó chỉ nói rằng với một bảng tra, **mức tải gần như không thêm gì (+0.45pp) còn động tác thêm thật (+2.39pp)** — lặp lại chuỗi §9.7 trên tập hàng đã lọc.

**Không phải artefact độ phủ ô** [§9.8(1)]: `fallback_frac` max là 1.32% (`count_k`), 2.23% (`count_k_load`), 6.62% (`count_k_load_mv`).

**Ở W2a thì đại lượng này KHÔNG đọc được**, đúng như §9.13(3) khai: cả `count_k_load` lẫn `count_k_load_mv` trượt ô ở **100.00%** hàng test và bằng đúng `naive` (24.00%), nên `S_load` = −6.00pp và `S_mv` = +0.00pp là **dấu vết của sự suy biến**, không phải kết quả. Thay thế mô tả đã khai trước: `RMSE(count_k) − RMSE(count_extrap)` = **+4.92pp** [+2.21, +7.61].

#### (2) W3(b) + W3(c) — **K3 ở dạng gốc KHÔNG lặp lại trên dataset này**

Phân loại LOSO 34 fold, RF(200, depth 10, seed 42), mốc so = **lớp đa số của train**.

| không gian | nhãn | acc hàng | acc trial | lớp đa số | hơn đa số (CI 95%) |
|---|---|---|---|---|---|
| 36 cột `G-sel` (T6, đọc lại) | `movement` | **0.6186** | 0.5515 | 0.5797 | **+0.0389** [+0.0062, +0.0712] |
| 36 cột `G-sel` | `load_pct` | 0.4531 | 0.4804 | 0.3829 | +0.0702 [+0.0384, +0.1029] |
| **cả 54 cột N1-A** | `movement` | **0.6152** | 0.5711 | 0.5797 | **+0.0355** [+0.0021, +0.0688] |
| cả 54 cột N1-A | `load_pct` | 0.4552 | 0.5196 | 0.3829 | +0.0722 [+0.0418, +0.1036] |

**Điều kiện phạm vi đã đóng.** W3(c) chạy trên **cả không gian sEMG** cho 0.6152 so với 0.6186 của tập con — **chênh 0.34pp**. Vậy W3(b) **không** phải artefact của bước chọn đặc trưng mRMR. Phép đo này chọn **sau** khi thấy W3(b) và điều đó được khai ở đầu script: nó không phải một lần tìm lát cắt, vì **cả hai ô kết quả đều bất lợi cho phía mình** (acc cao ⇒ K3 đúng ở dạng gốc và thiết bị sEMG càng khó biện minh; acc thấp ⇒ W3(b) vững), và không ô nào khôi phục được con số headline.

**Kết luận cơ chế, ở đúng mức W3 được phép** (ngoài mọi họ, **không kể như phát hiện** [T0 §3]):

> Trên WSD4FEDSRM, không gian đặc trưng sEMG **gần như không nhận ra được động tác đang làm** (0.62 so với mốc đa số 0.58). Vì vậy lợi thế 2.39pp mà một bảng tra thu được khi biết động tác **không** đến từ việc sEMG mã hoá động tác, mà từ việc **động tác là biến thay thế cho độ dài set**: `N_total` trung vị là IR 32 / 22 / 20 so với ER 19.5 / 16 / 14 ở ba mức tải. **K3 ở dạng đã phát biểu trên Zenodo — "thông tin sEMG gần trùng với đây là bài tập nào" — KHÔNG lặp lại ở đây.**

Điều này **không** cứu được gì cho sEMG: nó chỉ đổi *lý do* vì sao bộ đếm thắng. Lý do đúng trên dataset này là **độ dài set**, cùng một biến đã chi phối W2b (§9.12, ô 2 của G2).

**Nhánh control lệch so với khai trước, ghi lại.** §9.13(3) dự đoán nhánh xáo ≈ mức đa số. Đo được nó **thấp hơn** mức đa số: `movement` −0.0851 [−0.1573, −0.0056], `load_pct` −0.0525 [−0.1082, +0.0049]. Cơ chế: sau khi hoán vị nhãn ở mức trial, RF vẫn học cấu trúc giả và **rải dự đoán qua nhiều lớp** thay vì lùi về lớp đa số. Hệ quả phải giữ: **hiệu "thật − xáo" (+0.124 cho `movement`) THỔI PHỒNG** so với hiệu "thật − đa số" (+0.039). Mốc đúng để đọc là **lớp đa số**, vì đó mới là phương án triển khai được. Cùng bài học mẫu số đã ghi ở §2 quy ước báo cáo.

`acc_trial` **không đọc được** ở nhánh xáo (0.6412 > 0.5515 của nhánh thật): mỗi fold chỉ có ~5 trial test nên phiếu đa số mức trial của một bộ phân loại gần-hằng-số tự động đạt xấp xỉ tỉ lệ lớp đa số. Cột này in để đầy đủ, không dùng để kết luận.

#### (3) W5 / T9 — RIR, và **MỨC QUYẾT ĐỊNH §4.5 KHÔNG ĐẠT, ngược chiều**

19 047 hàng, 182 trial, 34 subject, 34 fold LOSO. Nhãn `RIR_clipped`: trung vị 8.0 rep, sd 3.4943 rep, **chạm trần 44.01%** (so với 50.1% ở §9.6 trên tập hàng trước lọc IQR, và 88.5% của Zenodo).

**BẢNG BA CỘT — MAE(`RIR_clipped`), đơn vị rep, trung bình không trọng số qua 34 fold**

| cấu hình | loại | MAE (rep) | hơn naive | control xáo | thật−xáo | fallback max |
|---|---|---|---|---|---|---|
| `naive` | bộ đếm | 3.107 | 0.00% | — | — | 0.00% |
| `count_k` | bộ đếm | 2.599 | 16.40% | — | — | 1.32% |
| `count_time` | bộ đếm | 2.504 | 19.43% | — | — | 0.00% |
| `count_k_load` | bộ đếm | 2.512 | 19.17% | — | — | 2.23% |
| **`count_k_load_mv`** | bộ đếm | **2.132** | **31.43%** | — | — | 6.62% |
| `count_extrap` | bộ đếm | 2.260 | 27.28% | — | — | 0.00% |
| `F0` | mô hình | 2.814 | 9.42% | 3.050 | +0.237 | — |
| `N1-A` *(cấu hình CHÍNH, §2.2)* | mô hình | 2.861 | 7.91% | 3.085 | +0.224 | — |
| **`N1-B`** *(cấu hình sEMG **tốt nhất đo được**, **không** phải cấu hình chính — §9.13(1))* | mô hình | **2.589** | 16.67% | 3.091 | +0.502 | — |
| `N1-B-z` | mô hình | 2.668 | 14.12% | 3.074 | +0.405 | — |
| `G-sel` | mô hình | 2.861 | 7.89% | 3.081 | +0.220 | — |

**HỌ H-RIR (m = 2, Holm step-down trong họ)**

| | đại lượng | delta | CI 95% | Holm | dự đoán §4.5 | trạng thái |
|---|---|---|---|---|---|---|
| **R1** | `MAE(count_k_load) − MAE(G-sel)` | **−0.349 rep** | [−0.458, −0.234] | 0.0002 | −0.1 đến +0.3 rep — **SAI**, dưới dải | **REVERSED** |
| **R2** | `MAE(count_k) − MAE(G-sel)` | **−0.263 rep** | [−0.361, −0.160] | 0.0002 | (§4.5 không khai dải) | **REVERSED** |

> **MỨC QUYẾT ĐỊNH [T0 §4.5]: KHÔNG ĐẠT.** Điều kiện là `R1 ≥ +0.25 rep` và CI không chứa 0. Đo được `R1 = −0.349 rep`, CI **không chứa 0 nhưng nằm trọn ở phía âm**. §6.1 **không kích hoạt**: RIR **không** được đưa lên làm kết quả chính của bài.

**Nghĩa vụ §9.2 đã thực hiện:** `count_k_load` lùi về `naive` ở trung vị **0.00%**, max **2.23%**. Bảng tra **không** thưa, nên R1 âm **không** phải artefact thiếu ô — nó là kết quả thật.

**Nghĩa vụ §9.7 đã thực hiện:** `MAE(count_k_load_mv)` = **2.132 rep**, tức bộ đếm tốt nhất hơn `G-sel` **0.729 rep** [−0.901, −0.539]. Và ngay cả cấu hình sEMG tốt nhất `N1-B` (2.589 rep) cũng thua nó **0.457 rep** [−0.628, −0.274] *(so sánh thứ cấp, hậu nghiệm, khai rõ)*.

**Control nhãn xáo vẫn dương ở mọi cấu hình** (+0.220 đến +0.502 rep). Phân biệt đã giữ suốt dự án được giữ nguyên ở đây: **mô hình có học tín hiệu thật; chỉ là lượng thông tin đó ít hơn thông tin một bộ đếm đã có sẵn.**

**Phát biểu tối đa đã viết trước ở §9.13(4) giờ không cần dùng**, vì nhánh "R1 vượt mức" không xảy ra. Ghi lại rằng nó đã được viết trước, để thấy phát biểu đó không phải hậu nghiệm.

#### (4) BẢNG ĐIỂM DỰ ĐOÁN — cập nhật sau W3 và W5

| nguồn | số dự đoán | đúng | sai |
|---|---|---|---|
| §9.1 → §9.12 (xem §9.13(2)) | 26 | 6 | 20 |
| §9.13(3) — W3 | 5 | 2 | 3 |
| §4.5 — W5 | 4 | 0 | 4 |
| **tổng phạm vi WSD** | **35** | **8** | **27** |

W3: `\|S_mv\| > \|S_load\|` **ĐÚNG**; acc `load_pct` 0.45–0.65 → 0.4531 **ĐÚNG**; `S_load` dương **SAI** (không phân biệt được với 0); acc `movement` ≥ 0.90 → 0.6186 **SAI nặng**; nhánh xáo ≈ đa số → thấp hơn đa số **SAI**.
W5: `MAE(naive)` 2.3–2.8 → **3.107 SAI**; `MAE(count_k_load)` 1.8–2.4 → **2.512 SAI**; `MAE(G-sel)` 1.9–2.5 → **2.861 SAI**; `R1` −0.1..+0.3 → **−0.349 SAI**.

**Phân loại chiều, cập nhật.** Trục = *"sEMG mua được bao nhiêu so với một phương án đơn giản hơn"*.

| chiều | số | thêm mới ở §9.14 |
|---|---|---|
| **đánh giá CAO quá phần sEMG mua được** | **12** | acc `movement` (sEMG hơn lớp đa số chỉ 3.9pp thay vì ≥ 0.90); `R1` dưới dải |
| đánh giá THẤP quá | 2 | `MAE(count_k_load)` cao hơn dải ở **cả T5 lẫn W5** — nhưng ở cả hai lần `MAE(naive)` cũng cao hơn dải cùng lúc, nên cả hai được giải thích tốt hơn bằng **dịch mức của cả nhãn RIR khi đổi tập hàng** chứ không phải một chiều thật |
| không nằm trên trục | 13 | `S_load`; nhánh xáo ≈ đa số; `MAE(naive)` và `MAE(G-sel)` của W5 |

> **Phát biểu được phép:** trong **14** dự đoán sai nằm trên trục sEMG-so-với-phương-án-đơn-giản, **12 lệch cùng một chiều**; hai ngoại lệ đều là dòng MAE **tuyệt đối** đi kèm một dịch mức của cả nhãn, không phải một hiệu.

Bài học tập hàng lại xuất hiện **lần thứ tư**: cả ba mức tuyệt đối của §4.5 đều sai theo cùng một hướng vì §4.5 khai trên tập hàng trước phân đoạn. Mức quyết định `R1` là một **hiệu** nên nó không trôi — và đó chính là lý do §9.13(4) khai trước rằng chỉ mức hiệu mới giữ được.

#### (5) TRẠNG THÁI ĐIỀU KHOẢN DỪNG [T0 §8.1]

Phạm vi WSD đã khoá gồm **W0, W1, W2a, W2b, W3, W5, T2b**. Trạng thái:

| | trạng thái |
|---|---|
| W0 | xong · A1 **REVERSED**, A2 INCONCLUSIVE cả hai nhánh (§9.11) |
| W1 | xong · C1 = −8.26pp, bộ đếm thắng (§9.9) |
| W2a | xong · L1′ **REVERSED**, L1″ **REVERSED** (§9.12) |
| W2b | xong · L2 phẳng, CI hẹp, cổng lực đạt → **ô 2** của G2 (§9.12) |
| W3 | xong · K3 dạng gốc **không lặp lại** (§9.14 mục 2) |
| W5 | xong · R1 **REVERSED**, mức §4.5 **không đạt** (§9.14 mục 3) |
| T2b | **INCONCLUSIVE theo thiết kế**, dừng ở §8.3, không được mở lại trong phạm vi này (§9.1) |

**Suất lát cắt bổ sung duy nhất của §8.1 vẫn CHƯA TIÊU.** Cấu hình lai `G-sel + k` đã được cân nhắc và **không chạy**, ghi trước khi thấy số W3 ở §9.13(3); `W3(c)` không tiêu suất đó vì nó là điều kiện phạm vi của một phép đo đã nằm trong W3.

> **Theo §8.1, phạm vi WSD4FEDSRM tới đây ĐÓNG**, như Zenodo đã đóng. W6 (synergy) nằm **ngoài** điều khoản dừng và lùi sau tuần 7 [kế hoạch §T10]. Mọi phép đo mới ngoài W6 phải khai đủ **năm** điều kiện §10.5 và tiêu suất lát cắt duy nhất còn lại.

