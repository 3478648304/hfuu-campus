# SPDX-License-Identifier: MIT
"""Extract the campus scene into a temporary, instanced set of GPU buffers.

This cache is disposable. Recreate it after edits to the Blender file.
"""
import os
import sys
import time
import json
import argparse
from pathlib import Path

import numpy as np
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from campus import finish_type


def paint(mat):
    if not mat:
        return (148, 156, 161, 0)
    name = mat.name.removeprefix('校园 / ')
    kind = finish_type(name)
    if name.startswith('树冠 ') or any(w in name for w in ('园林 / 新叶','园林 / 光叶','园林 / 常青','园林 / 绿萝')):
        kind = 'leaves'
    if name == '街区 / 草色远近':
        kind = 'field'
    if name.startswith(('52 / 灰蓝镜面窗','52 / 中空幕墙薄片','入口 / 中空玻璃门','场内高窗','远景 / 玻璃')):
        kind = 'window'
    if name.startswith(('灯 / ','导视 / 反光')):
        kind = 'light'
    idx = {'lake':1,'window':2,'grass':3,'field':4,'leaves':5,
           'asphalt':6,'wall':7,'slab':8,'metal':9,'light':10}.get(kind,0)
    return (*[round(255*min(1,max(0,c))**(1/2.2)) for c in mat.diffuse_color[:3]], idx)


def field(seq, prop, k, dtype='f4'):
    a = np.empty((len(seq),k),dtype)
    seq.foreach_get(prop,a.ravel())
    return a


def pack(coords, normals, ink):
    # 12-byte position, sRGB and finish tag, encoded local-space normal.
    v = np.empty((len(coords),20),dtype='u1')
    v[:,:12] = np.ascontiguousarray(coords,'f4').view('u1').reshape(-1,12)
    v[:,12:16] = ink
    v[:,16:19] = np.clip(normals*127.+128.,1.,255.).astype('u1')
    v[:,19] = 255
    return v


def tree_proxy(co, tri, color, res):
    # Merge close vertices on a per-prototype grid. Keep the leaf colours.
    grid = np.round(co*res).astype('i4')+512
    codes = grid[:,0]*1048576+grid[:,1]*1024+grid[:,2]
    _,m = np.unique(codes,return_inverse=True)
    ids = m[tri]
    ok = (ids[:,0]!=ids[:,1]) & (ids[:,0]!=ids[:,2]) & (ids[:,1]!=ids[:,2])
    ids = ids[ok]
    _,sel = np.unique(np.sort(ids,axis=1),axis=0,return_index=True)
    ids = ids[sel]
    colors = color[ok][sel]
    cnt = np.bincount(m)[:,None]
    pos = np.stack([np.bincount(m, weights=x) for x in co.T], axis=1)/cnt
    corners = pos[ids]
    normals = np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0])
    normals /= np.maximum(1.e-8,np.linalg.norm(normals,axis=1)[:,None])
    return pack(corners.reshape(-1,3),normals.repeat(3,axis=0),colors.repeat(3,axis=0))


def moving(ob):
    while ob:
        if ob.animation_data and ob.animation_data.action:
            return True
        ob = ob.parent
    return False


def collect(root):
    scene = bpy.context.scene
    scene.frame_set(71)
    meshes = {}
    objects = []
    names = []
    offsets = []
    trees = []
    clock = time.monotonic()
    print('Preparing geometry',flush=True)
    with (root/'model.bin').open('wb') as stream:
        def chunk(block):
            n = stream.tell()//20
            block.tofile(stream)
            return n,len(block)
        for ob in scene.objects:
            if ob.type!='MESH' or not len(ob.data.polygons) or ob.hide_render:
                continue
            # Tiny foreground fur and ground-cover blades are subpixel in flight.
            if ob.name.startswith(('小猫 · 毛','松鼠 · 毛','花圃 · 草','花境 · 草')):
                continue
            mesh = ob.data
            if mesh not in meshes:
                mid = meshes[mesh] = len(meshes)
                mesh.calc_loop_triangles()
                co = field(mesh.vertices,'co',3)
                tri = field(mesh.loop_triangles,'vertices',3,'i4')
                slot = field(mesh.loop_triangles,'material_index',1,'i4').ravel()
                palette = np.array([paint(m)for m in mesh.materials] or [paint(None)],dtype='u1')
                colors = palette[slot]
                fn = field(mesh.loop_triangles,'normal',3)
                smooth = field(mesh.loop_triangles,'use_smooth',1,'?').ravel()
                normals = fn[:,None,:].repeat(3,axis=1)
                if smooth.any():
                    normals[smooth] = field(mesh.vertices,'normal',3)[tri[smooth]]
                buf = pack(co[tri].reshape(-1,3),normals.reshape(-1,3),colors.repeat(3,axis=0))
                first = chunk(buf)
                low = far = first
                if ob.name.startswith('林木 '):
                    trees.append(mid)
                    # Keep branches and trunks continuous at every range.
                    wood = colors[:,3]!=5
                    sticks = buf.reshape(-1,3,20)[wood].reshape(-1,20)
                    def crown(res):
                        return chunk(np.vstack((sticks,tree_proxy(co,tri[~wood],colors[~wood],res))))
                    low = crown(10.)
                    far = crown(5.)
                offsets.append((*first,*low,*far))
                names.append(mesh.name)
            objects.append(ob)
    ids = np.array([meshes[o.data]for o in objects],'i4')
    world = np.array([list(map(list,o.matrix_world))for o in objects],'f4')
    bounds = np.array([[list(c)for c in o.bound_box]for o in objects],'f4')
    is_tree = np.isin(ids, trees)
    dyn = np.array([i for i,o in enumerate(objects)if moving(o)],'i4')
    offs = np.array(offsets,dtype='i4')
    print('Models',len(objects),len(meshes),'trees',int(sum(is_tree)),'dynamic',len(dyn),
          'triangles per level',offs[ids,1::2].sum(axis=0)//3,flush=True)
    np.savez(root/'scene.npz',world=world,bounds=bounds,ids=ids,tree=is_tree,offset=offs,dyn=dyn)
    (root/'meshes.json').write_text(json.dumps(names,ensure_ascii=False),'utf-8')
    # A spatial pass can use each actor's local six-second performance without
    # stretching it over the entire route or teleporting between loop endpoints.
    actors = [objects[k] for k in dyn]
    poses = []
    for f in range(1,146,3):
        scene.frame_set(f)
        poses.append(np.array([list(map(list,o.matrix_world)) for o in actors],'f4'))
    np.save(root/'motion.npy',np.array(poses))
    print('Cache ready',round(time.monotonic()-clock,2),flush=True)


def main():
    if not bpy.app.background:
        raise RuntimeError('Use a fresh background Blender process.')
    ap = argparse.ArgumentParser()
    ap.add_argument('--out',type=Path,required=True)
    d = ap.parse_args(sys.argv[sys.argv.index('--')+1:]).out.resolve()
    d.mkdir(exist_ok=True,parents=True)
    if any((d/n).exists() for n in ['scene.npz','model.bin','motion.npy','meshes.json']):
        raise FileExistsError('Please select a new cache directory.')
    if os.getenv('BLENDER_TEMP'):
        bpy.context.preferences.filepaths.temporary_directory=os.environ['BLENDER_TEMP']
    collect(d)


if __name__=='__main__':
    main()
