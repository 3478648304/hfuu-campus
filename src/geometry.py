# SPDX-License-Identifier: MIT
"""Shared modelling primitives, in metres. Right-handed, Z up.

A Part collects a *logical assembly*, e.g. one set of frames. It does not
create a Blender object per screw, and never joins two different assemblies.
"""
from pathlib import Path
from math import sin, cos, pi, tau
from functools import lru_cache
from itertools import chain

import bpy
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MATERIALS = {}
ZERO = (0., 0., 0.)
UP = (0., 0., 1.)
EAST = (1., 0., 0.)
NORTH = (0., 1., 0.)


def layer(title, parent=None, color=None):
    parent = parent or bpy.context.scene.collection
    group = bpy.data.collections.new(title)
    parent.children.link(group)
    if color:
        group.color_tag = 'COLOR_%02d' % color
    return group


def placed(name, data, group, position=ZERO, parent=None):
    ob = bpy.data.objects.new(name, data)
    group.objects.link(ob)
    ob.parent = parent
    ob.location = position
    return ob


def pivot(name, group, position=ZERO, parent=None, size=.12):
    ob = placed(name, None, group, position, parent)
    ob.empty_display_type = 'PLAIN_AXES'
    ob.empty_display_size = size
    return ob


def array_mesh(name, vertices, indices, sizes, material_ids, smooth, materials):
    """Fast local-space polygon builder, also used by the campus data loader."""
    me = bpy.data.meshes.new(name)
    vertices = np.ascontiguousarray(vertices, 'f4').reshape(-1, 3)
    indices = np.ascontiguousarray(indices, 'i4').ravel()
    sizes = np.ascontiguousarray(sizes, 'i4')
    if len(vertices) == 0 or len(sizes) == 0 or sizes.sum() != len(indices):
        raise ValueError('Invalid face layout for ' + name)
    me.vertices.add(len(vertices))
    me.vertices.foreach_set('co', vertices.ravel())
    me.loops.add(len(indices))
    me.loops.foreach_set('vertex_index', indices)
    me.polygons.add(len(sizes))
    starts = np.cumsum(sizes, dtype='i4') - sizes
    me.polygons.foreach_set('loop_start', starts)
    for m in materials:
        me.materials.append(m if isinstance(m, bpy.types.Material) else MATERIALS[m])
    if len(materials) > 1:
        me.polygons.foreach_set('material_index', np.ascontiguousarray(material_ids, 'i4'))
    me.polygons.foreach_set('use_smooth', np.ascontiguousarray(smooth, '?'))
    me.update(calc_edges=True)
    return me


def soften(ob, width, segments=2):
    if width > 0:
        mod = ob.modifiers.new('边缘高光', 'BEVEL')
        mod.limit_method = 'ANGLE'
        mod.angle_limit = .62
        mod.width = width
        mod.segments = segments
        mod.harden_normals = True
        mod.use_clamp_overlap = True
    return ob


def basis(direction):
    w = Vector(direction).normalized()
    u = (Vector(UP) if abs(w.z) < .945 else Vector(EAST)).cross(w).normalized()
    return u, w.cross(u), w


@lru_cache(maxsize=None)
def circle(n):
    return [(cos(tau * j / n), sin(tau * j / n)) for j in range(n)]


CUBE = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7)]


