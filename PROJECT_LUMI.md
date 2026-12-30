# Tài Liệu Thiết Kế Tổng Thể Hệ Thống — `PROJECT_LUMI.md`

> Tài liệu chuẩn hóa kiến trúc giao diện, luồng nghiệp vụ, API và cơ sở dữ liệu cho hệ thống **Lumi** (`robot-lumi-ui`), phục vụ các AI coding assistant và kỹ sư phát triển đọc hiểu và triển khai đồng bộ.

---

## Thông Tin Tổng Quan Dự Án

- **Tên dự án:** Lumi (`robot-lumi-ui`)
- **Mục tiêu & đối tượng sử dụng:** Giải quyết nhu cầu giao tiếp giữa con người với AI trên nền tảng web và robot tương tác thực địa (TurtleBot3 / ROS 2 / Kiosk công cộng), hỗ trợ giao tiếp và luyện tập thông tin đa ngôn ngữ (5 ngôn ngữ chuẩn: Tiếng Việt `VI`, Tiếng Anh `EN`, Tiếng Trung `ZH`, Tiếng Hàn `KO`, Tiếng Nhật `JA`).
- **Kiến trúc triển khai chính:**
  - **Frontend / Kiosk:** `web/kiosk.html` (bọc chế độ tự hành & riêng tư công cộng) nhúng `web/dialogue_1on1.html` (ứng dụng điều khiển và giao tiếp 1-1 toàn diện), tải tài nguyên offline zero-CDN (`web/assets/fonts/`, `web/assets/css/lumi-design-system.css`).
  - **Local Runtime & AI Server:** `lumi_os/` (HTTP/SSE server `lumi_os/server/app.py`, AI/RAG/Pronunciation/Signature Engines `lumi_os/ai/`, Supervisor/Training/Flight Recorder `lumi_os/runtime/`).
  - **Robot & Simulation:** `robot/` (ROS 2 `lumi_core`, `robot/audio_fixed/` earcon/WAV 5 ngôn ngữ) và `simulation/` (ROS 2 `tb3_avoid`, URDF, SDF `worlds/`, `models/vietnam_heritage/`).
  - **Cloud / Fleet Sync (tùy chọn):** `infra/` (Docker, Nginx, Mosquitto MQTT, MySQL 8 `infra/sql/schema.sql`, Laravel Admin `infra/laravel-admin/routes/api.php`).
- **Danh sách các trang / màn hình chính:**
  1. **Màn hình Kiosk Công Cộng** (`kiosk.html`)
  2. **Tổng quan (`overview`)** — gồm 3 subtab: `status`, `signature`, `research`
  3. **Giao tiếp & Ngoại ngữ (`dialogue`)** — gồm 4 mode: `qa`, `pronounce`, `roleplay`, `translate`
  4. **Điều khiển Robot (`robotics`)** — gồm 4 subtab: `drive`, `map`, `behavior`, `hardware`
  5. **Cảm biến & Hệ thống (`sensors`)** — gồm 4 subtab: `lidar`, `av`, `system`, `datastore`
  6. **Hoạt động & Nhật ký (`activity`)** — gồm 2 subtab: `events`, `sessions`
  7. **Bối cảnh & Không gian (`scenes`)** — gồm 2 subtab: `gallery`, `settings`
  8. **Cài đặt & Quản trị (`#adminModalBackdrop`)** — gồm 6 tab: `tuning`, `audio`, `providers`, `training`, `configs`, `diagnostics` *(Chế độ demo nội bộ LAN: gỡ Auth Gate nhập token trên UI quản trị; không triển khai public internet nếu chưa bật lại xác thực)*
  9. **Bảng lệnh nhanh (`#cmdPaletteBackdrop`)** — mở từ Topbar hoặc phím tắt
  *(Ghi chú quyết định `UI-1`: Đã gỡ màn hình tĩnh `Danh bạ trường` khỏi sidebar; toàn bộ kho tri thức khuôn viên `campus_kb.py`, `data/kb_seed.csv`, Hybrid RAG và tọa độ dẫn đường Nav2/Gazebo 3D được giữ nguyên để hỏi đáp trực tiếp qua `dialogue` và điều hướng tại `robotics`).*

---

## 1. Bản Đồ Cấu Trúc Toàn Dự Án (Sitemap)

```mermaid
graph TD
    Kiosk["Kiosk Công Cộng (kiosk.html)"] -->|Nhúng iframe / Chế độ tự hành| App["Ứng dụng chính (dialogue_1on1.html)"]
    App --> Overview["Tổng quan (overview)"]
    App --> Dialogue["Giao tiếp & Ngoại ngữ (dialogue)"]
    App --> Robotics["Điều khiển Robot (robotics)"]
    App --> Sensors["Cảm biến & Hệ thống (sensors)"]
    App --> Activity["Hoạt động & Nhật ký (activity)"]
    App --> Scenes["Bối cảnh & Không gian (scenes)"]

    App -->|Nút Cài đặt & Quản trị| Admin["Quản trị & Cấu hình (#adminModalBackdrop)"]
    App -->|Nút Bảng lệnh / Phím tắt| CmdPalette["Bảng lệnh nhanh (#cmdPaletteBackdrop)"]

    Overview --> OvStatus["Subtab: Trạng thái (status)"]
    Overview --> OvSignature["Subtab: Signature (signature)"]
    Overview --> OvResearch["Subtab: Nghiên cứu / RAG (research)"]

    Dialogue --> ModeQA["Mode: Hỏi đáp (qa)"]
    Dialogue --> ModePronounce["Mode: Luyện phát âm (pronounce)"]
    Dialogue --> ModeRoleplay["Mode: Nhập vai (roleplay)"]
    Dialogue --> ModeTranslate["Mode: Phiên dịch (translate)"]

    Robotics --> RobDrive["Subtab: Vận hành & E-STOP (drive)"]
    Robotics --> RobMap["Subtab: Bản đồ & Nav2 (map)"]
    Robotics --> RobBehavior["Subtab: Hành vi & Biểu cảm (behavior)"]
    Robotics --> RobHardware["Subtab: Phần cứng & Sim 3D (hardware)"]

    Sensors --> SenLidar["Subtab: LiDAR (lidar)"]
    Sensors --> SenAV["Subtab: Camera & Audio (av)"]
    Sensors --> SenSys["Subtab: Tài nguyên hệ thống (system)"]
    Sensors --> SenStore["Subtab: Kho dữ liệu & RAG (datastore)"]

    Activity --> ActEvents["Subtab: Sự kiện (events)"]
    Activity --> ActSessions["Subtab: Phiên & Hộp đen (sessions)"]

    Scenes --> ScGallery["Subtab: Thư viện bối cảnh (gallery)"]
    Scenes --> ScSettings["Subtab: Tùy chỉnh không gian (settings)"]

    Admin --> AdmTuning["Tab: Tinh chỉnh nóng (tuning)"]
    Admin --> AdmAudio["Tab: Giọng nói & Âm thanh (audio)"]
    Admin --> AdmProviders["Tab: Nhà cung cấp AI (providers)"]
    Admin --> AdmTraining["Tab: Huấn luyện & Duyệt KB (training)"]
    Admin --> AdmConfigs["Tab: Cấu hình hệ thống (configs)"]
    Admin --> AdmDiag["Tab: Chẩn đoán & Sao lưu (diagnostics)"]
```

