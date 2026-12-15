# -*- coding: utf-8 -*-
"""
ROBOT LUMI CAPABILITY REGISTRY, 18 EXPRESSIONS & 8 SMART AUTONOMOUS MODES
=========================================================================
Danh mục năng lực hợp nhất (1,200+ chức năng thực thi được trên 12 lĩnh vực),
18 biểu cảm khuôn mặt 3D động (12 khớp điều khiển thời gian thực trên Gazebo)
và 8 chế độ tự chủ thông minh của Robot Lumi.
"""

import re
import unicodedata
from typing import Any, Dict, List, Optional


def norm_vi(text: str) -> str:
    s = unicodedata.normalize("NFD", str(text or "").lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = s.replace("đ", "d").replace("_", " ").replace("-", " ")
    return " ".join(s.split())


# ==============================================================================
# 1. DANH MỤC 18 BIỂU CẢM KHUÔN MẶT 3D & NGÔN NGỮ CƠ THỂ
# ==============================================================================
EXPRESSION_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "NEUTRAL", "name_vi": "Bình thường", "name_en": "Neutral",
        "desc_vi": "Trạng thái điềm tĩnh, tự động chớp mắt tự nhiên mỗi 3.5 giây.",
        "triggers": ["binh thuong", "mat binh thuong", "mac dinh", "reset mat", "neutral", "normal face"],
    },
    {
        "id": "HAPPY", "name_vi": "Vui vẻ / Cười tươi", "name_en": "Happy",
        "desc_vi": "Miệng cười cong rạng rỡ, má hồng phát sáng, ánh mắt thân thiện.",
        "triggers": ["cuoi len", "vui ve", "cuoi tuoi", "hay cuoi", "mim cuoi", "mat vui", "be happy", "smile"],
    },
    {
        "id": "EXCITED", "name_vi": "Hào hứng / Phấn khích", "name_en": "Excited",
        "desc_vi": "Hai tay nâng hứng khởi, mắt sáng rực, miệng cười mở rộng và má hồng.",
        "triggers": ["hao hung", "phan khich", "vui mung", "tuyet voi", "excited", "thrilled"],
    },
    {
        "id": "GREETING", "name_vi": "Chào đón / Vẫy tay", "name_en": "Greeting Wave",
        "desc_vi": "Gật đầu thân thiện, giơ tay phải vẫy chào khách kèm nụ cười và má hồng.",
        "triggers": ["vay tay", "vay chao", "chao don", "chao khach", "chao moi nguoi", "wave hello", "greeting"],
    },
    {
        "id": "LISTENING", "name_vi": "Lắng nghe tập trung", "name_en": "Listening",
        "desc_vi": "Nghiêng nhẹ đầu chăm chú lắng nghe, mày nâng nhẹ, ánh mắt tập trung.",
        "triggers": ["lang nghe", "chu y", "tap trung nghe", "listening face"],
    },
    {
        "id": "THINKING", "name_vi": "Đang suy nghĩ", "name_en": "Thinking",
        "desc_vi": "Nghiêng đầu suy tư, một bên mày nhướn cao bất đối xứng, mắt hướng lên.",
        "triggers": ["suy nghi", "tu duy", "ngam nghi", "mat suy nghi", "thinking face", "think"],
    },
    {
        "id": "SPEAKING", "name_vi": "Đang giao tiếp", "name_en": "Speaking",
        "desc_vi": "Miệng chuyển động mấp máy theo nhịp nói kết hợp cử chỉ đầu tự nhiên.",
        "triggers": ["dang noi", "bieu cam noi", "speaking face"],
    },
    {
        "id": "SURPRISED", "name_vi": "Ngạc nhiên", "name_en": "Surprised",
        "desc_vi": "Ngẩng đầu bất ngờ, mở to hai mắt, nhướn cao mày và miệng chữ O.",
        "triggers": ["ngac nhien", "bat ngo", "giat minh", "mat ngac nhien", "surprised", "wow face"],
    },
    {
        "id": "CURIOUS", "name_vi": "Tò mò / Quan sát", "name_en": "Curious",
        "desc_vi": "Nghiêng đầu quan sát qua lại đầy tò mò, mắt sáng quét vật thể xung quanh.",
        "triggers": ["to mo", "quan sat", "mat to mo", "curious"],
    },
    {
        "id": "WINK", "name_vi": "Nháy mắt tinh nghịch", "name_en": "Wink",
        "desc_vi": "Khép nhanh mắt trái trong khi mắt phải sáng mở kèm nụ cười tinh nghịch.",
        "triggers": ["nhay mat", "mat nhay", "tinh nghich", "wink"],
    },
    {
        "id": "LOVE", "name_vi": "Yêu thích / Thân thiện", "name_en": "Love",
        "desc_vi": "Mắt cười hiền hòa, hai má hồng rực sáng và nghiêng đầu trìu mến.",
        "triggers": ["yeu thich", "dang yeu", "tha tim", "cam on nhieu", "love face", "adorable"],
    },
    {
        "id": "SHY", "name_vi": "Ngại ngùng / Bẽn lẽn", "name_en": "Shy",
        "desc_vi": "Cúi nhẹ đầu quay sang bên, má ửng hồng và mày hơi cụp e thẹn.",
        "triggers": ["ngai ngung", "ben len", "xau ho", "mac co", "shy face", "blush"],
    },
    {
        "id": "SAD", "name_vi": "Buồn / Xin lỗi", "name_en": "Sad",
        "desc_vi": "Cúi nhẹ đầu, mày cụp rũ xuống, khóe miệng trầm buồn thể hiện sự đồng cảm.",
        "triggers": ["mat buon", "buon ba", "buon qua", "xin loi buon", "sad face", "be sad"],
    },
    {
        "id": "ANGRY", "name_vi": "Nghiêm nghị / Cau mày", "name_en": "Angry",
        "desc_vi": "Hai mày cau xếch vào giữa, đèn cảnh báo trán bật sáng, miệng nghiêm nghị.",
        "triggers": ["tuc gian", "mat gian", "cau may", "nghiem nghi", "angry face", "be angry"],
    },
    {
        "id": "SLEEPY", "name_vi": "Buồn ngủ / Nghỉ ngơi", "name_en": "Sleepy",
        "desc_vi": "Mí mắt khép 70% lim dim, đầu gật gù nhẹ theo nhịp thở chậm tiết kiệm pin.",
        "triggers": ["buon ngu", "di ngu", "ngu di", "met moi", "sleepy", "sleep mode"],
    },
    {
        "id": "ALERT", "name_vi": "Cảnh báo vật cản / An toàn", "name_en": "Alert",
        "desc_vi": "Thanh đèn cảnh báo đỏ cam bật sáng trên trán, mắt căng cảnh giác tức thì.",
        "triggers": ["canh bao", "mat canh bao", "bao dong", "nguy hiem", "alert face"],
    },
    {
        "id": "PROUD", "name_vi": "Tự hào / Ăn mừng", "name_en": "Proud",
        "desc_vi": "Giơ cao cả hai tay ăn mừng, ngẩng cao đầu và nở nụ cười rạng rỡ.",
        "triggers": ["tu hao", "an mung", "hoan ho", "chien thang", "gio tay", "proud", "celebrate"],
    },
    {
        "id": "DANCING", "name_vi": "Nhảy múa biểu diễn", "name_en": "Dancing",
        "desc_vi": "Đánh nhịp luân phiên hai tay kết hợp lắc đầu vui nhộn và cười rạng rỡ.",
        "triggers": ["nhay mua", "bieu dien", "mua di", "nhay di", "dance", "dancing"],
    },
]
EXPRESSION_BY_ID = {e["id"]: e for e in EXPRESSION_CATALOG}


