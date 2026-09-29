# Ghi chú quyết định: loại rolling slope khỏi thiết kế cuối

Trạng thái: đã chốt. Artifact của WP1 giữ nguyên, kết luận được cập nhật.

## Lịch sử quyết định (KHÔNG thay đổi)

WP1 chọn `slope7` dựa trên ablation A5 chạy trên bộ 12 đại lượng, với mức lợi
báo cáo khoảng **+0.72pp** so với cấu hình no-slope. `slope9` và `slope11` bị
loại vì chi phí đệm rep, không vì độ chính xác. File
`data/results/ablation_A5.csv` là artifact của WP1 và **được giữ đóng băng** —
không chạy lại, không ghi đè.

## Kết luận cập nhật (sau kiểm chứng trên v2)

Rolling slope được kiểm lại trên bộ v2 (54 đại lượng) bằng **control xáo trộn
trong trial**: tính slope trên chuỗi `MNF_mean_N1` đã bị xáo trộn thứ tự trong
từng trial. Xáo trộn phá huỷ xu hướng sinh lý nhưng giữ nguyên cấu trúc cửa sổ,
nên mức lợi còn lại của nhánh control chính là phần artefact.

Kết quả (lõi 11 feature ổn định, target FCF, LOSO 13 fold):

| cửa sổ | xử lý biên | lợi biểu kiến | lợi của control | lợi THẬT |
|---|---|---|---|---|
| 7 | `min_periods=2` | +1.00pp | +0.39pp | +0.61pp |
| 7 | `min_periods=window` | +1.72pp | +1.24pp | +0.48pp |
| 7 | bỏ w−1 rep đầu | +0.46pp | +0.09pp | **+0.37pp** |
| 11 | `min_periods=2` | +1.71pp | +0.85pp | +0.86pp |
| 11 | `min_periods=window` | +2.84pp | +2.50pp | +0.34pp |
| 11 | bỏ w−1 rep đầu | +0.47pp | +0.07pp | **+0.40pp** |

Ba điều được xác lập:

1. **Có một kênh rò rỉ `rep_idx` trong cách xử lý biên cửa sổ.** Với
   `min_periods=window`, w−1 rep đầu mỗi trial nhận slope đúng bằng 0 — một cờ
   "rep sớm" gần như hoàn hảo. Vì FCF = rep_idx / N_total, biết một rep là rep
   sớm đã gần như biết FCF của nó. Ở w=11 kênh này chiếm **88%** mức lợi biểu
   kiến (+2.50 trong +2.84pp).

2. **Mức lợi thật chỉ khoảng +0.4pp và KHÔNG tăng theo cửa sổ** (0.37pp ở w=7
   so với 0.40pp ở w=11). Toàn bộ đường cong "cửa sổ dài hơn thì tốt hơn" của
   A5-v2 là artefact. Con số +0.72pp của WP1 bị thổi phồng khoảng 2 lần so với
   mức thật ~0.37pp.

3. **Đánh đổi cho nhúng là lỗ rõ ràng.** Lợi 0.4pp nhưng phải đệm 7–11 rep
   trước dự đoán đầu tiên. Bỏ slope thì chỉ cần 3 rep baseline cho N1, tức có
   dự đoán ngay từ **rep thứ 4**.

## Hành động đã chốt

- **KHÔNG sửa `apply_rolling_slope`** trong `preprocessing/n1_features.py`.
  Sửa hàm sẽ làm toàn bộ kết quả v1 không tái lập được, mà lợi ích bằng không
  vì khuyến nghị là bỏ slope hẳn. Hàm được giữ nguyên để v1 tái lập đúng.
- **Các cấu hình `*_SLOPE` không dùng cho kết quả chính.** Cụ thể là
  `F1_ZSCORE_SLOPE` và `F1_FULL_SLOPE` trong `n1_features.build_all_feature_sets`.
  Chúng vẫn tồn tại để tái lập lịch sử, nhưng bảng kết quả chính dùng
  `F1_FULL` (không slope).
- **Không chạy lại A5-v1.** Artifact đóng băng; ghi chú này là bản cập nhật
  kết luận.

## Câu cho phần Methods

> Rolling slope của đặc trưng tần số trung bình được đánh giá như một đặc trưng
> xu hướng bổ trợ. Khi kiểm bằng control xáo trộn trong trial — tính slope trên
> chuỗi đặc trưng đã bị xáo trộn thứ tự, qua đó phá huỷ xu hướng sinh lý nhưng
> giữ nguyên cấu trúc cửa sổ — phần lớn mức lợi biểu kiến của slope được truy
> về cách xử lý biên cửa sổ, vốn mã hoá ngầm chỉ số rep và do đó mã hoá ngầm
> chính biến mục tiêu. Mức lợi còn lại sau khi trừ control là khoảng 0.4 điểm
> phần trăm và không tăng theo độ dài cửa sổ. Xét chi phí phải đệm 7–11 rep
> trước khi có dự đoán đầu tiên, rolling slope bị loại khỏi thiết kế cuối.

## Ảnh hưởng tới con số GO

Bảng GO được tính lại với cấu hình không chứa slope (xem
`data/results/go_table_clean.csv`):

| bộ | naive | F0 | có slope | GO | không slope | GO sạch |
|---|---|---|---|---|---|---|
| v1 (12 đại lượng) | 28.87% | 28.80% | 25.12% | 12.78% | 25.49% | **11.48%** |
| v2 (54 đại lượng) | 28.87% | 28.03% | 24.17% | 13.75% | 24.26% | **13.46%** |

Đáng chú ý: đóng góp của 42 đặc trưng mới trông **tốt hơn** khi bỏ slope —
+0.97pp nếu giữ slope (12.78% → 13.75%), nhưng **+1.98pp** với cấu hình sạch
(11.48% → 13.46%) — vì slope đang gánh một phần con số của v1.

## Hạn chế của phương pháp control

Phép trừ `lợi thật = lợi(dữ liệu thật) − lợi(control)` giả định phần artefact
**cộng tính** và bằng nhau ở hai nhánh. Đây là ước lượng tốt nhất hiện có nhưng
không phải phép đo chính xác, nên khi viết bài phải gọi phần trừ đi là **ước
lượng cận trên của phần artefact**, không phải giá trị đo được của nó.
