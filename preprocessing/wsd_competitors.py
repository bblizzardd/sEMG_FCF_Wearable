# -*- coding: utf-8 -*-
"""
T4 — ĐỐI THỦ KHAI TRƯỚC (WSD4FEDSRM)
=====================================
Mọi đối thủ ở đây phải tính được **tại thời điểm suy luận** trên thiết bị, và
phải học **chỉ từ tập train của fold**. [T0 §2.4, §2.3 mục "Mẫu số chính"]

NGUYÊN TẮC CHỐNG RÒ RỈ — cưỡng chế bằng CẤU TRÚC, không bằng kỷ luật
--------------------------------------------------------------------
`fit()` nhận cả bảng train (nhãn được biết đầy đủ ở train).
`predict()` **chỉ** nhận các cột trong `ALLOWED_AT_INFERENCE`. Cột `N_total`,
`FCF`, `RIR`, `RIR_clipped` **không** nằm trong danh sách đó, nên không đối thủ
nào chạm được vào chúng ở phía test — kể cả khi viết sai.

Đây là điểm chết người của `count_extrap`: nó ngoại suy `N_total` theo tải, nên
nếu vô tình đọc `N_total` của chính trial test thì nó thành đối thủ mạnh nhất
**và** là đối thủ rò rỉ — làm hỏng luôn W2, vì W2 hỏi đúng câu "sEMG có hơn một
bộ đếm biết tải không".

`time_since_anchor_s` **không** nằm trong danh sách được phép, theo T0 §2.7:
nó chỉ vào nhánh chẩn đoán, và nếu vào mô hình thì bắt buộc chạy kèm
`count_time_session`.

QUYẾT ĐỊNH MỚI (đánh số tiếp D8 của note N1-A)
----------------------------------------------
**D9 — `count_time` rời rạc hoá theo chu kỳ nhịp 3.0 s.** Khoá:
`time_bin = floor(rep_start_s / 3.0)`. Lý do: nhịp bị metronome khoá ở 3.0 s
[T0 §2.1] nên đây là độ phân giải tự nhiên của "giây đã trôi"; mọi độ rộng bin
khác đều là một bậc tự do phải khai. Hệ quả **đã dự đoán ở T0 §5 mục 3**:
`count_time ≈ count_k`, và sự gần bằng nhau đó **không phải phát hiện**.

**D10 — cắt biên theo ĐỊNH NGHĨA của nhãn, chỉ cho `count_extrap`.**
`FCF ∈ (0, 1]`, `RIR ≥ 0`. Dự đoán của `count_extrap` được cắt về đúng miền đó:
`FCF̂ = clip(k/N̂, 0, 1)`, `RIR̂ = max(N̂ − k, 0)`, `RIR_clipped̂ = min(RIR̂, 10)`.
Cắt biên dùng **miền giá trị của nhãn**, không dùng dữ liệu test, nên không rò
rỉ. Các đối thủ dạng bảng không cần cắt vì trung bình của các giá trị hợp lệ
luôn hợp lệ.

**D11 — `count_extrap` là bộ dự đoán CẤU TRÚC, không phải bảng tra.** Nó ước
lượng `N̂` rồi suy ra nhãn, thay vì lấy trung bình nhãn trong một ô. Dạng ngoại
suy: hồi quy tuyến tính `ln(N_total)` theo `load_pct`, **trong từng động tác**,
khớp trên các **trial** của train (một trial một điểm, không phải một hàng một
điểm — nếu tính theo hàng thì trial dài tự động có trọng số lớn hơn). Dùng
`ln` vì `N_total` dương và giảm theo tải theo dạng nhân (§9.1: 35.5 → 24.5 →
20.0 ở IR). Dự phòng khi train của một động tác có < 2 mức tải: dùng trung vị
`N_total` của động tác đó; nếu thiếu cả động tác: trung vị toàn train.

**`count_time_drift` KHÔNG được cài ở đây.** T2b giữ INCONCLUSIVE theo thiết kế
[T0 §8.3], nên đối thủ này chưa tồn tại. Gọi tới nó sẽ raise, để không ai lặng
lẽ thêm vào bảng.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PIPELINE = "wsd_v3_competitors / T0-2026-09-18 + channel_qc"

# Cột thiết bị BIẾT tại thời điểm suy luận. Danh sách này là hàng rào chống rò rỉ.
ALLOWED_AT_INFERENCE = ["subject", "task_code", "muscle", "rep_idx",
                        "rep_start_s", "load_pct", "load_N", "movement",
                        "group", "task_position"]

# Cột KHÔNG BAO GIỜ được đi vào predict().
FORBIDDEN_AT_INFERENCE = ["N_total", "FCF", "RIR", "RIR_clipped",
                          "time_since_anchor_s"]

LABELS = ("FCF", "RIR", "RIR_clipped")
CADENCE_S = 3.0          # D9, khoá ở T0 §2.1
RIR_CLIP = 10            # định nghĩa nhãn


def inference_view(df):
    """Thu hẹp bảng test về đúng các cột thiết bị biết được. Dùng ở MỌI chỗ."""
    missing = [c for c in ALLOWED_AT_INFERENCE if c not in df.columns]
    assert not missing, f"thiếu cột được phép: {missing}"
    return df[ALLOWED_AT_INFERENCE].copy()


class _Base:
    name = "?"

    def fit(self, train, label):
        raise NotImplementedError

    def predict(self, X):
        raise NotImplementedError

    def fit_predict(self, train, test, label):
        """Đường duy nhất nên dùng: tự thu hẹp test, nên không thể rò rỉ."""
        assert label in LABELS, label
        self.fit(train, label)
        return self.predict(inference_view(test))


class Naive(_Base):
    """Đoán bằng trung bình nhãn của train. Mẫu số chính [T0 §2.3]."""
    name = "naive"

    def fit(self, train, label):
        self.mu_ = float(train[label].mean())
        self.n_train_ = len(train)
        return self

    def predict(self, X):
        self.fallback_frac_ = 0.0
        return np.full(len(X), self.mu_, dtype=float)


class TableCounter(_Base):
    """Bảng tra: trung bình nhãn của train trong ô. Ô trống -> lùi về naive.

    `fallback_frac_` là tỉ lệ hàng test phải lùi về naive — BẮT BUỘC in cạnh
    mọi con số của đối thủ này [T0 §9.2].
    """

    def __init__(self, keys, name):
        self.keys = list(keys)
        self.name = name

    @staticmethod
    def _derive(df):
        out = df.copy()
        if "rep_start_s" in out.columns:
            out["time_bin"] = np.floor(out["rep_start_s"] / CADENCE_S).astype(int)
        return out

    def fit(self, train, label):
        tr = self._derive(train)
        self.mu_ = float(tr[label].mean())
        self.table_ = tr.groupby(self.keys)[label].mean()
        self.n_cells_ = len(self.table_)
        return self

    def predict(self, X):
        Xd = self._derive(X)
        if len(self.keys) == 1:
            idx = pd.Index(Xd[self.keys[0]])
        else:
            idx = pd.MultiIndex.from_frame(Xd[self.keys])
        v = self.table_.reindex(idx).to_numpy(dtype=float)
        miss = ~np.isfinite(v)
        self.fallback_frac_ = float(miss.mean())
        return np.where(miss, self.mu_, v)


class CountExtrap(_Base):
    """D11 — ngoại suy N_total theo tải, HỌC CHỈ TỪ TRAIN.

    Đây là đối thủ dễ rò rỉ nhất: nếu `N̂` lấy từ chính trial test thì nó biết
    đáp án, vì `FCF = rep_idx / N_total`. Hàng rào: `predict()` chỉ thấy các cột
    trong ALLOWED_AT_INFERENCE, mà `N_total` không có trong đó.
    """
    name = "count_extrap"

    def fit(self, train, label):
        self.label_ = label
        self.mu_ = float(train[label].mean())
        # một TRIAL một điểm, không phải một hàng một điểm (D11)
        tr = train.drop_duplicates(subset=["subject", "task_code"])
        assert (tr["N_total"] > 0).all(), "N_total phải dương để lấy ln"
        self.coef_, self.med_ = {}, {}
        for mv, g in tr.groupby("movement"):
            self.med_[mv] = float(g["N_total"].median())
            if g["load_pct"].nunique() >= 2:
                b, a = np.polyfit(g["load_pct"].to_numpy(float),
                                  np.log(g["N_total"].to_numpy(float)), 1)
                self.coef_[mv] = (float(a), float(b))
        self.global_med_ = float(tr["N_total"].median())
        self.n_train_trials_ = len(tr)
        return self

    def _n_hat(self, X):
        n = np.empty(len(X), dtype=float)
        fb = np.zeros(len(X), dtype=bool)
        mv = X["movement"].to_numpy()
        ld = X["load_pct"].to_numpy(dtype=float)
        for i in range(len(X)):
            if mv[i] in self.coef_:
                a, b = self.coef_[mv[i]]
                n[i] = np.exp(a + b * ld[i])
            elif mv[i] in self.med_:
                n[i], fb[i] = self.med_[mv[i]], True
            else:
                n[i], fb[i] = self.global_med_, True
        self.fallback_frac_ = float(fb.mean())
        return np.maximum(n, 1.0)

    def predict(self, X):
        n_hat = self._n_hat(X)
        k = X["rep_idx"].to_numpy(dtype=float)
        if self.label_ == "FCF":                      # D10
            return np.clip(k / n_hat, 0.0, 1.0)
        rir = np.maximum(n_hat - k, 0.0)
        if self.label_ == "RIR":
            return rir
        return np.minimum(rir, RIR_CLIP)


def count_time_drift(*_a, **_kw):
    raise NotImplementedError(
        "count_time_drift chưa tồn tại: T2b giữ INCONCLUSIVE theo thiết kế "
        "[T0 §8.3]. Chỉ được cài sau khi T2b qua cả hai cổng, và khi đó phải "
        "báo Bình ngay vì golden vectors đổi [T0 §6.4].")


def build_competitors():
    """Đúng danh sách đã khai ở T0 §2.4, không thêm không bớt."""
    return [
        Naive(),
        TableCounter(["rep_idx"], "count_k"),
        TableCounter(["time_bin"], "count_time"),                       # D9
        TableCounter(["rep_idx", "load_pct"], "count_k_load"),
        TableCounter(["rep_idx", "load_pct", "movement"], "count_k_load_mv"),
        CountExtrap(),
    ]


def loso_folds(df):
    """34 fold LOSO. Sinh (subject_test, train_df, test_df)."""
    subs = sorted(df["subject"].unique())
    assert len(subs) == 34, f"{len(subs)} subject, kỳ vọng 34"
    for s in subs:
        te = df[df["subject"] == s]
        tr = df[df["subject"] != s]
        assert not set(tr["subject"]) & {s}, "fold không tách sạch"
        assert len(tr) + len(te) == len(df)
        yield s, tr, te


# ---------------------------------------------------------------- self-test --
def selftest(verbose=True):
    """Ba phép thử. Phải chạy TRƯỚC khi dùng module, giống selftest_mnf ở T3."""
    rng = np.random.default_rng(42)

    # (1) count_extrap khôi phục đúng quy luật khi quy luật là thật
    # N chọn sao cho ln(N) TUYẾN TÍNH ĐÚNG theo load (hệ số 1/2 mỗi 10% tải),
    # để phép thử đo đúng thuật toán chứ không đo sai số làm tròn.
    N_TRUE = {("IR", 35): 40, ("IR", 45): 20, ("IR", 55): 10,
              ("ER", 35): 24, ("ER", 45): 12, ("ER", 55): 6}
    rows = []
    for s in range(1, 21):
        for mv in ("IR", "ER"):
            for load in (35, 45, 55):
                N = N_TRUE[(mv, load)]
                for k in range(1, N + 1):
                    rows.append(dict(subject=s, task_code=f"t{load}{mv}", muscle="m",
                                     rep_idx=k, rep_start_s=(k - 1) * CADENCE_S,
                                     load_pct=load, load_N=load * 0.7, movement=mv,
                                     group=1, task_position=1, N_total=N,
                                     FCF=k / N, RIR=N - k,
                                     RIR_clipped=min(N - k, RIR_CLIP)))
    d = pd.DataFrame(rows)
    tr = d[d.subject <= 15]
    te = d[d.subject > 15]
    p = CountExtrap().fit_predict(tr, te, "FCF")
    err = np.abs(p - te["FCF"].to_numpy())
    assert err.max() < 1e-9, f"count_extrap sai trên dữ liệu đúng quy luật: {err.max():.3g}"

    # (2) BẤT BIẾN TRƯỚC NHÃN TEST — bằng chứng không rò rỉ
    te_shuf = te.copy()
    for lab in LABELS:
        te_shuf[lab] = rng.permutation(te_shuf[lab].to_numpy())
    te_shuf["N_total"] = rng.permutation(te_shuf["N_total"].to_numpy())
    for c in build_competitors():
        a = c.fit_predict(tr, te, "FCF")
        b = c.fit_predict(tr, te_shuf, "FCF")
        assert np.array_equal(a, b), f"{c.name}: dự đoán đổi khi xáo nhãn test -> RÒ RỈ"

    # (3) cột cấm không lọt được vào predict()
    view = inference_view(te)
    leaked = [c for c in FORBIDDEN_AT_INFERENCE if c in view.columns]
    assert not leaked, f"cột cấm lọt vào predict(): {leaked}"

    if verbose:
        print("selftest đối thủ: ĐẠT")
        print(f"  (1) count_extrap khôi phục N đúng quy luật, sai số tối đa {err.max():.2e}")
        print(f"  (2) {len(build_competitors())} đối thủ bất biến khi xáo nhãn + N_total của test")
        print(f"  (3) predict() chỉ thấy {len(ALLOWED_AT_INFERENCE)} cột, "
              f"{len(FORBIDDEN_AT_INFERENCE)} cột cấm bị chặn")
    return True


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    selftest()
