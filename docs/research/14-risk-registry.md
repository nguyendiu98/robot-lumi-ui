# TAI LIEU NGHIEP VU 14: SO DANG KY VA QUAN TRI RUI RO KY THUAT (RISK REGISTRY R-01 -> R-12)

## 1. Bang danh muc 12 Rui ro Ky thuat Trong yeu

| Ma Rui Ro | Mo Ta Rui Ro | Xac Suat | Muc Do Tac Dong | Co Che Phat Hien | Bien Phap Giam Thieu | Rui Ro Con Lai |
|---|---|---|---|---|---|---|
| R-01 | Trung lap am thanh loa robot va trinh duyet Web | Trung binh | Nghiem trong | Giam sat telemetry audio_sink | Co che Single Audio Sink Authority trong node ai_speaker va app.js | Thap |
| R-02 | Do tre Edge-TTS vuot qua 3000ms do mang lag | Cao | Trung binh | Do luong performance.now() tren Web UI | Xoa the SSML break time thua, cache am thanh SHA-256 | Thap |
| R-03 | Ro ri bo nho RAM do phien khong gioi han | Trung binh | Cao | Giam sat GET /api/system_stats | He thong LRU Session Cache gioi han 256 phien va TTL 1800s | Rat thap |
| R-04 | Servo bi giat banh rang do nhay goc dot ngot | Trung binh | Nghiem trong | Canh bao guardrail HAL | Bo dieu hoa gia toc Slew Rate Limiter (90 deg/s pan, 60 deg/s tilt) | Rat thap |
| R-05 | Servo vuot goc hanh trinh co khi gay gay khop | Thap | Tham hoa | Kiem tra soft limits | Lop bao ve Soft Limits Clamping [15-165 pan, 30-120 tilt] | Khong con |
| R-06 | Treo giao dien Web khi node ROS 2 bi ngung | Cao | Trung binh | Watchdog timer tren Web UI | Bo dem Watchdog 4.5s tu dong giai phong stage va hien thi canh bao | Thap |
| R-07 | Bao ket noi WebSocket khi ROSbridge gap su co | Trung binh | Trung binh | Nhat ky client retry | Exponential backoff kem jitter ngau nhien (1s - 16s) | Thap |
| R-08 | Tan cong DoS bang cach gui body lon den API | Thap | Cao | Kiem tra Content-Length | Chan ngay lap tuc moi payload vuot qua 64KB (HTTP 413) | Rat thap |
| R-09 | Ghi de cau hinh he thong bang YAML bi hong | Trung binh | Cao | Bo kiem tra cu phap | Luoc do kiem tra khoa bat buoc, luu ban sao luu .bak truoc khi ghi | Rat thap |
| R-10 | Anh xa sai loi phat am do race-condition luot | Trung binh | Trung binh | Kiem tra turn_id trong onSpeaker | Luu tru ngu canh rieng biet trong turnContexts Map theo turn_id | Rat thap |
| R-11 | STT lap vo tan khi trinh duyet chan quyen mic | Trung binh | Thap | Su kien r.onerror | Reset trang thai S.on = false, go bo class rec, bao nguoi dung go | Rat thap |
| R-12 | Mat ket noi internet lam hong giong doc TTS | Trung binh | Cao | Bat ngoai le HTTP / Edge-TTS | Chuyen doi du phong 3 tang: Edge Neural -> TikTok Native -> Web Speech | Thap |

## 2. Quy trinh kiem soat rui ro dinh ky
- Dinh ky kiem thu: Chay bo 95 test case tu dong truoc moi lan commit code.
- Danh gia chi so: Theo doi do tre P50/P95 qua `/api/metrics`.
- Canh bao tu dong: Thong bao lap tuc khi P95 vuot qua 1500ms hoac xuat hien loi chua xu ly tren he thong.
