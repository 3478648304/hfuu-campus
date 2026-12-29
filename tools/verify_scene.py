# SPDX-License-Identifier: MIT
"""Read-only checks for a saved, self-contained campus in Blender 5.3."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

import bpy
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))
from tour import S, positions


def require(test, msg):
    if not test:
        raise RuntimeError(msg)


def check_motion(scene, objects):
    # Matrix comparison also catches static parents with animated children.
    first = scene.frame_current
    snapshots = []
    try:
        for frame in (1, 36, 73, 108, 144):
            scene.frame_set(frame)
            matrices = np.array([ob.matrix_world for ob in objects], dtype=float)
            require(np.isfinite(matrices).all(), f"Bad transform at {frame}")
            snapshots.append(matrices)
    finally:
        scene.frame_set(first)
    deltas = np.ptp(np.stack(snapshots), axis=0)
    still = [ob.name for ob, delta in zip(objects, deltas) if delta.max() < 1e-5]
    require(not still, f"No transform change on {still}")


def check_lettering(scene):
    """Compare the actual relief with the tablet source in its reading direction."""
    plates = {
        "south": ("南门 · 合肥大学", (0, -1, 0), 5.49310, .022),
        "north": ("北二门 · 合肥大学", (0, 1, 0), 1.31896, .05),
        "side": ("东门 · 合肥大学", (1, 0, 0), 2.893693, .064),
        "art": ("11 · 艺术楼铜字", (1, 0, 0), 9.912051, .202),
        "canopy": ("52 · 游  泳  馆 · 独立蓝字", (0, 1, 0), 1.024, .121),
    }
    with np.load(ROOT / "data" / "inscriptions.npz", allow_pickle=False) as letters:
        for key, (name, normal, height, depth) in plates.items():
            obj = scene.objects.get(name)
            require(obj and obj.type == "MESH", f"Missing relief {name}")
            mesh = obj.data
            v = letters[key + "_v"].astype(float)
            require(len(mesh.vertices) == len(v), f"Replaced lettering on {name}")
            actual = np.empty(v.size, "f4")
            mesh.vertices.foreach_get("co", actual)
            mat = np.asarray(obj.matrix_local, float)
            pts = actual.reshape(-1, 3) @ mat[:3, :3].T
            pts -= .5 * (pts.min(0) + pts.max(0))
            basis = np.array([np.cross([0., 0., 1.], normal), [0., 0., 1.], normal])
            ref = v.copy()
            ref[:, :2] *= height / np.ptp(v[:, 1])
            ref[:, 2] *= depth
            require(np.allclose(pts @ basis.T, ref, rtol=0., atol=.00025),
                    f"Different letter shape, scale or direction on {name}")
    print("Lettering verified on three gates, the arts building and the swimming hall.")


def main():
    require(bpy.app.background, "Run in background mode.")
    if os.environ.get("BLENDER_TEMP"):
        bpy.context.preferences.filepaths.temporary_directory = os.environ["BLENDER_TEMP"]
    scene = bpy.context.scene
    require(scene.get("项目") and scene.get("作者") == "HFUU Campus Contributors",
            "Missing project name or credit")
    require("CC BY 4.0" in scene.get("模型许可", ""), "Missing model licence")
    require(scene.unit_settings.system == "METRIC" and scene.unit_settings.scale_length == 1,
            "Scene units should be metres")
    require((scene.frame_start, scene.frame_end, scene.render.fps) == (1, 144, 24), "Timeline mismatch")
    require(scene.camera and scene.camera.get("shot"), "No default camera")
    require(len(bpy.data.libraries) == 0, "External library")
    files = list(bpy.utils.blend_paths(absolute=True, packed=False, local=True))
    require(not files, f"Depends on external assets: {files}")
    objects = list(scene.objects)
    expected = {r["id"] for r in json.loads((ROOT / "data" / "layout.json").read_text(encoding="utf-8"))}
    seen = Counter(o["campus_id"] for o in objects if o.get("campus_id"))
    require(seen == Counter(expected), "Unexpected base scene IDs")
    for obj in objects:
        if obj.get("campus_id") in ("a208", "a224"):
            levels = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
            require(min(levels) > .0255 and max(levels) < .028, "Raised north gate markings")
    cams = [o.get("shot") for o in objects if o.type == "CAMERA"]
    require(len(cams) == len(set(cams)) and None not in cams, "Duplicate or unnamed camera")
    other = {"porch", "corner", "east", "gate", "gallery", "eyes", "motto", "plan", "swan", "nibble",
             "southplate", "northstone", "letters"}
    require(({s.key for s in S} | other).issubset(cams), "Missing camera station")
    require(sum(s.count for s in S) == 1920 and len(S) == 24, "Unexpected edit length")
    for s in S:
        for t in (0, .5, 1):
            eye, aim = positions(s, t)
            require((eye-aim).length > .025, f"Bad camera aim: {s.key}")
    hall = scene.objects["52 · 建筑与前场总定位"]
    cat = scene.objects["小猫 · 移动整只猫"]
    require(cat in hall.children_recursive, "Cat detached from the building")
    for i in range(1, 11):
        require(any(c.name.startswith(f"52.{i} ") for c in bpy.data.collections), f"Missing hall group {i}")
    checks = [(r"岩鸽 \d\d", 15), (r"家燕 \d\d", 5), (r"黑天鹅 \d\d", 2), (r"蛱蝶 \d\d", 4)]
    for pattern, count in checks:
        require(sum(bool(re.fullmatch(pattern, o.name)) for o in objects) == count, pattern)
    movers = [o for o in objects if "步速 m/s" in o or o.name.endswith(" · 行进方向")]
    people = json.loads((ROOT / "data" / "students.json").read_text(encoding="utf-8"))
    require(len(movers) == len(people["actors"])+5, f"{len(movers)} student paths")
    animals = [scene.objects[k] for k in ("小猫 · 转头", "松鼠 · 扫尾", "家燕 00",
                                           "黑天鹅 01", "黑天鹅 02", "岩鸽 10", "蛱蝶 00")]
    check_motion(scene, movers + animals)
    check_lettering(scene)
    meshes = {o.data for o in objects if o.type == "MESH"}
    for mesh in meshes:
        xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", xyz)
        require(xyz.size and np.isfinite(xyz).all(), f"Bad mesh {mesh.name}")
        if mesh.polygons:
            mat = np.empty(len(mesh.polygons), dtype=np.int32)
            mesh.polygons.foreach_get("material_index", mat)
            require(mat.max() < len(mesh.materials) and mat.min() >= 0, f"Material: {mesh.name}")
    print(f"{len(objects):,} objects, {len(meshes):,} unique meshes, {len(cams)} cameras, "
          f"{len(movers)} student paths. No external assets.")
    print("Scene checks passed.")


if __name__ == "__main__":
    main()
