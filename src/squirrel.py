# SPDX-License-Identifier: MIT
"""Planted hind paws, separate ears, articulated snout, hand-held acorn and brush."""
from math import pi, sin, cos, tau, sqrt
import random
import numpy as np
from mathutils import Vector
from geometry import Part, layer, pivot, circle, bezier
from surfaces import surface, light
from wildlife import base_palette, bright_eye, ax, ay, az, motion, spin, bell
from kitten import hair

TREE=(-882.45,147.12,.001)


def palette():
    base_palette()
    for k,name,c in [('chestnut','赤栗背毛','a54722'),('hazel','赭石','bd6030'),
                     ('honey','针毛','ea955a'),('whisker','触须','573425'),
                     ('russet','绒毛','9a4225'),('sable','耳尖','663523'),
                     ('cream','颊毛','f1dbb7'),('almond','耳内侧','d59071'),
                     ('lids','暖棕眼眶','5c2e1a'),('flax','白绒','ffeaca')]:
        surface(k,'松鼠 / '+name,c,.69,sheen=.224,grain=(902.,.245,.00019,.42))
    surface('nut','橡实 / 壳','985327',.42,coat=.18,grain=(521,.34,.00021,.23,(.895,.89,.18)))
    surface('nutCap','橡实 / 壳斗','5b3b2d',.685,grain=(228,.29,.00075,.37))
    surface('nutDot','橡实 / 鳞片','956743',.748)
    surface('button','松鼠 / 鼻','38232a',.278,coat=.393)


def acorn(group,owner,position):
    p=Part('橡实 · 果壳、壳斗与梗',group,position,owner)
    p.ball('nut',(0,0,-.005),(.019,.019,.0238),32,20,shape=lambda x,y,z:(x*(1+.176*z),y*(1+.176*z),z))
    p.ball('nutCap',(0,0,.006),(.021,.021,.0138),28,16)
    for row in range(5):
        a=row*.252
        for i in range(23-2*row):
            phi=(i+row*.465)*tau/(23-2*row)
            p.ball('nutDot',(.0209*cos(a)*cos(phi),.0209*cos(a)*sin(phi),.006+.013*sin(a)),
                   (.0012,.002,.00147),6,4,az(phi))
    p.rod('nutCap',(0,0,.016),(.003,-.003,.028),.0025,8,.0016)
    p.ball('nutCap',(0,0,-.027),(.0022,.0022,.0026),10,6)
    return p.finish(recenter=False)


