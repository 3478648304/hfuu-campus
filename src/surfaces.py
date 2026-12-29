# SPDX-License-Identifier: MIT
"""All finishes are portable node graphs, with no disk-backed images."""
import bpy
from mathutils import Vector
from geometry import MATERIALS, placed


def rgb(tone):
    if not isinstance(tone, str):
        return tuple(tone)
    raw = bytes.fromhex(tone.lstrip('#'))
    return tuple((x/255/12.92 if x <= 10 else ((x/255+.055)/1.055)**2.4) for x in raw)


def scale(x, amount):
    return tuple(v*amount for v in rgb(x))


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def node(graph, tag, x, y, title=None):
    a = graph.nodes.new('ShaderNode'+tag)
    a.location = (x, y)
    if title:
        a.label = title
    return a


def surface(key, name, tone, rough=.54, metal=0., coat=0., sheen=0., emission=0., grain=None):
    if key in MATERIALS:
        # Campus tuples intentionally pool identical material recipes across zones.
        if isinstance(key, str) and MATERIALS[key].name != name:
            raise ValueError(f'Material key {key} already used by {MATERIALS[key].name}, wanted {name}')
        return MATERIALS[key]
    mat = bpy.data.materials.new(name)
    MATERIALS[key] = mat
    if not mat.node_tree:
        mat.use_nodes = True
    mat.diffuse_color = (*rgb(tone), 1)
    mat.roughness, mat.metallic = rough, metal
    p = bsdf(mat)
    p.inputs['Base Color'].default_value = mat.diffuse_color
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = .19
    if sheen:
        p.inputs['Sheen Weight'].default_value = sheen
        p.inputs['Sheen Tint'].default_value = (*scale(tone, 2.6), 1)
        p.inputs['Sheen Roughness'].default_value = .55
    if emission:
        p.inputs['Emission Color'].default_value = mat.diffuse_color
        p.inputs['Emission Strength'].default_value = emission
    if grain:
        texture(mat, *grain)
    return mat


def texture(mat, frequency, contrast, distance, strength=.25, stretch=None):
    graph = mat.node_tree
    p = bsdf(mat)
    link = graph.links.new
    coord = node(graph, 'TexCoord', -1190, -270)
    out = coord.outputs['Object']
    if stretch:
        m = node(graph, 'VectorMath', -985, -240)
        m.operation = 'MULTIPLY'
        m.inputs[1].default_value = stretch
        link(out, m.inputs[0])
        out = m.outputs[0]
    n = node(graph, 'TexNoise', -750, -220, '表面细节')
    n.inputs['Scale'].default_value = frequency
    n.inputs['Detail'].default_value = 3.5
    n.inputs['Roughness'].default_value = .62
    link(out, n.inputs['Vector'])
    if contrast:
        t = node(graph, 'ValToRGB', -485, 330)
        for stop, fac, pos in zip(t.color_ramp.elements, [1-contrast, 1+contrast], [.25,.75]):
            stop.position = pos
            stop.color = (*scale(mat.diffuse_color[:3], fac), 1)
        link(n.outputs[0], t.inputs[0])
        link(t.outputs[0], p.inputs['Base Color'])
    if distance:
        bump = node(graph, 'Bump', -420, -140)
        bump.inputs['Strength'].default_value = strength
        bump.inputs['Distance'].default_value = distance
        link(n.outputs[0], bump.inputs['Height'])
        link(bump.outputs[0], p.inputs['Normal'])
    return mat


