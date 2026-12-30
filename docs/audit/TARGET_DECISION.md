# Chốt Kiến Trúc Mục Tiêu — `TARGET_DECISION.md` (Phase A4)

- **Mốc chuẩn kiến trúc (`FACT`):** **`HEAD = 40e588d`** (`40e588dbfae86bc45d130d4c473f7301bf317d7b`, nhánh `chore/cleanup-standardize`).
- **Chế độ thực thi Phase A4:** **READ-ONLY 100%** (chỉ chốt quyết định kiến trúc, tuyệt đối không sửa code, JSON, UI, test hay DB; **không tự sinh Prompt triển khai B**).
- **Đầu vào duy nhất:** `docs/audit/DECISION_AUDIT.md` (A1), `docs/audit/FEATURE_INVENTORY.md` (A2), `docs/audit/DEPENDENCY_MAP.md` (A3), `docs/audit/TEST_ACCEPTANCE.md` (A3).
- **5 Điều kiện bắt buộc để một mục được xếp `DO` (Mục 4.3 `PROMPT A`):**
  1. Có bằng chứng `FACT` trực tiếp bằng `file:line` / lệnh từ A1, A2, A3 trên `HEAD = 40e588d`.
  2. Phân tích dependency tại A3 xác nhận `ISOLATED` (hoặc đã tách sạch phần `COUPLED_TO_CORE`), không còn `UNKNOWN`.
  3. Có lộ trình rollback tường minh theo từng commit độc lập (`git revert <commit>` hoặc khôi phục từ `_backup_phase1/`).
  4. Không dựa trên bất kỳ giả định chưa xác minh nào — đặc biệt **bác bỏ giả định "mạng cô lập"**: mô hình thực tế đã xác nhận là **Robot (Raspberry Pi) và Laptop kết nối qua mạng LAN/Wi-Fi trường**.
  5. Bảo toàn tuyệt đối baseline kiểm thử trong `docs/audit/TEST_ACCEPTANCE.md` (không tính `skipped` là `passed`).

---

## 0. Cập Nhật Quyết Định Mặc Định Mới (Tối Ưu Giao Diện & Chế Độ Demo Nội Bộ LAN — 2026-12-16)

*(Hai quyết định mặc định mới dưới đây được Chủ dự án phê duyệt trực tiếp tại phiên làm việc ngày `2026-12-16`, điều chỉnh/bổ sung các mục giao diện trước đó nếu có xung đột):*

| # | Quyết định cập nhật | Quyết định | Phạm vi thực thi & Bảo toàn lõi | Rủi ro & Rollback |
|---|---|---|---|---|
| **0.1** | **Bỏ mục `Danh bạ trường` khỏi giao diện mặc định (`UI-1`)** | **`DO`** | Gỡ nút sidebar `#navDirectoryBtn`, view tĩnh `#directoryStage` (13 địa điểm HPC, bộ lọc nhóm, tìm kiếm danh bạ), entry Command Palette `v_directory`, CSS `.lumi-dir-page-*`, URL `?view=directory` trong `web/sitemap.xml`, và đổi gợi ý `01` ở màn Hội thoại AI sang hỏi trực tiếp qua Chat/RAG (`Hỏi Lumi vị trí phòng A2-102`). **BẢO TOÀN 100% (`KEEP`):** `lumi_os/ai/campus_kb.py`, `data/kb_seed.csv`, `/api/rag/*`, `/api/chat/*`, `/api/robot/nav_destinations`, `path_planner.py`, `sim3d_bridge.py` và toàn bộ test RAG/campus knowledge. | Rollback: `git revert <commit_UI_1>`. Giữ nguyên `.lumi-dir-card` vì đang dùng cho thẻ lịch sử phiên hội thoại. |
| **0.2** | **Bỏ ô nhập `ADMIN_TOKEN` trong modal Quản trị `#adminModalBackdrop` cho chế độ demo nội bộ LAN (`UI-2`)** | **`DO`** | *(Điều chỉnh phần UI Gate của mục `#4b` cho chế độ demo nội bộ LAN)*: Gỡ cụm `#adminTokenControls` (badge `Chưa xác thực`, ô `Nhập ADMIN_TOKEN (.env)`, nút `Hiện`, nút `Xác thực`) khỏi modal Quản trị; giữ nguyên nút `Đóng` và đủ 6 tab quản trị; cho phép request quản trị nội bộ từ UI local/LAN truy cập trực tiếp mà không mở công khai ra Internet. **BẢO TOÀN 100% (`KEEP`):** `lumi_os/runtime/flight_recorder.py`, `.env.example` (`ADMIN_TOKEN=`), helper bảo mật nội bộ; ghi rõ cảnh báo chỉ dùng cho LAN nội bộ trong `README.md` và `PROJECT_LUMI.md`. | Rollback: `git revert <commit_UI_2>`. Không triển khai public Internet nếu chưa bật lại xác thực. |

---

## 1. Bảng Quyết Định Cuối Cùng (`DO` / `DO_NOT` / `DEFER`)

