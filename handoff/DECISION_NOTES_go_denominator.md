# Decision note — mẫu số của ngưỡng GO 15% và tập con cơ

Trạng thái: chốt. Nguồn số: `data/results/go_by_muscle_subset.csv`
(5 tập con × 2 giao thức × 5 cấu hình, RF LOSO 13 fold, bộ v2, không slope).

## 1. Giả thuyết được kiểm

Mốc GO lịch sử 16.8% của v5 **đúng là tính trên 3 cơ sạch**, không phải toàn bộ
12 cơ. Bằng chứng: 3 cơ sạch cho 1966 rep dưới giao thức 1, khớp đúng con số
`1966 (baseline cũ)` ghi trong notebook cell 30; và `handoff/context_handoff_v2.md`
ghi rõ "3 cơ sạch + N1 + slope5 → 16.8% (GO)".

Tái lập trên bộ v2, không slope, giao thức 1: 3 cơ sạch cho **GO 15.71%** — cùng
độ lớn với 16.8% cũ, chênh lệch giải thích được bằng việc bỏ slope5.

## 2. Nhưng nó KHÔNG cứu được ngưỡng

| tập con | P1 (toàn bộ rep) | P2 (bỏ rep ≤ 3) | tiêu chí chọn tập con |
|---|---|---|---|
| Toàn bộ 12 cơ | 13.46% | **10.11%** | — (không chọn lọc) |
| 8 cơ uni-articular | 19.33% | **14.26%** | a priori (thuộc tính giao thức) |
| 3 cơ sạch | 15.71% | **11.76%** | **chọn theo outcome — xem mục 3** |
| Bicep L+R | 19.18% | **15.84%** | a priori (bài tập đích) |
| L BICEPS BRACHII | 15.79% | **13.47%** | a priori (bài tập đích) |

Dưới giao thức 2, 3 cơ sạch chỉ đạt 11.76% — **thấp hơn** cả 8 cơ uni-articular
(14.26%). Tập con duy nhất vượt 15% dưới giao thức sạch là **Bicep L+R: 15.84%**
(hơn naive 16.83%).

## 3. Tiêu chí "3 cơ sạch" KHÔNG độc lập với FCF — không dùng làm mẫu số chính

Xếp hạng 12 cơ theo `MNF_spearman_rho` trung vị trong `dataset/quality_metrics_v2.csv`:

```
 1. L DELTOID ANTERIOR   -0.840   <-- CLEAN3
 2. R DELTOID MEDIUS     -0.724   <-- CLEAN3
 3. L BICEPS BRACHII     -0.640   <-- CLEAN3
 4. R DELTOID POSTERIOR  -0.603
 ...
```

CLEAN3 **chính xác là top-3 của 12 cơ** theo tiêu chí này. Nhưng
`MNF_spearman_rho` là tương quan của MNF với THỜI GIAN trong trial, và
FCF = rep_idx/N_total là hàm đơn điệu của thời gian trong trial. Xếp hạng cơ
theo |rho(MNF, time)| do đó gần như xếp hạng cơ theo mức độ MNF dự đoán được
FCF. Chọn top-3 rồi báo GO trên chính tập đó là **chọn tập con theo biến mục
tiêu**, và LOSO không bắt được dạng rò rỉ này vì LOSO giữ lại *subject*, còn
việc chọn cơ đã dùng dữ liệu của cả 13 subject.

Hệ quả: **không dùng 3 cơ sạch làm mẫu số báo cáo chính.** Nó chỉ được phát biểu
như một phân tích hậu nghiệm, kèm câu nói rõ tiêu chí chọn phụ thuộc outcome.

Ghi chú giảm nhẹ: 8 cơ uni-articular cho GO *cao hơn* 3 cơ sạch ở cả hai giao
thức, nên phần thổi phồng do chọn lọc ở đây không lớn — tiêu chí rho thậm chí
không tối đa hoá GO. Nhưng vấn đề là nguyên tắc, không phải độ lớn.

