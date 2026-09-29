# DECISION NOTE — Bộ đếm rep trên Zenodo: G12 có hơn một đối thủ triển khai được không

**Ngày viết: 2026-09-13, TRƯỚC KHI CHẠY.** Nhánh `tri`. Mục 1–7 khoá trước khi chạy
`preprocessing/count_baseline_p2.py`; mục 8 điền sau.

---

## 1. Câu hỏi

Mô phỏng nhãn WP4 (DECISION_NOTES_go_criterion_scope.md mục 9.3) cho thấy một bộ dự đoán
chỉ biết số rep đã làm k và mức tải hơn naive 55.8%. Câu hỏi áp ngược lại Zenodo:

> Trên Zenodo, G12 (chỉ sEMG) có hơn một bộ đếm rep không? Và khi đưa k vào mô hình,
> sEMG có thêm được gì trên nền bộ đếm không?

Ba lý do phải đo (review 2026-09-13):
1. **Bộ đếm là đối thủ triển khai được, không phải một phép cheat.** Thiết bị biết người
   tập vừa xong rep thứ mấy và đang tập bài gì. Một bảng tra theo k chạy được trên ESP32
   với vài trăm byte. Nếu nó ngang hoặc hơn G12 thì phần sEMG của thiết bị không có lý do
   tồn tại. Naive thì không triển khai được theo nghĩa này, vì nó đoán cùng một giá trị
   cho mọi rep.
2. **Đây là phiên bản định lượng của phản biện "mô hình chỉ đang học đếm rep"** (Phần 16
   kế hoạch). Nhánh control xáo trộn chỉ chứng minh không có rò rỉ vị trí. Nó không chứng
   minh sEMG hơn được một bộ đếm.
3. **Nó tấn công thẳng headline.** Con số 12.34% hơn naive đọc rất khác nếu bộ đếm hơn
   naive nhiều hơn thế.

Điểm có lợi: tập đặc trưng hiện tại không chứa k (ALL_BASE toàn đại lượng phổ và biên độ),
nên 12.34% là thông tin sEMG thuần. Việc cần làm là báo thêm đường so sánh, không sửa gì.

## 2. Tiền sử phải khai trước: bộ đếm đã từng được chạy trên Zenodo

`context_handoff_sEMG_project_v2.md` mục 3.7 ghi:
- Một phép thử dùng **RF chỉ trên `rep_idx` và `elapsed_time_s`, không sEMG**, cho **RMSE
  20.02%**.
- Điều kiện chạy: v1, giao thức 1, 12 cơ, LOSO.
- Mô hình sEMG cùng thời điểm (F1 z-score 12 cột) đạt 26.92%.
- Nhóm khi đó gọi đây là **"leakage"** và loại `rep_idx`, `elapsed_time_s` khỏi tập đặc
  trưng.

**Cập nhật kết luận (không sửa lịch sử):**
- Nhãn "leakage" là sai. Cả k lẫn thời gian đã trôi đều có sẵn trên thiết bị lúc suy luận,
  nên không rò rỉ gì. Phép thử đó chính là **bộ đếm**, và nó đã thắng mô hình sEMG
  6.9pp.
- Quyết định loại k khỏi tập đặc trưng vẫn đúng cho mục đích đo thông tin sEMG thuần.
- Nhưng từ lúc đó đến nay, con số 20.02% chưa bao giờ được đặt cạnh headline.

Con số này có từ trước. Nó được dùng làm căn cứ cho dự đoán ở mục 5.

## 3. Cấu hình

