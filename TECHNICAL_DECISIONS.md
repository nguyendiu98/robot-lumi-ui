# Nhật Ký Quyết Định Kỹ Thuật Đã Thực Thi — `TECHNICAL_DECISIONS.md`

> Tài liệu theo dõi kiểm soát từng quyết định kiến trúc thuộc diện `DO` trong `docs/audit/TARGET_DECISION.md` được triển khai theo quy trình chống batch của **Prompt B** (`1 commit = 1 thay đổi logic duy nhất`).

---

## Tổng Quan Mốc Khởi Điểm

- **Nhánh triển khai:** `chore/cleanup-standardize`
- **Mốc Baseline trước Prompt B (`HEAD` của Prompt A):** `40e588dbfae86bc45d130d4c473f7301bf317d7b`
- **Tài liệu căn cứ phê duyệt:** `docs/audit/TARGET_DECISION.md` (đã được Chủ dự án ký duyệt ngày `2026-12-15`).
- **Mô hình mạng triển khai thực tế (`FACT`):** Robot (Raspberry Pi) và Laptop kết nối qua **mạng LAN/Wi-Fi nội bộ trường** (không phải mạng cô lập vật lý trên 1 máy).

---

## Danh Sách Quyết Định Đã Thực Thi

### 1. `phase-D-1` — Gỡ bỏ cổng Scira `:3000` & `/api/scira/*`, bảo toàn `LiveWebSearchTool`
- **Ngày thực thi:** `2026-12-15`
- **Ánh xạ `TARGET_DECISION.md`:** Mục `5a` (`DO`)
- **Commit Message:** `remove(phase-D-1): scira port 3000 gateway and /api/scira endpoints`
- **Điểm khôi phục trước commit (Parent Hash):** `40e588dbfae86bc45d130d4c473f7301bf317d7b`
- **Lệnh Rollback:** `git revert <commit_hash_D1>` (hoặc `git reset --hard 40e588dbfae86bc45d130d4c473f7301bf317d7b` khi chưa push).
- **Lý do & Bằng chứng (`FACT`):**
  - Dịch vụ Next.js ngoài tại `http://127.0.0.1:3000` (`SCIRA_SERVICE_URL`) không tồn tại trong repo; giao diện `web/` có `0` lời gọi tới `GET /api/scira/status` và `POST /api/scira/search`.
  - Đổi tên và tách độc lập `LiveWebSearchTool` trong `lumi_os/ai/tools.py` giúp loại bỏ hoàn toàn việc dò cổng `:3000` (`lumi_os/ai/language.py`) và 2 route chết trong `lumi_os/server/app.py`, trong khi giữ nguyên 100% chức năng tìm kiếm web đa nguồn nhúng cho `lumi_os/ai/engine.py`.
- **Danh sách tệp mã nguồn & kiểm thử thay đổi (`8` tệp):**
  1. `lumi_os/ai/__init__.py`
  2. `lumi_os/ai/engine.py`
  3. `lumi_os/ai/intent.py`
  4. `lumi_os/ai/language.py`
  5. `lumi_os/ai/tools.py`
  6. `lumi_os/server/app.py`
  7. `tests/test_100_hyper_dimensions.py`
  8. `tests/test_v10_new_features_and_hardening.py` (bổ sung kiểm chứng HTTP `404` cho `GET /api/scira/status` và `POST /api/scira/search`).

