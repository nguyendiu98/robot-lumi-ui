# KIẾN TRÚC HỆ THỐNG VÀ LUỒNG DỮ LIỆU HỘI THOẠI (DATA FLOW & ARCHITECTURE)
Dự án Robot Lumi — Đặc tả luồng xử lý toàn trình từ đầu vào đến đầu ra.

## 1. MÔ HÌNH KIẾN TRÚC TỔNG THỂ

Hệ thống được tổ chức thành 4 phân lớp độc lập:

1. **Phân lớp Trình bày & Tương tác (Presentation Layer - Web UI)**:
   - Giao diện HTML5 Semantic không sử dụng icon hay emoji.
   - Quản lý trạng thái giao diện, khóa tab chủ trì, bộ thu âm Web Speech API và trình phát HTML5 Audio.
   - Kết nối hai chiều với ROS 2 rosbridge WebSocket (`port 9090`) và HTTP Backend (`port 8085`).

2. **Phân lớp Điều phối & Giao tiếp (Communication Layer - rosbridge & HTTP)**:
   - rosbridge_server: Chuyển đổi bản tin ROS 2 thô sang giao thức JSON WebSocket chuẩn.
   - server.py: Điểm cuối RESTful phục vụ API Chat dự phòng, tạo luồng âm thanh TTS và lưu trữ chỉ số đo lường.

3. **Phân lớp Trí tuệ Hội thoại & Tri thức (Intelligence Layer - AI Brain & NLU)**:
   - MultiTierIntentClassifier: Phân loại 3 tầng (Meta-Control, Discourse Marker, Task Content).
   - ConversationEngine: Theo dõi phiên, điều phối độ dài câu nói (`concise` vs `normal`), chẩn đoán âm vị 5 ngôn ngữ.
   - Campus Knowledge Base: Cơ sở tri thức địa điểm, quy chế học vụ và cẩm nang sinh viên.

4. **Phân lớp Điều khiển Phần cứng & Âm thanh (Hardware & HAL Layer - ROS 2)**:
   - HardwareSafetyGuardrail: Ghim mềm góc an toàn và nội suy bước chuyển động mượt.
   - ai_speaker_node: Quản lý tiến trình phát âm thanh non-blocking, hỗ trợ ngắt tức thời khi nhận tín hiệu Barge-in.

---

## 2. LUỒNG DỮ LIỆU MỘT LƯỢT HỘI THOẠI CHUẨN

```
[Người dùng]
     │ (1) Nói vào micro hoặc nhập văn bản
     ▼
[Web UI (app.js)]
     │ (2) Tạo turn_id, bật watchdog 4.5s, kích hoạt bargeIn()
     │     Chuyển biểu cảm sang THINKING
     ▼
[rosbridge WebSocket (9090) HOẶC /api/chat (8085)]
     │ (3) Chuyển tiếp gói tin JSON tới /web/user_voice
     ▼
[ROS 2: ai_brain_node]
     │ (4) Phân giải ý định 3 tầng (MultiTierIntentClassifier)
     │ (5) Chẩn đoán lỗi âm vị học 5 ngôn ngữ
     │ (6) Tra cứu tri thức hoặc sinh phản hồi thích ứng
     │ (7) Áp dụng bộ ghim góc an toàn HardwareSafetyGuardrail
     ├───► Gửi lệnh biểu cảm sang /robot_expression_topic
     ├───► Gửi góc servo an toàn sang /robot/motor_cmd
     └───► Gửi gói tin âm thanh sang /robot/speaker_cmd
             │
             ▼
[ROS 2: ai_speaker_node]
     │ (8) Tiền xử lý văn bản theo nhịp thở SSML tự nhiên
     │ (9) Tổng hợp âm thanh qua Neural Engine
     │ (10) Kích hoạt tiến trình mpg123 non-blocking ra loa phần cứng
             │ (Nếu có tín hiệu /robot/barge_in -> kill ngay lập tức)
             ▼
[Web UI nhận phản hồi]
     │ (11) Xóa bộ hẹn giờ watchdog
     │ (12) Ghi nhận thời gian hoàn thành (latency ms)
     │ (13) Hiển thị văn bản, cập nhật biểu cảm SPEAKING
     └───► Phát luồng âm thanh độc quyền (nếu tab giữ Leader Lock)
```

---

## 3. MÁY TRẠNG THÁI HỘI THOẠI TOÀN DIỆN (FSM)

```
        ┌──────────────────────────────────────────────┐
        │                                              │
        ▼                                              │
     [ IDLE ] ──(Bấm mic / Gõ phím)──► [ CAPTURING ]   │
        ▲                                     │        │
        │                             (Có văn bản)     │
        │                                     ▼        │
   (Timeout)                          [ TRANSCRIBING ] │
        │                                     │        │
        │                             (Nhận diện xong) │
        │                                     ▼        │
        │                             [   THINKING   ] │
        │                                     │        │
        │                                (NLU xong)    │
        │                                     ▼        │
        │                             [ SYNTHESIZING ] │
        │                                     │        │
        │                              (Có âm thanh)   │
        │                                     ▼        │
        │      (Barge-in / Nói đè)    [   SPEAKING   ] │
        │   ┌─────────────────────────────────┘        │
        │   │                                          │
        ▼   ▼                                          │
    [ INTERRUPTED ] ──(Chuyển trạng thái)──► [ LISTENING ]
```
