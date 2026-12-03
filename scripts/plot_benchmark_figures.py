#!/usr/bin/env python3
"""
scripts/plot_benchmark_figures.py
================================================================================
VẼ BIỂU ĐỒ KẾT QUẢ ĐO NHÚNG THỰC TẾ TRÊN ESP32-S3 CHO BÁO CÁO & SLIDE (WP6/N5/A8)
================================================================================
Sinh 3 hình chất lượng cao (300 DPI) trong thư mục evaluation/:
  1. evaluation/fig1_gpio_timing_waveform.png      (Dạng sóng GPIO 16, 17, 18 cho Oscilloscope/LA)
  2. evaluation/fig2_accuracy_vs_cost_pareto.png   (Độ chính xác RMSE FCF vs Chi phí Flash/Latency - Slide 41)
  3. evaluation/fig3_duty_cycle_battery.png        (Quét Duty Cycle vs Thời lượng Pin 500mAh & E2E p95)
"""

import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("evaluation", exist_ok=True)
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Segoe UI"]
plt.rcParams["axes.unicode_minus"] = False


def plot_gpio_waveform():
    """Hình 1: Giản đồ xung thực tế trên GPIO 18 (REP_END), GPIO 17 (FEAT), GPIO 16 (INFER)."""
    fig, axes = plt.subplots(3, 1, figsize=(10, 5.2), sharex=True)
    fig.suptitle(
        "On-Chip GPIO Timing Waveform on ESP32-S3 @ 240 MHz (Oscilloscope / Logic Analyzer Reference)",
        fontsize=12, fontweight="bold", y=0.97
    )

    t = np.linspace(-0.2, 2.6, 4000)
    t_feat_end = 1.9714
    t_infer_end = 1.9714 + 0.2621  # P3b + P4 + P5 total infer window (~0.262 ms)

    # Channel D2: GPIO 18 (PIN_MARKER_REP_END)
    y_rep = np.where((t >= 0.0) & (t <= t_infer_end), 3.3, 0.0)
    # Channel D1: GPIO 17 (PIN_MARKER_FEAT)
    y_feat = np.where((t >= 0.0) & (t <= t_feat_end), 3.3, 0.0)
    # Channel D0: GPIO 16 (PIN_MARKER_INFER)
    y_inf = np.where((t >= t_feat_end) & (t <= t_infer_end), 3.3, 0.0)

    channels = [
        (axes[0], y_rep,  "#d95f02", "CH1 / D2: GPIO 18\n(PIN_MARKER_REP_END)", f"Total Compute E2E = {t_infer_end:.3f} ms\n(p95 = 2.007 ms for P4 INT8)", 0.0, t_infer_end),
        (axes[1], y_feat, "#1b9e77", "CH2 / D1: GPIO 17\n(PIN_MARKER_FEAT)",    f"Causal 4x Biquad IIR + 1024-pt FFT\nMean = {t_feat_end:.4f} ± 0.0070 ms", 0.0, t_feat_end),
        (axes[2], y_inf,  "#7570b3", "CH3 / D0: GPIO 16\n(PIN_MARKER_INFER)",   "Model Inference Window\nP4 INT8 = 0.0241 ms | P5 FP32 = 0.0105 ms | P3b RF = 0.2380 ms", t_feat_end, t_infer_end),
    ]

    for ax, y, color, label, annot, t0, t1 in channels:
        ax.plot(t, y, color=color, linewidth=2.2)
        ax.fill_between(t, 0, y, color=color, alpha=0.18)
        ax.set_ylim(-0.4, 4.1)
        ax.set_yticks([0.0, 3.3])
        ax.set_yticklabels(["0.0 V", "3.3 V"], fontsize=9)
        ax.set_ylabel(label, fontsize=9, fontweight="bold")
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.axvline(t0, color="gray", linestyle=":", linewidth=1.0)
        ax.axvline(t1, color="gray", linestyle=":", linewidth=1.0)
        ax.text(
            min(max((t0 + t1) / 2.0, 0.45), 1.75), 1.65, annot,
            ha="center", va="center", fontsize=8.5,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=color, alpha=0.9)
        )

    axes[2].set_xlabel("Time from Rep-End Confirmation (ms)", fontsize=10, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = os.path.join("evaluation", "fig1_gpio_timing_waveform.png")
    plt.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


def plot_accuracy_vs_cost():
    """Hình 2: Đối chiếu Độ chính xác (RMSE FCF % + 95% CI) vs Chi phí Flash & Compute Latency (Bảng 5 / Slide 41)."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))
    fig.suptitle(
        "Accuracy vs. On-Device Deployment Cost on ESP32-S3 (WP6 / Novelty N5)",
        fontsize=12, fontweight="bold", y=0.98
    )

    models = [
        "P0 Naive",
        "P1 Rep (k)",
        "P2 Rep\n(k, load, ex)",
        "P3b sEMG+RF\n(50t, d=6)",
        "P3a sEMG+RF\n(200t, d=10)",
        "P4 sEMG+MLP\n(INT8)",
        "P5 sEMG+MLP\n(Float32)",
    ]
    rmse = [31.91, 16.42, 10.11, 15.91, 16.34, 17.90, 18.13]
    ci_low = [31.91 - 24.97, 16.42 - 12.72, 10.11 - 6.91, 15.91 - 11.67, 16.34 - 12.03, 17.90 - 12.99, 18.13 - 13.29]
    ci_high = [37.60 - 31.91, 19.41 - 16.42, 12.88 - 10.11, 19.59 - 15.91, 19.99 - 16.34, 21.97 - 17.90, 22.16 - 18.13]
    flash_kb = [0.01, 0.25, 4.00, 78.38, 1357.72, 0.42, 1.20]
    colors = ["#888888", "#2b83ba", "#1a9641", "#fdae61", "#d7191c", "#7b3294", "#a6dba0"]

    x = np.arange(len(models))
    bars = ax1.bar(x, rmse, yerr=[ci_low, ci_high], capsize=4, color=colors, edgecolor="black", alpha=0.88)
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, fontsize=8, rotation=20, ha="right")
    ax1.set_ylabel("Held-out RMSE FCF (%) [with 95% Bootstrap CI]", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Prediction Error (Lower is Better)", fontsize=10, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, v in zip(bars, rmse):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center", va="bottom", fontsize=8, fontweight="bold")

    bars2 = ax2.bar(x, flash_kb, color=colors, edgecolor="black", alpha=0.88)
    ax2.set_yscale("log")
    ax2.axhline(200.0, color="#d7191c", linestyle="--", linewidth=1.8, label="Flash Budget Limit (200 KB)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, fontsize=8, rotation=20, ha="right")
    ax2.set_ylabel("Model Flash Footprint (KB, Log Scale)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) On-Chip Flash Memory Footprint", fontsize=10, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(loc="upper left", fontsize=8.5)
    for bar, v in zip(bars2, flash_kb):
        ax2.text(bar.get_x() + bar.get_width() / 2, v * 1.18, f"{v:.2f} KB" if v < 10 else f"{v:.1f} KB", ha="center", va="bottom", fontsize=7.5, fontweight="bold")

    ax2.set_ylim(0.005, 4000)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    out_path = os.path.join("evaluation", "fig2_accuracy_vs_cost_pareto.png")
    plt.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


def plot_duty_cycle_battery():
    """Hình 3: Quét Duty Cycle vs Thời lượng Pin 500 mAh và Latency E2E p95."""
    fig, ax1 = plt.subplots(figsize=(8.2, 4.6))
    duties = ["100%\n(Continuous)", "75%\n(Active Set)", "50%\n(1:1 Work/Rest)", "35%\n(45s Work / 85s Rest)", "25%\n(30s Work / 90s Rest)"]
    hours = [13.98, 18.05, 25.47, 33.80, 43.23]
    e2e_p95 = [126.02, 127.52, 127.52, 128.02, 128.02]

    x = np.arange(len(duties))
    bars = ax1.bar(x - 0.15, hours, width=0.38, color="#2b83ba", edgecolor="black", label="Battery Life (500 mAh LiPo, 80% usable)")
    ax1.set_ylabel("Estimated Battery Life (Hours)", color="#2b83ba", fontsize=10, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(duties, fontsize=8.5)
    ax1.set_ylim(0, 52)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, h in zip(bars, hours):
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{h:.1f} h", ha="center", va="bottom", fontsize=8.5, color="#1b4f72", fontweight="bold")

    ax2 = ax1.twinx()
    ax2.plot(x + 0.15, e2e_p95, color="#d95f02", marker="o", linewidth=2.2, label="End-to-End Latency p95 (ms)")
    ax2.axhline(200.0, color="#d7191c", linestyle="--", linewidth=1.6, label="Real-time Constraint (< 200 ms)")
    ax2.set_ylabel("End-to-End Latency p95 (ms)", color="#d95f02", fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 230)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=8.5)
    plt.title("Duty Cycle Sweep: Battery Life vs. End-to-End Latency p95 (P4 INT8 @ 240 MHz)", fontsize=11, fontweight="bold")
    plt.tight_layout()
    out_path = os.path.join("evaluation", "fig3_duty_cycle_battery.png")
    plt.savefig(out_path, dpi=300)
    plt.close(fig)
    print(f"[OK] Saved {out_path}")


if __name__ == "__main__":
    plot_gpio_waveform()
    plot_accuracy_vs_cost()
    plot_duty_cycle_battery()