| # | Quyết định kiến trúc | Quyết định A4 | Căn cứ từ A1 / A2 / A3 (`HEAD = 40e588d`) | Rủi ro & Rollback |
|---|---|---|---|---|
| **1** | Đổi tên `tb3_avoid/` → `simulation/` *(giữ nguyên tên package ROS 2 `tb3_avoid` bên trong)* | **`DO`** *(đã thực thi ở `4dcaa67`, giữ nguyên trạng thái hiện tại)* | **[A1 #2, A3 §1.1–1.2]** `simulation/package.xml:4`, `setup.py:5`, `setup.cfg:2,4` giữ `tb3_avoid`; `lumi_os/paths.py:15,23-25` & `conftest.py:15` nối `sys.path`; 19 dòng `from tb3_avoid...` và `real_hardware_bringup.launch.py:99` tương thích hoàn toàn. | Cấm đổi `<name>tb3_avoid</name>`. Cần kiểm chứng thêm `colcon build` trên máy có ROS 2 Humble (`UNKNOWN` ngoài sandbox). Rollback: tag `baseline-before-cleanup` (`6c74c41`). |
| **2** | Đổi tên `server/` (root) → `infra/` *(giữ `lumi_os/server/`)* | **`DO`** *(đã thực thi ở `4dcaa67`, giữ nguyên)* | **[A1 #3, A3 §1.1]** `ISOLATED`: `0` import Python từ `lumi_os/` sang `infra/`; toàn bộ mount trong `infra/docker-compose.yml:11,33,50-51,83,114-116` và 2 file test đã đồng bộ. | Rollback: `git revert 4dcaa67`. |
| **3** | Xóa `legacy_standalone/` | **`DO`** *(đã thực thi ở `4dcaa67`, giữ nguyên)* | **[A1 #1, A3 §1.1]** `ISOLATED`: `42` tham chiếu trên `6c74c41` đã chuyển hết sang `lumi_os.*`; trên `40e588d` còn `0` tham chiếu ngoài `docs/`. | Rollback: tag `baseline-before-cleanup` (`6c74c41`). |
| **4a** | Xóa/bỏ `lumi_os/runtime/provider_vault.py` *(theo giả định cũ "file mã hóa")* | **`DO_NOT`** *(giữ nguyên `provider_vault.py`; `token/rotate` đã xóa ở `40e588d`)* | **[A1 #4 & #6, A3 §2]** `provider_vault.py` có `0` hàm mã hóa (chỉ đọc/ghi nguyên tử `.env` plaintext + che khóa + probe provider) và là `COUPLED_TO_CORE` (`app.py:215`, `runtime/__init__.py:13`, `auto_qa.py:799`, 2 tests). | Xóa sẽ làm sập `lumi_os.server.app`. Đưa vào **Danh sách bảo vệ của Prompt B**. |
| **4b** | Khóa fallback cứng `ADMIN_TOKEN` cho môi trường mạng LAN trường | **`DO`** *(thực thi ở Prompt B bằng commit bảo mật riêng)* | **[A1 #5, A2 `F27`, A3 §2]** Tại `40e588d`, `lumi_os/server/app.py:269` fallback về chuỗi cố định `"lumi_demo_admin_token"` nếu `.env` thiếu biến, gây rủi ro chiếm quyền quản trị trên mạng Wi-Fi/LAN trường; giữ nguyên Auth Gate 1 lớp gọn tại `lumi-app.js:2675-2706` & `dialogue_1on1.html:1690`. | Rollback: `git revert <commit_auth>`. Phải đảm bảo fixture pytest truyền/khởi tạo token hợp lệ để không vỡ test. |
| **4c** | Tái định vị Mosquitto MQTT trên mạng LAN/Wi-Fi trường (Raspberry Pi ↔ Laptop): **Cấm** `allow_anonymous true` trên `0.0.0.0:1883,9001`; khôi phục xác thực MQTT user/password + ACL | **`DO_NOT`** để `allow_anonymous true` trên `0.0.0.0` / **`DO`** bật lại MQTT Auth + ACL ở Prompt B | **[A1 #7, A2 `F28`, A3 §2]** `infra/mosquitto/mosquitto.conf:5-11` và `infra/docker-compose.yml:7-9` đang mở ẩn danh `1883/9001` ra `0.0.0.0`. Bind `127.0.0.1` sẽ cắt kết nối Raspberry Pi ↔ Laptop; mở `allow_anonymous` trên LAN trường vi phạm điều kiện 4.3. Phải bật `allow_anonymous false`, `password_file` (từ mẫu `infra/mosquitto/passwd.example`) và khôi phục `acl_file` (`infra/mosquitto/acl.conf` từ `6c74c41`). | Rollback: `git revert <commit_mqtt>`. Đồng bộ biến `MQTT_USER`/`MQTT_PASSWORD` giữa Pi, `docker-compose.yml:65-66,96-97` và `.env.example`. |
| **5** | **Xóa từng ứng viên trong `FEATURE_INVENTORY.md`:** | *(Đánh giá độc lập từng dòng `5a`–`5k`)* | — | — |
| **5a** | — Xóa cổng Scira `:3000` (`GET /api/scira/status`, `POST /api/scira/search`, `SCIRA_SERVICE_URL`), **giữ nguyên `LiveWebSearchTool`** | **`DO`** *(thực thi ở Prompt B bằng commit riêng)* | **[A1 #8, A2 `F13/F14`, A3 §2]** Cổng `:3000` không tồn tại trong repo, `0` UI gọi `/api/scira/*`. Tách giữ nguyên `LiveWebSearchTool` bảo toàn `engine.py:1444,3897,3910` và `test_100_hyper_dimensions.py:320`, cập nhật danh sách test 400 ở `test_v10_new_features_and_hardening.py:130`. | Xử lý gọn 8 tệp code/test đang sửa dở trên working tree thành 1 commit chuẩn duy nhất ở Prompt B. Rollback: `git revert <commit_scira>`. |
| **5b** | — Xóa Weather (`GET /api/weather`, `LiveWeatherEngine`) | **`DEFER`** | **[A1 #9, A2 `F12`, A3 §2]** `COUPLED_TO_CORE`: UI `lumi-app.js:6572` gọi tự động khi khởi chạy, gắn `tools.py:682`, `engine.py`, `infra/mock_server.py:428` và 4 tệp test. | Chờ chốt kịch bản demo có Internet hay ngắt mạng hoàn toàn. |
| **5c** | — Xóa Briefing (`GET /api/briefing`, `DailyBriefingBuilder`) | **`DEFER`** | **[A1 #10, A2 `F09`, A3 §2]** `COUPLED_TO_CORE`: nằm chung `lumi_os/ai/quiz.py:605`, gắn `engine.py:713,1337`, `app.py:1593,3193`, `auto_qa.py` Suite 10 và 2 tệp pytest. | Không xóa ở Prompt B. |
| **5d** | — Xóa Media MP3 resolve/stream (`/api/media/resolve`, `/api/media/stream`, `#mp3PlayerBar`) | **`DO_NOT`** | **[A1 #11, A2 `F15`, A3 §2]** `COUPLED_TO_CORE` với giao diện chat `web/dialogue_1on1.html:1480,1514-1524,1556`, `lumi-app.js:184,478,493,558`, `media.py:265`, `yt-dlp` (`requirements.txt:27`) và `test_autonomous_runtime.py:780`. | Đưa vào **Danh sách bảo vệ của Prompt B**. |
| **5e** | — Bỏ Training Runs UI (`lumi-app.js:3820,4081` + `GET /api/training/runs`, `POST /api/training/run`), **giữ nguyên bảng DB** `TrainingRuns`/`TrainingRunCases` | **`DO`** *(thực thi ở Prompt B bằng commit riêng)* | **[A1 #12, A2 `F04`, A3 §2]** `ISOLATED` ở tầng UI & HTTP (`app.py:1932,2889`, `0` test HTTP gọi `/api/training/run*`). Giữ nguyên bảng SQLite trong `training.py:169,184` giúp không cần migration DB và giữ dữ liệu audit. | Rollback: `git revert <commit_training_runs_ui>`. Bắt buộc gỡ đồng bộ UI + 2 route và có test acceptance. |
| **5f** | — Xóa `web/assets/js/lumi-galaxy-webgl.js` | **`DO_NOT`** | **[A1 #13, A2 `F26`, A3 §2]** `COUPLED_TO_CORE`: được `web/assets/js/lumi-scenes.js:1784-1825,1963,2211` gọi trực tiếp cho cảnh `milky-galaxy`, nạp ở `dialogue_1on1.html:1756` và kiểm tra ở `scripts/deploy_verify.py:71`. | Đưa vào **Danh sách bảo vệ của Prompt B**. |
| **5g** | — Xóa `data/test_sets/audio_80cau/` (`80` file `.wav`, `7.8M`) | **`DO_NOT`** | **[A1 #14, A2 `F29`, A3 §2]** Dữ liệu gốc đánh giá đồ án (`KET_QUA_NGHIEM_THU_80_CAU.md`), `scripts/setup_audio_assets.py` chỉ tạo `robot/audio_fixed/` và không tái tạo được 80 file này. | Đưa vào **Danh sách bảo vệ của Prompt B**. |
| **5h** | — Xóa/sửa nhánh Vbee/FPT TTS trong `speech.py` | **`DO_NOT`** | **[A1 #15, A2 `F06`, A3 §2]** `edge_neural` đã là mặc định (`config/audio_params.json:46,141`); Vbee/FPT vốn đã là optional fallback/so sánh khi có API key. | Đưa vào **Danh sách bảo vệ của Prompt B** (chỉ ghi chú rõ tính chất optional trong tài liệu/config). |
| **5i** | — Xóa Face tracker (`GET/POST /api/robot/face_tracker`) | **`DEFER`** | **[A1 #16, A2 `F22`, A3 §2]** `UNKNOWN` phần cứng: có cấu hình `config/hardware_pins.yaml:6,13` (GPIO 12/13) & `hardware_hal_node.py`, nhưng chưa xác minh thực tế robot Raspberry Pi có lắp cụm servo pan/tilt hay không; đang gắn `lumi-sensors-hub.js:935` và 2 tests. | Không xóa route/UI/test và không nối `ROS2_HW_CLIENT.send_servo` ở giai đoạn này. |
| **5j** | — Xóa Laravel Admin + MySQL 8 Fleet sync (`infra/laravel-admin/`, `infra/sql/schema.sql`, `OutboxSyncWorker`) | **`DO_NOT`** | **[A1 #17, A2 `F28`, A3 §2]** `COUPLED_TO_CORE` với yêu cầu đồ án **FR-07** (`BAO_CAO_DO_AN_CHINH_THUC.md:77,278`), `training.py:466,502`, `app.py:216,875,3858`, `kiem_tra_toan_dien.py:89` và 5 tệp test. | Đưa vào **Danh sách bảo vệ của Prompt B**. |
| **5k** | — Xóa 16 route không có caller tĩnh (`7` route `UNKNOWN` động như `/api/camera/*`, `/api/robot/choreography`, `GET /api/routines,missions,learned_facts,face_tracker` + `9` route `DEAD_CODE` tĩnh như `capabilities/*`, `gestures`, `expression_profiles`, `quiz` HTTP...) | **`DEFER`** | **[A2 §2, A3 §2 & §3.2]** Chưa đủ bằng chứng xác minh động rằng ROS 2, USB/CSI camera trên Pi, Laravel (`routes/api.php:21`), Postman hay kịch bản demo bảo vệ đồ án không gọi tới. | Giữ nguyên, không xóa mù. |
| **6** | Gộp 3 nhóm **Learning Studio / Live Interpreter / Guided Tours** | **`DEFER`** | **[A1 #18–#20, A3 §2]** Cả 3 nhóm đều `COUPLED_TO_CORE`: `pedagogy.py:16,588` trộn `HardwareSafetyGuardrail` & `RobotChoreographyEngine`; `quiz.py:605` trộn `DailyBriefingBuilder`; `translator_and_coach.py:915` trộn Study Coach; `nav_tour` (`app.py:521,3862,4073`) gắn khóa an toàn E-STOP. | Vi phạm điều kiện 4.3 nếu gộp khi chưa tách domain Robotics/Safety. |
| **7** | Xóa `lumi_os/ai/signature_engines.py` | **`DO_NOT`** | **[A1 #21, A3 §2]** `COUPLED_TO_CORE`: bị `hybrid_rag.py:37,985` (`_is_unsafe_or_secret`), `engine.py:87`, `app.py:80,1605`, `lumi-app.js:5353`, `auto_qa.py:1250` và `test_v11:269` phụ thuộc trực tiếp. | Đưa vào **Danh sách bảo vệ của Prompt B**. |
| **8** | Chuẩn hóa `config/audio_params.json` 5 ngôn ngữ | **`DO`** *(thực thi ở Prompt B bằng commit config riêng + test schema/loader + rollback JSON)* | **[A1 §3.1, A2 `F06`]** **[FACT]** Trên `40e588d`, `config/audio_params.json:1-158` đã có sẵn `audio_io` (`:2-9`), `tts_engine_priority`/`stt_engine_priority_*` (`:46-63`) và khối `ja` (`:95-100,148`). Chỉ bổ sung khai báo metadata tường minh (`default_language: "vi"`, `supported_languages: ["vi","en","zh","ko","ja"]`, ghi chú optional cho Vbee/FPT) và siết validator 5 ngôn ngữ tại `app.py:2924-2926` + unit test loader, không đổi khóa cũ. | Rollback: `git revert <commit_audio_cfg>` hoặc khôi phục từ `_backup_phase1/audio_params.json`. |
| **9** | **Đánh giá từng mục trong 18 đề xuất P0 / P1 / P2:** | *(Đánh giá độc lập từng dòng `9.1`–`9.18`)* | — | — |
| **9.1** | `P0 #1` — **Human Handoff** (`POST/GET /api/handoff`, SQLite `HandoffTickets`, `web/assets/js/lumi-handoff.js`) | **`DO`** | **[A1 §2, A2 `F30`]** `0` code trùng, cô lập hoàn toàn trên bảng SQLite mới & module JS riêng, 100% offline, zero external dependency, hỗ trợ gọi nhân viên trực trên Chat/Kiosk. | Rollback: `git revert <commit_handoff>`. |
| **9.2** | `P0 #2` — Confidence-aware refusal (`hybrid_rag.py`) | **`DEFER`** | **[A1 §2]** `hybrid_rag.py:1243,1369,1406` & `engine.py:2299,2685` đã có ngưỡng `0.08 / 0.28 / 0.25`. Chạm trực tiếp lõi `hybrid_rag.py` & prompt nên không thực thi ở đợt này. | Không chạm lõi RAG ở Prompt B. |
| **9.3** | `P0 #3` — Structured Answer Cards (`answer_cards.py`) | **`DEFER`** | **[A1 §2]** `engine.py:518,1435,1467,2246,7496` đã trả `INFO_CARD` và `SEARCH_RESULT_CARD`. Chạm lõi `engine.py`/card UI. | Không thực thi ở Prompt B đợt này. |
| **9.4** | `P0 #4` — Content Moderation (`moderation.py`) | **`DEFER`** | **[A1 §2]** `lumi_os/runtime/security.py:142,152,167` đã có `redact_pii`, `detect_prompt_injection`, `scrub_secrets`. Chạm lõi bảo mật nên giữ nguyên. | Không thực thi ở Prompt B đợt này. |
| **9.5** | `P0 #5` — **Accessibility Mode** (`web/assets/js/lumi-a11y.js`) | **`DO`** | **[A1 §2, A2 `F30`]** Module JS/CSS độc lập ở frontend (cỡ chữ lớn, vùng chạm ≥48px, chế độ ưu tiên giọng nói mở rộng trên `[data-contrast="sunlight"]` tại `lumi-design-system.css:122`), zero external dependency. | Rollback: `git revert <commit_a11y>`. |
| **9.6** | `P0 #6` — **Session Feedback** (`POST/GET /api/feedback`, SQLite `SessionFeedback` zero-PII) | **`DO`** | **[A1 §2, A2 `F30`]** `0` code trùng, bảng SQLite WAL riêng không thu thập PII, gắn gọn vào luồng kết thúc/reset phiên Chat & Kiosk. | Rollback: `git revert <commit_feedback>`. |
| **9.7** | `P0 #7` — **Offline Status Page** (`GET /api/system/offline_status` + đồng bộ `#heroTelemetryTag`) | **`DO`** | **[A1 §2 & §3.2, A2 `F01/F30`]** Endpoint read-only tổng hợp trạng thái sẵn sàng từ `supervisor.py:358` (`POST-08`), KB SQLite và kết nối LAN/Internet để cập nhật trung thực `#heroTelemetryTag` (`web/dialogue_1on1.html:1476`, hiện đang hardcode `"5 ngôn ngữ · Trực tuyến"`). | Rollback: `git revert <commit_offline_status>`. |
| **9.8** | `P1 #8` — Live Speech-to-Speech Interpreter | **`DEFER`** | **[A1 §2, A2 `F16/F18`]** Gắn chặt với quyết định gộp `#6` (`LiveInterpreterBridge` + `translator_and_coach.py`). | Chờ tách domain ở `#6`. |
| **9.9** | `P1 #9` — Guided Campus Tour | **`DEFER`** | **[A1 §2, A2 `F20`]** Đã có `/api/robot/nav_tour` (`app.py:4073`) & SDF worlds; phụ thuộc `#6`. | Chờ chốt phạm vi nâng cấp trên `nav_tour`. |
| **9.10** | `P1 #10` — Wayfinding to Phone via QR | **`DEFER`** | **[A1 §2]** Không có thư viện sinh QR trong `requirements.txt`. | Chờ duyệt thuật toán QR pure-JS hoặc thư viện. |
| **9.11** | `P1 #11` — Wake-word offline (`Porcupine` / `openWakeWord`) | **`DO_NOT`** | **[A1 §2]** Vi phạm quy tắc cấm tự thêm dependency ngoài `requirements.txt`; đã có lọc wake-word transcript ở `lumi-autonomous.js:46,388,576`. | — |
| **9.12** | `P1 #12` — **Safety Escalation Banner** (E-STOP → xác nhận đã ghi nhận & báo nhân viên trên UI/Kiosk) | **`DO`** | **[A1 §2, A2 `F19/F30`]** Tận dụng nguyên vẹn luồng E-STOP sẵn có tại `app.py:3851-3865` (`GLOBAL_ROBOT_ARBITER.trigger_emergency_stop` + `OUTBOX_SYNC` `ESTOP_EVENT`), chỉ bổ sung trạng thái/banner xác nhận trực quan 5 ngôn ngữ trên Chat & Kiosk. | Rollback: `git revert <commit_estop_banner>`. |
| **9.13** | `P1 #13` — Privacy-safe Analytics | **`DEFER`** | **[A1 §2]** Phụ thuộc dữ liệu từ `SessionFeedback` (`P0 #6`) sau khi vận hành ổn định. | — |
| **9.14** | `P2 #14` — Guided Onboarding | **`DEFER`** | **[A1 §2]** Tiện ích UX thứ cấp, ưu tiên sau nhóm 5 mục `DO`. | — |
| **9.15** | `P2 #15` — KB Freshness (`expires_at`) | **`DEFER`** | **[A1 §2]** Đòi hỏi thay đổi schema `data/kb_seed.csv` và `LearnedKnowledge`. | — |
| **9.16** | `P2 #16` — Remote Health Monitor | **`DO_NOT`** | **[A1 §2, A2 `F21/F25/F28`]** Trùng trực tiếp với `/api/system_stats` (`app.py:1978`), `/api/ros2/hardware/status` (`app.py:2092`), `get_battery_policy()` và Laravel snapshot. | — |
| **9.17** | `P2 #17` — Bilingual Voice Output (VI+EN) | **`DO_NOT`** | **[A1 §2]** Trùng trực tiếp với `dual_voice_code_switching` đã bật sẵn ở `config/audio_params.json:41-44`. | — |
| **9.18** | `P2 #18` — Staff Quick Mode (QR → admin) | **`DEFER`** | **[A1 §2]** Tiềm ẩn rủi ro mở đường vòng qua `ADMIN_TOKEN` trên Kiosk công cộng. | — |
| **10** | Đổi tên `lumi_os/runtime/training.py` → `knowledge_pipeline.py` | **`DO_NOT`** *(giữ nguyên tên tệp `training.py`)* | **[A1 #23, A3 §2]** `COUPLED_TO_CORE`: 5 nơi import trực tiếp (`lumi_os/runtime/__init__.py:20`, `auto_qa.py:1135`, 3 tệp pytest), chưa có shim/alias và lợi ích thuần đặt tên. | Đưa vào **Danh sách bảo vệ của Prompt B**; chỉ cập nhật giải thích rõ trong `PROJECT_LUMI.md` (kèm sửa mô tả nhầm `directoryStage` ở `PROJECT_LUMI.md:23`). |

---

## 2. Danh Sách Bảo Vệ Bắt Buộc Cho Prompt B (Protected List — Cấm Xóa / Cấm Chạm Lõi)

Khi thực thi Prompt B, các tệp, module, bảng dữ liệu và tính năng sau đây nằm trong diện **`DO_NOT` xóa / bảo vệ nghiêm ngặt**:
1. **`lumi_os/runtime/provider_vault.py`** và các route `/api/admin/providers*`.
2. **Luồng phát nhạc MP3 & Media Stream:** `/api/media/resolve`, `/api/media/stream`, `lumi_os/runtime/media.py`, `#mp3PlayerBar` trong `web/dialogue_1on1.html:1514-1524`, `web/assets/js/lumi-app.js:184,478,493,558`, và `yt-dlp` trong `requirements.txt:27`.
3. **Bối cảnh Ngân hà WebGL:** `web/assets/js/lumi-galaxy-webgl.js` và liên kết trong `web/assets/js/lumi-scenes.js:1784-2211`, `web/dialogue_1on1.html:1756`, `scripts/deploy_verify.py:71`.
4. **Bộ dữ liệu âm thanh nghiệm thu đồ án:** `data/test_sets/audio_80cau/*.wav` (`80` tệp, `7.8M`).
5. **Nhánh Vbee/FPT TTS optional** trong `lumi_os/server/speech.py` và cấu hình giọng đọc hiện có trong `config/audio_params.json`.
6. **Toàn bộ hạ tầng Laravel 11 + MySQL 8 Fleet Sync (FR-07):** `infra/laravel-admin/`, `infra/sql/schema.sql`, `lumi_os/runtime/outbox.py` (`OutboxSyncWorker`), bảng `OutboxSyncQueue`.
7. **Các module lõi `COUPLED_TO_CORE`:** `lumi_os/ai/signature_engines.py`, `lumi_os/runtime/training.py` (kể cả giữ nguyên bảng SQLite `TrainingRuns` & `TrainingRunCases` khi gỡ Training Runs UI), tên package ROS 2 `<name>tb3_avoid</name>` trong `simulation/`, cùng lõi `lumi_os/ai/hybrid_rag.py` và `lumi_os/runtime/security.py` (không đụng bởi `P0 #2/#3/#4`).

---

## 3. Danh Sách `DEFER` Kèm Điều Kiện Cụ Thể Để Chuyển Thành `DO`

| Hạng mục `DEFER` | Điều kiện bắt buộc để xem xét chuyển sang `DO` ở các đợt sau |
|---|---|
| **#5i — Face tracker (`/api/robot/face_tracker`)** | Kiểm tra thực tế phần cứng Raspberry Pi xác nhận có hay không lắp cụm servo pan/tilt GPIO 12/13 (`config/hardware_pins.yaml:6,13`), ghi biên bản kết quả phần cứng rồi mới quyết định nối `ROS2_HW_CLIENT.send_servo` hoặc gỡ đồng bộ UI + route + 2 tests. |
| **#5b — Weather (`GET /api/weather`, `LiveWeatherEngine`)** | Chủ dự án chốt cố định kịch bản demo ngắt Internet hoàn toàn, đồng thời lập kế hoạch gỡ widget `lumi-app.js:6572`, nhánh `tools.py:682` và cập nhật 4 tệp test liên quan. |
| **#5c — Briefing (`GET /api/briefing`, `DailyBriefingBuilder`)** | Tách `DailyBriefingBuilder` ra khỏi `lumi_os/ai/quiz.py:605`, xác nhận bỏ lệnh giọng nói bản tin trong `engine.py:713,1337` và cập nhật `auto_qa.py` Suite 10 + 2 tệp pytest. |
| **#5k — 16 route chưa có caller tĩnh (`/api/camera/*`, `capabilities/*`, `choreography`, `quiz` HTTP...)** | Hoàn tất kiểm chứng động với Raspberry Pi camera thật, Laravel Fleet (`routes/api.php:21`), ROS 2 nodes và kịch bản Postman chấm đồ án xác nhận `0` caller ngoài. |
| **#6 — Gộp 3 nhóm (`Learning Studio`, `Live Interpreter`, `Guided Tours`)** | Tách sạch `HardwareSafetyGuardrail` & `RobotChoreographyEngine` khỏi `pedagogy.py`, tách `DailyBriefingBuilder` khỏi `quiz.py`, tách Study Coach khỏi `translator_and_coach.py`, và chứng minh không ảnh hưởng khóa khẩn cấp E-STOP `ACTIVE_NAV_TOUR` (`app.py:3862`). |
| **10 tính năng mới P0/P1/P2 bị `DEFER` (`P0 #2,#3,#4`, `P1 #8,#9,#10,#13`, `P2 #14,#15,#18`)** | Hoàn tất và nghiệm thu ổn định đợt Prompt B (5 mục `DO` cô lập) trước; riêng `P0 #2/#3/#4` phải có bộ benchmark hồi quy riêng cho `hybrid_rag.py`/`engine.py`/`security.py`; `P1 #10` cần chốt giải pháp QR zero-dependency; `P2 #15` cần kế hoạch migration `kb_seed.csv`; `P2 #18` cần thiết kế xác thực không bypass `ADMIN_TOKEN`. |

---

## 4. Danh Sách Rủi Ro Còn Lại (`RISK`)

1. **`RISK-01` (Working tree hiện đang bẩn — 9 tệp sửa dở từ trước Prompt A):** Working tree đang có thay đổi chưa commit trên `PROJECT_LUMI.md`, `lumi_os/ai/{__init__,engine,intent,language,tools}.py`, `lumi_os/server/app.py`, `tests/test_100_hyper_dimensions.py` và `tests/test_v10_new_features_and_hardening.py` (liên quan thử nghiệm xóa Scira trước đó). Ở đầu Prompt B phải kiểm tra kỹ diff này, chuẩn hóa và đóng gói vào đúng commit riêng của mục **`5a`** trước khi làm bất kỳ mục nào khác.
2. **`RISK-02` (Môi trường mạng LAN/Wi-Fi trường):** Hiện tại trên `HEAD = 40e588d`, Mosquitto vẫn đang để `allow_anonymous true` trên `0.0.0.0:1883,9001` và `app.py:269` vẫn còn fallback `"lumi_demo_admin_token"`. Tuyệt đối không kết nối robot vào Wi-Fi trường để chạy thật trước khi thực thi xong mục **`4b` & `4c`** ở Prompt B.
3. **`RISK-03` (SQLite WAL trên phân vùng WSL2 DrvFS `/mnt/c/`):** Khi chạy test chịu tải cao ghi trực tiếp vào `/mnt/c/.../data/robot_local_store.db`, driver 9P/DrvFS của WSL2 có thể phát sinh `sqlite3.OperationalError: disk I/O error` (đã ghi nhận tại `TEST_ACCEPTANCE.md` mục 2.2). Các bài test mới viết ở Prompt B bắt buộc phải cô lập SQLite DB sang `tmp_path` (`/tmp/...`).
4. **`RISK-04` (Kiểm thử JS cần Node.js):** `8` bài kiểm thử frontend JS cần chạy xác nhận lại trên máy dev Windows/Linux có cài binary `node` ở bước nghiệm thu Prompt B.

---

## 5. Danh Sách `UNKNOWN` Chưa Xử Lý (Ngoài Khả Năng Sandbox Tĩnh)

1. Trạng thái lắp đặt thực tế của cụm servo pan/tilt GPIO 12/13 và USB/CSI Camera trên phần cứng Raspberry Pi (`#5i` Face tracker & `/api/camera/*`).
2. Kết quả biên dịch `colcon build` và chạy mô phỏng thực tế ROS 2 Humble + Gazebo Fortress cho `simulation/` (`tb3_avoid`) và `robot/src/lumi_core`.
3. Kiểm thử tích hợp container thực tế cho `docker compose up` (`Laravel 11 + MySQL 8 + Mosquitto` có bật user/password + ACL) giữa Raspberry Pi và Laptop trên mạng LAN.
4. Kết quả chạy `8` bài test JS (`3` skipped + `5` failed trong sandbox thiếu `node`) trên máy có Node.js.

---

## 6. Đề Xuất Phạm Vi Cho Prompt Triển Khai B *(Chỉ Gồm Các Mục Được `DO` — Không Gồm Mục `DEFER`)*

> **Nguyên tắc bắt buộc cho Prompt B:** Mỗi nhóm dưới đây thực hiện thành **commit độc lập**, có đường dẫn rollback rõ ràng, không thêm bất kỳ thư viện nào ngoài `requirements.txt`, không chạm vào **Danh sách bảo vệ (Mục 2)**, mọi test mới dùng `tmp_path` cho SQLite và đạt 100% tiêu chuẩn nghiệm thu tại `docs/audit/TEST_ACCEPTANCE.md` Mục 4.

1. **Commit B1 — Hoàn tất chuẩn hóa gỡ cổng Scira `:3000` (`Mục 5a`):**
   - Xóa `GET /api/scira/status` (`app.py:1990`), `POST /api/scira/search` (`app.py:3786`), probe cổng `:3000` (`language.py:207,220`) và `SCIRA_SERVICE_URL`; **bảo toàn nguyên vẹn `LiveWebSearchTool`** cho `engine.py` và `test_100_hyper_dimensions.py:320`; cập nhật `test_v10_new_features_and_hardening.py:130` và `PROJECT_LUMI.md` (đồng thời sửa mô tả đúng cho `directoryStage` ở `PROJECT_LUMI.md:23`).
2. **Commit B2 — Khắc phục bảo mật mạng LAN Raspberry Pi ↔ Laptop (`Mục 4b & 4c`):**
   - Khôi phục `infra/mosquitto/acl.conf`, cấu hình `infra/mosquitto/mosquitto.conf` sang `allow_anonymous false` kèm `password_file` & `acl_file` (tương thích `infra/mosquitto/passwd.example` và `infra/docker-compose.yml:65-66,96-97` để Raspberry Pi & Laptop giao tiếp có xác thực qua LAN).
   - Khóa/bỏ chuỗi fallback cố định `"lumi_demo_admin_token"` ở `lumi_os/server/app.py:269` khi bind mạng LAN (sinh token ngẫu nhiên tạm thời kèm cảnh báo log nếu `.env` thiếu `ADMIN_TOKEN`, giữ tương thích fixture pytest).
3. **Commit B3 — Gỡ Training Runs UI (`Mục 5e`):**
   - Gỡ khối gọi & hiển thị Training Runs trong `web/assets/js/lumi-app.js:3820,4081` và 2 route `GET /api/training/runs` (`app.py:1932`), `POST /api/training/run` (`app.py:2889`); **giữ nguyên bảng SQLite** `TrainingRuns`/`TrainingRunCases` trong `training.py:169,184` và toàn bộ tính năng `LearnedKnowledge` / `AutoReviewQueue`; thêm test xác nhận 404 trên 2 route đã gỡ và 200 trên các route `review_queue`/`knowledge`.
4. **Commit B4 — Chuẩn hóa nhẹ `config/audio_params.json` 5 ngôn ngữ (`Mục 8`):**
   - Giữ nguyên toàn bộ khóa đang vận hành (`audio_io`, `tts_engine`, `tts_engine_priority`, `stt_engine_priority_*`, `language_voices` `vi/en/zh/ko/ja`); bổ sung khai báo tường minh `"default_language": "vi"`, `"supported_languages": ["vi", "en", "zh", "ko", "ja"]`, cập nhật validator 5 ngôn ngữ tại `app.py:2924-2926` + unit test schema/loader (rollback từ `_backup_phase1/audio_params.json`).
5. **Commit B5–B9 — Triển khai 5 tính năng mới cô lập đạt chuẩn `DO` (offline-first, 5 ngôn ngữ, zero external dependency, có API + UI Chat/Kiosk + pytest `tmp_path`):**
   - **B5 (`P0 #1` — Human Handoff):** Bảng SQLite `HandoffTickets`, `POST/GET /api/handoff`, `web/assets/js/lumi-handoff.js` tích hợp nút yêu cầu nhân viên hỗ trợ trên giao diện Chat & Kiosk.
   - **B6 (`P0 #5` — Accessibility Mode):** `web/assets/js/lumi-a11y.js` (cỡ chữ lớn, vùng chạm ≥48px, ưu tiên giọng nói) tích hợp sạch vào `web/kiosk.html` & `web/dialogue_1on1.html`.
   - **B7 (`P0 #6` — Session Feedback):** Bảng SQLite `SessionFeedback` (zero-PII), `POST/GET /api/feedback`, hộp đánh giá nhanh 1 chạm khi kết thúc/reset phiên Chat & Kiosk.
   - **B8 (`P0 #7` — Offline Status Page):** `GET /api/system/offline_status` tổng hợp read-only từ `supervisor.py` (`POST-08`), KB SQLite và kết nối mạng, đồng bộ hiển thị trung thực lên `#heroTelemetryTag` (`web/dialogue_1on1.html:1476`) và `web/kiosk.html`.
   - **B9 (`P1 #12` — Safety Escalation E-STOP Banner):** Nối trạng thái E-STOP (`app.py:3851-3865`) lên banner cảnh báo 5 ngôn ngữ trên Chat & Kiosk xác nhận robot đã khóa khẩn cấp và ghi nhận sự kiện báo nhân viên trực.
