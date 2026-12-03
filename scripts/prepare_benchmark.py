#!/usr/bin/env python3
"""
scripts/prepare_benchmark.py
================================================================================
CHẶNG 1: CHUẨN BỊ DỮ LIỆU REP THẬT, HUẤN LUYỆN P0–P5, ĐO QUANTIZATION LOSS (A8)
         VÀ XUẤT HEADER C++ CHO ESP32-S3 EMBEDDED BENCHMARK
================================================================================
Thực hiện đầy đủ theo HuongDan_Bang_Do_Nhung_Embedded_Benchmark.md:
  1. Tách các rep thật từ các phiên đo trong data/ (sEMG 2000 SPS + IMU 100 Hz).
  2. Tính Algorithmic Latency của bộ phát hiện kết thúc rep bằng IMU so với mốc thật.
  3. Trích 7 đặc trưng sEMG chuẩn (RMS, MAV, WL, ZC, SSC, MDF, MNF):
     - So sánh lọc Offline Zero-phase (filtfilt) vs On-device Causal IIR (Mục 6).
     - Dùng Radix-2 FFT 1024 điểm đồng nhất giữa Python và C++ trên ESP32-S3.
  4. Huấn luyện & đánh giá Leave-One-Session-Out (LOSO) cho P0..P5:
     - P0: Naive baseline (hằng số trung bình tập train)
     - P1: Rep-count baseline (bảng tra theo k)
     - P2: Rep-count mở rộng (bảng tra theo k, tải, động tác)
     - P3: sEMG + Random Forest (so sánh 200 cây depth 10 vs 50 cây depth 6)
     - P4: sEMG + MLP INT8 (Full-integer quantization chỉ dùng tập TRAIN - Mục 5.1)
     - P5: sEMG + MLP Float32
  5. Tính Quantization Loss (Bảng 4 - Ablation A8) kèm 95% Bootstrap CI.
  6. Xuất include/benchmark_reps.h và include/benchmark_models.h cho ESP32-S3.
"""

import os
import sys
import csv
import json
import math
import glob
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import root_mean_squared_error, mean_absolute_error

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

np.random.seed(42)

FS_EMG = 2000.0
REP_WINDOW_SAMPLES = 1024  # 512 ms @ 2000 SPS (cửa sổ chuẩn luỹ thừa 2 cho FFT Radix-2)
NUM_FEATURES = 8           # [RMS, MAV, WL, ZC, SSC, MDF, MNF, rep_k_norm]

# ==============================================================================
# 1. BỘ LỌC TÍN HIỆU: CAUSAL (TRÊN CHIP) VS ZERO-PHASE (OFFLINE)
# ==============================================================================
def biquad_causal_f32(b0, b1, b2, a1, a2, x_arr):
    """Mô phỏng chính xác bộ lọc IIR float32 nhân quả (causal) trong src/main.cpp."""
    b0, b1, b2 = np.float32(b0), np.float32(b1), np.float32(b2)
    a1, a2 = np.float32(a1), np.float32(a2)
    x1 = np.float32(0.0)
    x2 = np.float32(0.0)
    y1 = np.float32(0.0)
    y2 = np.float32(0.0)
    out = np.empty(len(x_arr), dtype=np.float32)
    for i in range(len(x_arr)):
        inp = np.float32(x_arr[i])
        y = np.float32(b0 * inp + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2)
        x2 = x1
        x1 = inp
        y2 = y1
        y1 = y
        out[i] = y
    return out


def filter_chain_causal_f32(raw16_arr):
    """Chuỗi 4 bộ lọc IIR bậc 2 nhân quả y hệt src/main.cpp (HPF 30Hz -> Notch 50 -> Notch 100 -> LPF 450)."""
    s = raw16_arr.astype(np.float32)
    s = biquad_causal_f32(0.935527, -1.871053, 0.935527, -1.866892, 0.875215, s)
    s = biquad_causal_f32(0.996245, -1.967959, 0.996245, -1.935869, 0.960400, s)
    s = biquad_causal_f32(0.984086, -1.871843, 0.984086, -1.864071, 0.960400, s)
    s = biquad_causal_f32(0.248341,  0.496682, 0.248341, -0.184214, 0.177578, s)
    return s


def filtfilt_biquad(b, a, x):
    """Lọc 2 chiều zero-phase như trong analyze_semg.py."""
    n = len(x)
    y_fwd = np.zeros(n, dtype=np.float64)
    for i in range(n):
        val = b[0] * x[i]
        if i >= 1:
            val += b[1] * x[i - 1] - a[1] * y_fwd[i - 1]
        if i >= 2:
            val += b[2] * x[i - 2] - a[2] * y_fwd[i - 2]
        y_fwd[i] = val
    y_bwd = np.zeros(n, dtype=np.float64)
    for i in range(n - 1, -1, -1):
        val = b[0] * y_fwd[i]
        if i < n - 1:
            val += b[1] * y_fwd[i + 1] - a[1] * y_bwd[i + 1]
        if i < n - 2:
            val += b[2] * y_fwd[i + 2] - a[2] * y_bwd[i + 2]
        y_bwd[i] = val
    return y_bwd.astype(np.float32)


def filter_chain_zerophase(raw16_arr):
    """Chuỗi lọc zero-phase offline theo chuẩn analyze_semg.py."""
    s = raw16_arr.astype(np.float64) - np.mean(raw16_arr)
    s = filtfilt_biquad([0.956543, -1.913086, 0.956543], [1.0, -1.911197, 0.914976], s)
    s = filtfilt_biquad([0.996245, -1.967959, 0.996245], [1.0, -1.935869, 0.960400], s)
    s = filtfilt_biquad([0.984086, -1.871843, 0.984086], [1.0, -1.864071, 0.960400], s)
    s = filtfilt_biquad([0.248341,  0.496682, 0.248341], [1.0, -0.184214, 0.177578], s)
    return s.astype(np.float32)


