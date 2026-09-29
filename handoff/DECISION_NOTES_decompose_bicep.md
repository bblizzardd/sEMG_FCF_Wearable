# DECISION NOTE — Tách "thu hẹp tập đánh giá" khỏi "chuyên biệt hoá mô hình" (Bicep)

Ngày: 2026-09-13 · Script: `preprocessing/decompose_bicep_p2.py` · Nhánh: `tri`

**Trạng thái: KHAI BÁO TRƯỚC KHI CHẠY.** Mục 1–4 viết trước khi có số. Kết quả ghi
ở mục 5 sau khi chạy.

---

## 1. Câu hỏi

Chênh lệch giữa headline phạm vi ứng dụng (22.35%) và số chính (24.33%) là
−1.98pp. Chênh lệch này gộp hai hiệu ứng:

| ký hiệu | cấu hình | RMSE |
|---|---|---|
| A | huấn luyện 12 cơ, chấm 12 cơ (số chính) | 24.33 |
| B | huấn luyện 12 cơ, chấm **riêng hàng Bicep L+R** | chưa có |
| C | huấn luyện Bicep, chấm Bicep (headline phạm vi ứng dụng) | 22.35 |

- **Thu hẹp tập đánh giá** = B − A.
- **Chuyên biệt hoá mô hình** = C − B.
- (B − A) + (C − B) = C − A = −1.98pp, cộng đúng không dư.

## 2. Đo trong không gian RMSE, không trong không gian phần trăm

Việc tách làm trên RMSE, vì RMSE cộng được. GO và "hơn naive" thì không cộng
được:
- naive đổi theo tập hàng (27.76 so với 27.94);
- F0 đổi theo cả tập hàng lẫn tập huấn luyện. F0 = 28.19 là F0 **huấn luyện trên
  Bicep**, không phải F0 của B.

Lần chạy này **không quy đổi sang phần trăm**. Nếu sau này cần, mỗi dòng phải có
mẫu số riêng, khai báo trước.

## 3. Thiết kế

- **Không huấn luyện mô hình mới.** Script cũ không lưu dự đoán mức hàng, nên
  chạy lại đúng mô hình G12 của số chính (v2b, giao thức 2, lọc IQR, cùng
  `RF_KWARGS` với seed 42, cùng thứ tự nhóm in-fold chọn trên 12 cơ). Ghi dự đoán
  mức hàng ra CSV với các cột `test_subject, subject, trial, muscle, rep_idx,
  y_true, y_pred`.
  - A = RMSE từng fold trên toàn bộ hàng test.
  - B = RMSE từng fold chỉ trên hàng Bicep của cùng dự đoán đó.
- **C** chạy lại theo cùng cách để có dự đoán mức hàng. Thứ tự nhóm chọn trên 12
  cơ; huấn luyện và chấm điểm trên Bicep.
- **Định nghĩa Bicep** import từ hằng số `BICEPS` trong `g12_bicep_v2b.py`, là
  hằng số nhánh C dùng. Không viết lại.
- **Headline RMSE** là trung bình RMSE theo fold (cách tính của mọi bảng trước),
  nên phép tách cộng đúng trên trung bình theo fold.

**Assert bắt buộc trước khi in bất kỳ con số nào:**
1. A tính từ CSV mức hàng khớp từng fold với `threshold_baseline_p2_folds.csv`
   (G12_v2b), trung bình 24.33.
2. C tính từ CSV mức hàng khớp từng fold với `g12_bicep_sel12_v2b_folds.csv`
   (G12_sel12, nhánh thật), trung bình 22.35.
3. Tập hàng Bicep của B trùng khít tập hàng của C: cùng số hàng tổng, cùng số hàng
   theo từng subject, cùng tập (subject, trial) và cùng tập (subject, trial,
   rep_idx). Lệch một hàng là dừng.
4. Thứ tự nhóm dùng cho A và C giống hệt nhau ở mọi fold.
5. 13 fold, mọi subject đều có hàng Bicep.

**Bất định:** CI bootstrap theo subject (cluster bootstrap, 10 000 lần, seed 42)
cho B − A và C − B, ghép cặp theo fold. Mỗi fold là đúng một subject, nên lấy
mẫu lại subject tương đương lấy mẫu lại fold. Kèm CI của RMSE trung bình cho từng
dòng A, B, C, để dùng cho headline RMSE tuyệt đối.

