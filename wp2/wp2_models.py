"""
wp2_models.py — Kiến trúc dual-head cho WP2
============================================
Mọi model đều có cùng contract:

    forward(x: Tensor(B, W, F)) -> (fcf: Tensor(B,1), rir: Tensor(B,1))

với cả hai output nằm trên thang [0, 1] (RIR đã chia cho RIR_CEILING=10).
P1 tự lấy timestep cuối bên trong forward, nên toàn bộ pipeline dùng chung
một DataLoader duy nhất — không còn chuyện P1 và P2 chạy trên tập sample
khác nhau rồi đem paired test.

Ba nhóm model:
  P1_MLP       : point-wise, ~2k params, đây là model dự kiến nhúng (INT8)
  P2_CNNRNN    : windowed, đúng đặc tả 6.2 của thầy; rnn ∈ {gru, lstm, none}
  HybridDual   : nhánh point-wise cho FCF + nhánh windowed cho RIR
                 (kiến trúc đã chốt ở handoff v5, mục 4.3)

Các flag phục vụ ablation — đặt ở constructor, không hard-code:
  norm            : 'batch' | 'layer' | 'none'   (nghi vấn BN + batch nhỏ)
  rir_activation  : 'sigmoid' | 'softplus'       (spec thầy là softplus; sigmoid
                    hợp lý hơn vì target đã bị clip cứng ở 10 -> cần ablation
                    chứ không tự ý đổi)
  fcf_activation  : 'sigmoid' | 'linear'         (v5 cho thấy sigmoid quan trọng)
"""

import torch
import torch.nn as nn


# ══════════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════════
def _make_head(in_dim, activation):
    """Head 1 lớp Linear + activation ràng buộc miền giá trị."""
    if activation == "sigmoid":
        act = nn.Sigmoid()
    elif activation == "softplus":
        act = nn.Softplus()
    elif activation == "linear":
        act = nn.Identity()
    else:
        raise ValueError(f"activation không hợp lệ: {activation}")
    return nn.Sequential(nn.Linear(in_dim, 1), act)


def _make_norm1d(kind, channels):
    """Norm cho tensor (B, C, W) của Conv1d."""
    if kind == "batch":
        return nn.BatchNorm1d(channels)
    if kind == "layer":
        # GroupNorm(1, C) ≡ LayerNorm trên trục channel+time, không phụ thuộc batch
        return nn.GroupNorm(1, channels)
    if kind == "none":
        return nn.Identity()
    raise ValueError(f"norm không hợp lệ: {kind}")


def count_params(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# ══════════════════════════════════════════════════════════════════════════════
# P1 — Point-wise dual-head MLP
# ══════════════════════════════════════════════════════════════════════════════
class P1_MLP(nn.Module):
    """
    Dual-head MLP trên đúng 1 rep (timestep cuối của window).

    Input(F) -> Linear(F,h) -> ReLU -> Dropout -> Linear(h,h//2) -> ReLU
        ├─ FCF head
        └─ RIR head
    """

    def __init__(
        self,
        n_features,
        window=None,          # bỏ qua, giữ cho đồng nhất chữ ký constructor
        hidden=32,
        dropout=0.2,
        fcf_activation="sigmoid",
        rir_activation="sigmoid",
        **_ignored,
    ):
        super().__init__()
        mid = max(4, hidden // 2)
        self.trunk = nn.Sequential(
            nn.Linear(n_features, hidden),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden, mid),
            nn.ReLU(),
        )
        self.fcf_head = _make_head(mid, fcf_activation)
        self.rir_head = _make_head(mid, rir_activation)

    def forward(self, x):
        z = self.trunk(x[:, -1, :])       # chỉ rep hiện tại
        return self.fcf_head(z), self.rir_head(z)


# ══════════════════════════════════════════════════════════════════════════════
# P2 — Windowed 1D-CNN (+ GRU / LSTM / none)
# ══════════════════════════════════════════════════════════════════════════════
class P2_CNNRNN(nn.Module):
    """
    Đúng đặc tả 6.2 kế hoạch:
        (W, F) -> Conv1d(32,k=3)+Norm+ReLU -> Conv1d(32,k=3)+Norm+ReLU
               -> RNN(32) -> Dropout -> Dense(32)+ReLU -> 2 heads

    rnn='none' biến nó thành CNN thuần (global average pooling thay cho RNN).
    Đây là ablation quan trọng: nếu CNN thuần ngang GRU thì không cần phần
    hồi tiếp, model nhúng nhẹ đi đáng kể.
    """

    def __init__(
        self,
        n_features,
        window=5,
        conv_dim=32,
        rnn="gru",
        rnn_dim=32,
        dense_dim=32,
        dropout=0.3,
        norm="batch",
        kernel_size=3,
        fcf_activation="sigmoid",
        rir_activation="sigmoid",
        **_ignored,
    ):
        super().__init__()
        self.window = window
        self.rnn_kind = rnn
        pad = kernel_size // 2

        self.conv = nn.Sequential(
            nn.Conv1d(n_features, conv_dim, kernel_size, padding=pad),
            _make_norm1d(norm, conv_dim),
            nn.ReLU(),
            nn.Conv1d(conv_dim, conv_dim, kernel_size, padding=pad),
            _make_norm1d(norm, conv_dim),
            nn.ReLU(),
        )

        if rnn == "gru":
            self.rnn = nn.GRU(conv_dim, rnn_dim, batch_first=True)
            feat_dim = rnn_dim
        elif rnn == "lstm":
            self.rnn = nn.LSTM(conv_dim, rnn_dim, batch_first=True)
            feat_dim = rnn_dim
        elif rnn == "none":
            self.rnn = None
            feat_dim = conv_dim
        else:
            raise ValueError(f"rnn không hợp lệ: {rnn}")

        self.post = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(feat_dim, dense_dim),
            nn.ReLU(),
        )
        self.fcf_head = _make_head(dense_dim, fcf_activation)
        self.rir_head = _make_head(dense_dim, rir_activation)

    def _encode(self, x):
        h = self.conv(x.transpose(1, 2))        # (B, C, W)
        h = h.transpose(1, 2)                   # (B, W, C)
        if self.rnn is None:
            h = h.mean(dim=1)                   # global average pooling
        elif self.rnn_kind == "lstm":
            _, (hn, _) = self.rnn(h)
            h = hn[-1]
        else:
            _, hn = self.rnn(h)
            h = hn[-1]
        return self.post(h)

    def forward(self, x):
        z = self._encode(x)
        return self.fcf_head(z), self.rir_head(z)


