# SPDX-License-Identifier: MIT
"""Turn consecutive 1080p flight frames into one silent movie in Blender."""
import argparse
import time
import os
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from flight import FRAMES, FPS
from verify_guide import image_size


def encode(frames, target, count, follow=False):
    if not bpy.app.background:
        raise RuntimeError("Use a fresh background instance of Blender.")
    if target.suffix.lower() != ".mp4" or target.exists():
        raise ValueError("Select a new .mp4 output path.")
    if not 1 <= count <= FRAMES:
        raise ValueError("Invalid frame count.")
    paths = [frames / f"{i:05d}.jpg" for i in range(count)]
    def check(file):
        if image_size(file) != (1920, 1080):
            raise ValueError(f"Expected a 1920 x 1080 frame at {file}")
    if follow:
        check(paths[0])
    else:
        for file in paths:
            check(file)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if os.environ.get("BLENDER_TEMP"):
        bpy.context.preferences.filepaths.temporary_directory = os.environ["BLENDER_TEMP"]
    bpy.context.preferences.system.memory_cache_limit = 512
    scene = bpy.context.scene
    scene.name = "风从锦绣来 · 连续航拍"
    scene.frame_start, scene.frame_end = 1, count
    r = scene.render
    r.fps, r.fps_base = FPS, 1.
    r.resolution_x, r.resolution_y = 1920, 1080
    r.resolution_percentage = 100
    r.use_sequencer = True
    r.use_compositing = False
    r.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    strip = scene.sequence_editor_create().strips.new_image("航拍", str(paths[0]), 1, 1)
    for path in paths[1:]:
        strip.elements.append(path.name)
    strip.right_handle = count + 1
    if len(strip.elements) != count or strip.left_handle != 1 or strip.right_handle != count + 1:
        raise RuntimeError("Image sequence does not match the requested range.")
    scene.frame_set(1)
    target.parent.mkdir(exist_ok=True, parents=True)
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    f = r.ffmpeg
    f.format = "MPEG4"
    f.codec = "H264"
    f.ffmpeg_preset = "GOOD"
    f.gopsize = FPS
    f.use_max_b_frames = True
    f.max_b_frames = 2
    f.constant_rate_factor = "CUSTOM"
    f.custom_constant_rate_factor = 19
    f.audio_codec = "NONE"
    r.filepath = str(target)
    # The renderer publishes each frame with an atomic rename. In follow mode,
    # wait for each frame to arrive before VSE requests it. Require a clean set.
    checked = set()
    failures = []

    def prepare(scene, *unused):
        n = scene.frame_current - 1
        if failures or n in checked or not 0 <= n < count:
            return
        path = paths[n]
        start = time.monotonic()
        try:
            if not path.is_file():
                print("Waiting for frame", n, flush=True)
            while not path.is_file():
                if time.monotonic() - start > 90.:
                    raise TimeoutError(f"Renderer stopped at {n}")
                time.sleep(.08)
            check(path)
            checked.add(n)
        except Exception as error:
            failures.append(str(error))

    if follow:
        prepare(scene)
        bpy.app.handlers.frame_change_pre.append(prepare)
        bpy.app.handlers.render_pre.append(prepare)
    try:
        if 'FINISHED' not in bpy.ops.render.render(animation=True) or not target.is_file():
            raise RuntimeError("Movie encoding did not finish.")
    finally:
        if follow:
            bpy.app.handlers.frame_change_pre.remove(prepare)
            bpy.app.handlers.render_pre.remove(prepare)
    if follow and (len(checked) != count or failures):
        raise RuntimeError(f"Checked {len(checked)} of {count}, {failures}. Discard this test output.")
    print(f"Encoded {count} frames, {FPS} fps, silent.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--count", type=int, default=FRAMES, help="Short test starting from frame 0")
    p.add_argument("--follow", action="store_true", help="Wait for frames from a running flight_gl job")
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    encode(args.frames.resolve(), args.out.resolve(), args.count, args.follow)
