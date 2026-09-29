# DECISION NOTE — Hai lát cắt cuối trên Zenodo: dải N_total và vùng gần failure

**Ngày viết: 2026-09-14.** Nhánh `tri`. **Mục 1–7 viết và khoá TRƯỚC khi chạy.**
Kết quả điền vào mục 8 trở đi.

Tiền đề: `DECISION_NOTES_count_baseline.md` đã kết luận trên toàn bộ 10 318 hàng
giao thức 2 rằng bộ đếm (k, cơ) hơn G12 4.93pp (H1 REVERSED), G12+k vẫn kém bộ đếm
1.45pp (H2 REVERSED), và sEMG thật không phân biệt được với sEMG xáo khi đã có k
(H3 INCONCLUSIVE, +0.50pp [−0.25, +1.30]).

---

## 1. Vì sao có phép chạy này, và vì sao nó không phải đường thoát thứ năm

Đây **là** lần thứ năm nhóm đi tìm một tập con mà sEMG thắng sau khi nó thua ở mức
tổng. Bốn lần trước là đường thoát. Lần này chỉ khác nếu khai đủ năm điều dưới đây
trước khi chạy — và nếu thiếu một điều thì nó là lần thứ năm.

Lý do thực chất, viết trước và độc lập với kết quả:
- **+0.50pp [−0.25, +1.30] không loại được hiệu ứng dồn.** Một trung bình +0.50pp
  trên toàn bộ rep hoàn toàn tương thích với một hiệu ứng lớn nằm gọn trong 20% rep
  cuối và bằng 0 ở phần còn lại. Số học: MSE gộp = Σ wᵦ·MSEᵦ. Nếu bin cuối (w ≈ 0.21,
  RMSE ≈ 20) có Δ = +2.5pp và bốn bin kia có Δ = 0, thì ΔMSE gộp ≈ 0.21·2·20·2.5 = 21
  (pp²), và với MSE gộp ≈ 21² = 441 thì ΔRMSE gộp ≈ 21/(2·21) ≈ **+0.50pp**. Nghĩa là
  con số đã đo *khớp chính xác* với giả thuyết hiệu ứng dồn. Nó cũng khớp với giả
  thuyết hiệu ứng phẳng +0.50pp. Hai giả thuyết đó phân biệt được, và chưa ai phân biệt.
- **Sinh lý dự đoán chiều dồn từ trước:** dịch phổ về tần thấp mạnh dần khi gần failure.
- **Vùng đó đúng là vùng ứng dụng:** RIR chỉ có nghĩa khi gần failure.
- **Bộ đếm mạnh nhất ở giữa set và yếu nhất đúng ở chỗ N_total lệch khỏi thói quen.**
  Điều này chưa đo trên Zenodo; nó mới chỉ được mô phỏng trên nhãn WP4.

Câu hỏi còn lại **không** phải "sEMG có hơn bộ đếm không" — câu đó đã trả lời, là
không. Câu hỏi là: **có vùng nào bộ đếm gãy mà sEMG không gãy không.**

### 1.1 Năm điều khai trước (điều kiện để phép chạy này được tính)

1. Lý do chọn lát cắt đã viết ở trên, trước khi chạy, độc lập với kết quả.
2. **Kết quả vào bài bất kể chiều nào**, kể cả khi cả hai lát cắt đều phẳng.
3. **Thắng ở một lát cắt không khôi phục headline FCF và không lật H1, H2, H3.**
   H1–H3 đo trên điều kiện triển khai bình thường (N nằm trong phân bố) và vẫn đứng.
   Lát cắt chỉ trả lời "cơ chế còn sống không".
4. Dự đoán chiều cho **cả hai phần** của mọi hiệu, viết ở mục 5.
5. **Nhánh sEMG-xáo chạy song song ở mọi tầng** — mọi dải N_total, mọi bin FCF.

**Điều khoản dừng:** nếu cả P1 lẫn P2 đều phẳng thì Zenodo đóng lại. Không có phép
thứ ba trên dữ liệu này.

---

## 2. P1 — bỏ một dải N_total

### 2.1 Thiết kế

Chia 141 trial thành ba dải theo N_total (tam phân vị trên **trial**, không trên hàng):

| dải | N_total | #trial | #hàng (k>3) |
|---|---|---|---|
| S | 12–35 | 47 | 1 100 |
| M | 36–78 | 47 | 2 508 |
| L | 79–376 | 47 | 6 710 |

Đánh giá **lồng LOSO × bỏ dải**: với mỗi dải test C và mỗi subject s,
train = {subject ≠ s} ∩ {dải ≠ C}, test = {subject = s} ∩ {dải = C}. Mọi subject đều
có trial ở cả ba dải (tối thiểu 31 hàng cho một ô subject×dải), nên không có ô rỗng.
Mỗi hàng được chấm đúng một lần khi dải của nó bị bỏ; gộp ba dải = đủ 10 318 hàng.

Chọn nhóm mRMR chạy **lại trong từng dải test**, trên tập train đã bỏ dải, in-fold theo
subject. Không dùng lại thứ tự nhóm của toàn bộ dữ liệu.

### 2.2 Đây không phải A10, và khác ở chỗ nào

A10 của WP4 bỏ một **điều kiện thí nghiệm** (mức tải 85% 1RM) mà thiết bị biết được
tại suy luận. Ở đây "dải" là một phân tầng hậu nghiệm theo một đại lượng
(N_total) mà thiết bị **không** quan sát được tại suy luận. Vì vậy P1 đo **độ bền
trước dịch chuyển phân bố N_total**, không phải điều kiện A10. Bộ đếm (k, cơ) vẫn được
biết cơ, và cơ có tương quan với dải (phải báo bảng chéo dải × cơ).

### 2.3 Cấu hình (8 cột, mọi dải)

| tên | đầu vào |
|---|---|
| naive | trung bình FCF của train (đã bỏ dải) |
| count_k | tra bảng E[FCF given k] trên train, lùi về naive |
| count_k_muscle | tra bảng E[FCF given k, cơ], lùi về count_k |
| RF_k | RF chỉ trên `rep_idx` — bộ đếm **cùng learner** với G12+k |
| G12 | 36 cột sEMG, không có k |
| G12_ctrl | 36 cột sEMG xáo trong trial, không có k |
| G12+k | 36 cột + `rep_idx` |
| G12+k_ctrl | 36 cột xáo + `rep_idx` thật |

---

## 3. P2 — phân tầng theo vùng FCF

Bin FCF thật: (0, 0.2], (0.2, 0.4], (0.4, 0.6], (0.6, 0.8], (0.8, 1.0] —
1 667 / 2 152 / 2 141 / 2 153 / 2 205 hàng. Toàn bộ dữ liệu, không bỏ dải.
Báo trong từng bin: naive, count_k, count_k_muscle, G12, G12_ctrl, G12+k, G12+k_ctrl,
kèm CI cluster bootstrap theo subject cho hiệu (ctrl − thật).

**Cảnh báo phải in kèm bảng P2:** bin được định nghĩa **bằng chính biến mục tiêu**.
Trong một bin hẹp, mọi bộ dự đoán co về trung bình đều có thiên lệch, nên **RMSE tuyệt
đối không so được giữa các bin**. Chỉ hiệu *thật − xáo trong cùng một bin* là đọc được,
vì nhiễu chọn lọc là chung cho hai nhánh (cùng learner, cùng cột, cùng hàng).

---

## 4. HỌ GIẢ THUYẾT H-SLICE (m = 3, Holm step-down, alpha = 0.05)

| | phát biểu | hiệu | chiều kỳ vọng |
|---|---|---|---|
| S1 | sEMG vẫn hơn naive khi N_total nằm ngoài phân bố train | naive(S) − G12(S) | dương |
| S2 | sEMG hơn bộ đếm khi gộp ba dải bị bỏ | count_k_muscle(gộp) − G12(gộp) | dương |
| S3 | sEMG thật thêm thông tin trên nền k, ở vùng gần failure | G12+k_ctrl − G12+k trong bin (0.8, 1.0] | dương |

