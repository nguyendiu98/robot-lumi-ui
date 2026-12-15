# Báo Cáo Thực Nghiệm Chỉ Số An Toàn Điều Khiển Phần Cứng (Hardware Safety Benchmark)

- **Đối tượng kiểm nghiệm:** Hệ thống điều khiển TurtleBot3 Waffle / Gói `tb3_avoid`
- **Mô-đun kiểm định:** `ObstacleAvoider` (Sector-Min LiDAR) & `RobotControlArbiter` (E-Stop)
- **Thời điểm kiểm nghiệm:** 2026-12-06 04:13:07

## 1. Bảng Số Liệu Kỹ Thuật An Toàn Phần Cứng

| Tiêu Chí Đo Lường | Giá Trị Thực Nghiệm | Ngưỡng Cho Phép | Đánh Giá |
|:---|:---:|:---:|:---:|
| **Thời gian ra quyết định né/dừng** | **1.49 µs** | < 10,000 µs (10 ms) | ✅ ĐẠT |
| **Vận tốc tiến lớn nhất ($v_{max}$)** | **0.15 m/s** (15 cm/s) | <= 0.22 m/s | ✅ ĐẠT |
| **Thời gian phanh dừng khẩn cấp** | **300.0 ms** | < 500 ms | ✅ ĐẠT |
| **Quãng đường trượt khi phanh ($s_{brake}$)** | **2.25 cm** | < 10 cm | ✅ ĐẠT |
| **Khoảng cách dừng an toàn cảm biến** | **35.0 cm** | >= 30 cm | ✅ ĐẠT |
| **Biên độ an toàn cách vật cản** | **32.75 cm** | >= 20 cm | ✅ ĐẠT |
| **Độ trễ ngắt E-Stop** | **0.61 µs** | < 1,000 µs (1 ms) | ✅ ĐẠT |
| **Phanh Watchdog khi mất LiDAR (> 1.0 s)** | **Kích hoạt** | <= 1.5 s | ✅ ĐẠT |
| **Xung đột điều khiển (Arbiter)** | **Chặn hoàn toàn** | Không chồng lệnh | ✅ ĐẠT |

## 2. Kết Luận
Trạng thái tổng thể: **ĐẠT ĐẦY ĐỦ BẰNG CHỨNG AN TOÀN PHẦN CỨNG**.
