# TỔNG HỢP NỘI BỘ — GIAI ĐOẠN ZENODO (WP1–WP2)

**Dự án:** Thiết bị đeo sEMG ước lượng FCF/RIR trong tập kháng lực
**Phạm vi tài liệu:** toàn bộ công việc trên dataset công khai Zenodo 14182446, từ WP1 đến khi đóng dataset
**Ngày viết:** 2026-09-14 · Nhánh `tri`
**Trạng thái Zenodo:** ĐÓNG. Điều khoản dừng đã dùng hết. Không thêm phép đo mới trừ khi có khai báo mới với lý do độc lập với các con số đã thấy.

---

## Tài liệu này là gì, và không phải là gì

Đây là **bản nội bộ, đầy đủ, gồm cả ngõ cụt**. Nó ghi lại cả những phép đo hỏng, những dự đoán sai và những kết luận đã phải rút lại. Đó là chủ ý, không phải thiếu biên tập.

Nó **không** phải bản thảo bài báo. Bản hướng bài báo là một tài liệu khác, ngắn hơn nhiều, chỉ gồm những gì sống sót.

Ba cách dùng:
1. **Chương Phương pháp của ba ĐATN.** Mục 10 dùng được nguyên vẹn.
2. **Trả lời câu hỏi khó nhất trong buổi bảo vệ:** "em biết kết quả của em đúng bằng cách nào". Câu trả lời nằm ở mục 10, và bằng chứng nằm ở chín mục trước đó.
3. **Chuyển giao sang WP4.** Mỗi mục có trạng thái khoá, nói rõ cái gì chuyển nguyên vẹn, cái gì phải chạy lại, cái gì không áp dụng.

**Quy tắc trích số từ tài liệu này:** mọi con số đều đi kèm pipeline sinh ra nó. Không trích một con số mà bỏ cột pipeline. Lý do ở mục 3.

---

## §0. KẾT LUẬN — viết trước, ngày 2026-09-14

*Trang này được viết TRƯỚC khi soạn phần thân, dựa trên những gì đã khoá trong các decision note. Nếu phần thân viết xong mà kết luận đổi khác, thì hoặc có phát hiện mới, hoặc tài liệu đã bị uốn theo thứ tự các mục. Cả hai đều phải dừng lại kiểm tra.*

**K1. Trên Zenodo, không có cấu hình sEMG nào của nhóm hơn một bảng tra theo số rep và động tác, ở điều kiện triển khai bình thường.**
G12 chỉ sEMG đạt RMSE 24.33% (hơn naive 12.34%); bảng tra theo (k, cơ) đạt 19.41% (hơn naive 30.10%). Kể cả khi mô hình được cho thêm k, nó vẫn không hơn. *(§4)*

**K2. sEMG bền hơn bộ đếm khi phân bố độ dài set dịch chuyển. Đây là luận điểm mạnh nhất còn lại trên Zenodo.**
Khi train không có dải N_total của tập test, bộ đếm tụt xuống **dưới** naive (−10.62%), còn sEMG giữ +9.36%. Nhánh xáo bằng naive ở mọi dải, nên phần giữ được là tín hiệu thật. Đây là phát biểu về **độ bền**, không phải về độ chính xác. *(§6)*

**K3. Thông tin sEMG mang về RIR gần failure gần như trùng với thông tin "đây là bài tập nào".**
sEMG thắng bộ đếm chỉ-biết-k (+0.305 rep, CI sạch), nhưng thêm cột cơ cho bộ đếm 0.438 rep, xoá gần hết lợi thế đó. Cùng một cơ chế giải thích bốn kết quả rời rạc khác. *(§8, §5, §4, §6)*

**K4. Mốc Go/No-Go tháng 4 là NO-GO theo đúng chữ kế hoạch.**
GO_lit = 2.97%, CI [0.39, 5.22], cách xa ngưỡng 15% ở cả hai cách đọc. Bốn đường thoát đã được thử và tự đóng. *(§2, §9)*

**K5. Rủi ro NO-GO trên WP4 là cao, và điều đó được nói ra TRƯỚC khi thu dữ liệu.**
Trên dữ liệu endurance, lợi của sEMG so với bộ đếm không phân biệt được với 0. Mô phỏng nhãn cho bộ đếm còn mạnh hơn trên chính thiết kế WP4. Luận cứ hy vọng còn lại có căn cứ vật lý nhưng chưa đo: ở tải cao, dịch phổ khi mỏi mạnh hơn endurance. *(§9)*

**Hệ quả của K1–K5 cho vai trò của giai đoạn Zenodo:** nó không cho nhóm một kết quả tốt, nhưng nó làm đúng việc của một proof-of-concept. Ba phát hiện đắt giá nhất là (a) bộ đếm rep là đối thủ thật, (b) neo phụ thuộc độ dài set, (c) tiêu chí ban đầu không đo đúng thứ cần đo. Cả ba được phát hiện với chi phí vài trăm giây CPU mỗi lần chạy, thay vì sau bốn tháng thu dữ liệu 24 người.

---

## §0.1. QUY ƯỚC PIPELINE — đọc trước mọi bảng

Mọi con số trong tài liệu này thuộc về một tổ hợp của các trục sau. Hai con số khác nhau ở bất kỳ trục nào đều **không đặt cạnh nhau được**.

| trục | các giá trị | ghi chú |
|---|---|---|
| **bộ đặc trưng** | v1 (12 đại lượng nền), v2 (54), v2b (54, ngưỡng nhân quả) | v2b khác v2 ở 9 cột ngưỡng; Pearson 0.87–0.998 |
| **giao thức chấm** | GT1 (mọi rep), GT2 (bỏ rep k ≤ 3 khỏi cả train lẫn test) | GT2 loại double-dipping trên rep neo |
| **tập cơ** | 12 cơ, 8 cơ uni-articular, 3 cơ sạch, Bicep L+R, L Biceps | xem §2 về tính hợp lệ của từng tập |
| **tập đặc trưng dùng** | F0 (thô), F1_ZSCORE, F1_RATIO, F1_DIFF, F1_FULL (z+ratio+diff), G12 (12 nhóm chọn in-fold = 36 cột) | slope đã bị loại khỏi kết quả chính |
| **mẫu số** | naive, F0 cùng bộ, bộ đếm (k), bộ đếm (k, cơ) | xem §3 |
| **đánh giá** | LOSO 13 fold, RMSE theo fold, trung bình **không trọng số** | mỗi subject nặng như nhau bất kể số rep |

Cố định trong mọi lần chạy: lọc IQR Tukey per-muscle (`min_reps=10`), RF(n=200, depth=10, seed=42), CI cluster bootstrap theo subject 10 000 lần.

**Cấu hình chính hiện hành (dùng làm mốc cho mọi so sánh):** v2b, GT2, 12 cơ, G12, 10 318 hàng, 13 subject, naive = 27.76%.

---

## §1. N1 CÓ CẢI THIỆN ĐƯỢC ƯỚC LƯỢNG FCF KHÔNG, VÀ SO VỚI CÁI GÌ

### Hỏi gì
N1 = chuẩn hoá neo theo rep (z-score, ratio, diff so với 3 rep đầu của trial). Đây là đóng góp phương pháp luận cốt lõi của kế hoạch. Câu hỏi: nó có cải thiện RMSE(FCF) không, và cải thiện so với mẫu số nào.

### Đã thử gì

| # | cấu hình | pipeline | RMSE | mẫu số | cải thiện |
|---|---|---|---|---|---|
| 1 | F1_FULL_SLOPE | v1, GT1, 12 cơ | 25.12 | F0 28.80 | 12.78% |
| 2 | F1_FULL_SLOPE | v2, GT1, 12 cơ | 24.17 | F0 28.03 | 13.75% |
| 3 | F1_FULL | v2, GT1, 12 cơ | 24.25 | F0 28.03 | 13.46% |
| 4 | F1_ZSCORE | v2, GT2, 12 cơ | 25.40 | F0 27.14 | 6.40% |
| 5 | F1_FULL | v2, GT2, 12 cơ | 24.39 | F0 27.14 | **10.11%** |
| 6 | G12 | v2b, GT2, 12 cơ | 24.33 | F0 27.14 | **10.30%** |
| 7 | F1_12 (z-score trên 12 cột [C1]) | v2b, GT2, 12 cơ | 26.90 | F0_12 27.72 | **2.97%** |

Ablation A1 (v1, GT1, 12 cơ), RMSE trung bình theo fold:
F0 28.80 · F1_DIFF 28.34 · F1_ZSCORE 26.92 · F1_RATIO 26.25 · F1_FULL 25.49 · F1_FULL_SLOPE 25.12

Cặp thật-vs-control (v2, GT2, 12 cơ): lợi thật của F1_ZSCORE +1.74pp so với lợi control **âm**; F1_FULL +2.74pp so với control âm. Không có dấu hiệu rò rỉ vị trí rep.

### Sai ở đâu

- **Slope bị loại vì rò rỉ.** Thêm `rep_idx_so_far` và `elapsed_time_s` đưa RMSE từ 26.92 xuống 20.12, nhưng test cực đoan (chỉ dùng hai biến đó, không sEMG) cũng ra 20.02. Đây là rò rỉ trực tiếp với công thức FCF = rep_idx/N_total. Đã loại. *(Xem §4 về việc con số 20.02 này sau đó được đọc lại đúng vai trò.)*
- **Double-dipping trên rep neo.** GT1 chấm điểm trên chính 3 rep dùng để tính μ, σ. Kênh rò rỉ có dạng đại số chính xác: |z| ≤ 2/√3 đồng thời trên mọi cột ở rep ≤ 3, đo được 100% rep baseline thoả so với 0.01% rep còn lại. GT2 sinh ra từ đây, và nó lấy đi khoảng 3.4pp của con số cải thiện.
- **Epsilon tuyệt đối trong mẫu số z-score.** `sg + 1e-9` là bug âm thầm: FInsm5 có σ baseline ~2.2e-13 nên 1e-9 lấn át σ thật 4500 lần, biến "chuẩn hoá phương sai" thành "chỉ trừ trung bình". Không NaN, không lỗi chạy. Đã thay bằng sàn tương đối `REL_EPS · |μ|` và báo số lần kích hoạt.
- **F1_DIFF đứng một mình thì tệ hơn cả F0**, âm ở 8/10 ô (tập con × giao thức), tệ nhất −4.25%. Chỉ có giá trị khi đi cùng z-score và ratio trong F1_FULL. Đây là kết quả âm cần giữ.