**Không có kiểm định, không có họ giả thuyết.** Đây là phép tách mô tả.

## 4. Quy tắc đọc (khai trước)

1. **Bảng ba dòng A/B/C vào bài bất kể kết quả**, thay cho câu "trên Bicep tốt
   hơn". Không có quy tắc nào chọn giữa hai cách tách sau khi thấy số.
2. **Nếu B > A** thì thu hẹp tập đánh giá không phải nguồn lợi thế, và toàn bộ
   −1.98pp thuộc về chuyên biệt hoá.
3. **B − A là so sánh tập con hàng trong cùng một mô hình**, nên B và A không độc
   lập (hàng Bicep nằm trong cả hai). CI theo subject là cách xử lý chính sự phụ
   thuộc đó, không phải chi tiết phụ.
4. **Cảnh báo về C − B, ghi trước khi thấy số.** C − B gộp hai hiệu ứng ngược chiều:
   - phân bố huấn luyện khớp cơ có lợi;
   - dữ liệu huấn luyện ít đi khoảng 6 lần thì có hại.

   Nếu C − B ≈ 0, **không được viết "chuyên biệt hoá không giúp"**. Kết luận
   đúng là "hai hiệu ứng triệt tiêu ở cỡ dữ liệu này".
5. **Nhánh thứ tư** (huấn luyện trên 12 cơ nhưng hạ mẫu xuống đúng số trial Bicep,
   vài seed) sẽ tách tiếp hai thành phần trong C − B. Không bắt buộc cho bài và
   **lần này không chạy**. Câu cho Limitations:

> The specialisation effect (training on the target muscle only) confounds a
> better-matched training distribution with a roughly six-fold smaller training
> set; a size-matched control (all-muscle training downsampled to the number of
> biceps trials) was not run.

**Chẩn đoán kèm theo:** bảng N_total, số trial và số rep của S3 và S7 so với 11
subject còn lại, trên cả 12 cơ lẫn Bicep, gồm cả số trial bị lọc IQR. Hai subject
này có RMSE 27–37% ở cả bốn cấu hình Bicep và chi phối các bảng per-fold. Với
n = 13, mỗi subject nặng 7.7%.

---

## 5. Kết quả

Chạy bằng `decompose_bicep_p2.py`, mất 60 s. Mọi assert ở mục 3 đều đạt:
- A khớp 24.33% ở từng fold, C khớp 22.35% ở từng fold.
- B và C trùng khít 2275 hàng, 24 trial, cùng số hàng theo từng subject, cùng tập
  (subject, trial, rep_idx) và cùng y_true.
- A và C dùng cùng một thứ tự nhóm.
- Hai thành phần cộng đúng bằng C − A ở từng fold.

Artifact:
- `data/results/decompose_bicep_p2.csv`, `_folds.csv`
- `data/results/g12_rowlevel_predictions_v2b.csv`
- `data/results/subject_profile_v2b.csv`

### 5.1 Bảng A/B/C

RMSE %, trung bình theo fold. CI 95% là cluster bootstrap theo subject, 10 000 lần.

| dòng | cấu hình | RMSE / hiệu | CI 95% | trung vị | số fold âm |
|---|---|---|---|---|---|
| A | huấn luyện 12 cơ, chấm 12 cơ | 24.33 | [23.54, 25.11] | 24.30 | — |
| B | huấn luyện 12 cơ, chấm Bicep | **21.56** | [19.63, 23.31] | 21.15 | — |
| C | huấn luyện Bicep, chấm Bicep | 22.35 | [19.73, 25.05] | 20.99 | — |
| B − A | thu hẹp tập đánh giá | **−2.78** | **[−4.59, −1.17]** | −2.20 | 10/13 |
| C − B | chuyên biệt hoá mô hình | **+0.80** | [−0.34, +2.05] | +0.66 | 5/13 |
| C − A | tổng | −1.98 | [−4.34, +0.35] | −3.29 | 8/13 |

B − A là so sánh tập con hàng trong cùng một mô hình, nên A và B không độc lập. CI
theo subject là cách xử lý sự phụ thuộc đó.

### 5.2 Từng fold

