# DECISION NOTE — N1-A DẠNG RATIO, VÀ ĐỊNH NGHĨA LẠI A1 (WSD4FEDSRM)

**Ngày:** 2026-09-18 · **Nhánh:** `tri` · **Người quyết:** trưởng nhóm
**Sửa thiết kế đã khoá ở:** `DECISION_NOTES_wsd_scope.md` (T0) §2.2 và §4.2
**Không sửa §1–§8 của T0.** Kết quả đo nằm ở §9 của T0.
**Cùng cấp với:** `DECISION_NOTES_wsd_g1_dk2.md`

---

## §1. LÝ DO CƠ CHẾ — σ không ước lượng được từ MVIC

T0 §2.2 khoá N1-A (neo từ MVIC) làm cấu hình chính nhưng không nói lấy μ và σ ở đâu. Đo trên **408 tổ hợp** (34 subject × 6 cơ × 2 động tác), label-free:

| Phép đo | Kết quả |
|---|---|
| Số cửa sổ 3 s **không chồng nhau** trong vùng ≥50% đỉnh bao | trung vị **1**; **32.1%** có **0**; chỉ 10.7% có ≥2; chỉ **1.0%** có ≥3 |
| Tỉ số plateau / cả trial | **2.03×** (IQR 1.73–2.26) — pha nghỉ chiếm phần lớn trial |

Vùng co cơ thật chỉ chứa trung vị **một** cửa sổ 3 s. Gộp cả hai lần đo MVIC thì tốt nhất được **n = 2**, đúng trường hợp §7 bản tổng hợp Zenodo đã bác: với n = 2, σ mẫu chỉ có một bậc tự do (σ = |x₁−x₂|/√2) nên z nổ khi hai giá trị gần nhau.

**Quyết định: N1-A dùng dạng ratio, chỉ cần μ, không dùng σ.**

Đây **không phải phương án tạm.** Chuẩn hoá theo MVC là thông lệ của y văn sEMG và là chính thứ [C1] làm, nên N1-A dạng ratio là bản neo-ngoài-set đúng chuẩn ngành. Phát biểu của W0 vì thế mạnh lên, không yếu đi.

**Hai lối bị loại:**
- **Lấy cửa sổ trên cả trial MVIC để đủ n ≥ 3:** loại. Pha nghỉ thấp hơn plateau 2.03 lần nên σ sẽ chủ yếu mã hoá *nghỉ bao lâu* — nhiễu **có cấu trúc**, tệ hơn không có σ.
- **Hạ N1-A, lấy N1-B làm chính:** loại. Trái T0 §2.2 và đâm thẳng vào bức tường mà plan §2.3 đã dự báo (độ phủ 3/N trung vị 0.146), tức bỏ luôn lý do số 2 khiến WSD đáng làm.

## §2. DẠNG CHUẨN HOÁ: log(x/μ), đã kiểm chứ không khoá mù

Quy tắc khai trước: *có cột nhận giá trị ≤ 0 hoặc đổi dấu → log không dùng được.*

Đo trên 12 trial × 6 cơ (seed 42, **1 908 hàng rep**, 72 neo MVIC), kiểm trên **chính tỉ số** `r = x/μ` chứ không chỉ trên `x` và `μ` riêng lẻ:

| | Kết quả |
|---|---|
| Số cột có `x ≤ 0`, `μ ≤ 0`, hoặc `r ≤ 0` | **0 / 54** |
| Dải động của `r` ở các cột công suất | `TP_max` [0.0061, **2609**], `SM1_max` [0.0073, **2643**], `SM2_max` [0.0124, 1763], `SM3_max` [0.0218, 1005] |
| Dải động của `r` ở các cột tần số | hẹp, ví dụ `MNF_mean` [0.579, 1.795] |

**Kết luận: dùng `ln(x/μ)`.** Các cột công suất có `r` trải **5–6 bậc độ lớn** với trung vị ~0.49 — đúng loại phân bố mà log sinh ra để ổn định phương sai. Lý do của trưởng nhóm được số liệu xác nhận mạnh hơn dự kiến.