def glazing(key, title, tone, tint, reflect=.16, rough=.085):
    """Angle-dependent coated thin glazing, with transparent diffuse-shadow rays."""
    mat = surface(key, title, tone, rough, .69, .6)
    g = mat.node_tree
    link = g.links.new
    mix = node(g,'MixShader',430,180)
    trans = node(g,'BsdfTransparent',40,370)
    trans.inputs[0].default_value = (*rgb(tint), 1)
    light = node(g,'LightPath',-670,800)
    slope = node(g,'LayerWeight',-930,520)
    slope.inputs['Blend'].default_value = .34
    fac = node(g,'Math',-640,580)
    fac.operation = 'MULTIPLY_ADD'
    fac.inputs[1].default_value = .95-reflect
    fac.inputs[2].default_value = reflect
    skip = node(g,'Math',-360,705)
    skip.operation = 'SUBTRACT'
    skip.use_clamp = True
    link(slope.outputs['Fresnel'],fac.inputs[0])
    link(fac.outputs[0],skip.inputs[0])
    link(light.outputs['Is Shadow Ray'],skip.inputs[1])
    link(skip.outputs[0],mix.inputs[0])
    link(trans.outputs[0],mix.inputs[1])
    link(bsdf(mat).outputs[0],mix.inputs[2])
    output = next(a for a in g.nodes if a.type == 'OUTPUT_MATERIAL')
    output.location = (680,180)
    link(mix.outputs[0],output.inputs['Surface'])
    return mat


def palette():
    # Keys are stable, material names can be changed in the UI.
    surface('porcelain','52 / 象牙白金属板','e3e6e4',.36,.16, .13,grain=(9,.028,.0008))
    surface('white','52 / 烤漆白钢','eef0ed',.29,.22,.11)
    surface('return','52 / 暖灰洞口侧壁','cdcfcf',.51)
    surface('seam','52 / 折边银灰','aeb5ba',.34,.28)
    surface('gap','52 / 阴缝','6d7880',.65)
    surface('blue','52 / 钴蓝发光字壳','184398',.31,.28,.32,emission=.06)
    surface('indigo','52 / 深蓝搪瓷','152e58',.28,.3,.22)
    surface('bronze','导视 / 香槟铜','c99a57',.32,.69,.2)
    surface('red','导视 / 朱砂漆','b1241f',.34,.18)
    surface('frame','52 / 氟碳灰铝','28353f',.27,.58,.18)
    surface('rubber','设备 / 消光橡胶','161d24',.71)
    surface('steel','设备 / 拉丝不锈钢','a9b4b9',.24,.79,.18)
    surface('handle','入口 / 拉丝不锈钢把手','d9e3e7',.195,.68,.23,emission=.115)
    surface('silver','设备 / 亮铬','d5dfe1',.17,.92,.31)
    surface('glass','52 / 灰蓝镜面窗','284059',.16,.46,.52)
    glazing('pane','52 / 中空幕墙薄片','6285ac','acbfd1',.41)
    glazing('door','入口 / 中空玻璃门','485868','dee8ee',.344,.064)
    glazing('lightpane','52 / 场内高窗','83accb','d4e2e7',.17)
    glazing('eave','52 / 夹胶雨棚','6ca7ae','cee8e3',.21)
    surface('light','灯 / 柔白','fff4da',.35,emission=4.5)
    surface('led','灯 / 线性天光','eaf9ff',.39,emission=2.8)
    surface('entry','入口 / 火烧面花岗岩','b7b4a9',.59,grain=(27,.25,.002))
    surface('concrete','入口 / 浅暖灰铺板','b3b1ab',.71,grain=(15,.14,.003))
    surface('pave','入口 / 中灰铺板','a4a39d',.71,grain=(14,.15,.003))
    surface('slate','边界 / 深色花岗岩','646973',.56,grain=(18,.15,.002))
    surface('road','场地 / 细骨料沥青','47484c',.83,grain=(39,.3,.003))
    surface('stripe','场地 / 暖白热熔漆','e5e3d4',.69)
    surface('yellow','场地 / 标线黄','e6ae42',.57)
    surface('wood','园林 / 木质坐面','995d39',.45,grain=(4,.35,.001,.23,(1.,18.,4.)))
    surface('grass','园林 / 初夏草地','62873c',.91,grain=(1.65,.31,.012))
    surface('soil','园林 / 盆土','352623',.9,grain=(180,.6,.004))
    surface('leaf1','园林 / 绿萝','397b37',.42,sheen=.18)
    surface('leaf2','园林 / 光叶','70a34c',.42,sheen=.12)
    surface('leaf3','园林 / 常青','235033',.52,sheen=.13)
    surface('leaf4','园林 / 新叶','99bd51',.45,sheen=.16)
    surface('pot','园林 / 白陶','e7e4d8',.26,coat=.35)
    surface('bark','园林 / 树干','604537',.85,grain=(5,.35,.006,.34,(4,4,1)))
    surface('tile','泳池 / 瓷砖','cedde0',.28,.04,.24)
    surface('joint','泳池 / 细水泥缝','87959a',.55)
    surface('lane','泳池 / 泳道砖','122842',.27,.07,.2)
    surface('deck','泳池 / 岸边防滑砖','96a6ae',.61,grain=(56,.11,.0011))
    surface('straw','泳池 / 防滑带','e7ca8a',.65)
    surface('ropeRed','泳池 / 浮标红','dc3732',.35,coat=.24)
    surface('ropeBlue','泳池 / 浮标蓝','1479bf',.35,coat=.24)
    surface('ropeYellow','泳池 / 浮标黄','f8cc43',.35,coat=.24)
    surface('plaster','内景 / 浅色喷涂','e9e9e5',.69)
    surface('shade','内景 / 哑灰铝板','80888c',.6)
    surface('dark','内景 / 背景','202934',.7)
    surface('roof','52 / 直立锁边铝镁锰','dee0e1',.46,.35)
    surface('cherry','门厅 / 深红地垫','852735',.9)
    w = glazing('water','泳池 / 浅水折光近似','4999b7','63cae0',.16,.105)
    texture(w, 2.4, .12, .092, .52, (1.,1.75,1.))
    return MATERIALS