Ba kiểm định này **và chỉ ba** nằm trong họ. Mọi con số khác ở mục 8 là mô tả kèm CI.

**Một đại lượng bị ép về mặt cơ học, khai trước để nó không được kể như phát hiện:**
`count_k_muscle(S) − G12(S)` gần như buộc phải dương, vì bảng tra học từ trial dài nói
"k = 10 → FCF ≈ 0.1" trong khi sự thật ở dải S là FCF ≈ 0.4. Nếu nó ra dương thì
**không mang thông tin mới**. Vì vậy nó bị loại khỏi họ, và câu hỏi có thông tin được
chuyển sang S1 (sEMG có gãy theo không) và sang **độ lớn** của mức tụt.

---

## 5. DỰ ĐOÁN CHIỀU — cả hai phần, viết trước khi chạy

Mốc để so: toàn dữ liệu, LOSO, giao thức 2 — naive 27.76, count_k 21.34,
count_k_muscle 19.41, G12 24.33, G12+k 20.85, G12+k_ctrl 21.35.

### 5.1 P1, RMSE tuyệt đối theo dải

| cấu hình | dải S (N ≤ 35) | dải M | dải L (N ≥ 79) | cơ chế |
|---|---|---|---|---|
| naive | 27–29 | 27–29 | 27–29 | phân bố biên của FCF = k/N gần như không đổi theo N, nên naive **không** tụt nhiều. Nếu naive tụt mạnh thì giả định này sai và mọi dòng dưới phải đọc lại. |
| count_k_muscle | **≥ 33, tệ hơn naive** | 20–26 | 24–29 | S: ánh xạ k→FCF học từ trial dài sai hệ thống ~0.25–0.35. L: phần lớn hàng có k > 78 nên lùi về naive. |
| RF_k | ≈ count_k_muscle ± 3 | 20–26 | 24–29 | cùng cơ chế, learner khác |
| **G12** | **24–28** | 23–26 | 24–27 | đặc trưng neo N1 là trạng thái phổ tương đối, ít phụ thuộc N hơn; nhưng chọn nhóm in-fold trên tập nhỏ hơn sẽ nhiễu hơn |
| G12+k | 26–40 | 21–26 | 24–30 | k ngoài dải → RF kẹt ở lá k = 78; ở S, k kéo mô hình về ánh xạ sai |
| G12_ctrl | 27–30 | 27–30 | 27–30 | không có k, sEMG xáo → phải bằng naive |
| G12+k_ctrl | ≈ RF_k ± 2 | ≈ RF_k ± 2 | ≈ RF_k ± 2 | |

**S1 (naive(S) − G12(S)):** dự đoán **dương, +1.5 đến +3.5pp** (so với +3.43pp trên
toàn dữ liệu). Độ tin: ~70%. Nếu sEMG chỉ là một bộ đếm trá hình thì hiệu này phải
sụp về ≈ 0 hoặc âm — đó chính là điều S1 kiểm.
**S2 (count_k_muscle gộp − G12 gộp):** dự đoán **dương, +1 đến +4pp**, nhưng bị dải L
chi phối vì L chiếm 65% số hàng. Độ tin: ~60%. Cảnh báo khai trước: nếu S2 dương chủ
yếu nhờ bộ đếm lùi về naive ở dải L, thì nó nói "bảng tra không ngoại suy được", không
nói "sEMG mạnh". Phải báo tỉ lệ hàng phải lùi theo dải để tách hai cách đọc này.

### 5.2 P2, RMSE tuyệt đối và hiệu theo bin

Hai giả thuyết cạnh tranh, cả hai đều tương thích với +0.50pp gộp:

- **Dồn:** Δ(bin 5) ≥ +1.5pp, và Δ(bin 1..4) ≤ +0.7pp mỗi bin. Cơ chế: dịch phổ tích luỹ.
- **Phẳng:** Δ ≈ +0.4 đến +0.6pp ở mọi bin. Cơ chế: sEMG đóng góp một lượng nhỏ đều.

Dự đoán của agent: **dồn, 45% — phẳng, 40% — ngược (dồn ở bin đầu), 15%.**
Đây là một dự đoán yếu, và nó được ghi là yếu.

Dự đoán phần tuyệt đối (để thấy hiệu đến từ đâu, không chỉ tỉ lệ): RMSE của G12+k theo
bin có dạng chữ U — bin 1 và bin 5 cao nhất (22–26), bin 3 thấp nhất (17–20) — vì bin
được cắt theo biến mục tiêu nên thiên lệch co-về-trung-bình lớn nhất ở hai đầu.
**Nếu RMSE theo bin ra phẳng chứ không U thì giả định về nhiễu chọn lọc sai**, và phần
diễn giải của cả P2 phải viết lại trước khi đọc Δ.

### 5.3 Điều gì sẽ KHÔNG được kể như phát hiện

- count_k gãy ở dải S: ép về mặt cơ học (mục 4).
- count_k lùi về naive ở dải L: ép về mặt cơ học.
- Mọi RMSE tuyệt đối thấp hơn trong một bin hẹp: nhiễu chọn lọc (mục 3).

---

## 6. Bảng RIR vùng gần failure — thêm cột bộ đếm

Việc rẻ, chạy cùng lúc, vì **MAE(RIR) so với bộ đếm chính là tiêu chí quyết định vừa
chốt cho WP4** (`DECISION_NOTES_go_criterion_scope.md` mục 10.4) và mức của nó chưa khoá.

### 6.1 Một điều đọc được ngay từ file cũ, không cần chạy gì

`data/results/rir_naive_baseline_check.csv` (v1, giao thức 1, bộ đặc trưng A1) đã có sẵn
cột naive cạnh cột RF, ở từng mức lọc train:

| lọc train (FCF >) | naive MAE | RF MAE | hiệu |
|---|---|---|---|
| 0.3 | 4.482 | 4.221 | **0.261** |
| 0.4 | 4.345 | 4.083 | 0.262 |
| 0.5 | 4.155 | 3.902 | **0.253** |
| 0.6 | 3.883 | 3.644 | 0.240 |
| 0.7 | 3.512 | 3.255 | **0.257** |

Mức "cải thiện xuống 3.26 khi siết bộ lọc train" là **sàn naive dịch xuống**, không phải
mô hình tốt lên: khoảng cách mô hình−naive đứng yên ở **0.25–0.26 rep** trên toàn dải lọc.
Đây là vấn đề mẫu số lần thứ chín, và nó đã nằm sẵn trong file từ trước.

**Hệ quả trực tiếp cho tiêu chí WP4:** mức "giảm ≥ 0.5 rep" đang được cân nhắc ở mục 10.4
lớn gấp đôi toàn bộ khoảng cách mô hình−naive đo được trên Zenodo. Chưa kể bộ đếm, vốn
mạnh hơn naive.

### 6.2 Phép chạy mới

Trên **pipeline hiện hành** (v2b, giao thức 2, nhóm G12 chọn in-fold), vì quy tắc
"số đặt cạnh nhau phải cùng pipeline" và vì WP4 sẽ chạy pipeline này, chứ không phải
pipeline v1/giao thức 1 của bảng cũ. Test = 1 409 hàng có RIR_clipped < 10, LOSO 13 fold.
Cấu hình: naive, count_k, count_k_muscle, G12, G12+k; mỗi cấu hình ở ba mức lọc train
(không lọc, FCF > 0.5, FCF > 0.7). Báo MAE **và** RMSE.

Bảng cũ (v1) giữ nguyên, không chạy lại, không sửa; mục 6.1 là cập nhật kết luận.

