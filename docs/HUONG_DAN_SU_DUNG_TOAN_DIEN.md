# HƯỚNG DẪN SỬ DỤNG VÀ VẬN HÀNH TOÀN DIỆN HỆ THỐNG ROBOT LUMI
### Nền tảng: ROS 2 Humble | WSL2 Ubuntu-22.04 | RViz2 | Web UI Studio v2.2.0 | 9Router AI

---

## 1. QUY TRÌNH KHỞI ĐỘNG HỆ THỐNG

Hệ thống Robot Lumi gồm 2 môi trường hoạt động song song:
- **Windows Host:** Chạy 9Router AI Gateway (Port 20128), Web Server & TTS Audio (Port 8085), Scira AI (Port 3000).
- **WSL 2 (Ubuntu-22.04):** Chạy ROS 2 Humble Core, rosbridge_server (Port 9090), các node điều khiển robot và giao diện mô phỏng 3D RViz2.

### 1.1. Cách 1: Khởi động tự động 1-Click từ Windows (Khuyên dùng)
Tại thư mục `robot-lumi-ui` trên Windows, mở Command Prompt hoặc nhấp đúp vào:
```cmd
start_robot.cmd
```
Tập lệnh tự động thực hiện tuần tự:
1. Kiểm tra và kích hoạt 9Router AI Proxy trên cổng `20128`.
2. Khởi chạy rosbridge WebSocket và các node ROS 2 trong WSL `Ubuntu-22.04` trên cổng `9090`.
3. Kiểm tra cổng tra cứu Scira trên cổng `3000`.
4. Khởi động Web Server Python trên cổng `8085`.
5. Mở trình duyệt điều khiển tại địa chỉ `http://localhost:8085`.

---

### 1.2. Cách 2: Khởi động thủ công từng dịch vụ (Dùng khi debug)

#### Bước 1: Khởi chạy 9Router AI Gateway (Terminal 1 - Windows CMD)
```cmd
cmd /c 9router -n --skip-update -l
```
- Dịch vụ lắng nghe tại: `http://localhost:20128`
- Endpoint API: `http://localhost:20128/v1/chat/completions`
- Model: `gh/gpt-4o-mini`

#### Bước 2: Khởi chạy Web Server Robot Lumi (Terminal 2 - Windows CMD / PowerShell)
```powershell
python server.py --no-browser
```
- Dịch vụ lắng nghe tại: `http://localhost:8085`
- Phục vụ toàn bộ giao diện Web, API tổng hợp giọng nói Neural TTS và định tuyến đàm thoại.

#### Bước 3: Khởi chạy các Node ROS 2 trong WSL 2 (Terminal 3 - Windows CMD / PowerShell)
```cmd
wsl -d Ubuntu-22.04 -u nguyendiu bash -c "source /opt/ros/humble/setup.bash && source ~/world_online_ws/install/setup.bash && bash ~/start_robot.sh"
```
Lệnh này sẽ tự động bật:
- `rosbridge_websocket` trên cổng `9090`.
- Node `world_online_robot ai_brain`.
- Node `world_online_robot ai_speaker`.

---

## 2. HƯỚNG DẪN CHI TIẾT VẬN HÀNH TRONG WSL 2 (UBUNTU-22.04)

### 2.1. Truy cập vào môi trường WSL 2
Từ Windows Terminal, PowerShell hoặc Command Prompt, gõ lệnh:
```powershell
wsl -d Ubuntu-22.04 -u nguyendiu
```

### 2.2. Nạp biến môi trường ROS 2 Humble bắt buộc
Mỗi khi mở một cửa sổ terminal WSL mới, bạn phải nạp môi trường ROS 2:
```bash
source /opt/ros/humble/setup.bash
source ~/world_online_ws/install/setup.bash
```

*(Mẹo: Bạn có thể thêm 2 dòng trên vào cuối tệp `~/.bashrc` để tự động nạp mỗi khi mở terminal).*

### 2.3. Khởi chạy thủ công từng Node ROS 2
Nếu không dùng file `start_robot.sh`, bạn có thể chạy từng thành phần độc lập:

1. **Khởi chạy cổng giao tiếp WebSocket rosbridge (Port 9090):**
   ```bash
   ros2 launch rosbridge_server rosbridge_websocket_launch.xml
   ```

2. **Khởi chạy Node Bộ não AI (ai_brain):**
   ```bash
   ros2 run world_online_robot ai_brain
   ```

3. **Khởi chạy Node Giọng nói Robot (ai_speaker):**
   ```bash
   ros2 run world_online_robot ai_speaker
   ```

### 2.4. Các lệnh kiểm tra trạng thái mạng ROS 2
Để kiểm tra các node và topic đang hoạt động trong hệ thống:

- **Xem danh sách tất cả các Node đang chạy:**
  ```bash
  ros2 node list
  ```
  *Kết quả chuẩn phải có:* `/rosbridge_websocket`, `/ai_brain_node`, `/ai_speaker_node`.

- **Xem danh sách các Topic đang trao đổi dữ liệu:**
  ```bash
  ros2 topic list
  ```
  *Các topic quan trọng:* `/cmd_vel`, `/goal_pose`, `/scan`, `/odom`, `/head_pan_tilt`, `/robot_expression`.

- **Theo dõi dữ liệu vận tốc điều khiển từ Web UI xuống bánh xe robot:**
  ```bash
  ros2 topic echo /cmd_vel
  ```

- **Theo dõi tọa độ mục tiêu điều hướng gửi tới Nav2:**
  ```bash
  ros2 topic echo /goal_pose
  ```

- **Phát thử lệnh vận tốc trực tiếp từ dòng lệnh kiểm tra động cơ:**
  ```bash
  ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
  ```

---

## 3. HƯỚNG DẪN CHI TIẾT KHỞI CHẠY VÀ CẤU HÌNH RVIZ2

RViz2 là công cụ trực quan hóa không gian 3D, hiển thị vị trí robot, tia quét cảm biến LiDAR, bản đồ phòng và quỹ đạo di chuyển của thuật toán dẫn đường Nav2.

### 3.1. Thiết lập biến môi trường đồ họa GUI cho WSL 2
Trước khi khởi chạy RViz2, hãy kiểm tra thiết lập hiển thị:

- **Đối với Windows 11 (Có sẵn WSLg):**
  Không cần cài thêm phần mềm X-Server. Chạy lệnh:
  ```bash
  export DISPLAY=:0
  ```

- **Đối với Windows 10 (Sử dụng VcXsrv Windows X Server):**
  1. Khởi động phần mềm VcXsrv trên Windows với tùy chọn: `Multiple windows`, `Display number: 0`, tích chọn `Disable access control`.
  2. Trong WSL terminal chạy:
     ```bash
     export DISPLAY=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}'):0.0
     export LIBGL_ALWAYS_INDIRECT=0
     ```

- **Tùy chọn chống lỗi màn hình đen hoặc treo card đồ họa:**
  Nếu máy tính chạy card đồ họa rời bị crash khi mở RViz2, hãy ép dùng render phần mềm Mesa:
  ```bash
  export LIBGL_ALWAYS_SOFTWARE=1
  ```

---

### 3.2. Các câu lệnh khởi chạy RViz2 & Kiểm thử sâu

#### Lệnh 1: Khởi chạy Kiểm thử sâu 7 Giai đoạn & Mở RViz2 trực quan (KHUYẾN NGHỊ ĐỂ QUAN SÁT)
Lệnh này tự động kích hoạt mô phỏng động học 20 Hz, bắn tia quét LiDAR 360°, phát mô hình URDF 3D, mở RViz2 và thực hiện bài test tự động 7 giai đoạn:
```bash
cd /mnt/c/Users/"NGUYEN DIU"/Downloads/robot-lumi-ui
bash scripts/launch_rviz_deep_test.sh
```
*Hoặc khởi chạy một dòng trực tiếp từ Windows PowerShell / CMD:*
```powershell
wsl -d Ubuntu-22.04 -u nguyendiu bash -c "bash /mnt/c/Users/'NGUYEN DIU'/Downloads/robot-lumi-ui/scripts/launch_rviz_deep_test.sh"
```