def sky(sc):
    world = bpy.data.worlds.new('夏季 · 晴间多云')
    sc.world = world
    if not world.node_tree:
        world.use_nodes = True
    g = world.node_tree
    link = g.links.new
    bg = next(n for n in g.nodes if n.type == 'BACKGROUND')
    coord = node(g,'TexCoord',-1400,220)
    direction = coord.outputs['Generated']
    split = node(g,'SeparateXYZ',-1160,310)
    link(direction, split.inputs[0])
    absolute = node(g,'Math',-940,380)
    absolute.operation = 'ABSOLUTE'
    link(split.outputs[2],absolute.inputs[0])
    ramp = node(g,'ValToRGB',-680,370)
    ramp.color_ramp.elements[0].color = (.85,.89,.95,1)
    ramp.color_ramp.elements[1].color = (.085,.286,.61,1)
    ramp.color_ramp.elements[1].position = .72
    ramp.color_ramp.elements.new(.22).color = (.262,.507,.862,1)
    link(absolute.outputs[0],ramp.inputs[0])
    clouds = node(g,'TexNoise',-1070,-45)
    clouds.inputs['Scale'].default_value = 4.1
    clouds.inputs['Detail'].default_value = 5.
    clouds.inputs['Roughness'].default_value = .61
    link(direction,clouds.inputs['Vector'])
    bias = node(g,'ValToRGB',-690,-125)
    bias.color_ramp.elements[0].position = .49
    bias.color_ramp.elements[1].position = .69
    link(clouds.outputs[0],bias.inputs[0])
    mix = node(g,'MixRGB',-350,200)
    link(bias.outputs[0],mix.inputs[0])
    link(ramp.outputs[0],mix.inputs[1])
    mix.inputs[2].default_value = (1.03,1.07,1.14,1)
    link(mix.outputs[0],bg.inputs['Color'])
    bg.inputs['Strength'].default_value = .986


def light(group, name, xyz, target, energy, size, color=(1.,1.,1.), kind='AREA', parent=None):
    lamp = bpy.data.lights.new(name, type=kind)
    lamp.energy = energy
    lamp.color = color
    if kind == 'SUN':
        lamp.angle = size
    elif isinstance(size,tuple):
        lamp.shape = 'RECTANGLE'
        lamp.size, lamp.size_y = size
    else:
        lamp.shape = 'DISK'
        lamp.size = size
    ob = placed(name, lamp, group, xyz, parent)
    ob.rotation_euler = (Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    return ob