**Dự đoán (cả hai phần):** naive MAE không lọc 4.4–4.6; count_k_muscle 3.9–4.4, tức là
**giữa naive và G12**; G12 MAE 3.9–4.3; khoảng cách G12 − count_k_muscle **nhỏ hơn
0.3 rep**, và có thể âm. Cơ chế: RIR = N − k, nên biết k cộng phân bố N của train đã cho
gần hết thông tin, đúng như ở FCF. Độ tin: ~75%.

**Khai trước về hệ quả:** nếu G12 − count_k_muscle < 0.5 rep thì mức tiêu chí WP4 **không
được** đặt bằng cách nhìn con số Zenodo này, vì nó sẽ hoặc là bất khả thi hoặc là chọn sau
khi đã thấy số. Mức phải suy từ mô phỏng nhãn WP4 (nơi N_total và mức tải được thiết kế),
và phải khoá trước buổi thu đầu tiên.

---

## 7. ASSERT bắt buộc trước khi in bất kỳ phán quyết nào

P2 / RIR (toàn dữ liệu):
- 10 318 hàng, 13 subject, mọi k > 3, FCF = k/N trong 1e-12, một cơ mỗi trial.
- Tập khoá (subject, trial, rep_idx) của nhánh thật và nhánh xáo trùng nhau.
- naive tái lập 27.760217455672926 (đọc CSV bằng `float_precision="round_trip"`).
- RMSE theo fold của G12, G12+k, G12+k_ctrl tái lập `count_baseline_p2_folds.csv`
  trong 1e-9. Nếu lệch thì dừng, không diễn giải bin.
- Tổng số hàng của 5 bin = 10 318, đúng 1 667/2 152/2 141/2 153/2 205.
- Số cột: 36 / 36 / 37 / 37; `rep_idx` không nằm trong 36 cột nền.

P1 (bỏ dải):
- Ngưỡng dải là tam phân vị trên 141 trial; #trial mỗi dải = 47/47/47.
- Số hàng mỗi dải 1 100 / 2 508 / 6 710, tổng 10 318.
- Với mọi (subject, dải): train và test rời nhau theo subject **và** theo dải;
  không ô test nào rỗng.
- Gộp ba dải, mỗi hàng xuất hiện đúng một lần.
- Báo số hàng test phải lùi của count_k và count_k_muscle **theo từng dải**.
- Báo bảng chéo dải × cơ, vì cơ tương quan với dải.

RIR:
- 1 409 hàng test, mọi hàng có RIR_clipped < 10; test **không** đổi khi lọc train.
- Lọc chỉ áp vào train (`df["FCF"] > ngưỡng`), như bảng cũ.

---

## 8. KẾT QUẢ

Nguồn: `preprocessing/slice_bins_p2.py` (P2 và RIR, 438 s) và
`preprocessing/slice_band_p2.py` (P1). Mọi assert mục 7 đạt; G12, G12+k, G12+k_ctrl
tái lập `count_baseline_p2_folds.csv` từng fold trong 1e-9, naive tái lập
27.760217455672926.

### 8.1 P2 — RMSE theo bin FCF

| cấu hình | (0,0.2] | (0.2,0.4] | (0.4,0.6] | (0.6,0.8] | (0.8,1.0] | gộp |
|---|---|---|---|---|---|---|
| naive | 40.73 | 23.14 | **6.24** | 18.50 | 38.34 | 27.76 |
| count_k | 19.06 | 19.66 | 14.24 | 16.66 | 30.03 | 21.34 |
| count_k_muscle | 11.94 | 15.41 | 16.44 | 17.99 | 26.92 | 19.41 |
| G12 | 28.87 | 21.50 | 13.41 | 18.54 | 33.17 | 24.33 |
| G12_ctrl | 40.94 | 23.47 | 6.60 | 18.40 | 38.26 | 27.84 |
| G12+k | 17.71 | 19.27 | 17.03 | 17.49 | 26.86 | 20.85 |
| G12+k_ctrl | 19.04 | 19.78 | 15.47 | 17.07 | 28.87 | 21.35 |

Dòng naive nói hết về nhiễu chọn lọc: naive đoán trung bình ≈ 0.53, nên nó **gần như
hoàn hảo** ở bin giữa (6.24) và tệ nhất ở hai bin ngoài (40.73 và 38.34). Nhiễu này lớn
hơn nhiều so với mức mục 3 dự liệu.

### 8.2 P2 — hiệu XÁO − THẬT trong từng bin (dương = sEMG thật có ích)

| bin | có k (G12+k_ctrl − G12+k) | không có k (G12_ctrl − G12) |
|---|---|---|
| (0, 0.2] | +1.33 [−0.54, +2.96] — 9/13 | **+12.07 [+10.23, +13.93] — 13/13** |
| (0.2, 0.4] | +0.51 [−1.20, +2.10] — 7/13 | +1.97 [−0.21, +4.34] — 8/13 |
| (0.4, 0.6] | **−1.56 [−2.53, −0.54]** — 3/13 | **−6.81 [−8.39, −5.44]** — 0/13 |
| (0.6, 0.8] | −0.42 [−1.88, +1.26] — 4/13 | −0.14 [−2.31, +1.84] — 6/13 |
| (0.8, 1.0] | **+2.01 [+0.28, +3.79]** — 8/13 | **+5.09 [+2.10, +7.98]** — 10/13 |

### 8.3 Điều mục 3 nói đúng một nửa, và nửa còn lại làm hỏng phép đo

Mục 3 khai trước rằng RMSE tuyệt đối không so được giữa các bin, và rằng hiệu thật−xáo
thì đọc được vì nhiễu chọn lọc chung cho hai nhánh. **Vế thứ hai sai**, và kết quả cho
thấy sai ở đâu.

Trong một bin, "đoán trung bình tổng thể" là gần tối ưu ở bin giữa và rất tệ ở hai bin
ngoài. Vì vậy **bất kỳ** thông tin nào kéo dự đoán ra khỏi trung bình đều làm RMSE tốt
lên ở bin ngoài và tệ đi ở bin giữa — bất kể thông tin đó dồn ở đâu. Chữ ký này là
hình chữ U, và đó chính xác là cái đo được, ở cả hai nhánh:

- Không có k: +12.07 / +1.97 / −6.81 / −0.14 / +5.09.
- Có k: +1.33 / +0.51 / −1.56 / −0.42 / +2.01.

Nghĩa là **P2 không phân biệt được giả thuyết dồn với giả thuyết phẳng.** Δ dương ở bin
cuối là điều một tín hiệu phẳng cũng tạo ra. Đây là một khiếm khuyết thiết kế, không
phải một kết quả; nó được ghi lại ở đây thay vì sửa mục 3 sau khi đã thấy số.

Phần duy nhất còn đọc được là **so hai bin ngoài với nhau**, vì chúng cách trung bình
xấp xỉ bằng nhau (naive 40.73 so với 38.34):

- Không có k: bin đầu **+12.07** so với bin cuối **+5.09**. Tín hiệu sEMG mạnh hơn ở
  **đầu set**, không phải gần failure.
- Có k: bin đầu +1.33 so với bin cuối +2.01. Không phân biệt được.

Cách đọc cơ học của +12.07: đặc trưng neo N1 so với 3 rep đầu, nên rep ngay sau baseline
còn "giống baseline" và mô hình nhận ra "đang ở đầu set" rất tốt. Đó là thông tin về vị
trí trong set, không phải về trạng thái mỏi gần failure.

**Kết luận P2: giả thuyết "hiệu ứng dồn vào 20% rep cuối" không được ủng hộ.** Dự đoán
khai trước của agent (dồn 45%) sai; dự đoán phẳng (40%) cũng sai; cái đo được là chữ ký
của nhiễu chọn lọc chồng lên một tín hiệu mạnh nhất ở đầu set.

