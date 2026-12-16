# Bản Đồ Test & Tiêu Chuẩn Chấp Nhận — `TEST_ACCEPTANCE.md` (Phase A3 Baseline)

- **Mốc kiểm toán chuẩn:** **`HEAD = 40e588d`** (`chore/cleanup-standardize`), thực thi kiểm chứng runtime **READ-ONLY** trong sandbox Linux/WSL2 (`/mnt/c/...`).
- **Nguyên tắc bất biến:** **Tuyệt đối không tính test bị `skipped` là `passed`.**
- **Lưu ý `RISK` trên Working Tree:** Working tree hiện có diff chưa commit từ phiên trước trên `tests/test_100_hyper_dimensions.py`, `tests/test_v10_new_features_and_hardening.py` và 6 tệp Python (liên quan Scira); theo ràng buộc READ-ONLY của `PROMPT A`, không thực hiện `git stash`/`git checkout` lên mã nguồn.

---

## 1. Thu Thập & Phân Loại Tổng Thể (`pytest --collect-only -q`)

- **Lệnh đã chạy:** `python3 -m pytest --collect-only -q`
- **Tổng số test thu thập được (`FACT`):** **`271 tests collected`** (từ `31` tệp test theo `pyproject.toml:31`: `tests/` = **`213`**, `robot/src/lumi_core/test/` = **`49`**, `simulation/test/` = **`9`**).
- **Phân loại theo phụ thuộc môi trường theo đúng Mục 3.3 `PROMPT A`:**
  - **Test không phụ thuộc live ROS 2 / Gazebo runtime:** **`270` / `271`** *(toàn bộ `49` test trong `robot/src/lumi_core/test/` và `9` test trong `simulation/test/` dùng pure Python hoặc mock interface, chạy trực tiếp không cần cài ROS 2/Gazebo)*.
  - **Test skip nếu thiếu ROS 2 / Gazebo (`rclpy`):** **`1`**
    1. `tests/test_lumi_core_fixes.py::test_tts_path_traversal_sanitization_and_mqtt_helpers` (`:104`) — Lý do skip: `rclpy not on sys.path in this invocation`.
  - **Test đang skip vì lý do khác:** **`3`** *(cả 3 đều tự kiểm tra sự tồn tại của binary `node` và gọi `pytest.skip` khi sandbox không cài Node.js)*:
    1. `tests/test_ai_algorithm_accuracy.py::test_js_autonomous_vad_and_silence_budget` (`:521`) — Lý do: `Node.js not installed`.
    2. `tests/test_autonomous_runtime.py::test_js_autonomous_fsm_and_ui_store_via_nodejs` (`:223`) — Lý do: `Node.js not installed in environment`.
    3. `tests/test_v10_architecture_and_realtime.py::test_v10_frontend_icons_charts_and_sse_parser_via_nodejs` (`:168`) — Lý do: `Node.js not installed in environment`.

---

## 2. Kết Quả Chạy Thực Tế Baseline (`pytest -q`)

### 2.1. Chạy full suite (bỏ biến proxy sandbox để loopback `127.0.0.1` kết nối trực tiếp)
- **Kết quả đo trực tiếp tại Phase A3 (`FACT`):**
  - **Passed:** **`260`**
  - **Skipped:** **`4`** *(KHÔNG tính vào passed)*
  - **Failed:** **`7`**
  - **Error:** **`0`**
  - *(Kiểm tổng: `260 + 4 + 7 + 0 = 271`)*
- *(Ghi chú đối chứng: nếu giữ biến `http_proxy` mặc định của sandbox thì proxy chặn `37` test HTTP loopback `127.0.0.1`, cho kết quả `224 passed, 4 skipped, 43 failed, 0 error`).*

### 2.2. Danh sách chi tiết `7` test `FAILED` ở lần chạy full suite và nguyên nhân gốc (`FACT`)

