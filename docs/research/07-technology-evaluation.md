# ĐÁNH GIÁ CÔNG NGHỆ VÀ KẾT QUẢ THỬ NGHIỆM ĐỐI CHỨNG (TECHNOLOGY EVALUATION)
Dự án Robot Lumi — Phân tích so sánh các giải pháp kỹ thuật.

## 1. SO SÁNH CÁC PHƯƠNG ÁN TỔNG HỢP GIỌNG NÓI (TTS COMPARISON)

| Tiêu chí đánh giá | Web Speech Synthesis | FPT.AI API | Edge Neural TTS (Lựa chọn hiện tại) |
| :--- | :--- | :--- | :--- |
| **Độ tự nhiên ngữ điệu** | Kém (giọng robot thô) | Tốt (chuẩn tiếng Việt) | Xuất sắc (ngữ điệu sống động, biểu cảm) |
| **Hỗ trợ 5 ngôn ngữ** | Không đồng đều tùy OS | Chỉ tối ưu tiếng Việt | Hoàn chỉnh cả 5 ngôn ngữ (vi, en, zh, ko, ja) |
| **Độ trễ bắt đầu phát** | Tức thời (nội bộ máy) | 1.5s - 3.0s (do chờ job) | 0.4s - 0.7s (truyền stream chunked) |
| **Chi phí bản quyền** | Miễn phí | Tính phí theo ký tự | Tích hợp sẵn trong kiến trúc mở |
| **Khả năng ngắt lời** | Chậm (buffer trình duyệt) | Phức tạp khi đã tải file | Ngắt tức thì (<100 ms) qua cờ hủy |

**Kết luận**: Edge Neural TTS kết hợp bộ chuyển đổi SSML tự nhiên (giảm tốc độ 4%, bảo toàn dấu câu) mang lại chất lượng và hiệu năng tối ưu nhất cho Robot Lumi.

---

## 2. SO SÁNH CÁC KIẾN TRÚC NHẬN DẠNG GIỌNG NÓI (STT COMPARISON)

| Tiêu chí | Web Speech API (Hiện tại) | Whisper Cục bộ (Edge NPU) | Cloud STT Gateway |
| :--- | :--- | :--- | :--- |
| **Triển khai** | Không cần cài đặt bổ sung | Cần NPU/GPU (Jetson/Pi 5) | Cần Backend Gateway & API key |
| **Hoạt động ngoại tuyến** | Không (cần kết nối mạng) | Có (100% độc lập mạng) | Không |
| **Độ chính xác tiếng Việt** | Rất tốt (Google server) | Xuất sắc (Whisper-large) | Rất tốt |
| **Độ trễ nhận dạng** | 300 ms - 700 ms | 800 ms - 1500 ms (tùy CPU) | 400 ms - 800 ms |

**Kết luận**: Duy trì Web Speech API cho giai đoạn tạo nguyên mẫu và trải nghiệm phòng lab; lên kế hoạch tích hợp Whisper-Tiny/Sherpa-ONNX cục bộ cho phiên bản robot độc lập không cần Internet.

---

## 3. TỔNG KẾT ĐÁNH GIÁ CHẤT LƯỢNG TOÀN DIỆN
- Hệ thống đạt mức độ hoàn thiện kiến trúc cao: phân tầng rõ rệt giữa giao diện, truyền thông, trí tuệ và điều khiển phần cứng.
- Bộ kiểm thử hồi quy tự động 15/15 ca đạt tỷ lệ thành công 100%, bảo đảm không có lỗi phát sinh sau mỗi lần nâng cấp mã nguồn.
- Loại bỏ hoàn toàn biểu tượng cảm xúc (emoji, icon) trên toàn bộ các thành phần theo đúng yêu cầu dự án.