Thêm một lý do độc lập với thống kê: CLEAN3 gồm **một** cơ biceps và **hai** cơ
deltoid, mà deltoid chỉ là cơ giữ ổn định trong bicep curl, không phải prime
mover. Nên CLEAN3 vừa không sạch về mặt lựa chọn, vừa không khớp với ứng dụng
đích.

## 4. Khuyến nghị mẫu số cho bài

Báo **hai** con số, không một:

- **Số chính (toàn tập, không chọn lọc): GO 10.11%** trên 12 cơ, giao thức 2.
  Đây là con số không có bất kỳ bậc tự do chọn tập con nào. NO-GO so với 15%.
- **Số theo phạm vi ứng dụng: GO 15.84%** trên Bicep L+R, giao thức 2, hơn naive
  16.83%. Tiêu chí chọn tập con là *bài tập đích của thiết bị*, khai báo được
  trước và hoàn toàn độc lập với FCF. ĐẠT 15%.

Phát biểu đề xuất cho Methods/Results: "Ngưỡng Go/No-Go 15% đạt được khi phạm vi
được giới hạn đúng vào nhóm cơ của bài tập đích (biceps brachii hai bên,
GO = 15.8%); trên toàn bộ 12 nhóm cơ của dataset, cải thiện là 10.1%. Tập '3 cơ
sạch' dùng trong các báo cáo nội bộ trước đó được chọn theo độ dốc MNF theo thời
gian, tức phụ thuộc biến mục tiêu, nên không được dùng làm mẫu số chính."

## 5. naive = 28.87% là hằng số toán học, không phải đặc tính dữ liệu

Dưới giao thức 1, naive RMSE bằng **28.87% cho cả 5 tập con**, và
100/√12 = 28.8675. Lý do: FCF = rep_idx/N_total nên với mọi trial, FCF chạy đều
từ 1/N đến 1 — phân phối FCF xấp xỉ Uniform(0,1] bất kể cơ nào, và std của
Uniform(0,1) đúng bằng 1/√12. Đo trực tiếp: std(FCF) = 28.87% trên cả ba tập con
thử.

Hai hệ quả cần ghi vào bài:
- RMSE 28.87% là **sàn lý thuyết của việc không biết gì**, không phải một baseline
  thực nghiệm. F0 = 27–28% nghĩa là đặc trưng sEMG thô gần như không mang thông
  tin nào vượt trên việc biết định nghĩa của FCF.
- Vì naive gần như bằng nhau giữa các tập con, **GO và "hơn naive" là hai đại
  lượng duy nhất so sánh được xuyên tập con**; RMSE tuyệt đối thì không. Đây là
  bổ sung cho quy ước 2.

## 6. Họ H-RATIO-P2 — khai báo trước, kết quả INCONCLUSIVE cả ba

Trên 3 cơ sạch, giao thức 2 (n = 1858, 13 fold), Holm trong họ m = 3:

| kiểm định | delta | p | alpha Holm | trạng thái |
|---|---|---|---|---|
| F1_RATIO vs F1_FULL | +1.21pp | 0.0574 | 0.0167 | INCONCLUSIVE |
| F0 vs F1_RATIO | +1.87pp | 0.1677 | 0.025 | INCONCLUSIVE |
| F1_ZSCORE vs F1_RATIO | +0.24pp | 0.6355 | 0.05 | INCONCLUSIVE |

RMSE: F0 26.20 / F1_ZSCORE 24.57 / F1_RATIO 24.33 / F1_DIFF 27.14 / F1_FULL 23.12.

**Luận điểm mục 5.1 của handoff v6 (ratio là biến thể neo sạch nhất, đủ thành một
dòng đóng góp riêng) KHÔNG được xác nhận.** Ratio hơn z-score +0.24pp với
p = 0.64 — không có bằng chứng nào. Theo quy ước phát biểu, cũng không được nói
hai biến thể bằng nhau; đúng là "chưa đủ bằng chứng".

Nguyên nhân gần như chắc chắn là **công suất**, không phải hiệu ứng bằng 0: cùng
phép so F1_ZSCORE vs F1_FULL cho p = 0.0002 trên 12 cơ (n = 10318) nhưng
p = 0.057 trên 3 cơ sạch (n = 1858). Tôi đã khai báo tập chính là 3 cơ sạch
TRƯỚC khi chạy và giữ nguyên, nên không được đổi sang tập có công suất cao hơn
sau khi thấy kết quả. Việc cần làm là một họ MỚI khai báo trên 12 cơ.

