# DECISION NOTE — Phạm vi tiêu chí Go/No-Go 15%, và tiêu chí khoá trước cho WP4

**Ngày viết: 2026-09-13.** Tại thời điểm viết chưa có dữ liệu WP4 nào.
Nhánh: `tri`. Nhóm không có người duyệt ngoài; note này là cơ chế khoá.

**Trạng thái (2026-09-13, sau khi nhóm trả lời mục 7):**

| phần | trạng thái |
|---|---|
| Mục 2 (cách đọc kế hoạch) | **KHOÁ** |
| Mục 3.4 (phép đo đúng chữ kế hoạch, gồm dự đoán chiều và phạm vi cấp phép) | **KHOÁ trước khi chạy; đã chạy: NO-GO (mục 9.1)** |
| Mục 4.1, 4.2, 4.4, 4.6 | **KHOÁ** |
| Mục 4.3: bốn trạng thái, ngưỡng 15%, mẫu số naive, phân tầng theo mức tải | **KHOÁ cho số báo cáo; THÔI là tiêu chí quyết định từ 2026-09-13 (mục 10.4)** |
| Tiêu chí quyết định WP4: MAE(RIR), mô hình sEMG so với bộ đếm k + mức tải (mục 10.4) | **Loại đại lượng KHOÁ; mức cụ thể, tầng áp dụng, tập rep chấm CHƯA KHOÁ** (khoá trước khi thu, sau kết quả bộ đếm Zenodo; xem 10.5) |
| Mục 4.5 (giao thức neo cho WP4) | **Phương án A ĐÃ CHỌN (mục 10.1); chi tiết set neo và ngưỡng kiểm σ buổi 0 CHƯA KHOÁ** |
| Mục 7 (chỉ tiêu tuyệt đối) | **KHOÁ: rút khỏi vai trò tiêu chí quyết định** |

Mọi chỉnh sửa phần đã khoá ghi thành cập nhật có ngày ở cuối note, không sửa nội dung.

---

## 1. Kế hoạch gốc nói gì

Nguồn: `KeHoach_sEMG_FCF_Wearable_Q-Journal.docx`, trích nguyên văn, số đoạn theo
thứ tự trích XML.

| mục | nội dung nguyên văn |
|---|---|
| WP1 (tháng 2–3) [355] | "Tái hiện [C1] trên dataset Zenodo 14182446; xây pipeline Python" → "Kết quả baseline, repo Git" |
| WP2 (tháng 3–4) [359] | "Phát triển N1 (rep-anchored) + N2 (dual-head) **trên dữ liệu công khai**" → "Bằng chứng khái niệm, bản thảo hội nghị" |
| WP4 (tháng 5–8) [367] | "Thu thập dữ liệu 24 người × 2 buổi" → "Dataset ~6.000 rep" |
| WP5 (tháng 8–10) [371] | "Huấn luyện lại, LOSO-CV, toàn bộ ablation A1–A10" |
| Mốc go/no-go [386] | "Cuối tháng 4: nếu **WP2** không cho thấy N1 cải thiện ≥15% so với baseline → xoay trục sang hướng khác (xem Phần 13). Cuối tháng 8: nếu chưa đủ 20 người → hạ mục tiêu xuống Q3/Q4 và nộp sớm." |
| Phần 8.1 chỉ tiêu [245–247] | RMSE(FCF): "So sánh trực tiếp với [C1] (20.8%)", mục tiêu "< 15%"; MAE(FCF) < 12%; R² > 0.75; MAE(RIR) < 1.5 rep |
| [506] | "Các con số mục tiêu (RMSE < 15%, MAE < 1.5 rep) là kỳ vọng dựa trên SOTA hiện tại, cần hiệu chỉnh sau khi có kết quả WP2." |
| Phần 14, rủi ro "RMSE không thắng được [C1]" [459–462] | "Vẫn có giá trị: cùng RMSE nhưng subject-independent + on-device đã là đóng góp. Đổi cách kể chuyện sang 'practical deployability'." |
| Bước 1 công bố [389] | Hội nghị tháng 5–6 "dựa trên WP1–WP3": "phương pháp N1+N2 trên dữ liệu công khai + thiết kế phần cứng" |
| WP4, thiết kế [222] | Biceps curl (biceps brachii) và leg extension (vastus lateralis) hoặc lat pulldown; tải 60/75/85% 1RM, "tạo dải N_total từ ~5 đến ~20 rep"; 2 set đến technical failure; IMU cho velocity loss |

Hai ghi chú về văn bản:
- Tham chiếu "(xem Phần 13)" ở mốc go/no-go trỏ tới "Cấu trúc bài báo đề xuất",
  không chứa phương án xoay trục. Nhiều khả năng đây là tham chiếu sai. **Không có
  chỗ nào trong kế hoạch mô tả hướng xoay trục cụ thể khi N1 không đạt.** Nội dung
  gần nhất là dòng rủi ro ở Phần 14.
- `context_handoff_sEMG_project_v2.md` dòng 13 ghi mốc này là "cải thiện RMSE ≥15%
  so với baseline [C1]".

## 2. Hai điểm xung đột (KHOÁ)

### 2.1 Mốc tháng 4 được thiết kế để chấm trên dữ liệu công khai, không phải WP4

Văn bản kế hoạch gắn mốc tháng 4 với WP2, và WP2 là "trên dữ liệu công khai". Vì
vậy lập luận "tiêu chí 15% được thiết kế cho dữ liệu WP4, chấm trên Zenodo là chấm
sai dataset" **không áp được cho mốc tháng 4**. Áp nó bây giờ, sau khi đã thấy mọi
kết quả Zenodo, là sửa tiêu chí sau khi thấy kết quả. Đó đúng là điều quy tắc
"chỉ sửa trước lần chấm tiếp theo, với lý do độc lập kết quả" sinh ra để chặn.

Lập luận domain mismatch (Zenodo là endurance, chi trên, 12 động tác) vẫn đúng về
mặt khoa học. Nó đã được ghi nhận từ trước khi có kết quả WP2 (handoff v5, v6). Nó
là lý do hợp lệ để **thiết kế một tiêu chí mới cho WP4**. Nó không phải lý do để
**huỷ kết quả của mốc tháng 4**.

### 2.2 Có hai con số "15%" khác nhau, và mẫu số trong kế hoạch là baseline [C1]

| | (a) Mốc go/no-go tháng 4 | (b) Chỉ tiêu Phần 8.1 |
|---|---|---|
| đại lượng | cải thiện **tương đối** của N1 | RMSE(FCF) **tuyệt đối** |
| ngưỡng | ≥ 15% so với baseline | < 15% |
| dữ liệu | WP2, dữ liệu công khai | bài tạp chí, dữ liệu thật |
| mẫu số / đối chứng | "baseline" = tái hiện [C1] ở WP1 | so trực tiếp với [C1] 20.8% |
| được hiệu chỉnh? | không có điều khoản | có: "cần hiệu chỉnh sau khi có kết quả WP2" [506] |

Hệ quả:
- **Tranh luận mẫu số F0 hay naive (DECISION_NOTES_go_denominator.md) chỉ liên
  quan (a).** Kế hoạch ghi mẫu số của (a) là baseline tái hiện [C1], tức mô hình
  trên 4 đại lượng MNF/MDF/TP/RMS, bằng 12 cột F0 gốc. Mẫu số đó không phải naive,
  và **cũng không phải F0 54 cột** mà các con số 10.11% / 10.30% đang dùng. Đổi (a)
  sang naive là đổi tiêu chí.
- (b) xử lý ở mục 7.

### 2.3 Bài học quy trình (ghi lại vì nó có giá trị hơn kết quả)

Lập luận "tiêu chí 15% đang được chấm trên sai dataset" do trưởng nhóm đưa ra ở
review ngày 2026-09-13. Nó được phát biểu bằng ngôn ngữ phương pháp luận, nên nghe
đàng hoàng hơn ba đường thoát trước (3 cơ sạch, Bicep chọn trên Bicep, Bicep chọn
trên 12 cơ). Nhưng về bản chất, nếu áp vào lúc này thì nó là **đường thoát thứ tư**.
Nó chỉ bị chặn vì văn bản kế hoạch gốc được mở ra đọc trước khi lập luận được chấp
nhận: đoạn [386] gắn mốc tháng 4 với WP2, và WP2 nguyên văn là "trên dữ liệu công
khai". Trưởng nhóm đã xác nhận lập luận của mình sai trước văn bản.

