"""
wp2_engine.py — Vòng huấn luyện và LOSO cho WP2
================================================

SỬA LỖI NGHIÊM TRỌNG NHẤT CỦA BẢN CŨ
-------------------------------------
`dual_head_model.run_dual_head_loso` gọi:

    trainer.train(train_loader, val_loader=test_loader, ...)

tức là early stopping VÀ ReduceLROnPlateau đều đọc chính subject test.
Epoch được chọn là epoch tốt nhất TRÊN TEST — đây là model selection dùng
test set, mọi con số sinh ra từ đó không dùng được cho paper, và reviewer
sẽ bắt lỗi ngay. Handoff v5 mục 6.1 ghi là "early stopping theo train loss",
nhưng file thực tế còn nặng hơn thế.

Thay bằng nested split đúng chuẩn (kế hoạch mục 6.3: "tuning bằng nested CV
trên tập train, không bao giờ chạm tập test"):

    13 subject
      └─ outer fold: 1 subject test (không đụng tới cho đến khi kết thúc)
           └─ 12 subject còn lại
                ├─ inner train : 9 subject
                └─ inner val   : 3 subject  ← early stopping + scheduler ở đây

Chia inner theo SUBJECT chứ không theo rep: nếu chia ngẫu nhiên theo rep thì
val và train chứa cùng người, cùng trial, cùng window chồng lấn — val loss
sẽ lạc quan giả và early stopping mất tác dụng.

CÁC ĐIỂM SỬA KHÁC
------------------
- StandardScaler fit trên outer-train (12 subject), apply cho val/test.
  Bản cũ KHÔNG scale gì cả: MNF_mean ~ 80, RMS_mean ~ 1e-4, chênh 6 bậc độ
  lớn. Cây quyết định không quan tâm, nhưng MLP/CNN/GRU thì hỏng hẳn.
- Seed cố định theo (fold, seed) cho torch/numpy/DataLoader.
- Lưu checkpoint RIÊNG cho từng tiêu chí chọn epoch: `combined` (một model
  duy nhất, đây là con số phải báo cáo cho thiết bị nhúng), `fcf`, `rir`.
  Một checkpoint không thể tối ưu đồng thời cả hai head — bản cũ chọn theo
  loss tổng rồi báo cáo cả hai metric, đó là một nguồn "nhiễu kiến trúc" giả.
- Metric trả về ở ĐƠN VỊ GỐC: FCF theo %, RIR theo reps.
"""

import os
import random
import sys

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sklearn.preprocessing import StandardScaler

from wp2_data import RIR_CEILING, make_dataset
from wp2_losses import DualHeadLoss
from wp2_models import build_model, count_params


# ══════════════════════════════════════════════════════════════════════════════
# Reproducibility
# ══════════════════════════════════════════════════════════════════════════════
def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def get_device(device=None):
    if device is not None:
        return torch.device(device)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


