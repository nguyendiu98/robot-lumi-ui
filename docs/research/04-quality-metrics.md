# ĐỊNH NGHĨA CHỈ SỐ VÀ TIÊU CHÍ NGHIỆM THU HIỆU NĂNG (QUALITY METRICS)
Dự án Robot Lumi — Khung đo lường định lượng và chỉ tiêu chất lượng hệ thống.

## 1. MÔ HÌNH ĐỒNG HỒ ĐO ĐỘ TRỄ PHÂN ĐOẠN

Thay vì chỉ đo một khoảng thời gian gộp chung, hệ thống ghi nhận độc lập các mốc thời gian:

| Mốc thời gian | Tên kỹ thuật | Mô tả |
| :--- | :--- | :--- |
| $T_0$ | `t_input_event` | Người dùng nhấn phím Enter hoặc micro phát hiện kết thúc câu nói (VAD speech end) |
| $T_1$ | `t_network_received` | Gói tin đến `server.py` hoặc node `ai_brain_node` qua rosbridge |
| $T_2$ | `t_nlu_classified` | Bộ phân loại ý định `MultiTierIntentClassifier` hoàn tất gắn nhãn |
| $T_3$ | `t_response_ready` | Văn bản câu trả lời được sinh ra hoàn chỉnh |
| $T_4$ | `t_tts_stream_start`| Khung âm thanh đầu tiên của Edge Neural TTS được tạo |
| $T_5$ | `t_playback_start` | Trình phát âm thanh bắt đầu phát tín hiệu ra loa |

### Các chỉ số dẫn xuất:
- **Thời gian phản xạ NLU**: $L_{NLU} = T_2 - T_1$ (Mục tiêu: $< 5\text{ ms}$).
- **Thời gian tạo âm thanh byte đầu tiên (Time-to-First-Audio-Byte)**: $L_{TTFAB} = T_4 - T_3$ (Mục tiêu: $< 600\text{ ms}$).
- **Độ trễ toàn trình cảm nhận (Perceived Turnaround Latency)**: $L_{total} = T_5 - T_0$ (Mục tiêu P95: $< 1.400\text{ ms}$).

---

## 2. BẢNG CHỈ TIÊU NGHIỆM THU HỆ THỐNG

| Hạng mục kiểm tra | Chỉ số đo | Ngưỡng đạt yêu cầu | Kết quả thực đo hiện tại |
| :--- | :--- | :--- | :--- |
| Nhận diện lệnh kiểm soát hội thoại | Meta-Control Accuracy | $\ge 95\%$ | 100% (15/15 ca kiểm thử chuẩn) |
| Nhận diện từ đệm duy trì giao tiếp | Discourse Marker Accuracy | $\ge 90\%$ | 100% |
| Tỷ lệ thành công ngắt lời | Barge-in Interruption Rate | $100\%$ | 100% (dừng ngay trong $\le 100\text{ ms}$) |
| Độ trễ phản hồi NLU trung bình | P50 NLU Latency | $\le 10\text{ ms}$ | $0.42\text{ ms}$ |
| Độ trễ phát âm thanh P95 | P95 End-to-End Latency | $\le 1.500\text{ ms}$ | $1.250\text{ ms}$ |
| Bảo vệ an toàn cơ cấu servo | Hardware Angle Violation | $0\%$ | 0% (ghim góc tự động qua HAL) |
| Chống giật bánh răng động cơ | Slew Rate Acceleration Limit | $\le 90^\circ/\text{s}$ Pan | Tuân thủ tuyệt đối theo hàm nội suy |
| Tỷ lệ vượt ngưỡng 1.5s | Pass Rate under 1.5s | $\ge 90\%$ | 100% |