#### Lệnh 2: Khởi chạy RViz2 trực tiếp với cấu hình Lumi Robot
```bash
cd /mnt/c/Users/"NGUYEN DIU"/Downloads/robot-lumi-ui
source /opt/ros/humble/setup.bash
export DISPLAY=:0
export LIBGL_ALWAYS_SOFTWARE=1
rviz2 -d rviz/lumi_rviz_config.rviz
```

#### Lệnh 3: Khởi chạy RViz2 với cấu hình TurtleBot3 tiêu chuẩn
```bash
cd /mnt/c/Users/"NGUYEN DIU"/Downloads/robot-lumi-ui
source /opt/ros/humble/setup.bash
export DISPLAY=:0
export LIBGL_ALWAYS_SOFTWARE=1
rviz2 -d rviz/tb3_rviz_config.rviz
```

#### Lệnh 4: Khởi chạy toàn bộ Mô phỏng Gazebo 3D + Tránh vật cản + RViz2
Trong dự án có tệp launch tích hợp tại `launch/simulation_rviz.launch.py`:
```bash
cd /mnt/c/Users/"NGUYEN DIU"/Downloads/robot-lumi-ui
source /opt/ros/humble/setup.bash
export TURTLEBOT3_MODEL=waffle_pi
ros2 launch launch/simulation_rviz.launch.py
```
*Lệnh này sẽ tự động mở đồng thời mô phỏng Gazebo, thuật toán an toàn tránh vật cản và cửa sổ RViz2.*

---

### 3.3. Các bước thiết lập hiển thị trực quan trong RViz2 (Từng bước)

Khi cửa sổ RViz2 xuất hiện, thực hiện cấu hình tại khung **Displays (cột bên trái)**:

1. **Chọn Khung tọa độ gốc (Fixed Frame):**
   - Nhấp vào mục `Global Options` $\rightarrow$ `Fixed Frame`.
   - Gõ hoặc chọn: `odom` (nếu kiểm tra di chuyển vi sai) hoặc `map` (nếu đang chạy bản đồ SLAM/Nav2) hoặc `base_link` (nếu xem mô hình robot tại chỗ).

2. **Thêm mô hình 3D của Robot (RobotModel):**
   - Nhấn nút **Add** ở góc dưới bên trái khung Displays.
   - Chọn mục **RobotModel** $\rightarrow$ nhấn **OK**.
   - Tại dòng `Description Topic`, đảm bảo chọn `/robot_description`. Toàn bộ thân xe, bánh xe và cụm cổ Pan/Tilt của robot sẽ hiển thị dạng 3D.

3. **Thêm hệ trục tọa độ các khớp servo (TF):**
   - Nhấn **Add** $\rightarrow$ chọn **TF** $\rightarrow$ nhấn **OK**.
   - Bạn sẽ nhìn thấy các trục tọa độ đỏ (X), xanh lá (Y), xanh dương (Z) của `base_link`, `head_pan_link`, `head_tilt_link` và `laser_frame`.

4. **Thêm cảm biến khoảng cách LiDAR (LaserScan):**
   - Nhấn **Add** $\rightarrow$ chọn **LaserScan** $\rightarrow$ nhấn **OK**.
   - Mở rộng mục `LaserScan` vừa thêm:
     - Dòng `Topic`: chọn `/scan`.
     - Dòng `Size (m)`: đổi thành `0.05`.
     - Dòng `Color Transformer`: chọn `FlatColor` (màu đỏ hoặc vàng).
   - Trên màn hình 3D sẽ xuất hiện vòng quét các chấm màu thể hiện chướng ngại vật xung quanh robot.

5. **Thêm Bản đồ 2D (Map):**
   - Nhấn **Add** $\rightarrow$ chọn **Map** $\rightarrow$ nhấn **OK**.
   - Dòng `Topic`: chọn `/map`. Bản đồ phòng hoặc khuôn viên trường sẽ hiện ra dưới sàn robot.

