"""
Kiểm ảnh hưởng của việc sửa `stats_utils.holm_bonferroni` (thêm quy tắc dừng
step-down, 2026-09-12 22:58) lên các phán quyết đã báo.

Chấm lại mọi họ trong data/results/multiplicity_correction.csv bằng CẢ HAI phiên
bản (cũ: kiểm từng dòng độc lập; mới: dừng ở test đầu tiên không vượt ngưỡng) và
liệt kê dòng nào đổi. Đồng thời assert file đang lưu khớp bản mới.

Đây là caller duy nhất của hàm chung có thể đã chạy quanh thời điểm sửa; các script
WSD (wsd_*_stats.py) đều viết sau 2026-09-18. Ở commit 507d761 hàm có 0 caller.

Output: chỉ in, không ghi file. Note: handoff/DECISION_NOTES_repo_push.md
"""

import numpy as np
import pandas as pd

SRC = "data/results/multiplicity_correction.csv"
ALPHA = 0.05


def holm_old(p, alpha=ALPHA):
    order = np.argsort(p, kind="stable")
    n = len(p)
    sig = np.empty(n, bool)
    for rank, i in enumerate(order):
        sig[i] = p[i] < alpha / (n - rank)
    return sig


def holm_new(p, alpha=ALPHA):
    order = np.argsort(p, kind="stable")
    n = len(p)
    sig = np.empty(n, bool)
    stopped = False
    for rank, i in enumerate(order):
        if not stopped and p[i] >= alpha / (n - rank):
            stopped = True
        sig[i] = not stopped
    return sig


def main():
    df = pd.read_csv(SRC)
    assert len(df) == 84, f"ASSERT: {SRC} có {len(df)} dòng, kỳ vọng 84"
    assert df.groupby(["family", "level"]).ngroups == 7, "ASSERT: kỳ vọng 7 họ"

    changed = []
    for (fam, lvl), g in df.groupby(["family", "level"], sort=False):
        p = g["p_value"].to_numpy()
        s_old, s_new = holm_old(p), holm_new(p)
        assert (s_new == g["significant"].to_numpy()).all(), \
            f"ASSERT: {fam} trong file KHÔNG khớp bản mới"
        print(f"{fam:10s} {lvl:10s} m={len(g):3d}  sig cũ={s_old.sum():3d}  sig mới={s_new.sum():3d}")
        for i in np.where(s_old != s_new)[0]:
            changed.append((fam, lvl, g["comparison"].iloc[i], p[i], s_old[i], s_new[i]))

    print(f"\nFile khớp bản mới trên cả {len(df)} dòng.")
    print(f"Dòng đổi phán quyết giữa hai bản: {len(changed)}")
    for fam, lvl, name, p, so, sn in changed:
        print(f"  [{fam}/{lvl}] {name}  p={p:.4g}  cũ={so}  mới={sn}")


if __name__ == "__main__":
    main()