---

## 2. Các Luồng Hoạt Động Thực Tế (User + API + Database Flows)

### Luồng 1: Khởi tạo phiên, Kiosk Công cộng & Reset Riêng tư

```mermaid
flowchart TD
    U1["Người dùng mở kiosk.html hoặc dialogue_1on1.html"] --> FetchCfg["GET /api/config/tuning & GET /api/config/scene"]
    FetchCfg --> InitSess["POST /api/session/start"]
    InitSess --> KioskCheck{"Đang ở chế độ kiosk.html?"}
    KioskCheck -->|Có| PrivacyTimer["Bắt đầu đếm ngược Privacy (mặc định 180s từ tuning)"]
    KioskCheck -->|Không| ActiveUI["Vào giao diện làm việc bình thường"]
    PrivacyTimer --> LangOrContrast{"Người dùng bấm đổi ngôn ngữ / Sunlight?"}
    LangOrContrast -->|Đổi VI/EN/ZH/KO/JA| SyncProfile["Cập nhật giao diện + POST /api/audio/profile"]
    LangOrContrast -->|Bật/tắt Sunlight| SetContrast["postMessage LUMI_SET_CONTRAST -> [data-contrast=sunlight]"]
    PrivacyTimer --> Warn15{"Còn <= 15s không tương tác?"}
    Warn15 -->|Có| ShowWarn["Hiển thị banner cảnh báo 15s trước khi xóa phiên"]
    ShowWarn -->|Người dùng chạm màn hình| ResetTimer["Đặt lại bộ đếm 180s"]
    ShowWarn -->|Hết giờ hoặc bấm Kết thúc phiên| ResetCall["postMessage LUMI_KIOSK_PRIVACY_RESET -> POST /api/session/reset"]
    ResetCall -->|200 OK| ClearMem["Xóa trạng thái hội thoại tạm + ghi log + quay về màn hình chờ"]
    ResetCall -->|Lỗi mạng/HTTP| ShowErr["Hiển thị thông báo lỗi khôi phục phiên & cho phép thử lại"]
```

### Luồng 2: Giao tiếp Đa ngôn ngữ, RAG, Phát âm & TTS/STT

```mermaid
flowchart TD
    InMode{"Chọn đầu vào giao tiếp"} -->|Giọng nói| RecAudio["Ghi âm micro gửi POST /api/stt"]
    RecAudio -->|Thành công| GotText["Nhận transcript văn bản"]
    RecAudio -->|Lỗi mic / STT| FallbackAudio["Thông báo lỗi STT + phát earcon lỗi (/api/audio_fixed/...)"]
    InMode -->|Văn bản| GotText
    InMode -->|Ảnh + Câu hỏi| VisionCall["POST /api/vision/chat"]

    GotText --> ModeBranch{"Mode đang chọn trên Topbar"}
    ModeBranch -->|qa / roleplay / translate| ChatCall["POST /api/chat/stream (hoặc /api/chat)"]
    ModeBranch -->|pronounce| PronCall["POST /api/pronunciation/evaluate"]

    ChatCall --> RagLookup["Truy vấn tri thức nội bộ: LearnedKnowledgeFTS + lumi_rag_chunks / lumi_rag_vectors"]
    RagLookup --> LLMOrRule["Xử lý qua Provider AI hoặc Dialogue Rules"]
    LLMOrRule -->|Thành công| SaveOut["Lưu lịch sử + đẩy OutboxSyncQueue + ghi lumi_flight_log"]
    SaveOut --> StreamBack["Trả SSE chunks về UI -> gọi GET/POST /api/tts phát giọng nói"]
    LLMOrRule -->|Lỗi Provider / Timeout| FallbackErr["Trả mã lỗi rõ ràng + đề xuất chuyển nhà cung cấp/offline fallback"]

    PronCall --> ScoreEngine["Chấm điểm phát âm & lỗi âm vị"]
    ScoreEngine -->|Thành công| SavePron["Ghi vào bảng lumi_pronunciation_history"]
    SavePron --> ShowPronUI["Hiển thị điểm số, từ sai & bài tập từ /api/pedagogy/drills"]
    ScoreEngine -->|Audio rỗng / lỗi| PronErr["Thông báo thu âm lại"]
```

### Luồng 3: Điều khiển Robot, Điều hướng Nav2, Simulation 3D & E-STOP

```mermaid
flowchart TD
    Cmd{"Thao tác trên tab Điều khiển Robot"} -->|Khẩn cấp| EstopHit["Bấm #estopBtn -> POST /api/robot/estop"]
    EstopHit --> StopMotion["Khóa Arbiter, dừng cmd_vel ngay + ghi NhatKySuCoAnToan & Flight Recorder"]
    StopMotion --> UnlockPrompt{"Mở khóa?"}
    UnlockPrompt -->|Bấm Mở khóa| EstopUnlock["POST /api/robot/estop/unlock"]

    Cmd -->|Lái tay / Joystick| MoveCmd["POST /api/robot/move hoặc POST /api/ros2/hardware/cmd_vel"]
    MoveCmd --> CheckEstop{"E-STOP đang khóa?"}
    CheckEstop -->|Có| Reject423["Từ chối lệnh + hiện banner cảnh báo E-STOP đang kích hoạt"]
    CheckEstop -->|Không| LogCmd["Ghi LichSuLenhCmdVel & thực thi qua bridge ROS 2 / Sim3D"]

    Cmd -->|Chọn điểm đến / Tour| NavGoal["POST /api/robot/nav_goal hoặc /api/robot/nav_tour hoặc /api/ros2/hardware/nav2_goal"]
    NavGoal --> TrackNav["Poll GET /api/robot/nav_status & SSE /api/events/stream"]
    NavGoal -->|Hủy| NavCancel["POST /api/robot/nav_cancel"]

    Cmd -->|Chạy mô phỏng 3D| Sim3D["POST /api/robot/sim3d/launch hoặc /api/robot/sim3d/world"]
    Sim3D -->|Thành công| SimOK["Cập nhật GET /api/robot/sim3d/status"]
    Sim3D -->|Lỗi ROS/Gazebo| SimErr["Hiển thị thông báo lỗi cầu nối Sim3D"]
```

### Luồng 4: Cảm biến, Sự kiện thời gian thực (SSE), Hộp đen & Kho tri thức