**Quy tắc rút ra:** một lập luận về phạm vi, mẫu số hay đối tượng áp dụng của một
tiêu chí phải được kiểm bằng văn bản gốc định nghĩa tiêu chí đó, **trước** khi được
coi là lập luận. Ai đưa ra lập luận không thay đổi quy tắc này.

## 3. Ghi nhận mốc tháng 4 theo đúng chữ kế hoạch

**3.1 Những gì đã đo (giao thức 2, 12 cơ, mẫu số F0 54 cột):** F1_FULL 10.11%,
G12 10.30%. Mọi "đường thoát" đã thử đều đóng:
- 3 cơ sạch: chọn theo outcome.
- Bicep, chọn nhóm trên Bicep: nhiễu chọn lọc.
- Bicep, chọn nhóm trên 12 cơ: lợi thế đến từ thu hẹp tập đánh giá, xem
  DECISION_NOTES_decompose_bicep.md.
- "Chấm sai dataset": không đứng được trước văn bản kế hoạch (mục 2.3).

**3.2 Những gì chưa đo:** con số **đúng chữ kế hoạch**, tức N1 áp lên chính bộ
đặc trưng [C1] (12 cột F0 gốc) so với bộ đó thô, dưới giao thức 2, 12 cơ, không
chọn đặc trưng. Đã kiểm lại ngày 2026-09-13: mọi bảng giao thức 2 trong
`data/results/` dùng F0 54 cột; bảng 12 cột duy nhất (`go_table_clean.csv`, dòng v1)
chạy giao thức 1.

**3.3 Hệ quả.** Trước phép đo 3.4, chưa thể ghi mốc tháng 4 là GO hay NO-GO theo
đúng chữ kế hoạch.

### 3.4 Phép đo đúng chữ kế hoạch — KHOÁ TRƯỚC KHI CHẠY (2026-09-13)

Nhóm quyết định **chạy**. Lý do: không chạy thì mốc tháng 4 vĩnh viễn không được
chấm, và "không đo" tệ hơn "đo rồi NO-GO". Nhóm chấp nhận kết quả theo cả hai chiều.

**3.4.1 Cấu hình**

| hạng mục | quy định |
|---|---|
| dữ liệu | `per_cycle_features_v2b.csv`; 12 cột F0 gốc (đã assert bit-identical giữa v1, v2, v2b); lọc IQR (`min_reps=10`); giao thức 2; 12 cơ; LOSO 13 fold; RF(200, depth 10, seed 42) |
| so sánh | F1 = z-score neo trên đúng 12 cột (`apply_N1_zscore`, baseline_n = 3) so với F0 = 12 cột thô |
| công thức | GO_lit = (F0_12 − F1_12)/F0_12, trên RMSE trung bình theo fold |
| một số duy nhất | biến thể neo là **z-score**, định nghĩa N1 trong kế hoạch. Không chọn giữa z-score, ratio, diff hay FULL sau khi thấy số |
| assert trước khi in | 10 318 hàng; 13 fold; đúng 12 cột mỗi cấu hình; naive tái lập 27.760217 (`go_official_protocol2.csv`); 12 cột `_N1` trùng khít với 12 cột tương ứng khi z-score tính trên 54 cột (cả nhánh thật lẫn control) |
| báo kèm | naive trên cùng tập hàng; "hơn naive" của F0_12 và F1_12; cặp thật-vs-control; CI cluster bootstrap theo subject (10 000 lần) cho GO_lit |
| họ giả thuyết | H-LIT, m = 1: RMSE(F0_12) − RMSE(F1_12), `expected_sign` dương, qua `verdict()` |
| quy tắc quyết định | điểm ước lượng GO_lit ≥ 15% là **GO theo chữ kế hoạch**; < 15% là **NO-GO**. CI báo kèm, không dùng để quyết định, vì kế hoạch không định nghĩa CI cho mốc này |

**3.4.2 (a) Dự đoán chiều, viết trước khi chạy**

*Dự đoán của trưởng nhóm:* GO_lit **cao hơn 10.30%**. Lý do cơ học: F0 trên 12 cột
yếu hơn F0 trên 54 cột, tức mẫu số to ra.

*Dự đoán của agent, viết độc lập, dựa trên các con số đã có từ trước:* GO_lit **thấp
hơn 10.30%**. Lý do:
- F0_12 gần như trùng naive ở giao thức 1 (28.80 so với 28.87), nên dưới giao thức 2
  nó nhiều khả năng cũng gần naive 27.76. Dự đoán này **cùng chiều** với trưởng nhóm
  về mẫu số: F0_12 > F0_54 = 27.14.
- Nhưng tử số yếu đi nhiều hơn. Cùng biến thể z-score, trên 54 cột dưới giao thức 2,
  GO đã chỉ còn 6.40% (F1_ZSCORE 25.40). Trên 12 cột, TP và RMS gần như vô dụng (hạng
  33–44 trong screening), và F1_ZSCORE 12 cột ở giao thức 1 chỉ hơn naive 6.8%.
- Tức là cả tử lẫn mẫu cùng yếu đi, và agent dự đoán tử yếu đi nhiều hơn.

Hai dự đoán **ngược nhau** về GO_lit, nhưng **cùng chiều** về F0_12. Cả hai đều
dự đoán GO_lit < 15%.

**Quy tắc đọc dự đoán (khai trước):**
- Nếu GO_lit > 10.30% **và** F0_12 > 27.14 **và** "hơn naive" của F1_12 < 12.34%
  (con số của G12): phần GO tăng là do mẫu số. Không mang thông tin mới, và **không
  được kể như một kết quả tốt lên.**
- Nếu GO_lit ≤ 10.30%: dự đoán của trưởng nhóm sai về chiều. Ghi nhận như vậy, và giải
  thích bằng RMSE tuyệt đối của tử và mẫu, không bằng tỉ lệ.
- Trong mọi trường hợp, con số "không phụ thuộc đặc trưng/mô hình" để đọc là "hơn
  naive" của F1_12, đặt cạnh 12.34% của G12.

**3.4.3 (b) Báo RMSE tuyệt đối, không chỉ tỉ lệ**

Bảng kết quả bắt buộc có RMSE tuyệt đối của naive, F0_12, F1_12, đặt cùng bảng với
F0_54 (27.14) và G12 (24.33). Nếu F0_12 tệ hơn F0_54 thì phần GO tăng lên là mẫu
số, và phải viết đúng như vậy.

**3.4.4 (c) Phạm vi cấp phép của phép đo này**

**GO ở phép đo này không cấp phép cho bất cứ điều gì khác.** Nó xác định trạng thái
mốc tháng 4 theo chữ kế hoạch, hết. Nó:
- không đổi headline (G12 trên v2b vẫn là cấu hình chính);
- không gỡ bỏ nghĩa vụ báo các con số 54 cột (F0_54, F1_FULL) và G12;
- không lật lại ba đường thoát đã đóng ở mục 3.1;
- không được dùng trong bài hội nghị như "N1 đạt ngưỡng 15%" mà không kèm câu "trên
  bộ 4 đại lượng của [C1], với mẫu số là chính bộ đó thô".

NO-GO ở phép đo này cũng chỉ xác định trạng thái mốc tháng 4. Nó không thay đổi tiêu
chí WP4 ở mục 4, vốn là tiêu chí mới.

## 4. Tiêu chí MỚI cho WP4/WP5, khoá trước dữ liệu

Đây là tiêu chí cho **một điểm quyết định mới** (kết quả WP5 trên dữ liệu WP4). Nó
không phải bản sửa của mốc tháng 4, và không lật lại mục 3. Lý do lập tiêu chí mới
độc lập với kết quả WP4: domain mismatch của Zenodo đã được ghi nhận từ trước (handoff
v5 dòng 20, v6), và kế hoạch cho phép hiệu chỉnh chỉ tiêu (b) sau WP2.

### 4.1 Phạm vi (KHOÁ)

- **Dữ liệu:** WP4 theo kế hoạch [222].
- **Thời điểm chấm:** lần chạy WP5 đầu tiên, LOSO theo subject.
- **Tập đánh giá chính:** biceps brachii của bài biceps curl. Chọn a priori vì đó
  là bài tập đích, độc lập với nhãn và kết quả.
- **Tập phụ:** bài thứ hai (vastus lateralis hoặc lat pulldown), báo mô tả.

### 4.2 Số headline (KHOÁ)

**RMSE(FCF) tuyệt đối**, kèm:
- CI 95% cluster bootstrap theo subject (10 000 lần), trung bình theo fold không trọng số;
- **dải N_total** của tập được chấm (trung vị [min, max]), theo từng mức tải;
- bảng phân tầng theo mức tải (mục 4.3).