Áp dụng **đồng nhất cho cả hai nhánh** của A1, vì A1 chỉ được phép đổi một trục (xem §3).

| Hậu tố cột | Định nghĩa |
|---|---|
| `_lnA` | `ln(x / μ_MVIC)` — **N1-A-ratio**, neo ngoài set |
| `_lnB` | `ln(x / x̄_{1:3})` — **N1-B-ratio**, neo trong set |
| `_N1` | `(x − μ_{1:3}) / σ_{1:3}` — N1-B z-score, **cấu hình phụ**, để nối được với kết quả Zenodo; **không** nằm trong A1 |

## §3. ĐỊNH NGHĨA LẠI A1 — đổi đúng MỘT trục

**A1 cũ** so `x/μ_MVIC` với z-score neo trong set, tức khác nhau ở **cả hai** trục: *nguồn neo* và *dạng chuẩn hoá*. Hai trục, hai điểm, không đọc được — đúng quy tắc đã rút ra ở Q2 của phiên trước.

> **A1 mới = `RMSE(N1-B-ratio) − RMSE(N1-A-ratio)`**, cả hai đều là `ln(x/·)`.
> Trục duy nhất được đổi: **nguồn neo** (trong set ↔ ngoài set). `expected_sign = +1`.

`A2` giữ nguyên: `RMSE(F0) − RMSE(N1-A-ratio)`, `expected_sign = +1`.
Họ **H-ANCHOR** vẫn m = 2, Holm step-down trong họ.

## §4. DỰ ĐOÁN MỚI — thay cho §4.2 của T0, viết TRƯỚC khi chạy

**Dự đoán A1 ở T0 §4.2 (+1.5pp) MẤT HIỆU LỰC**, vì nó được viết cho N1-A dạng z-score. Dự đoán thay thế, cả tử lẫn mẫu theo §10.3:

| Đại lượng | Dự đoán | Độ tin |
|---|---|---|
| `naive` (mẫu số, đã đo lại sau phân đoạn) | **25.49%** | ép cơ học |
| `RMSE(F0)` | 25–27% | trung bình |
| `RMSE(N1-B-ratio)` | 24–26% | trung bình |
| `RMSE(N1-A-ratio)` | 23–26% | **thấp** |
| **A1** = N1-B-ratio − N1-A-ratio | **+0.5pp**, khoảng **[−1.5, +2.5]** | **thấp** |
| A2 = F0 − N1-A-ratio | +1.5pp, [−0.5, +4.0] | thấp |

**Căn cứ của A1 hẹp hơn 1.5pp cũ:** dạng ratio bỏ mất phần chuẩn hoá phương sai ở **cả hai** nhánh, nên hai nhánh giống nhau hơn trước. Đây là **phán đoán của trưởng nhóm**, không phải đại lượng suy ra được — ghi đúng như vậy.

## §5. ĐỘ NHIỄU CỦA NEO MVIC — đo được, và hai hệ quả khai TRƯỚC

> **±35% scatter giữa lần đo MVIC thứ hai và thứ nhất là biến thiên sinh lý THẬT, đã đo, không phải lỗi chọn cửa sổ.**

Bằng chứng: tỉ số lần2/lần1 có IQR rộng **0.473** (IR) và **0.286** (ER) khi lấy cả trial; khi lấy **plateau 3 s mạnh nhất** thì độ rộng **không cải thiện** — 0.471 (IR) và **0.298** (ER, còn tệ hơn). Giả thuyết rằng scatter là artefact của việc gộp pha nghỉ đã bị bác bằng số.

**Hệ quả 1 — cách lấy μ:** dùng **trung bình của CẢ HAI lần đo MVIC** làm μ, không dùng một lần, để giảm phương sai của neo.

**Hệ quả 2 — cách đọc kết quả, viết trước kẻo thành diễn giải cứu vãn:**
> **Nếu W0 cho A1 âm, nguyên nhân khả dĩ nhất là ĐỘ NHIỄU CỦA NEO, không phải "neo ngoài set vô dụng".** Scatter ±35% đi thẳng vào mọi đặc trưng qua phép chia. Phát biểu được phép dùng: *"neo MVIC như đo được ở dataset này quá nhiễu để hơn neo trong set"*. Phát biểu **không** được dùng: *"neo ngoài set không có tác dụng"*.

