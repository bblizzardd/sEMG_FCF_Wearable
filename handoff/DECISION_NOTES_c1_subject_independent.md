# DECISION NOTE — Bốn đại lượng của [C1] khi đánh giá subject-independent: về sàn

**Ngày viết: 2026-09-13.** Nhánh `tri`. Nguồn số liệu: `month4_literal_p2.py`
(DECISION_NOTES_go_criterion_scope.md mục 9.1). Note này không có phép chạy mới. Nó đặt
một kết quả đã có vào đúng vai trò.

---

## 1. Kết quả

Zenodo, giao thức 2, 12 cơ, 10 318 hàng, LOSO 13 fold, RF(200, depth 10):

| cấu hình | RMSE | hơn naive [CI 95% cluster] | control |
|---|---|---|---|
| naive | 27.76 | 0 | 27.76 |
| **F0_12**: MNF, MDF, TP, RMS × max/min/mean, thô | **27.72** | **0.13 [−2.01, +2.52]** | 27.81 |
| F1_12: cùng 12 cột, neo z-score trên 3 rep đầu | 26.90 | 3.09 [+1.64, +4.50] | 27.85 |
| G12 (tham chiếu, 54 đại lượng, chọn nhóm in-fold) | 24.33 | 12.34 | — |

**Bộ đặc trưng của [C1], chạy subject-independent, không phân biệt được với việc không
biết gì.** Neo trên chính bộ đó chỉ đưa lên 3.09% hơn naive.

## 2. Vai trò

Đây không phải một baseline thất bại. Nó là **bằng chứng định lượng cho khe hở khoa học
của bài báo**:
- [C1] đạt RMSE 20.8–26.9% với mô hình huấn luyện riêng cho từng người.
- Chính [C1] viết lý do: *"We developed subject-specific ML models rather than a single
  model across all participants because inter-subject variability in EMG features and
  fatigue progression patterns is high"* (mục III-E 2).
- Trên dữ liệu công khai, khi bỏ điều kiện subject-specific, bốn đại lượng đó về bằng sàn.

Vì vậy subject-independent là **đóng góp**, không phải một lựa chọn đánh giá khắt khe hơn.

## 3. Phát biểu chính xác: điều gì được nói, điều gì chưa

Đã đọc Methods của [C1] (bản HTML arXiv:2602.15684v1, trích văn bản trực tiếp ngày
2026-09-13). Có ba khác biệt pipeline làm hẹp phát biểu:

| | [C1] | F0_12 / F1_12 của nhóm |
|---|---|---|
| biểu diễn đầu vào | *"percent relative change in EMG features with respect to the first cycle"*, sau khi chuẩn hoá biên độ theo MVC | F0_12: thô, không MVC. F1_12: z-score so với 3 rep đầu |
| dữ liệu | cobot lateral 0.1 Hz, 2 cơ (LD, PD), 10 người, *"an average of 23 cycles per trial"* | Zenodo, 12 cơ/động tác, 13 người, N_total trung vị ≈ 55 |
| đánh giá | subject-specific, LOTO 6 fold trong từng người | LOSO 13 fold, giao thức 2 |

**Được nói:**
> Trên một dataset công khai, bốn đại lượng mà [C1] sử dụng, dù để thô hay neo theo các
> rep đầu, nằm ở hoặc sát sàn của bộ đoán trung bình khi đánh giá subject-independent.

**Chưa được nói:**
> "Pipeline của [C1] sụp về sàn khi bỏ huấn luyện riêng từng người."

Lý do chưa được nói:
- Nhóm chưa chạy pipeline của [C1]: không có MVC, không có neo theo chu kỳ đầu.
- Hai bên dùng dataset khác nhau.
- Hiệu "subject-specific → LOSO" chưa được đo trên cùng dữ liệu.

**Bằng chứng còn thiếu để phát biểu mạnh hơn:**
- Cùng F0_12 và F1_12, cùng Zenodo, đo LOTO subject-specific so với LOSO, dưới giao thức 2.
- Hàm `run_subject_specific_LOTO` đã có từ WP1, nhưng chưa có kết quả giao thức 2.
- Nếu chạy, phải khai trước dự đoán cho cả hai phần của hiệu, và phạm vi cấp phép. **Chưa
  chạy.**

**Ràng buộc từ phép so bộ đếm** (DECISION_NOTES_count_baseline.md): câu chuyện khe hở cũng
phải qua được bộ đếm rep. Với N ≈ 23 ± 7 chu kỳ trong từng người, một bộ đếm subject-specific
nhiều khả năng rất mạnh. Trong các đoạn Methods đã đọc, không thấy [C1] báo baseline đếm
chu kỳ.

## 4. Dòng cho Bảng I: quy đổi [C1] sang "hơn naive"

Giả định:
- [C1] chấm mọi chu kỳ. Văn bản không nêu việc loại chu kỳ nào; đã tìm các từ "excluded",
  "discard", "removed" và không có kết quả.
