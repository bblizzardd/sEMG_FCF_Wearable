"""
wp2_losses.py — Loss dual-head, có sửa 2 lỗi thang đo của bản cũ
=================================================================

LỖI 1 — hai thành phần loss lệch thang gần 10 lần
--------------------------------------------------
Bản cũ: L = λ·MSE(FCF ∈ [0,1]) + (1−λ)·Huber(RIR ∈ [0,10]).
Đo trên chính dữ liệu sau IQR filter:
    Var(FCF) = 0.083          -> MSE(FCF) của naive predictor ≈ 0.083
    E|RIR − mean| = 1.254     -> Huber(RIR) của naive predictor ≈ 0.75
=> nhánh RIR nặng hơn nhánh FCF khoảng 9×. Với λ=0.7 thì tỉ lệ đóng góp
thực tế vẫn là 0.058 : 0.226, tức RIR áp đảo 4×; phải tới λ≈0.9 hai nhánh
mới thực sự cân. Đây là lời giải thích định lượng cho hiện tượng "FCF RMSE
tăng khi λ tăng, ngược trực giác" ghi ở handoff v5 mục 4.2: trong gần như
toàn bộ khoảng quét λ, gradient của FCF bị nhấn chìm.

Cách sửa ở đây: đưa RIR về thang [0,1] (chia cho RIR_CEILING=10, làm ở
tầng data), nhờ đó λ mang đúng ý nghĩa "tỉ trọng giữa hai nhiệm vụ".
Tuỳ chọn `auto_balance` còn chuẩn hoá thêm theo phương sai target của
train set, để λ=0.5 nghĩa là thực sự cân bằng.

LỖI 2 — Huber với beta=1.0 trên thang reps không còn là Huber
--------------------------------------------------------------
Sai số RIR điển hình là 3–4 reps, luôn lớn hơn beta=1.0, nên SmoothL1
chạy hoàn toàn ở nhánh tuyến tính — tức là L1 thuần, mất hẳn tính chất
"bậc hai gần 0" mà thầy muốn. Trên thang [0,1], beta=0.1 tương đương
ngưỡng 1 rep, đúng tinh thần ban đầu.

BỔ SUNG — censored loss cho hiệu ứng trần
------------------------------------------
81.7% rep (subset uni-articular) có RIR_clipped = 10, tức là "ít nhất 10",
KHÔNG phải "đúng bằng 10". Ép model khớp chính xác 10 ở những điểm này là
sai về mặt thống kê và chính là nguồn gốc của bias −2.65 reps trong
Bland-Altman. `censored=True` chỉ phạt khi model dự đoán THẤP hơn trần,
còn dự đoán ≥ trần thì loss = 0 (đây là Tobit loss / censored regression).
Nên chạy như một ablation riêng, đừng bật mặc định rồi báo cáo lẫn lộn.

⚠️ RÀNG BUỘC: censored loss chỉ có tác dụng khi head RIR KHÔNG bị chặn trên.
Với rir_activation='sigmoid', output tối đa đúng bằng 1.0 = trần, nên không
bao giờ tồn tại trường hợp "dự đoán vượt trần" và censored trở thành no-op.
wp2_engine.train_one_fold tự động chuyển head RIR sang 'softplus' khi
censored=True; nếu gọi loss trực tiếp thì phải tự lo phần này.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


def _smooth_l1(err, beta):
    """SmoothL1 elementwise trên sai số đã tính sẵn."""
    abs_err = err.abs()
    return torch.where(
        abs_err < beta, 0.5 * abs_err.pow(2) / beta, abs_err - 0.5 * beta
    )


class DualHeadLoss(nn.Module):
    """
    L = w_fcf · MSE(FCF) + w_rir · Huber(RIR)

    Cả hai target đều ở thang [0, 1] (RIR đã chia RIR_CEILING).

    Parameters
    ----------
    lambda_fcf : float
        Tỉ trọng nhánh FCF, ∈ [0, 1]. w_rir = 1 − lambda_fcf.
    huber_beta : float
        Ngưỡng chuyển bậc-hai/tuyến tính, trên thang [0,1].
        0.1 ≡ 1 rep. Mặc định 0.1.
    censored : bool
        Nếu True, các mẫu có rir_true >= ceiling_value chỉ bị phạt khi
        dự đoán thấp hơn trần (one-sided).
    ceiling_value : float
        Giá trị trần trên thang đã chuẩn hoá (mặc định 1.0 = 10 reps).
    auto_balance : bool
        Nếu True, chia mỗi thành phần loss cho phương sai target của batch
        train (cập nhật bằng running mean), để λ phản ánh đúng tỉ trọng.
    """

    def __init__(
        self,
        lambda_fcf=0.5,
        huber_beta=0.1,
        censored=False,
        ceiling_value=1.0,
        auto_balance=False,
        eps=1e-6,
    ):
        super().__init__()
        if not 0.0 <= lambda_fcf <= 1.0:
            raise ValueError("lambda_fcf phải nằm trong [0, 1]")
        self.lambda_fcf = lambda_fcf
        self.huber_beta = huber_beta
        self.censored = censored
        self.ceiling_value = ceiling_value
        self.auto_balance = auto_balance
        self.eps = eps
        # running variance của target, chỉ dùng khi auto_balance=True
        self.register_buffer("var_fcf", torch.tensor(1.0))
        self.register_buffer("var_rir", torch.tensor(1.0))
        self.register_buffer("n_updates", torch.tensor(0.0))

    @torch.no_grad()
    def _update_scales(self, fcf_true, rir_true):
        m = 0.99 if self.n_updates > 0 else 0.0
        self.var_fcf.mul_(m).add_((1 - m) * fcf_true.var().clamp_min(self.eps))
        self.var_rir.mul_(m).add_((1 - m) * rir_true.var().clamp_min(self.eps))
        self.n_updates += 1

    def forward(self, fcf_pred, fcf_true, rir_pred, rir_true):
        loss_fcf = F.mse_loss(fcf_pred, fcf_true)

        err = rir_pred - rir_true
        if self.censored:
            at_ceiling = rir_true >= (self.ceiling_value - 1e-8)
            # ở trần: chỉ phạt phần dự đoán THẤP hơn trần
            err = torch.where(at_ceiling, torch.clamp(err, max=0.0), err)
        loss_rir = _smooth_l1(err, self.huber_beta).mean()

        if self.auto_balance:
            if self.training:
                self._update_scales(fcf_true, rir_true)
            loss_fcf = loss_fcf / (self.var_fcf + self.eps)
            loss_rir = loss_rir / (self.var_rir.sqrt() + self.eps)

        total = self.lambda_fcf * loss_fcf + (1.0 - self.lambda_fcf) * loss_rir
        return total, loss_fcf.detach(), loss_rir.detach()


if __name__ == "__main__":
    torch.manual_seed(0)
    crit = DualHeadLoss(lambda_fcf=0.5, censored=False)
    crit_c = DualHeadLoss(lambda_fcf=0.5, censored=True)

    fcf_t = torch.rand(256, 1)
    rir_t = torch.where(torch.rand(256, 1) < 0.82, torch.ones(256, 1), torch.rand(256, 1))
    fcf_p = torch.rand(256, 1)
    rir_p = torch.rand(256, 1)

    for name, c in [("standard", crit), ("censored", crit_c)]:
        tot, lf, lr = c(fcf_p, fcf_t, rir_p, rir_t)
        print(f"  {name:9s}: total={tot:.4f}  fcf={lf:.4f}  rir={lr:.4f}")

    # kiểm chứng: dự đoán VƯỢT trần (chỉ khả thi với head softplus) thì
    # censored loss bỏ qua, còn loss thường vẫn phạt
    over = torch.full((256, 1), 1.4)          # ~14 reps, vượt trần 10
    _, _, lr_s = crit(over, fcf_t, over, rir_t)
    _, _, lr_c = crit_c(over, fcf_t, over, rir_t)
    print(f"  pred=1.4 (vượt trần) -> rir_loss standard={lr_s:.4f}, censored={lr_c:.4f}")
    assert lr_c < lr_s, "censored phải nhẹ hơn standard khi model dự đoán vượt trần"
    print("  OK: censored bỏ qua phần dự đoán vượt trần đúng như thiết kế.")
