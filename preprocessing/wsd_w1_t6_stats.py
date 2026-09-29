# -*- coding: utf-8 -*-
"""
T6 (phần thống kê) — chấm họ H-COUNT-W từ file per-fold đã ghi.
Tách khỏi `wsd_w1_t6.py` vì phần huấn luyện mất ~80 phút và đã hoàn tất; bảng
per-fold `data/results/wsd_w1_t6_folds.csv` là artifact đóng băng, script này
chỉ ĐỌC.

Họ H-COUNT-W, m = 3, Holm step-down trong họ [T0 §3]:
  C1 = RMSE(count_k_load) − RMSE(G-sel)       expected_sign = −1  (K1)
  C2 = RMSE(count_k)      − RMSE(count_time)  khoảng tương đương ±0.5pp
  C3 = RMSE(G-sel_ctrl)   − RMSE(G-sel)       expected_sign = +1
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from stats_utils import holm_bonferroni                            # noqa: E402
from verdict import verdict, EXPECT_POSITIVE, EXPECT_NEGATIVE      # noqa: E402

SRC = "data/results/wsd_w1_t6_folds.csv"
SEED, N_BOOT, EQUIV_PP = 42, 10_000, 0.5


def boot_diff(a, b, n_boot=N_BOOT, seed=SEED):
    d = np.asarray(a, float) - np.asarray(b, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    m = d[idx].mean(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    p = 2 * min((m <= 0).mean(), (m >= 0).mean())
    return float(d.mean()), float(lo), float(hi), float(min(max(p, 1 / n_boot), 1.0))


def main():
    r = pd.read_csv(SRC, float_precision="round_trip")
    piv = r.pivot_table(index="subject_test", columns="config", values="rmse")
    assert len(piv) == 34, f"{len(piv)} fold, kỳ vọng 34"
    n_test = r.groupby("subject_test").n_test.nunique()
    assert (n_test == 1).all(), "số hàng test khác nhau trong cùng fold -> vi phạm §7.1"
    print(f"=== T6 — HỌ H-COUNT-W ===   34 fold | {int(r.n_test.sum()/r.config.nunique())} hàng chấm"
          f" | boot {N_BOOT} cluster theo subject | seed {SEED}")

    specs = [("C1", "RMSE(count_k_load) − RMSE(G-sel)", "count_k_load", "G-sel",
              EXPECT_NEGATIVE, "bộ đếm biết tải thắng sEMG (K1)"),
             ("C2", "RMSE(count_k) − RMSE(count_time)", "count_k", "count_time",
              None, "bộ đếm và đồng hồ là cùng một biến"),
             ("C3", "RMSE(G-sel_ctrl) − RMSE(G-sel)", "G-sel_shuf", "G-sel",
              EXPECT_POSITIVE, "mô hình học tín hiệu thật, không rò rỉ vị trí")]

    stats = {}
    for tag, claim, a, b, sign, desc in specs:
        stats[tag] = boot_diff(piv[a].to_numpy(), piv[b].to_numpy()) + (claim, sign, desc)

    adj = holm_bonferroni({t: stats[t][3] for t in stats}, alpha=0.05)
    adj = adj.set_index("comparison")
    print(f"\n{adj.to_string()}\n")

    for tag in ("C1", "C2", "C3"):
        delta, lo, hi, p, claim, sign, desc = stats[tag]
        pa = float(adj.loc[tag, "p_adjusted"])
        print(f"  {tag} = {claim}")
        print(f"     delta {100*delta:+.2f}pp  CI95 [{100*lo:+.2f}, {100*hi:+.2f}]pp"
              f"  p {p:.4g} -> Holm {pa:.4g}")
        if sign is None:
            inside = max(abs(100*lo), abs(100*hi)) < EQUIV_PP
            print(f"     khoảng tương đương ±{EQUIV_PP}pp (cả CI phải nằm trong) -> "
                  f"{'TRONG' if inside else 'NGOÀI'} khoảng")
            if not inside:
                fk = 100 * r[r.config == "count_k"].fallback_frac
                ft = 100 * r[r.config == "count_time"].fallback_frac
                print(f"     fallback count_k tv {fk.median():.2f}% max {fk.max():.2f}%"
                      f" | count_time tv {ft.median():.2f}% max {ft.max():.2f}%")
                print("     PHÁT BIỂU BẮT BUỘC [§9.8(1)]: chưa loại trừ được chênh lệch")
                print("     độ phủ ô tra. KHÔNG được nói 'đã loại trừ', KHÔNG được nói")
                print("     'đồng hồ khác bộ đếm'.")
        else:
            v = verdict(pa, delta, sign, alpha=0.05, claim=f"{tag}: {desc}")
            print(f"     expected_sign {sign:+d} -> **{v.state}**")

    dn, ln_, hn, pn = boot_diff(piv["naive"].to_numpy(), piv["G-sel"].to_numpy())
    print(f"\n  [ngoài họ, bắt buộc có mặt] RMSE(naive) − RMSE(G-sel) = {100*dn:+.2f}pp"
          f"  CI95 [{100*ln_:+.2f}, {100*hn:+.2f}]pp  p {pn:.4g}")
    best = min(("F0", "N1-A", "N1-B", "N1-B-z", "G-sel"), key=lambda c: piv[c].mean())
    wcnt = max(("count_k", "count_time", "count_k_load", "count_k_load_mv",
                "count_extrap"), key=lambda c: piv[c].mean())
    db, lb, hb, pb = boot_diff(piv[wcnt].to_numpy(), piv[best].to_numpy())
    print(f"  [hậu nghiệm, chiều BẤT LỢI cho giả thuyết của nhóm] sEMG TỐT NHẤT"
          f" ({best} {100*piv[best].mean():.2f}%) so với bộ đếm YẾU NHẤT"
          f" ({wcnt} {100*piv[wcnt].mean():.2f}%) = {100*db:+.2f}pp"
          f"  CI95 [{100*lb:+.2f}, {100*hb:+.2f}]pp  p {pb:.4g}")

    print("\n=== §9.8(3) — SO VỚI BỘ ĐẾM MẠNH NHẤT (so sánh thứ cấp, khai rõ) ===")
    d, lo, hi, p = boot_diff(piv["count_k_load_mv"].to_numpy(), piv["G-sel"].to_numpy())
    print(f"  RMSE(count_k_load_mv) − RMSE(G-sel) = {100*d:+.2f}pp"
          f"  CI95 [{100*lo:+.2f}, {100*hi:+.2f}]pp  p {p:.4g}")
    if d < 0 and hi < 0:
        print("  => G-sel THUA bộ đếm mạnh nhất, CI không chứa 0.")
        print("     Theo §9.8(3), phát biểu đã khai TRƯỚC khi biết kết quả: ở tác vụ này")
        print("     thiết bị sEMG KHÔNG CÓ LÝ DO TỒN TẠI — bộ đếm biết tải và động tác")
        print("     chạy trên IMU, vài trăm byte, không cần điện cực hay MVIC đầu buổi.")

    print("\n=== A1/A2 (W0) — đọc được từ chính bảng này, CHƯA chấm chính thức ===")
    a1 = boot_diff(piv["N1-B"].to_numpy(), piv["N1-A"].to_numpy())
    a2 = boot_diff(piv["F0"].to_numpy(), piv["N1-A"].to_numpy())
    for tag, (delta, lo, hi, p), pred in (("A1 = N1-B-ratio − N1-A-ratio", a1, "+0.5pp [−1.5, +2.5]"),
                                          ("A2 = F0 − N1-A-ratio", a2, "+1.5pp [−0.5, +4.0]")):
        print(f"  {tag}: {100*delta:+.2f}pp  CI95 [{100*lo:+.2f}, {100*hi:+.2f}]pp"
              f"  p {p:.4g}   | dự đoán {pred}")
    print("  (W0 được chấm riêng, kèm nhánh độ nhạy row_usable_v3_sens [note channel_qc §6.2])")

    print("\n=== CONTROL NHÃN XÁO [D12] — thật so với xáo, theo fold ===")
    for name in ("F0", "N1-A", "N1-B", "N1-B-z", "G-sel"):
        d0, l0, h0, p0 = boot_diff(piv[name + "_shuf"].to_numpy(), piv[name].to_numpy())
        print(f"  {name:<8} xáo − thật = {100*d0:+.2f}pp  CI95 [{100*l0:+.2f}, {100*h0:+.2f}]pp"
              f"  p {p0:.4g}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