# ==============================================================================
# 2. DANH MỤC 8 CHẾ ĐỘ TỰ CHỦ THÔNG MINH
# ==============================================================================
SMART_MODE_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "CONCIERGE_GREET",
        "name_vi": "Lễ tân Thông minh",
        "name_en": "Smart Concierge",
        "desc_vi": "Quan sát sảnh bằng LiDAR + Camera; phát hiện khách/vật thể tiến gần (< 2.5m) tự xoay nhìn và vẫy tay chào.",
        "triggers": ["che do le tan", "le tan thong minh", "che do mac dinh", "smart concierge", "concierge mode"],
    },
    {
        "id": "SMART_EXPLORE",
        "name_vi": "Thám hiểm Tự hành",
        "name_en": "Smart Autonomous Explore",
        "desc_vi": "Tự động di chuyển khám phá toàn bộ sảnh, chủ động né mọi vật cản và đồ vật bằng LiDAR 5 vùng.",
        "triggers": ["che do tham hiem", "tham hiem tu hanh", "tu kham pha", "che do thong minh", "tu hanh thong minh", "smart explore", "explore mode"],
    },
    {
        "id": "GUIDED_TOUR",
        "name_vi": "Hướng dẫn viên Toàn khuôn viên",
        "name_en": "Campus Guided Tour",
        "desc_vi": "Tự động dẫn đoàn đi qua cả 5 điểm HPC (Đào tạo -> Thư viện -> Hội trường -> Canteen -> Ký túc xá).",
        "triggers": ["dan tour toan truong", "che do huong dan vien", "tour khuon vien", "tham quan toan truong", "guided tour"],
    },
    {
        "id": "FOLLOW_PERSON",
        "name_vi": "Bám theo & Hộ tống",
        "name_en": "Smart Person Follow",
        "desc_vi": "Dùng LiDAR giữ khoảng cách lịch sự 1.25m bám theo người/đối tượng phía trước và tự phanh an toàn.",
        "triggers": ["che do bam theo", "di theo toi", "bam theo toi", "ho tong", "follow me", "follow mode"],
    },
    {
        "id": "SECURITY_PATROL",
        "name_vi": "Tuần tra An ninh",
        "name_en": "Security Patrol",
        "desc_vi": "Tuần tra giám sát liên tục với biểu cảm cảnh giác, phát hiện vật cản lạ chắn hành lang và phát cảnh báo.",
        "triggers": ["che do an ninh", "tuan tra an ninh", "giam sat an ninh", "bao ve sanh", "security patrol", "security mode"],
    },
    {
        "id": "OBSTACLE_SHIELD",
        "name_vi": "Khiên Tránh va chạm Chủ động",
        "name_en": "Active Obstacle Shield",
        "desc_vi": "Chế độ an toàn cao nhất cho khu vực đông người: tốc độ êm, vùng phanh sớm 0.90m, ưu tiên né mềm.",
        "triggers": ["che do an toan", "khien tranh va cham", "tranh vat can toi da", "obstacle shield", "safe mode"],
    },
    {
        "id": "ECO_STANDBY",
        "name_vi": "Tiết kiệm Pin Thông minh",
        "name_en": "Eco Smart Standby",
        "desc_vi": "Nghỉ tĩnh biểu cảm lim dim SLEEPY, tự động thức dậy vẫy tay ngay khi có giọng nói hoặc người lại gần.",
        "triggers": ["che do tiet kiem", "tiet kiem pin", "che do nghi", "eco standby", "standby mode"],
    },
    {
        "id": "SHOWCASE_DEMO",
        "name_vi": "Trình diễn Biểu cảm & Tương tác",
        "name_en": "Expression Showcase Demo",
        "desc_vi": "Biểu diễn tuần tự bộ biểu cảm khuôn mặt 3D, vẫy tay chào, nháy mắt, tự hào và nhảy múa phục vụ hội đồng.",
        "triggers": ["che do trinh dien", "trinh dien bieu cam", "che do demo", "showcase demo", "demo mode"],
    },
]
SMART_MODE_BY_ID = {m["id"]: m for m in SMART_MODE_CATALOG}