6. **Hiển thị mục tiêu dẫn đường Nav2 (Goal Pose):**
   - Nhấn **Add** $\rightarrow$ chọn **Pose** $\rightarrow$ đặt Topic là `/goal_pose`.
   - Khi có lệnh dẫn đường từ Web UI gửi sang, một mũi tên xanh lá cây sẽ xuất hiện chỉ hướng đến điểm đích trên bản đồ.

---

## 4. HƯỚNG DẪN CHI TIẾT 5 TAB CHỨC NĂNG TRÊN WEB UI (PORT 8085)

Mở trình duyệt truy cập: **`http://localhost:8085`**

---

### Tab 1: Đối thoại Đa ngôn ngữ & 9Router AI Gateway
Trung tâm giao tiếp người - máy thông minh, tích hợp RAG khuôn viên trường và mô hình LLM `gh/gpt-4o-mini`:

- **Khung Chat & Thu âm giọng nói:**
  - Nhập tin nhắn vào ô văn bản hoặc nhấn biểu tượng Micro để nói.
  - Hệ thống tự động nhận diện 5 thứ tiếng: **Việt (vi), Anh (en), Trung (zh), Hàn (ko), Nhật (ja)**.
- **Tính năng tra cứu khuôn viên trường (Campus RAG Lookup):**
  - Không sử dụng câu trả lời đóng khung máy móc. Hệ thống trích xuất dữ liệu thực tế từ `campus_kb.py` và đưa vào mô hình AI để trả lời tự nhiên, ngắn gọn (2-3 câu).
  - *Bộ câu hỏi mẫu để thử nghiệm:*
    - *"Thư viện trường nằm ở đâu và mở cửa đến mấy giờ?"*
    - *"宿舍门禁时间是几点？" (Giờ giới nghiêm ký túc xá là mấy giờ?)*
    - *"Học phí nộp qua những cổng thanh toán nào?"*
    - *"Phòng Công tác Sinh viên nằm ở phòng nào toà nhà A2?"*
    - *"Where can I find international student support?"*
- **Lựa chọn Giọng đọc Neural HD (Voice Profiles):**
  - Danh sách giọng đọc:
    - `Adam Việt`: Giọng Nam trầm ấm, phong cách podcast/review.
    - `Thanh Huyền`: Giọng Nữ Studio độc quyền, truyền cảm, tự nhiên.
    - `Lumi Sweetheart`: Giọng Nữ ngọt ngào độc quyền của Robot Lumi.
    - `Chị Google`: Giọng đọc quốc dân tổng hợp nhanh.
    - `Minh Quân`: Giọng Nam đĩnh đạc, chuẩn phát âm mô phạm.
    - `Nam Review Phim`: Dẫn chuyện kịch tính, nhấn nhá điện ảnh.
- **Thanh trượt Tốc độ & Cao độ:**
  - Tốc độ đọc: Điều chỉnh từ `0.8x` đến `1.5x`.
  - Cao độ: Nâng hoặc hạ tone giọng đọc từ `-5Hz` đến `+5Hz`.

---

### Tab 2: Bàn điều khiển Cơ điện tử & Cử chỉ Hành vi
Cung cấp khả năng vận hành chuyển động vật lý, tự hành né vật cản và thị giác máy tính của robot:

- **1. Bàn điều khiển Di chuyển Bánh xe (Mobile Base Teleop):**
  - Các nút D-Pad: **TIẾN, LÙI, TRÁI, PHẢI, DỪNG**.
  - Hỗ trợ phím tắt bàn phím: `W / S / A / D` hoặc cụm 4 phím mũi tên, phím `Space` phanh dừng khẩn cấp.
  - Thanh trượt điều chỉnh tốc độ: từ $0.05\text{ m/s}$ đến $0.50\text{ m/s}$ (mặc định $0.20\text{ m/s}$).
  - Tự động xuất lệnh vận tốc `geometry_msgs/msg/Twist` sang topic `/cmd_vel` trên ROS 2.

