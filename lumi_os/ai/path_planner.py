#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/path_planner.py
LUMI THESIS CORE v12.0 — 2D Occupancy Grid, A* Optimal Path Planning (8-Connected Octile),
Bresenham Line-of-Sight Trajectory Smoothing & DWA Kinematic Safety Envelope.
Matches exact coordinates of HPC Campus & Vietnam Heritage Gazebo Fortress 3D worlds.
"""
from __future__ import annotations

import heapq
import math
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from lumi_os.ai.language import strip_accents

SQRT2 = math.sqrt(2.0)

# Exact world definitions synchronized with lumi_os/server/sim3d_bridge.py
WORLD_MAPS: Dict[str, Dict[str, Any]] = {
    "hpc": {
        "id": "hpc",
        "name_vi": "Khuôn viên Trường HPC",
        "x_min": -4.5,
        "x_max": 4.5,
        "y_min": -4.0,
        "y_max": 5.0,
        "resolution": 0.25,
        "robot_radius_m": 0.24,
        "stations": [
            {"id": "origin", "name": "Sảnh chính HPC (Gốc)", "x": 0.0, "y": 0.0, "aliases": ["sanh chinh", "origin", "goc", "sanh hpc"]},
            {"id": "academic", "name": "Phòng Đào tạo A2-102", "x": -3.3, "y": 3.1, "aliases": ["dao tao", "a2-102", "a2 102", "academic"]},
            {"id": "library", "name": "Thư viện trung tâm", "x": 3.2, "y": 3.0, "aliases": ["thu vien", "library"]},
            {"id": "hall", "name": "Hội trường A", "x": 3.0, "y": -3.0, "aliases": ["hoi truong", "hall", "auditorium"]},
            {"id": "canteen", "name": "Nhà ăn Canteen HPC", "x": -3.0, "y": -3.0, "aliases": ["canteen", "nha an", "cang tin"]},
            {"id": "dormitory", "name": "Ký túc xá HPC", "x": 0.0, "y": 3.8, "aliases": ["ky tuc xa", "ktx", "dormitory"]},
            {"id": "lab_ai", "name": "Phòng Lab AI & Robotics", "x": 2.8, "y": 1.2, "aliases": ["lab ai", "robotics", "phong lab"]},
        ],
        # Static architectural pillars / reception counters (meters)
        "static_obstacles": [
            {"id": "pillar_nw", "label": "Cột sảnh Tây Bắc", "x": -1.5, "y": 1.5, "r": 0.42},
            {"id": "pillar_ne", "label": "Cột sảnh Đông Bắc", "x": 1.5, "y": 1.5, "r": 0.42},
            {"id": "desk_south", "label": "Quầy hướng dẫn sảnh Nam", "x": 0.0, "y": -1.6, "r": 0.50},
            {"id": "garden_west", "label": "Bồn cây hành lang Tây", "x": -2.2, "y": -0.6, "r": 0.45},
            {"id": "kiosk_east", "label": "Cụm Kiosk thông tin Đông", "x": 2.0, "y": -1.0, "r": 0.42},
        ],
    },
    "vietnam": {
        "id": "vietnam",
        "name_vi": "Không gian Di sản Việt Nam (Văn Miếu)",
        "x_min": -4.5,
        "x_max": 4.5,
        "y_min": -4.0,
        "y_max": 5.5,
        "resolution": 0.25,
        "robot_radius_m": 0.24,
        "stations": [
            {"id": "origin", "name": "Sân chính Đại Trung Môn (Gốc)", "x": 0.0, "y": 0.0, "aliases": ["san chinh", "origin", "goc"]},
            {"id": "khue_van_cac", "name": "Khuê Văn Các - Văn Miếu", "x": -3.4, "y": 0.8, "aliases": ["khue van cac", "van mieu"]},
            {"id": "chua_mot_cot", "name": "Chùa Một Cột & Hồ Sen", "x": -2.4, "y": 3.2, "aliases": ["chua mot cot", "ho sen"]},
            {"id": "ngo_mon_hue", "name": "Cổng Ngọ Môn - Huế", "x": 0.6, "y": 4.8, "aliases": ["ngo mon", "hue"]},
            {"id": "ho_guom", "name": "Hồ Gươm & Tháp Rùa", "x": 2.6, "y": 2.4, "aliases": ["ho guom", "thap rua"]},
            {"id": "hoi_an", "name": "Phố Cổ Hội An", "x": -3.2, "y": -2.6, "aliases": ["hoi an", "pho co"]},
            {"id": "bia_tien_si", "name": "Vườn Bia Tiến Sĩ", "x": 3.0, "y": -2.8, "aliases": ["bia tien si", "vuon bia"]},
        ],
        "static_obstacles": [
            {"id": "thien_quang_well", "label": "Giếng Thiên Quang", "x": 0.0, "y": 1.9, "r": 0.65},
            {"id": "lotus_pond_w", "label": "Bờ hồ sen Tây", "x": -1.6, "y": -1.2, "r": 0.48},
            {"id": "stone_stele_e", "label": "Cụm bia đá Đông", "x": 1.6, "y": -1.0, "r": 0.48},
        ],
    },
}


class AStarPathPlanner:
    """8-connected Octile A* Planner with robot inflation, Line-of-Sight smoothing & DWA safety envelope."""

    VOICE_PLAN_RE = re.compile(
        r"(?:tìm đường|tim duong|lập đường|lap duong|quy hoạch đường|quy hoach duong|lập quỹ đạo|lap quy dao|"
        r"thuật toán a\*|thuat toan a\*|a\*|plan path|find path)\s+(?:a\*\s+)?(?:từ|tu|from)\s+(.+?)\s+(?:đến|den|tới|toi|to)\s+(.+)$",
        re.IGNORECASE,
    )

    @classmethod
    def get_map_info(cls, world_id: str = "hpc") -> Dict[str, Any]:
        wid = "vietnam" if str(world_id or "").lower() in ("vietnam", "vn", "heritage") else "hpc"
        m = WORLD_MAPS[wid]
        return {
            "id": m["id"],
            "name_vi": m["name_vi"],
            "x_min": m["x_min"],
            "x_max": m["x_max"],
            "y_min": m["y_min"],
            "y_max": m["y_max"],
            "resolution": m["resolution"],
            "robot_radius_m": m["robot_radius_m"],
            "stations": list(m["stations"]),
            "static_obstacles": list(m["static_obstacles"]),
        }

    @staticmethod
    def _world_to_grid(x: float, y: float, cfg: Dict[str, Any], cols: int, rows: int) -> Tuple[int, int]:
        res = cfg["resolution"]
        gx = int(round((x - cfg["x_min"]) / res))
        gy = int(round((y - cfg["y_min"]) / res))
        return max(0, min(cols - 1, gx)), max(0, min(rows - 1, gy))

    @staticmethod
    def _grid_to_world(gx: int, gy: int, cfg: Dict[str, Any]) -> Tuple[float, float]:
        res = cfg["resolution"]
        return round(cfg["x_min"] + gx * res, 3), round(cfg["y_min"] + gy * res, 3)

    @staticmethod
    def _octile_h(ax: int, ay: int, bx: int, by: int) -> float:
        dx = abs(ax - bx)
        dy = abs(ay - by)
        return (dx + dy) + (SQRT2 - 2.0) * min(dx, dy)

    @classmethod
    def _build_occupancy_grid(
        cls,
        cfg: Dict[str, Any],
        dynamic_obstacles: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[int, int, List[List[bool]], List[Dict[str, Any]]]:
        res = cfg["resolution"]
        cols = int(round((cfg["x_max"] - cfg["x_min"]) / res)) + 1
        rows = int(round((cfg["y_max"] - cfg["y_min"]) / res)) + 1
        grid = [[False for _ in range(cols)] for _ in range(rows)]
        inflation = float(cfg["robot_radius_m"])

        all_obs: List[Dict[str, Any]] = []
        for ob in cfg.get("static_obstacles", []):
            all_obs.append({
                "x": float(ob["x"]),
                "y": float(ob["y"]),
                "r": float(ob["r"]),
                "kind": "static",
                "label": ob.get("label", "Vật cản tĩnh"),
            })
        for idx, dob in enumerate(dynamic_obstacles or []):
            try:
                ox = float(dob.get("x", 0.0))
                oy = float(dob.get("y", 0.0))
                orad = max(0.15, min(1.5, float(dob.get("r", 0.42))))
                if not (math.isfinite(ox) and math.isfinite(oy) and math.isfinite(orad)):
                    continue
                all_obs.append({
                    "x": ox,
                    "y": oy,
                    "r": orad,
                    "kind": "dynamic",
                    "label": str(dob.get("label") or f"Vật cản động #{idx + 1}"),
                })
            except (TypeError, ValueError):
                continue

        for gy in range(rows):
            wy = cfg["y_min"] + gy * res
            for gx in range(cols):
                wx = cfg["x_min"] + gx * res
                for ob in all_obs:
                    eff_r = ob["r"] + inflation
                    if (wx - ob["x"]) ** 2 + (wy - ob["y"]) ** 2 <= eff_r * eff_r:
                        grid[gy][gx] = True
                        break
        return cols, rows, grid, all_obs

    @staticmethod
    def _nearest_free_cell(
        gx: int, gy: int, grid: List[List[bool]], cols: int, rows: int, max_radius: int = 6
    ) -> Tuple[int, int]:
        if not grid[gy][gx]:
            return gx, gy
        for r in range(1, max_radius + 1):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    nx, ny = gx + dx, gy + dy
                    if 0 <= nx < cols and 0 <= ny < rows and not grid[ny][nx]:
                        return nx, ny
        return gx, gy

    @staticmethod
    def _line_of_sight_clear(
        p0: Tuple[int, int], p1: Tuple[int, int], grid: List[List[bool]], cols: int, rows: int
    ) -> bool:
        x0, y0 = p0
        x1, y1 = p1
        dx = abs(x1 - x0)
        dy = abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        cx, cy = x0, y0
        while True:
            if not (0 <= cx < cols and 0 <= cy < rows) or grid[cy][cx]:
                return False
            if cx == x1 and cy == y1:
                return True
            e2 = 2 * err
            prev_x, prev_y = cx, cy
            if e2 > -dy:
                err -= dy
                cx += sx
            if e2 < dx:
                err += dx
                cy += sy
            # Prevent grazing through obstacle corners on diagonal steps
            if cx != prev_x and cy != prev_y:
                if grid[prev_y][cx] or grid[cy][prev_x]:
                    return False

    @classmethod
    def _smooth_grid_path(
        cls, path: List[Tuple[int, int]], grid: List[List[bool]], cols: int, rows: int
    ) -> List[Tuple[int, int]]:
        if len(path) <= 2:
            return list(path)
        smoothed = [path[0]]
        idx = 0
        n = len(path)
        while idx < n - 1:
            farthest = idx + 1
            for cand in range(n - 1, idx + 1, -1):
                if cls._line_of_sight_clear(path[idx], path[cand], grid, cols, rows):
                    farthest = cand
                    break
            smoothed.append(path[farthest])
            idx = farthest
        return smoothed

    @staticmethod
    def _polyline_length_m(points: List[Dict[str, float]]) -> float:
        total = 0.0
        for i in range(1, len(points)):
            total += math.hypot(points[i]["x"] - points[i - 1]["x"], points[i]["y"] - points[i - 1]["y"])
        return total

    @staticmethod
    def _min_obstacle_clearance_m(
        points: List[Dict[str, float]], obstacles: List[Dict[str, Any]], robot_radius_m: float
    ) -> float:
        if not obstacles or not points:
            return 5.0
        best = 999.0
        for i in range(len(points)):
            px, py = points[i]["x"], points[i]["y"]
            for ob in obstacles:
                d = math.hypot(px - ob["x"], py - ob["y"]) - ob["r"] - robot_radius_m
                if d < best:
                    best = d
            # Also sample segment midpoint for tighter accuracy
            if i > 0:
                mx = 0.5 * (points[i]["x"] + points[i - 1]["x"])
                my = 0.5 * (points[i]["y"] + points[i - 1]["y"])
                for ob in obstacles:
                    d = math.hypot(mx - ob["x"], my - ob["y"]) - ob["r"] - robot_radius_m
                    if d < best:
                        best = d
        return round(max(0.0, best), 3)

    @classmethod
    def resolve_station(cls, world_id: str, ref: Any) -> Optional[Dict[str, Any]]:
        cfg = WORLD_MAPS["vietnam" if str(world_id or "").lower() in ("vietnam", "vn", "heritage") else "hpc"]
        if isinstance(ref, dict) and "x" in ref and "y" in ref:
            try:
                x, y = float(ref["x"]), float(ref["y"])
                if math.isfinite(x) and math.isfinite(y):
                    return {"id": str(ref.get("id") or "custom"), "name": str(ref.get("name") or f"({x:.1f}, {y:.1f})"), "x": x, "y": y}
            except (TypeError, ValueError):
                return None
        key = strip_accents(str(ref or "").strip().lower())
        if not key:
            return None
        for st in cfg["stations"]:
            if key == st["id"].lower() or key in strip_accents(st["name"].lower()):
                return st
            if any(a in key or key in a for a in st.get("aliases", [])):
                return st
        return None

    @classmethod
    def plan(
        cls,
        world_id: str = "hpc",
        start: Any = "origin",
        goal: Any = "library",
        dynamic_obstacles: Optional[List[Dict[str, Any]]] = None,
        v_max: float = 0.22,
        a_max: float = 0.45,
    ) -> Dict[str, Any]:
        """Run 8-connected Octile A* + Line-of-Sight smoothing + DWA kinematic safety evaluation."""
        t0 = time.perf_counter()
        wid = "vietnam" if str(world_id or "").lower() in ("vietnam", "vn", "heritage") else "hpc"
        cfg = WORLD_MAPS[wid]

        st_obj = cls.resolve_station(wid, start) or cfg["stations"][0]
        gl_obj = cls.resolve_station(wid, goal) or cfg["stations"][min(2, len(cfg["stations"]) - 1)]

        cols, rows, grid, all_obs = cls._build_occupancy_grid(cfg, dynamic_obstacles)
        sgx, sgy = cls._world_to_grid(st_obj["x"], st_obj["y"], cfg, cols, rows)
        ggx, ggy = cls._world_to_grid(gl_obj["x"], gl_obj["y"], cfg, cols, rows)

        sgx, sgy = cls._nearest_free_cell(sgx, sgy, grid, cols, rows)
        ggx, ggy = cls._nearest_free_cell(ggx, ggy, grid, cols, rows)

        # Standard A* with binary min-heap
        open_heap: List[Tuple[float, float, int, int]] = []
        heapq.heappush(open_heap, (cls._octile_h(sgx, sgy, ggx, ggy), 0.0, sgx, sgy))
        g_score: Dict[Tuple[int, int], float] = {(sgx, sgy): 0.0}
        came_from: Dict[Tuple[int, int], Tuple[int, int]] = {}
        closed: set = set()
        nodes_expanded = 0

        neighbors = (
            (1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, SQRT2), (1, -1, SQRT2), (-1, 1, SQRT2), (-1, -1, SQRT2),
        )

        found = False
        while open_heap:
            _f, cur_g, cx, cy = heapq.heappop(open_heap)
            if (cx, cy) in closed:
                continue
            closed.add((cx, cy))
            nodes_expanded += 1
            if cx == ggx and cy == ggy:
                found = True
                break

            for dx, dy, step_cost in neighbors:
                nx, ny = cx + dx, cy + dy
                if not (0 <= nx < cols and 0 <= ny < rows) or grid[ny][nx]:
                    continue
                if dx != 0 and dy != 0:
                    # Corner-cutting prevention
                    if grid[cy][nx] or grid[ny][cx]:
                        continue
                if (nx, ny) in closed:
                    continue
                tentative_g = cur_g + step_cost
                if tentative_g < g_score.get((nx, ny), float("inf")):
                    came_from[(nx, ny)] = (cx, cy)
                    g_score[(nx, ny)] = tentative_g
                    f_val = tentative_g + cls._octile_h(nx, ny, ggx, ggy)
                    heapq.heappush(open_heap, (f_val, tentative_g, nx, ny))

        plan_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        straight_m = round(math.hypot(gl_obj["x"] - st_obj["x"], gl_obj["y"] - st_obj["y"]), 3)
        try:
            raw_v = float(v_max)
            safe_v = max(0.08, min(1.0, raw_v)) if math.isfinite(raw_v) else 0.22
        except (TypeError, ValueError):
            safe_v = 0.22
        try:
            raw_a = float(a_max)
            safe_a = max(0.15, min(2.0, raw_a)) if math.isfinite(raw_a) else 0.45
        except (TypeError, ValueError):
            safe_a = 0.45
        dwa_stop_m = round((safe_v * safe_v) / (2.0 * safe_a), 3)

        if not found:
            return {
                "success": False,
                "reachable": False,
                "world": wid,
                "world_name": cfg["name_vi"],
                "algorithm": "A* (8-Connected Octile + Line-of-Sight)",
                "start": st_obj,
                "goal": gl_obj,
                "obstacles": all_obs,
                "waypoints": [],
                "raw_waypoints": [],
                "nodes_expanded": nodes_expanded,
                "planning_time_ms": plan_ms,
                "straight_line_m": straight_m,
                "dwa_stopping_distance_m": dwa_stop_m,
                "message": "Không tìm thấy đường đi an toàn do vật cản chặn kín lối đi.",
            }

        raw_cells: List[Tuple[int, int]] = []
        cur = (ggx, ggy)
        while cur in came_from:
            raw_cells.append(cur)
            cur = came_from[cur]
        raw_cells.append((sgx, sgy))
        raw_cells.reverse()

        smooth_cells = cls._smooth_grid_path(raw_cells, grid, cols, rows)
        raw_pts = [{"x": cls._grid_to_world(gx, gy, cfg)[0], "y": cls._grid_to_world(gx, gy, cfg)[1]} for gx, gy in raw_cells]
        smooth_pts = [{"x": cls._grid_to_world(gx, gy, cfg)[0], "y": cls._grid_to_world(gx, gy, cfg)[1]} for gx, gy in smooth_cells]
        # Snap exact start/goal endpoints
        if smooth_pts:
            smooth_pts[0] = {"x": round(st_obj["x"], 3), "y": round(st_obj["y"], 3)}
            smooth_pts[-1] = {"x": round(gl_obj["x"], 3), "y": round(gl_obj["y"], 3)}

        raw_len = round(cls._polyline_length_m(raw_pts), 3)
        smooth_len = round(cls._polyline_length_m(smooth_pts), 3)
        turns = max(0, len(smooth_pts) - 2)
        est_sec = round((smooth_len / safe_v) + turns * 1.15, 1)
        opt_ratio = round(smooth_len / max(0.01, straight_m), 3) if straight_m > 0.05 else 1.0
        min_clear = cls._min_obstacle_clearance_m(smooth_pts, all_obs, cfg["robot_radius_m"])

        return {
            "success": True,
            "reachable": True,
            "world": wid,
            "world_name": cfg["name_vi"],
            "algorithm": "A* (8-Connected Octile + Line-of-Sight Smoothing)",
            "grid_size": {"cols": cols, "rows": rows, "resolution_m": cfg["resolution"]},
            "bounds": {"x_min": cfg["x_min"], "x_max": cfg["x_max"], "y_min": cfg["y_min"], "y_max": cfg["y_max"]},
            "start": st_obj,
            "goal": gl_obj,
            "obstacles": all_obs,
            "stations": cfg["stations"],
            "raw_waypoints": raw_pts,
            "waypoints": smooth_pts,
            "metrics": {
                "nodes_expanded": nodes_expanded,
                "raw_nodes": len(raw_pts),
                "smoothed_waypoints": len(smooth_pts),
                "raw_length_m": raw_len,
                "smoothed_length_m": smooth_len,
                "straight_line_m": straight_m,
                "path_optimality_ratio": opt_ratio,
                "smoothing_reduction_pct": round(max(0.0, (1.0 - len(smooth_pts) / max(1, len(raw_pts))) * 100.0), 1),
                "estimated_duration_s": est_sec,
                "v_max_mps": safe_v,
                "dwa_stopping_distance_m": dwa_stop_m,
                "min_clearance_m": min_clear,
                "dwa_safety_ok": min_clear >= dwa_stop_m * 0.5,
                "planning_time_ms": plan_ms,
            },
        }

    @classmethod
    def try_handle_voice(cls, user_text: str) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        m = cls.VOICE_PLAN_RE.search(raw)
        if not m:
            return None
        from_txt = m.group(1).strip()
        to_txt = m.group(2).strip()
        low_no = strip_accents(raw.lower())
        world = "vietnam" if any(k in low_no for k in ("van mieu", "khue van cac", "chua mot cot", "ho guom", "hoi an", "di san", "ngo mon")) else "hpc"
        st = cls.resolve_station(world, from_txt)
        gl = cls.resolve_station(world, to_txt)
        if not st or not gl:
            return None
        res = cls.plan(world_id=world, start=st["id"], goal=gl["id"])
        if not res.get("reachable"):
            return {
                "intent": "astar_path_blocked",
                "source": "astar_path_planner",
                "expression": "ALERT",
                "text": f"Thuật toán A* không tìm thấy đường đi an toàn từ {st['name']} đến {gl['name']} do vật cản chặn lối.",
                "action": {"type": "ASTAR_PATH_PLAN", "plan": res, "source": "astar_path_planner"},
            }
        met = res["metrics"]
        txt = (
            f"Đã lập quỹ đạo tối ưu bằng thuật toán A* từ {st['name']} đến {gl['name']} ({res['world_name']}):\n"
            f"- Chiều dài quỹ đạo sau làm mượt: {met['smoothed_length_m']} m (tối ưu {met['path_optimality_ratio']}x đường chim bay {met['straight_line_m']} m)\n"
            f"- Nút duyệt A*: {met['nodes_expanded']} nút trong {met['planning_time_ms']} ms -> rút gọn còn {met['smoothed_waypoints']} điểm mốc điều hướng\n"
            f"- Thời gian di chuyển dự kiến: {met['estimated_duration_s']} giây (v_max={met['v_max_mps']} m/s, quãng phanh DWA={met['dwa_stopping_distance_m']} m)."
        )
        return {
            "intent": "astar_path_planned",
            "source": "astar_path_planner",
            "expression": "FOCUSED",
            "text": txt,
            "sim3d_action": {"type": "nav_goal", "id": gl["id"], "name": gl["name"], "x": gl["x"], "y": gl["y"]},
            "action": {"type": "ASTAR_PATH_PLAN", "plan": res, "source": "astar_path_planner"},
        }