| subject | A | B | C | B − A | C − B | C − A |
|---|---|---|---|---|---|---|
| 1 | 23.03 | 16.69 | 15.27 | −6.34 | −1.41 | −7.75 |
| 2 | 24.30 | 13.73 | 13.95 | −10.57 | +0.22 | −10.35 |
| 3 | 24.07 | 24.00 | 27.75 | −0.06 | **+3.75** | +3.69 |
| 4 | 25.08 | 25.47 | 26.97 | +0.39 | +1.49 | +1.88 |
| 5 | 25.42 | 19.84 | 20.99 | −5.58 | +1.15 | −4.43 |
| 6 | 23.19 | 20.89 | 19.58 | −2.29 | −1.31 | −3.60 |
| 7 | 27.18 | 24.98 | 31.21 | −2.20 | **+6.23** | +4.03 |
| 8 | 25.10 | 21.15 | 21.81 | −3.95 | +0.66 | −3.29 |
| 9 | 25.12 | 21.09 | 19.75 | −4.03 | −1.34 | −5.37 |
| 10 | 21.35 | 20.70 | 19.90 | −0.65 | −0.80 | −1.46 |
| 11 | 22.78 | 21.29 | 19.49 | −1.48 | −1.81 | −3.29 |
| 12 | 24.13 | 24.74 | 26.14 | +0.61 | +1.40 | +2.01 |
| 13 | 25.59 | 25.66 | 27.79 | +0.06 | +2.13 | +2.20 |

### 5.3 Hồ sơ S3 và S7

| | S3 | S7 | 11 subject còn lại: trung vị [min, max] |
|---|---|---|---|
| số trial giữ sau IQR | 11 | 12 | 10 [9, 12] |
| trung vị N_total (12 cơ) | **95** | 46.5 | 62 [29.5, 77] |
| N_total của 2 trial Bicep | 108, 95 | 91, 79 | — |
| số rep Bicep (giao thức 2) | 197 | 164 | 165 [60, 293] |
| RMSE A (12 cơ) | 24.07 | **27.18** | 24.30 [21.35, 25.59] |
| RMSE C (Bicep) | 27.75 | 31.21 | 19.90 [13.95, 27.79] |

## 6. Đọc kết quả, theo quy tắc ở mục 4

1. **Bảng A/B/C vào bài như đã khai**, thay cho câu "trên Bicep tốt hơn".

2. **B < A, nên thu hẹp tập đánh giá LÀ nguồn lợi thế, và nó còn lớn hơn cả tổng:**
   −2.78pp [−4.59, −1.17], âm ở 10/13 fold. Quy tắc "nếu B > A" không kích hoạt.
   Cách đọc đúng: *cùng một mô hình 12 cơ dự đoán hàng Bicep tốt hơn hàng trung
   bình.* Đây là một phát biểu về **dữ liệu** (tín hiệu mỏi trên Bicep rõ hơn),
   không phải về phương pháp. Hiệu ứng này cũng đuôi nặng: rất lớn ở S1, S2, S5
   (−5.6 đến −10.6pp), gần 0 ở S3, S4, S12, S13.

3. **C − B = +0.80pp [−0.34, +2.05].** Theo cảnh báo khai trước, **không được viết
   "chuyên biệt hoá không giúp"**, và cũng không được viết "chuyên biệt hoá có
   hại", vì CI chứa 0. Kết luận đúng: *ở cỡ dữ liệu này, hiệu ứng ròng của việc
   chỉ huấn luyện trên Bicep không dương; lợi ích của phân bố khớp cơ không bù được
   thiệt hại của việc có ít dữ liệu hơn khoảng 6 lần.* Muốn tách hai thành phần cần
   nhánh thứ tư; câu cho Limitations ở mục 4.5 giữ nguyên.

4. **C − A chỉ là phép cộng kiểm tra** (nó phải bằng tổng hai thành phần), không
   diễn giải. A và C chấm trên hai tập hàng khác nhau và trả lời hai câu hỏi khác
   nhau: "làm tốt đến đâu trên mọi cơ" và "làm tốt đến đâu trên Bicep". Vì vậy
   "C có tốt hơn A không" không phải một câu hỏi có nghĩa. Mọi phát biểu đi qua B.
   (Bản trước của mục này đọc CI của C − A như một kiểm định, mâu thuẫn với khai
   báo "không có kiểm định" ở mục 3. Đã bỏ; xem nhật ký sửa.)

