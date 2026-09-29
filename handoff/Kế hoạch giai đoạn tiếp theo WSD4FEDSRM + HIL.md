# Kế hoạch giai đoạn tiếp theo: WSD4FEDSRM + HIL

2026-09-17 · @Someone

## Bối cảnh

Giai đoạn này chuyển phần ML sang WSD4FEDSRM và dùng ADS1292R làm nền triển khai, trong 10 tuần. Kế hoạch chạy được ở cả hai kết cục của buổi họp về WP4.

Điều kiện đầu vào:

- **Zenodo 14182446 đã đóng.** Không đo thêm trên Zenodo trừ khi có decision note mới với lý do độc lập với các con số đã thấy.
- **K1:** G12 chỉ sEMG đạt RMSE 24.33%, bộ đếm (k, cơ) đạt 19.41%. Pipeline: v2b, GT2, 12 cơ, LOSO 13 fold.
- **K2:** khi train không có dải N\_total của tập test, bộ đếm (k, cơ) kém naive 10.62%, G12 hơn naive 9.36%. Đây là luận điểm mạnh nhất còn lại.
- **K3:** thông tin RIR mà sEMG mang gần như trùng với thông tin "đây là bài tập nào".
- **K4:** mốc tháng 4 là NO-GO, GO\_lit = 2.97% \[0.39, 5.22\].
- **Đạo đức:** phí hồ sơ 15 triệu đồng, nhóm chưa chốt tiếp tục WP4 hay không.
- **Phần cứng:** ADS1292R về sau khoảng 2 tuần, tức đầu tuần 3.

## Những gì phải đổi so với plan trước

Plan trước được viết khi chưa đặt bản tổng hợp cạnh nó, nên có sáu chỗ phải sửa. Chỗ quan trọng nhất: câu hỏi chính không còn là "N1 có lặp lại trên WSD không" mà là "sEMG có bền hơn bộ đếm khi mức tải dịch chuyển không".

| Plan trước | Đổi thành | Căn cứ |
| --- | --- | --- |
| Cổng G2: hiệu quả N1 có lặp lại trên WSD | So sEMG với bộ đếm biết mức tải, mọi bảng ba cột naive / bộ đếm / mô hình | §4, §10.3 |
| Cross-dataset trên delta trước và sau, train Zenodo test WSD | Mặc định không làm. Chỉ làm nếu có decision note mới với lý do độc lập | Zenodo đã đóng |
| Chạy lại đặc trưng bằng IIR nhân quả trên Zenodo | Chạy trên WSD | Zenodo đã đóng |
| Dual-head Hybrid làm mô hình trung tâm | RF + G12 là mô hình chính. Không đưa số P1/P2 vào bài | §8, nested LOSO chưa xác nhận |
| Báo "cải thiện %" so với F0 | Mẫu số chính là naive, luôn kèm RMSE tuyệt đối và cột pipeline | §3 |
| "Practical deployability" làm luận điểm | Bài phải đứng trên phép thử độ bền theo mức tải. Deployability chỉ là phần đi kèm | §9, cảnh báo về bộ đếm IMU |

Điểm giữ nguyên: HIL làm phép kiểm phần cứng, self-test chỉ dùng số liệu khi hội đồng đạo đức đã trả lời bằng văn bản.

## Câu hỏi nghiên cứu

WSD4FEDSRM cho làm được đúng phép thử mà Zenodo không làm được: mức tải là biến có kiểm soát, mỗi người tập cả 3 mức với cùng 6 cơ, nên dịch chuyển tải không bị trộn với dịch chuyển cơ như ở §6.

| Mã | Câu hỏi | Thiết kế | Chiều dự đoán theo bản tổng hợp |
| --- | --- | --- | --- |
| W1 | Ở điều kiện bình thường, sEMG có hơn bộ đếm biết mức tải không | LOSO, so G12 với count\_k\_load (k, mức tải, IR/ER) | Bộ đếm thắng, theo K1 |
| W2 | Khi mức tải test không có trong train, ai giữ được trên naive | Lồng LOSO × bỏ mức tải: train 35% + 45% MVIC, test 55% | Bộ đếm xuống dưới naive, sEMG giữ trên naive, theo K2 |
| W3 | Cơ chế K3 có lặp lại không | So khoảng cách sEMG − count\_k với sEMG − count\_k\_load, ở W1 và W2 | Khoảng cách co lại khi bộ đếm biết tải |
| W4 | Đặc trưng sau AFE còn giữ thông tin mỏi không | HIL, xem giai đoạn 3 | Khai trước ngưỡng tương quan |

