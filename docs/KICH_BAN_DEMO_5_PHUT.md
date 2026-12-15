# KỊCH BẢN TRÌNH DIỄN (DEMO) 5 PHÚT — ROBOT LUMI
*Đề tài 2.2: Robot Giao tiếp Ngoại ngữ Thông minh (Hội đồng Chấm Đồ án)*

---

## 1. DANH SÁCH KIỂM TRA TRƯỚC DEMO (Tài liệu 10, mục 6.1)
- [ ] Robot đã bật nguồn và khởi động:
  - **Trên Windows:** Nhấp đúp vào [start_robot.bat](../start_robot.bat) (hoặc gõ `python start_robot.py`).
  - **Trên Raspberry Pi 5 / Jetson:** Chạy `bash robot/scripts/start_robot.sh` hoặc dịch vụ `systemctl status lumi.service`.
- [ ] 9Router AI Proxy đang chạy ngầm (`http://localhost:20128/v1`).
- [ ] Máy tính xách tay phát Wi-Fi riêng (hotspot) để tránh captive portal của trường.
- [ ] Màn hình LCD 7-inch đang mở giao diện biểu cảm Kiosk (`http://localhost:8000/kiosk`).
- [ ] Dashboard Laravel (hoặc `http://localhost:8000/`) đã mở sẵn trên trình duyệt để đối chiếu độ trễ.
- [ ] Micro USB speakerphone đã chỉnh âm lượng thu tốt, không bị rè.

---

## 2. DIỄN TIẾN KỊCH BẢN TỪNG PHÚT

### ⏱️ PHÚT 0:00 – 1:00: GIỚI THIỆU & ROBOT CHÀO MỞ ĐẦU
- **Hành động PM:** 
  > *"Kính thưa Hội đồng, nhóm xin phép bắt đầu demo hệ thống Robot Lumi. Robot hoạt động trên nền tảng ROS 2 Humble (chuẩn đồ án trên Ubuntu 22.04 LTS / Raspberry Pi 5, tương thích Jazzy) với 3 lớp độc lập: Robot phần cứng, Máy chủ Laravel và Đám mây AI."*
- **Hành động Dev:** Chạy [start_robot.bat](../start_robot.bat). Hệ thống tự kích hoạt máy chủ, mở màn hình Kiosk và phát câu chào.
- **Robot:** Đang ở trạng thái `IDLE` (Mắt màu xanh Cyan, chớp nhẹ).
- **Robot nói (TTS):** 
  > *"Xin chào thầy cô và các bạn! Tôi là Lumi, robot hướng dẫn và luyện ngoại ngữ của trường!"*
- **Biểu cảm LCD:** Chuyển sang `SPEAKING` (Mắt màu hồng, mồm sóng âm thanh nhấp nháy đồng bộ giọng nói).

---

### ⏱️ PHÚT 1:00 – 2:00: HỎI ĐÁP THÔNG TIN TRƯỜNG ĐẠI HỌC (CHẾ ĐỘ `qa`)
- **Tình huống:** Người dùng hỏi về giờ mở cửa Thư viện.
- **Người hỏi (Đứng cách 1 mét):** 
  > *"Lumi ơi, thư viện trường mình mở cửa lúc mấy giờ?"*
- **Chuỗi xử lý nội bộ:**
  1. Micro thu âm, `Segmenter` phát hiện giọng nói $\rightarrow$ chuyển sang `LISTENING` (Mắt màu xanh lá).
  2. Kết thúc câu nói, ngắt micro, gửi WAV $\rightarrow$ chuyển sang `THINKING` (Mắt màu vàng).
  3. `stt_node` trả về: `"thư viện trường mình mở cửa lúc mấy giờ"`.
  4. `dialogue_node` gọi `KbClient` tìm ra mục ID #40 (Thư viện Trung tâm).
  5. LLM sinh câu trả lời ngắn gọn $\le 40$ từ.
- **Robot trả lời (Thời gian $\le 3.5$ giây):**
  > *"Thư viện Trung tâm mở cửa từ 7 giờ 30 đến 21 giờ từ thứ Hai đến thứ Bảy; Chủ nhật mở cửa từ 8 giờ đến 17 giờ bạn nhé."*

---