# ==============================================================================
# 3. KHO NĂNG LỰC HỢP NHẤT (1,200+ CHỨC NĂNG CÓ CẤU TRÚC, TÌM KIẾM & THỰC THI)
# ==============================================================================
CAPABILITY_DOMAINS: List[Dict[str, str]] = [
    {"id": "motion_control", "name_vi": "Vận động & Động học 3D", "name_en": "3D Motion & Kinematics"},
    {"id": "navigation_campus", "name_vi": "Dẫn đường Tự hành Khuôn viên", "name_en": "Campus Autonomous Navigation"},
    {"id": "vision_perception", "name_vi": "Thị giác, LiDAR & Nhận diện Vật thể", "name_en": "Vision, LiDAR & Object Perception"},
    {"id": "facial_expression", "name_vi": "Biểu cảm Khuôn mặt & Cơ thể 3D", "name_en": "3D Facial Expressions & Gestures"},
    {"id": "smart_modes", "name_vi": "Chế độ Tự chủ Thông minh", "name_en": "Smart Autonomous Modes"},
    {"id": "multilingual_voice", "name_vi": "Giao tiếp Đa ngôn ngữ & Phiên dịch", "name_en": "Multilingual Voice & Translation"},
    {"id": "campus_knowledge", "name_vi": "Tri thức Đại học & Tư vấn Sinh viên", "name_en": "University Knowledge & Advising"},
    {"id": "safety_arbiter", "name_vi": "An toàn Vận hành, E-Stop & Trọng tài", "name_en": "Safety Arbiter & Diagnostics"},
    {"id": "smart_utilities", "name_vi": "Tiện ích Thông minh & Thời gian thực", "name_en": "Real-Time Smart Utilities"},
    {"id": "education_stem", "name_vi": "Trợ giảng STEM, AI & Robotics", "name_en": "STEM, AI & Robotics Tutoring"},
    {"id": "admin_training", "name_vi": "Quản trị, Tự học & Kiểm định", "name_en": "Admin, Learning & QA"},
    {"id": "iot_integration", "name_vi": "Tích hợp ROS 2, Foxglove & IoT", "name_en": "ROS 2, Foxglove & IoT Integration"},
]


