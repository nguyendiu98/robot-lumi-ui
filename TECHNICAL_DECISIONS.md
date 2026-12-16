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
