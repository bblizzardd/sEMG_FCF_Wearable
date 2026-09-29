"""
T2b bước (a) — SÀN NHIỄU của chu kỳ rep, đo TRONG CÙNG MỘT CẢM BIẾN
====================================================================
Cổng khoá [T0 §4.6]: IQR phần dư chu kỳ rep <= 0.05 s.
Nếu TRƯỢT: dừng T2b, ghi INCONCLUSIVE theo thiết kế, KHÔNG thử phương pháp khác.

PHƯƠNG PHÁP: nhất quán HAI TRỤC của cùng một gyro.
    Trục 0 = phương sai lớn nhất (trục dùng để phân đoạn chính thức)
    Trục 1 = phương sai lớn nhì
Hai trục cùng thuộc MỘT cảm biến gắn trên MỘT vật rắn, nên chúng quan sát cùng
một chuyển động quay. Lệch pha giữa hai trục là HẰNG SỐ trong một trial, nên sau
khi bỏ lệch pha trung vị, phần dư chính là bất định phát hiện ranh giới.

VÌ SAO KHÔNG DÙNG SPLIT-HALF THEO THỜI GIAN: chia trial thành nửa đầu/nửa sau
rồi so chu kỳ sẽ hấp thụ đúng cái hiệu ứng T2b(b) muốn đo (người tập tụt khỏi
nhịp khi gần kiệt sức). Nó sẽ báo sàn nhiễu cao giả tạo và tự đóng cổng. T0 §4.6
cho phép "nhất quán hai trục HOẶC split-half"; chọn hai trục vì lý do trên.

KHÔNG liên hệ gì với FCF hay RIR — đó là bước (b), bị cấm trong phiên này.

Pipeline: wsd_v3_noisefloor / T0-2026-09-18
"""

import os
import sys
import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):   # console Windows mặc định cp1252
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wsd_loader import BASE, FS_IMU, read_gyro  # noqa: E402
from wsd_rep_segmentation import segment_signed  # noqa: E402

PIPELINE = "wsd_v3_noisefloor / T0-2026-09-18"
SEED = 42
GATE_IQR_S = 0.05          # [T0 §4.6]

INV = os.path.join(BASE, "data", "processed", "wsd_trial_inventory.csv")
OUT = os.path.join(BASE, "data", "results", "wsd_cadence_noisefloor.csv")


def two_axis_residuals(task_code, subject):
    """
    Phần dư chu kỳ rep giữa hai trục của cùng một gyro.

    Returns (residuals, n_matched, ax0, ax1)
    """
    V = read_gyro(task_code, subject)
    order = np.argsort(V.var(axis=0))[::-1]
    ax0, ax1 = int(order[0]), int(order[1])

    seg0, pk0, _ = segment_signed(V[:, ax0], FS_IMU)
    seg1, pk1, _ = segment_signed(V[:, ax1], FS_IMU)
    if len(pk0) < 3 or len(pk1) < 3:
        return np.array([]), 0, ax0, ax1

    # bỏ lệch pha hệ thống giữa hai trục (hằng số trong trial)
    nearest = np.array([pk1[np.argmin(np.abs(pk1 - t))] for t in pk0])
    phase = float(np.median(nearest - pk0))
    pk1_al = pk1 - phase

    # ghép mỗi đỉnh trục 0 với đỉnh trục 1 gần nhất, yêu cầu ghép 1-1
    idx = np.array([int(np.argmin(np.abs(pk1_al - t))) for t in pk0])
    res = []
    for i in range(len(pk0) - 1):
        j0, j1 = idx[i], idx[i + 1]
        if j1 != j0 + 1:                      # ghép không liên tiếp -> bỏ
            continue
        T0_ = pk0[i + 1] - pk0[i]
        T1_ = pk1_al[j1] - pk1_al[j0]
        if not (2.0 <= T0_ <= 4.5 and 2.0 <= T1_ <= 4.5):
            continue
        res.append(T0_ - T1_)
    return np.asarray(res, dtype=float), len(res), ax0, ax1


