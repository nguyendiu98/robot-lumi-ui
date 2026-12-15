#!/usr/bin/env python3
"""
Mô-đun điều khiển 6 trạng thái biểu cảm tương tác trên màn hình LCD 7 inch (robot_expression_ui.py)
và đồng bộ vòng đèn LED RGB 12 bóng ReSpeaker APA102 qua bus SPI.
Được mô tả tại Mục 2.7.2, Hình 2.9 và Phụ lục A của Báo cáo Đồ án.
Sinh viên thực hiện: Nguyễn Văn Dịu (Lớp 2624CNT01) – GVHD: ThS. Hoàng Ngọc Hưng.
Khoa Công nghệ Thông tin – Trường Cao đẳng Công nghệ Bách khoa Hà Nội (10/2026).
"""
import time
import math
from typing import Dict, Any, Tuple, Optional

# Kiểm tra thư viện đồ họa Tkinter
try:
    import tkinter as tk
    from tkinter import ttk
    HAS_TKINTER = True
except ImportError:
    HAS_TKINTER = False

# Danh mục 6 trạng thái biểu cảm chuẩn mực kỹ thuật theo Mục 2.7.2
EXPRESSION_PROFILES = {
    "IdleSafe": {
        "code": "IdleSafe",
        "name_vi": "Di chuyển thông thoáng / Sẵn sàng",
        "name_en": "Idle Safe Navigation",
        "color_hex": "#38BDF8",       # Xanh dương thanh bình
        "mouth_shape": "smile_gentle",
        "eyes_shape": "round_calm",
        "desc": "Robot di chuyển thông thoáng, khoảng cách phía trước an toàn (>= 0.60 m)"
    },
    "Listening": {
        "code": "Listening",
        "name_vi": "Đang lắng nghe tiếng nói",
        "name_en": "Listening to Speech / VAD",
        "color_hex": "#4ADE80",       # Xanh lá cây tươi sáng
        "mouth_shape": "neutral_open",
        "eyes_shape": "wide_curious",
        "desc": "Cụm 4-mic ReSpeaker phát hiện hoạt động giọng nói (VAD active)"
    },
    "Thinking": {
        "code": "Thinking",
        "name_vi": "Tính toán bẻ lái né vật cản",
        "name_en": "Obstacle Avoidance Planning",
        "color_hex": "#FACC15",       # Vàng cảnh báo
        "mouth_shape": "wavy_thinking",
        "eyes_shape": "squint_calculating",
        "desc": "Vật cản vào vùng cảnh báo (0.35 m <= front < 0.60 m), Sector-Min đang chọn hướng né"
    },
    "Speaking": {
        "code": "Speaking",
        "name_vi": "Đang phát âm phản hồi",
        "name_en": "TTS Speech Streaming Out",
        "color_hex": "#F472B6",       # Hồng năng động
        "mouth_shape": "speaking_sync",
        "eyes_shape": "sparkle_happy",
        "desc": "Đang truyền luồng âm thanh Piper Neural TTS ra mạch loa I2S MAX98357A"
    },
    "Encouraging": {
        "code": "Encouraging",
        "name_vi": "Né vật cản thành công / Khích lệ",
        "name_en": "Maneuver Completed / Encouraging",
        "color_hex": "#22C55E",       # Xanh lục thành công
        "mouth_shape": "big_smile",
        "eyes_shape": "happy_arc",
        "desc": "Đã điều hướng an toàn qua chướng ngại vật hoặc hoàn thành lượt tương tác"
    },
    "StopWarning": {
        "code": "StopWarning",
        "name_vi": "Cảnh báo dừng khẩn cấp!",
        "name_en": "Emergency Obstacle Warning",
        "color_hex": "#EF4444",       # Đỏ rực nguy hiểm
        "mouth_shape": "flat_alarm",
        "eyes_shape": "cross_warning",
        "desc": "Vật cản vào ngưỡng nguy hiểm (< 0.35 m) hoặc kích hoạt E-Stop phanh khẩn cấp"
    }
}