#### Nhóm A — `5` test fail cố định do sandbox không cài binary `node` (`which node` = rỗng)
1. `tests/test_100_hyper_dimensions.py::test_dim9_frontend_sse_and_autonomous_js_behavior` — `FileNotFoundError: [Errno 2] No such file or directory: 'node'`.
2. `tests/test_sprint10_to_12_stem_temporal_training_and_ros.py::TestSprint12WebHmiJsHardening::test_sse_parser_and_ui_store_via_node` — `FileNotFoundError: [Errno 2] No such file or directory: 'node'`.
3. `tests/test_sprint7_to_9_roleplay_translator_and_stress.py::TestSprint7RoleplayMediaAndSecurity::test_js_autonomous_5lang_direct_media_barge_in_via_node` — `FileNotFoundError: [Errno 2] No such file or directory: 'node'`.
4. `tests/test_v10_new_features_and_hardening.py::test_js_sse_module_parses_reminder_due_event` (`:439`) — `FileNotFoundError: [Errno 2] No such file or directory: 'node'`.
5. `tests/test_v10_new_features_and_hardening.py::test_anti_repetition_media_replies_and_js_no_filler_on_manual_or_mp3` (`:506`) — nửa đầu ghi SQLite WAL trên `/mnt/c/` gặp lỗi I/O DrvFS và nửa sau gọi subprocess `node` mà không có `pytest.skip` bảo vệ.

#### Nhóm B — `2` test fail do lỗi I/O SQLite WAL trên phân vùng WSL2 DrvFS (`/mnt/c/.../data/robot_local_store.db`)
6. `tests/test_ai_algorithm_accuracy.py::test_http_chat_language_unstick_and_temporal_end_to_end` (`:396-415`) — `HTTP 500: sqlite3.OperationalError: disk I/O error` do test khởi tạo `app_srv.Handler` ghi thẳng vào DB mặc định trên `/mnt/c/` (WSL2 9P/DrvFS hạn chế `mmap` tệp `-shm` của SQLite WAL) thay vì tách `DB_PATH` sang `/tmp` (`tmp_path`).
7. `tests/test_sprint7_to_9_roleplay_translator_and_stress.py::TestSprint9SustainedHttpStress::test_100_concurrent_mixed_http_requests` — chịu tranh chấp I/O tương tự khi bắn 100 request đồng thời trong full suite; **khi chạy kiểm chứng độc lập đạt `PASSED`** (cùng với `test_direct_app_launch_fast_healthz_and_lf_shell_script` đạt `PASSED`).

### 2.3. Số lượng `ERROR` baseline: **`0`**

---

## 3. Bảng Phân Bố Chi Tiết 31 Tệp Kiểm Thử (`271 Tests`)

| Khu vực / Tệp kiểm thử | Số lượng test | Phụ thuộc môi trường ngoài | Ghi chú trạng thái |
|---|---:|---|---|
| `robot/src/lumi_core/test/*.py` (`7` tệp) | `49` | Không (pure Python) | `49/49` passed |
| `simulation/test/test_thesis_modules.py` (`1` tệp) | `9` | Không (mock ROS 2 / SDF / SQLite) | `9/9` passed |
| `tests/test_lumi_core_fixes.py` | `8` | `1` test cần `rclpy` | `7` passed, `1` skipped (`:104`) |
| `tests/test_autonomous_runtime.py` | `17` | `1` test cần `node` (có `skip`) | `16` passed, `1` skipped (`:223`) |
| `tests/test_v10_architecture_and_realtime.py` | `7` | `1` test cần `node` (có `skip`) | `6` passed, `1` skipped (`:168`) |
| `tests/test_ai_algorithm_accuracy.py` | `8` | `1` test cần `node` (có `skip`); `1` test ghi SQLite trên `/mnt/c/` | `6` passed, `1` skipped (`:521`), `1` failed DrvFS WAL (`:396`) |
| `tests/test_100_hyper_dimensions.py` | `11` | `1` test gọi `node` không có `skip` | `10` passed, `1` failed (`node`) |
| `tests/test_sprint10_to_12_stem_temporal_training_and_ros.py` | `27` | `1` test gọi `node` không có `skip` | `26` passed, `1` failed (`node`) |
| `tests/test_sprint7_to_9_roleplay_translator_and_stress.py` | `33` | `1` test gọi `node`; `1` test stress 100 luồng trên `/mnt/c/` | `31` passed, `2` failed (`1` `node`, `1` stress DrvFS — chạy lẻ pass) |
| `tests/test_v10_new_features_and_hardening.py` | `14` | `2` test gọi `node` không có `skip` | `12` passed, `2` failed (`node` / DrvFS) |
| `14` tệp kiểm thử còn lại trong `tests/` | `88` | Chỉ cần tắt `http_proxy` cho `127.0.0.1` | `88/88` passed |
| **Tổng cộng (`31` tệp)** | **`271`** | `1` `rclpy` + `8` `node` (`3` skip, `5` fail) | **`260` passed, `4` skipped, `7` failed, `0` error** |

