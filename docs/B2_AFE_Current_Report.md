# B-2 Dòng tiêu thụ của board ADS1292R

Ngày 10/12/2026, Nordic PPK2 cấp 3,30 V vào chân `VCC` của board ProtoCentral ADS1292R v3.1 ở chế độ Source Meter (`100 kSPS`, tự động điều khiển qua [`scripts/run_b2_afe_current.py`](../scripts/run_b2_afe_current.py) kèm xác minh thanh ghi `REG_OK = 1`). ESP32-S3 điều khiển board qua SPI và dùng chung GND. Phép đo gồm 5 trạng thái chạy xen kẽ 3 vòng lặp, mỗi lượt 30 giây (`3.000.000` mẫu/lượt). Ở chế độ `3B`, kênh 2 chạy `Gain = 6`, RLD bật (`RLDSENS = 0x2C`), Lead-Off tắt (`LOFFSENS = 0x00`) và ESP32 đọc SPI theo từng mẫu `DRDY`. [Nhật ký từng lượt](../data/bench_hw1/B2_raw/20261210_175041/measurements.csv)

| Trạng thái | Dòng toàn board (mA) | Dòng tăng so với Power-down (mA) | Công suất toàn board (mW) | Công suất tăng (mW) |
|---|---:|---:|---:|---:|
| Power-down (`M2_STATE=0`) | 4,8975 ± 0,0006 | 0,0000 ± 0,0000 | 16,162 | 0,000 |
| Standby (`M2_STATE=1`) | 4,9729 ± 0,0014 | 0,0754 ± 0,0010 | 16,411 | 0,249 |
| 3B · 500 SPS (`M2_STATE=3B`) | 5,0718 ± 0,0018 | 0,1743 ± 0,0016 | 16,737 | 0,575 |
| 3B · 1.000 SPS (`M2_STATE=3B`) | 5,0873 ± 0,0015 | 0,1898 ± 0,0018 | 16,788 | 0,626 |
| 3B · 2.000 SPS (`M2_STATE=3B`) | 5,1101 ± 0,0019 | 0,2126 ± 0,0017 | 16,863 | 0,702 |

Các cột dòng biểu diễn trung bình ± độ lệch chuẩn mẫu qua 3 lượt. Chênh lệch ($\Delta$ so với `Power-down`) được tính ghép cặp trong từng vòng lặp. Công suất bằng dòng trung bình nhân với điện áp cấp danh định 3,30 V. [Bảng tổng hợp CSV](../data/bench_hw1/B2_afe_current.csv)

## Đối chiếu datasheet và các lớp phân tích

TI công bố mức điển hình `0,160 mW` ở Standby và `0,335 mW`/kênh khi chuyển đổi ở `500 SPS` với RLD tắt, `AVDD = 3 V`, `DVDD = 1,8 V` và clock ngoài `512 kHz` (`datasheet`, [TI SBAS502C, trang 10](https://www.ti.com/lit/ds/sbas502c/sbas502c.pdf#page=10)). Công suất tăng `0,249 mW` ở Standby của B-2 cao gấp `1,56×` mốc Standby của chip; các giá trị `3B` (`0,575–0,702 mW`) bao gồm RLD bật và hoạt động giao tiếp SPI/dịch mức `TXB0108PW` trên breakout.

Dòng nền `Power-down = 4,8975 mA` (LED nguồn đỏ qua trở `R27 = 330 Ω`, LDO `AP2112K-3.3` và `TXB0108`) chiếm **`95,8%`** tổng dòng toàn board ở `3B / 2.000 SPS` (`5,1101 mA`). Khi hạ tốc độ `3B` từ `2.000` xuống `500 SPS`, công suất toàn board giảm `0,75%` và phần công suất tăng lớp vi mạch giảm `18,02%`. *(Ghi chú lịch sử: lượt đo sơ bộ ngày 08/12/2026 tại `20261208_131602` ghi nhận mức `4,9315 / 5,0103 / 5,1586 / 5,2083 / 5,3042 mA`; sau khi Bình sửa logic chuyển trạng thái `PWDN`/`WAKEUP` trong commit `ec53dcc` và chốt lượt đo tự động ngày 10/12/2026 tại `20261210_175041`, bộ số liệu `10/12` này là bản chính thức được khoá vào mô hình năng lượng HW-1 `hw1_energy.csv`.)* [Báo cáo M2 tham chiếu trước đó](M2_AFE_Power_Report.md#1-bảng-kết-quả-đo-dòng--công-suất-board-afe-ppk2--330-v-2000-sps-gain--6)

## Dữ liệu gốc

Thư mục `data/bench_hw1/B2_raw/20261210_175041/` chứa 15 file `.npz`, mỗi file có `3.000.000` mẫu (`30 s @ 100 kSPS`). Mỗi file lưu từ dữ liệu thô PPK2 (`raw_words`), tốc độ lấy mẫu (`ppk_sample_rate_hz`) và điện áp cấp danh định (`source_mv`), đi kèm bảng hiệu chuẩn `ppk2_metadata.txt`.
- [Nhật ký đo](../data/bench_hw1/B2_raw/20261210_175041/measurements.csv) · [Thông số hiệu chuẩn PPK2](../data/bench_hw1/B2_raw/20261210_175041/ppk2_metadata.txt)
- **Link Google Drive dữ liệu thô B-2 (`B2_raw/20261210_175041`):** *(chờ Moi dán link sau khi upload)*
