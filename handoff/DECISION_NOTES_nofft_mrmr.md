# DECISION NOTE — mRMR theo nhóm giới hạn đại lượng không cần FFT

Ngày: 2026-09-13 · Script: `preprocessing/nofft_mrmr_p2.py` · Nhánh: `tri`

- **Dữ liệu:** `per_cycle_features_v2b.csv` (bản chốt ở DECISION_NOTES_threshold_baseline.md).
- **Kết quả:** `data/results/nofft_mrmr_p2.csv`, `_folds.csv`, `_family.csv`, `_stability.csv` (file mới).

---

## 1. Bối cảnh

Trong G12 tự do, 8 nhóm có mặt ở cả 13 fold gồm:
- **4 nhóm cần FFT:** `MNF_mean`, `MDF_min`, `MDF_mean`, `FInsm5_max` (3 đại lượng tín hiệu);
- **4 nhóm miền thời gian:** `SSC_mean`, `SSC_min`, `SSC_max`, `ZC_mean`.

(Docstring của script và yêu cầu ban đầu ghi "5/8 cần FFT". Đếm đúng là 4/8.
Tính trung bình qua fold thì G12 tự do có 7.0/12 nhóm cần FFT.)

Handoff v6 mục 6 kết luận luận điểm N5 "bỏ FFT" đứng được, dựa trên phép so cùng
số chiều: **9 TD vs 9 FD tương đương** (p = 0.4143 / 0.1909). Phép so đó chỉ so
hai bộ định trước với nhau, nên không nói gì về bộ tối ưu khi được chọn tự do.

## 2. Thiết kế (khai báo trong docstring trước khi chạy)

- **Dữ liệu:** v2b, 12 cơ, giao thức 2, n = 10 318 rep, 13 fold.
- **Ứng viên TD:** {MAV, iEMG, WL, ZC, SSC, WAMP, DASDV, RMS} × {max, min, mean},
  tức 24 đại lượng nền. Mỗi đại lượng có 3 biến thể neo, tổng cộng 72 cột.
- **Tiêu chí, lưới k, mô hình:** giống hệt `grouped_mrmr_p2.py`; k ∈ {6, 8, 12, 16, 20}.
- **Mẫu số GO của nhánh TD là F0_TD** (24 cột TD thô), tức F0 của cùng bộ đặc trưng.
  Nhánh tự do dùng F0 (54 cột thô).
- **Họ H-NOFFT, m = 1:** delta = RMSE TD12 − RMSE G12 tự do, kỳ vọng DƯƠNG.
  Biên thực tiễn +0.30pp.
- **Assert trước khi in phán quyết:**
  - 10 318 hàng, 13 fold, cùng tập subject cho mọi cấu hình;
  - nhóm TD chỉ lấy từ 24 ứng viên;
  - G12 tự do tái lập 24.33% ở từng fold so với `threshold_baseline_p2_folds.csv`.

## 3. Kết quả

Naive 27.76%. Cột "giá" so với G12 tự do, kèm CI bootstrap 95% theo fold.

| cấu hình | #nền | #cột | #tín hiệu | RMSE | GO (mẫu số cùng bộ) | hơn naive | giá [CI 95%] | lợi thật / control |
|---|---|---|---|---|---|---|---|---|
| naive | 0 | 0 | — | 27.76 | — | 0 | +3.43 | — |
| F0 | 54 | 54 | 18 | 27.13 | 0 | 2.28 | +2.79 | 0 / 0 |
| F0_TD | 24 | 24 | 8 | 27.34 | 0 | 1.52 | +3.00 [+2.19, +3.75] | 0 / 0 |
| **G12 tự do** | 12 | 36 | 6.1 | **24.33** | **10.30** | **12.34** | 0 | **+2.79 / −0.02** |
| G16 tự do | 16 | 48 | 7.5 | 24.23 | 10.69 | 12.73 | −0.11 [−0.22, +0.01] | +2.90 / — |
| TD6 | 6 | 18 | 3.0 | 25.65 | 6.17 | 7.60 | +1.32 [+0.85, +1.77] | +1.69 / — |
| TD8 | 8 | 24 | 4.0 | 25.43 | 6.99 | 8.41 | +1.09 [+0.50, +1.59] | +1.91 / — |
| **TD12** | 12 | 36 | 7.0 | **25.43** | **6.98** | **8.40** | **+1.10 [+0.49, +1.62]** | **+1.91 / −0.01** |
| TD16 | 16 | 48 | 8.0 | 25.40 | 7.09 | 8.51 | +1.06 [+0.50, +1.56] | +1.94 / — |
| TD20 | 20 | 60 | 8.0 | 25.35 | 7.26 | 8.67 | +1.02 [+0.44, +1.51] | +1.98 / — |
| TD_ALL | 24 | 72 | 8 | 25.37 | 7.21 | 8.62 | +1.03 [+0.42, +1.55] | +1.97 / — |

