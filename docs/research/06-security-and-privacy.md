# ĐẶC TẢ AN NINH, QUYỀN RIÊNG TƯ VÀ AN TOÀN PHẦN CỨNG (SECURITY & PRIVACY)
Dự án Robot Lumi — Phân tích mô hình đe dọa và biện pháp kiểm soát rủi ro.

## 1. MÔ HÌNH ĐE DỌA (THREAT MODELING - STRIDE)

| Mối đe dọa | Thành phần bị ảnh hưởng | Kịch bản tấn công | Giải pháp đã triển khai |
| :--- | :--- | :--- | :--- |
| **Spoofing** (Mạo danh) | Điểm cuối `/api/config` | Kẻ tấn công gửi yêu cầu sửa đổi tham số hệ thống | Yêu cầu xác thực token quản trị bí mật `X-Robot-Token` trên tất cả các thao tác ghi |
| **Tampering** (Can thiệp tệp) | Tệp cấu hình YAML/JSON | Chèn cấu hình sai làm hỏng tiến trình khởi động | Xác thực cú pháp JSON/YAML trước khi ghi; tự động tạo bản sao lưu `.bak` để khôi phục |
| **Path Traversal** (Duyệt thư mục) | Tham số `?file=...` | Truy cập tệp nhạy cảm bên ngoài thư mục (`/etc/passwd`) | Ghim danh sách trắng `ALLOWED_CONFIGS` và chuẩn hóa đường dẫn tuyệt đối qua `os.path.realpath` |
| **Denial of Service** (Treo giao diện) | WebSocket rosbridge | Mất kết nối rosbridge khiến giao diện xoay vòng vô hạn | Bộ giám sát Watchdog 4.5s tự động phát hiện timeout, chuyển `CONFUSED` và giải phóng giao diện |
| **Hardware Stripping** (Hỏng cơ khí) | Khung vỏ và bánh răng servo | Gửi lệnh góc quay đột ngột gây giật hoặc kẹt góc chết | Lớp bảo vệ `HardwareSafetyGuardrail` ghim góc và giới hạn gia tốc quay $90^\circ/\text{s}$ |

---

## 2. CHÍNH SÁCH BẢO VỆ DỮ LIỆU VÀ QUYỀN RIÊNG TƯ (PRIVACY POLICY)

1. **Thu thập âm thanh**:
   - Dữ liệu âm thanh từ Web Speech API hoặc micro chỉ được xử lý tạm thời trong bộ nhớ để giải mã thành văn bản.
   - Không lưu trữ tệp ghi âm giọng nói của người dùng trên đĩa cứng; chỉ lưu trữ bản ghi văn bản đã nhận diện phục vụ hiển thị trên khung chat.

2. **Dữ liệu đo lường từ xa (Telemetry)**:
   - Tệp nhật ký `logs/session_metrics.jsonl` chỉ ghi nhận: `turn_id`, `session_id`, thời gian xử lý NLU, nhãn ý định, ngôn ngữ và trạng thái hoàn thành.
   - Tuyệt đối không ghi thông tin định danh cá nhân (PII), mật khẩu hoặc mã token xác thực vào nhật ký hệ thống.

3. **Cơ chế dừng khẩn cấp (Software Emergency Stop - E-Stop)**:
   - Khi có bất kỳ ngoại lệ nào xảy ra trong quá trình tính toán chuyển động của servo, hệ thống tự động đưa robot về trạng thái trung lập an toàn (Pan: 90 độ, Tilt: 90 độ) và ngắt dòng lệnh điều khiển.
