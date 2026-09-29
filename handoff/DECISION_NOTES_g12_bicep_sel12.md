# DECISION NOTE — Bicep L+R: chọn nhóm trên 12 cơ, chấm điểm trên Bicep

Ngày: 2026-09-13 · Script: `preprocessing/g12_bicep_sel12_v2b.py` · Nhánh: `tri`
Artifact: `data/results/g12_bicep_sel12_v2b.csv`, `_folds.csv`, `_family.csv` (file mới).

---

## 1. Thiết kế (khai báo trong docstring trước khi chạy)

So với `g12_bicep_v2b.py`, chỉ **một** thứ thay đổi: dữ liệu dùng để chọn nhóm.

| | lần trước (độ nhạy) | lần này |
|---|---|---|
| chọn nhóm (mRMR, k = 12, in-fold) | trial Bicep của subject train (~22 trial) | trial của **12 cơ** thuộc subject train |
| huấn luyện RF | Bicep, subject train | giống lần trước |
| chấm điểm | Bicep, subject test | giống lần trước |

Vì phần huấn luyện và chấm điểm không đổi, naive, F0 và F1_FULL giữ nguyên. Assert xác
nhận chúng tái lập đúng từng fold. Thứ tự nhóm chọn trên 12 cơ cho đúng 8 nhóm ổn
định của số chính (cũng đã assert), nên **bộ nạp firmware trùng nhau giữa hai
headline**.

- **Vai trò (khai trước):** con số này THAY THẾ headline phạm vi ứng dụng,
  bất kể kết quả tốt hay xấu hơn.
- **Cách báo:** GO và "hơn naive" luôn đặt cạnh nhau.
- **Họ H-SEL (m = 1):** delta = RMSE G12 (chọn trên Bicep) − RMSE G12 (chọn trên 12 cơ), kỳ vọng dương.

## 2. Kết quả

Bicep L+R, v2b, giao thức 2. n = 2275 rep, 24 trial, 13 fold.

| cấu hình | RMSE | GO (mẫu số F0) [CI 95%] | hơn naive [CI 95%] | giá vs F1_FULL [CI 95%] | lợi thật / control |
|---|---|---|---|---|---|
| naive | 27.94 | — | 0 | +4.73 | — |
| F0 | 28.19 | 0 | −0.90 | +4.98 | 0 / 0 |
| F1_FULL | 23.22 | 17.65 | 16.92 | 0 | — |
| G12, chọn trên Bicep (độ nhạy) | 24.09 | 14.56 [4.59, 25.60] | 13.79 [1.97, 24.20] | +0.87 [−0.10, +1.95] | +4.10 / −0.02 |
| **G12, chọn trên 12 cơ (HEADLINE)** | **22.35** | **20.71 [11.13, 30.91]** | **20.00 [10.39, 29.31]** | **−0.86 [−1.56, −0.14]** | **+5.84 / +0.08** |

### Họ H-SEL

| giả thuyết | delta | p | α | trạng thái |
|---|---|---|---|---|
| chọn trên 12 cơ tốt hơn chọn trên Bicep | +1.73pp [+0.40, +3.13] | 0.0398 | 0.05 | **CONFIRMED** |

### Từng fold (RMSE %)

| subject | F0 | F1_FULL | G12 chọn Bicep | G12 chọn 12 cơ | chọn Bicep − chọn 12 cơ |
|---|---|---|---|---|---|
| 1 | 21.01 | 17.74 | 19.83 | 15.27 | +4.56 |
| 2 | 34.04 | 14.80 | 15.19 | 13.95 | +1.24 |
| 3 | 32.23 | 28.50 | 33.64 | 27.75 | +5.88 |
| 4 | 24.84 | 26.92 | 27.37 | 26.97 | +0.41 |
| 5 | 29.11 | 22.15 | 24.67 | 20.99 | +3.68 |
| 6 | 32.61 | 20.55 | 19.91 | 19.58 | +0.33 |
| 7 | 36.82 | 34.26 | 37.06 | 31.21 | +5.85 |
| 8 | 30.19 | 20.20 | 22.26 | 21.81 | +0.45 |
| 9 | 23.42 | 20.82 | 19.32 | 19.75 | −0.43 |
| 10 | 22.34 | 20.88 | 19.58 | 19.90 | −0.32 |
| 11 | 25.02 | 22.23 | 22.79 | 19.49 | +3.31 |
| 12 | 28.39 | 25.98 | 26.11 | 26.14 | −0.03 |
| 13 | 26.49 | 26.79 | 25.40 | 27.79 | −2.39 |