5. **S3 và S7 là nơi chuyên biệt hoá hỏng nặng nhất** (C − B = +3.75 và +6.23), và
   hai subject hỏng vì hai lý do khác nhau:
   - **S3 lệch về độ dài trial.** Trung vị N_total là 95, nằm ngoài dải của 11
     subject còn lại [29.5, 77], và hai trial Bicep dài 108 và 95 rep. Trong nhánh
     A, S3 hoàn toàn bình thường (24.07). Mô hình chỉ học trên khoảng 22 trial Bicep
     có quá ít ví dụ trial dài.
   - **S7 khó ở mọi cơ.** RMSE A = 27.18% là cao nhất trong 13 subject (dải còn lại
     21.35–25.59), trong khi N_total và số trial điển hình. Đây không phải vấn đề
     riêng của Bicep.

   Câu trả lời cho reviewer: S3 là subject có trial dài bất thường; S7 là subject
   khó trên toàn bộ cơ. Không subject nào lệch về số trial hay số rep Bicep.

6. **Độ nhạy theo subject dùng jackknife bỏ lần lượt từng subject (đủ 13)**, thay
   cho phép "bỏ S3 và S7". Phép bỏ S3 và S7 có hai lỗi: chọn sau khi thấy số, và
   gộp hai subject hỏng vì hai lý do khác nhau (mục 6.5) vào một con số. Kết quả
   jackknife ở mục 9.

7. **Về con số headline phạm vi ứng dụng, một chỗ cần quyết nhưng KHÔNG được quyết
   bằng RMSE.** B = 21.56% thấp hơn C = 22.35% (headline đã khai trước), và B khớp
   triển khai hơn nữa: một bộ đặc trưng và một mô hình cho mọi cơ. Nhưng đổi
   headline sang B sau khi thấy B thấp hơn là chọn số có lợi. Quy tắc khai trước
   chỉ nói bảng A/B/C vào bài, không nói dòng nào là headline. Hai lựa chọn trung
   thực:
   - (a) Không có headline phạm vi ứng dụng riêng. Bảng A/B/C chính là kết quả,
     kèm câu "cùng mô hình, hàng Bicep dễ dự đoán hơn 2.78pp; huấn luyện riêng trên
     Bicep không cải thiện thêm".
   - (b) Chọn B hoặc C dựa trên **thiết kế firmware** (một mô hình chung hay mô hình
     theo bài tập), quyết định độc lập với RMSE, và ghi rõ trong note rằng quyết
     định được đưa ra sau khi đã thấy bảng A/B/C.

   Khuyến nghị: (a).

## 7. Câu đề xuất cho Results

> Restricting evaluation to the biceps brachii lowered RMSE for the same
> all-muscle model from 24.33% to 21.56% (−2.78 pp, subject-level cluster
> bootstrap 95% CI −4.59 to −1.17 pp; lower in 10 of 13 subjects), whereas
> additionally training on the biceps only was not associated with a further
> reduction (22.35%; +0.80 pp, 95% CI −0.34 to +2.05 pp): at this sample size the
> data do not separate a benefit of the matched training distribution from the
> penalty of a roughly six-fold smaller training set.

Câu bổ sung ngay cạnh B − A (theo mục 9.2):

> The gap is not attributable to an easier label distribution: the FCF standard
> deviation was 27.99% on biceps rows versus 27.85% on all rows, and the matched
> mean predictor (all-muscle training mean) scored 27.94% versus 27.76%, a
> difference of +0.18 pp against the model's −2.78 pp. Because the all-muscle
> evaluation already contains the biceps rows (22%), −2.78 pp is a lower bound on
> the biceps-versus-other-muscles gap (−3.35 pp against the ten non-biceps
> muscles).

Câu Methods (theo mục 9.5):

> Headline RMSE is the unweighted mean of per-subject (per-fold) RMSE, so each
> subject contributes equally regardless of its number of test repetitions
> (60–293 biceps repetitions per fold); repetition-weighted and pooled estimates
> are reported in the supplement and preserve the direction of both components.

## 8. Chẩn đoán bổ sung — KHAI BÁO TRƯỚC KHI CHẠY

Viết trước khi chạy `decompose_bicep_diag.py`. **Mọi con số ở mục này là số mô
tả, KHÔNG thay B, KHÔNG có kiểm định.**

1. **Jackknife đủ 13 subject** cho B − A và C − B. Báo đủ 13 giá trị bỏ-một, dải
   [min, max], subject ảnh hưởng nhất (làm điểm ước lượng dịch nhiều nhất), và SE
   jackknife. Quy tắc đọc khai trước: một thành phần được gọi là "bền theo subject"
   nếu cả 13 giá trị bỏ-một giữ cùng dấu với điểm ước lượng đủ 13.
