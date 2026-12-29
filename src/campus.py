# SPDX-License-Identifier: MIT
"""Rebuild the two campuses from local polygon tables. No add-ons or web calls."""
from pathlib import Path
import json
import re

import numpy as np
import bpy
from geometry import DATA, Part, array_mesh, layer, placed
from surfaces import surface, node, rgb, bsdf

ZONES = {
    'west': ('02　锦绣大道 158 号｜一期', 1),
    'east': ('03　锦绣大道 99 号｜二、三期', 5),
    'context': ('04　街区、道路与香怡', 8),
    'life': ('05　单车、车辆与校园动物', 2)
}


def finish_type(title):
    if '锦绣 · 05 /' in title or title in ('水','静水','水池'):
        return 'lake'
    if title.startswith(('锦绣 · 03 /','锦绣 · 04 /','锦绣 · 06 /')):
        return 'window'
    if title.startswith(('锦绣 · 02 /','锦绣 · 16 /','锦绣 · 08 /')):
        return 'slab'
    if any(k in title for k in ('门窗','窗玻璃','青玻璃','低辐射','窗带','蓝玻','玻璃幕','光伏','深玻璃','景窗','镀膜')):
        return 'window'
    if title.startswith('锦绣 · 11 /') or any(k in title for k in ('沥青','路面')):
        return 'asphalt'
    if title.startswith(('锦绣 · 01 /','锦绣 · 07 /')) or '草地' in title:
        return 'grass'
    if any(k in title for k in ('石材','花岗岩','大理石','铺地','景石')):
        return 'slab'
    if any(k in title for k in ('外墙','饰面砖','水泥','涂料','陶板','灰砖')):
        return 'wall'
    if any(k in title for k in ('拉丝','铝合金','镀锌','锌板','铝板','不锈钢')):
        return 'metal'
    if title.startswith('锦绣 · 17 /') or '樟子松' in title:
        return 'timber'
    return 'flat'


def material(entry):
    name, color, rough, metal = entry
    kind = finish_type(name)
    grain = None
    coat = 0.
    if kind=='lake':
        grain, metal, rough, coat = (1.3,.19,.083,.42,(1.,2.27,1.)), .32, .165, .59
        color = [v*.61 for v in color]
    elif kind=='window':
        rough,metal,coat = .164,.435,.45
    elif kind=='metal':
        rough,metal = .31,.74
    elif kind=='wall':
        grain = (3.82,.047,.0014)
    elif kind=='slab':
        grain = (12,.175,.0018)
    elif kind=='grass':
        grain = (1.24,.383,.016)
    elif kind=='asphalt':
        grain = (39,.285,.003)
    elif kind=='timber':
        grain = (1.78,.28,.004,.32,(1.,11.1,2.4))
    # Collapse near-equivalent swatches in the older triangulated scenery.
    if name.startswith('锦绣 · 00 /'):
        color = [round(v*45)/45 if v>.05 else round(v*180)/180 for v in color]
    key = ('site',kind,tuple(round(v,4)for v in color),round(rough,3),round(metal,3))
    return surface(key,'校园 / '+name,color,rough,metal,coat,grain=grain)


def subgroup(meta):
    name, g = meta['name'], meta['group']
    if meta['district']=='life':
        return '自行车和电动车' if '两轮车' in name else '车辆' if '车辆' in name else '校园动物'
    if meta['district']=='context':
        return '校外参照' if '轮廓' in name or '街' in name else '街道与连接'
    if '湖岸、路网' in g:
        return '岸线、桥梁与户外场地'
    return re.sub(r'^[0-9]+\s+\|?\s+', '', g).strip()


def seat_gate_markings(row, coords, ind, count, ids):
    """Put the gate paint on a360's apron at 25 mm. Preserve draw order at crossings."""
    key = row['id']
    if key not in ('a208', 'a224', 'a202', 'a218'):
        return
    z = coords[:, 2]
    offset = row['origin'][2]
    if key in ('a208', 'a224'):
        # The two crosshatched polygons contain only white and yellow paint.
        z[:] = .026 + (z + offset - .058) * .21 - offset
    else:
        # Here the yellow gate posts and stop lines share a material. Only
        # flat quads at the two original sheet heights are markings.
        face_starts = np.cumsum(count) - count
        for face in np.flatnonzero((count == 4) & (ids >= 2)):
            first = face_starts[face]
            corners = ind[first:first+4]
            level = z[corners] + offset
            if np.allclose(level, .074, atol=1e-5):
                z[corners] = .0265 - offset
            elif np.allclose(level, .078, atol=1e-5):
                z[corners] = .0275 - offset


def load_base(parent=None):
    layout = json.loads((DATA/'layout.json').read_text(encoding='utf8'))
    zones, branches, items = {}, {}, {}
    for area,(title,index) in ZONES.items():
        zones[area] = layer(title,parent,index)
        with np.load(DATA/(area+'.npz'),allow_pickle=False) as bundle:
            for row in layout:
                if row['district'] != area:
                    continue
                name, k = row['name'],row['id']+'_'
                section = subgroup(row)
                key = area, section
                if key not in branches:
                    prefix = {'east':'99','west':'158','context':'街区','life':'日常'}[area]
                    branches[key] = layer(prefix+' · '+section,zones[area])
                coords, ind, count, ids, smooth = (bundle[k+t]for t in 'vinms')
                seat_gate_markings(row, coords, ind, count, ids)
                slot_map = {}
                slots = []
                # Pack material slots again after equivalent colours have been unified.
                used = set(np.unique(ids))
                for j, entry in enumerate(row['materials']):
                    if j not in used:
                        continue
                    m = material(entry)
                    if m not in slots:
                        slots.append(m)
                    slot_map[j] = slots.index(m)
                remap = np.array([slot_map.get(j,0) for j in range(len(row['materials']))], 'i4')
                mesh = array_mesh(name,coords,ind,count,remap[ids],smooth,slots)
                ob = placed(name,mesh,branches[key],row['origin'])
                ob['campus_id'] = row['id']
                items[row['id']] = ob
        print(area,'ready',len(items),flush=True)
    return zones,items


