# DECISION NOTE — Định vị phần dư +0.77pp: proxy vào tập ứng viên tự do

Ngày: 2026-09-13 · Script: `preprocessing/freep_mrmr_p2.py` · Nhánh: `tri`
Artifact: `data/results/freep_mrmr_p2.csv`, `_folds.csv`, `_stability.csv` (file mới).

---

## 1. Câu hỏi

H-PROXY (DECISION_NOTES_proxy_td.md) cho thấy nhánh TD cộng hai proxy tỉ số vẫn
kém bộ có FFT +0.77pp. Cả hai proxy tương quan ≥ 0.91 với MNF_mean. Giả thuyết:
phần dư không nằm ở tâm phổ (MNF) mà ở MDF và FInsm5.

Phép chẩn đoán: thêm hai proxy vào 54 nhóm tự do (thành 56 nhóm, FREEP), chạy
lại mRMR theo nhóm, rồi xem nhóm nào bị thay.

## 2. Quy tắc đọc (khai báo trong docstring trước khi chạy)

| thành phần | điều kiện |
|---|---|
| L1 | Số fold MNF_mean có mặt trong FREEP12: 13 là "không bị thay"; 7–12 là "rơi khỏi nhóm ổn định"; ≤ 6 là "bị thay thế" |
| L2 | MDF_min, MDF_mean, FInsm5_max **đều** có mặt 13/13 fold |
| L3 | Ít nhất một proxy có mặt 13/13 fold |
| L4 | Không kém: CI 95% của FREEP12 − FREE12 có cận trên < +0.30pp |

- **Bản mạnh:** L1 là "bị thay thế" và cả L2, L3, L4 đều đúng.
- **Bản yếu:** L1 là "rơi khỏi nhóm ổn định" và cả L2, L3, L4 đều đúng.
- **Còn lại:** báo từng thành phần riêng.

L4 bắt buộc vì tiêu chí dư thừa của mRMR sẽ phạt MNF một cách cơ học khi FL1 (độ
liên quan cao hơn) đã được chọn.

## 3. Kết quả

12 cơ, giao thức 2, v2b, n = 10 318 rep. Naive 27.76%.

| cấu hình | RMSE | GO vs F0_P | hơn naive | giá vs FREE12 | #nhóm cần FFT |
|---|---|---|---|---|---|
| F0_P (56 cột thô) | 27.05 | 0 | 2.56 | +2.72 | — |
| FREE12 (54 nhóm) | 24.33 | 10.04 | 12.34 | 0 | 7.00 |
| FREEP8 | 24.57 | 9.16 | 11.49 | +0.24 | 3.00 |
| **FREEP12** | **24.37** | **9.91** | **12.22** | **+0.03 [−0.13, +0.18]** | **6.54** |
| FREEP16 | 24.28 | 10.24 | 12.54 | −0.05 | 8.23 |
| FREEP20 | 24.25 | 10.35 | 12.65 | −0.08 | 10.77 |

Cặp thật-vs-control của FREEP12: +2.68pp so với −0.03pp.

Số fold có mặt trong top-12:

| nhóm | FREE12 | FREEP12 | cần FFT |
|---|---|---|---|
| FInsm5_max | 13 | 13 | có |
| MDF_min | 13 | 13 | có |
| SSC_max, SSC_mean, SSC_min, ZC_mean | 13 | 13 | không |
| **FL1_mean** (proxy) | 0 | **13** | không |
| **MDF_mean** | 13 | **12** | có |
| **MNF_mean** | 13 | **10** | có |
| FRMS_mean (proxy) | 0 | 0 | không |

**Quy tắc đọc cho kết quả:**
- L1: MNF_mean có mặt 10/13 fold, tức "rơi khỏi nhóm ổn định".
- L2: **False**, vì MDF_mean chỉ có mặt 12/13.
- L3: True, vì FL1 có mặt 13/13.
- L4: True, +0.03pp [−0.13, +0.18].

Kết luận theo quy tắc: **KHÔNG đủ điều kiện định vị, báo từng thành phần.**

## 4. Đọc từng thành phần

1. **Việc định vị theo quy tắc khai trước không thành công.** Không được viết
   "proxy thay được tâm phổ nhưng không thay được hình dạng phổ". Điều kiện L2
   hỏng sát nút (MDF_mean 12/13), nhưng quy tắc là quy tắc.