def create(group,position=TREE,fur=True):
    palette()
    root=pivot('松鼠 · 树下',group,position,size=.082)
    root.rotation_euler.z=-.295
    # Toe pads anchor the body. Only the upper body follows the chewing motion.
    p=Part('后腿与足趾',group,parent=root)
    for s in (-1,1):
        p.ball('chestnut',(s*.049,.016,.051),(.037,.057,.055),24,14,ax(-.438))
        p.ball('hazel',(s*.056,-.025,.015),(.025,.054,.014),24,14,az(s*.106))
        for j in range(4):
            x=s*(.045+.009*j)
            y=-.077+.004*(j-1.5)**2
            p.ball('hazel',(x,y,.009),(.0063,.015,.0085),14,8,az(s*(j-1)*.095))
            p.rod('sable',(x,y-.012,.009),(x,y-.019,.004),.002,6,.00053)
    feet=p.finish()
    torso=pivot('松鼠 · 呼吸',group,(0,0,.06),root,.05)
    spin(torso,lambda t:(-.116+.033*cos(t*4.03),.029*sin(t*3.41),.081*sin(t*2.13)))
    p=Part('松鼠 · 腰背',group,parent=torso)
    p.ball('chestnut',(0,.006,.041),(.068,.065,.093),32,22,ax(.153),
           lambda x,y,z:(x*(1-.2*z),y*(1-.14*z),z))
    back=p.finish()
    p=Part('松鼠 · 奶油色前胸',group,parent=torso)
    p.ball('cream',(0,-.031,.042),(.047,.038,.078),30,20,ax(.174))
    bib=p.finish()
    # A C-shaped tail with fur brushed along the bend rather than radially.
    brush=pivot('松鼠 · 扫尾',group,(0,.056,.038),root,.057)
    spin(brush,lambda t:(-.138+.145*sin(2.15*t)+.062*sin(6.72*t),
                          .37+.123*sin(1.86*t)-.185*bell(t,3.5,.41),-.276+.21*cos(3.1*t)))
    p=Part('松鼠 · 大尾巴',group,parent=brush)
    arc=bezier((0,0,.004),(.036,.134,-.038),(.049,.191,.096),(.053,.154,.19),21)
    arc+=bezier(arc[-1],(.058,.111,.291),(.03,.038,.236),(.045,.038,.192),17)[1:]
    rads=[.015+.039*sin(pi*i/39)**.707+.019*(i/39) for i in range(39)]
    rads[-5:]=[.046,.039,.029,.017,.003]
    p.tube('chestnut',arc,rads,28)
    tail=p.finish()
    def comb(v):
        return np.column_stack([.17*v[:,0],.119-v[:,2],v[:,1]-.093])
    # Low-frequency locks interrupt the outline on the backlit side.
    rng=random.Random(91)
    p=Part('尾尖 · 长针毛',group,parent=brush)
    for i in range(2600):
        j=rng.randrange(4,len(arc)-2)
        t=arc[j].lerp(arc[j+1],rng.random())
        f=(arc[j+1]-arc[j-1]).normalized()
        v=Vector((1,0,0)).cross(f).normalized()
        u=v.cross(f)
        phi=rng.random()*tau
        n=u*cos(phi)+v*sin(phi)
        x=t+n*(.947*rads[j])
        direction=rng.uniform(.012,.036)
        p.rod(rng.choice(('russet','hazel','chestnut','honey')),x,x+(n*.54+f)*direction,
              rng.uniform(.00027,.00069),4,.000021)
    p.finish()
    # The eye axis points forward and 28 degrees outward.
    head=pivot('松鼠 · 抬头',group,(0,-.029,.151),torso,.061)
    def nibble(t):
        return (.5+.5*sin(t*31))*(bell(t,1.1,.55)+bell(t,4.7,.64))
    def alert(t):
        return bell(t,2.72,.82)+.56*bell(t,5.86,.48)
    def pose(t):
        return (.202+.111*alert(t)-.143*nibble(t),
                -.19*bell(t,2.95,.5)+.038*cos(3*t),
                .108*cos(3.1*t)+.455*bell(t,2.68,.51)-.226*bell(t,3.56,.46))
    spin(head,pose)
    p=Part('松鼠 · 额与面颊',group,parent=head)
    p.ball('hazel',(0,-.002,.007),(.076,.069,.065),40,26,
           shape=lambda x,y,z:(x*(1-.13*z),y*(1-.13*z),z))
    cheeks=p.finish()
    p=Part('松鼠 · 鼻吻',group,parent=head)
    for s in (-1,1):
        p.ball('cream',(s*.032,-.044,-.021),(.034,.027,.024),24,14)
        p.ball('flax',(s*.012,-.066,-.015),(.019,.023,.015),22,14)
    p.ball('flax',(0,-.059,-.028),(.022,.018,.014),20,12)
    p.ball('button',(0,-.088,-.005),(.011,.0075,.0076),24,14,
           shape=lambda x,y,z:(x*(1+.39*z),y,z))
    p.rod('lids',(0,-.087,-.01),(0,-.086,-.019),.00081,6)
    for s in (-1,1):
        path=bezier((0,-.086,-.019),(.005*s,-.086,-.025),(.012*s,-.085,-.026),(.019*s,-.083,-.021),9)
        p.tube('lids',path,.00081,6)
        for j in range(4):
            y=-.069-.004*j
            path=bezier((s*.025,y,-.013-j*.002),(s*.049,y-.015,-.009),
                        (s*.081,y-.013,-.009-j*.004),(s*(.107-j*.005),y-.017,-.001-j*.013),9)
            p.tube('whisker',path,[.00033*(1-j/11) for j in range(10)],4)
    p.finish()
    for s in (-1,1):
        p=Part('松鼠 · 眼底',group,parent=head)
        p.ball('lids',(.043*s,-.053,.012),(.024,.013,.024),26,16,az(s*.59))
        p.ball('cream',(.049*s,-.047,.041),(.014,.004,.0041),16,8,az(.59*s)@ay(.147*s))
        p.finish()
        e=bright_eye(group,head,'松鼠 · 蜂蜜色眼睛',(.045*s,-.059,.012),s,.0224,pi/2-.55,'copper',.36,.812)
        e.parent.rotation_euler.z-=pi/2
        ear=pivot('松鼠 · 竖耳',group,(.043*s,0,.047),head,.025)
        spin(ear,lambda t,s=s:(-.183+.23*bell(t,2.41+s*.068,.14),s*(.262+.103*sin(t*4.83)+.16*bell(t,3.51,.18)),s*.32))
        p=Part('松鼠 · 耳廓',group,parent=ear)
        p.ball('sable',(0,.005,.024),(.022,.014,.043),24,16,shape=lambda x,y,z:(x*(1-.31*z),y,z))
        p.ball('almond',(0,-.001,.024),(.016,.011,.033),22,14,shape=lambda x,y,z:(x*(1-.31*z),y,z))
        for i in range(148):
            x=rng.uniform(-.009,.01)
            end=(x*1.29,.006+rng.uniform(-.004,.009),.073+rng.uniform(-.01,.01)-abs(x)*.99)
            p.rod('sable' if i%5 else 'hazel',(x,.004,.05),end,.00059,4,.000029)
        p.finish()
    hands=pivot('松鼠 · 捧果',group,(0,-.061,.076),torso,.026)
    motion(hands,lambda t:((0,-.061-.009*nibble(t),.078+.008*nibble(t)-.009*alert(t)),
                           (-.213+.076*sin(7*t),.063*sin(t*4),0),None))
    p=Part('松鼠 · 前爪',group,parent=hands)
    for s in (-1,1):
        path=bezier((.037*s,.043,.019),(.063*s,.004,-.026),(.042*s,-.026,-.007),(.022*s,-.036,.008),12)
        p.tube('hazel',path,[.021-.007*i/12 for i in range(13)],16)
        p.ball('hazel',(.022*s,-.037,.008),(.012,.013,.017),18,12)
        for i in range(4):
            p.ball('honey',(.015*s,-.051,.015-i*.006),(.0105,.004,.004),12,8,az(.491*s))
    p.finish()
    nut=acorn(group,hands,(0,-.038,.009))
    nut.rotation_euler.y=.21
    if fur:
        fur_group=layer('松鼠 · 毛发',group,2)
        hair('松鼠 · 绒毛',fur_group,head,cheeks,46000,.00366,98,True,('hazel','honey'))
        hair('松鼠 · 尾毫',fur_group,brush,tail,46000,.019,73,False,('russet','honey'),comb)
        hair('松鼠 · 身毛',fur_group,torso,back,22000,.005,89,False,('russet','honey'))
        hair('松鼠 · 胸毛',fur_group,torso,bib,11000,.004,91,False,('cream','flax'))
        hair('松鼠 · 腿毛',fur_group,root,feet,13000,.004,92,False,('chestnut','hazel'))
    light(group,'松鼠 · 反光',(-.322,-.546,.639),(0,0,.185),4.38,(.38,.56),(1.,.89,.74),parent=root)
    light(group,'松鼠 · 发丝',(.408,.285,.475),(0,0,.17),4.67,(.23,.46),(1.,.775,.517),parent=root)
    return root
