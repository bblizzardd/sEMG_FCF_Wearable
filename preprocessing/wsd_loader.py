"""
WSD4FEDSRM Loader — nguồn DUY NHẤT để đọc dataset WSD
=====================================================
Gói công việc T1. Mọi script WSD khác phải import từ đây, không tự mở file.

Tham số khoá lấy từ `handoff/DECISION_NOTES_wsd_scope.md` §2.1 (T0). KHÔNG sửa
các hằng số có chú thích [T0 §2.1] mà không mở note mới.

Cấu trúc dataset:
    dataset/WSD4FEDSRM/
      EMG, IMU, and PPG data/<task folder>/Subject <n>/
          EMG data/<muscle>.csv        1000 Hz, 1 cột 'EMG(mV)'
          IMU data/<segment>/gyr_*.csv  100 Hz, 3 cột gyr_x/y/z (rad/s)
          PPG data/ppg.csv              200 Hz
      Borg data/borg_data.csv
      Demographic and antropometric data/demographic.csv
      MVIC force data/MVIC_force_data.csv
"""

import os
import sys
import numpy as np
import pandas as pd

# ── Đường dẫn ────────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WSD = os.path.join(BASE, "dataset", "WSD4FEDSRM")
SIGNAL_DIR = os.path.join(WSD, "EMG, IMU, and PPG data")

# ── Hằng số khoá [T0 §2.1] ───────────────────────────────────────────────────
FS_EMG = 1000.0
FS_IMU = 100.0
FS_PPG = 200.0

#: 6 cơ, KHÔNG chọn lọc [T0 §2.1]
MUSCLES = [
    "anterior_deltoid",
    "infraspinatus",
    "latissimus_dorsi",
    "pectoralis_major",
    "posterior_deltoid",
    "upper_trapezius",
]

#: thư mục task -> (mã task, %MVIC danh nghĩa, động tác)
TASK_MAP = {
    "30-40_ internal rotation": ("task1_35i", 35, "IR"),
    "40-50_ internal rotation": ("task2_45i", 45, "IR"),
    "50-60_ internal rotation": ("task3_55i", 55, "IR"),
    "30-40_ external rotation": ("task4_35e", 35, "ER"),
    "40-50_ external rotation": ("task5_45e", 45, "ER"),
    "50-60_ external rotation": ("task6_55e", 55, "ER"),
}
TASK_CODES = [v[0] for v in TASK_MAP.values()]

#: thứ tự task theo `group`, nguyên văn description.txt
GROUP_ORDER = {
    1: ["task1_35i", "task2_45i", "task3_55i", "task4_35e", "task5_45e", "task6_55e"],
    2: ["task6_55e", "task5_45e", "task4_35e", "task3_55i", "task2_45i", "task1_35i"],
    3: ["task3_55i", "task6_55e", "task2_45i", "task5_45e", "task1_35i", "task4_35e"],
}

N_SUBJECTS = 34
N_TRIALS = 204

#: ngưỡng loại trial [T0 §2.1] — suy từ cơ chế: Borg lấy mẫu mỗi 10 s
EXCLUDE_DUR_MISMATCH_S = 10.0

#: nghỉ giữa các task, nguyên văn description.txt ("nghỉ 10 phút")
REST_BETWEEN_TASKS_S = 600.0


def _task_folder(task_code):
    for folder, (code, _, _) in TASK_MAP.items():
        if code == task_code:
            return folder
    raise KeyError(f"task_code không hợp lệ: {task_code}")


def trial_dir(task_code, subject):
    return os.path.join(SIGNAL_DIR, _task_folder(task_code), f"Subject {subject}")


# ── Đọc tín hiệu ─────────────────────────────────────────────────────────────
def read_emg(task_code, subject, muscle):
    """sEMG 1 kênh (mV), 1000 Hz. Trả về np.ndarray 1-D."""
    p = os.path.join(trial_dir(task_code, subject), "EMG data", f"{muscle}.csv")
    return pd.read_csv(p).values[:, 0].astype(float)


def read_gyro(task_code, subject, segment="Upper arm"):
    """Gyroscope 3 trục (rad/s), 100 Hz. Trả về np.ndarray (n, 3)."""
    fname = "gyr_" + segment.lower().replace(" ", "_") + ".csv"
    p = os.path.join(trial_dir(task_code, subject), "IMU data", segment, fname)
    return pd.read_csv(p).values.astype(float)