### 2. `Commit UI-1` — Gỡ giao diện tĩnh `Danh bạ trường`, bảo toàn 100% `campus_kb` / `kb_seed.csv` / Hybrid RAG / Waypoints
- **Ngày thực thi:** `2026-12-16`
- **Ánh xạ `TARGET_DECISION.md`:** Mục `0.1` (`DO`)
- **Commit Message:** `remove(ui): drop campus directory sidebar and static view (keep campus KB/RAG)`
- **Điểm khôi phục trước commit (Parent Hash):** `cef9a8a48df6c8238b571f110c1679827516b523`
- **Lệnh Rollback:** `git revert <commit_hash_UI1>` (hoặc `git reset --hard cef9a8a48df6c8238b571f110c1679827516b523` khi chưa push).
- **Lý do & Bằng chứng (`FACT`):**
  - Màn hình danh bạ tĩnh `#directoryStage` và mục sidebar `#navDirectoryBtn` làm dày mật độ điều hướng, trùng lặp chức năng tra cứu phòng ban vốn đã được phục vụ trực tiếp qua Hội thoại AI / Hybrid RAG (`/api/chat*`, `/api/rag/*`) và điều hướng 3D tại màn `Điều khiển Robot`.
  - **Bảo toàn tri thức & điều hướng lõi:** Giữ nguyên 100% `lumi_os/ai/campus_kb.py`, `data/kb_seed.csv`, `/api/rag/*`, `/api/chat/*`, `/api/robot/nav_destinations`, `path_planner.py`, `sim3d_bridge.py`, hàm `loadNavDestinations()` (nhận diện phòng ban trong hội thoại và gửi câu hỏi chi tiết trực tiếp qua Chat/RAG) và class `.lumi-dir-card` (đang dùng cho thẻ lịch sử phiên hội thoại).
- **Danh sách tệp thay đổi (`13` tệp):**
  1. `web/dialogue_1on1.html`
  2. `web/sitemap.xml`
  3. `web/assets/css/lumi-design-system.css`
  4. `web/assets/js/lumi-app.js`
  5. `web/assets/js/lumi-sensors-hub.js`
  6. `web/assets/js/lumi-robotics-studio.js`
  7. `web/assets/js/lumi-ui-store.js`
  8. `tests/test_ui_international_standards.py`
  9. `docs/audit/TARGET_DECISION.md`
  10. `docs/audit/FEATURE_INVENTORY.md`
  11. `PROJECT_LUMI.md`
  12. `TECHNICAL_DECISIONS.md`
  13. `CHANGELOG.md`

### 3. `Commit UI-2` — Gỡ cổng nhập `ADMIN_TOKEN` khỏi modal Quản trị cho chế độ demo nội bộ LAN
- **Ngày thực thi:** `2026-12-16`
- **Ánh xạ `TARGET_DECISION.md`:** Mục `0.2` (`DO`)
- **Commit Message:** `remove(ui): drop ADMIN_TOKEN input gate from admin modal (local LAN demo)`
- **Điểm khôi phục trước commit (Parent Hash):** `e0b95bc5ef9b4c9320e9c92e3370ca45df0d6063`
- **Lệnh Rollback:** `git revert <commit_hash_UI2>` (hoặc `git reset --hard e0b95bc5ef9b4c9320e9c92e3370ca45df0d6063` khi chưa push).
- **Lý do & Biện pháp kiểm soát bù trừ (Compensating Controls — `FACT`):**
  - Gỡ cụm `#adminTokenControls` (badge `Chưa xác thực`, ô `Nhập ADMIN_TOKEN (.env)`, nút `Hiện`, nút `Xác thực`, nút `Đăng xuất`) giúp người vận hành demo nội bộ LAN mở thẳng 6 tab quản trị (`Tinh chỉnh vận hành`, `Giọng đọc & Micro`, `Model AI và Khóa kết nối`, `Huấn luyện và Duyệt lỗi`, `Tệp cấu hình`, `Chẩn đoán hệ thống`) mà không phải nhập mã thủ công trên giao diện.
  - **Không mở công khai ra Internet & chống CSRF:** Giữ nguyên `SecurityGuard.verify_admin_token` (`lumi_os/runtime/security.py`), `lumi_os/runtime/flight_recorder.py` và `.env.example` (`ADMIN_TOKEN=`); hàm `_is_trusted_lan_ui_request()` trong `lumi_os/server/app.py` chỉ cho phép đọc ngầm `ADMIN_TOKEN` từ `.env` khi đồng thời thỏa mãn: (1) có header nội bộ `X-Lumi-Local-UI: 1` (không khai báo trong `Access-Control-Allow-Headers` nên bị CORS preflight chặn ở trình duyệt khác nguồn), (2) `Sec-Fetch-Site` cùng-origin và `Origin` khớp `Host`, (3) toàn bộ chuỗi IP client / `X-Forwarded-For` nằm trong dải loopback hoặc LAN riêng RFC1918/ULA (`!addr.is_global`). Các request không có `X-Robot-Token` từ bên ngoài vẫn trả `401`.
