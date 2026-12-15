# TAI LIEU NGHIEP VU 12: QUY CHUAN TIEM LOI VA DO BEN HE THONG (FAULT INJECTION & DURABILITY)

## 1. Muc tieu thiet ke
Kiem chung kha nang tu phuc hoi (Self-Healing) va su ben vung cua toan bo chu trinh hoi thoai Robot Lumi truoc cac su co bat thuong ve mang, du lieu dau vao, phan cung va tai nguyen may tinh.

## 2. Ma tran 10 Kich ban Tiem loi nghiem ngat

| Ma Kich Ban | Dang Su Co Tiem Vao | Pham Vi Anh Huong (Blast Radius) | Hanh Vi Chuan Hoa | Chinh Sach Phuc Hoi |
|---|---|---|---|---|
| FAULT-001 | Dau vao rong hoac toan khoang trang | Luot hien tai | Tra ma loi E_INPUT_EMPTY, dat bieu cam CONFUSED | Huong dan nguoi dung phat am hoac go lai |
| FAULT-002 | Payload HTTP > 64KB | Kenh HTTP Server | Tu choi ngay voi HTTP 413 va E_PAYLOAD_TOO_LARGE | Cat bo payload, giai phong bo dem socket |
| FAULT-003 | Tep YAML cau hinh sai cu phap / thieu khoa | Tep cau hinh he thong | Tu choi ghi tep, tra ve HTTP 400 va E_CONFIG_INVALID | Giu nguyen ban .bak an toan truoc do |
| FAULT-004 | Thu sua cau hinh khong co token hop le | Bao mat quyen quan tri | Tu choi ghi tep voi HTTP 401 Unauthorized | Ghi nhat ky canh bao an ninh he thong |
| FAULT-005 | Lenh goc servo vuot gioi han vat ly | Dong co co cau dau | Soft Limits tu dong kep ve [15, 165] va [30, 120] | Ghi warning vao telemetry, giu nguyen banh rang |
| FAULT-006 | Toa do servo khong hop le (NaN/None/Chuoi) | Bo dieu khien servo | Ha ve goc trung lap 90 do (Neutral Safe) | Phuc hoi vi tri can bang trong 1 chu ky |
| FAULT-007 | Xung ngat loi (Barge-in) lien tiep | Luong phat am thanh | Tang ma audioTicket, huy toan bo phat am cu | Dua bieu cam ve LISTENING, giai phong audio element |
| FAULT-008 | Phan hoi luot cu ve sau Watchdog 4.5s | UI va phien hoi thoai | Loai bo ngay phan hoi cu neu turn_id khong khop | Bao ve trang thai luot hien tai khong bi de |
| FAULT-009 | Tai dong thoi nhieu phien nguoi dung | Bo nho RAM phien | Xu ly doc lap tung phien qua SessionManager | Khong ro ri lich su va tuy chon giua cac phien |
| FAULT-010 | Tao lien tiep hon 300 phien hoi thoai | Tai nguyen bo nho RAM | Kich hoat co che LRU giu toi da 256 phien | Giai phong phien cu nhat, ngan ngua tran RAM |

## 3. Co che tu dong chuyen doi du phong (Failover Policy)
- Mat ket noi ROS 2: Web UI chuyen sang goi HTTP REST API `/api/chat` sau khi watchdog hoac WebSocket onclose phat hien.
- Mat ket noi TTS Neural: Dong co Edge-TTS chuyen sang TikTok TTS engine, neu tiep tuc gian doan se chuyen ve Web Speech API local.
- Tre mang luot noi: Bo giam sat Watchdog 4.5s tu dong giai phong trang thai cho doi va thong bao cho nguoi dung de tranh treo giao dien.