### Kết luận
N1 cải thiện thật, có kiểm chứng bằng nhánh control, nhưng mức cải thiện phụ thuộc rất mạnh vào mẫu số và giao thức. Con số trung thực nhất trên cấu hình chính là **hơn naive 12.34%** (G12, v2b, GT2, 12 cơ). Con số theo đúng chữ kế hoạch, tức so với chính bộ 4 đại lượng của [C1], là **2.97%**.

### Trạng thái
**KHOÁ.** G12 là headline Zenodo. Chuyển sang WP4: bản cài đặt N1 chuyển nguyên vẹn; nguồn rep neo thì không (xem §7).

---

## §2. NÊN CHỌN PHẠM VI CƠ NÀO, VÀ VÌ SAO BỐN LẦN CHỌN TRƯỚC ĐỀU HỎNG

### Hỏi gì
GO trên toàn bộ 12 cơ không đạt ngưỡng. Có tập con cơ nào hợp lệ để báo cáo mà đạt ngưỡng không?

### Đã thử gì

Bảng đầy đủ (v2, không slope, F1_FULL), cột "cải thiện" là GO với mẫu số F0 cùng bộ:

| tập cơ | tiêu chí chọn | GT1 | GT2 | hợp lệ? |
|---|---|---|---|---|
| Toàn bộ 12 cơ | không chọn lọc | 13.46% | **10.11%** | có |
| 8 cơ uni-articular | a priori, thuộc tính giao thức | 19.33% | 14.26% | có |
| 3 cơ sạch | **theo outcome** | 15.71% | 11.76% | **KHÔNG** |
| Bicep L+R | a priori, bài tập đích | 19.18% | 15.84% | có |
| L Biceps Brachii | a priori, bài tập đích | 15.79% | 13.47% | có |

### Bốn đường thoát, và vì sao mỗi cái tự đóng

**Đường thoát 1 — "3 cơ sạch".** Con số lịch sử 16.8% (v5, có slope5, GT1, 3 cơ sạch) là con số GO đầu tiên vượt ngưỡng, và nó tồn tại trong các handoff nhiều tháng.
*Đóng vì:* CLEAN3 đúng bằng top-3 của 12 cơ theo `|rho(MNF, time)|` (L Deltoid Anterior −0.840, R Deltoid Medius −0.724, L Biceps −0.640). Nhưng `rho(MNF, time)` là tương quan của MNF với thời gian trong trial, mà FCF = rep_idx/N_total là hàm đơn điệu của thời gian trong trial. Xếp hạng cơ theo tiêu chí đó gần như xếp hạng cơ theo mức độ MNF dự đoán được FCF. **Chọn tập con theo biến mục tiêu.** LOSO không bắt được dạng này vì LOSO giữ lại *subject*, còn việc chọn cơ đã dùng dữ liệu của cả 13 subject.
*Lý do độc lập thứ hai:* CLEAN3 gồm hai deltoid và một biceps, mà deltoid chỉ là cơ giữ ổn định trong bicep curl. Vừa không sạch về lựa chọn, vừa không khớp ứng dụng đích.
*Ghi chú giảm nhẹ:* 8 cơ uni-articular cho GO **cao hơn** 3 cơ sạch ở cả hai giao thức, nên phần thổi phồng không lớn. Nhưng vấn đề là nguyên tắc.

**Đường thoát 2 — Bicep L+R, chọn nhóm trên chính Bicep.** Cho GO 14.56% [4.6, 25.6], hơn naive 13.79%.
*Đóng vì:* nhiễu của bước chọn đặc trưng. Trên Bicep, mỗi fold chỉ có khoảng 22 trial train. Khi đổi sang chọn nhóm trên 12 cơ của subject train, RMSE cải thiện 1.73pp [+0.40, +3.13], p = 0.040 (H-SEL CONFIRMED, Wilcoxon W = 16, n = 13, tới hạn 17).
*Cách phát biểu đúng:* đây là phát biểu về **phương sai** của bước chọn, không phải về trung bình. Trung bình +1.73pp nhưng trung vị chỉ +0.45pp; lợi thế đến từ 5/13 fold (S1, S3, S5, S7, S11) nơi chọn trên 22 trial hỏng nặng, kém 3–6pp.

**Đường thoát 3 — Bicep L+R, chọn nhóm trên 12 cơ.** Cho RMSE 22.35, GO 20.71% [11.1, 30.9], hơn naive 20.00% [10.4, 29.3]. Điểm ước lượng vượt 15% ở cả hai mẫu số.
*Đóng vì:* phép tách A/B/C (bảng dưới) cho thấy toàn bộ lợi thế đến từ **thu hẹp tập đánh giá**, không từ phương pháp.

**Đường thoát 4 — "tiêu chí 15% đang được chấm trên sai dataset".** Lập luận: tiêu chí được thiết kế cho dữ liệu WP4, Zenodo lệch miền nên chấm ở đó là sai loại.
*Đóng vì:* mở văn bản kế hoạch gốc ra đọc. Đoạn [386] gắn mốc tháng 4 với **WP2**, và WP2 nguyên văn là "Phát triển N1 + N2 **trên dữ liệu công khai**". Áp lập luận này sau khi đã thấy mọi kết quả Zenodo là sửa tiêu chí sau khi thấy kết quả.
*Đặc điểm đáng ghi:* đường thoát này được phát biểu bằng ngôn ngữ phương pháp luận nên nghe đàng hoàng hơn ba cái trước. Nó chỉ bị chặn vì văn bản gốc được mở ra đọc trước khi lập luận được chấp nhận.

### Phép tách A/B/C — công cụ đã đóng đường thoát 3

Đo trong **không gian RMSE**, vì RMSE cộng được. GO và "hơn naive" thì không, vì naive đổi theo tập hàng (27.76 so với 27.94) và F0 đổi theo cả tập hàng lẫn tập huấn luyện.

| dòng | cấu hình (v2b, GT2, G12) | RMSE [CI 95%] | trung vị fold |
|---|---|---|---|
| A | huấn luyện 12 cơ, chấm 12 cơ | 24.33 [23.54, 25.11] | 24.30 |
| B | huấn luyện 12 cơ, chấm **riêng hàng Bicep** | 21.56 [19.63, 23.31] | 21.15 |
| C | huấn luyện Bicep, chấm Bicep | 22.35 [19.73, 25.05] | 20.99 |
| **B − A** | thu hẹp tập đánh giá | **−2.78 [−4.59, −1.17]**, âm 10/13 | −2.20 |
| **C − B** | chuyên biệt hoá mô hình | **+0.80 [−0.34, +2.05]**, 5/13 | +0.66 |
| C − A | tổng (chỉ là phép cộng kiểm tra) | −1.98 [−4.34, +0.35] | −3.29 |

**Đọc:** hàng Bicep dễ dự đoán hơn với cùng một mô hình. Huấn luyện riêng trên Bicep **không** cải thiện thêm — nhưng không được viết "chuyên biệt hoá không giúp", vì C − B gộp hai hiệu ứng ngược chiều (phân bố huấn luyện khớp cơ có lợi; dữ liệu huấn luyện ít đi khoảng 6 lần thì có hại) và CI chứa 0.

**Phản biện đã đón đầu:** "RMSE không so được giữa hai tập hàng, có thể hàng Bicep chỉ có phân bố nhãn hẹp hơn." Không đúng: std(FCF) là 27.99 trên Bicep so với 27.85 trên 12 cơ, và naive khớp với B là 27.94 so với 27.76 của A, tức khe naive chỉ +0.18pp so với khe mô hình −2.78pp.

**Cận dưới:** A đã chứa sẵn ~22% hàng Bicep, nên −2.78pp là cận dưới của khe Bicep so với các cơ khác. Trên riêng 10 cơ không-Bicep, A_nonB = 24.90, tức B − A_nonB = −3.35pp.

**Độ bền theo subject (jackknife đủ 13):**

| thành phần | đủ 13 | dải bỏ-một | ảnh hưởng nhất | dịch tương đối | SE jackknife | SE bootstrap |
|---|---|---|---|---|---|---|
| B − A | −2.78 | [−3.06, −2.13] | bỏ S2 | 23% | 0.91 | 0.87 |
| C − B | +0.80 | [+0.34, +1.01] | bỏ S7 | **57%** | 0.64 | 0.61 |

Hai ước lượng bất định độc lập đồng ý với nhau. Tính bất đối xứng nằm ở **độ lớn**, không ở dấu: B − A giữ cả dấu lẫn độ lớn, C − B mất hơn nửa điểm ước lượng khi bỏ riêng S7. Đó là căn cứ cho mức claim bất đối xứng giữa hai thành phần.

### Sai ở đâu (về phía phân tích, không phải dữ liệu)
- Phép "bỏ S3 và S7" ban đầu là **chọn sau khi thấy số**, và còn gộp hai subject hỏng vì hai lý do khác nhau (S3 có trial dài bất thường, trung vị N_total 95 ngoài dải [29.5, 77]; S7 khó ở mọi cơ, RMSE A 27.18 cao nhất 13 subject). Đã thay bằng jackknife đủ 13.
- CI của C − A từng được đọc như một kiểm định, mâu thuẫn với khai báo "không có kiểm định". Đã bỏ; A và C chấm trên hai tập hàng khác nhau và trả lời hai câu hỏi khác nhau, nên "C có tốt hơn A không" không phải câu hỏi có nghĩa.
- Hai subject (S6, S11) chỉ còn 1 trial Bicep sau lọc IQR, nên có 24 trial chứ không phải 26. Số rep Bicep mỗi fold dao động 60 (S6) đến 293 (S12), gấp 4.9 lần. Spearman giữa số rep và độ lớn hiệu đều yếu (|ρ| ≤ 0.26, p ≥ 0.38), nhưng n = 13 nên không loại được.

### Kết luận
Không có tập con cơ nào vừa hợp lệ vừa đưa GO lên trên ngưỡng. Headline Zenodo là **12 cơ, không chọn lọc**. Bảng A/B/C thay cho một con số "phạm vi ứng dụng" riêng.

### Trạng thái
**KHOÁ.** Chuyển sang WP4: bảng A/B/C là công cụ, chuyển nguyên vẹn. Kết luận về tập cơ thì không chuyển: WP4 chỉ có 1–2 cơ theo thiết kế.

---

## §3. MẪU SỐ NÀO LÀ ĐÚNG — chín lần vấp, một mục

### Hỏi gì
"Cải thiện X%" luôn là một tỉ số. Câu hỏi mẫu số đã làm sai chín kết luận riêng biệt trong dự án này. Mục này gom tất cả về một chỗ vì chúng là **cùng một lỗi**.

### Chín lần