```mermaid
flowchart TD
    OpenMon["Mở Sensors / Activity / Overview"] --> SubSSE["Kết nối SSE GET /api/events/stream"]
    SubSSE --> LiveFeed["Cập nhật real-time FSM Badge, Lidar Sector, Telemetry, Events"]
    LiveFeed -->|Mất kết nối SSE| ReconnectSSE["Hiển thị cảnh báo mất luồng + tự động kết nối lại"]

    OpenMon -->|Xem Camera| CamCall["GET /api/camera/stream hoặc /api/camera/snapshot"]
    OpenMon -->|Xem Lidar / Hệ thống| SysCall["GET /api/sensors/snapshot & GET /api/system_stats & GET /api/metrics"]

    OpenMon -->|Nạp tài liệu RAG| IngestRAG["POST /api/rag/ingest hoặc POST /api/rag/reindex"]
    IngestRAG -->|Thành công| RagDB["Cập nhật lumi_rag_chunks & lumi_rag_vectors"]
    IngestRAG -->|Lỗi định dạng| RagErr["Thông báo lỗi nạp dữ liệu"]

    OpenMon -->|Kiểm tra Hộp đen| FlightCheck["GET /api/flight_recorder & GET /api/flight_recorder/verify"]
    FlightCheck --> ExportFlight["Xuất log qua GET /api/flight_recorder/export"]
```

### Luồng 5: Tiện ích học tập hội thoại & Quản trị + Đồng bộ Fleet Backend

```mermaid
flowchart TD
    DirAct["Hội thoại AI / API tiện ích cá nhân"] --> CrudCall{"Loại dữ liệu"}
    CrudCall -->|Nhắc việc| RemAPI["GET/POST/DELETE /api/reminders -> bảng Reminders"]
    CrudCall -->|Flashcards| CardAPI["GET/POST/DELETE /api/flashcards & POST /api/flashcards/review -> PersonalFlashcards"]
    CrudCall -->|Nhiệm vụ| TaskAPI["GET/POST/DELETE /api/tasks & POST /api/tasks/complete -> SmartTasks & StudyActivityLog"]
    CrudCall -->|Bộ nhớ / Sự thật| MemAPI["GET/POST/DELETE /api/memory & /api/learned_facts -> UserMemory & lumi_learned_facts"]

    AdminAct["Mở #adminModalBackdrop (Demo nội bộ LAN)"] --> LanCheck{"Request cùng-origin local/LAN?"}
    LanCheck -->|Không phải LAN / Cross-site không có X-Robot-Token| Reject401["Từ chối 401 Unauthorized"]
    LanCheck -->|Local / LAN hợp lệ| AdminOps{"Truy cập trực tiếp 6 tab quản trị"}
    AdminOps -->|Tinh chỉnh nóng| SaveTune["POST /api/config/tuning -> ghi tách biệt data/runtime/runtime_tuning.json"]
    AdminOps -->|Cấu hình Provider AI| SaveProv["POST /api/admin/providers & test kết nối /api/admin/providers/test"]
    AdminOps -->|Duyệt tri thức tự học| ReviewKB["GET/POST /api/training/review_queue -> cập nhật LearnedKnowledge & FTS"]
    AdminOps -->|Chẩn đoán & Sao lưu| DiagBk["POST /api/diagnostics/self_test & POST /api/admin/backup"]

    SyncWorker["Tiến trình nền / Outbox Worker"] --> ReadOutbox["Đọc bản ghi chờ từ OutboxSyncQueue"]
    ReadOutbox --> PushLaravel["Gửi tới Backend Laravel: POST /api/v1/sync (cùng turns, knowledge)"]
    PushLaravel -->|200 OK| MarkSynced["Cập nhật trạng thái đã đồng bộ trong SQLite & lưu vào MySQL 8 (robots, turns, telemetry, events)"]
    PushLaravel -->|Mất mạng / 5xx| RetryBackoff["Giữ nguyên trong OutboxSyncQueue, thử lại sau"]
```

> **Lưu ý bảo mật LAN (`UI-2`):** Chế độ demo nội bộ LAN: gỡ Auth Gate nhập token trên UI quản trị; không triển khai public internet nếu chưa bật lại xác thực.

---

## 3. Danh Mục API Đầy Đủ

### 3.1. Local Runtime Server (`lumi_os/server/app.py`)

#### Nhóm Phiên, Y tế, Sự kiện & Tệp chuẩn
- `GET /api/healthz`, `GET /api/health`: Kiểm tra trạng thái sống của server.
- `GET /api/events/stream`: Luồng Server-Sent Events (SSE) đẩy trạng thái FSM, sự kiện robot và nhật ký thời gian thực.
- `GET /api/activity`: Lấy danh sách sự kiện hoạt động gần đây.
- `POST /api/session/start`, `POST /api/session/reset`: Khởi tạo phiên làm việc mới và đặt lại phiên (dùng cho Kiosk privacy reset).
- `GET /api/system/architecture`, `GET /api/system/capabilities`: Thông tin kiến trúc và năng lực hiện có của hệ thống.
- `GET /api/system_stats`, `GET /api/metrics`: Chỉ số CPU/RAM/nhiệt độ và metrics vận hành.
- `GET /robots.txt`, `GET /sitemap.xml`, `GET /site.webmanifest`: Tệp chuẩn SEO/PWA phục vụ tại root.

#### Nhóm Giao tiếp AI, Giọng nói, Thị giác & Ngoại ngữ
- `POST /api/chat`, `POST /api/chat/stream`: Gửi hội thoại AI (trả thường hoặc stream SSE).
- `POST /api/vision/chat`, `POST /api/vision/telemetry`: Hội thoại kèm hình ảnh camera và telemetry thị giác.
- `POST /api/stt`: Chuyển giọng nói thành văn bản (Speech-to-Text).
- `GET /api/tts`, `POST /api/tts`: Tổng hợp văn bản thành giọng nói (Text-to-Speech).
- `GET /api/audio_fixed/<file>`: Phát file WAV fallback / earcon 5 ngôn ngữ từ `robot/audio_fixed/`.
- `GET /api/audio/profile`, `POST /api/audio/profile`: Đọc/cập nhật cấu hình profile âm thanh & giọng nói.
- `GET /api/voices`, `POST /api/voices/preview`: Danh sách giọng đọc và nghe thử.
- `GET /api/pedagogy/drills`, `GET /api/pedagogy/profile`, `POST /api/pedagogy/assessment`, `POST /api/pedagogy/profile/reset`: Bài tập sư phạm, hồ sơ người học và đánh giá năng lực.
- `GET /api/pronunciation/analytics`, `POST /api/pronunciation/evaluate`: Chấm điểm phát âm và thống kê lịch sử phát âm.
- `GET /api/quiz/topics`, `GET /api/quiz/stats`, `POST /api/quiz/start`, `POST /api/quiz/answer`: Hệ thống trắc nghiệm ngoại ngữ/kiến thức.
- `GET /api/bridge`, `GET /api/bridge/export`, `POST /api/bridge`: Quản lý phiên cầu nối phiên dịch (Language Bridge) và xuất dữ liệu.