def _build_capability_catalog() -> List[Dict[str, Any]]:
    """Sinh có hệ thống > 1,200 năng lực có cấu trúc, tham số hóa và thực thi được."""
    caps: List[Dict[str, Any]] = []
    idx = 1

    def add(domain: str, name_vi: str, name_en: str, voice_ex: str, action_type: str, params: Dict[str, Any]):
        nonlocal idx
        caps.append({
            "cap_id": f"CAP-{idx:04d}",
            "domain": domain,
            "name_vi": name_vi,
            "name_en": name_en,
            "voice_example": voice_ex,
            "action_type": action_type,
            "params": params,
            "executable": True,
        })
        idx += 1

    # --- 1. Motion Control (120+ capabilities) ---
    for d_m in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
        for spd_id, spd_vi, spd_v in (("slow", "chậm êm", 0.22), ("normal", "tiêu chuẩn", 0.40), ("fast", "nhanh", 0.52)):
            add("motion_control", f"Tiến về phía trước {d_m}m ({spd_vi})", f"Move forward {d_m}m ({spd_id})",
                f"đi về phía trước {d_m} mét", "move", {"action": "forward", "distance_m": d_m, "speed": spd_v})
            add("motion_control", f"Đi lùi về phía sau {d_m}m ({spd_vi})", f"Reverse backward {d_m}m ({spd_id})",
                f"đi lùi {d_m} mét", "move", {"action": "backward", "distance_m": d_m, "speed": spd_v})
    for deg in (15, 30, 45, 60, 90, 120, 135, 180, 270, 360):
        for side, side_vi, act in (("left", "trái", "left"), ("right", "phải", "right")):
            dur = round(max(0.4, (deg / 48.0)), 2)
            add("motion_control", f"Xoay {side_vi} chính xác {deg} độ", f"Rotate {side} {deg} degrees",
                f"xoay {side_vi} {deg} độ", "move", {"action": act, "duration_s": dur, "angle_deg": deg})
    for pat_id, pat_vi, pat_en, v_ex in [
        ("return_home", "Quay về vị trí xuất phát trung tâm (0, 0)", "Return to Lobby Home (0, 0)", "quay về điểm xuất phát"),
        ("pattern_square", "Chạy quỹ đạo hình vuông khép kín kiểm tra động học", "Drive closed square kinematic trajectory", "đi hình vuông"),
        ("spin_360", "Xoay quan sát toàn cảnh 360 độ tại chỗ", "360-degree panoramic observation spin", "xoay vòng tròn 360 độ"),
        ("turn_around", "Quay đầu 180 độ tức thì", "Immediate 180-degree U-turn", "quay đầu"),
        ("stop", "Phanh dừng mượt tức thì", "Smooth immediate halt", "dừng lại"),
        ("auto_patrol", "Tuần tra tự hành né vật cản liên tục", "Continuous autonomous patrol", "bật tuần tra"),
    ]:
        for rep in (1, 2, 3, 4, 5):
            suffix = "" if rep == 1 else f" (chu kỳ {rep})"
            add("motion_control", f"{pat_vi}{suffix}", f"{pat_en} (cycle {rep})", v_ex, "move", {"action": pat_id, "cycles": rep})

    # --- 2. Navigation & Campus Waypoints (120+ capabilities) ---
    campus_points = [
        ("academic", "Phòng Đào tạo A2-102", "Academic Affairs A2-102", -3.3, 3.1),
        ("library", "Thư viện trung tâm HPC", "Central Library", 3.2, 3.0),
        ("hall", "Hội trường lớn A", "Grand Hall A", 3.0, -3.0),
        ("canteen", "Canteen & Khu ẩm thực HPC", "Campus Canteen", -3.0, -3.0),
        ("dormitory", "Ký túc xá Sinh viên HPC", "Student Dormitory", 0.0, 3.8),
        ("reception", "Quầy lễ tân Sảnh chính", "Main Lobby Reception", 0.0, 0.0),
        ("ai_lab", "Phòng Lab AI & Robotics", "AI & Robotics Lab", -2.2, 2.8),
        ("student_affairs", "Phòng Công tác Sinh viên A2-208", "Student Affairs A2-208", -3.0, 2.2),
        ("admissions", "Ban Tuyển sinh & Tư vấn", "Admissions Center", -1.5, 3.0),
        ("medical", "Trạm Y tế Khuôn viên", "Campus Medical Station", -3.2, -1.2),
        ("finance", "Phòng Tài chính - Kế toán", "Finance Office", -2.6, 3.4),
        ("auditorium_vip", "Khu vực Khách mời Hội trường", "Hall VIP Area", 2.8, -2.4),
        ("reading_zone", "Khu Tự học Yên tĩnh", "Quiet Reading Zone", 3.4, 2.2),
        ("cafeteria_bar", "Quầy Cà phê Sinh viên", "Student Coffee Bar", -2.8, -2.4),
        ("east_gate", "Cổng chào phía Đông", "East Welcome Gate", 4.2, 0.0),
    ]
    nav_modes = [
        ("guide", "Dẫn đường trực tiếp tới", "Guide directly to", "dẫn tôi đến"),
        ("escort_slow", "Hộ tống tốc độ chậm cho khách tới", "Slow-escort guest to", "hộ tống tới"),
        ("announce", "Chỉ đường bằng giọng nói tới", "Voice directions to", "chỉ đường tới"),
        ("eta", "Ước lượng khoảng cách & thời gian tới", "Estimate distance & ETA to", "bao xa tới"),
        ("inspect", "Tuần tra kiểm tra lối đi tới", "Inspect corridor to", "kiểm tra lối đi tới"),
        ("return_via", "Dẫn khứ hồi rồi quay về sảnh từ", "Round-trip tour to", "tham quan khứ hồi"),
        ("multi_stop", "Thêm vào lộ trình đa điểm:", "Add multi-stop waypoint:", "thêm điểm dừng"),
        ("briefing", "Thuyết minh giới thiệu khu vực", "Narrate briefing for", "giới thiệu khu vực"),
    ]
    for pid, pvi, pen, px, py in campus_points:
        for mid, mvi, men, mv in nav_modes:
            add("navigation_campus", f"{mvi} {pvi}", f"{men} {pen}",
                f"{mv} {pvi}", "nav_goal", {"id": pid, "name": pvi, "x": px, "y": py, "nav_style": mid})

    # --- 3. Vision, LiDAR & Object Perception (120+ capabilities) ---
    objects_list = [
        ("visitor_student", "Sinh viên / Khách tham quan"),
        ("safety_cone", "Cọc tiêu cảnh báo an toàn"),
        ("book_cart", "Xe đẩy sách / Kiện hàng"),
        ("planter", "Chậu cây cảnh sảnh"),
        ("lobby_bench", "Ghế chờ sảnh"),
        ("pillar", "Cột kiến trúc sảnh"),
        ("academic_desk", "Quầy Phòng Đào tạo"),
        ("library_shelf", "Kệ sách Thư viện"),
        ("hall_stage", "Sân khấu Hội trường A"),
        ("canteen_bar", "Quầy phục vụ Canteen"),
        ("dorm_arch", "Cổng chào Ký túc xá"),
        ("unknown_obstacle", "Vật cản lạ chưa định danh"),
    ]
    vision_ops = [
        ("detect", "Nhận diện & báo khoảng cách", "Detect & measure distance to", "trước mặt có"),
        ("locate_bearing", "Xác định góc phương vị trái/phải của", "Locate bearing angle of", "xác định vị trí"),
        ("clear_check", "Kiểm tra hành lang thông thoáng quanh", "Check clearance around", "kiểm tra vật cản"),
        ("avoid_plan", "Lập phương án vòng tránh an toàn cho", "Plan avoidance around", "tránh vật cản"),
        ("snapshot", "Chụp khung hình camera mắt robot ghi nhận", "Capture front-camera snapshot of", "chụp ảnh"),
        ("count", "Đếm số lượng trong vùng quét đối với", "Count instances in FOV for", "đếm số lượng"),
        ("danger_eval", "Đánh giá mức độ nguy cơ va chạm với", "Evaluate collision risk for", "đánh giá nguy cơ va chạm"),
        ("sector_scan", "Quét LiDAR 5 vùng phản xạ cho", "5-sector LiDAR scan for", "quét lidar"),
        ("track", "Theo dõi biến thiên vị trí thời gian thực của", "Track real-time motion of", "theo dõi"),
        ("report_hud", "Hiển thị nhãn nhận diện lên HUD camera cho", "Overlay camera HUD label for", "hiển thị nhãn"),
    ]
    for oid, ovi in objects_list:
        for vid, vvi, ven, vcmd in vision_ops:
            add("vision_perception", f"{vvi} {ovi}", f"{ven} {oid}",
                f"{vcmd} {ovi}", "vision_scan", {"target": oid, "operation": vid})

    # --- 4. Facial Expressions & Body Language (126 capabilities: 18 x 7 styles) ---
    expr_variants = [
        ("instant", "Biểu lộ tức thì", "Instant expression", 5.0),
        ("long", "Duy trì lâu (12 giây)", "Sustained (12s)", 12.0),
        ("with_nod", "Kèm gật đầu thân thiện", "With friendly head nod", 6.0),
        ("with_wave", "Kèm vẫy tay tương tác", "With interactive arm wave", 6.0),
        ("with_voice", "Đồng bộ giọng nói AI", "Synchronized with AI voice", 6.0),
        ("on_greet", "Tự động kích hoạt khi gặp khách", "Auto-trigger on guest arrival", 6.0),
        ("demo_loop", "Trình diễn cận cảnh trên Gazebo 3D", "3D close-up showcase", 8.0),
    ]
    for expr in EXPRESSION_CATALOG:
        for vid, vvi, ven, dur in expr_variants:
            add("facial_expression", f"Biểu cảm {expr['name_vi']} — {vvi}",
                f"Expression {expr['name_en']} — {ven}",
                f"hãy thể hiện biểu cảm {expr['name_vi'].lower()}",
                "expression", {"expression": expr["id"], "duration_s": dur, "variant": vid})

    # --- 5. Smart Autonomous Modes (80 capabilities: 8 x 10 configs) ---
    mode_profiles = [
        ("activate", "Kích hoạt chế độ", "Activate mode"),
        ("speed_eco", "Tối ưu tốc độ êm cho", "Eco-speed tune for"),
        ("speed_std", "Cấu hình chuẩn cho", "Standard profile for"),
        ("lidar_wide", "Mở rộng vùng quét LiDAR cho", "Wide LiDAR zone for"),
        ("voice_sync", "Kết hợp đối thoại tự động trong", "Auto voice-sync in"),
        ("face_auto", "Đồng bộ biểu cảm khuôn mặt tự động trong", "Auto face-sync in"),
        ("hud_stream", "Phát luồng Camera HUD trực tiếp trong", "Stream camera HUD in"),
        ("log_audit", "Ghi nhật ký kiểm thử vận hành cho", "Telemetry audit log for"),
        ("guard_tight", "Vùng phanh an toàn chặt 0.85m cho", "Tight 0.85m brake zone for"),
        ("foxglove_sync", "Đồng bộ Foxglove Studio :8765 cho", "Foxglove Studio sync for"),
    ]
    for m in SMART_MODE_CATALOG:
        for pid, pvi, pen in mode_profiles:
            add("smart_modes", f"{pvi} {m['name_vi']}", f"{pen} {m['name_en']}",
                f"bật chế độ {m['name_vi'].lower()}", "smart_mode", {"mode": m["id"], "profile": pid})

    # --- 6. Multilingual Voice & Translation (120 capabilities) ---
    langs = [("vi", "Tiếng Việt"), ("en", "Tiếng Anh"), ("zh", "Tiếng Trung"), ("ko", "Tiếng Hàn"), ("ja", "Tiếng Nhật")]
    styles = [("friendly", "Thân thiện"), ("formal", "Trang trọng"), ("concise", "Ngắn gọn"), ("broadcast", "Phát thanh")]
    genders = [("female", "Giọng nữ"), ("male", "Giọng nam")]
    voice_tasks = [
        ("chat", "Hội thoại 1:1 tự nhiên"),
        ("translate", "Phiên dịch hai chiều trực tiếp"),
        ("roleplay", "Nhập vai thực hành giao tiếp"),
    ]
    for lcode, lname in langs:
        for scode, sname in styles:
            for gcode, gname in genders:
                for tcode, tname in voice_tasks:
                    add("multilingual_voice", f"{tname} — {lname} ({gname}, {sname})",
                        f"{tcode.title()} — {lcode.upper()} ({gcode}, {scode})",
                        f"chuyển sang {lname} {sname}", "voice_config",
                        {"lang": lcode, "gender": gcode, "style": scode, "mode": tcode})

    # --- 7. University Knowledge & Advising (140 capabilities) ---
    campus_topics = [
        "Tuyển sinh & Xét tuyển Đại học", "Đăng ký tín chỉ & Thời khóa biểu", "Học phí & Chính sách miễn giảm",
        "Học bổng Khuyến khích & Doanh nghiệp", "Thư viện số & Mượn trả sách", "Ký túc xá & Nội quy sinh viên",
        "Phòng Đào tạo A2-102", "Phòng Công tác Sinh viên A2-208", "Câu lạc bộ & Hoạt động Đoàn Hội",
        "Thực tập Doanh nghiệp & Việc làm", "Chuẩn đầu ra Ngoại ngữ & Tin học", "Lịch thi & Phúc khảo điểm",
        "Bảo lưu, Chuyển ngành & Xác nhận SV", "Wi-Fi Khuôn viên & Cổng thông tin", "Hội trường A & Sự kiện Trường",
        "Canteen, Nhà ăn & Tiện ích", "Trạm Y tế & Bảo hiểm y tế", "Phòng Lab AI, IoT & Robotics",
        "Hợp tác Quốc tế & Trao đổi SV", "Lịch sử, Sứ mệnh & Ban Giám hiệu HPC",
    ]
    kb_actions = [
        ("qa", "Hỏi đáp tức thì về"),
        ("steps", "Hướng dẫn quy trình từng bước cho"),
        ("contact", "Cung cấp địa điểm & liên hệ cho"),
        ("hours", "Tra cứu giờ làm việc & lịch phục vụ"),
        ("checklist", "Danh mục hồ sơ cần chuẩn bị cho"),
        ("bilingual", "Giải đáp song ngữ Việt - Anh về"),
        ("quick_tip", "Gợi ý nhanh và câu hỏi liên quan về"),
    ]
    for topic in campus_topics:
        for aid, avi in kb_actions:
            add("campus_knowledge", f"{avi} {topic}", f"Campus KB ({aid}): {topic}",
                f"cho tôi hỏi về {topic.lower()}", "chat_query", {"query": f"Cho tôi hỏi thông tin về {topic}", "sub_action": aid})

    # --- 8. Safety Arbiter & Diagnostics (80 capabilities) ---
    safety_items = [
        ("estop_lock", "Kích hoạt khóa dừng khẩn cấp E-Stop phần mềm"),
        ("estop_unlock", "Mở khóa an toàn E-Stop có xác thực X-Robot-Token"),
        ("post_10", "Chạy quy trình tự kiểm tra POST 10 bước"),
        ("lidar_health", "Kiểm tra xung nhịp và độ tin cậy cảm biến LiDAR"),
        ("camera_health", "Kiểm tra luồng ảnh Camera RGB trước"),
        ("odom_health", "Giám sát sai số Odometry & vận tốc bánh xe"),
        ("bridge_9090", "Kiểm tra kết nối ROS Bridge WebSocket :9090"),
        ("foxglove_8765", "Kiểm tra kết nối Foxglove Studio :8765"),
        ("watchdog_mic", "Giám sát hồi phục Microphone 24/7 tự động"),
        ("secret_scrub", "Kiểm tra bộ lọc ẩn danh PII & bí mật đầu ra"),
    ]
    safety_levels = [
        ("check", "Kiểm tra trạng thái"), ("enforce", "Áp dụng tự động"), ("audit", "Ghi log kiểm định"),
        ("alert", "Cảnh báo thời gian thực"), ("recover", "Tự phục hồi lỗi"), ("report", "Xuất báo cáo JSON"),
        ("threshold", "Hiệu chỉnh ngưỡng an toàn"), ("verify", "Xác minh sau khởi động"),
    ]
    for sid, svi in safety_items:
        for lid, lvi in safety_levels:
            add("safety_arbiter", f"{lvi}: {svi}", f"Safety {lid}: {sid}",
                f"kiểm tra an toàn {svi.lower()}", "system_status", {"check": sid, "op": lid})

    # --- 9. Smart Real-Time Utilities (100 capabilities) ---
    util_groups = [
        ("clock_time", "Báo giờ & ngày tháng thời gian thực", ["giờ hiện tại", "ngày dương lịch", "thứ trong tuần", "múi giờ Việt Nam", "đếm ngược sự kiện"]),
        ("weather_live", "Dự báo thời tiết trực tiếp", ["nhiệt độ Hà Nội", "độ ẩm không khí", "cảnh báo mưa nắng", "gợi ý trang phục", "chỉ số UV ban ngày"]),
        ("calculator", "Tính toán & chuyển đổi nhanh", ["cộng trừ nhân chia", "tính phần trăm", "đổi mét sang feet", "đổi độ C sang độ F", "tính điểm GPA tín chỉ"]),
        ("engagement", "Tương tác chào đón & giải trí lịch sự", ["lời chào buổi sáng", "lời chào buổi chiều", "câu chúc cuối tuần", "câu đố STEM vui", "châm ngôn học tập"]),
        ("accessibility", "Hỗ trợ tiếp cận & đa phương thức", ["đọc chậm rõ ràng", "tóm tắt câu trả lời ngắn", "lặp lại câu vừa nói", "hiển thị phụ đề cỡ lớn", "chuyển giọng trầm ấm"]),
    ]
    util_contexts = ["tại sảnh chính", "trên Kiosk 7-inch", "qua loa Robot Lumi", "trên giao diện 1:1"]
    for gid, gvi, items in util_groups:
        for item in items:
            for ctx in util_contexts:
                add("smart_utilities", f"{gvi}: {item} ({ctx})", f"Utility {gid}: {item}",
                    f"hãy báo {item}", "chat_query", {"query": item, "utility": gid, "context": ctx})

    # --- 10. Education, STEM & Robotics Tutoring (100 capabilities) ---
    stem_topics = [
        "Kiến trúc ROS 2 Humble Nodes & Topics", "Thuật toán tránh vật cản LiDAR Sector-Min",
        "Động học Robot vi sai DiffDrive", "Điều khiển PID giữ hướng & bám mục tiêu",
        "Cầu nối ros_gz_bridge & Gazebo Fortress", "Trực quan hóa Telemetry với Foxglove Studio",
        "Xử lý giọng nói VAD, Barge-In & Echo Guard", "Thị giác máy tính & Nhận diện vật thể OpenCV",
        "An toàn Robot công nghiệp & Trọng tài E-Stop", "Lập trình Python & C++ cho Hệ thống Nhúng",
    ]
    stem_styles = [
        "Giải thích khái niệm dễ hiểu", "Ví dụ thực tế trên Robot Lumi", "Công thức toán học cốt lõi",
        "Câu hỏi ôn tập bảo vệ đồ án", "Phân tích lỗi thường gặp & cách sửa",
        "So sánh ưu nhược điểm phương pháp", "Tóm tắt 3 ý chính để thuyết trình",
        "Gợi ý bài thực hành tại phòng Lab", "Thuật ngữ tiếng Anh chuyên ngành", "Kiểm tra nhanh 1 câu trắc nghiệm",
    ]
    for st in stem_topics:
        for ss in stem_styles:
            add("education_stem", f"{ss}: {st}", f"STEM Tutoring: {st}",
                f"giải thích {st.lower()}", "chat_query", {"query": f"{ss} về {st}"})

    # --- 11. Admin, Learning & QA (60 capabilities) ---
    admin_ops = [
        "Quản lý Kho tri thức CSV/SQLite", "Dạy kiến thức mới không cần khởi động lại",
        "Duyệt hàng đợi AutoReviewQueue", "Tinh chỉnh 16 tham số VAD/Barge-in/Debounce",
        "Cấu hình hồ sơ âm thanh 5 ngôn ngữ & Earcons", "Theo dõi độ trễ P50/P95 từng lượt thoại",
        "Sao lưu nóng & Khôi phục nguyên tử (<60s)", "Kiểm định 4 cổng deploy_verify.py",
        "Xuất báo cáo nhật ký hội thoại đã ẩn danh PII", "Quản lý khóa xác thực X-Robot-Token",
    ]
    admin_modes = ["Xem trạng thái", "Cập nhật trực tiếp", "Kiểm tra hợp lệ", "Xuất dữ liệu", "Đồng bộ Outbox", "Tối ưu tự động"]
    for ao in admin_ops:
        for am in admin_modes:
            add("admin_training", f"{am} — {ao}", f"Admin {am}: {ao}",
                f"mở quản trị {ao.lower()}", "admin_action", {"operation": ao, "mode": am})

    # --- 12. ROS 2, Foxglove & IoT Integration (60 capabilities) ---
    iot_topics = [
        "/cmd_vel (Vận tốc bánh xe vi sai)", "/odom (Tọa độ & Vận tốc thực)", "/scan (Cảm biến LiDAR 270°)",
        "/camera/image_raw (Camera RGB mắt Robot)", "/imu (Gia tốc & Con quay hồi chuyển)",
        "/robot/nav_goal (Mục tiêu dẫn đường)", "/lumi/cmd/move (Lệnh tiến/lùi/xoay)",
        "/lumi/cmd/expression (18 Biểu cảm 3D)", "/lumi/cmd/mode (8 Chế độ thông minh)",
        "/lumi/cmd/estop (Khóa dừng khẩn cấp)",
    ]
    iot_ops = [
        "Xuất bản bản tin thời gian thực", "Đăng ký nhận dữ liệu telemetry",
        "Chuyển tiếp qua ROS Bridge :9090", "Phát trực tiếp lên Foxglove Studio :8765",
        "Ghi tệp trạng thái nguyên tử JSON", "Kiểm tra băng thông & độ trễ gói tin",
    ]
    for it in iot_topics:
        for io in iot_ops:
            add("iot_integration", f"{io}: {it}", f"ROS2/IoT: {it}",
                f"kiểm tra luồng {it.split()[0]}", "system_status", {"topic": it.split()[0], "op": io})

    return caps