### 8.4 RIR vùng gần failure — cột bộ đếm, pipeline v2b / giao thức 2

Test cố định 1 409 hàng có RIR_clipped < 10. MAE tính bằng rep.

| lọc train | naive | count_k | count_k_muscle | G12 | G12+k |
|---|---|---|---|---|---|
| không | 4.752 | 4.660 | **4.222** | 4.355 | 4.288 |
| FCF > 0.5 | 4.159 | **3.943** | 3.973 | 3.864 | 3.735 |
| FCF > 0.7 | 3.514 | **3.415** | 3.600 | 3.256 | 3.241 |

Hiệu khai trước (count_k_muscle − G12, ghép cặp theo subject, CI cluster):
−0.133 [−0.362, +0.094] | +0.109 [−0.106, +0.335] | +0.344 [+0.069, +0.622].

**Ba điều phải đọc cùng nhau:**

1. **Không lọc train, bộ đếm thắng mô hình sEMG.** 4.222 so với 4.355. Đây là lần thứ
   hai bộ đếm thắng, lần này trên đúng đại lượng của tiêu chí WP4.
2. **Khi train siết về vùng gần failure, mô hình vượt lên, nhưng khoảng cách nhỏ.**
   So với bộ đếm **mạnh nhất** trong mỗi hàng (không phải với count_k_muscle đã khai
   trước): G12 − bộ đếm tốt nhất = −0.133 / **+0.079** / **+0.159** rep. Việc lấy "bộ
   đếm mạnh nhất" là chọn sau khi thấy số, nên nó được ghi là phép kiểm nhạy, không phải
   con số chính; nhưng nó là con số bảo thủ đúng, vì thiết bị thật sẽ chạy bộ đếm tốt nhất.
3. **count_k_muscle xấu đi khi lọc train chặt vì thiếu ô, không vì thông tin.** Tỉ lệ
   hàng test phải lùi: 5.9% → 9.9% → **20.4%**. Ở mức FCF > 0.7 nó tệ hơn cả naive
   (3.600 so với 3.514). Đây là lý do bộ đếm tốt nhất ở hàng đó là count_k chứ không
   phải count_k_muscle.

**Mẫu số lần thứ chín, xác nhận trên pipeline mới:** khoảng cách mô hình − naive là
0.397 → 0.295 → 0.258 rep, tức là **thu hẹp** khi lọc chặt hơn, trong khi con số tuyệt
đối 4.355 → 3.256 trông như cải thiện 25%. Toàn bộ mức "cải thiện" là sàn naive dịch
xuống, đúng như bảng v1 cũ ở mục 6.1 đã cho thấy.

**Hệ quả cho tiêu chí WP4 (mục 10.4 của note tiêu chí), khai trước ở mục 6.2:**
khoảng cách mô hình − bộ đếm mạnh nhất trên Zenodo là **0.08–0.16 rep** qua ba mức lọc
đã khai trước. Mức "giảm ≥ 0.5 rep" lớn gấp ba đến sáu lần con số đó. Vì đã khai trước,
mức tiêu chí WP4 **không được** suy từ những con số này; nó phải suy từ mô phỏng nhãn
WP4 và khoá trước buổi thu đầu tiên.

**Dự đoán khai trước ở mục 6.2, đối chiếu:** naive không lọc 4.75 (dự đoán 4.4–4.6,
**sai**, cao hơn); count_k_muscle 4.22 nằm giữa naive và G12? **Sai** — nó tốt hơn cả
G12; G12 4.36 (dự đoán 3.9–4.3, **sai**, cao hơn); |G12 − count_k_muscle| < 0.3 rep
**đúng** (0.133). Ba phần bốn kiểm sai chiều độ lớn nhưng đúng ở kết luận quan trọng
nhất: khoảng cách quá nhỏ để đỡ được mức 0.5 rep.

### 8.5 P1 — RMSE theo dải N_total bị bỏ

Cỡ train 3 188–8 859 hàng. Tỉ lệ hàng test bảng tra phải lùi: dải S 0.0% / 0.0%;
dải M 0.0% / 10.1%; dải L **47.5% / 53.4%** (count_k / count_k_muscle).

| cấu hình | dải S (N ≤ 35) | dải M | dải L (N ≥ 79) | gộp ba dải |
|---|---|---|---|---|
| naive | 26.22 | 27.35 | 28.43 | 27.88 |
| count_k | 40.52 | 28.89 | 33.30 | 33.03 |
| count_k_muscle | 27.85 | 29.91 | 31.16 | **30.84** |
| RF_k | 40.52 | 28.89 | 34.75 | 34.35 |
| **G12** | 27.86 | **23.23** | 26.09 | **25.27** |
| G12_ctrl | 26.23 | 27.38 | 28.59 | 27.98 |
| G12+k | 38.07 | 27.40 | 33.09 | 32.44 |
| G12+k_ctrl | 40.00 | 28.09 | 33.85 | 33.43 |

"Hơn naive" (mẫu số là naive của chính dải đó):

| cấu hình | dải S | dải M | dải L | gộp |
|---|---|---|---|---|
| count_k_muscle | −6.20% | −9.39% | −9.60% | **−10.62%** |
| G12 | −6.25% | **+15.06%** | +8.21% | **+9.36%** |
| G12_ctrl | −0.02% | −0.11% | −0.56% | −0.10% |

### 8.6 P1 — phán quyết họ H-SLICE

| | hiệu | p | alpha Holm | phán quyết |
|---|---|---|---|---|
| **S2** | count_k_muscle(gộp) − G12(gộp) = **+5.57 [+4.2, +6.8]** | 0.0002 | 0.0167 | **CONFIRMED** |
| S3 | G12+k_ctrl − G12+k, bin (0.8,1.0] = +2.01 | 0.0803 | 0.025 | INCONCLUSIVE |
| S1 | naive(S) − G12(S) = **−1.64 [−4.6, +1.3]** | 0.5417 | 0 (Holm đã dừng) | INCONCLUSIVE, **ngược chiều** |

Đại lượng bị ép cơ học (mục 4): count_k_muscle(S) − G12(S) = −0.01 [−4.12, +4.57].

### 8.7 Đọc P1: có một vùng bộ đếm gãy mà sEMG không gãy — nhưng không phải vùng cần

**Câu trả lời cho câu hỏi của mục 1 là CÓ, ở mức gộp.** Khi phân bố N_total dịch chuyển:
- bộ đếm mất **toàn bộ** lợi thế và tụt **xuống dưới** naive: +30.10% → **−10.62%**;
- G12 giữ được ba phần tư lợi thế: +12.34% → **+9.36%**;
- nhánh xáo G12_ctrl bằng naive đến từng phần trăm ở cả ba dải (−0.02 / −0.11 / −0.56),
  nên phần G12 giữ được là thông tin sEMG thật, không phải artefact của learner.

Đây là bằng chứng "cơ chế còn sống" mà mục 1 đi tìm, và nó đứng bằng một cặp số
không phụ thuộc mô hình: bộ đếm dưới naive, sEMG trên naive, cùng một tập hàng.

**Nhưng ba điều kéo nó lại, và cả ba phải in cùng bảng:**

1. **Dải S — dải giống WP4 nhất — là dải sEMG hỏng.** G12 ở dải S là 27.86 so với naive
   26.22, tức **kém naive 6.25%**, và kém cả chính nhánh xáo của nó (26.23) 1.64pp.
   S1 INCONCLUSIVE và ngược chiều. Set ở WP4 dự kiến dài 6–20 rep, tức là **ngắn hơn cả
   dải S** (12–35). Không được nói "sEMG bền với dịch chuyển N_total" mà không nói câu này.
