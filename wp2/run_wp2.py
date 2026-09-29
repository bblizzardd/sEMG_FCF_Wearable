"""
run_wp2.py — Entry point cho toàn bộ thí nghiệm WP2
===================================================

Ví dụ dùng:

    # 1. Kiểm tra pipeline chạy được (2 phút, 3 subject, 6 epoch)
    python run_wp2.py --smoke

    # 2. Thí nghiệm E1 — kiến trúc nào thắng (13 fold, đầy đủ thống kê)
    python run_wp2.py --exp arch

    # 3. Thí nghiệm E2 — quét window W ∈ {1,3,5,7} (ablation A7 của kế hoạch)
    python run_wp2.py --exp window

    # 4. Thí nghiệm E3 — quét lambda trên thang loss ĐÃ cân bằng
    python run_wp2.py --exp lambda

    # 5. Thí nghiệm E4 — censored loss cho hiệu ứng trần RIR
    python run_wp2.py --exp censored

    # chạy tay một cấu hình bất kỳ
    python run_wp2.py --models P1_MLP P2_CNNGRU --window 5 --lambda-fcf 0.5 --epochs 150

Mọi thí nghiệm chỉ đổi ĐÚNG MỘT biến so với cấu hình gốc (bài học mục 4.2
handoff v5: đổi 2 biến cùng lúc thì không kết luận được gì).
"""

import argparse
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wp2_data import build_windows, load_wp2_frame
from wp2_engine import run_loso_dual_head
from wp2_report import (
    HEADLINE,
    compare_models,
    export_excel,
    print_headline,
    rf_reference,
    stats_block,
    summarize,
)

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV = os.path.join(HERE, "..", "data", "processed", "per_cycle_features.csv")
DEFAULT_OUT = os.path.join(HERE, "..", "data", "results", "wp2")

# Cấu hình gốc — mọi ablation đều lệch đúng 1 biến so với đây
BASE = dict(
    feature_set="F1_ZSCORE",
    muscle_subset="uni",
    window=5,
    lambda_fcf=0.5,
    huber_beta=0.1,
    censored=False,
    auto_balance=False,
    lr=1e-3,
    weight_decay=0.0,
    batch_size=64,
    epochs=150,
    patience=20,
    n_val_subjects=3,
    seed=42,
)


def run_config(X, y_fcf, y_rir, meta, models, window, verbose=True, tag="", **fold_kwargs):
    """Chạy LOSO cho một danh sách model với cùng cấu hình."""
    frames = []
    for name in models:
        t0 = time.time()
        res = run_loso_dual_head(
            name, X, y_fcf, y_rir, meta, window, verbose=verbose, **fold_kwargs
        )
        res["tag"] = tag
        frames.append(res)
        print(f"  [{name}] xong sau {time.time() - t0:.0f}s")
    return pd.concat(frames, ignore_index=True)


