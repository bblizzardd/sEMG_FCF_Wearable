# CONTEXT HANDOFF v2 — Dự án Wearable sEMG Fatigue Classification
*(Bản cập nhật — nối tiếp và mở rộng bản v1, phản ánh toàn bộ tiến độ Sprint 0-3 của WP1/WP2)*

## 1. BÀI TOÁN ĐANG GIẢI QUYẾT (không đổi)

Xây dựng thiết bị đeo Edge AI đo sEMG thời gian thực để:
- Phân loại mức độ mỏi cơ đa giai đoạn khi tập kháng lực (gym)
- Ước tính **FCF** (Fraction of Cycles to Fatigue) và **RIR** (Reps in Reserve)
- Đối chiếu với số reps thực tế để đánh giá hiệu quả 1 set tập

**Mục tiêu:** công bố bài báo **Q2** trong 12 tháng + công bố dataset tự thu (Zenodo DOI). Phải vượt qua 3 công trình cạnh tranh **[C1]** (Kiki et al., arXiv:2602.15684 — "bài phải vượt qua", RF/XGB/CNN dự đoán FCF, subject-specific, RMSE 20.8-27%), **[C2]** (JEK 01/2026, isometric biceps), **[C3]** (arXiv:2512.11854, chỉ IMU cổ tay, ResNet+LSTM, binary near-failure, cần Raspberry Pi 5/iPhone 16).

**5 novelty N1-N5** (từ tài liệu thầy): N1 = rep-anchored z-score normalization (**Go/No-Go tháng 4: cải thiện RMSE ≥15% so với baseline [C1]**), N2 = dual-head FCF+RIR, N3 = kiểm chứng chéo bằng velocity loss (IMU 6 trục), N4/N5 chưa thảo luận chi tiết.

## 2. DATASET (không đổi)

Zenodo 14182446, 13 subjects, sEMG 1259Hz, 12 trial/subject (8 uni-articular + 4 Complex "_C"), nghỉ 5 phút giữa trial (đo tách rời, không đồng thời 2 tay). Nhóm cơ: Deltoid Anterior/Posterior/Medius, Biceps Brachii (L/R).

## 3. PIPELINE ĐÃ XÂY DỰNG — TRẠNG THÁI HIỆN TẠI

### 3.1. Trích xuất đặc trưng (per_cycle_features.csv)
- Segment theo từng rep (`segment_reps()`, dựa trên peak/valley detection từ RMS envelope của tín hiệu đã lọc Butterworth bandpass 20-450Hz)
- 13,546 reps thô × 35 cột (MNF/MDF/TP/RMS × max/min/mean, cho mỗi 1/3 chu kỳ, N1-normalized)
- Target: `FCF = rep_idx/N_total` (0-1), `RIR_clipped = min(N_total - rep_idx, 10)` (0-10 reps)

### 3.2. Sprint 1 — Làm sạch dữ liệu
- **IQR per-muscle filter** (Tukey fence, KHÔNG dùng z-score vì n=13/muscle quá nhỏ khiến std bất ổn) — loại 2,805/13,546 reps → còn **10,741 reps**
- Danh sách trial bị loại đã ghi log cụ thể (ví dụ: L DELTOID ANTERIOR C S8T10 N=425, R DELTOID POSTERIOR C S13T11 N=493...)

### 3.3. Sprint 2 — Protocol đánh giá
- **S0 (Leave-One-Trial-Out, subject-specific)**: tái hiện đúng điều kiện [C1] (train/test trên cùng người)
- **LOSO (13-fold cross-subject)**: đánh giá tổng quát hóa sang người lạ — đây là đóng góp mới, [C1] không làm được

### 3.4. Bug đã phát hiện và sửa
- **Bug RIR nghiêm trọng**: hàm `run_loso`/`run_subject_specific_LOTO` hard-code `clip(0,1)` và `*100` cho MỌI target — đúng cho FCF nhưng sai hoàn toàn cho RIR (thang 0-10 reps). Kết quả cũ: MAE=824.27 (vô nghĩa). Đã sửa bằng cách tham số hóa `TARGET_SPEC` (y_range, scale_pct) theo từng target.

### 3.5. Kết quả N1 trên FCF (sau khi sửa bug)
| Cấu hình | RMSE F0 | RMSE F1(N1) | Improvement |
|---|---|---|---|
| Toàn bộ 12 cơ (LOSO) | 28.80% | 26.92% | 6.5% (NO-GO) |
| Toàn bộ 12 cơ, RF/XGB | — | — | Wilcoxon p=0.0005/0.0024 (SIG), nhưng LR bị N1 làm **hại** (p=0.84, n.s., hoặc âm ở LOTO) |
| 3 cơ sạch (L DEL ANTERIOR, R DEL MEDIUS, L BICEPS) | 29.52% | 25.57% | 13.4% (NO-GO, sát ngưỡng) |
| 3 cơ sạch + N1 + slope5 | 29.52% | 24.56% | **16.8% (GO)** |

