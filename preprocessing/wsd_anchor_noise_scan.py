# -*- coding: utf-8 -*-
"""
QUÉT ĐỘ NHIỄU CỦA NEO MVIC TRÊN TOÀN BỘ 408 KHỐI
=================================================
Khối = (subject, cơ, động tác) = 34 × 6 × 2 = 408.

MỤC ĐÍCH. Biến quan sát riêng lẻ "khối S8 × anterior_deltoid × ER có neo nhiễu"
thành một QUY TẮC áp cho mọi khối. Nếu chỉ loại đúng khối đã nhìn thấy thì tiêu
chí chính là danh sách đã nhìn thấy, tức vẫn là chọn sau khi thấy số.

ĐỊNH NGHĨA ĐO (khai trước khi chạy)
-----------------------------------
Với mỗi khối:
  q1 = 54 đại lượng tính trên cửa sổ plateau 3 s của lần đo MVIC THỨ NHẤT
  q2 = 54 đại lượng tính trên cửa sổ plateau 3 s của lần đo MVIC THỨ HAI
  r  = q2 / q1  (54 giá trị)
  width = Q3(r) − Q1(r)          <-- "độ nhiễu neo" của khối

Ngưỡng ZC/SSC/WAMP lấy CHUNG cho q1 và q2 theo D8, từ 3 rep neo của một trial
working set xác định trước: trial TẢI THẤP NHẤT của chính động tác đó
(`task1_35i` cho IR, `task4_35e` cho ER). Chọn cố định để đại lượng không phụ
thuộc vào việc chạy trial nào — cả hai trial này đều tồn tại cho cả 34 subject
(trial duy nhất bị loại là S27/task3_55i) và không kênh nào của chúng nằm trong
danh sách kênh hỏng.

NGƯỠNG X — KHAI TRƯỚC KHI NHÌN KHỐI NÀO RƠI Ở ĐÂU
--------------------------------------------------
X = Q3(width) + 3 × IQR(width), lấy trên phân bố của chính 408 khối
    (hàng rào Tukey "far out").

Không dùng "7 lần", vì con số 7 sinh ra từ việc so đúng một khối với đúng một
kênh đối chiếu. Chọn hàng rào 3·IQR chứ không phải 1.5·IQR vì đây là ngưỡng để
LOẠI dữ liệu, nên phải bảo thủ.

HỆ QUẢ KHAI TRƯỚC (viết trước khi thấy kết quả, kẻo thành diễn giải cứu vãn)
---------------------------------------------------------------------------
  - Nếu ≤ 5% số khối (≤ 20 khối) vượt X: dùng làm mặt nạ độ nhạy như dự kiến.
  - Nếu > 5% số khối vượt X: đó KHÔNG phải là sự cố lẻ mà là phát hiện — neo
    MVIC nhiễu là hiện tượng phổ biến trên dataset này, và nó đổi cách đọc toàn
    bộ W0. Khi đó DỪNG, báo cáo, không lặng lẽ loại 30 khối.

Output: data/results/wsd_anchor_noise_blocks.csv  (KHÔNG ghi đè)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import SIGNAL_DIR, FS_EMG, MUSCLES, read_emg          # noqa: E402
from wsd_features_v3 import (causal_filter, _plateau_window, MVIC_WIN_S,   # noqa: E402
                             all54_on_segments, ALL54, MVIC_FOLDERS)
from extra_features import compute_baseline_thresholds                # noqa: E402

OUT = os.path.join("data", "results", "wsd_anchor_noise_blocks.csv")
THRESHOLD_TRIAL = {"IR": "task1_35i", "ER": "task4_35e"}   # tải thấp nhất, cố định
FENCE_K = 3.0                                             # khai trước, xem docstring
N_SUBJ = 34


def _q54_on_mvic(folder, subject, muscle, thr):
    path = os.path.join(SIGNAL_DIR, folder, f"Subject {subject}",
                        "EMG data", f"{muscle}.csv")
    x = pd.read_csv(path).values[:, 0].astype(float)
    xf = causal_filter(x)
    w = int(0.2 * FS_EMG)
    env = np.sqrt(np.convolve(xf ** 2, np.ones(w) / w, "same"))
    s, e = _plateau_window(env, FS_EMG, MVIC_WIN_S)
    t = np.arange(len(xf)) / FS_EMG
    return all54_on_segments(xf, t, FS_EMG, [(s, e)],
                             subject=subject, trial_int=0,
                             thresholds=thr).iloc[0][ALL54].astype(float)


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")

    rb = pd.read_csv("data/processed/wsd_rep_boundaries.csv")
    rows = []
    for mv, folders in MVIC_FOLDERS.items():
        tc = THRESHOLD_TRIAL[mv]
        sub_all = rb[rb.task_code == tc]
        for s in range(1, N_SUBJ + 1):
            b = sub_all[sub_all.subject == s].sort_values("rep_idx")
            seg = [(int(round(a * FS_EMG)), int(round(c * FS_EMG)))
                   for a, c in zip(b.rep_start_s, b.rep_end_s)]
            assert len(seg) >= 3, f"S{s}/{tc}: chỉ {len(seg)} rep, không đủ 3 rep neo"
            for m in MUSCLES:
                thr = compute_baseline_thresholds(causal_filter(read_emg(tc, s, m)),
                                                  seg, baseline_n=3)
                q1 = _q54_on_mvic(folders[0], s, m, thr)
                q2 = _q54_on_mvic(folders[1], s, m, thr)
                r = (q2 / q1).replace([np.inf, -np.inf], np.nan)
                q25, q50, q75 = (r.quantile(.25), r.quantile(.50), r.quantile(.75))
                rows.append(dict(subject=s, muscle=m, movement=mv,
                                 threshold_trial=tc,
                                 n_finite_ratio=int(r.notna().sum()),
                                 ratio_q25=float(q25), ratio_median=float(q50),
                                 ratio_q75=float(q75),
                                 width=float(q75 - q25)))
            if s % 10 == 0:
                print(f"  {mv} ... subject {s}/{N_SUBJ}")

    d = pd.DataFrame(rows)
    assert len(d) == 408, f"{len(d)} khối, kỳ vọng 408"
    d.to_csv(OUT, index=False)

    w = d.width.to_numpy()
    q1, q3 = np.percentile(w, [25, 75])
    iqr = q3 - q1
    X = q3 + FENCE_K * iqr
    over = d[d.width > X].sort_values("width", ascending=False)

    print("\n=== PHÂN BỐ ĐỘ NHIỄU NEO TRÊN 408 KHỐI ===")
    print(f"  số khối: {len(d)} | cột ratio hữu hạn: trung vị {int(np.median(d.n_finite_ratio))}/54,"
          f" tối thiểu {int(d.n_finite_ratio.min())}/54")
    for p in (5, 25, 50, 75, 90, 95, 99, 100):
        print(f"    p{p:<3d} width = {np.percentile(w, p):.4f}")
    print(f"  IQR liên khối = {iqr:.4f}  (Q1 {q1:.4f}, Q3 {q3:.4f})")
    print(f"  NGƯỠNG X = Q3 + {FENCE_K:g}·IQR = {X:.4f}   [khai trước khi chạy]")
    print(f"\n  số khối vượt X: {len(over)} / 408 = {100*len(over)/408:.2f}%")
    print(f"  cổng khai trước: ≤ 5% (≤ 20 khối) -> "
          f"{'DÙNG LÀM MẶT NẠ ĐỘ NHẠY' if len(over) <= 20 else 'DỪNG, LÀ PHÁT HIỆN CHỨ KHÔNG PHẢI SỰ CỐ'}")
    if len(over):
        print("\n=== KHỐI VƯỢT NGƯỠNG ===")
        print(over[["subject", "muscle", "movement", "n_finite_ratio",
                    "ratio_q25", "ratio_median", "ratio_q75", "width"]].to_string(index=False))
    print("\n=== 8 KHỐI NHIỄU NHẤT (dù có vượt X hay không) ===")
    print(d.nlargest(8, "width")[["subject", "muscle", "movement",
                                  "ratio_median", "width"]].to_string(index=False))
    print(f"\n  đã ghi: {OUT}")
    print(f"  seed: không dùng ngẫu nhiên | pipeline: wsd_v3 / T0-2026-09-18 + channel_qc")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