# ══════════════════════════════════════════════════════════════════════════════
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=DEFAULT_CSV)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--exp", choices=["arch", "window", "lambda", "censored"], default=None)
    ap.add_argument("--models", nargs="+", default=["naive", "P1_MLP", "P2_CNNGRU"])
    ap.add_argument("--feature-set", default=BASE["feature_set"])
    ap.add_argument("--muscle-subset", default=BASE["muscle_subset"])
    ap.add_argument("--window", type=int, default=BASE["window"])
    ap.add_argument("--lambda-fcf", type=float, default=BASE["lambda_fcf"])
    ap.add_argument("--epochs", type=int, default=BASE["epochs"])
    ap.add_argument("--patience", type=int, default=BASE["patience"])
    ap.add_argument("--batch-size", type=int, default=BASE["batch_size"])
    ap.add_argument("--lr", type=float, default=BASE["lr"])
    ap.add_argument("--seed", type=int, default=BASE["seed"])
    ap.add_argument("--censored", action="store_true")
    ap.add_argument("--auto-balance", action="store_true")
    ap.add_argument("--norm", default="batch", choices=["batch", "layer", "none"])
    ap.add_argument("--device", default=None)
    ap.add_argument("--with-rf", action="store_true", help="chạy thêm baseline RF cùng điều kiện")
    ap.add_argument("--smoke", action="store_true", help="chạy nhanh để kiểm tra pipeline")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    verbose = not args.quiet

    print("=" * 68)
    print("WP2 — Dual-head deep learning trên Zenodo 14182446")
    print("=" * 68)

    df, feat_cols = load_wp2_frame(
        args.csv, muscle_subset=args.muscle_subset, feature_set=args.feature_set
    )
    print(
        f"  Data: {len(df)} reps | {df['subject'].nunique()} subjects | "
        f"{df['muscle'].nunique()} muscles | {len(feat_cols)} features ({args.feature_set})"
    )

    if args.smoke:
        keep = sorted(df["subject"].unique())[:5]
        df = df[df["subject"].isin(keep)].copy()
        args.epochs, args.patience = 6, 6
        args.models = ["naive", "P1_MLP", "P2_CNNGRU"]
        print(f"  [SMOKE] rút gọn còn {len(df)} reps, subjects={keep}, epochs=6")

    fold_kwargs = dict(
        model_overrides={"norm": args.norm},
        lambda_fcf=args.lambda_fcf,
        huber_beta=BASE["huber_beta"],
        censored=args.censored,
        auto_balance=args.auto_balance,
        lr=args.lr,
        batch_size=args.batch_size,
        epochs=args.epochs,
        patience=args.patience,
        n_val_subjects=2 if args.smoke else BASE["n_val_subjects"],
        seed=args.seed,
        device=args.device,
    )

    sheets = {}
    all_res = []

    # ── Định nghĩa các thí nghiệm ───────────────────────────────────────────
    if args.exp == "arch":
        configs = [
            ("arch", dict(models=["naive", "P1_MLP", "P2_CNNonly", "P2_CNNLSTM",
                                  "P2_CNNGRU", "Hybrid_GRU"], window=args.window))
        ]
    elif args.exp == "window":
        configs = [
            (f"W{w}", dict(models=["P2_CNNGRU"], window=w)) for w in (1, 3, 5, 7)
        ]
    elif args.exp == "lambda":
        configs = [
            (f"lam{l}", dict(models=["P2_CNNGRU"], window=args.window, lambda_fcf=l))
            for l in (0.1, 0.3, 0.5, 0.7, 0.9)
        ]
    elif args.exp == "censored":
        configs = [
            ("standard", dict(models=["P2_CNNGRU"], window=args.window, censored=False)),
            ("censored", dict(models=["P2_CNNGRU"], window=args.window, censored=True)),
        ]
    else:
        configs = [("manual", dict(models=args.models, window=args.window))]

    # ── Chạy ────────────────────────────────────────────────────────────────
    for tag, cfg in configs:
        models = cfg.pop("models")
        window = cfg.pop("window")
        kw = dict(fold_kwargs)
        kw.update(cfg)
        print(f"\n── Cấu hình '{tag}': window={window}, models={models} " + "─" * 12)
        X, y_fcf, y_rir, meta = build_windows(df, feat_cols, window=window)
        res = run_config(
            X, y_fcf, y_rir, meta, models, window, verbose=verbose, tag=tag, **kw
        )
        # khi quét 1 biến, đặt tên "model" theo tag để bảng so sánh đọc được
        if args.exp in ("window", "lambda", "censored"):
            res["model"] = tag
        all_res.append(res)

    res_df = pd.concat(all_res, ignore_index=True)
    raw_path = os.path.join(args.out, f"wp2_{args.exp or 'manual'}_folds.csv")
    res_df.to_csv(raw_path, index=False)
    print(f"\n  Per-fold -> {raw_path}")
    sheets["per_fold"] = res_df

    # ── Tổng hợp + thống kê ─────────────────────────────────────────────────
    print_headline(res_df, select="combined")
    sheets["summary_combined"] = summarize(res_df, "combined")
    sheets["summary_per_head"] = pd.concat(
        [summarize(res_df, "fcf").assign(select="fcf"),
         summarize(res_df, "rir").assign(select="rir")],
        ignore_index=True,
    )

    n_models = res_df["model"].nunique()
    if n_models >= 2 and not args.smoke:
        for head, metric in HEADLINE.items():
            ci, fn = stats_block(res_df, metric, select="combined")
            sheets[f"ci_{head}"] = ci
            if fn is not None and fn.get("posthoc_df") is not None:
                sheets[f"nemenyi_{head}"] = fn["posthoc_df"].reset_index()
            cmp_df = compare_models(res_df, metric, select="combined")
            sheets[f"paired_{head}"] = cmp_df

    # ── Baseline RF cùng điều kiện ──────────────────────────────────────────
    if args.with_rf:
        print("\n  Baseline RF (cùng df, cùng feature set, cùng LOSO):")
        rf_res = rf_reference(df, feat_cols, target="FCF")
        print(f"    RF FCF RMSE = {rf_res['rmse'].mean():.2f}% ± {rf_res['rmse'].std():.2f}")
        sheets["rf_reference_fcf"] = rf_res

    export_excel(os.path.join(args.out, f"wp2_{args.exp or 'manual'}_report.xlsx"), sheets)
    print("\nHOÀN TẤT.")


if __name__ == "__main__":
    main()