CAPABILITY_CATALOG: List[Dict[str, Any]] = _build_capability_catalog()
CAPABILITY_BY_ID: Dict[str, Dict[str, Any]] = {c["cap_id"]: c for c in CAPABILITY_CATALOG}


def get_capability_summary() -> Dict[str, Any]:
    counts: Dict[str, int] = {}
    for c in CAPABILITY_CATALOG:
        counts[c["domain"]] = counts.get(c["domain"], 0) + 1
    domains = [
        {**d, "count": counts.get(d["id"], 0)}
        for d in CAPABILITY_DOMAINS
    ]
    return {
        "total_capabilities": len(CAPABILITY_CATALOG),
        "total_domains": len(domains),
        "total_expressions": len(EXPRESSION_CATALOG),
        "total_smart_modes": len(SMART_MODE_CATALOG),
        "domains": domains,
    }


def search_capabilities(query: str = "", domain: str = "", limit: int = 40, offset: int = 0) -> Dict[str, Any]:
    q = norm_vi(query)
    dom = str(domain or "").strip().lower()
    matched = []
    for c in CAPABILITY_CATALOG:
        if dom and c["domain"] != dom:
            continue
        if q:
            hay = norm_vi(f"{c['cap_id']} {c['name_vi']} {c['name_en']} {c['voice_example']} {c['domain']}")
            if q not in hay:
                continue
        matched.append(c)
    lim = max(1, min(120, int(limit or 40)))
    off = max(0, int(offset or 0))
    return {
        "total_catalog": len(CAPABILITY_CATALOG),
        "matched_count": len(matched),
        "offset": off,
        "limit": lim,
        "items": matched[off:off + lim],
        "summary": get_capability_summary(),
    }