2. **Nhãn có dễ hơn trên Bicep không.** Tính std của FCF trên hàng 12 cơ, hàng
   Bicep và hàng không-Bicep. Tính **naive khớp với B**: trung bình FCF của tập
   train 12 cơ, chấm trên hàng Bicep của subject test. Con số này khác 27.94, vì
   27.94 là naive huấn luyện trên Bicep.
3. **A trên riêng 10 cơ không-Bicep** (A_nonB), lấy từ cùng file dự đoán mức hàng.
   A đã chứa sẵn khoảng 22% hàng Bicep, nên B − A là cận dưới của khe giữa Bicep
   và các cơ còn lại. B − A_nonB là con số đúng nghĩa "cơ nào dễ hơn". Nó là số mô
   tả, không thay B − A trong bảng A/B/C.
4. **Kiểm cỡ mẫu test theo fold.**
   - Subject nào chỉ còn 1 trial Bicep, và trial kia bị loại ở bước nào (lọc IQR
     hay thiếu từ đầu).
   - Số rep Bicep mỗi fold.
   - Spearman giữa số rep test của fold với |B − A|, |C − B| và |chọn Bicep − chọn 12 cơ|.
5. **Trung bình theo fold có trọng số số rep** cho A, B, C, đặt cạnh trung bình
   không trọng số (headline). Mục đích là cho câu Methods. Headline vẫn là trung
   bình không trọng số, vì mục tiêu là tổng quát hoá theo subject.

## 9. Kết quả chẩn đoán bổ sung

Chạy bằng `decompose_bicep_diag.py`. Assert đạt: A, B, C tái lập
`decompose_bicep_p2_folds.csv` ở từng fold; 10 318 / 2275 hàng; 13 fold.
Artifact: `decompose_bicep_diag_jackknife.csv`, `_folds.csv`, `_summary.csv`.

### 9.1 Jackknife bỏ lần lượt từng subject (đủ 13)

| thành phần | đủ 13 | dải bỏ-một | ảnh hưởng nhất | dịch tương đối | SE jackknife | 13/13 cùng dấu |
|---|---|---|---|---|---|---|
| B − A | −2.78 | [−3.06, −2.13] | bỏ S2 → −2.13 | 23% | 0.91 | có |
| C − B | +0.80 | [+0.34, +1.01] | bỏ S7 → +0.34 | **57%** | 0.64 | có |

- **Theo quy tắc khai trước (chỉ xét dấu), cả hai thành phần đều "bền theo
  subject".** Mọi giá trị bỏ-một của C − B đều dương: không có subject nào mà khi
  bỏ đi thì chuyên biệt hoá trở thành có lợi.
- **Tính bất đối xứng nằm ở ĐỘ LỚN, không ở dấu.**
  - B − A giữ cả dấu lẫn độ lớn (dịch tối đa 23%, điểm ước lượng/SE ≈ 3.1).
  - C − B mất hơn một nửa điểm ước lượng khi bỏ riêng S7 (dịch 57%, điểm ước
    lượng/SE ≈ 1.2).
  - Điều đó biện minh cho mức claim bất đối xứng ở mục 6.2–6.3: khẳng định B − A,
    không khẳng định C − B.
- **Quy tắc khai trước chỉ xét dấu là quá yếu,** vì nó không bắt được việc một
  subject mang phần lớn điểm ước lượng. Không sửa ngược; lần sau khai thêm một
  ngưỡng trên dịch tương đối tối đa.
- Bỏ phát biểu cũ "bỏ S3 và S7 thì chuyên biệt hoá ≈ 0". Con số jackknife đúng để
  báo là +0.34 (bỏ S7), không phải +0.03.
- **Hai ước lượng bất định độc lập đồng ý với nhau.** SE suy ra từ độ rộng CI
  cluster bootstrap (độ rộng/3.92) là 0.87 cho B − A và 0.61 cho C − B, so với SE
  jackknife 0.91 và 0.64. Bootstrap và jackknife dựa trên hai cơ chế lấy mẫu lại
  khác nhau, nên CI ở mục 5.1 không phải sản phẩm riêng của một phương pháp.

### 9.2 Nhãn có dễ hơn trên Bicep không

