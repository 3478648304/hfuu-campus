# SPDX-License-Identifier: MIT
"""Indicative street context, kept distinct from the campus buildings.

The two base meshes contain axis-aligned masses and separate roof caps.
Derive a pattern for each size class, then share it between similar blocks.
No street numbers, design drawings or measured storey counts are implied.
"""
import numpy as np
from geometry import DATA, Part, layer, placed
from surfaces import surface


def envelopes(zone, code, origin, materials):
    with np.load(DATA / (zone+'.npz'), allow_pickle=False) as bundle:
        verts = bundle[code+'_v'].astype('f8') + origin
        polys = bundle[code+'_i'].reshape(-1, 3)
        ids = bundle[code+'_m']
    lo, hi = verts[polys].min(axis=1), verts[polys].max(axis=1)
    size = hi - lo
    keep = ((size[:,2]<.002) & (size[:,0]>7) & (size[:,1]>7)
            & (lo[:,2]>8) & np.isin(ids, materials))
    # A roof has two triangles with the same extents. Keep just one.
    return np.unique(np.c_[lo[keep,:2],hi[keep],ids[keep]], axis=0)


def pattern(width, depth, floors, kind):
    high = kind in ('wing', 'tower')
    step = 3.12 if high else 3.45
    top = step*floors
    p = Part('远景 · %s · %d 层示意' % (kind, floors))
    for axis in range(2):
        length, span = (width,depth) if not axis else (depth,width)
        if kind == 'tower' and axis:
            continue
        if kind == 'wing' and axis:
            continue
        units = max(2, round(length/(3.3 if high else 4.7)))
        dx = (length-1.48)/units
        for sign in (-1,1):
            def band(mat,x,z,w,h,offset,thickness):
                y = sign*(span*.5+offset)
                if axis:
                    p.box(mat,y,x,z,thickness,w,h)
                else:
                    p.box(mat,x,y,z,w,thickness,h)
            if kind == 'wing':
                # Recess of the two side stacks is suggested by a projecting sill.
                band('terrace',0.,top*.5,length-.83,top-.82,.035,.077)
            if not (kind == 'wing'):
                band('basement',0.,.65,length+.011,1.27,.016,.04)
            for j in range(floors):
                z = (j+.548)*step
                for i in range(units):
                    x = dx*(i+.5-units/2)
                    if kind=='tower' and 2.<abs(x)<19:
                        continue
                    if kind=='slab' and axis and i%2==0:
                        continue
                    win = 'farGlass'+str((i*7+j*3+sign*5+axis*2)%4)
                    # Each window is one quad, oriented outwards.
                    a=dx*(.435 if high else .375)
                    b=step*(.345 if high else .281)
                    y=sign*(span*.5+.128)
                    corners=[(x-a,y,z-b),(x+a,y,z-b),(x+a,y,z+b),(x-a,y,z+b)]
                    if axis:
                        corners=[(v,u,w) for u,v,w in corners]
                    if (sign>0)!=bool(axis):
                        corners.reverse()
                    p.face(win,*corners)
                if kind=='wing':
                    band('windowCap',0.,z-step*.385,length+.07,.207,.31,.63)
                elif kind in ('block','slab') and j%4==3:
                    band('windowCap',0.,z+step*.362,length+.31,.17,.136,.284)
            if kind=='wing':
                for x in (-length*.245,length*.245):
                    band('terrace',x,top/2,.27,top-.63,.213,.29)
    if kind=='tower':
        p.box('basement',0.,0.,top+.044,11.,depth*.72,.28)
        p.box('terrace',0.,0.,top+1.46,7.42,depth*.39,2.6)
        p.box('windowCap',0.,0.,top+2.88,7.87,depth*.419,.265)
    if kind=='slab':
        for x in (-.30*width,.30*width):
            p.box('terrace',x,0.,top+.79,3.92,depth*.43,1.64)
            p.box('basement',x,0.,top+1.64,4.21,depth*.46,.14)
    return p.mesh(),top


def build(zone, sites):
    branch = layer('远景示意 · 街廓立面与屋顶',zone,8)
    for i,c in enumerate(['577284','668492','52697d','597988']):
        surface('farGlass'+str(i),'远景 / 灰蓝玻璃 %d'%i,c,.347,.33)
    surface('terrace','远景 / 预制构件','b4b1a6',.64)
    surface('basement','远景 / 勒脚和屋面','868c8e',.61)
    surface('windowCap','远景 / 窗檐与挑板','dfdccc',.52)
    library = {}
    for area,uid,allow in [('east','a346',[3,4,6]),('context','a331',[1,2,3])]:
        footprints = envelopes(area,uid,sites[uid].location[:],allow)
        for j,(x0,y0,x1,y1,h,mat) in enumerate(footprints):
            kind = 'block' if uid=='a331' else {3:'wing',4:'slab',6:'tower'}[int(mat)]
            nx = round(x1-x0,2)
            ny = round(y1-y0,2)
            levels = max(2,round(h/(3.12 if kind in ('wing','tower') else 3.45)))
            # Quantise only the template. Keep its physical height under the roof.
            key = (nx,ny,levels,kind)
            if key not in library:
                library[key] = pattern(*key)
            mesh,top = library[key]
            ob = placed('街景 %s · %03d'%(uid,j),mesh,branch,((x0+x1)/2,(y0+y1)/2,0.))
            ob.scale.z = h/top
            ob['参考体块'] = uid
    return branch
