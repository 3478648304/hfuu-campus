# SPDX-License-Identifier: MIT
"""Plaza, grounds and the small details seen in the approach shots."""
import random
from math import pi, tau, cos, sin, sqrt
from mathutils import Vector, Matrix
from geometry import Part, circle, bezier
from hall import C, DECK, CAT


def leaf(p, mat, start, vector, width, twist=.0, lift=.035):
    """Ridged leaf, with a changing midrib slope and folded edges."""
    v = Vector(vector)
    u = Vector((-v.y,v.x,0)).normalized()
    r = Vector(start)
    a = len(p.v)
    for j,t in enumerate((0.,.23,.57,.825,1.)):
        w = width*(.053,.736,1.,.59,.016)[j]
        b = r+v*t+Vector((0,0,lift*4*t*(1-t)))
        p.v.extend([b-u*w+Vector((0,0,-w*(.21+twist*t))), b,
                    b+u*w+Vector((0,0,w*(twist*t-.21)))])
        if j:
            j0=a+(j-1)*3
            p._faces([(j0,j0+3,j0+4,j0+1),(j0+1,j0+4,j0+5,j0+2)],mat,True)


def plant(h,x,y,scale,seed,variety=0):
    rng=random.Random(seed)
    p=h.part(h.ground,'盆栽 %02d · 卷边陶盆'%seed)
    tall=.485*scale
    top=DECK+tall
    radius=(.193+.027*variety)*scale
    def ring(k,z):
        return [(x+radius*k*a,y+radius*k*b,DECK+tall*z)for a,b in circle(28)]
    profile=[(.66,0),(.77,.024),(.78,.083),(.755,.105),(.969,.89),
             (1.,.972),(.983,.995),(.923,1),(.879,.969),(.87,.875)]
    p.join_rings([ring(a,b)for a,b in profile],'pot' if seed%5 else 'entry')
    p.zrod('soil',x,y,top-.062*scale,top-.052*scale,radius*.862,28)
    p.finish(.003)
    branches=h.part(h.ground,'盆栽 %02d · 枝干'%seed)
    leaves=h.part(h.ground,'盆栽 %02d · 叶簇'%seed)
    n = 3 if variety==0 else 4
    for k in range(n):
        angle = k*tau/n+seed
        size = scale*rng.uniform(.76,1.25)
        base=Vector((x,y,top-.068*scale))
        end=Vector((x+.114*size*cos(angle),y+.115*size*sin(angle),
                    top+size*(.69 if variety==0 else .925)))
        q=bezier(base,base+Vector((.03*cos(angle),.03*sin(angle),size*.36)),
                 end+Vector((-.048,.023,-.205)),end,8)
        branches.tube('bark',q,[size*(.017-.0011*j)for j in range(9)],7)
        for j in range(6):
            a=angle+j*2.39
            start=q[rng.randrange(4,8)]
            l=size*rng.uniform(.12,.27)
            tip=end+Vector((l*cos(a),l*sin(a),size*rng.uniform(-.16,.22)))
            branches.rod('bark',start,tip,.0065*size,6,.0029*size)
            for ii in range(10):
                r=a+ii*2.398
                v=rng.uniform(.089,.205)*scale
                where=tip.lerp(start,rng.uniform(.01,.48))
                leaf(leaves,rng.choice(('leaf1','leaf1','leaf2','leaf3','leaf3','leaf4')),where,
                     (v*cos(r),v*sin(r),v*rng.uniform(-.95,.45)),v*.22,
                     rng.uniform(-.65,.65),v*rng.uniform(.27,.5))
        if variety:
            for j in range(22):
                a=angle+2.4*j
                v=size*rng.uniform(.15,.35)
                leaf(leaves,rng.choice(('leaf1','leaf2','leaf3')),end,
                     (cos(a)*v,sin(a)*v,rng.uniform(-.28,.29)*scale),
                     .024*scale,.21,.145*scale)
    branches.finish()
    leaves.finish()


