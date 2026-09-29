"""
Mục 8.2: Holm–Bonferroni cho toàn bộ phép kiểm Wilcoxon của phiên WP1b
=======================================================================
Phiên này chạy vài chục phép Wilcoxon. Không hiệu chỉnh đa so sánh thì các kết
quả p ≈ 0.02–0.05 không đáng tin. Kế hoạch mục 8.2 yêu cầu rõ phải hiệu chỉnh.

CÁCH CHIA HỌ GIẢ THUYẾT. Hiệu chỉnh nên áp TRONG một họ giả thuyết liên quan,
không phải lên mọi test từng chạy — hiệu chỉnh trên một rổ gộp tuỳ ý sẽ quá bảo
thủ và chính nó cũng là một lựa chọn thống kê không có căn cứ. Ở đây các họ
được chia theo CÂU HỎI NGHIÊN CỨU:

  H-NORM   biến thể chuẩn hoá neo có hơn đặc trưng thô không (A1-v2)
  H-FEAT   bộ 54 đại lượng có hơn bộ 12 không, và ở cùng số chiều
  H-GROUP  nhóm đặc trưng nào đóng góp (A4-v2)
  H-EST    phương pháp ước lượng phổ và TD vs FD (nhánh Welch)
  H-SLOPE  rolling slope đóng góp thật hay artefact

Báo cáo cả hai mức: trong từng họ, và trên toàn bộ phiên (mức bảo thủ nhất).
Một kết luận chỉ nên viết thành khẳng định nếu nó sống ở mức trong-họ; các kết
luận chỉ sống khi không hiệu chỉnh phải được gọi là "xu hướng, chưa đủ bằng
chứng".

Output: data/results/multiplicity_correction.csv

Usage:
    python multiplicity_correction.py
"""

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from stats_utils import holm_bonferroni

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(BASE, "data", "results")
ALPHA = 0.05

# ── Sổ đăng ký các phép kiểm đã chạy và ĐÃ ĐƯỢC BÁO CÁO trong phiên ─────────
# Chỉ ghi những phép kiểm thực sự được dùng để rút ra kết luận; ghi thêm các
# test thăm dò sẽ làm loãng hiệu chỉnh một cách giả tạo.
REGISTRY = {
    "H-NORM": {
        "A1v2: F0 vs F1_ZSCORE": 0.0005,
        "A1v2: F0 vs F1_RATIO": 0.0007,
        "A1v2: F0 vs F1_DIFF": 1.0000,
        "A1v2: F0 vs F1_ZSCORE_RATIO": 0.0002,
        "A1v2: F0 vs F1_ZSCORE_DIFF": 0.0005,
        "A1v2: F0 vs F1_RATIO_DIFF": 0.0002,
        "A1v2: F0 vs F1_FULL": 0.0002,
    },
    "H-FEAT": {
        "v1 vs v2 @F0": 0.0007,
        "v1 vs v2 @F1_ZSCORE": 0.0005,
        "v1 vs v2 @F1_FULL": 0.0024,
        "Cung chieu: old-12 vs new-top12 (in-fold)": 0.0479,
        "Cung chieu: old-12 vs top12 CHI tu 42 moi": 0.0681,
    },
    "H-GROUP": {
        "A4v2: TD+FD vs FD-classic": 0.0012,
        "A4v2: TD+FD vs TD-cheap": 0.0007,
        "A4v2: TD+FD vs TD": 0.0007,
        "A4v2: TD+FD vs FD": 0.0007,
        "A4v2: FD-classic vs TD-cheap": 0.1465,
    },
    "H-EST": {
        "Welch: FD-FFT vs FD-Welch": 0.1909,
        "Welch: FD-Welch vs TD-cheap (18 vs 9 feat)": 0.0061,
        "Cung chieu: FD-FFT vs TD-top9": 0.4143,
        "Cung chieu: FD-Welch vs TD-top9": 0.1909,
    },
    "H-SLOPE": {
        "A5v2(A54): no-slope vs slope7": 0.0134,
        "A5v2(A54): no-slope vs slope11": 0.0007,
        "A5v2(core11): no-slope vs slope7": 0.0007,
        "A5v2(core11): no-slope vs slope11": 0.0002,
        "CONTROL xao tron: no-slope vs slope11": 0.0005,
    },
}

# Các kết luận cần theo dõi riêng vì chúng nằm sát ngưỡng
WATCH = [
    "Cung chieu: old-12 vs new-top12 (in-fold)",
    "Cung chieu: old-12 vs top12 CHI tu 42 moi",
    "A5v2(A54): no-slope vs slope7",
]


def load_stage2_pvalues():
    """Thêm p-value của giai đoạn 2 kiểm rò rỉ slope nếu file đã có."""
    path = os.path.join(RESULTS_DIR, "slope_leakage_stage2.csv")
    if not os.path.exists(path):
        return {}
    d = pd.read_csv(path)
    out = {}
    for _, r in d.iterrows():
        tag = f"w{int(r['window'])}-{r['mode']}"
        out[f"Stage2 {tag}: real vs no-slope"] = float(r["p_real_vs_noslope"])
        out[f"Stage2 {tag}: CONTROL vs no-slope"] = float(r["p_control_vs_noslope"])
    return out