# ══════════════════════════════════════════════════════════════════════════════
# Hybrid — kiến trúc đã chốt ở handoff v5
# ══════════════════════════════════════════════════════════════════════════════
class HybridDual(nn.Module):
    """
    Hai nhánh ĐỘC LẬP, không chia sẻ tham số:
      - FCF: point-wise MLP (v5 cho thấy window không giúp gì cho FCF)
      - RIR: windowed CNN+RNN (v5: window giúp RIR rõ rệt, p=0.0055)

    Lưu ý khi viết paper: đây thực chất là 2 model chạy song song, chi phí
    tham số bằng tổng 2 nhánh. Nếu mục tiêu là nhúng, phải báo cáo trung thực
    con số tham số/FLOPs của cả hai, đừng chỉ nêu nhánh nhẹ.
    """

    def __init__(
        self,
        n_features,
        window=5,
        hidden=32,
        conv_dim=32,
        rnn="gru",
        rnn_dim=32,
        dense_dim=32,
        dropout=0.3,
        norm="batch",
        fcf_activation="sigmoid",
        rir_activation="sigmoid",
        **_ignored,
    ):
        super().__init__()
        self.fcf_branch = P1_MLP(
            n_features,
            hidden=hidden,
            dropout=min(dropout, 0.2),
            fcf_activation=fcf_activation,
            rir_activation=fcf_activation,
        )
        self.rir_branch = P2_CNNRNN(
            n_features,
            window=window,
            conv_dim=conv_dim,
            rnn=rnn,
            rnn_dim=rnn_dim,
            dense_dim=dense_dim,
            dropout=dropout,
            norm=norm,
            fcf_activation=rir_activation,
            rir_activation=rir_activation,
        )

    def forward(self, x):
        fcf, _ = self.fcf_branch(x)
        _, rir = self.rir_branch(x)
        return fcf, rir


# ══════════════════════════════════════════════════════════════════════════════
# Naive baseline — chạy qua ĐÚNG pipeline để so sánh công bằng
# ══════════════════════════════════════════════════════════════════════════════
class NaiveMean(nn.Module):
    """
    Dự đoán hằng số (học được) cho cả 2 head, không nhìn input.
    Hội tụ về mean của train set. Bài học từ mục 3.3 handoff v5: mọi con số
    deep learning phải được đặt cạnh naive baseline chạy cùng giao thức,
    nếu không rất dễ báo cáo nhầm distribution-matching thành "học được tín hiệu".
    """

    def __init__(self, n_features, window=None, **_ignored):
        super().__init__()
        self.fcf_logit = nn.Parameter(torch.zeros(1))
        self.rir_logit = nn.Parameter(torch.zeros(1))

    def forward(self, x):
        b = x.shape[0]
        fcf = torch.sigmoid(self.fcf_logit).expand(b, 1)
        rir = torch.sigmoid(self.rir_logit).expand(b, 1)
        return fcf, rir


# ══════════════════════════════════════════════════════════════════════════════
# Registry
# ══════════════════════════════════════════════════════════════════════════════
MODEL_REGISTRY = {
    "naive": (NaiveMean, {}),
    "P1_MLP": (P1_MLP, {}),
    "P2_CNNGRU": (P2_CNNRNN, {"rnn": "gru"}),
    "P2_CNNLSTM": (P2_CNNRNN, {"rnn": "lstm"}),
    "P2_CNNonly": (P2_CNNRNN, {"rnn": "none"}),
    "Hybrid_GRU": (HybridDual, {"rnn": "gru"}),
}


def build_model(name, n_features, window, overrides=None):
    """Tạo model theo tên trong MODEL_REGISTRY, cho phép override hyperparameter."""
    if name not in MODEL_REGISTRY:
        raise KeyError(f"Model '{name}' chưa đăng ký. Có: {sorted(MODEL_REGISTRY)}")
    cls, preset = MODEL_REGISTRY[name]
    kwargs = dict(preset)
    kwargs.update(overrides or {})
    return cls(n_features=n_features, window=window, **kwargs)


if __name__ == "__main__":
    B, W, F = 8, 5, 12
    x = torch.randn(B, W, F)
    for name in MODEL_REGISTRY:
        m = build_model(name, n_features=F, window=W)
        fcf, rir = m(x)
        assert fcf.shape == (B, 1) and rir.shape == (B, 1), name
        print(
            f"  {name:12s} params={count_params(m):7,d}  "
            f"fcf∈[{fcf.min():.3f},{fcf.max():.3f}]  rir∈[{rir.min():.3f},{rir.max():.3f}]"
        )