def run():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT THẤT BẠI [T0 §7.3]: đã tồn tại: {OUT}")
    if not os.path.exists(INV):
        raise FileNotFoundError(f"Chưa có inventory: {INV}")

    inv = pd.read_csv(INV)
    active = inv[~inv["excluded"]].reset_index(drop=True)

    rows, pooled = [], []
    for _, r in active.iterrows():
        tc, subj = r["task_code"], int(r["subject"])
        res, n, ax0, ax1 = two_axis_residuals(tc, subj)
        if n >= 4:
            iqr = float(np.percentile(res, 75) - np.percentile(res, 25))
            pooled.append(res)
        else:
            iqr = np.nan
        rows.append(dict(subject=subj, task_code=tc, movement=r["movement"],
                         load_pct=r["load_pct"], ax0=ax0, ax1=ax1,
                         n_matched=n, resid_iqr_s=iqr,
                         resid_mad_s=float(np.median(np.abs(res - np.median(res))))
                         if n >= 4 else np.nan,
                         pipeline=PIPELINE))
    d = pd.DataFrame(rows)
    d.to_csv(OUT, index=False)

    allres = np.concatenate(pooled) if pooled else np.array([])
    pooled_iqr = float(np.percentile(allres, 75) - np.percentile(allres, 25)) if len(allres) else np.nan
    med_trial_iqr = float(d.resid_iqr_s.median())

    print("=" * 74)
    print(f"T2b BƯỚC (a) — SÀN NHIỄU CHU KỲ REP — pipeline: {PIPELINE}")
    print("=" * 74)
    print(f"  phương pháp   : nhất quán hai trục, cùng một gyro cánh tay trên")
    print(f"  số trial      : {len(d)} | số rep ghép được: {int(d.n_matched.sum())} | seed: {SEED}")
    print(f"  trial đủ >=4 rep ghép: {int(d.resid_iqr_s.notna().sum())}")
    print(f"\n  IQR phần dư GỘP        : {pooled_iqr:.4f} s")
    print(f"  IQR phần dư theo trial : trung vị {med_trial_iqr:.4f} s, "
          f"tứ phân vị [{d.resid_iqr_s.quantile(.25):.4f}, {d.resid_iqr_s.quantile(.75):.4f}]")
    print(f"  % trial có IQR <= {GATE_IQR_S}s : {(d.resid_iqr_s <= GATE_IQR_S).mean()*100:.1f}%")
    print(f"\n  CỔNG [T0 §4.6]: IQR phần dư <= {GATE_IQR_S} s")
    verdict_pooled = "ĐẠT" if pooled_iqr <= GATE_IQR_S else "TRƯỢT"
    verdict_trial = "ĐẠT" if med_trial_iqr <= GATE_IQR_S else "TRƯỢT"
    print(f"    theo IQR gộp        : {pooled_iqr:.4f} s  => {verdict_pooled}")
    print(f"    theo IQR trung vị   : {med_trial_iqr:.4f} s  => {verdict_trial}")
    if verdict_pooled == "TRƯỢT" or verdict_trial == "TRƯỢT":
        print("\n  => T2b DỪNG. INCONCLUSIVE theo thiết kế [T0 §8.3].")
        print("     KHÔNG thử phương pháp khác để cứu cổng.")
    else:
        print("\n  => Cổng ĐẠT. T2b bước (b) đủ điều kiện chạy Ở PHIÊN SAU.")
    print(f"\n  đã ghi: {OUT}")
    return d


if __name__ == "__main__":
    run()

# ── DECISION D6 — CẦN DUYỆT ─────────────────────────────────────────────────
# T0 §4.6 cho phép "nhất quán hai trục HOẶC split-half" nhưng không chọn hộ.
# Đã chọn hai trục, lý do cơ chế ghi ở docstring: split-half theo thời gian hấp
# thụ chính hiệu ứng mà T2b(b) muốn đo, nên sẽ tự đóng cổng một cách giả tạo.
#
# ── DECISION D7 — CẦN DUYỆT ─────────────────────────────────────────────────
# T0 không nói cổng chấm trên IQR GỘP hay IQR TRUNG VỊ THEO TRIAL. Báo cả hai;
# nếu hai con số cho hai phán quyết khác nhau thì DỪNG VÀ HỎI, không tự chọn.
