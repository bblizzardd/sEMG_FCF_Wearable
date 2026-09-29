# DECISION NOTE — H-PROXY: nhánh TD thiệt vì biểu diễn hay vì thông tin?

Ngày: 2026-09-13 · Script: `preprocessing/proxy_td_mrmr_p2.py` · Nhánh: `tri`
Artifact: `data/results/proxy_td_mrmr_p2.csv`, `_folds.csv`, `_family.csv`,
`_stability.csv` (file mới).

---

## 1. Câu hỏi

DECISION_NOTES_nofft_mrmr.md đo được giá bỏ FFT là +1.10pp. Từ việc TD_ALL (72
cột) vẫn kém +1.03pp, note đó kết luận "mất mát nằm ở nguồn thông tin".

Giả thuyết cạnh tranh chưa bị loại là **random forest không tạo được tỉ số**.
Đại lượng phổ mà nhánh TD thiếu lại chính là tỉ số của các cột TD đã có. Với tín
hiệu trung bình 0, f_rms ∝ DASDV/RMS, tức √(SM2/SM0).

## 2. Thiết kế (khai báo trong docstring trước khi chạy)

- **Hai proxy**, dựng từ các cột đã có, tính theo từng rep:
  - `FRMS = DASDV_mean / RMS_mean`. Đã kiểm trong notebook cell 11: RMS là
    `sqrt(mean(t²))` trên cùng ba phần ba của cùng tín hiệu đã lọc.
  - `FL1 = [WL_mean / (rep_duration_s·fs/3)] / MAV_mean`. WL là đại lượng tích
    luỹ, nên phải chuẩn hoá theo số mẫu. Nếu không, WL/MAV thô sẽ lẫn thời
    lượng rep.
- **Tập ứng viên:** 24 nhóm TD cộng 2 proxy thành 26 nhóm (TDP). Mỗi nhóm có đủ ba
  biến thể neo.
- **Control:** xáo `rep_duration_s` cùng hoán vị với khối đặc trưng, rồi mới
  dựng proxy.
- **Họ H-PROXY** (Holm, m = 2):
  - H1: TD12 − TDP12, kỳ vọng dương.
  - H2: TDP12 − G12 tự do, kỳ vọng dương.
  - Tỉ lệ lấy lại R = (TD12 − TDP12)/(TD12 − G12). "Phần lớn" nghĩa là R ≥ 50%.
- **Assert trước khi in phán quyết:**
  - 162 cột có sẵn bit-identical với `prepare()` gốc;
  - TD12 và G12 tự do tái lập `nofft_mrmr_p2` ở từng fold;
  - không có NaN hay inf ở proxy.

## 3. Chẩn đoán proxy (mô tả)

Số trong bảng là trung vị Spearman tính trong từng trial.

| đại lượng | với rep_duration_s | với FCF | với MNF_mean |
|---|---|---|---|
| FRMS_mean | +0.140 | −0.509 | +0.942 |
| FL1_mean | +0.158 | −0.610 | +0.914 |
| WL_mean/MAV_mean **thô** | **+0.943** | −0.208 | +0.370 |
| MNF_mean | — | −0.547 | — |

- **Chuẩn hoá WL là bắt buộc.** Bản thô gần như chỉ đo thời lượng rep (ρ = +0.943).
  Sau chuẩn hoá, FL1 bám thời lượng ở mức ngang FRMS (+0.16 so với +0.14). FRMS
  không chứa số hạng thời lượng nào, nên phần còn lại là tương quan sinh lý,
  không phải đại số.
- **Cả hai proxy gần như là MNF** (ρ ≥ 0.91). FL1 có độ liên quan per-trial cao
  hơn cả MNF và ZC: |ρ| = 0.610, so với 0.547 và 0.562.

## 4. Kết quả

12 cơ, giao thức 2, v2b, n = 10 318 rep. Naive 27.76%.

| cấu hình | #nền | #tín hiệu | RMSE | GO vs F0_TDP | hơn naive | giá vs G12 tự do [CI 95%] |
|---|---|---|---|---|---|---|
| F0_TDP (26 cột thô) | 26 | — | 27.11 | 0 | 2.35 | +2.77 [+1.99, +3.48] |
| TD12 (không proxy) | 12 | 7.0 | 25.43 | — | 8.40 | +1.10 [+0.49, +1.62] |
| TDP6 | 6 | 3.8 | 25.78 | 4.89 | 7.13 | +1.45 [+0.96, +1.92] |
| TDP8 | 8 | 5.0 | 25.32 | 6.58 | 8.78 | +0.99 [+0.51, +1.53] |
| **TDP12** | 12 | **7.85** | **25.11** | **7.38** | **9.56** | **+0.77 [+0.21, +1.31]** |
| TDP16 | 16 | 10.0 | 25.14 | 7.26 | 9.45 | +0.80 [+0.24, +1.35] |
| TDP20 | 20 | 10.0 | 25.16 | 7.17 | 9.36 | +0.83 [+0.24, +1.37] |
| TDP_ALL | 26 | — | 25.13 | 7.28 | 9.47 | +0.80 [+0.18, +1.35] |
| G12 tự do (có FFT) | 12 | 6.1 | 24.33 | — | 12.34 | 0 |

- Cả hai proxy có mặt trong TDP12 ở **cả 13 fold**. FL1 xếp hạng trung vị **1**,
  FRMS xếp hạng 8.
