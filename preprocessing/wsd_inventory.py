"""
T1 — Inventory 204 trial của WSD4FEDSRM
========================================
Sinh `data/processed/wsd_trial_inventory.csv`.

Assert bắt buộc [T0 §7]:
  - 204 trial
  - 0 file EMG thiếu
  - 6 kênh EMG cùng độ dài CHÍNH XÁC trong mỗi trial
  - |dur_EMG - dur_IMU| <= 0.02 s
  - file output CHƯA TỒN TẠI

Cột `time_since_anchor` là ƯỚC LƯỢNG, không phải đo — xem ghi chú DECISION D5
ở cuối file. Đã đánh dấu để trưởng nhóm duyệt.

Pipeline: wsd_v3_inventory / T0-2026-09-18
"""

import os
import sys
import numpy as np
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):   # console Windows mặc định cp1252
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wsd_loader import (  # noqa: E402
    BASE, MUSCLES, TASK_MAP, GROUP_ORDER, FS_EMG, FS_IMU, FS_PPG,
    N_TRIALS, EXCLUDE_DUR_MISMATCH_S, REST_BETWEEN_TASKS_S,
    trial_dir, count_rows, emg_row_counts, borg_trial_length,
    load_demographic, mvic_mean_map, iter_trials,
)

PIPELINE = "wsd_v3_inventory / T0-2026-09-18"
OUT = os.path.join(BASE, "data", "processed", "wsd_trial_inventory.csv")


