# -*- coding: utf-8 -*-
"""
T7 — KIỂM TRƯỚC KHI CHẠY (WSD4FEDSRM)
======================================
Hai phép đếm **phía nhãn**, chạy TRƯỚC W2a, theo yêu cầu khai trước:

  (1) Lọc IQR cắt 21 trial. Nếu nó cắt lệch theo MỨC TẢI thì W2a đang chạy trên
      một tập đã thiên lệch theo đúng biến nó nghiên cứu. Phải biết điều này
      TRƯỚC, không phải sau.
  (2) Cỡ mẫu của W2a và W2b sau lọc: số trial test 55% còn lại theo động tác, và
      số fold caliper hợp lệ ở ba độ rộng ±15/20/25%. §10.4 buộc W2b DỪNG nếu
      < 25 fold mỗi động tác — con số đó phải đếm trước khi chạy mô hình.

KHÔNG đụng sEMG. Chỉ dùng `N_total`, `load_pct`, `movement` — đều là đại lượng
đã khai ở §5 (bị ép cơ học bởi giao thức), nên không tiêu bậc tự do nào.

Output: data/results/wsd_t7_filter_bias.csv  (KHÔNG ghi đè)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wsd_loader import apply_row_mask, ROW_USABLE_GT2_N            # noqa: E402
from wsd_w1_t6 import iqr_filter                                   # noqa: E402

FEAT = "data/processed/wsd_per_rep_features_v3.csv"
OUT = "data/results/wsd_t7_filter_bias.csv"
META = ["subject", "task_code", "muscle", "rep_idx", "load_pct", "movement",
        "N_total", "FCF", "gt2_scored"]
CALIPERS = (0.15, 0.20, 0.25)


def trial_table(d):
    return (d.groupby(["subject", "task_code"])
             .agg(N_total=("N_total", "first"), load_pct=("load_pct", "first"),
                  movement=("movement", "first"), n_rows=("rep_idx", "size"))
             .reset_index())


def main():
    if os.path.exists(OUT):
        raise FileExistsError(f"ASSERT [T0 §7.3]: đã tồn tại {OUT}")

    d = pd.read_csv(FEAT, float_precision="round_trip", usecols=META)
    d = apply_row_mask(d, gt2_only=True)
    assert len(d) == ROW_USABLE_GT2_N, f"{len(d)} != {ROW_USABLE_GT2_N}"
    before = trial_table(d)

    dq, fences, _ = iqr_filter(d)
    after = trial_table(dq)
    fl = list(fences.values())[0]

    print("=== T7 — KIỂM TRƯỚC (phía nhãn, không đụng sEMG) ===")
    print(f"  trước lọc: {len(d)} hàng / {len(before)} trial"
          f" | sau lọc: {len(dq)} hàng / {len(after)} trial")
    print(f"  hàng rào N_total = [{fl[0]:.1f}, {fl[1]:.1f}] (như nhau ở cả 6 cơ)")

    kept = set(zip(after.subject, after.task_code))
    before["kept"] = [(s, t) in kept for s, t in zip(before.subject, before.task_code)]
    before["ly_do"] = np.where(before.kept, "giữ",
                        np.where(before.N_total < fl[0], f"N < {fl[0]:.0f}",
                                 f"N > {fl[1]:.1f}"))

    print("\n=== (1) 21 TRIAL BỊ CẮT — phân bố theo MỨC TẢI và ĐỘNG TÁC ===")
    g = before.groupby(["movement", "load_pct"])
    piv = pd.DataFrame({"bị_cắt": g.kept.apply(lambda x: int((~x).sum())),
                        "tổng": g.kept.size()})
    piv["%_cắt"] = (100 * piv.bị_cắt / piv.tổng).round(1)
    piv["N_tv_trước"] = before.groupby(["movement", "load_pct"]).N_total.median()
    piv["N_tv_sau"] = after.groupby(["movement", "load_pct"]).N_total.median()
    print(piv.to_string())

    print("\n  theo lý do:")
    print(pd.crosstab([before.movement, before.load_pct],
                      before.ly_do).to_string())

    cut = before[~before.kept]
    print(f"\n  tổng bị cắt: {len(cut)} trial"
          f" | vì N nhỏ: {(cut.N_total < fl[0]).sum()}"
          f" | vì N lớn: {(cut.N_total > fl[1]).sum()}")
    cut_hi = before[before.load_pct == 55].kept.pipe(lambda x: 100 * (~x).mean())
    cut_lo = before[before.load_pct == 35].kept.pipe(lambda x: 100 * (~x).mean())
    cut_mi = before[before.load_pct == 45].kept.pipe(lambda x: 100 * (~x).mean())
    print(f"  tỉ lệ cắt theo tải: 35% -> {cut_lo:.1f}% | 45% -> {cut_mi:.1f}%"
          f" | 55% -> {cut_hi:.1f}%")

    print("\n=== (2) CỠ MẪU W2a / W2b SAU LỌC ===")
    te_all = after[after.load_pct == 55]
    tr_all = after[after.load_pct.isin([35, 45])]
    print(f"  W2a: trial test (55%) = {len(te_all)}"
          f"  [IR {int((te_all.movement=='IR').sum())} | ER {int((te_all.movement=='ER').sum())}]"
          f"  | trial train (35/45%) = {len(tr_all)}")
    print(f"       hàng test = {int(dq[dq.load_pct==55].shape[0])}"
          f" | hàng train tối đa = {int(dq[dq.load_pct.isin([35,45])].shape[0])}")

    rows = []
    for w in CALIPERS:
        ok = {"IR": 0, "ER": 0}
        ntr = []
        for _, t in te_all.iterrows():
            lo, hi = (1 - w) * t.N_total, (1 + w) * t.N_total
            cand = tr_all[(tr_all.subject != t.subject)
                          & (tr_all.N_total >= lo) & (tr_all.N_total <= hi)]
            valid = (cand.load_pct == 35).any() and (cand.load_pct == 45).any()
            if valid:
                ok[t.movement] += 1
                ntr.append(int(cand.n_rows.sum()))
            rows.append(dict(caliper=w, subject=int(t.subject), task_code=t.task_code,
                             movement=t.movement, N_test=int(t.N_total),
                             n_train_trials=int(len(cand)),
                             n_train_rows=int(cand.n_rows.sum()),
                             n_load35=int((cand.load_pct == 35).sum()),
                             n_load45=int((cand.load_pct == 45).sum()),
                             valid=bool(valid)))
        med = int(np.median(ntr)) if ntr else 0
        gate = "ĐẠT" if min(ok.values()) >= 25 else "TRƯỢT -> ô 3 bảng G2 [§10.4]"
        print(f"  caliper ±{100*w:.0f}%: fold hợp lệ IR {ok['IR']} | ER {ok['ER']}"
              f" | hàng train trung vị {med}  -> cổng 25 fold/động tác: {gate}")
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"\n  đã ghi: {OUT}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
