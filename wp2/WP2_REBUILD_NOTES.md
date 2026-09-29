# WP2 — Dựng lại pipeline deep learning: chẩn đoán, kết quả, kế hoạch

Tài liệu này thay thế phần WP2 trong CONTEXT_HANDOFF_v5 (mục 4 và mục 6.1).

---

## 1. Phát hiện quan trọng nhất: toàn bộ so sánh kiến trúc ở v5 đang diễn ra quanh mức naive

`FCF = rep_idx / N_total`, nên trong mỗi trial, FCF là **uniform[0,1] theo đúng định
nghĩa**. Độ lệch chuẩn của uniform[0,1] là 0.2887. Suy ra: một model dự đoán hằng số
0.5 cho **RMSE ≈ 28.9% ở mọi subject**, không cần nhìn tín hiệu sEMG.

Đối chiếu với các con số ở handoff v5 mục 4.2–4.3:

| Cấu hình (v5) | FCF RMSE | Cách naive 28.9% |
|---|---|---|
| P1 | 28.0–28.1% | 0.8pp |
| P2 | 28.83–30.92% | 0 đến −2pp (tệ hơn naive) |
| Hybrid + Sigmoid | 28.53% | 0.4pp |
| Hybrid không Sigmoid | 28.95% | 0 |

Toàn bộ chuỗi thí nghiệm cô lập biến ở mục 4.2 đang phân biệt giữa các cách **thất
bại** khác nhau, không phải giữa các mức **học được tín hiệu**. Paired test ra SIG
(p=0.0045) vẫn đúng về thống kê, nhưng hiệu ứng nó đo được nằm trong dải ±1pp quanh
một predictor hằng số. Kết luận "Sigmoid đóng vai trò bounded prior" ở mục 4.3 vì thế
chưa đủ căn cứ — cần chạy lại với naive baseline đặt cạnh trước khi đưa vào paper.

Đây đúng là cái bẫy đã gặp một lần ở mục 3.3 với RIR. Lần đó phát hiện được vì đã
chạy `DummyRegressor`. Lần này không ai chạy naive cho WP2 nên nó lọt.

**Quy tắc nên áp dụng từ giờ: mọi bảng kết quả WP2 phải có dòng naive ở trên cùng.**
`NaiveMean` đã được đưa vào `MODEL_REGISTRY` và chạy qua đúng pipeline, đúng fold,
đúng scaler như mọi model khác.

---

## 2. Bốn lỗi trong code cũ

### 2.1. Early stopping đọc thẳng test set (nghiêm trọng nhất)

`dual_head_model.py`, `run_dual_head_loso`, dòng 482–484:

```python
trainer.train(train_loader, val_loader=test_loader, epochs=epochs, verbose=verbose)
```

Cả early stopping lẫn `ReduceLROnPlateau` đều chọn epoch tốt nhất trên chính subject
test. Handoff v5 mục 6.1 ghi là "early-stopping dựa trên train loss" — file thực tế
còn nặng hơn thế. Mọi số WP2 hiện có đều không dùng được cho paper, và vi phạm trực
tiếp mục 6.3 kế hoạch ("nested CV trên tập train, không bao giờ chạm tập test").

Bản mới dùng nested split **theo subject**:

```
13 subject
  └─ outer fold: 1 test  (không đụng đến cho tới lúc kết thúc)
       └─ 12 còn lại
            ├─ inner train : 9 subject
            └─ inner val   : 3 subject   ← early stopping + scheduler ở đây
```

Chia inner theo subject chứ không theo rep: chia ngẫu nhiên theo rep sẽ khiến val và
train chứa cùng người, cùng trial, cùng window chồng lấn — val loss lạc quan giả và
early stopping mất tác dụng.

### 2.2. Không scale feature

`run_dual_head_loso` đưa thẳng `df[feat_cols].values` vào MLP/CNN/GRU. Trên dữ liệu
thật: `MNF_mean` ≈ 80, `TP_mean` ≈ 0.022, `RMS_mean` ≈ 0.00011 — chênh 6 bậc độ lớn.
RF không quan tâm, mạng nơ-ron thì hỏng. Nếu chỉ dùng cột `_N1` thì đỡ vì đã z-score,
nhưng `_ratio` / `_diff` / `slope5` thì không.