| # | biểu hiện | cơ chế | sửa thế nào |
|---|---|---|---|
| 1 | 16.8% được nhớ như "kết quả của N1" | con số lẫn ba trục cùng lúc: v5 + slope5 + GT1 + 3 cơ sạch. Cùng điều kiện (v2, không slope, GT2) thì 3 cơ sạch chỉ còn 11.76% | mọi con số đi kèm pipeline |
| 2 | naive = 28.87% tưởng là đặc tính dữ liệu | nó là **hằng số toán học** 100/√12 = 28.8675. FCF chạy đều từ 1/N đến 1 nên phân phối ≈ Uniform(0,1] bất kể cơ nào | ghi rõ đây là sàn lý thuyết, không phải baseline thực nghiệm |
| 3 | GO 13.46% (v2) so với 12.78% (v1) | F0 54 cột mạnh hơn F0 12 cột, nên mẫu số khác | không so GO giữa hai bộ đặc trưng |
| 4 | GO trên Bicep 14.56% trông cao | F0 trên Bicep (28.19) còn **kém cả naive** (27.94), vì RF trên 54 cột thô với ~22 trial train thì overfit | trên tập nhỏ phải báo kèm "hơn naive" |
| 5 | GO của F1_FULL trên Bicep nhảy 15.84 → 17.65 | chỉ vì đổi v2 → v2b (hai bản gần trùng nhau, Pearson 0.87–0.998), F0 nhích 27.61 → 28.19, trong khi RMSE của F1_FULL gần như không đổi (23.24 → 23.22) | mẫu số F0 không ổn định trên tập nhỏ |
| 6 | "Bicep tốt hơn 12 cơ" | theo GO: +4.26pp. Theo "hơn naive": chỉ +1.45pp. Ba phần tư chênh lệch đến từ F0 tệ đi, không từ mô hình tốt lên | báo cả hai mẫu số, không chọn sau khi thấy |
| 7 | định nghĩa GO tự nó không ổn định | GO đo "đặc trưng neo hơn đặc trưng thô bao nhiêu", và số đó trôi theo độ ổn định của một baseline không ai quan tâm | đổi mẫu số chính sang naive |
| 8 | GO_lit = 2.97% | **trường hợp duy nhất không có artefact**: F0_12 (27.72) ≈ naive (27.76), nên GO theo F0 trùng với "hơn naive" (3.09%) | ghi nhận như một mốc đối chiếu |
| 9 | RIR "cải thiện xuống 3.26 rep" | sàn naive dịch xuống 4.482 → 3.512 khi siết lọc train, còn khoảng cách mô hình−naive **đứng yên** ở 0.25–0.26 rep. Dữ liệu này đã nằm trong `rir_naive_baseline_check.csv` từ WP1 | xem §8 |

### Lần thứ chín, chi tiết (v1, GT1, bộ A1)

| lọc train (FCF >) | naive MAE | RF MAE | khoảng cách |
|---|---|---|---|
| 0.3 | 4.482 | 4.221 | 0.261 |
| 0.4 | 4.345 | 4.083 | 0.262 |
| 0.5 | 4.155 | 3.902 | 0.253 |
| 0.6 | 3.883 | 3.644 | 0.240 |
| 0.7 | 3.512 | 3.255 | 0.257 |

Con số tuyệt đối đi từ 4.22 xuống 3.26 trông như cải thiện 23%. Khoảng cách thật thì phẳng.

### Kết luận và quy tắc rút ra

1. **Mẫu số chính là naive**, vì nó độc lập với đặc trưng và mô hình, và vì nó **tự hiệu chỉnh theo độ dài set** (xem §9).
2. **Mọi bảng báo ba cột: naive, bộ đếm, mô hình** (quy tắc từ §4, áp ngược về mọi bảng cũ).
3. **Khi dự đoán một tỉ số, phải dự đoán cả tử lẫn mẫu.** Vi phạm quy tắc này làm sai hai dự đoán được ghi lại ở §9 và §6.
4. Chỉ tiêu tuyệt đối **rút khỏi vai trò tiêu chí quyết định**, không phải bị hạ. Lý do: RMSE(FCF) tuyệt đối phụ thuộc cơ học vào độ dài set.

### Trạng thái
**KHOÁ.** Chuyển nguyên vẹn sang WP4 và sang mọi dự án khác.

---

## §4. MÔ HÌNH CÓ HƠN MỘT BỘ ĐẾM REP KHÔNG

### Hỏi gì
Thiết bị biết người tập vừa xong rep thứ mấy (IMU đếm) và đang tập bài gì (người dùng chọn). Một bảng tra `E[FCF | k, cơ]` chạy được trên ESP32 với vài trăm byte. Nếu nó ngang hoặc hơn mô hình sEMG thì phần sEMG của thiết bị không có lý do tồn tại.

Đây là **phiên bản định lượng của phản biện chí mạng** "mô hình chỉ đang học đếm rep". Nhánh control nhãn xáo chỉ trả lời câu dễ (không rò rỉ vị trí); nó không chứng minh sEMG hơn được một bộ đếm.

### Tiền sử phải khai: bộ đếm đã từng chạy, và bị gọi nhầm tên

`context_handoff_sEMG_project_v2.md` §3.7 (v1, GT1, 12 cơ, LOSO) ghi một phép thử dùng RF chỉ trên `rep_idx` và `elapsed_time_s`, không sEMG, cho **RMSE 20.02%**. Mô hình sEMG cùng thời điểm đạt 26.92%. Nhóm khi đó gọi đây là **"leakage"** và loại hai biến khỏi tập đặc trưng.

**Cập nhật kết luận, không sửa lịch sử:** nhãn "leakage" là sai. Cả k lẫn thời gian đã trôi đều có sẵn trên thiết bị lúc suy luận, nên không rò rỉ gì. Phép thử đó chính là **bộ đếm**, và nó đã thắng mô hình sEMG 6.9pp. Quyết định loại k khỏi tập đặc trưng vẫn đúng cho mục đích đo thông tin sEMG thuần. Nhưng con số 20.02% chưa bao giờ được đặt cạnh headline, trong nhiều tháng.

### Đã thử gì

v2b, GT2, 12 cơ, 10 318 hàng, LOSO 13 fold. Fallback: count_k 32/10 318 (0.3%), count_k_muscle 487 (4.7%).

| cấu hình | đầu vào | RMSE [CI 95%] | hơn naive [CI 95%] |
|---|---|---|---|
| naive | — | 27.76 [27.59, 27.93] | 0 |
| count_k | k | 21.34 [20.45, 22.29] | 23.14 [19.79, 26.34] |
| **count_k_muscle** | k, cơ | **19.41 [18.15, 20.70]** | **30.10 [25.29, 34.68]** |
| **G12** (headline) | 36 cột sEMG | 24.33 [23.54, 25.11] | 12.34 [9.57, 15.02] |
| G12+k | 36 cột + k | 20.85 [19.54, 22.18] | 24.88 [20.19, 29.57] |
| G12+k_ctrl | 36 cột **xáo** + k | 21.35 [20.54, 22.22] | 23.08 [20.11, 25.95] |

Họ H-COUNT (m = 3, Holm step-down), expected_sign dương cả ba:

| | so sánh | delta | p | phán quyết |
|---|---|---|---|---|
| H1 | count_k_muscle − G12 | **−4.93 [−6.54, −3.26]** | 0.0007 | **REVERSED** |
| H2 | count_k_muscle − G12+k | **−1.45 [−2.39, −0.48]** | 0.0215 | **REVERSED** |
| H3 | G12+k_ctrl − G12+k | +0.50 [−0.25, +1.30] | 0.54 | **INCONCLUSIVE** |

G12 tốt hơn bộ đếm ở **1/13 fold**. G12+k so với bộ đếm cùng thông tin (chỉ k) là −0.48 [−1.46, +0.41], cũng không hơn.

### Sai ở đâu
- Dự đoán khai trước cho H2 và H3 đều sai về chiều. Phần đánh giá "sEMG thêm được 1–3pp trên nền k" quá lạc quan.
- Dự đoán "count_k_muscle nằm trong ±1pp quanh count_k" sai: cột cơ cho bộ đếm thêm 1.93pp [1.03, 2.75], 12/13 fold. **Cơ là biến thay thế cho N_total**, và đây là cơ chế làm sai thêm hai dự đoán nữa ở §6 và §8.

### Kết luận
**Trên Zenodo, ở điều kiện triển khai bình thường, không có cấu hình sEMG nào của nhóm hơn một bảng tra theo (k, cơ).** Đây là kết luận K1.

Cách phát biểu bắt buộc cho H3: "không phân biệt được với sEMG xáo trộn khi đã có k". **Không bao giờ** viết "sEMG không mang thông tin".

### Trạng thái
**KHOÁ.** Hệ quả áp ngược về quá khứ: mọi bảng từ đây báo ba cột naive / bộ đếm / mô hình, kể cả mục validation Zenodo trong bài.

---

## §5. THÔNG TIN sEMG NẰM Ở ĐÂU TRONG SET

### Hỏi gì
H3 cho +0.50pp [−0.25, +1.30] ở mức gộp. Con số đó **tương thích với hai giả thuyết khác nhau**:
- **Dồn:** hiệu ứng lớn nằm gọn trong 20% rep cuối, bằng 0 ở phần còn lại. Số học: nếu bin cuối (w ≈ 0.21, RMSE ≈ 20) có Δ = +2.5pp và bốn bin kia có Δ = 0, thì ΔRMSE gộp ≈ +0.50pp.
- **Phẳng:** sEMG đóng góp một lượng nhỏ đều ở mọi vùng.

Sinh lý dự đoán chiều dồn, và vùng gần failure đúng là vùng ứng dụng của RIR. Hai giả thuyết này phân biệt được, và chưa ai phân biệt.

### Đã thử gì

Phân tầng theo 5 bin FCF (v2b, GT2, 12 cơ; 1 667 / 2 152 / 2 141 / 2 153 / 2 205 hàng):

| cấu hình | (0,.2] | (.2,.4] | (.4,.6] | (.6,.8] | (.8,1] | gộp |
|---|---|---|---|---|---|---|
| naive | 40.73 | 23.14 | **6.24** | 18.50 | 38.34 | 27.76 |
| count_k | 19.06 | 19.66 | 14.24 | 16.66 | 30.03 | 21.34 |
| count_k_muscle | 11.94 | 15.41 | 16.44 | 17.99 | 26.92 | 19.41 |
| G12 | 28.87 | 21.50 | 13.41 | 18.54 | 33.17 | 24.33 |
| G12_ctrl | 40.94 | 23.47 | 6.60 | 18.40 | 38.26 | 27.84 |
| G12+k | 17.71 | 19.27 | 17.03 | 17.49 | 26.86 | 20.85 |
| G12+k_ctrl | 19.04 | 19.78 | 15.47 | 17.07 | 28.87 | 21.35 |