Xu hướng mô tả (không kiểm định, chỉ để thiết kế thí nghiệm sau): khoảng cách
ratio − z-score nới ra khi tập con nhỏ lại — toàn bộ 12 cơ −0.24pp, 3 cơ sạch
+0.90pp, L biceps +5.23pp (tính theo điểm GO). Phù hợp với cơ chế "σ từ 3 rep là
ước lượng nhiễu, ratio chỉ cần μ", nhưng chưa kiểm.

## 7. Kết quả âm cần giữ: F1_DIFF tệ hơn F0

F1_DIFF cho GO **âm ở 8 trong 10 ô** (tập con × giao thức), tệ nhất −4.25% trên
L biceps P2. Neo kiểu hiệu số đứng một mình kém hơn cả đặc trưng thô. Chỉ có giá
trị khi đi cùng z-score và ratio trong F1_FULL.

## 8. Cặp thật-vs-control (quy ước 5), 3 cơ sạch P2

| cấu hình | lợi THẬT | lợi CONTROL |
|---|---|---|
| F1_ZSCORE | +1.63pp | −0.22pp |
| F1_RATIO | +1.87pp | −0.15pp |
| F1_FULL | +3.08pp | −0.06pp |

Control âm ở cả ba — không có dấu hiệu rò rỉ vị trí rep trên tập con này.

---

## CẬP NHẬT 2026-09-13 — Cặp headline phải cùng một pipeline

Khuyến nghị ở mục 4 đặt GO 10.11% (F1_FULL, v2, 12 cơ) cạnh GO 15.84%
(F1_FULL, v2, Bicep L+R). Sau đó số chính đã chuyển sang G12 trên v2b
(DECISION_NOTES_grouped_mrmr.md, DECISION_NOTES_threshold_baseline.md), nên
15.84% không còn đặt cạnh số chính được nữa: khác bộ đặc trưng và khác phiên bản
dữ liệu.

**Cặp headline thay thế** (G12, v2b, giao thức 2), chi tiết trong
DECISION_NOTES_g12_bicep.md:

| vai trò | tập | RMSE | GO | hơn naive |
|---|---|---|---|---|
| chính | 12 cơ | 24.33 | 10.30% | 12.34% |
| phạm vi ứng dụng | Bicep L+R | 24.09 | 14.56% [CI 4.6, 25.6] | 13.79% |

- 15.84% rút khỏi headline. Lịch sử ở các mục trên giữ nguyên.
- Trên Bicep, F0 (28.19%) còn kém cả naive (27.94%). Vì vậy GO trên tập con nhỏ
  phải báo kèm "hơn naive".

---

## CẬP NHẬT 2026-09-13 (2) — Lợi thế của Bicep phần lớn do mẫu số, và đề xuất đổi mẫu số của ngưỡng

### Lợi thế của tập Bicep đặt cạnh hai cách đo

Cùng pipeline: G12, v2b, giao thức 2, chọn trên Bicep.

| tập | RMSE | F0 | naive | GO (mẫu số F0) | hơn naive |
|---|---|---|---|---|---|
| 12 cơ | 24.33 | 27.13 | 27.76 | 10.30% | 12.34% |
| Bicep L+R | 24.09 | 28.19 | 27.94 | 14.56% | 13.79% |
| chênh lệch | | | | **+4.26pp** | **+1.45pp** |

- Theo GO, thu hẹp về bài tập đích trông như cải thiện lớn và gần chạm ngưỡng.
  Theo "hơn naive", cải thiện chỉ khiêm tốn.
- Khoảng ba phần tư chênh lệch GO đến từ việc F0 trên Bicep tệ đi (28.19 so với
  27.13; ở đây F0 còn kém cả naive), không phải từ việc mô hình tốt lên.