- Chọn trên 12 cơ tốt hơn ở **9/13 fold**.
- Hiệu trung bình +1.73pp nhưng **trung vị chỉ +0.45pp**. Bỏ fold lệch nhất (S3)
  thì hiệu trung bình còn +1.39pp.
- Chọn trên 12 cơ tốt hơn F1_FULL ở 9/13 fold, trung vị −0.96pp.

## 3. Đọc kết quả

1. **Headline phạm vi ứng dụng mới (G12, v2b, giao thức 2, chọn trên 12 cơ, chấm
   trên Bicep):** RMSE 22.35%, GO 20.71% [11.1, 30.9], hơn naive 20.00% [10.4, 29.3].
   Theo điểm ước lượng, cả hai cách tính đều vượt 15%. Nhưng CI của cả hai đều
   cắt qua 15%, nên **không được viết "đạt ngưỡng" mà không kèm CI**. Cách
   phát biểu đúng: "điểm ước lượng vượt ngưỡng; với 13 subject, CI chưa loại
   được giá trị dưới 15%".

2. **Lợi thế đến từ việc tránh những lần chọn hỏng, không phải cải thiện đồng
   đều.** Phân bố theo fold đuôi nặng (trung vị +0.45, trung bình +1.73). Ở các
   fold S1, S3, S5, S7, S11, chọn trên riêng Bicep cho RMSE tệ hơn 3–6pp. Điều
   này khớp với lý do khai trước của H-SEL: chọn trên khoảng 22 trial là nhiễu.
   Giá rút gọn +0.87pp trước đó chủ yếu là nhiễu chọn lọc, và nay đổi dấu thành
   −0.86pp (G12 thắng F1_FULL). Lý do khả dĩ là 162 cột dễ overfit hơn 36 cột khi
   chỉ có 2275 rep để huấn luyện.

3. **Kết luận "lợi thế của Bicep phần lớn là ảo" phải sửa.** Cập nhật (2) trong
   DECISION_NOTES_go_denominator.md kết luận điều đó dựa trên biến thể chọn trên
   Bicep (hơn naive 13.79% so với 12.34%). Với biến thể đã khai trước là headline,
   con số không phụ thuộc đặc trưng là **hơn naive 20.00% so với 12.34%**, tức
   +7.66pp. Phân tích mẫu số của cập nhật (2) vẫn đúng: F0 kém naive, GO dao
   động theo F0. Chỉ có hệ quả "câu chuyện gần như không còn" là không còn đúng,
   vì nó dựa trên một phép chọn nhiễu.

4. **Cặp headline có một khác biệt cần ghi rõ.** Bộ đặc trưng, phiên bản dữ liệu
   và giao thức giống nhau. Nhưng mô hình của số chính huấn luyện trên 12 cơ,
   còn mô hình của số phạm vi ứng dụng huấn luyện trên Bicep. Khác biệt này vốn
   có trong định nghĩa "phạm vi ứng dụng" (thiết bị biết bài tập đang tập), và
   mọi phân tích tập con trước đây cũng huấn luyện trong tập con. Nhưng nó có
   nghĩa là +7.66pp gộp hai hiệu ứng: thu hẹp tập đánh giá và chuyên biệt hoá
   mô hình. Muốn tách hai hiệu ứng thì chấm điểm mô hình G12 huấn luyện trên 12
   cơ trên riêng các rep Bicep. Chưa chạy, phải khai báo trước.

5. **Control:** +5.84pp so với +0.08pp. Theo quy ước, +0.08pp là ước lượng cận trên
   của artefact. Nó dương nhẹ, khác với −0.02 ở các lần trước, nhưng nhỏ hơn lợi
   thật khoảng 70 lần.

6. **Mẫu số F0 dao động dữ dội theo fold,** bổ sung cho đề xuất đổi mẫu số. Ở S2,
   F0 là 34.04% trong khi F1_FULL là 14.80%. Ở S4 và S13, F0 còn tốt hơn F1_FULL.

7. **Firmware:** một bộ G12 duy nhất cho cả hai headline. Danh sách 8 nhóm ổn định
   xem DECISION_NOTES_threshold_baseline.md, không kèm con số hiệu năng.

## 4. Câu đề xuất cho Methods

> For the target exercise, the twelve base quantities were selected within each
> LOSO fold from all twelve muscles of the training subjects—matching the single
> feature set loaded on the device—while the regressor was trained and scored on
> the biceps brachii only (2,275 repetitions, 13 subjects). RMSE was 22.35%
> (20.0% below the fold-wise mean predictor, 95% bootstrap CI 10.4–29.3%; 20.7%
> below raw features, CI 11.1–30.9%). Selecting features from the biceps alone
> was worse by 1.73 pp (95% CI 0.40–3.13 pp; Wilcoxon p = 0.040), mainly through
> unstable selections in five of thirteen folds.