Hiệu XÁO − THẬT trong từng bin (dương = sEMG thật có ích):

| bin | không có k | có k |
|---|---|---|
| (0, .2] | **+12.07 [+10.23, +13.93]**, 13/13 | +1.33 [−0.54, +2.96], 9/13 |
| (.2, .4] | +1.97 [−0.21, +4.34], 8/13 | +0.51 [−1.20, +2.10], 7/13 |
| (.4, .6] | **−6.81 [−8.39, −5.44]**, 0/13 | **−1.56 [−2.53, −0.54]**, 3/13 |
| (.6, .8] | −0.14 [−2.31, +1.84], 6/13 | −0.42 [−1.88, +1.26], 4/13 |
| (.8, 1] | **+5.09 [+2.10, +7.98]**, 10/13 | **+2.01 [+0.28, +3.79]**, 8/13 |

### Sai ở đâu — phép đo này HỎNG, và đây là chỗ đáng học nhất

Khai trước có ghi: "RMSE tuyệt đối không so được giữa các bin, nhưng hiệu thật−xáo trong cùng bin thì đọc được, vì nhiễu chọn lọc chung cho hai nhánh."

**Vế thứ hai sai.** Dòng naive nói hết: naive đoán trung bình ≈ 0.53, nên nó gần như hoàn hảo ở bin giữa (6.24) và tệ nhất ở hai bin ngoài (40.73 và 38.34). Vì vậy **bất kỳ** thông tin nào kéo dự đoán ra khỏi trung bình đều làm RMSE tốt lên ở bin ngoài và tệ đi ở bin giữa, bất kể thông tin đó dồn ở đâu. Chữ ký này là hình chữ U, và đó chính xác là cái đo được ở cả hai nhánh.

Nghĩa là **P2 không phân biệt được "dồn" với "phẳng"**. Δ dương ở bin cuối là điều một tín hiệu phẳng cũng tạo ra. Đây là khiếm khuyết thiết kế, và nó được ghi lại thay vì sửa phần khai trước sau khi đã thấy số.

**Phần duy nhất còn đọc được:** so hai bin ngoài với nhau, vì chúng cách trung bình xấp xỉ bằng nhau (naive 40.73 so với 38.34). Không có k: bin đầu **+12.07** so với bin cuối **+5.09**.

### Kết luận
Giả thuyết "hiệu ứng dồn vào 20% rep cuối" **không được ủng hộ**. Nếu tín hiệu sEMG dồn ở đâu thì là ở **đầu set**, không phải gần failure. Cách đọc cơ học: đặc trưng neo N1 so với 3 rep đầu, nên rep ngay sau cửa sổ neo còn "giống baseline" và mô hình nhận ra "đang ở đầu set" rất tốt. Đó là **thông tin về vị trí trong set**, không phải về trạng thái mỏi.

S3 (bin cuối, có k) INCONCLUSIVE, p = 0.0803.

### Bài học thiết kế, quan trọng hơn kết quả
**Khi muốn hỏi "hiệu ứng nằm ở vùng nào", ưu tiên thiết kế giữ nguyên tập hàng được chấm và chỉ đổi tập train**, thay vì cắt bin theo chính biến mục tiêu. Bảng RIR ở §8 là ví dụ của thiết kế đúng: test cố định 1 409 hàng qua cả ba mức lọc.

### Trạng thái
**KHOÁ, âm tính.** Vào bài như một phép đo âm tính kèm lý do thiết kế, không như một kết quả.

---

## §6. ĐỘ BỀN TRƯỚC DỊCH CHUYỂN PHÂN BỐ ĐỘ DÀI SET

### Hỏi gì
Sau §4, câu hỏi không còn là "sEMG có hơn bộ đếm không" (đã trả lời: không). Câu hỏi là: **có vùng nào bộ đếm gãy mà sEMG không gãy không.** Bộ đếm mạnh nhất khi N_total ổn định; nó phải yếu nhất khi N lệch khỏi thói quen.

### Đã thử gì

Chia 141 trial thành ba dải theo tam phân vị N_total. Lồng LOSO × bỏ dải: train = {subject ≠ s} ∩ {dải ≠ C}, test = {subject = s} ∩ {dải = C}. Chọn nhóm mRMR chạy lại trong từng dải test. Cỡ train 3 188–8 859 hàng.

| dải | N_total | #trial | #hàng |
|---|---|---|---|
| S | 12–35 | 47 | 1 100 |
| M | 36–78 | 47 | 2 508 |
| L | 79–376 | 47 | 6 710 |

RMSE (v2b, GT2):

| cấu hình | dải S | dải M | dải L | gộp |
|---|---|---|---|---|
| naive | 26.22 | 27.35 | 28.43 | 27.88 |
| count_k | 40.52 | 28.89 | 33.30 | 33.03 |
| count_k_muscle | 27.85 | 29.91 | 31.16 | 30.84 |
| RF_k | 40.52 | 28.89 | 34.75 | 34.35 |
| **G12** | 27.86 | **23.23** | 26.09 | **25.27** |
| G12_ctrl | 26.23 | 27.38 | 28.59 | 27.98 |
| G12+k | 38.07 | 27.40 | 33.09 | 32.44 |

"Hơn naive", mẫu số là naive của chính dải đó:

| cấu hình | dải S | dải M | dải L | **gộp** |
|---|---|---|---|---|
| count_k_muscle | −6.20% | −9.39% | −9.60% | **−10.62%** |
| G12 | −6.25% | +15.06% | +8.21% | **+9.36%** |
| G12_ctrl | −0.02% | −0.11% | −0.56% | −0.10% |

Họ H-SLICE (m = 3, Holm):

| | hiệu | p | phán quyết |
|---|---|---|---|
| **S2** | count_k_muscle(gộp) − G12(gộp) = **+5.57 [+4.2, +6.8]** | 0.0002 | **CONFIRMED** |
| S3 | (bin cuối, xem §5) = +2.01 | 0.0803 | INCONCLUSIVE |
| S1 | naive(S) − G12(S) = **−1.64 [−4.6, +1.3]** | 0.5417 | INCONCLUSIVE, **ngược chiều** |

### Kết luận
**Câu trả lời là CÓ, ở mức gộp.** Bộ đếm mất **toàn bộ** lợi thế và tụt xuống dưới naive (+30.10% → −10.62%), còn G12 giữ được ba phần tư (+12.34% → +9.36%). Nhánh xáo bằng naive đến từng phần trăm ở cả ba dải, nên phần G12 giữ được là thông tin sEMG thật.

Đây là kết luận K2, và nó đứng bằng một cặp số không phụ thuộc mô hình: bộ đếm dưới naive, sEMG trên naive, cùng một tập hàng.

### Ba ràng buộc, phải in cùng bảng

1. **Dải S — dải giống WP4 nhất — là dải sEMG hỏng.** G12 27.86 so với naive 26.22, kém naive 6.25%, và kém cả nhánh xáo của chính nó. S1 ngược chiều. Set WP4 dự kiến 6–20 rep, còn ngắn hơn dải S. *(Xem §7: nguyên nhân đã tìm được, và nó đổi cách phát biểu rủi ro này.)*
2. **Gần nửa cú sập của bộ đếm ở dải L là ép cơ học:** 47.5% hàng test không có ô tra và phải lùi về naive (count_k), 53.4% với count_k_muscle. Cặp số sạch là **dải M**, nơi count_k có 0% lùi mà vẫn kém naive 5.62%, còn G12 hơn naive 15.06%.
3. **Dải trộn nặng với cơ:** 18/20 trial Biceps ở dải L, 20/23 trial Deltoid Medius ở dải S. Bỏ một dải gần như bỏ luôn một số cơ. Không tách được trên Zenodo; thuộc phần Limitations.

### Sai ở đâu (dự đoán: 2 đúng / 4 sai)
- Dự đoán "count_k_muscle(S) ≥ 33 và tệ hơn naive(S)": **sai**, kết quả 27.85. Cơ chế được suy ra thì đúng (count_k ở dải S là 40.52, kém naive 54.5%), nhưng cấu hình được dự đoán có **hai** đầu vào, và đầu vào thứ hai mang thông tin về dải nên cứu bảng tra. **Lại là chuyện dự đoán một phần rồi gọi đó là dự đoán cho cả cấu hình.** Lần trước phần bị bỏ quên là mẫu số; lần này là một cột đầu vào.
- Lập luận "nếu là sinh lý set ngắn thì dải L phải tốt nhất" **không phân biệt được hai giả thuyết**, vì cơ chế neo nhiễm mỏi cũng đơn điệu theo N. Thứ tự đo được M > L > S thì không đơn điệu, và lời giải thích khả dĩ cho M > L là cỡ train (bỏ dải L còn ~3 200 hàng, bỏ dải S còn ~8 900, chênh 2.8 lần). Lập luận đúng chiều là: **dải S có tập train lớn nhất mà vẫn hỏng.**

### Kết quả phụ đáng ghi
Dưới dịch chuyển dải, thêm k vào mô hình sEMG là **có hại** (G12+k 32.44 so với G12 25.27). Và ở chính điều kiện đó, sEMG thật lại hơn sEMG xáo trên nền k: +0.99 [+0.6, +1.5] gộp, +1.92 [+0.6, +3.3] ở dải S. Cách đọc: khi k còn dự đoán được thì nó nuốt hết vai trò của sEMG; khi k mất tác dụng thì sEMG lộ ra. Mô tả, không nằm trong họ, **không lật H3**.

### Trạng thái
**KHOÁ.** S2 CONFIRMED không khôi phục headline FCF, không lật H1–H3 (đo ở điều kiện triển khai bình thường), không gỡ quy tắc ba cột. Chuyển sang WP4: A10 (train 60+75%, test 85% 1RM) đo đúng thứ mà phép bỏ dải chỉ đo được lẫn lộn với cơ, vì mức tải là biến thí nghiệm có kiểm soát.

---

## §7. NEO LẤY TỪ ĐÂU, VÀ ĐỘ PHỦ CỦA NÓ

### Hỏi gì
Vì sao G12 hỏng ở dải S? Bốn cơ chế cạnh tranh: cơ bị bỏ, sinh lý set ngắn, cỡ train, và **neo nhiễm mỏi**.