class ReSpeakerLedRingDriver:
    """Trình điều khiển vòng 12 đèn LED RGB APA102 trên cụm micro ReSpeaker 4-Mic."""
    def __init__(self, num_leds: int = 12, enable_hardware: bool = False):
        self.num_leds = num_leds
        self.current_color = "#38BDF8"
        self.is_hardware_available = False
        self.spi = None
        if enable_hardware:
            self._open_spi()

    def _open_spi(self):
        try:
            import spidev
            self.spi = spidev.SpiDev()
            self.spi.open(0, 0)
            self.spi.max_speed_hz = 8000000
            self.is_hardware_available = True
        except Exception:
            self.spi = None
            self.is_hardware_available = False

    def close(self):
        if self.spi is not None:
            try:
                self.spi.close()
            except Exception:
                pass
            self.spi = None
            self.is_hardware_available = False

    def set_ring_color(self, hex_color: str):
        raw = str(hex_color or "").strip()
        h = raw.lstrip('#')
        if len(h) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in h):
            raw = self.current_color
            h = raw.lstrip('#')
        else:
            raw = f"#{h.upper()}"
            self.current_color = raw
        if self.is_hardware_available and self.spi:
            try:
                r, g, b = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
                # Giao thức APA102: 4 bytes start (0x00), mỗi LED 4 bytes (0xE0 | brightness, B, G, R), 4 bytes end (0xFF)
                frame = [0x00, 0x00, 0x00, 0x00]
                for _ in range(self.num_leds):
                    frame.extend([0xEF, b, g, r])
                frame.extend([0xFF, 0xFF, 0xFF, 0xFF])
                self.spi.writebytes(frame)
            except Exception:
                pass

        return {
            "num_leds": self.num_leds,
            "hex_color": self.current_color,
            "hardware_applied": self.is_hardware_available
        }


class RobotExpressionEngine:
    """Bộ điều phối 6 trạng thái biểu cảm màn hình LCD 7 inch (1024x600 px) và LED RGB."""
    def __init__(self, enable_hardware_led: bool = False):
        self.led_driver = ReSpeakerLedRingDriver(num_leds=12, enable_hardware=enable_hardware_led)
        self.current_state = "IdleSafe"
        self.subtitle_en = "Robot system ready. Obstacle avoidance active."
        self.subtitle_vi = "Hệ thống sẵn sàng. Chế độ tránh vật cản đang hoạt động."
        self.target_fps = 60

    def update_expression(self, front_dist: float, voice_state: str = "IDLE",
                          nav_completed: bool = False,
                          custom_en: str = None, custom_vi: str = None) -> Dict[str, Any]:
        """
        Hàm logic ánh xạ đầy đủ cả 6 trạng thái biểu cảm chuẩn theo Mục 2.7.2:
        - front_dist không hợp lệ (NaN) hoặc < 0.35m -> StopWarning (#EF4444)
        - front_dist < 0.60m -> Thinking (#FACC15)
        - voice_state == "Speaking" -> Speaking (#F472B6)
        - voice_state == "Listening" -> Listening (#4ADE80)
        - nav_completed -> Encouraging (#22C55E)
        - ngược lại -> IdleSafe (#38BDF8)
        """
        vs = str(voice_state or "IDLE").strip().lower()
        is_invalid_dist = True
        dist = 0.0
        if front_dist is not None and not isinstance(front_dist, bool):
            try:
                d_val = float(front_dist)
                if math.isfinite(d_val) and d_val >= 0.0:
                    dist = d_val
                    is_invalid_dist = False
            except (TypeError, ValueError):
                is_invalid_dist = True

        if is_invalid_dist or dist < 0.35:
            state = "StopWarning"
            led_hex = "#EF4444"
            def_en = "Warning! Obstacle detected ahead (< 0.35m). Emergency stop engaged."
            def_vi = "Cảnh báo! Có vật cản nguy hiểm phía trước (< 0.35m). Đã dừng an toàn."
        elif dist < 0.60:
            state = "Thinking"
            led_hex = "#FACC15"
            def_en = f"Obstacle approaching ({dist:.2f}m). Computing avoidance path."
            def_vi = f"Phát hiện vật cản ở cự ly {dist:.2f}m. Đang tính toán bẻ lái."
        elif vs in ("speaking", "speak"):
            state = "Speaking"
            led_hex = "#F472B6"
            def_en = custom_en or "Streaming speech response via Piper Neural TTS..."
            def_vi = custom_vi or "Đang phát âm phản hồi qua loa nhúng I2S MAX98357A..."
        elif vs in ("listening", "listen"):
            state = "Listening"
            led_hex = "#4ADE80"
            def_en = "Listening to voice input via ReSpeaker 4-Mic Array..."
            def_vi = "Đang lắng nghe tiếng nói qua cụm micro ReSpeaker lọc nhiễu VAD..."
        elif nav_completed:
            state = "Encouraging"
            led_hex = "#22C55E"
            def_en = "Obstacle successfully avoided! Path is completely clear."
            def_vi = "Đã né vật cản an toàn! Cung đường di chuyển hoàn toàn thông thoáng."
        else:
            state = "IdleSafe"
            led_hex = "#38BDF8"
            def_en = "Path clear. Cruising safely at standard speed."
            def_vi = "Cung đường thông thoáng. Robot đang di chuyển ổn định."

        self.current_state = state
        self.subtitle_en = custom_en or def_en
        self.subtitle_vi = custom_vi or def_vi
        self.led_driver.set_ring_color(led_hex)

        profile = EXPRESSION_PROFILES.get(state, EXPRESSION_PROFILES["IdleSafe"])
        return {
            "state": state,
            "profile": profile,
            "led_hex": led_hex,
            "led_ring_count": 12,
            "subtitle_en": self.subtitle_en,
            "subtitle_vi": self.subtitle_vi,
            "target_fps": self.target_fps,
            "lcd_resolution": "1024x600 px (7 inch IPS LCD)"
        }

    def set_explicit_state(self, state_name: str, sub_en: str = None, sub_vi: str = None) -> Dict[str, Any]:
        """Cưỡng bức trạng thái biểu cảm trực tiếp và tự đồng bộ phụ đề chuẩn theo hồ sơ."""
        if state_name not in EXPRESSION_PROFILES:
            state_name = "IdleSafe"
        profile = EXPRESSION_PROFILES[state_name]
        self.current_state = state_name
        self.led_driver.set_ring_color(profile["color_hex"])
        self.subtitle_en = sub_en if sub_en else profile["name_en"]
        self.subtitle_vi = sub_vi if sub_vi else f"{profile['name_vi']} — {profile['desc']}"
        return {
            "state": state_name,
            "profile": profile,
            "led_hex": profile["color_hex"],
            "led_ring_count": 12,
            "subtitle_en": self.subtitle_en,
            "subtitle_vi": self.subtitle_vi,
            "target_fps": self.target_fps
        }

    def set_expression(self, state_name: str, subtitle_en: str = None, subtitle_vi: str = None) -> Dict[str, Any]:
        """Alias chuẩn hóa dùng làm cầu nối (ui_bridge) cho PiperEmbeddedSpeaker và các node ROS."""
        return self.set_explicit_state(state_name, sub_en=subtitle_en, sub_vi=subtitle_vi)

    def close(self):
        self.led_driver.close()


