# HỆ THỐNG DANH MỤC TÀI LIỆU CHÍNH THỨC — DỰ ÁN ROBOT ROS 2 HUMBLE & AI
## Khoa Công nghệ Thông tin – Trường Cao đẳng Công nghệ Bách khoa Hà Nội
### Phiên bản: Chuẩn hóa Học thuật, Phản biện & Chuẩn SEO Quốc tế (Tháng 10/2026)

---

## 📌 NGUYÊN TẮC TỔ CHỨC VÀ TIÊU CHUẨN ÁP DỤNG

Toàn bộ hệ thống tài liệu được chuẩn hóa theo các tiêu chuẩn quốc tế:
1. **Open Robotics REP-2000:** Chuẩn nền tảng mục tiêu Tier-1 (Ubuntu 22.04 LTS Jammy & ROS 2 Humble Hawksbill LTS).
2. **ISO/IEC/IEEE 26514:2022:** Tiêu chuẩn cấu trúc tài liệu phần mềm chuyên nghiệp cho người dùng và kỹ sư.
3. **Google Search Central Helpful Content (E-E-A-T):** Tối ưu hóa nội dung hữu ích, minh bạch dữ liệu thực nghiệm và triệt tiêu nhồi nhét từ khóa.

---

## 📂 PHÂN LOẠI CHI TIẾT BỘ TÀI LIỆU DỰ ÁN

### 1. Nhóm Báo cáo Đồ án & Hồ sơ Nghiệm thu Chính thức
| Tên tệp tài liệu | Định dạng | Mô tả nội dung & Mục đích sử dụng |
| :--- | :---: | :--- |
| **`Bao_Cao_Do_An_Robot_ROS2_Humble_Python.docx`** | Word (`.docx`) | **Báo cáo đồ án tốt nghiệp chính thức** nộp Hội đồng chấm thi: Đầy đủ 6 chương, bìa, lời nói đầu, mục lục, danh mục hình ảnh/bảng biểu, sơ đồ ERC, bảng BOM, phân tích WBS và 10 tệp mã nguồn Phụ lục A. |
| **`docs/HUONG_DAN_LENH_ROS2_WSL2_RVIZ2_CHUAN_SEO.md`** | Markdown (`.md`) | **Cẩm nang toàn diện các lệnh ROS 2 Humble trên WSL2 (kèm RViz2)**: Tích hợp đầy đủ phân tích phản biện nội dung gốc, kiến trúc WSLg vs. X11 Server VcXsrv, và Master Cheat Sheet 25 lệnh cốt lõi. |
| **`Tai_Lieu_Phan_Bien_Va_Huong_Dan_Lenh_ROS2_Humble_WSL2_RViz2_Chuan_Quoc_Te.docx`** | Word (`.docx`) | Bản Word in ấn đóng quyển của tài liệu phản biện và cẩm nang lệnh ROS 2 chuẩn quốc tế ISO 26514 / REP-2000. |
| **`docs/BIEN_BAN_NGHIEM_THU_MAU.md`** | Markdown (`.md`) | Mẫu biên bản nghiệm thu kỹ thuật theo 8 tiêu chí chuẩn mực của Hội đồng chấm đồ án. |
| **`NHAT_KY.md`** | Markdown (`.md`) | Nhật ký thực chứng chi tiết từng mốc thời gian, kết quả lệnh chạy thật và chữ ký xác nhận của PM/Dev. |

---

