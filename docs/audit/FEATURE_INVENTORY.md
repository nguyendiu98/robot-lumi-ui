# Kiểm Kê Tính Năng Thực Tế — `FEATURE_INVENTORY.md` (Phase A2)

- **Mốc kiểm đếm chuẩn duy nhất (`FACT`):** **`HEAD = 40e588d`** (`40e588dbfae86bc45d130d4c473f7301bf317d7b`, nhánh `chore/cleanup-standardize`).
- **Ràng buộc thực thi:** Chế độ **READ-ONLY** tuyệt đối (không sửa code, JSON, UI, test hay DB; giữ nguyên 9 tệp working tree sửa dở từ trước và ghi nhận vào `RISK`). Mọi số liệu dưới đây đều đi kèm lệnh thực tế và kết quả trên cây `40e588d`, không dùng số ước lượng.

---

## 1. Tóm Tắt Số Lượng (Đếm Thực Tế Bằng Lệnh Trên `HEAD = 40e588d`)

### 1.1. Lệnh kiểm đếm chuẩn và kết quả trực tiếp
```bash
# 1. Decorator @app.(get|post|put|delete) trong app.py tại 40e588d
git show 40e588d:lumi_os/server/app.py | grep -nE "@app\.(get|post|put|delete)" | wc -l
# Kết quả: 0 (app.py cài đặt trực tiếp SimpleHTTPRequestHandler: do_DELETE / do_GET / do_POST)

# 2. Parser đếm chính xác cặp (HTTP_METHOD, PATH) trong 40e588d:lumi_os/server/app.py
# (quét các nhánh if/elif path == ... trong do_DELETE, do_GET, do_POST)
# Kết quả: Tổng = 140 routes (gồm 135 routes /api/* và 5 routes tĩnh/SEO)

# 3. Bảng SQLite trong lumi_os/ và simulation/ tại 40e588d
git grep -n "CREATE TABLE" 40e588d -- lumi_os/ | wc -l
# Kết quả: 21
git grep -n "CREATE VIRTUAL TABLE" 40e588d -- lumi_os/ | wc -l
# Kết quả: 1 (LearnedKnowledgeFTS tại lumi_os/runtime/training.py:223 -> tổng 22 câu lệnh, 20 bảng duy nhất)
git grep -n "CREATE TABLE" 40e588d -- simulation/ robot/ | wc -l
# Kết quả: 6 (tại simulation/tb3_avoid/ai_audio_stt_nlp.py:69,80,89,101,111,122)

# 4. Bảng MySQL tại 40e588d
git grep -n "CREATE TABLE" 40e588d -- infra/sql/schema.sql | wc -l
# Kết quả: 5 (robots :5, turns :17, knowledge_items :35, telemetry :50, events :62)

# 5. JS entry thực tế và tài nguyên Web được tham chiếu tại 40e588d
git ls-tree --name-only 40e588d web/assets/js/ | grep '\.js$' | wc -l
# Kết quả: 10
git grep -n "<script src=" 40e588d -- 'web/*.html' | wc -l
# Kết quả: 10 (tại web/dialogue_1on1.html:1749-1758)
git grep -lE "assets/(css|js|fonts|img)/" 40e588d -- 'web/*.html'
# Kết quả: 40e588d:web/dialogue_1on1.html, 40e588d:web/kiosk.html
```