**Không kèm ngưỡng tuyệt đối** (xem mục 7).

Đặt cạnh [C1] (CNN 20.8 ± 4.3%, RF 23.3 ± 3.8%) với ba khác biệt nêu rõ:
1. [C1] subject-specific, nhóm subject-independent (LOSO);
2. [C1] chuyển động lateral do cobot dẫn, nhóm là biceps curl tạ tự do;
3. **độ dài set.** RMSE(FCF) phụ thuộc cơ học vào N_total (mục 4.5), nên trước khi đặt
   hai con số cạnh nhau phải kiểm dải N_total của [C1] từ full-text Methods. Con số
   "~23 cycles/trial" trong handoff v3 **chưa được kiểm**. Nếu set của [C1] dài hơn
   set WP4, RMSE của nhóm sẽ trông tốt hơn mà không thực sự tốt hơn.

[C2] (isometric biceps) không có số FCF so trực tiếp được, chỉ so định tính.

**Con số Zenodo (24.33%) và con số WP4 không đặt cạnh nhau như một phép so**, cùng lý
do độ dài set: trung vị N_total của Zenodo khoảng 55, còn WP4 dự kiến 5–20.

### 4.3 Tiêu chí Go/No-Go (tương đối, ngưỡng giữ 15%)

**Phần KHOÁ:**

| hạng mục | quy định |
|---|---|
| đại lượng | cải thiện so với **naive**: (RMSE_naive − RMSE_mô hình)/RMSE_naive |
| naive | trung bình FCF của tập train **trong cùng mức tải**, tính riêng từng fold, chấm trên đúng tập hàng. Mức tải được biết tại thời điểm suy luận (người tập chọn tạ), nên naive phân tầng tính được trên thiết bị |
| phân tầng | mọi bảng kết quả phân tầng theo mức tải 60/75/85% 1RM; RMSE và naive tính trong từng tầng trước, tổng hợp sau. Không báo một RMSE gộp ba mức tải mà không kèm bảng phân tầng |
| rep được chấm | theo giao thức neo chọn ở mục 4.5: phương án A chấm mọi rep của working set; phương án B chấm rep_idx > baseline_n |
| **GO** | cận dưới CI 95% ≥ 15% |
| **CHƯA KẾT LUẬN** | điểm ước lượng ≥ 15% nhưng cận dưới < 15%. Báo đúng như vậy, không viết "đạt" |
| **CHƯA KẾT LUẬN, nghiêng về không đạt** | điểm ước lượng < 15% nhưng cận trên ≥ 15% |
| **NO-GO** | cận trên CI 95% < 15% |

Bốn trạng thái trên phủ kín và không chồng nhau: cận dưới ≥ 15% → GO; điểm ≥ 15% > cận
dưới → CHƯA KẾT LUẬN; cận trên ≥ 15% > điểm → CHƯA KẾT LUẬN (nghiêng về không đạt);
cận trên < 15% → NO-GO.

**Lý do chọn mẫu số naive, độc lập với mọi kết quả:** naive là mẫu số duy nhất **tự
hiệu chỉnh theo độ dài set**. Dưới mọi giao thức, dải FCF được chấm co lại khi set
ngắn, nên RMSE của mọi mô hình, kể cả mô hình không biết gì, đều giảm theo N_total.
Lý do này mạnh hơn và độc lập với lý do "F0 không ổn định trên tập nhỏ"
(DECISION_NOTES_go_denominator.md). Ghi chú: cách hiểu "tính naive theo từng set rồi
mới tổng hợp" ở review được hiện thực hoá thành **naive theo tầng mức tải**. Naive
theo từng set riêng lẻ (2–20 rep) thì quá nhiễu, và dùng trung bình FCF của chính set
test là dùng thông tin không có lúc suy luận.

Số phụ trợ, báo trong bảng ablation, không dùng để quyết định:
- GO theo mẫu số F0 cùng bộ đặc trưng;
- cải thiện so với baseline tái hiện [C1] trên dữ liệu WP4.

**Phần CHƯA KHOÁ (quyết sau mô phỏng 4.7, trước khi thu):**
1. **Cách tổng hợp ba tầng thành một số quyết định.** Đề xuất: trung bình không trọng
   số của mức cải thiện trong từng tầng, CI cluster bootstrap theo subject.
2. **Naive có còn là đối chứng đúng không, khi thiết bị biết số rep đã làm.** Xem quy
   tắc R1 ở mục 4.7.

### 4.4 Pipeline khoá (KHOÁ, trừ nguồn neo)

Pipeline tương đương v2b:
- mọi đặc trưng tính được tại thời điểm suy luận, gồm ngưỡng ZC/SSC/WAMP lấy từ các
  rep neo;
- mRMR theo nhóm đại lượng nền, in-fold, k = 12;
- RF(200, depth 10, seed 42);
- neo z-score, ratio và diff trên 3 rep neo. **Rep neo lấy từ đâu** do mục 4.5 quyết.

Mọi thay đổi pipeline phải ghi thành cập nhật có ngày **trước** lần chạy WP5 đầu tiên.

### 4.5 Set ngắn là vấn đề giao thức thu, không phải tham số lọc (CHƯA KHOÁ)

Bản dự thảo trước coi đây là chuyện chọn ngưỡng N_total tối thiểu. Review chỉ ra hệ
quả lớn hơn. Với neo trong set (baseline_n = 3) và giao thức 2, các rep được chấm có
FCF chạy từ 4/N đến 1, nên **naive RMSE phụ thuộc trực tiếp vào N_total**:

| N_total | số rep được chấm | dải FCF được chấm | naive ≈ (ước lượng review) |
|---|---|---|---|
| 60 (Zenodo, điển hình) | 57 | 0.07–1.0 | 27.9% |
| 20 | 17 | 0.20–1.0 | 23% |
| 10 | 7 | 0.40–1.0 | 19% |
| 6 | 3 | 0.67–1.0 | 13.6% |

(Con số chính xác theo phân bố N_total dự kiến sẽ lấy từ mô phỏng 4.7.)

**Ba hệ quả, không cái nào sửa được ở khâu phân tích:**
1. **RMSE tuyệt đối trên WP4 sẽ thấp hơn Zenodo một cách cơ học**, chỉ vì dải nhãn
   được chấm hẹp hơn. Đã xử lý ở mục 4.2 và 4.3.
2. **Gộp ba mức tải là gộp ba sàn naive khác nhau.** Thiết kế 60/75/85% 1RM cố ý tạo
   dải N_total 5–20, nên con số gộp không diễn giải được. Đã xử lý ở mục 4.3 bằng phân tầng.
3. **Cắt N_total ≥ 6 sẽ xoá gần hết điều kiện 85% 1RM**, tức xoá luôn ablation A10
   (train 60+75, test 85), vốn là câu trả lời cho phản biện "mô hình chỉ học đếm rep".

**Phương án A — set neo chuẩn hoá (trưởng nhóm nghiêng hẳn về phương án này).**
Trước mỗi working set, thu 3 rep ở một mức tải nhẹ cố định (ví dụ 40% 1RM), cùng
nhịp, cùng biên độ, và lấy neo từ set đó.
- Được: không mất rep nào của working set, nên set 5 rep vẫn dùng đủ; hết
  double-dipping, không cần giao thức 2; mốc neo là trạng thái chưa mỏi thật, trong
  khi 3 rep đầu ở 85% 1RM thì người tập đã bắt đầu mỏi.
- Giá: thêm khoảng 30 giây mỗi set, và một biến mới phải chuẩn hoá (mức tải, nhịp,
  biên độ, thời gian nghỉ giữa set neo và working set).
- **Rủi ro agent ghi thêm, phải xét trước khi khoá:**
  - *Neo khác tải với working set.* Biên độ sEMG (RMS, MAV, TP) tăng theo tải, nên
    z-score và ratio so với neo 40% sẽ lệch một lượng phụ thuộc mức tải ngay từ rep 1.
    Đặc trưng neo khi đó mã hoá cả mức tải. Mức tải biết lúc suy luận nên đây không
    phải rò rỉ, nhưng phần "lợi của N1" có thể một phần là nhận diện mức tải.
  - *A10 thành bài toán ngoại suy.* Train 60+75, test 85: giá trị neo-tương-đối ở 85%
    có thể nằm ngoài dải đã thấy khi train, và RF không ngoại suy được. Không có lý do
    để né A10; nhưng cần biết trước để không đọc kết quả A10 xấu thành "N1 hỏng".
  - *Set neo tự nó có thể gây mỏi hoặc potentiation* nếu nghỉ giữa set neo và working
    set không đủ hoặc không cố định.
  - *σ từ 3 rep nhẹ có thể rất nhỏ*, nên z-score phóng đại. Sàn tương đối trong
    `apply_N1_zscore` đã có, nhưng cần báo số lần kích hoạt.