- Mọi trial dài N = 23.

Khi đó naive trong một set bằng √((N² − 1)/12)/N = **28.84%** (bảng 9.3 của note tiêu chí:
dưới phương án chấm mọi rep, naive gần như không phụ thuộc N).

| mô hình [C1] (subject-specific, LOTO) | RMSE | hơn naive ≈ |
|---|---|---|
| CNN | 20.8 ± 4.3 | **27.9%** |
| RF | 23.3 ± 3.8 | **19.2%** |
| XGBoost | 24.8 ± 4.5 | **14.0%** |
| LR | 26.9 ± 6.1 | **6.7%** |
| *nhóm, G12 (chỉ sEMG), subject-independent (LOSO), giao thức 2, Zenodo* | *24.33* | ***12.34%*** |
| *nhóm, bộ đếm (k), cùng điều kiện* | *21.34* | *23.14%* |
| *nhóm, bộ đếm (k, cơ), cùng điều kiện* | *19.41* | ***30.10%*** |
| *nhóm, G12 + k, cùng điều kiện* | *20.85* | *24.88%* |

Chú thích bắt buộc đi kèm bảng:
1. Subject-specific so với subject-independent.
2. Khác dataset và khác tác vụ.
3. Naive của [C1] là giá trị suy ra theo giả định trên, không phải số họ báo.
4. **Chiều của sai lệch:** đặc trưng của [C1] là thay đổi tương đối so với chu kỳ 1, nên
   ở chu kỳ 1 mọi đặc trưng bằng 0 theo cấu tạo. Đó cùng loại kênh "nhận ra rep sớm" mà
   giao thức 2 của nhóm loại bỏ. Nếu [C1] chấm cả chu kỳ 1 thì con số hơn naive của họ
   chứa kênh đó, còn con số của nhóm thì không. Kênh này chỉ chiếm khoảng 1/23 số hàng,
   nên ảnh hưởng nhiều khả năng nhỏ. Chưa lượng hoá.
5. **Cột bộ đếm** (quy tắc báo ba cột): đã điền (DECISION_NOTES_count_baseline.md).
   [C1] không báo bộ đếm. Trên Zenodo, bộ đếm (k, cơ) hơn G12 4.93pp [3.26, 6.54]
   (H1 REVERSED), và sEMG thật không phân biệt được với sEMG xáo khi đã có k (H3
   INCONCLUSIVE). Bảng I phải có ba dòng của nhóm; không được in riêng dòng G12.

## 4b. Cập nhật vai trò sau phép so bộ đếm (2026-09-13)

Kết quả F0_12 ≈ naive vẫn đúng, và vẫn là bằng chứng rằng bốn đại lượng của [C1] không
mang được thông tin subject-independent trên Zenodo. Nhưng phép so bộ đếm thu hẹp điều nó
chống đỡ được:
- **Được nói:** đặc trưng sEMG kinh điển, đánh giá subject-independent, về sàn naive.
- **Không còn nói được trên Zenodo:** "subject-independent sEMG là đóng góp về độ chính
  xác FCF". Một bộ đếm subject-independent hơn mọi cấu hình sEMG của nhóm.
- Đóng góp subject-independent phải được phát biểu qua RIR và A10 trên WP4, theo quy tắc
  đọc đã khai ở DECISION_NOTES_count_baseline.md mục 6.

## 5. Nhật ký

- **2026-09-13:** tạo note theo review. Review xếp F0_12 ≈ naive là kết quả mạnh nhất
  nhóm đang có. Mục 3 thu hẹp phát biểu sau khi đọc Methods của [C1]: [C1] dùng thay đổi
  tương đối so với chu kỳ đầu cộng MVC, không dùng đặc trưng thô.
- **2026-09-13, sau phép so bộ đếm:** điền ba dòng của nhóm vào Bảng I; thêm mục 4b.

## 4c. Bổ sung sau phép bỏ dải N_total (2026-09-14)

`DECISION_NOTES_slice_probe.md` mục 8.5–8.7 thêm một điều nói được, và nó là điều duy nhất
trên Zenodo mà sEMG subject-independent thắng bộ đếm:

> Khi phân bố độ dài set giữa train và test dịch chuyển, một bảng tra theo số rep và cơ
> tụt xuống **dưới** mức đoán trung bình (−10.62% so với naive), trong khi mô hình sEMG
> giữ được phần lớn lợi thế (+9.36% so với naive, từ +12.34%).

Đây là phát biểu về **độ bền**, không phải về độ chính xác FCF, nên mục 4b không đổi.
Với [C1], điểm liên quan: các trial của họ dài 23 ± 7 chu kỳ và mô hình huấn luyện riêng
từng người, tức là phân bố N_total trong train và test của họ gần như trùng nhau — chính
là điều kiện bộ đếm mạnh nhất, và là điều kiện họ không báo bộ đếm.