### 1.2. Bảng tổng hợp số lượng bắt buộc (`FACT` trên `40e588d`)
- **Tổng số route HTTP trong `lumi_os/server/app.py`:** **`140`** (`135` route `/api/*` + `5` route tĩnh/SEO: `/favicon.ico` `:1456`, `/robots.txt` `:1464`, `/sitemap.xml` `:1472`, `/site.webmanifest` `:1480`, `/index.html` `:1490`). *(Lưu ý `RISK`: trên working tree sửa dở chưa commit hiện mất 2 route `/api/scira/*` nên còn `138` — báo cáo này chuẩn hóa hoàn toàn theo `HEAD = 40e588d`).*
- **Phân loại `135` route `/api/*` theo kiểm chứng Method-Aware (`84 + 33 + 18 = 135`):**
  - **Routes `/api/*` có UI gọi (`web/*.html`, `web/assets/js/*.js`):** **`84`** *(gồm **`56`** route có cả UI + HTTP test; **`28`** route có UI gọi trực tiếp nhưng kiểm thử ở tầng unit Python thay vì gọi HTTP trực tiếp)*.
  - **Routes `/api/*` chỉ có test HTTP (không có UI gọi trực tiếp):** **`33`** *(bao gồm `POST /api/scira/search` tại `tests/test_v10_new_features_and_hardening.py:130`, `GET /api/healthz` được cả `DashboardController.php:226` & test gọi, `/api/briefing`, `/api/flashcards*`, `/api/reminders*`, `/api/tasks*`, `/api/memory*`, `/api/robot/nav_goal,nav_cancel,nav_status`...)*.
  - **Routes `/api/*` không có caller tĩnh trong `web/` và `tests/`:** **`18`**, được tách bạch nghiêm ngặt thành 3 nhóm để tránh kết luận xóa vội vàng:
    1. **`1` route URL động nội bộ (ĐANG HOẠT ĐỘNG, không phải dead code):** `GET /api/media/stream` (`app.py:1814`) — sinh URL động tại `lumi_os/runtime/media.py:265` & `lumi_os/ai/engine.py:1651` trả về cho `<audio id="lumiMp3Audio">` (`web/dialogue_1on1.html:1519`).
    2. **`6` route có đối ứng khác method hoặc có mirror ở Laravel/Mock/Phần cứng (`UNKNOWN` động — cần xác minh caller từ ROS 2 / Laravel / Postman / demo thực tế, KHÔNG kết luận xóa):** `GET /api/routines` (`:1620`), `GET /api/missions` (`:1624`), `GET /api/learned_facts` (`:1658`), `GET /api/robot/face_tracker` (`:2130`), `GET /api/camera/snapshot` (`:2146`), `GET /api/camera/stream` (`:2153`), và `POST /api/robot/choreography` (`:3922` — có mirror tại `infra/laravel-admin/routes/api.php:21` & `infra/mock_server.py:599`) → tổng **`7`** route cần xác minh động.
    3. **`10` route `DEAD_CODE` tĩnh trong repo (chưa thấy caller ở `web/`, `tests/`, `robot/`, `simulation/`, `scripts/`, `infra/`, nhưng vẫn giữ kiểm chứng demo ở A4 ngoại trừ `/api/scira/status`):** `GET /api/scira/status` (`:1990`), `GET /api/quiz/stats` (`:1565`), `POST /api/quiz/start` (`:2416`), `POST /api/quiz/answer` (`:2424`), `GET /api/robot/gestures` (`:2022`), `GET /api/robot/capabilities/catalog` (`:2113`), `POST /api/robot/capabilities/execute` (`:4345`), `GET /api/robot/expression_profiles` (`:2139`), `POST /api/voices/preview` (`:2749`), `POST /api/pedagogy/profile/reset` (`:3843`).
- **Route ở dịch vụ phụ (`40e588d`):**
  - `infra/laravel-admin/routes/api.php:9-41`: **`24`** dòng `Route::` (`5` dòng group/middleware/prefix + `19` khai báo route, tương ứng **`20`** cặp `(method, path)` do `Route::match(['get', 'post'], 'tts')` ở `:14`). `DashboardController.php:226,232,256` gọi ngược sang Edge `/api/healthz`, `/api/system/capabilities`, `/api/system_stats`; `robot/src/lumi_core/lumi_core/adapters/kb_client.py:109` gọi `GET /api/v1/knowledge/search`.
  - `infra/mock_server.py:300-638`: **`39`** nhánh `path == ...` + **`1`** nhánh gộp `path in ('/api/chat', '/api/v1/chat', '/api/vision/chat')` (`:524`).
