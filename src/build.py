# SPDX-License-Identifier: MIT
"""Build an editable HFUU scene in a NEW background process, without plug-ins."""
import sys
from pathlib import Path
import argparse
import time

import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
SRC=Path(__file__).resolve().parent
sys.path.insert(0,str(SRC))

import shots
import surfaces
import campus
import hall
import groves
import skyline
import forecourt
import birds
import streets
import garden
import students
from geometry import layer, MATERIALS


def clear_file_browser_paths():
    """Do not publish the builder's Documents folder with the Shading workspace."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type != 'FILE_BROWSER' or space.browse_mode != 'FILES':
                    continue
                params = space.params
                if params is None:
                    continue
                # Blender serializes a fixed-size buffer. Clear the old path's tail too.
                if params.directory:
                    params.directory = b'/' * len(params.directory)
                params.directory = b'//'


def open_view(sc):
    target=Vector((-254,-54,3))
    view=Vector((625,-1580,1680))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            s=area.spaces.active
            s.clip_start=.207
            s.clip_end=8800.
            s.overlay.show_floor=False
            s.overlay.show_axis_x=False
            s.overlay.show_axis_y=False
            s.overlay.show_extras=False
            s.overlay.show_relationship_lines=False
            s.shading.type='SOLID'
            s.shading.color_type='MATERIAL'
            s.shading.light='STUDIO'
            s.shading.show_cavity=True
            s.shading.cavity_type='WORLD'
            r=s.region_3d
            r.view_location=target
            r.view_distance=view.length
            r.view_rotation=(-view).to_track_quat('-Z','Y')
            r.view_perspective='PERSP'


def build(fur=True):
    if not bpy.app.background:
        raise RuntimeError('请用独立的 Blender 后台进程构建，避免清空已打开的工程。')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    prefs=bpy.context.preferences.filepaths
    prefs.save_version=0
    import os
    if os.environ.get("BLENDER_TEMP"):
        prefs.temporary_directory=os.environ["BLENDER_TEMP"]
    prefs.file_preview_type='NONE'
    shots.CAMERAS.clear()
    MATERIALS.clear()
    sc=bpy.context.scene
    cameras=shots.setup(sc)
    surfaces.palette()
    zones,items=campus.load_base()
    campus.terrain(zones['context'])
    campus.road_edges(zones['context'])
    campus.signs(zones)
    skyline.build(zones["context"],items)
    shots.campus_cameras(cameras)
    students.students()
    print('Students ready',flush=True)
    animals=layer('09　飞鸟、松鼠与蝴蝶',color=3)
    birds.build(animals)
    garden.build(animals,fur)
    streets.build()
    garden.verges(layer("景观 · 林荫道花境",zones["east"],3))
    shots.bird_cameras(cameras)
    shots.garden_cameras(cameras)
    print('Wildlife ready',flush=True)
    h=hall.Hall(None,hall.LOCATION,fur).build()
    forecourt.parking(h,items)
    shots.hall_cameras(cameras,h.root)
    print('52 ready',flush=True)
    groves.build()
    sc.camera=shots.CAMERAS['phase1']
    sc.render.resolution_x=1920
    sc.render.resolution_y=1080
    sc.frame_set(73)
    sc['项目']='HFUU Campus · 合肥大学校园三维重建'
    sc['作者']='HFUU Campus Contributors'
    sc['模型许可']='CC BY 4.0 · https://creativecommons.org/licenses/by/4.0/'
    sc['说明']='非官方重建。坐标、尺寸、植被、动物行为与内装含视觉推测。'
    sc['范围']='一期和二三期｜含 52 栋'
    sc['镜头']='在 91 集合选择机位，Ctrl + 数字键盘 0 切换。动画为 1–144 帧。'
    sc.render.filepath='//renders/HFUU_'
    t=bpy.data.texts.new('请先读我 · README')
    t.use_fake_user=True
    t.write('\n'.join(sc[k] for k in ('项目','作者','模型许可','说明','范围','镜头'))+
            '\n\n在大纲搜索框输入「小黑猫」「天鹅」「蛱蝶」「松鼠」即可定位。\n'
            '若要查看空池，请同时隐藏 52.7 的视图与渲染。选择 52 总定位可移动整馆。\n'
            '在 01 集合中查看游泳馆。52.8 为黑猫，52.10 为临时车辆。\n'
            '在 91 集合搜索 25｜总平面 可查看两处校区，材质颜色可在实体视图预览。\n'
            'F12 渲染静帧，数字键盘 0 返回透视视图。场景中的部分对象有共享网格。\n'
            '项目与修改说明  https://github.com/3478648304/hfuu-campus\n')
    open_view(sc)
    clear_file_browser_paths()
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    return sc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--light',action='store_true',help='Omit fine fur on the cat and squirrel')
    parser.add_argument('--out',type=Path,help='Destination file, e.g. build/HFUU-Campus.blend')
    parser.add_argument('--replace',action='store_true',help='Allow overwriting the chosen build file')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=args.out or SRC.parent/'build'/'HFUU-Campus.blend'
    out=out.expanduser().resolve()
    if out.suffix.lower()!='.blend':parser.error('Expected a .blend file')
    if out.exists() and not args.replace:parser.error('Output exists. Pick a new location or use --replace.')
    out.parent.mkdir(parents=True,exist_ok=True)
    t=time.perf_counter()
    sc=build(fur=not args.light)
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True):
        raise RuntimeError('Unable to save the scene.')
    print(f'Built {len(sc.objects):,} scene objects, {len(shots.CAMERAS)} cameras, '
          f'{out.stat().st_size/2**20:.1f} MiB in {time.perf_counter()-t:.1f} seconds.',flush=True)


if __name__=='__main__':
    main()