| hạng mục | quy định |
|---|---|
| dữ liệu | `per_cycle_features_v2b.csv`, lọc IQR (`min_reps=10`), giao thức 2 (bỏ k ≤ 3 khỏi cả train lẫn test), 12 cơ, **10 318 hàng**, cùng tập hàng với số chính |
| đánh giá | LOSO 13 fold, RMSE theo fold, trung bình không trọng số |
| `naive` | trung bình FCF của train |
| `count_k` | trung bình FCF của train tại cùng `rep_idx`; nếu k chưa có trong train thì lùi về naive. Đúng định nghĩa `sim_wp4_labels.py` (K_MAX của mô phỏng không bao giờ chạm, nên ở đây dùng k chính xác) |
| `count_k_muscle` | trung bình FCF của train tại cùng (`rep_idx`, `muscle`); lùi về `count_k`. Trên Zenodo mỗi trial đúng một cơ/động tác (đã kiểm), biết trước lúc suy luận, nên **cơ đóng vai mức tải** của WP4 |
| `G12` | nhóm mRMR in-fold trên 12 cơ, k = 12 nhóm, 36 cột, RF(200, depth 10, seed 42); phải tái lập 24.33% từng fold |
| `G12+k` | đúng 36 cột của G12 ở từng fold cộng `rep_idx` (37 cột) |
| `G12+k_ctrl` | như G12+k nhưng khối đặc trưng sEMG bị xáo thứ tự hàng trong từng trial (cùng phép xáo của mọi control trước), neo tính lại sau khi xáo, `rep_idx` và nhãn giữ nguyên, cùng tập cột với nhánh thật. Đây là **bộ đếm cùng learner** có thêm cột nhiễu |
| CI | cluster bootstrap theo subject, 10 000 lần, ghép cặp theo fold, cho mọi hiệu và mọi "hơn naive" |

Không chạy G12 + k + cơ. Ghi nhận sự bất đối xứng: `count_k_muscle` biết cơ, còn G12+k
thì không, trừ khi sEMG tự mã hoá cơ. Nếu G12+k hơn `count_k` nhưng không hơn
`count_k_muscle`, đó là điểm phải nêu, không phải lý do để chạy thêm cấu hình sau khi thấy số.

## 4. Họ giả thuyết H-COUNT (m = 3, Holm step-down, khai trước)

| mã | so sánh (delta = a − b) | expected_sign | nghĩa của CONFIRMED | nghĩa của REVERSED |
|---|---|---|---|---|
| H1 | RMSE(`count_k_muscle`) − RMSE(`G12`) | dương | G12 chỉ sEMG hơn bộ đếm | bộ đếm hơn G12 có ý nghĩa |
| H2 | RMSE(`count_k_muscle`) − RMSE(`G12+k`) | dương | sEMG cộng k hơn bộ đếm | bộ đếm hơn cả mô hình có k |
| H3 | RMSE(`G12+k_ctrl`) − RMSE(`G12+k`) | dương | sEMG thật thêm thông tin trên nền k, cùng learner | sEMG thật làm hại khi đã có k |

Phát biểu "G12 hơn bộ đếm" cần H1 CONFIRMED **và** CI của G12 − `count_k` nằm hẳn dưới 0.
Phải hơn cả hai bộ đếm.

## 5. Dự đoán, viết trước khi chạy, cho CẢ HAI phần của mọi hiệu

Phần đã biết trước: naive = 27.76, G12 = 24.33 (cùng tập hàng). Phần phải đoán: `count_k`,
`count_k_muscle`, `G12+k`, `G12+k_ctrl`.

**Dự đoán của trưởng nhóm (review):** bộ đếm trên Zenodo sẽ **yếu hơn nhiều so với mô
phỏng** (55.8%), vì N_total phân tán rộng (trung vị theo subject 29.5–77, có trial 223)
nên k mang ít thông tin. Không đưa ra thứ tự giữa bộ đếm và G12.

**Dự đoán của agent:**

