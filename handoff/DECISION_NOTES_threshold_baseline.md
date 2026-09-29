# DECISION NOTE — Ngưỡng ZC/SSC/WAMP tính từ 3 rep baseline (v2b)

Ngày: 2026-09-13 · Nhánh: `tri`

- **Script:** `preprocessing/build_features_v2b.py` và `preprocessing/threshold_baseline_p2.py`.
- **Hàm mới:** `extra_features.compute_baseline_thresholds` (hàm cũ `compute_trial_thresholds` giữ nguyên).
- **Dữ liệu mới:** `data/processed/per_cycle_features_v2b.csv`. File v2 đóng băng, không ghi đè.
- **Kết quả:** `data/results/threshold_baseline_p2.csv`, `_folds.csv`, `_family.csv`, `threshold_sigma_v2b.csv`.

---

## 1. Nghi vấn

`compute_trial_thresholds` lấy σ của toàn trial, tức gồm cả những rep chưa xảy
ra tại thời điểm suy luận. Biên độ sEMG tăng khi mỏi, nên σ_trial có thể mang
thông tin về N_total, mà FCF = rep_idx/N_total. σ chia tỉ lệ cho ngưỡng
ZC/SSC/WAMP. ZC và SSC chiếm 4/8 nhóm ổn định của G12.

## 2. Dựng v2b

v2b chỉ khác v2 ở 9 cột {ZC, SSC, WAMP} × {max, min, mean}. Ở v2b, các cột này
được trích lại với ngưỡng k·σ, trong đó σ là std của 3 rep segment đầu ghép
lại. Ngưỡng này tính được trên thiết bị ngay sau rep baseline cuối, cùng lúc
với neo N1.

| kiểm tra | kết quả |
|---|---|
| 1. rep_idx mỗi trial khớp v2 | OK, 156 trial |
| 2. 33 cột không phụ thuộc ngưỡng, trích lại, bit-identical với v2 | OK |
| 3. Ngưỡng cũ tái lập 9 cột v2 bit-identical | OK, 13 trial, 563 rep |
| 4. Số hàng v2b = v2; 68 cột ngoài 9 cột ngưỡng bit-identical | OK, 13 546 hàng |
| 5. Đọc lại file bằng cả parser mặc định lẫn `round_trip` | OK ở cả hai |

**Phát hiện phụ về kiểm tra bit-identical trên CSV.** Lần chạy đầu, kiểm tra 3
fail ở mọi trial với lệch tương đối ≤ 9e-13. Lệch có ở cả 33 cột không dính
ngưỡng, nên không phải do ngưỡng. Nguyên nhân là parser số thực mặc định của
`pandas.read_csv` (pandas 3.0.5): nó lệch khoảng 1 ulp so với chuỗi trong file.
Đọc bằng `float_precision="round_trip"` thì trích lại khớp tuyệt đối.

Assert không bị nới thành dung sai. Quy tắc từ nay: mọi phép so bit-identical
trên CSV phải đọc bằng `round_trip`. Các kết quả đã báo cáo không bị ảnh hưởng,
vì mọi script phân tích luôn đọc cùng một chế độ.

**Mức thay đổi của 9 cột:**
- ZC gần như không đổi (Pearson v2↔v2b 0.994–0.998).
- SSC đổi vừa (0.971–0.977).
- WAMP đổi mạnh nhất (0.870–0.928).

**Chẩn đoán kênh nghi vấn (mô tả, không kiểm định):**
- Trung vị σ_trial/σ_baseline = 1.08, IQR [0.94, 1.21].
- Spearman(σ_trial/σ_baseline, N_total) = +0.037, p = 0.64, trên 156 trial.

Tức là ngay ở nguồn, tỉ số σ gần như không mang thông tin về N_total.

## 3. Họ H-THR (khai báo trong docstring trước khi chạy, Holm step-down, m = 2)

- **H-THR-1:** delta = RMSE G12(v2b) − RMSE G12(v2). Kỳ vọng DƯƠNG: nếu σ_trial
  rò rỉ thì bỏ nó đi RMSE phải tăng. REVERSED nghĩa là ngưỡng baseline là đặc
  trưng tốt hơn, không phải rò rỉ.
  **Biên thực tiễn** khai báo trước là +0.30pp, bằng bước G8→G12 và khoảng 11%
  lợi thật của G12.
- **H-THR-2:** control xáo trộn trong trial trên v2b, delta = RMSE F0ctrl −
  RMSE G12ctrl. Kỳ vọng DƯƠNG nếu có rò rỉ. REVERSED là bằng chứng không rò rỉ.

## 4. Kết quả

12 cơ, giao thức 2, n = 10 318 rep, 13 fold. Naive 27.76% (hai phiên bản có
cùng tập hàng, đã assert). GO lấy mẫu số là F0 của cùng phiên bản dữ liệu.

| cấu hình | dữ liệu | RMSE | GO | hơn naive | lợi thật | lợi control |
|---|---|---|---|---|---|---|
| naive | v2 = v2b | 27.76 | — | 0 | — | — |
| F0 | v2 | 27.14 | 0 | 2.25 | 0 | 0 |
| G12 | v2 | 24.41 | 10.03 | 12.06 | +2.72 | −0.03 |
| F0 | v2b | 27.13 | 0 | 2.28 | 0 | 0 |
| **G12** | **v2b** | **24.33** | **10.30** | **12.34** | **+2.79** | **−0.02** |
| G12, giữ thứ tự nhóm của v2 | v2b | 24.33 | 10.32 | 12.37 | +2.80 | — |