### ⏱️ PHÚT 2:00 – 3:00: DỊCH HỘI THOẠI ĐA NGÔN NGỮ (CHẾ ĐỘ `translate`)
- **Hành động PM:** Dùng nút bấm trên Dashboard web hoặc lệnh đổi chế độ sang `translate` (Việt $\rightarrow$ Anh).
- **Màn hình LCD:** Thẻ chế độ cập nhật: `DỊCH THUẬT: VIỆT ➔ ANH`.
- **Người hỏi (Nói tiếng Việt):** 
  > *"Xin hỏi phòng Hiệu trưởng và phòng Hợp tác Quốc tế ở đâu?"*
- **Robot trả lời bằng tiếng Anh (Giọng bản xứ chuẩn en-US):**
  > *"The President's Executive Office and International Relations Department are at Room A1-205, on the second floor of Building A1."*
- **Thử tiếp câu tiếng Nhật:** Đổi sang Việt $\rightarrow$ Nhật.
- **Người hỏi:** *"Tôi muốn đăng ký ở ký túc xá thì làm thế nào?"*
- **Robot đọc to tiếng Nhật:**
  > *"寮の申し込みは、学期初めにオンラインポータルから行うことができます。"*

---

### ⏱️ PHÚT 3:00 – 4:00: LUYỆN NGOẠI NGỮ CÓ SỬA LỖI (CHẾ ĐỘ `practice`)
- **Hành động PM:** Đổi sang chế độ `practice` (Tình huống: Hỏi đường / Sinh viên quốc tế).
- **Người học (Cố tình nói sai ngữ pháp):** 
  > *"Yesterday I go to the library and borrow a book."*
- **Robot phân tích (LLM trong vai bạn học, phát hiện 1 lỗi quan trọng):**
  > *"That's awesome! Just a small tip: for past events, you should say 'I went to the library'. What interesting book did you find there?"*
- **Ý nghĩa:** Robot không chấm điểm giả mạo bằng số phần trăm cứng, mà đóng vai trò sư phạm giao tiếp tự nhiên, khích lệ người học tiếp tục phản hồi.

---

### ⏱️ PHÚT 4:00 – 5:00: TRÌNH DIỄN DASHBOARD MÁY CHỦ & ĐỘ BỀN
- **Hành động PM:** Chuyển máy chiếu sang giao diện Laravel Admin Dashboard.
  1. **Xem nhật ký trực tiếp (AC-05):** Cả 3 lượt hội thoại vừa diễn ra xuất hiện đầy đủ trong bảng `Turns`: câu hỏi, câu đáp, độ trễ từng chặng ($T_1 \dots T_5 \approx 2.8$s), ngôn ngữ nhận diện.
  2. **Thử nghiệm cập nhật kiến thức (AC-06):**
     - Sửa giờ mở cửa thư viện trên web thành: *"Thư viện mở cửa 24/7 phục vụ mùa thi"*.
     - Bấm Lưu.
     - Hỏi lại robot: *"Lumi ơi, thư viện mở cửa lúc mấy giờ?"*.
     - Robot lập tức đọc thông tin mới: *"Thư viện mở cửa 24/7 phục vụ mùa thi bạn nhé"*.
  3. **Thử nghiệm mất mạng (AC-07):**
     - Rút Wi-Fi của robot.
     - Nói với robot: Robot lập tức phát câu âm thanh cố định dự phòng: *"Xin lỗi, mình đang mất kết nối mạng..."*, không bị treo hay văng lỗi.
     - Cắm lại Wi-Fi: Các lượt hội thoại đệm trong outbox tự động đẩy bù lên server.

---

## 3. PHƯƠNG ÁN XỬ LÝ SỰ CỐ DỰ PHÒNG (BACKUP PLAN)
- **Nếu mạng trường yếu / bị chặn cổng 1883:** Bật router Wi-Fi 4G riêng của nhóm (đã cài sẵn SSID/mật khẩu trong robot).
- **Nếu API đám mây bị nghẽn:** Chuyển tham số sang Whisper cục bộ và LLM Ollama hoặc câu dự phòng có sẵn trong `robot/audio_fixed/`.
- **Nếu micro bị rè do phòng hội đồng ồn:** Tăng mức VAD lên `vad_mode: 3` trong `lumi.yaml` và đứng gần micro ở cự ly 0.5m.
