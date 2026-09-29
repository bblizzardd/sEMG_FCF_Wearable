# DECISION NOTE — Rút gọn đặc trưng bằng mRMR theo nhóm đại lượng nền

Ngày: 2026-09-13 · Script: `preprocessing/grouped_mrmr_p2.py` · Nhánh: `tri`
Artifact: `data/results/grouped_mrmr_p2.csv`, `_folds.csv`, `_stability.csv`,
`_family.csv`, `_cost_ci.csv` (file mới, không ghi đè artifact nào).

Việc 1 của mục 11, handoff v6.

---

## 1. Bối cảnh

Dưới giao thức 2 trên 12 cơ, lõi 12 cột `_N1` chọn trong fold (top-k theo
|trung vị Spearman per-trial|) cho RMSE 26.48%, so với F1_FULL 162 cột là
24.39%. Giá rút gọn +2.09pp, chỉ giữ được 38% ưu thế của F1_FULL so với naive.

Handoff v6 mục 5.2 chỉ ra hai hạn chế. Thứ nhất, phép chọn đó chỉ quét các cột
`_N1`. Thứ hai, nó đếm chi phí theo cột, trong khi trên ESP32 các biến thể
`_N1`, `_ratio`, `_diff` gần như miễn phí khi đã có đại lượng nền.

## 2. Thiết kế (khai báo trong docstring trước khi chạy)

- **Dữ liệu:** `per_cycle_features_v2.csv` sau `filter_outlier_trials`, 12 cơ,
  giao thức 2. Còn 10 318 rep, naive 27.76%.
- **Nhóm:** 54 đại lượng nền. Chọn một nhóm là lấy cả `_N1`, `_ratio` và `_diff`.
- **Độ liên quan** của một nhóm là max qua ba biến thể của |trung vị Spearman
  per-trial|, chỉ tính trên các trial của subject train. Đã kiểm khớp tuyệt
  đối với `rank_by_per_trial_rho` (sai lệch 0).
- **Độ dư thừa** là trung bình |Pearson| của ba cặp biến thể cùng loại.
- **Chọn tham lam** theo điểm liên quan − dư thừa. Thứ tự lồng nhau, nên k nhỏ
  là tiền tố của k lớn.
- **Lưới k:** {6, 8, 12, 16, 20}.
- **Mô hình:** RF 200 cây, max_depth 10, LOSO 13 fold.
- **Tái lập tham chiếu:** CORE12_N1 chạy lại ra đúng 26.48%.

## 3. Kết quả

| cấu hình | #nền | #cột | #tín hiệu* | RMSE | GO vs F0 | hơn naive | giá vs FULL [CI 95%] | giữ % ưu thế | lợi thật / control |
|---|---|---|---|---|---|---|---|---|---|
| naive | 0 | 0 | 0 | 27.76 | — | — | — | 0 | — |
| F0 | 54 | 54 | 18 | 27.14 | 0.00 | 2.25 | +2.74 | 18.5 | 0 / 0 |
| F1_FULL | 54 | 162 | 18 | 24.39 | 10.11 | 12.13 | 0 | 100 | +2.74 / −0.04 |
| CORE12_N1 | 12 | 12 | — | 26.48 | 2.42 | 4.62 | +2.09 [+1.63, +2.55] | 38.0 | +0.66 / — |
| G6 | 6 | 18 | 4.4 | 24.92 | 8.17 | 10.24 | +0.53 [+0.27, +0.82] | 84.4 | +2.22 / — |
| G8 | 8 | 24 | 4.6 | 24.71 | 8.93 | 10.98 | +0.32 [+0.13, +0.51] | 90.5 | +2.42 / — |
| **G12** | 12 | 36 | 6.1 | **24.41** | 10.03 | 12.06 | **+0.02 [−0.14, +0.19]** | 99.4 | +2.72 / −0.03 |
| G16 | 16 | 48 | 7.5 | 24.33 | 10.32 | 12.34 | −0.06 [−0.25, +0.15] | 101.7 | +2.80 / — |
| G20 | 20 | 60 | 9.9 | 24.35 | 10.28 | 12.30 | −0.05 [−0.20, +0.12] | 101.4 | +2.79 / −0.05 |

\* Số đại lượng tín hiệu phân biệt, trung bình qua fold. Ví dụ `ZC_mean` và
`ZC_max` cùng tính từ ZC trên ba phần ba của rep, nên chỉ tính là một.

### Họ H-GMRMR (Holm step-down, m = 4)

| giả thuyết | delta | p | α Holm | trạng thái |
|---|---|---|---|---|
| H1 CORE12_N1 vs G12 (nhóm hơn cột lẻ) | +2.07pp | 0.0002 | 0.0125 | **CONFIRMED** |
| H2 CORE12_N1 vs G20 | +2.13pp | 0.0002 | 0.0167 | **CONFIRMED** |
| H4 G20 vs F1_FULL (rút gọn còn giá) | −0.05pp | 0.6355 | dừng | INCONCLUSIVE |
| H3 G12 vs F1_FULL (rút gọn còn giá) | +0.02pp | 0.9460 | dừng | INCONCLUSIVE |

## 4. Kết luận

1. **Chọn theo nhóm tốt hơn chọn theo cột, CONFIRMED trong họ.** Với cùng 12
   đại lượng nền, lấy đủ ba biến thể neo giảm RMSE 2.07pp (p = 0.0002).
