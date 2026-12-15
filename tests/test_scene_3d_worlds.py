"""End-to-end integrity & 1-to-1 sync tests for all 10 Scenic 3D Gazebo Fortress Worlds."""
import json
import math
import os
import re
import threading
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer

import pytest

os.environ["LUMI_DISABLE_PREWARM"] = "1"
os.environ["LUMI_DISABLE_RATE_LIMIT"] = "1"
os.environ["LUMI_DISABLE_SIM3D_AUTO_RELAUNCH"] = "1"

import lumi_os.server.app as app_srv  # noqa: E402
from lumi_os.server.scene_worlds_3d import (  # noqa: E402
    ALL_SCENE_3D_IDS,
    DARK_SCENE_IDS,
    LIGHT_SCENE_IDS,
    SCENE_3D_WORLDS,
    WORLDS_DIR,
    get_world_objects_list,
    get_world_sdf_path,
    get_world_stations_list,
    normalize_world_id,
)
from lumi_os.server.sim3d_bridge import (  # noqa: E402
    build_sim3d_command,
    get_world_stations,
    switch_sim3d_world,
)


def _http_req(url, method="GET", body=None, headers=None):
    hdrs = dict(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as he:
        return he.code, json.loads(he.read().decode("utf-8"))


def test_all_10_web_scenes_map_1_to_1_with_3d_worlds():
    assert tuple(app_srv.VALID_LIGHT_SCENES) == LIGHT_SCENE_IDS
    assert tuple(app_srv.VALID_DARK_SCENES) == DARK_SCENE_IDS
    assert tuple(app_srv.VALID_SCENES) == ALL_SCENE_3D_IDS
    assert len(ALL_SCENE_3D_IDS) == 10
    for sid in ALL_SCENE_3D_IDS:
        assert sid in SCENE_3D_WORLDS
        assert normalize_world_id(sid) == sid
        cmd = build_sim3d_command(engine="gazebo", world=sid)
        assert "--world" in cmd and sid in cmd
    # Legacy worlds stay backward compatible
    assert normalize_world_id("vietnam") == "vietnam"
    assert normalize_world_id("hpc") == "hpc"


@pytest.mark.parametrize("scene_id", ALL_SCENE_3D_IDS)
def test_each_scenic_sdf_world_is_valid_offline_and_complete(scene_id):
    sdf_path = get_world_sdf_path(scene_id)
    assert os.path.isfile(sdf_path), f"Missing SDF world: {sdf_path}"
    raw_xml = open(sdf_path, "r", encoding="utf-8").read()

    # 100% offline autonomy: zero remote Gazebo Fuel or external CDN links
    assert "fuel.gazebosim.org" not in raw_xml.lower()
    assert "http://" not in raw_xml.lower()
    assert "https://" not in raw_xml.lower()

    root = ET.fromstring(raw_xml)
    assert root.tag == "sdf"
    assert root.attrib.get("version") == "1.8"
    world = root.find("world")
    assert world is not None

    # Required Gazebo Fortress systems
    plugin_files = {p.attrib.get("filename", "") for p in world.findall("plugin")}
    for req in (
        "ignition-gazebo-physics-system",
        "ignition-gazebo-user-commands-system",
        "ignition-gazebo-scene-broadcaster-system",
        "ignition-gazebo-sensors-system",
        "ignition-gazebo-imu-system",
    ):
        assert req in plugin_files, f"Missing plugin {req} in {scene_id}"

    # Robot LUMI model with LiDAR, Camera, IMU, DiffDrive & 12 expressive joints
    robot_model = world.find("./model[@name='robot_lumi']")
    assert robot_model is not None, f"Missing robot_lumi in {scene_id}"
    assert "/cmd_vel" in raw_xml and "/odom" in raw_xml and "/scan" in raw_xml and "/camera/image_raw" in raw_xml
    assert raw_xml.count("ignition-gazebo-joint-position-controller-system") == 12

    # Every referenced mesh URI, MTL, and PNG texture must physically exist on disk
    mesh_uris = [el.text.strip() for el in world.findall(".//mesh/uri") if el.text]
    assert len(mesh_uris) >= 6, f"Expected rich sculpted 3D landmarks in {scene_id}"
    for uri in mesh_uris:
        mesh_abs = os.path.normpath(os.path.join(WORLDS_DIR, uri))
        assert os.path.isfile(mesh_abs), f"Missing OBJ mesh {uri} -> {mesh_abs} in {scene_id}"
        obj_txt = open(mesh_abs, "r", encoding="utf-8", errors="replace").read()
        m_mtl = re.search(r"^mtllib\s+(\S+)", obj_txt, flags=re.MULTILINE)
        assert m_mtl, f"Missing mtllib in {mesh_abs}"
        mtl_abs = os.path.normpath(os.path.join(os.path.dirname(mesh_abs), m_mtl.group(1)))
        assert os.path.isfile(mtl_abs), f"Missing MTL {mtl_abs}"
        mtl_txt = open(mtl_abs, "r", encoding="utf-8", errors="replace").read()
        for tex_rel in re.findall(r"^map_Kd\s+(\S+)", mtl_txt, flags=re.MULTILINE):
            tex_abs = os.path.normpath(os.path.join(os.path.dirname(mtl_abs), tex_rel))
            assert os.path.isfile(tex_abs), f"Missing texture {tex_rel} -> {tex_abs}"

    # Stations & objects integrity + unobstructed central spawn (0, 0)
    stations = get_world_stations_list(scene_id)
    objects = get_world_objects_list(scene_id)
    assert len(stations) >= 5
    assert len(objects) >= 5
    for st in stations:
        assert abs(float(st["x"])) <= 5.5 and abs(float(st["y"])) <= 5.5
    for obj in objects:
        clearance = math.hypot(float(obj["x"]), float(obj["y"])) - float(obj["radius"])
        assert clearance >= 1.4, f"Object {obj['id']} too close to Robot LUMI spawn (0,0) in {scene_id}"


def test_mid_autumn_and_hoian_3d_lighting_distinct_palettes():
    def _parse_rgb(scene_id, tag):
        root = ET.parse(get_world_sdf_path(scene_id)).getroot()
        vals = [float(x) for x in root.find(f".//scene/{tag}").text.split()[:3]]
        return vals

    ma_amb = _parse_rgb("mid-autumn-night", "ambient")
    ma_bg = _parse_rgb("mid-autumn-night", "background")
    ha_amb = _parse_rgb("hoian-lanterns", "ambient")
    ha_bg = _parse_rgb("hoian-lanterns", "background")

    # Mid-Autumn must be fiery golden-orange-crimson (Red strongly dominates Blue)
    assert ma_amb[0] > ma_amb[2] + 0.20
    assert ma_bg[0] > ma_bg[2] + 0.15
    # Hoi An must be cool Blue-Hour Indigo-Teal (Blue strongly dominates Red)
    assert ha_amb[2] > ha_amb[0] + 0.14
    assert ha_bg[2] > ha_bg[0] + 0.08


def test_post_config_scene_automatically_syncs_3d_world():
    orig_cfg = app_srv.load_scene_config()
    orig_env = os.environ.get("LUMI_GAZEBO_WORLD")

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), app_srv.Handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"
    hdrs = {"X-Robot-Token": app_srv.get_active_admin_token()}

    try:
        for sid, expected_station_sub in (
            ("mid-autumn-night", "Đèn Ông Sao"),
            ("hoian-lanterns", "Chùa Cầu"),
            ("aurora-borealis", "Cực Quang"),
            ("halong-breeze", "Hòn Trống Mái"),
            ("milky-galaxy", "Đài Thiên Văn"),
        ):
            code, res = _http_req(
                base + "/api/config/scene",
                method="POST",
                body={"scene": {"scene_id": sid, "auto_schedule": False}, "sync_3d": False},
                headers=hdrs,
            )
            assert code == 200 and res["success"] is True
            assert res["scene"]["scene_id"] == sid
            sync = res.get("sim3d_sync") or {}
            assert sync.get("world") == sid
            assert sync.get("sdf_file") == f"scene_{sid}.sdf"
            st_names = " ".join(s["name"] for s in (sync.get("stations") or []))
            assert expected_station_sub in st_names

            g_code, g_res = _http_req(base + "/api/config/scene")
            assert g_code == 200
            assert g_res["sim3d_world"]["world"] == sid
            assert g_res["sim3d_world"]["sdf_file"] == f"scene_{sid}.sdf"

        # Switching via sim3d_bridge directly also works for all 10 scenic IDs
        sw = switch_sim3d_world("spring-blossom", relaunch=False)
        assert sw["success"] is True and sw["world"] == "spring-blossom"
        assert len(get_world_stations("spring-blossom")) == 5
    finally:
        app_srv.save_scene_config(orig_cfg)
        if orig_env is None:
            os.environ.pop("LUMI_GAZEBO_WORLD", None)
        else:
            os.environ["LUMI_GAZEBO_WORLD"] = orig_env
        httpd.shutdown()
        httpd.server_close()