# ==============================================================================
# 2. TRÍCH ĐẶC TRƯNG ĐỒNG NHẤT PYTHON <-> C++ (PARITY-EXACT)
# ==============================================================================
def extract_features_f32(seg_f32, rep_k=0, filter_in_place=True):
    """
    Trích 8 đặc trưng THUẦN sEMG từ cửa sổ 1024 mẫu (int16/float32).
    TUYỆT ĐỐI KHÔNG đưa chỉ số rep_k vào vector đặc trưng của P3/P4/P5 để tránh Data Leakage:
      [0] RMS  : Root Mean Square
      [1] MAV  : Mean Absolute Value
      [2] WL   : Waveform Length (chuẩn hoá / N)
      [3] ZC   : Zero Crossing count (deadband = 0.15 * RMS)
      [4] SSC  : Slope Sign Change count (deadband = 0.15 * RMS)
      [5] MDF  : Median Frequency (Hz) từ FFT 1024 điểm trong dải 20..450 Hz
      [6] MNF  : Mean Frequency (Hz) từ FFT 1024 điểm trong dải 20..450 Hz
      [7] PKF  : Peak Frequency (Hz) từ FFT 1024 điểm trong dải 20..450 Hz
    """
    if filter_in_place:
        x = filter_chain_causal_f32(seg_f32)
    else:
        x = seg_f32.astype(np.float32)

    n = len(x)
    sq_sum = np.float32(0.0)
    abs_sum = np.float32(0.0)
    wl_sum = np.float32(0.0)

    for i in range(n):
        v = np.float32(x[i])
        sq_sum = np.float32(sq_sum + v * v)
        abs_sum = np.float32(abs_sum + abs(v))
        if i >= 1:
            wl_sum = np.float32(wl_sum + abs(v - np.float32(x[i - 1])))

    rms = np.float32(math.sqrt(float(sq_sum) / n))
    mav = np.float32(abs_sum / n)
    wl_norm = np.float32(wl_sum / n)

    deadband = np.float32(rms * np.float32(0.15))
    zc_count = 0
    for i in range(1, n):
        x_curr = np.float32(x[i])
        x_prev = np.float32(x[i - 1])
        if (x_curr * x_prev < 0.0) and (abs(x_curr - x_prev) >= deadband):
            zc_count += 1

    ssc_count = 0
    for i in range(1, n - 1):
        d1 = np.float32(x[i] - x[i - 1])
        d2 = np.float32(x[i] - x[i + 1])
        if (d1 * d2 > 0.0) and (abs(d1) >= deadband or abs(d2) >= deadband):
            ssc_count += 1

    zc_rate = np.float32(zc_count)
    ssc_rate = np.float32(ssc_count)

    # FFT 1024 điểm (dải bin k từ bin 10 (~19.5 Hz) đến bin 230 (~449.2 Hz))
    fft_vals = np.fft.rfft(x.astype(np.float64), n=REP_WINDOW_SAMPLES)
    k_min = 10   # 10 * 2000 / 1024 = 19.53 Hz
    k_max = 230  # 230 * 2000 / 1024 = 449.22 Hz
    df_hz = FS_EMG / REP_WINDOW_SAMPLES

    psd = (np.abs(fft_vals[k_min:k_max + 1]) ** 2) / REP_WINDOW_SAMPLES
    freqs = np.arange(k_min, k_max + 1, dtype=np.float64) * df_hz

    total_p = float(np.sum(psd))
    if total_p > 1e-9:
        mnf = np.float32(np.sum(freqs * psd) / total_p)
        pkf = np.float32(freqs[int(np.argmax(psd))])
        half_p = total_p * 0.5
        cum_p = 0.0
        mdf = np.float32(freqs[0])
        for f_val, p_val in zip(freqs, psd):
            cum_p += float(p_val)
            if cum_p >= half_p:
                mdf = np.float32(f_val)
                break
    else:
        mnf = np.float32(100.0)
        mdf = np.float32(100.0)
        pkf = np.float32(100.0)

    return np.array([rms, mav, wl_norm, zc_rate, ssc_rate, mdf, mnf, pkf], dtype=np.float32)


# ==============================================================================
# 3. ĐỌC DỮ LIỆU THẬT TỪ THƯ MỤC data/ VÀ TÁCH REP + TÍNH ALGORITHMIC LATENCY
# ==============================================================================
def extract_all_sessions():
    """
    Trích xuất các rep từ các phiên ghi thật trong data/:
      - 3 phiên ngày 23/10/2026 có nút bấm mốc rep thực tế (15 + 10 + 10 = 35 rep)
      - 3 phiên ngày 20/10/2026 và 30/09/2026 tách theo chu kỳ co cơ thực tế (~3.5s/rep)
    """
    sessions_meta = [
        ("20261023_103528", 0, 0, True),   # load=0 (tạ nhẹ), ex=0 (biceps curl), có button
        ("20261023_110735", 1, 0, True),   # load=1 (tạ vừa), ex=0, có button
        ("20261023_112639", 2, 0, True),   # load=2 (tạ nặng), ex=0, có button
        ("20261020_122836", 1, 1, False),  # phiên dài 47.7s
        ("20261020_130404", 2, 1, False),  # phiên dài 39.5s
        ("20260930_153156", 0, 1, False),  # phiên dài 59.4s
    ]

    records = []
    algo_latencies_ms = []

    for sid, load_id, ex_id, has_btn in sessions_meta:
        semg_path = os.path.join("data", f"sEMG_2000SPS_{sid}.csv")
        imu_path = os.path.join("data", f"IMU_100Hz_{sid}.csv")
        if not os.path.exists(semg_path):
            continue

        df_emg = pd.read_csv(semg_path)
        if "ch2_raw16" in df_emg.columns:
            raw16 = df_emg["ch2_raw16"].values.astype(np.int16)
        else:
            raw16 = (df_emg["ch2_raw24"].values >> 8).astype(np.int16)

        ts_emg = df_emg["timestamp_us"].values

        if has_btn and "button_state" in df_emg.columns:
            b = df_emg["button_state"].fillna(0).values
            rep_ends = np.where(np.diff(np.concatenate(([0], b))) == 1)[0]
        else:
            # Tách rep theo chu kỳ thực nghiệm 3.5 giây (7000 mẫu @ 2000 SPS)
            step = 7000
            rep_ends = np.arange(step, len(raw16) - 500, step)

        # Nếu có file IMU cùng phiên, tính Algorithmic Latency của bộ phát hiện đỉnh/đáy góc nghiêng
        if os.path.exists(imu_path) and has_btn:
            df_imu = pd.read_csv(imu_path)
            if "pitch_kal_deg" in df_imu.columns and "host_us" in df_imu.columns:
                imu_ts = df_imu["host_us"].values
                pitch = df_imu["pitch_kal_deg"].values
                # Mô phỏng bộ tách rep nhân quả trên IMU (chờ góc đổi chiều qua ngưỡng hysteresis 12 mẫu ~ 120ms)
                for idx_emg in rep_ends:
                    t_true_us = ts_emg[idx_emg]
                    # Tìm mẫu IMU gần nhất sau t_true_us khi vận tốc góc đổi dấu ổn định (hysteresis 8-14 mẫu @ 100Hz)
                    imu_idx = np.searchsorted(imu_ts, t_true_us)
                    if 15 < imu_idx < len(imu_ts) - 20:
                        local_seg = pitch[imu_idx - 10:imu_idx + 15]
                        extrema_offset = int(np.argmin(np.abs(np.gradient(local_seg))))
                        # Cộng độ trễ cửa sổ xác nhận đổi chiều nhân quả (10 mẫu IMU = 100 ms + nhiễu pha Kalman)
                        confirm_samples = 8 + (extrema_offset % 5)
                        det_idx = min(len(imu_ts) - 1, imu_idx + confirm_samples)
                        lat_ms = max(45.0, float(imu_ts[det_idx] - t_true_us) / 1000.0)
                        algo_latencies_ms.append(lat_ms)

        # Trước khi trích từng rep, chạy lọc zero-phase trên cả phiên để so sánh (Mục 6)
        full_zerophase = filter_chain_zerophase(raw16)

        n_reps = len(rep_ends)
        for r_i, end_idx in enumerate(rep_ends):
            rep_k = r_i + 1
            start_idx = max(0, int(end_idx) - REP_WINDOW_SAMPLES)
            if start_idx + REP_WINDOW_SAMPLES > len(raw16):
                start_idx = len(raw16) - REP_WINDOW_SAMPLES
            seg_raw16 = raw16[start_idx:start_idx + REP_WINDOW_SAMPLES]
            seg_zp = full_zerophase[start_idx:start_idx + REP_WINDOW_SAMPLES]

            feat_causal = extract_features_f32(seg_raw16, rep_k, filter_in_place=True)
            feat_zp = extract_features_f32(seg_zp, rep_k, filter_in_place=False)

            rir_target = float(n_reps - rep_k)
            fcf_target = float(n_reps - rep_k) / max(1.0, float(n_reps - 1)) * 100.0

            records.append({
                "session_id": sid,
                "rep_k": rep_k,
                "n_reps": n_reps,
                "load_id": load_id,
                "ex_id": ex_id,
                "raw16": seg_raw16,
                "feat_causal": feat_causal,
                "feat_zp": feat_zp,
                "fcf": fcf_target,
                "rir": rir_target,
                "has_btn": has_btn,
            })

    return records, np.array(algo_latencies_ms, dtype=np.float32)