### 2. Nhóm Hướng dẫn Vận hành & Kịch bản Thuyết trình
| Tên tệp tài liệu | Định dạng | Mô tả nội dung |
| :--- | :---: | :--- |
| **`README.md`** | Markdown (`.md`) | **Trang tài liệu tổng quan chính** của repository GitHub: Giới thiệu hệ thống, sơ đồ Mermaid, danh mục 10 tệp mã nguồn Bảng P.1, hướng dẫn khởi chạy nhanh 1-Click và bảng tra cứu 25 lệnh. |
| **`docs/HUONG_DAN_SU_DUNG_TOAN_DIEN.md`** | Markdown (`.md`) | Cẩm nang hướng dẫn vận hành chi tiết: Thiết lập WSL2, khởi chạy Gazebo, nạp RViz2 cấu hình 5 lớp và điều khiển Dashboard. |
| **`docs/KICH_BAN_DEMO_5_PHUT.md`** | Markdown (`.md`) | Kịch bản trình diễn thực nghiệm 5 phút thuyết phục trước Hội đồng chấm bảo vệ. |
| **`docs/KET_QUA_NGHIEM_THU_80_CAU.md`** | Markdown (`.md`) | Báo cáo chi tiết nghiệm thu nhận dạng giọng nói ngoại ngữ và độ trễ toàn trình. |

---

### 3. Nhóm 12 Hồ sơ Phân tích & Đặc tả Thiết kế Gốc (`docs/[00-11]_*.docx`)
| Mã hồ sơ | Tên tệp | Nội dung kỹ thuật chi tiết |
| :---: | :--- | :--- |
| **00** | `00_DOC_TRUOC.docx` | Hướng dẫn tổng quan lộ trình và quy chuẩn thực hiện đề tài. |
| **01** | `01_PHAN_TICH_DE_TAI.docx` | Phân tích bài toán, mục tiêu, chỉ số KPI và phạm vi thực hiện. |
| **02** | `02_DANH_GIA_BAN_CU.docx` | Báo cáo đánh giá hiện trạng, phân loại lỗi và lý do tái cấu trúc chuẩn. |
| **03** | `03_KIEN_TRUC_VA_THU_MUC.docx` | Thiết kế kiến trúc 3 tầng và cây thư mục chuẩn ROS 2. |
| **04** | `04_PHAN_CUNG_VA_DAY_NOI.docx` | Sơ đồ nguyên lý phần cứng, danh mục linh kiện BOM và kiểm tra quy tắc ERC. |
| **05** | `05_CAI_DAT_MOI_TRUONG.docx` | Hướng dẫn cài đặt Ubuntu 22.04 LTS trên WSL2, cấu hình đồ họa WSLg / X11. |
| **06** | `06_ROS2_GOI_VA_NODE.docx` | Đặc tả chi tiết các gói và node chức năng ROS 2 Humble. |
| **07** | `07_AM_THANH_STT_TTS.docx` | Thiết kế chu trình âm thanh, lọc nhiễu VAD, Faster-Whisper INT8 và Piper TTS. |
| **08** | `08_AI_HOI_THOAI_VA_DICH.docx` | Tầng trí tuệ nhân tạo, xử lý ngôn ngữ và kho tri thức nội bộ. |
| **09** | `09_MQTT_LARAVEL_MYSQL.docx` | Kiến trúc máy chủ quản trị, giao thức MQTT Mosquitto và lưu trữ dữ liệu. |
| **10** | `10_KIEM_THU_VA_NGHIEM_THU.docx` | Phương pháp kiểm thử, 5 kịch bản tránh vật cản và 8 tiêu chí nghiệm thu. |
| **11** | `11_KE_HOACH_THUC_HIEN.docx` | Bảng phân rã công việc WBS 9 hạng mục và tiến độ thực thi 55 ngày. |

---

### 4. Nhóm Chuyên đề Nghiên cứu Kiến trúc Chuyên sâu (`docs/research/`)
Thư mục bao gồm 15 chuyên đề nghiên cứu từ `00-current-state-inventory.md` đến `14-risk-registry.md` phân tích chuyên sâu về luồng dữ liệu, chính sách đa ngữ, ma trận kiểm thử chịu lỗi và bảo mật truyền thông DDS/MQTT.

---
*Khoa Công nghệ Thông tin – Trường Cao đẳng Công nghệ Bách khoa Hà Nội (10/2026).*