def paving(h):
    # Do not place a ground rectangle through the pool. All pads end at the shell.
    g=h.part(h.ground,'前场 · 人行石板与边缘拼缝')
    g.box('slate',0,35.4,.024,81.14,12.8,.071)
    rng=random.Random(257)
    for j in range(15):
        y=29.04+j*.785
        a,b=(-37.,36.)
        for i in range(74):
            x=a+i+.5
            if x>b:continue
            g.box('pave' if rng.random()<.176 else 'concrete',x,y+.39,.065,.994,.779,.03)
    g.finish()
    p=h.part(h.ground,'车道 · 西侧引路与东侧泊位')
    p.box('road',-44.062,1.2,.004,7.028,84.6,.119)
    p.box('road',8.23,-35.23,.003,106.44,12.47,.119)
    p.box('road',50.88,.2,.004,20.74,58.39,.118)
    p.box('road',50.86,36.585,.001,20.74,14.48,.118)
    p.box('road',0,42.39,.002,81.1,4.63,.121)
    p.box('road',-38.46,35.09,.003,4.181,12.02,.121)
    p.box('road',38.34,35.05,.003,4.238,12.07,.121)
    p.box('grass',64.21,-.34,-.083,5.76,81.29,.18)
    p.box('grass',-45.42,1.41,-.094,4.322,72.374,.164)
    for x in (43.35,51.521,60.88):
        p.box('stripe',x,.143,.066,.094,55.97,.003)
    for j in range(21):
        y=-26.4+j*2.64
        if abs(abs(y)-17.65)>2.31:
            p.box('stripe',48.27,y,.066,6.61,.085,.004)
            if j<20:
                for side in (-1,1):
                    p.box('rubber',45.148,y+1.32+side*.672,.124,.159,.423,.126)
                    p.box('yellow',45.151,y+1.32+side*.673,.19,.154,.143,.009)
    for j in range(32):
        x=-40.89+j*2.71
        if abs(x-13.25)>4.85:
            p.box('stripe',x,-31.76,.065,.086,5.33,.003)
    p.finish()
    p=h.part(h.ground,'临湖泊位 · 路缘、树池与排水井')
    for j in range(29):
        x=-38+j*2.698
        if abs(x-C)<8.31:continue
        p.box('stripe',x,38.984,.084,.095,4.934,.004)
        if j<28 and abs(x+2.698-C)>=8.31:
            for s in (-1,1):
                p.box('rubber',x+1.349+s*.623,40.427,.122,.514,.141,.096)
    for a,b in [(3.03,39.78),(-39.57,-29.53)]:
        p.box('grass',(a+b)*.5,30.74,.103,b-a,3.29,.097)
        p.box('entry',(a+b)*.5,32.375,.14,b-a+.13,.129,.14)
        for x in (a,b):
            p.box('entry',x,30.69,.14,.12,3.36,.141)
    for y in (-23.,-11.,3.45,14.21,24.04):
        p.box('grass',44.23,y,.086,7.18,1.065,.105)
        for s in (-1,1):
            p.box('entry',44.2,y+s*.56,.1,7.09,.112,.123)
    for x,y in [(C+3.92,34.177),(C-5.996,35.06),(10.84,33.38),(35.61,34.168)]:
        p.zrod('frame',x,y,.079,.084,.318,36)
        p.zrod('slate',x,y,.084,.087,.299,36)
        for j in range(-5,6):
            z=j*.046
            p.box('frame',x+z,y,.0879,.015,2*sqrt(.263**2-z*z),.002)
    for y in [-14.87,0,12.2]:
        p.box('slate',51.08,y,.066,.48,.65,.015)
        for j in range(9):
            p.box('rubber',51.08,y-.241+.06*j,.074,.403,.032,.003)
    p.finish()


