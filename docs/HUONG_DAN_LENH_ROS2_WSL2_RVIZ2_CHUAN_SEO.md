# HƯỚNG DẪN CHI TIẾT CÁC LỆNH ROS 2 (HUMBLE) TRÊN WSL2 (KÈM RVIZ2)
## Tổng hợp Phân tích, Phản biện & Chuẩn SEO Quốc tế (ISO/IEC/IEEE 26514 • Open Robotics REP-2000 • Google Helpful Content)

---

## 📌 THÔNG TIN BÀI VIẾT CHUẨN SEO QUỐC TẾ (GOOGLE PEOPLE-FIRST & E-E-A-T METADATA)

- **Meta Title:** Hướng dẫn lệnh ROS2 Humble trên WSL2 (RViz2) – Chi tiết & Chuẩn SEO
- **Meta Description:** Hướng dẫn chi tiết các lệnh cơ bản và nâng cao của ROS 2 (phát hành Humble Hawksbill) trên WSL2 kèm RViz2. Giải thích cách cài đặt ROS 2, cấu hình WSL2 (yêu cầu X11 Server / WSLg) và minh họa từng lệnh với ví dụ đầu vào - đầu ra cụ thể.
- **URL Slug:** `/huong-dan-lenh-ros2-humble-tren-wsl2-rviz2-chi-tiet`
- **Từ khóa mục tiêu (Keywords):** `ROS2 Humble`, `WSL2`, `RViz2`, `lệnh ROS2`, `cài đặt ROS2 Ubuntu 22.04`, `hướng dẫn ROS2 tiếng Việt`, `X11 server VcXsrv WSLg`
- **Tiêu chuẩn Quốc tế áp dụng:**
  - **Open Robotics REP-2000:** ROS 2 Target Platforms (Tier-1 Platform: Ubuntu 22.04 LTS Jammy Jellyfish).
  - **ISO/IEC/IEEE 26514:** Systems and software engineering — Requirements for designers and developers of user documentation.
  - **Google Search Central:** Creating Helpful, Reliable, People-First Content (E-E-A-T: Experience, Expertise, Authoritativeness, Trustworthiness).

---

## 📑 MỤC LỤC LIÊN KẾT NHANH (TABLE OF CONTENTS)