GLOBAL_EXPRESSION_ENGINE = RobotExpressionEngine(enable_hardware_led=False)


class RobotExpressionCanvasGUI:
    """Màn hình biểu cảm đồ họa động 60 FPS chuẩn LCD 7 inch (1024x600 px)."""
    def __init__(self, root, engine: RobotExpressionEngine):
        self.root = root
        self.engine = engine

        self.root.title("ROBOT EXPRESSION UI (LCD 7 INCH 1024x600 - 60 FPS)")
        self.root.geometry("1024x600")
        self.root.configure(bg="#0B0F19")

        self.anim_step = 0
        self.blink_countdown = 120
        self.is_blinking = False

        self._build_ui()
        self._animate()

    def _build_ui(self):
        # Thanh chỉ số trên đỉnh (LED Ring visualizer + Tên trạng thái)
        top_bar = tk.Frame(self.root, bg="#111827", height=50)
        top_bar.pack(fill="x")

        self.lbl_title = tk.Label(
            top_bar, text="ROBOT EXPRESSION SYSTEM", font=("Segoe UI", 11, "bold"),
            fg="#94A3B8", bg="#111827"
        )
        self.lbl_title.pack(side="left", padx=15, pady=8)

        # 12 bóng LED RGB mô phỏng ReSpeaker
        self.led_canvas = tk.Canvas(top_bar, width=280, height=35, bg="#111827", highlightthickness=0)
        self.led_canvas.pack(side="right", padx=15)
        self.led_items = []
        for i in range(12):
            x = 15 + i * 22
            item = self.led_canvas.create_oval(x, 10, x + 14, 24, fill="#38BDF8", outline="#1E293B", width=1)
            self.led_items.append(item)

        # Canvas vẽ khuôn mặt (Mắt + Miệng động)
        self.face_canvas = tk.Canvas(self.root, bg="#0B0F19", highlightthickness=0)
        self.face_canvas.pack(fill="both", expand=True)

        # Khung phụ đề song ngữ dưới đáy
        bot_bar = tk.Frame(self.root, bg="#111827", height=110)
        bot_bar.pack(fill="x", side="bottom")

        # Nút chuyển 6 biểu cảm để demo kiểm thử trực quan
        btn_row = tk.Frame(bot_bar, bg="#111827")
        btn_row.pack(fill="x", padx=10, pady=(6, 2))

        states = [
            ("1. IdleSafe", "IdleSafe", "#38BDF8"),
            ("2. Listening", "Listening", "#4ADE80"),
            ("3. Thinking", "Thinking", "#FACC15"),
            ("4. Speaking", "Speaking", "#F472B6"),
            ("5. Encouraging", "Encouraging", "#22C55E"),
            ("6. StopWarning", "StopWarning", "#EF4444"),
        ]
        for title, s_code, col in states:
            b = tk.Button(
                btn_row, text=title, font=("Segoe UI", 8, "bold"),
                bg="#1E293B", fg=col, activebackground=col, activeforeground="#000000",
                relief="flat", cursor="hand2", padx=6, pady=3,
                command=lambda sc=s_code: self.switch_state(sc)
            )
            b.pack(side="left", expand=True, fill="x", padx=2)

        self.lbl_sub_vi = tk.Label(
            bot_bar, text=self.engine.subtitle_vi, font=("Segoe UI", 11, "bold"),
            fg="#F8FAFC", bg="#111827"
        )
        self.lbl_sub_vi.pack(pady=(2, 0))

        self.lbl_sub_en = tk.Label(
            bot_bar, text=self.engine.subtitle_en, font=("Segoe UI", 9, "italic"),
            fg="#94A3B8", bg="#111827"
        )
        self.lbl_sub_en.pack(pady=(0, 6))

    def switch_state(self, state_name: str):
        res = self.engine.set_explicit_state(state_name)
        self.lbl_sub_vi.config(text=res["subtitle_vi"])
        self.lbl_sub_en.config(text=res["subtitle_en"])
        # Cập nhật màu 12 bóng LED
        for item in self.led_items:
            self.led_canvas.itemconfig(item, fill=res["led_hex"])

    def _animate(self):
        self.anim_step += 1
        self.face_canvas.delete("all")

        w = self.face_canvas.winfo_width()
        h = self.face_canvas.winfo_height()
        if w <= 10 or h <= 10:
            w, h = 1024, 440
        cx, cy = w // 2, h // 2 - 10

        st = self.engine.current_state
        prof = EXPRESSION_PROFILES.get(st, EXPRESSION_PROFILES["IdleSafe"])
        col = prof["color_hex"]

        # Xử lý nháy mắt tự nhiên
        self.blink_countdown -= 1
        if self.blink_countdown <= 0:
            self.is_blinking = True
            if self.blink_countdown <= -6:
                self.is_blinking = False
                self.blink_countdown = 180  # Mỗi ~3 giây nháy mắt một lần

        # Tọa độ 2 mắt
        eye_spacing = 160
        left_eye_cx = cx - eye_spacing
        right_eye_cx = cx + eye_spacing
        eye_cy = cy - 40
        eye_rx, eye_ry = 65, 75

        # Hiệu ứng nảy mắt nhẹ theo nhịp
        bounce = int(math.sin(self.anim_step * 0.1) * 4)

        if self.is_blinking:
            # Nhắm mắt thành đường cong hẹp
            self.face_canvas.create_line(left_eye_cx - eye_rx, eye_cy + bounce, left_eye_cx + eye_rx, eye_cy + bounce, fill=col, width=8, capstyle="round")
            self.face_canvas.create_line(right_eye_cx - eye_rx, eye_cy + bounce, right_eye_cx + eye_rx, eye_cy + bounce, fill=col, width=8, capstyle="round")
        else:
            if st == "StopWarning":
                # Mắt dấu X cảnh báo nguy hiểm
                size = 50
                for ecx in (left_eye_cx, right_eye_cx):
                    self.face_canvas.create_line(ecx - size, eye_cy - size + bounce, ecx + size, eye_cy + size + bounce, fill=col, width=12, capstyle="round")
                    self.face_canvas.create_line(ecx - size, eye_cy + size + bounce, ecx + size, eye_cy - size + bounce, fill=col, width=12, capstyle="round")
            elif st == "Thinking":
                # Mắt nheo tính toán
                self.face_canvas.create_oval(left_eye_cx - eye_rx, eye_cy - 20 + bounce, left_eye_cx + eye_rx, eye_cy + 25 + bounce, fill=col, outline="")
                self.face_canvas.create_oval(right_eye_cx - eye_rx, eye_cy - 40 + bounce, right_eye_cx + eye_rx, eye_cy + 40 + bounce, fill=col, outline="")
            elif st == "Encouraging":
                # Mắt cười híp hình vòng cung ngược (vui sướng)
                self.face_canvas.create_arc(left_eye_cx - eye_rx, eye_cy - eye_ry + bounce, left_eye_cx + eye_rx, eye_cy + eye_ry + bounce, start=30, extent=120, style="arc", outline=col, width=14)
                self.face_canvas.create_arc(right_eye_cx - eye_rx, eye_cy - eye_ry + bounce, right_eye_cx + eye_rx, eye_cy + eye_ry + bounce, start=30, extent=120, style="arc", outline=col, width=14)
            else:
                # Mắt tròn thân thiện cơ bản (IdleSafe, Listening, Speaking)
                self.face_canvas.create_oval(left_eye_cx - eye_rx, eye_cy - eye_ry + bounce, left_eye_cx + eye_rx, eye_cy + eye_ry + bounce, fill=col, outline="")
                self.face_canvas.create_oval(right_eye_cx - eye_rx, eye_cy - eye_ry + bounce, right_eye_cx + eye_rx, eye_cy + eye_ry + bounce, fill=col, outline="")
                # Đồng tử con ngươi
                pupil_r = 24
                look_offset = int(math.sin(self.anim_step * 0.05) * 8)
                self.face_canvas.create_oval(left_eye_cx - pupil_r + look_offset, eye_cy - pupil_r + bounce, left_eye_cx + pupil_r + look_offset, eye_cy + pupil_r + bounce, fill="#0B0F19", outline="")
                self.face_canvas.create_oval(right_eye_cx - pupil_r + look_offset, eye_cy - pupil_r + bounce, right_eye_cx + pupil_r + look_offset, eye_cy + pupil_r + bounce, fill="#0B0F19", outline="")

        # Vẽ khuôn miệng động
        mouth_cy = cy + 90
        if st == "Speaking":
            # Miệng nhấp nháy theo sóng âm thanh TTS
            mouth_w = 70 + int(abs(math.sin(self.anim_step * 0.3)) * 40)
            mouth_h = 20 + int(abs(math.cos(self.anim_step * 0.3)) * 35)
            self.face_canvas.create_oval(cx - mouth_w, mouth_cy - mouth_h, cx + mouth_w, mouth_cy + mouth_h, fill=col, outline="")
        elif st == "Listening":
            # Miệng sóng âm thanh VAD đang lắng nghe
            pts = []
            for ix in range(-80, 81, 10):
                iy = mouth_cy + int(math.sin((ix + self.anim_step * 8) * 0.08) * 12)
                pts.extend([cx + ix, iy])
            self.face_canvas.create_line(pts, fill=col, width=6, smooth=True, capstyle="round")
        elif st == "Thinking":
            # Miệng lượn sóng đang suy nghĩ
            pts = []
            for ix in range(-60, 61, 10):
                iy = mouth_cy + int(math.sin((ix) * 0.1) * 8)
                pts.extend([cx + ix, iy])
            self.face_canvas.create_line(pts, fill=col, width=6, smooth=True, capstyle="round")
        elif st == "StopWarning":
            # Miệng phẳng cảnh báo
            self.face_canvas.create_line(cx - 70, mouth_cy, cx + 70, mouth_cy, fill=col, width=8, capstyle="round")
        elif st == "Encouraging":
            # Cười tươi hết cỡ
            self.face_canvas.create_arc(cx - 100, mouth_cy - 40, cx + 100, mouth_cy + 50, start=190, extent=160, style="chord", fill=col, outline="")
        else:
            # IdleSafe nụ cười dịu dàng
            self.face_canvas.create_arc(cx - 70, mouth_cy - 30, cx + 70, mouth_cy + 30, start=200, extent=140, style="arc", outline=col, width=7)

        # 60 FPS = 16.6 ms
        self.root.after(16, self._animate)


def main():
    engine = GLOBAL_EXPRESSION_ENGINE
    if HAS_TKINTER:
        try:
            root = tk.Tk()
            app = RobotExpressionCanvasGUI(root, engine)
            print("[ExpressionUI] Khởi chạy giao diện biểu cảm LCD 7 inch (1024x600 px, 60 FPS) thành công.")
            root.mainloop()
            return
        except Exception as e:
            print(f"[ExpressionUI] Không thể mở cửa sổ đồ họa: {e}")

    print("=== Robot Expression Engine (Dòng lệnh / Headless Mode) ===")
    for d in [1.5, 0.55, 0.25]:
        res = engine.update_expression(front_dist=d)
        print(f"Khoảng cách {d}m -> Trạng thái: {res['state']}, Màu: {res['led_hex']}, Phụ đề: {res['subtitle_vi']}")


if __name__ == "__main__":
    main()
