# SPDX-License-Identifier: MIT
"""Camera score for 风从锦绣来. All entries describe real 3D camera paths.

Lengths are at 30 fps. Character curves are authored at 24 fps. The actual
render samples those curves at fractional times, without duplicating frames.
The specified eye and look points are in metres, with a local origin for 52.
"""
import math
from math import pi,sin,cos
from dataclasses import dataclass
import bpy
from mathutils import Vector,Quaternion
from hall import C, CAT, LOCATION


@dataclass
class Shot:
    key:str
    count:int
    eye:tuple
    eye_end:tuple
    aim:tuple
    aim_end:tuple
    lens:float
    dof:float=0
    first:int=0
    rise:float=0
    sun:tuple=(.68,.59,.81)
    warm:float=.23
    haze:tuple=(39.,690.,.28)
    local:bool=False
    samples:int=8
    focus:float=1.
    roll:float=0.
    expo:float=.3
    drift:float=.24

    @property
    def start(self):
        return self.first or (181-self.count)//2


v=Vector
cat=v(CAT)
sunny=(-.46,-.75,.79)
afternoon=(-.79,-.47,.592)
near=(1.4,64.,.17)
S=[
    Shot('wide',120,(-1117,-1412,1502),(-975,-1310,1337),(-340,-136,0),(-341,-102,0),34.5,
         sun=(.54,-.67,.52),warm=.51,haze=(1540,2040,.713),samples=6,expo=.22),
    Shot('south',75,(-912.,52.,3.1),(-905.51,61.,4.2),(-899.,104.,8.34),(-898.,103.,8.46),
         34.6,sun=sunny,warm=.47,haze=(31,498,.29)),
    Shot('phase1',75,(-972.,-103.,183.),(-928.,-74.,167.),(-898.,265.,4.),(-898.,297.,4.),
         41.,sun=sunny,warm=.4,haze=(215,690,.59),samples=6),
    Shot('doves',75,(-898.46,180.62,.322),(-898.076,180.895,.311),
         (-898.26,181.94,.258),(-898.24,181.93,.26),52.,7.1,first=3,
         sun=(.85,-.39,.687),warm=.36,haze=near,samples=9,focus=.959),
    Shot('takeoff',60,(-899.36,173.6,1.71),(-897.04,175.91,3.52),
         (-898.41,182.32,3.44),(-892.93,183.84,4.92),35.7,5.6,first=57,
         sun=sunny,warm=.37,haze=(12.,270.,.255)),
    Shot('bridge',90,(-842.04,209.72,1.84),(-832.8,210.17,2.67),
         (-813.8,210.,5.31),(-813.4,210.,6.27),33.8,sun=(-.79,.5,.82),warm=.33,
         haze=(6.,178.,.28),expo=.446),
    Shot('squirrel',75,(-882.969,145.955,.225),(-882.695,146.145,.221),
         (-882.414,147.115,.154),(-882.451,147.058,.171),50.86,7.8,
         first=26,focus=.95,sun=(.72,.38,.91),warm=.54,haze=near,samples=6),
    Shot('phase23',75,(314.,260.,247.),(239.,221.,219.),(-54.,-192.,6.),(-61.,-216.,6.),37.6,
         haze=(158.,886.,.55),samples=6),
    Shot('north',75,(8.4,48.32,2.76),(-1.05,41.34,3.37),(0.,1.1,3.84),(-1.,-3.21,4.48),
         28.,sun=(.94,.58,.923),warm=.26,haze=(20.,396.,.263)),
    Shot('avenue',75,(30.29,-54.61,1.45),(29.64,-52.77,1.406),
         (29.2,-63.06,1.16),(28.85,-59.1,1.22),47.1,5.3,haze=(4.7,196.,.25),expo=.39),
    Shot('wings',75,(16.306,-69.504,.646),(16.525,-69.436,.603),
         (16.399,-69.113,.434),(16.425,-69.102,.449),67.,13.86,
         first=28,sun=(-.54,.28,.936),haze=(.33,18.,.128),samples=10,expo=.183),
    Shot('tower',75,(16.1,-65.2,7.21),(5.2,-85.51,13.62),(.25,-209.9,14.53),(-.33,-214.4,18.11),
         35.96,rise=1.7,haze=(76.,455.,.316)),
    Shot('track',75,(-656.,-222.,74.),(-677.,-169.,69.),(-553.,-115.,9.),(-537.,-92.,5.),
         36.,sun=(.64,-.55,.78),warm=.275,haze=(66,687,.353),samples=6,roll=.021),
    Shot('activity',75,(-261.2,-208.,16.7),(-275.2,-201.35,12.06),(-319.2,-136.1,7.8),(-320.4,-140.64,8.94),
         34.23,sun=(.94,-.49,.692),warm=.36,haze=(35.,518.,.23)),
    Shot('library',90,(-92.,-212.,16.29),(-119.,-203.75,12.19),(-135.28,-133.4,6.41),(-144.8,-134.,6.2),
         32.68,sun=(.63,-.72,.694),warm=.32,haze=(22.,384.,.201)),
    Shot('swallows',75,(-143.306,-171.17,1.384),(-126.606,-169.2,.93),
         (-143.306,-169.3,1.918),(-126.606,-167.322,1.762),
         48.1,8.5,first=53,sun=(.319,-.73,.274),warm=.43,haze=(2.,126.,.285),
         samples=9,drift=0.,roll=.044),
    Shot('pair',98,(206.35,-273.62,.681),(207.55,-273.01,.723),
         (205.856,-266.88,.466),(207.484,-266.96,.445),52.7,7.2,
         sun=(.455,-.49,.306),warm=.464,haze=(7.,216.,.355),samples=10),
    Shot('bike',82,(350.45,-504.51,1.058),(354.1,-505.2,1.17),
         (339.1,-507.12,1.09),(347.83,-507.16,1.06),
         45.6,5.71,sun=(.78,.341,.513),warm=.39,haze=(3.,248.,.33),drift=.057),
    Shot('aerial',75,(58.31,119.2,59.3),(34.46,108.2,50.8),(0.,1.,5.9),(-1.39,3.16,4.1),
         37.65,sun=(.855,.601,.653),warm=.4,haze=(73,579,.435),local=True),
    Shot('entry',83,(C+6.69,49.49,2.61),(C-1.69,44.1,1.61),(C,27.55,4.26),(C,27.4,4.),
         32.8,local=True,sun=(.61,.847,.682),warm=.421,haze=(25,331,.152),samples=9),
    Shot('pool',105,(37.04,-24.3,2.72),(31.45,-23.8,2.22),(20.04,10.75,3.47),(16.2,10.41,3.72),
         22.87,local=True,sun=(.643,.293,.61),warm=.173,haze=(18.,135.,.14),samples=10,expo=.267),
    Shot('landing',52,tuple(cat+v((-2.48,3.87,.046))),tuple(cat+v((-1.41,2.696,.222))),
         tuple(cat+v((.343,.003,.41))),tuple(cat+v((.061,.06,.28))),61.,4.8,first=9,
         sun=(.684,.576,.55),warm=.33,haze=near,local=True,samples=5),
    Shot('cat',83,tuple(cat+v((-.271,1.298,.276))),tuple(cat+v((.009,1.106,.267))),
         tuple(cat+v((-.002,.096,.17))),tuple(cat+v((.002,.105,.175))),50.8,8.61,first=31,
         sun=(.683,.57,.55),warm=.33,haze=near,local=True,samples=7,focus=1.008),
    Shot('last',82,(295.,-410.,179.),(323.,-472.,224.),(-82.,-89.,14.),(-126.,-76.,12.),
         39.,sun=(-.64,.853,.23),warm=.92,haze=(158,1060,.737),samples=6,expo=.398)
]
SHOTS={s.key:s for s in S}


