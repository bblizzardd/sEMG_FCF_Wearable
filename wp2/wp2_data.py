"""
wp2_data.py — Data layer cho WP2 (dual-head deep learning)
===========================================================
Nguyên tắc thiết kế (khác hẳn bản cũ):

1. **Window được build MỘT LẦN cho toàn bộ dataset**, ở dạng raw (chưa scale).
   Mỗi rep k sinh đúng 1 sample -> số sample của P1 (point-wise) và P2 (windowed)
   LUÔN BẰNG NHAU và khớp index. Đây là điều kiện bắt buộc để paired test
   giữa các kiến trúc có nghĩa (bản cũ build sequence riêng cho từng model,
   có nguy cơ so trên tập sample khác nhau).

2. **Mọi model đều nhận tensor (B, W, F)**. P1 chỉ lấy timestep cuối bên trong
   forward(). Không có nhánh code riêng cho từng model ở tầng data.

3. **Scaler fit trên train fold, apply cho test fold** — thực hiện ở tầng
   fold (xem wp2_engine.py), không bao giờ fit trên toàn bộ df.

4. **Target RIR được chia cho RIR_CEILING (=10)** để đưa về [0,1], cùng thang
   với FCF. Lý do: xem docstring của wp2_losses.DualHeadLoss.

Phụ thuộc: iqr_filter.py, n1_features.py (đặt cùng thư mục).
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from iqr_filter import filter_outlier_trials
from n1_features import build_all_feature_sets

RIR_CEILING = 10.0
GROUP_COLS = ["subject", "trial"]


# ══════════════════════════════════════════════════════════════════════════════
# Load + feature set
# ══════════════════════════════════════════════════════════════════════════════
def load_wp2_frame(csv_path, muscle_subset="uni", feature_set="F1_ZSCORE", min_reps=10):
    """
    Load CSV -> IQR filter -> build feature sets -> chọn subset cơ.

    Parameters
    ----------
    csv_path : str
    muscle_subset : {'uni', 'all', 'clean3'} hoặc list tên cơ
        'uni'    : 8 cơ uni-articular (quyết định A7 của WP1)
        'all'    : 12 cơ
        'clean3' : 3 cơ trong recipe cũ (chỉ để đối chiếu, dễ bị chê cherry-pick)
    feature_set : str
        Key trong dict trả về bởi n1_features.build_all_feature_sets
    min_reps : int

    Returns
    -------
    df : pd.DataFrame  (đã sort theo subject/trial/rep_idx)
    feat_cols : list[str]
    """
    df_raw = pd.read_csv(csv_path)
    df_filt = filter_outlier_trials(df_raw, min_reps=min_reps, verbose=False)
    feature_sets, df = build_all_feature_sets(df_filt)

    if feature_set not in feature_sets:
        raise KeyError(
            f"feature_set='{feature_set}' không tồn tại. "
            f"Có sẵn: {sorted(feature_sets.keys())}"
        )
    feat_cols = list(feature_sets[feature_set])

    if isinstance(muscle_subset, (list, tuple)):
        muscles = list(muscle_subset)
    elif muscle_subset == "uni":
        muscles = [m for m in df["muscle"].unique() if not m.endswith(" C")]
    elif muscle_subset == "all":
        muscles = list(df["muscle"].unique())
    elif muscle_subset == "clean3":
        muscles = ["L DELTOID ANTERIOR", "R DELTOID MEDIUS", "L BICEPS BRACHII"]
    else:
        raise ValueError(f"muscle_subset không hợp lệ: {muscle_subset}")

    df = df[df["muscle"].isin(muscles)].copy()
    df = df.sort_values(GROUP_COLS + ["rep_idx"]).reset_index(drop=True)

    missing = [c for c in feat_cols if c not in df.columns]
    if missing:
        raise KeyError(f"Thiếu cột feature: {missing}")

    n_nan = df[feat_cols].isna().sum().sum()
    if n_nan:
        raise ValueError(f"Có {n_nan} NaN trong feature — kiểm tra lại build_all_feature_sets")

    return df, feat_cols


# ══════════════════════════════════════════════════════════════════════════════
# Windowing
# ══════════════════════════════════════════════════════════════════════════════
def build_windows(df, feat_cols, window=5):
    """
    Sinh causal window cho từng rep, KHÔNG bao giờ vượt biên (subject, trial).

    Rep thứ k nhận window [k-W+1 ... k]; nếu đầu set thì left-pad bằng cách
    lặp lại rep đầu tiên của chính trial đó (edge padding). Không dùng
    zero-padding vì sau khi scale, 0 là "giá trị trung bình" chứ không phải
    "không có dữ liệu" — model sẽ hiểu nhầm.

    KHÔNG đưa rep_idx / elapsed_time vào feature: chúng tương quan trực tiếp
    với công thức target (FCF = rep_idx / N_total) -> leakage.

    Returns
    -------
    X : np.ndarray (n_samples, window, n_features) float32, RAW (chưa scale)
    y_fcf : np.ndarray (n_samples,) float32, trong [0, 1]
    y_rir : np.ndarray (n_samples,) float32, RIR_clipped / RIR_CEILING -> [0, 1]
    meta : pd.DataFrame  cột subject / trial / rep_idx / n_total / valid_len
        valid_len = số rep thật trong window (< window nghĩa là có padding).
        Dùng để chẩn đoán / ablation, KHÔNG đưa vào model.
    """
    if window < 1:
        raise ValueError("window phải >= 1")

    feats_all = df[feat_cols].to_numpy(dtype=np.float32)
    fcf_all = df["FCF"].to_numpy(dtype=np.float32)
    rir_all = df["RIR_clipped"].to_numpy(dtype=np.float32)

    n, n_feat = feats_all.shape
    X = np.empty((n, window, n_feat), dtype=np.float32)
    valid_len = np.empty(n, dtype=np.int16)

    # groupby trên index vị trí — df đã được sort sẵn ở load_wp2_frame
    for _, idx in df.groupby(GROUP_COLS, sort=False).indices.items():
        idx = np.sort(idx)
        block = feats_all[idx]  # (n_trial, F)
        n_trial = len(idx)
        for i in range(n_trial):
            start = max(0, i - window + 1)
            seq = block[start : i + 1]
            k = len(seq)
            if k < window:
                pad = np.repeat(seq[0:1], window - k, axis=0)
                seq = np.concatenate([pad, seq], axis=0)
            X[idx[i]] = seq
            valid_len[idx[i]] = k

    meta = pd.DataFrame(
        {
            "subject": df["subject"].to_numpy(),
            "trial": df["trial"].to_numpy(),
            "muscle": df["muscle"].to_numpy(),
            "rep_idx": df["rep_idx"].to_numpy(),
            "n_total": df["N_total"].to_numpy(),
            "valid_len": valid_len,
        }
    )

    return X, fcf_all, (rir_all / RIR_CEILING).astype(np.float32), meta


# ══════════════════════════════════════════════════════════════════════════════
# Dataset
# ══════════════════════════════════════════════════════════════════════════════
def make_dataset(X, y_fcf, y_rir):
    """TensorDataset (X, y_fcf, y_rir) — import torch lazy để module này
    vẫn dùng được khi chỉ cần phần pandas."""
    import torch
    from torch.utils.data import TensorDataset

    return TensorDataset(
        torch.from_numpy(np.ascontiguousarray(X)),
        torch.from_numpy(np.ascontiguousarray(y_fcf)).unsqueeze(1),
        torch.from_numpy(np.ascontiguousarray(y_rir)).unsqueeze(1),
    )


def describe_split(meta, mask, name):
    """In thống kê nhanh một split để kiểm tra bằng mắt."""
    sub = meta[mask]
    print(
        f"    {name:12s}: n={len(sub):6d} | subjects={sorted(sub['subject'].unique())} "
        f"| trials={sub.groupby(['subject', 'trial']).ngroups}"
    )


if __name__ == "__main__":
    csv = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "data", "processed", "per_cycle_features.csv",
    )
    df, feat_cols = load_wp2_frame(csv, muscle_subset="uni", feature_set="F1_ZSCORE")
    print(f"df: {df.shape}, {len(feat_cols)} features, {df['subject'].nunique()} subjects")
    X, yf, yr, meta = build_windows(df, feat_cols, window=5)
    print(f"X: {X.shape}, y_fcf: {yf.shape}, y_rir: {yr.shape}")
    print(f"% window có padding: {(meta['valid_len'] < 5).mean() * 100:.1f}%")
    print(f"% rep ở ceiling (RIR=10): {(yr >= 1.0).mean() * 100:.1f}%")
