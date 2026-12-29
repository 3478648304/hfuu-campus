# SPDX-License-Identifier: MIT
"""Fine street furniture. All additions are grouped separately for easy removal."""
from math import sin,cos,tau
import random
from mathutils import Vector
from geometry import layer, Part, circle, placed
from surfaces import surface, light
from wildlife import az, ax, ay


def finishes():
    surface('curb','路缘 / 浅灰花岗岩','b7b3a9',.746,grain=(36,.29,.0013))
    surface('line','铺地 / 石材缝','807e70',.794)
    surface('blind','人行道 / 导向砖','c1aa71',.736,grain=(37,.17,.0017))
    surface('frameIron','格栅 / 铸铁','414246',.417,.48)
    surface('rain','阴影 / 格栅','20212a',.647)
    surface('loam','树池 / 腐殖土','514134',.86,grain=(31,.37,.007))
    for i,c in enumerate(['6e7427','ae7b2c','c39238','ad5531','668341','7c613f','94a341']):
        surface('dry'+str(i),'落叶 / '+str(i),c,.674,sheen=.1)
    for i,c in enumerate(('c8beb1','c2bbaf','b5b5ab','cecebf','a49f93','adb2a7')):
        surface('tile'+str(i),'树下铺地 / '+str(i),c,.69,grain=(21,.17,.0019))


def curb(group,side):
    rng=random.Random(887+side)
    sign=1 if side==0 else -1
    x0=31. if not side else 40.
    p=Part('环路 · 路缘与雨箅 %d'%side,group)
    for j in range(133):
        y=-46.5-j
        p.box('curb',x0-.065*sign,y,.078,.137,.991,.067)
        if j%19==4:
            x=x0+.233*sign
            p.box('frameIron',x,y,.093,.431,.733,.003)
            for i in range(14):
                p.box('rain',x,y-.302+i*.046,.095,.341,.027,.003)
            p.box('frameIron',x,y,.097,.024,.691,.002)
    p.finish()
    p=Part('环路 · 方向线和白边 %d'%side,group)
    p.box('stripe',x0+sign*.225,-112,.0936,.082,132.,.002)
    if not side:
        for i in range(17):
            p.box('stripe',35.5,-48.7-i*8,.094,.098,3.92,.003)
    p.finish()
    p=Part('行道树 · 方形树池 %d'%side,group)
    tx=27.7 if not side else 41.8
    for j in range(18):
        y=-49-7*j
        p.box('loam',tx,y,.063,.968,.968,.006)
        for s in (-1,1):
            p.box('curb',tx+s*.512,y,.07,.063,1.08,.024)
            p.box('curb',tx,y+s*.512,.07,.954,.063,.024)
        for u in range(-9,10):
            a=u*.049
            b=.21 if abs(u)<5 else 0.
            h=.466-b
            for s in (-1,1):
                p.box('frameIron',tx+a,y+(b+h/2)*s,.071,.012,h,.011)
    p.finish()
    p=Part('环路 · 横向分缝 %d'%side,group)
    for j in range(222):
        y=-46.19-.6*j
        p.box('line',x0-sign*1.53,y,.061,2.76,.008,.0016)
    for i in range(5):
        p.box('line',x0-sign*(.14+.6*i),-112.7,.0612,.009,133.,.0018)
    p.finish()
    p=Part('环路 · 落叶 %d'%side,group)
    for j in range(785):
        x=x0+sign*rng.uniform(-2.68,1.087)
        y=rng.uniform(-152,-48)
        if -.17<sign*(x-x0)<0:continue
        z=.0946 if sign*(x-x0)>0 else .0638
        c=Vector((x,y,z))
        a=rng.random()*tau
        length=rng.uniform(.048,.13)
        d=Vector((cos(a),sin(a),0))
        e=Vector((-sin(a),cos(a),0))
        mid=c+.48*length*d+Vector((0,0,.009))
        near=mid-Vector((0,0,.006))
        p.add('dry'+str(rng.randrange(7)),[c,near+length*.178*e,mid,near-length*.169*e,c+length*d],
              [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],True)
    p.finish()


def walk(group):
    p=Part('校训广场 · 石材接缝',group)
    for i in range(42):
        x=-928.7+1.49*i
        p.box('line',x,186.97,.1206,.0066,21.871,.0011)
    for i in range(21):
        p.box('line',-898.,176.13+i*1.04,.12085,61.931,.0066,.0012)
    p.finish()
    p=Part('南湖边 · 下坡过街线',group)
    for i in range(9):
        p.box('stripe',335.,-505.43-i*.886,.0535,3.07,.377,.0029)
    p.finish()
    p=Part('南湖边 · 路缘石',group)
    for j in range(107):
        x=282.28+j
        if abs(x-335.)<2.27:continue
        for y in (-504.934,-513.07):
            p.box('curb',x,y,.047,.99,.117,.087)
    p.finish()