def read_ppg(task_code, subject):
    p = os.path.join(trial_dir(task_code, subject), "PPG data", "ppg.csv")
    return pd.read_csv(p).values[:, 0].astype(float)


def count_rows(path):
    """Đếm số dòng dữ liệu (trừ header) mà không parse — nhanh hơn read_csv."""
    try:
        with open(path, "rb") as fh:
            return sum(1 for _ in fh) - 1
    except OSError:
        return -1


def emg_row_counts(task_code, subject):
    """dict muscle -> số mẫu; -1 nếu file thiếu."""
    d = os.path.join(trial_dir(task_code, subject), "EMG data")
    return {m: count_rows(os.path.join(d, f"{m}.csv")) for m in MUSCLES}


# ── Metadata ─────────────────────────────────────────────────────────────────
def load_borg():
    """Borg RPE. Cột `subject` trong file bị merge-cell nên phải ffill."""
    p = os.path.join(WSD, "Borg data", "borg_data.csv")
    b = pd.read_csv(p)
    b["subject"] = b["subject"].ffill()
    b["task_order"] = b["task_order"].astype(str).str.strip()
    b.columns = [c.strip() for c in b.columns]
    return b


def borg_trial_length():
    """dict (subject_int, task_code) -> length_of_trial (giây)."""
    b = load_borg()
    col = [c for c in b.columns if "length" in c.lower()][0]
    out = {}
    for _, r in b.iterrows():
        s = str(r["subject"])
        if not s.startswith("subject_"):
            continue
        out[(int(s.split("_")[1]), r["task_order"])] = pd.to_numeric(
            pd.Series([r[col]]), errors="coerce"
        ).iloc[0]
    return out


def load_demographic():
    p = os.path.join(WSD, "Demographic and antropometric data", "demographic.csv")
    d = pd.read_csv(p)
    d.columns = [c.strip() for c in d.columns]
    d["subject_id"] = d["subject"].str.split("_").str[1].astype(int)
    return d


def load_mvic():
    """MVIC lực (Newton). Tên cột trong file có khoảng trắng không đều."""
    p = os.path.join(WSD, "MVIC force data", "MVIC_force_data.csv")
    m = pd.read_csv(p)
    m.columns = [c.strip().replace(" ", "") for c in m.columns]
    m["subject_id"] = m["subject"].str.split("_").str[1].astype(int)
    return m


def mvic_mean_map():
    """dict (subject_int, 'IR'|'ER') -> MVIC trung bình (N)."""
    m = load_mvic()
    out = {}
    for _, r in m.iterrows():
        sid = int(r["subject_id"])
        for mv, col in [("IR", "IR_MVIC_mean_(N)"), ("ER", "ER_MVIC_mean_(N)")]:
            if col in m.columns:
                out[(sid, mv)] = float(r[col])
    return out


# --- Mặt nạ hàng dùng chung [DECISION_NOTES_wsd_channel_qc.md §5] -------------
# Mọi script hạ nguồn PHẢI lọc qua đây trước khi in bất kỳ con số nào, vì T0 §7.1
# cấm đặt cạnh nhau hai cấu hình khác số hàng. Không script nào được tự dựng lại
# mặt nạ từ dữ liệu — mặt nạ được tính MỘT lần và ghi thành file.

ROW_MASK_CSV = os.path.join("data", "processed", "wsd_row_usable_v3.csv")
ROW_MASK_KEY = ["subject", "task_code", "muscle", "rep_idx"]
ROW_USABLE_N = 27099        # đã khoá ở note §5
ROW_USABLE_GT2_N = 23451    # đã khoá ở note §5


def load_row_mask(path=ROW_MASK_CSV):
    """Đọc mặt nạ và assert hai con số đã khoá; fail sớm nếu file bị thay."""
    m = pd.read_csv(path)
    n_ok = int(m["row_usable_v3"].sum())
    n_gt2 = int((m["row_usable_v3"] & m["gt2_scored"]).sum())
    assert n_ok == ROW_USABLE_N, f"row_usable_v3 = {n_ok}, khoá ở {ROW_USABLE_N}"
    assert n_gt2 == ROW_USABLE_GT2_N, f"usable&GT2 = {n_gt2}, khoá ở {ROW_USABLE_GT2_N}"
    return m