- **Bảng SQLite:** **`26`** bảng duy nhất toàn repo (`20` bảng duy nhất từ `22` lệnh `CREATE [VIRTUAL] TABLE` trong `lumi_os/` — trừ 1 bản trùng `DailyRuntimeUsage` giữa `security.py:319` & `training.py:199` và 1 bảng tạm trong `auto_qa.py:608` — cộng `6` bảng tại `simulation/tb3_avoid/ai_audio_stt_nlp.py:69-122`).
- **Bảng MySQL:** **`5`** bảng (`infra/sql/schema.sql:5,17,35,50,62`).
- **JS entry có import trong HTML:** **`10`** (`web/dialogue_1on1.html:1749-1758`).
- **JS entry không import trong HTML:** **`0`**.
- **CSS / Fonts / Images trong `web/assets/`:** `1` CSS (`lumi-design-system.css`), `55` tệp font (`fonts.css` + `54` `.woff2`), `1` SVG (`favicon.svg`) — đều được nạp offline zero-CDN từ `dialogue_1on1.html` và `kiosk.html`.

---

## 2. Chi Tiết 18 Route `/api/*` Không Có Caller Tĩnh Trong `web/` & `tests/` (Trên `40e588d`)

| # | Method & Route | Tọa độ `app.py` (`40e588d`) | Đối chiếu động (`robot/`, `simulation/`, `infra/`, `lumi_os/`) | Phân loại thực chất |
|---|---|---|---|---|
| 1 | `GET /api/media/stream` | `lumi_os/server/app.py:1814` | Tạo URL động ở `media.py:265`, `engine.py:1651,3570,3677`, `intent.py:2238` cho `#lumiMp3Audio` | **Đang dùng qua URL động** (không phải dead code) |
| 2 | `GET /api/routines` | `lumi_os/server/app.py:1620` | UI `lumi-app.js:5353` & `test_v11:269` đọc gộp qua `GET /api/signature/state`; gọi `POST/DELETE /api/routines` | `UNKNOWN` động (REST đối xứng, chờ xác minh script/demo) |
| 3 | `GET /api/missions` | `lumi_os/server/app.py:1624` | UI `lumi-app.js:5353` & `test_v11:269` đọc gộp qua `GET /api/signature/state`; gọi `POST /api/missions` | `UNKNOWN` động (REST đối xứng, chờ xác minh script/demo) |
| 4 | `GET /api/learned_facts` | `lumi_os/server/app.py:1658` | UI `lumi-app.js:5353` & `test_v11:269` đọc gộp qua `GET /api/signature/state`; gọi `POST/DELETE /api/learned_facts` | `UNKNOWN` động (REST đối xứng, chờ xác minh script/demo) |
| 5 | `GET /api/robot/face_tracker` | `lumi_os/server/app.py:2130` | `infra/mock_server.py:601`; UI `lumi-sensors-hub.js:935` & 2 tests chỉ gọi `POST`, đọc qua `/api/sensors/snapshot` | `UNKNOWN` động (gắn với mục `#16` chờ xác minh Pi thật) |
| 6 | `POST /api/robot/choreography` | `lumi_os/server/app.py:3922` | Có mirror tại `infra/laravel-admin/routes/api.php:21` & `infra/mock_server.py:599` | `UNKNOWN` động (có route đối ứng bên Laravel Admin) |
| 7 | `GET /api/camera/snapshot` | `lumi_os/server/app.py:2146` | `HardwareCameraManager` nội bộ; UI hiện dùng `/api/robot/sim3d/camera.jpg` | `UNKNOWN` động (cần xác minh khi gắn USB/CSI camera trên Pi) |
| 8 | `GET /api/camera/stream` | `lumi_os/server/app.py:2153` | `HardwareCameraManager` MJPEG stream | `UNKNOWN` động (cần xác minh khi gắn USB/CSI camera trên Pi) |
| 9 | `GET /api/scira/status` | `lumi_os/server/app.py:1990` | `0` caller toàn repo; trỏ cổng `:3000` không tồn tại | `DEAD_CODE` (ứng viên xóa cùng `POST /api/scira/search` ở `#8`) |
| 10 | `GET /api/quiz/stats` | `lumi_os/server/app.py:1565` | `0` caller toàn repo | `DEAD_CODE` tĩnh (cần xác nhận Postman/demo trước khi xóa) |
| 11 | `POST /api/quiz/start` | `lumi_os/server/app.py:2416` | `0` caller HTTP (quiz chỉ kích hoạt qua hội thoại `engine.py`) | `DEAD_CODE` tĩnh (cần xác nhận Postman/demo trước khi xóa) |
| 12 | `POST /api/quiz/answer` | `lumi_os/server/app.py:2424` | `0` caller HTTP | `DEAD_CODE` tĩnh (cần xác nhận Postman/demo trước khi xóa) |
| 13 | `GET /api/robot/gestures` | `lumi_os/server/app.py:2022` | `0` caller HTTP (`RobotChoreographyEngine.get_available_gestures`) | `DEAD_CODE` tĩnh (cần xác nhận ROS 2/demo trước khi xóa) |
| 14 | `GET /api/robot/capabilities/catalog` | `lumi_os/server/app.py:2113` | `0` caller HTTP (`capability_registry.py`) | `DEAD_CODE` tĩnh (cần xác nhận demo trước khi xóa) |
| 15 | `POST /api/robot/capabilities/execute` | `lumi_os/server/app.py:4345` | `0` caller HTTP | `DEAD_CODE` tĩnh (cần xác nhận demo trước khi xóa) |
| 16 | `GET /api/robot/expression_profiles` | `lumi_os/server/app.py:2139` | `0` caller HTTP | `DEAD_CODE` tĩnh (cần xác nhận demo trước khi xóa) |
| 17 | `POST /api/voices/preview` | `lumi_os/server/app.py:2749` | `0` caller HTTP | `DEAD_CODE` tĩnh (cần xác nhận demo trước khi xóa) |
| 18 | `POST /api/pedagogy/profile/reset` | `lumi_os/server/app.py:3843` | `0` caller HTTP | `DEAD_CODE` tĩnh (cần xác nhận demo trước khi xóa) |