1. [Phần 1: Tổng hợp phân tích và phản biện nội dung gốc (Critical Review)](#phần-1-tổng-hợp-phân-tích-và-phản-biện-nội-dung-gốc-critical-review)
   - [1.1. Tóm tắt đánh giá & Đối chiếu tiêu chuẩn quốc tế](#11-tóm-tắt-đánh-giá--đối-chiếu-tiêu-chuẩn-quốc-tế)
   - [1.2. Bảng so sánh Luận điểm gốc, Bằng chứng thực tế và Phản biện bổ sung](#12-bảng-so-sánh-luận-điểm-gốc-bằng-chứng-thực-tế-và-phản-biện-bổ-sung)
   - [1.3. Sơ đồ Flowchart phân tích phản biện](#13-sơ-đồ-flowchart-phân-tích-phản-biện)
   - [1.4. Bảng đối chiếu chỉnh sửa Trước và Sau (Original vs. Edited)](#14-bảng-đối-chiếu-chỉnh-sửa-trước-và-sau-original-vs-edited)
2. [Phần 2: Giới thiệu ROS 2 Humble trên WSL2 & Cấu hình đồ họa GUI](#phần-2-giới-thiệu-ros-2-humble-trên-wsl2--cấu-hình-đồ-họa-gui)
   - [2.1. Kiến trúc ROS 2 Humble Hawksbill theo chuẩn REP-2000](#21-kiến-trúc-ros-2-humble-hawksbill-theo-chuẩn-rep-2000)
   - [2.2. Các bước thiết lập cơ bản & Bộ lệnh quản lý WSL2 trên PowerShell](#22-các-bước-thiết-lập-cơ-bản--bộ-lệnh-quản-lý-wsl2-trên-powershell)
   - [2.3. Hướng dẫn chi tiết 2 phương pháp cấu hình đồ họa GUI (WSLg vs. X11 Server)](#23-hướng-dẫn-chi-tiết-2-phương-pháp-cấu-hình-đồ-họa-gui-wslg-vs-x11-server)
3. [Phần 3: Quy trình cài đặt ROS 2 Humble, Quản lý gói APT & Biên dịch colcon](#phần-3-quy-trình-cài-đặt-ros-2-humble-quản-lý-gói-apt--biên-dịch-colcon)
   - [3.1. Chuỗi lệnh chuẩn cài đặt ROS 2 Humble Hawksbill trên Ubuntu 22.04](#31-chuỗi-lệnh-chuẩn-cài-đặt-ros-2-humble-hawksbill-trên-ubuntu-2204)
   - [3.2. Nhóm lệnh quản lý Package (ros2 pkg), Phụ thuộc (rosdep) và Biên dịch (colcon)](#32-nhóm-lệnh-quản-lý-package-ros2-pkg-phụ-thuộc-rosdep-và-biên-dịch-colcon)
4. [Phần 4: Hướng dẫn chi tiết các lệnh ROS 2 kèm ví dụ Đầu vào – Đầu ra](#phần-4-hướng-dẫn-chi-tiết-các-lệnh-ros-2-kèm-ví-dụ-đầu-vào--đầu-ra)
   - [4.1. Chạy cặp Node mẫu (talker & listener) xác thực giao tiếp DDS](#41-chạy-cặp-node-mẫu-talker--listener-xác-thực-giao-tiếp-dds)
   - [4.2. Nhóm lệnh kiểm tra Node và Topic (ros2 node & ros2 topic)](#42-nhóm-lệnh-kiểm-tra-node-và-topic-ros2-node--ros2-topic)
   - [4.3. Nhóm lệnh tương tác Service, Action và Tham số động Parameter](#43-nhóm-lệnh-tương-tác-service-action-và-tham-số-động-parameter)
   - [4.4. Khởi động đồng loạt nhiều Node bằng tập lệnh Launch (ros2 launch)](#44-khởi-động-đồng-loạt-nhiều-node-bằng-tập-lệnh-launch-ros2-launch)
5. [Phần 5: Lệnh trực quan hóa 3D (rviz2), Đồ thị rqt_graph, TF2 & Gazebo](#phần-5-lệnh-trực-quan-hóa-3d-rviz2-đồ-thị-rqt_graph-tf2--gazebo)
   - [5.1. Chi tiết cách dùng lệnh rviz2 và cấu hình 5 lớp hiển thị Displays](#51-chi-tiết-cách-dùng-lệnh-rviz2-và-cấu-hình-5-lớp-hiển-thị-displays)
   - [5.2. Nhóm lệnh chuyên sâu: ros2 bag, ros2 doctor & Cầu nối Gazebo Fortress](#52-nhóm-lệnh-chuyên-sâu-ros2-bag-ros2-doctor--cầu-nối-gazebo-fortress)
6. [Phần 6: Lưu ý vận hành, Master Cheat Sheet 25 lệnh & Nguồn tham khảo](#phần-6-lưu-ý-vận-hành-master-cheat-sheet-25-lệnh--nguồn-tham-khảo)
   - [6.1. 6 Lưu ý kỹ thuật cốt lõi khi chạy ROS 2 Humble trên WSL2](#61-6-lưu-ý-kỹ-thuật-cốt-lõi-khi-chạy-ros-2-humble-trên-wsl2)
   - [6.2. Bảng tra cứu nhanh 25 lệnh cốt lõi nhất (Master Quick-Reference)](#62-bảng-tra-cứu-nhanh-25-lệnh-cốt-lõi-nhất-master-quick-reference)
   - [6.3. Kết luận & Danh mục Nguồn tham khảo xác thực quốc tế](#63-kết-luận--danh-mục-nguồn-tham-khảo-xác-thực-quốc-tế)

---

## PHẦN 1. TỔNG HỢP PHÂN TÍCH VÀ PHẢN BIỆN NỘI DUNG GỐC (CRITICAL REVIEW)

### 1.1. Tóm tắt đánh giá & Đối chiếu tiêu chuẩn quốc tế

Bài viết gốc (về chủ đề *“Các lệnh ROS 2 Humble trên WSL2 và RViz2”*) tuy đã bước đầu đề cập tới môi trường ảo hóa WSL2 (`wsl -d Ubuntu-22.04`) và lệnh khởi chạy `rviz2`, nhưng vẫn tồn tại một số khẳng định chưa hoàn toàn chính xác và thiếu sót thông tin kỹ thuật quan trọng khi đối chiếu với chuẩn quốc tế:

1. **Thiếu điều kiện tiên quyết về hiển thị đồ họa GUI trên WSL2:**
   Bản gốc ngụ ý rằng chỉ cần gõ lệnh `rviz2` trong WSL2 là cửa sổ 3D sẽ tự động chạy trên mọi máy tính Windows mà không cần cấu hình thêm. Thực tế, WSL2 là máy ảo chạy nhân Linux tách biệt giao diện với Windows; để hiển thị các ứng dụng đồ họa OpenGL (như RViz2, Gazebo, rqt_graph), người dùng bắt buộc phải sử dụng kiến trúc **WSLg** (trên Windows 11 hoặc Windows 10 Build 19044+) **HOẶC** phải cài đặt phần mềm **X11 Server** trên Windows (như VcXsrv, Xming, MobaXterm) và xuất biến môi trường `DISPLAY`. Nếu thiếu bước này, lệnh `rviz2` sẽ báo lỗi kết nối màn hình (`qt.qpa.xcb: could not connect to display`).
2. **Bỏ sót nhiều nhóm lệnh cơ bản và thiếu kết quả phản hồi trên Terminal:**
   Bản gốc mới chỉ nêu tên lệnh rời rạc hoặc chỉ đưa một nửa ví dụ (như chỉ viết lệnh phát `ros2 run demo_nodes_cpp talker` mà thiếu lệnh nhận `listener`, thiếu giải thích topic hệ thống `/rosout`, hoặc thiếu cú pháp truyền dữ liệu YAML khi gọi `ros2 service call`, `ros2 action send_goal`, `ros2 param set`). Theo chuẩn tài liệu phần mềm quốc tế **ISO/IEC/IEEE 26514**, mỗi lệnh phải đi kèm cú pháp đầy đủ, ý nghĩa tham số và ví dụ kết quả trả về (*Expected Output*) để người học tự kiểm chứng.
3. **Lặp từ khóa cơ học thay vì tối ưu nội dung 'Ưu tiên con người' (People-First SEO):**
   Việc lặp lại dày đặc cụm từ khóa "ROS2 Humble", "WSL2", "RViz2" ở mọi tiêu đề gây cảm giác nặng nề cho người đọc. Theo khuyến nghị chính thức của **Google Search Central** (*Creating Helpful, Reliable, People-First Content*), hệ thống xếp hạng hiện đại ưu tiên nội dung giải quyết trọn vẹn vấn đề của người dùng, diễn đạt tự nhiên, chính xác và có trích dẫn nguồn đáng tin cậy.

### 1.2. Bảng so sánh Luận điểm gốc, Bằng chứng thực tế và Phản biện bổ sung

| Luận điểm / Khẳng định bài gốc | Bằng chứng / Thực tế kỹ thuật hỗ trợ | Phản biện chuyên sâu & Giải pháp bổ sung chuẩn quốc tế |
| :--- | :--- | :--- |
| **1. WSL2 hỗ trợ đầy đủ GUI (RViz2) mà không cần cấu hình thêm.** | WSL2 cung cấp nhân Linux thực thụ chạy trong máy ảo nhẹ trên nền Hyper-V. | Để hiển thị ứng dụng 3D (RViz2, Gazebo), bắt buộc phải có **WSLg** (Win 11 / Win 10 19044+ kèm driver vGPU) **HOẶC** phải cài **X11 Server** (VcXsrv/Xming) và cấu hình biến `DISPLAY`. Nếu không, RViz2 sẽ crash do không mở được display. |
| **2. Hướng dẫn đã liệt kê 'tất cả' các lệnh ROS 2 cần thiết.** | Bài gốc có nhắc tới một số lệnh cơ bản như `run`, `topic`, `service`, `action`. | Bỏ sót nhiều lệnh thiết yếu như `ros2 topic echo`, `ros2 service call`, `ros2 param list/get/set`, `ros2 pkg list/executables`, `ros2 bag`, `ros2 doctor` và thiếu cặp ví dụ đối xứng `talker` – `listener`. Cần bổ sung đầy đủ đầu ra mẫu. |
| **3. Nội dung chuẩn SEO nhờ lặp lại nhiều lần từ khóa.** | Bài viết chứa các từ khóa kỹ thuật mục tiêu mà kỹ sư hay tìm kiếm. | Theo chuẩn **Google Helpful Content (E-E-A-T)**, việc nhồi nhét từ khóa (*Keyword Stuffing*) làm giảm trải nghiệm đọc. Cần viết lại tiêu đề tự nhiên, tập trung giải thích bản chất kỹ thuật và trích dẫn chuẩn Open Robotics. |
| **4. Không nhắc tới bước nạp biến môi trường (`source setup.bash`).** | Mỗi Terminal mới mở trong Ubuntu chỉ nạp biến môi trường mặc định Linux. | Nếu quên `source /opt/ros/humble/setup.bash`, mọi lệnh `ros2` hoặc `rviz2` đều báo `command not found`. Phải hướng dẫn thêm vào `~/.bashrc` ngay từ đầu. |

### 1.3. Sơ đồ Flowchart phân tích phản biện

```mermaid
flowchart TD
    A["Nội dung bài viết gốc: Các lệnh ROS 2 Humble & RViz2 trên WSL2"] --> B1["Luận điểm 1: WSL2 tự mở GUI RViz2"]
    A --> B2["Luận điểm 2: Đã liệt kê đủ các lệnh"]
    A --> B3["Luận điểm 3: Chuẩn SEO nhờ lặp từ khóa"]

    B1 --> C1["Thực tế: WSL2 là máy ảo CLI"]
    B2 --> C2["Thực tế: Thiếu echo, call, param, bag..."]
    B3 --> C3["Thực tế: Keyword Stuffing giảm E-E-A-T"]

    C1 --> D1["Giải pháp: Cấu hình WSLg hoặc X11 VcXsrv"]
    C2 --> D2["Giải pháp: Chuẩn hóa đầy đủ cú pháp & Expected Output"]
    C3 --> D3["Giải pháp: Tối ưu People-First SEO & REP-2000"]
```

### 1.4. Bảng đối chiếu chỉnh sửa Trước và Sau (Original vs. Edited)

| Hạng mục nội dung | Bản gốc chưa tối ưu (Original) | Bản chỉnh sửa chuẩn quốc tế (Edited — People-First & ISO 26514) |
| :--- | :--- | :--- |
| **Lệnh kiểm tra Topic** | `ros2 topic list` hiển thị danh sách các chủ đề. | `ros2 topic list` liệt kê toàn bộ các kênh truyền dữ liệu (topic) đang hoạt động trong đồ thị ROS 2 (mặc định luôn có `/rosout` và `/parameter_events`; trên robot có `/scan`, `/cmd_vel`, `/odom`). Thêm cờ `-t` (`ros2 topic list -t`) để xem kèm kiểu Message. |
| **Ví dụ Node mẫu** | Chỉ ghi đơn lẻ: `ros2 run demo_nodes_cpp talker` | Trình bày trọn vẹn mô hình Publisher – Subscriber trên 2 Terminal:<br>• Terminal 1: `ros2 run demo_nodes_cpp talker` (phát 'Hello World: X').<br>• Terminal 2: `ros2 run demo_nodes_cpp listener` (nhận và in 'I heard: [Hello World: X]'). |
| **Khởi chạy RViz2** | Chỉ ghi: `rviz2 // khởi chạy giao diện` | Chạy `rviz2 -d config.rviz --ros-args -p use_sim_time:=true`. Nêu rõ điều kiện tiên quyết: Cần có WSLg hoặc X11 Server (VcXsrv) đang bật trên Windows để tránh lỗi `could not connect to display`. |
| **Văn phong & SEO** | Lặp từ khóa cơ học, giật tít thiếu tự nhiên. | Viết văn phong học thuật, tiêu đề tự nhiên, cấu trúc bài viết rõ ràng, giải thích sâu kèm bảng đối chiếu và tài liệu tham khảo chính thống. |

---

## PHẦN 2. GIỚI THIỆU ROS 2 HUMBLE TRÊN WSL2 & CẤU HÌNH ĐỒ HỌA GUI

### 2.1. Kiến trúc ROS 2 Humble Hawksbill theo chuẩn REP-2000

ROS 2 (Robot Operating System 2) là bộ khung phần mềm mã nguồn mở tiêu chuẩn công nghiệp phục vụ lập trình điều khiển robot tự hành. Theo tài liệu đặc tả kỹ thuật **REP-2000** của Open Robotics, **ROS 2 Humble Hawksbill** (phát hành tháng 5/2022) là bản phân phối hỗ trợ dài hạn 5 năm (**LTS tới tháng 5/2027**).

Nền tảng hệ điều hành đạt chuẩn hỗ trợ cấp cao nhất (**Tier-1 Platform**) của Humble là **Ubuntu 22.04 LTS (Jammy Jellyfish)**. Thông qua công nghệ ảo hóa nhân Linux mức thấp **WSL2** (Windows Subsystem for Linux 2), người dùng Windows có thể vận hành 100% kho gói nhị phân `.deb` của ROS 2 Humble tương đương hoàn toàn môi trường Linux máy vật lý.

```mermaid
graph LR
    subgraph Windows_Host["Máy tính Windows 11 / Windows 10"]
        VGPU["Driver Card đồ họa vGPU (NVIDIA/Intel)"]
        WSLg_Win["WSLg Window Manager / VcXsrv X11"]
    end

    subgraph WSL2_Linux["Môi trường Ubuntu 22.04 LTS (WSL2)"]
        GZ["Gazebo Fortress (Mô phỏng 3D)"]
        BRIDGE["ros_gz_bridge (parameter_bridge)"]
        NODE["Node Python (obstacle_avoider)"]
        RVIZ["Công cụ RViz2 (Trực quan hóa 3D)"]
    end

    GZ <-->|"/scan, /cmd_vel, /odom"| BRIDGE
    BRIDGE <-->|DDS Topics| NODE
    BRIDGE <-->|LaserScan, TF, Odom| RVIZ
    RVIZ -->|Wayland / X11 Socket| WSLg_Win
    GZ -->|OpenGL Direct3D 12| VGPU
```

### 2.2. Các bước thiết lập cơ bản & Bộ lệnh quản lý WSL2 trên PowerShell

```powershell
# --- 1. Chạy trên Windows PowerShell (Quyền Administrator) ---
wsl --install -d Ubuntu-22.04       # Cài đặt Ubuntu 22.04 LTS trên WSL2
wsl --set-default-version 2         # Đặt kiến trúc WSL 2 làm mặc định
wsl --list --verbose                # Kiểm tra trạng thái Running và VERSION = 2
wsl -d Ubuntu-22.04                 # Khởi chạy và truy cập vào dòng lệnh Ubuntu 22.04
wsl --update                        # Cập nhật nhân Linux WSL2 và WSLg lên bản mới nhất
wsl --terminate Ubuntu-22.04        # Buộc dừng phiên Ubuntu-22.04 khi bị treo
wsl --shutdown                      # Tắt toàn bộ máy ảo WSL2 để giải phóng RAM cho Windows
wsl --export Ubuntu-22.04 D:\ros2_backup.tar  # Sao lưu toàn bộ máy ảo ra file .tar

# --- 2. Chạy bên trong cửa sổ Terminal Ubuntu 22.04 ---
source /opt/ros/humble/setup.bash   # Nạp môi trường ROS 2 Humble
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc && source ~/.bashrc  # Tự động nạp mỗi khi mở shell
```

### 2.3. Hướng dẫn chi tiết 2 phương pháp cấu hình đồ họa GUI (WSLg vs. X11 Server)

| Tiêu chí so sánh | Phương pháp 1: WSLg tích hợp sẵn (Khuyên dùng Win 11 & Win 10 19044+) | Phương pháp 2: X11 Server độc lập — VcXsrv / Xming (Win 10 cũ) |
| :--- | :--- | :--- |
| **Nguyên lý** | Microsoft tích hợp sẵn Wayland + XWayland, chuyển tiếp đồ họa ra desktop Windows qua RDP socket nội bộ. | Chạy phần mềm X11 Server (VcXsrv) trên Windows lắng nghe cổng TCP 6000, cấu hình Ubuntu gửi đồ họa qua IP Hyper-V. |
| **Cách thiết lập trên Windows** | 1. Cài driver GPU mới nhất (NVIDIA/AMD/Intel).<br>2. Chạy `wsl --update` rồi `wsl --shutdown`. | 1. Tải và cài đặt VcXsrv (XLaunch).<br>2. Cấu hình Multiple Windows, Display=0, tích chọn 'Disable access control' (`-ac`).<br>3. Mở cổng tường lửa Windows Firewall. |
| **Biến môi trường trong Ubuntu** | `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`<br>Thêm: `export MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA` | Phải xuất IP của host Windows:<br>`export DISPLAY=$(awk '/nameserver / {print $2; exit}' /etc/resolv.conf):0.0`<br>`export LIBGL_ALWAYS_INDIRECT=0` |
| **Cách kiểm tra** | Cài `mesa-utils x11-apps`, chạy `glxinfo -B` và `xeyes` để thử nghiệm trước khi chạy `rviz2`. | Khởi động XLaunch trước trên Windows, sau đó gõ `xeyes` hoặc `rviz2` trong WSL2. |

---

## PHẦN 3. QUY TRÌNH CÀI ĐẶT ROS 2 HUMBLE, QUẢN LÝ GÓI APT & BIÊN DỊCH COLCON

### 3.1. Chuỗi lệnh chuẩn cài đặt ROS 2 Humble Hawksbill trên Ubuntu 22.04

```bash
# Bước 1: Cấu hình Locales UTF-8 và kho phần mềm Universe
sudo apt update && sudo apt install -y locales software-properties-common curl
sudo locale-gen en_US en_US.UTF-8 && sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
sudo add-apt-repository universe -y

# Bước 2: Thêm kho phần mềm chính thức của ROS 2
export ROS_APT_SRC=$(curl -s https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | grep -F "tag_name" | awk -F\" '{print $4}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SRC}/ros2-apt-source_${ROS_APT_SRC}.jammy_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb

# Bước 3: Nâng cấp gói hệ thống và cài đặt ROS 2 Desktop + Dev Tools + Gazebo
sudo apt update && sudo apt upgrade -y
sudo apt install -y ros-humble-desktop
sudo apt install -y ros-dev-tools python3-colcon-common-extensions python3-rosdep
sudo apt install -y ros-humble-ros-gz   # Cài Gazebo Fortress & ros_gz_bridge
```

### 3.2. Nhóm lệnh quản lý Package (ros2 pkg), Phụ thuộc (rosdep) và Biên dịch (colcon)

```bash
# 1. Liệt kê các gói đã cài đặt
ros2 pkg list | grep tb3

# 2. Liệt kê các node thực thi trong gói
ros2 pkg executables tb3_avoid

# 3. Tạo một gói Python ROS 2 mới theo chuẩn ament_python
ros2 pkg create --build-type ament_python --node-name obstacle_avoider tb3_avoid --dependencies rclpy sensor_msgs geometry_msgs nav_msgs

# 4. Tự động kiểm tra và cài đặt thư viện phụ thuộc còn thiếu
cd ~/turtlebot3_ws && rosdep update
rosdep install --from-paths src -i -y

# 5. Biên dịch workspace với liên kết mềm symlink-install
colcon build --symlink-install --packages-select tb3_avoid
source install/setup.bash
```

---

## PHẦN 4. HƯỚNG DẪN CHI TIẾT CÁC LỆNH ROS 2 KÈM VÍ DỤ ĐẦU VÀO – ĐẦU RA

### 4.1. Chạy cặp Node mẫu (talker & listener) xác thực giao tiếp DDS

```bash
# === Cửa sổ Terminal 1: Chạy node phát (Publisher) ===
source /opt/ros/humble/setup.bash
ros2 run demo_nodes_cpp talker
# Đầu ra:
# [INFO] [1729824001.123456] [talker]: Publishing: 'Hello World: 1'
# [INFO] [1729824002.123456] [talker]: Publishing: 'Hello World: 2'

# === Cửa sổ Terminal 2: Chạy node nhận (Subscriber) ===
source /opt/ros/humble/setup.bash
ros2 run demo_nodes_py listener
# Đầu ra:
# [INFO] [1729824002.125890] [listener]: I heard: [Hello World: 2]
# [INFO] [1729824003.125912] [listener]: I heard: [Hello World: 3]
```

### 4.2. Nhóm lệnh kiểm tra Node và Topic (ros2 node & ros2 topic)

| Lệnh CLI chuẩn | Giải thích chức năng | Ví dụ & Đầu ra thực tế trên Terminal |
| :--- | :--- | :--- |
| `ros2 node list` | Liệt kê tất cả các node đang hoạt động | Trả về: `/talker`, `/listener`, `/obstacle_avoider`, `/rviz2` |
| `ros2 node info <node>` | Xem chi tiết Publishers, Subscribers, Services | `ros2 node info /obstacle_avoider`<br>-> Sub: `/scan`, Pub: `/cmd_vel` |
| `ros2 topic list -t` | Liệt kê topic kèm kiểu Message | `/scan [sensor_msgs/msg/LaserScan]`<br>`/cmd_vel [geometry_msgs/msg/Twist]` |
| `ros2 topic echo <topic>` | In dữ liệu truyền trên topic theo thời gian thực | `ros2 topic echo /cmd_vel`<br>`linear: {x: 0.15, y: 0.0, z: 0.0}` |
| `ros2 topic info <topic> -v` | Xem số lượng kết nối và cấu hình QoS | `ros2 topic info /scan --verbose`<br>`QoS: Reliability: BEST_EFFORT` |
| `ros2 topic hz <topic>` | Đo tần số quét thực tế của cảm biến (Hz) | `ros2 topic hz /scan`<br>`average rate: 5.002 Hz (chu kỳ 200 ms)` |
| `ros2 topic pub <topic> <type> "<data>"` | Phát trực tiếp bản tin từ dòng lệnh Terminal | `ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0}, angular: {z: 0.0}}"` |
| `ros2 interface show <type>` | Xem cấu trúc dữ liệu của kiểu bản tin | `ros2 interface show geometry_msgs/msg/Twist`<br>`Vector3 linear, Vector3 angular` |

### 4.3. Nhóm lệnh tương tác Service, Action và Tham số động Parameter

```bash
# 1. Liệt kê và gọi dịch vụ đồng bộ (Service)
ros2 service list -t
ros2 service call /reset_odometry std_srvs/srv/Empty "{}"

# 2. Liệt kê và gửi mục tiêu tác vụ dài (Action) kèm theo dõi phản hồi feedback
ros2 action list -t
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {...}}" --feedback

# 3. Quản lý tham số động (Dynamic Parameters)
ros2 param list /obstacle_avoider
ros2 param get /obstacle_avoider safe_distance   # Trả về: Double value is: 0.6
ros2 param set /obstacle_avoider safe_distance 0.70  # Ghi nóng tham số trực tiếp: Set parameter successful
ros2 param dump /obstacle_avoider > config_dump.yaml  # Xuất toàn bộ tham số ra tệp YAML
```

### 4.4. Khởi động đồng loạt nhiều Node bằng tập lệnh Launch (ros2 launch)

```bash
# Khởi chạy đồng bộ Gazebo Fortress, cầu nối ros_gz_bridge, node tránh vật cản và RViz2:
export TURTLEBOT3_MODEL=waffle
ros2 launch tb3_avoid simulation_rviz.launch.py
```

---

## PHẦN 5. LỆNH TRỰC QUAN HÓA 3D (RVIZ2), ĐỒ THỊ RQT_GRAPH, TF2 & GAZEBO

### 5.1. Chi tiết cách dùng lệnh rviz2 và cấu hình 5 lớp hiển thị Displays

Khởi chạy RViz2 kèm tệp cấu hình chuyên dụng và đồng bộ xung nhịp thời gian mô phỏng:
```bash
rviz2 -d ~/turtlebot3_ws/src/tb3_avoid/rviz/tb3_rviz_config.rviz --ros-args -p use_sim_time:=true
```

**5 lớp hiển thị cốt lõi trên Displays Panel:**
1. **Global Options (Fixed Frame):** Đặt `Fixed Frame = odom` (hoặc `base_footprint`).
2. **RobotModel:** Đăng ký Description Topic = `/robot_description` để hiển thị khung xe và bánh xe Waffle.
3. **LaserScan:** Đăng ký Topic = `/scan`, Reliability Policy = `Best Effort`, Size = `0.03 m`, Color Transformer = `AxisColor` (các tia < 0.60m đổi màu cảnh báo).
4. **TF (Transform Tree):** Quản lý cây hệ tọa độ không gian `map -> odom -> base_footprint -> base_link -> base_scan`.
5. **Odometry:** Đăng ký Topic = `/odom` hiển thị chuỗi mũi tên quỹ đạo di chuyển.

### 5.2. Nhóm lệnh chuyên sâu: ros2 bag, ros2 doctor & Cầu nối Gazebo Fortress

```bash
# 1. Ghi nhật ký dữ liệu cảm biến ra file SQLite3
ros2 bag record -o robot_test_log /scan /cmd_vel /odom /tf

# 2. Phát lại dữ liệu đã ghi ngoại tuyến lên RViz2
ros2 bag play robot_test_log --rate 1.0

# 3. Chẩn đoán toàn diện sức khỏe hệ thống ROS 2
ros2 doctor --report

# 4. Trực quan hóa cây hệ tọa độ TF và đồ thị node
rqt_graph
ros2 run tf2_tools view_frames && evince frames.pdf

# 5. Khởi chạy cầu nối dữ liệu ros_gz_bridge và điều khiển bàn phím Teleop
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:=turtlebot3_bridge.yaml
ros2 run turtlebot3_teleop teleop_keyboard
```

---

## PHẦN 6. LƯU Ý VẬN HÀNH, MASTER CHEAT SHEET 25 LỆNH & NGUỒN THAM KHẢO

### 6.1. 6 Lưu ý kỹ thuật cốt lõi khi chạy ROS 2 Humble trên WSL2

1. **Khớp nối đúng phiên bản Ubuntu LTS (Tier-1 Compatibility):**
   ROS 2 Humble Hawksbill (2022–2027) được tối ưu hóa cấp 1 (Tier-1) cho **Ubuntu 22.04 LTS**. Tránh sử dụng Ubuntu 24.04 cho Humble để tránh xung đột thư viện glibc và C++20.
2. **Luôn nâng cấp hệ thống trước khi cài:**
   Chạy `sudo apt update && sudo apt upgrade -y` để cập nhật systemd/udev trước khi cài `ros-humble-desktop`.
3. **Không bao giờ quên `source setup.bash`:**
   Nếu gặp lỗi `command not found`, hãy kiểm tra xem `~/.bashrc` đã có dòng `source /opt/ros/humble/setup.bash` và `source ~/turtlebot3_ws/install/setup.bash` chưa.
4. **Bảo đảm tầng hiển thị GUI trước khi mở RViz2:**
   Xác nhận biến `DISPLAY` hợp lệ (`:0` trên WSLg hoặc `HOST_IP:0.0` trên VcXsrv) trước khi chạy các lệnh giao diện đồ họa.
5. **Đồng bộ QoS Best Effort cho dữ liệu cảm biến:**
   Khi subscribe `/scan` trong Python hoặc RViz2, bắt buộc chọn QoS `Best Effort` để nhận được luồng tia laser tần số cao từ Gazebo.
6. **Giải phóng tài nguyên RAM sau buổi thực hành:**
   Chạy `wsl --shutdown` từ Windows PowerShell để thu hồi toàn bộ bộ nhớ RAM của máy ảo WSL2 sau khi đóng Gazebo.

### 6.2. Bảng tra cứu nhanh 25 lệnh cốt lõi nhất (Master Quick-Reference)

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
| **22** | Mở công cụ trực quan hóa 3D RViz2 | `rviz2 -d tb3_rviz_config.rviz --ros-args -p use_sim_time:=true` |
| **23** | Xem đồ thị kết nối & sơ đồ cây TF | `rqt_graph && ros2 run tf2_tools view_frames` |
| **24** | Ghi và phát lại dữ liệu nhật ký Rosbag | `ros2 bag record -o robot_test_log /scan /cmd_vel /odom /tf && ros2 bag play robot_test_log` |
| **25** | Chẩn đoán toàn diện sức khỏe hệ thống | `ros2 doctor --report` |

### 6.3. Kết luận & Danh mục Nguồn tham khảo xác thực quốc tế

Tài liệu hướng dẫn này được biên soạn bám sát thực tiễn phát triển phần mềm robot di động, khắc phục triệt để các hạn chế của bài viết sơ sài, đồng thời chuẩn hóa theo quy chuẩn viết tài liệu kỹ thuật quốc tế:

1. **Open Robotics (2022–2027):** *ROS 2 Humble Hawksbill Official Documentation & CLI Tutorials* — [docs.ros.org](https://docs.ros.org/en/humble/)
2. **Open Robotics (REP-2000):** *REP 2000 — ROS 2 Releases and Target Platforms* — [ros.org/reps/rep-2000.html](https://www.ros.org/reps/rep-2000.html)
3. **Microsoft Learn:** *Run Linux GUI apps on the Windows Subsystem for Linux (WSLg)* — [learn.microsoft.com](https://learn.microsoft.com/en-us/windows/wsl/tutorials/gui-apps)
4. **Google Search Central:** *Creating Helpful, Reliable, People-First Content (E-E-A-T Standards)* — [developers.google.com/search](https://developers.google.com/search/docs/fundamentals/creating-helpful-content)
5. **ISO/IEC/IEEE 26514:2022:** *Systems and software engineering — Requirements for designers and developers of user documentation*.