Quy tắc chung cho W1–W3, lấy từ §10:

- Mọi dự đoán viết vào decision note **trước khi** chạy mô hình trên tín hiệu WSD, cho cả tử lẫn mẫu, cho mọi đầu vào của cấu hình.
- Mỗi họ giả thuyết có `expected_sign`, Holm step-down trong họ, dùng module `verdict()`.
- W2 thêm một đối thủ mạnh hơn count\_k: bộ đếm ngoại suy N\_total theo mức tải từ tập train. Bản tổng hợp ghi rõ đối thủ này chưa được mô phỏng, và thiếu nó thì W2 thắng quá dễ.
- RMSE(FCF) là chính. RIR chỉ báo phụ vì set WSD dài, trần 10 rep sẽ nuốt phần lớn dữ liệu.

## Giai đoạn 1: tuần 1–2, chip chưa về

Việc gì không cần ADS1292R thì làm trước. Việc đầu tiên của cả giai đoạn là decision note, vì mọi thứ sau đó chỉ đọc được nếu note đã khoá trước khi thấy số.

### Trí: ML và thống kê

- [ ] Viết `DECISION_NOTES_wsd_scope.md` đủ 8 mục theo §10.2 cho W1–W3, gồm cả điều khoản dừng cho WSD. Khoá trước khi chạy bất kỳ mô hình nào trên tín hiệu.
- [ ] Viết loader WSD đưa về cùng schema với `n1_features.py` và `eval_protocols.py`.
- [ ] Phân đoạn rep bằng gyro cánh tay trên, 100 Hz. Assert số rep khớp thời lượng trial nhân nhịp metronome trong dung sai khai trước. Kiểm bằng mắt 10% trial, chọn bằng seed cố định.
- [ ] Mô phỏng chỉ nhãn trên WSD, như `sim_wp4_labels.py`: naive, count\_k, count\_k\_load và bộ đếm ngoại suy theo tải. Mục đích là biết đối thủ mạnh cỡ nào trước khi đụng tới sEMG.
- [ ] Chuyển bộ đặc trưng v2b sang lọc IIR nhân quả, ghi rõ trong cột pipeline là một bộ mới.
- [ ] Xuất golden test vectors: vài đoạn raw kèm giá trị đặc trưng tính bằng Python, cho Bình đối chiếu.
- [ ] Viết `TRANSFER_CHECKLIST.md`, thêm cột "áp dụng cho WSD" bên cạnh cột WP4.

### Bình: nhúng

- [ ] Cài bằng C toàn bộ 12 đại lượng nền của v2b, không chỉ 12 nhóm của G12, vì nhóm được chọn in-fold nên đổi theo fold.
- [ ] Đối chiếu với golden vectors, ngưỡng sai lệch khai trước khi so.
- [ ] Chuyển RF sang C bằng emlearn hoặc m2cgen. Đo latency, heap, flash. RF(n=200, depth=10) có thể quá lớn cho flash; nếu phải giảm cây thì báo RMSE đánh đổi qua một note mới.
- [ ] Cài bộ đếm rep bằng IMU trên chip. Thiết bị cần k để chạy mô hình, và bộ đếm cũng là đối thủ phải đo năng lượng cùng.

### Moi: phần cứng

- [ ] Thiết kế rig HIL: vi điều khiển thứ hai với DAC I2S 16-bit, mạch chia áp đưa tín hiệu về mức µV–mV, tạo ngõ vi sai và điện áp common-mode. Mô phỏng trước khi hàn.
- [ ] Soạn cấu hình thanh ghi ADS1292R: 1 kSPS để khớp WSD, gain, RLD.
- [ ] Viết quy trình đo nhiễu quy về đầu vào khi ngắn mạch, CMRR tại 50 Hz, đáp ứng tần số 20–450 Hz.

### Cả nhóm

- [ ] Họp chốt tiếp tục hay dừng WP4.
- [ ] Email hội đồng đạo đức hỏi khả năng miễn hoặc thẩm định rút gọn cho demo kỹ thuật trên chính tác giả.