2. **Phần lớn cú sập của bộ đếm ở dải L là ép cơ học** (mục 4, mục 5.3): 47.5% hàng test
   không có ô tra và phải lùi về naive. Phần không bị ép là dải M (0% lùi cho count_k),
   nơi count_k vẫn kém naive 5.62% còn G12 hơn naive 15.06% — đó mới là cặp số sạch.
3. **Dải trộn lẫn với cơ rất nặng.** Bảng chéo dải × cơ: 18/20 trial Biceps nằm ở dải L,
   20/23 trial Deltoid Medius nằm ở dải S. Vì vậy bỏ một dải gần như bỏ luôn một số cơ.
   Điều này giải thích hai chuyện cùng lúc: count_k_muscle ở dải S (27.85) tốt hơn hẳn
   count_k (40.52) vì **cột cơ mang thông tin về dải**, và G12 hỏng ở dải S có thể là do
   cơ bị bỏ chứ không do N ngắn. **Không tách được trên Zenodo.** Đây là giới hạn của dữ
   liệu, không phải của phép đo, và nó phải nằm trong phần Limitations của bài.

**Một kết quả phụ đáng ghi:** dưới dịch chuyển dải, thêm k vào mô hình sEMG là **có hại**
— G12+k 32.44 so với G12 25.27. Và ở chính điều kiện đó, sEMG thật lại hơn sEMG xáo trên
nền k: +0.99 [+0.6, +1.5] gộp, +1.92 [+0.6, +3.3] ở dải S. Ngược hẳn với H3 trên toàn dữ
liệu. Cách đọc: khi k còn dự đoán được thì nó nuốt hết vai trò của sEMG; khi k mất tác
dụng thì sEMG lộ ra. Đây là mô tả, không nằm trong họ, và **không lật H3**.

### 8.8 Phạm vi cấp phép (mục 1.1 điều 3), nhắc lại sau khi đã thấy số

S2 CONFIRMED **không** làm điều nào sau đây:
- không khôi phục headline FCF: headline Zenodo vẫn là G12 24.33%, vẫn phải in cạnh
  bộ đếm 19.41% (hơn naive 30.10%);
- không lật H1, H2, H3 — ba phán quyết đó đo ở điều kiện N nằm trong phân bố, tức điều
  kiện triển khai bình thường, và vẫn đứng nguyên;
- không cho phép bỏ quy tắc ba cột naive / bộ đếm / mô hình;
- không cấp phép cho phép chạy thứ ba trên Zenodo.

Nó chỉ chuyển một câu từ "chưa biết" sang "đã đo": **lợi thế của bộ đếm không bền trước
dịch chuyển phân bố độ dài set, còn lợi thế của sEMG thì bền hơn** — với ngoại lệ ở dải
ngắn nhất, là ngoại lệ quan trọng nhất cho WP4.

### 8.9 Đối chiếu dự đoán khai trước (mục 5.1) — 2 đúng / 4 sai

| dự đoán | kết quả | |
|---|---|---|
| naive không tụt, mọi dải trong [27, 29] | 26.22 / 27.35 / 28.43 | **sai** (dải S thấp hơn khung), nhưng giả định cốt lõi "naive không sụp theo N" **đúng** |
| count_k_muscle(S) ≥ 33 và tệ hơn naive(S) | 27.85 so với naive 26.22 | **sai** |
| G12(S) trong [24, 28] | 27.86 | đúng |
| G12_ctrl ≈ naive ở mọi dải | +0.00 / +0.03 / +0.16 | đúng |
| S1 dương, +1.5 đến +3.5pp | **−1.64** | **sai, ngược chiều** |
| S2 dương, +1 đến +4pp | **+5.57** | **sai**, lớn hơn khung |

**Lỗi đáng ghi, cùng loại với lỗi GO_lit:** dự đoán "count_k_muscle(S) ≥ 33" suy từ cơ chế
ánh xạ k→FCF sai ở set ngắn. Cơ chế đó **đúng** — count_k ở dải S là 40.52, kém naive
54.5%. Nhưng cấu hình được dự đoán có **hai** đầu vào, và đầu vào thứ hai (cơ) lại mang
thông tin về dải, nên nó cứu bảng tra về 27.85. Lại là chuyện dự đoán một phần rồi gọi
đó là dự đoán cho cả cấu hình. Lần này phần bị bỏ quên không phải mẫu số mà là một **cột
đầu vào**.

---

## 9. HỆ QUẢ

### 9.1 Cho bài báo

- **Bảng chính giữ nguyên ba cột** naive / bộ đếm / mô hình, headline Zenodo vẫn G12.
- **Thêm một bảng độ bền** (P1): cùng một tập hàng, bộ đếm −10.62% so với naive còn
  sEMG +9.36%. Đây là dòng lập luận mạnh nhất còn lại trên Zenodo, và nó là lập luận về
  **độ bền**, không phải về độ chính xác.
- **Ba chú thích bắt buộc đi kèm bảng đó:** (a) dải S là ngoại lệ, sEMG kém naive ở đó;
  (b) gần một nửa cú sập của bộ đếm ở dải L là do hết ô tra, ép về mặt cơ học; (c) dải
  trộn với cơ, không tách được.
- **P2 vào bài như một phép đo âm tính kèm lý do thiết kế**, không như một kết quả. Câu
  phải viết: phân tầng theo bin của biến mục tiêu tạo chữ ký chữ U cho mọi nguồn thông
  tin, nên nó không phân biệt được "dồn gần failure" với "phẳng". Phần đọc được cho thấy
  tín hiệu sEMG mạnh hơn ở **đầu** set (+12.07pp) so với gần failure (+5.09pp).
- **H3 vẫn phải phát biểu là** "không phân biệt được với sEMG xáo khi đã có k", không bao
  giờ là "sEMG không mang thông tin".

### 9.2 Cho WP4 — điều quan trọng nhất của cả hai phép chạy

1. **Mức tiêu chí MAE(RIR) không được suy từ Zenodo.** Khoảng cách mô hình − bộ đếm mạnh
   nhất ở vùng gần failure là 0.08–0.16 rep (mục 8.4), so với mức 0.5 rep đang cân nhắc.
   Mức phải suy từ mô phỏng nhãn WP4 và khoá trước buổi thu đầu tiên.
2. **Rủi ro mới, chưa từng ghi:** dải S (N = 12–35) là dải gần WP4 nhất, và ở đó sEMG
   **kém naive**. Set WP4 dự kiến 6–20 rep, còn ngắn hơn. Trước khi bỏ bốn tháng đi thu,
   phải cân rằng bằng chứng về độ bền của sEMG đến từ các dải **dài**, không từ dải ngắn.
3. **A10 được củng cố về mặt thiết kế.** P1 cho thấy bộ đếm sập dưới dịch chuyển phân bố
   độ dài set, và A10 chính là điều kiện đó ở dạng có kiểm soát (mức tải là biến thí
   nghiệm, không phải phân tầng hậu nghiệm, và không trộn với cơ). Nghĩa là A10 đo được
   đúng thứ P1 chỉ đo được lẫn lộn.
4. **Mô phỏng nhãn WP4 nên mở rộng** để lấy MAE(RIR) của bộ đếm, trước khi khoá mức
   (đã ghi ở note tiêu chí mục 10.5.3). P1 làm việc này cấp thiết hơn, không kém.

### 9.3 Điều khoản dừng (mục 1.1)

P1 không phẳng, nên điều khoản "cả hai phẳng thì Zenodo đóng" không kích hoạt. Nhưng
S2 CONFIRMED **không cấp phép cho phép chạy thứ ba** (mục 8.8). Zenodo đóng ở đây theo
nghĩa: không thêm phép đo mới nào trên dữ liệu này trừ khi có một khai báo mới với lý do
độc lập với những con số vừa thấy.

### 9.4 Đã KHÔNG chạy, và với điều kiện nào mới được chạy