def boundary(h):
    p=h.part(h.edge,'临路石墙、道闸和金属围杆')
    # Open drive from the road to the parking lane beside the gable.
    for a,b in [(-48.31,48.58),(62.12,66.21)]:
        n=round((b-a)/4.13)
        p.box('concrete',(a+b)*.5,-40.324,.302,b-a,.298,.787)
        p.box('return',(a+b)*.5,-40.322,.718,b-a,.347,.08)
        for z in (.89,1.75,2.09):
            p.box('frame',(a+b)*.5,-40.368,z,b-a,.078,.061)
        for j in range(n+1):
            x=a+(b-a)*j/n
            p.box('concrete',x,-40.33,1.117,.362,.39,2.293)
            p.box('return',x,-40.33,2.293,.419,.467,.114)
        for j in range(int((b-a)/.146)):
            x=a+(j+.5)*.146
            p.box('rubber',x,-40.313,1.534,.024,.027,1.628)
            if j%3==1:
                for s in (-1,1):
                    p.beam('frame',(x,-40.313,2.027),(x+.064*s,-40.313,2.212),.018)
    x0=59.081
    p.box('slate',x0,-40.362,1.158,6.37,.499,2.434)
    p.box('gap',x0,-40.362,2.431,6.51,.624,.128)
    for k in range(4):
        p.box('gap',x0,-40.621,.502+k*.496,6.193,.02,.012)
    for x in (55.917,62.218):
        p.box('slate',x,-40.41,1.264,.222,.605,2.591)
    p.box('frame',49.124,-39.838,.653,.383,.466,1.215)
    p.box('bronze',49.126,-38.944,.744,.215,.25,1.396)
    p.box('white',49.124,-39.838,3.084,.134,.157,3.966)
    for j in range(3):
        p.box('red',49.123,-39.924,2.365+j*1.226,.135,.022,.417)
    for x in (56.8,57.48,58.16,58.84):
        p.zrod('steel',x,-41.,.071,.474,.083)
        p.zrod('return',x,-41.,.474,.51,.085)
    p.finish(.003)
    p=h.part(h.edge,'沿街 · 合肥大学游泳馆铜字')
    p.sign('bronze','road',(x0,-40.68,1.561),(0,-1,0),.491,.081,width=5.303)
    p.finish()
    p=h.part(h.edge,'湖侧 · 围栏与门柱')
    for a,b in [(-40.,C-9.46),(C+10.52,52.918)]:
        p.box('slate',(a+b)/2,41.71,.238,b-a,.134,.389)
        for z in (.526,1.474,1.683):
            p.box('frame',(a+b)/2,41.716,z,b-a,.061,.047)
        for j in range(int((b-a)/.185)):
            x=a+(j+.5)*.185
            p.box('frame',x,41.71,1.06,.024,.027,1.487)
        for x in [a,b]:
            p.box('concrete',x,41.71,1.08,.35,.33,2.069)
    p.finish()


def lamps(h):
    p=h.part(h.ground,'前场 · 弯臂路灯')
    for x,y,angle in [(48.35,-31.616,0),(48.73,-12.26,0),(48.78,11.161,0),
                      (48.93,28.711,0),(33.91,-37.906,pi),(17.,41.36,-1.6),
                      (-26.85,41.42,-1.6),(-37.,-36.73,0)]:
        u,v=cos(angle),sin(angle)
        p.zrod('slate',x,y,.058,.19,.181,12)
        p.zrod('white',x,y,.18,6.28,.085,12,.046)
        q=bezier((x,y,6.259),(x,y,6.882),(x+.37*u,y+.37*v,6.966),
                 (x+1.135*u,y+1.135*v,6.988),9)
        p.tube('white',q,.046)
        R=Matrix.Rotation(angle,3,'Z')
        p.ball('frame',(x+1.33*u,y+1.33*v,7.012),(.451,.158,.089),16,8,rot=R)
        p.ball('led',(x+1.39*u,y+1.39*v,6.963),(.306,.121,.047),14,6,rot=R)
    p.finish()


def parking(h,items):
    """Park linked copies of original campus vehicles. No personal identifiers."""
    from geometry import layer,placed
    g=layer('52.10 · 泊位车辆与单车',h.group,2)
    def link(code,label,x,y,z,angle):
        original=items['a%d'%code]
        base=min(corner[2] for corner in original.bound_box)
        ob=placed('52 · '+label,original.data,g,(x,y,z-base),h.root)
        ob.rotation_euler.z=angle
    for j,code in [(0,355),(6,354),(7,356),(9,355),(13,357),(18,358)]:
        link(code,'东侧泊位',47.85,-26.4+(j+.5)*2.64,.063,pi if j in (0,7) else 0.)
    for j,code in [(1,354),(6,355),(7,358),(18,355),(23,357),(26,354)]:
        link(code,'北侧泊位',-38+(j+.5)*2.698,38.594,.08,.5*pi if j%2 else -.5*pi)
    for j,code in [(3,355),(4,357),(14,354),(24,355),(26,357)]:
        link(code,'南侧泊位',-40.89+(j+.5)*2.71,-31.815,.0625,.5*pi if j%2 else -.5*pi)
    for code,x,y,rot in [(185,1.18,33.632,-.24),(183,2.31,33.89,.13),
                          (187,3.48,33.66,-.1),(181,4.51,33.82,.15),(182,5.60,33.7,-.21),
                          (179,-18.21,32.749,.156),(187,-19.41,32.571,-.13)]:
        link(code,'台阶旁两轮车',x,y,.08,rot)


def outside(h):
    paving(h)
    boundary(h)
    lamps(h)
    pattern=[(2.944,26.917,.93),(3.906,27.311,.84),(4.89,27.341,1.02),
             (5.114,28.075,.93),(5.366,28.926,1.21),(5.891,29.331,1.085)]
    for s in (-1,1):
        for j,(a,b,r) in enumerate(pattern):
            plant(h,C+s*a,b,r,j+1+(6 if s==1 else 0),int(j in (2,4)))