**Phương án B — giữ neo trong set.** baseline_n = 3, giao thức 2, headline chỉ trên
set có N_total ≥ 10, điều kiện 85% chỉ vào phần mô tả, kèm độ nhạy baseline_n = 2.
Phương án này hy sinh đúng phần đắt nhất của thiết kế thí nghiệm.

**Quyết định:** chọn A hoặc B **trước khi thu**, sau khi có kết quả mô phỏng 4.7.
Nếu chọn A thì phải khoá luôn mức tải neo, nhịp, biên độ và thời gian nghỉ.

### 4.6 NO-GO thật là gì, và xoay trục đi đâu (KHOÁ)

**NO-GO** được định nghĩa ở mục 4.3. Khi NO-GO, xoay trục theo đúng dòng rủi ro đã
viết sẵn trong kế hoạch (Phần 14, [462]) và chiến lược công bố (Phần 12):
1. Bài tạp chí đổi trọng tâm sang **practical deployability**: subject-independent
   cộng on-device, với latency và năng lượng đo thật (WP6). N1 được báo như một kết
   quả trung thực, kể cả khi không đạt.
2. Hạ nhóm tạp chí từ nhóm A sang nhóm B hoặc C theo Phần 12.3.
3. Data paper về dataset sEMG động đến failure (Phần 12, [396]) giữ nguyên giá trị,
   độc lập với kết quả N1.

**CHƯA KẾT LUẬN:** báo đúng trạng thái. Không tuyển thêm người vượt n = 24 chỉ để
thu hẹp CI, trừ khi quyết định tuyển thêm được ghi vào note này trước lần chạy WP5
đầu tiên.

### 4.7 Mô phỏng nhãn trước khi thu — KHAI BÁO TRƯỚC KHI CHẠY (2026-09-13)

Mục đích: biết trước khi bỏ 4 tháng đi thu rằng (i) naive và sàn RMSE ra bao nhiêu ở
từng mức tải, (ii) mỗi phương án neo mất bao nhiêu set và rep, (iii) tiêu chí "15% hơn
naive" có phân biệt được mô hình dùng sEMG với mô hình chỉ đếm rep hay không.

Chỉ mô phỏng **nhãn** (N_total và FCF = k/N_total), không mô phỏng tín hiệu. Không dùng
dữ liệu thật nào, nên chọn phương án sau khi thấy kết quả mô phỏng không vi phạm quy
tắc sửa tiêu chí.

**Thiết kế giả định** (giả định của agent, chưa đối chiếu y văn về số rep đến failure
theo %1RM; vì vậy có ba kịch bản):
- 24 subject; mỗi subject 2 buổi × 3 mức tải × 2 set = 12 set biceps curl.
- N_total set 1 ở mức tải L = round(μ_L · s_subject + ε), trong đó s_subject =
  exp(N(0, 0.15)) và ε ~ N(0, σ_L); chặn dưới 2. Set 2 = round(0.8 · N_set1 + N(0, 1)),
  chặn dưới 2.

| kịch bản | μ (60/75/85%) | σ (60/75/85%) |
|---|---|---|
| TRUNG TÂM | 17 / 11 / 6 | 3 / 2 / 1.5 |
| NGẮN | 14 / 8 / 4 | 3 / 2 / 1.5 |
| DÀI | 20 / 13 / 8 | 3 / 2 / 1.5 |

- 500 cohort lặp mỗi kịch bản; báo trung bình và khoảng [2.5, 97.5] qua các lần lặp.

**Phương án chấm:**
- A: mọi rep, k = 1..N.
- B3: baseline_n = 3, chấm k ≥ 4, không cắt; B3 với N ≥ 6; B3 với N ≥ 10.
- B2: baseline_n = 2, chấm k ≥ 3.

**Bộ dự đoán không dùng sEMG, LOSO theo subject:**
- `naive_pool`: trung bình FCF train, gộp mọi mức tải;
- `naive_load`: trung bình FCF train cùng mức tải (mẫu số khoá ở 4.3);
- `count_k`: trung bình FCF train tại cùng số rep đã làm k, gộp mức tải;
- `count_k_load`: trung bình FCF train tại cùng (k, mức tải); nếu ô chưa có trong
  train thì lùi về `count_k`, rồi `naive_load`.

Hai bộ đếm rep tính được trên thiết bị: IMU đếm rep, người tập chọn tải.

**Đại lượng báo:** RMSE theo fold, trung bình không trọng số, trong từng tầng mức tải;
cải thiện của `naive_pool`, `count_k`, `count_k_load` so với `naive_load`; ngưỡng
RMSE mà mô hình phải đạt để hơn naive 15% (0.85 × naive_load); % set và % rep bị loại;
số set 85% còn lại. A10 (train 60+75, test 85): `naive_load` không định nghĩa được vì
tầng 85% không có trong train, nên báo `naive_pool` và `count_k`.

**Quy tắc đọc (khai trước):**
- **R1.** Nếu ở kịch bản TRUNG TÂM, dưới phương án được chọn, `count_k_load` hơn
  `naive_load` ≥ 15% trong tầng quyết định, thì "15% hơn naive" **đạt được mà không cần
  sEMG**. Khi đó tiêu chí 4.3 không chẩn đoán được thông tin sinh lý, và trước khi thu
  phải khoá thêm một đối chứng đếm rep: GO đòi hỏi mô hình sEMG vượt ngưỡng so với
  **cả** naive_load **và** count_k_load (ngưỡng so với count_k_load quyết trước khi thu).
- **R2.** Nếu `naive_pool` và `naive_load` lệch nhau ≥ 1pp trong một tầng, số gộp
  không diễn giải được. Điều này xác nhận phân tầng ở 4.3, không mở lựa chọn mới.
- **R3.** Nếu dưới B3 với N ≥ 10, số set 85% còn lại trung bình dưới 25% ở kịch bản
  TRUNG TÂM, thì A10 không khả thi dưới phương án B. Đây là bằng chứng cho phương án A.
- Kết quả mô phỏng không tự khoá phương án nào. Nhóm chọn A hoặc B và ghi vào mục 4.5.

## 5. Vai trò của giai đoạn Zenodo, phát biểu lại

**Giai đoạn Zenodo là proof-of-concept cho N1 và cho pipeline, cộng một bộ bài học
phương pháp luận mang đi được:**
- double-dipping trên rep baseline (giao thức 2);
- rò rỉ qua slope;
- ngưỡng chống nhiễu phải nhân quả (v2b);
- kiểm tra bit-identical trên CSV phải đọc round_trip;
- nhiễu của bước chọn đặc trưng khi ít dữ liệu;
- mẫu số F0 không ổn định trên tập nhỏ;
- tách hiệu ứng A/B/C trong không gian RMSE;
- lập luận về phạm vi tiêu chí phải kiểm bằng văn bản gốc (mục 2.3).

**Trong bài tạp chí**, các con số Zenodo chỉ xuất hiện ở mục "validation on a public
dataset", không xuất hiện trong kết luận Go/No-Go của WP4.

**Trong bài hội nghị** (Bước 1, [389], vốn dựa trên dữ liệu công khai), các con số
Zenodo là kết quả chính. Nhưng bài hội nghị không được claim đạt ngưỡng 15%, và trạng
thái mốc tháng 4 ghi theo mục 3 và phạm vi cấp phép ở 3.4.4.

## 6. Quy tắc sửa note này

- Mục 4 chỉ được sửa **trước** lần chạy WP5 đầu tiên, kèm lý do độc lập với kết quả,
  ghi thành cập nhật có ngày ở cuối note. Các phần CHƯA KHOÁ của 4.3 và 4.5 phải khoá
  **trước khi thu** dữ liệu WP4.
- Mục 3 chỉ được cập nhật bằng kết quả của phép đo khai trước ở mục 3.4.

## 7. Chỉ tiêu tuyệt đối RMSE(FCF) < 15% ở Phần 8.1 — RÚT KHỎI VAI TRÒ TIÊU CHÍ QUYẾT ĐỊNH (KHOÁ)

**Chỉ tiêu < 15% được rút khỏi vai trò tiêu chí quyết định. Nó KHÔNG được hạ.** Đây là
hai chuyện khác nhau:
- *Hạ chỉ tiêu* là thay 15% bằng một con số dễ đạt hơn. Mọi con số đặt lúc này đều là
  đặt sau khi đã thấy 24.33%, và không có cách nào biện minh cho nó mà không viện đến
  kết quả đó. Vì vậy **không đặt con số tuyệt đối mới nào**.
