# HỢP ĐỒNG GIAO TIẾP API VÀ ĐẶC TẢ TOPIC ROS 2 (API & ROS CONTRACTS)
Dự án Robot Lumi — Quy chuẩn giao tiếp dữ liệu giữa các phân hệ.

## 1. HỢP ĐỒNG TOPIC ROS 2

### 1.1. Topic: `/web/user_voice`
- **Hướng**: Web UI -> ROS 2 (`ai_brain_node`)
- **Kiểu thông điệp**: `std_msgs/msg/String` (Định dạng JSON)
- **Lược đồ dữ liệu**:
```json
{
  "turn_id": "turn_1792286409846",
  "session_id": "sess_default",
  "language": "vi",
  "gender": "nam",
  "style": "adam",
  "mode": "free_talk",
  "speed": 1.0,
  "pitch": 0,
  "text": "Thư viện trường ở đâu?"
}
```

### 1.2. Topic: `/robot/speaker_cmd`
- **Hướng**: `ai_brain_node` -> `ai_speaker_node` & Web UI
- **Kiểu thông điệp**: `std_msgs/msg/String` (Định dạng JSON)
- **Lược đồ dữ liệu**:
```json
{
  "turn_id": "turn_1792286409846",
  "language": "vi",
  "gender": "nam",
  "style": "adam",
  "text": "Thư viện nằm tại tòa nhà A3, tầng 2.",
  "expression": "SPEAKING",
  "diagnostic": {
    "detected": false,
    "error_type": "Phát âm chuẩn xác",
    "score": "95%",
    "guide": "Cao độ, khẩu hình và trường độ âm học đạt chuẩn."
  },
  "intent_tier": "TASK_CONTENT",
  "meta_action": "NONE"
}
```

### 1.3. Topic: `/robot/barge_in`
- **Hướng**: Web UI -> `ai_brain_node` & `ai_speaker_node`
- **Kiểu thông điệp**: `std_msgs/msg/String`
- **Dữ liệu**: Chuỗi lý do ngắt lời (`"text_input"`, `"mic_pressed"`, `"speech_detected"`). Khi nhận được tín hiệu này, mọi tiến trình phát âm đang diễn ra phải dừng ngay trong vòng 100 ms.

### 1.4. Topic: `/robot/motor_cmd`
- **Hướng**: `ai_brain_node` -> Node điều khiển servo phần cứng
- **Kiểu thông điệp**: `std_msgs/msg/Int32`
- **Dữ liệu**: Góc quay trục Pan sau khi đã qua bộ điều hòa an toàn `HardwareSafetyGuardrail` (phạm vi an toàn: 15 đến 165 độ).

### 1.5. Topic: `/robot_expression_topic`
- **Hướng**: `ai_brain_node` -> Web UI & Màn hình OLED biểu cảm
- **Kiểu thông điệp**: `std_msgs/msg/String`
- **Dữ liệu**: Một trong các giá trị: `IDLE`, `LISTENING`, `THINKING`, `SPEAKING`, `PRAISING`, `CONFUSED`.

---

## 2. HỢP ĐỒNG ĐIỂM CUỐI HTTP BACKEND (`server.py`)

### 2.1. Điểm cuối: `POST /api/chat`
- **Mục đích**: Đối thoại thông minh và xử lý ngữ cảnh dự phòng khi WebSocket ngắt.
- **Yêu cầu (Request Headers & Body)**:
  - Header: `Content-Type: application/json`
  - Body:
```json
{
  "text": "Nói ngắn thôi.",
  "language": "vi",
  "session_id": "sess_123",
  "turn_id": "turn_456"
}
```
- **Phản hồi (Response 200 OK)**:
```json
{
  "turn_id": "turn_456",
  "session_id": "sess_123",
  "text": "Được rồi! Từ bây giờ mình sẽ nói thật ngắn gọn và súc tích nhé.",
  "language": "vi",
  "expression": "SPEAKING",
  "intent_tier": "META_CONTROL",
  "intent": "meta_shorten",
  "meta_action": "SHORTEN",
  "confidence": 0.98,
  "stage_timings": {
    "nlu_ms": 0.26
  }
}
```

### 2.2. Điểm cuối: `GET /api/tts`
- **Mục đích**: Tạo luồng âm thanh Neural HD chuẩn quốc tế.
- **Tham số truy vấn (Query Params)**:
  - `lang`: Mã ngôn ngữ (`vi`, `en`, `zh`, `ko`, `ja`).
  - `gender`: Giới tính giọng (`nam`, `nu`).
  - `style`: Phong cách giọng (`adam`, `minh_quan`, `thanh_ha`, ...).
  - `rate`: Điều chỉnh tốc độ (ví dụ: `-4%`, `1.05x`).
  - `pitch`: Điều chỉnh cao độ (ví dụ: `+0Hz`, `-1Hz`).
  - `text`: Chuỗi văn bản cần phát âm.
- **Phản hồi (Response 200 OK)**:
  - Header: `Content-Type: audio/mpeg`
  - Body: Dữ liệu nhị phân MP3 stream.

### 2.3. Điểm cuối: `GET /api/metrics`
- **Mục đích**: Xuất chỉ số đo lường hiệu năng và thống kê độ trễ từ xa.
- **Phản hồi (Response 200 OK)**:
```json
{
  "total_turns": 45,
  "latency_p50_ms": 0.42,
  "latency_p95_ms": 1.25,
  "latency_avg_ms": 0.58,
  "pass_rate_under_1500ms": "100%",
  "recent_turns": [...]
}
```