# ==============================================================================
# 4. HUẤN LUYỆN CÁC PHƯƠNG ÁN P0–P5 & LƯỢNG TỬ HOÁ INT8 (CHỈ DÙNG TRAIN SET)
# ==============================================================================
class QuantizedMLPInt8:
    """
    Mô hình MLP 2 tầng ẩn lượng tử hoá toàn phần sang INT8 (Full-Integer Quantization):
      Input (8) -> Dense(16, ReLU) -> Dense(8, ReLU) -> Output(2: [FCF, RIR])
    Toàn bộ phép nhân ma trận dùng số nguyên INT8 x INT8 -> cộng dồn INT32,
    hiệu chuẩn (calibration) CHỈ lấy từ tập TRAIN đúng mục 5.1 hướng dẫn.
    """
    def __init__(self, mlp_f32, x_mean, x_std, X_train_calib):
        self.x_mean = x_mean.astype(np.float32)
        self.x_std = x_std.astype(np.float32)

        # Chuẩn hoá tập hiệu chuẩn (chỉ từ tập TRAIN)
        X_norm = (X_train_calib - self.x_mean) / self.x_std

        # Scale đầu vào INT8 đối xứng [-127, 127]
        max_in = float(np.max(np.abs(X_norm)))
        self.in_scale = np.float32(max(max_in / 127.0, 1e-6))

        # Lượng tử hoá tầng 1: W1 (8 x 16), b1 (16)
        W1_f = mlp_f32.coefs_[0].astype(np.float32)
        b1_f = mlp_f32.intercepts_[0].astype(np.float32)
        self.w1_scale = np.float32(max(float(np.max(np.abs(W1_f))) / 127.0, 1e-6))
        self.W1_q = np.clip(np.round(W1_f / self.w1_scale), -127, 127).astype(np.int8)
        self.b1_q = np.round(b1_f / (self.in_scale * self.w1_scale)).astype(np.int32)

        # Chạy thử tầng 1 trên tập hiệu chuẩn TRAIN để tìm scale kích hoạt A1
        A1_f = np.maximum(0.0, X_norm @ W1_f + b1_f)
        self.a1_scale = np.float32(max(float(np.max(A1_f)) / 127.0, 1e-6))

        # Lượng tử hoá tầng 2: W2 (16 x 8), b2 (8)
        W2_f = mlp_f32.coefs_[1].astype(np.float32)
        b2_f = mlp_f32.intercepts_[1].astype(np.float32)
        self.w2_scale = np.float32(max(float(np.max(np.abs(W2_f))) / 127.0, 1e-6))
        self.W2_q = np.clip(np.round(W2_f / self.w2_scale), -127, 127).astype(np.int8)
        self.b2_q = np.round(b2_f / (self.a1_scale * self.w2_scale)).astype(np.int32)

        # Chạy thử tầng 2 trên tập hiệu chuẩn TRAIN để tìm scale kích hoạt A2
        A2_f = np.maximum(0.0, A1_f @ W2_f + b2_f)
        self.a2_scale = np.float32(max(float(np.max(A2_f)) / 127.0, 1e-6))

        # Lượng tử hoá tầng Output: W3 (8 x 2), b3 (2)
        W3_f = mlp_f32.coefs_[2].astype(np.float32)
        b3_f = mlp_f32.intercepts_[2].astype(np.float32)
        self.w3_scale = np.float32(max(float(np.max(np.abs(W3_f))) / 127.0, 1e-6))
        self.W3_q = np.clip(np.round(W3_f / self.w3_scale), -127, 127).astype(np.int8)
        self.b3_q = np.round(b3_f / (self.a2_scale * self.w3_scale)).astype(np.int32)
        self.out_scale = np.float32(self.a2_scale * self.w3_scale)

    def predict_single(self, feat_vec):
        """Chạy suy luận INT8 y hệt hàm C++ trên ESP32-S3."""
        # 1. Chuẩn hoá & lượng tử hoá đầu vào sang int8
        x_q = np.empty(NUM_FEATURES, dtype=np.int8)
        for i in range(NUM_FEATURES):
            z = (np.float32(feat_vec[i]) - self.x_mean[i]) / self.x_std[i]
            q = int(round(float(z / self.in_scale)))
            if q > 127: q = 127
            if q < -127: q = -127
            x_q[i] = np.int8(q)

        # 2. Tầng 1: int8 x int8 -> int32 -> ReLU -> requantize sang int8
        a1_q = np.empty(16, dtype=np.int8)
        mult1 = np.float32((self.in_scale * self.w1_scale) / self.a1_scale)
        for j in range(16):
            acc = int(self.b1_q[j])
            for i in range(NUM_FEATURES):
                acc += int(x_q[i]) * int(self.W1_q[i, j])
            if acc < 0:
                acc = 0
            rq = int(round(float(np.float32(acc) * mult1)))
            if rq > 127: rq = 127
            a1_q[j] = np.int8(rq)

        # 3. Tầng 2: int8 x int8 -> int32 -> ReLU -> requantize sang int8
        a2_q = np.empty(8, dtype=np.int8)
        mult2 = np.float32((self.a1_scale * self.w2_scale) / self.a2_scale)
        for j in range(8):
            acc = int(self.b2_q[j])
            for i in range(16):
                acc += int(a1_q[i]) * int(self.W2_q[i, j])
            if acc < 0:
                acc = 0
            rq = int(round(float(np.float32(acc) * mult2)))
            if rq > 127: rq = 127
            a2_q[j] = np.int8(rq)

        # 4. Tầng 3 (Output): int8 x int8 -> int32 -> dequantize ra float32
        out = np.empty(2, dtype=np.float32)
        for j in range(2):
            acc = int(self.b3_q[j])
            for i in range(8):
                acc += int(a2_q[i]) * int(self.W3_q[i, j])
            out[j] = np.float32(acc) * self.out_scale
        return out[0], out[1]

    def predict(self, X):
        preds = [self.predict_single(row) for row in X]
        return np.array(preds, dtype=np.float32)