**Phát hiện quan trọng:** việc lọc cơ sạch không chỉ là "điều kiện nền" — nó **khuếch đại gấp đôi** hiệu ứng N1 (6.5%→13.4%), không phải 2 yếu tố độc lập cộng tuyến tính.

### 3.6. RIR — vấn đề Ceiling Effect (CHƯA giải quyết triệt để)
- **86.9%** giá trị RIR_clipped bị đóng băng ở giá trị cap=10 → naive baseline "ăn gian" (MAE=1.30) nhưng R² âm (model không học được gì thật)
- Đã thử hạ cap xuống 5: **làm tệ hơn** (93.4% đóng băng, R²=-0.226) — đã loại bỏ hướng này
- Đã thử chỉ đánh giá vùng RIR<10 (near-failure): naive baseline vùng đó = 4.78 reps, RF chỉ đạt 4.45 reps — cải thiện khiêm tốn, **chưa phải kết quả mạnh**, cần tiếp tục cải thiện trước khi báo cáo N2 hoàn chỉnh

### 3.7. Temporal Feature Engineering — phát hiện Leakage nghiêm trọng (đã xử lý)
- Thử thêm `rep_idx_so_far`, `elapsed_time_s`, `MNF_mean_N1_slope5` vào feature set → RMSE giảm giả tạo từ 26.92%→20.12%
- **Phát hiện leakage**: feature importance cho thấy `elapsed_time_s` chiếm 67.9% importance; test cực đoan (chỉ dùng rep_idx+elapsed_time, KHÔNG sEMG) vẫn cho RMSE=20.02% ≈ 20.12% → xác nhận model chỉ đang "đọc đồng hồ", không dùng tín hiệu sinh lý
- **Đã sửa**: loại `rep_idx_so_far` và `elapsed_time_s` (leak trực tiếp với công thức FCF=rep_idx/N_total), chỉ giữ `MNF_mean_N1_slope5` (rolling slope, phái sinh từ tín hiệu sEMG thật, không leak) → RMSE 26.92%→26.20% (cải thiện thật nhưng nhỏ, 2.6%, p=0.0034 SIG)
- **Kết luận về LSTM/GRU**: SAU KHI loại leakage, temporal context chỉ giúp cải thiện khiêm tốn (2.6%) — **chưa có bằng chứng thực nghiệm đủ mạnh để bắt buộc chuyển sang sequence model (LSTM/GRU)**. Đề xuất từ 1 nguồn tư vấn ngoài (dựa trên kết quả leak giả) về việc "cần LSTM/GRU vì RIR sequence-dependent" đã bị bác bỏ bằng thực nghiệm.

### 3.8. Kết quả Go/No-Go hiện tại — GO nhưng có điều kiện cần làm rõ với thầy
- **16.8% ≥ 15% → về mặt kỹ thuật là GO**
- Nhưng: (a) đạt được trên tập con 3/12 nhóm cơ, không phải toàn bộ dataset — cần hỏi thầy ngưỡng 15% áp cho N1 độc lập hay cho toàn bộ pipeline cải tiến (chọn cơ + N1 + slope5); (b) 3 cơ "sạch" chỉ có 1/2 khớp với protocol thực nghiệm chính thức (xem mục 4)
- Bảng ablation tách bạch từng đóng góp đã có sẵn, sẵn sàng trình bày minh bạch với thầy

## 4. VẤN ĐỀ QUAN TRỌNG CHƯA GIẢI QUYẾT — Bicep Curl vs Lat Pull Down

- **Bicep Curl**: an toàn — Biceps Brachii nằm trong danh sách "3 cơ sạch", đóng góp trực tiếp vào kết quả GO 16.8%. Có cơ sở kỳ vọng hợp lý (không phải bảo chứng chắc chắn, vì thiết bị/điện cực tự làm sẽ khác dataset Zenodo)
- **Lat Pull Down**: RỦI RO CAO — cơ chủ vận (Latissimus Dorsi) hoàn toàn không có trong dataset Zenodo, và đây là chuyển động đa khớp phức hợp giống dạng "Complex" (_C) trong dataset — nhóm cơ dạng này có nguy cơ over-segmentation cao (đã bắt đầu điều tra, xem mục 5)
- **Giải pháp đề xuất (chưa triển khai)**: dùng N3 (IMU 6 trục) làm "mỏ neo cơ học" để cắt rep cho Lat Pull Down, thay vì peak-detection từ sEMG — sEMG chỉ tính feature sau khi IMU đã xác định ranh giới rep. Cần quyết định: áp dụng IMU-segmentation cho TẤT CẢ bài tập tự thu hay chỉ riêng Lat Pull Down (ảnh hưởng tới cách viết N3 trong bài báo — cần làm rõ N3 có 2 chức năng: ground-truth độc lập VÀ cắt rep).