def build():
    if os.path.exists(OUT):
        raise FileExistsError(
            f"ASSERT THẤT BẠI [T0 §7.3]: output đã tồn tại: {OUT}. "
            "Không ghi đè. Muốn đổi thì ghi ra bản phiên bản mới."
        )

    demo = load_demographic().set_index("subject_id")
    mvic = mvic_mean_map()
    blen = borg_trial_length()

    rows = []
    for task_code, load_pct, movement, subj in iter_trials():
        d = trial_dir(task_code, subj)
        emg_n = emg_row_counts(task_code, subj)
        present = [v for v in emg_n.values() if v > 0]

        n_imu = count_rows(os.path.join(d, "IMU data", "Upper arm", "gyr_upper_arm.csv"))
        n_ppg = count_rows(os.path.join(d, "PPG data", "ppg.csv"))

        group = int(demo.loc[subj, "group"])
        order = GROUP_ORDER[group]
        task_position = order.index(task_code) + 1

        rows.append(
            dict(
                subject=subj,
                task_code=task_code,
                movement=movement,
                load_pct=load_pct,
                load_N=load_pct / 100.0 * mvic.get((subj, movement), np.nan),
                mvic_mean_N=mvic.get((subj, movement), np.nan),
                group=group,
                task_position=task_position,
                n_emg_min=min(present) if present else -1,
                n_emg_max=max(present) if present else -1,
                emg_missing=sum(1 for v in emg_n.values() if v <= 0),
                n_imu=n_imu,
                n_ppg=n_ppg,
                dur_emg_s=(max(present) / FS_EMG) if present else np.nan,
                dur_imu_s=n_imu / FS_IMU,
                dur_ppg_s=n_ppg / FS_PPG,
                borg_len_s=blen.get((subj, task_code), np.nan),
                pipeline=PIPELINE,
            )
        )

    inv = pd.DataFrame(rows)

    # ── time_since_anchor (ƯỚC LƯỢNG — xem D5) ──────────────────────────────
    inv = inv.sort_values(["subject", "task_position"]).reset_index(drop=True)
    tsa = []
    for _, g in inv.groupby("subject", sort=False):
        elapsed = 0.0
        for i, (_, r) in enumerate(g.iterrows()):
            tsa.append(elapsed + REST_BETWEEN_TASKS_S * (i + 1))
            elapsed += float(r["dur_emg_s"]) if np.isfinite(r["dur_emg_s"]) else 0.0
    inv["time_since_anchor_s"] = tsa
    inv["time_since_anchor_is_estimate"] = True

    # ── Quy tắc loại trial [T0 §2.1] ────────────────────────────────────────
    inv["dur_mismatch_s"] = inv["dur_emg_s"] - inv["borg_len_s"]
    inv["excluded"] = inv["dur_mismatch_s"].abs() > EXCLUDE_DUR_MISMATCH_S
    inv["exclude_reason"] = np.where(
        inv["excluded"],
        "|dur_EMG - borg_len| > " + str(EXCLUDE_DUR_MISMATCH_S) + "s",
        "",
    )

    # ── ASSERT [T0 §7] ──────────────────────────────────────────────────────
    assert len(inv) == N_TRIALS, f"ASSERT: {len(inv)} trial, cần {N_TRIALS}"
    assert inv["emg_missing"].sum() == 0, (
        f"ASSERT: {int(inv['emg_missing'].sum())} file EMG thiếu")
    bad_len = inv[inv["n_emg_max"] != inv["n_emg_min"]]
    assert len(bad_len) == 0, (
        f"ASSERT: {len(bad_len)} trial có 6 kênh EMG khác độ dài")
    dsync = (inv["dur_emg_s"] - inv["dur_imu_s"]).abs()
    assert dsync.max() <= 0.02, (
        f"ASSERT: lệch EMG-IMU tối đa {dsync.max():.4f}s > 0.02s")

    inv.to_csv(OUT, index=False)

    # ── Báo cáo ─────────────────────────────────────────────────────────────
    print("=" * 74)
    print(f"T1 INVENTORY — pipeline: {PIPELINE}")
    print("=" * 74)
    print(f"  số trial          : {len(inv)}")
    print(f"  số subject        : {inv.subject.nunique()}")
    print(f"  số cơ             : {len(MUSCLES)}")
    print(f"  file EMG thiếu    : {int(inv.emg_missing.sum())}")
    print(f"  lệch EMG-IMU max  : {dsync.max():.4f} s")
    print(f"  lệch EMG-PPG max  : {(inv.dur_emg_s - inv.dur_ppg_s).abs().max():.4f} s")
    print(f"\n  TRIAL BỊ LOẠI ({int(inv.excluded.sum())}):")
    if inv.excluded.any():
        for _, r in inv[inv.excluded].iterrows():
            print(f"    subject {int(r.subject):2d} {r.task_code}: "
                  f"dur_EMG={r.dur_emg_s:.2f}s borg={r.borg_len_s:.0f}s "
                  f"lệch={r.dur_mismatch_s:+.2f}s")
    else:
        print("    (không có)")
    print(f"\n  trial còn lại     : {int((~inv.excluded).sum())}")
    print(f"\n  lệch dur_EMG-borg : trung vị {inv.dur_mismatch_s.median():+.2f}s, "
          f"dải [{inv.dur_mismatch_s.min():+.2f}, {inv.dur_mismatch_s.max():+.2f}]")
    print(f"\n  đã ghi: {OUT}")
    return inv


if __name__ == "__main__":
    build()

# ── DECISION D5 — CẦN DUYỆT ─────────────────────────────────────────────────
# T0 §2.8 và plan T1 yêu cầu cột `time_since_anchor` nhưng KHÔNG định nghĩa cách
# tính, và dataset KHÔNG có mốc thời gian cho từng trial (chỉ có giờ bắt đầu buổi
# trong demographic.csv). Công thức đang dùng, khai rõ là ƯỚC LƯỢNG:
#
#     time_since_anchor(p) = Σ_{q<p} dur_EMG(q) + 600 s × p
#
# Ba giả định: (1) MVIC đo ở đầu buổi, trước mọi task; (2) nghỉ đúng 10 phút và
# nghỉ cả giữa MVIC và task đầu; (3) thời gian chuyển/đeo lại cảm biến bỏ qua.
# Cột `time_since_anchor_is_estimate` = True đánh dấu điều này trong mọi bảng.
# Vì [T0 §2.7] giới hạn biến này ở nhánh chẩn đoán nên sai số ước lượng không
# chạm tới cấu hình headline. Cần duyệt trước khi dùng ở T7.