G12(v2) tái lập đúng 24.41% ở từng fold so với `grouped_mrmr_p2_folds.csv`
(assert).

| giả thuyết | delta | p | α Holm | trạng thái |
|---|---|---|---|---|
| H-THR-1 bỏ σ_trial làm G12 xấu đi | −0.08pp | 0.4548 | 0.025 | INCONCLUSIVE |
| H-THR-2 control v2b có lợi giả | −0.02pp | 0.4973 | 0.05 (dừng) | INCONCLUSIVE |

Hai chỗ cần đọc kỹ:
- Dòng verdict in ra `alpha=0` cho cả hai kiểm định. Đó là cách script đánh
  dấu "đã dừng step-down": kiểm định đầu tiên đã không vượt 0.025. File
  `_family.csv` ghi đúng α Holm.
- **Khoảng tin cậy bootstrap 95% theo fold** của G12(v2b) − G12(v2) là
  −0.08pp [−0.25, +0.09]. Cận trên +0.09 nằm **dưới biên +0.30pp**. Khi giữ
  nguyên thứ tự nhóm của v2, tức chỉ đổi giá trị cột, kết quả là −0.09pp
  [−0.25, +0.09].

Tập nhóm có mặt trong G12 ở cả 13 fold **giống hệt nhau** giữa v2 và v2b:
`FInsm5_max, MDF_mean, MDF_min, MNF_mean, SSC_max, SSC_mean, SSC_min, ZC_mean`.

## 5. Kết luận

1. **Không phát hiện rò rỉ qua ngưỡng σ_trial.** Không được viết là "bằng
   nhau". Phát biểu đúng: nếu có rò rỉ thì dưới 0.09pp (cận trên CI), thấp hơn
   nhiều so với biên 0.30pp đã khai. Điểm ước lượng còn nghiêng về phía v2b
   tốt hơn. Bằng chứng nguồn đi cùng chiều: tỉ số σ không tương quan với
   N_total.
2. **Cặp thật-vs-control giữ nguyên:** +2.79pp so với −0.02pp. Theo quy ước,
   −0.02pp là ước lượng cận trên của artefact.
3. **v2b là bản chính từ nay.** Theo quy tắc đọc đã đặt trước, không đổi đáng
   kể thì dùng v2b, vì v2b tính được trên firmware. Mọi phân tích mới (bắt đầu
   từ mRMR không-FFT) chạy trên v2b. v2 và các kết quả neo vào nó giữ nguyên.
4. **Con số chính cập nhật:** G12 = 24.33%, GO 10.30%, hơn naive 12.34%. Vẫn
   chưa đạt 15% trên 12 cơ.
5. Đây là dòng phủ đầu cho phản biện "ngưỡng chống nhiễu nhìn thấy tương lai".

## 6. Những thống kê toàn trial còn lại (ngoài phạm vi việc này)

Các điểm dưới đây chưa kiểm, nhưng phải ghi ra để không ai hiểu nhầm là
pipeline đã hoàn toàn nhân quả:

- **`segment_reps`** dùng `prominence = 0.5·std(đường bao)` của **toàn trial**
  để tìm valley. Nó quyết định ranh giới rep và N_total. Trên thiết bị, việc
  phân đoạn phải nhân quả (online), nên đây là chênh lệch offline/firmware lớn
  hơn ngưỡng ZC. Thước đo đúng là so số rep và ranh giới rep giữa thuật toán
  offline và một thuật toán online.
- **`filtfilt`** là lọc pha-không, không nhân quả. Trên firmware sẽ là IIR một
  chiều, trễ pha khác đi, và ảnh hưởng tới phổ biên của từng đoạn là nhỏ nhưng
  chưa đo.
- **`filter_outlier_trials`** loại trial theo phân vị N_total của từng cơ, tức
  lọc theo phân phối biến mục tiêu ở mức trial. Đây là làm sạch dữ liệu, không
  phải đặc trưng, nhưng nên nêu trong Methods.
- **H-THR-2** kiểm pipeline neo trên dữ liệu xáo trộn, không cô lập riêng kênh
  ngưỡng. Kênh ngưỡng được kiểm trực tiếp bằng H-THR-1 và chẩn đoán σ.

## 7. Câu đề xuất cho Methods

> Noise thresholds for ZC, SSC and WAMP were set as fixed multiples of the
> standard deviation of the three baseline repetitions, so that every feature
> is computable on-device at inference time. Replacing a whole-trial σ with
> the baseline σ changed the in-fold grouped-mRMR RMSE by −0.08 pp (95%
> bootstrap CI −0.25 to +0.09 pp; Wilcoxon p = 0.45), below a pre-declared
> practical margin of 0.30 pp, and left the fold-stable feature groups
> unchanged.

---

## CẬP NHẬT 2026-09-13 — Mức ưu tiên của `segment_reps`

Trong các thống kê toàn trial còn lại (mục 6), `segment_reps` với
`prominence = 0.5·std(đường bao toàn trial)` là **kênh nhân quả lớn hơn ngưỡng
ZC rất nhiều**. Nó quyết định trực tiếp ranh giới rep và N_total, tức mẫu số của
FCF.

Việc này nặng: phải viết thuật toán phân đoạn online rồi so ranh giới rep với
thuật toán offline. Quyết định: **để sau bài hội nghị**, còn bây giờ chỉ ghi vào
Limitations.

Câu đề xuất cho Limitations:

> Repetition boundaries, and therefore N_total and the FCF label, were obtained
> offline with a valley detector whose prominence threshold uses the standard
> deviation of the whole-trial envelope; an online segmentation algorithm and a
> comparison of its boundaries with the offline reference are left to the
> on-device study.
