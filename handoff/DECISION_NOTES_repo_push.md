# DECISION NOTE — Đưa code và artifact lên repo chung

Ngày: 2026-09-29 · Script: `preprocessing/holm_version_check.py` · Nhánh: `tri`
Artifact kiểm: `data/results/multiplicity_correction.csv` (đọc, không ghi).

---

## 1. Holm step-down: có phán quyết nào đã báo bị đổi không

`stats_utils.holm_bonferroni` được sửa lúc 2026-09-12 22:58 (thêm quy tắc dừng
step-down và cột `p_adjusted`). Câu hỏi: có phán quyết đã báo nào được tính bằng
bản cũ không.

**Dòng thời gian.**

| caller của hàm chung | thời điểm | bản dùng |
|---|---|---|
| commit 507d761 (bản cũ của hàm) | 2026-09-08 | 0 caller, kể cả notebook |
| `multiplicity_correction.csv` | 2026-09-12 23:11 | mới (file có cột `p_adjusted`) |
| `wsd_w0/w1_t6/t7/w5_stats.py` | 2026-09-18 → 09-20 | mới |

Các script Zenodo khác (`grouped_mrmr_p2`, `proxy_td_mrmr_p2`,
`threshold_baseline_p2`, `slice_band_p2`, `count_baseline_p2`) tự cài Holm riêng,
không đi qua hàm chung.

**Chấm lại cả hai bản** trên 84 dòng (7 họ) của `multiplicity_correction.csv`:
file khớp bản mới trên cả 84 dòng. Hai dòng sẽ khác nếu dùng bản cũ, cả hai trong
họ H-SLOPE:

| phép kiểm | p | bản cũ | bản mới |
|---|---|---|---|
| Stage2 w11-drop: real vs no-slope | 0.0134 | significant | không |
| Stage2 w7-drop: CONTROL vs no-slope | 0.0215 | significant | không |

Artifact trong repo, `multiplicity_correction.csv`, ghi `significant=False` cho cả
hai, tức đúng phán quyết của bản mới. Bản tổng kết phiên lúc đó (handoff nội bộ v6
§8, để local, không vào repo) cũng báo cả hai là "mất ý nghĩa trong họ + toàn phiên".
`DECISION_NOTES_slope.md` (22:56, trước khi sửa) không nêu phán quyết Holm nào.

**Kết luận: không phán quyết đã báo nào đổi.** Không cần nối gì vào note cũ.

**Nợ phát hiện kèm, không sửa:** đoạn thống kê cuối `wsd_w1_t6.py` gọi
`holm_bonferroni(list)` và unpack thành `rej, adj`, không chạy được với chữ ký
hiện tại (hàm nhận dict, trả DataFrame). Artifact `wsd_w1_t6_folds.csv` được ghi
trước đoạn đó, và phán quyết C1–C3 do `wsd_w1_t6_stats.py` tính. Giữ nguyên script
đóng băng; ai chạy lại T6 cần biết lỗi ở cuối là đã biết trước.

## 2. Hai `code.ipynb`

- `preprocessing/code.ipynb` (31 cell, đã track): notebook của nhóm. Cell 11 sinh
  `data/processed/per_cycle_features.csv`, cell 7 sinh `dataset/quality_metrics_v2.csv`.
  **Đây là nguồn của artifact Zenodo.**
- `dataset/code.ipynb` (5 cell): script gốc của tác giả dataset Zenodo (lọc
  `filtfilt`, MDF/MNF, ghi `dataset/frequency_analysis/`). Notebook của nhóm có
  bản sao đã comment ở cell 5–6. Giữ lại làm tham chiếu thượng nguồn, không phải
  nguồn artifact nào.

## 3. `ggcolab/`

Bản chép để chạy trên Google Colab. Đối chiếu từng byte: 15/17 `.py` trùng bản
local, 2 file (`n1_features.py`, `stats_utils.py`) là bản cũ trước khi sửa;
`per_cycle_features.csv` trùng từng byte. Không file nào chỉ có ở `ggcolab/` hay mới
hơn bản local → ignore, không mất gì.

## 4. Quyết định push

- Repo private tới lúc nộp bài (Trí chốt 2026-09-29). Kiểm chế độ repo trên GitHub
  trước khi push, vì push lên repo public là không rút lại được.
- Push thẳng mọi file `data/processed/` dưới 100 MB (artifact đóng băng mà note
  neo vào). `wsd_per_rep_features_v3.csv` (120 MB) sinh lại bằng
  `build_features_wsd_v3.py`; mọi file processed có SHA-256 trong
  `data/processed/CHECKSUMS.sha256` và bản chuẩn hoá xuống dòng
  `CHECKSUMS_lf.sha256` (kiểm bằng `verify_checksums.py`), kèm `requirements.txt`
  và `ENVIRONMENT.txt`. Checksum Zenodo chỉ chứng minh file không bị sửa (môi trường
  tháng 8 không còn); checksum WSD chứng minh cả việc sinh lại.
- Gắn tag annotated `zenodo-closed` (đóng 2026-09-14) và `wsd-closed` (đóng khoảng
  2026-09-20) lên HEAD sau khi push (Trí chốt 2026-09-29). Repo không có lịch sử
  của thời điểm đóng Zenodo, nên cả hai tag trỏ cùng một commit; message tag ghi rõ.

## 5. Phạm vi `handoff/` được push

Tiêu chí: push decision note, và mọi tài liệu mà một file được push trích làm căn cứ;
để local phần context làm việc giữa các phiên và file nhị phân.

| nhóm | file | lý do |
|---|---|---|
| push | `DECISION_NOTES_*.md` | lõi truy vết, khoá thiết kế trước khi thấy số |
| push | `TONG_HOP_NOI_BO_giai_doan_Zenodo.md`, `KE_HOACH_TRIEN_KHAI_WSD_tri.md`, `context_handoff_sEMG_project_v2.md` | được decision note trích |
| push | `Kế hoạch giai đoạn tiếp theo WSD4FEDSRM + HIL.md` | là "căn cứ" của `KE_HOACH_TRIEN_KHAI_WSD_tri.md` |
| local | `CONTEXT_HANDOFF_v3…v7.md`, `context_handoff_sEMG_project.md`, `conf_plan*.md` | context làm việc, không file nào được push trích |
| Drive nhóm | `handoff/*.docx`, `*.pptx`, `CJMCU-1292 原理图.pdf` | nhị phân, không diff được, làm repo phình |
| giữ trong repo | `docs/*.docx` (kế hoạch gốc, có từ commit đầu) | `DECISION_NOTES_go_criterion_scope.md` trích nguyên văn `KeHoach_sEMG_FCF_Wearable_Q-Journal.docx` |

Kiểm: sau khi chia, không file nào được push trích một file để local.

**Câu cho Methods:** Hiệu chỉnh đa so sánh dùng Holm–Bonferroni step-down; mọi
phán quyết báo trong bài được tính bằng cài đặt step-down (kiểm lại bằng
`holm_version_check.py`).