def positions(s,u):
    t=u-s.drift*sin(2*pi*u)/(2*pi)
    source=v(s.eye).lerp(v(s.eye_end),t)
    aim=v(s.aim).lerp(v(s.aim_end),t)
    source.z+=sin(pi*t)*s.rise
    if s.key=='swallows':
        # Track the leading bird rather than the reflected point on the water.
        f=(s.start+u*(s.count-1))*.8
        clock=(f-1)/24.
        x=-134.8+(clock-3)*6.68
        y=-168.3+.17*sin(clock*1.78)+.79*(clock-3)
        z=1.46+.196*(clock-3)**2+.18*cos(clock*1.424)
        aim=Vector((x+.113,y,z+.012))
        source=v((x-.617+.86*t,y-1.213-.082*cos(pi*t),z-.124+.245*sin(pi*t)))
    if s.local:
        source+=v(LOCATION)
        aim+=v(LOCATION)
    return source,aim


def animate_camera(sc,s):
    data=bpy.data.cameras.new('漫游 · '+s.key)
    cam=bpy.data.objects.new(data.name,data)
    sc.collection.objects.link(cam)
    sc.camera=cam
    sc.frame_start=s.start
    sc.frame_end=sc.frame_start+s.count-1
    cam.rotation_mode='QUATERNION'
    data.lens=s.lens
    data.clip_start=.008 if s.dof else .075
    data.clip_end=8500.
    data.dof.use_dof=s.dof>0
    data.dof.aperture_fstop=s.dof or 8.
    data.dof.aperture_blades=8
    prev=None
    for i in range(-1,s.count+1):
        u=i/(s.count-1)
        src,aim=positions(s,u)
        frame=(s.start+i)*.8
        q=(aim-src).to_track_quat('-Z','Y') @ Quaternion((0,0,1),s.roll*sin(pi*u))
        if prev and q.dot(prev)<0:q.negate()
        prev=q.copy()
        cam.location=src
        cam.rotation_quaternion=q
        cam.keyframe_insert(data_path='location',frame=frame)
        cam.keyframe_insert(data_path='rotation_quaternion',frame=frame)
        if s.dof:
            data.dof.focus_distance=(aim-src).length*s.focus
            data.dof.keyframe_insert(data_path='focus_distance',frame=frame)
    return cam