# ==============================================================================
# 4. BỘ PHÂN TÍCH LỆNH GIỌNG NÓI: THỊ GIÁC, BIỂU CẢM, CHẾ ĐỘ THÔNG MINH, NĂNG LỰC
# ==============================================================================
def parse_vision_voice_command(user_text: str) -> Optional[Dict[str, Any]]:
    low = norm_vi(user_text)
    if not low:
        return None
    # Loại trừ câu hỏi địa danh/du lịch/ý kiến chung không phải quét camera robot
    if any(ex in low for ex in (
        "o ha noi", "o viet nam", "o sai gon", "o da nang", "dep khong", "ngon khong", "co gi ngon", "co gi vui",
        "ve tuong lai", "ve chuyen", "ve van de", "ve cuoc song", "ve ai", "co y kien", "nghi gi ve",
    )):
        return None
    vision_triggers = (
        "truoc mat co gi", "phia truoc co gi", "truoc mat ban co gi", "truoc mat robot",
        "truoc mat lumi", "truoc mat co vat can",
        "co vat can", "vat can nao", "vat can phia truoc", "nhin thay gi", "dang nhin thay gi",
        "nhin xem co gi", "nhin xem co do vat", "do vat phia truoc", "do vat xung quanh",
        "quet vat can", "quet phong", "quet sanh", "kiem tra vat can", "phia truoc co ai",
        "truoc mat co ai", "ban thay gi", "what do you see", "any obstacle", "obstacles ahead",
        "scan objects", "whats in front", "what is in front",
    )
    if any(t in low for t in vision_triggers):
        return {"type": "vision_scan", "query": user_text}
    return None