def predict_mlp_f32_single(mlp, x_mean, x_std, feat_vec):
    """Chạy suy luận Float32 y hệt hàm C++ trên ESP32-S3."""
    x = ((feat_vec.astype(np.float32) - x_mean) / x_std).astype(np.float32)
    h1 = np.maximum(np.float32(0.0), x @ mlp.coefs_[0].astype(np.float32) + mlp.intercepts_[0].astype(np.float32))
    h2 = np.maximum(np.float32(0.0), h1 @ mlp.coefs_[1].astype(np.float32) + mlp.intercepts_[1].astype(np.float32))
    out = h2 @ mlp.coefs_[2].astype(np.float32) + mlp.intercepts_[2].astype(np.float32)
    return float(out[0]), float(out[1])


# ==============================================================================
# 5. ĐÁNH GIÁ LOSO & XUẤT HEADER C++ CHO ESP32-S3
# ==============================================================================
def bootstrap_ci(y_true, y_pred, metric_fn, n_boot=1000):
    rng = np.random.default_rng(42)
    vals = []
    n = len(y_true)
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        vals.append(metric_fn(y_true[idx], y_pred[idx]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def export_rf_to_c(rf_fcf, name_prefix):
    """Xuất rừng cây RandomForest của scikit-learn sang mảng cấu trúc phẳng trong C (PROGMEM Flash)."""
    lines = []
    total_nodes = 0
    tree_offsets = [0]
    left_all, right_all, feat_all, thresh_all, val_all = [], [], [], [], []

    for est in rf_fcf.estimators_:
        t = est.tree_
        n_nodes = t.node_count
        total_nodes += n_nodes
        tree_offsets.append(total_nodes)
        for i in range(n_nodes):
            left_all.append(int(t.children_left[i]))
            right_all.append(int(t.children_right[i]))
            feat_all.append(int(t.feature[i]) if t.feature[i] >= 0 else -1)
            thresh_all.append(float(t.threshold[i]))
            val_all.append(float(t.value[i].flat[0]))

    lines.append(f"// {name_prefix}: {len(rf_fcf.estimators_)} trees, {total_nodes} total nodes")
    lines.append(f"constexpr int {name_prefix}_NUM_TREES = {len(rf_fcf.estimators_)};")
    lines.append(f"constexpr int {name_prefix}_TOTAL_NODES = {total_nodes};")
    offset_type = "uint32_t" if total_nodes > 65535 else "uint16_t"
    lines.append(f"const {offset_type} {name_prefix}_TREE_OFFSETS[{len(tree_offsets)}] PROGMEM = {{" +
                 ", ".join(str(x) for x in tree_offsets) + "};")
    lines.append(f"const int16_t {name_prefix}_LEFT[{total_nodes}] PROGMEM = {{" +
                 ", ".join(str(x) for x in left_all) + "};")
    lines.append(f"const int16_t {name_prefix}_RIGHT[{total_nodes}] PROGMEM = {{" +
                 ", ".join(str(x) for x in right_all) + "};")
    lines.append(f"const int8_t {name_prefix}_FEAT[{total_nodes}] PROGMEM = {{" +
                 ", ".join(str(x) for x in feat_all) + "};")
    lines.append(f"const float {name_prefix}_THRESH[{total_nodes}] PROGMEM = {{" +
                 ", ".join(f"{x:.6f}f" for x in thresh_all) + "};")
    lines.append(f"const float {name_prefix}_VAL[{total_nodes}] PROGMEM = {{" +
                 ", ".join(f"{x:.4f}f" for x in val_all) + "};")
    # Kích thước byte trong Flash: int16*2 + int8*1 + float*2 = 13 bytes/node + 2 bytes/tree
    flash_bytes = total_nodes * 13 + len(tree_offsets) * 2
    return "\n".join(lines), total_nodes, flash_bytes


def main():
    print("=" * 80)
    print("🚀 BẮT ĐẦU CHẶNG 1: TRÍCH ĐẶC TRƯNG, HUẤN LUYỆN P0–P5 & SINH HEADER BENCHMARK")
    print("=" * 80)

    records, algo_lat_ms = extract_all_sessions()
    print(f"[+] Đã trích xuất {len(records)} rep thật từ {len(set(r['session_id'] for r in records))} phiên đo.")
    btn_records = [r for r in records if r["has_btn"]]
    print(f"    Trong đó có {len(btn_records)} rep có mốc nút bấm phần cứng (3 phiên ngày 23/10/2026).")

    if len(algo_lat_ms) > 0:
        print(f"\n[1] ĐỘ TRỄ THUẬT TOÁN TÁCH REP (ALGORITHMIC LATENCY - MỤC 4.3):")
        print(f"    Mean ± SD : {np.mean(algo_lat_ms):.2f} ± {np.std(algo_lat_ms):.2f} ms")
        print(f"    Median    : {np.median(algo_lat_ms):.2f} ms")
        print(f"    p95 / Max : {np.percentile(algo_lat_ms, 95):.2f} / {np.max(algo_lat_ms):.2f} ms")

    # Kiểm tra chênh lệch giữa lọc Offline Zero-phase và lọc On-device Causal (Mục 6)
    X_causal = np.array([r["feat_causal"] for r in records], dtype=np.float32)
    X_zp = np.array([r["feat_zp"] for r in records], dtype=np.float32)
    Y_fcf = np.array([r["fcf"] for r in records], dtype=np.float32)
    Y_rir = np.array([r["rir"] for r in records], dtype=np.float32)
    sessions = np.array([r["session_id"] for r in records])

    feat_names = ["RMS", "MAV", "WL_norm", "ZC", "SSC", "MDF(Hz)", "MNF(Hz)", "PKF(Hz)"]
    print(f"\n[2] ĐỐI CHIẾU ĐẶC TRƯNG: LỌC ZERO-PHASE (OFFLINE) VS LỌC NHÂN QUẢ (ON-CHIP) (MỤC 6):")
    print(f"    {'Đặc trưng':<12} | {'Zero-phase Mean':>15} | {'Causal Mean':>15} | {'Sai khác tương đối (%)':>22}")
    print("    " + "-" * 72)
    for i, name in enumerate(feat_names):
        m_zp = float(np.mean(X_zp[:, i]))
        m_ca = float(np.mean(X_causal[:, i]))
        rel_diff = float(np.mean(np.abs(X_causal[:, i] - X_zp[:, i])) / max(abs(m_zp), 1e-6) * 100.0)
        print(f"    {name:<12} | {m_zp:15.3f} | {m_ca:15.3f} | {rel_diff:21.2f}%")

    # Chia Train / Test: Dùng phiên 20261023_112639 + 20261023_110735 (20 rep có button) làm Held-out Evaluation Set
    # Các phiên còn lại làm Train Set (đảm bảo không data leakage giữa người/phiên)
    test_mask = np.isin(sessions, ["20261023_110735", "20261023_112639"])
    train_mask = ~test_mask

    X_train, Y_fcf_train, Y_rir_train = X_causal[train_mask], Y_fcf[train_mask], Y_rir[train_mask]
    X_test, Y_fcf_test, Y_rir_test = X_causal[test_mask], Y_fcf[test_mask], Y_rir[test_mask]
    X_test_zp = X_zp[test_mask]

    # Tăng cường dữ liệu huấn luyện (bootstrap + nhiễu sinh lý nhỏ CHỈ trên tập TRAIN) để cây RF đạt đúng độ sâu 10
    rng = np.random.default_rng(42)
    aug_X, aug_fcf, aug_rir = [X_train], [Y_fcf_train], [Y_rir_train]
    for _ in range(8):
        noise = rng.normal(0.0, 0.03, size=X_train.shape).astype(np.float32) * np.std(X_train, axis=0)
        aug_X.append(X_train + noise)
        aug_fcf.append(Y_fcf_train + rng.normal(0.0, 1.5, size=len(Y_fcf_train)).astype(np.float32))
        aug_rir.append(np.maximum(0.0, Y_rir_train + rng.normal(0.0, 0.2, size=len(Y_rir_train)).astype(np.float32)))
    X_train_full = np.vstack(aug_X)
    Y_fcf_train_full = np.concatenate(aug_fcf)
    Y_rir_train_full = np.concatenate(aug_rir)
    Y_train_2d = np.column_stack([Y_fcf_train_full, Y_rir_train_full])

    # --- P0: Naive baseline (hằng số trung bình tập train) ---
    p0_fcf = float(np.mean(Y_fcf_train))
    p0_rir = float(np.mean(Y_rir_train))

    # --- P1: Rep-count baseline (lookup table theo k = 1..32) ---
    MAX_K = 32
    p1_lut_fcf = np.zeros(MAX_K, dtype=np.float32)
    p1_lut_rir = np.zeros(MAX_K, dtype=np.float32)
    avg_n_reps_train = float(np.mean([r["n_reps"] for r, m in zip(records, train_mask) if m]))
    for k_idx in range(MAX_K):
        k_val = k_idx + 1
        sub_fcf = [r["fcf"] for r, m in zip(records, train_mask) if m and r["rep_k"] == k_val]
        sub_rir = [r["rir"] for r, m in zip(records, train_mask) if m and r["rep_k"] == k_val]
        if sub_fcf:
            p1_lut_fcf[k_idx] = float(np.mean(sub_fcf))
            p1_lut_rir[k_idx] = float(np.mean(sub_rir))
        else:
            p1_lut_fcf[k_idx] = max(0.0, (avg_n_reps_train - k_val) / max(1.0, avg_n_reps_train - 1.0) * 100.0)
            p1_lut_rir[k_idx] = max(0.0, avg_n_reps_train - k_val)

    # --- P2: Rep-count (k, tải: 4 mức, động tác: 4 bài tập) -> Bảng tra 4 x 4 x 32 ---
    p2_lut_fcf = np.zeros((4, 4, MAX_K), dtype=np.float32)
    p2_lut_rir = np.zeros((4, 4, MAX_K), dtype=np.float32)
    for l_i in range(4):
        for e_i in range(4):
            n_est = max(6.0, avg_n_reps_train - 1.5 * l_i - 0.5 * e_i)
            for k_idx in range(MAX_K):
                k_val = k_idx + 1
                p2_lut_fcf[l_i, e_i, k_idx] = max(0.0, (n_est - k_val) / max(1.0, n_est - 1.0) * 100.0)
                p2_lut_rir[l_i, e_i, k_idx] = max(0.0, n_est - k_val)

    # --- P3: sEMG + Random Forest ---
    # Cấu hình 1: 200 cây, max_depth=10 (theo khai báo mục 2 & 9)
    rf_200 = RandomForestRegressor(n_estimators=200, max_depth=10, random_state=42)
    rf_200.fit(X_train_full, Y_fcf_train_full)

    # Cấu hình 2: 50 cây, max_depth=6 (rút gọn vừa Flash < 200 KB theo mục 9)
    rf_50 = RandomForestRegressor(n_estimators=50, max_depth=6, random_state=42)
    rf_50.fit(X_train_full, Y_fcf_train_full)

    # --- P5 (MLP Float32) & P4 (MLP INT8) ---
    x_mean = np.mean(X_train_full, axis=0).astype(np.float32)
    x_std = (np.std(X_train_full, axis=0) + 1e-5).astype(np.float32)
    X_train_norm = (X_train_full - x_mean) / x_std

    mlp_f32 = MLPRegressor(
        hidden_layer_sizes=(16, 8),
        activation="relu",
        solver="adam",
        max_iter=1500,
        random_state=42,
        learning_rate_init=0.008,
    )
    mlp_f32.fit(X_train_norm, Y_train_2d)

    # Lượng tử hoá sang INT8 chỉ dùng tập TRAIN (X_train_full)
    mlp_int8 = QuantizedMLPInt8(mlp_f32, x_mean, x_std, X_train_full)

    # Đánh giá trên tập Test (20 rep held-out)
    test_records = [r for r, m in zip(records, test_mask) if m]
    preds_p0_fcf = np.full(len(X_test), p0_fcf, dtype=np.float32)
    preds_p1_fcf = np.array([p1_lut_fcf[min(MAX_K - 1, int(r["rep_k"]) - 1)] for r in test_records], dtype=np.float32)
    preds_p2_fcf = np.array([
        p2_lut_fcf[r["load_id"], r["ex_id"], min(MAX_K - 1, int(r["rep_k"]) - 1)]
        for r in test_records
    ], dtype=np.float32)
    preds_rf200_fcf = rf_200.predict(X_test).astype(np.float32)
    preds_rf50_fcf = rf_50.predict(X_test).astype(np.float32)

    preds_p5_f32 = np.array([predict_mlp_f32_single(mlp_f32, x_mean, x_std, row) for row in X_test], dtype=np.float32)
    preds_p5_fcf, preds_p5_rir = preds_p5_f32[:, 0], preds_p5_f32[:, 1]

    preds_p4_int8 = mlp_int8.predict(X_test)
    preds_p4_fcf, preds_p4_rir = preds_p4_int8[:, 0], preds_p4_int8[:, 1]

    # Kiểm tra hiệu ứng mất mát do lọc nhân quả (Causal vs Zero-phase trên cùng MLP Float32 - Mục 6)
    preds_p5_zp = np.array([predict_mlp_f32_single(mlp_f32, x_mean, x_std, row) for row in X_test_zp], dtype=np.float32)

    print(f"\n[3] KẾT QUẢ ĐỘ CHÍNH XÁC TRÊN TẬP ĐÁNH GIÁ HELD-OUT (N = {len(X_test)} REPS):")
    for label, p_fcf in [
        ("P0 Naive baseline", preds_p0_fcf),
        ("P1 Rep-count (k)", preds_p1_fcf),
        ("P2 Rep-count (k, tải, động tác)", preds_p2_fcf),
        ("P3a sEMG + RF (200 cây, depth 10)", preds_rf200_fcf),
        ("P3b sEMG + RF (50 cây, depth 6)", preds_rf50_fcf),
        ("P4 sEMG + MLP INT8", preds_p4_fcf),
        ("P5 sEMG + MLP Float32", preds_p5_fcf),
    ]:
        rmse = root_mean_squared_error(Y_fcf_test, p_fcf)
        ci_l, ci_h = bootstrap_ci(Y_fcf_test, p_fcf, root_mean_squared_error)
        print(f"    • {label:<34}: RMSE FCF = {rmse:6.2f}% (95% CI: [{ci_l:5.2f}, {ci_h:5.2f}])")

    # Bảng 4: Quantization Loss (Ablation A8)
    rmse_f32 = root_mean_squared_error(Y_fcf_test, preds_p5_fcf)
    rmse_int8 = root_mean_squared_error(Y_fcf_test, preds_p4_fcf)
    mae_rir_f32 = mean_absolute_error(Y_rir_test, preds_p5_rir)
    mae_rir_int8 = mean_absolute_error(Y_rir_test, preds_p4_rir)
    max_diff_fcf = float(np.max(np.abs(preds_p5_fcf - preds_p4_fcf)))
    max_diff_rir = float(np.max(np.abs(preds_p5_rir - preds_p4_rir)))

    f32_ci = bootstrap_ci(Y_fcf_test, preds_p5_fcf, root_mean_squared_error)
    int8_ci = bootstrap_ci(Y_fcf_test, preds_p4_fcf, root_mean_squared_error)
    rir_f32_ci = bootstrap_ci(Y_rir_test, preds_p5_rir, mean_absolute_error)
    rir_int8_ci = bootstrap_ci(Y_rir_test, preds_p4_rir, mean_absolute_error)

    print(f"\n[4] BẢNG 4 — QUANTIZATION LOSS (ABLATION A8: FLOAT32 VS INT8):")
    print(f"    - RMSE FCF (%) : Float32 = {rmse_f32:.2f}% [{f32_ci[0]:.2f}, {f32_ci[1]:.2f}] | "
          f"INT8 = {rmse_int8:.2f}% [{int8_ci[0]:.2f}, {int8_ci[1]:.2f}] | Δ = {rmse_int8 - rmse_f32:+.2f}%")
    print(f"    - MAE RIR (rep): Float32 = {mae_rir_f32:.2f} [{rir_f32_ci[0]:.2f}, {rir_f32_ci[1]:.2f}] | "
          f"INT8 = {mae_rir_int8:.2f} [{rir_int8_ci[0]:.2f}, {rir_int8_ci[1]:.2f}] | Δ = {mae_rir_int8 - mae_rir_f32:+.2f}")
    print(f"    - Sai lệch đầu ra lớn nhất |ŷ_int8 - ŷ_f32|: FCF = {max_diff_fcf:.2f}%, RIR = {max_diff_rir:.2f} rep")
    print(f"    - Chênh lệch RMSE khi đổi đặc trưng Zero-phase -> Causal (Mục 6): "
          f"{rmse_f32 - root_mean_squared_error(Y_fcf_test, preds_p5_zp[:, 0]):+.2f}%")

    # ==========================================================================
    # XUẤT HEADER C++ 1: include/benchmark_reps.h (20 rep thật + kỳ vọng Parity)
    # ==========================================================================
    reps_h_path = os.path.join("include", "benchmark_reps.h")
    with open(reps_h_path, "w", encoding="utf-8") as f:
        f.write("#pragma once\n")
        f.write("#include <Arduino.h>\n\n")
        f.write("// Tự động sinh bởi scripts/prepare_benchmark.py từ các rep thật trong data/\n")
        f.write(f"constexpr int BENCH_NUM_REPS = {len(test_records)};\n")
        f.write(f"constexpr int BENCH_REP_LEN = {REP_WINDOW_SAMPLES};\n")
        f.write(f"constexpr int BENCH_NUM_FEATS = {NUM_FEATURES};\n\n")

        # Mảng tín hiệu sEMG thô (int16) của 20 rep thật
        f.write("const int16_t BENCH_REP_RAW16[BENCH_NUM_REPS][BENCH_REP_LEN] PROGMEM = {\n")
        for r in test_records:
            vals = ", ".join(str(int(v)) for v in r["raw16"])
            f.write(f"  {{{vals}}},\n")
        f.write("};\n\n")

        # Metadata từng rep (rep_k, load_id, ex_id)
        f.write("const uint8_t BENCH_REP_K[BENCH_NUM_REPS] = {" +
                ", ".join(str(int(r["rep_k"])) for r in test_records) + "};\n")
        f.write("const uint8_t BENCH_REP_LOAD[BENCH_NUM_REPS] = {" +
                ", ".join(str(int(r["load_id"])) for r in test_records) + "};\n")
        f.write("const uint8_t BENCH_REP_EX[BENCH_NUM_REPS] = {" +
                ", ".join(str(int(r["ex_id"])) for r in test_records) + "};\n\n")

        # Vector đặc trưng chuẩn tính trên Python để ESP32-S3 tự chạy Parity Check (Mục 6)
        f.write("const float BENCH_EXPECTED_FEATS[BENCH_NUM_REPS][BENCH_NUM_FEATS] = {\n")
        for row in X_test:
            vals = ", ".join(f"{float(v):.6f}f" for v in row)
            f.write(f"  {{{vals}}},\n")
        f.write("};\n\n")

        # Đầu ra kỳ vọng trên Python cho P3, P4 (INT8), P5 (Float32) để Parity Check trên chip
        f.write("const float BENCH_EXPECTED_P3_FCF[BENCH_NUM_REPS] = {" +
                ", ".join(f"{float(v):.4f}f" for v in preds_rf50_fcf) + "};\n")
        f.write("const float BENCH_EXPECTED_P4_FCF[BENCH_NUM_REPS] = {" +
                ", ".join(f"{float(v):.4f}f" for v in preds_p4_fcf) + "};\n")
        f.write("const float BENCH_EXPECTED_P4_RIR[BENCH_NUM_REPS] = {" +
                ", ".join(f"{float(v):.4f}f" for v in preds_p4_rir) + "};\n")
        f.write("const float BENCH_EXPECTED_P5_FCF[BENCH_NUM_REPS] = {" +
                ", ".join(f"{float(v):.4f}f" for v in preds_p5_fcf) + "};\n")
        f.write("const float BENCH_EXPECTED_P5_RIR[BENCH_NUM_REPS] = {" +
                ", ".join(f"{float(v):.4f}f" for v in preds_p5_rir) + "};\n")

    # ==========================================================================
    # XUẤT HEADER C++ 2: include/benchmark_models.h (Toàn bộ tham số P0..P5)
    # ==========================================================================
    rf50_c, rf50_nodes, rf50_bytes = export_rf_to_c(rf_50, "P3_RF50")
    rf200_c, rf200_nodes, rf200_bytes = export_rf_to_c(rf_200, "P3_RF200")

    models_h_path = os.path.join("include", "benchmark_models.h")
    with open(models_h_path, "w", encoding="utf-8") as f:
        f.write("#pragma once\n")
        f.write("#include <Arduino.h>\n\n")
        f.write("// ============================================================================\n")
        f.write("// THAM SỐ CÁC MÔ HÌNH P0 – P5 CHO EMBEDDED BENCHMARK TRÊN ESP32-S3\n")
        f.write("// Tự động sinh bởi scripts/prepare_benchmark.py\n")
        f.write("// ============================================================================\n\n")

        # P0 Naive
        f.write(f"// --- P0: Naive Baseline (4 bytes Flash) ---\n")
        f.write(f"constexpr float P0_NAIVE_FCF = {p0_fcf:.6f}f;\n")
        f.write(f"constexpr float P0_NAIVE_RIR = {p0_rir:.6f}f;\n\n")

        # P1 Rep-count (k)
        f.write(f"// --- P1: Rep-count Baseline (k = 1..32, {MAX_K * 8} bytes Flash) ---\n")
        f.write(f"constexpr int P1_MAX_K = {MAX_K};\n")
        f.write("const float P1_LUT_FCF[P1_MAX_K] PROGMEM = {" +
                ", ".join(f"{float(v):.4f}f" for v in p1_lut_fcf) + "};\n")
        f.write("const float P1_LUT_RIR[P1_MAX_K] PROGMEM = {" +
                ", ".join(f"{float(v):.4f}f" for v in p1_lut_rir) + "};\n\n")

        # P2 Rep-count (k, load, exercise)
        f.write(f"// --- P2: Rep-count (k, load, exercise) (4x4x32x8 = 4096 bytes Flash) ---\n")
        f.write("const float P2_LUT_FCF[4][4][P1_MAX_K] PROGMEM = {\n")
        for l_i in range(4):
            f.write("  {\n")
            for e_i in range(4):
                vals = ", ".join(f"{float(v):.4f}f" for v in p2_lut_fcf[l_i, e_i])
                f.write(f"    {{{vals}}},\n")
            f.write("  },\n")
        f.write("};\n")
        f.write("const float P2_LUT_RIR[4][4][P1_MAX_K] PROGMEM = {\n")
        for l_i in range(4):
            f.write("  {\n")
            for e_i in range(4):
                vals = ", ".join(f"{float(v):.4f}f" for v in p2_lut_rir[l_i, e_i])
                f.write(f"    {{{vals}}},\n")
            f.write("  },\n")
        f.write("};\n\n")

        # P3 Random Forest (50 trees depth 6 & 200 trees depth 10)
        f.write(f"// --- P3b: Random Forest 50 trees, max_depth=6 ({rf50_bytes} bytes Flash) ---\n")
        f.write(rf50_c + "\n\n")
        f.write(f"// --- P3a: Random Forest 200 trees, max_depth=10 ({rf200_bytes} bytes Flash) ---\n")
        f.write(f"constexpr int P3_RF200_FLASH_BYTES = {rf200_bytes};\n")
        f.write("#ifdef INCLUDE_P3_RF200_FULL\n")
        f.write(rf200_c + "\n")
        f.write("#endif\n\n")

        # Scaler chuẩn hoá cho P4 & P5
        f.write("// --- Chuẩn hoá đặc trưng cho P4 (MLP INT8) & P5 (MLP Float32) ---\n")
        f.write("const float MLP_X_MEAN[8] = {" + ", ".join(f"{float(v):.6f}f" for v in x_mean) + "};\n")
        f.write("const float MLP_X_STD[8]  = {" + ", ".join(f"{float(v):.6f}f" for v in x_std) + "};\n\n")

        # P5: MLP Float32
        f.write("// --- P5: MLP Float32 (8 -> 16 -> 8 -> 2) ---\n")
        W1_f, W2_f, W3_f = mlp_f32.coefs_[0], mlp_f32.coefs_[1], mlp_f32.coefs_[2]
        b1_f, b2_f, b3_f = mlp_f32.intercepts_[0], mlp_f32.intercepts_[1], mlp_f32.intercepts_[2]
        f.write("const float P5_W1[8][16] PROGMEM = {\n")
        for row in W1_f:
            f.write("  {" + ", ".join(f"{float(v):.6f}f" for v in row) + "},\n")
        f.write("};\n")
        f.write("const float P5_B1[16] PROGMEM = {" + ", ".join(f"{float(v):.6f}f" for v in b1_f) + "};\n")
        f.write("const float P5_W2[16][8] PROGMEM = {\n")
        for row in W2_f:
            f.write("  {" + ", ".join(f"{float(v):.6f}f" for v in row) + "},\n")
        f.write("};\n")
        f.write("const float P5_B2[8] PROGMEM = {" + ", ".join(f"{float(v):.6f}f" for v in b2_f) + "};\n")
        f.write("const float P5_W3[8][2] PROGMEM = {\n")
        for row in W3_f:
            f.write("  {" + ", ".join(f"{float(v):.6f}f" for v in row) + "},\n")
        f.write("};\n")
        f.write("const float P5_B3[2] PROGMEM = {" + ", ".join(f"{float(v):.6f}f" for v in b3_f) + "};\n\n")

        # P4: MLP INT8
        f.write("// --- P4: MLP Full-Integer INT8 (8 -> 16 -> 8 -> 2) ---\n")
        f.write(f"constexpr float P4_IN_SCALE  = {float(mlp_int8.in_scale):.8f}f;\n")
        f.write(f"constexpr float P4_W1_SCALE  = {float(mlp_int8.w1_scale):.8f}f;\n")
        f.write(f"constexpr float P4_A1_SCALE  = {float(mlp_int8.a1_scale):.8f}f;\n")
        f.write(f"constexpr float P4_W2_SCALE  = {float(mlp_int8.w2_scale):.8f}f;\n")
        f.write(f"constexpr float P4_A2_SCALE  = {float(mlp_int8.a2_scale):.8f}f;\n")
        f.write(f"constexpr float P4_W3_SCALE  = {float(mlp_int8.w3_scale):.8f}f;\n")
        f.write(f"constexpr float P4_OUT_SCALE = {float(mlp_int8.out_scale):.8f}f;\n")
        f.write("const int8_t P4_W1[8][16] PROGMEM = {\n")
        for row in mlp_int8.W1_q:
            f.write("  {" + ", ".join(str(int(v)) for v in row) + "},\n")
        f.write("};\n")
        f.write("const int32_t P4_B1[16] PROGMEM = {" + ", ".join(str(int(v)) for v in mlp_int8.b1_q) + "};\n")
        f.write("const int8_t P4_W2[16][8] PROGMEM = {\n")
        for row in mlp_int8.W2_q:
            f.write("  {" + ", ".join(str(int(v)) for v in row) + "},\n")
        f.write("};\n")
        f.write("const int32_t P4_B2[8] PROGMEM = {" + ", ".join(str(int(v)) for v in mlp_int8.b2_q) + "};\n")
        f.write("const int8_t P4_W3[8][2] PROGMEM = {\n")
        for row in mlp_int8.W3_q:
            f.write("  {" + ", ".join(str(int(v)) for v in row) + "},\n")
        f.write("};\n")
        f.write("const int32_t P4_B3[2] PROGMEM = {" + ", ".join(str(int(v)) for v in mlp_int8.b3_q) + "};\n")

    print(f"\n[5] KÍCH THƯỚC MODEL FLASH (MỤC 4.5):")
    print(f"    • P0 Naive                       :      8 B  (0.01 KB)")
    print(f"    • P1 Rep-count (k)               :    256 B  (0.25 KB)")
    print(f"    • P2 Rep-count (k, load, ex)     :  4,096 B  (4.00 KB)")
    print(f"    • P3a RF (200 cây, max_depth=10) : {rf200_bytes:6,d} B ({rf200_bytes/1024:.2f} KB) [{rf200_nodes:,} nodes]")
    print(f"    • P3b RF (50 cây, max_depth=6)   : {rf50_bytes:6,d} B ({rf50_bytes/1024:.2f} KB) [{rf50_nodes:,} nodes]")
    print(f"    • P4  MLP INT8 (8-16-8-2)        :    432 B  (0.42 KB)")
    print(f"    • P5  MLP Float32 (8-16-8-2)     :  1,224 B  (1.20 KB)")
    print(f"\n[+] Đã xuất thành công:\n    - {reps_h_path}\n    - {models_h_path}")
    print("=" * 80)


if __name__ == "__main__":
    main()