#### Nhóm Tri thức, RAG, Thư mục & Signature Engines
- `GET /api/rag/stats`, `POST /api/rag/query`, `POST /api/rag/ingest`, `POST /api/rag/reindex`, `DELETE /api/rag/documents`: Truy vấn, nạp, lập chỉ mục lại và xóa tài liệu Hybrid RAG.
- `GET /api/learned_facts`, `POST /api/learned_facts`, `DELETE /api/learned_facts`: Quản lý các sự thật đã học.
- `GET /api/memory`, `POST /api/memory`, `DELETE /api/memory`: Quản lý bộ nhớ dài hạn của người dùng.
- `GET /api/reminders`, `POST /api/reminders`, `DELETE /api/reminders`: Quản lý nhắc việc.
- `GET /api/tasks`, `POST /api/tasks`, `POST /api/tasks/complete`, `DELETE /api/tasks`: Quản lý nhiệm vụ học tập/công việc.
- `GET /api/flashcards`, `POST /api/flashcards`, `POST /api/flashcards/review`, `DELETE /api/flashcards`: Thẻ ghi nhớ và ôn tập lặp lại ngắt quãng.
- `GET /api/study/stats`, `GET /api/briefing`: Thống kê học tập và bản tin tóm tắt đầu ngày.
- `GET /api/weather`, `GET /api/media/resolve`, `GET /api/media/stream`: Tiện ích thời tiết và giải mã/stream media nội bộ.
- `GET /api/signature/state`: Trạng thái tổng hợp Signature Engines.
- `GET /api/routines`, `POST /api/routines`, `DELETE /api/routines`: Kịch bản tự động (Routines).
- `GET /api/missions`, `POST /api/missions`: Nhiệm vụ đa bước (Missions).

#### Nhóm Robot, ROS 2, Điều hướng & Mô phỏng 3D
- `POST /api/robot/estop`, `POST /api/robot/estop/unlock`: Kích hoạt dừng khẩn cấp E-STOP và mở khóa an toàn.
- `POST /api/robot/move`: Lệnh di chuyển cơ bản.
- `GET /api/robot/arbiter`, `POST /api/robot/arbiter`: Trạng thái và điều phối quyền ưu tiên điều khiển (Arbiter).
- `GET /api/robot/gestures`, `POST /api/robot/choreography`: Danh sách cử chỉ và chạy chuỗi hành động.
- `GET /api/robot/expression_profiles`, `POST /api/robot/expression`: Cấu hình và đổi biểu cảm khuôn mặt/OLED.
- `POST /api/robot/mode`: Chuyển chế độ vận hành robot.
- `GET /api/robot/face_tracker`, `POST /api/robot/face_tracker`: Bật/tắt và theo dõi trạng thái bám khuôn mặt.
- `GET /api/robot/capabilities/catalog`, `POST /api/robot/capabilities/execute`: Danh mục và thực thi capability của `lumi_core`.
- `GET /api/robot/nav_destinations`, `GET /api/robot/nav_status`, `POST /api/robot/nav_goal`, `POST /api/robot/nav_cancel`, `POST /api/robot/nav_tour`: Điểm đến, trạng thái, gửi/hủy mục tiêu Nav2 và chạy tour tự động.
- `GET /api/planner/map`, `POST /api/planner/astar`, `POST /api/kinematics/simulate`: Đọc bản đồ, tìm đường A* và mô phỏng động học.
- `GET /api/robot/sim3d/status`, `POST /api/robot/sim3d/launch`, `POST /api/robot/sim3d/world`: Điều khiển cầu nối mô phỏng 3D Gazebo / `simulation/`.
- `GET /api/ros2/hardware/status`, `POST /api/ros2/hardware/connect`, `POST /api/ros2/hardware/disconnect`, `POST /api/ros2/hardware/cmd_vel`, `POST /api/ros2/hardware/servo`, `POST /api/ros2/hardware/nav2_goal`: Cầu nối phần cứng ROS 2 trực tiếp.

#### Nhóm Cảm biến, Camera, Hộp đen & Đánh giá
- `GET /api/sensors/snapshot`, `POST /api/sensors/arbiter`: Ảnh chụp tức thời dữ liệu cảm biến (LiDAR/IMU/Pin) và phân xử nguồn cảm biến.
- `GET /api/camera/snapshot`, `GET /api/camera/stream`: Ảnh tĩnh và luồng video camera.
- `GET /api/flight_recorder`, `GET /api/flight_recorder/verify`, `GET /api/flight_recorder/export`: Xem, kiểm tra tính toàn vẹn và xuất nhật ký hộp đen.
- `GET /api/evaluation/run`: Chạy bộ đánh giá chất lượng.

#### Nhóm Cấu hình, Huấn luyện & Quản trị
- `GET /api/config`, `POST /api/config`: Cấu hình chung ứng dụng.
- `GET /api/config/tuning`, `POST /api/config/tuning`: Đọc/lưu tham số tinh chỉnh nóng (lưu runtime vào `data/runtime/runtime_tuning.json`, giữ `config/runtime_tuning.json` làm mặc định).
- `GET /api/config/scene`, `POST /api/config/scene`: Đọc/đổi bối cảnh hiển thị (`config/lumi_scene.json`).
- `GET /api/autonomous/status`, `POST /api/autonomous/heartbeat`: Theo dõi và gửi heartbeat cho chế độ tự hành.
- `GET /api/admin/providers`, `POST /api/admin/providers`, `POST /api/admin/providers/test`: Quản lý và kiểm tra kết nối các AI Providers.
- `POST /api/admin/backup`: Sao lưu dữ liệu quản trị.
- `GET /api/training/knowledge`, `POST /api/training/knowledge`, `DELETE /api/training/knowledge`: Quản trị kho tri thức huấn luyện.
- `GET /api/training/review_queue`, `POST /api/training/review_queue`, `POST /api/training/review_queue/dismiss`: Hàng đợi duyệt tri thức tự động.
- `GET /api/training/runs`, `POST /api/training/run`, `GET /api/training/export.jsonl`: Lịch sử phiên huấn luyện, kích hoạt huấn luyện và xuất JSONL.
- `GET /api/data/export_kb`: Xuất kho tri thức KB.
- `GET /api/diagnostics/self_test`, `POST /api/diagnostics/self_test`, `GET /api/diagnostics/bundle`: Tự kiểm tra sức khỏe hệ thống và tải gói chẩn đoán.

### 3.2. Backend Quản trị Fleet (`infra/laravel-admin/routes/api.php`)
- `POST /api/v1/sync`: Nhận batch đồng bộ từ `OutboxSyncQueue` của các thiết bị Lumi.
- Nhóm `turns`: Đồng bộ và truy vấn lịch sử lượt hội thoại theo robot.
- Nhóm `knowledge`: Đồng bộ và quản trị mục tri thức phân tán.
- Nhóm `dashboard/snapshot`: Ảnh chụp tổng hợp trạng thái đội robot cho trang quản trị.
- Nhóm `fleet`: Quản lý danh sách và trạng thái từng robot trong đội.

---

## 4. Kiến Trúc Cơ Sở Dữ Liệu Đầy Đủ

Hệ thống sử dụng **2 tầng cơ sở dữ liệu**:
1. **Local SQLite WAL** (trên thiết bị / server cục bộ) bảo đảm hoạt động offline hoàn chỉnh, tìm kiếm toàn văn FTS5 và lưu hộp đen bất biến.
2. **MySQL 8** (`infra/sql/schema.sql`) trên máy chủ quản trị tập trung (Fleet Admin).