## Giai đoạn 2: tuần 3–4, bring-up và phép đo chính

Chip về đầu tuần 3. Phần cứng và ML chạy song song, không chờ nhau.

### Moi

- [ ] Đọc thanh ghi ID qua SPI, bật tín hiệu test nội, kiểm tra DRDY.
- [ ] Đo nhiễu quy về đầu vào với đầu vào ngắn mạch, đúng gain và data rate sẽ dùng.
- [ ] Đo CMRR tại 50 Hz và quét đáp ứng tần số 20–450 Hz bằng rig DAC.

### Bình

- [ ] Viết driver ADS1292R theo ngắt DRDY, nối vào pipeline đặc trưng đã chạy ở giai đoạn 1.
- [ ] Đo mất mẫu và jitter lấy mẫu trong ít nhất 30 phút chạy liên tục.

### Trí

- [ ] Chạy W1, W2, W3 đúng như note đã khoá. Không đổi thiết kế sau khi thấy số; nếu note sai thì ghi chỗ sai.
- [ ] Mọi bảng ba cột naive / bộ đếm / mô hình, kèm RMSE tuyệt đối và cột pipeline.
- [ ] CI cluster bootstrap theo subject, 10 000 lần. Jackknife đủ 34 subject, với ngưỡng dịch tương đối tối đa khai trước, theo bài học ở §10.7.
- [ ] Đưa nhóm thứ tự tập (group 1, 2, 3 của WSD) vào phân tích. Các mức tải được làm trong cùng một buổi, nghỉ 10 phút, nên mỏi tích luỹ giữa các task có thể trộn với mức tải.
- [ ] Assert mọi file kết quả chưa tồn tại trước khi ghi.

## Giai đoạn 3: tuần 5–7, HIL toàn chuỗi

Mục tiêu là chứng minh chuỗi DAC → ADS1292R → ESP32-S3 không làm mất thông tin mà giai đoạn 2 đo được trên máy tính.

```mermaid
flowchart LR
  A[Raw WSD<br/>subject giữ ra] --> B[DAC + chia áp]
  B --> C[ADS1292R]
  C --> D[ESP32-S3<br/>đặc trưng + RF]
  D --> E[So với Python<br/>float]
```

Luồng trên chạy lại dữ liệu của đúng các subject bị giữ ra ở từng fold LOSO, nên mô hình trên chip không bao giờ thấy dữ liệu test lúc train.

Báo cáo ba lớp so sánh:

1. Đặc trưng gốc so với đặc trưng thu lại qua AFE: Pearson và Bland–Altman cho RMS, MDF, MNF.
2. FCF dự đoán trên máy tính so với trên chip.
3. RMSE toàn chuỗi so với RMSE offline, vẫn đủ ba cột naive / bộ đếm / mô hình.

Việc đi kèm:

- [ ] Moi: đo dòng tiêu thụ ở 3 chế độ bằng PPK2 nếu mượn được: stream raw qua BLE, gửi đặc trưng, inference trên chip. Thêm chế độ thứ tư là chỉ bộ đếm IMU, vì đó là thiết bị đối thủ rẻ nhất.
- [ ] Bình: đo latency end-to-end từ cuối rep tới lúc có dự đoán.
- [ ] Cả nhóm: self-test chỉ đưa số liệu vào bài khi đã có văn bản của hội đồng. Chưa có thì chỉ dùng ảnh, video làm demo định tính.

## Giai đoạn 4: tuần 8–10, viết bài

Câu chuyện của bài do phán quyết W2 quyết định, không do nhóm chọn sau khi thấy số. Hai nhánh được viết sẵn từ bây giờ.

| Kết quả W2 | Luận điểm bài | Đích nộp |
| --- | --- | --- |
| CONFIRMED trên WSD, cùng chiều với K2 trên Zenodo | sEMG bền trước dịch chuyển mức tải còn bộ đếm gãy, lặp lại trên hai dataset, kèm chuỗi triển khai đo thật | BSPC, tra lại phân hạng trước khi nộp |
| INCONCLUSIVE hoặc REVERSED | Bài phương pháp: bộ đếm rep là đối chứng bắt buộc trong ước lượng mỏi bằng sEMG; F0\_12 ≈ naive khi subject-independent; khung đo HIL | Nhóm Q3, hoặc Sensors nếu phần cứng đủ dày |

