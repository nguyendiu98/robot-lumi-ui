#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/server/scene_worlds_3d.py
Unified 1-to-1 Registry Mapping All 10 Curated Web Scenic Themes (5 Light + 5 Dark)
+ Legacy Heritage/HPC Maps to Pure Gazebo Fortress 3D Worlds, Navigation Stations
and Semantic Physical Objects (Robot LUMI OS v10.0).
"""
import json
import os

from lumi_os.paths import REPO_ROOT

SCENE_CONFIG_FILE = os.path.join(REPO_ROOT, "config", "lumi_scene.json")
WORLDS_DIR = os.path.join(REPO_ROOT, "simulation", "worlds")

LIGHT_SCENE_IDS = (
    "daylight-slate",
    "hanoi-sunrise",
    "spring-blossom",
    "bamboo-mist",
    "halong-breeze",
)
DARK_SCENE_IDS = (
    "obsidian-core",
    "mid-autumn-night",
    "hoian-lanterns",
    "aurora-borealis",
    "milky-galaxy",
)
ALL_SCENE_3D_IDS = LIGHT_SCENE_IDS + DARK_SCENE_IDS
LEGACY_WORLD_IDS = ("vietnam", "hpc")
VALID_WORLD_IDS = ALL_SCENE_3D_IDS + LEGACY_WORLD_IDS


SCENE_3D_WORLDS = {
    # ==========================================================================
    # LEGACY WORLDS (100% BACKWARD COMPATIBLE)
    # ==========================================================================
    "vietnam": {
        "id": "vietnam",
        "name_vi": "Di sản Việt Nam (Văn Miếu Quốc Tử Giám)",
        "mode": "light",
        "sdf_file": "vietnam_heritage_lumi_world.sdf",
        "stations": [
            {"id": "khue_van_cac", "aliases": ["khue van cac", "van mieu", "quoc tu giam", "academic", "phong dao tao"], "name": "Khuê Văn Các - Văn Miếu Quốc Tử Giám", "x": -3.4, "y": 0.8},
            {"id": "chua_mot_cot", "aliases": ["chua mot cot", "dien huu", "ho sen", "dormitory", "ky tuc xa"], "name": "Chùa Một Cột & Hồ Sen", "x": -2.4, "y": 3.2},
            {"id": "ngo_mon_hue", "aliases": ["ngo mon", "kinh thanh hue", "co do hue", "lau ngu phung"], "name": "Cổng Ngọ Môn - Kinh thành Huế", "x": 0.6, "y": 4.8},
            {"id": "ho_guom", "aliases": ["ho guom", "ho hoan kiem", "cau the huc", "thap rua", "library", "thu vien"], "name": "Hồ Gươm, Cầu Thê Húc & Tháp Rùa", "x": 2.6, "y": 2.4},
            {"id": "hoi_an", "aliases": ["hoi an", "pho co", "den long", "canteen", "nha an"], "name": "Phố Cổ Hội An & Giàn Đèn Lồng", "x": -3.2, "y": -2.6},
            {"id": "bia_tien_si", "aliases": ["bia tien si", "vuon bia", "rua da", "hall", "hoi truong"], "name": "Vườn Bia Tiến Sĩ Quốc Tử Giám", "x": 3.0, "y": -2.8},
        ],
        "objects": [
            {"id": "visitor_ao_dai_1", "name_vi": "Du khách mặc Áo Dài & Nón Lá Việt Nam", "name_en": "Ao Dai Visitor", "category": "PERSON", "x": 2.40, "y": 1.35, "radius": 0.28},
            {"id": "heritage_lantern_1", "name_vi": "Đèn đá cổ sân đình (đang phát sáng)", "name_en": "Stone Lantern", "category": "OBJECT", "x": 2.45, "y": -1.35, "radius": 0.22},
            {"id": "heritage_lantern_2", "name_vi": "Đèn đá cổ phía Tây", "name_en": "Stone Lantern", "category": "OBJECT", "x": -2.65, "y": 1.45, "radius": 0.22},
            {"id": "lotus_bonsai_east", "name_vi": "Chậu Hoa Sen hồng Việt Nam", "name_en": "Pink Lotus Planter", "category": "PLANT", "x": 3.60, "y": -1.80, "radius": 0.42},
            {"id": "heritage_bench_south", "name_vi": "Ghế đá sân di sản", "name_en": "Heritage Stone Bench", "category": "FURNITURE", "x": 2.80, "y": -3.00, "radius": 0.65},
            {"id": "bamboo_grove_nw", "name_vi": "Khóm Tre Xanh làng quê Việt Nam", "name_en": "Bamboo Grove", "category": "PLANT", "x": -2.60, "y": 3.20, "radius": 0.45},
            {"id": "bamboo_grove_sw", "name_vi": "Khóm Tre Xanh Tây Nam", "name_en": "Bamboo Grove", "category": "PLANT", "x": -2.60, "y": -2.60, "radius": 0.45},
            {"id": "landmark_khue_van_cac", "name_vi": "Khuê Văn Các - Văn Miếu Quốc Tử Giám", "name_en": "Khue Van Cac", "category": "LANDMARK", "x": -5.60, "y": 0.80, "radius": 1.65},
            {"id": "landmark_chua_mot_cot", "name_vi": "Chùa Một Cột & Hồ Sen", "name_en": "One Pillar Pagoda", "category": "LANDMARK", "x": -4.20, "y": 5.40, "radius": 1.85},
            {"id": "landmark_ngo_mon_hue", "name_vi": "Cổng Ngọ Môn - Kinh thành Huế", "name_en": "Ngo Mon Hue", "category": "LANDMARK", "x": 0.60, "y": 6.80, "radius": 1.80},
            {"id": "landmark_ho_guom_the_huc", "name_vi": "Hồ Gươm, Cầu Thê Húc đỏ son & Tháp Rùa", "name_en": "Hoan Kiem & The Huc", "category": "LANDMARK", "x": 5.20, "y": 4.40, "radius": 2.10},
            {"id": "landmark_hoi_an", "name_vi": "Phố Cổ Hội An & Giàn Đèn Lồng", "name_en": "Hoi An Lanterns", "category": "LANDMARK", "x": -5.20, "y": -4.60, "radius": 1.65},
            {"id": "landmark_bia_tien_si", "name_vi": "Vườn Bia Tiến Sĩ Quốc Tử Giám", "name_en": "Doctorate Steles", "category": "LANDMARK", "x": 5.00, "y": -4.60, "radius": 1.45},
        ],
    },
    "hpc": {
        "id": "hpc",
        "name_vi": "Sảnh Trường HPC",
        "mode": "light",
        "sdf_file": "hpc_campus_lumi_world.sdf",
        "stations": [
            {"id": "academic", "aliases": ["academic_office", "phong dao tao", "dao tao", "a2 102"], "name": "Phòng Đào tạo A2-102", "x": -3.3, "y": 3.1},
            {"id": "library", "aliases": ["thu vien", "library", "sach"], "name": "Thư viện trung tâm", "x": 3.2, "y": 3.0},
            {"id": "hall", "aliases": ["hall_a", "hoi truong", "hoi truong a"], "name": "Hội trường A", "x": 3.0, "y": -3.0},
            {"id": "canteen", "aliases": ["nha an", "canteen", "cantin"], "name": "Canteen HPC", "x": -3.0, "y": -3.0},
            {"id": "dormitory", "aliases": ["dorm", "ky tuc xa", "ktx"], "name": "Ký túc xá HPC", "x": 0.0, "y": 3.8},
        ],
        "objects": [
            {"id": "visitor_student_1", "name_vi": "Sinh viên / Khách tham quan", "name_en": "Campus Visitor", "category": "PERSON", "x": 2.40, "y": 0.90, "radius": 0.25},
            {"id": "safety_cone_1", "name_vi": "Cọc tiêu cảnh báo an toàn", "name_en": "Safety Cone", "category": "OBSTACLE", "x": 2.35, "y": -0.88, "radius": 0.20},
            {"id": "safety_cone_2", "name_vi": "Cọc tiêu cảnh báo lối đi", "name_en": "Safety Cone", "category": "OBSTACLE", "x": -2.55, "y": 0.95, "radius": 0.20},
            {"id": "book_cart_obstacle", "name_vi": "Xe đẩy sách thư viện", "name_en": "Library Book Cart", "category": "OBJECT", "x": 3.40, "y": 1.55, "radius": 0.42},
            {"id": "lobby_bench_west", "name_vi": "Ghế chờ sảnh HPC", "name_en": "Lobby Bench", "category": "FURNITURE", "x": -2.50, "y": -1.75, "radius": 0.65},
            {"id": "station_academic_office", "name_vi": "Quầy Phòng Đào tạo A2-102", "name_en": "Academic Office", "category": "STATION", "x": -4.40, "y": 4.40, "radius": 1.00},
            {"id": "station_library", "name_vi": "Thư viện trung tâm", "name_en": "Central Library", "category": "STATION", "x": 4.40, "y": 4.40, "radius": 1.05},
            {"id": "station_hall_a", "name_vi": "Hội trường A", "name_en": "Grand Hall A", "category": "STATION", "x": 4.40, "y": -4.40, "radius": 1.10},
            {"id": "station_canteen", "name_vi": "Canteen HPC", "name_en": "Campus Canteen", "category": "STATION", "x": -4.40, "y": -4.40, "radius": 1.00},
            {"id": "station_dorm", "name_vi": "Cổng Ký túc xá HPC", "name_en": "Dormitory Arch", "category": "STATION", "x": 0.00, "y": 5.10, "radius": 1.00},
        ],
    },
    # ==========================================================================
    # 5 LIGHT SCENIC 3D WORLDS (MATCHING WEB HMI SCENES 1-5)
    # ==========================================================================
    "daylight-slate": {
        "id": "daylight-slate",
        "name_vi": "Sảnh Bách khoa Sáng",
        "mode": "light",
        "sdf_file": "scene_daylight-slate.sdf",
        "stations": [
            {"id": "khue_van_atrium", "aliases": ["khue van cac", "sanh chinh", "atrium"], "name": "Sảnh Di sản Khuê Văn Các", "x": -3.2, "y": 0.6},
            {"id": "academic", "aliases": ["phong dao tao", "a2 102", "dao tao"], "name": "Phòng Đào tạo A2-102", "x": -3.4, "y": 3.8},
            {"id": "library", "aliases": ["thu vien", "library"], "name": "Thư viện Trung tâm HPC", "x": 3.4, "y": 3.8},
            {"id": "hall", "aliases": ["hoi truong", "hoi truong a"], "name": "Hội trường A Bách khoa", "x": 3.4, "y": -3.4},
            {"id": "canteen", "aliases": ["canteen", "nha an"], "name": "Khu Nghỉ & Canteen Sáng", "x": -3.4, "y": -3.4},
        ],
        "objects": [
            {"id": "atrium_khue_van", "name_vi": "Khuê Văn Các Sảnh Bách khoa", "name_en": "Khue Van Atrium", "category": "LANDMARK", "x": -5.6, "y": 0.6, "radius": 1.65},
            {"id": "hpc_pavilion_ne", "name_vi": "Tòa Thư viện Kính HPC", "name_en": "Glass Library Hall", "category": "STATION", "x": 5.4, "y": 5.2, "radius": 1.55},
            {"id": "hpc_pavilion_nw", "name_vi": "Khu Đào tạo A2-102", "name_en": "Academic Pavilion", "category": "STATION", "x": -5.2, "y": 5.2, "radius": 1.55},
            {"id": "hpc_pavilion_se", "name_vi": "Hội trường A Hiện đại", "name_en": "Grand Hall A", "category": "STATION", "x": 5.4, "y": -5.0, "radius": 1.55},
            {"id": "hpc_pavilion_sw", "name_vi": "Khu Canteen & Sảnh Xanh", "name_en": "Campus Canteen", "category": "STATION", "x": -5.2, "y": -5.0, "radius": 1.55},
            {"id": "visitor_campus", "name_vi": "Sinh viên & Khách tham quan", "name_en": "Campus Visitor", "category": "PERSON", "x": 2.4, "y": 1.2, "radius": 0.28},
            {"id": "stone_lantern_e", "name_vi": "Đèn trụ kiến trúc sảnh", "name_en": "Plaza Lamp", "category": "OBJECT", "x": 2.6, "y": -1.6, "radius": 0.24},
        ],
    },
    "hanoi-sunrise": {
        "id": "hanoi-sunrise",
        "name_vi": "Bình minh Hồ Tây",
        "mode": "light",
        "sdf_file": "scene_hanoi-sunrise.sdf",
        "stations": [
            {"id": "tran_quoc", "aliases": ["chua tran quoc", "tran quoc", "bao thap"], "name": "Chùa Trấn Quốc Hồ Tây", "x": 3.4, "y": 3.2},
            {"id": "nhat_tan_view", "aliases": ["cau nhat tan", "nhat tan", "binh minh"], "name": "Đài Ngắm Cầu Nhật Tân", "x": 0.0, "y": 4.8},
            {"id": "one_pillar", "aliases": ["chua mot cot", "dai lien hoa"], "name": "Đài Liên Hoa & Hồ Sen", "x": -3.2, "y": 3.0},
            {"id": "lotus_pier", "aliases": ["dam sen", "ho sen", "sen ho tay"], "name": "Bến Sen Bình Minh", "x": 3.2, "y": -3.0},
            {"id": "willow_walk", "aliases": ["hang lieu", "ven ho", "ho tay"], "name": "Đường Liễu Ven Hồ Tây", "x": -3.4, "y": -2.8},
        ],
        "objects": [
            {"id": "tran_quoc_stupa", "name_vi": "Bảo tháp 7 tầng Chùa Trấn Quốc", "name_en": "Tran Quoc Stupa", "category": "LANDMARK", "x": 5.6, "y": 4.8, "radius": 1.80},
            {"id": "chua_mot_cot_west", "name_vi": "Đài Liên Hoa Chùa Một Cột", "name_en": "Lotus Shrine", "category": "LANDMARK", "x": -5.2, "y": 4.6, "radius": 1.85},
            {"id": "sunrise_bridge_view", "name_vi": "Cổng Ngắm Bình Minh Hồ Tây", "name_en": "Sunrise Terrace Gate", "category": "LANDMARK", "x": 0.0, "y": 7.0, "radius": 1.60},
            {"id": "lotus_urn_se", "name_vi": "Chậu Sen Hồng Hồ Tây", "name_en": "West Lake Lotus Urn", "category": "PLANT", "x": 4.2, "y": -3.8, "radius": 0.45},
            {"id": "visitor_sunrise", "name_vi": "Du khách ngắm bình minh", "name_en": "Sunrise Visitor", "category": "PERSON", "x": 2.3, "y": 1.1, "radius": 0.28},
            {"id": "sunrise_lantern_1", "name_vi": "Đèn đá ven hồ", "name_en": "Lakeside Lantern", "category": "OBJECT", "x": -2.6, "y": -1.8, "radius": 0.24},
        ],
    },
    "spring-blossom": {
        "id": "spring-blossom",
        "name_vi": "Xuân Hoa Đào Hà Nội",
        "mode": "light",
        "sdf_file": "scene_spring-blossom.sdf",
        "stations": [
            {"id": "tet_gate", "aliases": ["cong xuan", "cong tet", "khanh tet"], "name": "Cổng Chào Xuân Đỏ Vàng", "x": 0.0, "y": 4.6},
            {"id": "peach_garden_e", "aliases": ["vuon dao", "hoa dao", "dao nhat tan"], "name": "Vườn Đào Cổ Thụ Nhật Tân", "x": 3.4, "y": 2.6},
            {"id": "spring_pavilion", "aliases": ["dinh xuan", "khue van cac"], "name": "Đình Xuân Khuê Văn Các", "x": -3.4, "y": 1.2},
            {"id": "kumquat_walk", "aliases": ["quat canh", "cho hoa", "ngay tet"], "name": "Lối Quất Cảnh Ngày Tết", "x": 3.2, "y": -3.0},
            {"id": "blossom_lane", "aliases": ["duong hoa", "hoa dao tay"], "name": "Góc Thưởng Trà Hoa Đào", "x": -3.2, "y": -3.0},
        ],
        "objects": [
            {"id": "tet_blossom_gate_n", "name_vi": "Cổng Xuân Khánh Tết Đỏ Vàng", "name_en": "Tet Spring Gate", "category": "LANDMARK", "x": 0.0, "y": 6.6, "radius": 1.65},
            {"id": "peach_tree_ne", "name_vi": "Cây Đào Cổ Thụ Hoa Hồng Rực", "name_en": "Ancient Peach Tree", "category": "PLANT", "x": 5.2, "y": 4.2, "radius": 1.35},
            {"id": "peach_tree_nw", "name_vi": "Cây Đào Phai Thắm Tây Bắc", "name_en": "Blossom Peach Tree", "category": "PLANT", "x": -4.6, "y": 5.0, "radius": 1.35},
            {"id": "peach_tree_sw", "name_vi": "Cây Đào Xuân Tây Nam", "name_en": "Spring Peach Tree", "category": "PLANT", "x": -5.0, "y": -4.4, "radius": 1.35},
            {"id": "spring_khue_van", "name_vi": "Khuê Văn Các Mùa Xuân", "name_en": "Spring Khue Van Cac", "category": "LANDMARK", "x": -5.6, "y": 0.8, "radius": 1.65},
            {"id": "kumquat_display_se", "name_vi": "Tiểu cảnh Quất Vàng Ngày Tết", "name_en": "Golden Kumquat", "category": "PLANT", "x": 4.8, "y": -4.2, "radius": 0.90},
            {"id": "visitor_tet", "name_vi": "Du khách Áo Dài du xuân", "name_en": "Spring Ao Dai Visitor", "category": "PERSON", "x": 2.4, "y": 1.2, "radius": 0.28},
        ],
    },
    "bamboo-mist": {
        "id": "bamboo-mist",
        "name_vi": "Rừng Trúc Sương Sớm",
        "mode": "light",
        "sdf_file": "scene_bamboo-mist.sdf",
        "stations": [
            {"id": "zen_pavilion", "aliases": ["dinh truc", "vong nguyet", "thien"], "name": "Đình Trúc Vọng Nguyệt", "x": 0.0, "y": 4.4},
            {"id": "stone_bridge", "aliases": ["cau da", "ho suong", "suong mai"], "name": "Cầu Đá Rêu Phong Yên Tử", "x": 3.4, "y": 2.4},
            {"id": "bamboo_east", "aliases": ["rung truc", "truc xanh"], "name": "Rừng Trúc Sương Sớm Đông", "x": 3.2, "y": -3.0},
            {"id": "bamboo_west", "aliases": ["vuon thien", "tre truc"], "name": "Lối Trúc Thiền Tịnh Tây", "x": -3.4, "y": 2.0},
            {"id": "mist_lanterns", "aliases": ["den da", "vuon da"], "name": "Vườn Đèn Đá Cổ Sương Mai", "x": -3.2, "y": -3.0},
        ],
        "objects": [
            {"id": "zen_pavilion_n", "name_vi": "Đình Thiền Vọng Nguyệt 2 tầng", "name_en": "Zen Bamboo Pavilion", "category": "LANDMARK", "x": 0.0, "y": 6.4, "radius": 1.75},
            {"id": "zen_bridge_ne", "name_vi": "Cầu Đá Vòm Cong & Hồ Ngọc", "name_en": "Zen Stone Arch Bridge", "category": "LANDMARK", "x": 5.2, "y": 3.8, "radius": 1.85},
            {"id": "bamboo_grove_w1", "name_vi": "Rừng Trúc Xanh Phía Tây", "name_en": "Bamboo Grove West", "category": "PLANT", "x": -5.2, "y": 2.4, "radius": 1.15},
            {"id": "bamboo_grove_w2", "name_vi": "Khóm Trúc Yên Tử Tây Nam", "name_en": "Bamboo Grove SW", "category": "PLANT", "x": -4.8, "y": -4.4, "radius": 1.15},
            {"id": "bamboo_grove_e1", "name_vi": "Khóm Trúc Yên Tử Đông Nam", "name_en": "Bamboo Grove SE", "category": "PLANT", "x": 4.8, "y": -4.4, "radius": 1.15},
            {"id": "stone_lantern_mist_1", "name_vi": "Đèn đá rêu phong", "name_en": "Moss Stone Lantern", "category": "OBJECT", "x": -2.5, "y": -1.5, "radius": 0.25},
            {"id": "stone_lantern_mist_2", "name_vi": "Đèn đá lối thiền", "name_en": "Zen Stone Lantern", "category": "OBJECT", "x": 2.5, "y": -1.5, "radius": 0.25},
        ],
    },
    "halong-breeze": {
        "id": "halong-breeze",
        "name_vi": "Biển Xanh Hạ Long",
        "mode": "light",
        "sdf_file": "scene_halong-breeze.sdf",
        "stations": [
            {"id": "hon_trong_mai_deck", "aliases": ["hon trong mai", "trong mai", "vinh ha long"], "name": "Đài Ngắm Hòn Trống Mái", "x": 3.2, "y": 3.4},
            {"id": "junk_harbor", "aliases": ["thuyen buom", "canh doi", "ben thuyen"], "name": "Bến Thuyền Buồm Cánh Dơi", "x": -3.2, "y": 3.4},
            {"id": "pier_lighthouse", "aliases": ["hai dang", "ngon hai dang", "dai quan sat"], "name": "Hải Đăng Vịnh Hạ Long", "x": 0.0, "y": 4.6},
            {"id": "emerald_bay", "aliases": ["bien ngoc", "ban cong bien"], "name": "Ban Công Biển Ngọc Đông", "x": 3.4, "y": -3.0},
            {"id": "coastal_walk", "aliases": ["cau go", "ben cang", "ha long"], "name": "Cầu Gỗ Di Sản Bờ Vịnh", "x": -3.4, "y": -3.0},
        ],
        "objects": [
            {"id": "lighthouse_north", "name_vi": "Ngọn Hải Đăng Vịnh Hạ Long", "name_en": "Ha Long Lighthouse", "category": "LANDMARK", "x": 0.0, "y": 6.6, "radius": 1.30},
            {"id": "pier_gazebo_se", "name_vi": "Chòi Gỗ Ngắm Vịnh Biển", "name_en": "Bay Overlook Gazebo", "category": "LANDMARK", "x": 5.2, "y": -4.6, "radius": 1.45},
            {"id": "pier_anchor_sw", "name_vi": "Cột Neo & Biển Chỉ Dẫn Vịnh", "name_en": "Harbor Bollard Post", "category": "OBJECT", "x": -5.0, "y": -4.6, "radius": 0.85},
            {"id": "visitor_bay", "name_vi": "Du khách tham quan Vịnh Hạ Long", "name_en": "Bay Visitor", "category": "PERSON", "x": 2.4, "y": 1.4, "radius": 0.28},
            {"id": "pier_lantern_e", "name_vi": "Đèn cầu cảng biển", "name_en": "Pier Lantern", "category": "OBJECT", "x": 2.8, "y": -1.4, "radius": 0.24},
            {"id": "pier_lantern_w", "name_vi": "Đèn cầu cảng phía Tây", "name_en": "West Pier Lantern", "category": "OBJECT", "x": -2.8, "y": 1.4, "radius": 0.24},
        ],
    },
    # ==========================================================================
    # 5 DARK SCENIC 3D WORLDS (MATCHING WEB HMI SCENES 6-10)
    # ==========================================================================
    "obsidian-core": {
        "id": "obsidian-core",
        "name_vi": "Đêm Công nghệ Obsidian",
        "mode": "dark",
        "sdf_file": "scene_obsidian-core.sdf",
        "stations": [
            {"id": "core_ring", "aliases": ["loi quy dao", "obsidian", "core"], "name": "Lõi Quỹ Đạo LUMI Core", "x": 0.0, "y": 4.2},
            {"id": "ai_command", "aliases": ["dieu phoi ai", "ai", "command"], "name": "Trạm Điều Phối AI", "x": 3.4, "y": 3.0},
            {"id": "lidar_cal_bay", "aliases": ["lidar", "cam bien", "hieu chuan"], "name": "Khu Hiệu Chuẩn LiDAR 360", "x": -3.4, "y": 3.0},
            {"id": "edge_server", "aliases": ["may chu", "server", "tram bien"], "name": "Cụm Máy Chủ Trạm Biên", "x": 3.4, "y": -3.2},
            {"id": "charging_dock", "aliases": ["tram sac", "dock", "pin"], "name": "Trạm Sạc Tự Động", "x": -3.4, "y": -3.2},
        ],
        "objects": [
            {"id": "orbital_core_n", "name_vi": "Tượng đài Lõi Quỹ Đạo LUMI", "name_en": "Orbital Core Ring", "category": "LANDMARK", "x": 0.0, "y": 6.4, "radius": 1.75},
            {"id": "tech_pylon_ne", "name_vi": "Trụ Telemetry AI Đông Bắc", "name_en": "AI Telemetry Pylon", "category": "STATION", "x": 5.2, "y": 4.8, "radius": 0.90},
            {"id": "tech_pylon_nw", "name_vi": "Trụ Hiệu chuẩn LiDAR Tây Bắc", "name_en": "LiDAR Cal Pylon", "category": "STATION", "x": -5.2, "y": 4.8, "radius": 0.90},
            {"id": "tech_pylon_se", "name_vi": "Cụm Server Edge Đông Nam", "name_en": "Edge Server Rack", "category": "STATION", "x": 5.2, "y": -4.8, "radius": 0.90},
            {"id": "tech_pylon_sw", "name_vi": "Trạm Sạc Robot Tây Nam", "name_en": "Charging Dock", "category": "STATION", "x": -5.2, "y": -4.8, "radius": 0.90},
            {"id": "beacon_e", "name_vi": "Đèn dẫn hướng Cyber Đông", "name_en": "Cyber Beacon", "category": "OBJECT", "x": 2.6, "y": -1.2, "radius": 0.25},
        ],
    },
    "mid-autumn-night": {
        "id": "mid-autumn-night",
        "name_vi": "Trung thu Đêm Hội Vàng Cam",
        "mode": "dark",
        "sdf_file": "scene_mid-autumn-night.sdf",
        "stations": [
            {"id": "lantern_arch", "aliases": ["den ong sao", "ca chep", "cong trung thu", "trung thu"], "name": "Cổng Đèn Ông Sao & Cá Chép", "x": 0.0, "y": 4.6},
            {"id": "moon_bridge", "aliases": ["cau trang", "cau den long", "den long do"], "name": "Cầu Trăng Đèn Lồng Đỏ", "x": 3.4, "y": 2.8},
            {"id": "lion_dance_stage", "aliases": ["mua lan", "trong hoi", "san khau"], "name": "Sân Khấu Múa Lân Trống Hội", "x": -3.4, "y": 2.4},
            {"id": "river_lantern_pier", "aliases": ["hoa dang", "tha den", "song vang"], "name": "Bến Thả Hoa Đăng Sông Vàng", "x": 3.2, "y": -3.2},
            {"id": "dragon_boat_dock", "aliases": ["thuyen rong", "dem ram", "pha co"], "name": "Bến Thuyền Rồng Đêm Rằm", "x": -3.2, "y": -3.2},
        ],
        "objects": [
            {"id": "mid_autumn_arch_n", "name_vi": "Cổng Đèn Ông Sao & Cá Chép Vàng Đỏ", "name_en": "Star & Carp Lantern Arch", "category": "LANDMARK", "x": 0.0, "y": 6.6, "radius": 1.65},
            {"id": "mid_autumn_bridge_ne", "name_vi": "Cầu Trăng Đèn Lồng Đỏ Rực", "name_en": "Red Lantern Moon Bridge", "category": "LANDMARK", "x": 5.2, "y": 4.4, "radius": 1.85},
            {"id": "lion_stage_nw", "name_vi": "Đình Múa Lân & Trống Hội Đêm Rằm", "name_en": "Lion Dance Pavilion", "category": "LANDMARK", "x": -5.4, "y": 3.8, "radius": 1.75},
            {"id": "festival_tea_se", "name_vi": "Bàn Phá Cỗ Trung Thu & Bánh Nướng", "name_en": "Mooncake Tea Pavilion", "category": "STATION", "x": 5.0, "y": -4.6, "radius": 1.35},
            {"id": "festival_lantern_sw", "name_vi": "Tháp Đèn Lồng Kéo Quân Đỏ Vàng", "name_en": "Festival Lantern Tower", "category": "LANDMARK", "x": -5.0, "y": -4.6, "radius": 1.25},
            {"id": "visitor_mid_autumn", "name_vi": "Khách Du Hội Rước Đèn Đêm Rằm", "name_en": "Festival Visitor", "category": "PERSON", "x": 2.4, "y": 1.2, "radius": 0.28},
            {"id": "red_lantern_post_e", "name_vi": "Cột Đèn Lồng Đỏ Son", "name_en": "Red Silk Lantern Post", "category": "OBJECT", "x": 2.6, "y": -1.4, "radius": 0.25},
            {"id": "red_lantern_post_w", "name_vi": "Cột Đèn Lồng Vàng Cam", "name_en": "Golden Lantern Post", "category": "OBJECT", "x": -2.6, "y": -1.4, "radius": 0.25},
        ],
    },
    "hoian-lanterns": {
        "id": "hoian-lanterns",
        "name_vi": "Phố cổ Hội An Chạng vạng",
        "mode": "dark",
        "sdf_file": "scene_hoian-lanterns.sdf",
        "stations": [
            {"id": "chua_cau", "aliases": ["chua cau", "cau nhat ban", "hoi an"], "name": "Chùa Cầu Hội An", "x": 0.0, "y": 4.8},
            {"id": "tran_phu_east", "aliases": ["tran phu", "pho den long", "nha co dong"], "name": "Phố Đèn Lồng Trần Phú (Đông)", "x": 2.4, "y": 2.0},
            {"id": "bougainvillea_west", "aliases": ["hoa giay", "nha co tay", "cua go xanh"], "name": "Nhà Cổ Giàn Hoa Giấy (Tây)", "x": -2.4, "y": 2.0},
            {"id": "lantern_workshop", "aliases": ["xuong den long", "den lua", "thu cong"], "name": "Xưởng Đèn Lồng Lụa Thủ Công", "x": 2.4, "y": -3.2},
            {"id": "twilight_corner", "aliases": ["chang vang", "xe dap co", "ngat tu"], "name": "Góc Phố Chạng Vạng & Xe Đạp Cổ", "x": -2.4, "y": -3.2},
        ],
        "objects": [
            {"id": "hoian_chua_cau_n", "name_vi": "Chùa Cầu Hội An Chạng Vạng", "name_en": "Hoi An Covered Bridge", "category": "LANDMARK", "x": 0.0, "y": 6.8, "radius": 1.85},
            {"id": "hoian_row_west", "name_vi": "Dãy Nhà Cổ Tường Vàng Cửa Xanh (Tây)", "name_en": "West Ochre Shophouses", "category": "LANDMARK", "x": -5.6, "y": 0.0, "radius": 1.65},
            {"id": "hoian_row_east", "name_vi": "Dãy Nhà Cổ Giàn Hoa Giấy (Đông)", "name_en": "East Ochre Shophouses", "category": "LANDMARK", "x": 5.6, "y": 0.0, "radius": 1.65},
            {"id": "hoian_bicycle_sw", "name_vi": "Xe Đạp Cổ Hội An Bên Thềm Phố", "name_en": "Vintage Hoi An Bicycle", "category": "OBJECT", "x": -3.3, "y": -3.2, "radius": 0.55},
            {"id": "hoian_lantern_stand_se", "name_vi": "Quầy Đèn Lồng Lụa Đủ Sắc", "name_en": "Silk Lantern Stall", "category": "STATION", "x": 3.4, "y": -3.4, "radius": 0.75},
            {"id": "visitor_hoian", "name_vi": "Du khách dạo Phố cổ Hội An", "name_en": "Hoi An Visitor", "category": "PERSON", "x": 2.2, "y": 1.0, "radius": 0.28},
        ],
    },
    "aurora-borealis": {
        "id": "aurora-borealis",
        "name_vi": "Đêm Cực quang Bắc cực",
        "mode": "dark",
        "sdf_file": "scene_aurora-borealis.sdf",
        "stations": [
            {"id": "aurora_overlook", "aliases": ["cuc quang", "bac cuc", "dai ngam"], "name": "Đài Ngắm Cực Quang Bắc Cực", "x": 0.0, "y": 4.6},
            {"id": "nordic_village_e", "aliases": ["lang go", "nha go", "nordic"], "name": "Làng Nhà Gỗ Ấm Áp Bắc Âu", "x": 3.4, "y": 2.6},
            {"id": "fjord_ice_pier", "aliases": ["vinh bang", "fjord", "tang bang"], "name": "Bến Băng Vịnh Fjord", "x": -3.4, "y": 2.8},
            {"id": "spruce_trail", "aliases": ["rung thong", "thong tuyet"], "name": "Lối Rừng Thông Tuyết Phủ", "x": 3.4, "y": -3.0},
            {"id": "polar_beacon", "aliases": ["tram khi tuong", "tram cuc"], "name": "Trạm Nghiên Cứu Vùng Cực", "x": -3.4, "y": -3.0},
        ],
        "objects": [
            {"id": "nordic_cabin_ne", "name_vi": "Nhà Gỗ Chữ A Bắc Âu Sáng Đèn", "name_en": "Nordic Timber Cabin", "category": "LANDMARK", "x": 5.4, "y": 4.2, "radius": 1.65},
            {"id": "nordic_cabin_nw", "name_vi": "Trạm Quan Trắc Cực Quang", "name_en": "Aurora Research Cabin", "category": "LANDMARK", "x": -5.4, "y": 4.4, "radius": 1.65},
            {"id": "aurora_monolith_n", "name_vi": "Đài Gương Cực Quang Pha Lê", "name_en": "Aurora Crystal Beacon", "category": "LANDMARK", "x": 0.0, "y": 6.6, "radius": 1.15},
            {"id": "snow_pines_se", "name_vi": "Rừng Thông Tuyết Bắc Cực", "name_en": "Snowy Spruce Grove", "category": "PLANT", "x": 5.0, "y": -4.6, "radius": 1.35},
            {"id": "snow_pines_sw", "name_vi": "Cụm Thông Tuyết Tây Nam", "name_en": "Arctic Pine Clump", "category": "PLANT", "x": -5.0, "y": -4.6, "radius": 1.35},
            {"id": "arctic_lamp_e", "name_vi": "Đèn Sưởi Lối Tuyết", "name_en": "Arctic Trail Lamp", "category": "OBJECT", "x": 2.6, "y": -1.4, "radius": 0.25},
        ],
    },
    "milky-galaxy": {
        "id": "milky-galaxy",
        "name_vi": "Dải Ngân hà Sao đêm",
        "mode": "dark",
        "sdf_file": "scene_milky-galaxy.sdf",
        "stations": [
            {"id": "main_observatory", "aliases": ["dai thien van", "kinh vien vong", "ngan ha"], "name": "Đài Thiên Văn Chính", "x": 0.0, "y": 4.4},
            {"id": "east_dome", "aliases": ["mai vom dong", "vien vong"], "name": "Mái Vòm Kính Viễn Vọng Đông", "x": 3.4, "y": 2.8},
            {"id": "armillary_plaza", "aliases": ["hon thien nghi", "ban do sao"], "name": "Tượng Đài Hỗn Thiên Nghi", "x": -3.4, "y": 2.6},
            {"id": "star_mirror_lake", "aliases": ["ho guong sao", "ho nui"], "name": "Hồ Gương Phản Chiếu Ngân Hà", "x": 3.2, "y": -3.2},
            {"id": "saturn_terrace", "aliases": ["tho tinh", "sao tho", "dai quan sat"], "name": "Đài Quan Sát Thổ Tinh", "x": -3.2, "y": -3.2},
        ],
        "objects": [
            {"id": "observatory_main_n", "name_vi": "Đài Thiên Văn Mái Vòm Chính", "name_en": "Main Observatory Dome", "category": "LANDMARK", "x": 0.0, "y": 6.6, "radius": 1.85},
            {"id": "observatory_east_ne", "name_vi": "Mái Vòm Thiên Văn Phía Đông", "name_en": "East Observatory Dome", "category": "LANDMARK", "x": 5.4, "y": 4.4, "radius": 1.55},
            {"id": "armillary_west_nw", "name_vi": "Hỗn Thiên Nghi Vàng Ánh Sao", "name_en": "Golden Armillary Sphere", "category": "LANDMARK", "x": -5.2, "y": 4.0, "radius": 1.35},
            {"id": "star_pillar_se", "name_vi": "Trụ Bản Đồ Chòm Sao Đông Nam", "name_en": "Constellation Pillar", "category": "STATION", "x": 5.0, "y": -4.6, "radius": 0.90},
            {"id": "star_pillar_sw", "name_vi": "Đài Kính Thiên Văn Tây Nam", "name_en": "Telescope Terrace", "category": "STATION", "x": -5.0, "y": -4.6, "radius": 0.90},
            {"id": "cosmic_beacon_e", "name_vi": "Đèn Định Vị Tinh Cầu", "name_en": "Starlight Beacon", "category": "OBJECT", "x": 2.6, "y": -1.3, "radius": 0.25},
        ],
    },
}


def normalize_world_id(world: str = None, fallback: str = None) -> str:
    """Chuẩn hóa mã thế giới 3D an toàn với mọi kiểu đầu vào (hỗ trợ đủ 10 phong cảnh Sáng/Tối + vietnam/hpc) (#80)."""
    raw = world.strip().lower() if isinstance(world, str) else ""
    if raw in SCENE_3D_WORLDS:
        return raw
    fb = fallback.strip().lower() if isinstance(fallback, str) else ""
    if fb and fb in SCENE_3D_WORLDS:
        return fb
    return read_configured_scene_world()


def read_configured_scene_world(default: str = "vietnam") -> str:
    """Đọc phong cảnh đang cấu hình tại config/lumi_scene.json để Gazebo 3D tự khớp 1-1."""
    if os.path.isfile(SCENE_CONFIG_FILE):
        try:
            with open(SCENE_CONFIG_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                sid = str(raw.get("scene_id") or "").strip().lower()
                if sid in ALL_SCENE_3D_IDS:
                    return sid
        except Exception:
            pass
    env_w = str(os.environ.get("LUMI_GAZEBO_WORLD") or "").strip().lower()
    if env_w in SCENE_3D_WORLDS:
        return env_w
    return default if default in SCENE_3D_WORLDS else "vietnam"


def get_world_meta(world: str = None) -> dict:
    wid = normalize_world_id(world)
    return SCENE_3D_WORLDS[wid]


def get_world_sdf_path(world: str = None) -> str:
    meta = get_world_meta(world)
    return os.path.join(WORLDS_DIR, meta["sdf_file"])


def get_world_stations_list(world: str = None) -> list:
    meta = get_world_meta(world)
    return [dict(st) for st in meta["stations"]]


def get_world_objects_list(world: str = None) -> list:
    meta = get_world_meta(world)
    return [dict(obj) for obj in meta["objects"]]