| đại lượng | dự đoán | căn cứ |
|---|---|---|
| `count_k` | RMSE **19–23** (điểm ≈ 21), tức hơn naive 17–32% | RF trên k + thời gian đạt 20.02% ở giao thức 1 (mục 2). Giao thức 2 bỏ các rep k ≤ 3, nơi bộ đếm gần như đúng tuyệt đối, nên lợi thế tương đối co lại, nhưng naive cũng giảm (28.87 → 27.76). Không có thời gian đã trôi, nhưng thời gian gần như tỉ lệ với k |
| `count_k_muscle` | trong khoảng ±1pp quanh `count_k` | phân phối N theo cơ khác nhau giúp một chút; ô (k, cơ) thưa ở k lớn thì làm hại |
| G12 − bộ đếm | **+2 đến +4pp, tức bộ đếm thắng** | 24.33 so với ≈ 21 |
| `G12+k` | RMSE **18–21**, thấp hơn bộ đếm 1–3pp | sEMG ước lượng trạng thái mỏi, k cho thang; RF kết hợp được hai thứ |
| `G12+k_ctrl` | bằng bộ đếm hoặc kém hơn tới 1pp | 36 cột nhiễu làm RF chia nhánh kém hơn |

Đối chiếu hai dự đoán:
- **Cùng chiều ở một điểm:** bộ đếm hơn naive ít hơn nhiều so với 55.8% của mô phỏng.
- **Agent dự đoán thêm điều trưởng nhóm không dự đoán:** bộ đếm vẫn hơn G12. Dự đoán cho
  H1 là REVERSED hoặc INCONCLUSIVE, còn H2 và H3 là CONFIRMED.

## 6. Quy tắc đọc và phạm vi cấp phép (khai trước)

- **Mọi kết quả vào bài**, ở mục validation trên dữ liệu công khai, dưới dạng bảng ba
  cột naive / bộ đếm / mô hình. Không phụ thuộc chiều kết quả.
- **Nếu H1 không CONFIRMED** (REVERSED hoặc INCONCLUSIVE):
  - Phần đóng góp được phát biểu lại quanh **RIR và A10**, không quanh RMSE(FCF).
  - Con số 12.34% hơn naive chỉ được in cạnh con số hơn naive của bộ đếm.
  - Không viết câu "G12/N1 cải thiện ước lượng FCF" nếu thiếu vế "so với mô hình không
    biết gì, và [kém/ngang] một bộ đếm rep".
- **Nếu H1 CONFIRMED:** chỉ được phát biểu "trên Zenodo, G12 chỉ dùng sEMG hơn một bộ đếm
  rep triển khai được X pp [CI]". Kết quả này **không** cấp phép cho câu "mô hình học mỏi
  cơ chứ không học đếm rep". Đó là việc của A10 trên WP4, vì Zenodo không có điều kiện tải.
- **H3** là câu trả lời đúng nghĩa cho "sEMG có thêm gì trên nền bộ đếm", vì cùng learner,
  cùng cột, chỉ khác sEMG thật hay xáo.
  - Nếu H3 không CONFIRMED, ghi nhận rằng trên Zenodo sEMG không thêm được gì đo được trên
    nền k, và A10 là phép thử duy nhất còn lại.
- **Headline Zenodo giữ nguyên là G12 (chỉ sEMG)** bất kể G12+k ra bao nhiêu.
  - G12+k vào bảng như một dòng ablation.
  - Nếu sau này muốn đưa "cấu hình thiết bị" (có k) lên thành dòng chính, phải quyết bằng
    lý do thiết kế trong một note có ngày, không bằng RMSE.
- **Không đổi** trạng thái mốc tháng 4 (NO-GO). **Không đổi** tiêu chí WP4, ngoài việc cung
  cấp thông tin cho bước khoá mức của tiêu chí MAE(RIR) (DECISION_NOTES_go_criterion_scope.md
  mục 10.4).

## 7. Assert trước khi in bất kỳ con số hay phán quyết nào