Phân công viết:

- **Trí:** Methods, định nghĩa nhãn FCF trên hai dataset, Results ML, thống kê.
- **Bình:** triển khai nhúng, bảng latency, RAM, flash, sai lệch C so với Python.
- **Moi:** thiết kế AFE, rig HIL, bảng nhiễu và CMRR, năng lượng.

Quy tắc cho bản thảo: mọi con số trong bảng có cột pipeline, không trích số P1/P2, không viết "sEMG không mang thông tin" cho một kết quả INCONCLUSIVE.

## Cổng quyết định và điều khoản dừng

Mọi ngưỡng dưới đây phải có con số cụ thể trong decision note trước khi tới cổng. Ngưỡng ghi ở đây là gợi ý, chưa khoá.

| Cổng | Thời điểm | Câu hỏi | Nếu đạt | Nếu không đạt |
| --- | --- | --- | --- | --- |
| G1 | cuối tuần 2 | Phân đoạn rep bằng gyro có sạch ở ≥ 90% trial không | Dùng WSD cho bài toán FCF theo rep | WSD chỉ dùng ở mức trial, tức dự đoán thời điểm kiệt sức; W2 đổi thiết kế qua note mới |
| G2 | cuối tuần 4 | Phán quyết W2 | Nhánh bài độ bền | Nhánh bài phương pháp |
| G3 | cuối tuần 7 | Đặc trưng sau AFE đạt ngưỡng tương quan khai trước không | Viết bài | Quay lại gain, lọc, bố trí mạch trước khi viết |

**Điều khoản dừng cho WSD.** Sau W1–W3 cộng tối đa một phép cắt lát khai đủ năm điều kiện của §10.5, WSD đóng giống Zenodo. Không có vòng tìm lát cắt thứ hai.

## Rủi ro và việc còn nợ

Rủi ro lớn nhất là W2 ra kết quả sạch nhưng không chuyển sang được tập kháng lực thật, vì failure của WSD là Borg 20 chủ quan và tải chỉ 30–60% MVIC.

### Rủi ro

| Rủi ro | Hệ quả | Cách xử lý |
| --- | --- | --- |
| Set WSD rất dài, giống dải L của Zenodo | RIR gần như toàn trần 10 rep; neo trong set phủ ít nên không kiểm được vấn đề neo nhiễm mỏi của set ngắn | Báo FCF là chính; ghi vào Limitations là WSD không trả lời câu hỏi set ngắn |
| Failure là Borg 20, không phải technical failure | Nhãn N\_total nhiễu hơn và khác định nghĩa của nhóm | Nêu rõ định nghĩa trong Methods, không gộp nhãn hai dataset |
| Thứ tự task trộn với mức tải | W2 có thể đo mỏi tích luỹ thay vì mức tải | Đưa nhóm thứ tự vào phân tích, khai trong note |
| RF quá lớn cho flash | Mô hình trên chip khác mô hình offline | Giảm cây qua note mới, báo RMSE đánh đổi |
| Chip trễ hơn 2 tuần | Giai đoạn 2 lùi | Giai đoạn 1 kéo dài được, vì phần SIL và ML không cần chip |

### Việc nợ từ Phụ lục C

| # | Việc | Trong giai đoạn này |
| --- | --- | --- |
| 1 | Nộp hồ sơ đạo đức | Phụ thuộc buổi họp; không chặn kế hoạch này |
| 2 | Mở rộng `sim_wp4_labels.py` | Chỉ làm nếu tiếp tục WP4 |
| 3–4 | Ngưỡng σ và chi tiết set neo | Chỉ làm nếu tiếp tục WP4 |
| 5 | Xác nhận nested LOSO cho P1/P2 | Không chặn, vì số deep learning không vào bài |
| 6 | Ablation A2 cho N2 | Hoãn; RIR trên WSD bị trần nên không phải nơi làm A2 |
| 7 | Nhiễu RTI và CMRR của ADS1292R | Moi, tuần 3–4 |
| 8 | `TRANSFER_CHECKLIST.md` | Trí, tuần 1, thêm cột WSD |