```mermaid
erDiagram
    robots ||--o{ turns : "has"
    robots ||--o{ telemetry : "reports"
    robots ||--o{ events : "logs"
    TrainingRuns ||--o{ TrainingRunCases : "contains"
    LearnedKnowledge ||--|| LearnedKnowledgeFTS : "indexed_by"
    lumi_rag_chunks ||--|| lumi_rag_vectors : "embedded_in"
    SmartTasks ||--o{ StudyActivityLog : "records"

    robots {
        string id PK
        string name
        string status
    }
    turns {
        bigint id PK
        string robot_id FK
        string lang
        text user_text
        text assistant_text
    }
    knowledge_items {
        bigint id PK
        string title
        text content
        string keywords
    }
    LearnedKnowledge {
        int id PK
        string question
        text answer
        string lang
    }
    OutboxSyncQueue {
        int id PK
        string payload_type
        text payload_json
        string status
    }
```

### 4.1. Các bảng SQLite WAL cục bộ
- **Nhóm Tri thức, Huấn luyện & Đồng bộ (`lumi_os/runtime/training.py`, `flight_recorder.py`):**
  - `LearnedKnowledge` & `LearnedKnowledgeFTS` (FTS5 `unicode61`): Kho tri thức đã học kèm chỉ mục tìm kiếm toàn văn đa ngôn ngữ.
  - `AutoReviewQueue`: Hàng đợi câu trả lời/tri thức cần quản trị viên duyệt hoặc bác bỏ.
  - `TrainingRuns`, `TrainingRunCases`: Lịch sử các đợt chạy đánh giá/huấn luyện và từng test case chi tiết.
  - `DailyRuntimeUsage`: Thống kê mức độ sử dụng theo ngày.
  - `OutboxSyncQueue`: Hàng đợi đồng bộ bất đồng bộ từ Local lên Backend Laravel (`/api/v1/sync`).
  - `lumi_flight_log`: Hộp đen (Flight Recorder) ghi lại dấu vết vận hành, quyết định AI và kiểm chứng tính toàn vẹn.
- **Nhóm Hybrid RAG, Phát âm & Signature Engines (`lumi_os/ai/`):**
  - `lumi_rag_chunks`, `lumi_rag_vectors`: Đoạn văn bản tri thức và vector embedding phục vụ truy vấn lai (hybrid search).
  - `lumi_pronunciation_history`: Lịch sử luyện phát âm, điểm số và chi tiết lỗi theo phiên.
  - `lumi_routines`: Cấu hình các kịch bản Routine tự động.
  - `lumi_missions`: Theo dõi nhiệm vụ đa bước.
  - `lumi_bridge_sessions`: Lịch sử phiên cầu nối phiên dịch.
  - `lumi_learned_facts`: Các sự thật ngắn gọn trích xuất từ người dùng.
- **Nhóm Thư mục, Tiện ích & Học tập (`lumi_os/ai/productivity.py`, `study_notes.py`, `utilities.py`, `workspace_tasks.py`):**
  - `Reminders`: Nhắc việc theo thời gian.
  - `PersonalFlashcards`: Bộ thẻ flashcard và lịch sử ôn tập.
  - `UserMemory`: Trí nhớ ngữ cảnh cá nhân hóa theo người dùng.
  - `SmartTasks`: Nhiệm vụ thông minh kèm trạng thái hoàn thành.
  - `StudyActivityLog`: Nhật ký tiến độ học tập.
- **Nhóm Edge ROS 2 (`simulation/tb3_avoid/ai_audio_stt_nlp.py`):**
  - `NhatKyDoTreThucNghiem`: Đo độ trễ thực nghiệm pipeline Edge.
  - `ThongSoVanHanh`: Thông số vận hành ghi nhận ở tầng ROS 2.
  - `NhatKyLidarSector`: Nhật ký vật cản theo cung góc LiDAR.
  - `TrangThaiBieuCam`: Lịch sử chuyển đổi trạng thái biểu cảm robot.
  - `LichSuLenhCmdVel`: Nhật ký lệnh vận tốc `cmd_vel` gửi xuống đế di chuyển.
  - `NhatKySuCoAnToan`: Nhật ký các sự cố va chạm / kích hoạt an toàn E-STOP.

### 4.2. Các bảng MySQL 8 Backend (`infra/sql/schema.sql`)
- `robots`: Quản lý định danh, trạng thái kết nối và cấu hình robot trong đội.
- `turns`: Lưu trữ tập trung các lượt hội thoại từ nhiều robot.
- `knowledge_items`: Kho tri thức trung tâm có chỉ mục `FULLTEXT KEY ft_kb (title, content, keywords) WITH PARSER ngram` hỗ trợ tìm kiếm CJK/đa ngôn ngữ.
- `telemetry`: Dữ liệu đo đạc phần cứng/cảm biến đồng bộ về máy chủ.
- `events`: Nhật ký sự kiện vận hành cấp hệ thống.

---

## 5. Bố Cục Khung Sườn (Wireframe ASCII) & Ghi Chú Cho Từng Trang

### Trang 1: Màn hình Kiosk Công Cộng (`web/kiosk.html`)