2. **Không phát hiện được giá rút gọn từ 162 cột xuống 12 đại lượng nền.** Không
   được viết là "bằng nhau", vì Wilcoxon không kiểm tương đương. Cách phát
   biểu đúng là phát biểu ước lượng: giá của G12 là +0.02pp, CI 95% bootstrap
   theo fold [−0.14, +0.19]. Tức là trên dữ liệu này, mức mất nếu có thì dưới
   0.2pp, so với +2.09pp của lõi cột lẻ.
3. **Đường giá bão hoà ở k ≈ 12.** Từ 6 lên 8 nhóm giảm 0.21pp, từ 8 lên 12
   giảm 0.30pp, từ 12 lên 20 thì dao động trong nhiễu. Khuyến nghị chốt
   **G12** cho WP1 và WP3.
4. **Cặp thật-vs-control vẫn sạch.** G12 cho lợi +2.72pp trên dữ liệu thật so
   với −0.03pp trên control. Phép chọn in-fold trên dữ liệu xáo trộn không tạo
   ra lợi giả. Theo quy ước, −0.03pp là ước lượng cận trên của artefact.
5. **Trả lời câu hỏi 2 mục 12 (đếm theo nền hay theo cột):** kết quả ủng hộ đếm
   theo đại lượng nền. Bảng trên cho thấy số cột không phải đơn vị chi phí đúng.
6. **GO không thay đổi.** G12 cho GO 10.03%, vẫn chưa đạt 15% trên 12 cơ. Rút
   gọn ở đây giữ nguyên chất lượng, không làm tăng nó.

## 5. Tập đặc trưng ổn định cho firmware

Các nhóm có mặt trong G12 ở **cả 13 fold** gồm 8 nhóm, thuộc 5 đại lượng tín
hiệu:

- `SSC_mean`, `SSC_min`, `SSC_max`
- `ZC_mean`
- `MDF_min`, `MDF_mean`
- `MNF_mean`
- `FInsm5_max`

Thêm `FInsm5_min` (12/13 fold), `FInsm5_mean` (12/13) và `ZC_max` (11/13) thì
đủ 11 nhóm.

**Chi phí trên ESP32.** Mọi max/min/mean đều lấy trên ba phần ba của rep, nên
khi đã tính một đại lượng cho ba đoạn thì cả ba thống kê là miễn phí. MNF, MDF
và FInsm5 dùng chung một PSD cho mỗi đoạn, tức ba lần FFT mỗi rep. ZC và SSC
chỉ là phép đếm trong miền thời gian. Tổng lại: 3 FFT/rep, hai bộ đếm, và bộ
đệm ba rep baseline cho mỗi nhóm.

**Lưu ý triển khai.** Ngưỡng chống nhiễu của ZC và SSC hiện tính theo σ của
**cả trial** (`compute_trial_thresholds`). Trên thiết bị không có cả trial
trước, nên ngưỡng phải lấy từ các rep baseline. Đây là chênh lệch giữa
pipeline offline và firmware, cần kiểm lại trước WP3.

**Cảnh báo chọn lọc.** Danh sách "ổn định qua 13 fold" được đếm trên toàn bộ
fold, nên nếu chạy LOSO lại trên đúng danh sách cố định này thì đó là chọn toàn
cục. Con số báo cáo phải là RMSE in-fold của G12 (24.41%). Danh sách cố định chỉ
dùng cho firmware, và phải được đánh giá lại trên dữ liệu tự thu ở WP4.

## 6. Giới hạn

- **Độ liên quan per-trial không thấy giá trị xuyên-subject của phép neo.**
  Trong một trial, z-score và ratio là biến đổi đơn điệu, nên có cùng rho với
  cột thô. Vì vậy phần lợi của nhóm chủ yếu đến từ việc đưa ratio/diff vào mô
  hình, chứ không phải từ thước đo chọn lọc. Đây là thiết kế cố ý, để phép so
  với CORE12 chỉ khác đúng một thứ.
- **Chưa tách được** phần lợi đến từ "biến thể" và phần đến từ "đổi tập đại
  lượng nền". Hai tập nền chồng lấn nhiều (ZC, SSC, MNF, MDF), còn G12 thêm
  FInsm5 và bớt LFHF. Muốn tách thì chạy thêm "12 nền của CORE12 × 3 biến thể"
  như một phân tích mô tả. Chưa làm.
- **FInsm5 được chọn ổn định**, trong khi handoff v6 câu hỏi 5 ghi FInsm5 yếu
  khi đứng một mình. Hai điều không mâu thuẫn: mRMR chọn nó vì ít dư thừa với
  ZC/SSC, không phải vì mạnh nhất.

## 7. Câu đề xuất cho Methods

> Feature reduction was performed inside each LOSO fold using a grouped mRMR
> criterion over 54 base quantities, where selecting a quantity retains all
> three baseline-anchored variants (z-score, ratio, first difference), since
> on-device cost scales with the number of base quantities rather than
> columns. Twelve base quantities (36 columns) reached an RMSE of 24.41%
> versus 24.39% for all 162 columns (paired difference +0.02 pp, 95% bootstrap
> CI −0.14 to +0.19 pp), whereas selecting 12 individual z-scored columns cost
> +2.09 pp (grouped vs. column-wise: −2.07 pp, Wilcoxon p = 0.0002,
> Holm-corrected within a pre-declared family of four tests).