Cơ chế thứ tư: neo lấy từ rep 1–3 của chính trial, nên ở trial ngắn, ba rep "chưa mỏi" đó đã đi được một phần đáng kể quãng đường tới failure.

| N_total | neo phủ FCF |
|---|---|
| 376 (dải L) | 0.003–0.008 |
| 55 (trung vị) | 0.018–0.055 |
| 35 (đầu dải S) | 0.029–0.086 |
| 12 (cuối dải S) | 0.083–**0.25** |

Nếu neo nhiễm mỏi thì z-score và ratio so với nó **sai hướng**, tệ hơn nhiễu. Khớp với việc G12(S) kém chính nhánh xáo của nó 1.64pp.

### Đã thử gì

**Điểm mấu chốt của thiết kế: chạy LOSO thường, KHÔNG bỏ dải.** Khi mọi dải đều có trong train thì cơ không bị bỏ, nên confound dải × cơ biến mất gần hết.

**Phép A — hình dạng của mỏi theo FCF** (z của `MNF_mean` trong trial, trung vị theo decile):

| decile | .05 | .15 | .25 | .35 | .45 | .55 | .65 | .75 | .85 | .95 |
|---|---|---|---|---|---|---|---|---|---|---|
| z trung vị | 0.91 | 0.66 | 0.42 | 0.16 | 0.10 | −0.11 | −0.32 | −0.50 | −0.62 | −0.70 |
| % tổng dịch | 0 | 16 | 31 | 47 | 51 | 63 | 76 | 88 | 95 | 100 |

**Tại FCF = 0.25 đã xảy ra 30.7% tổng dịch chuyển phổ** (tuyến tính sẽ cho 25%). Cửa sổ neo của một trial 12 rep kết thúc đúng ở FCF = 0.25.

**Phép B — lợi ích của neo theo độ phủ** (LOSO thường, v2b, GT2). `G12_raw` = đúng 12 nhóm đã chọn nhưng chỉ dùng 12 cột thô; `G12` = 36 cột neo. Cùng learner, cùng hàng, cùng nhóm.

| dải | phủ 3/N | naive | count_k | count_k_cơ | G12_raw | G12 | **lợi ích của neo [CI]** | G12 hơn naive |
|---|---|---|---|---|---|---|---|---|
| S | 0.119 | 26.10 | 30.23 | **20.39** | 26.64 | 24.95 | **+1.69 [−1.45, +3.56]** | +4.42% |
| M | 0.056 | 27.33 | 19.48 | 18.33 | 27.31 | 21.82 | **+5.49 [+4.31, +6.69]** | +20.19% |
| L | 0.024 | 28.26 | 19.25 | 17.56 | 28.15 | 24.23 | +3.92 [+1.22, +4.70] | +14.24% |

Hồi quy lợi_ích ~ độ_phủ 3/N: **−30.61 [−82.67, +1.66]** có biến giả cơ; **−30.83** khi không kiểm soát cơ. Hai con số gần trùng nhau, nên quan hệ này **không phải do cơ**.

### Kết luận — cơ chế đúng, nhưng giải thích ít hơn tưởng

**Ba điểm ủng hộ:**
1. Độ nhiễm của neo là thật và lớn, biến thiên khoảng 30 lần giữa hai đầu dải N.
2. Lợi ích của neo sụt từ +5.49pp xuống +1.69pp, CI của dải S chứa 0. Kiểm soát cơ không đổi hệ số.
3. Ở dải S, cột thô còn **tệ hơn naive** (26.64 so với 26.10), nên toàn bộ 4.42% mà G12 hơn naive đến từ việc neo. Nếu dải S có mức lợi ích của dải M thì G12(S) sẽ ≈ 21.2, tức ≈ 19% hơn naive, ngang dải M và L. Thiếu hụt của neo giải thích gần trọn khoảng cách S ↔ M.

**Ba điểm làm hẹp kết luận:**
1. **CI của hệ số hồi quy chứa 0.** Với 141 trial và 13 cụm, đây là bằng chứng gợi ý, không phải khẳng định.
2. **Dải S dưới LOSO thường KHÔNG hỏng** (G12 24.95, hơn naive 4.42%). Cùng những hàng đó, dưới bỏ dải, G12 = 27.86 và kém naive. Vậy cú sập ở §6 **không** do neo nhiễm mỏi một mình. Đúng hơn là một **tương tác**: neo nhiễm mỏi làm phân bố đặc trưng phụ thuộc N, nên khi train hoàn toàn không có trial ngắn thì mô hình không có gì để khớp.
3. **Sửa neo là cần, không đủ.** Ngay cả với LOSO thường, ở dải S bộ đếm biết cơ vẫn hơn hẳn: 20.39 so với 24.95, và so với ≈ 21.2 nếu neo sạch.

**Quan sát phụ:** ở dải S, count_k (chỉ biết k) là 30.23, **tệ hơn naive**, ngay cả khi trial ngắn có trong train. Cùng một k ứng với FCF rất khác nhau khi N khác nhau. Cột cơ cứu nó về 20.39 vì cơ là biến thay thế cho N. Cùng cơ chế đã làm sai dự đoán ở §6.

### Sai ở đâu (về phía đề xuất phép kiểm)
- Đề xuất ban đầu là quét baseline_n = 2 và 1. **Không hợp lệ:** với n = 2, σ mẫu chỉ có một bậc tự do (σ = |x₁−x₂|/√2) nên z nổ khi hai rep gần nhau; với n = 1, σ không xác định. Thêm nữa, GT2 chấm các rep k > baseline_n, nên đổi baseline_n **đổi luôn tập hàng được chấm** và con số 27.86 không còn so được với gì.
- Ngoại suy hệ số −30.61 tới độ phủ 0.50 (cho ≈ −14.6pp) đã bị **rút khỏi kết luận**. Lý do: lợi ích của neo bị chặn dưới một cách tự nhiên (xấu nhất thì neo thành nhiễu và mô hình lùi về mức cột thô, tức lợi ích tiến về 0, không đi xuống âm vô hạn). Ba điểm dữ liệu thật có là +3.92 / +5.49 / +1.69, không đơn điệu, điểm giữa cao nhất — hệ số tuyến tính là tóm tắt rất thô. Giữ lại đúng phát biểu về **chiều**.

### Hệ quả cho WP4 — đây là lập luận định lượng mạnh nhất cho phương án A

Set WP4 dài 6–20 rep. Với neo trong set (phương án B), độ phủ 3/N là **0.15–0.50**, tức **vượt ra ngoài** đầu xấu nhất quan sát được trên Zenodo (0.25). Không có cách nào để một neo phủ nửa quãng đường tới failure sạch hơn một neo phủ một phần tư, và ở một phần tư thì lợi ích đã không phân biệt được với 0.

**Phương án B không phải là "hy sinh A10"; nó được dự báo là làm hỏng chính bộ đặc trưng.**

### Rủi ro §6.1 viết lại, ba vế phải đi cùng nhau

1. **Với neo trong set**, set ngắn là nơi sEMG yếu nhất, và nguyên nhân đo được là độ phủ của neo.
2. **Phương án A dùng neo ngoài set**, độ nhiễm không phụ thuộc N, nên cơ chế hỏng này không áp dụng, và tầng tương tác cũng không áp dụng.
3. **Phần không được nới:** ngay cả khi neo sạch, ở dải ngắn nhất bộ đếm biết bài tập vẫn hơn sEMG. **Rủi ro NO-GO trên WP4 không giảm nhờ kết quả này**; cái giảm là rủi ro chọn sai giao thức neo.

### Trạng thái
**KHOÁ.** Phương án A đã chọn. Chưa khoá: mức tải neo, nhịp, biên độ, thời gian nghỉ giữa set neo và working set; và ngưỡng kiểm σ của set neo bằng dữ liệu buổi 0 (phải ghi vào note **trước** buổi 0).

---

## §8. RIR VÀ HIỆU ỨNG TRẦN

### Hỏi gì
RIR (reps in reserve) là đại lượng người dùng thật sự cần. Nó cũng là **tiêu chí quyết định mới cho WP4** (§9). Câu hỏi: mô hình ước lượng được RIR đến mức nào, và so với cái gì.

### Vấn đề trần, và nó làm hỏng con số đầu tiên thế nào

`RIR_clipped = min(N_total − rep_idx, 10)`. Trên Zenodo, **86.9%** giá trị chạm trần 10 (v1); dưới v2b/GT2 còn 1 409/10 318 hàng có RIR < 10, tức 86.3% chạm trần.

Hệ quả: MAE toàn dải trông rất thấp (1.31 rep, LR; 1.38, RF) nhưng R² **âm**. Mô hình không học được gì thật; nó đoán trần.

Đã thử hạ trần xuống 5: **tệ hơn** (93.4% đóng băng, R² = −0.226). Loại hướng này.

### Đã thử gì — bảng có cột bộ đếm (v2b, GT2, test cố định 1 409 hàng)

MAE tính bằng rep. Test **không đổi** qua ba mức lọc; chỉ tập train đổi. Đây là thiết kế đúng mà §5 thiếu.

| lọc train | naive | count_k | count_k_cơ | G12 | G12+k |
|---|---|---|---|---|---|
| không | 4.752 | 4.660 | **4.222** | 4.355 | 4.288 |
| FCF > 0.5 | 4.159 | **3.943** | 3.973 | 3.864 | 3.735 |
| FCF > 0.7 | 3.514 | **3.415** | 3.600 | 3.256 | 3.241 |

Hiệu ghép cặp theo subject, CI cluster bootstrap. Dấu `*` = CI không chứa 0.

| lọc train | count_k − G12 | count_k_cơ − G12 | count_k − G12+k | count_k_cơ − G12+k | naive − G12 |
|---|---|---|---|---|---|
| không | **+0.305 [+0.116, +0.490]** * | −0.133 [−0.362, +0.094] | **+0.372 [+0.187, +0.560]** * | −0.066 [−0.299, +0.169] | +0.397 * |
| FCF > 0.5 | +0.079 [−0.130, +0.286] | +0.109 [−0.106, +0.335] | **+0.208 [+0.066, +0.355]** * | **+0.238 [+0.042, +0.436]** * | +0.295 * |
| FCF > 0.7 | +0.159 [−0.067, +0.380] | **+0.344 [+0.069, +0.622]** * | **+0.174 [+0.042, +0.308]** * | **+0.358 [+0.125, +0.593]** * | +0.258 * |

Tỉ lệ hàng test phải lùi: count_k 0.7% → 1.1% → 1.6%; count_k_cơ 5.9% → 9.9% → **20.4%**.

### Kết luận — bốn điều, không cùng chiều