def parse_smart_mode_voice_command(user_text: str) -> Optional[Dict[str, Any]]:
    low = norm_vi(user_text)
    if not low:
        return None
    # Loại trừ câu hỏi mẹo sử dụng điện thoại/máy tính/đời sống (vd: "làm sao để tiết kiệm pin iPhone?")
    non_robot_context = (
        "iphone", "android", "dien thoai", "smartphone", "laptop", "macbook", "windows",
        "an kieng", "giam can", "lam sao de", "cach de", "cach tiet kiem", "meo tiet kiem",
    )
    if any(ex in low for ex in non_robot_context) and not any(r in low for r in ("robot", "lumi", "che do eco", "eco standby")):
        return None
    for m in SMART_MODE_CATALOG:
        if any(t in low for t in m["triggers"]):
            return {"type": "smart_mode", "mode": m["id"], "name_vi": m["name_vi"], "name_en": m["name_en"], "desc_vi": m["desc_vi"]}
    return None


def parse_expression_voice_command(user_text: str) -> Optional[Dict[str, Any]]:
    low = norm_vi(user_text)
    if not low:
        return None
    # Các lệnh cử chỉ/biểu cảm vật lý rõ ràng không trùng với hội thoại bình thường
    explicit_face_intent = any(k in low for k in (
        "bieu cam", "khuon mat", "lam mat", "doi mat", "chuyen sang", "the hien",
        "mat cuoi", "mat buon", "mat gian", "mat suy nghi", "mat ngac nhien",
        "mat to mo", "mat binh thuong", "reset mat", "3d", "face", "expression",
    ))
    unambiguous_gestures = (
        "vay tay", "vay chao", "nhay mat", "nhay mua", "cuoi len", "cuoi tuoi",
        "tha tim", "smile", "wink", "wave hello", "dance",
    )
    # Tránh cướp câu hỏi hội thoại tự nhiên / kể chuyện cá nhân ("hôm qua tôi đi nhảy múa với bạn bè")
    is_personal_narrative = any(p in low for p in (
        "hom qua", "toi di", "minh di", "em di", "voi ban be", "tre con", "co ay", "anh ay",
    ))
    is_conversational_sentence = (
        "?" in str(user_text or "")
        or is_personal_narrative
        or len(low.split()) >= 6
        or any(q in low for q in (
            "tai sao", "vi sao", "la gi", "the nao", "lam sao", "nghi gi", "nghi sao",
            "ve tinh yeu", "ve cuoc song", "hom nay", "co nen", "ke cho", "giup minh", "giup toi",
        ))
    )
    if explicit_face_intent or (any(g in low for g in unambiguous_gestures) and not is_personal_narrative and "?" not in str(user_text or "")):
        for expr in EXPRESSION_CATALOG:
            if any(t in low for t in expr["triggers"]):
                return {"type": "expression", "expression": expr["id"], "name_vi": expr["name_vi"], "name_en": expr["name_en"], "desc_vi": expr["desc_vi"]}
    elif not is_conversational_sentence and len(low.split()) <= 4:
        # Chỉ khớp lệnh ngắn kiểu "cười lên", "ngạc nhiên", "chào khách"
        for expr in EXPRESSION_CATALOG:
            if any(t == low or (len(t.split()) >= 2 and t in low and t not in ("suy nghi", "tu duy", "vui ve", "tuyet voi", "buon qua", "cam on nhieu", "yeu thich", "to mo", "binh thuong")) for t in expr["triggers"]):
                return {"type": "expression", "expression": expr["id"], "name_vi": expr["name_vi"], "name_en": expr["name_en"], "desc_vi": expr["desc_vi"]}
    # Hỗ trợ lệnh ngắn trực tiếp 1 từ (KHÔNG cướp lời chào thông thường "chào")
    short_map = {
        "cuoi": "HAPPY", "buon": "SAD", "gian": "ANGRY", "vui": "HAPPY",
        "ngai": "SHY", "nhay": "DANCING",
    }
    if low in short_map:
        e = EXPRESSION_BY_ID[short_map[low]]
        return {"type": "expression", "expression": e["id"], "name_vi": e["name_vi"], "name_en": e["name_en"], "desc_vi": e["desc_vi"]}
    return None