- **2. Tự hành Tránh Vật cản Sector-Min & Điều phối Arbiter:**
  - **Nút bật/tắt Tự hành:** Chuyển đổi giữa chế độ Thủ công (`MANUAL_TELEOP`) và Tự hành né vật cản (`AUTONOMOUS_SECTOR_MIN`).
  - **Nút dừng khẩn cấp:** `🛑 E-STOP KHẨN CẤP` triệt tiêu mọi vận tốc tức thì trong $\le 100\text{ms}$.
  - **HUD Khoảng cách 3 vùng thời gian thực:**
    - `Trước mặt`: Khoảng cách tới vật cản trực diện $D_{\text{trước}}$.
    - `Bên Trái`: Khoảng cách bên trái $D_{\text{trái}}$.
    - `Bên Phải`: Khoảng cách bên phải $D_{\text{phải}}$.
    - `Thanh trạng thái thuật toán`:
      - 🟢 `FORWARD_SAFE`: Tiến thẳng an toàn ($D_{\text{trước}} \ge 0.60\text{m}$).
      - ⚠️ `DECEL_AND_AVOID`: Giảm tốc $50\%$ và bẻ lái né vật cản ($0.35\text{m} \le D_{\text{trước}} < 0.60\text{m}$).
      - 🛑 `STOP_AND_SPIN`: Phanh dừng xoay tại chỗ ($D_{\text{trước}} < 0.35\text{m}$).
  - **Thanh trượt cấu hình tham số an toàn:**
    - `Khoảng cách an toàn (Safe Distance)`: $0.40\text{m} - 1.20\text{m}$ (Mặc định: $0.60\text{m}$).
    - `Khoảng cách phanh (Stop Distance)`: $0.20\text{m} - 0.60\text{m}$ (Mặc định: $0.35\text{m}$).

- **3. Dẫn đường Khuôn viên Trường (Campus Tour & Nav2):**
  - Danh mục các điểm đến chuẩn của trường:
    - **Thư viện Trường (Tòa C):** Tọa độ $(X=1.5, Y=1.2)$.
    - **Phòng Đào tạo (Tòa A2):** Tọa độ $(X=-2.0, Y=2.0)$.
    - **Phòng Công tác Sinh viên (Tòa A2):** Tọa độ $(X=-1.5, Y=-1.8)$.
    - **Sảnh Đón tiếp Trung tâm:** Tọa độ $(X=0.0, Y=0.0)$.
  - Nhấp chọn điểm đến: Robot tự động xuất mục tiêu sang `/robot/nav_goal`, lập quỹ đạo và tự động bẻ lái né tránh chướng ngại vật trong RViz2.

- **4. Thị giác Máy tính Bám Khuôn mặt (Face Tracking):**
  - **Nút bật/tắt:** `BẬT CAMERA BÁM MẶT`.
  - Khung camera giả lập nhận diện khuôn mặt (Bounding Box xanh).
  - Tự động điều khiển 2 góc servo Pan/Tilt bám theo tọa độ $(X, Y)$ của người đối diện.

- **5. Điều khiển Servo cơ cấu đầu Pan / Tilt:**
  - `Góc Pan (Xoay ngang)`: $0^\circ$ (quay hết sang phải) $\rightarrow$ $90^\circ$ (nhìn thẳng) $\rightarrow$ $180^\circ$ (quay hết sang trái).
  - `Góc Tilt (Gật dọc)`: $45^\circ$ (ngước nhìn lên trần) $\rightarrow$ $90^\circ$ (nhìn thẳng) $\rightarrow$ $135^\circ$ (cúi nhìn xuống sàn).
  - Nút **"Về vị trí cân bằng 90° / 90°"**.

- **6. Kịch bản Cử chỉ Thân thể (Embodied Motion Choreography):**
  - `BOW_GREETING`: Robot cúi đầu chào trang trọng khi đón khách.
  - `THINKING_NOD`: Gật gù suy ngẫm trong khi tra cứu dữ liệu.
  - `VICTORY_CELEBRATION`: Nghiêng đầu phấn khởi khi người học làm đúng.
  - `EMPATHIC_LISTENING`: Nghiêng đầu thấu cảm khi lắng nghe chia sẻ.


---

### Tab 3: Giám sát Phần cứng & Đo lường Từ xa (HUD Studio)
Theo dõi hiệu năng kỹ thuật và độ trễ toàn hệ thống theo thời gian thực:

- **HUD Studio Waveform:**
  - Khung hiển thị sóng âm thanh động (Audio-Reactive), dao động nhấp nháy chính xác theo biên độ giọng đọc phát ra từ loa.
- **Đồng hồ đo độ trễ 4 giai đoạn (Latency Breakdown):**
  - `NLU Latency`: Độ trễ phân loại ý định (chuẩn thiết kế $\le 50ms$).
  - `LLM/RAG Latency`: Thời gian xử lý của 9Router AI Proxy qua mô hình GPT-4o-mini.
  - `TTS Latency`: Thời gian tổng hợp và truyền phát âm thanh.
  - `Total Round-Trip`: Tổng chu trình từ lúc người nói kết thúc câu đến khi robot phát âm thanh.
- **Trạng thái Kết nối Trực tiếp (Live Badges):**
  - `WebSocket rosbridge`: Màu xanh lục báo hiệu kết nối ổn định với `ws://localhost:9090`.
  - `9Router AI Gateway`: Báo hiệu trạng thái sẵn sàng của proxy cổng `20128`.
  - `Heartbeat Monitor`: Nhịp tim kiểm tra tính toàn vẹn hệ thống mỗi giây.

---

### Tab 4: Cấu hình Nóng & Quản trị Hệ thống
Cho phép tinh chỉnh thông số hoạt động mà không cần dừng máy chủ:

- **Bộ biên tập Tệp cấu hình (Config File Editor):**
  - `dialogue_rules.yaml`: Quy tắc ưu tiên câu thoại, chế độ sư phạm, ngưỡng điểm tự tin.
  - `hardware_pins.yaml`: Khai báo cổng COM, chân điều khiển động cơ servo, tham số I2C/UART.
- **Cơ chế Hot-Reload:**
  - Nhấn nút **Lưu cấu hình** $\rightarrow$ Hệ thống lập tức nạp tham số mới vào bộ nhớ mà không làm ngắt phiên tương tác.
- **Bảo mật và Tự động Sao lưu:**
  - Yêu cầu Header Token: `X-Robot-Token: lumi_station_secret_2026`.
  - Hệ thống tự động tạo tệp dự phòng `.bak` (ví dụ `dialogue_rules.yaml.bak`) trước khi ghi đè dữ liệu mới.

---

### Tab 5: Chẩn đoán & Luyện phát âm Ngữ âm học
Công cụ sư phạm chuyên sâu hỗ trợ phát âm chuẩn:

- **Nhận diện lỗi âm vị học tự động:**
  - Bắt lỗi ngọng phụ âm đầu Tiếng Việt: **Lẫn lộn L / N** (ví dụ: nói *"lói chuyện"* thay vì *"nói chuyện"*), **Lẫn lộn R / D** (ví dụ: *"dõ dàng"* thay vì *"rõ ràng"*).
  - Bắt lỗi phụ âm vô thanh Tiếng Anh: `/θ/` (ví dụ: nói *"I sink"* thay vì *"I think"*).
  - Bắt lỗi ngắt âm Sokuon Tiếng Nhật: (ví dụ: nói *"kite"* thay vì *"kitte"*).
  - Bắt lỗi lặp từ ngữ, ngập ngừng mất tự tin khi nói.
- **Thẻ Hướng dẫn Sửa lỗi Khẩu hình:**
  - Hiển thị vị trí đặt đầu lưỡi, độ mở vòm họng và nút phát âm thanh mẫu chuẩn để người học thực hành lại.

---

## 5. KỊCH BẢN PHỐI HỢP THỰC TẾ: WEB UI + 9ROUTER AI + RVIZ2

Kịch bản chứng minh tính tích hợp giữa AI tạo sinh và điều khiển robot vật lý:

1. **Bước 1:** Khởi chạy RViz2 trong WSL2:
   ```bash
   wsl -d Ubuntu-22.04 -u nguyendiu
   source /opt/ros/humble/setup.bash
   rviz2 -d /mnt/c/Users/"NGUYEN DIU"/Downloads/robot-lumi-ui/rviz/tb3_rviz_config.rviz
   ```