- **Danh sách tệp thay đổi (`10` tệp):**
  1. `web/dialogue_1on1.html`
  2. `web/assets/css/lumi-design-system.css`
  3. `web/assets/js/lumi-app.js`
  4. `lumi_os/server/app.py`
  5. `tests/test_ui_international_standards.py`
  6. `README.md`
  7. `PROJECT_LUMI.md`
  8. `docs/audit/FEATURE_INVENTORY.md`
  9. `TECHNICAL_DECISIONS.md`
  10. `CHANGELOG.md`

### 4. `Commit UI-3`..`UI-6` & `deaa46e` — Tái thiết kế giao diện thoáng chuẩn Google/Gemini Tonal + Đồ họa trực quan thời gian thực (`100/100 STUDIO_PRO`)
- **Ngày thực thi:** `2026-12-16` – `2026-12-17`
- **Các Commit độc lập:**
  - `867fdda` (`UI-3`): Bảng màu Google Light (`#FFFFFF` / `#F0F4F9`, AAA `>= 8.25:1`) & Gemini Dark (`#131314` / `#1E1F20`, AAA `>= 8.13:1`), bộ token khoảng thoáng `--space-1..--space-8`, `--composer-compact-h: 54px`, `--sticky-offset` sửa triệt để lỗi cắt tiêu đề sticky.
  - `2024a1f`: Gỡ cờ thử nghiệm `--use-fake-ui-for-media-stream` trong `main.py` để triệt tiêu thanh cảnh báo đen của Chrome/Edge khi chạy `start.bat`.
  - `c2420ee` (`UI-4`): Chuẩn hóa Sidebar dáng viên thuốc Gemini `0` icon trang trí, rút gọn nhãn `Cảm biến & DL` kèm tooltip đầy đủ, gom khối âm thanh/hệ thống cuối Sidebar vào `<details>` với mũi tên CSS3 thuần, hợp nhất cụm trạng thái trên Topbar.
  - `6c21fa0` (`UI-5`): Thanh Bottom Composer 2 trạng thái (`compact` cao `54px` mặc định ngoài màn Hội thoại, `expanded` tự bung trên màn Hội thoại/Kiosk hoặc khi nhấn `Mở hội thoại`, bảo toàn `<= 7` nút cố định trên Kiosk).
  - `0f432a4` (`UI-6`) & `deaa46e`: Khôi phục và nâng cấp đồ họa trực quan khoa học thời gian thực trên màn Tổng quan (3 biểu đồ miền CPU/RAM/Độ trễ AI + Radar cực LiDAR 360° + Vòng 12-LED quang học + thanh micro-meter KPI) và dao động ký giọng nói 9 dải CSS3 trên màn Hội thoại; chia 6 thẻ Signature thành 2 nhóm có tiêu đề (`Tác vụ chính`, `Tự động hóa & Minh bạch`); đồng bộ trạng thái nút `Đang sử dụng` (`disabled`) trên thẻ Phong cảnh đang bật; mở rộng Modal Quản trị `1120px` và chia 16 thông số vận hành thành 3 nhóm rõ ràng; đạt **`100/100 STUDIO_PRO`** trên cả `anti_slop_ui_design_critic` và `google_minimal_ui_audit.py`.

### 5. `phase-D-2` (`cfef850`) — Gỡ Training Runs UI & 2 route HTTP, bảo toàn bảng SQLite
- **Ánh xạ `TARGET_DECISION.md`:** Mục `5e` (`DO`) — Rollback: `git revert cfef850`
- Gỡ `GET /api/training/runs`, `POST /api/training/run` trong `lumi_os/server/app.py` và khối UI `#runTrainingRoundBtn` trong `web/assets/js/lumi-app.js`; giữ nguyên bảng SQLite `TrainingRuns` & `TrainingRunCases` trong `lumi_os/runtime/training.py` cùng toàn bộ `LearnedKnowledge` / `AutoReviewQueue`.