---

## 4. Tiêu Chuẩn Chấp Nhận Cho Prompt Triển Khai B (Cập Nhật Tại Phase A4)

Mọi commit thuộc phạm vi **`DO`** trong `docs/audit/TARGET_DECISION.md` (Mục 6) chỉ được công nhận hoàn thành khi thỏa mãn đồng thời các tiêu chuẩn có bằng chứng sau:
1. **Không hồi quy Baseline (`0` regression):**
   - Toàn bộ **`260`** bài test đang `PASSED` trong baseline Phase A3 phải tiếp tục `PASSED` (và trên môi trường Linux `/tmp` hoặc máy dev có `node`, toàn bộ `270/271` test không phụ thuộc `rclpy` phải `PASSED`).
   - **Tuyệt đối không tính test `skipped` là `passed`.**
2. **Kiểm thử bắt buộc cho từng mục `DO` mới (100% `PASSED`, cô lập SQLite qua `tmp_path`):**
   - `5a` (Scira): Test xác nhận `/api/scira/status` & `/api/scira/search` trả `404`, trong khi `LiveWebSearchTool.clean_query` & `LiveWebSearchTool.search` tiếp tục `PASSED`.
   - `4b & 4c` (LAN Security): Test xác nhận `mosquitto.conf` đặt `allow_anonymous false`, có `password_file` + `acl_file` (`infra/mosquitto/acl.conf` tồn tại), và `app.py` không dùng cứng chuỗi `"lumi_demo_admin_token"` khi không cấu hình dev/test.
   - `5e` (Training Runs UI): Test xác nhận `/api/training/runs` & `/api/training/run` đã gỡ khỏi HTTP/UI nhưng bảng `TrainingRuns` cùng `/api/training/review_queue` & `/api/training/knowledge` hoạt động nguyên vẹn.
   - `8` (`audio_params.json`): Test xác nhận đủ 5 ngôn ngữ `["vi", "en", "zh", "ko", "ja"]`, `default_language == "vi"`, và validator `/api/config?file=audio_params.json` chặn cấu hình thiếu ngôn ngữ.
   - `P0 #1, #5, #6, #7` & `P1 #12`: Mỗi tính năng có unit/HTTP integration test riêng (dùng `tmp_path` cho SQLite `HandoffTickets` & `SessionFeedback`), xác nhận hoạt động 100% offline, không lưu PII và hỗ trợ 5 ngôn ngữ.
3. **Bảo toàn Danh sách bảo vệ (`TARGET_DECISION.md` Mục 2):** `git diff` xác nhận không xóa/làm hỏng `provider_vault.py`, luồng nhạc MP3 (`#mp3PlayerBar`, `/api/media/*`, `yt-dlp`), `lumi-galaxy-webgl.js`, `data/test_sets/audio_80cau/` (`80` file `.wav`), Vbee/FPT, `infra/laravel-admin/` (FR-07), `signature_engines.py`, `training.py`, và không chạm lõi `hybrid_rag.py` / `security.py` cho `P0 #2/#3/#4`.
4. **Kiểm tra QA tự động sẵn có của repo:** `scripts/kiem_tra_toan_dien.py` và `lumi_os/runtime/auto_qa.py` chạy không phát sinh lỗi hồi quy.

