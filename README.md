# sEMG/FCF Wearable

Ước lượng tiến trình mỏi cơ (FCF = k / N_total) và số rep còn lại (RIR) từ sEMG,
đánh giá LOSO trên hai dataset công khai, kèm phần nhúng ADS1292R + ESP32-S3.

Trạng thái (2026-09-29): Zenodo và WSD4FEDSRM **đã đóng**. Hướng bài: bài phương
pháp (ô 2 của cổng G2). Đường găng bây giờ là phần cứng/HIL. Xem
bản context handoff sau khi đóng WSD4FEDSRM (docx, trên Drive nhóm).

## Cấu trúc

```
preprocessing/     toàn bộ script phân tích (xem bảng dưới); KHÔNG đổi tên/dời file,
                   vì decision note trích đường dẫn cụ thể
wp2/               mô hình dual-head (xem cảnh báo bên dưới)
handoff/           decision note (khoá thiết kế trước khi chạy) và các tài liệu
                   chúng trích; báo cáo/slide/docx để trên Drive nhóm
data/processed/    dữ liệu dẫn xuất ĐÓNG BĂNG + CHECKSUMS.sha256
data/results/      artifact kết quả mà các note neo vào
  wsd_golden_vectors/         raw đã lọc + 54 đặc trưng (cho firmware)
  wsd_golden_filter_vectors/  raw → lọc IIR nhân quả + hệ số SOS (cho firmware)
dataset/           dữ liệu thô, KHÔNG commit (trừ code.ipynb, Metadata.xlsx,
                   quality_metrics_v2.csv); tải theo hướng dẫn bên dưới
docs/              kế hoạch gốc
```

## Cài môi trường

```bash
pip install -r requirements.txt
```

Môi trường đã ghi: Python 3.14.7, numpy 2.5.1, pandas 3.0.5, scipy 1.18.0,
scikit-learn 1.9.0 (`ENVIRONMENT.txt`). `torch==2.13.0+cpu` không có trên PyPI
mặc định; chỉ `wp2/` cần torch, cài bằng
`pip install torch --index-url https://download.pytorch.org/whl/cpu` hoặc bỏ dòng đó.

## Tải dữ liệu thô