# ══════════════════════════════════════════════════════════════════════════════
# Metrics (đơn vị gốc)
# ══════════════════════════════════════════════════════════════════════════════
def compute_metrics(y_fcf, p_fcf, y_rir, p_rir):
    """
    y_*, p_* : np.ndarray 1-D, thang [0,1] (RIR đã chia RIR_CEILING).
    Trả về dict ở đơn vị gốc: FCF %, RIR reps.
    """
    y_fcf = np.asarray(y_fcf).ravel()
    p_fcf = np.clip(np.asarray(p_fcf).ravel(), 0.0, 1.0)
    y_rir = np.asarray(y_rir).ravel() * RIR_CEILING
    p_rir = np.clip(np.asarray(p_rir).ravel(), 0.0, 1.0) * RIR_CEILING

    def _r2(y, p):
        ss_res = np.sum((y - p) ** 2)
        ss_tot = np.sum((y - y.mean()) ** 2)
        return 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")

    out = {
        "rmse_fcf": float(np.sqrt(np.mean((y_fcf - p_fcf) ** 2)) * 100),
        "mae_fcf": float(np.mean(np.abs(y_fcf - p_fcf)) * 100),
        "r2_fcf": float(_r2(y_fcf, p_fcf)),
        "rmse_rir": float(np.sqrt(np.mean((y_rir - p_rir) ** 2))),
        "mae_rir": float(np.mean(np.abs(y_rir - p_rir))),
    }

    # near-failure: con số thật cho RIR (86.9% rep nằm ở trần, xem handoff 3.1)
    nf = y_rir < RIR_CEILING
    if nf.sum() > 0:
        out["mae_rir_nf"] = float(np.mean(np.abs(y_rir[nf] - p_rir[nf])))
        out["rmse_rir_nf"] = float(np.sqrt(np.mean((y_rir[nf] - p_rir[nf]) ** 2)))
        out["bias_rir_nf"] = float(np.mean(y_rir[nf] - p_rir[nf]))
    else:
        out["mae_rir_nf"] = out["rmse_rir_nf"] = out["bias_rir_nf"] = float("nan")
    out["n_near_failure"] = int(nf.sum())
    return out


# ══════════════════════════════════════════════════════════════════════════════
# Inner split theo subject
# ══════════════════════════════════════════════════════════════════════════════
def inner_split_subjects(train_subjects, n_val=3, seed=42):
    """Chọn n_val subject làm validation, phần còn lại làm inner-train."""
    subs = sorted(train_subjects)
    if len(subs) <= n_val + 1:
        raise ValueError(
            f"Chỉ có {len(subs)} train subject, không đủ tách {n_val} cho validation."
        )
    rng = np.random.RandomState(seed)
    val = sorted(rng.choice(subs, size=n_val, replace=False).tolist())
    tr = [s for s in subs if s not in val]
    return tr, val


# ══════════════════════════════════════════════════════════════════════════════
# Train một fold
# ══════════════════════════════════════════════════════════════════════════════
@torch.no_grad()
def _predict(model, loader, device):
    model.eval()
    fcf, rir, y_f, y_r = [], [], [], []
    for xb, yf, yr in loader:
        pf, pr = model(xb.to(device))
        fcf.append(pf.cpu().numpy())
        rir.append(pr.cpu().numpy())
        y_f.append(yf.numpy())
        y_r.append(yr.numpy())
    return (
        np.concatenate(y_f).ravel(),
        np.concatenate(fcf).ravel(),
        np.concatenate(y_r).ravel(),
        np.concatenate(rir).ravel(),
    )


