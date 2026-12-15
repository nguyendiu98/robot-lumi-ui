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
