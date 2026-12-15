#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/kinematics_twin.py
LUMI THESIS CORE v13.0 — Closed-Loop Differential-Drive PID Trajectory Digital Twin & Energy Model:
  * 20 Hz discrete-time unicycle / differential-drive physics (L=0.287m, r_w=0.033m, m=8.5kg)
  * Coupled Linear + Angular PID Controller with anti-windup & acceleration slew-rate limiting
  * Exact Cross-Track Error (CTE RMS & Max), Wheel RPM, Electrical Power (W) & Battery Wh Drop
  * Seamless chaining with AStarPathPlanner waypoints + voice simulation trigger
"""
from __future__ import annotations

import math
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from lumi_os.ai.language import strip_accents
from lumi_os.ai.path_planner import AStarPathPlanner

WHEELBASE_M = 0.287       # Distance between left & right drive wheels (m)
WHEEL_RADIUS_M = 0.033    # Drive wheel radius (m)
ROBOT_MASS_KG = 8.5       # Full LUMI service robot mass (kg)
GRAVITY_MPS2 = 9.81
ROLLING_COEFF = 0.025     # Indoor tile / polished floor rolling friction
MOTOR_EFFICIENCY = 0.72   # Combined gearbox + BLDC/DC driver efficiency
BASE_COMPUTE_WATTS = 14.5 # Onboard SBC + LiDAR + LCD + audio idle draw
BATTERY_CAPACITY_WH = 60.0 # 12V 5000mAh LiFePO4 pack


def _safe_num(val: Any, default: float, lo: float, hi: float) -> float:
    try:
        v = float(val)
        if not math.isfinite(v):
            return default
        return max(lo, min(hi, v))
    except (TypeError, ValueError):
        return default


def _wrap_angle(rad: float) -> float:
    while rad > math.pi:
        rad -= 2.0 * math.pi
    while rad < -math.pi:
        rad += 2.0 * math.pi
    return rad


def _point_to_segment_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx = bx - ax
    dy = by - ay
    seg_sq = dx * dx + dy * dy
    if seg_sq <= 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_sq))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


class KinematicsDigitalTwin:
    """Closed-loop PID differential-drive trajectory & battery-energy simulator."""

    VOICE_SIM_RE = re.compile(
        r"(?:mô phỏng|mo phong|chạy thử|chay thu|simulate|test)\s+(?:pid|động học|dong hoc|quỹ đạo|quy dao|digital twin)"
        r".*?(?:từ|tu|from)\s+(.+?)\s+(?:đến|den|tới|toi|to)\s+(.+)$",
        re.IGNORECASE,
    )

    @classmethod
    def simulate_waypoints(
        cls,
        waypoints: List[Dict[str, float]],
        *,
        v_max: float = 0.26,
        w_max: float = 1.4,
        kp_v: float = 1.10,
        ki_v: float = 0.04,
        kd_v: float = 0.12,
        kp_w: float = 2.60,
        ki_w: float = 0.05,
        kd_w: float = 0.24,
        dt: float = 0.05,
        max_sim_s: float = 90.0,
    ) -> Dict[str, Any]:
        """Run 20Hz closed-loop differential-drive PID simulation along reference waypoints."""
        t0 = time.perf_counter()
        if not waypoints or len(waypoints) < 2:
            return {
                "success": False,
                "error": "Cần tối thiểu 2 điểm mốc (waypoints) để chạy mô phỏng PID.",
            }

        clean_wps: List[Tuple[float, float]] = []
        for wp in waypoints:
            try:
                wx = float(wp.get("x", 0.0))
                wy = float(wp.get("y", 0.0))
                if math.isfinite(wx) and math.isfinite(wy):
                    clean_wps.append((wx, wy))
            except (AttributeError, TypeError, ValueError):
                continue
        if len(clean_wps) < 2:
            return {"success": False, "error": "Danh sách tọa độ waypoints không hợp lệ."}

        v_lim = _safe_num(v_max, 0.26, 0.08, 1.0)
        w_lim = _safe_num(w_max, 1.4, 0.4, 3.2)
        kp_v = _safe_num(kp_v, 1.10, 0.1, 8.0)
        ki_v = _safe_num(ki_v, 0.04, 0.0, 2.0)
        kd_v = _safe_num(kd_v, 0.12, 0.0, 3.0)
        kp_w = _safe_num(kp_w, 2.60, 0.2, 10.0)
        ki_w = _safe_num(ki_w, 0.05, 0.0, 2.0)
        kd_w = _safe_num(kd_w, 0.24, 0.0, 3.0)
        dt_s = _safe_num(dt, 0.05, 0.02, 0.1)
        max_steps = int(_safe_num(max_sim_s, 90.0, 5.0, 180.0) / dt_s)

        # Initial robot pose aligned gently off-axis (+8 deg perturbation) to demonstrate real PID damping
        x, y = clean_wps[0]
        init_heading = math.atan2(clean_wps[1][1] - y, clean_wps[1][0] - x)
        theta = _wrap_angle(init_heading + math.radians(8.0))
        v_cur = 0.0
        w_cur = 0.0

        a_lin_max = 0.45  # m/s^2
        a_ang_max = 2.00  # rad/s^2

        wp_idx = 1
        int_v = 0.0
        prev_err_v = 0.0
        int_w = 0.0
        prev_err_w = 0.0

        total_dist_m = 0.0
        total_energy_wh = 0.0
        peak_rpm = 0.0
        peak_power_w = BASE_COMPUTE_WATTS
        cte_sq_sum = 0.0
        cte_max = 0.0
        heading_err_abs_sum = 0.0
        converged = False

        raw_trace: List[Dict[str, float]] = []

        for step in range(max_steps):
            t_sim = step * dt_s
            tx, ty = clean_wps[wp_idx]
            dist_to_wp = math.hypot(tx - x, ty - y)

            # Advance active segment when within arrival radius
            is_final = (wp_idx == len(clean_wps) - 1)
            if not is_final and dist_to_wp <= 0.18:
                wp_idx += 1
                tx, ty = clean_wps[wp_idx]
                dist_to_wp = math.hypot(tx - x, ty - y)
                is_final = (wp_idx == len(clean_wps) - 1)

            if is_final and dist_to_wp <= 0.10:
                converged = True
                raw_trace.append({
                    "t": round(t_sim, 2), "x": round(x, 3), "y": round(y, 3),
                    "theta_deg": round(math.degrees(theta), 1),
                    "v": 0.0, "w": 0.0, "rpm_l": 0.0, "rpm_r": 0.0,
                    "cte_m": round(dist_to_wp, 4), "power_w": round(BASE_COMPUTE_WATTS, 2),
                })
                break

            desired_theta = math.atan2(ty - y, tx - x)
            err_w = _wrap_angle(desired_theta - theta)

            # Angular PID with anti-windup
            int_w = max(-1.2, min(1.2, int_w + err_w * dt_s))
            der_w = (err_w - prev_err_w) / dt_s
            prev_err_w = err_w
            w_cmd = kp_w * err_w + ki_w * int_w + kd_w * der_w
            w_cmd = max(-w_lim, min(w_lim, w_cmd))

            # Linear PID modulated by heading alignment (slow down smoothly on sharp turns)
            heading_scale = max(0.15, math.cos(min(math.pi * 0.48, abs(err_w))))
            err_v = dist_to_wp * heading_scale
            int_v = max(-1.5, min(1.5, int_v + err_v * dt_s))
            der_v = (err_v - prev_err_v) / dt_s
            prev_err_v = err_v
            v_cmd = kp_v * err_v + ki_v * int_v + kd_v * der_v
            v_cmd = max(0.0, min(v_lim, v_cmd))

            # Apply physical motor slew-rate limits
            dv_max = a_lin_max * dt_s
            dw_max = a_ang_max * dt_s
            v_next = v_cur + max(-dv_max, min(dv_max, v_cmd - v_cur))
            w_next = w_cur + max(-dw_max, min(dw_max, w_cmd - w_cur))
            accel_lin = (v_next - v_cur) / dt_s
            v_cur, w_cur = v_next, w_next

            # Differential-drive kinematics integration (RK2 midpoint)
            mid_theta = theta + 0.5 * w_cur * dt_s
            nx = x + v_cur * math.cos(mid_theta) * dt_s
            ny = y + v_cur * math.sin(mid_theta) * dt_s
            ntheta = _wrap_angle(theta + w_cur * dt_s)

            step_dist = math.hypot(nx - x, ny - y)
            total_dist_m += step_dist
            x, y, theta = nx, ny, ntheta

            # Wheel velocities & RPM
            v_l = v_cur - 0.5 * w_cur * WHEELBASE_M
            v_r = v_cur + 0.5 * w_cur * WHEELBASE_M
            rpm_l = (v_l / (2.0 * math.pi * WHEEL_RADIUS_M)) * 60.0
            rpm_r = (v_r / (2.0 * math.pi * WHEEL_RADIUS_M)) * 60.0
            peak_rpm = max(peak_rpm, abs(rpm_l), abs(rpm_r))

            # Cross-track error to current reference segment
            seg_a = clean_wps[wp_idx - 1]
            seg_b = clean_wps[wp_idx]
            cte = _point_to_segment_dist(x, y, seg_a[0], seg_a[1], seg_b[0], seg_b[1])
            cte_sq_sum += cte * cte
            if cte > cte_max:
                cte_max = cte
            heading_err_abs_sum += abs(math.degrees(err_w))

            # Electrical power model (rolling friction + inertial acceleration + rotational torque + compute idle)
            f_roll = ROLLING_COEFF * ROBOT_MASS_KG * GRAVITY_MPS2
            f_accel = max(0.0, ROBOT_MASS_KG * accel_lin)
            p_mech = (f_roll + f_accel) * abs(v_cur) + 0.35 * abs(w_cur)
            p_elec = BASE_COMPUTE_WATTS + (p_mech / MOTOR_EFFICIENCY)
            peak_power_w = max(peak_power_w, p_elec)
            total_energy_wh += (p_elec * dt_s) / 3600.0

            raw_trace.append({
                "t": round(t_sim, 2),
                "x": round(x, 3),
                "y": round(y, 3),
                "theta_deg": round(math.degrees(theta), 1),
                "v": round(v_cur, 3),
                "w": round(w_cur, 3),
                "rpm_l": round(rpm_l, 1),
                "rpm_r": round(rpm_r, 1),
                "cte_m": round(cte, 4),
                "power_w": round(p_elec, 2),
            })

        n_steps = max(1, len(raw_trace))
        duration_s = round(raw_trace[-1]["t"] if raw_trace else 0.0, 2)
        cte_rms = round(math.sqrt(cte_sq_sum / n_steps), 4)
        final_err = round(math.hypot(clean_wps[-1][0] - x, clean_wps[-1][1] - y), 3)
        bat_drop_pct = round((total_energy_wh / BATTERY_CAPACITY_WH) * 100.0, 3)
        wh_per_m = total_energy_wh / max(0.1, total_dist_m)
        est_range_km = round((BATTERY_CAPACITY_WH / max(1e-5, wh_per_m)) / 1000.0, 2)

        if converged and cte_rms <= 0.06:
            stability = "Xuất sắc (Hội tụ êm)"
        elif converged and cte_rms <= 0.14:
            stability = "Ổn định (Đạt chuẩn Nav2)"
        elif converged:
            stability = "Dao động nhẹ (Cần tăng Kd)"
        else:
            stability = "Chưa hội tụ trong thời gian mô phỏng"

        # Downsample trace cleanly to <= 90 points preserving endpoints
        if len(raw_trace) > 90:
            stride = max(1, len(raw_trace) // 88)
            trace = raw_trace[::stride]
            if trace[-1] != raw_trace[-1]:
                trace.append(raw_trace[-1])
        else:
            trace = raw_trace

        return {
            "success": True,
            "converged": converged,
            "stability_grade": stability,
            "pid_gains": {
                "kp_v": kp_v, "ki_v": ki_v, "kd_v": kd_v,
                "kp_w": kp_w, "ki_w": ki_w, "kd_w": kd_w,
                "v_max": v_lim, "w_max": w_lim,
            },
            "robot_params": {
                "wheelbase_m": WHEELBASE_M,
                "wheel_radius_m": WHEEL_RADIUS_M,
                "mass_kg": ROBOT_MASS_KG,
                "battery_wh": BATTERY_CAPACITY_WH,
                "sample_rate_hz": round(1.0 / dt_s, 1),
            },
            "metrics": {
                "duration_s": duration_s,
                "total_distance_m": round(total_dist_m, 3),
                "final_error_m": final_err,
                "cte_rms_m": cte_rms,
                "cte_max_m": round(cte_max, 4),
                "mean_heading_err_deg": round(heading_err_abs_sum / n_steps, 2),
                "peak_wheel_rpm": round(peak_rpm, 1),
                "peak_power_w": round(peak_power_w, 2),
                "total_energy_wh": round(total_energy_wh, 4),
                "battery_drop_pct": bat_drop_pct,
                "estimated_range_km": est_range_km,
                "sim_compute_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            },
            "trace": trace,
        }

    @classmethod
    def plan_and_simulate(
        cls,
        world_id: str = "hpc",
        start: Any = "origin",
        goal: Any = "library",
        dynamic_obstacles: Optional[List[Dict[str, Any]]] = None,
        **pid_kwargs: Any,
    ) -> Dict[str, Any]:
        plan = AStarPathPlanner.plan(
            world_id=world_id, start=start, goal=goal, dynamic_obstacles=dynamic_obstacles
        )
        if not plan.get("reachable"):
            return {"success": False, "reachable": False, "plan": plan, "error": plan.get("message", "Không có đường đi khả thi.")}
        sim = cls.simulate_waypoints(plan["waypoints"], **pid_kwargs)
        return {
            "success": bool(sim.get("success")),
            "reachable": True,
            "world": plan["world"],
            "world_name": plan["world_name"],
            "start": plan["start"],
            "goal": plan["goal"],
            "bounds": plan["bounds"],
            "obstacles": plan["obstacles"],
            "stations": plan["stations"],
            "reference_waypoints": plan["waypoints"],
            "astar_metrics": plan["metrics"],
            **sim,
        }

    @classmethod
    def try_handle_voice(cls, user_text: str) -> Optional[Dict[str, Any]]:
        raw = str(user_text or "").strip()
        m = cls.VOICE_SIM_RE.search(raw)
        if not m:
            return None
        from_txt = m.group(1).strip()
        to_txt = m.group(2).strip()
        low_no = strip_accents(raw.lower())
        world = "vietnam" if any(k in low_no for k in ("van mieu", "khue van cac", "chua mot cot", "ho guom", "hoi an", "di san")) else "hpc"
        st = AStarPathPlanner.resolve_station(world, from_txt)
        gl = AStarPathPlanner.resolve_station(world, to_txt)
        if not st or not gl:
            return None
        res = cls.plan_and_simulate(world_id=world, start=st["id"], goal=gl["id"])
        if not res.get("success"):
            return None
        met = res["metrics"]
        txt = (
            f"Đã hoàn tất mô phỏng Digital Twin PID 20Hz bám quỹ đạo A* từ {st['name']} tới {gl['name']}:\n"
            f"- Trạng thái điều khiển: {res['stability_grade']} (sai số đích {met['final_error_m']} m)\n"
            f"- Sai số bám đường (CTE RMS / Max): {met['cte_rms_m']} m / {met['cte_max_m']} m\n"
            f"- Tốc độ bánh đỉnh: {met['peak_wheel_rpm']} RPM | Thời gian hành trình: {met['duration_s']} giây\n"
            f"- Năng lượng tiêu thụ: {met['total_energy_wh']} Wh ({met['battery_drop_pct']}% pin 60Wh, tầm hoạt động ~{met['estimated_range_km']} km)."
        )
        return {
            "intent": "kinematics_pid_simulated",
            "source": "kinematics_digital_twin",
            "expression": "FOCUSED",
            "text": txt,
            "action": {"type": "PID_DIGITAL_TWIN", "metrics": met, "stability": res["stability_grade"], "source": "kinematics_digital_twin"},
        }
