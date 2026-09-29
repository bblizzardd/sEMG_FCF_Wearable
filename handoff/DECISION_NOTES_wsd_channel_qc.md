# DECISION NOTE — LOẠI KÊNH HỎNG THEO BIÊN ĐỘ, VÀ MẶT NẠ HÀNG `row_usable_v3` (WSD4FEDSRM)

**Ngày:** 2026-09-18 · **Nhánh:** `tri` · **Người quyết:** trưởng nhóm
**Bổ sung cho:** `DECISION_NOTES_wsd_scope.md` (T0) §2.1 (quy tắc loại trial) và §7.1 (cấm so hai cấu hình khác số hàng)
**Không sửa §1–§8 của T0.** Bản ghi kết quả nằm ở §9.4 của T0.
**Cùng cấp với:** `DECISION_NOTES_wsd_g1_dk2.md`, `DECISION_NOTES_wsd_n1a_ratio.md`

---

## §1. VẤN ĐỀ

T0 §9.3 ghi lại phát hiện: **2 trên 1 218 kênh EMG task** (subject 3 / `task2_45i` / `anterior_deltoid` và `infraspinatus`) có biên độ ~10³⁴ mV. Giá trị **hữu hạn**, file thô **không chứa NaN/inf**, nên chúng đi qua toàn bộ assert cấu trúc của T3. Quy tắc loại trial ở T0 §2.1 chỉ kiểm thời lượng nên không bắt được dạng hỏng này.

Note này khoá bốn thứ: (a) tiêu chí loại, (b) đơn vị loại, (c) mặt nạ hàng dùng chung, (d) những thứ **không** được thêm vào.

## §2. QUÉT ĐÃ MỞ RỘNG SANG MVIC — lỗ hổng do trưởng nhóm chỉ ra

Quét ban đầu chỉ chạy trên 1 218 kênh task. **μ_MVIC đi vào `_lnA` của mọi hàng**, nên một kênh MVIC sai thang mà vẫn hữu hạn sẽ làm hỏng trọn một khối (subject, cơ, động tác) mà không assert nào bắt được — và nó không tự lộ ra bằng −inf như phía task.

Đã quét **34 × 6 × 4 = 816 kênh MVIC** bằng đúng bốn đại lượng đã dùng cho task. Artifact: `data/results/wsd_channel_amplitude_scan.csv` (**2 034 kênh** = 1 218 task + 816 MVIC, cột `source` phân biệt).

| | task (1 216 kênh lành) | MVIC (816 kênh) |
|---|---|---|
| `max\|x\|` trung vị / p99 / max | 0.386 / 2.919 / **3.182** mV | 0.299 / 2.865 / **3.208** mV |
| `std` trung vị / max | 0.0344 / 0.686 | 0.0362 / 0.623 |
| % mẫu bằng 0 trung vị / max | 1.82% / 16.89% | 4.62% / 51.12% |
| giá trị không hữu hạn | 0 | **0** |
| kênh vượt 10 mV | 0 | **0** |

**MVIC sạch: 816/816.** Đây là điều kiện trưởng nhóm đặt ra để **giữ nguyên v3**; điều kiện đã thoả, nên **không cần v3b**, và ô nhiễm được xử lý bằng một quy tắc loại **hàng** ghi trong note này.

## §3. TIÊU CHÍ — biên độ, và nói thật về nguồn gốc ngưỡng

> **Loại kênh có `max|x| > 10 mV`.**

**Nguồn gốc con số 10 mV — biện minh chỉ đứng trên MỘT chân, và chân đó không mượn của ai:**

Lập luận "sEMG bề mặt bị chặn trên bởi dải vào của bộ khuếch đại" đúng chiều nhưng **không cho ra con số**. Biện minh duy nhất được dùng là **TÍNH BẤT BIẾN của ngưỡng**:

| | giá trị |
|---|---|
| kênh **lành** lớn nhất trên cả 2 034 kênh | **3.208** mV |
| kênh **hỏng** nhỏ nhất | **7.965 × 10³³** mV |
| khoảng cách | **33.4 bậc độ lớn** |

