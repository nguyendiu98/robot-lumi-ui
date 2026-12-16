# Changelog

## [UI-3..UI-7 & Prompt B Complete] - 2026-12-17
- **Tối ưu giao diện thoáng chuẩn Google/Gemini & Đồ họa trực quan (`867fdda`, `2024a1f`, `c2420ee`, `6c21fa0`, `0f432a4`, `deaa46e`):**
  - Áp dụng hệ màu Google Pure Tonal Light (`#FFFFFF` / `#F0F4F9`) & Gemini Dark (`#131314` / `#1E1F20`) đạt chuẩn tương phản WCAG 2.2 AAA (`>= 8.13:1`), chấm điểm **`100/100 STUDIO_PRO`** trên `anti_slop_ui_design_critic` và `google_minimal_ui_audit.py`.
  - Gỡ cờ `--use-fake-ui-for-media-stream` trong `main.py` để tắt thanh cảnh báo không hỗ trợ trên Chrome/Edge khi chạy `start.bat`.
  - Chuẩn hóa Sidebar viên thuốc `0` icon trang trí (`Cảm biến & DL` không bị cắt chữ, khối `<details>` thu gọn cuối Sidebar), hợp nhất cụm trạng thái Topbar và thanh Bottom Composer 2 chế độ (`compact` `54px` / `expanded`).
  - Khôi phục đồ họa trực quan thời gian thực trên màn Tổng quan (Sparklines CPU/RAM/Độ trễ AI + Radar cực LiDAR 360° + Vòng 12-LED + KPI micro-meters) và dao động ký giọng nói 9 dải CSS3 trên màn Hội thoại; chia 2 nhóm thẻ Signature, chuẩn hóa trạng thái nút `Đang sử dụng` trên thẻ Phong cảnh đang kích hoạt và chia 3 nhóm cho 16 thông số vận hành trong Modal Quản trị `1120px`.
- **Hoàn tất các mục `DO` trong `TARGET_DECISION.md` theo nguyên tắc 1 commit / 1 thay đổi (`cfef850`, `c12b925`, `c3ad1ec`, `26165d6`, `640f070`, `3482c2d`, `a388b79`, `5c1520f`, `8445610`):**
  - `phase-D-2`: Gỡ Training Runs UI & 2 route `/api/training/run*`, bảo toàn bảng SQLite `TrainingRuns` / `TrainingRunCases`.
  - `phase-C-1`: Khai báo metadata 5 ngôn ngữ tường minh trong `config/audio_params.json`.
  - `phase-S-1` & `phase-S-2`: Khôi phục xác thực Mosquitto MQTT (`allow_anonymous false` + `infra/mosquitto/acl.conf`) và thay thế fallback cứng `"lumi_demo_admin_token"` bằng khóa tạm thời CSPRNG `secrets.token_urlsafe(24)`.
  - `phase-F-1..F-5`: Bổ sung `GET /api/system/offline_status` đồng bộ `#heroTelemetryTag` 5 ngôn ngữ, banner xác nhận E-STOP 5 ngôn ngữ báo nhân viên trực, chế độ chữ lớn `lumi-a11y.js` (`>= 48px`), đánh giá phiên zero-PII `SessionFeedback` (`/api/feedback`) và gọi nhân viên trực `HandoffTickets` (`/api/handoff`, `lumi-handoff.js`).

## [UI-2] - 2026-12-16
- Thực thi quyết định mặc định `TARGET_DECISION.md` Mục `0.2` (`remove(ui): drop ADMIN_TOKEN input gate from admin modal (local LAN demo)`): gỡ cụm `#adminTokenControls` (badge `Chưa xác thực`, ô `Nhập ADMIN_TOKEN (.env)`, nút `Hiện`, nút `Xác thực`) khỏi modal `#adminModalBackdrop`, giữ nguyên nút `Đóng` và toàn bộ 6 tab quản trị; bổ sung cơ chế `_is_trusted_lan_ui_request()` đọc ngầm `ADMIN_TOKEN` phía server cho UI cùng-origin local/LAN (chặn IP public Internet và cross-site CSRF).
- Bảo toàn nguyên vẹn `lumi_os/runtime/flight_recorder.py`, `.env.example`, `lumi_os/runtime/security.py`; cập nhật cảnh báo chế độ demo nội bộ LAN trong `README.md` và `PROJECT_LUMI.md`.