Bản mới: `StandardScaler` fit trên outer-train (12 subject), apply cho val và test.

### 2.3. Hai nhánh loss lệch thang gần 10 lần

Đo trên chính dữ liệu sau IQR filter:

```
Var(FCF) = 0.083        -> MSE(FCF) của naive ≈ 0.083
E|RIR − mean| = 1.254   -> Huber(RIR) của naive ≈ 0.75
```

Nhánh RIR nặng hơn nhánh FCF khoảng 9×. Với λ=0.7, tỉ lệ đóng góp thực tế là
0.058 : 0.226 — RIR vẫn áp đảo 4×. Phải tới λ≈0.9 hai nhánh mới cân.

Đây là lời giải thích định lượng cho hiện tượng "FCF RMSE tăng khi λ tăng, ngược trực
giác" ở mục 4.2: trong gần như toàn bộ khoảng quét λ, gradient của FCF bị nhấn chìm,
nên λ gần như không điều khiển được gì và những gì quan sát được chủ yếu là nhiễu.

Bản mới đưa RIR về thang [0,1] (chia `RIR_CEILING`=10) ngay ở tầng data, nhờ đó λ
mang đúng nghĩa "tỉ trọng giữa hai nhiệm vụ". Có thêm cờ `auto_balance` chuẩn hoá
theo phương sai target nếu muốn chặt hơn.

### 2.4. `SmoothL1Loss(beta=1.0)` trên thang reps không còn là Huber

Sai số RIR điển hình 3–4 reps, luôn lớn hơn `beta=1.0`, nên loss chạy hoàn toàn ở
nhánh tuyến tính: L1 thuần, mất tính chất bậc hai gần 0 mà thầy muốn. Trên thang
[0,1], `beta=0.1` tương đương ngưỡng 1 rep, đúng tinh thần ban đầu.

### 2.5. (không phải lỗi, nhưng làm hỏng paired test)

`create_sequences` sinh số sample khác với per-rep mode, nên "P1 vs P2" ở v5 là so
trên hai tập sample khác nhau. Bản mới build window **một lần**, mọi model nhận chung
tensor `(B, W, F)`; P1 tự lấy timestep cuối bên trong `forward`. Số sample luôn khớp.

---

## 3. Kết quả thật của bản dựng lại

Điều kiện: 5069 reps, 8 cơ uni-articular (theo quyết định A7 của WP1), 13 subject,
feature set `F1_ZSCORE` (12 cột), W=5, λ=0.5, LOSO 13 fold, nested val 3 subject,
60 epoch / patience 15, CPU.

| Model | params | FCF RMSE (%) | R² FCF | RIR MAE nf (reps) | bias RIR nf |
|---|---|---|---|---|---|
| naive | 2 | 28.87 ± 0.00 | 0.000 | **2.53 ± 0.00** | −0.64 |
| P1_MLP | 978 | 28.20 ± 0.54 | 0.045 | 3.12 ± 0.26 | −2.25 |
| **P2_CNNonly** | 5,538 | **26.27 ± 1.77** | **0.168** | 3.97 ± 0.38 | −3.73 |
| P2_CNNLSTM | 13,986 | 27.56 ± 4.51 | 0.066 | 4.74 ± 0.33 | −4.24 |
| P2_CNNGRU | 11,874 | 27.35 ± 3.29 | 0.090 | 4.64 ± 0.37 | −4.23 |
| Hybrid_GRU | 12,852 | 27.08 ± 3.32 | 0.108 | 4.85 ± 0.38 | −4.26 |

Wilcoxon paired, n=13, baseline = naive:

```
FCF:  P1_MLP      +0.67pp  p=0.0005 [SIG]
      P2_CNNonly  +2.60pp  p=0.0012 [SIG]
      P2_CNNGRU   +1.52pp  p=0.1099 [n.s.]
      Hybrid_GRU  +1.79pp  p=0.0681 [n.s.]
      P2_CNNLSTM  +1.31pp  p=0.2734 [n.s.]

RIR:  mọi model đều TỆ HƠN naive, p=0.0002 [SIG] cho tất cả
```

### Ba điều rút ra