2. **Bước 2:** Mở trình duyệt Web UI tại `http://localhost:8085` (chọn Tab 1).
3. **Bước 3:** Hỏi robot: *"Lumi ơi, thư viện trường nằm ở đâu vậy?"*
4. **Bước 4: Quan sát phản xạ đồng thời trên hệ thống:**
   - **9Router AI (Port 20128):** Tự động truy vấn dữ liệu từ `campus_kb.py` và sinh câu trả lời tự nhiên: *"Thư viện trường nằm tại Tòa nhà Thư viện trung tâm, Khối nhà T..."*.
   - **Web UI (Port 8085):** Phát âm thanh giọng đọc qua loa, đồng thời biểu đồ sóng âm HUD Studio dao động theo lời nói.
   - **Cầu nối ROS 2:** Web Server tự động phát lệnh `NAV_GOAL` tọa độ `x: 12.5, y: 0.0` qua WebSocket `ws://localhost:9090` vào topic `/goal_pose`.
   - **Màn hình RViz2:** Mũi tên mục tiêu màu xanh lá cây xuất hiện ngay tại vị trí Thư viện trên bản đồ, bộ lập tuyến Nav2 vẽ đường đi và mô hình 3D Robot Lumi bắt đầu chuyển động.

---

## 6. XỬ LÝ SỰ CỐ & CÂU LỆNH KIỂM TRA HỆ THỐNG

### 6.1. Kiểm tra trạng thái các cổng mạng trên Windows
Mở PowerShell gõ:
```powershell
netstat -ano | findstr "8085 20128 9090 3000"
```
*Trạng thái chuẩn:*
- `0.0.0.0:8085` -> LISTENING (Web Server)
- `0.0.0.0:20128` -> LISTENING (9Router AI)
- `0.0.0.0:9090` -> LISTENING (rosbridge WebSocket trong WSL)
- `0.0.0.0:3000` -> LISTENING (Scira AI)

### 6.2. Dừng tiến trình chiếm dụng cổng bị treo trên Windows
Nếu một cổng báo lỗi `Address already in use`, lấy mã PID ở cột cuối cùng lệnh `netstat` và chạy:
```powershell
taskkill /PID <PID_NUMBER> /F
```

### 6.3. Khởi động lại dịch vụ 9Router nếu mất kết nối AI
```cmd
cmd /c 9router -n --skip-update -l
```

### 6.4. Kiểm tra toàn bộ Unit Test của hệ thống
Tại thư mục gốc dự án trên Windows, chạy:
```cmd
pytest tests/test_thesis_modules.py tests/test_ai_navigation_upgrade.py
```
*Kết quả chuẩn: `12 passed in 0.30s [100%]`.*

---

## 7. HỆ THỐNG TRÍ TUỆ HỌC TĂNG CƯỜNG (RL) & DẪN ĐƯỜNG ĐA PHƯƠNG THỨC NÂNG CẤP

Hệ thống được nâng cấp toàn diện thuật toán Trí tuệ Nhân tạo kết hợp giữa Học tăng cường (Reinforcement Learning) và Xử lý ngôn ngữ tự nhiên đa ngữ (Multimodal LLM-to-Motion Pipeline):

### 7.1. Thuật toán Tự thích nghi Học tăng cường (Online Adaptive APF + Memory)
1. **Hàm phần thưởng thời gian thực (Real-time Reward Function)**:
   - Điểm tiến trình mục tiêu: $R_{progress} = +3.0 \times (D_{prev} - D_{goal})$.
   - Điểm an toàn hành lang: $+0.05$ khi khoảng cách LiDAR $> 0.50\text{m}$, phạt $-0.25$ khi vi phạm vùng an toàn $< 0.35\text{m}$.
   - Điểm mượt mà động cơ: $+0.03$ khi góc quay lái $|\omega| < 0.35\text{ rad/s}$ và vận tốc $v > 0.12\text{ m/s}$.
   - Thưởng lớn hoàn thành mục tiêu: $+50.0$ điểm khi robot cập bến đích thành công.
   - Các chỉ số được xuất bản trực tiếp qua topic `/robot/rl_reward` (`Float32`) và `/robot/learning_stats` (`String` JSON).

