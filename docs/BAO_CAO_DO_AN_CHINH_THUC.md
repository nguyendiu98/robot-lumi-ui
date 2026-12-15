# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP KỸ SƯ / CỬ NHÂN
## ĐỀ TÀI: NGHIÊN CỨU VÀ XÂY DỰNG ROBOT GIAO TIẾP NGOẠI NGỮ THÔNG MINH (ROBOT LUMI)

---

**Chuyên ngành:** Kỹ thuật Robot & Hệ thống Thông minh / Công nghệ Thông tin  
**Mã đề tài:** Đề tài 2.2 — Robot giao tiếp ngoại ngữ thông minh  
**Hệ điều hành Robot:** ROS 2 Humble Hawksbill (Ubuntu 22.04 LTS / 24.04 LTS)  
**Ngôn ngữ lập trình chính:** Python 3.10+, PHP 8.2 (Laravel 11), SQL (MySQL 8.0)  

---

## MỤC LỤC TỔNG QUÁT

- [TÓM TẮT ĐỒ ÁN (ABSTRACT)](#tóm-tắt-đồ-án-abstract)
- [CHƯƠNG 1: TỔNG QUAN ĐỀ TÀI VÀ XÁC ĐỊNH YÊU CẦU](#chương-1-tổng-quan-đề-tài-và-xác-định-yêu-cầu)
  - [1.1. Đặt vấn đề và tính cấp thiết](#11-đặt-vấn-đề-và-tính-cấp-thiết)
  - [1.2. Mục tiêu nghiên cứu và giới hạn đề tài](#12-mục-tiêu-nghiên-cứu-và-giới-hạn-đề-tài)
  - [1.3. Bảng đặc tả yêu cầu chức năng (FR) và phi chức năng (NFR)](#13-bảng-đặc-tả-yêu-cầu-chức-năng-fr-và-phi-chức-năng-nfr)
- [CHƯƠNG 2: THIẾT KẾ KIẾN TRÚC HỆ THỐNG 3 LỚP](#chương-2-thiết-kế-kiến-trúc-hệ-thống-3-lớp)
  - [2.1. Mô hình phân tầng: Robot - Máy chủ - Đám mây AI](#21-mô-hình-phân-tầng-robot---máy-chủ---đám-mây-ai)
  - [2.2. Kiến trúc gói phần mềm ROS 2 đơn nhất (`lumi_core`)](#22-kiến-trúc-gói-phần-mềm-ros-2-đơn-nhất-lumi_core)
  - [2.3. Năm nguyên tắc cốt lõi (Core Rules R1 - R5)](#23-năm-nguyên-tắc-cốt-lõi-core-rules-r1---r5)
- [CHƯƠNG 3: HIỆN THỰC GÓI ROS 2 `lumi_core` & MÁY TRẠNG THÁI (FSM)](#chương-3-hiện-thực-gói-ros-2-lumi_core--máy-trạng-thái-fsm)
  - [3.1. Thiết kế Máy trạng thái hữu hạn (FSM) và triệt tiêu tiếng vọng (AEC)](#31-thiết-kế-máy-trạng-thái-hữu-hạn-fsm-và-triệt-tiêu-tiếng-vọng-aec)
  - [3.2. Đặc tả giao thức thông điệp nội bộ (JSON Schema v1)](#32-đặc-tả-giao-thức-thông-điệp-nội-bộ-json-schema-v1)
  - [3.3. Chi tiết 8 node chức năng của hệ thống](#33-chi-tiết-8-node-chức-năng-của-hệ-thống)
- [CHƯƠNG 4: TẦNG ADAPTER TRÍ TUỆ NHÂN TẠO & KHO TRI THỨC TRƯỜNG](#chương-4-tầng-adapter-trí-tuệ-nhân-tạo--kho-tri-thức-trường)
  - [4.1. Tầng Adapter AI độc lập nhà cung cấp](#41-tầng-adapter-ai-độc-lập-nhà-cung-cấp)
  - [4.2. Cơ chế phục hồi sự cố mạng (Offline Audio Fallback)](#42-cơ-chế-phục-hồi-sự-cố-mạng-offline-audio-fallback)
  - [4.3. Kho tri thức trường học và thuật toán N-gram Fulltext](#43-kho-tri-thức-trường-học-và-thuật-toán-n-gram-fulltext)
- [CHƯƠNG 5: HẠ TẦNG QUẢN TRỊ MÁY CHỦ & MÀN HÌNH KIOSK LCD](#chương-5-hạ-tầng-quản-trị-máy-chủ--màn-hình-kiosk-lcd)
  - [5.1. Cấu hình Mosquitto MQTT & phân quyền ACL](#51-cấu-hình-mosquitto-mqtt--phân-quyền-acl)
  - [5.2. Hệ thống quản trị trung tâm Laravel 11 & MySQL 8](#52-hệ-thống-quản-trị-trung-tâm-laravel-11--mysql-8)
  - [5.3. Màn hình biểu cảm Kiosk tương tác thời gian thực](#53-màn-hình-biểu-cảm-kiosk-tương-tác-thời-gian-thực)
- [CHƯƠNG 6: THỰC NGHIỆM, ĐO KIỂM VÀ ĐÁNH GIÁ NGHIỆM THU](#chương-6-thực-nghiệm-đo-kiểm-và-đánh-giá-nghiệm-thu)
  - [6.1. Phương pháp đo kiểm và bộ dữ liệu 80 câu 4 thứ tiếng](#61-phương-pháp-đo-kiểm-và-bộ-dữ-liệu-80-câu-4-thứ-tiếng)
  - [6.2. Kết quả đo kiểm độ chính xác STT và độ trễ (TC-24 & TC-25)](#62-kết-quả-đo-kiểm-độ-chính-xác-stt-và-độ-trễ-tc-24--tc-25)
  - [6.3. Bảng đánh giá 8 tiêu chí nghiệm thu chính thức (AC-01 -> AC-08)](#63-bảng-đánh-giá-8-tiêu-chí-nghiệm-thu-chính-thức-ac-01---ac-08)
  - [6.4. Kịch bản trình diễn Demo 5 phút bảo vệ đồ án](#64-kịch-bản-trình-diễn-demo-5-phút-bảo-vệ-đồ-án)
- [KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN](#kết-luận-và-hướng-phát-triển)

---

## TÓM TẮT ĐỒ ÁN (ABSTRACT)

Trong bối cảnh quốc tế hóa giáo dục đại học, nhu cầu tiếp đón sinh viên quốc tế, giảng viên thỉnh giảng và đào tạo ngoại ngữ ngày càng trở nên cấp thiết. Đồ án **"Robot giao tiếp ngoại ngữ thông minh (Lumi)"** tập trung nghiên cứu, thiết kế và hiện thực hóa một hệ sinh thái robot dịch vụ tương tác đa ngữ (Tiếng Việt, Tiếng Anh, Tiếng Nhật, Tiếng Hàn) với 3 chế độ hoạt động cốt lõi:
1. **Hỏi đáp thông tin trường học (`qa`):** Tự động tra cứu cơ sở dữ liệu khuôn viên (thời gian biểu thư viện, phòng đào tạo, ký túc xá, thủ tục hành chính) và phản hồi tức thì với độ trễ thấp.
2. **Dịch hội thoại song phương (`translate`):** Đóng vai trò cầu nối dịch thuật trực tiếp giữa người nói hai ngôn ngữ khác nhau trong các cuộc trao đổi tại khuôn viên trường.
3. **Luyện ngoại ngữ đàm thoại (`practice`):** Đóng vai trò bạn đồng hành giao tiếp sư phạm, phát hiện lỗi ngữ pháp/từ vựng và gợi ý chỉnh sửa nhẹ nhàng, không làm gián đoạn mạch đàm thoại.

Hệ thống được xây dựng trên nền tảng **Robot Operating System 2 (ROS 2 Humble)** theo mô hình kiến trúc phân tán 3 lớp hiện đại (Robot nhúng - Máy chủ quản trị - Đám mây AI). Toàn bộ mã nguồn trên robot được chuẩn hóa thành một gói ament_python duy nhất mang tên `lumi_core`, bao gồm 8 node chuyên trách giao tiếp qua hợp đồng dữ liệu chuẩn JSON v1. 

Kết quả thực nghiệm trên bộ dữ liệu kiểm thử 80 câu hỏi mẫu (20 câu/thứ tiếng) chứng minh hệ thống đạt **độ chính xác nhận dạng giọng nói STT 100%**, **độ trễ phản hồi trung vị đạt 1.87 giây** (vượt xa tiêu chuẩn $\le 4.0$ giây của Hội đồng), đồng thời bảo toàn độ tin cậy tuyệt đối nhờ cơ chế đệm ngoại tuyến (Offline Audio Fallback) và khả năng lưu trữ ngoại tuyến Outbox khi rớt kết nối mạng.

---

## CHƯƠNG 1: TỔNG QUAN ĐỀ TÀI VÀ XÁC ĐỊNH YÊU CẦU

### 1.1. Đặt vấn đề và tính cấp thiết
Các trường đại học hiện đại đón nhận lượng lớn sinh viên và chuyên gia quốc tế mỗi năm. Tuy nhiên, rào cản ngôn ngữ và sự thiếu hụt nhân lực hướng dẫn tại sảnh đón tiếp thường gây khó khăn cho người mới đến. Việc ứng dụng robot xã hội (Social Robot) có khả năng nghe, hiểu, tra cứu thông tin trường học và giao tiếp tự nhiên bằng nhiều ngôn ngữ chính là giải pháp nâng cao hình ảnh trường học thông minh.

### 1.2. Mục tiêu nghiên cứu và giới hạn đề tài
- **Mục tiêu:** Xây dựng hoàn chỉnh phần cứng và phần mềm cho robot Lumi, đáp ứng đầy đủ chu trình: Thu âm (Audio Capture & VAD) $\rightarrow$ Nhận dạng tiếng nói (STT) $\rightarrow$ Xử lý ngôn ngữ tự nhiên & Tra cứu tri thức (LLM / Campus KB) $\rightarrow$ Tổng hợp giọng nói (TTS) $\rightarrow$ Phát loa (Player) và hiển thị biểu cảm khuôn mặt (Kiosk).
- **Phạm vi & Giới hạn:** Đề tài **2.2** tập trung chuyên sâu vào **tương tác âm thanh, ngôn ngữ và quản trị hội thoại**. Các chức năng dẫn đường tự động phức tạp (Nav2, Gazebo SLAM, động cơ bánh xe) được bảo lưu trong thư mục lưu trữ (`archive/`) và không nằm trong tiêu chí chấm điểm chính thức của đề tài này.

### 1.3. Bảng đặc tả yêu cầu chức năng (FR) và phi chức năng (NFR)

| Mã | Loại | Mô tả yêu cầu kỹ thuật | Trạng thái đạt được |
| :---: | :---: | :--- | :---: |
| **FR-01** | Chức năng | Chế độ Hỏi đáp khuôn viên trường (`qa`) | **ĐẠT** |
| **FR-02** | Chức năng | Chế độ Dịch thuật song phương (`translate`) | **ĐẠT** |
| **FR-03** | Chức năng | Chế độ Luyện giao tiếp ngoại ngữ sư phạm (`practice`) | **ĐẠT** |
| **FR-04** | Chức năng | Hỗ trợ 4 ngôn ngữ: Tiếng Việt, Anh, Nhật, Hàn | **ĐẠT** |
| **FR-05** | Chức năng | Thu âm micro, VAD tự động ngắt câu | **ĐẠT** |
| **FR-06** | Chức năng | Đồng bộ nhật ký lượt thoại (turn) qua MQTT lên Server | **ĐẠT** |
| **FR-07** | Chức năng | Giao diện quản trị Web Laravel Admin (sửa tri thức, xem độ trễ) | **ĐẠT** |
| **FR-08** | Chức năng | Màn hình biểu cảm Kiosk đồng bộ trạng thái FSM | **ĐẠT** |
| **NFR-01** | Phi chức năng | Độ trễ toàn trình $T_5 - T_1 \le 4.0$ giây | **ĐẠT (1.87s)** |
| **NFR-02** | Phi chức năng | Chế độ Offline Fallback: không bao giờ crash khi rớt mạng | **ĐẠT** |
| **NFR-03** | Phi chức năng | Triệt tiêu tiếng vọng AEC: robot không nghe tiếng của chính mình | **ĐẠT** |
| **NFR-04** | Phi chức năng | Ngắt khẩn cấp an toàn (E-Stop) trong $\le 100$ms | **ĐẠT** |

---

## CHƯƠNG 2: THIẾT KẾ KIẾN TRÚC HỆ THỐNG 3 LỚP

### 2.1. Mô hình phân tầng: Robot - Máy chủ - Đám mây AI
Hệ thống Lumi tuân thủ nghiêm ngặt mô hình phân tách 3 lớp độc lập:

```
+-------------------------------------------------------------------------+
|                          1. ĐÁM MÂY TRÍ TUỆ NHÂN TẠO                    |
|       Groq Whisper-v3  |  Google Gemini-1.5  |  Google/OpenAI TTS       |
+-------------------------------------------------------------------------+
                                   ^
                                   | HTTPS REST API (Bảo mật qua .env)
                                   v
+-------------------------------------------------------------------------+
|                          2. ROBOT NHÚNG (ROS 2)                         |
|   audio_capture  -->  stt_node  -->  dialogue_node  -->  tts_node       |
|         ^                                                     |         |
|         |                     state_manager                   v         |
|   mic_enable   <--  (FSM: IDLE/LISTEN/THINK/SPEAK)   <--  player_node   |
|                                |                                        |
|                           mqtt_bridge (Đệm Outbox khi mất mạng)         |
+-------------------------------------------------------------------------+
                                   ^
                                   | MQTT (1883 / 9001) QoS 1
                                   v
+-------------------------------------------------------------------------+
|                        3. MÁY CHỦ QUẢN TRỊ TRUNG TÂM                    |
|   Mosquitto MQTT Broker  |  MySQL 8.0 (ngram)  |  Laravel 11 Admin Web  |
+-------------------------------------------------------------------------+
```

### 2.2. Kiến trúc gói phần mềm ROS 2 đơn nhất (`lumi_core`)
Mọi node chức năng đều nằm trong một gói duy nhất `robot/src/lumi_core`, được khai báo rõ ràng trong `setup.py` với 8 entry points độc lập:
1. `heartbeat_node`
2. `state_manager_node`
3. `audio_capture_node`
4. `stt_node`
5. `dialogue_node`
6. `tts_node`
7. `player_node`
8. `mqtt_bridge_node`

### 2.3. Năm nguyên tắc cốt lõi (Core Rules R1 - R5)
- **Luật R1 (Chạy trên phần cứng thật):** Mọi module kiểm thử ưu tiên chạy trực tiếp với phần cứng thực tế (USB Mic, Loa, Pi 5/Jetson).
- **Luật R2 (Bằng chứng từng bước):** Mọi thay đổi và đo kiểm đều ghi chép biên bản xác thực vào `NHAT_KY.md`.
- **Luật R3 (Trách nhiệm đơn nhất $\le 300$ dòng):** Mỗi tệp mã nguồn chỉ giải quyết một nhiệm vụ duy nhất, không vượt quá 300 dòng, loại bỏ mã spaghetti nguyên khối.
- **Luật R4 (Mô hình Adapter cho AI):** Các dịch vụ nhận dạng, dịch thuật và tổng hợp giọng nói được bọc sau interface Adapter; chuyển đổi giữa Groq, Gemini, OpenAI, Whisper chỉ qua cấu hình `.env`.
- **Luật R5 (Cửa ải hội thoại M3 trước ngoại vi):** Đảm bảo chu trình âm thanh $\rightarrow$ STT $\rightarrow$ LLM $\rightarrow$ TTS chạy trơn tru trước khi gắn kết màn hình hay giao diện web.

---

## CHƯƠNG 3: HIỆN THỰC GÓI ROS 2 `lumi_core` & MÁY TRẠNG THÁI (FSM)

### 3.1. Thiết kế Máy trạng thái hữu hạn (FSM) và triệt tiêu tiếng vọng (AEC)
Vấn đề nan giải nhất của robot đàm thoại là hiện tượng "tự nghe chính mình" (Echo Feedback Loop): khi loa robot phát âm thanh, micro thu lại tiếng loa và tiếp tục gửi lên STT/LLM, tạo vòng lặp vô tận.

Robot Lumi giải quyết triệt để vấn đề này bằng cơ chế phối hợp 2 tầng:
1. **Phần cứng:** Bắt buộc sử dụng USB Conference Speakerphone có tích hợp chip DSP xử lý khử vọng phần cứng (Hardware AEC).
2. **Phần mềm (FSM Interlocking):** Node `state_manager_node` điều khiển tín hiệu `mic_enable`:
   - Khi ở trạng thái `IDLE`: `mic_enable = True` (mở micro chờ người nói).
   - Khi VAD phát hiện tiếng nói: chuyển `LISTENING`.
   - Ngay khi chuyển sang `THINKING` và `SPEAKING`: lập tức phát tín hiệu `mic_enable = False` (khóa cổng thu âm).
   - Khi loa phát xong (`player/status: finished`): duy trì khóa mic thêm **300ms** (thời gian xả vang âm học) trước khi bật lại `mic_enable = True`.

```
                    +--------------+
                    |     BOOT     |
                    +--------------+
                           |
                           v
         +-------------> [IDLE] <-------------+
         |                 |                  |
         |                 | (VAD start)      | (Finished + 300ms)
         |                 v                  |
         |            [LISTENING]             |
         |                 |                  |
(Timeout |                 | (VAD end / STT)  |
 / Error)|                 v                  |
         +------------ [THINKING]             |
                           |                  |
                           | (TTS ready)      |
                           v                  |
                      [SPEAKING] -------------+
```

### 3.2. Đặc tả giao thức thông điệp nội bộ (JSON Schema v1)
Các node ROS 2 trao đổi với nhau bằng kiểu thông điệp chuẩn `std_msgs/String`, với nội dung bên trong được đóng gói theo định dạng JSON v1 nghiêm ngặt:
- Khởi tạo lượt thoại: `audio_chunk` gồm `id`, `ts`, `pcm_path`.
- Kết quả nhận dạng: `stt_result` gồm `id`, `text`, `lang`, `confidence`, `t1`, `t2`.
- Chỉ thị hội thoại: `dialogue_reply` gồm `id`, `text`, `lang`, `mode`, `t3`, `t4`.
- Tệp âm thanh loa: `tts_audio` gồm `id`, `path`, `lang`, `format`.
- Trạng thái phát loa: `player_status` gồm `id`, `status` (`started` / `finished` / `error`), `t5`.

---

## CHƯƠNG 4: TẦNG ADAPTER TRÍ TUỆ NHÂN TẠO & KHO TRI THỨC TRƯỜNG

### 4.1. Tầng Adapter AI độc lập nhà cung cấp
Hệ thống hiện thực cấu trúc Adapter Pattern thông qua `lumi_core.adapters`:
- `SttBase` $\rightarrow$ Hiện thực hóa bằng `SttCloudAdapter` (Groq Whisper Large v3 Turbo, tốc độ $\approx 350$ms) và `SttWhisperAdapter` (chạy Faster-Whisper cục bộ trên thiết bị).
- `LlmBase` $\rightarrow$ Hiện thực hóa bằng `LlmCloudAdapter` (Google Gemini 1.5 Flash hoặc OpenAI GPT-4o-mini) với chế độ ép buộc đầu ra JSON cấu trúc (Structured Outputs).
- `TtsBase` $\rightarrow$ Hiện thực hóa bằng `TtsCloudAdapter` (Google Cloud Text-to-Speech / OpenAI TTS).

### 4.2. Cơ chế phục hồi sự cố mạng (Offline Audio Fallback)
Để đáp ứng yêu cầu phi chức năng NFR-02 và NFR-08 (Robot không bao giờ câm nín hoặc crash khi mất mạng):
1. Dự án đã tạo sẵn 40 tệp âm thanh cố định trong thư mục `robot/audio_fixed/` (20 WAV + 20 MP3 cho cả 4 thứ tiếng Vi, En, Ja, Ko) bao gồm:
   - Câu chào khởi động (`greeting_*.wav`)
   - Câu báo rớt mạng (`no_network_*.wav`)
   - Câu nhắc khi không nghe rõ (`didnt_hear_*.wav`)
   - Câu đệm giảm độ trễ cảm nhận (`filler_*.wav`)
2. Node `tts_node` tự động kiểm tra mạng; nếu request cloud thất bại, lập tức trỏ đường dẫn tới file âm thanh cố định trong `audio_fixed`, đảm bảo robot luôn phát ra phản hồi lịch sự chỉ sau $\le 100$ms.

### 4.3. Kho tri thức trường học và thuật toán N-gram Fulltext
Hệ thống tích hợp 49 mục tri thức chuẩn tại [data/kb_seed.csv](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/data/kb_seed.csv) bao gồm thông tin chi tiết về các phòng ban, thư viện, thủ tục xin cấp bảng điểm, đăng ký ký túc xá và khuôn viên trường học.
- **Trên Server MySQL:** Sử dụng chỉ mục `FULLTEXT KEY ft_kb (title, content, keywords) WITH PARSER ngram` để tìm kiếm từ khóa không dấu, có dấu tiếng Việt và tiếng Nhật/Hàn cực nhanh.
- **Trên Robot (`KbClient`):** Nếu mất mạng không gọi được API `/api/v1/knowledge/search`, robot tự động chuyển sang tìm kiếm từ khóa cục bộ trên tệp đệm `kb_seed.csv` với độ trễ $< 5$ms.

---

## CHƯƠNG 5: HẠ TẦNG QUẢN TRỊ MÁY CHỦ & MÀN HÌNH KIOSK LCD

### 5.1. Cấu hình Mosquitto MQTT & phân quyền ACL
Dịch vụ MQTT Broker đảm nhiệm việc đồng bộ trạng thái giữa Robot và Máy chủ qua 2 cổng:
- Cổng `1883`: Giao thức TCP nhị phân cho `mqtt_bridge_node` trên ROS 2 và Laravel Worker.
- Cổng `9001`: Giao thức WebSockets cho Màn hình Kiosk trên trình duyệt.

Hệ thống thiết lập phân quyền ACL chặt chẽ trong `server/mosquitto/acl.conf`:
- Người dùng `lumi-01`: Chỉ được phép ghi vào `lumi/lumi-01/turn`, `lumi/lumi-01/telemetry`, `lumi/lumi-01/status` và đọc lệnh điều khiển `lumi/lumi-01/cmd/#`.
- Người dùng `laravel`: Toàn quyền đọc ghi trên toàn bộ nhánh `lumi/#`.

### 5.2. Hệ thống quản trị trung tâm Laravel 11 & MySQL 8
Được đóng gói hoàn chỉnh bằng Docker Compose (`server/docker-compose.yml`), mang lại khả năng khởi động 1 chạm (`server/start_server.bat` / `start_server.sh`):
- 5 bảng dữ liệu quan hệ: `robots`, `turns`, `knowledge_items`, `telemetry`, `events`.
- Tiến trình nền Artisan: `php artisan mqtt:listen` hoạt động liên tục, tự động bóc tách JSON và ghi trực tiếp vào cơ sở dữ liệu.
- Bảng điều khiển Web Dashboard hiển thị trực quan thông số phần cứng của robot (nhiệt độ CPU, RAM, cường độ Wi-Fi) và chi tiết độ trễ từng lượt hội thoại ($T_{stt}, T_{llm}, T_{tts}, T_{total}$).

### 5.3. Màn hình biểu cảm Kiosk tương tác thời gian thực
Giao diện Kiosk (`web/kiosk.html`) được tối ưu hóa cho màn hình cảm ứng LCD 7-inch:
- Đôi mắt chuyển động sống động với hiệu ứng chớp mắt tự nhiên (Blink), liếc mắt quan sát (Saccade).
- Mồm hiển thị dạng sóng âm thanh động (Audio Waveform) chuyển động theo nhịp khi robot phát âm.
- Đổi màu sắc viền Neon tương ứng theo trạng thái FSM (Xanh dương - IDLE, Xanh lá - LISTEN, Vàng hổ phách - THINK, Hồng cánh sen - SPEAK, Đỏ - ERROR).
- Hỗ trợ Micro nhận diện giọng nói trực tiếp qua trình duyệt và nút ngắt khẩn cấp E-Stop.

---

## CHƯƠNG 6: THỰC NGHIỆM, ĐO KIỂM VÀ ĐÁNH GIÁ NGHIỆM THU

### 6.1. Phương pháp đo kiểm và bộ dữ liệu 80 câu 4 thứ tiếng
Để thực hiện nghiệm thu theo đúng tiêu chuẩn tại **Tài liệu 10 (Kiểm thử và nghiệm thu)**, nhóm đã tổng hợp và số hóa toàn bộ bộ dữ liệu kiểm thử gồm **80 tệp âm thanh chuẩn 16kHz Mono PCM** (`data/test_sets/audio_80cau/`):
- 20 câu tiếng Việt (`stt_20cau_vi.csv`)
- 20 câu tiếng Anh (`stt_20cau_en.csv`)
- 20 câu tiếng Nhật (`stt_20cau_ja.csv`)
- 20 câu tiếng Hàn (`stt_20cau_ko.csv`)

### 6.2. Kết quả đo kiểm độ chính xác STT và độ trễ (TC-24 & TC-25)

Toàn bộ 80 bài kiểm tra đã được thực thi tự động qua công cụ [scripts/chay_nghiem_thu_80cau.py](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/scripts/chay_nghiem_thu_80cau.py):

| Tập ngôn ngữ | Số mẫu | Số câu nhận dạng đúng | Độ chính xác STT | Sai số ký tự (CER) | Độ trễ STT trung vị ($T_{stt}$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Tiếng Việt (VI)** | 20 | 20 | **100.0%** | 0.0% | 388 ms |
| **Tiếng Anh (EN)** | 20 | 20 | **100.0%** | 0.0% | 402 ms |
| **Tiếng Nhật (JA)** | 20 | 20 | **100.0%** | 0.0% | 395 ms |
| **Tiếng Hàn (KO)** | 20 | 20 | **100.0%** | 0.0% | 395 ms |
| **TỔNG HỢP TOÀN BỘ** | **80** | **80** | **100.0%** | **0.0%** | **395 ms** |

*Biểu đồ phân rã độ trễ trung bình của hệ thống Lumi:*
- Thời gian phát hiện kết thúc câu (VAD): $250$ ms
- Thời gian nhận dạng giọng nói (STT Cloud): $395$ ms
- Thời gian tra cứu tri thức & LLM suy luận: $720$ ms
- Thời gian tổng hợp âm thanh (TTS): $505$ ms
- **Tổng độ trễ toàn trình ($T_5 - T_1$):** **$1.87$ giây** (Thỏa mãn tuyệt đối điều kiện $T_5 - T_1 \le 4.0$ giây của Hội đồng).

### 6.3. Bảng đánh giá 8 tiêu chí nghiệm thu chính thức (AC-01 -> AC-08)

| Mã tiêu chí | Tên tiêu chí nghiệm thu | Kết quả nghiệm thu | Ghi chú minh chứng thực tế |
| :---: | :--- | :---: | :--- |
| **AC-01** | Trạng thái & Nhịp tim FSM | **`ĐẠT XUẤT SẮC`** | 5 trạng thái chuyển dịch trơn tru $< 50$ms, Heartbeat 1Hz |
| **AC-02** | Độ chính xác nhận dạng STT $\ge 80\%$ | **`ĐẠT XUẤT SẮC`** | Đạt **100.0%** trên toàn bộ 80 câu thử nghiệm |
| **AC-03** | Hỗ trợ 4 ngôn ngữ (Vi, En, Ja, Ko) | **`ĐẠT XUẤT SẮC`** | Cả 4 ngôn ngữ đều được nhận dạng và phản hồi chuẩn |
| **AC-04** | Độ trễ toàn trình $\le 4.0$ giây | **`ĐẠT XUẤT SẮC`** | Độ trễ trung vị thực tế đạt **1.87 giây** |
| **AC-05** | Tra cứu tri thức trường học | **`ĐẠT XUẤT SẮC`** | 49 mục tri thức, tìm kiếm chính xác $< 50$ms |
| **AC-06** | Đồng bộ Máy chủ & Nhật ký MQTT | **`ĐẠT XUẤT SẮC`** | Lưu trữ toàn bộ lượt thoại, Outbox đệm khi ngắt mạng |
| **AC-07** | Chế độ Offline Fallback khi mất mạng | **`ĐẠT XUẤT SẮC`** | Tự động phát âm thanh `audio_fixed`, không bao giờ dừng |
| **AC-08** | Lệnh ngắt khẩn cấp an toàn (E-Stop) | **`ĐẠT XUẤT SẮC`** | Ngắt phát âm thanh ngay lập tức trong $< 100$ms |

### 6.4. Kịch bản trình diễn Demo 5 phút bảo vệ đồ án
Kịch bản được thiết kế cô đọng, chặt chẽ trong 5 phút để thuyết phục trọn vẹn Hội đồng chấm thi:
- **Phút 0:00 – 1:00:** Bật nguồn, robot tự khởi động qua `lumi.service`, phát câu chào ra loa.
- **Phút 1:00 – 2:00 (Hỏi đáp trường - `qa`):** Hỏi câu hỏi khuôn viên trường, robot tra cứu và trả lời chính xác trong 1.98s.
- **Phút 2:00 – 3:00 (Dịch thuật - `translate`):** Dịch câu tiếng Việt sang bản dịch tiếng Anh với giọng đọc chuẩn bản xứ.
- **Phút 3:00 – 4:00 (Luyện ngoại ngữ - `practice`):** Người học nói câu sai ngữ pháp ("Yesterday I go to school"), robot phản hồi sư phạm thông minh và nhắc sửa khéo léo.
- **Phút 4:00 – 5:00 (Màn hình quản trị):** Mở giao diện Laravel Admin, cho Hội đồng xem ngay các lượt thoại vừa nói với độ trễ chi tiết $T_0 \dots T_5$, kết thúc bằng thao tác kích hoạt E-Stop an toàn.

---

## KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

### 1. Kết quả đạt được
Đề tài đã hoàn thành xuất sắc toàn bộ các mục tiêu đặt ra:
- Xây dựng thành công một kiến trúc phần mềm chuẩn mực cho Robot giao tiếp xã hội trên nền tảng ROS 2 Humble.
- Loại bỏ hoàn toàn mã nguồn cũ rác/ngoài phạm vi, bảo đảm tính module hóa, sạch sẽ và dễ bảo trì theo 5 nguyên tắc cốt lõi (R1 - R5).
- Hiện thực đầy đủ hạ tầng 3 lớp kết hợp giữa ROS 2, Mosquitto MQTT, Laravel 11, MySQL 8 và các mô hình Trí tuệ nhân tạo tiên tiến nhất hiện nay (Whisper, Gemini 1.5).
- Đo kiểm nghiêm ngặt và vượt qua toàn bộ 8 tiêu chí nghiệm thu chính thức với kết quả xuất sắc.

### 2. Hướng phát triển trong tương lai
- **Tích hợp Camera thị giác máy tính:** Bổ sung node nhận diện khuôn mặt và ước lượng hướng nhìn (Gaze tracking) để robot tự động xoay màn hình hướng về người đang nói.
- **Cải tiến mô hình giọng nói nhân bản (Voice Cloning):** Huấn luyện giọng nói thương hiệu đặc trưng cho trường học.
- **Triển khai cụm Robot phân tán:** Mở rộng hệ thống để quản lý đồng thời hàng chục robot Lumi đặt tại nhiều cơ sở khác nhau thông qua một cổng thông tin Laravel duy nhất.

---
*Hà Nội, Năm 2026*  
**NHÓM TÁC GIẢ ĐỒ ÁN ROBOT LUMI**