def load_n1_boundary_pvalues():
    """Thêm p-value của phép kiểm kênh biên z-score N1 nếu file đã có."""
    path = os.path.join(RESULTS_DIR, "n1_boundary_check.csv")
    if not os.path.exists(path):
        return {}
    d = pd.read_csv(path)
    out = {}
    for _, r in d.iterrows():
        tag = str(r["variant"]).split(")")[0].strip("( ")
        out[f"N1-boundary ({tag}): F0 vs F1_ZSCORE thuc"] = float(r["p_real"])
        out[f"N1-boundary ({tag}): F0 vs F1_ZSCORE CONTROL"] = float(r["p_control"])
    return out


def main():
    print("=" * 78)
    print("MỤC 8.2: Holm–Bonferroni trên toàn bộ phép kiểm Wilcoxon của phiên")
    print("=" * 78)

    registry = {k: dict(v) for k, v in REGISTRY.items()}
    extra_slope = load_stage2_pvalues()
    if extra_slope:
        registry["H-SLOPE"].update(extra_slope)
        print(f"\nĐã nạp thêm {len(extra_slope)} p-value từ slope_leakage_stage2.csv")
    extra_n1 = load_n1_boundary_pvalues()
    if extra_n1:
        registry["H-N1BOUND"] = extra_n1
        print(f"Đã nạp thêm {len(extra_n1)} p-value từ n1_boundary_check.csv")
    else:
        print("Chưa có n1_boundary_check.csv — họ H-N1BOUND sẽ thiếu, chạy lại sau")

    rows = []

    # ── Mức 1: trong từng họ ───────────────────────────────────────────────
    for family, tests in registry.items():
        print("\n" + "=" * 78)
        print(f"HỌ {family}  ({len(tests)} phép kiểm)")
        print("=" * 78)
        res = holm_bonferroni(tests, alpha=ALPHA)
        res["family"] = family
        res["level"] = "trong-ho"
        rows.append(res)

    # ── Mức 2: toàn bộ phiên ───────────────────────────────────────────────
    pooled = {f"[{fam}] {name}": p for fam, tests in registry.items()
              for name, p in tests.items()}
    print("\n" + "=" * 78)
    print(f"TOÀN BỘ PHIÊN ({len(pooled)} phép kiểm) — mức bảo thủ nhất")
    print("=" * 78)
    res_all = holm_bonferroni(pooled, alpha=ALPHA)
    res_all["family"] = "ALL"
    res_all["level"] = "toan-phien"
    rows.append(res_all)

    out = pd.concat(rows, ignore_index=True)
    out.to_csv(os.path.join(RESULTS_DIR, "multiplicity_correction.csv"), index=False)

    # ── Kết luận nào đổi trạng thái ────────────────────────────────────────
    print("\n" + "=" * 78)
    print("KẾT LUẬN NÀO KHÔNG SỐNG SÓT")
    print("=" * 78)

    infam = out[out["level"] == "trong-ho"].set_index("comparison")
    allv = res_all.set_index("comparison")

    print(f"\n{'phép kiểm':52s}{'p':>9s}{'trong họ':>10s}{'toàn phiên':>12s}")
    print("-" * 84)
    for fam, tests in registry.items():
        for name, p in sorted(tests.items(), key=lambda kv: kv[1]):
            s_in = bool(infam.loc[name, "significant"]) if name in infam.index else None
            key = f"[{fam}] {name}"
            s_all = bool(allv.loc[key, "significant"]) if key in allv.index else None
            mark = lambda b: "SIG " if b else "n.s."
            flag = "  <-- sát ngưỡng" if name in WATCH else ""
            if p < 0.05:  # chỉ liệt kê các test vốn có ý nghĩa khi chưa hiệu chỉnh
                print(f"{name[:52]:52s}{p:>9.4f}{mark(s_in):>10s}{mark(s_all):>12s}{flag}")

    print("\n--- Các kết luận MẤT ý nghĩa sau hiệu chỉnh ---")
    lost_any = False
    for fam, tests in registry.items():
        for name, p in tests.items():
            if p >= 0.05:
                continue
            s_in = bool(infam.loc[name, "significant"]) if name in infam.index else True
            key = f"[{fam}] {name}"
            s_all = bool(allv.loc[key, "significant"]) if key in allv.index else True
            if not s_in or not s_all:
                lost_any = True
                where = []
                if not s_in:
                    where.append("trong họ")
                if not s_all:
                    where.append("toàn phiên")
                print(f"  {name:54s} p={p:.4f}  mất ở: {', '.join(where)}")
    if not lost_any:
        print("  (không có)")

    print("\n--- Cách phát biểu được phép dùng ---")
    print("  SIG trong họ      -> viết thành khẳng định")
    print("  chỉ SIG khi chưa hiệu chỉnh -> 'xu hướng, chưa đủ bằng chứng'")
    print("  n.s. mọi mức      -> không được phát biểu là khác biệt")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