2. **Tự thích ứng địa hình phức tạp**:
   - Khi đi qua hành lang hẹp zíc zắc Slalom ($0.70\text{m}$): Hệ thống tự động giảm hệ số đẩy $k_{rep}$ xuống $60\%$ để triệt tiêu dao động lắc lư (ping-pong effect).
   - Khi người đi bộ di động cắt ngang hoặc đối đầu: Hệ số $k_{rep}$ tự động tăng vọt $155\%$ và mở rộng bán kính cảnh giác lên $1.25\text{m}$ để né tránh chủ động.

3. **Bộ nhớ kinh nghiệm né bẫy chữ U (Preemptive Trap Avoidance)**:
   - Khi phát hiện bẫy chữ U (Deadlock Local Minima), robot tự lưu tọa độ vào `trap_memory`.
   - Ở các tập di chuyển tiếp theo hoặc khi tiến gần tọa độ bẫy trong bán kính $1.9\text{m}$, robot tự sinh Vector lực tiếp tuyến $\vec{F}_{bias}$ (Mũi tên Xanh ngọc Cyan trên RViz2) để vòng tránh miệng bẫy từ xa, không bao giờ rơi vào ngõ cụt lần thứ hai.

### 7.2. Trực quan hóa 3D HUD & 4 Vector Lực trên RViz2
Quan sát robot di chuyển trên màn hình RViz2, bạn sẽ thấy:
- **Bảng HUD 3D Hologram nổi trên đầu robot**:
  - `Tập # (Episode)` và `Tổng điểm thưởng RL (Reward)` theo thời gian thực.
  - `Tên mục tiêu dẫn đường` và `Khoảng cách còn lại (D_Goal)`.
  - `Chế độ lái` (`APF_GOAL_SEEKING`, `WALL_FOLLOW_ESCAPE`, `GOAL_REACHED`).
  - `Hệ số K_rep` và `Số tọa độ bẫy đã ghi nhớ`.
- **4 Mũi tên Vector Lực thông minh**:
  - Mũi tên Xanh lá cây ($\vec{F}_{att}$): Lực hút hướng về đích đến.
  - Mũi tên Đỏ ($\vec{F}_{rep}$): Lực đẩy thích nghi tránh xa vật cản.
  - Mũi tên Xanh ngọc Cyan ($\vec{F}_{bias}$): Lực né bẫy kinh nghiệm đã học.
  - Mũi tên Vàng ($\vec{F}_{net}$): Hợp lực vector lái động cơ vi sai thực tế.

### 7.3. Pipeline Đa phương thức: Giọng nói / Chat -> Điều hướng Tự hành
Bất kỳ khi nào người dùng ra lệnh bằng lời nói hoặc tin nhắn:
- Ví dụ: *"Dẫn tôi đến thư viện"*, *"Chỉ đường đến phòng đào tạo"*, *"Take me to the AI lab"*, *"带我去图书馆"*.
- Hệ thống thực hiện đồng thời:
  1. **Bộ não AI (`intelligence.py`)**: Phân loại ý định `campus_navigation`, trích xuất tọa độ mục tiêu từ `campus_kb.py`, trả về hành động `NAV_GOAL`.
  2. **Tổng hợp Giọng nói (`Edge-TTS`)**: Robot cất tiếng nói tự nhiên, ấm áp hướng dẫn người dùng đi theo.
  3. **Biểu cảm Gương mặt**: Mắt chuyển sang biểu cảm vui tươi và tán thưởng (`praising` / `happy`).
  4. **Tự hành Di chuyển**: Tọa độ được phát lập tức sang ROS 2 topic `/robot/nav_goal`, robot bắt đầu lăn bánh dẫn đường trên RViz2 và giao diện Web UI hiển thị tiến trình `%` theo thời gian thực.

---
*Tài liệu kỹ thuật chính thức — Hệ thống Robot Lumi v2.2.0 (Cập nhật tháng 10/2026).*