1. **So với bộ đếm chỉ biết k, mô hình sEMG thắng ở mức không lọc train: +0.305 rep, CI sạch, 11/13 fold.** Đây là lần đầu trong cả dự án sEMG thắng một bộ đếm với CI sạch. Nó nói sEMG **có** mang thông tin RIR ngoài số rep.
2. **Cột cơ xoá gần hết lợi thế đó.** count_k_cơ hơn count_k 0.438 rep [0.308, 0.610], 0/13 fold ngược. Mà cơ chính là tương tự của "mức tải / bài tập" trong tiêu chí WP4, nên phép so đúng theo tiêu chí đã chốt là cột thứ hai, và ở đó mô hình **không** thắng khi không lọc train.
3. **count_k_cơ xấu đi khi lọc train chặt vì thiếu ô, không vì thông tin.** Ở FCF > 0.7 nó tệ hơn cả naive (3.600 so với 3.514), với 20.4% hàng phải lùi.
4. **G12+k thắng count_k ở cả ba mức lọc, và thắng count_k_cơ khi có lọc train.** Ngoại lệ: không lọc train, so với count_k_cơ là −0.066 [−0.299, +0.169].

**K3 ra đời từ điểm 1 và 2 đọc cùng nhau:** thông tin mà sEMG mang về RIR gần failure gần như trùng với thông tin "đây là bài tập nào". Không phải sEMG vô dụng, mà phần nó mang đã có sẵn trong một biến rẻ hơn nhiều. Cơ chế này giải thích luôn H3 INCONCLUSIVE (§4), count_k_cơ cứu bảng tra ở dải S (§6, §7), và +12.07pp ở đầu set (§5). Bốn kết quả rời rạc, một cơ chế.

### Cách đọc đã bị bác bỏ
"Thông tin sEMG cho vùng gần failure bị loãng khi train trộn rep sớm" **không được ủng hộ**. Xu hướng đơn điệu −0.133 → +0.079 → +0.159 chỉ xuất hiện khi đối thủ là count_k_cơ. Với count_k (tỉ lệ lùi ổn định), dãy là **+0.305 → +0.079 → +0.159**, không đơn điệu và lớn nhất khi **không** lọc.

### Về đầu dual-head (N2) — chưa có kết quả dùng được

Các lần chạy WP2 trên Colab/Kaggle, cùng bộ F1_ZSCORE, window = 5:

| mô hình | FCF RMSE | RIR near-failure MAE |
|---|---|---|
| P2 (1D-CNN + GRU), λ = 0.5 | 28.83 ± 2.04 | 4.89 ± 0.40 |
| P1 (MLP, không window), tốt nhất | 28.03 | 5.14–5.17 |
| Hybrid (hai luồng tách) | 28.95 ± 2.26 | 4.88 ± 0.41 |
| **RF baseline WP1, cùng bộ đặc trưng** | **26.92** | — |

Cả ba kiến trúc deep đều **thua RF**. Phát hiện bất đối xứng: P1 thắng P2 trên FCF, P2 thắng P1 trên RIR. Giả thuyết clipping gradient đã bị loại trừ bằng log norm theo luồng (0.29–1.1, dưới ngưỡng 5.0, nên clipping chưa từng kích hoạt). Sensitivity 3 seed cho P1: spread chỉ 0.16pp.

**Nợ kỹ thuật chưa trả:** nested LOSO (early stopping theo subject validation nội bộ thay vì theo train loss) đã quyết định nhưng chưa xác nhận đã chạy. **Mọi con số P1/P2 ở trên không được đưa vào bản thảo trước khi việc đó được xác nhận.**

**Hình bằng chứng cốt lõi của N2 (ablation A2: sai số RIR theo bin FCF, single-head so với dual-head) chưa được làm.** Không có nó thì N2 chỉ là một kiến trúc, không phải một đóng góp.

Bland–Altman cho RIR: bias hệ thống **−2.647 rep** (mô hình dự đoán vượt RIR). Điểm nguy hiểm nằm ở **đuôi LoA dưới** (mô hình dự đoán thiếu RIR, gây dừng sớm), không phải ở chiều của bias. Loss bất đối xứng sẽ dịch bias nhưng không thu hẹp LoA.

### Trạng thái
**Bảng RIR: KHOÁ.** **N2: MỞ, và là nợ lớn nhất còn lại của WP2.**

---

## §9. TIÊU CHÍ GO/NO-GO: PHẠM VI, LOẠI ĐẠI LƯỢNG, MỨC

### Hỏi gì
Kế hoạch có **hai** con số 15% khác nhau, và trong nhiều tháng chúng bị nhầm lẫn với nhau.

| | (a) mốc go/no-go tháng 4 | (b) chỉ tiêu Phần 8.1 |
|---|---|---|
| đại lượng | cải thiện **tương đối** của N1 | RMSE(FCF) **tuyệt đối** |
| ngưỡng | ≥ 15% so với baseline | < 15% |
| dữ liệu | WP2, **dữ liệu công khai** | bài tạp chí, dữ liệu thật |
| mẫu số | baseline tái hiện [C1] (12 cột) | so với [C1] 20.8% |
| được hiệu chỉnh? | không có điều khoản | có, "sau khi có kết quả WP2" |

### (a) Mốc tháng 4 — NO-GO

Phép đo **đúng chữ kế hoạch** (v2b, GT2, 12 cơ, 12 cột F0 gốc, z-score neo trên chính 12 cột đó) chưa từng được chạy cho đến 2026-09-13. Mọi bảng GT2 trước đó dùng F0 54 cột.

| cấu hình | #cột | RMSE thật | RMSE control | hơn naive [CI 95%] |
|---|---|---|---|---|
| naive | — | 27.76 | 27.76 | 0 |
| **F0_12** (baseline [C1]) | 12 | **27.72** | 27.81 | **0.13 [−2.01, +2.52]** |
| **F1_12** (N1 z-score) | 12 | **26.90** | 27.85 | **3.09 [+1.64, +4.50]** |
| F0_54 (tham chiếu) | 54 | 27.14 | 27.76 | 2.25 |
| F1_ZSCORE_54 | 54 | 25.40 | 27.83 | 8.50 |
| G12 v2b | 36 | 24.33 | — | 12.34 |

**GO_lit = 2.97%, CI [0.39, 5.22].** Control −0.12%. H-LIT INCONCLUSIVE (p = 0.057). Cận trên cách xa 15%, nên kết luận không phụ thuộc cách đọc.

**Kết quả quan trọng nhất trong bảng không phải GO_lit.** Đó là **F0_12 = 27.72 so với naive 27.76, hơn naive 0.13% với CI chứa 0**: bộ đặc trưng của [C1], chạy subject-independent, không phân biệt được với việc không biết gì. Đây là bằng chứng định lượng cho khe hở khoa học của bài báo, và chính [C1] viết ra lý do của mình: *"We developed subject-specific ML models rather than a single model across all participants because inter-subject variability in EMG features and fatigue progression patterns is high."*

**Phát biểu chính xác** (đã đọc Methods [C1] từ văn bản gốc):
- **Được nói:** trên một dataset công khai, bốn đại lượng mà [C1] sử dụng, dù để thô hay neo, nằm ở hoặc sát sàn naive khi đánh giá subject-independent.
- **Chưa được nói:** "pipeline của [C1] sụp khi bỏ subject-specific". Nhóm chưa chạy pipeline của họ (họ dùng % thay đổi tương đối so với chu kỳ đầu, sau chuẩn hoá MVC), và hai bên khác dataset.

### Quy đổi [C1] sang "hơn naive" — dòng cho Bảng I

[C1]: 10 người, 60 trial, cobot lateral 0.1 Hz, **23.3 ± 6.9 và 24.2 ± 7.6 chu kỳ** đến mỏi, LOTO 6 fold subject-specific, không nêu việc loại chu kỳ đầu.

Với N ≈ 23 và chấm mọi chu kỳ, naive ≈ 28.84%:

| mô hình [C1] (subject-specific) | RMSE | hơn naive ≈ |
|---|---|---|
| CNN | 20.8 ± 4.3 | **27.9%** |
| RF | 23.3 ± 3.8 | 19.2% |
| XGBoost | 24.8 ± 4.5 | 14.0% |
| LR | 26.9 ± 6.1 | 6.7% |
| *nhóm, G12 chỉ sEMG, subject-independent, Zenodo* | *24.33* | ***12.34%*** |
| *nhóm, bộ đếm (k), cùng điều kiện* | *21.34* | *23.14%* |
| *nhóm, bộ đếm (k, cơ), cùng điều kiện* | *19.41* | ***30.10%*** |

**Điều khó chịu phải ghi:** bộ đếm (k, cơ) của nhóm, subject-independent, hơn naive 30.1%, cao hơn mức quy đổi của CNN [C1] dù CNN là subject-specific. Đây không phải phát biểu về [C1] (khác dữ liệu, khác tác vụ). Nhưng **[C1] không báo bộ đếm**, và với N ≈ 23 ± 7 trong từng người, một bộ đếm subject-specific nhiều khả năng rất mạnh.

### Mô phỏng nhãn WP4 — tiêu chí cũ không đo đúng thứ cần đo

Mô phỏng **chỉ nhãn** (N_total và FCF = k/N), không mô phỏng tín hiệu, không dùng dữ liệu thật. 3 kịch bản × 500 cohort × 24 subject × 12 set.

naive trong một set, theo N cố định:

| N_total | A (mọi rep) | B2 (k ≥ 3) | B3 (k ≥ 4) |
|---|---|---|---|
| 60 | 28.86 | 27.90 | 27.42 |
| 20 | 28.83 | 25.94 | 24.49 |
| 10 | 28.72 | 22.91 | 20.00 |
| 6 | 28.46 | 18.63 | 13.61 |
| 5 | 28.28 | 16.33 | 10.00 |

**Dưới phương án A, naive gần như không phụ thuộc N_total** (28.3–28.9% với mọi N ≥ 5). Dưới B thì nó sụp theo N, và đó là lý do độc lập, mạnh hơn cả lý do "F0 không ổn định", để chọn naive làm mẫu số: **naive là mẫu số duy nhất tự hiệu chỉnh theo độ dài set**.

Bộ dự đoán không dùng sEMG, tầng gộp, kịch bản TRUNG TÂM:

| phương án | naive_load | count_k | count_k_load | cải thiện count_k_load [2.5, 97.5] |
|---|---|---|---|---|
| A | 28.74 | 18.06 | 12.70 | **55.8% [51.6, 59.7]** |
| B3 | 21.93 | 18.82 | 13.50 | 38.4% |
| B3, N ≥ 10 | 22.88 | 12.30 | 10.95 | 52.1% |