### 6. `phase-C-1` (`c12b925`) — Chuẩn hóa metadata 5 ngôn ngữ trong `config/audio_params.json`
- **Ánh xạ `TARGET_DECISION.md`:** Mục `8` (`DO`) — Rollback: `git revert c12b925`
- Khai báo tường minh `default_language: "vi"`, `supported_languages: ["vi", "en", "zh", "ko", "ja"]`, `optional_cloud_tts_providers: ["vbee", "fpt"]`, giữ nguyên 100% khóa âm thanh hiện hữu.

### 7. `phase-S-1` (`c3ad1ec`) & `phase-S-2` (`26165d6`) — Siết bảo mật mạng LAN/Wi-Fi trường
- **Ánh xạ `TARGET_DECISION.md`:** Mục `4c` & `4b` (`DO`, đã xác nhận mô hình mạng LAN trường bằng văn bản) — Rollback: `git revert 26165d6 c3ad1ec`
- **Compensating Controls (`S-1`):** Đặt `allow_anonymous false`, bật `password_file /etc/mosquitto/passwd` và khôi phục `infra/mosquitto/acl.conf` phân quyền tối thiểu cho `lumi-01`, `laravel`, `kiosk` (không commit tệp `passwd` bí mật, mount qua `MOSQUITTO_PASSWD_FILE`). *(Ghi chú DevSecOps `RISK`: cổng MySQL `3306` trong `infra/docker-compose.yml` thuộc vùng bảo vệ FR-07, khuyến nghị bind `127.0.0.1:3306:3306` khi triển khai máy chủ thật).*
- **Compensating Controls (`S-2`):** Loại bỏ chuỗi fallback đoán được `"lumi_demo_admin_token"` trong `lumi_os/server/app.py`; sinh khóa tạm thời CSPRNG `secrets.token_urlsafe(24)` khi `.env` chưa đặt `ADMIN_TOKEN`, vẫn giữ luồng UI LAN cùng-origin (`UI-2`) và tương thích fixture pytest.

### 8. `phase-F-1`..`phase-F-5` (`640f070`, `3482c2d`, `a388b79`, `5c1520f`, `8445610`) — 5 Tính năng `DO` cô lập 5 ngôn ngữ
- **`F-1` (`640f070` — `P0 #7` Offline Status):** Endpoint read-only `GET /api/system/offline_status` (`lumi_os/runtime/kiosk_extensions.py`) đồng bộ trung thực `#heroTelemetryTag` theo 5 ngôn ngữ (`vi/en/zh/ko/ja`).
- **`F-2` (`3482c2d` — `P1 #12` Safety Escalation Banner):** Chuẩn hóa thông báo xác nhận khóa E-STOP & đã gửi cảnh báo nhân viên trực theo 5 ngôn ngữ trên `#globalEstopBanner` (ẩn nút mở khóa trên Kiosk công cộng).
- **`F-3` (`a388b79` — `P0 #5` Accessibility Mode):** Module UMD độc lập `web/assets/js/lumi-a11y.js` hỗ trợ chữ lớn & vùng chạm `>= 48px` (`#a11yToggleBtn` & `#kioskA11yBtn`), tự động đặt lại khi Kiosk xóa phiên riêng tư.
- **`F-4` (`5c1520f` — `P0 #6` Session Feedback):** Bảng SQLite `SessionFeedback` zero-PII (băm SHA-256 `session_hash`, `UNIQUE(idempotency_key)`, trung bình `Decimal`), `POST/GET /api/feedback` và thanh đánh giá 1 chạm `#sessionFeedbackBar` 5 ngôn ngữ.
- **`F-5` (`8445610` — `P0 #1` Human Handoff):** Bảng SQLite `HandoffTickets` với mã phiếu CSPRNG `HO-XXXXXX`, `POST/GET /api/handoff`, module `web/assets/js/lumi-handoff.js` và hộp thoại `#handoffModalBackdrop` hoạt động offline-first trên cả Desktop và Kiosk.
