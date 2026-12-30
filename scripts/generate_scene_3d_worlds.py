#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scripts/generate_scene_3d_worlds.py
10-SCENE PURE GAZEBO FORTRESS 3D ASSET & WORLD GENERATOR (LUMI OS v10.0)
========================================================================
Sinh dong bo 1-1 tron bo 10 the gioi 3D Gazebo Fortress (5 Sang + 5 Toi)
khop chinh xac voi 10 phong canh giao dien Web HMI:
  - 10 vom troi 360 do ve thu cong (PNG 1024x512 + OBJ/MTL muot)
  - 18 chat lieu kien truc & thien nhien do phan giai cao (PNG)
  - 34 mo hinh luoi 3D dieu khac (.obj + .mtl) theo tung chu de
  - 10 tep the gioi Gazebo Fortress chuan SDF 1.8 (simulation/worlds/scene_<id>.sdf)
    dung chung Robot LUMI 12 khop + GPU LiDAR 180-tia + Camera + IMU + DiffDrive.
100% ngoai tuyen (khong dung fuel.gazebosim.org hay CDN ngoai).
"""

import math
import os
import random
import re
import sys
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

MODEL_DIR = os.path.join(ROOT_DIR, "simulation", "models", "lumi_scenes")
TEX_DIR = os.path.join(MODEL_DIR, "textures")
MESH_DIR = os.path.join(MODEL_DIR, "meshes")
WORLDS_DIR = os.path.join(ROOT_DIR, "simulation", "worlds")
VN_WORLD_SDF = os.path.join(WORLDS_DIR, "vietnam_heritage_lumi_world.sdf")


# ==============================================================================
# 1. PARAMETRIC 3D OBJ/MTL BUILDER (SMOOTH NORMALS, CLEAN UVS, ZERO DEPS)
# ==============================================================================
class SceneObjBuilder:
    def __init__(self, name: str):
        self.name = name
        self.verts: List[Tuple[float, float, float]] = []
        self.uvs: List[Tuple[float, float]] = []
        self.norms: List[Tuple[float, float, float]] = []
        self.groups: Dict[str, List[Tuple[Tuple[int, int, int], ...]]] = {}
        self.materials: Dict[str, Dict[str, object]] = {}

    def define_material(
        self,
        name: str,
        kd=(0.9, 0.9, 0.9),
        ka=None,
        ks=(0.14, 0.14, 0.14),
        ke=None,
        tex: str = None,
    ):
        if ka is None:
            ka = tuple(min(1.0, c * 0.90) for c in kd)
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

    def add_quad_double(self, mat: str, p0, p1, p2, p3, uv0=(0, 0), uv1=(1, 0), uv2=(1, 1), uv3=(0, 1)):
        self.add_quad(mat, p0, p1, p2, p3, uv0, uv1, uv2, uv3)
        self.add_quad(mat, p3, p2, p1, p0, uv3, uv2, uv1, uv0)

    def add_tri(self, mat: str, p0, p1, p2, uv0=(0, 0), uv1=(1, 0), uv2=(0.5, 1)):
        ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        bx, by, bz = p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2]
        ni = self._add_n((ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx))
        v0, v1, v2 = self._add_v(p0), self._add_v(p1), self._add_v(p2)
        t0, t1, t2 = self._add_uv(uv0), self._add_uv(uv1), self._add_uv(uv2)
        self.groups.setdefault(mat, []).append(((v0, t0, ni), (v1, t1, ni), (v2, t2, ni)))

    def add_box(self, mat: str, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, uv_scale: float = 0.6):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, x1 = cx - hx, cx + hx
        y0, y1 = cy - hy, cy + hy
        z0, z1 = cz - hz, cz + hz
        ux, uy, uz = max(0.25, sx * uv_scale), max(0.25, sy * uv_scale), max(0.25, sz * uv_scale)
        self.add_quad(mat, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (0, 0), (uy, 0), (uy, uz), (0, uz))
        self.add_quad(mat, (x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (0, 0), (uy, 0), (uy, uz), (0, uz))
        self.add_quad(mat, (x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (0, 0), (ux, 0), (ux, uz), (0, uz))
        self.add_quad(mat, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, 0), (ux, 0), (ux, uz), (0, uz))
        self.add_quad(mat, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0), (ux, 0), (ux, uy), (0, uy))
        self.add_quad(mat, (x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (0, 0), (ux, 0), (ux, uy), (0, uy))

    def add_cylinder(
        self,
        mat: str,
        cx: float,
        cy: float,
        z0: float,
        z1: float,
        r0: float,
        r1: float = None,
        segs: int = 14,
        cap_top: bool = True,
        cap_bot: bool = True,
    ):
        if r1 is None:
            r1 = r0
        ring0, ring1 = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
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
                a0, a1 = 2.0 * math.pi * i / segs, 2.0 * math.pi * j / segs
                self.add_tri(
                    mat,
                    top_c,
                    ring1[i],
                    ring1[j],
                    (0.5, 0.5),
                    (0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)),
                    (0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1)),
                )
        if cap_bot and r0 > 1e-4:
            bot_c = (cx, cy, z0)
            for i in range(segs):
                j = (i + 1) % segs
                self.add_tri(mat, bot_c, ring0[j], ring0[i])

    def add_sphere(
        self,
        mat: str,
        cx: float,
        cy: float,
        cz: float,
        rx: float,
        ry: float = None,
        rz: float = None,
        stacks: int = 7,
        slices: int = 12,
    ):
        if ry is None:
            ry = rx
        if rz is None:
            rz = rx
        for i in range(stacks):
            phi0 = -math.pi * 0.5 + math.pi * i / stacks
            phi1 = -math.pi * 0.5 + math.pi * (i + 1) / stacks
            for j in range(slices):
                th0 = 2.0 * math.pi * j / slices
                th1 = 2.0 * math.pi * (j + 1) / slices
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

    def add_torus(
        self,
        mat: str,
        cx: float,
        cy: float,
        cz: float,
        major_r: float,
        minor_r: float,
        tilt_x: float = 0.0,
        tilt_y: float = 0.0,
        segs_u: int = 28,
        segs_v: int = 10,
    ):
        cx_t, sx_t = math.cos(tilt_x), math.sin(tilt_x)
        cy_t, sy_t = math.cos(tilt_y), math.sin(tilt_y)

        def _pt(u: float, v: float):
            r = major_r + minor_r * math.cos(v)
            x0 = r * math.cos(u)
            y0 = r * math.sin(u)
            z0 = minor_r * math.sin(v)
            # Rotate around X then Y
            y1 = y0 * cx_t - z0 * sx_t
            z1 = y0 * sx_t + z0 * cx_t
            x2 = x0 * cy_t + z1 * sy_t
            z2 = -x0 * sy_t + z1 * cy_t
            return (cx + x2, cy + y1, cz + z2)

        for iu in range(segs_u):
            u0 = 2.0 * math.pi * iu / segs_u
            u1 = 2.0 * math.pi * (iu + 1) / segs_u
            for iv in range(segs_v):
                v0 = 2.0 * math.pi * iv / segs_v
                v1 = 2.0 * math.pi * (iv + 1) / segs_v
                self.add_quad(
                    mat,
                    _pt(u0, v0),
                    _pt(u1, v0),
                    _pt(u1, v1),
                    _pt(u0, v1),
                    (iu / segs_u, iv / segs_v),
                    ((iu + 1) / segs_u, iv / segs_v),
                    ((iu + 1) / segs_u, (iv + 1) / segs_v),
                    (iu / segs_u, (iv + 1) / segs_v),
                )

    def add_curved_roof(
        self,
        mat: str,
        trim_mat: str,
        cx: float,
        cy: float,
        z_base: float,
        hx: float,
        hy: float,
        height: float,
        corner_lift: float = 0.22,
        ridge_hx: float = 0.0,
        ridge_hy: float = 0.0,
        steps: int = 7,
    ):
        def eval_pt(side: int, u: float, v: float):
            z_slope = z_base + height * ((1.0 - v) ** 1.45)
            flare = corner_lift * (v ** 2.2) * (abs(u) ** 2.5)
            z = z_slope + flare
            ef = 1.0 + 0.08 * (v ** 2.0) * (abs(u) ** 2.4)
            rx = (ridge_hx + (hx - ridge_hx) * v) * ef
            ry = (ridge_hy + (hy - ridge_hy) * v) * ef
            if side == 0:
                return (cx + rx, cy + u * ry, z)
            if side == 1:
                return (cx - u * rx, cy + ry, z)
            if side == 2:
                return (cx - rx, cy - u * ry, z)
            return (cx + u * rx, cy - ry, z)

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
                    self.add_quad(mat, p01, p11, p10, p00, (u0 * 2.2, v1 * 2.2), (u1 * 2.2, v1 * 2.2), (u1 * 2.2, v0 * 2.2), (u0 * 2.2, v0 * 2.2))
                    self.add_quad(
                        trim_mat,
                        (p00[0], p00[1], p00[2] - 0.04),
                        (p10[0], p10[1], p10[2] - 0.04),
                        (p11[0], p11[1], p11[2] - 0.04),
                        (p01[0], p01[1], p01[2] - 0.04),
                    )
        self.add_box(trim_mat, cx, cy, z_base + height + 0.04, max(0.12, ridge_hx * 2.0 + 0.14), max(0.12, ridge_hy * 2.0 + 0.14), 0.10)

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
                mf.write("Ns 28.0\nd 1.0\nillum 2\n")
                if props.get("tex"):
                    mf.write(f"map_Kd ../textures/{props['tex']}\n")
                mf.write("\n")

        with open(obj_path, "w", encoding="utf-8") as of:
            of.write(f"# Robot Lumi 10-Scene 3D Asset: {self.name}\n")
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
# 2. PROCEDURAL TEXTURES & ALL 10 CUSTOM 360-DEGREE SKY DOME TEXTURES
# ==============================================================================
def _add_noise(arr: np.ndarray, strength: float = 6.0, seed: int = 101) -> np.ndarray:
    h, w = arr.shape[0], arr.shape[1]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # Deterministic procedural micro-grain (avoids numpy.random native DLL dependency on Windows)
    raw = np.sin(xx * 12.9898 + yy * 78.233 + float(seed) * 37.719) * 43758.5453
    frac = raw - np.floor(raw)  # [0, 1)
    grain = (frac - 0.5) * (2.2 * strength)
    if arr.ndim == 3:
        grain = grain[:, :, None]
    return np.clip(arr.astype(np.float32) + grain, 0, 255).astype(np.uint8)


def _save_sky_gradient(
    filename: str,
    stops: List[Tuple[float, Tuple[int, int, int]]],
    sun_or_moon=None,
    clouds=None,
    stars_count: int = 0,
    aurora: bool = False,
    milky_way: bool = False,
    fireworks: bool = False,
    seed: int = 1,
):
    w, h = 1024, 512
    yy, xx = np.mgrid[0:h, 0:w]
    elev = 1.0 - (yy / float(h - 1))  # 0 horizon -> 1 zenith
    ang = (xx / float(w)) * 2.0 * math.pi

    sky_r = np.zeros((h, w), dtype=np.float32)
    sky_g = np.zeros((h, w), dtype=np.float32)
    sky_b = np.zeros((h, w), dtype=np.float32)

    stops_sorted = sorted(stops, key=lambda x: x[0])
    for i in range(len(stops_sorted) - 1):
        e0, c0 = stops_sorted[i]
        e1, c1 = stops_sorted[i + 1]
        mask = (elev >= e0) & (elev <= e1 if i == len(stops_sorted) - 2 else elev < e1)
        span = max(1e-5, e1 - e0)
        t = np.clip((elev - e0) / span, 0.0, 1.0)
        sky_r = np.where(mask, c0[0] * (1.0 - t) + c1[0] * t, sky_r)
        sky_g = np.where(mask, c0[1] * (1.0 - t) + c1[1] * t, sky_g)
        sky_b = np.where(mask, c0[2] * (1.0 - t) + c1[2] * t, sky_b)

    if milky_way:
        # Sweeping multicolor golden-rose-violet-sapphire diagonal Milky Way band
        band_center = 0.42 + 0.24 * np.sin(ang - 0.8)
        d_band = np.abs(elev - band_center)
        core = np.exp(-((d_band / 0.14) ** 2))
        neb_w = 0.55 + 0.45 * np.sin(ang * 4.0 + elev * 10.0) * np.cos(ang * 7.0 - elev * 6.0)
        sky_r += core * (95.0 + 78.0 * neb_w)
        sky_g += core * (52.0 + 62.0 * neb_w)
        sky_b += core * (128.0 + 72.0 * neb_w)
        # Golden galactic core knot
        d_core = np.sqrt(((ang - 2.3) * 0.55) ** 2 + ((elev - 0.52) * 1.6) ** 2)
        g_glow = np.exp(-(d_core ** 2) * 6.0)
        sky_r += g_glow * 125.0
        sky_g += g_glow * 92.0
        sky_b += g_glow * 48.0

    if aurora:
        # Multi-layered emerald, cyan, and orchid-violet aurora curtains with vertical rays
        ray_fine = 0.55 + 0.45 * np.sin(ang * 38.0 + np.sin(ang * 9.0) * 3.0)
        for center_el, amp, freq, phase, col in (
            (0.36, 0.09, 2.0, 0.4, (28.0, 238.0, 152.0)),
            (0.46, 0.11, 3.0, 1.8, (36.0, 204.0, 236.0)),
            (0.56, 0.08, 2.0, 3.1, (168.0, 88.0, 245.0)),
        ):
            ribbon_y = center_el + amp * np.sin(ang * freq + phase) + 0.03 * np.cos(ang * (freq * 2.5) - phase)
            dy = elev - ribbon_y
            # Sharp lower curtain edge, feathered upward rays
            curtain = np.where(dy >= 0, np.exp(-((dy / 0.16) ** 2)), np.exp(-((dy / 0.035) ** 2)))
            curtain *= (0.45 + 0.55 * ray_fine)
            sky_r += curtain * col[0] * 0.78
            sky_g += curtain * col[1] * 0.78
            sky_b += curtain * col[2] * 0.78

    if sun_or_moon:
        u_pos, el_pos, radius, halo_col, disc_col = sun_or_moon
        s_ang = u_pos * 2.0 * math.pi
        d_az = np.minimum(np.abs(ang - s_ang), 2.0 * math.pi - np.abs(ang - s_ang))
        d_el = elev - el_pos
        dist = np.sqrt((d_az * 0.65) ** 2 + (d_el * 1.65) ** 2)
        halo = np.exp(-dist * 4.2) * 0.55 + np.exp(-dist * 14.0) * 0.75
        sky_r += halo * halo_col[0]
        sky_g += halo * halo_col[1]
        sky_b += halo * halo_col[2]
        disc = dist < radius
        sky_r = np.where(disc, disc_col[0], sky_r)
        sky_g = np.where(disc, disc_col[1], sky_g)
        sky_b = np.where(disc, disc_col[2], sky_b)

    if clouds:
        c_col, c_op = clouds
        c_env = np.exp(-((elev - 0.30) / 0.17) ** 2)
        puff_a = (0.5 + 0.5 * np.sin(ang * 4.0 + 0.5)) * (0.5 + 0.5 * np.cos((elev - 0.28) * 18.0))
        puff_b = (0.5 + 0.5 * np.cos(ang * 9.0 + 1.4)) * (0.5 + 0.5 * np.sin(elev * 26.0))
        puff_c = (0.5 + 0.5 * np.sin(ang * 15.0 - 0.8)) * (0.5 + 0.5 * np.cos(elev * 32.0))
        wave = 0.52 * puff_a + 0.32 * puff_b + 0.16 * puff_c
        alpha = np.clip((wave - 0.44) * 2.2, 0.0, c_op) * c_env
        sky_r = sky_r * (1.0 - alpha) + c_col[0] * alpha
        sky_g = sky_g * (1.0 - alpha) + c_col[1] * alpha
        sky_b = sky_b * (1.0 - alpha) + c_col[2] * alpha

    arr = np.stack([np.clip(sky_r, 0, 255), np.clip(sky_g, 0, 255), np.clip(sky_b, 0, 255)], axis=-1).astype(np.uint8)
    img = Image.fromarray(arr)
    dr = ImageDraw.Draw(img)
    rng = random.Random(seed)

    if stars_count > 0:
        for _ in range(stars_count):
            sx = rng.randint(0, w - 1)
            sy = rng.randint(8, int(h * 0.80))
            sr = rng.choice((1, 1, 1, 2))
            tint = rng.choice(((255, 255, 255), (255, 240, 200), (205, 232, 255), (248, 208, 255)))
            dr.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=tint)

    if fireworks:
        # Golden-orange festival fireworks + drifting warm sky lantern bokeh across sky dome
        for fx, fy, fr, fcol in (
            (210, 175, 42, (255, 212, 92)),
            (465, 145, 52, (255, 148, 62)),
            (760, 168, 46, (255, 224, 118)),
            (890, 210, 36, (255, 118, 72)),
        ):
            for k in range(16):
                a = 2.0 * math.pi * k / 16.0
                x1 = fx + fr * math.cos(a)
                y1 = fy + fr * math.sin(a)
                dr.line([fx, fy, x1, y1], fill=fcol, width=2)
                dr.ellipse([x1 - 3, y1 - 3, x1 + 3, y1 + 3], fill=(255, 244, 185))
        for _ in range(42):
            lx = rng.randint(15, w - 15)
            ly = rng.randint(145, 410)
            dr.ellipse([lx - 5, ly - 6, lx + 5, ly + 6], fill=(255, 148, 46))
            dr.ellipse([lx - 2, ly - 3, lx + 2, ly + 3], fill=(255, 238, 162))

    img.save(os.path.join(TEX_DIR, filename))


def generate_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    rng = random.Random(202610)

    # --- A. 10 CUSTOM 360-DEGREE SKY DOMES ---
    # 1. Daylight Slate (Crisp Architectural Azure-Silver Daylight)
    _save_sky_gradient(
        "sky_daylight_slate.png",
        [(0.0, (226, 238, 248)), (0.35, (168, 206, 238)), (1.0, (94, 152, 216))],
        sun_or_moon=(0.24, 0.42, 0.045, (72, 72, 62), (255, 255, 248)),
        clouds=((255, 255, 255), 0.78),
        seed=11,
    )
    # 2. Hanoi Sunrise (Warm Golden-Apricot West Lake Dawn)
    _save_sky_gradient(
        "sky_hanoi_sunrise.png",
        [(0.0, (255, 198, 132)), (0.24, (254, 178, 114)), (0.55, (252, 218, 178)), (1.0, (186, 208, 236))],
        sun_or_moon=(0.25, 0.22, 0.062, (125, 76, 24), (255, 252, 235)),
        clouds=((255, 240, 216), 0.72),
        seed=12,
    )
    # 3. Spring Blossom (Soft Blush-Rose Pastel Hanoi Spring)
    _save_sky_gradient(
        "sky_spring_blossom.png",
        [(0.0, (255, 230, 240)), (0.45, (252, 212, 228)), (1.0, (236, 198, 222))],
        sun_or_moon=(0.20, 0.36, 0.052, (95, 62, 78), (255, 250, 252)),
        clouds=((255, 248, 252), 0.76),
        seed=13,
    )
    # 4. Bamboo Mist (Ethereal Pale Jade Morning Fog Sky)
    _save_sky_gradient(
        "sky_bamboo_mist.png",
        [(0.0, (230, 246, 238)), (0.45, (206, 236, 222)), (1.0, (164, 214, 194))],
        sun_or_moon=(0.30, 0.34, 0.055, (70, 82, 74), (252, 255, 252)),
        clouds=((248, 255, 251), 0.80),
        seed=14,
    )
    # 5. Ha Long Breeze (Radiant Coastal Turquoise-Cerulean Sky)
    _save_sky_gradient(
        "sky_halong_breeze.png",
        [(0.0, (194, 236, 254)), (0.40, (112, 204, 248)), (1.0, (44, 146, 220))],
        sun_or_moon=(0.28, 0.44, 0.050, (90, 86, 60), (255, 255, 242)),
        clouds=((255, 255, 255), 0.82),
        seed=15,
    )
    # 6. Obsidian Core (Sleek Midnight Cyber-Obsidian with Emerald-Sapphire Horizon)
    _save_sky_gradient(
        "sky_obsidian_core.png",
        [(0.0, (22, 46, 62)), (0.20, (14, 22, 36)), (0.60, (10, 14, 24)), (1.0, (6, 8, 14))],
        stars_count=260,
        seed=16,
    )
    # 7. Mid-Autumn Night (FIERY GOLDEN-ORANGE-CRIMSON HARVEST MOON SKY — ZERO COLD BLUE!)
    _save_sky_gradient(
        "sky_mid_autumn_night.png",
        [(0.0, (214, 88, 28)), (0.22, (152, 42, 18)), (0.52, (86, 20, 14)), (1.0, (38, 10, 8))],
        sun_or_moon=(0.25, 0.36, 0.085, (145, 88, 18), (255, 244, 188)),
        stars_count=120,
        fireworks=True,
        seed=17,
    )
    # 8. Hoi An Lanterns (BLUE-HOUR INDIGO-TEAL TWILIGHT — 100% DISTINCT FROM MID-AUTUMN!)
    _save_sky_gradient(
        "sky_hoian_lanterns.png",
        [(0.0, (32, 74, 98)), (0.26, (20, 48, 76)), (0.60, (12, 28, 48)), (1.0, (7, 15, 28))],
        stars_count=220,
        seed=18,
    )
    # 9. Aurora Borealis (Arctic Polar Night + Luminous Emerald/Cyan/Violet Aurora Ribbons)
    _save_sky_gradient(
        "sky_aurora_borealis.png",
        [(0.0, (14, 48, 56)), (0.30, (8, 24, 38)), (0.70, (6, 14, 26)), (1.0, (4, 8, 16))],
        stars_count=340,
        aurora=True,
        seed=19,
    )
    # 10. Milky Galaxy (Deep Cosmic Velvet Indigo + Multicolor Galactic Nebula + Dense Stars)
    _save_sky_gradient(
        "sky_milky_galaxy.png",
        [(0.0, (28, 22, 60)), (0.30, (16, 12, 42)), (0.70, (9, 8, 28)), (1.0, (5, 5, 16))],
        stars_count=520,
        milky_way=True,
        seed=20,
    )

    # --- B. 18 SURFACE & LANDMARK TEXTURES (512x512) ---
    sz = 512
    yy, xx = np.mgrid[0:sz, 0:sz]

    # 1. Modern HPC Slate Plaza
    img = Image.new("RGB", (sz, sz), (206, 214, 224))
    dr = ImageDraw.Draw(img)
    for gy in range(0, sz, 64):
        for gx in range(0, sz, 64):
            v = rng.randint(-6, 6)
            dr.rectangle([gx + 2, gy + 2, gx + 61, gy + 61], fill=(208 + v, 216 + v, 226 + v), outline=(172, 182, 196), width=2)
    Image.fromarray(_add_noise(np.array(img), 4.5, 21)).save(os.path.join(TEX_DIR, "slate_plaza.png"))

    # 2. Sunrise Golden West Lake Water
    rip = 0.5 + 0.28 * np.sin(xx * 0.08 + np.sin(yy * 0.05) * 2.0) + 0.22 * np.cos(yy * 0.10 - xx * 0.03)
    arr = np.stack([np.clip(182 + 65 * rip, 0, 255), np.clip(134 + 62 * rip, 0, 255), np.clip(104 + 48 * rip, 0, 255)], axis=-1)
    Image.fromarray(_add_noise(arr, 4.0, 22)).save(os.path.join(TEX_DIR, "sunrise_water.png"))

    # 3. Spring Rosy Courtyard Tiles
    img = Image.new("RGB", (sz, sz), (232, 206, 210))
    dr = ImageDraw.Draw(img)
    for gy in range(0, sz, 64):
        for gx in range(0, sz, 64):
            v = rng.randint(-8, 8)
            dr.rectangle([gx + 2, gy + 2, gx + 61, gy + 61], fill=(234 + v, 204 + v, 212 + v), outline=(186, 152, 162), width=2)
    Image.fromarray(_add_noise(np.array(img), 5.0, 23)).save(os.path.join(TEX_DIR, "spring_terracotta.png"))

    # 4. Rich Hanoi Peach Blossom Canopy
    img = Image.new("RGB", (sz, sz), (222, 118, 156))
    dr = ImageDraw.Draw(img)
    for _ in range(950):
        px, py = rng.randint(0, sz - 1), rng.randint(0, sz - 1)
        pr = rng.randint(6, 18)
        col = rng.choice(((255, 214, 232), (248, 154, 194), (238, 102, 154), (255, 236, 244), (196, 62, 114)))
        dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=col)
    Image.fromarray(_add_noise(np.array(img), 4.0, 24)).save(os.path.join(TEX_DIR, "peach_blossom_canopy.png"))

    # 5. Mossy Zen Slate Stone (Bamboo Mist)
    img = Image.new("RGB", (sz, sz), (168, 188, 176))
    dr = ImageDraw.Draw(img)
    for gy in range(0, sz, 64):
        for gx in range(0, sz, 64):
            v = rng.randint(-8, 8)
            dr.rectangle([gx + 3, gy + 3, gx + 60, gy + 60], fill=(166 + v, 186 + v, 174 + v), outline=(88, 128, 102), width=3)
    Image.fromarray(_add_noise(np.array(img), 6.0, 25)).save(os.path.join(TEX_DIR, "moss_slate_ground.png"))

    # 6. Ha Long Turquoise Bay Water
    rip = 0.5 + 0.25 * np.sin(xx * 0.06 + np.sin(yy * 0.04) * 2.2) + 0.25 * np.cos(yy * 0.08 - xx * 0.04)
    arr = np.stack([np.clip(22 + 52 * rip, 0, 255), np.clip(154 + 62 * rip, 0, 255), np.clip(196 + 48 * rip, 0, 255)], axis=-1)
    Image.fromarray(_add_noise(arr, 4.0, 26)).save(os.path.join(TEX_DIR, "halong_turquoise_sea.png"))

    # 7. Sunlit Teak Wooden Pier Planks
    img = Image.new("RGB", (sz, sz), (176, 128, 82))
    dr = ImageDraw.Draw(img)
    for row in range(16):
        y0 = row * 32
        v = rng.randint(-12, 12)
        dr.rectangle([0, y0 + 2, sz, y0 + 29], fill=(178 + v, 130 + v // 2, 82 + v // 2))
        dr.line([0, y0, sz, y0], fill=(102, 70, 42), width=2)
    Image.fromarray(_add_noise(np.array(img), 6.0, 27)).save(os.path.join(TEX_DIR, "wooden_pier_planks.png"))

    # 8. Obsidian Tech Floor with Subtle Cyan/Emerald Grid
    img = Image.new("RGB", (sz, sz), (18, 22, 30))
    dr = ImageDraw.Draw(img)
    for g in range(0, sz, 64):
        dr.line([g, 0, g, sz], fill=(32, 66, 82), width=2)
        dr.line([0, g, sz, g], fill=(32, 66, 82), width=2)
    for gy in range(0, sz, 128):
        for gx in range(0, sz, 128):
            dr.ellipse([gx - 4, gy - 4, gx + 4, gy + 4], fill=(46, 206, 178))
    Image.fromarray(_add_noise(np.array(img), 3.0, 28)).save(os.path.join(TEX_DIR, "obsidian_tech_floor.png"))

    # 9. Mid-Autumn Warm Lantern-Lit Lacquer Terracotta Plaza
    img = Image.new("RGB", (sz, sz), (108, 44, 24))
    dr = ImageDraw.Draw(img)
    for gy in range(0, sz, 64):
        for gx in range(0, sz, 64):
            v = rng.randint(-8, 10)
            dr.rectangle([gx + 2, gy + 2, gx + 61, gy + 61], fill=(116 + v, 48 + v // 2, 24 + v // 3), outline=(176, 108, 36), width=2)
    Image.fromarray(_add_noise(np.array(img), 5.0, 29)).save(os.path.join(TEX_DIR, "mid_autumn_plaza.png"))

    # 10. Mid-Autumn Golden-Lit Festival River
    rip = 0.5 + 0.30 * np.sin(xx * 0.08 + np.sin(yy * 0.05) * 1.8) + 0.20 * np.cos(yy * 0.09)
    arr = np.stack([np.clip(112 + 110 * rip, 0, 255), np.clip(52 + 78 * rip, 0, 255), np.clip(18 + 26 * rip, 0, 255)], axis=-1)
    Image.fromarray(_add_noise(arr, 4.0, 30)).save(os.path.join(TEX_DIR, "mid_autumn_gold_river.png"))

    # 11. Hoi An Blue-Hour Wet Cobblestones
    img = Image.new("RGB", (sz, sz), (34, 46, 64))
    dr = ImageDraw.Draw(img)
    for row in range(16):
        y0 = row * 32
        off = 24 if row % 2 else 0
        for col in range(-1, 12):
            x0 = col * 48 + off
            v = rng.randint(-8, 10)
            warm = 12 if rng.random() < 0.25 else 0
            dr.rounded_rectangle([x0 + 2, y0 + 2, x0 + 44, y0 + 29], radius=6, fill=(38 + v + warm, 50 + v + warm // 2, 68 + v), outline=(18, 26, 38), width=2)
    Image.fromarray(_add_noise(np.array(img), 4.5, 31)).save(os.path.join(TEX_DIR, "hoian_wet_cobble.png"))

    # 12. Hoi An Vintage Teal Louvered Wooden Shutters
    img = Image.new("RGB", (sz, sz), (34, 114, 118))
    dr = ImageDraw.Draw(img)
    dr.rectangle([10, 10, sz - 11, sz - 11], outline=(22, 74, 78), width=16)
    for sy in range(36, sz - 36, 22):
        dr.rectangle([32, sy, sz - 32, sy + 12], fill=(46, 138, 142))
        dr.line([32, sy + 13, sz - 32, sy + 13], fill=(18, 62, 66), width=3)
    Image.fromarray(_add_noise(np.array(img), 4.0, 32)).save(os.path.join(TEX_DIR, "hoian_teal_shutter.png"))

    # 13. Hoi An Cascading Magenta Bougainvillea Vines
    img = Image.new("RGB", (sz, sz), (30, 74, 44))
    dr = ImageDraw.Draw(img)
    for _ in range(900):
        px, py = rng.randint(0, sz - 1), rng.randint(0, sz - 1)
        pr = rng.randint(6, 16)
        col = rng.choice(((228, 42, 128), (248, 86, 162), (192, 24, 98), (38, 96, 52), (52, 118, 64)))
        dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=col)
    Image.fromarray(_add_noise(np.array(img), 4.0, 33)).save(os.path.join(TEX_DIR, "hoian_bougainvillea.png"))

    # 14. Arctic Powder Snow
    drift = 0.5 + 0.25 * np.sin(xx * 0.03) + 0.25 * np.cos(yy * 0.025 + xx * 0.015)
    arr = np.stack([np.clip(212 + 34 * drift, 0, 255), np.clip(228 + 24 * drift, 0, 255), np.clip(242 + 12 * drift, 0, 255)], axis=-1)
    Image.fromarray(_add_noise(arr, 4.0, 34)).save(os.path.join(TEX_DIR, "arctic_snow.png"))

    # 15. Arctic Aurora-Tinted Frozen Fjord Water
    rip = 0.5 + 0.28 * np.sin(xx * 0.06 + yy * 0.03) + 0.22 * np.cos(yy * 0.07)
    arr = np.stack([np.clip(14 + 28 * rip, 0, 255), np.clip(58 + 72 * rip, 0, 255), np.clip(76 + 56 * rip, 0, 255)], axis=-1)
    Image.fromarray(_add_noise(arr, 3.5, 35)).save(os.path.join(TEX_DIR, "arctic_fjord_ice.png"))

    # 16. Galaxy Basalt Observatory Plaza with Golden Star-Chart Rings
    img = Image.new("RGB", (sz, sz), (24, 22, 42))
    dr = ImageDraw.Draw(img)
    c = sz // 2
    for r in (64, 128, 192, 240):
        dr.ellipse([c - r, c - r, c + r, c + r], outline=(186, 152, 92), width=3)
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        dr.line([c, c, c + 250 * math.cos(a), c + 250 * math.sin(a)], fill=(122, 108, 168), width=2)
    Image.fromarray(_add_noise(np.array(img), 3.5, 36)).save(os.path.join(TEX_DIR, "galaxy_star_plaza.png"))

    # 17. Galaxy Star-Mirror Alpine Lake
    rip = 0.5 + 0.25 * np.sin(xx * 0.05) + 0.25 * np.cos(yy * 0.06)
    arr = np.stack([np.clip(18 + 32 * rip, 0, 255), np.clip(16 + 28 * rip, 0, 255), np.clip(48 + 54 * rip, 0, 255)], axis=-1)
    img_lk = Image.fromarray(_add_noise(arr, 3.0, 37))
    dr = ImageDraw.Draw(img_lk)
    for _ in range(120):
        sx, sy = rng.randint(0, sz - 1), rng.randint(0, sz - 1)
        dr.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(235, 224, 255))
    img_lk.save(os.path.join(TEX_DIR, "galaxy_mirror_water.png"))

    # 18. Banded Ringed Saturn Planet Surface
    band = 0.5 + 0.25 * np.sin(yy * 0.09) + 0.15 * np.cos(yy * 0.22) + 0.10 * np.sin(yy * 0.04)
    arr = np.stack([np.clip(196 + 52 * band, 0, 255), np.clip(162 + 54 * band, 0, 255), np.clip(104 + 44 * band, 0, 255)], axis=-1)
    Image.fromarray(_add_noise(arr, 3.0, 38)).save(os.path.join(TEX_DIR, "saturn_bands.png"))


# ==============================================================================
# 3. BUILD ALL 10 SKY DOME MESHES + ALL SCULPTED 3D SCENE ASSETS
# ==============================================================================
def build_sky_dome_mesh(scene_id: str, tex_file: str, is_dark: bool):
    b = SceneObjBuilder(f"sky_dome_{scene_id}")
    ke = (0.72, 0.72, 0.72) if is_dark else (0.18, 0.18, 0.18)
    b.define_material("sky", kd=(0.45, 0.45, 0.45), ka=(1.0, 1.0, 1.0), ks=(0.0, 0.0, 0.0), ke=ke, tex=tex_file)
    radius = 86.0
    stacks = 14
    slices = 40
    up_ni = b._add_n((0.0, 0.0, 1.0))
    for i in range(stacks):
        phi0 = -0.06 + (math.pi * 0.5 + 0.06) * (i / float(stacks))
        phi1 = -0.06 + (math.pi * 0.5 + 0.06) * ((i + 1) / float(stacks))
        v0 = max(0.01, min(0.99, i / float(stacks)))
        v1 = max(0.01, min(0.99, (i + 1) / float(stacks)))
        for j in range(slices):
            th0 = 2.0 * math.pi * j / slices
            th1 = 2.0 * math.pi * (j + 1) / slices
            u0, u1 = j / float(slices), (j + 1) / float(slices)
            p00 = (radius * math.cos(phi0) * math.cos(th0), radius * math.cos(phi0) * math.sin(th0), radius * math.sin(phi0))
            p10 = (radius * math.cos(phi0) * math.cos(th1), radius * math.cos(phi0) * math.sin(th1), radius * math.sin(phi0))
            p11 = (radius * math.cos(phi1) * math.cos(th1), radius * math.cos(phi1) * math.sin(th1), radius * math.sin(phi1))
            p01 = (radius * math.cos(phi1) * math.cos(th0), radius * math.cos(phi1) * math.sin(th0), radius * math.sin(phi1))
            vi0, vi1, vi2, vi3 = b._add_v(p00), b._add_v(p01), b._add_v(p11), b._add_v(p10)
            t0, t1, t2, t3 = b._add_uv((u0, v0)), b._add_uv((u0, v1)), b._add_uv((u1, v1)), b._add_uv((u1, v0))
            b.groups.setdefault("sky", []).append(((vi0, t0, up_ni), (vi1, t1, up_ni), (vi2, t2, up_ni)))
            b.groups["sky"].append(((vi0, t0, up_ni), (vi2, t2, up_ni), (vi3, t3, up_ni)))
    b.write()


def _add_outer_ring_floor(b: SceneObjBuilder, mat: str, r_in: float, r_out: float, z: float, uv_sc: float = 0.14, segs: int = 40):
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (r_in * math.cos(a0), r_in * math.sin(a0), z)
        p1 = (r_out * math.cos(a0), r_out * math.sin(a0), z)
        p2 = (r_out * math.cos(a1), r_out * math.sin(a1), z)
        p3 = (r_in * math.cos(a1), r_in * math.sin(a1), z)
        b.add_quad(mat, p0, p1, p2, p3, (p0[0] * uv_sc, p0[1] * uv_sc), (p1[0] * uv_sc, p1[1] * uv_sc), (p2[0] * uv_sc, p2[1] * uv_sc), (p3[0] * uv_sc, p3[1] * uv_sc))


def build_all_scene_meshes():
    # --- 10 Sky Domes ---
    sky_defs = [
        ("daylight-slate", "sky_daylight_slate.png", False),
        ("hanoi-sunrise", "sky_hanoi_sunrise.png", False),
        ("spring-blossom", "sky_spring_blossom.png", False),
        ("bamboo-mist", "sky_bamboo_mist.png", False),
        ("halong-breeze", "sky_halong_breeze.png", False),
        ("obsidian-core", "sky_obsidian_core.png", True),
        ("mid-autumn-night", "sky_mid_autumn_night.png", True),
        ("hoian-lanterns", "sky_hoian_lanterns.png", True),
        ("aurora-borealis", "sky_aurora_borealis.png", True),
        ("milky-galaxy", "sky_milky_galaxy.png", True),
    ]
    for sid, tf, is_d in sky_defs:
        build_sky_dome_mesh(sid, tf, is_d)

    # ==========================================================================
    # SCENE 1 ASSETS: DAYLIGHT SLATE (MODERN HPC ATRIUM & SKYLINE)
    # ==========================================================================
    b = SceneObjBuilder("daylight_plaza_ground")
    b.define_material("slate", kd=(1.0, 1.0, 1.0), tex="slate_plaza.png")
    b.define_material("hpc_navy", kd=(0.12, 0.28, 0.52), ks=(0.25, 0.28, 0.34))
    b.define_material("accent_gold", kd=(0.90, 0.72, 0.22), ke=(0.12, 0.08, 0.01))
    b.define_material("wall_light", kd=(0.86, 0.89, 0.93))
    b.define_material("lawn", kd=(0.36, 0.58, 0.34))
    b.add_quad("slate", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (10, 0), (10, 10), (0, 10))
    b.add_quad("hpc_navy", (-8.2, -1.05, 0.008), (8.2, -1.05, 0.008), (8.2, 1.05, 0.008), (-8.2, 1.05, 0.008))
    b.add_quad("hpc_navy", (-1.05, -8.2, 0.007), (1.05, -8.2, 0.007), (1.05, 8.2, 0.007), (-1.05, 8.2, 0.007))
    b.add_cylinder("accent_gold", 0, 0, 0.006, 0.014, 0.88, 0.86, segs=28)
    b.add_cylinder("hpc_navy", 0, 0, 0.010, 0.016, 0.68, 0.68, segs=24)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("wall_light", sx, sy, 0.50, wx, wy, 1.0)
        b.add_box("hpc_navy", sx, sy, 1.04, wx + 0.08, wy + 0.08, 0.10)
    _add_outer_ring_floor(b, "lawn", 8.8, 86.0, -0.04, 0.08, 36)
    b.write()

    b = SceneObjBuilder("modern_hpc_pavilion")
    b.define_material("concrete", kd=(0.90, 0.92, 0.95))
    b.define_material("glass", kd=(0.32, 0.62, 0.86), ks=(0.75, 0.82, 0.90), ke=(0.06, 0.14, 0.22))
    b.define_material("navy", kd=(0.08, 0.24, 0.48))
    b.add_box("concrete", 0, 0, 0.12, 3.0, 2.4, 0.24)
    b.add_box("glass", 0, 0, 1.45, 2.5, 1.9, 2.4)
    for sx in (-1.30, 1.30):
        for sy in (-1.02, 1.02):
            b.add_box("concrete", sx, sy, 1.45, 0.24, 0.24, 2.5)
    b.add_box("concrete", 0, 0, 2.82, 3.2, 2.6, 0.28)
    b.add_box("navy", 0, 0, 3.02, 3.26, 2.66, 0.14)
    b.write()

    b = SceneObjBuilder("modern_city_horizon")
    b.define_material("tower_a", kd=(0.74, 0.80, 0.88))
    b.define_material("tower_b", kd=(0.62, 0.72, 0.84))
    b.define_material("glass_b", kd=(0.48, 0.68, 0.86))
    rng_c = random.Random(101)
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        dist = rng_c.uniform(32.0, 56.0)
        w_b = rng_c.uniform(4.5, 9.0)
        h_b = rng_c.uniform(8.0, 22.0)
        mat = ("tower_a", "tower_b", "glass_b")[i % 3]
        b.add_box(mat, dist * math.cos(ang), dist * math.sin(ang), h_b * 0.5 - 0.1, w_b, w_b * 0.8, h_b)
    b.write()

    # ==========================================================================
    # SCENE 2 ASSETS: HANOI SUNRISE (WEST LAKE + CAU NHAT TAN)
    # ==========================================================================
    b = SceneObjBuilder("sunrise_terrace_ground")
    b.define_material("stone", kd=(0.94, 0.84, 0.72), tex="spring_terracotta.png")
    b.define_material("water", kd=(1.0, 1.0, 1.0), ks=(0.55, 0.48, 0.35), ke=(0.12, 0.08, 0.03), tex="sunrise_water.png")
    b.define_material("curb", kd=(0.82, 0.68, 0.54))
    b.define_material("gold", kd=(0.98, 0.78, 0.28), ke=(0.24, 0.14, 0.02))
    b.add_quad("stone", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (9, 0), (9, 9), (0, 9))
    b.add_cylinder("gold", 0, 0, 0.006, 0.015, 0.90, 0.86, segs=28)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.30), (0, -8.85, 17.8, 0.30), (8.85, 0, 0.30, 17.8), (-8.85, 0, 0.30, 17.8)):
        b.add_box("curb", sx, sy, 0.36, wx, wy, 0.72)
    _add_outer_ring_floor(b, "water", 8.8, 86.0, -0.05, 0.10, 42)
    b.write()

    # Sculpted 5-Tower Cable-Stayed Cau Nhat Tan Bridge across West Lake horizon!
    b = SceneObjBuilder("nhat_tan_bridge")
    b.define_material("pylon_white", kd=(0.98, 0.94, 0.88), ke=(0.14, 0.10, 0.06))
    b.define_material("deck", kd=(0.72, 0.66, 0.60))
    b.define_material("cable_gold", kd=(1.0, 0.86, 0.48), ke=(0.26, 0.18, 0.06))
    b.add_box("deck", 0, 0, 2.8, 56.0, 2.2, 0.55)
    for px in (-20.0, -10.0, 0.0, 10.0, 20.0):
        # Iconic A-shaped diamond tower legs
        b.add_cylinder("pylon_white", px, -0.9, 0.0, 11.8, 0.42, 0.22, segs=8)
        b.add_cylinder("pylon_white", px, 0.9, 0.0, 11.8, 0.42, 0.22, segs=8)
        b.add_box("pylon_white", px, 0, 11.8, 0.65, 2.2, 0.65)
        b.add_sphere("cable_gold", px, 0, 12.6, 0.35, 0.35, 0.45, stacks=5, slices=8)
        # Diagonal fan of golden cables
        for sgn in (-1, 1):
            for k in range(1, 5):
                dx = sgn * k * 1.15
                b.add_quad_double(
                    "cable_gold",
                    (px, -0.04, 11.4 - k * 0.45),
                    (px + dx, -0.04, 3.0),
                    (px + dx + 0.08, 0.04, 3.0),
                    (px + 0.08, 0.04, 11.4 - k * 0.45),
                )
    b.write()

    # ==========================================================================
    # SCENE 3 ASSETS: SPRING BLOSSOM (PEACH TREES + TET GATE + KUMQUAT)
    # ==========================================================================
    b = SceneObjBuilder("spring_plaza_ground")
    b.define_material("tile", kd=(1.0, 1.0, 1.0), tex="spring_terracotta.png")
    b.define_material("crimson", kd=(0.76, 0.12, 0.20))
    b.define_material("gold", kd=(0.98, 0.78, 0.20), ke=(0.18, 0.12, 0.02))
    b.define_material("lawn", kd=(0.46, 0.66, 0.42))
    b.add_quad("tile", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (9, 0), (9, 9), (0, 9))
    b.add_quad("crimson", (-8.0, -0.95, 0.008), (8.0, -0.95, 0.008), (8.0, 0.95, 0.008), (-8.0, 0.95, 0.008))
    b.add_quad("crimson", (-0.95, -8.0, 0.007), (0.95, -8.0, 0.007), (0.95, 8.0, 0.007), (-0.95, 8.0, 0.007))
    b.add_cylinder("gold", 0, 0, 0.008, 0.016, 0.92, 0.88, segs=28)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("crimson", sx, sy, 0.46, wx, wy, 0.92)
        b.add_box("gold", sx, sy, 0.96, wx + 0.10, wy + 0.10, 0.10)
    _add_outer_ring_floor(b, "lawn", 8.8, 86.0, -0.04, 0.10, 36)
    b.write()

    b = SceneObjBuilder("peach_blossom_tree")
    b.define_material("bark", kd=(0.34, 0.20, 0.16))
    b.define_material("blossom", kd=(1.0, 1.0, 1.0), ke=(0.14, 0.05, 0.08), tex="peach_blossom_canopy.png")
    b.define_material("tet_red", kd=(0.92, 0.14, 0.22), ke=(0.35, 0.04, 0.06))
    b.define_material("gold", kd=(1.0, 0.82, 0.20), ke=(0.25, 0.18, 0.02))
    b.add_cylinder("bark", 0, 0, 0.0, 0.85, 0.32, 0.22, segs=10)
    b.add_cylinder("bark", 0.08, 0.04, 0.85, 1.95, 0.22, 0.15, segs=10)
    for dx, dy, dz, rx, ry, rz in (
        (0.0, 0.0, 2.75, 1.05, 1.05, 0.65),
        (0.85, 0.45, 2.50, 0.78, 0.74, 0.52),
        (-0.82, 0.38, 2.45, 0.74, 0.72, 0.50),
        (0.35, -0.78, 2.38, 0.72, 0.70, 0.48),
        (-0.42, -0.68, 2.55, 0.68, 0.68, 0.46),
        (0.0, 0.62, 3.05, 0.72, 0.68, 0.44),
    ):
        b.add_sphere("blossom", dx, dy, dz, rx, ry, rz, stacks=6, slices=10)
    # Hanging Tet lucky red-gold pendants
    for lx, ly in ((0.95, 0.45), (-0.88, 0.35), (0.38, -0.82)):
        b.add_box("tet_red", lx, ly, 1.88, 0.12, 0.12, 0.22)
        b.add_cylinder("gold", lx, ly, 1.62, 1.77, 0.03, 0.05, segs=6)
    b.write()

    b = SceneObjBuilder("tet_blossom_gate")
    b.define_material("vermilion", kd=(0.82, 0.12, 0.16), ke=(0.12, 0.02, 0.02))
    b.define_material("gold", kd=(0.98, 0.80, 0.20), ke=(0.30, 0.22, 0.03))
    b.define_material("roof", kd=(0.76, 0.16, 0.14))
    b.define_material("trim", kd=(0.45, 0.10, 0.08))
    for sx in (-1.65, 1.65):
        b.add_box("gold", sx, 0, 0.18, 0.52, 0.52, 0.36)
        b.add_cylinder("vermilion", sx, 0, 0.36, 3.10, 0.17, 0.15, segs=12)
    b.add_box("vermilion", 0, 0, 2.95, 3.70, 0.34, 0.42)
    b.add_box("gold", 0, 0, 2.95, 2.40, 0.38, 0.28)
    b.add_curved_roof("roof", "trim", 0, 0, 3.16, hx=2.35, hy=0.88, height=0.92, corner_lift=0.30, ridge_hx=1.35, ridge_hy=0.10, steps=6)
    for lx in (-1.1, 0.0, 1.1):
        b.add_sphere("vermilion", lx, 0, 2.45, 0.18, 0.18, 0.24, stacks=5, slices=8)
        b.add_cylinder("gold", lx, 0, 2.08, 2.24, 0.03, 0.05, segs=6)
    b.write()

    b = SceneObjBuilder("kumquat_display")
    b.define_material("pot", kd=(0.82, 0.18, 0.16))
    b.define_material("gold_rim", kd=(0.98, 0.80, 0.22))
    b.define_material("leaf", kd=(0.16, 0.52, 0.22))
    b.define_material("fruit", kd=(1.0, 0.66, 0.06), ke=(0.35, 0.20, 0.01))
    b.add_cylinder("pot", 0, 0, 0.0, 0.52, 0.36, 0.48, segs=14)
    b.add_cylinder("gold_rim", 0, 0, 0.48, 0.56, 0.50, 0.50, segs=14)
    b.add_sphere("leaf", 0, 0, 1.15, 0.62, 0.62, 0.72, stacks=6, slices=10)
    for k in range(14):
        a = 2.0 * math.pi * k / 14.0
        el = -0.35 + (k % 3) * 0.35
        b.add_sphere("fruit", 0.56 * math.cos(a), 0.56 * math.sin(a), 1.15 + el, 0.09, 0.09, 0.09, stacks=4, slices=6)
    b.write()

    # ==========================================================================
    # SCENE 4 ASSETS: BAMBOO MIST (YEN TU BAMBOO GROVE + ZEN PAVILION + BRIDGE)
    # ==========================================================================
    b = SceneObjBuilder("bamboo_sanctuary_ground")
    b.define_material("moss_stone", kd=(1.0, 1.0, 1.0), tex="moss_slate_ground.png")
    b.define_material("jade_pond", kd=(0.24, 0.62, 0.54), ks=(0.45, 0.50, 0.50))
    b.define_material("curb", kd=(0.56, 0.66, 0.60))
    b.add_quad("moss_stone", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (9, 0), (9, 9), (0, 9))
    b.add_cylinder("curb", 0, 0, 0.005, 0.014, 0.90, 0.88, segs=24)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("curb", sx, sy, 0.38, wx, wy, 0.76)
    _add_outer_ring_floor(b, "jade_pond", 8.8, 22.0, -0.04, 0.14, 36)
    _add_outer_ring_floor(b, "moss_stone", 22.0, 86.0, -0.02, 0.08, 36)
    b.write()

    b = SceneObjBuilder("zen_pavilion")
    b.define_material("stone", kd=(0.66, 0.72, 0.68))
    b.define_material("timber", kd=(0.30, 0.24, 0.18))
    b.define_material("roof_jade", kd=(0.14, 0.42, 0.34))
    b.define_material("trim", kd=(0.10, 0.28, 0.22))
    b.define_material("lamp_glow", kd=(1.0, 0.90, 0.54), ke=(0.68, 0.56, 0.24))
    b.add_cylinder("stone", 0, 0, 0.0, 0.28, 2.15, 2.0, segs=6)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        b.add_cylinder("timber", 1.55 * math.cos(a), 1.55 * math.sin(a), 0.28, 2.45, 0.10, 0.09, segs=10)
    b.add_sphere("lamp_glow", 0, 0, 2.10, 0.22, 0.22, 0.26, stacks=5, slices=8)
    b.add_curved_roof("roof_jade", "trim", 0, 0, 2.42, hx=2.35, hy=2.35, height=0.95, corner_lift=0.34, ridge_hx=0.85, ridge_hy=0.85, steps=6)
    b.add_curved_roof("roof_jade", "trim", 0, 0, 3.35, hx=1.45, hy=1.45, height=0.82, corner_lift=0.28, ridge_hx=0.14, ridge_hy=0.14, steps=6)
    b.write()

    b = SceneObjBuilder("zen_stone_bridge")
    b.define_material("stone", kd=(0.62, 0.70, 0.66), tex="moss_slate_ground.png")
    b.define_material("water", kd=(0.20, 0.58, 0.50), ks=(0.45, 0.55, 0.55))
    b.add_quad("water", (-2.1, -1.7, 0.06), (2.1, -1.7, 0.06), (2.1, 1.7, 0.06), (-2.1, 1.7, 0.06))
    segs = 12
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        x0, x1 = -1.9 + 3.8 * t0, -1.9 + 3.8 * t1
        z0 = 0.14 + 0.72 * (4.0 * t0 * (1.0 - t0))
        z1 = 0.14 + 0.72 * (4.0 * t1 * (1.0 - t1))
        b.add_quad("stone", (x0, -0.58, z0), (x1, -0.58, z1), (x1, 0.58, z1), (x0, 0.58, z0))
        for ry in (-0.55, 0.55):
            b.add_quad_double("stone", (x0, ry, z0), (x1, ry, z1), (x1, ry, z1 + 0.36), (x0, ry, z0 + 0.36))
    b.write()

    b = SceneObjBuilder("tall_bamboo_grove")
    b.define_material("culm", kd=(0.24, 0.64, 0.36))
    b.define_material("node", kd=(0.14, 0.42, 0.24))
    b.define_material("leaf", kd=(0.18, 0.58, 0.34))
    rng_b = random.Random(404)
    for _ in range(14):
        bx = rng_b.uniform(-1.1, 1.1)
        by = rng_b.uniform(-1.1, 1.1)
        h = rng_b.uniform(3.4, 5.6)
        r = rng_b.uniform(0.055, 0.085)
        b.add_cylinder("culm", bx, by, 0.0, h, r, r * 0.72, segs=8)
        for zn in np.linspace(0.7, h - 0.6, 5):
            b.add_cylinder("node", bx, by, float(zn) - 0.02, float(zn) + 0.02, r * 1.16, r * 1.16, segs=8)
        b.add_sphere("leaf", bx, by, h - 0.25, 0.45, 0.45, 0.32, stacks=4, slices=7)
    b.write()

    # ==========================================================================
    # SCENE 5 ASSETS: HA LONG BREEZE (PIER + TURQUOISE BAY + HON TRONG MAI + JUNKS)
    # ==========================================================================
    b = SceneObjBuilder("halong_pier_world")
    b.define_material("pier", kd=(1.0, 1.0, 1.0), tex="wooden_pier_planks.png")
    b.define_material("sea", kd=(1.0, 1.0, 1.0), ks=(0.60, 0.68, 0.72), tex="halong_turquoise_sea.png")
    b.define_material("post", kd=(0.48, 0.32, 0.18))
    b.define_material("rope", kd=(0.86, 0.78, 0.60))
    b.add_quad("pier", (-9.0, -9.0, 0.005), (9.0, -9.0, 0.005), (9.0, 9.0, 0.005), (-9.0, 9.0, 0.005), (0, 0), (8, 0), (8, 8), (0, 8))
    # Harbor railing bollards around pier edge
    for p in np.linspace(-8.6, 8.6, 11):
        for sx, sy in ((float(p), 8.75), (float(p), -8.75), (8.75, float(p)), (-8.75, float(p))):
            b.add_cylinder("post", sx, sy, 0.0, 0.88, 0.11, 0.10, segs=8)
    for sx, sy, wx, wy in ((0, 8.75, 17.4, 0.10), (0, -8.75, 17.4, 0.10), (8.75, 0, 0.10, 17.4), (-8.75, 0, 0.10, 17.4)):
        b.add_box("rope", sx, sy, 0.72, wx, wy, 0.08)
    _add_outer_ring_floor(b, "sea", 8.8, 86.0, -0.18, 0.12, 44)
    b.write()

    b = SceneObjBuilder("hon_trong_mai")
    b.define_material("limestone", kd=(0.42, 0.52, 0.56))
    b.define_material("moss", kd=(0.20, 0.48, 0.32))
    # Twin leaning Fighting Cocks limestone monoliths!
    for ox, lean, h_r in ((-2.4, 0.55, 8.2), (2.4, -0.55, 7.6)):
        b.add_cylinder("limestone", ox, 0.0, -0.3, 2.2, 1.35, 0.92, segs=10)
        b.add_cylinder("limestone", ox + lean * 0.4, 0.0, 2.2, 5.4, 1.05, 2.15, segs=10)
        b.add_sphere("limestone", ox + lean, 0.0, h_r - 1.5, 2.25, 1.65, 2.10, stacks=6, slices=10)
        b.add_sphere("moss", ox + lean, 0.0, h_r + 0.15, 1.85, 1.35, 0.95, stacks=5, slices=9)
    b.write()

    b = SceneObjBuilder("halong_junk_boat")
    b.define_material("hull", kd=(0.34, 0.18, 0.10))
    b.define_material("sail", kd=(0.98, 0.88, 0.68), ke=(0.14, 0.10, 0.05))
    b.define_material("rib", kd=(0.56, 0.24, 0.12))
    b.add_box("hull", 0, 0, 0.45, 5.4, 1.85, 0.90)
    b.add_box("hull", 0, 0, 1.10, 2.2, 1.45, 0.65)
    b.add_cylinder("rib", 0.3, 0, 0.85, 6.2, 0.09, 0.06, segs=8)
    # Traditional Vietnamese ribbed bat-wing junk sail
    b.add_quad_double("sail", (0.35, 0.0, 1.5), (3.4, 0.0, 1.8), (2.9, 0.0, 5.7), (0.35, 0.0, 6.0))
    b.add_quad_double("sail", (0.25, 0.0, 1.6), (-2.1, 0.0, 1.9), (-1.8, 0.0, 4.6), (0.25, 0.0, 4.9))
    for rz in (2.4, 3.4, 4.4, 5.3):
        b.add_box("rib", 1.7, 0.0, rz, 2.9, 0.08, 0.07)
    b.write()

    b = SceneObjBuilder("halong_lighthouse")
    b.define_material("white", kd=(0.96, 0.97, 0.99))
    b.define_material("ocean_blue", kd=(0.08, 0.42, 0.72))
    b.define_material("beacon", kd=(1.0, 0.92, 0.45), ke=(0.95, 0.82, 0.28))
    b.add_cylinder("white", 0, 0, 0.0, 0.45, 1.18, 1.05, segs=14)
    b.add_cylinder("white", 0, 0, 0.45, 1.75, 0.88, 0.78, segs=14)
    b.add_cylinder("ocean_blue", 0, 0, 1.75, 2.65, 0.78, 0.70, segs=14)
    b.add_cylinder("white", 0, 0, 2.65, 3.65, 0.70, 0.62, segs=14)
    b.add_cylinder("beacon", 0, 0, 3.65, 4.35, 0.56, 0.56, segs=12)
    b.add_cylinder("ocean_blue", 0, 0, 4.35, 5.15, 0.72, 0.02, segs=12)
    b.write()

    # ==========================================================================
    # SCENE 6 ASSETS: OBSIDIAN CORE (CYBER ARENA + ORBITAL RING + PYLONS)
    # ==========================================================================
    b = SceneObjBuilder("obsidian_arena_ground")
    b.define_material("floor", kd=(1.0, 1.0, 1.0), tex="obsidian_tech_floor.png")
    b.define_material("neon_cyan", kd=(0.14, 0.88, 1.0), ke=(0.18, 0.72, 0.92))
    b.define_material("neon_emerald", kd=(0.16, 0.92, 0.64), ke=(0.14, 0.75, 0.48))
    b.define_material("wall_dark", kd=(0.10, 0.13, 0.18))
    b.add_quad("floor", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (8, 0), (8, 8), (0, 8))
    for off in (-1.08, 1.08):
        b.add_box("neon_cyan", 0, off, 0.010, 16.4, 0.06, 0.008)
        b.add_box("neon_emerald", off, 0, 0.010, 0.06, 16.4, 0.008)
    b.add_torus("neon_cyan", 0, 0, 0.02, 0.92, 0.03, segs_u=32, segs_v=6)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("wall_dark", sx, sy, 0.50, wx, wy, 1.0)
        b.add_box("neon_cyan", sx, sy, 1.02, wx + 0.04, wy + 0.04, 0.05)
    _add_outer_ring_floor(b, "floor", 8.8, 86.0, -0.04, 0.09, 36)
    b.write()

    b = SceneObjBuilder("orbital_core_monument")
    b.define_material("obsidian", kd=(0.12, 0.16, 0.22), ks=(0.6, 0.65, 0.7))
    b.define_material("cyan_glow", kd=(0.18, 0.88, 1.0), ke=(0.24, 0.86, 1.0))
    b.define_material("emerald_glow", kd=(0.20, 0.96, 0.68), ke=(0.18, 0.85, 0.56))
    b.add_cylinder("obsidian", 0, 0, 0.0, 0.42, 1.75, 1.45, segs=16)
    b.add_cylinder("obsidian", 0, 0, 0.42, 1.25, 0.45, 0.34, segs=12)
    b.add_sphere("cyan_glow", 0, 0, 2.55, 0.52, 0.52, 0.52, stacks=7, slices=12)
    b.add_torus("cyan_glow", 0, 0, 2.55, 1.25, 0.06, tilt_x=1.25, tilt_y=0.25, segs_u=28, segs_v=8)
    b.add_torus("emerald_glow", 0, 0, 2.55, 1.55, 0.05, tilt_x=0.65, tilt_y=-0.90, segs_u=28, segs_v=8)
    b.write()

    b = SceneObjBuilder("tech_pylon")
    b.define_material("dark", kd=(0.14, 0.18, 0.24))
    b.define_material("glow", kd=(0.16, 0.88, 0.92), ke=(0.20, 0.82, 0.88))
    b.add_box("dark", 0, 0, 1.55, 0.72, 0.72, 3.10)
    b.add_box("glow", 0, -0.37, 1.65, 0.14, 0.04, 2.40)
    b.add_box("glow", 0, 0.37, 1.65, 0.14, 0.04, 2.40)
    b.add_box("glow", 0.37, 0, 1.65, 0.04, 0.14, 2.40)
    b.add_box("glow", -0.37, 0, 1.65, 0.04, 0.14, 2.40)
    b.add_box("glow", 0, 0, 3.16, 0.78, 0.78, 0.08)
    b.write()

    # ==========================================================================
    # SCENE 7 ASSETS: MID-AUTUMN NIGHT (FIERY GOLDEN-ORANGE-CRIMSON FESTIVAL!)
    # ==========================================================================
    b = SceneObjBuilder("mid_autumn_ground")
    b.define_material("plaza", kd=(1.0, 1.0, 1.0), tex="mid_autumn_plaza.png")
    b.define_material("gold_river", kd=(1.0, 1.0, 1.0), ks=(0.55, 0.42, 0.20), ke=(0.24, 0.11, 0.02), tex="mid_autumn_gold_river.png")
    b.define_material("lacquer_red", kd=(0.68, 0.12, 0.08), ke=(0.18, 0.03, 0.01))
    b.define_material("gold_glow", kd=(1.0, 0.78, 0.22), ke=(0.45, 0.28, 0.04))
    b.add_quad("plaza", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (9, 0), (9, 9), (0, 9))
    b.add_cylinder("gold_glow", 0, 0, 0.006, 0.014, 0.94, 0.90, segs=28)
    b.add_cylinder("lacquer_red", 0, 0, 0.010, 0.016, 0.74, 0.74, segs=24)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("lacquer_red", sx, sy, 0.42, wx, wy, 0.84)
        b.add_box("gold_glow", sx, sy, 0.88, wx + 0.08, wy + 0.08, 0.08)
    _add_outer_ring_floor(b, "gold_river", 8.8, 86.0, -0.06, 0.12, 44)
    b.write()

    # Giant Star Lantern (Den Ong Sao) + Carp Lantern + Crimson Silk Festival Archway!
    b = SceneObjBuilder("mid_autumn_festival_arch")
    b.define_material("lacquer", kd=(0.76, 0.10, 0.08), ke=(0.18, 0.02, 0.01))
    b.define_material("gold", kd=(1.0, 0.82, 0.20), ke=(0.55, 0.36, 0.05))
    b.define_material("lan_red", kd=(1.0, 0.22, 0.12), ke=(0.95, 0.24, 0.08))
    b.define_material("lan_amber", kd=(1.0, 0.64, 0.12), ke=(0.96, 0.56, 0.08))
    b.define_material("roof_dark", kd=(0.48, 0.10, 0.08))
    for sx in (-1.85, 1.85):
        b.add_cylinder("lacquer", sx, 0, 0.0, 3.35, 0.18, 0.16, segs=12)
        b.add_sphere("lan_red", sx, -0.35, 2.35, 0.26, 0.26, 0.34, stacks=6, slices=10)
        b.add_cylinder("gold", sx, -0.35, 1.82, 2.02, 0.04, 0.06, segs=6)
    b.add_box("lacquer", 0, 0, 3.18, 4.10, 0.36, 0.38)
    b.add_curved_roof("lacquer", "roof_dark", 0, 0, 3.38, hx=2.55, hy=0.92, height=0.95, corner_lift=0.34, ridge_hx=1.50, ridge_hy=0.10, steps=6)
    # Iconic 5-Pointed Glowing Star Lantern (Den Ong Sao) hanging center!
    cx_s, cy_s, cz_s = 0.0, -0.15, 2.52
    for k in range(5):
        a0 = math.pi * 0.5 + 2.0 * math.pi * k / 5.0
        a_l = a0 - math.pi / 5.0
        a_r = a0 + math.pi / 5.0
        tip = (cx_s + 0.58 * math.cos(a0), cy_s, cz_s + 0.58 * math.sin(a0))
        inl = (cx_s + 0.24 * math.cos(a_l), cy_s, cz_s + 0.24 * math.sin(a_l))
        inr = (cx_s + 0.24 * math.cos(a_r), cy_s, cz_s + 0.24 * math.sin(a_r))
        b.add_tri("lan_red", (cx_s, cy_s - 0.14, cz_s), inl, tip)
        b.add_tri("lan_red", (cx_s, cy_s - 0.14, cz_s), tip, inr)
        b.add_tri("lan_red", (cx_s, cy_s + 0.14, cz_s), tip, inl)
        b.add_tri("lan_red", (cx_s, cy_s + 0.14, cz_s), inr, tip)
    b.add_torus("gold", cx_s, cy_s, cz_s, 0.60, 0.035, tilt_x=math.pi * 0.5, segs_u=24, segs_v=6)
    # Sculpted Glowing Golden Carp Lanterns flanking the Star!
    for sx in (-1.05, 1.05):
        b.add_sphere("lan_amber", sx, -0.18, 2.68, 0.34, 0.16, 0.20, stacks=5, slices=9)
        b.add_tri("lan_red", (sx + 0.30, -0.18, 2.68), (sx + 0.52, -0.18, 2.86), (sx + 0.52, -0.18, 2.50))
        b.add_tri("lan_red", (sx + 0.30, -0.18, 2.68), (sx + 0.52, -0.18, 2.50), (sx + 0.52, -0.18, 2.86))
    b.write()

    # Arched Red-Lantern Moon Bridge + Lion Dance Drum Stage + Glowing River Lotus Lanterns + Dragon Boat + Sky Lanterns!
    b = SceneObjBuilder("mid_autumn_moon_bridge")
    b.define_material("red_wood", kd=(0.82, 0.14, 0.10), ke=(0.18, 0.03, 0.01))
    b.define_material("lan_glow", kd=(1.0, 0.62, 0.14), ke=(0.98, 0.58, 0.10))
    b.define_material("gold_water", kd=(1.0, 1.0, 1.0), ke=(0.24, 0.12, 0.02), tex="mid_autumn_gold_river.png")
    b.add_quad("gold_water", (-2.3, -1.9, 0.08), (2.3, -1.9, 0.08), (2.3, 1.9, 0.08), (-2.3, 1.9, 0.08))
    segs = 12
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        x0, x1 = -2.1 + 4.2 * t0, -2.1 + 4.2 * t1
        z0 = 0.16 + 0.82 * (4.0 * t0 * (1.0 - t0))
        z1 = 0.16 + 0.82 * (4.0 * t1 * (1.0 - t1))
        b.add_quad("red_wood", (x0, -0.52, z0), (x1, -0.52, z1), (x1, 0.52, z1), (x0, 0.52, z0))
        for ry in (-0.50, 0.50):
            b.add_quad_double("red_wood", (x0, ry, z0), (x1, ry, z1), (x1, ry, z1 + 0.42), (x0, ry, z0 + 0.42))
            if i in (2, 6, 10):
                b.add_cylinder("red_wood", x0, ry, z0, z0 + 1.05, 0.04, 0.035, segs=6)
                b.add_sphere("lan_glow", x0, ry, z0 + 1.18, 0.14, 0.14, 0.18, stacks=5, slices=8)
    b.write()

    b = SceneObjBuilder("mid_autumn_lion_stage")
    b.define_material("lacquer", kd=(0.76, 0.12, 0.10), ke=(0.14, 0.02, 0.01))
    b.define_material("gold", kd=(1.0, 0.80, 0.22), ke=(0.45, 0.30, 0.04))
    b.define_material("drum_skin", kd=(0.96, 0.86, 0.64), ke=(0.22, 0.16, 0.08))
    b.define_material("lan_red", kd=(1.0, 0.22, 0.10), ke=(0.95, 0.24, 0.08))
    b.add_box("lacquer", 0, 0, 0.22, 3.2, 2.6, 0.44)
    b.add_box("gold", 0, 0, 0.46, 3.28, 2.68, 0.06)
    for sx in (-1.35, 1.35):
        for sy in (-1.05, 1.05):
            b.add_cylinder("lacquer", sx, sy, 0.48, 2.65, 0.10, 0.09, segs=10)
    b.add_curved_roof("lacquer", "gold", 0, 0, 2.62, hx=2.15, hy=1.75, height=0.95, corner_lift=0.32, ridge_hx=0.85, ridge_hy=0.20, steps=6)
    # Festival Drum (Trong Hoi) & Lion Head centerpiece on stage
    b.add_cylinder("lacquer", 0, 0, 0.65, 1.48, 0.42, 0.42, segs=14)
    b.add_cylinder("drum_skin", 0, 0, 1.48, 1.54, 0.40, 0.40, segs=14)
    for lx in (-0.95, 0.95):
        b.add_sphere("lan_red", lx, -1.10, 2.30, 0.22, 0.22, 0.28, stacks=5, slices=8)
    b.write()

    b = SceneObjBuilder("mid_autumn_river_lanterns")
    b.define_material("lotus_amber", kd=(1.0, 0.72, 0.16), ke=(0.98, 0.68, 0.12))
    b.define_material("lotus_crimson", kd=(1.0, 0.30, 0.16), ke=(0.96, 0.28, 0.12))
    b.define_material("candle", kd=(1.0, 0.96, 0.72), ke=(1.0, 0.92, 0.56))
    b.define_material("dragon_hull", kd=(0.76, 0.12, 0.08), ke=(0.24, 0.04, 0.01))
    b.define_material("gold", kd=(1.0, 0.82, 0.22), ke=(0.65, 0.48, 0.06))
    # 28 glowing floating lotus/paper river lanterns (Hoa Dang) circling the golden river!
    for i in range(28):
        ang = 2.0 * math.pi * i / 28.0
        r_l = 12.2 + 3.2 * math.sin(ang * 3.0) + (i % 3) * 1.4
        lx, ly = r_l * math.cos(ang), r_l * math.sin(ang)
        mat = "lotus_amber" if i % 2 == 0 else "lotus_crimson"
        b.add_cylinder(mat, lx, ly, -0.02, 0.16, 0.38, 0.26, segs=8)
        b.add_sphere("candle", lx, ly, 0.26, 0.14, 0.14, 0.18, stacks=4, slices=6)
    # Sculpted Glowing Dragon Boat floating on South-West river
    bx_d, by_d = -13.5, -10.5
    b.add_box("dragon_hull", bx_d, by_d, 0.38, 6.2, 1.75, 0.80)
    b.add_sphere("gold", bx_d + 3.3, by_d, 1.35, 0.58, 0.44, 0.62, stacks=5, slices=8)  # Dragon head prow
    b.add_curved_roof("dragon_hull", "gold", bx_d, by_d, 1.85, hx=2.1, hy=1.1, height=0.72, corner_lift=0.26, ridge_hx=1.1, ridge_hy=0.1, steps=5)
    for ox in (-1.4, 0.0, 1.4):
        b.add_sphere("lotus_amber", bx_d + ox, by_d, 1.55, 0.24, 0.24, 0.30, stacks=5, slices=8)
    b.write()

    b = SceneObjBuilder("mid_autumn_sky_canopy")
    b.define_material("harvest_moon", kd=(1.0, 0.92, 0.58), ke=(1.0, 0.86, 0.42))
    b.define_material("sky_lantern", kd=(1.0, 0.62, 0.14), ke=(1.0, 0.58, 0.10))
    b.define_material("lan_core", kd=(1.0, 0.94, 0.68), ke=(1.0, 0.90, 0.54))
    # Giant Sculpted Glowing Harvest Moon Orb floating dramatically above North horizon!
    b.add_sphere("harvest_moon", 0.0, 32.0, 15.5, 4.6, 4.6, 4.6, stacks=10, slices=18)
    # 20 glowing floating Sky Lanterns (Den Troi) drifting overhead (z = 6..15m, zero collision!)
    rng_m = random.Random(707)
    for i in range(20):
        ang = 2.0 * math.pi * i / 20.0 + rng_m.uniform(-0.12, 0.12)
        dist = rng_m.uniform(7.5, 22.0)
        lz = rng_m.uniform(6.2, 14.5)
        lx, ly = dist * math.cos(ang), dist * math.sin(ang)
        b.add_cylinder("sky_lantern", lx, ly, lz, lz + 0.85, 0.26, 0.42, segs=8)
        b.add_sphere("lan_core", lx, ly, lz + 0.16, 0.16, 0.16, 0.16, stacks=4, slices=6)
    b.write()

    b = SceneObjBuilder("mid_autumn_lantern_tower")
    b.define_material("lacquer", kd=(0.76, 0.10, 0.08), ke=(0.18, 0.02, 0.01))
    b.define_material("lan_amber", kd=(1.0, 0.68, 0.14), ke=(0.98, 0.62, 0.10))
    b.define_material("lan_red", kd=(1.0, 0.22, 0.10), ke=(0.96, 0.24, 0.08))
    b.define_material("gold", kd=(1.0, 0.82, 0.22), ke=(0.55, 0.38, 0.04))
    b.add_cylinder("lacquer", 0, 0, 0.0, 0.36, 0.95, 0.82, segs=8)
    b.add_cylinder("lan_amber", 0, 0, 0.36, 1.55, 0.64, 0.64, segs=8)
    b.add_curved_roof("lacquer", "gold", 0, 0, 1.52, hx=0.98, hy=0.98, height=0.45, corner_lift=0.18, steps=5)
    b.add_cylinder("lan_red", 0, 0, 1.96, 2.85, 0.44, 0.44, segs=8)
    b.add_curved_roof("lacquer", "gold", 0, 0, 2.82, hx=0.72, hy=0.72, height=0.42, corner_lift=0.16, steps=5)
    b.add_sphere("gold", 0, 0, 3.36, 0.18, 0.18, 0.24, stacks=5, slices=8)
    b.write()

    # ==========================================================================
    # SCENE 8 ASSETS: HOI AN LANTERNS (BLUE-HOUR 3D COBBLESTONE LANTERN ALLEY!)
    # ==========================================================================
    b = SceneObjBuilder("hoian_street_ground")
    b.define_material("cobble", kd=(1.0, 1.0, 1.0), ks=(0.42, 0.48, 0.56), tex="hoian_wet_cobble.png")
    b.define_material("curb_blue", kd=(0.22, 0.30, 0.40))
    b.define_material("puddle_gold", kd=(0.92, 0.68, 0.26), ke=(0.32, 0.22, 0.08))
    b.define_material("puddle_teal", kd=(0.24, 0.72, 0.74), ke=(0.12, 0.36, 0.38))
    b.add_quad("cobble", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (11, 0), (11, 11), (0, 11))
    # Subtle glistening wet-cobble lantern reflections down the alley
    for py, mat in ((-4.5, "puddle_gold"), (-1.8, "puddle_teal"), (1.6, "puddle_gold"), (4.4, "puddle_teal")):
        b.add_cylinder(mat, 0.0, py, 0.006, 0.009, 0.62, 0.62, segs=16)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("curb_blue", sx, sy, 0.42, wx, wy, 0.84)
    _add_outer_ring_floor(b, "cobble", 8.8, 86.0, -0.04, 0.14, 36)
    b.write()

    # Parallel 3D Hoi An Shophouse Alley Row: Yellow Ochre Walls + VINTAGE TEAL Shutters + MAGENTA Bougainvillea!
    b = SceneObjBuilder("hoian_alley_row")
    b.define_material("ochre", kd=(0.92, 0.74, 0.28), ke=(0.14, 0.10, 0.02))
    b.define_material("teal_shutter", kd=(1.0, 1.0, 1.0), ke=(0.05, 0.16, 0.17), tex="hoian_teal_shutter.png")
    b.define_material("bougain", kd=(1.0, 1.0, 1.0), ke=(0.24, 0.04, 0.12), tex="hoian_bougainvillea.png")
    b.define_material("wood", kd=(0.30, 0.18, 0.12))
    b.define_material("win_amber", kd=(1.0, 0.84, 0.42), ke=(0.88, 0.66, 0.22))
    b.define_material("roof_slate", kd=(0.24, 0.26, 0.34))
    b.define_material("roof_trim", kd=(0.16, 0.18, 0.24))
    b.define_material("lan_teal", kd=(0.16, 0.88, 0.86), ke=(0.14, 0.84, 0.82))
    b.define_material("lan_rose", kd=(1.0, 0.34, 0.64), ke=(0.94, 0.26, 0.56))
    b.define_material("lan_gold", kd=(1.0, 0.84, 0.22), ke=(0.96, 0.76, 0.16))
    # 3 staggered heritage shophouses along Y (-4.6, 0.0, +4.6) facing +X (street side)
    for hy, hh in ((-4.5, 4.1), (0.0, 4.7), (4.5, 4.2)):
        b.add_box("ochre", 0, hy, hh * 0.5, 2.3, 4.1, hh)
        # Warm glowing shop entrance + vintage TEAL louvered upper shutters!
        b.add_box("wood", 1.18, hy, 1.05, 0.10, 1.65, 2.05)
        b.add_box("win_amber", 1.21, hy, 1.05, 0.06, 1.32, 1.72)
        for dy in (-1.05, 1.05):
            b.add_box("teal_shutter", 1.19, hy + dy, hh * 0.70, 0.10, 0.88, 1.15)
        # Timber balcony & curved yin-yang tiled roof
        b.add_box("wood", 1.32, hy, hh * 0.50, 0.42, 3.85, 0.12)
        b.add_curved_roof("roof_slate", "roof_trim", 0, hy, hh, hx=1.55, hy=2.25, height=1.12, corner_lift=0.22, ridge_hx=0.14, ridge_hy=1.45, steps=6)
        # Cascading MAGENTA bougainvillea vines spilling over balcony & eaves!
        b.add_sphere("bougain", 1.38, hy - 1.35, hh * 0.56, 0.45, 0.72, 0.58, stacks=5, slices=8)
        b.add_sphere("bougain", 1.42, hy + 1.40, hh * 0.48, 0.40, 0.62, 0.50, stacks=5, slices=8)
        # Glowing multicolored shopfront silk lanterns
        for dy, lm in ((-1.15, "lan_teal"), (0.0, "lan_gold"), (1.15, "lan_rose")):
            b.add_sphere(lm, 1.56, hy + dy, hh * 0.40, 0.18, 0.18, 0.24, stacks=5, slices=8)
    b.write()

    # 4 Receding Overhead Catenary Strands of Multi-Color Hoi An Silk Lanterns spanning across the alley!
    b = SceneObjBuilder("hoian_overhead_lanterns")
    b.define_material("cord", kd=(0.14, 0.16, 0.22))
    palette = [
        ("l_gold", (1.0, 0.84, 0.22), (0.98, 0.78, 0.18)),
        ("l_teal", (0.14, 0.90, 0.86), (0.12, 0.86, 0.84)),
        ("l_rose", (1.0, 0.32, 0.62), (0.96, 0.26, 0.54)),
        ("l_ruby", (1.0, 0.20, 0.20), (0.94, 0.18, 0.16)),
        ("l_amber", (1.0, 0.64, 0.18), (0.96, 0.56, 0.14)),
    ]
    for pname, kd, ke in palette:
        b.define_material(pname, kd=kd, ke=ke)
    for row_i, ry in enumerate((-4.6, -1.6, 1.6, 4.6)):
        for k in range(7):
            t = k / 6.0
            lx = -3.9 + 7.8 * t
            lz = 4.35 - 0.58 * (4.0 * t * (1.0 - t))
            pname = palette[(k + row_i * 2) % len(palette)][0]
            b.add_sphere(pname, lx, ry, lz, 0.22, 0.22, 0.30, stacks=5, slices=8)
        b.add_box("cord", 0.0, ry, 4.36, 8.6, 0.04, 0.04)
    b.write()

    # Sculpted Chua Cau (Hoi An Japanese Covered Bridge) at North end of street
    b = SceneObjBuilder("hoian_chua_cau")
    b.define_material("ochre", kd=(0.92, 0.74, 0.28), ke=(0.12, 0.09, 0.02))
    b.define_material("wood", kd=(0.42, 0.16, 0.12), ke=(0.08, 0.02, 0.01))
    b.define_material("teal", kd=(0.16, 0.54, 0.56), ke=(0.04, 0.14, 0.14))
    b.define_material("roof", kd=(0.26, 0.28, 0.36))
    b.define_material("gold", kd=(1.0, 0.82, 0.22), ke=(0.65, 0.48, 0.08))
    b.add_box("ochre", -1.9, 0, 1.0, 1.3, 1.6, 2.0)
    b.add_box("ochre", 1.9, 0, 1.0, 1.3, 1.6, 2.0)
    b.add_box("wood", 0, 0, 2.05, 5.2, 1.75, 0.42)
    b.add_box("teal", 0, -0.88, 2.05, 1.8, 0.08, 0.34)
    b.add_curved_roof("roof", "wood", 0, 0, 2.26, hx=2.95, hy=1.18, height=1.15, corner_lift=0.28, ridge_hx=1.85, ridge_hy=0.12, steps=6)
    for lx in (-1.2, 0.0, 1.2):
        b.add_sphere("gold", lx, -0.92, 1.68, 0.16, 0.16, 0.22, stacks=5, slices=8)
    b.write()

    b = SceneObjBuilder("hoian_vintage_bicycle")
    b.define_material("teal_frame", kd=(0.14, 0.62, 0.64), ke=(0.06, 0.22, 0.24))
    b.define_material("tire", kd=(0.14, 0.16, 0.20))
    b.define_material("basket", kd=(0.82, 0.64, 0.36))
    b.define_material("flowers", kd=(0.98, 0.30, 0.62), ke=(0.45, 0.10, 0.24))
    for wx in (-0.42, 0.42):
        b.add_torus("tire", wx, 0, 0.32, 0.30, 0.035, tilt_x=math.pi * 0.5, segs_u=18, segs_v=6)
    b.add_box("teal_frame", 0, 0, 0.52, 0.84, 0.05, 0.05)
    b.add_cylinder("teal_frame", 0.36, 0, 0.32, 0.94, 0.03, 0.025, segs=6)
    b.add_box("basket", 0.48, 0, 0.78, 0.26, 0.32, 0.22)
    b.add_sphere("flowers", 0.48, 0, 0.94, 0.18, 0.20, 0.14, stacks=4, slices=7)
    b.write()

    # ==========================================================================
    # SCENE 9 ASSETS: AURORA BOREALIS (ARCTIC SNOW + 3D AURORA RIBBONS + NORDIC CABINS)
    # ==========================================================================
    b = SceneObjBuilder("arctic_snow_ground")
    b.define_material("snow", kd=(1.0, 1.0, 1.0), tex="arctic_snow.png")
    b.define_material("fjord", kd=(1.0, 1.0, 1.0), ks=(0.55, 0.70, 0.75), ke=(0.08, 0.24, 0.28), tex="arctic_fjord_ice.png")
    b.define_material("ice_glow", kd=(0.68, 0.96, 1.0), ke=(0.24, 0.58, 0.66))
    b.define_material("curb", kd=(0.74, 0.86, 0.94))
    b.add_quad("snow", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (8, 0), (8, 8), (0, 8))
    b.add_cylinder("ice_glow", 0, 0, 0.006, 0.014, 0.88, 0.86, segs=24)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("curb", sx, sy, 0.34, wx, wy, 0.68)
    _add_outer_ring_floor(b, "fjord", 8.8, 86.0, -0.06, 0.10, 40)
    # Floating 3D crystalline Arctic ice floes across the frozen fjord!
    rng_i = random.Random(909)
    for k in range(18):
        ang = 2.0 * math.pi * k / 18.0 + rng_i.uniform(-0.1, 0.1)
        dist = rng_i.uniform(12.5, 28.0)
        b.add_cylinder("snow", dist * math.cos(ang), dist * math.sin(ang), -0.04, 0.24, rng_i.uniform(1.4, 3.2), rng_i.uniform(1.1, 2.5), segs=7)
    b.write()

    # Sweeping 3D Sculpted Glowing Overhead Aurora Borealis Ribbons!
    b = SceneObjBuilder("aurora_sky_ribbons")
    b.define_material("aur_emerald", kd=(0.18, 0.98, 0.62), ke=(0.24, 0.96, 0.58))
    b.define_material("aur_cyan", kd=(0.20, 0.88, 1.0), ke=(0.22, 0.86, 1.0))
    b.define_material("aur_violet", kd=(0.68, 0.40, 1.0), ke=(0.56, 0.30, 0.96))
    for mat, rad, z_bot, z_h, phase in (
        ("aur_emerald", 28.0, 11.5, 5.2, 0.0),
        ("aur_cyan", 34.0, 14.5, 5.8, 1.4),
        ("aur_violet", 40.0, 17.5, 5.4, 2.7),
    ):
        segs = 36
        for i in range(segs):
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * (i + 1) / segs
            r0 = rad + 3.2 * math.sin(a0 * 3.0 + phase)
            r1 = rad + 3.2 * math.sin(a1 * 3.0 + phase)
            zb0 = z_bot + 1.8 * math.cos(a0 * 2.0 + phase)
            zb1 = z_bot + 1.8 * math.cos(a1 * 2.0 + phase)
            p0 = (r0 * math.cos(a0), r0 * math.sin(a0), zb0)
            p1 = (r1 * math.cos(a1), r1 * math.sin(a1), zb1)
            p2 = (r1 * math.cos(a1), r1 * math.sin(a1), zb1 + z_h)
            p3 = (r0 * math.cos(a0), r0 * math.sin(a0), zb0 + z_h)
            b.add_quad_double(mat, p0, p1, p2, p3)
    b.write()

    b = SceneObjBuilder("arctic_snow_peaks")
    b.define_material("glacier", kd=(0.52, 0.72, 0.82), ke=(0.06, 0.14, 0.18))
    b.define_material("snow_cap", kd=(0.88, 0.96, 1.0), ke=(0.10, 0.18, 0.22))
    rng_a = random.Random(910)
    for i in range(20):
        ang = 2.0 * math.pi * i / 20.0
        dist = rng_a.uniform(44.0, 68.0)
        cx, cy = dist * math.cos(ang), dist * math.sin(ang)
        h_p = rng_a.uniform(14.0, 26.0)
        r_b = rng_a.uniform(8.5, 14.0)
        b.add_cylinder("glacier", cx, cy, -0.3, h_p * 0.65, r_b, r_b * 0.42, segs=7)
        b.add_cylinder("snow_cap", cx, cy, h_p * 0.65, h_p, r_b * 0.42, 0.05, segs=7)
    b.write()

    b = SceneObjBuilder("nordic_cabin")
    b.define_material("timber", kd=(0.36, 0.22, 0.14))
    b.define_material("snow_roof", kd=(0.90, 0.96, 1.0), ke=(0.10, 0.14, 0.18))
    b.define_material("warm_win", kd=(1.0, 0.82, 0.34), ke=(0.98, 0.74, 0.20))
    b.add_box("timber", 0, 0, 1.05, 2.8, 2.4, 2.1)
    # Glowing cozy Nordic amber windows!
    b.add_box("warm_win", 0, -1.22, 1.05, 0.95, 0.06, 1.05)
    b.add_box("warm_win", 1.42, 0, 1.05, 0.06, 0.95, 0.95)
    b.add_box("warm_win", -1.42, 0, 1.05, 0.06, 0.95, 0.95)
    # Steep A-frame snow-laden roof
    b.add_quad_double("snow_roof", (-1.75, -1.45, 2.05), (1.75, -1.45, 2.05), (1.75, 0.0, 3.65), (-1.75, 0.0, 3.65))
    b.add_quad_double("snow_roof", (1.75, 1.45, 2.05), (-1.75, 1.45, 2.05), (-1.75, 0.0, 3.65), (1.75, 0.0, 3.65))
    b.add_tri("timber", (-1.40, -1.22, 2.05), (1.40, -1.22, 2.05), (0.0, -1.22, 3.55))
    b.add_tri("timber", (1.40, 1.22, 2.05), (-1.40, 1.22, 2.05), (0.0, 1.22, 3.55))
    b.write()

    b = SceneObjBuilder("snow_pine_grove")
    b.define_material("trunk", kd=(0.30, 0.20, 0.14))
    b.define_material("pine", kd=(0.12, 0.34, 0.26))
    b.define_material("snow", kd=(0.88, 0.96, 1.0), ke=(0.08, 0.14, 0.16))
    for px, py, sc in ((0.0, 0.0, 1.15), (0.85, 0.55, 0.92), (-0.82, 0.48, 0.96), (0.35, -0.78, 0.85)):
        b.add_cylinder("trunk", px, py, 0.0, 0.8 * sc, 0.14 * sc, 0.10 * sc, segs=7)
        for tier, (z0, z1, r0) in enumerate(((0.7, 2.0, 0.82), (1.6, 2.9, 0.64), (2.4, 3.6, 0.44))):
            b.add_cylinder("pine", px, py, z0 * sc, z1 * sc, r0 * sc, 0.04 * sc, segs=8)
            b.add_cylinder("snow", px, py, (z0 + 0.35) * sc, (z1 + 0.06) * sc, r0 * 0.72 * sc, 0.03 * sc, segs=8)
    b.write()

    b = SceneObjBuilder("aurora_crystal_beacon")
    b.define_material("ice", kd=(0.40, 0.94, 0.86), ke=(0.24, 0.82, 0.76))
    b.define_material("base", kd=(0.22, 0.34, 0.42))
    b.add_cylinder("base", 0, 0, 0.0, 0.45, 0.95, 0.78, segs=6)
    b.add_cylinder("ice", 0, 0, 0.45, 3.15, 0.42, 0.04, segs=6)
    b.add_torus("ice", 0, 0, 1.85, 0.82, 0.05, tilt_x=1.15, segs_u=22, segs_v=6)
    b.write()

    # ==========================================================================
    # SCENE 10 ASSETS: MILKY GALAXY (OBSERVATORY DOMES + ARMILLARY + SATURN)
    # ==========================================================================
    b = SceneObjBuilder("galaxy_plaza_ground")
    b.define_material("star_plaza", kd=(1.0, 1.0, 1.0), ke=(0.14, 0.12, 0.24), tex="galaxy_star_plaza.png")
    b.define_material("mirror_lake", kd=(1.0, 1.0, 1.0), ks=(0.65, 0.65, 0.85), ke=(0.14, 0.12, 0.30), tex="galaxy_mirror_water.png")
    b.define_material("gold_ring", kd=(0.98, 0.82, 0.38), ke=(0.42, 0.30, 0.10))
    b.define_material("curb", kd=(0.20, 0.18, 0.34))
    b.add_quad("star_plaza", (-9.0, -9.0, 0.004), (9.0, -9.0, 0.004), (9.0, 9.0, 0.004), (-9.0, 9.0, 0.004), (0, 0), (1, 0), (1, 1), (0, 1))
    b.add_torus("gold_ring", 0, 0, 0.02, 0.95, 0.03, segs_u=32, segs_v=6)
    for sx, sy, wx, wy in ((0, 8.85, 17.8, 0.28), (0, -8.85, 17.8, 0.28), (8.85, 0, 0.28, 17.8), (-8.85, 0, 0.28, 17.8)):
        b.add_box("curb", sx, sy, 0.38, wx, wy, 0.76)
        b.add_box("gold_ring", sx, sy, 0.78, wx + 0.04, wy + 0.04, 0.04)
    _add_outer_ring_floor(b, "mirror_lake", 8.8, 86.0, -0.06, 0.10, 40)
    b.write()

    b = SceneObjBuilder("observatory_dome")
    b.define_material("base", kd=(0.30, 0.28, 0.44))
    b.define_material("dome", kd=(0.82, 0.84, 0.96), ks=(0.6, 0.6, 0.7), ke=(0.12, 0.14, 0.28))
    b.define_material("slit_glow", kd=(0.76, 0.64, 1.0), ke=(0.56, 0.42, 0.95))
    b.define_material("gold", kd=(1.0, 0.84, 0.36), ke=(0.45, 0.34, 0.12))
    b.add_cylinder("base", 0, 0, 0.0, 1.85, 1.65, 1.60, segs=18)
    b.add_torus("gold", 0, 0, 1.86, 1.62, 0.06, segs_u=24, segs_v=6)
    b.add_sphere("dome", 0, 0, 1.85, 1.56, 1.56, 1.56, stacks=8, slices=16)
    b.add_box("slit_glow", 0, -1.25, 2.55, 0.42, 0.78, 1.25)
    b.add_cylinder("gold", 0, -1.45, 2.65, 3.55, 0.18, 0.16, segs=10)
    b.write()

    b = SceneObjBuilder("armillary_sculpture")
    b.define_material("pedestal", kd=(0.24, 0.22, 0.38))
    b.define_material("gold", kd=(1.0, 0.84, 0.34), ke=(0.62, 0.46, 0.14))
    b.define_material("star_core", kd=(0.96, 0.86, 1.0), ke=(0.92, 0.78, 1.0))
    b.add_cylinder("pedestal", 0, 0, 0.0, 0.75, 1.05, 0.72, segs=12)
    b.add_cylinder("gold", 0, 0, 0.75, 1.25, 0.22, 0.16, segs=10)
    b.add_sphere("star_core", 0, 0, 2.35, 0.30, 0.30, 0.30, stacks=6, slices=10)
    b.add_torus("gold", 0, 0, 2.35, 1.08, 0.055, tilt_x=1.57, tilt_y=0.0, segs_u=28, segs_v=6)
    b.add_torus("gold", 0, 0, 2.35, 0.96, 0.048, tilt_x=0.72, tilt_y=0.85, segs_u=28, segs_v=6)
    b.add_torus("gold", 0, 0, 2.35, 0.84, 0.042, tilt_x=-0.65, tilt_y=1.10, segs_u=28, segs_v=6)
    b.write()

    # Floating 3D Banded Ringed Saturn + Starlight Halo overhead!
    b = SceneObjBuilder("cosmic_saturn_sky")
    b.define_material("saturn", kd=(1.0, 1.0, 1.0), ke=(0.48, 0.38, 0.22), tex="saturn_bands.png")
    b.define_material("sat_ring", kd=(0.96, 0.84, 0.56), ke=(0.56, 0.44, 0.24))
    b.define_material("star_orb", kd=(0.86, 0.80, 1.0), ke=(0.82, 0.72, 1.0))
    b.add_sphere("saturn", 14.0, 26.0, 17.0, 3.6, 3.6, 3.2, stacks=10, slices=18)
    b.add_torus("sat_ring", 14.0, 26.0, 17.0, 6.2, 0.34, tilt_x=0.45, tilt_y=0.35, segs_u=36, segs_v=6)
    b.add_torus("sat_ring", 14.0, 26.0, 17.0, 5.2, 0.22, tilt_x=0.45, tilt_y=0.35, segs_u=32, segs_v=6)
    # Floating luminous constellation star orbs overhead
    rng_s = random.Random(1010)
    for _ in range(18):
        ang = rng_s.uniform(0, 2.0 * math.pi)
        dist = rng_s.uniform(12.0, 32.0)
        b.add_sphere("star_orb", dist * math.cos(ang), dist * math.sin(ang), rng_s.uniform(9.0, 20.0), 0.28, 0.28, 0.28, stacks=4, slices=6)
    b.write()

    b = SceneObjBuilder("galaxy_alpine_ring")
    b.define_material("alpine", kd=(0.16, 0.14, 0.32), ke=(0.06, 0.05, 0.14))
    rng_g = random.Random(1011)
    for i in range(20):
        ang = 2.0 * math.pi * i / 20.0
        dist = rng_g.uniform(46.0, 70.0)
        b.add_cylinder("alpine", dist * math.cos(ang), dist * math.sin(ang), -0.3, rng_g.uniform(13.0, 24.0), rng_g.uniform(9.0, 15.0), 0.1, segs=6)
    b.write()

    b = SceneObjBuilder("star_chart_pillar")
    b.define_material("basalt", kd=(0.20, 0.18, 0.34))
    b.define_material("violet_glow", kd=(0.74, 0.56, 1.0), ke=(0.64, 0.44, 0.96))
    b.add_cylinder("basalt", 0, 0, 0.0, 2.4, 0.42, 0.32, segs=8)
    b.add_sphere("violet_glow", 0, 0, 2.75, 0.32, 0.32, 0.32, stacks=6, slices=10)
    b.add_torus("violet_glow", 0, 0, 2.75, 0.54, 0.04, tilt_x=1.2, segs_u=20, segs_v=6)
    b.write()


# ==============================================================================
# 4. GENERATE ALL 10 VALID GAZEBO FORTRESS 1.8 SDF WORLD FILES
# ==============================================================================
def _extract_robot_lumi_xml() -> str:
    with open(VN_WORLD_SDF, "r", encoding="utf-8") as f:
        text = f.read()
    m = re.search(r'(\s*<model name="robot_lumi">[\s\S]*?</model>)', text)
    if not m:
        raise RuntimeError(f"Could not extract <model name='robot_lumi'> from {VN_WORLD_SDF}")
    return m.group(1)


def _mesh_model_xml(name: str, uri: str, pose: str = "0 0 0 0 0 0", col_box: str = None, col_cyl: str = None) -> str:
    col_part = ""
    if col_box:
        cp, cs = col_box.split("|")
        col_part = f'        <collision name="c"><pose>{cp}</pose><geometry><box><size>{cs}</size></box></geometry></collision>\n'
    elif col_cyl:
        cp, cr, cl = col_cyl.split("|")
        col_part = f'        <collision name="c"><pose>{cp}</pose><geometry><cylinder><radius>{cr}</radius><length>{cl}</length></cylinder></geometry></collision>\n'
    return (
        f'    <model name="{name}">\n'
        f'      <static>true</static>\n'
        f'      <pose>{pose}</pose>\n'
        f'      <link name="link">\n'
        f'{col_part}'
        f'        <visual name="v"><geometry><mesh><uri>{uri}</uri></mesh></geometry></visual>\n'
        f'      </link>\n'
        f'    </model>\n'
    )


def _ground_model_xml(name: str, uri: str) -> str:
    return (
        f'    <model name="{name}">\n'
        f'      <static>true</static>\n'
        f'      <link name="link">\n'
        f'        <collision name="collision">\n'
        f'          <geometry><plane><normal>0 0 1</normal><size>50 50</size></plane></geometry>\n'
        f'          <surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface>\n'
        f'        </collision>\n'
        f'        <collision name="wall_n_c"><pose>0 8.85 0.55 0 0 0</pose><geometry><box><size>18.0 0.30 1.1</size></box></geometry></collision>\n'
        f'        <collision name="wall_s_c"><pose>0 -8.85 0.55 0 0 0</pose><geometry><box><size>18.0 0.30 1.1</size></box></geometry></collision>\n'
        f'        <collision name="wall_e_c"><pose>8.85 0 0.55 0 0 0</pose><geometry><box><size>0.30 18.0 1.1</size></box></geometry></collision>\n'
        f'        <collision name="wall_w_c"><pose>-8.85 0 0.55 0 0 0</pose><geometry><box><size>0.30 18.0 1.1</size></box></geometry></collision>\n'
        f'        <visual name="v"><geometry><mesh><uri>{uri}</uri></mesh></geometry></visual>\n'
        f'      </link>\n'
        f'    </model>\n'
    )


def _point_light_xml(name: str, pose: str, diffuse: str, specular: str = "0.25 0.22 0.18 1", rng: float = 14.0) -> str:
    return (
        f'    <light type="point" name="{name}">\n'
        f'      <cast_shadows>false</cast_shadows>\n'
        f'      <pose>{pose}</pose>\n'
        f'      <diffuse>{diffuse}</diffuse>\n'
        f'      <specular>{specular}</specular>\n'
        f'      <attenuation><range>{rng}</range><constant>0.45</constant><linear>0.04</linear><quadratic>0.002</quadratic></attenuation>\n'
        f'    </light>\n'
    )


def generate_all_sdf_worlds():
    robot_xml = _extract_robot_lumi_xml()
    sc = "../models/lumi_scenes/meshes"
    vn = "../models/vietnam_heritage/meshes"

    world_specs = [
        # 1. DAYLIGHT SLATE
        {
            "id": "daylight-slate",
            "title": "Sanh Bach Khoa Sang (Modern Sunlit HPC Campus Atrium)",
            "ambient": "0.72 0.76 0.82 1.0",
            "background": "0.84 0.90 0.96 1.0",
            "dir_lights": [
                ("daylight_sun", "6 -6 14 0 0 0", "1.0 0.98 0.95 1", "0.35 0.36 0.38 1", "-0.38 0.34 -0.86"),
                ("sky_fill", "-6 6 12 0 0 0", "0.52 0.62 0.76 1", "0.12 0.14 0.18 1", "0.38 -0.34 -0.86"),
            ],
            "point_lights": [],
            "ground": f"{sc}/daylight_plaza_ground.obj",
            "models": [
                _mesh_model_xml("city_horizon", f"{sc}/modern_city_horizon.obj"),
                _mesh_model_xml("atrium_khue_van", f"{vn}/khue_van_cac.obj", "-5.6 0.6 0 0 0 0", col_box="0 0 1.2 0 0 0|3.3 3.3 2.4"),
                _mesh_model_xml("hpc_pavilion_ne", f"{sc}/modern_hpc_pavilion.obj", "5.4 5.2 0 0 0 -0.6", col_box="0 0 1.4 0 0 0|2.8 2.2 2.8"),
                _mesh_model_xml("hpc_pavilion_nw", f"{sc}/modern_hpc_pavilion.obj", "-5.2 5.2 0 0 0 0.6", col_box="0 0 1.4 0 0 0|2.8 2.2 2.8"),
                _mesh_model_xml("hpc_pavilion_se", f"{sc}/modern_hpc_pavilion.obj", "5.4 -5.0 0 0 0 0.6", col_box="0 0 1.4 0 0 0|2.8 2.2 2.8"),
                _mesh_model_xml("hpc_pavilion_sw", f"{sc}/modern_hpc_pavilion.obj", "-5.2 -5.0 0 0 0 -0.6", col_box="0 0 1.4 0 0 0|2.8 2.2 2.8"),
                _mesh_model_xml("visitor_campus", f"{vn}/visitor_ao_dai.obj", "2.4 1.2 0 0 0 -2.6", col_cyl="0 0 0.8 0 0 0|0.24|1.6"),
                _mesh_model_xml("stone_lantern_e", f"{vn}/stone_lantern.obj", "2.6 -1.6 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("outer_trees", f"{vn}/outer_scenic_trees.obj"),
            ],
        },
        # 2. HANOI SUNRISE
        {
            "id": "hanoi-sunrise",
            "title": "Binh Minh Ho Tay (Golden Sunrise over West Lake & Tran Quoc Pagoda)",
            "ambient": "0.74 0.60 0.48 1.0",
            "background": "0.96 0.76 0.56 1.0",
            "dir_lights": [
                ("sunrise_sun", "10 6 8 0 0 0", "1.0 0.82 0.54 1", "0.42 0.30 0.16 1", "-0.62 -0.32 -0.70"),
                ("dawn_fill", "-6 -6 10 0 0 0", "0.56 0.48 0.52 1", "0.12 0.10 0.12 1", "0.40 0.40 -0.82"),
            ],
            "point_lights": [
                _point_light_xml("sunrise_glow_n", "0 6 4.0 0 0 0", "1.0 0.78 0.44 1", rng=16.0),
            ],
            "ground": f"{sc}/sunrise_terrace_ground.obj",
            "models": [
                _mesh_model_xml("nhat_tan_bridge_horizon", f"{sc}/nhat_tan_bridge.obj", "0 30.0 0 0 0 0"),
                _mesh_model_xml("tran_quoc_stupa", f"{vn}/outer_tran_quoc_pagoda.obj", "5.6 4.8 0 0 0 0", col_cyl="0 0 1.2 0 0 0|1.7|2.4"),
                _mesh_model_xml("chua_mot_cot_west", f"{vn}/chua_mot_cot.obj", "-5.2 4.6 0 0 0 0", col_box="0 0 0.5 0 0 0|3.6 3.6 1.0"),
                _mesh_model_xml("sunrise_bridge_view", f"{vn}/outer_tam_quan_gate.obj", "0 13.5 0 0 0 0"),
                _mesh_model_xml("lotus_urn_se", f"{vn}/lotus_urn.obj", "4.2 -3.8 0 0 0 0", col_cyl="0 0 0.35 0 0 0|0.42|0.7"),
                _mesh_model_xml("visitor_sunrise", f"{vn}/visitor_ao_dai.obj", "2.3 1.1 0 0 0 -2.6", col_cyl="0 0 0.8 0 0 0|0.24|1.6"),
                _mesh_model_xml("sunrise_lantern_1", f"{vn}/stone_lantern.obj", "-2.6 -1.8 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("willow_ring", f"{vn}/outer_scenic_trees.obj"),
            ],
        },
        # 3. SPRING BLOSSOM
        {
            "id": "spring-blossom",
            "title": "Xuan Hoa Dao Ha Noi (Hanoi Peach Blossom Tet Courtyard)",
            "ambient": "0.78 0.68 0.72 1.0",
            "background": "0.98 0.88 0.92 1.0",
            "dir_lights": [
                ("spring_sun", "6 -6 14 0 0 0", "1.0 0.92 0.94 1", "0.32 0.26 0.28 1", "-0.40 0.36 -0.84"),
                ("rose_fill", "-6 6 12 0 0 0", "0.62 0.52 0.58 1", "0.10 0.08 0.10 1", "0.40 -0.36 -0.84"),
            ],
            "point_lights": [],
            "ground": f"{sc}/spring_plaza_ground.obj",
            "models": [
                _mesh_model_xml("tet_blossom_gate_n", f"{sc}/tet_blossom_gate.obj", "0.0 6.6 0 0 0 0", col_box="0 0 1.4 0 0 0|3.6 0.7 2.8"),
                _mesh_model_xml("peach_tree_ne", f"{sc}/peach_blossom_tree.obj", "5.2 4.2 0 0 0 0.4", col_cyl="0 0 1.0 0 0 0|0.45|2.0"),
                _mesh_model_xml("peach_tree_nw", f"{sc}/peach_blossom_tree.obj", "-4.6 5.0 0 0 0 1.6", col_cyl="0 0 1.0 0 0 0|0.45|2.0"),
                _mesh_model_xml("peach_tree_sw", f"{sc}/peach_blossom_tree.obj", "-5.0 -4.4 0 0 0 2.5", col_cyl="0 0 1.0 0 0 0|0.45|2.0"),
                _mesh_model_xml("peach_tree_outer_1", f"{sc}/peach_blossom_tree.obj", "12.5 8.5 0 0 0 0.8"),
                _mesh_model_xml("peach_tree_outer_2", f"{sc}/peach_blossom_tree.obj", "-12.0 9.5 0 0 0 2.0"),
                _mesh_model_xml("spring_khue_van", f"{vn}/khue_van_cac.obj", "-5.6 0.8 0 0 0 0", col_box="0 0 1.2 0 0 0|3.3 3.3 2.4"),
                _mesh_model_xml("kumquat_display_se", f"{sc}/kumquat_display.obj", "4.8 -4.2 0 0 0 0", col_cyl="0 0 0.7 0 0 0|0.55|1.4"),
                _mesh_model_xml("visitor_tet", f"{vn}/visitor_ao_dai.obj", "2.4 1.2 0 0 0 -2.6", col_cyl="0 0 0.8 0 0 0|0.24|1.6"),
                _mesh_model_xml("karst_horizon_sp", f"{vn}/outer_karst_horizon.obj"),
            ],
        },
        # 4. BAMBOO MIST
        {
            "id": "bamboo-mist",
            "title": "Rung Truc Suong Som (Misty Jade Yen Tu Bamboo Sanctuary)",
            "ambient": "0.68 0.76 0.72 1.0",
            "background": "0.85 0.93 0.89 1.0",
            "dir_lights": [
                ("mist_sun", "6 -4 14 0 0 0", "0.92 0.98 0.94 1", "0.24 0.28 0.26 1", "-0.38 0.30 -0.88"),
                ("jade_fill", "-6 6 12 0 0 0", "0.48 0.62 0.56 1", "0.10 0.14 0.12 1", "0.38 -0.30 -0.88"),
            ],
            "point_lights": [],
            "ground": f"{sc}/bamboo_sanctuary_ground.obj",
            "models": [
                _mesh_model_xml("zen_pavilion_n", f"{sc}/zen_pavilion.obj", "0.0 6.4 0 0 0 0", col_cyl="0 0 1.1 0 0 0|1.8|2.2"),
                _mesh_model_xml("zen_bridge_ne", f"{sc}/zen_stone_bridge.obj", "5.2 3.8 0 0 0 -0.45", col_box="0 0 0.45 0 0 0|3.6 2.8 0.9"),
                _mesh_model_xml("bamboo_grove_w1", f"{sc}/tall_bamboo_grove.obj", "-5.2 2.4 0 0 0 0.3", col_cyl="0 0 1.2 0 0 0|0.95|2.4"),
                _mesh_model_xml("bamboo_grove_w2", f"{sc}/tall_bamboo_grove.obj", "-4.8 -4.4 0 0 0 1.4", col_cyl="0 0 1.2 0 0 0|0.95|2.4"),
                _mesh_model_xml("bamboo_grove_e1", f"{sc}/tall_bamboo_grove.obj", "4.8 -4.4 0 0 0 2.1", col_cyl="0 0 1.2 0 0 0|0.95|2.4"),
                _mesh_model_xml("bamboo_outer_1", f"{sc}/tall_bamboo_grove.obj", "-11.5 5.5 0 0 0 0.9"),
                _mesh_model_xml("bamboo_outer_2", f"{sc}/tall_bamboo_grove.obj", "11.5 6.0 0 0 0 2.0"),
                _mesh_model_xml("bamboo_outer_3", f"{sc}/tall_bamboo_grove.obj", "-11.0 -6.5 0 0 0 1.2"),
                _mesh_model_xml("bamboo_outer_4", f"{sc}/tall_bamboo_grove.obj", "11.0 -6.5 0 0 0 0.5"),
                _mesh_model_xml("stone_lantern_mist_1", f"{vn}/stone_lantern.obj", "-2.5 -1.5 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("stone_lantern_mist_2", f"{vn}/stone_lantern.obj", "2.5 -1.5 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("karst_horizon_bm", f"{vn}/outer_karst_horizon.obj"),
            ],
        },
        # 5. HA LONG BREEZE
        {
            "id": "halong-breeze",
            "title": "Bien Xanh Ha Long (Sunlit Ha Long Bay Pier, Hon Trong Mai & Junk Boats)",
            "ambient": "0.70 0.78 0.84 1.0",
            "background": "0.74 0.91 0.98 1.0",
            "dir_lights": [
                ("coastal_sun", "8 -6 16 0 0 0", "1.0 0.98 0.92 1", "0.42 0.44 0.44 1", "-0.42 0.34 -0.84"),
                ("sea_bounce", "-6 6 10 0 0 0", "0.46 0.68 0.80 1", "0.14 0.20 0.24 1", "0.42 -0.34 -0.84"),
            ],
            "point_lights": [],
            "ground": f"{sc}/halong_pier_world.obj",
            "models": [
                _mesh_model_xml("lighthouse_north", f"{sc}/halong_lighthouse.obj", "0.0 6.6 0 0 0 0", col_cyl="0 0 1.4 0 0 0|1.15|2.8"),
                _mesh_model_xml("pier_gazebo_se", f"{sc}/zen_pavilion.obj", "5.2 -4.6 0 0 0 0.4", col_cyl="0 0 1.1 0 0 0|1.5|2.2"),
                _mesh_model_xml("hon_trong_mai_bay", f"{sc}/hon_trong_mai.obj", "14.5 18.0 0 0 0 -0.5"),
                _mesh_model_xml("junk_boat_nw", f"{sc}/halong_junk_boat.obj", "-14.5 13.5 -0.1 0 0 0.4"),
                _mesh_model_xml("junk_boat_e", f"{sc}/halong_junk_boat.obj", "17.0 -4.5 -0.1 0 0 -1.2"),
                _mesh_model_xml("junk_boat_sw", f"{sc}/halong_junk_boat.obj", "-16.0 -14.0 -0.1 0 0 2.3"),
                _mesh_model_xml("visitor_bay", f"{vn}/visitor_ao_dai.obj", "2.4 1.4 0 0 0 -2.6", col_cyl="0 0 0.8 0 0 0|0.24|1.6"),
                _mesh_model_xml("pier_lantern_e", f"{vn}/stone_lantern.obj", "2.8 -1.4 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("pier_lantern_w", f"{vn}/stone_lantern.obj", "-2.8 1.4 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("karst_horizon_hl", f"{vn}/outer_karst_horizon.obj"),
            ],
        },
        # 6. OBSIDIAN CORE
        {
            "id": "obsidian-core",
            "title": "Dem Cong Nghe Obsidian (Futuristic Autonomous Robotics Command Arena)",
            "ambient": "0.24 0.28 0.36 1.0",
            "background": "0.04 0.06 0.10 1.0",
            "dir_lights": [
                ("cyber_key", "4 -4 14 0 0 0", "0.46 0.62 0.82 1", "0.40 0.52 0.68 1", "-0.30 0.26 -0.92"),
            ],
            "point_lights": [
                _point_light_xml("core_cyan_light", "0 5.5 3.6 0 0 0", "0.24 0.88 1.0 1", rng=15.0),
                _point_light_xml("arena_emerald_light", "0 0 4.2 0 0 0", "0.22 0.86 0.68 1", rng=14.0),
            ],
            "ground": f"{sc}/obsidian_arena_ground.obj",
            "models": [
                _mesh_model_xml("orbital_core_n", f"{sc}/orbital_core_monument.obj", "0.0 6.4 0 0 0 0", col_cyl="0 0 1.2 0 0 0|1.55|2.4"),
                _mesh_model_xml("tech_pylon_ne", f"{sc}/tech_pylon.obj", "5.2 4.8 0 0 0 0", col_box="0 0 1.5 0 0 0|0.76 0.76 3.0"),
                _mesh_model_xml("tech_pylon_nw", f"{sc}/tech_pylon.obj", "-5.2 4.8 0 0 0 0", col_box="0 0 1.5 0 0 0|0.76 0.76 3.0"),
                _mesh_model_xml("tech_pylon_se", f"{sc}/tech_pylon.obj", "5.2 -4.8 0 0 0 0", col_box="0 0 1.5 0 0 0|0.76 0.76 3.0"),
                _mesh_model_xml("tech_pylon_sw", f"{sc}/tech_pylon.obj", "-5.2 -4.8 0 0 0 0", col_box="0 0 1.5 0 0 0|0.76 0.76 3.0"),
                _mesh_model_xml("beacon_e", f"{sc}/aurora_crystal_beacon.obj", "2.6 -1.2 0 0 0 0", col_cyl="0 0 0.8 0 0 0|0.45|1.6"),
            ],
        },
        # 7. MID-AUTUMN NIGHT (FIERY GOLDEN-ORANGE-CRIMSON HARVEST MOON & RIVER LANTERNS!)
        {
            "id": "mid-autumn-night",
            "title": "Trung Thu Dem Hoi Vang Cam (Golden-Orange Harvest Moon & River Lantern Festival)",
            "ambient": "0.46 0.25 0.16 1.0",
            "background": "0.24 0.08 0.04 1.0",
            "dir_lights": [
                ("harvest_moonlight", "0 12 14 0 0 0", "1.0 0.72 0.34 1", "0.48 0.32 0.12 1", "0.0 -0.58 -0.81"),
            ],
            "point_lights": [
                _point_light_xml("arch_lantern_glow", "0 6.2 3.2 0 0 0", "1.0 0.56 0.16 1", rng=15.0),
                _point_light_xml("center_festival_glow", "0 0 4.4 0 0 0", "1.0 0.68 0.28 1", rng=16.0),
                _point_light_xml("stage_red_glow", "-5.0 3.6 2.8 0 0 0", "1.0 0.36 0.14 1", rng=12.0),
                _point_light_xml("bridge_amber_glow", "4.8 4.0 2.8 0 0 0", "1.0 0.64 0.18 1", rng=12.0),
            ],
            "ground": f"{sc}/mid_autumn_ground.obj",
            "models": [
                _mesh_model_xml("mid_autumn_sky_canopy", f"{sc}/mid_autumn_sky_canopy.obj"),
                _mesh_model_xml("mid_autumn_river_lanterns", f"{sc}/mid_autumn_river_lanterns.obj"),
                _mesh_model_xml("mid_autumn_arch_n", f"{sc}/mid_autumn_festival_arch.obj", "0.0 6.6 0 0 0 0", col_box="0 0 1.5 0 0 0|3.9 0.7 3.0"),
                _mesh_model_xml("mid_autumn_bridge_ne", f"{sc}/mid_autumn_moon_bridge.obj", "5.2 4.4 0 0 0 -0.45", col_box="0 0 0.5 0 0 0|4.0 3.2 1.0"),
                _mesh_model_xml("lion_stage_nw", f"{sc}/mid_autumn_lion_stage.obj", "-5.4 3.8 0 0 0 0.45", col_box="0 0 1.2 0 0 0|3.2 2.6 2.4"),
                _mesh_model_xml("festival_tea_se", f"{sc}/mid_autumn_lantern_tower.obj", "5.0 -4.6 0 0 0 0", col_cyl="0 0 1.4 0 0 0|0.95|2.8"),
                _mesh_model_xml("festival_lantern_sw", f"{sc}/mid_autumn_lantern_tower.obj", "-5.0 -4.6 0 0 0 0.5", col_cyl="0 0 1.4 0 0 0|0.95|2.8"),
                _mesh_model_xml("visitor_mid_autumn", f"{vn}/visitor_ao_dai.obj", "2.4 1.2 0 0 0 -2.6", col_cyl="0 0 0.8 0 0 0|0.24|1.6"),
                _mesh_model_xml("red_lantern_post_e", f"{vn}/stone_lantern.obj", "2.6 -1.4 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
                _mesh_model_xml("red_lantern_post_w", f"{vn}/stone_lantern.obj", "-2.6 -1.4 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
            ],
        },
        # 8. HOI AN LANTERNS (BLUE-HOUR INDIGO-TEAL 3D COBBLESTONE LANTERN ALLEY!)
        {
            "id": "hoian-lanterns",
            "title": "Pho Co Hoi An Chang Vang (Blue-Hour Indigo-Teal Cobblestone Lantern Alleyway)",
            "ambient": "0.22 0.30 0.42 1.0",
            "background": "0.05 0.10 0.17 1.0",
            "dir_lights": [
                ("twilight_sky_key", "-4 8 14 0 0 0", "0.40 0.58 0.80 1", "0.22 0.32 0.44 1", "0.24 -0.38 -0.89"),
            ],
            "point_lights": [
                _point_light_xml("alley_lantern_s", "0 -4.4 3.6 0 0 0", "1.0 0.74 0.32 1", rng=12.0),
                _point_light_xml("alley_lantern_c", "0 0.0 3.8 0 0 0", "1.0 0.78 0.36 1", rng=13.0),
                _point_light_xml("alley_lantern_n", "0 4.6 3.6 0 0 0", "0.38 0.88 0.88 1", rng=12.0),
            ],
            "ground": f"{sc}/hoian_street_ground.obj",
            "models": [
                _mesh_model_xml("hoian_overhead_lanterns", f"{sc}/hoian_overhead_lanterns.obj"),
                _mesh_model_xml("hoian_chua_cau_n", f"{sc}/hoian_chua_cau.obj", "0.0 6.8 0 0 0 0", col_box="0 0 1.4 0 0 0|5.2 1.6 2.8"),
                _mesh_model_xml("hoian_row_west", f"{sc}/hoian_alley_row.obj", "-6.2 0.0 0 0 0 0", col_box="0 0 1.8 0 0 0|2.4 13.0 3.6"),
                _mesh_model_xml("hoian_row_east", f"{sc}/hoian_alley_row.obj", "6.2 0.0 0 0 0 3.14159", col_box="0 0 1.8 0 0 0|2.4 13.0 3.6"),
                _mesh_model_xml("hoian_bicycle_sw", f"{sc}/hoian_vintage_bicycle.obj", "-3.3 -3.2 0 0 0 1.45", col_box="0 0 0.45 0 0 0|1.1 0.45 0.9"),
                _mesh_model_xml("hoian_lantern_stand_se", f"{vn}/hoi_an_shophouse.obj", "12.5 -10.0 0 0 0 -0.6"),
                _mesh_model_xml("visitor_hoian", f"{vn}/visitor_ao_dai.obj", "2.2 1.0 0 0 0 -2.6", col_cyl="0 0 0.8 0 0 0|0.24|1.6"),
            ],
        },
        # 9. AURORA BOREALIS (ARCTIC POLAR AURORA + SNOW PINES + NORDIC CABINS)
        {
            "id": "aurora-borealis",
            "title": "Dem Cuc Quang Bac Cuc (Arctic Aurora Ribbons, Glacial Alps & Nordic Cabins)",
            "ambient": "0.22 0.36 0.38 1.0",
            "background": "0.03 0.08 0.13 1.0",
            "dir_lights": [
                ("aurora_wash", "0 6 16 0 0 0", "0.34 0.86 0.72 1", "0.24 0.56 0.52 1", "0.0 -0.32 -0.94"),
            ],
            "point_lights": [
                _point_light_xml("cabin_warm_ne", "4.8 3.6 2.2 0 0 0", "1.0 0.74 0.32 1", rng=12.0),
                _point_light_xml("cabin_warm_nw", "-4.8 3.8 2.2 0 0 0", "1.0 0.72 0.30 1", rng=12.0),
                _point_light_xml("beacon_cyan_n", "0 6.2 3.2 0 0 0", "0.28 0.96 0.86 1", rng=13.0),
            ],
            "ground": f"{sc}/arctic_snow_ground.obj",
            "models": [
                _mesh_model_xml("aurora_sky_ribbons", f"{sc}/aurora_sky_ribbons.obj"),
                _mesh_model_xml("arctic_snow_peaks", f"{sc}/arctic_snow_peaks.obj"),
                _mesh_model_xml("nordic_cabin_ne", f"{sc}/nordic_cabin.obj", "5.4 4.2 0 0 0 -0.55", col_box="0 0 1.2 0 0 0|2.8 2.4 2.4"),
                _mesh_model_xml("nordic_cabin_nw", f"{sc}/nordic_cabin.obj", "-5.4 4.4 0 0 0 0.55", col_box="0 0 1.2 0 0 0|2.8 2.4 2.4"),
                _mesh_model_xml("aurora_monolith_n", f"{sc}/aurora_crystal_beacon.obj", "0.0 6.6 0 0 0 0", col_cyl="0 0 1.4 0 0 0|0.95|2.8"),
                _mesh_model_xml("snow_pines_se", f"{sc}/snow_pine_grove.obj", "5.0 -4.6 0 0 0 0.4", col_cyl="0 0 1.4 0 0 0|1.2|2.8"),
                _mesh_model_xml("snow_pines_sw", f"{sc}/snow_pine_grove.obj", "-5.0 -4.6 0 0 0 1.9", col_cyl="0 0 1.4 0 0 0|1.2|2.8"),
                _mesh_model_xml("arctic_lamp_e", f"{vn}/stone_lantern.obj", "2.6 -1.4 0 0 0 0", col_cyl="0 0 0.55 0 0 0|0.22|1.1"),
            ],
        },
        # 10. MILKY GALAXY (COSMIC OBSERVATORY PEAK + ARMILLARY + SATURN)
        {
            "id": "milky-galaxy",
            "title": "Dai Ngan Ha Sao Dem (Cosmic Milky Way Observatory Peak & Ringed Saturn)",
            "ambient": "0.24 0.22 0.38 1.0",
            "background": "0.03 0.03 0.10 1.0",
            "dir_lights": [
                ("starlight_key", "4 8 16 0 0 0", "0.62 0.58 0.94 1", "0.40 0.38 0.64 1", "-0.22 -0.38 -0.90"),
            ],
            "point_lights": [
                _point_light_xml("obs_violet_n", "0 6.0 3.6 0 0 0", "0.74 0.56 1.0 1", rng=15.0),
                _point_light_xml("armillary_gold_nw", "-4.6 3.6 3.0 0 0 0", "1.0 0.80 0.38 1", rng=13.0),
                _point_light_xml("plaza_star_c", "0 0 4.2 0 0 0", "0.66 0.62 0.96 1", rng=14.0),
            ],
            "ground": f"{sc}/galaxy_plaza_ground.obj",
            "models": [
                _mesh_model_xml("cosmic_saturn_sky", f"{sc}/cosmic_saturn_sky.obj"),
                _mesh_model_xml("galaxy_alpine_ring", f"{sc}/galaxy_alpine_ring.obj"),
                _mesh_model_xml("observatory_main_n", f"{sc}/observatory_dome.obj", "0.0 6.6 0 0 0 0", col_cyl="0 0 1.4 0 0 0|1.7|2.8"),
                _mesh_model_xml("observatory_east_ne", f"{sc}/observatory_dome.obj", "5.4 4.4 0 0 0 -0.6", col_cyl="0 0 1.4 0 0 0|1.7|2.8"),
                _mesh_model_xml("armillary_west_nw", f"{sc}/armillary_sculpture.obj", "-5.2 4.0 0 0 0 0", col_cyl="0 0 1.2 0 0 0|1.1|2.4"),
                _mesh_model_xml("star_pillar_se", f"{sc}/star_chart_pillar.obj", "5.0 -4.6 0 0 0 0", col_cyl="0 0 1.2 0 0 0|0.48|2.4"),
                _mesh_model_xml("star_pillar_sw", f"{sc}/star_chart_pillar.obj", "-5.0 -4.6 0 0 0 0.7", col_cyl="0 0 1.2 0 0 0|0.48|2.4"),
                _mesh_model_xml("cosmic_beacon_e", f"{sc}/star_chart_pillar.obj", "2.6 -1.3 0 0 0 0", col_cyl="0 0 1.0 0 0 0|0.42|2.0"),
            ],
        },
    ]

    generated_paths = []
    for spec in world_specs:
        sid = spec["id"]
        wname = f"lumi_scene_{sid.replace('-', '_')}_world"
        dir_xml = ""
        for lname, lpose, ldiff, lspec, ldir in spec["dir_lights"]:
            dir_xml += (
                f'    <light type="directional" name="{lname}">\n'
                f'      <cast_shadows>false</cast_shadows>\n'
                f'      <pose>{lpose}</pose>\n'
                f'      <diffuse>{ldiff}</diffuse>\n'
                f'      <specular>{lspec}</specular>\n'
                f'      <direction>{ldir}</direction>\n'
                f'    </light>\n'
            )
        pt_xml = "".join(spec["point_lights"])
        sky_xml = _mesh_model_xml(f"sky_dome_{sid.replace('-', '_')}", f"{sc}/sky_dome_{sid}.obj")
        ground_xml = _ground_model_xml(f"ground_{sid.replace('-', '_')}", spec["ground"])
        models_xml = "".join(spec["models"])

        sdf_content = (
            '<?xml version="1.0" ?>\n'
            '<sdf version="1.8">\n'
            f'  <!-- {spec["title"]} | Auto-Synced 1-to-1 with Web HMI Scene "{sid}" -->\n'
            f'  <world name="{wname}">\n'
            '    <physics name="4ms" type="ignored">\n'
            '      <max_step_size>0.004</max_step_size>\n'
            '      <real_time_factor>1.0</real_time_factor>\n'
            '      <real_time_update_rate>250</real_time_update_rate>\n'
            '    </physics>\n\n'
            '    <plugin filename="ignition-gazebo-physics-system" name="ignition::gazebo::systems::Physics"/>\n'
            '    <plugin filename="ignition-gazebo-user-commands-system" name="ignition::gazebo::systems::UserCommands"/>\n'
            '    <plugin filename="ignition-gazebo-scene-broadcaster-system" name="ignition::gazebo::systems::SceneBroadcaster"/>\n'
            '    <plugin filename="ignition-gazebo-sensors-system" name="ignition::gazebo::systems::Sensors">\n'
            '      <render_engine>ogre2</render_engine>\n'
            '    </plugin>\n'
            '    <plugin filename="ignition-gazebo-imu-system" name="ignition::gazebo::systems::Imu"/>\n\n'
            '    <scene>\n'
            f'      <ambient>{spec["ambient"]}</ambient>\n'
            f'      <background>{spec["background"]}</background>\n'
            '      <shadows>false</shadows>\n'
            '    </scene>\n\n'
            f'{dir_xml}'
            f'{pt_xml}\n'
            f'{ground_xml}\n'
            f'{sky_xml}\n'
            f'{models_xml}\n'
            f'{robot_xml}\n'
            '  </world>\n'
            '</sdf>\n'
        )
        out_path = os.path.join(WORLDS_DIR, f"scene_{sid}.sdf")
        with open(out_path, "w", encoding="utf-8") as wf:
            wf.write(sdf_content)
        generated_paths.append(out_path)
    return generated_paths


def main():
    generate_all_textures()
    build_all_scene_meshes()
    worlds = generate_all_sdf_worlds()
    tex_cnt = len([f for f in os.listdir(TEX_DIR) if f.endswith(".png")])
    obj_cnt = len([f for f in os.listdir(MESH_DIR) if f.endswith(".obj")])
    print(f"[OK] Generated {tex_cnt} PNG textures, {obj_cnt} sculpted 3D OBJ/MTL meshes, and {len(worlds)} Gazebo Fortress SDF worlds.")
    for wp in worlds:
        print(f"     - {os.path.relpath(wp, ROOT_DIR)}")


if __name__ == "__main__":
    main()
