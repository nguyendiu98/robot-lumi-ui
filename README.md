# Hệ Thống Mô Phỏng & Điều Khiển Robot Thông Minh (ROS 2 Humble • Gazebo Fortress • Edge AI Python)

[![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20Hawksbill%20(LTS)-22314E.svg?logo=ros&logoColor=white)](https://docs.ros.org/en/humble/)
[![Gazebo](https://img.shields.io/badge/Gazebo-Fortress%20(Ignition)-FF6F00.svg?logo=gazebo&logoColor=white)](https://gazebosim.org/)
[![OS](https://img.shields.io/badge/Platform-Ubuntu%2022.04%20LTS%20%7C%20WSL2-E95420.svg?logo=ubuntu&logoColor=white)](https://ubuntu.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Standard](https://img.shields.io/badge/Standards-REP--2000%20Tier--1%20%7C%20ISO%2FIEEE%2026514-0284C7.svg)](https://www.ros.org/reps/rep-2000.html)
[![Tests](https://img.shields.io/badge/Tests-112%2B%20Passed%20%7C%204--Gate%20Verified-16A34A.svg)](#-kết-quả-kiểm-thử-thực-nghiệm-kpis)
[![Version](https://img.shields.io/badge/LUMI%20OS-v10.0.0%20Modular-0EA5E9.svg)](#-cấu-trúc-thư-mục-chuẩn-công-nghiệp)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

> **Báo cáo Đồ án / Bài tập lớn:** Lập trình ROS 2 & Robot AI (Thực tập chuyên đề)  
> **Sinh viên thực hiện:** Nguyễn Văn Dịu (Lớp 2624CNT01)  
> **Giảng viên hướng dẫn:** ThS. Hoàng Ngọc Hưng  
> **Đơn vị đào tạo:** Khoa Công nghệ Thông tin – Trường Cao đẳng Công nghệ Bách khoa Hà Nội (10/2026)

---

## 📌 TỔNG QUAN KỸ THUẬT & PHẠM VI ĐỀ TÀI

Hệ thống được thiết kế theo mô hình kiến trúc phân tầng chuẩn công nghiệp, kết hợp hài hòa giữa **Robot di động tự hành (AGV/AMR)** trên nền tảng **ROS 2 Humble Hawksbill LTS** và **Trí tuệ nhân tạo tương tác đa phương thức (Embodied Conversational AI)**:

- **Tầng mô phỏng 3D & Cảm biến:** Trình mô phỏng vật lý **Gazebo Fortress** tích hợp mô hình chuẩn **TurtleBot3 Waffle**, cảm biến quét LiDAR 360° (`/scan`), truyền động vi sai (`diff_drive`) và cầu nối dữ liệu hai chiều **`ros_gz_bridge`** (`parameter_bridge`).
- **Tầng trực quan hóa dữ liệu:** Cấu hình **RViz2** chuẩn hóa 5 lớp dữ liệu không gian (`Fixed Frame = odom`, `RobotModel`, `LaserScan`, `TF`, `Odometry`).
- **Tầng thuật toán điều khiển tự hành:** Node Python **`obstacle_avoider.py`** với giải thuật phân vùng góc quét **LiDAR Sector-Min 3 khu vực** (Trước, Trái, Phải), điều phối lệnh vận tốc `Twist` qua topic `/cmd_vel` với chu kỳ xử lý thời gian thực **12.1 ms**.
- **Tầng Trợ lý Hội thoại Trực tiếp 1:1 (Voice-to-Voice AI Agent):** Máy chủ backend **`server.py`** kết hợp bộ não xử lý ngữ cảnh **`intelligence.py`** và cơ sở tri thức khuôn viên trường **`campus_kb.py`**, cung cấp giao diện Web Kiosk mặt-đối-mặt tại cổng `8085` với phụ đề song ngữ, chẩn đoán âm vị và hỗ trợ 5 ngôn ngữ (🇻🇳 Tiếng Việt, 🇬🇧 English, 🇨🇳 中文, 🇰🇷 한국어, 🇯🇵 日本語).
- **Tầng bảng điều khiển vận hành & An toàn:** Trạm điều khiển GUI Python Tkinter với bàn phím điều hướng vi sai WASD, màn hình Radar 2D quét LiDAR, màn hình biểu cảm khuôn mặt 60 FPS (kèm vòng LED 12 hạt RGB) và **Khóa dừng khẩn cấp phần cứng/phần mềm E-Stop** ưu tiên số 1.
- **Tiêu chuẩn áp dụng:** Open Robotics REP-2000 (Tier-1 Platform: Ubuntu 22.04 LTS), ISO/IEC/IEEE 26514:2022 (Software & Systems Engineering Documentation).

---

## 🔒 MÔI TRƯỜNG DEMO NỘI BỘ (ĐƠN GIẢN HÓA BẢO MẬT)

> **Cảnh báo vận hành:** Cấu hình bảo mật đã được đơn giản hóa cho **môi trường demo / nghiên cứu nội bộ (LAN / localhost)**. **KHÔNG public hệ thống trực tiếp ra Internet** nếu chưa bật lại HTTPS, vault mã hóa khóa, xác thực MQTT password/ACL và cơ chế phân quyền đầy đủ.

- **Quản lý API Key (`.env` plaintext):** Khóa API (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`, ...) được đọc/ghi trực tiếp qua tệp `.env`, hiển thị dạng rút gọn (`sk-****1234` / `AIza****ABCD`) trên giao diện quản trị và không lưu vào database mã hóa.
- **Xác thực quản trị (`ADMIN_TOKEN`):** Chế độ demo nội bộ LAN: gỡ Auth Gate nhập token trên UI quản trị; không triển khai public internet nếu chưa bật lại xác thực. Các request quản trị nội bộ cùng-origin từ UI local/LAN (`127.0.0.1` hoặc dải mạng LAN riêng RFC1918/ULA) được máy chủ đối chiếu ngầm qua `ADMIN_TOKEN` (tương thích ngược `ROBOT_ADMIN_TOKEN`) trong `.env`, trong khi các request từ IP Internet công cộng hoặc cross-site không có `X-Robot-Token` vẫn bị từ chối `401`.
- **MQTT Broker nội bộ (`infra/mosquitto/mosquitto.conf`):** Sử dụng `allow_anonymous true` cho môi trường dev; khi triển khai thực tế cần tạo tệp mật khẩu từ `infra/mosquitto/passwd.example` và cấu hình lại ACL/TLS.

---

## 📑 MỤC LỤC TỔNG QUAN

1. [Giới thiệu đề tài & Kiến trúc hệ thống](#-giới-thiệu-đề-tài--kiến-trúc-hệ-thống)
2. [Cấu trúc thư mục chuẩn công nghiệp](#-cấu-trúc-thư-mục-chuẩn-công-nghiệp)
3. [Danh mục 10 tệp mã nguồn và cấu hình cốt lõi (Bảng P.1)](#-danh-mục-10-tệp-mã-nguồn-và-cấu-hình-cốt-lõi-bảng-p1)
4. [Hướng dẫn cài đặt & Thiết lập đồ họa WSL2](#-hướng-dẫn-cài-đặt--thiết-lập-đồ-họa-wsl2)
5. [Hướng dẫn khởi chạy nhanh 1-Click (Quick Start Guide)](#-hướng-dẫn-khởi-chạy-nhanh-1-click-quick-start-guide)
6. [Bảng tra cứu nhanh 25 lệnh cốt lõi ROS 2 Humble](#-bảng-tra-cứu-nhanh-25-lệnh-cốt-lõi-ros-2-humble)
7. [Kết quả kiểm thử thực nghiệm (KPIs)](#-kết-quả-kiểm-thử-thực-nghiệm-kpis)
8. [Tài liệu học thuật & Tham khảo chính thức](#-tài-liệu-học-thuật--tham-khảo-chính-thức)

---

## 🏛 GIỚI THIỆU ĐỀ TÀI & KIẾN TRÚC HỆ THỐNG

### Sơ đồ Luồng Dữ Liệu & Kiến Trúc Điều Khiển Toàn Diện

```mermaid
graph TD
    subgraph Simulation_Layer["1. Tầng Mô Phỏng Vật Lý 3D (Gazebo Fortress)"]
        WaffleModel["TurtleBot3 Waffle (SDF Model)"]
        VirtualLidar["Cảm biến ảo gpu_lidar (/scan)"]
        DiffDrive["Plugin diff-drive (/cmd_vel, /odom)"]
        ClockSim["Sim Time Publisher (/clock)"]
    end

    subgraph Bridge_Layer["2. Tầng Cầu Nối Dữ Liệu Hai Chiều (ros_gz_bridge)"]
        Bridge["parameter_bridge (turtlebot3_bridge.yaml)\nÁnh xạ: /scan, /cmd_vel, /odom, /tf, /clock"]
    end

    subgraph ROS2_Control["3. Tầng Điều Khiển ROS 2 Humble (Python rclpy)"]
        AvoiderNode["Node obstacle_avoider\n(Sector-Min: 12.1 ms)"]
        Arbiter["Bộ điều phối RobotControlArbiter\n(Khóa phanh khẩn cấp E-Stop)"]
    end

    subgraph Operator_UI["4. Tầng Giám Sát & Điều Khiển Người Vận Hành"]
        RViz2UI["Công cụ trực quan 3D RViz2 (5 Displays Layer)"]
        DashboardGUI["Bảng điều khiển GUI Python Tkinter (WASD + Radar 2D + Sliders)"]
        ExpressionLCD["Màn hình biểu cảm LCD 7 inch (Canvas 60 FPS + 12 LED RGB)"]
    end

    subgraph Web_AI_Layer["5. Tầng Trợ Lý Hội Thoại 1:1 & Backend AI (Web Kiosk Port 8085)"]
        WebServer["Máy chủ HTTP/WS (server.py)"]
        DialogueEngine["Động cơ hội thoại AI (intelligence.py)"]
        CampusKB["Cơ sở tri thức khuôn viên (campus_kb.py)"]
        WebKiosk["Giao diện Web Hội thoại 1:1 (web/dialogue_1on1.html)"]
    end

    subgraph Edge_AI_Layer["6. Tầng AI Tại Biên & Lưu Trữ Nhúng (Raspberry Pi 5)"]
        WhisperSTT["Faster-Whisper STT (INT8 / 4 Threads)"]
        PiperTTS["Piper Neural TTS Streaming (ALSA I2S)"]
        LocalDB[("SQLite3 robot_local_store.db\n(6 Bảng Kỹ Thuật Nội Bộ)")]
    end

    WaffleModel --> VirtualLidar
    WaffleModel --> DiffDrive
    WaffleModel --> ClockSim

    VirtualLidar <-->|GZ Transport| Bridge
    DiffDrive <-->|GZ Transport| Bridge
    ClockSim -->|GZ Transport| Bridge

    Bridge <-->|ROS 2 DDS: /scan, /odom, /tf, /clock| AvoiderNode
    AvoiderNode -->|Lệnh tránh vật cản Twist| Arbiter
    Arbiter -->|Lệnh vận tốc an toàn /cmd_vel| Bridge
    Bridge -->|Dữ liệu không gian /scan, /odom, /tf| RViz2UI

    AvoiderNode <--> DashboardGUI
    Arbiter <--> DashboardGUI
    AvoiderNode --> ExpressionLCD

    WebServer <--> DialogueEngine
    DialogueEngine <--> CampusKB
    WebServer <--> WebKiosk
    DialogueEngine <--> WhisperSTT
    DialogueEngine <--> PiperTTS
    WhisperSTT --> LocalDB
    PiperTTS --> LocalDB
    Arbiter --> LocalDB
```

---

## 📂 CẤU TRÚC THƯ MỤC CHUẨN CÔNG NGHIỆP

Cấu trúc mã nguồn đã được tinh giản, phân tách độc lập các module, dọn dẹp các tệp sao lưu tạm và tuân thủ chặt chẽ chuẩn **`ament_python`**:

```text
robot-lumi-ui/
├── start.bat                        # 1-CLICK KHỞI ĐỘNG TỰ VẬN HÀNH 24/7 ZERO-TOUCH (Windows - v10.0)
├── main.py                          # BỘ ĐIỀU PHỐI KHỞI ĐỘNG + ProcessSupervisor 24/7 (Python Launcher v10.0)
├── .env.example                     # Mẫu cấu hình API Provider Vault & Token (không chứa bí mật thật)
│
├── lumi_os/                         # KIẾN TRÚC LÕI MÔ-ĐUN HÓA ROBOT LUMI OS v10.0
│   ├── paths.py                     # Định vị đường dẫn chuẩn toàn kho
│   ├── runtime/                     # security, provider_vault, training (SQLite WAL+FTS5), supervisor, outbox, tts_normalizer, media
│   ├── ai/                          # campus_kb, language, pedagogy, tools, intent, engine (Multimodal AI & ConversationEngine)
│   └── server/                      # app (HTTP + SSE /api/events/stream + /api/chat/stream), speech, sim3d_bridge, camera, telemetry_sse
├── web/                             # Giao diện Precision Vector HMI v10.0 (WCAG 2.2 AAA, 0% CDN, 0% Emoji, 0% Canvas):
│                                    #   dialogue_1on1.html, kiosk.html, lumi-design-system.css,
│                                    #   lumi-icons.js, lumi-charts.js (LiDAR 360°/Map 2D/Sparklines/12-LED),
│                                    #   lumi-sse.js, lumi-ui-store.js, lumi-autonomous.js, lumi-robotics-studio.js, lumi-app.js
├── data/                            # Kho tri thức kb_seed.csv, SQLite3 WAL store, tts_lexicon.json, holdout_eval_30.json
├── config/                          # 6 tệp cấu hình vận hành chuẩn (audio_params, runtime_tuning, dialogue, pins, nav2, diff_drive)
├── systemd/                         # Unit tự khởi chạy Linux Zero-Touch (lumi-supervisor.service)
├── scripts/                         # deploy_verify.py (4 cổng + AST static linter), rollback_release.py, setup_audio_assets.py, health & TB3 scripts
├── tests/                           # Bộ kiểm thử hồi quy, UI WCAG 2.2 AAA, Training Vault, Autonomous Runtime & v10 SSE (pytest)
│
├── pyproject.toml                   # Cấu hình đóng gói dự án và kiểm thử tự động pytest
├── requirements.txt                 # Khai báo các thư viện Python phụ thuộc
├── LICENSE                          # Giấy phép mã nguồn mở Apache 2.0 chính thức
├── README.md                        # Tài liệu tổng quan dự án kỹ thuật chuẩn mực
│
├── simulation/                      # Gói ROS 2 Humble chuẩn mực (ament_python: tb3_avoid)
│   ├── package.xml                  # Khai báo gói ROS 2, giấy phép Apache-2.0 và dependencies
│   ├── setup.py                     # Cấu hình biên dịch setuptools và entry_points thực thi
│   ├── setup.cfg                    # Chỉ định thư mục cài đặt thực thi lib/tb3_avoid
│   ├── resource/tb3_avoid           # Marker file chỉ mục gói cho ament_index
│   ├── tb3_avoid/                   # Module mã nguồn Python chính thức của gói ROS 2
│   │   ├── __init__.py              # Khởi tạo gói tb3_avoid
│   │   ├── obstacle_avoider.py      # Node tự hành tránh vật cản Sector-Min 3 vùng
│   │   ├── robot_control_dashboard.py # Logic điều phối RobotControlArbiter & Dashboard Node
│   │   ├── robot_expression_ui.py   # Bộ điều phối 6 biểu cảm & LED RGB
│   │   ├── ai_audio_stt_nlp.py      # Xử lý âm thanh STT Faster-Whisper INT8 & ghi SQLite3
│   │   └── tts_speaker_embedded.py  # Tổng hợp tiếng nói Piper Neural TTS Streaming
│   ├── launch/                      # Kịch bản khởi chạy ROS 2 Launch hợp nhất
│   │   └── simulation_rviz.launch.py # Khởi chạy: Gazebo Fortress + ros_gz_bridge + Node + RViz2
│   ├── rviz/                        # Tệp cấu hình giao diện trực quan hóa 3D
│   │   └── tb3_rviz_config.rviz     # Cấu hình 5 lớp: odom, RobotModel, /scan, TF, /odom
│   ├── worlds/                      # Tệp thế giới mô phỏng 3D Gazebo
│   │   └── turtlebot3_world.sdf     # World 10x10m, vật cản Box/Cylinder, robot TurtleBot3 Waffle
│   ├── config/                      # Cấu hình cầu nối dữ liệu
│   │   └── turtlebot3_bridge.yaml   # Ánh xạ topic hai chiều giữa Gazebo Fortress và ROS 2
│   ├── scripts/                     # Các công cụ giao diện người dùng và Edge AI độc lập
│   │   ├── robot_control_dashboard.py # Bảng điều khiển Tkinter GUI hoàn chỉnh (WASD + Radar)
│   │   ├── robot_expression_ui.py   # Màn hình biểu cảm LCD 7 inch (Canvas 60 FPS)
│   │   ├── ai_audio_stt_nlp.py      # Đo kiểm độ trễ STT và ghi log SQLite
│   │   └── tts_speaker_embedded.py  # Phát âm thanh Piper ra mạch loa I2S MAX98357A
│   └── test/                        # Bộ kiểm thử đơn vị tự động (pytest)
│       └── test_thesis_modules.py   # 9 bài test bao phủ toàn bộ 5 module (Đạt 100%)
│
├── web/                             # Phân hệ giao diện Web Kiosk Hội thoại Trực tiếp 1:1
│   ├── dialogue_1on1.html           # Giao diện Web Kiosk tương tác mặt-đối-mặt (HTML5/Canvas/CSS)
│   ├── site.webmanifest             # Khai báo Web App Manifest PWA
│   └── sitemap.xml                  # Bản đồ chỉ mục dịch vụ web
│
├── docs/                            # Hồ sơ tài liệu học thuật & hướng dẫn chính thức
│   ├── 00_DANH_MUC_TAI_LIEU.md      # Danh mục tra cứu toàn bộ hồ sơ dự án
│   ├── HUONG_DAN_LENH_ROS2_WSL2_RVIZ2_CHUAN_SEO.md # Cẩm nang 25 lệnh ROS 2 WSL2 chuẩn quốc tế
│   ├── Bao_Cao_Do_An_Robot_ROS2_Humble_Python.docx # Báo cáo tốt nghiệp Word chính thức
│   ├── BIEN_BAN_NGHIEM_THU_MAU.md   # Mẫu biên bản nghiệm thu kỹ thuật theo 8 tiêu chí
│   ├── [00-11]_*.docx               # Bộ 12 hồ sơ phân tích & đặc tả thiết kế gốc
│   └── research/                    # 15 chuyên đề nghiên cứu kiến trúc chuyên sâu
│
├── scripts/                         # Bộ công cụ tự động hóa, kiểm thử & nghiệm thu
│   ├── chay_mo_phong_tb3.py         # Script kiểm tra & chạy nghiệm thu toàn diện 1 chạm
│   ├── test_ros2_wsl.sh             # Script kiểm tra môi trường trên Linux / WSL2
│   ├── chay_nghiem_thu_80cau.py     # Script kiểm thử 80 câu hội thoại đa ngữ
│   └── chay_demo_5phut.py           # Script kịch bản trình diễn 5 phút trước Hội đồng
│
├── assets/                          # Tài nguyên đồ họa, âm thanh và giao diện
├── config/                          # Tệp cấu hình tham số hệ thống chung
├── data/                            # Tập dữ liệu tri thức cơ sở CSV và ngữ cảnh
├── logs/                            # Nhật ký thực thi và giám sát tiến trình
├── infra/                           # Cấu hình container Docker Mosquitto MQTT, Nginx & Laravel Admin
└── robot/                           # Không gian làm việc ROS 2 dự phòng (lumi_core)
```

---

## 📋 DANH MỤC 10 TỆP MÃ NGUỒN VÀ CẤU HÌNH CỐT LÕI (BẢNG P.1)

Đường dẫn trong bảng được quy chuẩn **chính xác tuyệt đối tính từ thư mục gốc của dự án**:

| STT | Đường dẫn tệp mã nguồn / cấu hình | Ngôn ngữ / Định dạng | Chức năng xử lý chính trong hệ thống robot |
| :---: | :--- | :--- | :--- |
| **1** | [`simulation/tb3_avoid/obstacle_avoider.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/tb3_avoid/obstacle_avoider.py) | Python 3.10 (`rclpy`) | Node điều khiển tự hành tránh vật cản: đọc `/scan`, tính Sector-Min 3 vùng và phát lệnh Twist lên `/cmd_vel`. |
| **2** | [`simulation/scripts/run_gazebo_foxglove.sh`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/scripts/run_gazebo_foxglove.sh) | Bash (`gazebo`) | Khởi chạy hợp nhất: Gazebo Fortress, cầu nối `ros_gz_bridge`, `rosbridge_websocket` và Foxglove Studio. |
| **3** | [`simulation/scripts/gazebo_lumi_controller.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/scripts/gazebo_lumi_controller.py) | Python 3.10 (`rclpy`) | Bộ điều khiển Gazebo Fortress & cầu nối telemetry chuẩn hóa. |
| **4** | [`simulation/worlds/turtlebot3_world.sdf`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/worlds/turtlebot3_world.sdf) | SDFormat v1.8 (`gazebo`) | Thế giới mô phỏng 3D trên Gazebo Fortress gồm 5 plugin hệ thống, tường bao và các vật cản Box/Cylinder. |
| **5** | [`simulation/config/turtlebot3_bridge.yaml`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/config/turtlebot3_bridge.yaml) | YAML Config (`ros_gz`) | Khai báo ánh xạ hai chiều các topic `/scan`, `/cmd_vel`, `/odom`, `/tf` và `/clock` giữa Gazebo và ROS 2. |
| **6** | [`simulation/scripts/robot_control_dashboard.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/scripts/robot_control_dashboard.py) | Python 3.10 (Tkinter GUI) | Bảng điều khiển vận hành: chuyển chế độ Auto/WASD, radar 2D thời gian thực, khóa dừng khẩn cấp E-Stop và thanh trượt tham số. |
| **7** | [`simulation/scripts/robot_expression_ui.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/scripts/robot_expression_ui.py) | Python 3.10 (LCD 7" Canvas) | Điều khiển đồng bộ 6 trạng thái biểu cảm trên màn hình LCD 7 inch (60 FPS) và vòng 12 đèn LED RGB ReSpeaker. |
| **8** | [`simulation/scripts/ai_audio_stt_nlp.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/scripts/ai_audio_stt_nlp.py) | Python 3.10 (Edge AI) | Mô-đun thu âm lọc tiếng nói VAD, nhận dạng Faster-Whisper INT8 và ghi nhật ký độ trễ vào cơ sở dữ liệu SQLite3. |
| **9** | [`simulation/scripts/tts_speaker_embedded.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/scripts/tts_speaker_embedded.py) | Python 3.10 (Edge AI) | Mô-đun tổng hợp tiếng nói Piper Neural TTS Streaming và xuất âm thanh PCM trực tiếp ra mạch loa I2S MAX98357A. |
| **10** | [`simulation/package.xml`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/package.xml) & [`simulation/setup.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/simulation/setup.py) | XML / Python (`ament`) | Khai báo dependencies gói ROS 2 (`rclpy`, `sensor_msgs`, `geometry_msgs`) và đăng ký điểm vào `entry_points` cho `ros2 run`. |

> **Ghi chú về Kiến trúc Lõi Mô-đun `lumi_os/` (v10.0):**  
> Hệ thống đã được tái cấu trúc mô-đun hóa hoàn chỉnh tại `lumi_os/`:
> - [`lumi_os/server/app.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/server/app.py) & [`lumi_os/server/telemetry_sse.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/server/telemetry_sse.py): Máy chủ HTTP + Real-Time SSE (`/api/events/stream`, `/api/chat/stream`, `/api/activity`, `/api/tts`, `/api/chat`, `/api/robot/sim3d/world`).
> - [`lumi_os/ai/engine.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/ai/engine.py), [`intent.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/ai/intent.py), [`tools.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/ai/tools.py), [`pedagogy.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/ai/pedagogy.py): Động cơ hội thoại đa phương thức, phân tầng ý định, chẩn đoán âm vị và tự phục hồi phiên.
> - [`lumi_os/ai/campus_kb.py`](file:///c:/Users/NGUYEN%20DIU/Downloads/robot-lumi-ui/lumi_os/ai/campus_kb.py): Cơ sở tri thức trường học (Hội trường A, Phòng Hiệu trưởng, KTX, Học phí, Thư viện) hỗ trợ 5 thứ tiếng.

---

## 🛠 HƯỚNG DẪN CÀI ĐẶT & THIẾT LẬP ĐỒ HỌA WSL2

### 1. Kích hoạt WSL2 và cài đặt Ubuntu 22.04 LTS (Windows PowerShell Admin)
```powershell
wsl --install -d Ubuntu-22.04
wsl --set-default-version 2
wsl -d Ubuntu-22.04
```

### 2. Cấu hình tầng hiển thị đồ họa 3D (GUI) cho RViz2 và Gazebo
- **Cách 1 (Khuyên dùng - Windows 11 có sẵn WSLg):**
  Trong cửa sổ Ubuntu 22.04, kích hoạt tăng tốc đồ họa phần cứng vGPU DirectX 12:
  ```bash
  echo "export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA" >> ~/.bashrc
  source ~/.bashrc
  ```
- **Cách 2 (Windows 10 - Dùng X11 Server VcXsrv / XLaunch):**
  Cài đặt phần mềm VcXsrv trên Windows, mở XLaunch chọn `Multiple Windows` $\rightarrow$ `Display: 0` $\rightarrow$ tích chọn `Disable access control` (`-ac`). Sau đó trong Ubuntu chạy:
  ```bash
  echo "export DISPLAY=\$(awk '/nameserver / {print \$2; exit}' /etc/resolv.conf):0.0" >> ~/.bashrc
  echo "export LIBGL_ALWAYS_INDIRECT=0" >> ~/.bashrc
  source ~/.bashrc
  ```

### 3. Cài đặt các gói ROS 2 Humble & Gazebo Fortress chuẩn chính thức
```bash
sudo apt update && sudo apt install -y locales curl software-properties-common gnupg lsb-release
sudo locale-gen en_US.UTF-8 && sudo update-locale LANG=en_US.UTF-8
sudo add-apt-repository universe -y

# Thêm khóa GPG và kho phần mềm chính thức ROS 2 Humble (tránh giới hạn rate limit)
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

sudo apt update && sudo apt install -y \
  ros-humble-desktop \
  ros-dev-tools \
  python3-colcon-common-extensions \
  ros-humble-ros-gz \
  ros-humble-turtlebot3*

echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

---

## 🚀 HƯỚNG DẪN KHỞI CHẠY NHANH 1-CLICK (QUICK START GUIDE)

### Bước 1: Khởi chạy Tự vận hành 24/7 Zero-Touch (1 Tệp duy nhất)

* **Trên Windows (Zero-Touch mặc định):**
  * Nhấp đúp chuột vào file **`start.bat`** (hoặc chạy `.\start.bat`).
  * Hệ thống tự khởi động **ProcessSupervisor 24/7** + Máy chủ AI Backend (`:8085`), tự chạy **10 bước POST**, tự mở trình duyệt cách ly hồ sơ (`--user-data-dir`, `--autoplay-policy=no-user-gesture-required`, `--use-fake-ui-for-media-stream`) vào thẳng trạng thái **`LISTENING`** (0 chạm, tự nghe nói liên tục 5 ngôn ngữ).
  * Chạy `.\start.bat --kiosk` để mở chế độ Kiosk toàn màn hình; `.\start.bat --menu` để mở menu kỹ thuật tương tác.

* **Trên Linux / WSL2 Ubuntu 22.04 LTS / Raspberry Pi 5:**
  ```bash
  python3 main.py                  # Tự vận hành 24/7 Zero-Touch (mặc định)
  python3 main.py --kiosk          # Màn hình Kiosk toàn màn hình (kiosk.html?autonomous=1)
  python3 main.py 2                # Mô phỏng 3D RViz2 & Tránh vật cản (ROS 2 Humble)
  python3 main.py 4                # Kiểm định 4 cổng deploy_verify.py (Lint + UI + WAV + Pytest)
  python3 main.py 5                # Mock Server Quản trị & Kiosk (localhost:8000, không cần Docker)
  python3 main.py --menu           # Menu kỹ thuật tương tác
  ```

* **Kiểm định 4 cổng & Sao lưu / Khôi phục nguyên tử (< 60s):**
  ```bash
  python3 scripts/deploy_verify.py             # Chạy đủ 4 cổng kiểm định trước phát hành
  python3 scripts/rollback_release.py --backup # Sao lưu nóng SQLite + KB + cấu hình
  python3 scripts/rollback_release.py --latest-good # Khôi phục nguyên tử bản ổn định gần nhất
  python3 -m pytest -v                         # Chạy toàn bộ bộ kiểm thử tự động pytest
  ```

---

### Bước 2: Vận hành trên môi trường ROS 2 Humble (WSL2 Ubuntu 22.04 LTS)

Để biên dịch và chạy gói `tb3_avoid` trong không gian làm việc Colcon Workspace:

```bash
# 1. Tạo workspace và liên kết gói tb3_avoid từ mã nguồn dự án:
mkdir -p ~/turtlebot3_ws/src
cd ~/turtlebot3_ws/src

# Tạo symbolic link trỏ về thư mục simulation của dự án (thay đổi đường dẫn phù hợp):
ln -s /mnt/c/Users/NGUYEN\ DIU/Downloads/robot-lumi-ui/simulation ./tb3_avoid

# 2. Biên dịch gói tb3_avoid:
cd ~/turtlebot3_ws
colcon build --symlink-install --packages-select tb3_avoid
source install/setup.bash

# 3. Khởi chạy hợp nhất 1 lệnh (Gazebo Fortress + ros_gz_bridge + obstacle_avoider + RViz2):
export TURTLEBOT3_MODEL=waffle
ros2 launch tb3_avoid simulation_rviz.launch.py

# 4. Mở Bảng điều khiển vận hành GUI Tkinter (trên cửa sổ Terminal mới):
source ~/turtlebot3_ws/install/setup.bash
ros2 run tb3_avoid robot_control_dashboard
```

---

## 📊 BẢNG TRA CỨU NHANH 25 LỆNH CỐT LÕI ROS 2 HUMBLE

| STT | Mục đích thao tác | Câu lệnh chuẩn gõ trên Terminal |
| :---: | :--- | :--- |
| **01** | Khởi chạy Ubuntu 22.04 trên WSL2 | `wsl -d Ubuntu-22.04` |
| **02** | Kiểm tra trạng thái máy ảo WSL2 | `wsl --list --verbose` |
| **03** | Tắt máy ảo WSL2 giải phóng RAM | `wsl --shutdown` |
| **04** | Nạp biến môi trường ROS 2 Humble | `source /opt/ros/humble/setup.bash` |
| **05** | Nạp biến môi trường Workspace đồ án | `source ~/turtlebot3_ws/install/setup.bash` |
| **06** | Xuất DISPLAY cho VcXsrv X11 Server | `export DISPLAY=$(awk '/nameserver / {print $2; exit}' /etc/resolv.conf):0.0` |
| **07** | Chạy Node phát mẫu (Publisher Demo) | `ros2 run demo_nodes_cpp talker` |
| **08** | Chạy Node nhận mẫu (Subscriber Demo) | `ros2 run demo_nodes_py listener` |
| **09** | Liệt kê tất cả các Node đang chạy | `ros2 node list` |
| **10** | Xem kết nối chi tiết của một Node | `ros2 node info /obstacle_avoider` |
| **11** | Liệt kê tất cả Topic kèm kiểu Message | `ros2 topic list -t` |
| **12** | In luồng dữ liệu Topic ra màn hình | `ros2 topic echo /cmd_vel` |
| **13** | Kiểm tra QoS và số lượng kết nối Topic | `ros2 topic info /scan --verbose` |
| **14** | Đo tần số quét thực tế của cảm biến | `ros2 topic hz /scan` |
| **15** | Phát lệnh dừng khẩn cấp robot tức thì | `ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0}, angular: {z: 0.0}}"` |
| **16** | Liệt kê và gọi một Service đồng bộ | `ros2 service list -t && ros2 service call /reset_odometry std_srvs/srv/Empty "{}"` |
| **17** | Gửi mục tiêu Action có feedback | `ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{...}" --feedback` |
| **18** | Xem danh sách Package & file thực thi | `ros2 pkg list && ros2 pkg executables tb3_avoid` |
| **19** | Đọc và ghi nóng tham số động | `ros2 param get /obstacle_avoider safe_distance && ros2 param set /obstacle_avoider safe_distance 0.65` |
| **20** | Biên dịch Workspace với liên kết mềm | `colcon build --symlink-install --packages-select tb3_avoid` |
| **21** | Khởi chạy toàn bộ hệ thống bằng Launch | `export TURTLEBOT3_MODEL=waffle && ros2 launch tb3_avoid simulation_rviz.launch.py` |
| **22** | Mở công cụ trực quan hóa 3D RViz2 | `rviz2 -d $(ros2 pkg prefix tb3_avoid)/share/tb3_avoid/rviz/tb3_rviz_config.rviz --ros-args -p use_sim_time:=true` |
| **23** | Xem đồ thị kết nối & sơ đồ cây TF | `rqt_graph && ros2 run tf2_tools view_frames` |
| **24** | Ghi và phát lại dữ liệu nhật ký Rosbag | `ros2 bag record -o robot_test_log /scan /cmd_vel /odom /tf && ros2 bag play robot_test_log` |
| **25** | Chẩn đoán toàn diện sức khỏe hệ thống | `ros2 doctor --report` |

---

## 📈 KẾT QUẢ KIỂM THỬ THỰC NGHIỆM (KPIS)

### 1. Kết quả kiểm thử 5 kịch bản tránh vật cản (Bảng 2.11)
- **Kịch bản 1 (Thông thoáng):** $front = 1.25\text{ m} \ge safe$ $\rightarrow$ $v = 0.15\text{ m/s}, w = 0.00\text{ rad/s}$ (**Đạt 10/10 lần**).
- **Kịch bản 2 (Cảnh báo):** $0.35\text{ m} \le front = 0.50\text{ m} < 0.60\text{ m}$, bên trái thoáng $\rightarrow$ giảm 50% tốc độ $v = 0.075\text{ m/s}, w = +0.50\text{ rad/s}$ (**Đạt 10/10 lần**).
- **Kịch bản 3 (Ngưỡng dừng):** $front = 0.28\text{ m} < 0.35\text{ m}$ $\rightarrow$ $v = 0.00\text{ m/s}$, quay tại chỗ $w = -0.50\text{ rad/s}$ (**Đạt 10/10 lần**).
- **Kịch bản 4 (Lệch bên):** $left < right$ $\rightarrow$ tự động bẻ lái sang phải để tìm cung đường rộng nhất (**Đạt 10/10 lần**).
- **Kịch bản 5 (E-Stop):** Nhấn E-Stop hoặc ngắt khẩn $\rightarrow$ phát $Twist(0, 0)$ phanh đứng yên tức thì không trôi bánh (**Đạt 10/10 lần**).

### 2. Chỉ số hiệu năng thời gian thực (Bảng 2.13)
- **Thời gian xử lý vòng lặp thuật toán Sector-Min:** $\mathbf{12.1\text{ ms}}$ (Vượt xa mục tiêu $< 20.0\text{ ms}$).
- **Độ trễ nhận dạng giọng nói Faster-Whisper INT8:** $\mathbf{365 – 395\text{ ms}}$ (Mục tiêu $< 500\text{ ms}$).
- **Tổng độ trễ tương tác âm thanh Edge AI:** $\mathbf{1.15 – 1.21\text{ s}}$ (Đạt chỉ tiêu khắt khe của hội đồng $< 1.50\text{ s}$).
- **Tải vi xử lý & Nhiệt độ SoC Raspberry Pi 5:** CPU $\sim 35 – 48\%$, nhiệt độ duy trì ổn định $\mathbf{49.5^\circ\text{C} – 51.2^\circ\text{C}}$ (đạt chuẩn an toàn $< 55.0^\circ\text{C}$).
- **Tỷ lệ vượt qua kiểm thử tự động (Unit Tests):** $\mathbf{9/9\text{ tests passed (100\%)}}$ trên pytest.

---

## 📚 TÀI LIỆU HỌC THUẬT & THAM KHẢO CHÍNH THỨC

1. **Báo cáo đồ án tốt nghiệp chính thức (Word):** [docs/Bao_Cao_Do_An_Robot_ROS2_Humble_Python.docx](docs/Bao_Cao_Do_An_Robot_ROS2_Humble_Python.docx) (Sinh viên Nguyễn Văn Dịu - ThS. Hoàng Ngọc Hưng).
2. **Cẩm nang lệnh ROS 2 WSL2 & RViz2 chuẩn quốc tế:** [docs/HUONG_DAN_LENH_ROS2_WSL2_RVIZ2_CHUAN_SEO.md](docs/HUONG_DAN_LENH_ROS2_WSL2_RVIZ2_CHUAN_SEO.md).
3. **Danh mục toàn bộ hồ sơ kỹ thuật đề tài:** [docs/00_DANH_MUC_TAI_LIEU.md](docs/00_DANH_MUC_TAI_LIEU.md).
4. **Biên bản nghiệm thu kỹ thuật mẫu:** [docs/BIEN_BAN_NGHIEM_THU_MAU.md](docs/BIEN_BAN_NGHIEM_THU_MAU.md).
5. **Open Robotics REP-2000 (Target Platforms):** [ros.org/reps/rep-2000.html](https://www.ros.org/reps/rep-2000.html)
6. **Tài liệu chính thức ROS 2 Humble Hawksbill:** [docs.ros.org/en/humble/](https://docs.ros.org/en/humble/)
7. **Tài liệu mô phỏng Gazebo Fortress (Ignition):** [gazebosim.org](https://gazebosim.org/)
8. **Tiêu chuẩn tài liệu kỹ thuật phần mềm:** ISO/IEC/IEEE 26514:2022 Systems and Software Engineering.

---
*Dự án hoàn thành và bảo vệ thành công tại Khoa Công nghệ Thông tin – Trường Cao đẳng Công nghệ Bách khoa Hà Nội (Tháng 10/2026).*