---

## 5. Nhật Ký Kết Quả Kiểm Thử Theo Từng Giai Đoạn Triển Khai (Prompt B)

### 5.1. Giai đoạn `phase-D-1` (`remove(phase-D-1): scira port 3000 gateway and /api/scira endpoints`)
- **Ngày chạy:** `2026-12-15`
- **`pytest -q` (tắt proxy loopback, chạy tuần tự):** **`260 passed, 4 skipped, 7 failed, 0 error`** *(So với baseline Phase A3: `pass +0`, `fail +0`, `error +0`; không tính `4 skipped` là `passed`; `5` fail do thiếu binary `node` trong sandbox, `2` fail do I/O SQLite WAL trên phân vùng WSL2 DrvFS `/mnt/c/`)*.
- **Kiểm chứng trực tiếp mục `5a`:**
  - `test_http_hostile_payloads_never_crash_or_emit_nan` (`tests/test_v10_new_features_and_hardening.py:135-138`): `GET /api/scira/status` → `404`, `POST /api/scira/search` → `404` (`PASSED`).
  - `test_dim5_llm_circuit_breaker_cot_punct_rag` (`tests/test_100_hyper_dimensions.py:320`): `LiveWebSearchTool.clean_query(...)` → `PASSED`.
- **`python3 scripts/auto_backend_qa.py` (chạy tuần tự):** **`PASS`** (`ALL SUITES PASSED | Suites: 35/35 | Checks: 239/239`).

### 5.2. Giai đoạn `UI-1..UI-7` & Toàn bộ mục `DO` của Prompt B (`D-2`, `C-1`, `S-1`, `S-2`, `F-1..F-5`, `Phase V`)
- **Ngày chạy nghiệm thu cuối:** `2026-12-17`
- **Tổng số test thu thập (`32` tệp test, gồm thêm `tests/test_prompt_b_target_decisions.py` với `8` bài test `tmp_path` mới):** **`283 tests collected`**
- **Kết quả chạy full suite `pytest -q` (`env -u PYTHONPATH -u http_proxy ... PATH="/usr/bin:$PATH" python3 -m pytest -q`):**
  - **Passed:** **`281`** *(so với baseline Phase A3 `260`: **`+21 passed`**, `0` hồi quy)*
  - **Skipped:** **`1`** *(KHÔNG tính vào passed — `tests/test_lumi_core_fixes.py::test_tts_path_traversal_sanitization_and_mqtt_helpers`: thiếu `rclpy` ROS 2 runtime trong môi trường Python tiêu chuẩn)*
  - **Failed:** **`1`** *(so với baseline Phase A3 `7`: **`-6 failed`**; bài duy nhất còn lại là lỗi môi trường có sẵn tại `tests/test_ai_algorithm_accuracy.py:513` do hàm cứng chọn `/mnt/c/Program Files/nodejs/node.exe` của Windows trước `/usr/bin/node` rồi truyền đường dẫn POSIX `/mnt/c/...`)*
  - **Error:** **`0`**
- **`python3 scripts/auto_backend_qa.py`:** **`PASS`** (`ALL SUITES PASSED | Suites: 35/35 | Checks: 239/239 | Time: 2156.1 ms`).
- **Kiểm định hộp đen UI/UX & AppSec/SQL:**
  - `pro-design-studio` (`anti_slop_ui_design_critic`, `allow_icons=false`): `web/dialogue_1on1.html` = **`100/100 (STUDIO_PRO)`**, `web/kiosk.html` = **`100/100 (STUDIO_PRO)`** (`0` lỗi, `0` icon trang trí).
  - `google_minimal_ui_audit.py`: `web/dialogue_1on1.html` = **`100/100`** (`violation_count: 0`), `web/kiosk.html` = **`100/100`** (`violation_count: 0`).
  - `fable-security-redteam` (`security_scan.py`) & `fable-sql-data-architect` (`sql_linter.py`) trên `lumi_os/runtime/kiosk_extensions.py`: **`0` findings, `0` critical issues**.