- **Tách dải khỏi cơ** (ví dụ bỏ dải trong từng cơ, hoặc bỏ cơ làm đối chứng cho bỏ dải):
  không chạy. Trên Zenodo hai yếu tố gần như trùng nhau nên phép tách sẽ có ít hàng và
  kết luận sẽ mỏng. Chỉ chạy nếu có khai báo mới nêu rõ đây không phải lần tìm lát cắt
  thứ sáu.
- **Lặp lại P2 với bin theo `rep_idx` hoặc theo thời gian thay vì theo FCF:** không chạy.
  Nó tránh được nhiễu chọn lọc theo biến mục tiêu nhưng lại đưa vào tương quan với k.
- **G12 + k + cơ so với RF(k, cơ) ghép learner:** vẫn chưa chạy (đã nêu ở note bộ đếm).
- **LOTO subject-specific so với LOSO dưới giao thức 2** cho luận điểm khe hở [C1]:
  vẫn chưa chạy.

---

## 10. Nhật ký

- **2026-09-14, trước khi chạy:** viết mục 1–7. Năm điều kiện, điều khoản dừng, họ
  H-SLICE, dự đoán cả hai phần, danh sách đại lượng bị ép cơ học.
- **2026-09-14, sau khi chạy:** mục 8–9. P2 hỏng vì nhiễu chọn lọc cũng ăn vào hiệu
  thật−xáo, ghi lại thay vì sửa mục 3. P1 cho S2 CONFIRMED kèm ba ràng buộc. Bảng RIR có
  cột bộ đếm; bộ đếm thắng khi không lọc train. Dự đoán agent: P2 sai cả hai giả thuyết,
  P1 đúng 2/6.
- **2026-09-14, vòng 4, trước khi chạy:** mục 11. Ghi ba chỗ sửa lập luận neo nhiễm mỏi:
  M > L không phân biệt hai giả thuyết, lập luận đúng chiều là "dải S có train lớn nhất
  mà vẫn hỏng", và quét baseline_n = 2 / 1 không hợp lệ vì σ một bậc tự do và vì đổi tập
  hàng được chấm. Thay bằng phép A (hình dạng mỏi), phép B (G12 so với G12_raw, LOSO
  thường, hồi quy theo 3/N có kiểm soát cơ) và phép C (CI mọi cặp của bảng RIR).
- **2026-09-14, vòng 4, sau khi chạy:** mục 12. Cơ chế neo nhiễm mỏi được ủng hộ về định
  lượng (31% dịch phổ tại FCF 0.25; lợi ích của neo +5.49 → +1.69) nhưng hệ số theo độ phủ
  có CI chứa 0, cú sập dưới bỏ dải là tương tác, và sửa neo là cần chứ không đủ. Rủi ro
  10.7.2 được viết lại có điều kiện ở note tiêu chí mục 10.7.4 (không sửa văn bản đã khoá).
  +0.159 có CI chứa 0, không dùng được. Dự đoán agent: 3/6. Điều khoản dừng đã dùng hết.

---

## 11. Giả thuyết NEO NHIỄM MỎI — khai trước (2026-09-14, viết trước khi chạy)

Trưởng nhóm đề xuất một cơ chế thứ tư cho việc G12 hỏng ở dải S: neo lấy từ rep 1–3 của
chính trial, nên với trial ngắn ba rep đó đã đi được một phần tư quãng đường tới failure
(N = 12 ⇒ neo phủ FCF 0.083–0.25; N = 376 ⇒ 0.003–0.008). Neo nhiễm mỏi thì z-score và
ratio so với nó **sai hướng**, tệ hơn nhiễu — khớp với việc G12(S) kém chính nhánh xáo
của nó 1.64pp.

### 11.1 Ba chỗ trong lập luận không đứng được, phải sửa trước khi chạy

1. **Lập luận "nếu là sinh lý set ngắn thì dải L phải tốt nhất" không phân biệt được hai
   giả thuyết.** Giả thuyết neo nhiễm mỏi cũng dự đoán đơn điệu theo N (độ phủ 3/N giảm
   đơn điệu), nên nó cũng phải kết luận L tốt nhất. Thứ tự đo được là M (+15.06%) >
   L (+8.21%) > S (−6.25%), tức **cả hai** giả thuyết đều không giải thích được M > L.
   Lời giải thích khả dĩ hơn cho M > L nằm ở chỗ khác: khi bỏ dải L, tập train chỉ còn
   3 188–3 608 hàng, so với 8 859 khi bỏ dải S. Đây là chênh lệch cỡ train gấp 2.8 lần.
   **Vì vậy M > L không được dùng làm bằng chứng cho bên nào.**
2. **Điều thực sự ủng hộ "dải S tự nó khó": dải S có tập train LỚN NHẤT mà vẫn hỏng.**
   Đây mới là lập luận đúng chiều, và nó thu hẹp còn hai cơ chế — neo nhiễm mỏi và cơ bị
   bỏ — chứ chưa tách được hai cơ chế đó.
3. **Quét baseline_n = 2 và 1 không phải phép kiểm hợp lệ.** Với n = 2, độ lệch chuẩn
   mẫu chỉ có một bậc tự do (σ = |x₁−x₂|/√2), nên z-score nổ khi hai rep gần nhau; với
   n = 1, σ không xác định và sàn REL_EPS của `apply_N1_zscore` làm z tiến ra vô cùng.
   Thêm nữa, giao thức 2 chấm các rep k > baseline_n, nên đổi baseline_n **đổi luôn tập
   hàng được chấm**, và 27.86 của dải S sẽ không còn so được. Hai nhánh `_ratio` và
   `_diff` thì vẫn định nghĩa được, nhưng lúc đó cấu hình không còn là G12.

### 11.2 Phép kiểm thay thế — sạch hơn, và gỡ được confound cơ

Điểm mấu chốt: **chạy LOSO thường, KHÔNG bỏ dải.** Khi mọi dải đều có trong train thì cơ
không bị bỏ, nên confound dải × cơ biến mất gần hết. Nếu lợi ích của neo vẫn tan biến ở
các trial ngắn trong điều kiện đó, thì nguyên nhân là độ phủ của neo, không phải cơ.

**Phép A (không mô hình) — hình dạng của mỏi theo FCF.** Chuẩn hoá `MNF_mean` trong từng
trial (z theo trial), lấy trung vị theo decile FCF trên toàn bộ trial. Nếu đường này gần
tuyến tính thì độ nhiễm của neo ≈ 3/N đúng như lập luận. Nếu nó lõm (phần lớn dịch phổ
dồn về cuối) thì neo ở trial ngắn ít nhiễm hơn con số 3/N gợi ý, và cơ chế yếu đi.
Đại lượng báo cáo: **phần trăm tổng dịch chuyển đã xảy ra tại FCF = 0.1 và 0.25.**

**Phép B (quyết định) — lợi ích của neo theo độ phủ, LOSO thường.**
`G12_raw` = đúng 12 nhóm đã chọn nhưng chỉ dùng **cột thô** (12 cột, không neo), so với
`G12` = 36 cột neo. Lợi ích của neo = RMSE(G12_raw) − RMSE(G12), tính **theo trial**, rồi:
- trung bình theo tam phân vị N_total (S / M / L, cùng ngưỡng mục 2.1);
- hệ số hồi quy theo độ phủ 3/N_total, có biến giả cơ làm biến kiểm soát, CI cluster
  bootstrap theo subject.

**Phép C — CI cho bảng RIR.** Lưu MAE theo fold cho cả 5 cấu hình × 3 mức lọc, rồi tính
CI cluster cho **mọi** cặp, đặc biệt G12 − count_k, chứ không chỉ cặp đã khai trước với
count_k_muscle.

### 11.3 Dự đoán — cả hai phần