---

## CẬP NHẬT 2026-09-13 — Hạ tông và cách phát biểu

**1. "G12 thắng F1_FULL" phải hạ xuống thành "không kém".**

Cùng một đại lượng (giá rút gọn so với F1_FULL), hai biến thể chỉ khác nhau ở tập
dùng để chọn nhóm:

| biến thể | giá vs F1_FULL |
|---|---|
| chọn trên Bicep | +0.87 [−0.10, +1.95] |
| chọn trên 12 cơ | −0.86 [−1.56, −0.14] |

- Hai CI gần như không chồng nhau, và đại lượng đã đổi dấu một lần chỉ vì đổi tập chọn.
- Nhánh control cho thấy G12_sel12 dao động quanh F0 cỡ ±1pp mỗi fold (hiệu
  control theo fold từ −1.0 đến +0.7). Tức sàn nhiễu mỗi fold bằng đúng độ lớn
  của cả hai con số.
- **Claim an toàn là không kém, không phải thắng.** Mục 3.2 ("đổi dấu thành −0.86pp
  (G12 thắng F1_FULL)") không được dùng nguyên văn.
- **Câu thay thế, vừa đúng vừa có giá trị hơn:** *giá của việc rút gọn bị chi phối
  bởi chất lượng tập dùng để chọn nhóm, không phải bởi số nhóm giữ lại.* Câu này
  cũng giải thích vì sao hai biến thể lệch nhau.

**2. H-SEL phải viết như phát biểu về PHƯƠNG SAI của bước chọn.**

Người dùng kiểm lại Wilcoxon bằng tay: W = 16, n = 13, giá trị tới hạn 17, khớp với
p = 0.040. H-SEL đứng được. Nhưng trung bình +1.73 so với trung vị +0.45 nói rằng
hiệu ứng không phải "chọn trên 12 cơ tốt hơn đều đặn", mà là **"chọn trên khoảng
22 trial thỉnh thoảng hỏng nặng"** (5/13 fold, kém 3–6pp). Câu trong bài phải viết
theo dạng thứ hai. Đó là phát biểu về phương sai của bước chọn, và viết đúng dạng
thì nó mạnh hơn.

**3. S3 và S7 chi phối bảng per-fold** (RMSE 27–37% ở cả bốn cấu hình). Trước khi
bảng lên phụ lục, phải kiểm phân bố N_total và số trial của hai subject này. Việc
kiểm đang chạy trong `decompose_bicep_p2.py`; xem DECISION_NOTES_decompose_bicep.md.

**4. Lời bình về mục 3.4 (hai hiệu ứng gộp trong +7.66pp)** được thay bằng phép tách
A/B/C trong DECISION_NOTES_decompose_bicep.md. Phép tách đo trong không gian RMSE,
vì phần trăm không cộng được giữa các tập hàng khác nhau.

---

## CẬP NHẬT 2026-09-13 (2) — Phép tách A/B/C đổi cách đọc mục 3.3 và 3.4

DECISION_NOTES_decompose_bicep.md tách chênh lệch giữa headline này (C = 22.35) và
số chính (A = 24.33) trong không gian RMSE:

| thành phần | hiệu | CI 95% (cluster theo subject) |
|---|---|---|
| thu hẹp tập đánh giá (B − A) | −2.78 | [−4.59, −1.17] |
| chuyên biệt hoá mô hình (C − B) | +0.80 | [−0.34, +2.05] |
| tổng (C − A) | −1.98 | [−4.34, +0.35] |

- **Mục 3.3 ("hơn naive 20.00% so với 12.34%, +7.66pp") không được đọc là "phương
  pháp tốt hơn trên bài tập đích".** Lợi thế đến từ dữ liệu: cùng mô hình 12 cơ, hàng
  Bicep dễ dự đoán hơn. Huấn luyện riêng trên Bicep không cải thiện thêm.
- **Tổng C − A có CI cắt qua 0** khi tính theo cụm subject.
- **Headline phạm vi ứng dụng:** khuyến nghị dùng bảng A/B/C thay cho một con số
  riêng (xem mục 6.7 của note tách). Không đổi headline sang B = 21.56 chỉ vì B
  thấp hơn.
- **Mục 3.2 (H-SEL) và cập nhật (1) vẫn đúng**, vì chúng so hai cách chọn nhóm với
  cùng tập huấn luyện Bicep.