Mọi ngưỡng trong dải **5, 6, 10, 20, 50, 100, 1 000 mV** đã được chạy và cho **đúng cùng một kết quả: 2 kênh**. Vì kết luận không đổi trên 3 bậc độ lớn của ngưỡng, việc chọn 10 mV **không phải tinh chỉnh hậu nghiệm** — không có bậc tự do nào được tiêu ở đây.

*Ghi chú nhất quán, KHÔNG phải một chân của lập luận:* tài liệu của BTS FreeEMG 300 mô tả dải đo 1 µV – 6 mV ([BTS Bioengineering](https://www.btsbioengineering.com/products/freeemg/), [user manual FREEEMG 300 v.4.0.3 — FCC](https://fccid.io/YQH-BTSWEMG2/User-Manual/ERFNC-00782-16-FREEEMG-300-User-Manual-ENG-v-4-0-3-2039280)), và mọi kênh lành của dataset (task max 3.182 mV, MVIC max 3.208 mV) nằm dưới mức đó. Con số này lấy từ phần tóm tắt kết quả tìm kiếm, **không** từ bảng spec đã đọc trực tiếp, nên nó **không được dùng làm căn cứ**: nếu người đọc tra datasheet và thấy con số khác thì kết luận ở trên **vẫn nguyên**, vì tính bất biến 33.4 bậc không phụ thuộc vào nguồn nào. Ít chân mà chắc thì mạnh hơn ba chân mà một chân mượn.

**KHÔNG thêm tiêu chí thứ hai theo `pct_zero`.** Lý do trưởng nhóm nêu: tiêu chí biên độ **đã bắt trọn cả hai kênh**, nên tiêu chí thứ hai không thêm sức bắt; và một ngưỡng zero-fraction chọn **sau khi** nhìn khoảng trống 83.9% với 16.9% là chọn sau khi thấy số. Trên MVIC, quyết định này có một ca kiểm chứng ngay: S8/ER/first/`anterior_deltoid` có 51.1% mẫu bằng 0 (kế tiếp 14.2%) nhưng biên độ bình thường → **đạt**, và không bị loại. Xem §6.

## §4. ĐƠN VỊ LOẠI — theo KÊNH, không theo trial

> **Loại theo kênh** (mỗi cơ một CSV). Trial `S3/task2_45i` **giữ lại 4 cơ lành**.

Ba căn cứ:
1. Đơn vị hỏng vật lý ở đây là **file/cảm biến**, không phải buổi đo; 4 cơ còn lại của chính trial đó có biên độ bình thường.
2. Phát biểu với reviewer gọn hơn: *loại kênh có biên độ vượt dải vật lý của bộ khuếch đại — 2 trên 1 218 kênh task*.
3. **Không cần phép kiểm độ nhạy "bỏ cả trial"**, vì toàn bộ 80 hàng nhiễm đã nằm trong nhóm bị loại (xem §5, giao = 80/80), nên hai cách cho cùng tập hàng được chấm ở mọi cấu hình dùng `_lnA`/`_lnB`.

**Điều kiện kèm theo — đã kiểm và ĐẠT.** Cả 6 cơ dùng chung phân đoạn rep lấy từ gyro của chính trial đó, nên gyro phải còn lành:

| trial của S3 | `std` trục trội | `max\|ω\|` (rad/s) | % mẫu bằng 0 |
|---|---|---|---|
| task1_35i | 0.541 | 1.935 | 0.002% |
| **task2_45i** | **0.623** | **2.205** | **0.000%** |
| task3_55i | 0.770 | 2.808 | 0.004% |
| task4_35e | 0.614 | 2.097 | 0.000% |
| task5_45e | 0.565 | 1.861 | 0.000% |
| task6_55e | 0.706 | 1.710 | 0.000% |

Gyro của `task2_45i` **đồng hạng** với 5 trial còn lại của cùng subject (std 0.54–0.77). Phân đoạn rep của trial đó **hợp lệ**, nên giữ 4 cơ lành là an toàn.

**Hệ quả cho ĐK1 của G1 — đã tính lại, KHÔNG ĐỔI.** D2 lấy trung vị số rep qua cả 6 cơ, mà ở `S3/task2_45i` thì 2 trong 6 giá trị đến từ kênh rác (đều cho 0 rep). Tính lại bằng 4 cơ lành:

| | trung vị | `rel_err` so với `N_gyro = 40` | đạt |
|---|---|---|---|
| 6 cơ (D2 như đã chạy) | 37.0 | 0.0750 | có |
| **4 cơ lành** | **39.0** | **0.0250** | **có** |

Số rep từng cơ: `anterior_deltoid` 0, `infraspinatus` 0, `latissimus_dorsi` 39, `pectoralis_major` 35, `posterior_deltoid` 39, `upper_trapezius` 39. Hai giá trị rác kéo trung vị xuống nhưng **chưa đủ qua ngưỡng**, nên `c1_pass` của trial đó vẫn là TRUE ở cả hai cách tính.

> **ĐK1 tổng thể giữ nguyên: 185/203 = 91.13%, Wilson 95% [86.42%, 94.32%]. Ngưỡng ≥ 90% (183 trial) → G1 ĐẠT, biên 2 trial.** Con số đã công bố ở T0 §9.1 **đúng**, không cần đính chính.

## §5. MẶT NẠ HÀNG DUY NHẤT — `row_usable_v3`

T0 §7.1 cấm đặt cạnh nhau hai cấu hình khác số hàng. Bốn nhánh chuẩn hoá lệch nhau về số hàng hữu hạn, nên **phải có một mặt nạ chung**:

| nhánh | số cột | hàng hữu hạn | hàng hỏng |
|---|---|---|---|
| F0 (54 cột thô) | 54 | 27 175 | 5 |
| `_lnA` (`ln(x/μ_MVIC)`) | 54 | 27 099 | 81 |
| `_lnB` (`ln(x/x̄₁:₃)`) | 54 | 27 099 | 81 |
| `_N1` (z-score neo trong set) | 54 | 27 100 | 80 |

**Bốn cột "hàng hỏng" ở trên KHÔNG cộng được — chúng lồng nhau, đã kiểm từng hàng:**

| | |
|---|---|
| 5 hàng hỏng của F0 có nằm trong 81 hàng hỏng của `_lnA` không? | **có, cả 5/5** — và cũng hỏng ở cả `_lnB` lẫn `_N1` |
| hợp của **cả 4** nhánh | **81** |
| hợp của 3 nhánh (bỏ F0) | **81** — F0 **không** đóng góp hàng nào mới |

Cả 5 hàng F0 hỏng đều thuộc 2 kênh rác (`S3/task2_45i`: `anterior_deltoid` rep 26, 38, 39, 40; `infraspinatus` rep 40), và hỏng ở đúng 12 cột phổ (`MNF`, `MDF`, `FInsm5`, `SpecEnt` × max/min/mean) do phổ suy biến. Vậy **81 là hợp, không phải tổng**, và con số 80 ở dòng "giao" bên dưới là giao thật của hai tiêu chí, không phải phép trừ.

> **ĐỊNH NGHĨA (khoá):** `row_usable_v3 = (hàng hữu hạn ở TẤT CẢ bốn nhánh F0, _lnA, _lnB, _N1) AND (không thuộc kênh bị loại theo §3–§4)`.

Tính **một lần**, ghi thành cột, **mọi bảng hạ nguồn dùng chung**. Artifact: `data/processed/wsd_row_usable_v3.csv` — các cột `subject, task_code, muscle, rep_idx, gt2_scored, excluded_amplitude, nonfinite_any_branch, row_usable_v3`.

**SỐ HÀNG CÒN LẠI:**

| | số hàng |
|---|---|
| tổng hàng của v3 | **27 180** |
| loại do biên độ (2 kênh × 40 rep) | 80 |
| loại do không hữu hạn ở ít nhất một nhánh | 81 |
| **giao của hai nhóm trên** | **80** — tức mọi hàng nhiễm biên độ đều đã không hữu hạn; chỉ **1** hàng bị loại thêm (S2/task4_35e/`pectoralis_major`, kênh im lặng thật theo T0 §9.3) |
| **`row_usable_v3` = TRUE** | **27 099** (**99.702%**) |
| `row_usable_v3` ∧ `gt2_scored` — **tập chấm điểm thực tế** | **23 451** / 23 526 hàng GT2 |
| `naive` GT2 trên đúng tập chấm điểm này | **25.48%** |

Con số `naive` dịch từ 25.49% (T0 §9.3, trên 23 526 hàng) sang **25.48%** (trên 23 451 hàng). Dịch chuyển cơ học do đổi mẫu số, **không phải phát hiện**. Từ T4 trở đi, mẫu số là **25.48%** hoặc naive theo fold LOSO tính trên chính tập này, và mọi bảng phải ghi rõ dùng cái nào.

**Nghĩa vụ assert cho mọi script hạ nguồn:** trước khi in bất kỳ con số nào, merge `wsd_row_usable_v3.csv` theo khoá `(subject, task_code, muscle, rep_idx)` và assert số hàng sau lọc **khớp bảng trên**. Đây là hệ quả trực tiếp của T0 §7.1.

## §6. VIỆC KHÔNG LÀM, VÀ MỘT VẤN ĐỀ CÒN MỞ

### §6.1 Không thêm tiêu chí `pct_zero` — nhắc lại vì có một ca cám dỗ

S8/ER/first/`anterior_deltoid`: 51.1% mẫu bằng 0 trên cả trial, và **63.2% trong chính cửa sổ plateau 3 s** dùng để tính μ (lần đo thứ hai chỉ 1.4%). Biên độ bình thường (`std` 0.0705, `max|x|` 0.939 mV) nên **kênh này ĐẠT** theo tiêu chí §3 và **không bị loại**. Ghi ở đây để người đọc sau không tưởng rằng nó bị bỏ sót.

### §6.2 ĐỘ NHIỄU CỦA NEO MVIC — một QUY TẮC áp cho cả 408 khối, không phải một tên riêng

**Vì sao không viết bằng tên riêng.** Bản đầu của note này định loại đúng khối `S8 × anterior_deltoid × ER` vì đã nhìn thấy nó bất thường. Trưởng nhóm chặn: nếu tiêu chí là danh sách khối đã nhìn thấy thì nó vẫn là chọn sau khi thấy số, chỉ khác là khai sớm hơn vài ngày. Viết lại thành quy tắc, chạy trên toàn bộ 408 khối, rồi mới chốt ngưỡng.

**ĐỊNH NGHĨA (khoá).** Khối = `(subject, cơ, động tác)`, 34 × 6 × 2 = **408**.

> `width(khối) = Q3(r) − Q1(r)`, với `r = q2 / q1` trên **54 cột**, `q1` và `q2` là 54 đại lượng tính trên cửa sổ plateau 3 s của lần đo MVIC **thứ nhất** và **thứ hai**. Ngưỡng ZC/SSC/WAMP lấy **chung** cho `q1` và `q2` theo D8, từ 3 rep neo của trial **tải thấp nhất** của chính động tác đó (`task1_35i` cho IR, `task4_35e` cho ER) — cố định trước, không phụ thuộc trial nào được chạy.

**NGƯỠNG X — khai trước khi nhìn khối nào rơi ở đâu** (ghi trong docstring của `preprocessing/wsd_anchor_noise_scan.py` trước khi chạy):

> `X = Q3(width) + 3 × IQR(width)` trên phân bố của chính 408 khối — hàng rào Tukey "far out".

Không dùng "7 lần": con số 7 sinh ra từ việc so đúng một khối với đúng một kênh đối chiếu. Chọn `3·IQR` chứ không `1.5·IQR` vì đây là ngưỡng để **loại** dữ liệu nên phải bảo thủ. **Hệ quả cũng khai trước:** nếu > 5% số khối (> 20) vượt X thì **dừng và báo cáo** — khi đó neo MVIC nhiễu là hiện tượng phổ biến chứ không phải sự cố lẻ, và điều đó đổi cách đọc toàn bộ W0.

**KẾT QUẢ.** Artifact: `data/results/wsd_anchor_noise_blocks.csv` (408 hàng), script `preprocessing/wsd_anchor_noise_scan.py`.

| phân vị của `width` | p5 | p25 | p50 | p75 | p90 | p95 | p99 | max |
|---|---|---|---|---|---|---|---|---|
| | 0.078 | 0.164 | **0.261** | 0.488 | 0.960 | 1.397 | 2.633 | **4.706** |

`IQR` liên khối = 0.323 → **X = 0.488 + 3 × 0.323 = 1.4576**. Số khối vượt: **19 / 408 = 4.66%**, tức **cổng ≤ 5% đạt, nhưng sát** (biên 1 khối).

> **HỆ QUẢ CỦA MỨC SÁT ĐÓ CHO CÁCH PHÁT BIỂU (khoá).** Một khối đổi phía là cổng trượt, nghĩa là **chính danh sách 19 khối cũng bấp bênh ở biên**. Vì vậy kết quả của nhánh độ nhạy **không được phát biểu mạnh hơn mức "một kiểm tra phụ"**. Cấm dùng nó như một kết quả độc lập, cấm trích riêng nó trong abstract, cấm suy ra một con số hiệu năng từ nó. Cách xử lý đúng khi thấy 4.66% **không phải** nới cổng lên 6% — cổng giữ nguyên, phát biểu hạ xuống.

**Quy tắc và tên riêng KHÔNG cho cùng kết quả — đây là lý do phải làm theo quy tắc.** `S8 × anterior_deltoid × ER` chỉ đứng **thứ 7 trong 19**, `width` 2.473 so với 4.706 của khối tệ nhất (`S12 × posterior_deltoid × IR`). Nếu loại theo tên riêng thì 18 khối nhiễu hơn hoặc tương đương đã ở lại trong tập chính.

**PHÁT HIỆN QUAN TRỌNG HƠN CẢ MẶT NẠ — độ lệch giữa hai lần đo MVIC là MỘT CHIỀU, không phải nhiễu đối xứng:**

| | trung vị `ratio_median` | % khối có `ratio_median > 1` |
|---|---|---|
| **19 khối vượt X** | **1.882** | **95%** |
| 389 khối còn lại | 1.034 | 62.2% |
| cả 408 khối | 1.042 | 63.7% |

Lần đo MVIC **thứ hai lớn hơn thứ nhất** ở gần hai phần ba số khối, và ở nhóm nhiễu nhất thì gần như luôn luôn. Cùng chiều với đó: **16 trong 19** khối vượt ngưỡng thuộc động tác **IR**, và ba subject chiếm 9 khối (S12: 4, S9: 3, S22: 2). Cấu trúc này nói rằng phần lớn cái gọi là "nhiễu neo" thực ra là **lần MVIC đầu chưa đạt gắng sức tối đa** — hiệu ứng làm quen/khởi động ở mức subject và ở động tác được đo trước — chứ không phải sai số đo ngẫu nhiên.

**HỆ QUẢ CHO THIẾT KẾ GIAO THỨC — không chỉ là chú thích của dataset này.** Trong 19 khối nhiễu nhất, **18/19 có lần 2 lớn hơn lần 1**. Dưới giả thiết 50–50, xác suất thấy lệch ≥18/19 về một phía là **7.63 × 10⁻⁵** (nhị thức hai phía, ≈ **1/13 100**; một phía 3.8 × 10⁻⁵). Đây là một chữ ký đủ rõ để mang một phát biểu thiết kế:

> **Nếu thiết bị thật yêu cầu người dùng làm một co cơ tham chiếu đầu buổi thì MỘT lần đo là không đủ.** Trên dataset này, lần đo tham chiếu thứ nhất hệ thống thấp hơn lần thứ hai, nên một neo lấy từ một lần đo duy nhất sẽ lệch có hệ thống, và lệch mạnh nhất ở đúng những khối mà neo đã nhiễu sẵn.

Phát biểu này đi thẳng vào phần **thiết kế giao thức** của bài, và là thứ **WP4 cần** nếu nhóm quay lại tự thu dữ liệu. Nó là **quan sát có thể kiểm được sau**, không phải kết luận nhân quả: dữ liệu chỉ nói hai lần đo lệch một chiều, **không** tách được "gắng sức lần đầu chưa tối đa" khỏi "điện cực ổn định dần" hay bất cứ nguyên nhân nào khác. Phép kiểm để bác nó nếu sai: thu ba lần đo tham chiếu liên tiếp và xem độ lệch có tắt dần không.

**Ba hệ quả phải khai, viết TRƯỚC khi chạy W0:**

1. **Không sửa cách lấy μ.** `DECISION_NOTES_wsd_n1a_ratio.md` §5 đã khoá μ = trung bình hai lần đo. Trung bình hai lần chính là cách giảm ảnh hưởng của lần đầu dưới ngưỡng, và đổi sang "lấy lần lớn hơn" sau khi thấy số này là tinh chỉnh hậu nghiệm. **Giữ nguyên.**
2. **Không được phát biểu thành "hiệu ứng làm quen".** Dữ liệu ở đây chỉ nói hai lần đo lệch nhau một chiều; nó **không** tách được "gắng sức lần đầu chưa tối đa" khỏi "điện cực ổn định dần" hay bất cứ nguyên nhân nào khác. Phát biểu được phép: *"lần đo MVIC thứ hai hệ thống cao hơn lần thứ nhất trên dataset này"*.
3. **Nếu A1 âm, đây là ứng viên nguyên nhân thứ hai**, cạnh scatter ±35% đã khai ở §5 của note N1-A. Không được dùng nó để cứu vãn nếu A1 dương.

**Một điểm không tự nhiên đáng ghi:** `width` đo **độ tán trên 54 cột**, nên nếu hai lần đo chỉ lệch nhau **một hệ số khuếch đại chung** thì mọi cột lệch như nhau và `width` sẽ nhỏ. `width` lớn nghĩa là các đặc trưng lệch **khác nhau** (ví dụ ở khối S8: `TP_mean` ×0.177 trong khi `ZC_mean` ×2.785), tức hai lần đo khác nhau về **dạng tín hiệu**, không chỉ về độ lợi. Vì vậy `ln()` **không** hấp thụ được nó thành một hằng số cộng của khối.

**MẶT NẠ ĐỘ NHẠY (khoá).**

> `row_usable_v3_sens = row_usable_v3 AND (khối của hàng KHÔNG nằm trong 19 khối có width > X)`

| | số hàng | & `gt2_scored` |
|---|---|---|
| `row_usable_v3` (tập chính) | 27 099 | **23 451** |
| hàng thuộc 19 khối neo nhiễu | 1 507 | 1 336 |
| **`row_usable_v3_sens`** | **25 592** (94.44%) | **22 115** |
| `naive` GT2 | 25.48% | **25.46%** (trên tập độ nhạy) |

Artifact: `data/processed/wsd_row_usable_v3_sens.csv`. Hàm dùng chung: `wsd_loader.load_sens_mask()`, tự assert hai con số trên.

**PHẠM VI ÁP DỤNG — cả A1, A2, và cả W1, khai một lần.** `_lnA` đi vào **mọi** cấu hình có neo MVIC, không riêng W0. Nếu loại khối vì neo nhiễu ở W0 mà giữ nó ở W1 thì hai bảng chấm trên hai tập hàng khác nhau, vi phạm T0 §7.1. Vì vậy:

> Nhánh độ nhạy dùng **`row_usable_v3_sens` cho toàn bộ bảng của W0 và W1**, gồm cả A1 và A2. Kết quả **báo kèm** kết quả chính trên `row_usable_v3`, **không thay thế** nó. Cấu hình nào của W0/W1 không có bản độ nhạy thì không được đặt cạnh bản có.

**LUẬT ĐỌC KHI HAI NHÁNH NGƯỢC CHIỀU — khai TRƯỚC khi thấy số, vì luật rẽ nhánh hiện có chưa phủ ô này.**

| tình huống | cách đọc |
|---|---|
| A1 dương ở **cả hai** nhánh | kết luận **bền** trước chất lượng neo |
| A1 âm ở **cả hai** nhánh | kết luận bền theo chiều ngược, đọc theo §5 của note N1-A |
| **A1 dương ở nhánh chính, âm ở nhánh độ nhạy** | **KẾT LUẬN KHÔNG BỀN** |
| **A1 âm ở nhánh chính, dương ở nhánh độ nhạy** | **KẾT LUẬN KHÔNG BỀN** |

Trong cả hai ô ngược chiều, phát biểu bắt buộc là: *"kết luận không bền trước chất lượng neo MVIC"*, và **con số chính vẫn là nhánh chính** — nhánh độ nhạy **không** được nâng lên thay thế. Cấm chọn nhánh nào thuận hơn cho câu chuyện đang kể, theo cả hai chiều: nhánh chính **không** phải là kết quả đúng hơn, nó chỉ là kết quả đã khai trước; nhánh độ nhạy **chỉ** trả lời câu hỏi "kết luận có bền không", không trả lời câu hỏi "giá trị bằng bao nhiêu". Luật này áp cho **A2 và mọi đại lượng của W1** y như A1.

## §7. PHẠM VI CẤP PHÉP

**Được đổi bởi note này:** thêm một tiêu chí loại kênh; thêm một mặt nạ hàng dùng chung; thêm một mặt nạ độ nhạy cho nhánh neo MVIC; cập nhật mẫu số `naive` từ 25.49% sang 25.48%.

**KHÔNG được đổi:**
1. **Không sinh v3b.** File `wsd_per_rep_features_v3.csv` giữ nguyên và **đóng băng**; ô nhiễm được xử lý bằng mặt nạ hàng, không bằng cách ghi lại đặc trưng. Điều kiện cho phép điều này là §2 (MVIC sạch) — nếu sau này phát hiện kênh MVIC bẩn thì **bắt buộc v3b**, vì `_lnA` của cả khối phải tính lại chứ không loại được bằng quy tắc hàng.
2. **Không sửa §2 của `DECISION_NOTES_wsd_n1a_ratio.md`.** Kết luận dùng `ln(x/μ)` vẫn đứng: nguyên nhân sinh ra giá trị 0 là **dữ liệu hỏng**, không phải tính chất của đặc trưng. Bản ghi lỗi phạm vi phép đo nằm ở T0 §9.3.
3. Không thêm tiêu chí `pct_zero` (§6.1).
4. Không mở lại T2b — giữ **INCONCLUSIVE theo thiết kế** [T0 §8.3].
5. Không nới bất kỳ ngưỡng nào đã khoá ở T0.
6. **Không đổi X sau khi đã thấy 19 khối nào rơi ở đâu**, và không đổi cách lấy μ (§6.2 hệ quả 1). Nếu X trượt thì đó là kết quả, không phải lỗi cần sửa.
7. **Mặt nạ độ nhạy không được dùng làm tập chính.** Con số chính của W0/W1 sống trên `row_usable_v3`.

## §8. NHẬT KÝ SỬA

- 2026-09-18 — nối thêm trước khi khoá: hệ quả thiết kế giao thức (một lần đo tham chiếu là không đủ), hệ quả của mức sát 4.66% cho cách phát biểu, và luật đọc khi hai nhánh ngược chiều.
- 2026-09-18 — sửa sau góp ý của trưởng nhóm, **trước khi khoá**: (i) §3 bỏ datasheet khỏi phần biện minh, chỉ còn một chân là tính bất biến; (ii) §5 ghi rõ bốn cột "hàng hỏng" lồng nhau, hợp = 81, F0 không thêm hàng nào; (iii) §6.2 viết lại từ tên riêng thành quy tắc trên 408 khối, ngưỡng X khai trước, mặt nạ độ nhạy áp cho cả W0 lẫn W1.
- 2026-09-18 — bản đầu: quét 2 034 kênh (task + MVIC), tiêu chí biên độ 10 mV kèm lập luận bất biến 33.4 bậc, loại theo kênh với điều kiện gyro đã kiểm, ĐK1 tính lại bằng 4 cơ lành (không đổi), mặt nạ `row_usable_v3` = 27 099 hàng (23 451 hàng GT2), vấn đề mở S8/ER/`anterior_deltoid`.