```text
+-----------------------------------------------------------------------------+
| [LUMI KIOSK]  Phiên tự xóa sau: 179s  | [VI] [EN] [ZH] [KO] [JA] | [Sun] [X] |
+-----------------------------------------------------------------------------+
| [!] Cảnh báo (khi <= 15s): Phiên sắp tự động đặt lại để bảo vệ riêng tư...  |
+-----------------------------------------------------------------------------+
|                                                                             |
|               <iframe src="/dialogue_1on1.html?kiosk=1&autonomous=1">       |
|                                                                             |
|         (Toàn bộ không gian hiển thị ứng dụng Lumi theo chế độ tự hành)     |
|                                                                             |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - Bộ đếm `Privacy Strip` đọc thời gian chờ từ `GET /api/config/tuning` (mặc định `180s`). Mọi thao tác chạm/chuột/phím trên Kiosk đều reset bộ đếm.
  - Khi còn `15s` cuối, thanh cảnh báo nổi bật xuất hiện để người dùng kịp gia hạn.
  - 5 nút `[VI] [EN] [ZH] [KO] [JA]` đổi nhanh ngôn ngữ giao tiếp; nút `[Sun]` gửi `postMessage` (`LUMI_SET_CONTRAST`) kích hoạt chế độ tương phản cao ngoài trời (`sunlight`); nút `[X]` gửi `LUMI_KIOSK_PRIVACY_RESET` và gọi `POST /api/session/reset`.
  - **Xử lý lỗi:** Nếu `iframe` chưa sẵn sàng hoặc `/api/session/reset` trả lỗi mạng, hiển thị banner khôi phục tại thanh trên cùng mà không làm treo màn hình công cộng.

---

### Trang 2: Khung Shell Chung & Tổng quan (`dialogue_1on1.html` — View `overview`)

```text
+------------------+----------------------------------------------------------+
| [LUMI]           | [=] [FSM: READY] | [Hỏi đáp][Phát âm][Nhập vai][Dịch] |
|                  |                  | [Cmd][API Key][Scene][Lang] [E-STOP]  |
+------------------+------------------+---------------------------------------+
| > Tổng quan      | [Trạng thái (status)] [Signature] [Nghiên cứu (research)]|
|   Giao tiếp      +----------------------------------------------------------+
|   Điều khiển     | +-------------------+ +---------------+ +--------------+ |
|   Cảm biến       | | Sức khỏe hệ thống | | Kết nối ROS 2 | | Ngôn ngữ/TTS | |
|   Hoạt động      | | Online / Lat ms   | | Trạng thái    | | VI/EN/ZH/... | |
|   Thư mục        | +-------------------+ +---------------+ +--------------+ |
|   Bối cảnh       | +------------------------------------------------------+ |
| ---------------- | | Tóm tắt Signature / Truy vấn RAG / Bản tin ngày      | |
| [Cài đặt & Q.trị]| | (`GET /api/signature/state`, `/api/briefing`)        | |
| [Mic] [Nhạc nền] | +------------------------------------------------------+ |
+------------------+----------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - **Shell dùng chung (`Sidebar` 224px + `Topbar` 52px):**
    - `#toggleSidebarBtn` (`[=]`): Thu gọn/mở rộng Sidebar.
    - `#fsmBadge`: Cập nhật liên tục trạng thái máy trạng thái robot qua `GET /api/events/stream`.
    - 4 Mode Tabs (`qa`, `pronounce`, `roleplay`, `translate`): Tự động điều hướng/cập nhật ngữ cảnh cho view `dialogue`.
    - Các nút tiện ích phải: `#openCmdPaletteBtn` (`[Cmd]`), `#composerApiKeyBtn` (`[API Key]`), `#sceneQuickBtn` (`[Scene]`), `#langMenuBtn` (`[Lang]`), `#estopBtn` (`[E-STOP]` đỏ luôn sẵn sàng ở mọi màn hình).
  - **Subtab `status`:** Hiển thị sức khỏe (`/api/healthz`, `/api/system_stats`, `/api/autonomous/status`).
  - **Subtab `signature`:** Hiển thị dữ liệu từ `/api/signature/state`, `/api/routines`, `/api/missions`, `/api/bridge`.
  - **Subtab `research`:** Giao diện tra cứu Hybrid RAG (`/api/rag/query`).
  - **Xử lý lỗi:** Khi mất kết nối server hoặc SSE ngắt, `#fsmBadge` chuyển trạng thái cảnh báo `OFFLINE` và hiển thị thông báo kết nối lại.

---

### Trang 3: Giao tiếp & Ngoại ngữ (`dialogue`)

```text
+-----------------------------------------------------------------------------+
| [Chế độ: Hỏi đáp | Luyện phát âm | Nhập vai | Phiên dịch]   [Ngôn ngữ: VI]  |
+-----------------------------------------------------------------------------+
| +---------------------------------------+ +-------------------------------+ |
| | Luồng hội thoại / Luyện phát âm       | | Bảng ngữ cảnh & Phản hồi      | |
| |                                       | | - Điểm phát âm / Âm vị sai    | |
| | [User]: Xin chào, kiểm tra phát âm... | | - Gợi ý bài tập (/pedagogy)   | |
| | [Lumi]: Kết quả & giải thích đa ngữ   | | - Ngữ cảnh RAG trích dẫn      | |
| |         (có nút Nghe lại TTS / Dịch)  | | - Lịch sử gần đây             | |
| +---------------------------------------+ +-------------------------------+ |
| [Đính kèm Ảnh/Camera] [Thu âm Micro] [Nhập tin nhắn...]          [Gửi ->]  |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - **Đầu vào:** Text prompt (`POST /api/chat/stream`), âm thanh micro (`POST /api/stt`), hoặc ảnh (`POST /api/vision/chat`).
  - **Đầu ra:** Luồng văn bản SSE, âm thanh phát qua `GET/POST /api/tts` (hoặc WAV dự phòng `GET /api/audio_fixed/<file>`), bảng phân tích phát âm (`POST /api/pronunciation/evaluate`, `GET /api/pronunciation/analytics`), bài tập sửa lỗi (`GET /api/pedagogy/drills`).
  - **Xử lý lỗi:** Nếu micro bị từ chối quyền hoặc STT rỗng, hiện banner yêu cầu kiểm tra micro và cho phép chuyển sang nhập phím; nếu AI Provider lỗi/hết quota, thông báo rõ mã lỗi và gợi ý mở `#composerApiKeyBtn` hoặc Tab `providers`.

---

### Trang 4: Điều khiển Robot (`robotics`)