---

## 3. Chi Tiết Từng Tính Năng (30 Nhóm Tính Năng Toàn Hệ Thống Trên `HEAD = 40e588d`)

*(Mỗi dòng mang đúng 1 nhãn chuẩn theo Mục 2.2 của `PROMPT A` và có `file:line` trên `40e588d` làm căn cứ).*

| ID | Tính năng | Trạng thái | Bằng chứng (`40e588d` Backend / DB) | Test | UI (`web/`) | Ghi chú |
|---|---|---|---|---|---|---|
| `F01` | Hội thoại AI & Streaming SSE 5 ngôn ngữ (`/api/chat`, `/api/chat/stream`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/server/app.py:2997-2998`, `lumi_os/ai/engine.py` | `tests/test_standalone_server_and_api.py:132`, `tests/test_v10_architecture_and_realtime.py` | `web/dialogue_1on1.html:1466-1602`, `web/assets/js/lumi-app.js:1840,1882`, `lumi-sse.js:158` | Lõi giao diện chat; `#heroTelemetryTag` (`dialogue_1on1.html:1476`) hiện ghi tĩnh `"5 ngôn ngữ · Trực tuyến"`. |
| `F02` | Hybrid RAG & Kho tri thức HPC (`data/kb_seed.csv`, `/api/rag/*`, `/api/data/export_kb`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/hybrid_rag.py:659,673,1243`, `lumi_os/server/app.py:1398,1667,2042,2658,2669,2690` | `tests/test_v12_thesis_algorithms.py`, `lumi_os/runtime/auto_qa.py` Suite 31 | `web/dialogue_1on1.html:933`, `web/assets/js/lumi-app.js:5812,5855,6049,6096,6124` | SQLite WAL `lumi_rag_chunks`, `lumi_rag_vectors` + BM25. |
| `F03` | Học bổ sung & Hàng đợi duyệt tri thức (`LearnedKnowledge`, `LearnedKnowledgeFTS`, `AutoReviewQueue`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/runtime/training.py:130,152,223`, `lumi_os/server/app.py:1323,1916,1925,1938,2851,2861,2879` | `tests/test_training_and_provider_vault.py:170`, `lumi_os/runtime/auto_qa.py:1135` | `web/assets/js/lumi-app.js:1758,3818-3819,4056,4098,4141,4193` | Lõi tri thức tự học; bảo toàn nguyên vẹn. |
| `F04` | Chạy đánh giá Training Runs trên UI Quản trị (`TrainingRuns`, `TrainingRunCases`, `/api/training/run*`) | `IMPLEMENTED_NO_TEST` | `lumi_os/runtime/training.py:169,184,877-942`, `lumi_os/server/app.py:1932,2889` | `0` test HTTP gọi `/api/training/run*` trong `tests/` | `web/assets/js/lumi-app.js:3820,4081` | Cô lập về UI & 2 route HTTP (ứng viên `DO` gỡ UI/route ở Prompt B, giữ bảng DB). |
| `F05` | Kiosk Công cộng, Privacy Reset `180s` & Autostart (`/api/session/*`, `/api/autonomous/*`, `/api/config/tuning`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/server/app.py:1854,1881,2703,2776`, `lumi_os/runtime/supervisor.py` | `tests/test_ui_international_standards.py`, `tests/test_autonomous_runtime.py` | `web/kiosk.html:1-409`, `web/assets/js/lumi-autonomous.js:1749`, `lumi-app.js:645,2536,6648` | Zero-CDN, thanh đếm ngược 180s & nút Sunlight. |
| `F06` | Giọng nói STT / TTS 5 ngôn ngữ & Earcon WAV (`/api/stt`, `/api/tts`, `/api/voices`, `/api/audio/profile`, `/api/audio_fixed/*`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/server/speech.py:111-163,1099`, `config/audio_params.json:1-158`, `lumi_os/server/app.py:1445,1767,1877,1950,2737,3705` | `tests/test_standalone_server_and_api.py:295`, `tests/test_autonomous_runtime.py:625` | `web/assets/js/lumi-autonomous.js:835,976,1696`, `lumi-app.js:2859-2860,3186` | `edge_neural` mặc định; Vbee/FPT là optional; riêng `POST /api/voices/preview` (`:2749`) không có UI/test. |
| `F07` | Luyện phát âm & Hồ sơ sư phạm (`/api/pronunciation/*`, `/api/pedagogy/drills,assessment,profile`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/pronunciation_lab.py:157`, `lumi_os/ai/pedagogy.py:123,740`, `lumi_os/server/app.py:1674,2003,2014,3801` | `tests/test_v10_new_features_and_hardening.py:130`, `tests/test_mock_server_security.py:74` | `web/assets/js/lumi-app.js:2452,2494,5865,6149` | `POST /api/pedagogy/profile/reset` (`:3843`) chưa có caller tĩnh. |
| `F08` | Quiz Trắc nghiệm 5 chủ đề (`QuizFlashcardEngine`, `/api/quiz/*`) | `IMPLEMENTED_NO_UI` | `lumi_os/ai/quiz.py:18-600`, `lumi_os/server/app.py:1562,1565,2416,2424` | `tests/test_v10_new_features_and_hardening.py:389` (`GET /api/quiz/topics` + luồng chat) | `0` trong `web/` | 3 route `stats/start/answer` chưa có caller tĩnh (chờ xác minh động). |
| `F09` | Bản tin tổng hợp đầu ngày (`DailyBriefingBuilder`, `GET /api/briefing`) | `API_ONLY` | `lumi_os/ai/quiz.py:605-722`, `lumi_os/server/app.py:1593` | `tests/test_sprint2_deep_os_and_skills.py:211`, `tests/test_v10_new_features_and_hardening.py:424` | `0` trong `web/` | Nằm chung `quiz.py`, kích hoạt qua API & voice intent `engine.py:713,1337`. |
| `F10` | Flashcard cá nhân Leitner (`PersonalFlashcards`, `/api/flashcards*`) | `IMPLEMENTED_NO_UI` | `lumi_os/ai/study_notes.py:73`, `lumi_os/server/app.py:1370,1586,2360,2382` | `tests/test_sprint4_flashcards_and_hardening.py:1` | `0` trong `web/` | Hoạt động qua hội thoại + REST API có kiểm thử E2E. |
| `F11` | Nhắc việc, Bộ nhớ, Nhiệm vụ & Chuỗi học tập (`Reminders`, `UserMemory`, `SmartTasks`, `StudyActivityLog`) | `IMPLEMENTED_NO_UI` | `productivity.py:117`, `utilities.py:485`, `workspace_tasks.py:90,542`, `lumi_os/server/app.py:1333-1356,1520-1581,2263-2343` | `tests/test_sprint2_deep_os_and_skills.py:12`, `tests/test_v10_new_features_and_hardening.py:287,348` | `0` nút REST trực tiếp trong `web/` *(lưu ý: `directoryStage` ở `dialogue_1on1.html:1260` là Danh bạ Khuôn viên HPC, không phải trang tác vụ này)* | Điều khiển qua hội thoại `/api/chat` & sự kiện SSE reminder. |
| `F12` | Thời tiết trực tuyến (`LiveWeatherEngine`, `GET /api/weather`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/tools.py:24,682`, `lumi_os/server/app.py:569,1959`, `infra/mock_server.py:428` | `tests/test_ai_algorithm_accuracy.py:362,631`, `tests/test_standalone_server_and_api.py:124` | `web/assets/js/lumi-app.js:6572` | Phụ thuộc Open-Meteo khi cần dữ liệu thời gian thực (`DEFER` ở A4). |
| `F13` | Cổng Scira `:3000` (`/api/scira/status`, `/api/scira/search`, `SciraResearchGateway.SCIRA_SERVICE_URL`) | `API_ONLY` *(Baseline `40e588d`)* → **ĐÃ XÓA ở `phase-D-1`** | `lumi_os/ai/tools.py:293,303`, `lumi_os/ai/language.py:207,220`, `lumi_os/server/app.py:1990,3786` (tại `40e588d`) | Sau `phase-D-1`: `tests/test_v10_new_features_and_hardening.py:135-138` xác nhận trả `404` | `0` trong `web/` | Đã gỡ sạch cổng `:3000` & 2 route `/api/scira/*` ở `phase-D-1` (tổng route `app.py` từ `140`/`135 API` còn `138`/`133 API`). |
| `F14` | Tìm kiếm Web nhúng đa nguồn (`LiveWebSearchTool.search`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/tools.py:293` (đã tách độc lập khỏi nhãn Scira ở `phase-D-1`), `lumi_os/ai/engine.py:1443,3896,3909` | `tests/test_100_hyper_dimensions.py:320` | Gọi qua `/api/chat` & hiển thị `SEARCH_RESULT_CARD` | Bảo toàn nguyên vẹn sau `phase-D-1`. |
| `F15` | Phát nhạc MP3 & Media Stream (`/api/media/resolve`, `/api/media/stream`, `#mp3PlayerBar`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/runtime/media.py:265`, `lumi_os/server/app.py:1785,1814`, `requirements.txt:27` (`yt-dlp`) | `tests/test_autonomous_runtime.py:780` | `web/dialogue_1on1.html:1480,1514-1524,1556`, `web/assets/js/lumi-app.js:184,478,493,558` | Tích hợp sâu trong giao diện chat (`DO_NOT` xóa). |
| `F16` | Cầu nối Phiên dịch 2 chiều (`LiveInterpreterBridge`, `lumi_bridge_sessions`, `/api/bridge*`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/signature_engines.py:1277-1837`, `lumi_os/server/app.py:1636,1642,2553` | `tests/test_v11_signature_powerhouse.py:302,316` | `web/assets/js/lumi-app.js:5526,5539,5555` | Xuất biên bản Markdown song ngữ offline. |
| `F17` | Signature Routines, Missions & Learned Facts (`lumi_routines`, `lumi_missions`, `lumi_learned_facts`, `/api/signature/state`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/signature_engines.py:377,759,1666`, `lumi_os/server/app.py:1380,1390,1605,1620,1624,1658,2434,2477,2571` | `tests/test_v11_signature_powerhouse.py:269-333`, `lumi_os/runtime/auto_qa.py:1250` | `web/assets/js/lumi-app.js:5353,5426-5655` | 3 route `GET` lẻ (`:1620,1624,1658`) xếp `UNKNOWN` động vì UI đọc gộp qua `/api/signature/state`. |
| `F18` | Dịch thuật Offline 5 ngôn ngữ, Sửa ngữ pháp & Study Coach (`SmartTranslatorAndCoachEngine`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/translator_and_coach.py:1-1065`, `lumi_os/ai/engine.py:5855` | `tests/test_sprint7_to_9_roleplay_translator_and_stress.py`, `auto_qa.py` Suite 23 | Gọi qua `/api/chat` (mode `translate` / `qa`) | Hoạt động 100% offline. |
| `F19` | Điều khiển Robot, Arbiter, E-STOP, Biểu cảm & Chế độ (`/api/robot/move,estop*,arbiter,mode,expression`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/server/app.py:2031,3851,3890,3931,4120,4296,4321` | `tests/test_standalone_server_and_api.py:180`, `tests/test_sprint3_robotics_safety_and_fuzz.py` | `web/assets/js/lumi-app.js:2425,2555,2569,4327`, `lumi-robotics-studio.js:239,323,348` | Có khóa liên động E-STOP an toàn toàn cục. |
| `F20` | Danh bạ Khuôn viên HPC, Bản đồ A*, Động học & Nav2 Tour (`directoryStage`, `/api/planner/*`, `/api/robot/nav_*`, `/api/kinematics/simulate`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/ai/path_planner.py`, `kinematics_twin.py`, `lumi_os/server/app.py:521,1663,2055,2077,3956,4023,4073` | `tests/test_v10_architecture_and_realtime.py:154`, `tests/test_v12_thesis_algorithms.py`, `tests/test_v13_kinematics_blackbox_and_audit_fixes.py` | `web/dialogue_1on1.html:1260` (`directoryStage`), `lumi-app.js:2366,5750,5791,5935`, `lumi-robotics-studio.js:411` | `ACTIVE_NAV_TOUR` liên động trực tiếp với E-STOP (`app.py:3862`). |
| `F21` | Cầu nối Mô phỏng Gazebo 3D & Phần cứng ROS 2 (`/api/robot/sim3d/*`, `/api/ros2/hardware/*`, `simulation/`, `robot/`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/server/sim3d_bridge.py`, `ros2_hardware.py`, `lumi_os/server/app.py:2085,2092,4038,4055,4191-4272`, `simulation/tb3_avoid/` | `tests/test_v14_real_ros2_hardware_bridge.py`, `tests/test_scene_3d_worlds.py`, `simulation/test/test_thesis_modules.py`, `robot/src/lumi_core/test/*.py` | `web/assets/js/lumi-robotics-studio.js:289,380,401,758-897`, `lumi-app.js:2315,2358` | Unit/HTTP bridge pass; runtime `colcon`/Gazebo thật là `UNKNOWN` ngoài sandbox. |
| `F22` | Bám khuôn mặt Face Tracker (`GET/POST /api/robot/face_tracker`, `FACE_TRACKER_STATE`) | `UI_STUB` | `lumi_os/server/app.py:202,896,2130,4354-4390` (chỉ clamp `pan`/`tilt` trong RAM, chưa gọi `ROS2_HW_CLIENT.send_servo`), `config/hardware_pins.yaml:6,13` | `tests/test_standalone_server_and_api.py:273-293`, `tests/test_v10_new_features_and_hardening.py:143` | `web/assets/js/lumi-sensors-hub.js:935` | Giữ `DEFER` chờ xác minh cụm servo GPIO 12/13 trên Raspberry Pi thật. |
| `F23` | Camera Phần cứng trực tiếp (`GET /api/camera/snapshot`, `GET /api/camera/stream`) | `UNKNOWN` | `lumi_os/server/app.py:2146,2153` (`HardwareCameraManager`) | `0` trong `tests/` | `0` trong `web/` (UI đang đọc `/api/robot/sim3d/camera.jpg`) | Cần xác minh động khi cắm camera thật trên Raspberry Pi (`DEFER`, không kết luận xóa). |
| `F24` | Kho Năng lực, Gestures, Choreography & Expression Profiles (`/api/robot/capabilities/*,gestures,choreography,expression_profiles`) | `DEAD_CODE` | `capability_registry.py`, `lumi_os/ai/pedagogy.py:588`, `lumi_os/server/app.py:2022,2113,2139,3922,4345` | `0` test HTTP trên `app.py` | `0` trong `web/` | 5 route không có UI/test trên `app.py`; riêng `/api/robot/choreography` có mirror ở `laravel-admin/routes/api.php:21` → giữ `DEFER` chờ xác minh động. |
| `F25` | Cảm biến, Vision AI, Telemetry SSE, Hộp đen SHA-256 & Chẩn đoán (`/api/sensors/*`, `/api/vision/*`, `/api/events/stream`, `/api/flight_recorder*`, `/api/diagnostics/*`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/runtime/flight_recorder.py:89`, `lumi_os/server/app.py:1501-1569,1703-1714,1978-2038,2202,3611,4091` | `tests/test_v10_architecture_and_realtime.py`, `tests/test_v13_kinematics_blackbox_and_audit_fixes.py`, `tests/test_vision_and_view_fixes.py` | `web/assets/js/lumi-sse.js:53`, `lumi-sensors-hub.js:543,618,812,878`, `lumi-app.js:5969,6249` | Đầy đủ chuỗi băm toàn vẹn `lumi_flight_log`. |
| `F26` | Không gian Bối cảnh 10 cảnh & Ngân hà WebGL (`/api/config/scene`, `lumi-scenes.js`, `lumi-galaxy-webgl.js`) | `IMPLEMENTED_AND_TESTED` | `config/lumi_scene.json:1-16`, `lumi_os/server/app.py:1858,2718` | `tests/test_scene_3d_worlds.py` | `web/dialogue_1on1.html:1288,1634,1756-1757`, `web/assets/js/lumi-scenes.js:1784-1825,1892,1963,2211` | `lumi-scenes.js` gọi trực tiếp `LumiGalaxyWebGL` (`DO_NOT` xóa). |
| `F27` | Quản trị cấu hình, Provider `.env`, Auth Gate & Sao lưu (`/api/config`, `/api/admin/providers*`, `/api/admin/backup`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/runtime/provider_vault.py`, `lumi_os/runtime/security.py:223`, `lumi_os/server/app.py:269,1260,1909,1965,2793-2831,2915` | `tests/test_training_and_provider_vault.py`, `tests/test_v10_new_features_and_hardening.py:156` | `web/dialogue_1on1.html:1687-1709`, `web/assets/js/lumi-app.js:2675-2706,3340,3676,3779,4220-4301,4468` | Lưu ý `RISK` fallback cứng `"lumi_demo_admin_token"` ở `app.py:269` khi chạy mạng LAN. |
| `F28` | Đồng bộ Outbox & Quản trị Đội Robot Laravel 11 / MySQL 8 / Mosquitto (`OutboxSyncWorker`, `infra/`) | `IMPLEMENTED_AND_TESTED` | `lumi_os/runtime/outbox.py:27`, `training.py:208,466`, `infra/sql/schema.sql:5-62`, `infra/laravel-admin/routes/api.php:9-41`, `infra/mosquitto/mosquitto.conf:5-11` | `tests/test_sprint2_deep_os_and_skills.py:135`, `tests/test_training_and_provider_vault.py:291`, `tests/test_tb3_and_gui_fixes.py:130-137` | Giao diện riêng tại `infra/laravel-admin/resources/views/dashboard.blade.php` | Đáp ứng yêu cầu đồ án **FR-07** (`DO_NOT` xóa Laravel; cần bật lại MQTT Auth + ACL cho mạng LAN Pi ↔ Laptop). |
| `F29` | Bộ dữ liệu âm thanh nghiệm thu 80 câu (`data/test_sets/audio_80cau/*.wav`, `80` file, `7.8M`) | `IMPLEMENTED_NO_TEST_NO_UI` | `80` tệp `.wav` được track tại `40e588d`, gắn với báo cáo `docs/KET_QUA_NGHIEM_THU_80_CAU.md` | `0` tham chiếu tự động trong `tests/` & `scripts/` | `0` trong `web/` | Tài sản dữ liệu đánh giá đồ án không có script tái tạo (`DO_NOT` xóa). |
| `F30` | Các tính năng mới đề xuất chưa viết code trong `40e588d` (`Human Handoff`, `lumi-a11y.js`, `SessionFeedback`, `Offline Status Page`, `Safety Escalation Banner`, `QR Wayfinding`, `Guided Onboarding`, `KB expires_at`, `Staff Quick Mode`) | `DOC_ONLY` | `0` dòng code trong `40e588d` (`git grep` = `0` cho `handoff`, `HandoffTickets`, `lumi-a11y`, `SessionFeedback`, `offline_status`, `qrcode`, `expires_at`, `StaffQuickMode`) | `0` | `0` | Chỉ chọn đúng 5 mục cô lập (`P0 #1,#5,#6,#7`, `P1 #12`) vào diện `DO` tại Phase A4. |