- *Rút khỏi vai trò quyết định* là Go/No-Go chỉ dùng tiêu chí tương đối ở 4.3. RMSE
  tuyệt đối vẫn là số headline của bài (mục 4.2), báo kèm CI và dải N_total, đặt cạnh
  [C1] với ba khác biệt nêu rõ, **không kèm ngưỡng**.

Lý do rút, độc lập với kết quả: RMSE(FCF) tuyệt đối phụ thuộc cơ học vào độ dài set
(mục 4.5), nên một ngưỡng tuyệt đối không mang cùng nghĩa giữa các thiết kế thí nghiệm.

Kế hoạch đã viết sẵn cách xử lý ở Phần 14 [462]: cùng RMSE nhưng subject-independent
cộng on-device đã là đóng góp. Điều khoản đó do chính kế hoạch đặt ra trước mọi kết
quả, nên dùng nó không phải là hạ chuẩn sau khi thua.

## 8. Xác nhận của nhóm cho bốn câu hỏi (2026-09-13)

1. **Chấp nhận mục 2 nguyên văn.** Mốc tháng 4 là tiêu chí trên dữ liệu công khai, mẫu
   số là baseline tái hiện [C1]. Tiêu chí WP4 là tiêu chí mới và không lật lại nó.
2. **Chạy phép đo đúng chữ kế hoạch**, kèm ba ràng buộc (a), (b), (c) đã đưa vào 3.4.
3. **Set ngắn là vấn đề giao thức** (mục 4.5). Nghiêng hẳn về phương án A (set neo
   chuẩn hoá). Phải chạy mô phỏng 4.7 trước khi thu, dù chọn phương án nào.
4. **Không đặt con số tuyệt đối mới** (mục 7).

## 9. Kết quả (2026-09-13, chạy SAU khi mục 3.4 và 4.7 đã khoá)

### 9.1 Mốc tháng 4 theo đúng chữ kế hoạch — NO-GO

Script `preprocessing/month4_literal_p2.py`, 85 s. Mọi assert ở 3.4.1 đạt: 10 318
hàng; 13 fold; 12 cột mỗi cấu hình; naive tái lập 27.760217 (thật và control); 12
cột `_N1` và 12 cột thô trùng khít bản 54 cột ở cả hai nhánh.
Artifact: `data/results/month4_literal_p2.csv`, `_folds.csv`.

| cấu hình | #cột | RMSE thật | RMSE control | hơn naive (thật) [CI 95%] |
|---|---|---|---|---|
| naive | — | 27.76 | 27.76 | 0 |
| **F0_12** (baseline [C1]) | 12 | **27.72** | 27.81 | **0.13 [−2.01, +2.52]** |
| **F1_12** (N1 z-score) | 12 | **26.90** | 27.85 | **3.09 [+1.64, +4.50]** |
| F0_54 (tham chiếu) | 54 | 27.14 | 27.76 | 2.25 |
| F1_ZSCORE_54 (tham chiếu) | 54 | 25.40 | 27.83 | 8.50 |
| G12 v2b (tham chiếu) | 36 | 24.33 | — | 12.34 |

- **GO_lit = (27.72 − 26.90)/27.72 = 2.97%**, CI [0.39, 5.22]. Control: −0.12%.
- Cặp thật-vs-control: lợi N1 **+0.82pp** so với **−0.03pp**.
- H-LIT: **INCONCLUSIVE** (+0.82pp, Wilcoxon p = 0.057). CI bootstrap của GO_lit không
  chứa 0, nhưng quy tắc là đọc kiểm định qua `verdict()`, không đọc CI như kiểm định.

**Trạng thái mốc tháng 4 theo chữ kế hoạch: NO-GO.** Kết luận không phụ thuộc quy tắc
điểm hay CI: cận trên 5.22% cách xa 15%.

**Đối chiếu dự đoán (3.4.2):**
- *Trưởng nhóm (GO_lit > 10.30%): sai về chiều.*
- *Agent (GO_lit < 10.30%, F0_12 > 27.14): đúng cả hai.*
- Giải thích bằng RMSE tuyệt đối, theo quy tắc khai trước:
  - Mẫu số đúng là yếu đi: F0_12 = 27.72 > F0_54 = 27.14. Nhưng nó yếu đến mức **trùng
    naive** (hơn naive 0.13%, CI chứa 0), nên không còn gì để "phồng" thêm.
  - Tử số yếu đi nhiều hơn: F1_12 = 26.90, so với 25.40 của cùng biến thể z-score trên
    54 cột.
  - Vì F0_12 ≈ naive, GO_lit (2.97%) ≈ "hơn naive" của F1_12 (3.09%). Phép đo này
    **không có artefact mẫu số**. Đây là trường hợp duy nhất trong dự án mà GO theo F0
    và "hơn naive" trùng nhau.

**Hệ quả, trong phạm vi cấp phép 3.4.4:**
- Mốc tháng 4 ghi **NO-GO**.
- Không đổi gì khác: G12 vẫn là headline Zenodo, các con số 54 cột vẫn phải báo.
- Một câu mô tả dùng được cho bài hội nghị: *baseline 4 đại lượng của [C1], chạy
  subject-independent dưới giao thức 2, không hơn mô hình đoán trung bình (27.72% so
  với 27.76%); neo N1 trên chính bộ đó giảm 0.82pp.*

### 9.2 Dữ kiện [C1] (kiểm dải N_total theo 4.2)

Nguồn: bản HTML arXiv:2602.15684v1, trích qua WebFetch (một mô hình nhỏ tóm tắt trang).
**Cần một người đọc lại mục Methods trước khi đưa vào bài.**
- 10 người, 60 trial (10 × 2 mức damping × 3 lần lặp).
- Chuyển động lateral do cobot dẫn, **0.1 Hz (≈ 10 s mỗi chu kỳ)**.
- **Số chu kỳ đến mỏi: 23.3 ± 6.9 và 24.2 ± 7.6** (hai mức damping).
- Subject-specific, Leave-One-Trial-Out (6 fold). RMSE lấy trung bình theo trial trong
  từng người, rồi theo người.
- Phần trích **không nêu** việc loại các chu kỳ đầu khỏi đánh giá.

Hệ quả, với điều kiện [C1] chấm mọi chu kỳ: naive trong một set N ≈ 23 là **≈ 28.8%**
(bảng 9.3). Khi đó RF 23.3% tương ứng hơn naive khoảng 19%, và CNN 20.8% khoảng 28%.
Đây là cách đặt [C1] cạnh WP4 **có hiệu chỉnh theo độ dài set**. Không đặt RMSE tuyệt
đối cạnh nhau mà thiếu dòng này.

### 9.3 Mô phỏng nhãn WP4 (mục 4.7)

Script `preprocessing/sim_wp4_labels.py`. Assert cấu trúc đạt: 288 set mỗi cohort, 12
set mỗi subject, FCF ∈ (0, 1], mỗi set còn đúng một rep FCF = 1.
Artifact: `data/results/sim_wp4_labels.csv`, `_fixedN.csv`.

**N cố định: naive trong một set (std của k/N trên các rep được chấm).**

| N_total | A (mọi rep) | B2 (k ≥ 3) | B3 (k ≥ 4) |
|---|---|---|---|
| 60 | 28.86 | 27.90 | 27.42 |
| 20 | 28.83 | 25.94 | 24.49 |
| 10 | 28.72 | 22.91 | 20.00 |
| 6 | 28.46 | 18.63 | 13.61 |
| 5 | 28.28 | 16.33 | 10.00 |

Bảng này xác nhận bảng ước lượng ở review. Nó cũng cho thấy **dưới phương án A, naive
gần như không phụ thuộc N_total** (28.3–28.9% với mọi N ≥ 5).

**Mất set và rep (TRUNG TÂM: trung vị N = 15.3 / 9.9 / 5.4):**

| phương án | % set mất | % set 85% còn lại [2.5, 97.5] | % rep được chấm |
|---|---|---|---|
| A | 0 | 100 | 100 |
| B2 | 1.9 | 94.5 | 80.5 |
| B3 | 5.1 | 85.3 [76.0, 92.7] | 71.0 |
| B3, N ≥ 6 | 18.8 | 48.4 [35.4, 61.5] | 68.9 |
| B3, N ≥ 10 | 49.7 | **1.5 [0.0, 4.2]** | 55.7 |