def train_one_fold(
    model_name,
    X,
    y_fcf,
    y_rir,
    meta,
    test_subject,
    window,
    model_overrides=None,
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
    device=None,
    verbose=False,
    return_predictions=False,
):
    """
    Huấn luyện 1 outer fold. Trả về dict {select_rule: metrics_dict}.

    select_rule ∈ {'combined', 'fcf', 'rir'} — ba cách chọn epoch, đánh giá
    trên cùng một test subject. 'combined' là con số dùng để báo cáo model
    triển khai thực tế; 'fcf'/'rir' để phân tích trần hiệu năng từng head.
    """
    device = get_device(device)
    set_seed(seed + int(test_subject) * 1000)

    subjects = meta["subject"].to_numpy()
    test_mask = subjects == test_subject
    outer_train_subs = sorted(set(subjects[~test_mask].tolist()))
    inner_tr_subs, inner_val_subs = inner_split_subjects(
        outer_train_subs, n_val=n_val_subjects, seed=seed
    )
    tr_mask = np.isin(subjects, inner_tr_subs)
    val_mask = np.isin(subjects, inner_val_subs)

    # ── Scaler: fit trên OUTER-train (12 subject), không bao giờ chạm test ──
    n_feat = X.shape[2]
    scaler = StandardScaler().fit(X[~test_mask].reshape(-1, n_feat))

    def _scaled(mask):
        flat = X[mask].reshape(-1, n_feat)
        return scaler.transform(flat).reshape(-1, window, n_feat).astype(np.float32)

    ds_tr = make_dataset(_scaled(tr_mask), y_fcf[tr_mask], y_rir[tr_mask])
    ds_val = make_dataset(_scaled(val_mask), y_fcf[val_mask], y_rir[val_mask])
    ds_te = make_dataset(_scaled(test_mask), y_fcf[test_mask], y_rir[test_mask])

    g = torch.Generator()
    g.manual_seed(seed + int(test_subject))
    dl_tr = DataLoader(
        ds_tr, batch_size=batch_size, shuffle=True, drop_last=len(ds_tr) > batch_size,
        generator=g,
    )
    dl_val = DataLoader(ds_val, batch_size=512, shuffle=False)
    dl_te = DataLoader(ds_te, batch_size=512, shuffle=False)

    # censored loss vô nghĩa nếu head RIR bị chặn trên đúng tại trần (sigmoid)
    model_overrides = dict(model_overrides or {})
    if censored:
        model_overrides.setdefault("rir_activation", "softplus")

    model = build_model(model_name, n_feat, window, model_overrides).to(device)
    criterion = DualHeadLoss(
        lambda_fcf=lambda_fcf,
        huber_beta=huber_beta,
        censored=censored,
        auto_balance=auto_balance,
    ).to(device)
    optim = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    sched = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optim, mode="min", factor=0.5, patience=max(3, patience // 3)
    )

    best = {
        "combined": (float("inf"), None),
        "fcf": (float("inf"), None),
        "rir": (float("inf"), None),
    }
    bad_epochs = 0
    history = []

    for epoch in range(epochs):
        model.train()
        tot = 0.0
        n_seen = 0
        for xb, yf, yr in dl_tr:
            xb, yf, yr = xb.to(device), yf.to(device), yr.to(device)
            optim.zero_grad(set_to_none=True)
            pf, pr = model(xb)
            loss, _, _ = criterion(pf, yf, pr, yr)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optim.step()
            tot += loss.item() * len(xb)
            n_seen += len(xb)
        train_loss = tot / max(n_seen, 1)

        # ── Validation: CHỈ trên inner-val subjects ──
        yf_v, pf_v, yr_v, pr_v = _predict(model, dl_val, device)
        vm = compute_metrics(yf_v, pf_v, yr_v, pr_v)
        # loss tổng hợp trên thang chuẩn hoá, để so sánh được giữa các epoch
        v_combined = lambda_fcf * (vm["rmse_fcf"] / 100.0) ** 2 + (
            1 - lambda_fcf
        ) * (vm["mae_rir_nf"] / RIR_CEILING)

        improved = False
        for key, val in [
            ("combined", v_combined),
            ("fcf", vm["rmse_fcf"]),
            ("rir", vm["mae_rir_nf"]),
        ]:
            if np.isfinite(val) and val < best[key][0]:
                best[key] = (
                    val,
                    {k: v.detach().cpu().clone() for k, v in model.state_dict().items()},
                )
                if key == "combined":
                    improved = True

        sched.step(v_combined)
        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss,
                "val_rmse_fcf": vm["rmse_fcf"],
                "val_mae_rir_nf": vm["mae_rir_nf"],
                "val_combined": v_combined,
            }
        )

        bad_epochs = 0 if improved else bad_epochs + 1
        if verbose and (epoch + 1) % 10 == 0:
            print(
                f"      ep{epoch + 1:3d} train={train_loss:.4f} "
                f"val_FCF={vm['rmse_fcf']:.2f}% val_RIRnf={vm['mae_rir_nf']:.2f} "
                f"(bad={bad_epochs})"
            )
        if bad_epochs >= patience:
            if verbose:
                print(f"      early stop @ epoch {epoch + 1}")
            break

    # ── Đánh giá trên test subject, một lần, với từng checkpoint ──
    results = {}
    for key, (score, state) in best.items():
        if state is None:
            continue
        model.load_state_dict(state)
        yf_t, pf_t, yr_t, pr_t = _predict(model, dl_te, device)
        m = compute_metrics(yf_t, pf_t, yr_t, pr_t)
        if return_predictions:
            m["_pred"] = {
                "y_fcf": yf_t,
                "p_fcf": np.clip(pf_t, 0.0, 1.0),
                "y_rir": yr_t * RIR_CEILING,
                "p_rir": np.clip(pr_t, 0.0, 1.0) * RIR_CEILING,
                "rep_idx": meta.loc[test_mask, "rep_idx"].to_numpy(),
            }
        m.update(
            {
                "test_subject": test_subject,
                "select": key,
                "model": model_name,
                "n_test": int(test_mask.sum()),
                "n_train": int(tr_mask.sum()),
                "n_val": int(val_mask.sum()),
                "val_subjects": ",".join(map(str, inner_val_subs)),
                "epochs_run": len(history),
                "n_params": count_params(model),
            }
        )
        results[key] = m

    return results, pd.DataFrame(history)