- 10 318 hàng, 13 fold ở cả nhánh thật và control, cùng tập khoá (subject, trial, rep_idx).
- FCF = rep_idx / N_total trên mọi hàng (sai số ≤ 1e-12).
- Mỗi (subject, trial) đúng một cơ.
- G12 tái lập `threshold_baseline_p2_folds.csv` (G12_v2b) ở từng fold, sai lệch ≤ 1e-9.
- G12 dùng 36 cột, G12+k và G12+k_ctrl dùng 37 cột ở mọi fold.
- `rep_idx` không nằm trong các cột nhóm của G12.
- Naive tái lập 27.760217.
- Không có dự đoán NaN. Báo số hàng test phải lùi (fallback) của từng bộ đếm.

## 8. Kết quả (2026-09-13, chạy sau khi mục 1–7 đã khoá)

`count_baseline_p2.py`, 138 s. Mọi assert ở mục 7 đạt:
- 10 318 hàng, 13 fold, cùng tập khoá ở hai nhánh.
- FCF = k/N; mỗi trial một cơ; mọi hàng có k > 3.
- G12 tái lập 24.33% ở từng fold; 36/37/37 cột ở mọi fold; naive tái lập.

Số hàng test phải lùi: `count_k` 32/10 318 (0.3%), `count_k_muscle` 487/10 318 (4.7%).
Artifact: `data/results/count_baseline_p2.csv`, `_folds.csv`, `_diffs.csv`.

### 8.1 Bảng ba cột

| cấu hình | đầu vào | RMSE [CI 95%] | hơn naive [CI 95%] | trung vị fold |
|---|---|---|---|---|
| naive | — | 27.76 [27.59, 27.93] | 0 | 27.75 |
| `count_k` | k | 21.34 [20.45, 22.29] | **23.14 [19.79, 26.34]** | 21.21 |
| **`count_k_muscle`** | k, cơ | **19.41 [18.15, 20.70]** | **30.10 [25.29, 34.68]** | 18.80 |
| **G12** (headline) | 36 cột sEMG | 24.33 [23.54, 25.11] | 12.34 [9.57, 15.02] | 24.30 |
| G12+k | 36 cột sEMG + k | 20.85 [19.54, 22.18] | 24.88 [20.19, 29.57] | 20.42 |
| G12+k_ctrl | 36 cột sEMG xáo + k | 21.35 [20.54, 22.22] | 23.08 [20.11, 25.95] | 21.68 |

### 8.2 Hiệu RMSE (a − b), CI cluster theo subject

| a − b | hiệu [CI 95%] | trung vị | a tốt hơn ở |
|---|---|---|---|
| G12 − `count_k` | +3.00 [+1.72, +4.26] | +2.90 | 1/13 |
| G12 − `count_k_muscle` | **+4.93 [+3.26, +6.54]** | +5.26 | 1/13 |
| G12+k − `count_k` | −0.48 [−1.46, +0.41] | −0.18 | 8/13 |
| G12+k − `count_k_muscle` | +1.45 [+0.48, +2.39] | +1.37 | 4/13 |
| G12+k − G12 | −3.48 [−4.71, −2.20] | −3.65 | 12/13 |
| G12+k − G12+k_ctrl | **−0.50 [−1.30, +0.25]** | −0.12 | 7/13 |
| G12+k_ctrl − `count_k_muscle` | +1.95 [+1.02, +2.79] | +1.92 | 1/13 |
| `count_k_muscle` − `count_k` | −1.93 [−2.75, −1.03] | −1.82 | 12/13 |

### 8.3 Họ H-COUNT (Holm, m = 3)

| mã | delta | p | alpha Holm | trạng thái |
|---|---|---|---|---|
| H1: bộ đếm (k, cơ) − G12 | −4.93 | 0.0007 | 0.0167 | **REVERSED**: bộ đếm hơn G12 có ý nghĩa |
| H2: bộ đếm (k, cơ) − G12+k | −1.45 | 0.0215 | 0.025 | **REVERSED**: bộ đếm hơn cả mô hình có k |
| H3: G12+k_ctrl − G12+k | +0.50 | 0.54 | 0.05 | **INCONCLUSIVE** |

