"""
Golden vectors cho TẦNG LỌC (raw → IIR nhân quả), bổ sung cho
`data/results/wsd_golden_vectors/` (đóng băng, do build_features_wsd_v3.py sinh).

Bộ cũ chỉ có tín hiệu ĐÃ lọc + 54 đặc trưng, nên Bình không kiểm riêng được bộ
lọc trên chip. Bộ này cho đúng 3 (trial, cơ) đó:

  <tag>_filter.csv  : n, emg_raw_mV, emg_filtered_causal_mV  cho n = 0 .. e0-1
                      (từ ĐẦU tín hiệu, vì sosfilt có trạng thái: bản C phải chạy
                      từ mẫu 0 với trạng thái 0 mới ra đúng số)
  <tag>_segment.csv : s0, e0 — đoạn [s0, e0) trùng từng bit với
                      wsd_golden_vectors/<tag>_raw.csv (5 rep đầu)
  sos_coefficients.csv : 4 tầng biquad [b0 b1 b2 a0 a1 a2], Butterworth bậc 4
                      band 20–450 Hz @ 1000 Hz, scipy.signal.butter(output="sos")

NaN trong raw được thay bằng 0 TRƯỚC khi lọc (giống causal_filter); cột
emg_raw_mV ghi giá trị SAU thay thế, tức đúng đầu vào của bộ lọc.

ASSERT: đoạn [s0, e0) vừa lọc khớp BIT-IDENTICAL với bộ cũ đọc bằng
float_precision="round_trip". Không ghi đè: dừng nếu thư mục output đã tồn tại.

Note: handoff/DECISION_NOTES_repo_push.md
"""

import os
import re
import sys

import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wsd_loader import BASE, FS_EMG, read_emg  # noqa: E402
from wsd_features_v3 import _SOS, BAND, BUTTER_ORDER, causal_filter  # noqa: E402

RB = os.path.join(BASE, "data", "processed", "wsd_rep_boundaries.csv")
GOLDEN = os.path.join(BASE, "data", "results", "wsd_golden_vectors")
OUT = os.path.join(BASE, "data", "results", "wsd_golden_filter_vectors")
TAG_RE = re.compile(r"^S(\d+)_(task\d_\d+[ie])_(.+)_raw\.csv$")


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT: đã tồn tại {OUT}, không ghi đè")

    tags = sorted(f for f in os.listdir(GOLDEN) if TAG_RE.match(f))
    assert len(tags) == 3, f"ASSERT: kỳ vọng 3 golden raw, thấy {len(tags)}"
    assert _SOS.shape == (BUTTER_ORDER, 6), _SOS.shape

    rb = pd.read_csv(RB)
    staged = []
    for fname in tags:
        subj, task, muscle = TAG_RE.match(fname).groups()
        subj = int(subj)
        tag = fname[: -len("_raw.csv")]

        raw = np.nan_to_num(read_emg(task, subj, muscle).astype(float), nan=0.0)
        xf = causal_filter(raw)
        assert np.array_equal(xf, causal_filter(raw)), "sosfilt không tất định"

        sub = rb[(rb.subject == subj) & (rb.task_code == task)] \
            .sort_values("rep_idx").head(5)
        s0 = int(round(sub.rep_start_s.iloc[0] * FS_EMG))
        e0 = int(round(sub.rep_end_s.iloc[-1] * FS_EMG))

        # Giá trị VỪA TÍNH so với giá trị ĐỌC TỪ CSV → bắt buộc round_trip
        ref = pd.read_csv(os.path.join(GOLDEN, fname), float_precision="round_trip")
        ref = ref["emg_filtered_causal_mV"].to_numpy()
        assert len(ref) == e0 - s0, (tag, len(ref), e0 - s0)
        assert np.array_equal(xf[s0:e0], ref), f"ASSERT: {tag} lệch bộ golden cũ"
        print(f"  {tag}: [{s0}, {e0}) khớp bit-identical ({e0 - s0} mẫu), "
              f"xuất {e0} mẫu từ đầu tín hiệu")

        staged.append((tag, s0, e0, raw[:e0], xf[:e0]))

    os.makedirs(OUT)
    for tag, s0, e0, r, f in staged:
        pd.DataFrame({"n": np.arange(e0), "emg_raw_mV": r,
                      "emg_filtered_causal_mV": f}) \
            .to_csv(os.path.join(OUT, f"{tag}_filter.csv"), index=False)
        pd.DataFrame({"s0": [s0], "e0": [e0]}) \
            .to_csv(os.path.join(OUT, f"{tag}_segment.csv"), index=False)
    pd.DataFrame(_SOS, columns=["b0", "b1", "b2", "a0", "a1", "a2"]) \
        .to_csv(os.path.join(OUT, "sos_coefficients.csv"), index=False)

    # Đọc lại round_trip: file ghi ra phải bit-identical với giá trị vừa tính
    for tag, s0, e0, r, f in staged:
        back = pd.read_csv(os.path.join(OUT, f"{tag}_filter.csv"),
                           float_precision="round_trip")
        assert np.array_equal(back.emg_raw_mV.to_numpy(), r), tag
        assert np.array_equal(back.emg_filtered_causal_mV.to_numpy(), f), tag
    sos_back = pd.read_csv(os.path.join(OUT, "sos_coefficients.csv"),
                           float_precision="round_trip").to_numpy()
    assert np.array_equal(sos_back, _SOS)
    print(f"ASSERT OK — đọc lại round_trip khớp; SOS {BUTTER_ORDER} tầng, "
          f"band {BAND} Hz @ {FS_EMG:.0f} Hz")
    print(f"đã ghi: {OUT}")


if __name__ == "__main__":
    main()