# ══════════════════════════════════════════════════════════════════════════════
# LOSO
# ══════════════════════════════════════════════════════════════════════════════
def run_loso_dual_head(
    model_name, X, y_fcf, y_rir, meta, window, verbose=True, **fold_kwargs
):
    """
    LOSO 13-fold. Trả về DataFrame dài, một dòng cho mỗi (test_subject, select).

    Muốn dùng lại compare_paired/stats_utils sẵn có thì lọc select='combined'
    rồi gọi to_paired(...) trong wp2_report.py.
    """
    fold_kwargs.pop("return_predictions", None)
    subjects = sorted(pd.unique(meta["subject"]))
    rows = []
    for i, subj in enumerate(subjects, 1):
        if verbose:
            print(f"  [{model_name}] fold {i}/{len(subjects)} — test subject {subj}", flush=True)
        res, _ = train_one_fold(
            model_name, X, y_fcf, y_rir, meta, subj, window, **fold_kwargs
        )
        for m in res.values():
            rows.append({k: v for k, v in m.items() if k != "_pred"})
        if verbose and "combined" in res:
            c = res["combined"]
            print(
                f"      -> FCF RMSE={c['rmse_fcf']:.2f}%  "
                f"RIR MAE(nf)={c['mae_rir_nf']:.2f} reps  "
                f"bias={c['bias_rir_nf']:+.2f}",
                flush=True,
            )
    return pd.DataFrame(rows)


def collect_loso_predictions(
    model_name, X, y_fcf, y_rir, meta, window, select="combined", verbose=True, **fold_kwargs
):
    """
    Chạy LOSO và gom dự đoán per-rep của toàn bộ 13 fold.

    Dùng cho Bland-Altman, scatter FCF pred-vs-true, và hình "sai số RIR theo
    bin FCF" (chứng minh N2 theo mục 13 kế hoạch).

    Returns
    -------
    pd.DataFrame: subject, rep_idx, y_fcf, p_fcf, y_rir, p_rir  (đơn vị gốc)
    """
    fold_kwargs.pop("return_predictions", None)
    subjects = sorted(pd.unique(meta["subject"]))
    frames = []
    for i, subj in enumerate(subjects, 1):
        if verbose:
            print(f"  [{model_name}] fold {i}/{len(subjects)} — subject {subj}", flush=True)
        res, _ = train_one_fold(
            model_name, X, y_fcf, y_rir, meta, subj, window,
            return_predictions=True, **fold_kwargs
        )
        if select not in res:
            continue
        p = res[select]["_pred"]
        frames.append(pd.DataFrame({"subject": subj, **p}))
    return pd.concat(frames, ignore_index=True)
