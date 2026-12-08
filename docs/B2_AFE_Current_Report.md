# B-2 Dòng tiêu thụ của board ADS1292R

Ngày 08/12/2026, Nordic PPK2 cấp 3,30 V vào chân `VCC` của board ProtoCentral ADS1292R v4 ở chế độ Source Meter. ESP32-S3 điều khiển board qua SPI và dùng chung GND. Phép đo gồm 5 trạng thái, mỗi trạng thái 3 lượt, mỗi lượt 30 giây. Ở chế độ 3B, kênh 2 chạy Gain 6, RLD bật và ESP32 đọc SPI theo từng mẫu. [Nhật ký từng lượt](../data/bench_hw1/B2_raw/20261208_131602/measurements.csv)

| Trạng thái | Dòng toàn board (mA) | Dòng tăng so với Power-down (mA) | Công suất toàn board (mW) | Công suất tăng (mW) |
|---|---:|---:|---:|---:|
| Power-down | 4,9315 ± 0,0007 | 0,0000 | 16,274 | 0,000 |
| Standby | 5,0103 ± 0,0006 | 0,0788 ± 0,0002 | 16,534 | 0,260 |
| 3B · 500 SPS | 5,1586 ± 0,0021 | 0,2271 ± 0,0025 | 17,023 | 0,750 |
| 3B · 1.000 SPS | 5,2083 ± 0,0034 | 0,2768 ± 0,0034 | 17,187 | 0,913 |
| 3B · 2.000 SPS | 5,3042 ± 0,0080 | 0,3727 ± 0,0080 | 17,504 | 1,230 |

Các cột dòng biểu diễn trung bình ± độ lệch chuẩn mẫu qua 3 lượt. Chênh lệch được tính giữa hai phép đo trong cùng vòng lặp. Công suất bằng dòng trung bình nhân với điện áp cấp danh định 3,30 V. [Bảng tổng hợp CSV](../data/bench_hw1/B2_afe_current.csv)

## Đối chiếu datasheet

TI công bố mức điển hình 0,160 mW ở Standby và 0,335 mW/kênh khi chuyển đổi ở 500 SPS với RLD tắt, AVDD 3 V, DVDD 1,8 V và clock ngoài 512 kHz. Công suất tăng 0,260 mW ở Standby của B-2 cao gấp 1,63 lần mốc Standby của chip. Các giá trị 3B bao gồm ảnh hưởng của RLD và hoạt động giao tiếp trên breakout. [Datasheet TI SBAS502C, trang 10](https://www.ti.com/lit/ds/sbas502c/sbas502c.pdf#page=10)

Hạ tốc độ 3B từ 2.000 xuống 500 SPS làm công suất toàn board giảm 2,74% và phần công suất tăng so với Power-down giảm 39,1%. Dòng toàn board ở 3B/2.000 SPS là 5,304 mA, gần mốc 5,30 mA của M2. Phép tính cho B-2 dùng dòng Power-down 4,931 mA đo cùng buổi. [Báo cáo M2](M2_AFE_Power_Report.md#1-bảng-kết-quả-đo-dòng--công-suất-board-afe-ppk2--330-v-2000-sps-gain--6)

## Dữ liệu gốc

Thư mục `data/bench_hw1/B2_raw/20261208_131602/` chứa 15 file `.npz`, mỗi file có 3.000.000 mẫu. Mỗi file lưu từ dữ liệu gốc PPK2 (`raw_words`), dòng đã hiệu chuẩn (`current_ma`), tốc độ lấy mẫu (`sample_rate_hz`) và điện áp cấp danh định (`source_mv`). [Nhật ký đo](../data/bench_hw1/B2_raw/20261208_131602/measurements.csv) · [Thông số hiệu chuẩn PPK2](../data/bench_hw1/B2_raw/20261208_131602/ppk2_metadata.txt)