- **Hệ quả:** câu chuyện "giới hạn vào bài tập đích thì đạt ngưỡng" gần như
  không còn. Con số trung thực là **13.79% so với 12.34%**, và cả hai đều dưới 15%.
- Đây là vấn đề mẫu số lần thứ bảy. Lần này lỗi không nằm ở việc trộn pipeline,
  mà ở chỗ **định nghĩa GO tự nó không ổn định trên tập nhỏ**.

### Bằng chứng mẫu số F0 không ổn định

- F0 là random forest trên 54 cột thô. Trên Bicep, mỗi fold chỉ có khoảng 22
  trial train, nên nó overfit và dao động.
- Giữa v2 và v2b, hai bản gần như trùng nhau (chỉ 9 cột ngưỡng khác, Pearson
  0.87–0.998), F0 trên Bicep vẫn nhích từ 27.61 lên 28.19. Chỉ riêng việc đó đã
  đẩy GO của F1_FULL từ 15.84% lên 17.65%, trong khi RMSE của F1_FULL gần như
  không đổi (23.24 → 23.22).
- Naive không phụ thuộc đặc trưng hay mô hình. Dưới giao thức 1, naive là hằng
  số toán học 100/√12. Dưới giao thức 2, naive dao động nhẹ theo tập hàng (27.76
  trên 12 cơ, 27.94 trên Bicep) vì việc bỏ 3 rep đầu phụ thuộc N_total, nhưng
  vẫn độc lập với đặc trưng và mô hình.

### Đề xuất cho câu hỏi 1, mục 12 (khoá trong decision note, có ngày tháng — nhóm không có người duyệt ngoài)

**Giữ ngưỡng 15%, đổi mẫu số từ F0 sang naive, và trình bày cả hai con số trong bài.**

- Ngưỡng neo vào naive đo đúng thứ cần đo: mô hình học được bao nhiêu so với
  không biết gì.
- Ngưỡng neo vào F0 đo "đặc trưng neo hơn đặc trưng thô bao nhiêu", và con số
  đó trôi theo độ ổn định của một baseline không ai quan tâm.
- Đây là đề xuất có bằng chứng số (mục trên), không phải xin hạ chuẩn. Theo
  cả hai mẫu số, số chính hiện tại đều dưới 15%.
- Cho đến khi quyết định được khoá trong decision note (DECISION_NOTES_go_criterion_scope.md), mọi bảng báo cả GO lẫn "hơn naive". Không script nào
  được chọn một trong hai sau khi thấy kết quả.

Con số headline phạm vi ứng dụng sẽ được thay bằng biến thể "chọn trên 12 cơ,
chấm điểm trên Bicep" (`g12_bicep_sel12_v2b.py`). Việc thay thế đã được khai
báo trước khi chạy.

---

## CẬP NHẬT 2026-09-13 (3) — Headline phạm vi ứng dụng đã thay; hệ quả ở cập nhật (2) phải sửa