def build(parent=None):
    finishes()
    g=layer('08　步道与行道树池 · 景观补充',parent,7)
    curb(g,0)
    curb(g,1)
    walk(g)
    southern_approach(g)
    # Broad, dim cards reproduce the bounce from the pale limestone paving.
    light(g,'林荫道 · 铺地反光',(31.,-58.7,3.11),(29.,-62.,1.22),79.,(3.,6.),(1.,.908,.782))
    light(g,'连廊 · 路面反光',(-830.27,210.7,3.06),(-825.,210.,1.),92.,(4.4,6.2),(1.,.934,.82))
    light(g,'湖边 · 车道天光',(349.88,-508.18,3.64),(346.08,-507.3,1.32),245.,(6.,3.75),(1.,.91,.828))
    return g



def southern_approach(group):
    """Join the stone forecourt to the road at y=-627, including dropped kerbs."""
    p=Part('紫蓬路 · 临街与入口衔接',group)
    # The southern strip of the previous model stops 16.5 m short of the road.
    for a,b in ((141.1,377.14),(388.23,459.64)):
        p.box('grass',(a+b)/2,-615.81,-.051,b-a,20.62,.151)
        p.box('curb',(a+b)/2,-625.392,.013,b-a,3.255,.175)
        p.box('curb',(a+b)/2,-605.576,.017,b-a,.156,.135)
        for x in (a+1.2,b-1.2):
            p.box('curb',x,-625.604,.101,1.82,1.816,.007)
    p.box('curb',382.685,-612.4,-.088,11.132,29.26,.093)
    for x in (377.521,387.87):
        p.box('curb',x,-613.85,.043,.733,26.314,.123)
    # A short level threshold over the existing pavement and a tapered apron.
    p.box('road',382.675,-601.66,.063,9.612,8.334,.053)
    p.box('curb',391.28,-598.01,.027,6.777,1.321,.123)
    for s in (-1,1):
        p.box('stripe',382.675+s*4.577,-601.68,.091,.081,8.21,.004)
    for x in (377.869,):
        rows=[(-605.82,.0895),(-608.17,.058),(-626.99,-.019)]
        for (y,z),(y2,z2) in zip(rows,rows[1:]):
            p.face('road',(x,y,z),(x,y2,z2),(x+9.612,y2,z2),(x+9.612,y,z))
    for k in range(46):
        x=146.+k*6.8
        if not 376.57<x<389:
            p.box('line',x,-625.039,.101,.013,3.158,.004)
            p.box('yellow',x,-626.894,.095,6.767,.168,.021)
    p.finish()
    row=Part('紫蓬路 · 沿街树池与矮篱',group)
    for x in (365.,368.4,371.8,375.2,391.7,395.1,398.5,401.9,405.3):
        row.box('curb',x,-610.9,.054,3.39,1.843,.133)
        row.box('loam',x,-610.9,.117,3.225,1.655,.038)
        # A low clipped hedge with free tips. Only nine beds receive leaf geometry.
        rng=random.Random(int(x*100))
        for j in range(13):
            center=Vector((x-.79+.359*(j%5),-610.9+.237*sin(j*2.34),.411+.062*cos(j)))
            size=Vector((.54,.48,.32))
            row.ball('blade'+str(1+j%3),center,size,9,5,
                     shape=lambda a,b,c:(a*rng.uniform(.84,1.13),b*rng.uniform(.84,1.13),c*rng.uniform(.82,1.12)))
            for k in range(61):
                a=k*2.399
                z=rng.uniform(-.52,1)
                r=(1-z*z)**.5
                p=center+Vector((size.x*r*cos(a),size.y*r*sin(a),size.z*z))*rng.uniform(.86,1.06)
                for u in range(4):
                    b=a+1.571*u+rng.uniform(-.44,.44)
                    d=Vector((cos(b),sin(b),rng.uniform(-.31,1.45)))*rng.uniform(.068,.13)
                    v=Vector((-sin(b),cos(b),rng.uniform(-.74,.67)))*rng.uniform(.024,.052)
                    m=p+.46*d
                    row.face('leaf'+str(rng.randrange(1,5)),p,m-v,p+d,m+v)
    row.finish()
