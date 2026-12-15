# KẾT QUẢ ĐO KIỂM 80 CÂU KIỂM THỬ (TC-24 & TC-25)

*Thời gian thực hiện: 2026-10-26 11:23:31*
*Căn cứ: Tài liệu 10 — Kiểm thử và nghiệm thu hệ thống Robot Lumi*

*Động cơ STT: KHÔNG CÓ — Không có GROQ_API_KEY hợp lệ và chưa cài faster-whisper. Cài bằng: pip install faster-whisper (No module named 'faster_whisper')*

> **Phương pháp đo:** báo cáo này chỉ ghi số liệu đo thật.
> Ô `KHONG_DO_DUOC` nghĩa là chưa có động cơ đo — **không phải 0%** và **không phải đạt**.
> Bản báo cáo trước đây điền `stt_text = reference_text` nên luôn đạt 100% và PASS cứng 7/8 tiêu chí; số liệu đó không dùng làm bằng chứng được.

> ## ⚠️ CHƯA ĐỦ ĐIỀU KIỆN KẾT LUẬN NGHIỆM THU
> Lần chạy này không đo được câu nào (thiếu động cơ STT hoặc thiếu file audio).
> Cần đặt `GROQ_API_KEY` thật hoặc `pip install faster-whisper` rồi chạy lại.

---

## 1. Bảng tổng hợp kết quả theo ngôn ngữ

| Ngôn ngữ | Số câu | Đo được | Số câu đúng | Độ chính xác STT | CER tb | Trễ STT trung vị | KB khớp |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tiếng Việt (VI)** | 20 | 0 | 0 | **KHONG_DO_DUOC** | NA | NA | 0.0% |
| **Tiếng Anh (EN)** | 20 | 0 | 0 | **KHONG_DO_DUOC** | NA | NA | 0.0% |
| **Tiếng Nhật (JA)** | 20 | 0 | 0 | **KHONG_DO_DUOC** | NA | NA | 0.0% |
| **Tiếng Hàn (KO)** | 20 | 0 | 0 | **KHONG_DO_DUOC** | NA | NA | 0.0% |
| **TỔNG HỢP** | **80** | **0** | **0** | **KHONG_DO_DUOC** | **—** | **NA** | **0.0%** |

## 2. Đánh giá 8 tiêu chí nghiệm thu (AC-01 → AC-08)

| Mã TC | Tiêu chí nghiệm thu | Kết quả | Chi tiết / bằng chứng |
| :---: | :--- | :---: | :--- |
| **AC-01** | Trạng thái & Nhịp tim (FSM) | **`CHUA_DO`** | Bộ đo 80 câu không kiểm chứng FSM/heartbeat; cần bộ test riêng (xem archive/old_tests/tests/). |
| **AC-02** | Độ chính xác STT (>= 80%) | **`CHUA_DO`** | Chưa đo được độ chính xác STT (KHONG_DO_DUOC) — không kết luận |
| **AC-03** | Hỗ trợ 4 thứ tiếng (Vi, En, Ja, Ko) | **`CHUA_DO`** | Có số đo STT thật cho 0/4 ngôn ngữ (chưa có) |
| **AC-04** | Độ trễ trung vị <= 4.0s (T5 - T1) | **`CHUA_DO`** | Bộ đo này chỉ đo độ trễ STT (NA). Độ trễ end-to-end STT+LLM+TTS phải đo bằng kịch bản TC-25 trên robot thật — chưa đo trong lần chạy này. |
| **AC-05** | Tra cứu tri thức trường học (KB) | **`GHI_NHAN`** | Tỷ lệ tìm thấy tri thức KB: 0.0% (0/80 câu) — số liệu đo được, Tài liệu 10 chưa quy định ngưỡng PASS/FAIL cho mục này. |
| **AC-06** | Đồng bộ Máy chủ & Nhật ký MQTT | **`CHUA_DO`** | Chưa có phép đo MQTT/outbox trong lần chạy này. |
| **AC-07** | Duy trì hoạt động khi mất mạng | **`CHUA_DO`** | Cần kịch bản ngắt mạng thực tế; bộ đo 80 câu không kiểm chứng. |
| **AC-08** | Ngắt khẩn cấp an toàn (E-Stop) | **`CHUA_DO`** | Cần đo trên robot thật (tiêu chí an toàn); bộ đo 80 câu không kiểm chứng. |

## 3. Trích đoạn chi tiết (25 câu đầu)

| Mã ID | Tiếng | Câu chuẩn (Reference) | Nhận dạng STT | CER | Trễ | KB |
| :---: | :---: | :--- | :--- | :---: | :---: | :---: |
| vi-001 | vi | Thư viện mở cửa lúc mấy giờ? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-002 | vi | Phòng A205 ở đâu? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-003 | vi | Làm thế nào để đăng ký ký túc xá? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-004 | vi | Phòng Đào tạo làm việc từ mấy giờ? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-005 | vi | Mật khẩu Wi-Fi của trường là gì? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-006 | vi | Hội trường lớn A nằm ở tòa nhà nào? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-007 | vi | Phòng Y tế nằm ở đâu? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-008 | vi | Làm lại thẻ sinh viên ở đâu? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-009 | vi | Hôm nay có sự kiện gì ở trường không? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-010 | vi | Căng tin trường mở cửa đến mấy giờ? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-011 | vi | Tôi muốn mượn sách thư viện thì làm thế nào? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-012 | vi | Nhà xe sinh viên nằm ở cổng nào? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-013 | vi | Phòng Nghiên cứu AI ở tầng mấy? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-014 | vi | Học phí nộp qua cổng nào? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-015 | vi | Xin giấy xác nhận sinh viên ở đâu? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-016 | vi | Trường có bao nhiêu khoa đào tạo? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-017 | vi | Sân bóng đá trường nằm ở đâu? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-018 | vi | Thời gian đăng ký môn học kỳ này là khi nào? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-019 | vi | Khách đến trường liên hệ phòng nào? | KHONG_DO_DUOC | NA | NA | Khong |
| vi-020 | vi | Bạn có thể nói được những thứ tiếng nào? | KHONG_DO_DUOC | NA | NA | Khong |
| en-001 | en | What time does the library open? | KHONG_DO_DUOC | NA | NA | Khong |
| en-002 | en | Where is room A205? | KHONG_DO_DUOC | NA | NA | Khong |
| en-003 | en | How can I register for the dormitory? | KHONG_DO_DUOC | NA | NA | Khong |
| en-004 | en | What are the working hours of the Academic Affairs Office? | KHONG_DO_DUOC | NA | NA | Khong |
| en-005 | en | How can I connect to the campus Wi-Fi? | KHONG_DO_DUOC | NA | NA | Khong |

*Toàn bộ kết quả từng câu nằm trong `data/test_sets/stt_20cau_*.csv`.*
