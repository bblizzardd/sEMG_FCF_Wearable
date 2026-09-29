# DECISION NOTE — Con số phạm vi ứng dụng: G12 trên v2b, Bicep L+R

Ngày: 2026-09-13 · Script: `preprocessing/g12_bicep_v2b.py` · Nhánh: `tri`
Artifact: `data/results/g12_bicep_v2b.csv`, `g12_bicep_v2b_folds.csv` (file mới).

---

## 1. Vấn đề

Hai con số headline đang đến từ hai pipeline khác nhau:

| vai trò | cấu hình | dữ liệu | GO |
|---|---|---|---|
| số chính | G12 (36 cột), 12 cơ | v2b | 10.30% |
| số phạm vi ứng dụng (cũ) | F1_FULL (162 cột), Bicep L+R | v2 | 15.84% |

Đặt hai con số này cạnh nhau là lặp lại lỗi mẫu số, vì chúng khác nhau cả bộ
đặc trưng lẫn phiên bản dữ liệu. Con số so được với số chính, và cũng là con số
đúng vì thiết bị sẽ nạp G12 chứ không nạp 162 cột, là **G12 trên v2b giới hạn
Bicep L+R**.

## 2. Thiết kế (khai báo trong docstring trước khi chạy)

- **Tập con:** Bicep L+R, chọn a priori theo bài tập đích.
- **Dữ liệu:** v2b, giao thức 2. n = 2275 rep, 24 trial, 13 fold. Subject 6 và
  11 chỉ có một bên tay.
- **Chọn nhóm:** mRMR theo nhóm, in-fold, k = 12, chỉ trên các trial Bicep của
  subject train.
- **Headline:** GO = (F0 − G12)/F0, trên cùng tập hàng. Đạt nếu ≥ 15%.
- **Không đổi cấu hình sau khi thấy kết quả.** Hàng F1_FULL chỉ là cầu nối với
  con số cũ, không phải ứng viên headline.

## 3. Kết quả

| cấu hình | #cột | RMSE | GO | hơn naive | lợi thật / control |
|---|---|---|---|---|---|
| naive | 0 | 27.94 | — | 0 | — |
| F0 | 54 | 28.19 | 0 | **−0.90** | 0 / 0 |
| F1_FULL (cầu nối, không headline) | 162 | 23.22 | 17.65 | 16.92 | +4.98 / — |
| **G12** | 36 | **24.09** | **14.56** [CI 4.59, 25.60] | **13.79** | **+4.10 / −0.02** |

CI bootstrap 95% của GO được tính bằng lấy mẫu lại 13 fold, 10 000 lần.

**Headline phạm vi ứng dụng: GO = 14.56%. Theo điểm ước lượng là CHƯA ĐẠT 15%,
và CI [4.59, 25.60] cắt qua ngưỡng.**

## 4. Đọc kết quả

1. **Cặp headline mới, cùng một pipeline (G12, v2b, giao thức 2):**
   - Chính, 12 cơ: RMSE 24.33%, GO 10.30%, hơn naive 12.34%.
   - Phạm vi ứng dụng, Bicep L+R: RMSE 24.09%, GO 14.56%, hơn naive 13.79%.

   Con số 15.84% (F1_FULL, v2) **rút khỏi headline**. Nó vẫn đúng cho cấu hình
   và dữ liệu của nó, nhưng không đặt cạnh số chính được nữa.

2. **Trên Bicep, mẫu số GO kém hơn cả naive.** F0 = 28.19% so với naive 27.94%.
   Khi F0 tệ hơn đoán trung bình, GO tính theo F0 thổi phồng cảm giác cải thiện.
   Bằng chứng trực tiếp: F1_FULL gần như không đổi giữa v2 và v2b (23.24 →
   23.22), nhưng GO của nó nhảy từ 15.84% lên 17.65% chỉ vì F0 nhích từ 27.61
   lên 28.19. Mẫu số F0 trên 13 subject, 24 trial dao động cỡ 0.6pp giữa hai
   phiên bản gần như trùng nhau. **Trên tập con nhỏ, "hơn naive" là con số bền
   hơn**, vì naive không phụ thuộc đặc trưng. Khuyến nghị báo cả hai.

3. **Không kết luận được Go/No-Go trên tập con này.** CI của GO rộng hơn 20pp và
   cắt qua 15%. Với 13 subject, dữ liệu không đủ để phân biệt 14.56% với 15%.
   Ghi điều này vào decision note về phạm vi tiêu chí (DECISION_NOTES_go_criterion_scope.md), khoá có ngày tháng.

4. **Giá rút gọn trên Bicep là +0.87pp** (G12 24.09 so với F1_FULL 23.22). Trên
   12 cơ con số này gần 0 (+0.02). Đây là mô tả, chưa có CI. Nguyên nhân khả dĩ:
   phép chọn chỉ có khoảng 22 trial train, nên nhiễu hơn. Ủng hộ điều này: chỉ 5
   nhóm có mặt ở cả 13 fold (`MDF_max, MNF_max, RMS_mean, ZC_max, ZC_mean`),
   so với 8 nhóm trên 12 cơ. Danh sách này không kèm con số hiệu năng.

5. **Control sạch:** +4.10pp so với −0.02pp.

## 5. Đề xuất (chưa chạy, phải khai báo trước)

Thiết bị chỉ nạp **một** bộ G12, bất kể đang đo cơ nào. Vì vậy thiết kế sát với
triển khai hơn là: chọn nhóm in-fold trên **toàn bộ 12 cơ** của các subject
train, rồi chấm điểm trên **Bicep** của subject test. Làm vậy vẫn không rò rỉ
(test subject không tham gia chọn), phép chọn có gấp khoảng 6 lần dữ liệu, và
bộ nhóm trùng với bộ nạp firmware. Nếu chạy, cần khai báo trước:
- đây là con số thay thế hay bổ sung cho 14.56%;
- không được chọn giữa hai con số sau khi thấy kết quả.

## 6. Câu đề xuất cho Methods

> For the target exercise, the same in-fold grouped-mRMR pipeline (twelve base
> quantities, version with baseline-derived thresholds, baseline repetitions
> excluded from scoring) was evaluated on the left and right biceps brachii
> only (2,275 repetitions, 13 subjects). RMSE was 24.09% versus 27.94% for the
> fold-wise mean predictor (13.8% improvement) and 28.19% for raw features
> (14.6%, 95% bootstrap CI 4.6–25.6%).

---

## CẬP NHẬT 2026-09-13 — Con số ở note này đã bị thay

Con số phạm vi ứng dụng ở note này (chọn nhóm trên riêng Bicep: GO 14.56%, hơn
naive 13.79%) nay chỉ còn là **phân tích độ nhạy**. Headline phạm vi ứng dụng là
biến thể chọn trên 12 cơ, chấm điểm trên Bicep: RMSE 22.35%, GO 20.71%, hơn naive
20.00%. Việc thay thế đã được khai báo trước khi chạy. Chi tiết trong
DECISION_NOTES_g12_bicep_sel12.md.

Đề xuất ở mục 5 của note này đã được chạy. Giá rút gọn +0.87pp ở mục 4.4 chủ
yếu là nhiễu chọn lọc: nó đổi dấu thành −0.86pp khi chọn trên 12 cơ.