ROW_MASK_SENS_CSV = os.path.join("data", "processed", "wsd_row_usable_v3_sens.csv")
ROW_SENS_N = 25592          # đã khoá ở note §6.2
ROW_SENS_GT2_N = 22115      # đã khoá ở note §6.2


def load_sens_mask(path=ROW_MASK_SENS_CSV):
    """Mặt nạ NHÁNH ĐỘ NHẠY: row_usable_v3 trừ 19 khối neo nhiễu [note §6.2].
    Dùng cho MỌI bảng trong nhánh độ nhạy (A1, A2, W0 và W1), không riêng W0."""
    m = pd.read_csv(path)
    n_ok = int(m["row_usable_v3_sens"].sum())
    n_gt2 = int((m["row_usable_v3_sens"] & m["gt2_scored"]).sum())
    assert n_ok == ROW_SENS_N, f"row_usable_v3_sens = {n_ok}, khoá ở {ROW_SENS_N}"
    assert n_gt2 == ROW_SENS_GT2_N, f"sens&GT2 = {n_gt2}, khoá ở {ROW_SENS_GT2_N}"
    return m


def apply_row_mask(df, gt2_only=True, path=ROW_MASK_CSV):
    """Lọc df về đúng tập hàng dùng chung. Assert số hàng khớp giá trị đã khoá."""
    m = load_row_mask(path)
    n_in = len(df)
    out = df.merge(m[ROW_MASK_KEY + ["row_usable_v3", "gt2_scored"]],
                   on=ROW_MASK_KEY, how="inner", suffixes=("", "_mask"))
    assert len(out) == n_in, f"merge mặt nạ đổi số hàng: {n_in} -> {len(out)}"
    out = out[out["row_usable_v3"]]
    if gt2_only:
        col = "gt2_scored_mask" if "gt2_scored_mask" in out.columns else "gt2_scored"
        out = out[out[col]]
        assert len(out) == ROW_USABLE_GT2_N, f"{len(out)} != {ROW_USABLE_GT2_N}"
    else:
        assert len(out) == ROW_USABLE_N, f"{len(out)} != {ROW_USABLE_N}"
    return out.reset_index(drop=True)


def iter_trials():
    """Sinh (task_code, load_pct, movement, subject) cho đủ 204 trial."""
    for folder, (code, load, mv) in TASK_MAP.items():
        for s in range(1, N_SUBJECTS + 1):
            yield code, load, mv, s


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):   # console Windows mặc định cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"WSD root      : {WSD}")
    print(f"Tồn tại       : {os.path.isdir(SIGNAL_DIR)}")
    print(f"Số cơ         : {len(MUSCLES)}")
    print(f"Số trial dự kiến: {len(TASK_MAP) * N_SUBJECTS}")
    g = read_gyro("task1_35i", 1)
    print(f"Gyro S1 task1 : shape={g.shape}, dur={len(g)/FS_IMU:.2f}s")
    e = read_emg("task1_35i", 1, MUSCLES[0])
    print(f"EMG  S1 task1 : n={len(e)}, dur={len(e)/FS_EMG:.2f}s")
    print(f"MVIC entries  : {len(mvic_mean_map())}")
    print(f"Borg entries  : {len(borg_trial_length())}")


def apply_sens_mask(df, gt2_only=True, path=ROW_MASK_SENS_CSV):
    """Lọc df về NHÁNH ĐỘ NHẠY (`row_usable_v3_sens`) [note channel_qc §6.2].

    Tách riêng khỏi `apply_row_mask` vì tên cột và hai con số khoá khác nhau;
    gộp chung sẽ làm assert của nhánh chính im lặng đi qua nhánh độ nhạy.
    """
    m = load_sens_mask(path)
    n_in = len(df)
    out = df.merge(m[ROW_MASK_KEY + ["row_usable_v3_sens", "gt2_scored"]],
                   on=ROW_MASK_KEY, how="inner", suffixes=("", "_mask"))
    assert len(out) == n_in, f"merge mặt nạ đổi số hàng: {n_in} -> {len(out)}"
    out = out[out["row_usable_v3_sens"]]
    if gt2_only:
        col = "gt2_scored_mask" if "gt2_scored_mask" in out.columns else "gt2_scored"
        out = out[out[col]]
        assert len(out) == ROW_SENS_GT2_N, f"{len(out)} != {ROW_SENS_GT2_N}"
    else:
        assert len(out) == ROW_SENS_N, f"{len(out)} != {ROW_SENS_N}"
    return out.reset_index(drop=True)