## 5. VẤN ĐỀ ĐANG ĐIỀU TRA — Reproducibility của `segment_reps()` (CHƯA GIẢI QUYẾT, ƯU TIÊN CAO)

- Chạy Sprint 0 visual validation cho 3 trial Complex có N cao nhất: phát hiện 2/3 trial đã bị loại bởi IQR filter từ trước (S8T9 N=409>fence 387, S13T11 N=493>fence 351) — chỉ còn S8T11 (N=344) thực sự nằm trong tập train
- Zoom 0-30s vào S8T11: không thấy double-peak rõ ràng, nhưng phát hiện 3 peak đầu có nhịp nhanh bất thường (~1.5-1.8s) so với phần sau ổn định (~4.2-4.6s)
- Chạy phân tích interval trên 10 trial "survivor" khác: **kết quả MÂU THUẪN với chính số liệu đọc bằng mắt từ hình zoom cho cùng 1 trial S8T11** (code báo n_early=1, mean=3.63s; đọc tay từ hình ra n=3, mean≈2.33s)
- **Nghi ngờ nghiêm trọng**: `segment_reps()` hoặc `get_prime_mover()` có thể KHÔNG deterministic/reproducible — nếu đúng, ảnh hưởng tới tính hợp lệ của toàn bộ 10,741 reps đang dùng để train model
- **Việc cần làm ngay** (chưa thực hiện): chạy `segment_reps()` 2 lần trên cùng input, so sánh kết quả có giống hệt nhau không, trước khi tin tưởng thêm bất kỳ phân tích segmentation nào

## 6. VẤN ĐỀ KỸ THUẬT ĐANG HỎI — Caching để tránh train lại mỗi lần chạy notebook

Đã đề xuất giải pháp dùng `joblib`/CSV caching (hàm `cached_run_loso()`, kèm cơ chế `data_hash()` để tự động invalidate cache khi dữ liệu/code thay đổi — quan trọng vì đang trong giai đoạn sửa `segment_reps()` liên tục nên dễ dùng nhầm cache cũ). **Chưa xác nhận đã áp dụng vào code thực tế** — 2 lần upload code/kết quả training cũ gần đây đều bị lỗi hiển thị trống (vấn đề kỹ thuật khi upload file trong hội thoại này, chưa rõ nguyên nhân).

## 7. VIỆC ƯU TIÊN TIẾP THEO (theo thứ tự)

1. **[Ưu tiên cao nhất]** Kiểm tra reproducibility của `segment_reps()`/`get_prime_mover()` — chạy 2 lần trên cùng input, xác nhận kết quả giống hệt nhau. Đây là rủi ro nghiêm trọng nhất hiện tại vì ảnh hưởng toàn bộ dữ liệu train.
2. Sửa lại phương pháp đo warmup effect — dùng số rep cố định thay vì cửa sổ thời gian cố định (n_early hiện tại chỉ 1-3, quá nhỏ để có ý nghĩa thống kê)
3. Thiết lập caching cho model (joblib + data hash invalidation) để tăng tốc vòng lặp thử nghiệm
4. Cải thiện RIR near-failure prediction (hiện chỉ nhỉnh hơn naive baseline chút ít: 4.45 vs 4.78 MAE) — có thể cần thêm đặc trưng hoặc feature selection tốt hơn
5. Làm rõ với thầy: định nghĩa chính xác ngưỡng Go/No-Go 15% (áp cho N1 độc lập hay toàn hệ thống), và quyết định phạm vi nhóm cơ (3 cơ sạch hay toàn bộ 12) cho các bước tiếp theo
6. Quyết định thiết kế: IMU-based segmentation áp dụng cho toàn bộ bài tập tự thu hay chỉ riêng Lat Pull Down
7. Sau khi (1)-(2) xác nhận ổn, chạy lại toàn bộ pipeline Sprint 1-3 để đảm bảo con số 16.8% GO là dựa trên dữ liệu segmentation đáng tin cậy — hiện tại con số này được tính TRƯỚC KHI phát hiện vấn đề reproducibility ở mục 5, nên cần re-verify

## 8. THÔNG TIN KHÔNG ĐỔI (tham chiếu từ bản v1)

- Nhóm 4 người: Trí (SV2 Signal Processing & ML, đồng thời Nhóm trưởng, đang lead giai đoạn 1&5), Moi (SV1 Hardware), Bình (SV3 Embedded), La (SV4 Experimental & Stats)
- Timeline WP0-WP8, 12 tháng, milestone go/no-go tháng 4 (N1≥15%) và tháng 8 (≥20 subjects)
- Phần cứng: ADS1292R (khó mua VN) hoặc phương án hybrid AD620/INA128 + MCP3208/ADS1015; ESP32-S3; IMU ICM-42688-P/MPU6050; 2000Hz sampling
- Bối cảnh cá nhân: SV năm 2-3 HUST, học ET3250 Digital Communication kỳ tới, mentor @Nhdungset
