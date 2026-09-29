"""
Kiểm dữ liệu dẫn xuất trong data/processed/ theo hai bảng checksum:

  CHECKSUMS.sha256     : SHA-256 trên đúng byte đã commit (CSV CRLF, pandas/Windows)
  CHECKSUMS_lf.sha256  : SHA-256 sau khi chuẩn hoá xuống dòng CRLF → LF

Khớp MỘT TRONG HAI là đạt. Lý do: script sinh dữ liệu đã đóng băng, không sửa được
chỗ ghi file; chạy lại trên Linux/macOS thì pandas ghi LF, dữ liệu đúng nhưng byte
khác. Dùng script này thay cho `sha256sum -c`.

    python preprocessing/verify_checksums.py            # kiểm
    python preprocessing/verify_checksums.py --write-lf # sinh CHECKSUMS_lf.sha256
                                                        # (chỉ khi mọi file khớp bảng gốc)

Mã thoát: 0 nếu mọi file có mặt đều đạt; 1 nếu có file lệch. File vắng mặt (ví dụ
wsd_per_rep_features_v3.csv chưa sinh lại) được báo nhưng không tính là lệch.
"""

import hashlib
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(BASE, "data", "processed")
RAW = os.path.join(DIR, "CHECKSUMS.sha256")
LF = os.path.join(DIR, "CHECKSUMS_lf.sha256")


def read_table(path):
    table = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                h, name = line.rstrip("\r\n").split(None, 1)
                table[name.lstrip("*")] = h
    return table


def hashes(path):
    with open(path, "rb") as f:
        data = f.read()
    return (hashlib.sha256(data).hexdigest(),
            hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest())


def main():
    raw = read_table(RAW)

    if "--write-lf" in sys.argv:
        out = []
        for name in raw:
            h_raw, h_lf = hashes(os.path.join(DIR, name))
            assert h_raw == raw[name], f"ASSERT: {name} lệch bảng gốc, không sinh bảng LF"
            out.append(f"{h_lf}  {name}\n")
        with open(LF, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(out)
        print(f"đã ghi {LF} ({len(out)} file)")
        return 0

    lf = read_table(LF)
    assert set(raw) == set(lf), "ASSERT: hai bảng checksum không cùng danh sách file"

    bad = 0
    for name in raw:
        p = os.path.join(DIR, name)
        if not os.path.exists(p):
            print(f"  VẮNG   {name}")
            continue
        h_raw, h_lf = hashes(p)
        if h_raw == raw[name]:
            print(f"  OK     {name}")
        elif h_lf == lf[name]:
            print(f"  OK-LF  {name}  (khớp sau chuẩn hoá xuống dòng)")
        else:
            print(f"  LỆCH   {name}")
            bad += 1
    print("ĐẠT" if bad == 0 else f"{bad} file lệch")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
