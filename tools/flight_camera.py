# SPDX-License-Identifier: MIT
"""Open a Blender copy of the flight timeline in memory. Never saves a file."""
from pathlib import Path
import sys

import bpy
from mathutils import Matrix
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from flight import pose, FPS, FRAMES


def keys(owner, path, values):
    """Populate the curves in the camera's own action slot, once per frame."""
    owner.keyframe_insert(data_path=path, frame=1)
    anim = owner.animation_data
    strip = anim.action.layers[0].strips[0]
    bag = strip.channelbag(anim.action_slot)
    for k, channel in enumerate(values.T):
        curve = bag.fcurves.find(path, index=k)
        points = curve.keyframe_points
        points.add(len(channel)-1)
        table = np.column_stack([np.arange(1, 1+len(channel)), channel])
        points.foreach_set("co", table.astype('f4').ravel())
        for key in points:
            key.interpolation = 'LINEAR'
        curve.update()


def install(scene):
    title = '航拍｜风从锦绣来'
    if not any(o.get("shot") == "plan" for o in scene.objects):
        raise ValueError("Open the HFUU campus scene first.")
    if scene.objects.get(title):
        raise RuntimeError("The flight camera is already installed.")
    if any(marker.camera for marker in scene.timeline_markers):
        raise RuntimeError("Camera markers would override the flight path.")
    optics = bpy.data.cameras.new(title)
    optics.clip_start = .25
    optics.clip_end = 7500.
    optics.sensor_fit = "HORIZONTAL"
    optics.sensor_width = 36
    cam = bpy.data.objects.new(title, optics)
    cam.rotation_mode = "QUATERNION"
    cam["shot"] = "flight"
    collection = next((c for c in scene.collection.children if c.name.startswith('91')), scene.collection)
    collection.objects.link(cam)
    xyz, rot, mm = [], [], []
    for frame in range(FRAMES):
        eye, basis, lens = pose(frame / FPS)
        basis[2] *= -1
        q = Matrix(basis.T.tolist()).to_quaternion()
        if rot and q.dot(rot[-1]) < 0:
            q.negate()
        xyz.append(eye)
        rot.append(q)
        mm.append(lens)
    keys(cam, "location", np.asarray(xyz))
    keys(cam, "rotation_quaternion", np.asarray([list(q) for q in rot]))
    keys(optics, "lens", np.asarray(mm)[:, None])
    scene.render.fps = FPS
    scene.render.fps_base = 1
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.frame_start = 1
    scene.frame_end = FRAMES
    scene.use_preview_range = False
    scene.camera = cam
    for f in (1, 301, 1450, 3322, 4790, FRAMES):
        scene.frame_set(f)
        eye, basis, lens = pose((f-1)/FPS)
        basis[2] *= -1
        world = np.array(cam.matrix_world)
        if (not np.allclose(world[:3, :3], basis.T, atol=.00001) or
                np.linalg.norm(world[:3, 3]-eye) > .001 or abs(optics.lens-lens) > .0001):
            raise RuntimeError(f"Flight camera verification failed at frame {f}.")
    scene.frame_set(1)
    if not bpy.app.background:
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
    print(f"Verified camera in memory. {FRAMES} frames at {FPS} fps. No file saved.")


if __name__ == "__main__":
    install(bpy.context.scene)