| dataset | link | giải nén vào | kiểm |
|---|---|---|---|
| Zenodo (13 người, tập tay trên) | [10.5281/zenodo.14182446](https://doi.org/10.5281/zenodo.14182446) | `dataset/sEMG_data/subject_N/`, `dataset/self_perceived_fatigue_index/subject_N/` | — (đã đóng, không cần tải lại để dùng artifact) |
| WSD4FEDSRM (34 người, xoay vai) | bài mô tả: Yasar và cs., *Scientific Data* 11, 433 (2024), [10.1038/s41597-024-03254-8](https://doi.org/10.1038/s41597-024-03254-8), CC BY 4.0. Link tải file: `<ĐIỀN LINK từ mục Data Records của bài>` | đặt `WSD4FEDSRM.zip` vào `dataset/` rồi giải nén tại chỗ → `dataset/WSD4FEDSRM/` (zip đã có thư mục gốc `WSD4FEDSRM/`) | `python preprocessing/wsd_loader.py` phải in `Tồn tại: True` và `Số trial dự kiến: 204` |

Rig HIL (Moi) phát lại tín hiệu **thô** WSD nên cần tải bộ này; các file đặc trưng
không đủ.

## Kiểm dữ liệu dẫn xuất

```bash
python preprocessing/verify_checksums.py
```

Dùng script này, **không** dùng `sha256sum -c` trực tiếp. Có hai bảng:
`CHECKSUMS.sha256` băm đúng byte đã commit (CSV xuống dòng CRLF, do pandas ghi trên
Windows), còn `CHECKSUMS_lf.sha256` băm sau khi đổi CRLF → LF. Khớp một trong hai là
đạt (`OK` hoặc `OK-LF`), vì chạy lại trên Linux/macOS thì pandas ghi LF: dữ liệu đúng
nhưng byte khác. Không sửa được chỗ ghi file vì script sinh dữ liệu đã đóng băng.
`.gitattributes` giữ nguyên từng byte của `data/processed/` và `data/results/` khi
checkout.

Mọi file trong `data/processed/` là **bất biến**: không ghi đè, bổ sung thì ghi ra
phiên bản mới. Checksum chứng minh hai điều khác nhau tuỳ nhóm file:

| nhóm | file | checksum chứng minh |
|---|---|---|
| Zenodo | `per_cycle_features*.csv`, `welch_spectral_features.csv` | **chỉ** rằng file không bị sửa. Môi trường sinh ra chúng (tháng 8) không còn, nên chạy lại notebook không bảo đảm ra đúng file này. Dùng file trong repo, đừng sinh lại. |
| WSD | `wsd_*.csv` | file không bị sửa, **và** chạy lại với môi trường trong `requirements.txt` phải ra đúng file đó (chưa xác nhận bằng một lần sinh lại thật; ai chạy lại đầu tiên thì báo kết quả). |

`wsd_per_rep_features_v3.csv` (120 MB, vượt giới hạn GitHub) không nằm trong repo:
sinh lại bằng `python preprocessing/build_features_wsd_v3.py` (cần dữ liệu thô WSD),
rồi chạy `verify_checksums.py`.

## Golden vectors cho firmware

- `data/results/wsd_golden_vectors/`: tín hiệu đã lọc (5 rep đầu) kèm 54 đặc trưng.
- `data/results/wsd_golden_filter_vectors/`: `emg_raw_mV` → `emg_filtered_causal_mV`
  từ mẫu 0, `sos_coefficients.csv` (Butterworth bậc 4, 20–450 Hz, 1000 Hz, 4 biquad),
  `*_segment.csv` là đoạn [s0, e0) trùng từng bit với bộ trên.
- **Bộ lọc bắt đầu với trạng thái bằng 0 tại mẫu 0** (`scipy.signal.sosfilt`, không
  `zi`). Bản C cũng phải khởi tạo trạng thái 0 và chạy từ mẫu 0. Nếu không, vài trăm
  mẫu đầu sẽ lệch, trông giống lỗi cài đặt dù không phải.

## Script theo giai đoạn

| giai đoạn | script |
|---|---|
| Chung | `stats_utils.py` (Holm step-down, bootstrap), `verdict.py` (mọi phán quyết phải đi qua `verdict()` với `expected_sign`), `iqr_filter.py`, `n1_features.py` |
| Zenodo — WP1 (bản đầu) | `code.ipynb` (sinh `per_cycle_features.csv`), `ablation_runner.py`, `eval_protocols.py`, `domain_analysis.py`, `naive_baseline_check.py`, `run_rir_evaluation.py`, `run_stats_report.py`, `summarize_results.py`, `dual_head_model.py` |
| Zenodo — đặc trưng v2/v2b | `extra_features.py`, `rep_segmentation.py`, `build_features_v2.py`, `build_features_v2b.py`, `screen_features_v2.py`, `ablation_v2.py`, `compare_v1_v2.py`, `feature_selection.py`, `same_dim_and_go.py`, `welch_branch.py`, `threshold_sweep.py`, `a5_slope_v2.py`, `slope_leakage_check.py`, `slope_leakage_stage2.py`, `n1_boundary_check.py`, `multiplicity_correction.py`, `protocol2_final.py`, `go_by_muscle_subset.py`, `sim_wp4_labels.py` |
| Zenodo — protocol 2 | `anchor_coverage_p2.py`, `count_baseline_p2.py`, `decompose_bicep_p2.py`, `decompose_bicep_diag.py`, `freep_mrmr_p2.py`, `g12_bicep_v2b.py`, `g12_bicep_sel12_v2b.py`, `grouped_mrmr_p2.py`, `month4_literal_p2.py`, `nofft_mrmr_p2.py`, `proxy_td_mrmr_p2.py`, `slice_band_p2.py`, `slice_bins_p2.py`, `threshold_baseline_p2.py` |
| WSD — dữ liệu, đặc trưng | `wsd_loader.py`, `wsd_inventory.py`, `wsd_rep_segmentation.py`, `wsd_features_v3.py`, `build_features_wsd_v3.py`, `sim_wsd_labels.py`, `wsd_t4_labels_competitors.py`, `wsd_competitors.py`, `wsd_anchor_noise_scan.py`, `wsd_cadence_noisefloor.py` |
| WSD — thí nghiệm | W0: `wsd_w0_sens.py`, `wsd_w0_stats.py` · W1: `wsd_w1_t6.py`, `wsd_w1_t6_stats.py` · W2: `wsd_t7_pre_checks.py`, `wsd_w2a_t7.py`, `wsd_w2b_t7.py`, `wsd_t7_stats.py` · W3: `wsd_w3_t8.py`, `wsd_w3_fullspace.py` · W5: `wsd_w5_t9.py`, `wsd_w5_stats.py` |
| Repo / firmware | `holm_version_check.py`, `build_golden_filter_vectors.py`, `verify_checksums.py` |

`dataset/code.ipynb` là script gốc của tác giả dataset Zenodo, giữ làm tham chiếu;
nó không sinh artifact nào của nhóm.

**⚠ Lỗi đã biết khi chạy lại T6:** `wsd_w1_t6.py` sẽ chết ở đoạn thống kê cuối
(gọi `holm_bonferroni` sai chữ ký). Repo không hỏng: lỗi xảy ra **sau** khi đã ghi
`data/results/wsd_w1_t6_folds.csv`, và file folds đó là artifact chính. Phán quyết
C1–C3 lấy từ `wsd_w1_t6_stats.py`, không từ đoạn bị lỗi, nên lỗi không ảnh hưởng số
nào đã báo. Script đã đóng băng nên không sửa.

## ⚠ Số dual-head (`wp2/`, `dual_head_model.py`)

Chưa qua nested LOSO cho P1/P2. **Không đưa số dual-head vào bất kỳ bảng nào**,
kể cả `wp2/wp2_arch_folds_13fold.csv`.

## Quy ước báo cáo (tóm tắt)

Mọi bảng có ba cột đối chứng: naive, bộ đếm rep, và mô hình. Không chấm trên 3 rep
neo (GT2). Mọi con số đi kèm cột pipeline/tập hàng của nó. Chi tiết trong
`handoff/DECISION_NOTES_*.md`.