| tập hàng | std(FCF) ×100 | mean(FCF) ×100 |
|---|---|---|
| 12 cơ | 27.85 | 52.55 |
| Bicep | 27.99 | 52.04 |
| không-Bicep | 27.81 | 52.70 |

| naive | RMSE |
|---|---|
| naive A (train 12 cơ, chấm 12 cơ) | 27.76 |
| **naive khớp B** (train 12 cơ, chấm Bicep) | **27.94** |
| naive huấn luyện Bicep, chấm Bicep | 27.94 |

Khe naive giữa B và A là **+0.18pp**, trong khi khe mô hình là **−2.78pp**. Phân
bố nhãn trên hàng Bicep không hẹp hơn; std thậm chí lớn hơn một chút. Vì vậy B − A
không thể quy cho "nhãn dễ hơn".

### 9.3 A trên riêng 10 cơ không-Bicep (mô tả, không thay B − A)

A = 24.33, **A_nonB = 24.90**, B = 21.56.
- B − A = −2.78pp là cận dưới, vì A đã chứa khoảng 22% hàng Bicep.
- **B − A_nonB = −3.35pp**, âm ở 10/13 fold.

### 9.4 Cỡ mẫu test theo fold

- **24 trial Bicep (gốc 26).** Hai subject chỉ còn 1 trial Bicep, và trial kia bị
  loại ở bước lọc IQR:
  - **S6:** loại R BICEPS BRACHII vì N_total = 5 (dưới ngưỡng tối thiểu 10 rep). S6
    là fold nhỏ nhất, 60 rep Bicep.
  - **S11:** loại R BICEPS BRACHII vì N_total = 223 (ngoài hàng rào IQR trên).
    Còn 137 rep.
- **Số rep Bicep mỗi fold dao động 60 (S6) đến 293 (S12),** gấp 4.9 lần.
- **Hai subject một trial có nằm trong nhóm dao động mạnh không:** S11 có (một
  trong 5 fold chọn-trên-Bicep hỏng, +3.31); S6 thì không (+0.33).
- **Spearman giữa số rep Bicep và độ lớn hiệu** (mô tả, n = 13, công suất thấp):
  - |B − A|: −0.24 (p = 0.44)
  - |C − B|: −0.07 (p = 0.83)
  - |chọn Bicep − chọn 12 cơ|: −0.26 (p = 0.38)

  Không có dấu hiệu phương sai theo fold chủ yếu do cỡ mẫu test. Nhưng với n = 13,
  điều này không loại được khả năng đó.

### 9.5 Trung bình không trọng số, có trọng số số rep, và gộp hàng

| dòng | không trọng số (headline) | trọng số số rep | gộp hàng |
|---|---|---|---|
| A | 24.33 | 24.47 | 24.51 |
| A_nonB | 24.90 | 25.10 | 25.13 |
| B | 21.56 | 21.89 | 22.14 |
| C | 22.35 | 22.86 | 23.38 |

- Theo trọng số số rep: B − A = −2.58, C − B = +0.97.
- Theo gộp hàng: B − A = −2.37, C − B = +1.24.

Cả hai thành phần giữ nguyên chiều. Headline vẫn là trung bình không trọng số, vì
mục tiêu là tổng quát hoá theo subject; điều này phải nêu trong Methods.

## Nhật ký sửa

- **2026-09-13, sau review:**
  - Mục 6.4 bỏ phần đọc CI của C − A như kiểm định; C − A giữ làm phép cộng kiểm tra.
  - Mục 6.6 thay phép "bỏ S3 và S7" (chọn sau khi thấy số) bằng jackknife đủ 13 subject.
  - Mục 7 sửa câu tiếng Anh "did not improve it further", vì nó vi phạm quy tắc 6.3.
  - Thêm mục 8 (khai trước) và mục 9.
- **2026-09-13, sau khi chạy chẩn đoán:**
  - Điền mục 9.
  - Bổ sung câu về nhãn và câu Methods ở mục 7.
  - Ghi nhận quy tắc jackknife chỉ-xét-dấu là quá yếu (mục 9.1).
- **2026-09-13, sau review lần hai:** thêm dòng SE jackknife so với SE suy ra từ CI
  bootstrap (mục 9.1). Không đổi con số hay mức claim nào. Review ghi nhận cách xử lý
  quy tắc chỉ-xét-dấu (báo cả hai cách đọc, không sửa ngược) là đúng.