## §6. D8 — NGƯỠNG CHUNG CHO TỬ VÀ MẪU · **cần phê chuẩn**

ZC/SSC/WAMP là phép **đếm số lần vượt ngưỡng**, nên giá trị phụ thuộc trực tiếp vào ngưỡng. Neo MVIC là co cơ tối đa, biên độ lớn hơn hẳn working set. Nếu mỗi bên tự lấy ngưỡng theo σ của chính mình thì tử số và mẫu số được đếm bằng **hai luật khác nhau** và `x/μ` của 9 cột đó không diễn giải được. Đây là lỗi nhất quán đơn vị, không phải lựa chọn sở thích.

**Đã chọn:** **một** ngưỡng duy nhất cho cả tử lẫn mẫu, lấy từ **3 rep neo của working set** (`compute_baseline_thresholds`). Thoả §2.2 (ngưỡng từ rep neo, không từ cả trial) và thoả "mọi đại lượng phải tính được tại thời điểm suy luận" — thiết bị có cả rep neo lẫn bản ghi MVIC đầu buổi.

## §7. WAMP BÃO HOÀ — ghi nhận, KHÔNG sửa hằng số

Phép kiểm bão hoà mà D8 tự cam kết đã chạy, và **WAMP trượt**. Trần xấp xỉ 1 000 mẫu/phần-ba:

| cột | max(x) | % trần | max(μ) | % trần |
|---|---|---|---|---|
| WAMP_max | 974.7 | **97.5%** | 976.0 | **97.6%** |
| WAMP_min | 938.2 | **93.8%** | 955.5 | **95.5%** |
| WAMP_mean | 944.1 | **94.4%** | 966.0 | **96.6%** |
| ZC_mean | 345.6 | 34.6% | 306.8 | 30.7% |
| SSC_mean | 537.7 | 53.8% | 543.5 | 54.4% |

**Nguyên nhân KHÔNG phải D8:** phía `x` tự dùng ngưỡng của chính nó cũng đã ở 94–97%. Đây là thuộc tính của hằng số `K_WAMP · σ_baseline` áp lên dữ liệu WSD, không phải hệ quả của việc dùng chung ngưỡng.

**Không sửa `K_WAMP`.** Sửa một hằng số sau khi thấy số là tinh chỉnh hậu nghiệm. Giữ nguyên định nghĩa đã khoá và ghi nhận hệ quả:

> `WAMP_max/min/mean` gần như bão hoà trên WSD nên mang rất ít thông tin, và tỉ số của chúng bị nén về ~0.93. Nếu G-sel **chọn** WAMP thì phải nghi ngờ và kiểm lại; nếu G-sel **không chọn** WAMP thì đó là điều đã dự đoán được từ đây, **không** được kể như một phát hiện.

## §8. PHẠM VI CẤP PHÉP

**Được đổi:** dạng của N1-A, định nghĩa A1, dự đoán A1/A2.

**KHÔNG được đổi:**
1. Không mở lại T2b — giữ **INCONCLUSIVE theo thiết kế** [T0 §8.3].
2. Không đổi ngưỡng nào khác của T0 (W2b ≥25 fold, jackknife ≤30%, R1 ≥0.25 rep).
3. Không sửa `K_WAMP`, `K_ZC`, `K_SSC`.
4. Không dùng N1-B z-score trong A1; nó là cấu hình phụ.
5. W0 thắng vẫn **chỉ** chứng minh "neo ngoài set có lý", **không** chứng minh giao thức neo WP4 (vốn là set neo dưới cực đại, khác loại với MVIC) — giữ nguyên T0 §6.2 mục 1.

## §9. NHẬT KÝ SỬA

- 2026-09-18 — bản đầu: N1-A dạng ratio, log(x/μ), A1 định nghĩa lại, D8, WAMP bão hoà.
