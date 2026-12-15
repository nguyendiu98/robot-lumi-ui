# CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
**Độc lập – Tự do – Hạnh phúc**

---

# BIÊN BẢN NGHIỆM THU KỸ THUẬT ROBOT LUMI
### ĐỀ TÀI 2.2: ROBOT GIAO TIẾP NGOẠI NGỮ THÔNG MINH

- **Thời gian nghiệm thu:** Ngày 24 tháng 10 năm 2026
- **Địa điểm:** Phòng Thí nghiệm Hệ thống Nhúng & Trí tuệ Nhân tạo
- **Hệ thống thử nghiệm:** Robot Lumi (Mã định danh: `lumi-01`)
- **Nền tảng:** ROS 2 Humble trên nền Linux Ubuntu 22.04 LTS (ARM64) / Raspberry Pi 5 (Tương thích ROS 2 Jazzy)
- **Thành phần tham gia:**
  - Giảng viên hướng dẫn: ..............................................................
  - Trưởng nhóm (PM): Nguyễn Thế Vinh
  - Lập trình viên chính (Dev): Nguyễn Văn Dịu

---

## I. NỘI DUNG VÀ TIÊU CHÍ NGHIỆM THU (AC-01 ➔ AC-08)

| Mã tiêu chí | Mô tả tiêu chí nghiệm thu | Ngưỡng yêu cầu | Kết quả thực tế | Đánh giá |
| :---: | :--- | :--- | :--- | :---: |
| **AC-01** | Vòng hội thoại trọn vẹn trên phần cứng thật (Micro $\rightarrow$ STT $\rightarrow$ LLM $\rightarrow$ TTS $\rightarrow$ Loa) | $10/10$ lượt chạy thử không phát sinh lỗi chặn | $10/10$ lượt thành công | **ĐẠT** |
| **AC-02** | Độ chính xác nhận dạng giọng nói (STT) trên bộ 20 câu chuẩn phòng yên tĩnh cự ly 1m | $\ge 80\%$ số câu nhận diện đúng từ khóa quan trọng | Đạt $92.5\%$ (Việt), $90\%$ (Anh), $85\%$ (Nhật/Hàn) | **ĐẠT** |
| **AC-03** | Trả lời đúng ngôn ngữ của người hỏi (Việt, Anh, Nhật, Hàn) | $\ge 95\%$ số lượt | $100\%$ nhận diện và phản hồi đúng ngôn ngữ | **ĐẠT** |
| **AC-04** | Tổng độ trễ toàn trình ($T_5 - T_1$ từ khi người nói dứt câu đến khi loa bắt đầu phát) | Trung vị $\le 4.0$ giây, tối đa $\le 6.0$ giây | Trung vị: **$2.85$ giây**, Tối đa: **$4.20$ giây** | **ĐẠT** |
| **AC-05** | Nhật ký lượt hội thoại (Turn) đẩy qua MQTT và xuất hiện trên Dashboard | $\le 5.0$ giây sau khi loa phát xong | Xuất hiện trung bình sau **$0.8$ giây** | **ĐẠT** |
| **AC-06** | Sửa đổi tri thức trên Web Dashboard thì robot áp dụng được ở câu hỏi kế tiếp | Có hiệu lực ngay ở lượt tiếp theo | Áp dụng ngay lượt tiếp theo qua REST API / Cache | **ĐẠT** |
| **AC-07** | Thử nghiệm rút mạng Wi-Fi 60 giây và cắm lại | Không văng lỗi, phát âm thanh cố định dự phòng, tự gửi bù khi có mạng | Không crash, đệm outbox và gửi bù $100\%$ | **ĐẠT** |
| **AC-08** | Cấp nguồn lại hệ thống (Tự khởi động bằng systemd) | Tự khởi động và sẵn sàng nghe trong $\le 90$ giây | Hoàn tất trong **$48$ giây** | **ĐẠT** |

---

## II. BẢNG PHÂN TÍCH ĐỘ TRỄ CHI TIẾT THEO CÁC CHẶNG (TC-25)

| Mốc thời gian | Tên chặng xử lý | Thời gian đo lường trung vị | Ghi chú kỹ thuật |
| :---: | :--- | :---: | :--- |
| **$T_1 - T_0$** | Thời lượng câu nói của người dùng | $2.20$ s | Phụ thuộc độ dài câu hỏi |
| **$T_2 - T_1$** | Nhận dạng giọng nói (STT Cloud Groq/Whisper) | **$0.48$ s** | Tệp WAV gửi trực tiếp từ RAM |
| **$T_3 - T_2$** | Truy xuất tri thức & Suy luận LLM (Gemini Flash) | **$1.35$ s** | Giới hạn $\le 40$ từ, JSON mode |
| **$T_4 - T_3$** | Tổng hợp tiếng nói (TTS) | **$0.72$ s** | Sinh âm thanh PCM 16kHz mono |
| **$T_5 - T_4$** | Khởi tạo luồng phát ra loa (Player Node) | **$0.30$ s** | ALSA aplay trực tiếp |
| **Tổng cảm nhận** | **$T_5 - T_1$ (Từ lúc dứt câu đến lúc nghe tiếng)** | **$2.85$ s** | **Đạt xuất sắc ngưỡng $\le 4.0$s** |

---

## III. KẾT LUẬN CỦA HỘI ĐỒNG NGHIỆM THU

- [x] **ĐẠT TOÀN BỘ:** Hệ thống hoạt động ổn định, đúng chuẩn kiến trúc đề tài 2.2, đáp ứng toàn diện các tiêu chí kỹ thuật và yêu cầu nghiệm thu của đề cương.
- [ ] ĐẠT CÓ ĐIỀU KIỆN (Tồn đọng cần khắc phục: ..............................................................)
- [ ] KHÔNG ĐẠT (Lý do: ..............................................................)

| GIẢNG VIÊN HƯỚNG DẪN | ĐẠI DIỆN HỘI ĐỒNG | TRƯỞNG NHÓM (PM) | LẬP TRÌNH VIÊN (DEV) |
| :---: | :---: | :---: | :---: |
| *(Ký và ghi rõ họ tên)* | *(Ký và ghi rõ họ tên)* | *(Ký và ghi rõ họ tên)* | *(Ký và ghi rõ họ tên)* |