### 8.4 Đối chiếu dự đoán

| dự đoán | kết quả | đúng/sai |
|---|---|---|
| agent: `count_k` 19–23 | 21.34 | đúng |
| agent: `count_k_muscle` ±1 quanh `count_k` | −1.93 | **sai**: cơ mang nhiều thông tin hơn dự đoán |
| agent: bộ đếm thắng G12 2–4pp | +4.93 | **sai về độ lớn**: thắng nhiều hơn |
| agent: G12+k 18–21 | 20.85 | đúng |
| agent: G12+k thấp hơn bộ đếm 1–3pp (H2 CONFIRMED) | cao hơn 1.45 (H2 REVERSED) | **sai về chiều** |
| agent: H3 CONFIRMED | INCONCLUSIVE | **sai** |
| trưởng nhóm: bộ đếm yếu hơn nhiều so với 55.8% của mô phỏng | 30.10% | đúng |

Dự đoán của trưởng nhóm đúng ở phần đã dự đoán. Nhưng hệ quả ngầm "k mang ít thông tin hơn
hẳn" không đứng: chỉ k cộng cơ đã hơn naive **2.4 lần** mức của G12.

Agent đúng về bộ đếm thắng G12, nhưng **đánh giá quá cao phần sEMG thêm được trên nền k**.

### 8.5 Đọc theo quy tắc khai trước (mục 6)

1. **H1 REVERSED.** Phần đóng góp được phát biểu lại quanh **RIR và A10**, không quanh
   RMSE(FCF). Con số 12.34% chỉ được in cạnh 30.10% của bộ đếm (k, cơ) và 23.14% của bộ
   đếm (k).
2. **H2 REVERSED.** Kể cả khi có k, mô hình sEMG vẫn kém bộ đếm (k, cơ). Cảnh báo bất đối
   xứng đã khai (G12+k không biết cơ) **không đổi cách đọc**: so với bộ đếm cùng thông tin
   (`count_k`, chỉ k), G12+k cũng không hơn (−0.48 [−1.46, +0.41]).
3. **H3 INCONCLUSIVE.**
   - Trên Zenodo, cùng learner, cùng cột, sEMG thật so với sEMG xáo chênh +0.50pp [−0.25,
     +1.30], tốt hơn ở 7/13 fold.
   - **Trên Zenodo, sEMG không thêm được gì đo được trên nền k.**
   - A10 trên WP4 là phép thử duy nhất còn lại cho luận điểm "mô hình học mỏi cơ".
   - Theo quy tắc phát biểu: không được viết "sEMG không mang thông tin". Viết "không
     phân biệt được với sEMG xáo trộn khi đã có k".
4. **Headline Zenodo giữ là G12**, như đã khai. G12+k là một dòng ablation.
5. **Nhất quán với tiền sử (mục 2):**
   - RF(k + thời gian) ở giao thức 1 đạt 20.02%; `count_k` ở giao thức 2 đạt 21.34%.
   - Cái nhóm gọi là "leakage" từ WP1 chính là kết quả này. Nó đã có mặt từ đầu, chỉ bị đặt
     sai tên.

### 8.6 Hệ quả (không cấp phép thêm gì ngoài mục 6)

- **Phản biện "mô hình chỉ đang học đếm rep":**
  - Trên Zenodo, câu trả lời trung thực là không có mô hình sEMG nào của nhóm hơn một bảng
    tra theo số rep và động tác.
  - Nhánh control đã trả lời câu dễ (không rò rỉ vị trí). Câu khó thì bộ đếm thắng.
- **Bảng I** (DECISION_NOTES_c1_subject_independent.md): bộ đếm (k, cơ), subject-independent,
  hơn naive 30.1%. Con số này cao hơn mức quy đổi của CNN [C1] (≈ 27.9%, subject-specific).
  - Đây không phải phát biểu về [C1]: khác dữ liệu, khác tác vụ.
  - Nhưng nó là lý do mạnh để hỏi các kết quả FCF subject-specific trong y văn có hơn một
    bộ đếm không. [C1] không báo bộ đếm.