**R1 KÍCH HOẠT ở mọi phương án và mọi kịch bản.** Một bộ dự đoán chỉ biết k và mức tải hơn naive **55.8%**, tức vượt ngưỡng 15% gần bốn lần, mà không dùng sEMG. Ngay cả chỉ đếm rep, không biết tải, cũng hơn 37%.

**R3 KÍCH HOẠT.** Dưới B3 với N ≥ 10, chỉ **1.5% [0, 4.2]** số set 85% 1RM còn lại. A10 không khả thi dưới phương án B.

**A10 là nơi đếm rep thất bại:** dưới A, luật đếm học từ 60+75% áp sang 85% còn tệ hơn naive **−18.2% [−26.8, −9.4]**. Đây chính là phép thử "mô hình không chỉ học đếm rep" mà kế hoạch đặt ra. *(Lưu ý: count_k là bộ đếm đơn giản nhất. Một bộ đếm biết ngoại suy N_total theo %1RM chưa được mô phỏng.)*

### Quyết định — đổi loại đại lượng, không hạ ngưỡng

Ba chữ này phải nằm cạnh nhau trong mọi lần trích: **đổi loại tiêu chí, vì tiêu chí cũ đã được chứng minh không đo đúng thứ cần đo, có bằng chứng mô phỏng khai trước, không phải hạ chuẩn.**

| hạng mục | quyết định |
|---|---|
| tiêu chí cũ "15% hơn naive" | **thôi là tiêu chí quyết định**; giữ cho số báo cáo |
| tiêu chí mới | **MAE(RIR) tính bằng rep**, mô hình sEMG so với mô hình chỉ có k + mức tải, cùng learner, ghép cặp theo subject, CI cluster |
| ngưỡng 15% | **không chuyển sang** đối chứng bộ đếm; tỉ lệ phần trăm trên nền bộ đếm không có mốc tự nhiên |
| chỉ tiêu tuyệt đối < 15% | **rút khỏi vai trò quyết định, KHÔNG hạ**. Không đặt con số tuyệt đối mới nào |
| giao thức neo | **phương án A** (set neo chuẩn hoá ngoài working set) |
| A10 | nâng lên ngang hàng N3, là bằng chứng chính cho "học mỏi cơ chứ không học đếm rep" |
| mức của tiêu chí mới | **CHƯA KHOÁ** |

**Vì sao mức chưa khoá được, và không được khoá bằng số Zenodo:** khoảng cách lớn nhất mà Zenodo cho được, so với bộ đếm biết cơ, là **+0.344 rep** (và nó bị 20.4% hàng phải lùi làm thổi lên) hoặc **+0.174 rep** với G12+k. Mức "≥ 0.5 rep" đang cân nhắc lớn gấp ba đến sáu lần. Hệ quả này đã được **khai trước khi chạy**, nên nó không phải lý do để nới mức; nó là lý do để lấy mức từ nơi khác.

### Bốn điểm phải giải quyết trước khi khoá mức
1. **MAE(RIR) cũng phụ thuộc N_total**, theo kiểu khác: cùng 0.5 rep là ≈ 3% độ dài set ở 60% 1RM nhưng ≈ 10% ở 85%. Phải quyết: mức áp theo từng tầng hay cho số gộp.
2. **Chấm trên rep nào:** mọi rep (bị chi phối bởi rep sớm, nơi người dùng không cần chính xác) hay vùng gần failure.
3. **Zenodo không cho được dải thực tế tính bằng rep.** Phải mở rộng `sim_wp4_labels.py` để lấy MAE(RIR) của bộ đếm trên thiết kế WP4.
4. **Nhất quán với việc đã rút chỉ tiêu tuyệt đối.** Nếu dùng "< 1.5 rep" làm mốc quyết định thì phải ghi rõ đó là ngoại lệ có lý do.

### Khi NO-GO thì xoay trục đi đâu
Theo dòng rủi ro đã viết sẵn trong kế hoạch (Phần 14), tức là do chính kế hoạch đặt ra **trước mọi kết quả**: đổi trọng tâm sang practical deployability (subject-independent + on-device, latency và năng lượng đo thật), hạ nhóm tạp chí, data paper.

**Cảnh báo:** hướng "practical deployability" cũng yếu đi sau §4. Một thiết bị sEMG khó biện minh nếu bộ đếm dựa IMU cho kết quả ngang hoặc hơn. Hai hướng còn lại không bị ảnh hưởng.

### Trạng thái
Loại đại lượng **KHOÁ**. Mức, tầng áp dụng, tập rep chấm: **CHƯA KHOÁ**, phải khoá trước buổi thu đầu tiên.

---

## §10. QUY TRÌNH — khai trước, dự đoán, phạm vi cấp phép

*Đây là mục dùng lại được nguyên vẹn cho bất kỳ dự án nào khác của nhóm. Nó là câu trả lời cho "em biết kết quả của em đúng bằng cách nào".*

### 10.1. Vì sao cần một cơ chế, chứ không phải sự cẩn thận

Nhóm không có người duyệt ngoài. Nghĩa là decision note là **thứ duy nhất** đứng giữa nhóm và một con số dễ chịu. Bốn đường thoát ở §2 không phải do ai thiếu trung thực; mỗi cái đều có một lập luận nghe hợp lý tại thời điểm nó xuất hiện. Cái chặn chúng không phải là sự cẩn thận, mà là việc quy tắc đọc đã được viết ra **trước khi thấy số**.

Bằng chứng rằng cơ chế hoạt động: trong loạt cuối, **số kết quả âm tính và số dự đoán sai được ghi lại nhiều hơn số kết quả dương tính**. Đó không phải dấu hiệu dự án hỏng. Đó là dấu hiệu duy nhất cho biết các kết quả dương tính còn lại đáng tin.

### 10.2. Khai trước — nội dung tối thiểu của một decision note

Trước khi chạy, note phải có:
1. **Câu hỏi**, và vì sao nó đáng hỏi lúc này.
2. **Thiết kế đầy đủ**: dữ liệu, giao thức, mẫu số, learner, seed.
3. **Họ giả thuyết** có tên, với `expected_sign` cho từng kiểm định và phương pháp hiệu chỉnh đa so sánh (Holm step-down trong họ).
4. **Dự đoán chiều cho CẢ HAI phần của mọi tỉ số hoặc mọi hiệu**, kèm khoảng và độ tin.
5. **Danh sách đại lượng bị ép cơ học**, tức những đại lượng mà kết quả gần như bị buộc phải ra một chiều nhất định. Chúng bị loại khỏi họ và không được kể như phát hiện.
6. **Phạm vi cấp phép**: kết quả này, dù ra chiều nào, được phép đổi cái gì và không được phép đổi cái gì.
7. **Assert bắt buộc** phải đạt trước khi in bất kỳ con số nào.
8. **Điều khoản dừng**, nếu đây là một loạt phép đo.

Sau khi chạy, chỉ **nối thêm** mục kết quả. Không sửa mục đã khoá. Nếu phần khai trước hoá ra sai (§5), **ghi lại chỗ sai** thay vì sửa nó.

### 10.3. Quy tắc về con số

- **Mọi con số đi kèm pipeline sinh ra nó.** Không có ngoại lệ. Lỗi này tái sinh sau nhiều tháng (§3).
- **Mọi bảng ba cột: naive, bộ đếm, mô hình.**
- **Khi dự đoán một tỉ số, phải dự đoán cả tử lẫn mẫu.** Vi phạm làm sai dự đoán ở §9. Phiên bản rộng hơn: **khi dự đoán cho một cấu hình có nhiều đầu vào, phải tính đến mọi đầu vào** — vi phạm làm sai dự đoán ở §6, nơi cột cơ bị bỏ quên.
- **Mọi đại lượng phải tính được tại thời điểm suy luận.** Hệ quả hai chiều: cái gì không có trên thiết bị là rò rỉ (elapsed_time trong công thức FCF); cái gì **có** trên thiết bị là đối thủ hợp lệ, không phải cheat (k và mức tải).
- **Báo RMSE/MAE tuyệt đối, không chỉ tỉ lệ.** Nếu mẫu số đổi thì nói rõ.
- **CI cluster bootstrap theo subject**, vì đơn vị độc lập là người, không phải rep.

### 10.4. Quy tắc về phát biểu

- INCONCLUSIVE **không đồng nghĩa "bằng nhau"**. Viết "chưa đủ bằng chứng", không viết "không có tác dụng".
- Khi trung bình lớn hơn nhiều so với trung vị, hiệu ứng là về **phương sai**, không về trung bình. Viết đúng dạng thì nó mạnh hơn.
- Một **lựa chọn hậu nghiệm** (ví dụ "lấy bộ đếm mạnh nhất trong mỗi hàng bảng" sau khi thấy số) không bị cấm, nhưng nếu vào bài thì phải khai rõ là hậu nghiệm, kèm lý do biện minh, và **không được thay cho con số đã khai trước**.
- Một lập luận về **phạm vi, mẫu số hay đối tượng áp dụng** của một tiêu chí phải được kiểm bằng **văn bản gốc định nghĩa tiêu chí đó**, trước khi được coi là lập luận. Ai đưa ra lập luận không thay đổi quy tắc này.

### 10.5. Đi tìm một lát cắt sau khi đã thua ở mức tổng

Hành động này **không bị cấm** — đôi khi lý do sinh lý cho một vùng cụ thể là có thật. Nhưng nó chỉ khác một đường thoát nếu khai đủ **năm** điều trước khi chạy:

1. Lý do chọn lát cắt viết trước, độc lập với kết quả đã thấy.
2. Kết quả vào bài bất kể chiều nào.
3. Thắng ở một lát cắt **không** khôi phục con số headline và **không** lật lại các phán quyết ở mức tổng; nó chỉ trả lời "cơ chế còn sống không".
4. Dự đoán chiều viết trước cho cả hai phần của mọi hiệu.
5. Nhánh đối chứng chạy song song ở **mọi** tầng của lát cắt.

Kèm **điều khoản dừng**, viết trước: nếu mọi tầng đều phẳng thì phần dữ liệu đó đóng lại.

### 10.6. Các công cụ đã xây, và vì sao

