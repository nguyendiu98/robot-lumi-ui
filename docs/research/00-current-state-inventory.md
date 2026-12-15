# HIỆN TRẠNG KHO MÃ NGUỒN VÀ THÀNH PHẦN RUNTIME ROBOT LUMI
Tài liệu kiểm toán kỹ thuật chi tiết theo chuẩn ISO/IEC/IEEE 29148.

## 1. CÂY THƯ MỤC VÀ VAI TRÒ TỪNG THÀNH PHẦN

```
robot-lumi-ui/
├── config/
│   ├── audio_params.json         # Cấu hình âm học (sample rate, bit depth, thresholds)
│   ├── dialogue_rules.yaml       # Quy tắc hội thoại, ngưỡng ngắt lời và phản hồi
│   └── hardware_pins.yaml        # Giới hạn góc servo (Pan/Tilt) và ngưỡng cảnh báo phần cứng
├── docs/
│   └── research/                 # Toàn bộ tài liệu kiến trúc, ma trận kiểm thử và sổ quyết định
├── logs/
│   └── session_metrics.jsonl     # Nhật ký đo lường phân đoạn thời gian thực (Telemetry)
├── ros2/
│   ├── ai_translator_unified.py  # Node dịch thuật đa ngôn ngữ hợp nhất
│   └── robot_ui.launch.py        # Tệp launch khởi động rosbridge và server
├── tests/
│   ├── test_automated_suite.py   # Bộ kiểm thử hồi quy 15/15 ca bao phủ 5 tầng kiến trúc
│   ├── test_campus_features.py   # Kiểm thử tra cứu tri thức trường học (Campus KB)
│   ├── test_matrix.py            # Ma trận kiểm thử hội thoại đa ngữ
│   └── test_vulnerabilities_and_stress.py # Kiểm thử tải và lỗ hổng bảo mật
├── web/
│   ├── assets/
│   │   ├── app.js               # Logic điều phối giao diện, WebSocket, Leader Lock, Watchdog
│   │   └── style.css            # Giao diện responsive không dùng icon/emoji, chuẩn semantic
│   ├── index.html               # Trang chủ điều khiển trung tâm Robot Lumi
│   ├── robots.txt               # Cấu hình chuẩn SEO
│   ├── site.webmanifest         # Cấu hình PWA
│   └── sitemap.xml              # Bản đồ liên kết phục vụ chỉ mục
├── campus_kb.py                 # Cơ sở tri thức khuôn viên trường (địa điểm, thủ tục, dịch vụ)
├── intelligence.py              # Bộ não NLU: MultiTierIntentClassifier, ConversationEngine, Guardrail
└── server.py                    # Máy chủ HTTP backend: /api/chat, /api/tts, /api/metrics, /api/config
```

## 2. TRẠNG THÁI RUNTIME CÁC TIẾN TRÌNH

| Tiến trình | Môi trường | Cổng / Giao thức | Vai trò | Trạng thái |
| :--- | :--- | :--- | :--- | :--- |
| `rosbridge_websocket` | Ubuntu 22.04 (WSL) | Cổng 9090 (WebSocket) | Cầu nối JSON giữa Web và ROS 2 | Đang chạy |
| `ai_brain_node` | Ubuntu 22.04 (WSL) | ROS 2 Humble | Phân loại ý định, chẩn đoán âm vị, điều hòa servo | Đang chạy |
| `ai_speaker_node` | Ubuntu 22.04 (WSL) | ROS 2 Humble | Phát âm SSML tự nhiên, hỗ trợ ngắt lời Barge-in | Đang chạy |
| `server.py` | Windows 11 | Cổng 8085 (HTTP/1.1) | Phục vụ Web UI, API Chat, TTS Streaming, Telemetry | Đang chạy |

## 3. CÁC ĐIỂM CHẠM TÍCH HỢP ĐÃ ĐƯỢC XÁC MINH
- Giao diện Web kết nối thành công với ROS 2 rosbridge qua WebSocket `ws://127.0.0.1:9090`.
- API `/api/chat` xử lý phân tầng ý định đa cấp độ (Meta-Control, Discourse Marker, Task Content) với thời gian suy luận dưới 1.0 ms.
- API `/api/tts` tổng hợp giọng nói Neural HD chuẩn quốc tế với định dạng stream `audio/mpeg` và hỗ trợ chuyển đổi SSML bảo toàn dấu câu.
- Cơ chế Barge-in đồng bộ trên cả Web UI (hủy `audioTicket`, chuyển `LISTENING`) và ROS 2 node (`/robot/barge_in`).
- Lớp bảo vệ phần cứng `HardwareSafetyGuardrail` ghim góc an toàn Pan [15, 165], Tilt [30, 120] và nội suy gia tốc chuyển động mượt.