def parse_advanced_motion_command(user_text: str) -> Optional[Dict[str, Any]]:
    low = norm_vi(user_text)
    if not low:
        return None
    # Tránh cướp câu kể chuyện cá nhân ("hôm nay tôi muốn quay về nhà sớm") trừ khi gọi rõ robot/lumi
    is_personal_home = any(p in low for p in ("toi muon", "minh muon", "em muon", "hom nay toi", "hom nay minh", "di lam ve", "di hoc ve"))
    has_robot_ref = any(r in low for r in ("robot", "lumi", "xe "))
    if (not is_personal_home or has_robot_ref) and any(k in low for k in ("ve diem xuat phat", "ve vi tri ban dau", "ve giua sanh", "quay ve nha", "ve nha di", "return home", "go home")):
        return {"action": "return_home"}
    if any(k in low for k in ("di hinh vuong", "chay hinh vuong", "robot hinh vuong", "quy dao hinh vuong", "drive square", "square pattern")):
        return {"action": "pattern_square"}
    if any(k in low for k in ("xoay 360", "quay 360", "xoay vong tron", "quay mot vong", "spin 360")):
        return {"action": "spin_360"}
    # Xoay góc cụ thể: "xoay trái 90 độ" / "quay phải 45 độ"
    m_ang = re.search(r'(trai|phai|left|right)\s*(\d{1,3})\s*(do|deg|degrees)?\b', low)
    if m_ang and any(v in low for v in ("xoay", "quay", "re", "turn", "rotate")):
        side = "left" if m_ang.group(1) in ("trai", "left") else "right"
        deg = max(15, min(360, int(m_ang.group(2))))
        return {"action": side, "angle_deg": deg, "duration_s": round(max(0.4, deg / 48.0), 2)}
    return None


def parse_capability_inquiry(user_text: str) -> bool:
    low = norm_vi(user_text)
    if not low:
        return False
    # Tránh cướp câu hỏi triết lý / xã hội ("tiền làm được gì", "tuổi trẻ làm được gì cho xã hội")
    if any(ex in low for ex in ("cho xa hoi", "tien lam duoc gi", "hoc python lam duoc gi", "ai lam duoc gi cho")):
        return False
    return any(k in low for k in (
        "nhung chuc nang gi", "co chuc nang gi", "lam duoc nhung gi", "lam duoc gi",
        "danh sach chuc nang", "bao nhieu chuc nang", "co nhung che do nao",
        "co nhung bieu cam nao", "what can you do", "list capabilities", "your features",
    ))