class Part:
    def __init__(self, name='', group=None, offset=ZERO, parent=None):
        self.name, self.group = name, group
        self.offset, self.parent = offset, parent
        self.v, self.f, self.ids, self.smooth = [], [], [], []
        self.slots = {}
        self.default = None

    def _faces(self, faces, mat, smooth):
        slot = self.slots.setdefault(mat, len(self.slots))
        for face in faces:
            self.f.append(tuple(face))
            self.ids.append(slot)
            self.smooth.append(smooth)

    def add(self, mat, points, faces, smooth=False):
        j = len(self.v)
        self.v.extend(points)
        self._faces((tuple(j + int(a) for a in f) for f in faces), mat, smooth)

    def face(self, mat, *points, smooth=False):
        j = len(self.v)
        self.v.extend(points)
        self._faces([range(j, j + len(points))], mat, smooth)

    def box(self, mat, x, y, z, dx, dy, dz):
        if min(dx, dy, dz) <= 0:
            raise ValueError((self.name, mat, dx, dy, dz))
        a, b, c = dx * .5, dy * .5, dz * .5
        self.add(mat, [(x-a, y-b, h) if k == 0 else (x+a, y-b, h) if k == 1
                       else (x+a, y+b, h) if k == 2 else (x-a, y+b, h)
                       for h in (z-c, z+c) for k in range(4)], CUBE)

    def block(self, mat, center, xaxis, yaxis, zaxis):
        """Edges are full oriented vectors in right-handed order."""
        p = Vector(center)
        x, y, z = (Vector(a)*.5 for a in (xaxis, yaxis, zaxis))
        self.add(mat, [p+i*x+j*y+h*z for h in [-1, 1]
                       for i, j in [(-1,-1), (1,-1), (1,1), (-1,1)]], CUBE)

    def beam(self, mat, a, b, w, d=None):
        a, b = Vector(a), Vector(b)
        u, v, _ = basis(b - a)
        self.block(mat, (a+b)*.5, u*w, v*(w if d is None else d), b-a)

    def join_rings(self, rings, mat, caps=True, smooth=True, closed=False):
        n = len(rings[0])
        k = len(self.v)
        for row in rings:
            if len(row) != n:
                raise ValueError('Unmatched rings')
            self.v.extend(row)
        pairs = len(rings) if closed else len(rings)-1
        for j in range(pairs):
            a, b = k+n*j, k+n*((j+1) % len(rings))
            self._faces(((a+i, a+(i+1)%n, b+(i+1)%n, b+i) for i in range(n)), mat, smooth)
        if caps and not closed:
            end = k + (len(rings)-1)*n
            self._faces([range(k+n-1, k-1, -1), range(end, end+n)], mat, False)

    def rod(self, mat, a, b, r, n=10, end=None, smooth=True):
        a, b = Vector(a), Vector(b)
        if (b-a).length < 1e-7:
            raise ValueError('Zero-length rod in ' + self.name)
        u, v, _ = basis(b-a)
        base = [u*cs+v*sn for cs, sn in circle(n)]
        rings = [[a+t*r for t in base], [b+t*(r if end is None else end) for t in base]]
        self.join_rings(rings, mat, smooth=smooth)

    def zrod(self, mat, x, y, bottom, top, r, n=12, end=None):
        self.rod(mat, (x, y, bottom), (x, y, top), r, n, end)

    def tube(self, mat, path, radii, n=8, closed=False, smooth=True):
        """Sweep tapered rings with a parallel transported frame."""
        path = [Vector(v) for v in path]
        radii = [radii]*len(path) if isinstance(radii, (int, float)) else radii
        u, v, w = basis(path[1] - path[0])
        rings = []
        for j, (p, r) in enumerate(zip(path, radii)):
            left = path[j-1] if j or closed else p
            right = path[(j+1)%len(path)] if closed or j+1<len(path) else p
            w = (right-left).normalized()
            u = (u - w*w.dot(u)).normalized()
            v = w.cross(u)
            rings.append([p+float(r)*(u*a+v*b) for a, b in circle(n)])
        self.join_rings(rings, mat, closed=closed, smooth=smooth)

    def ball(self, mat, center, radii, n=16, rows=10, rot=None, shape=None, smooth=True):
        p = Vector(center)
        rx, ry, rz = (radii,)*3 if isinstance(radii, (float,int)) else radii
        def point(x, y, z):
            if shape:
                x, y, z = shape(x, y, z)
            vec = Vector((rx*x, ry*y, rz*z))
            return p + (rot @ vec if rot else vec)
        rings = []
        for j in range(1, rows):
            t = pi*(j/rows-.5)
            rings.append([point(cs*cos(t), sn*cos(t), sin(t)) for cs, sn in circle(n)])
        k = len(self.v)
        self.join_rings(rings, mat, False, smooth)
        a, b = len(self.v), k+(rows-2)*n
        self.v.extend([point(0,0,-1), point(0,0,1)])
        self._faces(((a, k+(j+1)%n, k+j) for j in range(n)), mat, smooth)
        self._faces(((a+1, b+j, b+(j+1)%n) for j in range(n)), mat, smooth)

    def sign(self, mat, key, center, normal, height, depth, width=None):
        """Place finished lettering on a vertical face. Reading direction follows its normal."""
        with np.load(DATA/'inscriptions.npz', allow_pickle=False) as lib:
            v, f = lib[key+'_v'].astype('f8'), lib[key+'_f']
        w = np.array(normal, float)
        u = np.cross(UP, w)
        factor = height / np.ptp(v[:, 1])
        aspect = factor if width is None else width / np.ptp(v[:, 0])
        points = v @ np.array([u*aspect, np.array(UP)*factor, w*depth]) + center
        self.add(mat, points, f)

    def mesh(self):
        lengths = np.fromiter(map(len, self.f), dtype='i4')
        indices = np.fromiter(chain.from_iterable(self.f), dtype='i4')
        return array_mesh(self.name, self.v, indices, lengths, self.ids, self.smooth, self.slots)

    def finish(self, bevel=0., subd=0, recenter=True):
        if not self.v:
            raise ValueError('Empty part ' + self.name)
        pos = Vector(self.offset)
        if recenter and (self.parent is None or self.parent.get('center_parts')):
            # Keep the transform of each assembly close to its own geometry.
            v = np.asarray(self.v, dtype=float)
            mid = np.round((v.min(0)+v.max(0))*.5, 4)
            self.v = v - mid
            pos += Vector(mid)
        ob = placed(self.name, self.mesh(), self.group, pos, self.parent)
        if subd:
            mod = ob.modifiers.new('柔和轮廓', 'SUBSURF')
            mod.levels = min(subd, 2)
            mod.render_levels = subd
        return soften(ob, bevel)


def bezier(a, b, c, d, steps=10):
    a, b, c, d = map(Vector, (a,b,c,d))
    return [(1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d
            for t in (j/steps for j in range(steps+1))]