- Cặp thật-vs-control của TDP12: +2.00pp so với −0.02pp.

### Họ H-PROXY

| giả thuyết | delta | p | α Holm | trạng thái |
|---|---|---|---|---|
| H1 proxy giúp nhánh TD (TD12 − TDP12) | +0.32pp | 0.0061 | 0.025 | **CONFIRMED** |
| H2 vẫn còn khoảng cách với bộ có FFT (TDP12 − G12) | +0.77pp | 0.0266 | 0.05 | **CONFIRMED** |

**Tỉ lệ lấy lại R = 29.5%**, CI bootstrap 95% [13.7%, 60.4%].

## 5. Đọc kết quả, và một chỗ hở trong quy tắc khai trước

Script in ra câu: "kết luận hiện tại mạnh hơn: giả thuyết 'RF không tạo được tỉ
số' bị loại với hai proxy này". Câu này **nói quá** và không được dùng.

Quy tắc khai trước gộp hai tình huống khác nhau vào cùng một nhánh: "H1 không
CONFIRMED" và "H1 CONFIRMED nhưng R < 50%". Kết quả rơi đúng vào tình huống thứ
hai, tức giả thuyết cạnh tranh **đúng một phần**. Để không chọn mức có lợi, phát
biểu ở mức thận trọng như sau:

1. **Biểu diễn là một phần có thật của khoảng cách.** Đưa sẵn tỉ số vào giảm RMSE
   0.32pp (CONFIRMED), lấy lại khoảng 30% khoảng cách. Giả thuyết "RF không tạo
   được tỉ số" **không bị loại**; nó giải thích một phần thiểu số (theo điểm
   ước lượng) của mất mát.
2. **Phần còn lại vẫn có thật với hai proxy này.** TDP12 vẫn kém bộ có FFT
   +0.77pp [+0.21, +1.31] (CONFIRMED). Nhánh TD đã được bổ sung tỉ số vẫn thua.
3. **Không nói được "phần lớn mất mát là do thông tin".** Điểm ước lượng cho
   khoảng 70% không lấy lại được, nhưng cận trên của CI của R là 60%, nên dữ
   liệu chưa loại được khả năng phần lớn là do biểu diễn.
4. **Kết luận 2 của DECISION_NOTES_nofft_mrmr.md phải sửa.** Câu đúng: "Với các
   ứng viên TD cộng hai proxy tỉ số, còn lại một khoảng cách +0.77pp so với bộ
   có FFT. Khoảng 30% (CI 14–60%) khoảng cách ban đầu là do mô hình không tự tạo
   được tỉ số."
5. **Nhánh TD dự phòng nên dùng TDP12 thay cho TD12:** tốt hơn 0.32pp, CONFIRMED.
6. **Nhánh "rẻ" lại tính nhiều đại lượng tín hiệu hơn.** TDP12 cần trung bình
   7.85 đại lượng (thêm DASDV, WL, MAV để dựng proxy), trong khi G12 có FFT chỉ
   cần 6.1. So chi phí phải bằng số đo trên thiết bị, không bằng số cột hay số
   đại lượng.

## 6. Giả thuyết biểu diễn còn mở (chưa kiểm, phải khai báo trước)

- **Proxy chỉ lấy _mean, và là tỉ số của trung bình.** MNF/MDF có đủ max/min/mean,
  mỗi cái tính trên từng phần ba. Tỉ số tính theo từng phần ba rồi mới lấy
  max/min/mean có thể lấy lại thêm. Việc này phải trích lại từ tín hiệu, không
  dùng cột có sẵn.
- **Moment bậc cao hơn.** Tỉ số sai phân bậc hai trên sai phân bậc một cho
  √(SM4/SM2), đo độ trải phổ, gần với thông tin mà MDF và FInsm5 mang.
- Cả hai đều là phân tích mới. Chỉ nên làm nếu kết quả đo FFT trên ESP32-S3 cho
  thấy FFT thật sự đắt. Nếu FFT rẻ như ước lượng bậc độ lớn thì câu hỏi này
  không còn giá trị thực tiễn.

## 7. Câu đề xuất cho Methods / Discussion

> Because tree ensembles cannot form ratios of input variables, we added two
> FFT-free spectral proxies built from existing time-domain features, DASDV/RMS
> (∝ √(SM2/SM0)) and length-normalised WL/MAV. Both were selected in every fold
> and reduced the time-domain RMSE by 0.32 pp (p = 0.006), recovering 29.5%
> (95% CI 13.7–60.4%) of the gap to the FFT-based set; a residual gap of
> +0.77 pp (95% CI +0.21 to +1.31 pp; p = 0.027) remained.

---

## CẬP NHẬT 2026-09-13 — Kết quả phép định vị phần dư

Đưa hai proxy vào tập ứng viên tự do (DECISION_NOTES_freep_localization.md)
**không đạt** quy tắc định vị khai trước: MNF_mean có mặt 10/13 fold, MDF_mean
12/13, FInsm5_max và MDF_min 13/13, FL1 13/13, FRMS 0/13. RMSE không đổi (+0.03pp
[−0.13, +0.18]).

Vì vậy chưa được viết "proxy thay được tâm phổ nhưng không thay được hình dạng
phổ". Giả thuyết định vị tinh hơn, đặt ra sau khi thấy kết quả và chưa kiểm, là:
phần dư nằm ở FInsm5 (hình dạng phổ bậc cao) và ở biến thiên tâm phổ trong rep
(MDF_min).