2. **FL1 vào nhóm ổn định mà không làm giảm hiệu năng** (L3 và L4). Thêm nó vào
   tập tự do không đổi RMSE (+0.03pp, CI [−0.13, +0.18]). FL1 lấy chỗ của MNF ở 3/13
   fold và của MDF_mean ở 1/13 fold. FRMS không được chọn ở fold nào, vì dư thừa
   với FL1 và ZC.
3. **MDF_mean bị ảnh hưởng cùng chiều với MNF, dù yếu hơn.** Điều này hợp lý về
   mặt vật lý. MDF (median) cũng là một thước đo **tâm phổ** như MNF (centroid),
   không phải thước đo hình dạng. Nên kỳ vọng "MDF_* sẽ ở lại vì mang hình dạng
   phổ" ngay từ đầu đã gộp nhầm MDF_mean với các đặc trưng hình dạng.
4. **Hai nhóm FFT đứng vững ở 13/13 là `FInsm5_max` và `MDF_min`.** FInsm5 là tỉ số
   moment bậc −1 trên bậc 5, nhạy với **hình dạng/độ lệch** của phổ. MDF_min là
   **cực trị trong rep** của tâm phổ (giá trị nhỏ nhất trong ba phần ba), mang
   thông tin về biến thiên trong rep chứ không phải về mức trung bình.
5. **FFT vẫn cần cho G12.** Số nhóm cần FFT trung bình giảm từ 7.00 xuống 6.54,
   nhưng FInsm5_max và MDF_min vẫn có mặt ở mọi fold.

## 5. Giả thuyết sau-hoc (CHƯA kiểm, phải khai báo trước nếu làm)

Từ mục 4.3–4.4, có thể phát biểu một giả thuyết định vị tinh hơn: **phần dư nằm ở
(a) hình dạng phổ bậc cao (FInsm5) và (b) biến thiên tâm phổ trong rep (các
thống kê min/max theo ba phần ba), chứ không nằm ở mức tâm phổ trung bình.**

Giả thuyết này được đặt ra SAU khi thấy kết quả, nên hiện chỉ là giả thuyết.
Phép thử tương ứng: proxy tính theo từng phần ba rồi lấy min/max (cần trích lại
từ tín hiệu), và một proxy moment bậc cao (tỉ số sai phân bậc hai trên sai phân
bậc một). Giống đề xuất ở DECISION_NOTES_proxy_td.md mục 6, chỉ nên làm nếu số đo
FFT trên ESP32-S3 cho thấy FFT thật sự đắt.

## 6. Dòng cho bài

Kết quả đứng được **độc lập với chuyện bỏ FFT hay không**:

> A length-normalised waveform-length-to-MAV ratio (FL1), a two-line time-domain
> quantity, showed a higher within-trial rank correlation with the fatigue index
> (|ρ| = 0.61) than mean frequency (0.55) or zero crossings (0.56), was selected
> in every fold when offered alongside all 54 base quantities, and did so without
> changing RMSE (+0.03 pp, 95% CI −0.13 to +0.18 pp).

Khi đưa câu này vào bài, phải ghi rõ: độ liên quan per-trial là mô tả, tính trên
toàn bộ trial.

---

## CẬP NHẬT 2026-09-13 — Về chính quy tắc đọc

**1. Quy tắc 13/13 quá giòn.** Kết luận lật chỉ vì một fold của MDF_mean. Quy tắc nhị
phân trên 13 fold có độ phân giải 7.7pp, nên không phân biệt được "không ổn định"
với "ổn định nhưng xui một fold". Lần sau dùng đại lượng liên tục: tần suất chọn
kèm CI Wilson, hoặc thứ hạng trung bình qua các fold, với ngưỡng khai trước trên
chính đại lượng đó. Kết luận của lần chạy này vẫn giữ nguyên, vì quy tắc đã khai.

**2. Việc xếp MDF vào nhóm "hình dạng phổ" là LỖI GIẢ THUYẾT, không phải kết quả
phản bác.** L2 đã sai từ lúc viết: MDF là thước đo tâm phổ, cùng loại với MNF. Dữ
liệu không bác bỏ L2; L2 vốn không mô tả đúng giả thuyết cần kiểm. Mục 4.3 phải
đọc theo nghĩa này.

**3. Dòng FL1 (mục 6) đưa vào bài được ngay**, độc lập với chuyện định vị.