def terrain(group):
    """The ground is four continuous patches with a hole *under the tank*."""
    # A longer colour wavelength keeps the edge of the campus readable from above.
    lawn = surface('field','街区 / 草色远近','617f4a',.872)
    graph = lawn.node_tree
    coord = node(graph,'TexCoord',-1196,170)
    noise = node(graph,'TexNoise',-922,170,'远景 · 草地明暗')
    noise.inputs['Scale'].default_value=.0117
    noise.inputs['Detail'].default_value=7.2
    noise.inputs['Roughness'].default_value=.627
    graph.links.new(coord.outputs['Object'],noise.inputs['Vector'])
    tint = node(graph,'ValToRGB',-614,170)
    ramp = tint.color_ramp
    ramp.elements[0].color=(*rgb('365e43'),1)
    ramp.elements[0].position=.223
    ramp.elements[1].color=(*rgb('99a45b'),1)
    ramp.elements[1].position=.772
    ramp.elements.new(.513).color=(*rgb('587746'),1)
    graph.links.new(noise.outputs[0],tint.inputs[0])
    graph.links.new(tint.outputs[0],bsdf(lawn).inputs['Base Color'])
    p=Part('连续草地 · 预留池体下沉空间',group)
    x0,x3,y0,y3=(-3180.,3020.,-3380.,2820.)
    ox,oy=(332,-557)
    x1,x2,y1,y2=ox+9.83,ox+34.99,oy-25.074,oy+25.074
    for a,b,c,d in [(x0,x3,y0,y1),(x0,x3,y2,y3),(x0,x1,y1,y2),(x2,x3,y1,y2)]:
        z=-.123
        p.face('field',(a,c,z),(b,c,z),(b,d,z),(a,d,z))
    p.finish()


def road_edges(group):
    """Scenery beyond the campus. Keep it switchable and out of the site tables."""
    horizon = layer('远景示意 · 校外道路延伸', group, 8)
    p = Part('道路 · 北侧接驳与校外延伸', horizon)
    avenue = material(['锦绣 · 11 / 5e5f60.003', [.109,.111,.115], .68, .02])
    street = material(['锦绣 · 11 / 636569', [.122,.129,.139], .68, .02])
    median = material(['锦绣 · 01 / 69924c', [.14,.29,.067], .68, .02])
    paint = surface('outside-paint', '街区 / 薄层标线', 'c7c6ba', .76)

    def patch(mat, x0, x1, y0, y1, z):
        p.face(mat,(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z))

    # The adjacent edges and deck levels come from the end faces of a348 and a360.
    patch(avenue, -3178., -1286., 45.5, 96.5, -.010)
    patch(avenue, 1154., 3018., 45.5, 96.5, -.010)
    patch(avenue, -717., -681., 569., 2818., -.015)
    patch(street, -1196., -1170., -627., 2., -.007)
    patch(street, -3178., -1438.5, 649., 675., .010)
    patch(avenue, -3178., -1310., -657., -627., -.017)
    for y in (47., 71., 95.):
        patch(median, -3178., -1197., y-.99, y+.99, .179)
    for x, y0, y1, width, z in [
        (-1183., -624., 40., 13., -.007),
        (-699., 572., 646., 18., -.015),
        (-699., 679., 1500., 18., -.015),
    ]:
        for s in (-1,1):
            off = x + s*(width-1.1)
            patch(paint, off-.087, off+.087, y0, y1, z+.009)
            off = x + s*(width*.5)
            for i in range(int((y1-y0)/12)):
                y = y0 + i*12.
                patch(paint, off-.085, off+.085, y, y+4.5, z+.009)
    p.finish()


def signs(zones):
    g=layer('158 · 竖向校名与艺术楼题名',zones['west'],2)
    # Keep the mounted lettering in the proportions of the reference photos. South reads down,
    # north reads from east to west, and the east gate has its own distinct tablet.
    surface('southInk','南门 / 墨黑烤漆字','151f2e',.41,.21,.17)
    surface('gateRed','北二门 / 朱砂校名','a8181b',.39,.15,.12)
    p=Part('南门 · 合肥大学',g)
    p.sign('southInk','south',(-907.064056,101.874,7.06195),(0,-1,0),5.49310,.022)
    p.finish()
    p=Part('东门 · 合肥大学',g)
    p.sign('frame','side',(-717.450012,330.560196,3.329358),(1,0,0),2.893693,.064)
    p.finish()
    p=Part('11 · 艺术楼铜字',g)
    p.sign('bronze','art',(-971.400,335.988037,11.970052),(1,0,0),9.912051,.202)
    p.finish()
    g=layer('99 · 北二门校名',zones['east'],2)
    p=Part('北二门 · 合肥大学',g)
    p.sign('gateRed','north',(.0622,11.075,1.20068),(0,1,0),1.31896,.05)
    p.finish()