**Phép A:** đường mỏi theo FCF gần tuyến tính; phần trăm tổng dịch chuyển đã xảy ra tại
FCF = 0.1 nằm trong **8–18%**. Nếu < 5% ⇒ dồn về cuối ⇒ cơ chế neo nhiễm mỏi yếu đi. Nếu
> 25% ⇒ dồn về đầu ⇒ cơ chế mạnh lên. Độ tin: ~50%.

**Phép B:** lợi ích của neo dương ở mức gộp (mốc đã biết: G12 24.33 so với F0 54 cột
27.14, tức ~2.8pp), và **giảm theo độ phủ**. Dự đoán từng phần, theo tam phân vị N:
lợi ích ≤ +1pp ở dải S, ≥ +2pp ở dải M và L; RMSE tuyệt đối của G12_raw ở dải S là 26–30,
của G12 ở dải S là 25–29. Hệ số hồi quy theo 3/N: **âm**. Độ tin: ~55%.

**Cơ chế cạnh tranh phải khai trước:** độ phủ 3/N cộng tuyến hoàn toàn với N, và trial
ngắn còn có ít hàng hơn nên RMSE theo trial nhiễu hơn; cơ vẫn tương quan với N ngay cả
khi không bỏ dải. Vì vậy **hệ số âm tương thích với nhiều cơ chế**, và chỉ hệ số đã kiểm
soát cơ mới đọc được — và cũng chỉ đọc được một phần.

**Phép C:** không có dự đoán, vì các ước lượng điểm đã nhìn thấy ở mục 8.4. Chỉ CI là mới.
Một điều đã thấy và phải ghi ngay: xu hướng đơn điệu −0.133 → +0.079 → +0.159 chỉ xuất
hiện khi đối thủ là count_k_muscle. Với count_k (tỉ lệ lùi ổn định 0.7% → 1.1% → 1.6%)
thì dãy là **+0.305 → +0.079 → +0.159**, không đơn điệu và lớn nhất khi **không** lọc
train. Nghĩa là cách đọc "thông tin sEMG cho vùng gần failure bị loãng khi train trộn rep
sớm" **không được dữ liệu ủng hộ**; cái tăng theo mức lọc là tỉ lệ hàng phải lùi của
count_k_muscle (5.9% → 9.9% → 20.4%).

### 11.4 Năm điều kiện, và phạm vi cấp phép

1. Lý do viết trước: giải thích vì sao G12 hỏng ở dải S, ba (nay là bốn) cơ chế cạnh tranh.
2. Kết quả vào bài bất kể chiều nào. Nếu âm tính thì rủi ro 10.7.2 giữ nguyên nguyên văn.
3. **Phạm vi:** kết quả chỉ đổi *cách phát biểu* rủi ro 10.7.2 và mức tin vào phương án A.
   Không khôi phục headline FCF, không lật H1–H3, không lật S1–S3, không đổi bảng ba cột.
   Đây không phải lần tìm lát cắt thứ sáu vì không có chiều nào của kết quả tạo ra một
   khẳng định "sEMG thắng".
4. Dự đoán cả hai phần: mục 11.3.
5. Nhánh đối chứng: phép B đã là cặp neo/không-neo trên cùng 12 nhóm, cùng learner, cùng
   hàng — đó chính là đối chứng cô lập đóng góp của việc neo.

**Điều khoản dừng giữ nguyên:** sau phép này không có phép thứ tư trên Zenodo.

---

## 12. KẾT QUẢ phép kiểm neo nhiễm mỏi (2026-09-14)

Nguồn: `preprocessing/anchor_coverage_p2.py`. G12 tái lập 24.33 từng fold trong 1e-9;
141 trial, 10 318 hàng, ba dải 1 100 / 2 508 / 6 710.

### 12.1 Phép A — mỏi tích luỹ gần như tuyến tính theo FCF

z của `MNF_mean` trong trial, trung vị theo decile FCF:

| decile FCF | .05 | .15 | .25 | .35 | .45 | .55 | .65 | .75 | .85 | .95 |
|---|---|---|---|---|---|---|---|---|---|---|
| z trung vị | 0.91 | 0.66 | 0.42 | 0.16 | 0.10 | −0.11 | −0.32 | −0.50 | −0.62 | −0.70 |
| % tổng dịch | 0 | 16 | 31 | 47 | 51 | 63 | 76 | 88 | 95 | 100 |

**Tại FCF = 0.25 đã xảy ra 30.7% tổng dịch chuyển phổ** (tuyến tính sẽ cho 25%; hơi dồn
về nửa đầu). Cửa sổ neo của một trial 12 rep kết thúc đúng ở FCF = 0.25.

**Vì vậy lập luận "neo nhiễm mỏi" đúng về mặt định lượng:** ở trial 12 rep, rep thứ ba —
rep dùng làm mốc "chưa mỏi" — đã đi qua **gần một phần ba** toàn bộ dịch phổ của set.
Ở trial 376 rep con số đó là khoảng 1%. Độ nhiễm biến thiên khoảng 30 lần giữa hai đầu.

### 12.2 Phép B — lợi ích của neo tan biến ở trial ngắn (LOSO thường, cơ KHÔNG bị bỏ)

| dải | N | phủ 3/N | naive | count_k | count_k_cơ | G12_raw (12 cột thô) | G12 (36 cột neo) | lợi ích của neo [CI] | G12 hơn naive |
|---|---|---|---|---|---|---|---|---|---|
| S | 12–35 | 0.119 | 26.10 | 30.23 | **20.39** | 26.64 | 24.95 | **+1.69 [−1.45, +3.56]** | **+4.42%** |
| M | 36–78 | 0.056 | 27.33 | 19.48 | 18.33 | 27.31 | 21.82 | **+5.49 [+4.31, +6.69]** | +20.19% |
| L | 79–376 | 0.024 | 28.26 | 19.25 | 17.56 | 28.15 | 24.23 | +3.92 [+1.22, +4.70] | +14.24% |

Hệ số hồi quy lợi_ích ~ độ_phủ 3/N: **−30.61 [−82.67, +1.66]** có biến giả cơ;
**−30.83** khi không kiểm soát cơ. Hai con số gần như trùng nhau nên quan hệ này **không
phải do cơ**. Tầm ảnh hưởng trên dải độ phủ quan sát được (0.008 tới 0.250): −7.41pp.

### 12.3 Đọc: cơ chế đúng, nhưng giải thích ít hơn tưởng, và có thêm một tầng nữa

**Ủng hộ giả thuyết của trưởng nhóm, ba điểm:**

1. Độ nhiễm của neo là thật và lớn (12.1), và đúng chiều theo N.
2. Lợi ích của neo sụt từ +5.49pp xuống +1.69pp, CI của dải S chứa 0. Kiểm soát cơ không
   làm đổi hệ số, nên **không phải confound cơ**.
3. Ở dải S, **cột thô còn tệ hơn naive** (26.64 so với 26.10), nên toàn bộ 4.42% mà G12
   hơn naive đến từ việc neo — và việc neo chỉ còn cung cấp một phần ba mức nó cung cấp ở
   dải M. Nếu dải S có mức lợi ích của dải M (+5.49) thì G12(S) sẽ là khoảng 21.2, tức
   khoảng 19% hơn naive, ngang dải M và L. **Thiếu hụt của neo giải thích gần trọn khoảng
   cách giữa dải S và dải M.**

**Nhưng ba điểm làm hẹp kết luận:**

1. **CI của hệ số hồi quy chứa 0** ([−82.67, +1.66]). Với 141 trial và 13 cụm, đây là
   bằng chứng gợi ý, không phải bằng chứng chắc. Không được viết thành khẳng định.
