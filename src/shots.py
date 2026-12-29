# SPDX-License-Identifier: MIT
"""Named camera stations. All locations are in metres."""
import bpy
from mathutils import Vector
from geometry import layer, placed
from surfaces import light, sky
from hall import C, CAT

CAMERAS = {}


def setup(sc):
    sc.name = '合肥大学｜锦绣大道'
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.
    sc.unit_settings.length_unit = 'METERS'
    sc.render.engine = 'CYCLES'
    sc.render.fps = 24
    sc.frame_start, sc.frame_end = 1,144
    sc.render.resolution_x, sc.render.resolution_y = 1920,1280
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.filepath = '//renders/campus_'
    sc.render.use_file_extension = True
    sc.cycles.samples = 32
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.sample_clamp_indirect = 6.
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = .31
    sc.world = None
    sky(sc)
    lights = layer('90　日光',color=2)
    light(lights,'初夏 · 斜日',(67,46,74),(0,0,0),2.93,.084,(1.,.908,.761),'SUN')
    return layer('91　机位｜选择后 Ctrl + 数字键盘 0',color=8)


def camera(group, key, title, source, aim, lens=45, parent=None, aperture=0, shift=0, ortho=0):
    cam = bpy.data.cameras.new(title)
    ob = placed(title,cam,group,source,parent)
    ob.rotation_euler = (Vector(aim)-Vector(source)).to_track_quat('-Z','Y').to_euler()
    cam.lens = lens
    cam.clip_start = .012 if aperture else .075
    cam.clip_end = 6800.
    cam.display_size = .18 if aperture else .64
    cam.shift_y = shift
    if ortho:
        cam.type='ORTHO'
        cam.ortho_scale=ortho
    if aperture:
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = aperture
        cam.dof.focus_distance = (Vector(aim)-Vector(source)).length
        cam.dof.aperture_blades = 8
    ob['shot'] = key
    CAMERAS[key] = ob
    return ob


def hall_cameras(group,root):
    def shot(key,title,*a,**kw):
        return camera(group,key,title,*a,parent=root,**kw)
    shot('entry','01｜游泳馆正门',(C-.51,46.6,1.7),(C,27.61,4.16),32)
    shot('porch','02｜雨棚与凹廊',(C+10.78,40.95,1.92),(C,28.72,3.9),32)
    shot('corner','03｜52 号与侧门',(-46.45,39.97,2.31),(-23.14,28.51,4.22),21.3)
    shot('aerial','04｜双跨屋面',(50.2,112.4,59.4),(0,3.,5.8),38.1)
    shot('east','05｜东侧窗列',(54.2,-38.2,2.3),(36.1,-7.8,6.18),27.)
    shot('gate','06｜紫蓬路入口',(51.6,-68.,1.78),(47.25,-35.,4.62),28.3)
    shot('pool','07｜泳池北向',(36.9,-23.83,2.59),(19.6,9.16,3.64),22.4)
    shot('gallery','08｜池畔回廊',(37.34,19.49,2.46),(10.8,6.24,3.07),23.2)
    shot('letters','37｜游泳馆 · 雨棚蓝字',(C+2.8,40.,3.29),(C,30.58,5.91),38.)
    x,y,z=CAT
    shot('cat','09｜小黑猫 · 全身',(x-.28,y+1.19,z+.287),(x-.026,y+.087,z+.174),57.,aperture=8.1)
    shot('eyes','10｜小黑猫 · 眼神',(x-.059,y+.968,z+.256),(x-.009,y+.111,z+.238),95.,aperture=8.4)
    shot('landing','11｜小黑猫 · 门廊',(x-1.87,y+3.58,z-.03),(x+.15,y-.058,z+.498),56.,aperture=7.2)



def campus_cameras(group):
    def shot(key,title,*a,**kw):
        return camera(group,key,title,*a,**kw)
    shot('wide','12｜双校区总览',(-1022.,-1365.,1420.),(-341.,-119.,3.),34.5)
    shot('phase1','13｜一期 · 中轴',(-995.,-156.,211.),(-899.,301.,6.),39.)
    shot('phase23','14｜二三期 · 中轴',(171.,320.,227.),(-64.,-181.,8.),37.)
    shot('south','15｜一期南门',(-909.,54.1,3.3),(-898.,104.,8.62),34.9)
    shot('motto','16｜校训广场',(-902.,142.,3.55),(-898.,226.,11.02),35.)
    shot('bridge','17｜善思楼连廊',(-838.7,210.07,2.28),(-813.,210.,6.21),33.)
    shot('north','18｜北二门',(3.86,47.21,2.17),(0,1.3,3.5),25.1)
    shot('tower','19｜35 栋',(18.66,-65.74,8.42),(0.,-210.,15.),35.)
    shot('library','20｜图书馆水庭',(-95.23,-207.22,15.21),(-137.93,-114.23,6.23),33.)
    shot('activity','21｜大学生活动中心',(-266.15,-205.,15.28),(-319.,-136.,7.68),32.01)
    shot('track','22｜操场与体育馆',(-665.,-215.,75.),(-550.,-104.,4.),36.)
    shot('avenue','23｜树下的同学',(31.,-53.,1.62),(29.,-69.,1.3),39.)
    shot('bike','24｜沿湖骑行',(355.,-504.79,1.14),(344.,-507.23,1.14),54.)
    shot('last','34｜回望 · 暮色构图',(309.,-441.,201.5),(-104.,-82.5,13.),39.)
    shot('southplate','35｜一期南门 · 竖匾',(-902.3,87.22,3.74),(-907.04,101.874,7.06195),38.4)
    shot('northstone','36｜北二门 · 校名石',(1.4,25.75,1.77),(0.,10.9,1.95),32.1)
    shot('plan','25｜总平面',(-313.,-8.,1707.),(-313.,-8.,0.),ortho=2416.)



def bird_cameras(group):
    def shot(key,title,*a,**kw):
        return camera(group,key,title,*a,**kw)
    shot('doves','26｜校训广场 · 岩鸽',(-898.09,180.79,.334),(-898.25,181.95,.264),63.,aperture=8.)
    shot('takeoff','27｜校训广场 · 掠过',(-897.66,173.74,1.72),(-896.1,182.71,3.71),44.,aperture=4.1)
    shot('swan','28｜黑天鹅',(206.72,-270.83,.569),(205.51,-267.06,.475),64.,aperture=5.3)
    shot('pair','29｜兰苑湖上',(207.88,-274.56,1.37),(206.59,-266.22,.403),59.,aperture=5.)
    shot('swallows','30｜燕过水庭',(-134.53,-170.18,1.104),(-134.8,-168.31,1.48),59.,aperture=7.)



def garden_cameras(group):
    from squirrel import TREE
    v=Vector(TREE)
    camera(group,'squirrel','31｜树下 · 松鼠',v+Vector((-.37,-1.114,.251)),
           v+Vector((.037,.016,.159)),53.7,aperture=6.1)
    camera(group,'nibble','32｜树下 · 橡实',v+Vector((-.37,-.712,.212)),
           v+Vector((-.018,-.016,.188)),71.3,aperture=8.)
    v=Vector((16.4,-69.1,.063))
    camera(group,'wings','33｜草地 · 蝶翼',v+Vector((.085,-.372,.554)),
           v+Vector((0.,.002,.373)),68.,aperture=13.)