```text
+-----------------------------------------------------------------------------+
| [Vận hành (drive)] [Bản đồ (map)] [Hành vi (behavior)] [Phần cứng (hardware)]|
+-----------------------------------------------------------------------------+
| +-------------------------------+ +---------------------------------------+ |
| | Cụm Lái Tay / Joystick        | | Bản đồ A* & Nav2 / Mô phỏng 3D        | |
| |         [ Tiến ]              | |  +---------------------------------+  | |
| | [Trái]  [ Dừng ]  [Phải]      | |  | Canvas Bản đồ / Điểm đến Tour   |  | |
| |         [ Lùi  ]              | |  | (`GET /api/planner/map`)        |  | |
| | Tốc độ | Biểu cảm | Cử chỉ    | |  +---------------------------------+  | |
| +-------------------------------+ | [Chọn điểm] [Đi tới Nav2] [Hủy Goal]  | |
| [Arbiter] [E-STOP] [Mở khóa]      +---------------------------------------+ |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - `drive`: Lái manual (`POST /api/robot/move`, `POST /api/ros2/hardware/cmd_vel`), kiểm soát quyền ưu tiên (`GET/POST /api/robot/arbiter`), khóa/mở E-STOP (`/api/robot/estop`, `/api/robot/estop/unlock`).
  - `map`: Hiển thị bản đồ (`GET /api/planner/map`), tìm đường A* (`POST /api/planner/astar`), gửi/hủy mục tiêu Nav2 (`/api/robot/nav_goal`, `/api/robot/nav_cancel`, `/api/robot/nav_tour`, `GET /api/robot/nav_status`).
  - `behavior`: Chọn cử chỉ (`GET /api/robot/gestures`, `POST /api/robot/choreography`), biểu cảm (`/api/robot/expression_profiles`, `POST /api/robot/expression`), theo dõi khuôn mặt (`GET/POST /api/robot/face_tracker`).
  - `hardware`: Kết nối phần cứng ROS 2 (`/api/ros2/hardware/*`), Servo, mô phỏng động học (`POST /api/kinematics/simulate`), và khởi chạy thế giới mô phỏng 3D Gazebo (`/api/robot/sim3d/*`).
  - **Xử lý lỗi:** Mọi lệnh di chuyển khi E-STOP đang kích hoạt phải bị chặn ngay lập tức kèm thông báo đỏ; nếu ROS 2 hoặc Gazebo chưa kết nối, hiển thị trạng thái ngắt kết nối tại subtab `hardware` thay vì im lặng.

---

### Trang 5: Cảm biến & Hệ thống (`sensors`)

```text
+-----------------------------------------------------------------------------+
| [LiDAR (lidar)] [Camera & Audio (av)] [Hệ thống (system)] [Kho DL (datastore)]|
+-----------------------------------------------------------------------------+
| +------------------------------------+ +----------------------------------+ |
| | Radar LiDAR 360 / Snapshot         | | Luồng Camera / Thông số          | |
| | (`GET /api/sensors/snapshot`)      | | (`GET /api/camera/stream`)       | |
| +------------------------------------+ +----------------------------------+ |
| +-------------------------------------------------------------------------+ |
| | Kho tài liệu RAG & Dữ liệu hệ thống                                     | |
| | [Nạp tài liệu (/api/rag/ingest)] [Lập chỉ mục lại] [Xóa tài liệu]       | |
| +-------------------------------------------------------------------------+ |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - `lidar`: Vẽ quét LiDAR và mức độ an toàn theo vùng (`GET /api/sensors/snapshot`, `POST /api/sensors/arbiter`).
  - `av`: Xem luồng video (`GET /api/camera/stream`), chụp ảnh tĩnh (`GET /api/camera/snapshot`), cấu hình profile âm thanh (`GET/POST /api/audio/profile`).
  - `system`: Biểu đồ CPU, RAM, disk và metrics (`GET /api/system_stats`, `GET /api/metrics`, `GET /api/system/capabilities`).
  - `datastore`: Thống kê vector/chunk (`GET /api/rag/stats`), nạp tài liệu (`POST /api/rag/ingest`), tái lập chỉ mục (`POST /api/rag/reindex`), xóa tài liệu (`DELETE /api/rag/documents`), xuất KB (`GET /api/data/export_kb`).
  - **Xử lý lỗi:** Khi camera bận hoặc không có thiết bị phần cứng, fallback hiển thị thông báo rõ ràng và giữ nguyên các chỉ số khả dụng khác.

---

### Trang 6: Hoạt động & Nhật ký (`activity`)

```text
+-----------------------------------------------------------------------------+
| [Sự kiện trực tiếp (events)]           [Phiên & Hộp đen (sessions)]         |
+-----------------------------------------------------------------------------+
| Bộ lọc: [Tất cả | An toàn | Hội thoại | ROS2]    [Kiểm chứng] [Xuất log]   |
+-----------------------------------------------------------------------------+
| Thời gian  | Nguồn   | Loại sự kiện      | Chi tiết                         |
| 08:51:10   | FSM     | MODE_CHANGE       | Chuyển sang chế độ pronounce     |
| 08:50:42   | SAFETY  | ESTOP_UNLOCK      | Mở khóa E-STOP thành công        |
| 08:49:05   | RAG     | INGEST_OK         | Đã nạp 12 chunks mới             |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - `events`: Nhận dòng sự kiện từ `GET /api/activity` và cập nhật live qua `GET /api/events/stream`.
  - `sessions`: Đọc nhật ký hộp đen `lumi_flight_log` qua `GET /api/flight_recorder`, bấm kiểm chứng chữ ký toàn vẹn (`GET /api/flight_recorder/verify`), hoặc tải bản xuất (`GET /api/flight_recorder/export`).
  - **Xử lý lỗi:** Nếu xác minh hộp đen (`verify`) phát hiện sai lệch hash/chuỗi, hiển thị cảnh báo đỏ `tamper/integrity_error` ngay trên thanh tiêu đề bảng.

---

### Trang 7: Thư mục & Tác vụ (`directory`)

```text
+-----------------------------------------------------------------------------+
| Quản lý cá nhân & Học tập ngoại ngữ                                         |
+-----------------------------------------------------------------------------+
| +----------------------------------+ +------------------------------------+ |
| | Nhắc việc (/api/reminders)       | | Nhiệm vụ (/api/tasks)              | |
| | [+ Thêm nhắc việc]    [Xóa]      | | [+ Thêm nhiệm vụ]  [Hoàn thành]   | |
| +----------------------------------+ +------------------------------------+ |
| +----------------------------------+ +------------------------------------+ |
| | Thẻ Flashcards (/api/flashcards) | | Bộ nhớ & Sự thật (/api/memory)     | |
| | [+ Tạo thẻ] [Ôn tập (/review)]   | | [Lịch sử /api/study/stats]  [Xóa]  | |
| +----------------------------------+ +------------------------------------+ |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - Thao tác CRUD đầy đủ với các API `/api/reminders`, `/api/tasks`, `/api/tasks/complete`, `/api/flashcards`, `/api/flashcards/review`, `/api/memory`, `/api/learned_facts`, kèm thống kê `/api/study/stats`.
  - Dữ liệu lưu bền vững vào `Reminders`, `SmartTasks`, `PersonalFlashcards`, `UserMemory`, `lumi_learned_facts`, `StudyActivityLog`.
  - **Xử lý lỗi:** Kiểm tra tiêu đề/nội dung rỗng trước khi gửi `POST`; nếu lỗi lưu SQLite trả HTTP 4xx/5xx thì giữ nguyên form người dùng đang nhập để không mất dữ liệu.

---

### Trang 8: Bối cảnh & Không gian (`scenes`)

```text
+-----------------------------------------------------------------------------+
| [Thư viện bối cảnh (gallery)]             [Tùy chỉnh không gian (settings)] |
+-----------------------------------------------------------------------------+
| +------------------+  +------------------+  +------------------+            |
| | Daylight Slate   |  | Obsidian Core    |  | Aurora Borealis  |            |
| | (Sáng mặc định)  |  | (Tối chuyên gia) |  | (Tối cực quang)  |            |
| | [Áp dụng]        |  | [Áp dụng]        |  | [Áp dụng]        |            |
| +------------------+  +------------------+  +------------------+            |
| Cài đặt bổ sung: Chế độ tương phản ngoài trời (Sunlight) | Âm thanh môi trường|
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - Đọc cấu hình bối cảnh từ `GET /api/config/scene` (nguồn từ `config/lumi_scene.json`) và lưu lựa chọn qua `POST /api/config/scene`.
  - Áp dụng đồng bộ `data-theme`, `data-scene`, `data-contrast` trên `<html>` ngay lập tức.
  - **Xử lý lỗi:** Nếu lưu server thất bại, giữ theme preview trên client kèm toast cảnh báo chưa lưu được vào cấu hình.

---

### Trang 9: Cài đặt & Quản trị (`#adminModalBackdrop`)

```text
+-----------------------------------------------------------------------------+
| Quản trị Hệ thống Lumi                   [Auth Gate: Nhập Token]      [Đóng] |
+-----------------------------------------------------------------------------+
| [Tinh chỉnh (tuning)] [Âm thanh (audio)] [Providers] [Huấn luyện (training)]|
| [Cấu hình (configs)]  [Chẩn đoán & Sao lưu (diagnostics)]                   |
+-----------------------------------------------------------------------------+
|  Nội dung theo Tab đang chọn:                                               |
|  - tuning: Sửa tham số nóng (Kiosk timeout, ngưỡng...) -> POST /config/tuning|
|  - audio: Chọn giọng 5 ngôn ngữ, test preview -> POST /voices/preview       |
|  - providers: Nhập/Test API Key AI Providers -> POST /admin/providers/test  |
|  - training: Duyệt AutoReviewQueue, chạy Run, xuất JSONL                    |
|  - configs: Xem/sửa cấu hình chung -> GET/POST /api/config                  |
|  - diagnostics: Chạy Self-test, tải Bundle, Backup, Xoay vòng Token         |
+-----------------------------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - Khu vực quản trị sử dụng 1 middleware kiểm tra duy nhất `ADMIN_TOKEN` đọc từ `.env` (chế độ **Môi trường demo nội bộ**; không public internet khi chưa bật lại vault/HTTPS/xác thực đầy đủ).
  - Lưu tham số `tuning` ghi vào `data/runtime/runtime_tuning.json` (không ghi đè cấu hình gốc git-tracked `config/runtime_tuning.json`).
  - API Key / Secret đọc trực tiếp từ `.env` và hiển thị dạng masked (`sk-****1234`); nút kiểm tra dùng `POST /api/admin/providers/test`.
  - **Xử lý lỗi:** Token sai trả `401/403` -> nhắc nhập `ADMIN_TOKEN` tại ô `#adminTokenInput`; self-test lỗi hiển thị chi tiết module thất bại từ `POST /api/diagnostics/self_test`.

---

### Trang 10: Bảng lệnh nhanh (`#cmdPaletteBackdrop`)

```text
+-------------------------------------------------------+
| > Gõ lệnh hoặc tên màn hình, chế độ, hành động... [Esc]|
+-------------------------------------------------------+
| - Chuyển sang Luyện phát âm (pronounce)               |
| - Kích hoạt Dừng khẩn cấp (E-STOP)                    |
| - Mở Cài đặt & Quản trị                               |
| - Đổi chủ đề: Daylight / Obsidian / Aurora / Sunlight |
+-------------------------------------------------------+
```

- **Ghi chú chức năng & dữ liệu:**
  - Cho phép điều hướng tức thì tới bất kỳ View, Subtab, Mode giao tiếp, Scene hoặc hành động robot nào mà không cần duyệt menu nhiều cấp.
  - **Xử lý lỗi:** Nếu không khớp lệnh nào, hiển thị trạng thái rỗng rõ ràng và gợi ý các từ khóa hợp lệ.

---

## 6. Quy Tắc Thiết Kế & Giao Diện Chung (Design System)

Định nghĩa chuẩn tại `web/assets/css/lumi-design-system.css`, hoạt động **100% offline / zero-CDN**.

### 6.1. Bảng màu chuẩn theo Chủ đề (Hex Tokens)

| Token CSS | Google Pure Light (`:root` mặc định) | Gemini Tonal Dark (`[data-theme="dark"]`) | Aurora Borealis (`[data-scene="aurora-borealis"]`) | Sunlight High-Contrast (`[data-contrast="sunlight"]`) |
| :--- | :--- | :--- | :--- | :--- |
| `--bg-canvas` | `#FFFFFF` | `#131314` | `#060F16` | `#FFFFFF` |
| `--bg-sidebar` | `#F8F9FA` | `#18191B` | `#09151E` | `#F8FAFC` |
| `--bg-surface` | `#F0F4F9` | `#1E1F20` | `#0D1C27` | `#FFFFFF` |
| `--bg-subtle` | `#E9EEF6` | `#232527` | `#142735` | `#EDF2F7` |
| `--bg-hover` | `#DFE5F0` | `#2D3033` | `#1C3547` | `#DCE4EE` |
| `--border-hairline` | `#E3E7ED` | `#2E3134` | `#1E3B4F` | `#111317` |
| `--border-strong` | `#C4C7C5` | `#444746` | `#376482` | `#000000` |
| `--text-primary` | `#1F1F1F` | `#E3E3E3` | `#EFFAF8` | `#000000` |
| `--text-secondary` | `#303336` | `#C4C7C5` | `#CBE5E4` | `#0F172A` |
| `--text-muted` | `#3C4043` | `#B8BDC2` | `#A9CCD0` | `#1E293B` |
| `--accent-primary` | `#0842A0` | `#A8C7FA` | (kế thừa accent tối) | `#000000` |
| `--accent-hover` | `#0B57D0` | `#D3E3FD` | — | `#1E293B` |
| `--on-accent` | `#FFFFFF` | `#041E49` | — | `#FFFFFF` |
| `--status-safe` | `#0D522C` | `#6DD58C` | — | `#0A4728` |
| `--status-warn` | `#6E3600` | `#F6C967` | — | `#6B3100` |
| `--status-danger` | `#8C1D18` | `#F2B8B5` | — | `#851212` |
| `--estop-bg` | `#8C1D18` | `#8C1D18` | — | `#851212` |
| `--estop-fg` | `#FFFFFF` | `#FFFFFF` | — | `#FFFFFF` |

### 6.2. Kiểu chữ & Kích thước Bố cục
- **Font hiển thị & nội dung (`--font-sans`, `--font-display`):** `"Inter", "IBM Plex Sans", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` (`400–500`, `tabular-nums`, nhúng sẵn offline trong `web/assets/fonts/`).
- **Font kỹ thuật / mã / số liệu (`--font-mono`):** `"IBM Plex Mono", ui-monospace, SFMono-Regular, Consolas, monospace`.
- **Kích thước khung cố định & Composer 2 trạng thái:**
  - Chiều rộng Sidebar: `--sidebar-w: 242px`
  - Chiều cao Topbar: `--topbar-h: 56px`
  - Chiều cao Bottom Composer: `--composer-compact-h: 54px` (ngoài màn Hội thoại) / `--composer-expanded-h: 136px` (màn Hội thoại & Kiosk)

### 6.3. Quy tắc Hiển thị Trạng thái, Thông báo & Thành phần Dùng chung
1. **Không trùng lặp chức năng (Single Source of Truth):** Mỗi chức năng chỉ đặt đúng 1 nơi trong cây View/Subtab/Modal; các lối tắt trên Topbar (`#openCmdPaletteBtn`, `#composerApiKeyBtn`, `#sceneQuickBtn`, `#langMenuBtn`, `#estopBtn`) chỉ điều hướng hoặc mở thẳng tab tương ứng thay vì tạo thêm màn hình bản sao.
2. **An toàn luôn ưu tiên cao nhất:** Nút `#estopBtn` giữ màu nền `--estop-bg` và chữ `--estop-fg` ở mọi chủ đề, luôn neo cố định trên Topbar để bấm được trong 1 thao tác.
3. **Thông báo lỗi / thành công nhất quán:**
   - Trạng thái đạt chuẩn dùng `--status-safe`, cảnh báo dùng `--status-warn`, lỗi nghiêm trọng hoặc mất an toàn dùng `--status-danger`.
   - Mọi lỗi API / mạng / thiết bị đều phải hiện thông báo nguyên nhân rõ ràng và giữ nguyên dữ liệu form người dùng vừa nhập.
4. **Đa ngôn ngữ 5 thứ tiếng đồng bộ:** Tất cả màn hình dùng chung cấu hình giọng nói từ `config/audio_params.json` và earcon từ `robot/audio_fixed/`.