2. **Dải S dưới LOSO thường KHÔNG hỏng: G12 = 24.95, hơn naive 4.42%.** Cùng những hàng
   đó, dưới bỏ dải, G12 = 27.86 và **kém** naive. Vậy cú sập ở mục 8.7 **không** do neo
   nhiễm mỏi một mình. Cách đọc đúng là một **tương tác**: neo nhiễm mỏi làm phân bố đặc
   trưng phụ thuộc N, nên khi train hoàn toàn không có trial ngắn thì mô hình không có gì
   để khớp. Đây là tinh chỉnh giả thuyết, không phải bác bỏ, và nó cũng biến mất dưới
   phương án A.
3. **Sửa neo là cần, không đủ.** Ngay cả với LOSO thường, ở dải S bộ đếm biết cơ vẫn hơn
   hẳn sEMG: 20.39 so với 24.95. Một neo hoàn hảo, theo ngoại suy ở trên, chỉ đưa G12(S)
   về khoảng 21.2, tức vẫn không thắng 20.39.

**Một quan sát phụ đáng ghi:** ở dải S, count_k (chỉ biết k) là **30.23**, tệ hơn naive
26.10, ngay cả khi trial ngắn có trong train. Cùng một k ứng với FCF rất khác nhau khi N
khác nhau. Cột cơ cứu nó về 20.39 vì cơ là biến thay thế cho N. Đây là cùng một cơ chế đã
làm dự đoán ở mục 8.9 sai.

### 12.4 Hệ quả cho phương án A — định lượng, và một ngoại suy phải gọi đúng tên

Set WP4 dài 6–20 rep. Với neo trong set (phương án B), độ phủ 3/N là **0.15–0.50**, tức
**vượt ra ngoài** đầu xấu nhất quan sát được trên Zenodo (0.250, trial 12 rep). Ngoại suy
hệ số −30.61 từ dải L (0.024) tới 0.50 cho mức giảm lợi ích khoảng −14.6pp, tức lợi ích
của neo sẽ bằng 0 hoặc âm.

**Đây là ngoại suy ra ngoài dải quan sát, và phải được gọi đúng tên như vậy trong bài.**
Nhưng chiều thì không đổi được: không có cách nào để một neo phủ nửa quãng đường tới
failure sạch hơn một neo phủ một phần tư.

**Kết luận cho phương án A:** đây là lập luận định lượng mạnh nhất cho A tính tới nay, và
nó không dựa trên kết quả nào có lợi cho nhóm. Phương án B không phải là "hy sinh A10";
nó được dự báo là làm hỏng chính bộ đặc trưng.

### 12.5 Viết lại rủi ro 10.7.2 — có điều kiện, kèm phần KHÔNG được nới

Câu cũ (không điều kiện): dải set ngắn là nơi sEMG hỏng, WP4 còn ngắn hơn.

Câu mới, ba vế, phải đi cùng nhau:

1. **Với neo trong set**, set ngắn là nơi sEMG yếu nhất, và nguyên nhân đo được là độ phủ
   của neo: ở set 12 rep, cửa sổ neo kết thúc ở 31% tổng dịch phổ, và đóng góp của neo
   giảm từ +5.49pp xuống +1.69pp.
2. **Phương án A dùng neo ngoài set**, độ nhiễm không phụ thuộc N, nên cơ chế hỏng này
   không áp dụng, và tầng thứ hai (phân bố đặc trưng lệch theo N khi train thiếu set
   ngắn) cũng không áp dụng.
3. **Phần không được nới:** ngay cả khi neo sạch, ở dải ngắn nhất bộ đếm biết bài tập vẫn
   hơn sEMG (20.39 so với 24.95, và so với khoảng 21.2 nếu neo sạch). Rủi ro NO-GO trên
   WP4 **không** giảm nhờ kết quả này; cái giảm là rủi ro chọn sai giao thức neo.

### 12.6 Phép C — CI cho toàn bộ bảng RIR

MAE (rep), test cố định 1 409 hàng. Dấu sao = CI không chứa 0.

| lọc train | count_k − G12 | count_k_cơ − G12 | count_k − G12+k | count_k_cơ − G12+k | naive − G12 |
|---|---|---|---|---|---|
| không | **+0.305 [+0.116, +0.490]** * | −0.133 [−0.362, +0.094] | **+0.372 [+0.187, +0.560]** * | −0.066 [−0.299, +0.169] | +0.397 * |
| FCF > 0.5 | +0.079 [−0.130, +0.286] | +0.109 [−0.106, +0.335] | **+0.208 [+0.066, +0.355]** * | **+0.238 [+0.042, +0.436]** * | +0.295 * |
| FCF > 0.7 | +0.159 [−0.067, +0.380] | **+0.344 [+0.069, +0.622]** * | **+0.174 [+0.042, +0.308]** * | **+0.358 [+0.125, +0.593]** * | +0.258 * |

**Bốn điều đọc được, và chúng không cùng chiều:**

1. **So với bộ đếm chỉ biết k, mô hình sEMG thắng ở mức không lọc train: +0.305 rep,
   CI không chứa 0, 11/13 fold.** Đây là lần đầu trong dự án sEMG thắng một bộ đếm với CI
   sạch. Nó nói sEMG có mang thông tin RIR ngoài số rep.
2. **Cột cơ xoá gần hết lợi thế đó.** count_k_cơ hơn count_k 0.438 rep [0.308, 0.610],
   0/13 fold ngược. Mà **cơ chính là tương tự của "mức tải / bài tập"** trong tiêu chí
   WP4 (note tiêu chí mục 10.4), nên phép so đúng theo tiêu chí đã chốt là cột thứ hai,
   không phải cột thứ nhất — và ở đó mô hình không thắng khi không lọc train.
3. **Con số +0.159 ở mức FCF > 0.7 mà mục 8.4 nêu có CI chứa 0** ([−0.067, +0.380]).
   Không dùng được. Con số duy nhất thắng bộ đếm biết cơ là +0.344 [+0.069, +0.622] ở mức
   FCF > 0.7, và nó bị 20.4% hàng phải lùi làm thổi lên.
4. **G12+k thắng count_k ở cả ba mức lọc, và thắng count_k_cơ khi có lọc train**
   (+0.174 đến +0.372, CI sạch). **Ngoại lệ:** không lọc train thì G12+k so với count_k_cơ
   là −0.066 [−0.299, +0.169], không thắng. G12+k là cấu hình thiết bị thật sẽ chạy, và
   là cấu hình thắng ổn định nhất trên RIR, nhưng không phải ở mọi ô.

**Mức tiêu chí:** mức tin cậy nhất mà Zenodo cho được, so với bộ đếm biết cơ, là
**0.344 rep** (có nhiễu lùi) hoặc **0.174 rep** với G12+k. Mức "giảm ≥ 0.5 rep" vẫn không
đỡ được. Kết luận mục 10.7.1 không đổi.

Cách đọc "thông tin sEMG cho vùng gần failure bị loãng khi train trộn rep sớm" **không
được ủng hộ**: với count_k (tỉ lệ lùi ổn định) dãy là +0.305 → +0.079 → +0.159, lớn nhất
khi **không** lọc.

### 12.7 Đối chiếu dự đoán khai trước (mục 11.3) — 3 đúng / 3 sai

| dự đoán | kết quả | |
|---|---|---|
| A: phần trăm dịch tại FCF = 0.1 trong [8, 18] | 7.9% | sai sát khung; kết luận "gần tuyến tính" thì đúng |
| B: lợi ích ≤ +1pp ở dải S | +1.69 | sai (CI chứa +1) |
| B: lợi ích ≥ +2pp ở dải M và L | +5.49 / +3.92 | đúng |
| B: G12_raw(S) trong [26, 30] | 26.64 | đúng |
| B: G12(S) trong [25, 29] | 24.95 | sai sát khung |
| B: hệ số theo độ phủ âm | −30.61 | đúng |

### 12.8 Điều khoản dừng

Đã dùng hết. Không có phép đo thứ tư trên Zenodo trong loạt này.
