# DECISION NOTE — BỎ ĐIỀU KIỆN 2 KHỎI CỔNG G1 (WSD4FEDSRM)

**Ngày:** 2026-09-18 · **Nhánh:** `tri` · **Người quyết:** trưởng nhóm
**Sửa thiết kế đã khoá ở:** `DECISION_NOTES_wsd_scope.md` (T0) — cổng G1, điều kiện 2
**Không sửa §1–§8 của T0.** Note này là bản ghi thay đổi thiết kế; kết quả đo nằm ở §9.1 của T0.

---

## §1. QUYẾT ĐỊNH

> **Điều kiện 2 của cổng G1 ("IQR chu kỳ rep trong trial ≤ 0.40 s") bị BỎ HẲN.**
> **Từ nay G1 chỉ gồm điều kiện 1:** `|N_gyro − N_EMG| / N ≤ 0.10` ở ≥ 90% trial.

Không nới ngưỡng, không thay bằng biến thể — bỏ.

## §2. KHAI BÁO THỨ TỰ — đọc trước mọi lý do bên dưới

**Quyết định này được đưa ra SAU khi đã thấy con số 69.0%.** Ghi ra vì đó là sự thật và người đọc sau có quyền biết thứ tự, theo §10.4 của bản tổng hợp Zenodo.

Hai điều làm nó khác một đường thoát, nhưng người đọc tự đánh giá:
1. Khả năng này **đã được viết ra trước khi chạy**, trong `KE_HOACH_TRIEN_KHAI_WSD_tri.md` v2, gói T2, nguyên văn: *"Sơ bộ 63.2%. Xem §2.5 — phần lớn phần trượt có thể là nhiễu ước lượng; nếu nới thì ghi lý do vào note trước khi chạy bản chính."*
2. Con số dùng làm căn cứ (sàn nhiễu) đến từ **một cổng khai trước riêng biệt** — T2b bước (a), khoá ở T0 §4.6 — chứ không phải một phép đo được chế ra sau khi thấy ĐK2 trượt.

## §3. LÝ DO 1 — tiêu chí nằm DƯỚI sàn nhiễu của chính phép đo

Đo được trên 203 trial (T0 §9.1):

| Đại lượng | Trung vị |
|---|---|
| ĐK2 đang đo: IQR chu kỳ rep trong trial | **0.330 s** |
| Sàn nhiễu của chính phép đo đó (T2b(a)) | **0.380 s** |
| Tỉ số ĐK2 / sàn nhiễu | **0.852** |
| % trial có IQR chu kỳ ≤ sàn nhiễu của chính nó | **60.1%** |
| Tương quan ĐK2 ↔ sàn nhiễu | Pearson 0.267, Spearman 0.223 |

Ở 60% trial, biến thiên chu kỳ quan sát được còn **nhỏ hơn** bất định của phép đo ra nó. Một tiêu chí mà giá trị đo nằm dưới sàn nhiễu của chính nó **không phân biệt được trial tốt với trial xấu** — nới hay siết ngưỡng đều không đổi điều đó. Đây là lý do bỏ, không phải lý do "69% thấp quá".

## §4. LÝ DO 2 — độc lập, không phụ thuộc con số nào

Tham số phân đoạn đã khoá ở T0 §2.1 có `min_rep_s = 2.0` và `max_rep_s = 4.5`. **Mọi rep lệch nặng khỏi 3.0 s đã bị loại ngay tại bước phân đoạn.** ĐK2 vì vậy không thêm lớp bảo vệ nào mới; hỏng thô đã bị chặn ở chỗ khác.

Lý do này đứng độc lập với kết quả quan sát: nó đúng kể cả nếu ĐK2 đã đạt 95%.

## §5. VÌ SAO KHÔNG CHỌN HAI LỐI CÒN LẠI

**Lối (b) — thay bằng tiêu chí tương đối** (IQR chu kỳ ≤ 2× phần dư hai trục của chính trial đó): **loại.** Nó biến ngưỡng thành hàm của một mẫu số nhiễu, và mẫu số đó lại sinh ra từ **chính bộ phát hiện đỉnh đang được chấm**. Tiêu chí sẽ tự nới ra đúng ở những trial mà bộ phát hiện tệ nhất.

**Lối (c) — giữ ĐK2 nhưng nới ngưỡng lên trên sàn nhiễu:** **loại.** Giữ một tiêu chí mà ta đã biết trước là không phân biệt được gì, tức giữ hình thức chứ không giữ chức năng.

## §6. HỆ QUẢ — G1 bây giờ đứng trên một chân

Bỏ ĐK2 nghĩa là toàn bộ cổng G1 tựa vào ĐK1. Trạng thái ĐK1, đo trên 203 trial:

| | |
|---|---|
| tỉ lệ đạt | **91.13%** (185/203) |
| ngưỡng T0 | ≥ 90% |
| **Wilson CI 95%** | **[86.42%, 94.32%]** |
| biên an toàn | **2 trial** |
| rel_err | trung vị **2.94%**, IQR [0.00%, 6.11%], p90 10.00% |

**G1 ĐẠT theo đúng chữ của T0**, vì T0 khoá ngưỡng trên **tỉ lệ**, không trên cận dưới CI. Nhưng cận dưới CI nằm **dưới** 90%.

**Nghĩa vụ báo cáo khi viết bài, khoá tại đây:** đại lượng chính phải là **phân bố `rel_err`** (trung vị 2.94%, kèm CI), còn **tỉ lệ trial vượt 10% chỉ là số phụ**, và phải in kèm Wilson CI chứ không in mình con số 91.13%.

Lý do: đây là **lỗi thiết kế quy tắc số 1 của §10.7 tái xuất** — một ngưỡng nhị phân trên tỉ lệ trial, biên 2 trial, có độ phân giải thô hơn cả bất định của chính nó. Bài học đã ghi một lần trên Zenodo (quy tắc 13/13) và lặp lại ở đây với 203 trial.

## §7. PHẠM VI CẤP PHÉP CỦA NOTE NÀY

**Được đổi:** thành phần của cổng G1, và chỉ thế.

**KHÔNG được đổi:**
1. Không mở lại T2b. T2b giữ nguyên **INCONCLUSIVE theo thiết kế** [T0 §8.3].
2. Không đổi bất kỳ ngưỡng nào khác của T0 (W2b ≥25 fold, sàn nhiễu ≤0.05 s, jackknife ≤30%, mức R1 ≥0.25 rep).
3. Không áp ngược về kết quả đã sinh: `wsd_g1_per_trial.csv` giữ nguyên cả hai cột `c1_pass` và `c2_pass`; cột `c2_pass` từ nay là **thông tin mô tả**, không phải tiêu chí.
4. Không cho phép bỏ subject 30 hay bất kỳ subject nào để cải thiện ĐK1.

## §8. NHẬT KÝ SỬA

- 2026-09-18 — bản đầu, bỏ ĐK2 khỏi G1.