- **Tiêu chí WP4 (MAE(RIR) so với k + mức tải):**
  - Trên dữ liệu endurance, lợi của sEMG so với bộ đếm không phân biệt được với 0. Mô phỏng
    nhãn còn cho bộ đếm mạnh hơn trên thiết kế WP4.
  - Không suy ra được mức tiêu chí từ đây (note tiêu chí mục 10.5.3), nhưng **rủi ro NO-GO
    trên WP4 là cao, và phải được nói ra trước khi bỏ 4 tháng đi thu.**
  - Luận cứ còn lại có căn cứ vật lý: ở tải cao, dịch phổ khi mỏi mạnh hơn endurance. Đó là
    giả thuyết, chưa đo.
- **Hướng xoay trục ở note tiêu chí 4.6 cũng bị ảnh hưởng.** "Practical deployability" của
  một thiết bị sEMG khó đứng nếu một bộ đếm dựa IMU cho kết quả ngang hoặc hơn. Phải xem lại
  4.6 trước khi thu.

### 8.7 Việc KHÔNG làm, và điều kiện nếu muốn làm

Không chạy thêm cấu hình nào sau khi thấy số. Hai phép tiếp theo có lý do độc lập, nhưng
nếu chạy thì phải khai thành họ mới, có dự đoán cho cả hai phần, và **không lật lại H2**:

1. **G12 + k + cơ, so với RF(k, cơ) cùng learner.** Đây là cấu hình thiết bị thật (thiết
   bị biết bài tập) và là bản cùng learner của H3 khi có thêm cơ.
2. **Phân tầng theo vùng gần failure** (ví dụ FCF ≥ 0.8, hoặc RIR ≤ 5). Bộ đếm có thể yếu
   nhất ở cuối các set dài, và đó là vùng RIR có ích cho người dùng. Chỉ là số mô tả.

---

## 9. Hai phép tiếp theo đã chạy (2026-09-14)

Cả hai việc nêu ở mục 8.7 đã được khai trước và chạy, trong
`handoff/DECISION_NOTES_slice_probe.md` (họ H-SLICE). Kết quả liên quan đến note này:

- **Phân tầng theo vùng gần failure (việc số 2) không cho kết luận được.** Bin cắt theo
  chính biến mục tiêu tạo chữ ký chữ U cho mọi nguồn thông tin, nên hiệu thật−xáo trong
  bin không tách được "dồn gần failure" khỏi "phẳng". Phần đọc được (so hai bin ngoài
  cách trung bình xấp xỉ bằng nhau) cho thấy tín hiệu sEMG mạnh ở **đầu** set hơn: +12.07pp
  ở bin (0, 0.2] so với +5.09pp ở bin (0.8, 1.0], không có k. S3 INCONCLUSIVE (+2.01,
  p = 0.0803).
- **Một phép mới, bỏ dải N_total, cho kết quả đáng kể.** Khi phân bố độ dài set dịch
  chuyển, bộ đếm (k, cơ) tụt từ +30.10% xuống **−10.62%** so với naive, còn G12 chỉ tụt từ
  +12.34% xuống **+9.36%**. S2 CONFIRMED (+5.57pp, p = 0.0002).
- **H1, H2, H3 không đổi.** Chúng đo ở điều kiện N nằm trong phân bố, tức điều kiện triển
  khai bình thường. Kết quả bỏ dải là một phát biểu về **độ bền**, không phải về độ chính xác,
  và nó bị ba ràng buộc: dải ngắn nhất là nơi sEMG hỏng, gần một nửa cú sập của bộ đếm ở
  dải dài là do hết ô tra, và dải trộn nặng với cơ.
- **Việc số 1 (G12 + k + cơ so với RF(k, cơ) ghép learner) vẫn chưa chạy.**