| công cụ | sinh ra từ lỗi nào |
|---|---|
| **module `verdict()`** | ba bug cùng loại trong một phiên, tất cả ở đoạn **in phán quyết** chứ không ở đoạn tính: đọc sai tên khoá dict; điều kiện một chiều nuốt mất nghịch lý khi hiệu đổi dấu; kiểm p mà không kiểm dấu, biến bằng chứng KHÔNG rò rỉ thành "cần điều tra thêm". Không crash, không sai số, chỉ làm kết luận **ngược**. Module buộc khai `expected_sign` (không có giá trị mặc định) và `__bool__` cố tình raise |
| **nhánh control nhãn xáo** | cần một cặp thật-vs-control để phân biệt cải thiện thật với artefact của learner. Xáo **cùng một phép hoán vị cho mọi cột** để giữ tương quan liên cột, chỉ phá quan hệ đặc trưng ↔ vị trí rep |
| **giao thức 2** | double-dipping trên rep neo, với kênh rò rỉ có dạng đại số chính xác |
| **sàn tương đối `REL_EPS`** | epsilon tuyệt đối 1e-9 lấn át σ thật 4500 lần trên FInsm5 |
| **assert tái lập từng fold** | một con số tái chạy phải khớp con số cũ đến 1e-9, nếu không thì dừng, không diễn giải |
| **`float_precision="round_trip"`** | so sánh bit-identical trên CSV không đọc round_trip thì sai |
| **jackknife đủ n** | phép "bỏ hai subject đã nhìn thấy" là chọn sau khi thấy số |
| **không ghi đè file kết quả** | mọi script assert file output chưa tồn tại |
| **nhật ký sửa trong mỗi note** | để sáu tháng sau đọc lại còn biết cái gì đổi lúc nào và vì sao |

### 10.7. Ba lỗi thiết kế quy tắc, đáng ghi riêng

1. **Quy tắc 13/13 quá giòn.** Kết luận lật vì một fold. Một quy tắc nhị phân trên 13 fold có độ phân giải 7.7pp, nên không phân biệt được "không ổn định" với "ổn định nhưng xui một fold". Dùng đại lượng liên tục: tần suất chọn kèm CI Wilson, hoặc thứ hạng trung bình, với ngưỡng khai trước trên chính đại lượng đó.
2. **Quy tắc jackknife chỉ-xét-dấu quá yếu.** Cả 13 giá trị bỏ-một giữ dấu, nên theo quy tắc thì cả hai thành phần đều "bền". Nhưng một thành phần mất 57% điểm ước lượng khi bỏ một subject còn cái kia chỉ mất 23%. Lần sau khai thêm ngưỡng trên **dịch tương đối tối đa**.
3. **Xếp nhóm sai từ giả thuyết.** MDF bị xếp vào nhóm "hình dạng phổ" trong khi nó là thước đo tâm phổ, cùng loại với MNF. Dữ liệu không bác bỏ quy tắc; quy tắc vốn không mô tả đúng giả thuyết cần kiểm. Đây là **lỗi giả thuyết**, phải ghi đúng như vậy.

### 10.8. Bảng điểm dự đoán — toàn bộ

| loạt | dự đoán của trưởng nhóm | dự đoán của agent |
|---|---|---|
| GO_lit (§9) | **sai chiều** (đoán > 10.30%) | đúng cả hai phần |
| bộ đếm trên Zenodo (§4) | đúng phần đã đoán (bộ đếm yếu hơn mô phỏng) | đúng H1, **sai H2 và H3** |
| P2 theo bin (§5) | — | **sai cả hai giả thuyết** |
| P1 bỏ dải (§6) | — | 2 đúng / 4 sai |
| neo nhiễm mỏi (§7) | cơ chế đúng, **hai lập luận hỗ trợ sai** | 3 đúng / 3 sai |
| RIR (§8) | — | 1 đúng / 4 sai |

Tỉ lệ dự đoán đúng thấp là **thông tin**, không phải xấu hổ: nó đo mức độ mà trực giác của nhóm về dữ liệu này còn chưa đủ, và nó là lý do vì sao mọi kết luận phải đi qua số chứ không qua lập luận.

---

## PHỤ LỤC A. BẢNG CON SỐ CHÍNH, CÓ CỘT PIPELINE

*Không trích một dòng nào từ bảng này mà bỏ cột pipeline.*

| # | con số | ý nghĩa | pipeline |
|---|---|---|---|
| A1 | 28.87% | naive, sàn toán học 100/√12 | GT1, mọi tập cơ |
| A2 | 27.76% | naive | v2b, GT2, 12 cơ |
| A3 | 27.14% | F0 (54 cột thô) | v2b, GT2, 12 cơ |
| A4 | 27.72% | F0_12 (12 cột [C1]) | v2b, GT2, 12 cơ |
| A5 | **24.33%** | **G12, headline Zenodo** | **v2b, GT2, 12 cơ, mRMR in-fold k=12** |
| A6 | 21.34% | bộ đếm (k) | v2b, GT2, 12 cơ |
| A7 | **19.41%** | **bộ đếm (k, cơ)** | **v2b, GT2, 12 cơ** |
| A8 | 20.85% | G12 + k | v2b, GT2, 12 cơ |
| A9 | 12.34% | G12 hơn naive | v2b, GT2, 12 cơ |
| A10 | 30.10% | bộ đếm (k, cơ) hơn naive | v2b, GT2, 12 cơ |
| A11 | 2.97% | GO_lit, mốc tháng 4 | v2b, GT2, 12 cơ, 12 cột |
| A12 | 16.8% | **con số lịch sử, đã nghỉ hưu** | v5, **có slope5**, **GT1**, **3 cơ sạch** |
| A13 | 20.02% | bộ đếm đầu tiên, từng bị gọi là "leakage" | v1, GT1, 12 cơ, RF(rep_idx + elapsed_time) |
| A14 | 4.355 rep | G12, MAE(RIR) near-failure, không lọc train | v2b, GT2, test 1 409 hàng |
| A15 | 4.222 rep | bộ đếm (k, cơ), cùng điều kiện | v2b, GT2, test 1 409 hàng |

## PHỤ LỤC B. DECISION NOTE VÀ SCRIPT

| note | nội dung |
|---|---|
| `DECISION_NOTES_go_denominator.md` | mẫu số, tập con cơ, chuỗi cập nhật (1)–(5) |
| `DECISION_NOTES_g12_bicep.md` / `_sel12.md` | hai biến thể Bicep, H-SEL |
| `DECISION_NOTES_decompose_bicep.md` | phép tách A/B/C, jackknife, chẩn đoán |
| `DECISION_NOTES_grouped_mrmr.md` / `_nofft_` / `_proxy_td` / `_freep_localization` | chọn nhóm đặc trưng, phép định vị phần dư |
| `DECISION_NOTES_threshold_baseline.md` / `_slope.md` | ngưỡng nhân quả v2b, rò rỉ slope |
| `DECISION_NOTES_count_baseline.md` | bộ đếm rep, họ H-COUNT |
| `DECISION_NOTES_slice_probe.md` | P1/P2, họ H-SLICE, neo nhiễm mỏi |
| `DECISION_NOTES_c1_subject_independent.md` | F0_12 ≈ naive, Bảng I |
| `DECISION_NOTES_go_criterion_scope.md` | **note trung tâm**: phạm vi tiêu chí, tiêu chí WP4 |

Script chính: `protocol2_final.py`, `grouped_mrmr_p2.py`, `g12_bicep_sel12_v2b.py`, `decompose_bicep_p2.py`, `decompose_bicep_diag.py`, `month4_literal_p2.py`, `sim_wp4_labels.py`, `count_baseline_p2.py`, `slice_bins_p2.py`, `slice_band_p2.py`, `anchor_coverage_p2.py`.
Module dùng chung: `n1_features.py`, `eval_protocols.py`, `iqr_filter.py`, `feature_selection.py`, `verdict.py`, `stats_utils.py`, `n1_boundary_check.py`.

## PHỤ LỤC C. VIỆC CÒN NỢ, THEO THỨ TỰ ƯU TIÊN

| # | việc | chặn cái gì | ghi chú |
|---|---|---|---|
| 1 | **Nộp hồ sơ phê duyệt đạo đức** | WP4, tức toàn bộ bài tạp chí | đường găng dài nhất, 2–3 tháng, chưa khởi động |
| 2 | Mở rộng `sim_wp4_labels.py` lấy MAE(RIR) của bộ đếm | khoá mức tiêu chí WP4 | phải xong trước buổi thu đầu tiên |
| 3 | Ghi ngưỡng kiểm σ của set neo 40% vào note | buổi 0 | phải ghi **trước** buổi 0 |
| 4 | Khoá chi tiết set neo: tải, nhịp, biên độ, nghỉ | buổi 0 | |
| 5 | Xác nhận nested LOSO đã chạy cho P1/P2 | mọi con số dual-head vào bản thảo | §8 |
| 6 | Ablation A2 (sai số RIR theo bin FCF, single vs dual-head) | N2 là đóng góp hay chỉ là kiến trúc | §8 |
| 7 | Đo nhiễu đầu vào RTI và CMRR của board ADS1292R | mục System Design | một buổi |
| 8 | `TRANSFER_CHECKLIST.md`: mỗi quyết định đã khoá → chuyển nguyên vẹn / chạy lại / không áp dụng | chuyển giao sang WP4 | viết khi còn nhớ lý do |

**Đã quyết không làm** (có lý do khoa học nhưng nằm ngoài đường găng): tách dải khỏi cơ trên Zenodo; lặp P2 với bin theo `rep_idx`; G12 + k + cơ so với RF(k, cơ) ghép learner; LOTO subject-specific so với LOSO dưới GT2.

---

## GHI CHÚ CUỐI: đối chiếu với §0

Phần thân viết xong. Năm kết luận K1–K5 ở §0 **không đổi**. Không có mục nào trong §1–§10 mâu thuẫn với chúng, và không có mục nào làm chúng mạnh lên quá mức.

Một điều được làm rõ hơn so với §0: **K3 hoá ra là cơ chế chung giải thích bốn kết quả rời rạc** (H3 INCONCLUSIVE ở §4, +12.07pp đầu set ở §5, count_k_cơ cứu bảng tra ở §6–§7, và chính bảng RIR ở §8). Đó là phát hiện mới của quá trình tổng hợp, không phải sự uốn nắn.

Nó cũng cho một **dự đoán kiểm được trên WP4, phải viết vào decision note trước khi thu**: trên WP4, cơ tương ứng với mức tải, và mức tải biết được lúc suy luận. Nếu cơ chế K3 đúng thì khi bộ đếm được biết mức tải, khoảng cách sEMG so với nó sẽ co lại giống như count_k → count_k_cơ trên Zenodo. Nếu sai, đó là bằng chứng mạnh rằng sEMG mang thông tin sinh lý thật ở tải cao. Dù ra chiều nào, nhóm biết điều đó từ pilot chứ không từ WP5.
