# Kiến Trúc Hệ Thống Thực Tế — `ARCHITECTURE.md`

> Tài liệu mô tả kiến trúc thực tế của hệ thống **Robot LUMI OS v10.0** (`robot-lumi-ui`), đồng bộ trực tiếp với `docs/audit/DEPENDENCY_MAP.md`, `docs/audit/FEATURE_INVENTORY.md` và các giai đoạn triển khai có kiểm soát của Prompt B.

---

## 1. Cấu Trúc 4 Phân Hệ Cốt Lõi

```mermaid
flowchart TD
    Kiosk["Web & Public Kiosk (web/kiosk.html + web/dialogue_1on1.html)"] -->|"HTTP REST & SSE (127.0.0.1:8085)"| Edge["Local Edge Runtime & AI Server (lumi_os/)"]
    Edge -->|"SQLite WAL (20 bảng)"| LocalDB["data/robot_local_store.db + data/kb_seed.csv"]
    Edge -->|"sys.path + WebSocket/CLI Bridge"| Sim["ROS 2 & Gazebo Fortress (robot/ + simulation/tb3_avoid)"]
    Edge -->|"OutboxSyncWorker HTTP POST /api/v1/sync"| Infra["Fleet Admin & Broker (infra/: Laravel 11 + MySQL 8 + Mosquitto)"]
    Sim -->|"MQTT (:1883 LAN trường)"| Infra
```

1. **Giao diện Web & Kiosk Công cộng (`web/`):**
   - `web/kiosk.html` bọc chế độ Kiosk tự phục vụ (đếm ngược quyền riêng tư `180s`, cảnh báo `<= 15s`, xóa phiên qua `POST /api/session/reset`, tương phản cao `sunlight`, chế độ chữ lớn `lumi-a11y.js` và gọi nhân viên `lumi-handoff.js`).
   - `web/dialogue_1on1.html` cung cấp 6 không gian làm việc (`overview`, `dialogue`, `robotics`, `sensors`, `activity`, `scenes` — đã gỡ view tĩnh `directory` tại `UI-1`, giữ nguyên kho tri thức RAG), thanh Bottom Composer 2 trạng thái (`compact`/`expanded`), cửa sổ Quản trị 6 tab cho LAN nội bộ (`UI-2`) và nút `#estopBtn` cố định trên Topbar.
   - Tài nguyên tải offline 100% zero-CDN: `12` tệp JS (`web/assets/js/*.js`, gồm thêm `lumi-a11y.js` và `lumi-handoff.js`), `1` tệp CSS (`lumi-design-system.css`), `55` tệp font, `1` tệp SVG.
2. **Local Edge Runtime & AI Server (`lumi_os/`):**
   - `lumi_os/server/app.py`: Máy chủ HTTP/SSE đa luồng (`141` route sau `D-1`, `D-2`, `F-1`, `F-4`, `F-5`: `136` route `/api/*` + `5` route tài nguyên tĩnh/SEO).
   - `lumi_os/ai/`: Hội thoại đa ngôn ngữ (`vi`, `en`, `zh`, `ko`, `ja`), Hybrid RAG (`hybrid_rag.py`), Luyện phát âm (`pronunciation_lab.py`, `pedagogy.py`), Dịch thuật & Study Coach (`translator_and_coach.py`), Signature Engines (`signature_engines.py`), Tìm kiếm mạng nhúng (`LiveWebSearchTool` trong `tools.py`), Quy hoạch đường đi A* & Digital Twin (`path_planner.py`, `kinematics_twin.py`).
   - `lumi_os/runtime/`: Giám sát tự hành (`supervisor.py`), mở rộng Kiosk/Offline/Feedback/Handoff (`kiosk_extensions.py` với 2 bảng SQLite mới `SessionFeedback` và `HandoffTickets`), học tri thức & hàng đợi duyệt (`training.py`), quản lý `.env` provider (`provider_vault.py`), bảo mật (`security.py`), đồng bộ Outbox (`outbox.py`), hộp đen chuỗi băm SHA-256 (`flight_recorder.py`), phát nhạc (`media.py`).
3. **Robot ROS 2 & Mô phỏng 3D (`robot/` & `simulation/`):**
   - `robot/src/lumi_core/`: Gói ROS 2 Humble điều khiển phần cứng Raspberry Pi (`hardware_hal_node.py`, cầu nối MQTT/KB).
   - `simulation/`: Chứa gói ROS 2 `tb3_avoid` (`simulation/package.xml` giữ `<name>tb3_avoid</name>`), mô hình URDF TurtleBot3 Waffle, thế giới SDF Gazebo Fortress và `6` bảng SQLite đo đạc thực nghiệm. `lumi_os/paths.py:ensure_repo_sys_path()` nạp động đường dẫn `simulation/` vào `sys.path`.
4. **Hạ tầng Quản trị Đội Robot (`infra/`):**
   - Đáp ứng yêu cầu **FR-07** của đồ án: Docker Compose gồm Mosquitto MQTT, MySQL 8 (`5` bảng tại `infra/sql/schema.sql`), Laravel 11 Admin (`20` endpoint HTTP tại `infra/laravel-admin/routes/api.php`) và Nginx.

---

## 2. Lịch Sử Thay Đổi Kiến Trúc Có Kiểm Soát

- **`phase-D-1` (`2026-12-15`):** Gỡ bỏ hoàn toàn tham chiếu cổng dịch vụ ngoài `:3000` (`SciraResearchGateway`, `GET /api/scira/status`, `POST /api/scira/search`, probe `:3000` trong `AutonomousSelfDiagnostics`), chuẩn hóa công cụ tra cứu nhúng về `LiveWebSearchTool`. Tổng số route HTTP trong `lumi_os/server/app.py` giảm từ `140` (`135` `/api/*`) xuống **`138`** (**`133`** `/api/*`).