Biến thể đã khai báo trước là số thay thế ("chọn nhóm trên 12 cơ, chấm điểm trên
Bicep") cho kết quả sau. Chi tiết trong DECISION_NOTES_g12_bicep_sel12.md.

| vai trò | tập | RMSE | GO (mẫu số F0) | hơn naive |
|---|---|---|---|---|
| chính | 12 cơ | 24.33 | 10.30% | 12.34% |
| **phạm vi ứng dụng** | Bicep L+R | **22.35** | **20.71% [11.1, 30.9]** | **20.00% [10.4, 29.3]** |

- **Phân tích mẫu số ở cập nhật (2) vẫn đúng.** F0 không ổn định, và đề xuất đổi
  mẫu số sang naive vẫn giữ nguyên. Bằng chứng còn mạnh thêm: ở subject 2, F0 =
  34.04% trong khi F1_FULL = 14.80%.
- **Hệ quả "câu chuyện giới hạn vào bài tập đích gần như không còn" KHÔNG còn
  đúng.** Nó dựa trên biến thể chọn trên riêng Bicep, và biến thể đó thua biến
  thể chọn trên 12 cơ 1.73pp (H-SEL CONFIRMED, p = 0.040), chủ yếu do chọn hỏng ở
  5/13 fold. Theo con số không phụ thuộc đặc trưng, Bicep hơn naive 20.00%, so
  với 12.34% trên 12 cơ.
- **Không được viết "đạt ngưỡng" mà không kèm CI.** Điểm ước lượng vượt 15% ở cả
  hai mẫu số, nhưng CI của cả hai đều cắt qua 15%.
- **Cặp headline khác nhau ở tập huấn luyện mô hình** (12 cơ so với Bicep). Việc
  tách hiệu ứng "thu hẹp tập đánh giá" khỏi "chuyên biệt hoá mô hình" chưa làm.

---

## CẬP NHẬT 2026-09-13 (4) — Đề xuất đi thêm một bước: headline là RMSE tuyệt đối

Đổi mẫu số của ngưỡng sang naive vẫn giữ nguyên. Nhưng đề xuất đi thêm một
bước:

- **Số headline trong bài là RMSE tuyệt đối kèm CI**, đặt cạnh [C1] (20.8 ± 4.3,
  subject-specific) và [C2] (số liệu cần điền từ tài liệu gốc).
- **GO và "hơn naive" là số phụ trợ** trong bảng ablation.
- **Ngưỡng 15% là tiêu chí Go/No-Go nội bộ của nhóm.** Reviewer sẽ so 22.35% LOSO
  của nhóm với 20.8% subject-specific của [C1]. Đó là so sánh nhóm thắng được về
  mặt kể chuyện: LOSO khó hơn subject-specific, đúng như phương án dự phòng trong
  kế hoạch. Và so sánh này không phụ thuộc vào việc chọn mẫu số nào.
- Đóng khung toàn bộ tranh luận quanh một ngưỡng nội bộ là tự đặt mình vào thế phải
  giải thích một con số không ai ngoài nhóm quan tâm.
- **Lưu ý khi so với [C1]:** khác dataset, khác giao thức đánh giá (subject-specific
  so với LOSO), và có thể khác định nghĩa nhãn. Câu so sánh phải nêu rõ ba điểm
  này, không đặt hai con số cạnh nhau như thể cùng một phép đo.

CI của RMSE tuyệt đối cho A (12 cơ), B và C (Bicep) được tính trong
`decompose_bicep_p2.py`.

---

## CẬP NHẬT 2026-09-13 (5) — Kết quả tách A/B/C thay cho cặp headline

Xem DECISION_NOTES_decompose_bicep.md. Trong không gian RMSE (CI cluster theo subject):

| dòng | cấu hình | RMSE [CI 95%] |
|---|---|---|
| A | huấn luyện 12 cơ, chấm 12 cơ | 24.33 [23.54, 25.11] |
| B | huấn luyện 12 cơ, chấm Bicep | 21.56 [19.63, 23.31] |
| C | huấn luyện Bicep, chấm Bicep | 22.35 [19.73, 25.05] |

- **B − A = −2.78 [−4.59, −1.17]:** hàng Bicep dễ hơn. Đây là phát biểu về dữ liệu.
- **C − B = +0.80 [−0.34, +2.05]:** huấn luyện riêng không giúp thêm ở cỡ dữ liệu
  này. Không được viết "không giúp" theo nghĩa tuyệt đối.
- **C − A = −1.98 [−4.34, +0.35]:** CI cắt qua 0.

**Đề xuất cho bài, bổ sung cập nhật (4):**
- Dòng RMSE tuyệt đối đặt cạnh [C1] là **A = 24.33% [23.54, 25.11]** (LOSO, 12 cơ).
- **Bảng A/B/C** là kết quả phạm vi ứng dụng, thay cho một con số riêng.
- Nếu nhóm vẫn muốn một con số phạm vi ứng dụng, chọn giữa B và C phải dựa trên thiết
  kế firmware (một mô hình chung hay mô hình theo bài tập), không dựa trên RMSE, và
  phải ghi rõ quyết định được đưa ra sau khi đã thấy bảng.
- GO và "hơn naive" chưa quy đổi cho B. F0 của B chưa có, và F0 = 28.19 là F0 huấn
  luyện trên Bicep, không dùng được cho B.