## [UI-1] - 2026-12-16
- Thực thi quyết định mặc định `TARGET_DECISION.md` Mục `0.1` (`remove(ui): drop campus directory sidebar and static view (keep campus KB/RAG)`): gỡ mục sidebar `Danh bạ trường` (`#navDirectoryBtn`), màn hình danh bạ tĩnh `#directoryStage`, mục `v_directory` trong Command Palette, URL `?view=directory` trong `web/sitemap.xml` và nhóm CSS `.lumi-dir-page-*`; cập nhật thẻ gợi ý `01` ở 5 ngôn ngữ (`VI/EN/ZH/KO/JA`) sang hỏi trực tiếp vị trí phòng `A2-102` qua Chat/RAG.
- Bảo toàn nguyên vẹn 100% kho tri thức và điều hướng lõi: `lumi_os/ai/campus_kb.py`, `data/kb_seed.csv`, `/api/rag/*`, `/api/chat/*`, `/api/robot/nav_destinations`, `path_planner.py`, `sim3d_bridge.py` và bộ kiểm thử RAG/campus knowledge.

## [Phase D-1] - 2026-12-15
- Thực thi `TARGET_DECISION.md` Mục `5a` (`remove(phase-D-1): scira port 3000 gateway and /api/scira endpoints`): xóa 2 route `GET /api/scira/status` & `POST /api/scira/search` trong `lumi_os/server/app.py`, bỏ kiểm tra cổng `:3000` trong `lumi_os/ai/language.py`, gỡ `SCIRA_SERVICE_URL` và chuẩn hóa lớp tra cứu nhúng về `LiveWebSearchTool` trong `lumi_os/ai/tools.py`.
- Bổ sung kiểm thử xác nhận HTTP `404` cho `/api/scira/status` và `/api/scira/search` tại `tests/test_v10_new_features_and_hardening.py`; khởi tạo `TECHNICAL_DECISIONS.md` và `ARCHITECTURE.md`.

## [Audit Phase A1–A4] - 2026-12-15
- Thực thi quy trình kiểm toán kiến trúc & chốt quyết định mục tiêu theo `PROMPT A — AUDIT & DECISION` ở chế độ **READ-ONLY 100%** trên mốc chuẩn duy nhất `HEAD = 40e588d` (`chore/cleanup-standardize`), không sửa đổi bất kỳ tệp mã nguồn, cấu hình JSON/YAML, giao diện UI, cơ sở dữ liệu hay bài kiểm thử nào.
- **Phase A1 (`docs/audit/DECISION_AUDIT.md`):** Kiểm toán toàn bộ 24 quyết định cũ (`5 CORRECT, 8 INCORRECT, 1 UNVERIFIED, 10 RISKY`) và 18 đề xuất tính năng P0/P1/P2 bằng tọa độ `file:line` xác minh trực tiếp trên `40e588d`, đối chiếu thực tế giao diện chat (`web/dialogue_1on1.html`, `web/kiosk.html`) và mô hình mạng LAN/Wi-Fi trường (Raspberry Pi ↔ Laptop).
- **Phase A2 (`docs/audit/FEATURE_INVENTORY.md`):** Kiểm đếm thực tế bằng lệnh trên `40e588d`: `140` route HTTP trong `lumi_os/server/app.py` (`135` route `/api/*` gồm `84` có UI gọi, `33` chỉ có test HTTP, `18` không có caller tĩnh tách rõ `1` URL động + `7` `UNKNOWN` động + `10` `DEAD_CODE` tĩnh; cùng `5` route tĩnh/SEO), `26` bảng SQLite duy nhất, `5` bảng MySQL, `20` endpoint Laravel (`24` dòng `Route::`), `10/10` tệp JS được import, và gán trạng thái có bằng chứng cho `30` nhóm tính năng.
- **Phase A3 (`docs/audit/DEPENDENCY_MAP.md` & `docs/audit/TEST_ACCEPTANCE.md`):** Lập đồ thị phụ thuộc 3 lớp (Static + Dynamic + Runtime) cho `simulation/` (`tb3_avoid`), `infra/`, `legacy_standalone/` và toàn bộ tính năng ứng viên; giải thích rõ 5 route ngoài không gian `/api/*`; ghi nhận baseline `271` test thu thập được (`260 passed, 4 skipped, 7 failed, 0 error` — tuyệt đối không tính `skipped` là `passed`).
- **Phase A4 (`docs/audit/TARGET_DECISION.md` & cập nhật `docs/audit/TEST_ACCEPTANCE.md`):** Chốt quyết định `DO` / `DO_NOT` / `DEFER` theo 5 điều kiện nghiêm ngặt của Mục 4.3, thiết lập Danh sách bảo vệ bắt buộc, điều kiện chuyển đổi cho các mục `DEFER`, danh sách `RISK` / `UNKNOWN`, và phạm vi các mục `DO` chờ Chủ dự án ký duyệt trước khi viết Prompt B.