**(a) CNN thuần thắng, phần hồi tiếp đang làm hại.** `P2_CNNonly` (bỏ GRU/LSTM, thay
bằng global average pooling) vừa tốt nhất về FCF vừa ổn định nhất trong nhóm windowed
(std 1.77 so với 3.3–4.5 của GRU/LSTM). Std của LSTM/GRU lớn tới mức Wilcoxon không
kết luận được gì. Điều này **ngược với kết luận mục 4.3 của v5** ("window có ích thật,
mạnh, ổn định cho RIR"). Khác biệt có thể do bản cũ chọn epoch trên test set — một
model bất ổn được "cứu" bởi việc chọn epoch may mắn trên chính test.

Lợi ích kèm theo nếu CNN thuần đứng vững sau khi tune: bỏ được RNN thì việc nhúng lên
ESP32-S3 dễ hơn nhiều (TFLite Micro hỗ trợ Conv1D tốt hơn hẳn GRU/LSTM có trạng thái).

**(b) Head RIR đang hỏng, và càng nhiều capacity càng hỏng nặng.** Thứ tự bias RIR
đúng bằng thứ tự capacity: naive −0.64 → P1 −2.25 → CNNonly −3.73 → GRU/LSTM/Hybrid
≈ −4.2 đến −4.3. Nguyên nhân là hiệu ứng trần: 81.7% rep trong subset uni-articular có
`RIR_clipped = 10`, nên model bị kéo về phía trần và over-predict trong vùng
near-failure.

**Cảnh báo về quy ước dấu:** `stats_utils.bland_altman_plot` tính `diff = actual −
predicted`. Vậy `mean_diff` âm nghĩa là **predicted > actual**, tức model báo *còn
nhiều rep hơn thực tế*. Handoff v5 mục 3.4 ghi bias −2.647 và diễn giải là "model
under-predict RIR tới 8.5 reps → dừng tập sớm" — theo quy ước dấu của chính hàm đó
thì phải là ngược lại: model báo còn nhiều rep hơn thực có, người tập sẽ **vượt quá
điểm failure**. Đây là khác biệt quan trọng về mặt an toàn khi viết Discussion, nên
kiểm tra lại trước khi đưa vào bản thảo.

**(c) Censored loss KHÔNG cứu được head RIR (kết quả âm).** Giả thuyết ban đầu:
`RIR_clipped = 10` nghĩa là "ít nhất 10" chứ không phải "đúng 10", nên dùng Tobit loss
chỉ phạt khi dự đoán thấp hơn trần. Kết quả thực đo:

| | RIR MAE nf | bias |
|---|---|---|
| P1_MLP standard | 3.12 | −2.25 |
| P1_MLP censored | 4.90 | −4.86 |
| P2_CNNonly standard | 3.97 | −3.73 |
| P2_CNNonly censored | 4.67 | −4.30 |

Tệ hơn hẳn, và lý do rõ ràng khi nhìn lại: bỏ hình phạt cho việc dự đoán vượt trần tức
là gỡ đi lực duy nhất kéo dự đoán xuống. Hướng đi đúng phải ngược lại — cần thứ **kéo
dự đoán xuống trong vùng near-failure**, ví dụ sample weighting theo RIR, hoặc lọc
train theo FCF như đã làm ở WP1 mục 3.2 (hướng đó đã chứng minh có hiệu quả thật
~6–7% so naive).

Kết quả âm này vẫn nên giữ trong bảng ablation của paper: nó trả lời trước một câu hỏi
reviewer chắc chắn sẽ hỏi về cách xử lý censoring.

---

## 4. Cấu trúc package

Đặt 6 file vào `preprocessing/` (cùng chỗ với `iqr_filter.py`, `n1_features.py`,
`eval_protocols.py`, `stats_utils.py` — các module cũ được dùng lại nguyên vẹn).

| File | Vai trò |
|---|---|
| `wp2_data.py` | load → IQR → feature set → build window một lần; RIR về thang [0,1] |
| `wp2_models.py` | `naive`, `P1_MLP`, `P2_CNNonly`, `P2_CNNLSTM`, `P2_CNNGRU`, `Hybrid_GRU` |
| `wp2_losses.py` | loss cân thang, `huber_beta=0.1`, tuỳ chọn censored |
| `wp2_engine.py` | nested split theo subject, scaler theo fold, seed cố định, 3 tiêu chí chọn epoch |
| `wp2_report.py` | nối vào `stats_utils` / `compare_paired` sẵn có; bảng tổng hợp; export Excel |
| `run_wp2.py` | CLI: `--smoke`, `--exp arch|window|lambda|censored` |
| `wp2_colab.ipynb` | notebook chạy thẳng trên Colab, 11 cell |

Về **3 tiêu chí chọn epoch**: một checkpoint không thể tối ưu đồng thời cả hai head.
Bản mới lưu riêng `combined` / `fcf` / `rir` và trả cả ba trong cột `select`.

- `select='combined'` là con số **phải báo cáo** cho model triển khai (thiết bị chỉ
  nạp được một model).
- `select='fcf'` và `select='rir'` chỉ dùng cho bảng "trần hiệu năng từng head", phải
  ghi rõ đó là hai checkpoint khác nhau.

Việc bản cũ chọn epoch theo loss tổng rồi báo cáo cả hai metric là một nguồn "nhiễu
kiến trúc" giả, vì hai head đạt đỉnh ở hai thời điểm khác nhau.

---

## 5. Thứ tự việc cần làm

**Trước tiên, đừng tune hyperparameter.** Ở mức FCF R² = 0.17 và head RIR thua naive,
tune learning rate hay dropout không thay đổi bản chất.

1. **Chạy lại Cell 4 + Cell 5 trên Colab**, xác nhận bảng ở mục 3 tái lập được với
   150 epoch (số ở trên chạy 60 epoch trên CPU).
2. **Quyết định số phận head RIR.** Ba lựa chọn, chọn một rồi làm tới:
   - (a) Bỏ head RIR khỏi WP2, chỉ giữ FCF; RIR suy ra từ FCF và trình bày phần bù sai
     số truyền theo đúng N2 lý thuyết. Trung thực và gọn.
   - (b) Giữ dual-head nhưng huấn luyện head RIR **chỉ trên vùng near-failure** (lọc
     train theo FCF, đúng hướng đã hiệu quả ở WP1 mục 3.2).
   - (c) Đổi head RIR thành phân loại "RIR ≤ 2" như [C3] để so trực tiếp với SOTA,
     tránh hẳn bài toán hồi quy trên dữ liệu 81.7% ở trần.
   Khuyến nghị: (b) trước, vì đã có bằng chứng ở WP1; (a) là phương án lùi an toàn.
3. **Chạy E2 (quét W)** với `P2_CNNonly`. Nếu W=1 ngang W=5 thì window không đóng góp
   gì cho FCF, và câu chuyện WP2 phải viết lại quanh N1 chứ không phải kiến trúc.
4. **Chạy E3 (quét λ)** trên thang loss đã cân — đây mới là lần quét λ đầu tiên có
   nghĩa.
5. **So với RF cùng điều kiện**: `run_wp2.py --with-rf`. Con số RF 25.12–23.27% trong
   handoff được tính trên subset cơ và feature set khác, đem so trực tiếp với deep
   model là so lệch điều kiện.
6. Chỉ khi deep model vượt được cả naive lẫn RF một cách có ý nghĩa thì mới tune
   hyperparameter và viết mục 4 của bản thảo.

Mốc Go/No-Go tháng 4 trong kế hoạch nên được đọc lại dưới ánh sáng này: nếu sau bước
2–5 mà deep model vẫn không vượt RF, kết luận đúng đắn cho paper là "trên dữ liệu
endurance công khai, mô hình cây với đặc trưng neo theo rep (N1) vượt trội so với deep
learning" — đó vẫn là một kết quả công bố được, và nó củng cố lựa chọn model nhẹ cho
thiết bị nhúng ở N5.

---

## 6. Điểm cần xác nhận với thầy

1. Head RIR nên đi theo hướng (a), (b) hay (c) ở mục 5.2?
2. Ngưỡng Go/No-Go 15% áp cho FCF RMSE đo **so với naive** hay **so với F0 baseline**?
   Hai mẫu số cho hai câu chuyện khác nhau (đây là phiên bản WP2 của tranh cãi
   19.2% vs 20.23% ở WP1).
3. Quy ước dấu Bland-Altman ở mục 3(b) — xác nhận lại hướng diễn giải an toàn trước
   khi viết Discussion.