**Bộ dự đoán không dùng sEMG, tầng gộp, TRUNG TÂM (RMSE %, và cải thiện so với naive_load):**

| phương án | naive_load | count_k | count_k_load | cải thiện count_k | cải thiện count_k_load [2.5, 97.5] |
|---|---|---|---|---|---|
| A | 28.74 | 18.06 | 12.70 | 37.2% | **55.8% [51.6, 59.7]** |
| B2 | 23.90 | 19.03 | 13.42 | 20.3% | 43.8% |
| B3 | 21.93 | 18.82 | 13.50 | 14.2% | 38.4% |
| B3, N ≥ 6 | 22.06 | 17.03 | 12.78 | 22.8% | 42.1% |
| B3, N ≥ 10 | 22.88 | 12.30 | 10.95 | 46.3% | 52.1% |

Theo từng tầng (phương án A, TRUNG TÂM), count_k_load hơn naive_load: 60% → 59.8%,
75% → 57.1%, 85% → 45.8%. Kịch bản NGẮN và DÀI cho cùng bức tranh (tầng gộp dưới A:
50.2% và 59.8%).

**A10 (train 60+75, test 85), TRUNG TÂM:**

| phương án | naive_pool | count_k | cải thiện count_k so với naive_pool [2.5, 97.5] |
|---|---|---|---|
| A | 29.08 | 34.36 | **−18.2% [−26.8, −9.4]** |
| B3 | 24.61 | 41.45 | −68.4% |
| B3, N ≥ 10 | 21.07 | 17.98 | +14.6% [−0.3, +39.6], trên 1.5% số set 85% |

### 9.4 Đọc mô phỏng theo quy tắc khai trước

- **R1: KÍCH HOẠT, ở mọi phương án và mọi kịch bản.** Một bộ dự đoán chỉ biết số rep
  đã làm và mức tải, không dùng sEMG, hơn naive_load **55.8%** dưới phương án A. Ngưỡng
  15% bị vượt gần bốn lần. Ngay cả chỉ đếm rep, không biết tải, cũng hơn 37%. Vì vậy
  **tiêu chí 4.3 như đang khoá ("15% hơn naive") không chẩn đoán được thông tin sinh lý
  trên thiết kế WP4.** Theo R1, trước khi thu phải khoá thêm một đối chứng đếm rep.
  Đề xuất ở 9.5.
- **R2: kích hoạt dưới phương án B, không kích hoạt dưới A.**
  - Dưới B3, tầng 85%: naive_pool 23.22 so với naive_load 16.05, lệch 7pp.
  - Dưới A, lệch 0.4pp ở tầng 85% và dưới 0.1pp ở hai tầng kia.
  - Phân tầng vẫn khoá theo 4.3.
- **R3: KÍCH HOẠT.** Dưới B3 với N ≥ 10, chỉ 1.5% số set 85% còn lại (ngưỡng khai trước
  25%). A10 không khả thi dưới phương án B với ngưỡng đó. Đây là bằng chứng cho phương
  án A.
- **Quan sát không có trong quy tắc, báo mô tả:** A10 là nơi đếm rep **thất bại**.
  Dưới A, luật đếm học từ 60+75 áp sang 85 còn tệ hơn naive (−18%). Tức A10 chính là
  phép thử "mô hình không chỉ học đếm rep" mà kế hoạch đặt nó vào để trả lời. Lưu ý:
  count_k là bộ đếm đơn giản nhất. Một bộ đếm biết ngoại suy N_total theo %1RM (khớp
  đường N theo tải từ 60 và 75) có thể chuyển sang 85% tốt hơn. Nó **chưa được mô
  phỏng**, và nên thêm trước khi khoá A10 làm phép thử.
- **Giới hạn:** μ và σ của N_total là giả định, chưa đối chiếu y văn. Kết luận R1 và R3
  giữ nguyên qua cả ba kịch bản.

### 9.5 Đề xuất khoá trước khi thu (CHƯA KHOÁ — nhóm quyết)

1. **Chọn phương án A (set neo chuẩn hoá).** Có ba lý do độc lập với dữ liệu thật:
   - giữ 100% set 85% (R3);
   - naive gần như không phụ thuộc N_total, nên RMSE tuyệt đối đặt cạnh [C1] được, với
     điều kiện [C1] chấm mọi chu kỳ (9.2);
   - naive_pool ≈ naive_load (R2).

   Các rủi ro ở 4.5 vẫn phải xử lý khi khoá chi tiết set neo.
2. **Đối chứng quyết định là bộ đếm rep, không phải naive.**
   - Mô hình chính nhận thêm số rep đã làm k và mức tải làm đầu vào. Cả hai đều có trên
     thiết bị, nên không cho mô hình dùng chúng là tự trói tay.
   - Đối chứng là **cùng learner (RF) trên đúng k và mức tải**, không có sEMG.
   - Câu hỏi Go/No-Go trở thành: *sEMG thêm được bao nhiêu so với đếm rep cộng biết tải.*
   - Naive vẫn báo trong mọi bảng.
   - **Ngưỡng so với đối chứng đếm rep phải chọn trước khi thu.** Không mượn số 15% một
     cách máy móc: 15% được đặt với ngầm định mẫu số là một mô hình không biết gì, còn bộ
     đếm rep đã nằm ở RMSE khoảng 12–13%. Mô phỏng nhãn không trả lời được ngưỡng nào
     khả thi, vì nó không mô phỏng sEMG.
3. **A10 thành phép thử bắt buộc thứ hai**, báo cạnh đối chứng đếm rep chuyển tải. Trước
   khi khoá, thêm vào mô phỏng bộ đếm ngoại suy N_total theo %1RM (9.4).
4. **Hệ quả ngược cho Zenodo, chưa chạy:** cùng câu hỏi "G12 hơn đếm rep bao nhiêu" áp
   được trên Zenodo, vì k có sẵn ở mọi hàng. Nếu chạy, phải khai trước là số mô tả cho
   mục validation, không phải một lần chấm mốc mới, và chấp nhận kết quả theo cả hai
   chiều.

## 10. Quyết định sau mô phỏng (2026-09-13, trưởng nhóm xác nhận)

Các quyết định dưới đây được đưa ra trước khi có bất kỳ dữ liệu WP4 nào, dựa trên mô phỏng
nhãn đã khai trước (mục 4.7). Chúng thay đổi một số phần đã khoá của mục 4, theo đúng quy
tắc ở mục 6: sửa trước lần chấm, với lý do độc lập kết quả.

### 10.1 Phương án A (set neo chuẩn hoá): ĐÃ CHỌN

Ba lý do của mô phỏng (mục 9.5), cộng một lý do thứ tư mạnh hơn cả ba: **phương án A giữ
được A10**, và theo chính mô phỏng A10 là nơi bộ đếm gãy. Dưới A, luật đếm học từ 60+75
áp sang 85 còn tệ hơn naive 18%. Bỏ A10 thì mất phép thử duy nhất phân biệt sEMG với đếm rep.

Còn phải khoá trước khi thu: mức tải neo, nhịp, biên độ, thời gian nghỉ giữa set neo và
working set.

**Rủi ro σ nhỏ ở set neo 40%** phải kiểm bằng chính dữ liệu buổi 0, trước buổi 1. Cần báo
tỉ lệ kích hoạt sàn tương đối trong `apply_N1_zscore`. Nếu vượt ngưỡng thì phải sửa giao
thức neo trước buổi 1. **Ngưỡng này phải ghi vào đây trước buổi 0.**

### 10.2 Đối chứng bộ đếm rep: ĐÃ CHỌN, và áp ngược về quá khứ

Không chỉ cho WP4. **Mọi bảng từ đây báo ba cột: naive, bộ đếm, mô hình**, kể cả mục
validation trên Zenodo. Phép so trên Zenodo khai trước ở DECISION_NOTES_count_baseline.md.

### 10.3 A10: phép thử bắt buộc, nâng vai trò

Trong bài, A10 không còn là một dòng ablation. Nó là **bằng chứng chính cho luận điểm "mô
hình học mỏi cơ chứ không học đếm rep"**, ngang hàng với N3. Trước khi khoá A10, thêm vào
mô phỏng bộ đếm ngoại suy N_total theo %1RM (mục 9.4).

### 10.4 Tiêu chí Go/No-Go của WP4: ĐỔI LOẠI ĐẠI LƯỢNG

**Đổi loại tiêu chí, vì tiêu chí cũ đã được chứng minh không đo đúng thứ cần đo, có bằng
chứng mô phỏng khai trước (R1, mục 9.4), không phải hạ chuẩn.**

