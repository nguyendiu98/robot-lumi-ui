# SỔ QUYẾT ĐỊNH KỸ THUẬT VÀ DANH MỤC VẤN ĐỀ MỞ (DECISION LOG)
Dự án Robot Lumi — Quản lý quyết định kiến trúc và giảm thiểu rủi ro giả định.

## 1. SỔ GHI NHẬN QUYẾT ĐỊNH (DECISION RECORDS)

### DEC-001: Phạm vi sản phẩm phiên bản đầu
- **Trạng thái**: DECIDED
- **Người chịu trách nhiệm**: Lead Architect
- **Quyết định**: Robot Lumi hoạt động như một gia sư luyện giao tiếp và trợ giảng ngoại ngữ 5 thứ tiếng (Việt, Anh, Trung, Hàn, Nhật) kết hợp hướng dẫn khuôn viên trường học.
- **Lý do lựa chọn**: Đáp ứng nhu cầu học tập thực tế và tương tác tự nhiên mà không phân tán tài nguyên vào các tác vụ phức tạp ngoài năng lực xử lý cục bộ.

### DEC-002: Kiến trúc tổng hợp giọng nói (TTS Strategy)
- **Trạng thái**: DECIDED
- **Người chịu trách nhiệm**: Speech Engineer
- **Quyết định**: Sử dụng kiến trúc lai (Hybrid TTS). Động cơ chính là Edge Neural TTS với thuật toán prosody pacing (-4% tốc độ, giữ nguyên dấu câu); luồng dự phòng là Web Speech Synthesis API trên trình duyệt khi mất kết nối mạng.
- **Bằng chứng xác nhận**: Đo kiểm trực tiếp cho thấy giọng đọc Edge Neural đạt chỉ số tự nhiên vượt trội so với giọng mặc định của trình duyệt, duy trì phát âm chuẩn cho cả 5 ngôn ngữ.

### DEC-003: Cơ chế chống phát đè hai giọng trên nhiều tab
- **Trạng thái**: DECIDED
- **Người chịu trách nhiệm**: Frontend Engineer
- **Quyết định**: Thiết lập khóa chủ trì Cross-Tab Leader Lock thông qua `BroadcastChannel('lumi_audio_bus')` kết hợp `localStorage['lumi_active_tab']`. Chỉ tab có tiêu điểm hoặc tab gửi lượt hỏi mới được cấp quyền phát âm thanh.
- **Bằng chứng xác nhận**: Thử nghiệm mở đồng thời 3 tab trình duyệt không còn xảy ra hiện tượng giọng nam và giọng nữ nói đè lên nhau.

### DEC-004: Cơ chế ngắt lời toàn song công (Full-Duplex Barge-in)
- **Trạng thái**: DECIDED
- **Người chịu trách nhiệm**: Robotics & Audio Engineer
- **Quyết định**: Kích hoạt ngắt lời ngay khi phát hiện âm thanh (`onspeechstart`), bấm nút micro hoặc gõ bàn phím. Hệ thống lập tức hủy vé âm thanh `audioTicket`, dừng `<audio>` và phát tín hiệu `/robot/barge_in` xuống ROS 2.
- **Bằng chứng xác nhận**: Node `ai_speaker` chấm dứt tiến trình `mpg123` ngay trong 100 ms kể từ khi người dùng bắt đầu nói.

### DEC-005: Bảo vệ phần cứng và điều hòa chuyển động servo
- **Trạng thái**: DECIDED
- **Người chịu trách nhiệm**: Hardware & ROS 2 Engineer
- **Quyết định**: Triển khai `HardwareSafetyGuardrail` trực tiếp tại tầng node điều khiển. Ghim góc Pan $[15^\circ, 165^\circ]$, Tilt $[30^\circ, 120^\circ]$. Giới hạn gia tốc quay $90^\circ/\text{s}$ cho Pan và $60^\circ/\text{s}$ cho Tilt.
- **Bằng chứng xác nhận**: 100% lệnh góc vượt ngưỡng âm (-50 độ) hoặc quá lớn (200 độ) được ghim an toàn mà không gây xung lực gián đoạn cơ khí.

---

## 2. DANH MỤC CÂU HỎI CÒN MỞ (OPEN QUESTIONS)

| Mã | Nội dung cần khảo sát | Tùy chọn khả thi | Điều kiện để chốt | Trạng thái |
| :--- | :--- | :--- | :--- | :--- |
| OPEN-001 | Thu âm giọng nói ngoại tuyến khi không có mạng Internet | Whisper-Tiny.tflite qua WASM vs Sherpa-ONNX trên Linux nhúng | Đo kiểm mức chiếm dụng RAM và CPU trên Raspberry Pi 4/5 | INVESTIGATING |
| OPEN-002 | Vị trí đặt micro trên phần cứng thật để chống vọng âm (AEC) | Micro mảng USB (ReSpeaker) vs Micro cài áo | Đo mức rò rỉ âm thanh từ loa robot vào micro khi đang nói | INVESTIGATING |
| OPEN-003 | Phương thức lưu trữ dài hạn dữ liệu đánh giá âm vị | SQLite cục bộ vs PostgreSQL tập trung trên máy chủ khoa | Xác nhận chính sách bảo vệ dữ liệu sinh viên của nhà trường | OPEN |
