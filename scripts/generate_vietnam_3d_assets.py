#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
STUDIO 3D ASSET GENERATOR — QUẢNG TRƯỜNG DI SẢN VIỆT NAM (VĂN MIẾU QUỐC TỬ GIÁM)
================================================================================
Tự động sinh trọn bộ 16 chất liệu độ phân giải cao (PNG) và 12 mô hình lưới 3D
kiến trúc uốn cong tỉ mỉ (.obj + .mtl kèm pháp tuyến mượt vn và tọa độ UV vt)
chạy mượt 60 FPS tăng tốc phần cứng trên Gazebo Fortress (GPU NVIDIA RTX 3050).
"""

import math
import os
import random
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT_DIR, "simulation", "models", "vietnam_heritage")
TEX_DIR = os.path.join(MODEL_DIR, "textures")
MESH_DIR = os.path.join(MODEL_DIR, "meshes")


# ==============================================================================
# 1. PROCEDURAL HIGH-RES VIETNAMESE ARCHITECTURAL TEXTURES (PNG)
# ==============================================================================
def _add_noise(arr: np.ndarray, strength: float = 8.0, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, strength, arr.shape)
    return np.clip(arr.astype(np.float32) + noise, 0, 255).astype(np.uint8)


def generate_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    rng = random.Random(2026)

    # 1. Bat Trang Terracotta Heritage Courtyard Tiles (1024x1024)
    sz = 1024
    img = Image.new("RGB", (sz, sz), (176, 104, 72))
    dr = ImageDraw.Draw(img)
    tile = 128
    for gy in range(0, sz, tile):
        for gx in range(0, sz, tile):
            r = 178 + rng.randint(-14, 14)
            g = 96 + rng.randint(-10, 10)
            b = 64 + rng.randint(-8, 8)
            dr.rectangle([gx + 3, gy + 3, gx + tile - 4, gy + tile - 4], fill=(r, g, b))
            # Subtle inner terracotta kiln bevel highlight
            dr.rectangle([gx + 6, gy + 6, gx + tile - 7, gy + tile - 7], outline=(min(255, r + 14), min(255, g + 10), min(255, b + 8)), width=2)
            # Mortar line with faint moss hint
            m_col = (118, 92, 74) if rng.random() > 0.25 else (102, 108, 76)
            dr.rectangle([gx, gy, gx + tile - 1, gy + tile - 1], outline=m_col, width=3)
    arr = _add_noise(np.array(img), 9.0, seed=1)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "bat_trang_tiles.png"))

    # 2. Thanh Hoa Blue-Grey Limestone Slabs (512x512)
    sz = 512
    img = Image.new("RGB", (sz, sz), (138, 146, 152))
    dr = ImageDraw.Draw(img)
    for row in range(8):
        y0 = row * 64
        off = 32 if row % 2 else 0
        for col in range(-1, 5):
            x0 = col * 128 + off
            v = rng.randint(-10, 10)
            dr.rectangle([x0 + 2, y0 + 2, x0 + 125, y0 + 61], fill=(142 + v, 150 + v, 156 + v), outline=(98, 106, 112), width=2)
    arr = _add_noise(np.array(img), 8.0, seed=2)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "thanh_hoa_stone.png"))

    # 3. Dong Son Bronze Drum Medallion (Ngoc Lu, 1024x1024)
    sz = 1024
    c = sz // 2
    img = Image.new("RGB", (sz, sz), (146, 112, 42))
    dr = ImageDraw.Draw(img)
    # Concentric patinated bronze rings
    rings = [
        (500, (132, 96, 32)), (470, (194, 152, 54)), (445, (124, 92, 34)),
        (390, (186, 144, 48)), (372, (118, 86, 30)), (290, (176, 134, 46)),
        (268, (112, 82, 28)), (196, (198, 156, 56)), (178, (128, 92, 32)),
    ]
    for rad, col in rings:
        dr.ellipse([c - rad, c - rad, c + rad, c + rad], fill=col, outline=(88, 62, 20), width=4)
    # Sawtooth geometric ring
    for i in range(60):
        a0 = 2 * math.pi * i / 60.0
        a1 = 2 * math.pi * (i + 0.5) / 60.0
        a2 = 2 * math.pi * (i + 1.0) / 60.0
        pts = [
            (c + 392 * math.cos(a0), c + 392 * math.sin(a0)),
            (c + 440 * math.cos(a1), c + 440 * math.sin(a1)),
            (c + 392 * math.cos(a2), c + 392 * math.sin(a2)),
        ]
        dr.polygon(pts, fill=(224, 184, 72))
    # Stylized Flying Lac Birds ring (12 golden birds)
    for i in range(12):
        ang = 2 * math.pi * i / 12.0
        r_mid = 330
        bx = c + r_mid * math.cos(ang)
        by = c + r_mid * math.sin(ang)
        tx, ty = -math.sin(ang), math.cos(ang)
        rx, ry = math.cos(ang), math.sin(ang)
        bird = [
            (bx + tx * 42, by + ty * 42),
            (bx + rx * 20 - tx * 5, by + ry * 20 - ty * 5),
            (bx - tx * 38, by - ty * 38),
            (bx - rx * 18 - tx * 10, by - ry * 18 - ty * 10),
        ]
        dr.polygon(bird, fill=(238, 198, 82), outline=(92, 64, 22))
    # Dotted circle motif band
    for i in range(36):
        ang = 2 * math.pi * i / 36.0
        px, py = c + 232 * math.cos(ang), c + 232 * math.sin(ang)
        dr.ellipse([px - 12, py - 12, px + 12, py + 12], outline=(232, 192, 76), width=3)
        dr.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(242, 204, 88))
    # Central 14-pointed Dong Son Sun Star
    star_pts = []
    for i in range(28):
        ang = 2 * math.pi * i / 28.0
        rad = 172 if i % 2 == 0 else 66
        star_pts.append((c + rad * math.cos(ang), c + rad * math.sin(ang)))
    dr.polygon(star_pts, fill=(246, 208, 86), outline=(104, 72, 24))
    dr.ellipse([c - 42, c - 42, c + 42, c + 42], fill=(255, 224, 112), outline=(120, 84, 28), width=3)
    arr = _add_noise(np.array(img), 6.5, seed=3)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "dong_son_drum.png"))

    # 4. Corrugated Vietnamese Red Roof Tiles (Ngoi Mui Hai / Am Duong, 512x512)
    sz = 512
    y_idx, x_idx = np.mgrid[0:sz, 0:sz]
    # Vertical cylindrical ribs + horizontal scalloped overlaps
    rib = 0.5 + 0.5 * np.sin(x_idx * (2 * math.pi / 32.0))
    row_phase = (y_idx % 42) / 42.0
    lap_shadow = np.where(row_phase < 0.14, 0.55 + row_phase * 3.0, 1.0 - 0.15 * row_phase)
    shade = (0.72 + 0.28 * rib) * lap_shadow
    r_ch = np.clip(208 * shade, 0, 255)
    g_ch = np.clip(66 * shade, 0, 255)
    b_ch = np.clip(42 * shade, 0, 255)
    arr = _add_noise(np.stack([r_ch, g_ch, b_ch], axis=-1), 7.0, seed=4)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "roof_ngoi_do.png"))

    # 5. Imperial Hue Golden Glazed Roof Tiles (Ngoi Hoang Luu Ly, 512x512)
    shade_g = (0.70 + 0.30 * rib) * lap_shadow
    r_g = np.clip(248 * shade_g, 0, 255)
    g_g = np.clip(192 * shade_g, 0, 255)
    b_g = np.clip(38 * shade_g, 0, 255)
    arr = _add_noise(np.stack([r_g, g_g, b_g], axis=-1), 6.0, seed=5)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "roof_hoang_luu_ly.png"))

    # 6. Ancient Van Mieu Crimson Brick Wall (512x512)
    img = Image.new("RGB", (512, 512), (146, 54, 44))
    dr = ImageDraw.Draw(img)
    for row in range(16):
        y0 = row * 32
        off = 32 if row % 2 else 0
        for col in range(-1, 9):
            x0 = col * 64 + off
            v = rng.randint(-12, 12)
            dr.rectangle([x0 + 2, y0 + 2, x0 + 61, y0 + 29], fill=(166 + v, 58 + v // 2, 46 + v // 2), outline=(122, 86, 72), width=2)
    arr = _add_noise(np.array(img), 9.0, seed=6)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "van_mieu_brick.png"))

    # 7. Vermilion Lacquered Wood (Son Son Thep Vang, 512x512)
    y_i, x_i = np.mgrid[0:512, 0:512]
    grain = 0.90 + 0.10 * np.sin(x_i * 0.45 + 3.0 * np.sin(y_i * 0.03))
    arr = np.stack([np.clip(196 * grain, 0, 255), np.clip(38 * grain, 0, 255), np.clip(30 * grain, 0, 255)], axis=-1)
    arr = _add_noise(arr, 5.0, seed=7)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "vermilion_wood.png"))

    # 8. Hoi An Warm Ochre Heritage Plaster (512x512)
    y_i, x_i = np.mgrid[0:512, 0:512]
    patina = 0.93 + 0.07 * np.sin(y_i * 0.025) * np.cos(x_i * 0.02)
    arr = np.stack([np.clip(236 * patina, 0, 255), np.clip(186 * patina, 0, 255), np.clip(62 * patina, 0, 255)], axis=-1)
    arr = _add_noise(arr, 10.0, seed=8)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "hoi_an_ochre.png"))

    # 9. Emerald Jade Lake Water with Sun Ripples (512x512)
    y_i, x_i = np.mgrid[0:512, 0:512]
    rip = 0.5 + 0.25 * np.sin(x_i * 0.07 + np.sin(y_i * 0.05) * 2.0) + 0.25 * np.cos(y_i * 0.09 - x_i * 0.03)
    arr = np.stack([
        np.clip(26 + 40 * rip, 0, 255),
        np.clip(136 + 52 * rip, 0, 255),
        np.clip(122 + 48 * rip, 0, 255),
    ], axis=-1)
    arr = _add_noise(arr, 4.0, seed=9)
    Image.fromarray(arr).save(os.path.join(TEX_DIR, "jade_water.png"))

    # 10. Hoanh Phi Signboard: KHUE VAN CAC (1024x384)
    img = Image.new("RGB", (1024, 384), (144, 18, 18))
    dr = ImageDraw.Draw(img)
    dr.rectangle([10, 10, 1013, 373], outline=(244, 198, 56), width=16)
    dr.rectangle([34, 34, 989, 349], outline=(218, 166, 38), width=5)
    # Corner ornamental gold motifs
    for cx, cy in ((58, 58), (966, 58), (58, 326), (966, 326)):
        dr.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(244, 198, 56))
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 92)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 38)
    except Exception:
        font_big = ImageFont.load_default()
        font_sub = ImageFont.load_default()
    dr.text((512, 148), "KHUÊ VĂN CÁC", fill=(252, 212, 72), font=font_big, anchor="mm")
    dr.text((512, 268), "VĂN MIẾU - QUỐC TỬ GIÁM", fill=(246, 198, 64), font=font_sub, anchor="mm")
    Image.fromarray(_add_noise(np.array(img), 4.0, seed=10)).save(os.path.join(TEX_DIR, "khue_van_plaque.png"))

    # 11. Doctorate Stone Stele (Bia Tien Si, 512x768)
    img = Image.new("RGB", (512, 768), (86, 94, 98))
    dr = ImageDraw.Draw(img)
    dr.rounded_rectangle([24, 24, 488, 744], radius=48, fill=(74, 82, 86), outline=(188, 158, 72), width=10)
    # Carved sun-moon & cloud pediment at top
    dr.ellipse([212, 66, 300, 154], fill=(224, 186, 68), outline=(136, 108, 36), width=4)
    try:
        font_st = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 34)
    except Exception:
        font_st = ImageFont.load_default()
    dr.text((256, 210), "BIA TIẾN SĨ", fill=(238, 202, 84), font=font_st, anchor="mm")
    # Engraved vertical calligraphy columns
    for cx in range(96, 430, 36):
        for cy in range(260, 690, 26):
            if rng.random() > 0.12:
                dr.rectangle([cx - 8, cy - 6, cx + 8, cy + 6], fill=(214, 182, 84))
    Image.fromarray(_add_noise(np.array(img), 7.0, seed=11)).save(os.path.join(TEX_DIR, "stele_granite.png"))

    # 12. Robot Lumi Chest Kiosk Display UI (512x320)
    img = Image.new("RGB", (512, 320), (14, 34, 62))
    dr = ImageDraw.Draw(img)
    dr.rectangle([8, 8, 503, 311], outline=(38, 184, 248), width=6)
    dr.rectangle([20, 20, 491, 78], fill=(20, 66, 118))
    try:
        f_hd = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        f_md = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
        f_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except Exception:
        f_hd = f_md = f_sm = ImageFont.load_default()
    dr.text((256, 49), "ROBOT LUMI OS v9.0", fill=(120, 232, 255), font=f_hd, anchor="mm")
    dr.text((256, 146), "XIN CHÀO QUÝ KHÁCH", fill=(255, 255, 255), font=f_md, anchor="mm")
    dr.text((256, 206), "VĂN MIẾU - QUỐC TỬ GIÁM", fill=(252, 214, 88), font=f_sm, anchor="mm")
    dr.rounded_rectangle([68, 246, 444, 290], radius=12, fill=(14, 118, 178))
    dr.text((256, 268), "SẴN SÀNG DẪN ĐƯỜNG 3D", fill=(240, 252, 255), font=f_sm, anchor="mm")
    img.save(os.path.join(TEX_DIR, "lumi_kiosk_ui.png"))

    # 13. Bamboo Culm, Botanical Foliage, Woven Non La, Crimson Silk Ao Dai Brocade
    # Bamboo bark with authentic node rings
    img = Image.new("RGB", (256, 512), (82, 152, 58))
    dr = ImageDraw.Draw(img)
    for y_node in range(64, 512, 96):
        dr.rectangle([0, y_node - 4, 255, y_node + 4], fill=(154, 188, 96))
        dr.rectangle([0, y_node + 4, 255, y_node + 8], fill=(54, 108, 38))
    Image.fromarray(_add_noise(np.array(img), 8.0, seed=13)).save(os.path.join(TEX_DIR, "bamboo_bark.png"))

    # Rich multi-tone Vietnamese garden foliage
    img = Image.new("RGB", (256, 256), (38, 116, 42))
    dr = ImageDraw.Draw(img)
    for _ in range(380):
        lx, ly = rng.randint(0, 255), rng.randint(0, 255)
        lr = rng.randint(6, 18)
        col = (rng.randint(24, 68), rng.randint(105, 178), rng.randint(26, 62))
        dr.ellipse([lx - lr, ly - lr // 2, lx + lr, ly + lr // 2], fill=col)
    Image.fromarray(_add_noise(np.array(img), 5.0, seed=14)).save(os.path.join(TEX_DIR, "foliage_leaf.png"))

    # Woven Palm-Leaf Non La
    img = Image.new("RGB", (512, 512), (236, 214, 148))
    dr = ImageDraw.Draw(img)
    for r in range(16, 256, 14):
        dr.ellipse([256 - r, 256 - r, 256 + r, 256 + r], outline=(194, 166, 98), width=2)
    for i in range(24):
        a = 2 * math.pi * i / 24.0
        dr.line([256, 256, 256 + 256 * math.cos(a), 256 + 256 * math.sin(a)], fill=(208, 182, 114), width=2)
    Image.fromarray(_add_noise(np.array(img), 6.0, seed=15)).save(os.path.join(TEX_DIR, "non_la_weave.png"))

    # Crimson Silk Ao Dai with Golden Lotus Brocade
    img = Image.new("RGB", (512, 512), (196, 24, 38))
    dr = ImageDraw.Draw(img)
    for gy in range(32, 512, 64):
        for gx in range(32, 512, 64):
            dr.ellipse([gx - 12, gy - 12, gx + 12, gy + 12], outline=(244, 198, 72), width=2)
            dr.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=(248, 210, 88))
    Image.fromarray(_add_noise(np.array(img), 4.0, seed=16)).save(os.path.join(TEX_DIR, "ao_dai_brocade.png"))

    # 17. Natural Variegated Hanoi Botanical Park Lawn (1024x1024 — Replaces flat neon-green!)
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    patch = (
        0.50
        + 0.22 * np.sin(xx * 0.018 + np.cos(yy * 0.015) * 1.8)
        + 0.18 * np.cos(yy * 0.022 - xx * 0.011)
        + 0.10 * np.sin((xx + yy) * 0.045)
    )
    blade = 0.90 + 0.10 * np.sin(xx * 0.65 + yy * 0.25)
    r_g = np.clip((58 + 38 * patch) * blade, 0, 255)
    g_g = np.clip((106 + 44 * patch) * blade, 0, 255)
    b_g = np.clip((44 + 22 * patch) * blade, 0, 255)
    img_grass = Image.fromarray(_add_noise(np.stack([r_g, g_g, b_g], axis=-1), 9.0, seed=17))
    dr_g = ImageDraw.Draw(img_grass)
    for _ in range(900):
        gx, gy = rng.randint(0, sz - 1), rng.randint(0, sz - 1)
        lr = rng.randint(2, 6)
        col = (rng.randint(68, 118), rng.randint(120, 168), rng.randint(46, 78))
        dr_g.ellipse([gx - lr, gy - lr, gx + lr, gy + lr], fill=col)
    img_grass.save(os.path.join(TEX_DIR, "park_lawn_grass.png"))

    # 18. Ha Long Bay / Trang An Ninh Binh Vertical Limestone Karst Cliffs (1024x1024)
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    # Vertical limestone striations + lush mossy jungle summit (top of texture y->0, v->1)
    v_norm = 1.0 - (yy / float(sz))  # 1 at peak, 0 at base
    striation = 0.5 + 0.30 * np.sin(xx * 0.055 + np.sin(yy * 0.02) * 2.4) + 0.20 * np.cos(xx * 0.14)
    strata = 0.92 + 0.08 * np.sin(yy * 0.085)
    rock_r = (86 + 38 * striation) * strata
    rock_g = (98 + 40 * striation) * strata
    rock_b = (94 + 34 * striation) * strata
    moss_mask = np.clip((v_norm - 0.38) * 2.4 + 0.32 * np.sin(xx * 0.032) + 0.15 * np.cos(yy * 0.04), 0.0, 1.0)
    # Subtle atmospheric blue-jade mist near mountain base
    mist_mask = np.clip((0.28 - v_norm) * 2.5, 0.0, 0.55)
    r_k = rock_r * (1.0 - moss_mask) + (46 + 28 * striation) * moss_mask
    g_k = rock_g * (1.0 - moss_mask) + (108 + 38 * striation) * moss_mask
    b_k = rock_b * (1.0 - moss_mask) + (56 + 22 * striation) * moss_mask
    r_k = r_k * (1.0 - mist_mask) + 148 * mist_mask
    g_k = g_k * (1.0 - mist_mask) + 178 * mist_mask
    b_k = b_k * (1.0 - mist_mask) + 188 * mist_mask
    arr_k = _add_noise(np.stack([np.clip(r_k, 0, 255), np.clip(g_k, 0, 255), np.clip(b_k, 0, 255)], axis=-1), 8.5, seed=18)
    Image.fromarray(arr_k).save(os.path.join(TEX_DIR, "karst_limestone.png"))

    # 19. Sapa / Mu Cang Chai Golden-Emerald Terraced Rice Fields (1024x1024)
    sz = 1024
    yy, xx = np.mgrid[0:sz, 0:sz]
    wave_y = yy + 22.0 * np.sin(xx * (2 * math.pi / 256.0)) + 10.0 * np.cos(xx * (2 * math.pi / 128.0))
    band_idx = np.floor(wave_y / 64.0).astype(np.int32)
    band_pos = (wave_y % 64.0) / 64.0
    # Alternate lush jade rice & golden harvest terraces separated by dark earthen bunds
    is_gold = (band_idx % 3 == 0).astype(np.float32)
    bund = np.where(band_pos < 0.12, 0.58, 1.0 - 0.12 * band_pos)
    r_t = ((188 * is_gold + 78 * (1.0 - is_gold)) * bund)
    g_t = ((164 * is_gold + 146 * (1.0 - is_gold)) * bund)
    b_t = ((54 * is_gold + 56 * (1.0 - is_gold)) * bund)
    arr_t = _add_noise(np.stack([np.clip(r_t, 0, 255), np.clip(g_t, 0, 255), np.clip(b_t, 0, 255)], axis=-1), 7.0, seed=19)
    Image.fromarray(arr_t).save(os.path.join(TEX_DIR, "rice_terrace.png"))

    # 20. Vibrant Hanoi Crimson Flame Tree / Peach Blossom Canopy (512x512)
    img = Image.new("RGB", (512, 512), (46, 108, 42))
    dr = ImageDraw.Draw(img)
    for _ in range(700):
        lx, ly = rng.randint(0, 511), rng.randint(0, 511)
        lr = rng.randint(8, 22)
        if rng.random() < 0.58:
            # Vibrant Flamboyant Hoa Phuong crimson-orange & pink blossom clusters
            col = (rng.randint(205, 248), rng.randint(46, 94), rng.randint(36, 72))
        else:
            col = (rng.randint(32, 76), rng.randint(108, 162), rng.randint(34, 64))
        dr.ellipse([lx - lr, ly - lr // 2, lx + lr, ly + lr // 2], fill=col)
    Image.fromarray(_add_noise(np.array(img), 5.0, seed=20)).save(os.path.join(TEX_DIR, "blossom_canopy.png"))

    # 21. Full 360-Degree Hanoi Clear Azure & Golden-Morning Sky Dome (2048x1024)
    # y=0 (v=1) = vibrant cerulean zenith; y=H-1 (v=0) = luminous warm sky horizon
    w_sky, h_sky = 2048, 1024
    yy, xx = np.mgrid[0:h_sky, 0:w_sky]
    elev = 1.0 - (yy / float(h_sky - 1))  # 0 at horizon -> 1 at zenith
    t_zen = np.clip(elev ** 0.58, 0.0, 1.0)
    sky_r = 216 * (1.0 - t_zen) + 92 * t_zen
    sky_g = 236 * (1.0 - t_zen) + 174 * t_zen
    sky_b = 252 * (1.0 - t_zen) + 250 * t_zen
    # Warm golden morning sun glow near azimuth u=0.22, elev=0.28
    ang_x = (xx / float(w_sky)) * 2.0 * math.pi
    sun_ang = 0.22 * 2.0 * math.pi
    d_az = np.minimum(np.abs(ang_x - sun_ang), 2.0 * math.pi - np.abs(ang_x - sun_ang))
    d_el = elev - 0.28
    sun_d = np.sqrt((d_az * 0.65) ** 2 + (d_el * 1.8) ** 2)
    sun_halo = np.exp(-sun_d * 4.5) * 0.45 + np.exp(-sun_d * 22.0) * 0.75
    sky_r = np.clip(sky_r + 85 * sun_halo, 0, 255)
    sky_g = np.clip(sky_g + 55 * sun_halo, 0, 255)
    sky_b = np.clip(sky_b + 10 * sun_halo, 0, 255)
    # Soft white cumulus cloud wisps in mid-sky (elev 0.14 .. 0.64)
    cloud_env = np.exp(-((elev - 0.34) / 0.18) ** 2)
    c_wave = (
        0.5
        + 0.28 * np.sin(ang_x * 5.0 + np.sin(elev * 14.0) * 1.4)
        + 0.22 * np.cos(ang_x * 11.0 - elev * 18.0)
        + 0.16 * np.sin(ang_x * 19.0 + elev * 26.0)
    )
    cloud_a = np.clip((c_wave - 0.54) * 2.4, 0.0, 0.85) * cloud_env
    sky_r = sky_r * (1.0 - cloud_a) + 255 * cloud_a
    sky_g = sky_g * (1.0 - cloud_a) + 254 * cloud_a
    sky_b = sky_b * (1.0 - cloud_a) + 252 * cloud_a
    arr_sky = np.stack([np.clip(sky_r, 0, 255), np.clip(sky_g, 0, 255), np.clip(sky_b, 0, 255)], axis=-1).astype(np.uint8)
    Image.fromarray(arr_sky).save(os.path.join(TEX_DIR, "hanoi_sky_dome.png"))

    # 22. Grand Outer Tam Quan Signboard: VAN MIEU MON - QUOC TU GIAM (1024x384)
    img = Image.new("RGB", (1024, 384), (138, 16, 16))
    dr = ImageDraw.Draw(img)
    dr.rectangle([10, 10, 1013, 373], outline=(246, 200, 58), width=16)
    dr.rectangle([34, 34, 989, 349], outline=(214, 164, 36), width=5)
    try:
        f_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 88)
        f_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 38)
    except Exception:
        f_b = f_s = ImageFont.load_default()
    dr.text((512, 148), "VĂN MIẾU MÔN", fill=(252, 214, 74), font=f_b, anchor="mm")
    dr.text((512, 268), "DI SẢN VĂN HÓA VIỆT NAM", fill=(246, 198, 64), font=f_s, anchor="mm")
    Image.fromarray(_add_noise(np.array(img), 4.0, seed=22)).save(os.path.join(TEX_DIR, "tam_quan_plaque.png"))


# ==============================================================================
# 2. PARAMETRIC 3D OBJ/MTL SCULPTING ENGINE (SMOOTH NORMALS + CLEAN UVS)
# ==============================================================================
class ObjBuilder:
    def __init__(self, name: str):
        self.name = name
        self.verts: List[Tuple[float, float, float]] = []
        self.uvs: List[Tuple[float, float]] = []
        self.norms: List[Tuple[float, float, float]] = []
        self.groups: Dict[str, List[Tuple[Tuple[int, int, int], ...]]] = {}
        self.materials: Dict[str, Dict[str, object]] = {}

    def define_material(self, name: str, kd=(0.9, 0.9, 0.9), ka=None, ks=(0.15, 0.15, 0.15), ke=None, tex: str = None):
        if ka is None:
            ka = tuple(min(1.0, c * 0.92) for c in kd)
        self.materials[name] = {"kd": kd, "ka": ka, "ks": ks, "ke": ke, "tex": tex}

    def _add_v(self, p):
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.verts)

    def _add_uv(self, uv):
        self.uvs.append((float(uv[0]), float(uv[1])))
        return len(self.uvs)

    def _add_n(self, n):
        ln = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
        self.norms.append((n[0] / ln, n[1] / ln, n[2] / ln))
        return len(self.norms)

    def add_quad(self, mat: str, p0, p1, p2, p3, uv0=(0, 0), uv1=(1, 0), uv2=(1, 1), uv3=(0, 1)):
        ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
        ni = self._add_n((nx, ny, nz))
        v0, v1, v2, v3 = self._add_v(p0), self._add_v(p1), self._add_v(p2), self._add_v(p3)
        t0, t1, t2, t3 = self._add_uv(uv0), self._add_uv(uv1), self._add_uv(uv2), self._add_uv(uv3)
        self.groups.setdefault(mat, []).append(((v0, t0, ni), (v1, t1, ni), (v2, t2, ni)))
        self.groups[mat].append(((v0, t0, ni), (v2, t2, ni), (v3, t3, ni)))

    def add_tri(self, mat: str, p0, p1, p2, uv0=(0, 0), uv1=(1, 0), uv2=(0.5, 1)):
        ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        ni = self._add_n((ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx))
        v0, v1, v2 = self._add_v(p0), self._add_v(p1), self._add_v(p2)
        t0, t1, t2 = self._add_uv(uv0), self._add_uv(uv1), self._add_uv(uv2)
        self.groups.setdefault(mat, []).append(((v0, t0, ni), (v1, t1, ni), (v2, t2, ni)))

    def add_box(self, mat: str, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, uv_scale: float = 1.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        y0, y1 = cy - hy, cy + hy
        z0, z1 = cz - hz, cz + hz
        ux, uy, uz = max(0.25, sx * uv_scale), max(0.25, sy * uv_scale), max(0.25, sz * uv_scale)
        # +X, -X, +Y, -Y, +Z, -Z (CCW outward)
        self.add_quad(mat, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (0, 0), (uy, 0), (uy, uz), (0, uz))
        self.add_quad(mat, (x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (0, 0), (uy, 0), (uy, uz), (0, uz))
        self.add_quad(mat, (x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (0, 0), (ux, 0), (ux, uz), (0, uz))
        self.add_quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, 0), (ux, 0), (ux, uz), (0, uz))
        self.add_quad(mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0), (ux, 0), (ux, uy), (0, uy))
        self.add_quad(mat, (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (0, 0), (ux, 0), (ux, uy), (0, uy))

    def add_cylinder(self, mat: str, cx: float, cy: float, z0: float, z1: float, r0: float, r1: float = None, segs: int = 16, cap_top: bool = True, cap_bot: bool = True):
        if r1 is None:
            r1 = r0
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring0.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a), z0))
            ring1.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a), z1))
        for i in range(segs):
            j = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            if r1 > 1e-4:
                self.add_quad(mat, ring0[i], ring0[j], ring1[j], ring1[i], (u0, 0), (u1, 0), (u1, 1), (u0, 1))
            else:
                self.add_tri(mat, ring0[i], ring0[j], (cx, cy, z1), (u0, 0), (u1, 0), (0.5, 1))
        if cap_top and r1 > 1e-4:
            top_c = (cx, cy, z1)
            for i in range(segs):
                j = (i + 1) % segs
                a0, a1 = 2 * math.pi * i / segs, 2 * math.pi * j / segs
                self.add_tri(mat, top_c, ring1[i], ring1[j], (0.5, 0.5), (0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)), (0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1)))
        if cap_bot and r0 > 1e-4:
            bot_c = (cx, cy, z0)
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(mat, bot_c, ring0[j], ring0[i])

    def add_sphere(self, mat: str, cx: float, cy: float, cz: float, rx: float, ry: float = None, rz: float = None, stacks: int = 8, slices: int = 12):
        if ry is None:
            ry = rx
        if rz is None:
            rz = rx
        for i in range(stacks):
            phi0 = -math.pi * 0.5 + math.pi * i / stacks
            phi1 = -math.pi * 0.5 + math.pi * (i + 1) / stacks
            for j in range(slices):
                th0 = 2 * math.pi * j / slices
                th1 = 2 * math.pi * (j + 1) / slices
                p00 = (cx + rx * math.cos(phi0) * math.cos(th0), cy + ry * math.cos(phi0) * math.sin(th0), cz + rz * math.sin(phi0))
                p10 = (cx + rx * math.cos(phi0) * math.cos(th1), cy + ry * math.cos(phi0) * math.sin(th1), cz + rz * math.sin(phi0))
                p11 = (cx + rx * math.cos(phi1) * math.cos(th1), cy + ry * math.cos(phi1) * math.sin(th1), cz + rz * math.sin(phi1))
                p01 = (cx + rx * math.cos(phi1) * math.cos(th0), cy + ry * math.cos(phi1) * math.sin(th0), cz + rz * math.sin(phi1))
                u0, u1 = j / slices, (j + 1) / slices
                v0, v1 = i / stacks, (i + 1) / stacks
                if i == 0:
                    self.add_tri(mat, p00, p11, p01, (u0, v0), (u1, v1), (u0, v1))
                elif i == stacks - 1:
                    self.add_tri(mat, p00, p10, p01, (u0, v0), (u1, v0), (u0, v1))
                else:
                    self.add_quad(mat, p00, p10, p11, p01, (u0, v0), (u1, v0), (u1, v1), (u0, v1))

    def add_vietnamese_curved_roof(
        self, mat: str, trim_mat: str, cx: float, cy: float, z_base: float,
        hx: float, hy: float, height: float, corner_lift: float = 0.24,
        ridge_hx: float = 0.0, ridge_hy: float = 0.0, steps: int = 8, uv_tile: float = 2.4
    ):
        """Sinh mái đao cong vút 4 góc đặc trưng kiến trúc cổ Việt Nam (concave hip + upturned corner eaves)."""
        # 4 trapezoidal curved slopes (East +X, West -X, North +Y, South -Y)
        def eval_pt(side: int, u: float, v: float):
            # v = 0 at ridge/apex, v = 1 at eave; u in [-1, 1] along edge
            # Concave sag curve + graceful upward corner sweep (dau dao) near |u| -> 1 & v -> 1
            z_slope = z_base + height * ((1.0 - v) ** 1.48)
            flare = corner_lift * (v ** 2.2) * (abs(u) ** 2.6)
            z = z_slope + flare
            # Slightly flare eave outward at corners
            ef = 1.0 + 0.09 * (v ** 2.0) * (abs(u) ** 2.5)
            rx = (ridge_hx + (hx - ridge_hx) * v) * ef
            ry = (ridge_hy + (hy - ridge_hy) * v) * ef
            if side == 0:    # +X
                return (cx + rx, cy + u * ry, z)
            if side == 1:    # +Y
                return (cx - u * rx, cy + ry, z)
            if side == 2:    # -X
                return (cx - rx, cy - u * ry, z)
            return (cx + u * rx, cy - ry, z)  # -Y

        for side in range(4):
            for iv in range(steps):
                v0, v1 = iv / steps, (iv + 1) / steps
                for iu in range(steps):
                    u0 = -1.0 + 2.0 * iu / steps
                    u1 = -1.0 + 2.0 * (iu + 1) / steps
                    p00 = eval_pt(side, u0, v0)
                    p10 = eval_pt(side, u1, v0)
                    p11 = eval_pt(side, u1, v1)
                    p01 = eval_pt(side, u0, v1)
                    # Outward top face
                    self.add_quad(
                        mat, p01, p11, p10, p00,
                        (u0 * uv_tile, v1 * uv_tile), (u1 * uv_tile, v1 * uv_tile),
                        (u1 * uv_tile, v0 * uv_tile), (u0 * uv_tile, v0 * uv_tile),
                    )
                    # Underside dark eave face so looking from below looks solid
                    p01b = (p01[0], p01[1], p01[2] - 0.04)
                    p11b = (p11[0], p11[1], p11[2] - 0.04)
                    p10b = (p10[0], p10[1], p10[2] - 0.04)
                    p00b = (p00[0], p00[1], p00[2] - 0.04)
                    self.add_quad(trim_mat, p00b, p10b, p11b, p01b)

        # Raised top ridge beam (Bo Noc)
        self.add_box(trim_mat, cx, cy, z_base + height + 0.05, max(0.14, ridge_hx * 2.0 + 0.14), max(0.14, ridge_hy * 2.0 + 0.14), 0.12)
        # 4 Upturned corner dragon tips (Dau Dao)
        for sx in (-1, 1):
            for sy in (-1, 1):
                ex, ey = cx + sx * hx * 1.10, cy + sy * hy * 1.10
                ez = z_base + corner_lift + 0.06
                self.add_sphere(trim_mat, ex, ey, ez, 0.09, 0.09, 0.13, stacks=5, slices=8)

    def add_ring_window(self, mat: str, core_mat: str, cx: float, cy: float, cz: float, r_out: float, r_in: float, axis: str = "x", depth: float = 0.06, segs: int = 20):
        """Cửa tròn Mặt Trời Khuê Văn Các có 8 tia gỗ tỏa sáng thật 3D."""
        for i in range(segs):
            a0 = 2 * math.pi * i / segs
            a1 = 2 * math.pi * (i + 1) / segs
            for sgn in (-1, 1):
                d = sgn * depth * 0.5
                if axis == "x":
                    p0 = (cx + d, cy + r_in * math.cos(a0), cz + r_in * math.sin(a0))
                    p1 = (cx + d, cy + r_out * math.cos(a0), cz + r_out * math.sin(a0))
                    p2 = (cx + d, cy + r_out * math.cos(a1), cz + r_out * math.sin(a1))
                    p3 = (cx + d, cy + r_in * math.cos(a1), cz + r_in * math.sin(a1))
                else:
                    p0 = (cx + r_in * math.cos(a0), cy + d, cz + r_in * math.sin(a0))
                    p1 = (cx + r_out * math.cos(a0), cy + d, cz + r_out * math.sin(a0))
                    p2 = (cx + r_out * math.cos(a1), cy + d, cz + r_out * math.sin(a1))
                    p3 = (cx + r_in * math.cos(a1), cy + d, cz + r_in * math.sin(a1))
                if sgn > 0:
                    self.add_quad(mat, p0, p1, p2, p3)
                else:
                    self.add_quad(mat, p3, p2, p1, p0)
        # Inner dark window recessed core + 8 radial golden sunbeam spokes!
        r_mid = r_in * 0.45
        for k in range(8):
            ang = 2 * math.pi * k / 8.0
            ca, sa = math.cos(ang), math.sin(ang)
            tx, ty = -sa * 0.025, ca * 0.025
            for r_s, r_e in ((r_mid, r_in + 0.02),):
                if axis == "x":
                    p0 = (cx + depth * 0.55, cy + r_s * ca - tx, cz + r_s * sa - ty)
                    p1 = (cx + depth * 0.55, cy + r_e * ca - tx, cz + r_e * sa - ty)
                    p2 = (cx + depth * 0.55, cy + r_e * ca + tx, cz + r_e * sa + ty)
                    p3 = (cx + depth * 0.55, cy + r_s * ca + tx, cz + r_s * sa + ty)
                else:
                    p0 = (cx + r_s * ca - tx, cy - depth * 0.55, cz + r_s * sa - ty)
                    p1 = (cx + r_e * ca - tx, cy - depth * 0.55, cz + r_e * sa - ty)
                    p2 = (cx + r_e * ca + tx, cy - depth * 0.55, cz + r_e * sa + ty)
                    p3 = (cx + r_s * ca + tx, cy - depth * 0.55, cz + r_s * sa + ty)
                self.add_quad(mat, p0, p1, p2, p3)
                self.add_quad(mat, p3, p2, p1, p0)
        # Center dark circle disc
        for i in range(segs):
            a0, a1 = 2 * math.pi * i / segs, 2 * math.pi * (i + 1) / segs
            if axis == "x":
                c0 = (cx + depth * 0.35, cy, cz)
                q0 = (cx + depth * 0.35, cy + r_in * math.cos(a0), cz + r_in * math.sin(a0))
                q1 = (cx + depth * 0.35, cy + r_in * math.cos(a1), cz + r_in * math.sin(a1))
            else:
                c0 = (cx, cy - depth * 0.35, cz)
                q0 = (cx + r_in * math.cos(a0), cy - depth * 0.35, cz + r_in * math.sin(a0))
                q1 = (cx + r_in * math.cos(a1), cy - depth * 0.35, cz + r_in * math.sin(a1))
            self.add_tri(core_mat, c0, q0, q1)
            self.add_tri(core_mat, c0, q1, q0)

    def add_lotus_flower(self, petal_mat: str, core_mat: str, leaf_mat: str, cx: float, cy: float, cz: float, scale: float = 1.0):
        """Hoa sen nhiều lớp cánh hồng + nhụy vàng + lá sen tròn."""
        self.add_cylinder(leaf_mat, cx, cy, cz, cz + 0.02 * scale, 0.28 * scale, 0.28 * scale, segs=14)
        # 2 layered rings of sculpted angled petals
        for ring_i, (n_pet, r_rad, h_tip, tilt) in enumerate(((8, 0.14 * scale, 0.11 * scale, 0.06), (6, 0.08 * scale, 0.15 * scale, 0.02))):
            for k in range(n_pet):
                ang = 2 * math.pi * (k + 0.5 * ring_i) / n_pet
                ca, sa = math.cos(ang), math.sin(ang)
                tx, ty = -sa * 0.055 * scale, ca * 0.055 * scale
                base = (cx + r_rad * 0.35 * ca, cy + r_rad * 0.35 * sa, cz + 0.03 * scale)
                mid_l = (cx + r_rad * ca - tx, cy + r_rad * sa - ty, cz + h_tip * 0.65)
                mid_r = (cx + r_rad * ca + tx, cy + r_rad * sa + ty, cz + h_tip * 0.65)
                tip = (cx + (r_rad + tilt * scale) * ca, cy + (r_rad + tilt * scale) * sa, cz + h_tip)
                self.add_quad(petal_mat, base, mid_l, tip, mid_r)
                self.add_quad(petal_mat, mid_r, tip, mid_l, base)
        self.add_sphere(core_mat, cx, cy, cz + 0.09 * scale, 0.045 * scale, 0.045 * scale, 0.04 * scale, stacks=5, slices=8)

    def write(self):
        os.makedirs(MESH_DIR, exist_ok=True)
        mtl_name = f"{self.name}.mtl"
        mtl_path = os.path.join(MESH_DIR, mtl_name)
        obj_path = os.path.join(MESH_DIR, f"{self.name}.obj")

        with open(mtl_path, "w", encoding="utf-8") as mf:
            for mname, props in self.materials.items():
                mf.write(f"newmtl {mname}\n")
                ka, kd, ks, ke = props["ka"], props["kd"], props["ks"], props["ke"]
                mf.write(f"Ka {ka[0]:.3f} {ka[1]:.3f} {ka[2]:.3f}\n")
                mf.write(f"Kd {kd[0]:.3f} {kd[1]:.3f} {kd[2]:.3f}\n")
                mf.write(f"Ks {ks[0]:.3f} {ks[1]:.3f} {ks[2]:.3f}\n")
                if ke:
                    mf.write(f"Ke {ke[0]:.3f} {ke[1]:.3f} {ke[2]:.3f}\n")
                mf.write("Ns 32.0\nd 1.0\nillum 2\n")
                if props.get("tex"):
                    mf.write(f"map_Kd ../textures/{props['tex']}\n")
                mf.write("\n")

        with open(obj_path, "w", encoding="utf-8") as of:
            of.write(f"# Robot Lumi Vietnam Heritage 3D Asset: {self.name}\n")
            of.write(f"mtllib {mtl_name}\n")
            for v in self.verts:
                of.write(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
            for t in self.uvs:
                of.write(f"vt {t[0]:.4f} {t[1]:.4f}\n")
            for n in self.norms:
                of.write(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n")
            for mname, tris in self.groups.items():
                of.write(f"g {mname}\nusemtl {mname}\n")
                for tri in tris:
                    fstr = " ".join(f"{vi}/{ti}/{ni}" for vi, ti, ni in tri)
                    of.write(f"f {fstr}\n")
        return obj_path


# ==============================================================================
# 3. SCULPT ALL 12 VIETNAMESE HERITAGE ARCHITECTURAL MESHES
# ==============================================================================
def build_courtyard():
    b = ObjBuilder("courtyard_ground")
    b.define_material("bat_trang", kd=(1.0, 1.0, 1.0), tex="bat_trang_tiles.png")
    b.define_material("stone_ave", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("dong_son", kd=(1.0, 1.0, 1.0), ks=(0.35, 0.30, 0.15), tex="dong_son_drum.png")
    b.define_material("gold_trim", kd=(0.94, 0.76, 0.22), ke=(0.15, 0.10, 0.01))
    b.define_material("brick_wall", kd=(1.0, 1.0, 1.0), tex="van_mieu_brick.png")
    b.define_material("roof_tile", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("stone_pillar", kd=(0.82, 0.78, 0.70))

    # 18m x 18m Bat Trang tiled heritage courtyard
    b.add_quad("bat_trang", (-9, -9, 0.004), (9, -9, 0.004), (9, 9, 0.004), (-9, 9, 0.004), (0, 0), (9, 0), (9, 9), (0, 9))
    # Ceremonial Thanh Hoa limestone avenues
    b.add_quad("stone_ave", (-8.2, -1.1, 0.008), (8.2, -1.1, 0.008), (8.2, 1.1, 0.008), (-8.2, 1.1, 0.008), (0, 0), (8, 0), (8, 1.2), (0, 1.2))
    b.add_quad("stone_ave", (-1.1, -8.2, 0.007), (1.1, -8.2, 0.007), (1.1, 8.2, 0.007), (-1.1, 8.2, 0.007), (0, 0), (1.2, 0), (1.2, 8), (0, 8))
    # Gold border lines along grand avenues
    for y_b in (-1.14, 1.14):
        b.add_box("gold_trim", 0, y_b, 0.010, 16.4, 0.09, 0.006)
    for x_b in (-1.14, 1.14):
        b.add_box("gold_trim", x_b, 0, 0.009, 0.09, 16.4, 0.006)
    # Sculpted raised Dong Son Bronze Drum medallion (0, 0)
    b.add_cylinder("dong_son", 0, 0, 0.006, 0.014, 0.92, 0.88, segs=32)

    # Low Van Mieu Brick Perimeter Walls + Curved Coping Tiles + Carved Corner Gateposts (Tru Bieu)
    for side_x, side_y, sx, sy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("brick_wall", side_x, side_y, 0.52, sx, sy, 1.04, uv_scale=0.45)
        b.add_box("roof_tile", side_x, side_y, 1.08, sx + 0.14, sy + 0.14, 0.12, uv_scale=0.6)
    for px, py in ((-8.85, -8.85), (8.85, -8.85), (8.85, 8.85), (-8.85, 8.85), (0, -8.85)):
        b.add_box("stone_pillar", px, py, 0.85, 0.56, 0.56, 1.70)
        b.add_sphere("gold_trim", px, py, 1.85, 0.20, 0.20, 0.26, stacks=6, slices=10)
    b.write()


def build_khue_van_cac():
    b = ObjBuilder("khue_van_cac")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("pier_ivory", kd=(0.90, 0.82, 0.68))
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), tex="vermilion_wood.png")
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.56, 0.14, 0.10))
    b.define_material("gold", kd=(0.98, 0.80, 0.22), ks=(0.4, 0.35, 0.15), ke=(0.24, 0.16, 0.02))
    b.define_material("dark_win", kd=(0.14, 0.08, 0.07))
    b.define_material("plaque", kd=(1.0, 1.0, 1.0), ke=(0.20, 0.14, 0.04), tex="khue_van_plaque.png")

    # 1. Stepped carved Thanh Hoa stone plinth + 3 front steps & dragon rails
    b.add_box("stone", 0, 0, 0.14, 3.6, 3.6, 0.28, uv_scale=0.5)
    b.add_box("stone", 0, 0, 0.38, 3.15, 3.15, 0.22, uv_scale=0.5)
    for st in range(3):
        b.add_box("stone", 1.76 + st * 0.22, 0, 0.36 - st * 0.12, 0.26, 1.45, 0.14, uv_scale=0.6)
    for sy in (-0.80, 0.80):
        b.add_box("stone", 1.98, sy, 0.28, 0.72, 0.14, 0.44, uv_scale=0.6)

    # 2. 4 Tapered Square Brick Piers with Molded Bases, Recessed Panels & Capitals
    for sx in (-0.98, 0.98):
        for sy in (-0.98, 0.98):
            b.add_box("stone", sx, sy, 0.56, 0.66, 0.66, 0.16)
            b.add_box("pier_ivory", sx, sy, 1.32, 0.54, 0.54, 1.42)
            b.add_box("vermilion", sx, sy, 2.04, 0.62, 0.62, 0.12)
    # Wooden arched portal beams connecting piers
    for sy in (-0.98, 0.98):
        b.add_box("vermilion", 0, sy, 1.98, 1.45, 0.24, 0.18)
    for sx in (-0.98, 0.98):
        b.add_box("vermilion", sx, 0, 1.98, 0.24, 1.45, 0.18)

    # 3. Lower Sweeping Curved Vietnamese Roof (Tang 1 - Mai Dao Cong Vut!)
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 2.08, hx=2.10, hy=2.10, height=0.72, corner_lift=0.28, ridge_hx=1.12, ridge_hy=1.12, steps=8, uv_tile=2.8)

    # 4. 2nd-Floor Balcony Deck + Carved Balusters (Lan Can Con Tien)
    b.add_box("vermilion", 0, 0, 2.66, 2.48, 2.48, 0.12)
    for p in (-1.14, -0.76, -0.38, 0.0, 0.38, 0.76, 1.14):
        b.add_box("vermilion", 1.18, p, 2.88, 0.05, 0.05, 0.34)
        b.add_box("vermilion", -1.18, p, 2.88, 0.05, 0.05, 0.34)
        b.add_box("vermilion", p, 1.18, 2.88, 0.05, 0.05, 0.34)
        b.add_box("vermilion", p, -1.18, 2.88, 0.05, 0.05, 0.34)
    for sgn in (-1.18, 1.18):
        b.add_box("gold", sgn, 0, 3.06, 0.07, 2.42, 0.06)
        b.add_box("gold", 0, sgn, 3.06, 2.42, 0.07, 0.06)

    # 5. Upper Vermilion Pavilion + 4-Sided Circular Sunburst Windows + Golden Plaque
    b.add_box("vermilion", 0, 0, 3.44, 1.96, 1.96, 1.48, uv_scale=0.6)
    # 4 Corner gilded columns on upper pavilion
    for sx in (-0.98, 0.98):
        for sy in (-0.98, 0.98):
            b.add_cylinder("vermilion", sx, sy, 2.68, 4.18, 0.08, 0.075, segs=12)
    # Iconic 3D Sunburst Circular Windows on ALL 4 sides!
    b.add_ring_window("gold", "dark_win", 1.00, 0.0, 3.36, 0.44, 0.31, axis="x")
    b.add_ring_window("gold", "dark_win", -1.00, 0.0, 3.36, 0.44, 0.31, axis="x")
    b.add_ring_window("gold", "dark_win", 0.0, -1.00, 3.36, 0.44, 0.31, axis="y")
    b.add_ring_window("gold", "dark_win", 0.0, 1.00, 3.36, 0.44, 0.31, axis="y")
    # Hoanh Phi KHUE VAN CAC textured plaque above front & south faces (v=0 bottom -> v=1 top in OpenGL/Ogre)
    b.add_quad("plaque", (1.03, -0.58, 3.84), (1.03, 0.58, 3.84), (1.03, 0.58, 4.22), (1.03, -0.58, 4.22), (0, 0), (1, 0), (1, 1), (0, 1))
    b.add_quad("plaque", (-0.58, -1.03, 3.84), (0.58, -1.03, 3.84), (0.58, -1.03, 4.22), (-0.58, -1.03, 4.22), (0, 0), (1, 0), (1, 1), (0, 1))

    # 6. Upper Sweeping Curved Pagoda Roof (Tang 2) + Sculpted Golden Lotus Finial
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 4.16, hx=1.92, hy=1.92, height=1.18, corner_lift=0.34, ridge_hx=0.16, ridge_hy=0.16, steps=9, uv_tile=2.6)
    b.add_cylinder("gold", 0, 0, 5.34, 5.56, 0.14, 0.06, segs=12)
    b.add_sphere("gold", 0, 0, 5.70, 0.17, 0.17, 0.22, stacks=7, slices=12)
    b.add_cylinder("gold", 0, 0, 5.88, 6.10, 0.06, 0.005, segs=10)
    b.write()


def build_chua_mot_cot():
    b = ObjBuilder("chua_mot_cot")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("water", kd=(1.0, 1.0, 1.0), ks=(0.45, 0.50, 0.50), tex="jade_water.png")
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), tex="vermilion_wood.png")
    b.define_material("dark_wood", kd=(0.36, 0.20, 0.12))
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.48, 0.14, 0.10))
    b.define_material("gold", kd=(0.98, 0.80, 0.22), ke=(0.24, 0.16, 0.02))
    b.define_material("lotus_pink", kd=(1.0, 0.48, 0.72), ke=(0.25, 0.08, 0.16))
    b.define_material("leaf", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")

    # Pond basin & shimmering jade water
    for sx, sy, wx, wy in ((0, 1.9, 4.1, 0.26), (0, -1.9, 4.1, 0.26), (1.9, 0, 0.26, 4.1), (-1.9, 0, 0.26, 4.1)):
        b.add_box("stone", sx, sy, 0.18, wx, wy, 0.36, uv_scale=0.6)
    b.add_quad("water", (-1.85, -1.85, 0.26), (1.85, -1.85, 0.26), (1.85, 1.85, 0.26), (-1.85, 1.85, 0.26), (0, 0), (2.5, 0), (2.5, 2.5), (0, 2.5))
    # 6 Sculpted multi-petal pink lotus flowers on floating lily pads!
    for lx, ly, sc in ((1.15, 1.05, 1.0), (-1.15, 0.95, 0.95), (1.20, -1.05, 1.05), (-1.20, -0.90, 0.85), (0.25, 1.30, 0.9), (-0.75, -1.30, 0.85)):
        b.add_lotus_flower("lotus_pink", "gold", "leaf", lx, ly, 0.27, scale=sc)

    # Single Iconic Cylindrical Carved Stone Pillar
    b.add_cylinder("stone", 0, 0, 0.20, 0.45, 0.38, 0.30, segs=18)
    b.add_cylinder("stone", 0, 0, 0.45, 1.75, 0.29, 0.27, segs=18)

    # 8 Radiating Diagonal Wooden Lotus Brackets (He Thong Ruong Cot Dai Sen)
    for k in range(8):
        ang = 2 * math.pi * k / 8.0
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa * 0.055, ca * 0.055
        p0 = (0.22 * ca - tx, 0.22 * sa - ty, 1.32)
        p1 = (0.22 * ca + tx, 0.22 * sa + ty, 1.32)
        p2 = (0.92 * ca + tx, 0.92 * sa + ty, 1.92)
        p3 = (0.92 * ca - tx, 0.92 * sa - ty, 1.92)
        b.add_quad("dark_wood", p0, p1, p2, p3)
        b.add_quad("dark_wood", p3, p2, p1, p0)

    # Dai Lien Hoa Crimson Shrine + Balcony Rail + Gilded Temple Doors
    b.add_box("dark_wood", 0, 0, 1.96, 2.02, 2.02, 0.14)
    b.add_box("vermilion", 0, 0, 2.54, 1.50, 1.50, 1.04, uv_scale=0.7)
    b.add_box("gold", 0, -0.77, 2.48, 0.62, 0.05, 0.80)
    b.add_box("gold", 0.77, 0, 2.48, 0.05, 0.62, 0.80)
    for sgn in (-0.95, 0.95):
        b.add_box("vermilion", sgn, 0, 2.24, 0.06, 1.94, 0.06)
        b.add_box("vermilion", 0, sgn, 2.24, 1.94, 0.06, 0.06)

    # Sweeping Curved 4-Corner Pagoda Roof + Golden Lotus Finial
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 3.04, hx=1.78, hy=1.78, height=1.10, corner_lift=0.34, ridge_hx=0.14, ridge_hy=0.14, steps=9, uv_tile=2.5)
    b.add_sphere("gold", 0, 0, 4.30, 0.15, 0.15, 0.22, stacks=6, slices=10)

    # Stepped Heritage Brick Staircase Bridge Leading to Shrine
    for st in range(8):
        z_s = 0.24 + st * 0.21
        y_s = -1.96 + st * 0.15
        b.add_box("stone", 0, y_s, z_s, 0.72, 0.22, 0.16)
    b.write()


def build_ngo_mon_hue():
    b = ObjBuilder("ngo_mon_hue")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), tex="vermilion_wood.png")
    b.define_material("roof_gold", kd=(1.0, 1.0, 1.0), ks=(0.35, 0.30, 0.10), ke=(0.14, 0.10, 0.01), tex="roof_hoang_luu_ly.png")
    b.define_material("gold_trim", kd=(0.94, 0.74, 0.14), ke=(0.18, 0.12, 0.01))
    b.define_material("dark_arch", kd=(0.20, 0.16, 0.14))

    # Massive Imperial Stone Fortress Base With 3 REAL Curved Archway Portals
    b.add_box("stone", -2.10, 0, 0.90, 1.15, 1.50, 1.80, uv_scale=0.5)
    b.add_box("stone", -0.82, 0, 0.90, 0.46, 1.50, 1.80, uv_scale=0.5)
    b.add_box("stone", 0.82, 0, 0.90, 0.46, 1.50, 1.80, uv_scale=0.5)
    b.add_box("stone", 2.10, 0, 0.90, 1.15, 1.50, 1.80, uv_scale=0.5)
    # Curved semicircular stone arch lintels over the 3 portals
    for ax, ar, az in ((0.0, 0.58, 1.12), (-1.46, 0.42, 1.05), (1.46, 0.42, 1.05)):
        segs = 10
        for i in range(segs):
            a0 = math.pi * i / segs
            a1 = math.pi * (i + 1) / segs
            x0, z0 = ax + ar * math.cos(a0), az + ar * math.sin(a0)
            x1, z1 = ax + ar * math.cos(a1), az + ar * math.sin(a1)
            # Spandrel fill from arch up to z=1.80 on front & back
            b.add_quad("stone", (x0, -0.75, z0), (x1, -0.75, z1), (x1, -0.75, 1.80), (x0, -0.75, 1.80))
            b.add_quad("stone", (x1, 0.75, z1), (x0, 0.75, z0), (x0, 0.75, 1.80), (x1, 0.75, 1.80))
            # Underside vault soffit
            b.add_quad("dark_arch", (x0, -0.75, z0), (x0, 0.75, z0), (x1, 0.75, z1), (x1, -0.75, z1))
    b.add_box("stone", 0, 0, 1.92, 5.55, 1.66, 0.24, uv_scale=0.5)
    # Stone parapet battlements
    for bx in np.linspace(-2.55, 2.55, 11):
        b.add_box("stone", float(bx), -0.78, 2.16, 0.28, 0.14, 0.26)

    # Lau Ngu Phung (Five-Phoenix Crimson Pavilion + Imperial Golden Glazed Curved Roofs)
    b.add_box("vermilion", 0, 0, 2.58, 3.90, 1.08, 1.12, uv_scale=0.6)
    for cx in (-1.85, -0.92, 0.0, 0.92, 1.85):
        for cy in (-0.58, 0.58):
            b.add_cylinder("vermilion", cx, cy, 2.02, 3.16, 0.07, 0.065, segs=10)
    b.add_box("gold_trim", 0, -0.56, 2.54, 1.10, 0.05, 0.76)
    # Lower golden glazed sweeping roof
    b.add_vietnamese_curved_roof("roof_gold", "gold_trim", 0, 0, 3.12, hx=2.55, hy=1.18, height=0.72, corner_lift=0.26, ridge_hx=1.55, ridge_hy=0.28, steps=8, uv_tile=3.0)
    # Upper golden central crown pavilion
    b.add_box("vermilion", 0, 0, 3.98, 2.10, 0.72, 0.56)
    b.add_vietnamese_curved_roof("roof_gold", "gold_trim", 0, 0, 4.22, hx=1.65, hy=0.88, height=0.64, corner_lift=0.24, ridge_hx=0.88, ridge_hy=0.14, steps=8, uv_tile=2.4)
    b.write()


def build_ho_guom_the_huc():
    b = ObjBuilder("ho_guom_the_huc")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("water", kd=(1.0, 1.0, 1.0), ks=(0.45, 0.50, 0.50), tex="jade_water.png")
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), ke=(0.12, 0.02, 0.01), tex="vermilion_wood.png")
    b.define_material("grass", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")
    b.define_material("tower_stone", kd=(0.86, 0.79, 0.64))
    b.define_material("tower_arch", kd=(0.24, 0.20, 0.18))
    b.define_material("roof_dark", kd=(0.46, 0.26, 0.20))

    # Stone Lake Embankment + Shimmering Jade Hoan Kiem Water
    for sx, sy, wx, wy in ((0, 2.1, 5.1, 0.28), (0, -2.1, 5.1, 0.28), (2.4, 0, 0.28, 4.4), (-2.4, 0, 0.28, 4.4)):
        b.add_box("stone", sx, sy, 0.14, wx, wy, 0.28, uv_scale=0.6)
    b.add_quad("water", (-2.35, -2.05, 0.20), (2.35, -2.05, 0.20), (2.35, 2.05, 0.20), (-2.35, 2.05, 0.20), (0, 0), (3, 0), (3, 2.6), (0, 2.6))

    # Grassy Go Rua Island + Sculpted 3-Tier Thap Rua (Turtle Tower with Arched Windows)
    b.add_cylinder("grass", 0.92, 0.35, 0.18, 0.36, 1.12, 0.96, segs=20)
    tiers = [(0.36, 1.18, 0.90, 0.78), (1.14, 0.94, 0.72, 0.64), (1.78, 0.70, 0.54, 0.52)]
    for z0, sx, sy, h in tiers:
        b.add_box("tower_stone", 0.92, 0.35, z0 + h * 0.5, sx, sy, h)
        b.add_box("tower_stone", 0.92, 0.35, z0 + h + 0.04, sx + 0.14, sy + 0.14, 0.08)
        # Gothic-Vietnamese dark arched window recesses on front & sides
        for dx in (-sx * 0.24, 0.0, sx * 0.24):
            b.add_box("tower_arch", 0.92 + dx, 0.35 - sy * 0.51, z0 + h * 0.44, sx * 0.14, 0.04, h * 0.56)
            b.add_box("tower_arch", 0.92 - sx * 0.51, 0.35 + dx * 0.65, z0 + h * 0.44, 0.04, sy * 0.16, h * 0.56)
    b.add_vietnamese_curved_roof("roof_dark", "roof_dark", 0.92, 0.35, 2.34, hx=0.56, hy=0.46, height=0.38, corner_lift=0.10, ridge_hx=0.14, ridge_hy=0.06, steps=6)

    # ICONIC ARCHED VERMILION CAU THE HUC (Graceful Parabolic Shrimp-Back Bridge!)
    n_seg = 14
    x_start, x_end = -2.30, 0.35
    y_br = -0.92
    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        x0 = x_start + (x_end - x_start) * t0
        x1 = x_start + (x_end - x_start) * t1
        # Parabolic arch peaking +0.58m above water at center!
        z0 = 0.26 + 0.58 * (4.0 * t0 * (1.0 - t0))
        z1 = 0.26 + 0.58 * (4.0 * t1 * (1.0 - t1))
        # Arched timber deck
        b.add_quad("vermilion", (x0, y_br - 0.34, z0), (x1, y_br - 0.34, z1), (x1, y_br + 0.34, z1), (x0, y_br + 0.34, z0))
        b.add_quad("vermilion", (x0, y_br - 0.34, z0 - 0.10), (x1, y_br - 0.34, z1 - 0.10), (x1, y_br - 0.34, z1), (x0, y_br - 0.34, z0))
        b.add_quad("vermilion", (x1, y_br + 0.34, z1 - 0.10), (x0, y_br + 0.34, z0 - 0.10), (x0, y_br + 0.34, z0), (x1, y_br + 0.34, z1))
        # Curving vermilion side handrails & posts
        for ry in (y_br - 0.32, y_br + 0.32):
            b.add_quad("vermilion", (x0, ry - 0.03, z0 + 0.34), (x1, ry - 0.03, z1 + 0.34), (x1, ry + 0.03, z1 + 0.40), (x0, ry + 0.03, z0 + 0.40))
            if i % 2 == 0:
                b.add_box("vermilion", x0, ry, z0 + 0.18, 0.055, 0.055, 0.38)
                b.add_cylinder("vermilion", x0, ry, 0.16, z0, 0.04, 0.04, segs=8)
    b.write()


def build_hoi_an_house():
    b = ObjBuilder("hoi_an_shophouse")
    b.define_material("ochre", kd=(1.0, 1.0, 1.0), tex="hoi_an_ochre.png")
    b.define_material("wood", kd=(0.38, 0.20, 0.10))
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.44, 0.22, 0.14))
    b.define_material("gold", kd=(0.98, 0.80, 0.22), ke=(0.25, 0.18, 0.02))
    lantern_cols = [
        ("lan_red", (1.0, 0.18, 0.14), (0.85, 0.14, 0.08)),
        ("lan_gold", (1.0, 0.82, 0.14), (0.88, 0.65, 0.08)),
        ("lan_teal", (0.12, 0.88, 0.84), (0.08, 0.65, 0.62)),
        ("lan_pink", (1.0, 0.34, 0.64), (0.85, 0.22, 0.48)),
        ("lan_purple", (0.76, 0.34, 0.96), (0.58, 0.20, 0.78)),
    ]
    for ln, kd, ke in lantern_cols:
        b.define_material(ln, kd=kd, ke=ke)

    # 2-Story Ochre Heritage Townhouse + Shuttered Timber Doors & Balcony
    b.add_box("ochre", 0, 0, 1.32, 3.2, 2.1, 2.64, uv_scale=0.55)
    b.add_box("wood", 0, 1.06, 0.86, 1.25, 0.08, 1.68)
    for wx in (-1.05, 1.05):
        b.add_box("wood", wx, 1.06, 1.92, 0.64, 0.08, 0.72)
    # Balcony ledge & balusters
    b.add_box("wood", 0, 1.22, 1.56, 3.05, 0.38, 0.10)
    for bx in np.linspace(-1.42, 1.42, 13):
        b.add_box("wood", float(bx), 1.38, 1.78, 0.05, 0.05, 0.36)
    b.add_box("wood", 0, 1.38, 1.98, 3.05, 0.07, 0.06)

    # Sweeping Curved Hoi An Yin-Yang Tiled Roof
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 2.60, hx=2.05, hy=1.45, height=0.92, corner_lift=0.20, ridge_hx=1.30, ridge_hy=0.10, steps=8, uv_tile=2.8)

    # Wooden Lantern Posts + 7 Sculpted Ribbed Glowing Silk Lanterns with Golden Tassels!
    for px in (-1.65, 1.65):
        b.add_cylinder("wood", px, 1.52, 0.0, 2.55, 0.05, 0.045, segs=8)
    for i in range(7):
        t = i / 6.0
        lx = -1.45 + 2.90 * t
        lz = 2.42 - 0.36 * (4.0 * t * (1.0 - t))
        lmat = lantern_cols[i % len(lantern_cols)][0]
        b.add_sphere(lmat, lx, 1.52, lz, 0.16, 0.16, 0.22, stacks=7, slices=10)
        b.add_cylinder("gold", lx, 1.52, lz + 0.19, lz + 0.25, 0.06, 0.05, segs=8)
        b.add_cylinder("gold", lx, 1.52, lz - 0.34, lz - 0.20, 0.025, 0.045, segs=8)
    b.write()


def build_bia_tien_si():
    b = ObjBuilder("bia_tien_si")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), tex="vermilion_wood.png")
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.50, 0.14, 0.10))
    b.define_material("turtle_stone", kd=(0.44, 0.54, 0.48))
    b.define_material("stele", kd=(1.0, 1.0, 1.0), tex="stele_granite.png")
    b.define_material("gold", kd=(0.96, 0.78, 0.20), ke=(0.2, 0.14, 0.02))

    # Stepped Stone Pavilion Plinth
    b.add_box("stone", 0, 0, 0.12, 3.0, 2.6, 0.24, uv_scale=0.6)
    # 4 Round Vermilion Columns with Carved Stone Footings
    for sx in (-1.05, 1.05):
        for sy in (-0.90, 0.90):
            b.add_cylinder("stone", sx, sy, 0.24, 0.38, 0.18, 0.14, segs=12)
            b.add_cylinder("vermilion", sx, sy, 0.38, 2.15, 0.105, 0.095, segs=14)
    # Curved 4-Corner Traditional Red Pavilion Roof
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 2.12, hx=1.82, hy=1.58, height=0.88, corner_lift=0.26, ridge_hx=0.32, ridge_hy=0.14, steps=8, uv_tile=2.5)
    b.add_sphere("gold", 0, 0, 3.12, 0.12, 0.12, 0.16, stacks=5, slices=8)

    # SCULPTED 3D STONE TURTLE (Rua Da Quoc Tu Giam) Carrying Engraved Doctorate Stele!
    b.add_sphere("turtle_stone", 0, 0, 0.44, 0.56, 0.40, 0.26, stacks=7, slices=12)
    b.add_sphere("turtle_stone", -0.64, 0, 0.46, 0.18, 0.13, 0.12, stacks=6, slices=10)  # Turtle head facing courtyard
    for lx, ly in ((-0.38, 0.34), (-0.38, -0.34), (0.36, 0.34), (0.36, -0.34)):
        b.add_cylinder("turtle_stone", lx, ly, 0.24, 0.42, 0.11, 0.09, segs=8)
    # Engraved Doctorate Stone Stele (with curved crown)
    b.add_box("stele", 0.0, 0.0, 1.24, 0.18, 0.78, 1.22)
    b.add_cylinder("stele", 0.0, 0.0, 1.78, 1.94, 0.38, 0.24, segs=14)
    b.write()


def build_bamboo_clump():
    b = ObjBuilder("bamboo_clump")
    b.define_material("bamboo", kd=(1.0, 1.0, 1.0), tex="bamboo_bark.png")
    b.define_material("leaf", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")
    stalks = [
        (0.00, 0.00, 2.95, 0.055, 0.12, 0.04),
        (0.24, 0.18, 2.65, 0.048, 0.22, 0.14),
        (-0.22, 0.15, 2.78, 0.050, -0.18, 0.12),
        (0.16, -0.24, 2.50, 0.045, 0.15, -0.22),
        (-0.18, -0.20, 2.40, 0.044, -0.20, -0.15),
        (0.05, 0.30, 2.25, 0.040, 0.06, 0.26),
    ]
    for bx, by, h, r, bend_x, bend_y in stalks:
        # 5 gently bending bamboo culm segments with node collars
        for seg in range(5):
            t0, t1 = seg / 5.0, (seg + 1) / 5.0
            x0, y0, z0 = bx + bend_x * (t0 ** 1.8), by + bend_y * (t0 ** 1.8), h * t0
            x1, y1, z1 = bx + bend_x * (t1 ** 1.8), by + bend_y * (t1 ** 1.8), h * t1
            b.add_cylinder("bamboo", (x0 + x1) * 0.5, (y0 + y1) * 0.5, z0, z1, r * (1.0 - 0.18 * t0), r * (1.0 - 0.18 * t1), segs=10)
            b.add_cylinder("bamboo", x1, y1, z1 - 0.02, z1 + 0.02, r * 1.15, r * 1.15, segs=10)
            # Layered delicate drooping bamboo leaf sprays near top 2 segments (NOT giant spheres!)
            if seg >= 3:
                for k in range(5):
                    ang = 2 * math.pi * k / 5.0 + seg * 0.7
                    ca, sa = math.cos(ang), math.sin(ang)
                    tx, ty = -sa * 0.14, ca * 0.14
                    p0 = (x1, y1, z1)
                    p1 = (x1 + 0.34 * ca - tx, y1 + 0.34 * sa - ty, z1 + 0.06)
                    p2 = (x1 + 0.62 * ca, y1 + 0.62 * sa, z1 - 0.18)
                    p3 = (x1 + 0.34 * ca + tx, y1 + 0.34 * sa + ty, z1 + 0.06)
                    b.add_quad("leaf", p0, p1, p2, p3)
                    b.add_quad("leaf", p3, p2, p1, p0)
    b.write()


def build_ancient_banyan():
    b = ObjBuilder("ancient_banyan")
    b.define_material("bark", kd=(0.42, 0.30, 0.20))
    b.define_material("leaf", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")
    # Fluted gnarled trunk + root buttresses
    b.add_cylinder("bark", 0, 0, 0.0, 0.55, 0.38, 0.24, segs=12)
    b.add_cylinder("bark", 0, 0, 0.55, 1.75, 0.24, 0.19, segs=12)
    # Branching limbs & organic multi-cluster layered foliage canopy
    clusters = [
        (0.0, 0.0, 2.55, 0.85, 0.85, 0.55),
        (0.68, 0.35, 2.35, 0.68, 0.62, 0.45),
        (-0.65, 0.32, 2.30, 0.65, 0.62, 0.45),
        (0.32, -0.68, 2.28, 0.62, 0.64, 0.44),
        (-0.42, -0.56, 2.40, 0.60, 0.58, 0.42),
        (0.0, 0.58, 2.75, 0.62, 0.58, 0.40),
    ]
    for cx, cy, cz, rx, ry, rz in clusters:
        if math.hypot(cx, cy) > 0.1:
            b.add_cylinder("bark", cx * 0.45, cy * 0.45, 1.55, cz - 0.15, 0.11, 0.07, segs=8)
        b.add_sphere("leaf", cx, cy, cz, rx, ry, rz, stacks=6, slices=10)
    b.write()


def build_visitor_ao_dai():
    b = ObjBuilder("visitor_ao_dai")
    b.define_material("silk_white", kd=(0.96, 0.96, 0.98))
    b.define_material("ao_dai", kd=(1.0, 1.0, 1.0), tex="ao_dai_brocade.png")
    b.define_material("skin", kd=(0.94, 0.78, 0.64))
    b.define_material("hair", kd=(0.14, 0.12, 0.12))
    b.define_material("non_la", kd=(1.0, 1.0, 1.0), tex="non_la_weave.png")

    # Flowing white silk trousers
    b.add_cylinder("silk_white", 0, 0.07, 0.0, 0.65, 0.09, 0.08, segs=12)
    b.add_cylinder("silk_white", 0, -0.07, 0.0, 0.65, 0.09, 0.08, segs=12)
    # Contoured flared crimson-brocade Ao Dai dress (flared skirt -> cinched waist -> shoulders)
    b.add_cylinder("ao_dai", 0, 0, 0.28, 0.88, 0.23, 0.13, segs=16)
    b.add_cylinder("ao_dai", 0, 0, 0.88, 1.28, 0.13, 0.17, segs=16)
    b.add_cylinder("ao_dai", 0, 0, 1.28, 1.36, 0.08, 0.07, segs=12)  # High mandarin collar
    # Graceful arms
    for sy in (-0.20, 0.20):
        b.add_cylinder("ao_dai", 0.04, sy, 0.88, 1.24, 0.055, 0.065, segs=10)
        b.add_sphere("skin", 0.06, sy * 0.88, 0.85, 0.045, 0.045, 0.045, stacks=5, slices=8)
    # Head & Hair Bun
    b.add_sphere("skin", 0, 0, 1.46, 0.115, 0.11, 0.125, stacks=7, slices=12)
    b.add_sphere("hair", -0.06, 0, 1.47, 0.11, 0.105, 0.11, stacks=6, slices=10)
    b.add_sphere("hair", -0.15, 0, 1.43, 0.055, 0.055, 0.055, stacks=5, slices=8)
    # TRUE SMOOTH CONICAL NON LA (Woven Palm Hat!)
    b.add_cylinder("non_la", 0, 0, 1.50, 1.78, 0.32, 0.005, segs=22, cap_top=False, cap_bot=True)
    b.write()


def build_stone_lantern_and_urn():
    # 1. Carved Stone Temple Lantern
    b = ObjBuilder("stone_lantern")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("glow", kd=(1.0, 0.86, 0.34), ke=(0.95, 0.72, 0.18))
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.48, 0.16, 0.12))
    b.add_cylinder("stone", 0, 0, 0.0, 0.16, 0.26, 0.20, segs=6)
    b.add_cylinder("stone", 0, 0, 0.16, 0.78, 0.11, 0.095, segs=6)
    b.add_cylinder("stone", 0, 0, 0.78, 0.88, 0.20, 0.24, segs=6)
    b.add_cylinder("glow", 0, 0, 0.88, 1.18, 0.16, 0.16, segs=6)
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 1.16, hx=0.30, hy=0.30, height=0.22, corner_lift=0.07, steps=5)
    b.write()

    # 2. Blue-and-White Bat Trang Ceramic Lotus Urn
    u = ObjBuilder("lotus_urn")
    u.define_material("ceramic_blue", kd=(0.16, 0.42, 0.72), ks=(0.45, 0.45, 0.50))
    u.define_material("ceramic_white", kd=(0.94, 0.96, 0.98), ks=(0.45, 0.45, 0.50))
    u.define_material("leaf", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")
    u.define_material("lotus_pink", kd=(1.0, 0.46, 0.72), ke=(0.24, 0.08, 0.16))
    u.define_material("gold", kd=(0.98, 0.82, 0.22), ke=(0.2, 0.14, 0.02))
    u.add_cylinder("ceramic_white", 0, 0, 0.0, 0.20, 0.24, 0.36, segs=18)
    u.add_cylinder("ceramic_blue", 0, 0, 0.20, 0.46, 0.36, 0.42, segs=18)
    u.add_cylinder("ceramic_white", 0, 0, 0.46, 0.56, 0.42, 0.38, segs=18)
    u.add_lotus_flower("lotus_pink", "gold", "leaf", 0.0, 0.0, 0.56, scale=1.25)
    u.add_lotus_flower("lotus_pink", "gold", "leaf", 0.20, 0.15, 0.58, scale=0.85)
    u.add_lotus_flower("lotus_pink", "gold", "leaf", -0.18, -0.14, 0.58, scale=0.80)
    u.write()

    # 3. Robot Lumi Textured 10-inch Chest Kiosk Screen Panel (upright UV)
    k = ObjBuilder("lumi_kiosk_panel")
    k.define_material("kiosk_ui", kd=(1.0, 1.0, 1.0), ke=(0.30, 0.35, 0.45), tex="lumi_kiosk_ui.png")
    k.add_quad("kiosk_ui", (0.0, -0.122, -0.080), (0.0, 0.122, -0.080), (0.0, 0.122, 0.080), (0.0, -0.122, 0.080), (0, 0), (1, 0), (1, 1), (0, 1))
    k.write()


# ==============================================================================
# 4. FULL 360-DEGREE OUTER VIETNAM PANORAMIC WORLD (RADIUS 9m -> 86m)
#    Botanical Park + Circling Ho Van Lotus Moat + 4 Bridges + Sapa Terraces +
#    Tam Quan Gate + 7-Tier Tran Quoc Pagoda + Old Quarter + Ha Long Karst + Sky
# ==============================================================================
def build_outer_park_landscape():
    b = ObjBuilder("outer_park_landscape")
    b.define_material("park_grass", kd=(1.0, 1.0, 1.0), tex="park_lawn_grass.png")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("bat_trang", kd=(1.0, 1.0, 1.0), tex="bat_trang_tiles.png")
    b.define_material("water", kd=(1.0, 1.0, 1.0), ks=(0.45, 0.50, 0.50), tex="jade_water.png")
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), tex="vermilion_wood.png")
    b.define_material("gold", kd=(0.95, 0.78, 0.24), ke=(0.14, 0.10, 0.01))
    b.define_material("terrace", kd=(1.0, 1.0, 1.0), tex="rice_terrace.png")
    b.define_material("lotus_pink", kd=(1.0, 0.46, 0.72), ke=(0.24, 0.08, 0.16))
    b.define_material("leaf", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")
    b.define_material("blossom", kd=(1.0, 1.0, 1.0), tex="blossom_canopy.png")

    # 1. Vast Lush Textured Park Ground extending out to radius 88m (z = -0.04, under courtyard)
    # Sculpted radial grid so outer perimeter rises gently into rolling hills beyond r=28m!
    n_ang = 48
    radii = [8.6, 13.8, 22.0, 32.0, 46.0, 64.0, 86.0]
    for ri in range(len(radii) - 1):
        r0, r1 = radii[ri], radii[ri + 1]
        for ai in range(n_ang):
            a0 = 2.0 * math.pi * ai / n_ang
            a1 = 2.0 * math.pi * (ai + 1) / n_ang

            def _hill_z(r, a):
                if r <= 23.0:
                    return -0.04
                t = (r - 23.0) / 63.0
                undul = 0.55 * math.sin(a * 3.0 + 0.6) + 0.35 * math.cos(a * 5.0 - 0.8) + 0.25 * math.sin(a * 8.0)
                return -0.04 + (t ** 1.35) * (4.2 + 2.4 * undul)

            p00 = (r0 * math.cos(a0), r0 * math.sin(a0), _hill_z(r0, a0))
            p10 = (r1 * math.cos(a0), r1 * math.sin(a0), _hill_z(r1, a0))
            p11 = (r1 * math.cos(a1), r1 * math.sin(a1), _hill_z(r1, a1))
            p01 = (r0 * math.cos(a1), r0 * math.sin(a1), _hill_z(r0, a1))
            # Use Sapa Golden-Emerald Rice Terraces on West/Northwest rolling hillsides!
            ang_deg = (math.degrees(a0) % 360.0)
            is_terrace = (r0 >= 22.0 and r1 <= 65.0 and (125.0 <= ang_deg <= 235.0))
            mat_name = "terrace" if is_terrace else "park_grass"
            u_sc = 0.12 if is_terrace else 0.15
            b.add_quad(
                mat_name, p00, p10, p11, p01,
                (p00[0] * u_sc, p00[1] * u_sc), (p10[0] * u_sc, p10[1] * u_sc),
                (p11[0] * u_sc, p11[1] * u_sc), (p01[0] * u_sc, p01[1] * u_sc),
            )

    # 2. Outer Stone Promenade Ring Wrapping All 4 Sides Outside Van Mieu Walls (9.0m -> 12.6m)
    for x0, y0, x1, y1 in (
        (-12.8, 9.0, 12.8, 12.6),
        (-12.8, -12.6, 12.8, -9.0),
        (9.0, -9.0, 12.6, 9.0),
        (-12.6, -9.0, -9.0, 9.0),
    ):
        b.add_quad("bat_trang", (x0, y0, 0.002), (x1, y0, 0.002), (x1, y1, 0.002), (x0, y1, 0.002),
                   (x0 * 0.45, y0 * 0.45), (x1 * 0.45, y0 * 0.45), (x1 * 0.45, y1 * 0.45), (x0 * 0.45, y1 * 0.45))

    # 3. 4 Grand Cardinal Ceremonial Stone Avenues Radiating Outward (N, S, E, W)
    b.add_quad("stone", (-2.0, 12.6, 0.008), (2.0, 12.6, 0.008), (2.0, 31.0, 0.008), (-2.0, 31.0, 0.008), (0, 0), (2, 0), (2, 9), (0, 9))
    b.add_quad("stone", (-2.2, -31.0, 0.008), (2.2, -31.0, 0.008), (2.2, -12.6, 0.008), (-2.2, -12.6, 0.008), (0, 0), (2, 0), (2, 9), (0, 9))
    b.add_quad("stone", (12.6, -1.8, 0.008), (30.0, -1.8, 0.008), (30.0, 1.8, 0.008), (12.6, 1.8, 0.008), (0, 0), (9, 0), (9, 2), (0, 2))
    b.add_quad("stone", (-30.0, -1.8, 0.008), (-12.6, -1.8, 0.008), (-12.6, 1.8, 0.008), (-30.0, 1.8, 0.008), (0, 0), (9, 0), (9, 2), (0, 2))

    # 4. Circling Emerald Heritage Moat (Ho Van / Song Huong) Ring: inner 13.6m -> outer 20.6m!
    # Stone inner & outer moat embankments
    for r_emb in (13.45, 20.75):
        for ai in range(n_ang):
            a0 = 2.0 * math.pi * ai / n_ang
            a1 = 2.0 * math.pi * (ai + 1) / n_ang
            mx = 0.5 * (r_emb * math.cos(a0) + r_emb * math.cos(a1))
            my = 0.5 * (r_emb * math.sin(a0) + r_emb * math.sin(a1))
            # Leave clean opening at cardinal bridge heads
            if abs(mx) < 1.9 or abs(my) < 1.9:
                continue
            r_in, r_out = r_emb - 0.24, r_emb + 0.24
            q0 = (r_in * math.cos(a0), r_in * math.sin(a0), 0.22)
            q1 = (r_out * math.cos(a0), r_out * math.sin(a0), 0.22)
            q2 = (r_out * math.cos(a1), r_out * math.sin(a1), 0.22)
            q3 = (r_in * math.cos(a1), r_in * math.sin(a1), 0.22)
            b.add_quad("stone", q0, q1, q2, q3)
            # Outer vertical curb face
            b.add_quad("stone", (q1[0], q1[1], -0.05), (q2[0], q2[1], -0.05), q2, q1)
            b.add_quad("stone", (q3[0], q3[1], -0.05), (q0[0], q0[1], -0.05), q0, q3)

    # Shimmering Jade Water Surface across the entire circling moat
    for ai in range(n_ang):
        a0 = 2.0 * math.pi * ai / n_ang
        a1 = 2.0 * math.pi * (ai + 1) / n_ang
        r0, r1 = 13.55, 20.65
        w0 = (r0 * math.cos(a0), r0 * math.sin(a0), 0.08)
        w1 = (r1 * math.cos(a0), r1 * math.sin(a0), 0.08)
        w2 = (r1 * math.cos(a1), r1 * math.sin(a1), 0.08)
        w3 = (r0 * math.cos(a1), r0 * math.sin(a1), 0.08)
        b.add_quad("water", w0, w1, w2, w3, (w0[0] * 0.22, w0[1] * 0.22), (w1[0] * 0.22, w1[1] * 0.22),
                   (w2[0] * 0.22, w2[1] * 0.22), (w3[0] * 0.22, w3[1] * 0.22))

    # 5. 4 Sculpted Arched Vermilion & Stone Bridges Spanning the Outer Moat (N, S, E, W)
    def _add_cardinal_bridge(axis: str, sign: float):
        segs = 12
        r_s, r_e = 13.2, 21.0
        half_w = 1.45
        for i in range(segs):
            t0, t1 = i / segs, (i + 1) / segs
            d0 = sign * (r_s + (r_e - r_s) * t0)
            d1 = sign * (r_s + (r_e - r_s) * t1)
            z0 = 0.22 + 0.92 * (4.0 * t0 * (1.0 - t0))
            z1 = 0.22 + 0.92 * (4.0 * t1 * (1.0 - t1))
            if axis == "y":
                p0, p1, p2, p3 = (-half_w, d0, z0), (half_w, d0, z0), (half_w, d1, z1), (-half_w, d1, z1)
                if sign < 0:
                    p0, p1, p2, p3 = p3, p2, p1, p0
                b.add_quad("stone", p0, p1, p2, p3, (0, t0 * 3), (1.5, t0 * 3), (1.5, t1 * 3), (0, t1 * 3))
                for sx in (-half_w + 0.08, half_w - 0.08):
                    b.add_quad("vermilion", (sx, d0, z0), (sx, d1, z1), (sx, d1, z1 + 0.56), (sx, d0, z0 + 0.56))
                    b.add_quad("vermilion", (sx, d1, z1), (sx, d0, z0), (sx, d0, z0 + 0.56), (sx, d1, z1 + 0.56))
                    if i % 2 == 0:
                        b.add_box("vermilion", sx, d0, z0 + 0.34, 0.14, 0.14, 0.72)
                        b.add_sphere("gold", sx, d0, z0 + 0.74, 0.09, 0.09, 0.11, stacks=4, slices=6)
            else:
                p0, p1, p2, p3 = (d0, -half_w, z0), (d1, -half_w, z1), (d1, half_w, z1), (d0, half_w, z0)
                if sign < 0:
                    p0, p1, p2, p3 = p1, p0, p3, p2
                b.add_quad("stone", p0, p1, p2, p3, (t0 * 3, 0), (t1 * 3, 0), (t1 * 3, 1.5), (t0 * 3, 1.5))
                for sy in (-half_w + 0.08, half_w - 0.08):
                    b.add_quad("vermilion", (d0, sy, z0), (d1, sy, z1), (d1, sy, z1 + 0.56), (d0, sy, z0 + 0.56))
                    b.add_quad("vermilion", (d1, sy, z1), (d0, sy, z0), (d0, sy, z0 + 0.56), (d1, sy, z1 + 0.56))
                    if i % 2 == 0:
                        b.add_box("vermilion", d0, sy, z0 + 0.34, 0.14, 0.14, 0.72)
                        b.add_sphere("gold", d0, sy, z0 + 0.74, 0.09, 0.09, 0.11, stacks=4, slices=6)

    _add_cardinal_bridge("y", 1.0)
    _add_cardinal_bridge("y", -1.0)
    _add_cardinal_bridge("x", 1.0)
    _add_cardinal_bridge("x", -1.0)

    # 6. Floating Pink Lotus Clusters & Stone Flower Beds Around the Outer Moat & Promenade
    for ang_deg in (22, 40, 62, 115, 138, 158, 205, 228, 250, 295, 318, 342):
        rad = math.radians(ang_deg)
        r_l = 16.8 + 1.4 * math.sin(rad * 3.0)
        b.add_lotus_flower("lotus_pink", "gold", "leaf", r_l * math.cos(rad), r_l * math.sin(rad), 0.10, scale=1.85)
        b.add_lotus_flower("lotus_pink", "gold", "leaf", (r_l + 0.9) * math.cos(rad + 0.05), (r_l + 0.9) * math.sin(rad + 0.05), 0.10, scale=1.35)

    # Raised stone ornamental flower planters framing the outer corners of the brick wall
    for fx, fy in ((-10.8, 10.8), (10.8, 10.8), (10.8, -10.8), (-10.8, -10.8)):
        b.add_cylinder("stone", fx, fy, 0.0, 0.42, 1.35, 1.42, segs=12)
        b.add_sphere("blossom", fx, fy, 0.58, 1.15, 1.15, 0.42, stacks=5, slices=10)

    # 7. Stone Pagoda Islet Base in NE Outer Lake for 7-Tier Tran Quoc Pagoda (16.8, 11.2)
    b.add_cylinder("stone", 14.4, 9.6, 0.0, 0.55, 3.2, 2.8, segs=18)
    b.add_cylinder("park_grass", 14.4, 9.6, 0.54, 0.62, 2.6, 2.4, segs=18)

    b.write()


def build_outer_tam_quan_gate():
    """Cong Tam Quan Van Mieu Mon & 4 Tu Tru Obelisk Pillars."""
    b = ObjBuilder("outer_tam_quan_gate")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("ivory", kd=(0.93, 0.87, 0.74))
    b.define_material("brick", kd=(1.0, 1.0, 1.0), tex="van_mieu_brick.png")
    b.define_material("vermilion", kd=(1.0, 1.0, 1.0), tex="vermilion_wood.png")
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.52, 0.14, 0.10))
    b.define_material("gold", kd=(0.98, 0.80, 0.22), ke=(0.24, 0.16, 0.02))
    b.define_material("plaque", kd=(1.0, 1.0, 1.0), ke=(0.20, 0.14, 0.04), tex="tam_quan_plaque.png")

    # Stepped granite base plinth
    b.add_box("stone", 0, 0, 0.16, 8.6, 2.2, 0.32, uv_scale=0.45)

    # 4 Heavy Masonry Gate Piers forming 3 Archways (Central Grand + 2 Side Arches)
    for px, wx in ((-3.45, 0.95), (-1.45, 0.82), (1.45, 0.82), (3.45, 0.95)):
        b.add_box("stone", px, 0, 0.52, wx + 0.14, 1.44, 0.42)
        b.add_box("ivory", px, 0, 1.85, wx, 1.28, 2.35)
        b.add_box("vermilion", px, 0, 3.08, wx + 0.12, 1.38, 0.16)

    # 3 True Curved Semicircular Arches across piers
    for ax, ar, az in ((0.0, 1.04, 1.98), (-2.45, 0.58, 1.72), (2.45, 0.58, 1.72)):
        segs = 10
        for i in range(segs):
            a0 = math.pi * i / segs
            a1 = math.pi * (i + 1) / segs
            x0, z0 = ax + ar * math.cos(a0), az + ar * math.sin(a0)
            x1, z1 = ax + ar * math.cos(a1), az + ar * math.sin(a1)
            b.add_quad("ivory", (x0, -0.64, z0), (x1, -0.64, z1), (x1, -0.64, 3.10), (x0, -0.64, 3.10))
            b.add_quad("ivory", (x1, 0.64, z1), (x0, 0.64, z0), (x0, 0.64, 3.10), (x1, 0.64, 3.10))

    # Side Lower Sweeping Roofs over Left & Right Wings
    for sx in (-2.65, 2.65):
        b.add_vietnamese_curved_roof("roof_red", "roof_trim", sx, 0, 3.14, hx=1.75, hy=1.18, height=0.88, corner_lift=0.28, ridge_hx=0.72, ridge_hy=0.14, steps=7)

    # Central 2nd-Floor Vermilion Pavilion + Golden Signboard + Upper Sweeping Pagoda Roof
    b.add_box("vermilion", 0, 0, 3.92, 3.10, 1.22, 1.56, uv_scale=0.55)
    b.add_quad("plaque", (-1.15, -0.65, 3.72), (1.15, -0.65, 3.72), (1.15, -0.65, 4.46), (-1.15, -0.65, 4.46), (0, 0), (1, 0), (1, 1), (0, 1))
    b.add_quad("plaque", (1.15, 0.65, 3.72), (-1.15, 0.65, 3.72), (-1.15, 0.65, 4.46), (1.15, 0.65, 4.46), (0, 0), (1, 0), (1, 1), (0, 1))
    b.add_vietnamese_curved_roof("roof_red", "roof_trim", 0, 0, 4.68, hx=2.55, hy=1.45, height=1.22, corner_lift=0.38, ridge_hx=1.18, ridge_hy=0.18, steps=8)
    b.add_sphere("gold", 0, 0, 6.12, 0.22, 0.22, 0.30, stacks=6, slices=10)

    # 4 Iconic Tu Tru Ceremonial Obelisk Pillars Flanking the Gate
    for tx, h_t in ((-5.1, 4.6), (-4.4, 3.6), (4.4, 3.6), (5.1, 4.6)):
        b.add_box("stone", tx, 0, 0.35, 0.72, 0.72, 0.70)
        b.add_box("ivory", tx, 0, h_t * 0.5 + 0.3, 0.44, 0.44, h_t - 0.6)
        b.add_box("vermilion", tx, 0, h_t - 0.12, 0.58, 0.58, 0.22)
        b.add_sphere("gold", tx, 0, h_t + 0.28, 0.22, 0.22, 0.32, stacks=6, slices=10)

    b.write()


def build_outer_tran_quoc_pagoda():
    """7-Tier Hexagonal Vermilion Buddhist Stupa (Chua Tran Quoc, Ha Noi) on Outer Lake Islet."""
    b = ObjBuilder("outer_tran_quoc_pagoda")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("brick", kd=(1.0, 1.0, 1.0), tex="van_mieu_brick.png")
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.45, 0.12, 0.09))
    b.define_material("white_niche", kd=(0.96, 0.95, 0.90), ke=(0.20, 0.18, 0.12))
    b.define_material("gold", kd=(0.98, 0.80, 0.22), ke=(0.28, 0.20, 0.03))

    # Stepped hexagonal granite podium
    b.add_cylinder("stone", 0, 0, 0.0, 0.45, 2.25, 2.05, segs=6)
    b.add_cylinder("stone", 0, 0, 0.45, 0.85, 1.85, 1.72, segs=6)

    # 7 Tapering Hexagonal Vermilion Brick Tiers with White Arched Buddha Niches & Sweeping Eaves
    z = 0.85
    for tier in range(7):
        scale = 1.0 - tier * 0.095
        h_t = 1.18 * (0.94 ** tier)
        r_body = 1.48 * scale
        r_eave = 1.92 * scale
        b.add_cylinder("brick", 0, 0, z, z + h_t, r_body, r_body * 0.96, segs=6)
        # 6 White arched Buddha niches around each hexagonal face
        for k in range(6):
            ang = math.radians(30 + k * 60)
            nx, ny = (r_body * 0.90) * math.cos(ang), (r_body * 0.90) * math.sin(ang)
            b.add_sphere("white_niche", nx, ny, z + h_t * 0.50, 0.20 * scale, 0.20 * scale, 0.34 * scale, stacks=5, slices=8)
        # Sweeping upturned hexagonal tile eave skirt
        b.add_cylinder("roof_red", 0, 0, z + h_t - 0.10, z + h_t + 0.16, r_eave, r_body * 0.98, segs=6)
        b.add_cylinder("roof_trim", 0, 0, z + h_t - 0.15, z + h_t - 0.09, r_eave * 0.99, r_eave * 0.99, segs=6)
        z += h_t + 0.08

    # Gleaming Golden Multi-Ring Lotus Spire (Cuu Pham Lien Hoa)
    b.add_cylinder("gold", 0, 0, z, z + 0.35, 0.46, 0.24, segs=12)
    b.add_sphere("gold", 0, 0, z + 0.55, 0.28, 0.28, 0.36, stacks=6, slices=10)
    b.add_cylinder("gold", 0, 0, z + 0.85, z + 1.65, 0.12, 0.01, segs=10)
    b.write()


def build_outer_karst_horizon():
    """360-Degree Ha Long Bay & Trang An Ninh Binh Limestone Karst Mountain Ring (r=38m..76m)."""
    b = ObjBuilder("outer_karst_horizon")
    b.define_material("karst", kd=(1.0, 1.0, 1.0), tex="karst_limestone.png")
    b.define_material("karst_far", kd=(0.76, 0.86, 0.88), tex="karst_limestone.png")

    rng = random.Random(202609)

    def _add_karst_peak(mat: str, cx: float, cy: float, r_base: float, height: float, seed_off: float):
        # Organic multi-ring sculpted conical karst peak with ridged silhouette
        stacks = 6
        slices = 12
        rings = []
        for si in range(stacks + 1):
            t = si / float(stacks)
            z = -0.3 + height * (t ** 0.82)
            rad_profile = r_base * ((1.0 - t) ** 0.62) + 0.35 * r_base * math.sin(t * math.pi) * 0.28
            if si == stacks:
                rad_profile = max(0.4, r_base * 0.12)
            ring = []
            for j in range(slices):
                ang = 2.0 * math.pi * j / slices
                crag = 1.0 + 0.20 * math.sin(ang * 3.0 + seed_off) + 0.12 * math.cos(ang * 5.0 - seed_off * 1.7)
                px = cx + rad_profile * crag * math.cos(ang)
                py = cy + rad_profile * crag * math.sin(ang)
                ring.append((px, py, z))
            rings.append(ring)

        for si in range(stacks):
            v0, v1 = si / float(stacks), (si + 1) / float(stacks)
            for j in range(slices):
                jn = (j + 1) % slices
                u0, u1 = j / float(slices) * 2.0, (j + 1) / float(slices) * 2.0
                b.add_quad(mat, rings[si][j], rings[si][jn], rings[si + 1][jn], rings[si + 1][j],
                           (u0, v0), (u1, v0), (u1, v1), (u0, v1))
        # Rounded emerald peak summit cap
        apex = (cx, cy, height + 0.45)
        for j in range(slices):
            jn = (j + 1) % slices
            b.add_tri(mat, rings[stacks][j], rings[stacks][jn], apex, (0.5, 0.95), (0.6, 0.95), (0.55, 1.0))

    # Inner Dramatic Karst Ring (14 sculpted limestone monoliths around r=42..56m)
    for i in range(14):
        ang = 2.0 * math.pi * i / 14.0 + rng.uniform(-0.10, 0.10)
        dist = rng.uniform(43.0, 56.0)
        r_b = rng.uniform(7.5, 12.5)
        h_p = rng.uniform(11.0, 21.0)
        _add_karst_peak("karst", dist * math.cos(ang), dist * math.sin(ang), r_b, h_p, i * 1.37)

    # Outer Towering Misty Blue-Jade Horizon Mountain Ring (18 broad peaks around r=60..76m)
    for i in range(18):
        ang = 2.0 * math.pi * (i + 0.5) / 18.0 + rng.uniform(-0.08, 0.08)
        dist = rng.uniform(62.0, 75.0)
        r_b = rng.uniform(11.0, 17.5)
        h_p = rng.uniform(16.0, 28.0)
        _add_karst_peak("karst_far", dist * math.cos(ang), dist * math.sin(ang), r_b, h_p, i * 2.13)

    b.write()


def build_outer_old_quarter_row():
    """Cluster of 3 Staggered Hanoi Old Quarter / Hoi An Yellow Heritage Shophouses for Outer Promenade."""
    b = ObjBuilder("outer_old_quarter_row")
    b.define_material("ochre", kd=(1.0, 1.0, 1.0), tex="hoi_an_ochre.png")
    b.define_material("cream", kd=(0.94, 0.88, 0.72))
    b.define_material("brick", kd=(1.0, 1.0, 1.0), tex="van_mieu_brick.png")
    b.define_material("wood", kd=(0.36, 0.18, 0.10))
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.45, 0.18, 0.12))
    b.define_material("win_glow", kd=(1.0, 0.88, 0.52), ke=(0.72, 0.54, 0.18))
    b.define_material("lan_red", kd=(1.0, 0.20, 0.16), ke=(0.82, 0.14, 0.08))
    b.define_material("lan_gold", kd=(1.0, 0.82, 0.18), ke=(0.82, 0.62, 0.08))

    houses = [
        (-4.2, 0.0, 3.8, 3.0, 3.6, "ochre"),
        (0.0, 0.3, 4.2, 3.2, 4.5, "cream"),
        (4.3, -0.1, 3.8, 3.0, 3.9, "ochre"),
    ]
    for hx, hy, wx, wy, hh, wall_m in houses:
        b.add_box(wall_m, hx, hy, hh * 0.5, wx, wy, hh, uv_scale=0.45)
        # Warm shuttered shop doorway & glowing upper windows
        b.add_box("wood", hx, hy - wy * 0.51, 1.05, wx * 0.44, 0.10, 2.05)
        b.add_box("win_glow", hx, hy - wy * 0.52, 1.05, wx * 0.34, 0.06, 1.72)
        for dw in (-wx * 0.25, wx * 0.25):
            b.add_box("wood", hx + dw, hy - wy * 0.51, hh * 0.72, 0.72, 0.10, 0.92)
            b.add_box("win_glow", hx + dw, hy - wy * 0.52, hh * 0.72, 0.52, 0.06, 0.72)
        # Timber balcony ledge + overhanging curved yin-yang tile roof
        b.add_box("wood", hx, hy - wy * 0.58, hh * 0.52, wx * 0.92, 0.34, 0.12)
        b.add_vietnamese_curved_roof("roof_red", "roof_trim", hx, hy, hh, hx=wx * 0.62, hy=wy * 0.64, height=1.25, corner_lift=0.26, ridge_hx=wx * 0.38, ridge_hy=0.14, steps=7)
        # Hanging glowing silk lanterns under balcony eaves
        for lx, lm in ((hx - 1.1, "lan_red"), (hx, "lan_gold"), (hx + 1.1, "lan_red")):
            b.add_sphere(lm, lx, hy - wy * 0.64, hh * 0.44, 0.17, 0.17, 0.23, stacks=5, slices=8)
    b.write()


def build_outer_scenic_trees():
    """Curated 360-Degree Botanical Grove Ring Outside Courtyard: Weeping Willows, Flame Trees, Banyans & Lanterns."""
    b = ObjBuilder("outer_scenic_trees")
    b.define_material("bark", kd=(0.40, 0.28, 0.18))
    b.define_material("leaf", kd=(1.0, 1.0, 1.0), tex="foliage_leaf.png")
    b.define_material("willow_leaf", kd=(0.56, 0.88, 0.44), tex="foliage_leaf.png")
    b.define_material("blossom", kd=(1.0, 1.0, 1.0), tex="blossom_canopy.png")
    b.define_material("stone", kd=(1.0, 1.0, 1.0), tex="thanh_hoa_stone.png")
    b.define_material("glow", kd=(1.0, 0.88, 0.36), ke=(0.95, 0.72, 0.18))
    b.define_material("roof_red", kd=(1.0, 1.0, 1.0), tex="roof_ngoi_do.png")
    b.define_material("roof_trim", kd=(0.48, 0.15, 0.10))

    def _add_willow(cx: float, cy: float, sc: float):
        # Lakeside Weeping Willow (Lieu Ru Ven Ho) with gracefully drooping emerald curtain fronds
        b.add_cylinder("bark", cx, cy, 0.0, 2.6 * sc, 0.28 * sc, 0.16 * sc, segs=8)
        b.add_sphere("willow_leaf", cx, cy, 3.1 * sc, 1.35 * sc, 1.35 * sc, 0.85 * sc, stacks=5, slices=9)
        for k in range(7):
            ang = 2.0 * math.pi * k / 7.0
            fx = cx + 1.05 * sc * math.cos(ang)
            fy = cy + 1.05 * sc * math.sin(ang)
            b.add_cylinder("willow_leaf", fx, fy, 0.85 * sc, 2.85 * sc, 0.24 * sc, 0.34 * sc, segs=6)

    def _add_flame_tree(cx: float, cy: float, sc: float):
        # Iconic Vietnamese Flamboyant Flame Tree (Hoa Phuong Do / Hoa Dao)
        b.add_cylinder("bark", cx, cy, 0.0, 2.5 * sc, 0.34 * sc, 0.20 * sc, segs=8)
        for dx, dy, dz, rx, ry, rz in (
            (0.0, 0.0, 3.4, 1.85, 1.85, 0.78),
            (1.15, 0.55, 3.1, 1.25, 1.15, 0.62),
            (-1.10, -0.60, 3.0, 1.20, 1.18, 0.60),
            (-0.45, 1.10, 3.2, 1.18, 1.15, 0.58),
        ):
            b.add_sphere("blossom", cx + dx * sc, cy + dy * sc, dz * sc, rx * sc, ry * sc, rz * sc, stacks=5, slices=9)

    def _add_tall_banyan(cx: float, cy: float, sc: float):
        b.add_cylinder("bark", cx, cy, 0.0, 3.2 * sc, 0.45 * sc, 0.26 * sc, segs=9)
        for dx, dy, dz, rx, ry, rz in (
            (0.0, 0.0, 4.2, 2.1, 2.1, 1.15),
            (1.4, 0.6, 3.8, 1.45, 1.35, 0.88),
            (-1.3, 0.7, 3.9, 1.4, 1.35, 0.85),
            (0.3, -1.3, 3.7, 1.35, 1.4, 0.85),
        ):
            b.add_sphere("leaf", cx + dx * sc, cy + dy * sc, dz * sc, rx * sc, ry * sc, rz * sc, stacks=5, slices=9)

    def _add_outer_lantern(cx: float, cy: float):
        b.add_cylinder("stone", cx, cy, 0.0, 1.15, 0.22, 0.14, segs=6)
        b.add_cylinder("glow", cx, cy, 1.15, 1.55, 0.20, 0.20, segs=6)
        b.add_vietnamese_curved_roof("roof_red", "roof_trim", cx, cy, 1.52, hx=0.38, hy=0.38, height=0.28, corner_lift=0.08, steps=4)

    # Ring A: Lakeside Weeping Willows curving around inner moat bank (r ~ 12.6..13.2m)
    for ang_deg in (24, 52, 126, 154, 206, 236, 306, 336):
        rad = math.radians(ang_deg)
        _add_willow(12.6 * math.cos(rad), 12.6 * math.sin(rad), 1.05 + 0.15 * math.sin(rad * 2))

    # Ring B: Vibrant Crimson Flame Trees (Hoa Phuong Do) framing the outer moat shore (r ~ 22..25m)
    for ang_deg in (18, 68, 114, 162, 198, 248, 294, 342):
        rad = math.radians(ang_deg)
        _add_flame_tree(23.5 * math.cos(rad), 23.5 * math.sin(rad), 1.18 + 0.18 * math.cos(rad * 3))

    # Ring C: Majestic Ancient Temple Banyan Groves backing the outer parkland (r ~ 28..35m)
    for ang_deg in (38, 82, 134, 176, 218, 264, 316, 355):
        rad = math.radians(ang_deg)
        r_b = 30.5 + 3.5 * math.sin(rad * 2.0)
        _add_tall_banyan(r_b * math.cos(rad), r_b * math.sin(rad), 1.32 + 0.22 * math.sin(rad * 4))

    # Grand Ceremonial Stone Lanterns flanking all 4 bridge entrances
    for lx, ly in (
        (-2.2, 12.4), (2.2, 12.4), (-2.2, -12.4), (2.2, -12.4),
        (12.4, -2.2), (12.4, 2.2), (-12.4, -2.2), (-12.4, 2.2),
        (-2.2, 21.6), (2.2, 21.6), (-2.2, -21.6), (2.2, -21.6),
    ):
        _add_outer_lantern(lx, ly)

    b.write()


def build_vietnam_sky_dome():
    """Full 360-Degree Smooth Painted Hanoi Azure Sky Hemisphere (radius 86m, smooth inward normals)."""
    b = ObjBuilder("vietnam_sky_dome")
    # Smooth upward-biased normal eliminates polygonal dome facets; Ka=1 + bright azure texture = silky blue sky!
    b.define_material("sky", kd=(0.25, 0.25, 0.25), ka=(1.0, 1.0, 1.0), ks=(0.0, 0.0, 0.0), ke=None, tex="hanoi_sky_dome.png")
    radius = 86.0
    stacks = 16
    slices = 48
    up_ni = b._add_n((0.0, 0.0, 1.0))  # Uniform upward normal eliminates all polygonal dome facets!
    for i in range(stacks):
        phi0 = -0.06 + (math.pi * 0.5 + 0.06) * (i / float(stacks))
        phi1 = -0.06 + (math.pi * 0.5 + 0.06) * ((i + 1) / float(stacks))
        v0 = max(0.01, min(0.99, i / float(stacks)))
        v1 = max(0.01, min(0.99, (i + 1) / float(stacks)))
        for j in range(slices):
            th0 = 2.0 * math.pi * j / slices
            th1 = 2.0 * math.pi * (j + 1) / slices
            u0 = j / float(slices)
            u1 = (j + 1) / float(slices)
            p00 = (radius * math.cos(phi0) * math.cos(th0), radius * math.cos(phi0) * math.sin(th0), radius * math.sin(phi0))
            p10 = (radius * math.cos(phi0) * math.cos(th1), radius * math.cos(phi0) * math.sin(th1), radius * math.sin(phi0))
            p11 = (radius * math.cos(phi1) * math.cos(th1), radius * math.cos(phi1) * math.sin(th1), radius * math.sin(phi1))
            p01 = (radius * math.cos(phi1) * math.cos(th0), radius * math.cos(phi1) * math.sin(th0), radius * math.sin(phi1))
            vi0 = b._add_v(p00)
            vi1 = b._add_v(p01)
            vi2 = b._add_v(p11)
            vi3 = b._add_v(p10)
            t0 = b._add_uv((u0, v0))
            t1 = b._add_uv((u0, v1))
            t2 = b._add_uv((u1, v1))
            t3 = b._add_uv((u1, v0))
            b.groups.setdefault("sky", []).append(((vi0, t0, up_ni), (vi1, t1, up_ni), (vi2, t2, up_ni)))
            b.groups["sky"].append(((vi0, t0, up_ni), (vi2, t2, up_ni), (vi3, t3, up_ni)))
    b.write()


def main():
    generate_textures()
    build_courtyard()
    build_khue_van_cac()
    build_chua_mot_cot()
    build_ngo_mon_hue()
    build_ho_guom_the_huc()
    build_hoi_an_house()
    build_bia_tien_si()
    build_bamboo_clump()
    build_ancient_banyan()
    build_visitor_ao_dai()
    build_stone_lantern_and_urn()
    build_outer_park_landscape()
    build_outer_tam_quan_gate()
    build_outer_tran_quoc_pagoda()
    build_outer_karst_horizon()
    build_outer_old_quarter_row()
    build_outer_scenic_trees()
    build_vietnam_sky_dome()
    tex_cnt = len([f for f in os.listdir(TEX_DIR) if f.endswith(".png")])
    obj_cnt = len([f for f in os.listdir(MESH_DIR) if f.endswith(".obj")])
    print(f"[OK] Generated {tex_cnt} high-res PNG textures & {obj_cnt} sculpted 3D OBJ/MTL heritage meshes in {MODEL_DIR}")


if __name__ == "__main__":
    main()