- Tiêu chí tương đối "15% hơn naive" ở mục 4.3 **thôi là tiêu chí quyết định**. Mọi quy
  định khác của 4.3 vẫn giữ cho các con số báo cáo: naive phân tầng theo mức tải, bảng
  phân tầng, bốn trạng thái.
- **Không chuyển ngưỡng 15% sang đối chứng bộ đếm.** Một tỉ lệ phần trăm trên nền bộ đếm
  không có mốc tự nhiên nào.
- **Tiêu chí mới:** **MAE(RIR) tính bằng rep**, so giữa mô hình có sEMG và mô hình chỉ có
  k cộng mức tải (cùng learner), ghép cặp theo subject, CI cluster bootstrap theo subject.
  - Lý do chọn: đại lượng có nghĩa với người dùng; kế hoạch có mốc sẵn (< 1.5 rep ở Phần
    8.1); không phụ thuộc N_total theo kiểu RMSE(FCF); và nó trả lời đúng câu hỏi thiết
    kế, là sEMG có đáng để gắn lên người không.
- **Mức cụ thể CHƯA KHOÁ** (ví dụ: giảm ≥ 0.5 rep và cận dưới CI > 0). Khoá trước khi
  thu, sau khi có kết quả bộ đếm trên Zenodo.

### 10.5 Điểm agent nêu, phải giải quyết trước khi khoá mức ở 10.4

1. **MAE(RIR) cũng phụ thuộc N_total, theo kiểu khác.**
   - RIR ∈ [0, N − 1], nên ở 60% 1RM (N ≈ 15) sai số tính bằng rep lớn hơn một cách cơ
     học so với 85% (N ≈ 5).
   - Ghép cặp mô hình với bộ đếm trên cùng set triệt tiêu được một phần. Nhưng cùng một
     mức "0.5 rep" bằng khoảng 3% độ dài set ở 60% và khoảng 10% ở 85%.
   - Phải quyết trước: mức áp theo từng tầng mức tải hay cho số gộp.
2. **Chấm trên rep nào.**
   - MAE trên mọi rep bị chi phối bởi các rep sớm, nơi RIR lớn và người dùng không cần
     chính xác.
   - Vùng có ích là gần failure (ví dụ RIR ≤ 4).
   - Phải khoá trước: tập nào là chính, tập nào là phụ.
3. **Zenodo không cho được dải thực tế của mức rep cho WP4.**
   - Trên Zenodo, RIR lên tới hàng trăm rep. Head RIR trước đây bị cắt trần 10, với 81.7%
     giá trị chạm trần.
   - Kết quả bộ đếm trên Zenodo (theo FCF) cho biết sEMG có hơn bộ đếm hay không, nhưng
     không cho độ lớn tính bằng rep trên thiết kế WP4.
   - MAE(RIR) của bộ đếm theo từng mức tải trên thiết kế WP4 thì lấy được từ mô phỏng
     nhãn. Mức cải thiện mà mô hình sEMG đạt được thì không mô phỏng được.
   - Đề xuất: mở rộng `sim_wp4_labels.py` với MAE(RIR) của bộ đếm trước khi khoá mức.
4. **Nhất quán với mục 7.** Mục 7 đã rút mọi chỉ tiêu tuyệt đối khỏi vai trò quyết định.
   Nếu dùng "< 1.5 rep" làm mốc quyết định thì phải ghi rõ đó là ngoại lệ có lý do, hoặc
   giữ nó là mốc tham chiếu báo cáo.

### 10.6 Kết quả bộ đếm trên Zenodo và hệ quả cho mục 10 (2026-09-13)

Chi tiết ở DECISION_NOTES_count_baseline.md mục 8.
- Bộ đếm (k, cơ) có RMSE 19.41%, hơn naive 30.10%. G12 chỉ sEMG đạt 24.33%, hơn naive 12.34%.
- **H1 REVERSED:** bộ đếm hơn G12 4.93pp.
- **H2 REVERSED:** G12+k vẫn kém bộ đếm (k, cơ) 1.45pp.
- **H3 INCONCLUSIVE:** sEMG thật so với sEMG xáo khi đã có k chênh +0.50pp [−0.25, +1.30].

Hệ quả, không sửa phần đã khoá:
1. **Mức của tiêu chí MAE(RIR) (10.4) vẫn chưa suy ra được từ Zenodo** (10.5.3). Nhưng
   dữ kiện có trước khi thu là: trên dữ liệu endurance, lợi của sEMG so với bộ đếm không
   phân biệt được với 0, còn mô phỏng cho bộ đếm mạnh hơn trên thiết kế WP4. **Rủi ro
   NO-GO trên WP4 là cao**, và điều đó phải được cân trước khi bắt đầu thu.
2. **Hướng xoay trục ở 4.6 cần xem lại trước khi thu.** "Practical deployability" của một
   thiết bị sEMG khó đứng nếu bộ đếm dựa IMU ngang hoặc hơn. Các hướng còn lại của 4.6 (data
   paper, hạ nhóm tạp chí) không bị ảnh hưởng.
3. **A10 và vùng gần failure** là hai nơi còn khả năng sEMG hơn bộ đếm. Cả hai phải khoá
   trước khi thu (10.3, 10.5.2).

## Nhật ký sửa

- **2026-09-13, dự thảo:** mục 1–7 bản đầu.
- **2026-09-13, sau khi nhóm trả lời mục 7 cũ:**
  - Thêm bảng trạng thái khoá ở đầu note.
  - Thêm mục 2.3 (bài học quy trình).
  - Mục 3.2 ghi kết quả kiểm lại rằng phép đo đúng chữ chưa từng chạy.
  - Mở rộng 3.4 thành 3.4.1–3.4.4: cấu hình kèm assert, hai dự đoán chiều, RMSE tuyệt
    đối bắt buộc, phạm vi cấp phép.
  - Mục 4.2: thêm dải N_total, bỏ ngưỡng tuyệt đối, cảnh báo so với [C1] và Zenodo.
  - Mục 4.3: naive phân tầng theo mức tải, lý do tự hiệu chỉnh theo độ dài set, hai điểm
    chưa khoá.
  - Mục 4.5: thay đề xuất "N_total ≥ 6" bằng hai phương án giao thức neo.
  - Thêm mục 4.7 (khai trước mô phỏng).
  - Mục 7 cũ (câu hỏi) chuyển thành mục 8 (xác nhận); mục 7 mới về chỉ tiêu tuyệt đối.
- **2026-09-13, sau khi chạy (mục 3.4 và 4.7 đã khoá trước):**
  - Thêm mục 9: kết quả mốc tháng 4 theo đúng chữ kế hoạch (NO-GO, GO_lit 2.97%);
    dữ kiện [C1] (23–24 chu kỳ đến mỏi, cần đọc lại Methods); mô phỏng nhãn WP4 và
    cách đọc theo R1–R3; đề xuất khoá trước khi thu.
  - Cập nhật bảng trạng thái. Không sửa nội dung nào đã khoá.
- **2026-09-13, sau review mô phỏng:** thêm mục 10 (chọn phương án A; đối chứng bộ đếm
  áp cả quá khứ; nâng A10; đổi loại tiêu chí quyết định sang MAE(RIR), mức chưa khoá;
  bốn điểm agent nêu). Tiêu chí tương đối 4.3 thôi là tiêu chí quyết định; nội dung 4.3
  không bị sửa, vẫn áp cho số báo cáo.
- **2026-09-13, sau phép so bộ đếm trên Zenodo:** thêm mục 10.6. Không sửa phần đã khoá.

---

## 10.7. Bằng chứng mới cho mức tiêu chí MAE(RIR), và một rủi ro chưa từng ghi (2026-09-14)

Nguồn: `handoff/DECISION_NOTES_slice_probe.md` mục 8.4–8.7, khai trước rồi mới chạy.

### 10.7.1 Mức "giảm ≥ 0.5 rep" không đỡ được bằng số liệu Zenodo

Trên vùng gần failure (1 409 hàng RIR_clipped < 10, v2b, giao thức 2, LOSO), MAE tính
bằng rep, ba mức lọc train đã khai trước:

| lọc train | naive | bộ đếm mạnh nhất | G12 | G12 − bộ đếm |
|---|---|---|---|---|
| không | 4.752 | 4.222 (k, cơ) | 4.355 | **−0.133** |
| FCF > 0.5 | 4.159 | 3.943 (k) | 3.864 | **+0.079** |
| FCF > 0.7 | 3.514 | 3.415 (k) | 3.256 | **+0.159** |