### Họ H-NOFFT

| giả thuyết | delta | p | α | trạng thái |
|---|---|---|---|---|
| bỏ FFT làm G12 xấu đi (TD12 − G12 tự do) | +1.10pp | 0.0105 | 0.05 | **CONFIRMED** |

CI 95% là [+0.49, +1.62]pp. Toàn bộ khoảng nằm **trên** biên +0.30pp.

## 4. Kết luận

1. **Bỏ FFT có giá đo được: +1.10pp** (CI [+0.49, +1.62], CONFIRMED trong họ
   m = 1). Nhánh TD giữ được (27.76 − 25.43)/(27.76 − 24.33) = **68%** ưu thế của
   G12 tự do so với naive.
2. **Giá này nằm ở nguồn thông tin, không phải ở phép chọn.** Nhánh TD bão hoà
   từ k = 8: TD8 đến TD20 đều khoảng 25.4%. Dùng cả 24 nhóm TD (72 cột) vẫn kém
   +1.03pp [+0.42, +1.55]. Không có tập con TD nào trong ứng viên bù được phần
   thông tin phổ. Phần này là mô tả; kiểm định trong họ chỉ có ở k = 12.
3. **Cập nhật kết luận N5 (handoff v6 mục 6), không sửa lịch sử.** Phép so
   "9 TD vs 9 FD tương đương" vẫn đúng cho hai bộ định trước ấy. Nhưng khi mỗi
   bên được chọn tối ưu, **bộ có FFT tốt hơn rõ rệt**. Luận điểm "bỏ FFT không
   mất gì" **không đứng được** cho cấu hình cuối. Luận điểm đúng là: TD-only là
   một điểm vận hành rẻ hơn, với giá +1.10pp.
4. **Cả hai nhánh đều sạch về control:** G12 tự do +2.79 so với −0.02, TD12
   +1.91 so với −0.01. Theo quy ước, phần control là ước lượng cận trên của
   artefact.
5. **GO:** TD12 đạt 6.98% so với F0_TD. G12 tự do đạt 10.30% so với F0. Cả hai
   chưa đạt 15% trên 12 cơ.
6. **G16 tự do nhỉnh hơn G12** (−0.11pp, CI [−0.22, +0.01], chạm 0). Đây là mô
   tả, không kiểm định. Không đủ lý do đổi lựa chọn G12.

## 5. Hệ quả cho firmware

**Khuyến nghị:** cấu hình chính giữ G12 tự do, có FFT. Nó cần 3 FFT mỗi rep
(một cho mỗi phần ba của rep), dùng chung cho MNF, MDF và FInsm5. Tần suất là một
lần mỗi rep, không phải mỗi mẫu. Chi phí thời gian và năng lượng trên ESP32-S3
**chưa đo**, nên chưa được viết là "không đáng kể".

**Điểm vận hành dự phòng tiết kiệm năng lượng:** TD-only. Các nhóm TD có mặt
trong TD12 ở cả 13 fold gồm 9 nhóm, thuộc 4 đại lượng tín hiệu:
`SSC_mean, ZC_mean, RMS_max, ZC_max, SSC_min, SSC_max, ZC_min, WAMP_min, WAMP_mean`.

Danh sách này được đếm qua mọi fold, tức là chọn toàn cục, nên **không kèm con
số hiệu năng**. Con số báo cáo của nhánh TD là RMSE in-fold của TD12 (25.43%).

## 6. Giới hạn và bước tiếp theo (chưa làm, cần khai báo họ trước)

- **Proxy phổ không cần FFT.** Theo Parseval, tần số bình phương trung bình
  (∫f²P / ∫P) tính được trong miền thời gian bằng var(x′)/var(x), sai khác một
  hằng số, không cần FFT. Proxy này gần với SM2/SM0 và có tương quan với MNF.
  ZC vốn cũng là một proxy tần số (công thức Rice). Nếu một proxy như vậy lấy
  lại được phần lớn +1.10pp thì có một cấu hình vừa rẻ vừa tốt. Đây là phân tích
  mới: phải khai báo họ (ví dụ H-PROXY) trước khi chạy, và không được điều chỉnh
  proxy sau khi thấy kết quả.
- **Chỉ kiểm ở k = 12.** Đường giá ở các k khác là mô tả.
- **Ưu thế của nhóm phổ có thể phụ thuộc RF.** Chưa kiểm trên mô hình khác. B4
  (CNN trên spectrogram) cũng dùng thông tin phổ, nên nó nhất quán với kết luận
  này.

## 7. Câu đề xuất cho Methods

> Restricting grouped mRMR to eight FFT-free time-domain quantities (24 base
> quantities, 72 columns) increased RMSE from 24.33% to 25.43% at twelve base
> quantities (+1.10 pp, 95% bootstrap CI +0.49 to +1.62 pp; Wilcoxon p = 0.011,
> pre-declared single test). The time-domain branch saturated at eight base
> quantities and remained +1.03 pp worse when all 24 were used, indicating that
> spectral features carry information not recoverable from the time-domain
> candidates; an earlier matched-dimensionality comparison of two fixed 9-feature
> sets had shown no difference.

---

## CẬP NHẬT 2026-09-13 — sau H-PROXY và phản hồi về chi phí FFT

**1. Kết luận 2 ("giá nằm ở nguồn thông tin") bị làm yếu.**
DECISION_NOTES_proxy_td.md cho thấy khi thêm hai proxy tỉ số không cần FFT
(DASDV/RMS và WL/MAV đã chuẩn hoá), khoảng cách được lấy lại 29.5% (CI 13.7–60.4%).
- Phần do biểu diễn là có thật: +0.32pp, CONFIRMED.
- Phần còn lại +0.77pp [+0.21, +1.31] cũng có thật: CONFIRMED.
- Không được nói "phần lớn là do thông tin", vì cận trên CI của R là 60%.

**2. Tiền đề "FFT đắt" chưa được đo, và ước lượng bậc độ lớn cho thấy có thể không
tồn tại.**
- Mỗi rep cần 3 FFT, mỗi FFT khoảng 840 mẫu.
- Ước lượng người dùng đưa ra: ESP-DSP trên ESP32-S3 ở 240 MHz làm FFT float 1024
  điểm trong khoảng vài trăm µs, nên 3 FFT tốn dưới 1 ms cho một rep dài khoảng
  2 s. Ngân sách độ trễ trong kế hoạch là 200 ms.
- Nếu đúng, FFT chiếm khoảng 0.05% thời gian, và đổi +1.10pp (hoặc +0.77pp với
  TDP12) lấy khoảng 1 ms mỗi 2 s là lỗ nặng.
- **Đây là ước lượng, CHƯA ĐO.**
- **Việc đo (Bình, SV3, một buổi chiều với PPK2):** chạy 1000 lần
  `dsps_fft2r_fc32` trên 1024 điểm; đo thời gian bằng `esp_timer` và đo dòng tiêu
  thụ. Kết quả này quyết định cả mục N5 lẫn cách viết Discussion. Không xây luận
  điểm "bỏ FFT" trước khi có số đo.

**3. Nhánh "rẻ" không rẻ theo số đại lượng.**
- G12 có FFT: trung bình 6.1 đại lượng tín hiệu.
- TD12: 7.0 đại lượng.
- TDP12: 7.85 đại lượng.

Nhánh TD tính nhiều đại lượng hơn, chỉ là mỗi đại lượng rẻ hơn. Chưa đo thì chưa
biết bên nào thắng.

**4. Đính chính số liệu trong yêu cầu ban đầu.** Người dùng đã xác nhận: 8 nhóm
ổn định của G12 có 4 nhóm cần FFT, không phải 5. Kết luận không đổi, vì bằng
chứng quyết định là H-NOFFT.