Không lọc train thì **bộ đếm thắng mô hình sEMG** trên đúng đại lượng của tiêu chí mới.
Khoảng cách lớn nhất mà Zenodo cho được là 0.16 rep, tức bằng **một phần ba** mức 0.5 rep.
Vì mục 6.2 của note kia đã khai trước hệ quả này, **mức tiêu chí WP4 không được suy từ các
con số này**; nó phải suy từ mô phỏng nhãn WP4 (10.5.3) và khoá trước buổi thu đầu tiên.

Khoảng cách mô hình − naive là 0.397 → 0.295 → 0.258 rep, tức **thu hẹp** khi lọc chặt hơn,
trong khi số tuyệt đối đi từ 4.355 xuống 3.256. Toàn bộ mức "cải thiện 25%" đó là sàn naive
dịch xuống. Đây là vấn đề mẫu số lần thứ chín, và nó đã nằm sẵn trong
`data/results/rir_naive_baseline_check.csv` từ WP1 mà chưa ai đọc ra.

### 10.7.2 Rủi ro mới: dải set NGẮN là nơi sEMG hỏng

Phép bỏ dải N_total chia 141 trial thành ba dải và chấm dải bị bỏ:

| | dải S (N 12–35) | dải M (36–78) | dải L (79–376) | gộp |
|---|---|---|---|---|
| bộ đếm (k, cơ), hơn naive | −6.20% | −9.39% | −9.60% | **−10.62%** |
| G12, hơn naive | **−6.25%** | **+15.06%** | +8.21% | **+9.36%** |

Ở mức gộp đây là kết quả tốt cho nhóm: bộ đếm mất sạch lợi thế khi phân bố độ dài set dịch
chuyển, còn sEMG giữ được ba phần tư. Nhưng **ở dải ngắn nhất, sEMG kém naive**, và set của
WP4 (dự kiến 6–20 rep) còn ngắn hơn dải S. Bằng chứng về độ bền của sEMG đến từ các dải dài.

Kèm hai ràng buộc: gần một nửa cú sập của bộ đếm ở dải L là do bảng tra hết ô (47.5% hàng
phải lùi), và dải trộn nặng với cơ (18/20 trial Biceps ở dải L, 20/23 trial Deltoid Medius ở
dải S), nên không tách được "N ngắn" khỏi "cơ bị bỏ" trên Zenodo.

### 10.7.3 Ba việc phải làm trước khi khoá mức và trước buổi thu

1. Mở rộng `sim_wp4_labels.py` để lấy **MAE(RIR) của bộ đếm** trên thiết kế WP4, kèm bộ đếm
   biết mức tải. Mức tiêu chí suy từ đó, không từ Zenodo.
2. Kiểm rủi ro 10.7.2 bằng dữ liệu buổi 0: nếu ở mức tải cao, dịch phổ không đủ mạnh trên
   các set 6–12 rep thì WP4 sẽ lặp lại dải S.
3. A10 giữ nguyên vai trò đã nâng ở 10.3, và nay được củng cố: nó đo đúng thứ mà phép bỏ dải
   trên Zenodo chỉ đo được lẫn lộn với cơ, vì mức tải là biến thí nghiệm có kiểm soát.

Nhật ký: **2026-09-14** — thêm mục 10.7 sau hai phép chạy đã khai trước ở
`DECISION_NOTES_slice_probe.md`. Không sửa nội dung đã khoá.

---

### 10.7.4 Bổ sung (2026-09-14, sau phép kiểm neo nhiễm mỏi): viết lại 10.7.2 có điều kiện, CI cho 10.7.1

Nguồn: `handoff/DECISION_NOTES_slice_probe.md` mục 11 (khai trước) và 12 (kết quả),
`preprocessing/anchor_coverage_p2.py`. Văn bản 10.7.1–10.7.2 ở trên **giữ nguyên**; mục
này thay thế *cách phát biểu* rủi ro 10.7.2 và gắn CI vào bảng 10.7.1. Phạm vi đã khai
trước: kết quả không khôi phục headline FCF, không lật H1–H3 hay S1–S3, và không làm giảm
rủi ro NO-GO.

#### Rủi ro 10.7.2, phát biểu thay thế — ba vế, phải trích cùng nhau

1. **Với neo trong set**, set ngắn là nơi sEMG yếu nhất, và nguyên nhân đo được là độ phủ
   của neo. Ở set 12 rep, cửa sổ neo (rep 1–3) kết thúc ở FCF 0.25, lúc đã xảy ra 30.7%
   tổng dịch phổ. Dưới LOSO thường (cơ không bị bỏ), đóng góp của neo (G12 so với 12 cột
   thô cùng nhóm) là +5.49pp [+4.31, +6.69] ở dải M nhưng chỉ +1.69pp [−1.45, +3.56] ở dải
   S. Hệ số theo độ phủ 3/N là −30.61 [−82.67, +1.66], không đổi khi bỏ biến kiểm soát cơ
   (−30.83). CI chứa 0, nên đây là bằng chứng gợi ý, không phải khẳng định.
2. **Phương án A dùng neo ngoài set**, nên độ nhiễm của neo không phụ thuộc N và cơ chế
   này không áp dụng. Tầng thứ hai cũng không áp dụng: cú sập dưới bỏ dải (G12(S) 27.86,
   kém naive) không xuất hiện dưới LOSO thường (24.95, hơn naive 4.42%), tức nó là tương
   tác giữa neo nhiễm mỏi và việc train thiếu set ngắn. Với phương án B, độ phủ trên WP4 là
   0.15–0.50, **vượt ra ngoài** dải quan sát (tối đa 0.25); ngoại suy cho lợi ích của neo
   bằng 0 hoặc âm, và phải gọi là ngoại suy.
3. **Phần không được nới:** ngay cả khi neo sạch, ở dải ngắn nhất bộ đếm biết cơ vẫn hơn
   sEMG (20.39 so với 24.95, và so với khoảng 21.2 nếu neo có mức lợi ích của dải M). Rủi
   ro NO-GO trên WP4 **không** giảm; cái giảm là rủi ro chọn sai giao thức neo. Phương án A
   được củng cố.

Việc 2 ở 10.7.3 (kiểm dịch phổ trên set 6–12 rep ở buổi 0) giữ nguyên, và nay có đại lượng
cụ thể để đo: phần trăm tổng dịch phổ đã xảy ra tại cuối cửa sổ neo.

#### CI cho bảng 10.7.1 (cluster bootstrap theo subject, 13 fold, test cố định 1 409 hàng)

| lọc train | count_k − G12 | count_k_cơ − G12 | count_k − G12+k | count_k_cơ − G12+k |
|---|---|---|---|---|
| không | +0.305 [+0.116, +0.490] | −0.133 [−0.362, +0.094] | +0.372 [+0.187, +0.560] | −0.066 [−0.299, +0.169] |
| FCF > 0.5 | +0.079 [−0.130, +0.286] | +0.109 [−0.106, +0.335] | +0.208 [+0.066, +0.355] | +0.238 [+0.042, +0.436] |
| FCF > 0.7 | **+0.159 [−0.067, +0.380]** | +0.344 [+0.069, +0.622] | +0.174 [+0.042, +0.308] | +0.358 [+0.125, +0.593] |

Đọc:
- **+0.159 ở hàng cuối của 10.7.1 có CI chứa 0 và không dùng được.**
- Cột "bộ đếm mạnh nhất" ở 10.7.1 là **lựa chọn hậu nghiệm**, đặt sau khi đã thấy số. Nếu
  vào bài, nó phải được khai là hậu nghiệm, với lý do triển khai: thiết bị có sẵn cả k lẫn
  bài tập/mức tải, nên đối thủ thực tế là bộ đếm tốt nhất trong hai. Nó không thay con số
  đã khai trước. Cột đã khai trước theo tiêu chí 10.4 là bộ đếm biết bài tập/mức tải
  (count_k_cơ trên Zenodo).
- So với cột đã khai trước đó, G12 thắng có CI sạch chỉ ở FCF > 0.7 (+0.344), và số này bị
  thổi lên bởi 20.4% hàng phải lùi về count_k.
- G12+k thắng count_k ở cả ba mức lọc và thắng count_k_cơ khi có lọc train, CI sạch
  (+0.174 đến +0.372). Không lọc train, so với count_k_cơ, nó là −0.066 [−0.299, +0.169]:
  không thắng.
- Mức "giảm ≥ 0.5 rep" vẫn không đỡ được; kết luận 10.7.1 không đổi.

Nhật ký: **2026-09-14** — thêm 10.7.4. Không sửa 10.7.1–10.7.3.
