# SPDX-License-Identifier: MIT
"""52 栋，局部建模坐标。北面是入口，东侧为泳池。单位为米。"""
import math
from math import cos, sin, pi, tau
import random
from mathutils import Vector
from geometry import Part, layer, pivot, circle, bezier
from surfaces import light
from kitten import make_cat

LOCATION = (332., -557., 0.)
X, Y = 40.5, 29.0
C = -6.96                   # 主入口中心相对建筑中心的偏移
HEIGHT, LINTEL, DECK = 14.89, 9.48, 1.06
PITCH, OPENING = 3.48, 2.33
CAT = (C+3.36,29.24,DECK)
NORTH_BAYS = [C-(8.03+PITCH*j) for j in reversed(range(7))] + [
              C+(8.03+PITCH*j) for j in range(11)]
SIDE_BAYS = [(j-6)*3.53 for j in range(13)]


class Hall:
    def __init__(self, parent, xyz, fur=True):
        self.group = layer('01　52 栋｜游泳馆', parent, 4)
        self.root = pivot('52 · 建筑与前场总定位', self.group, xyz, size=1.2)
        self.root['center_parts'] = True
        self.root['备注'] = '主体约 81 × 58 m，照片和总图推拟。没有测绘坐标。'
        self.root['朝向'] = '局部正 Y 朝北，临湖主入口。正 X 朝东，停车区。'
        self.wall = layer('52.1 · 白色板墙与高窗', self.group, 5)
        self.cover = layer('52.2 · 双跨屋面与设备带', self.group, 5)
        self.entry = layer('52.3 · 凹廊与主入口', self.group, 4)
        self.ground = layer('52.4 · 石阶、铺地与绿化', self.group, 4)
        self.edge = layer('52.5 · 侧门与南侧围界', self.group, 4)
        self.inside = layer('52.6 · 泳池、回廊与波浪顶', self.group, 3)
        self.water = layer('52.7 · 水面、浮标与出发台｜隐藏可看空池', self.group, 3)
        self.fur = fur
        self.lights = layer('52.9 · 场馆照明', self.group, 2)

    def part(self, group, title):
        return Part('52 · '+title,group,parent=self.root)

    def lamp(self, name, source, target, energy, size, color=(1.,1.,1.)):
        return light(self.lights,'52 · '+name,source,target,energy,size,color,parent=self.root)

    def elevations(self):
        # A common u/v module makes every recess, transom and opening actual geometry.
        # Positive v points outside on all four sides.
        for side, tag in enumerate(('北','东','南','西')):
            half, distance = (X,Y) if side%2==0 else (Y-.69,X)
            sign = 1 if side in (0,1) else -1
            def pos(u, v, z):
                d = sign*(distance+v)
                return (u,d,z) if side%2==0 else (d,u,z)
            def box(part, mat, u, v, z, w, d, h):
                size = (w,d,h) if side%2==0 else (d,w,h)
                part.box(mat,*pos(u,v,z),*size)
            piers = self.part(self.wall,tag+'面 · 主墙与窗洞')
            panels = self.part(self.wall,tag+'面 · 挂板竖缝与压边')
            transoms = self.part(self.wall,tag+'面 · 竖梃与横料')
            glass = self.part(self.wall,tag+'面 · 窗玻璃')
            awning = self.part(self.wall,tag+'面 · 外推扇与撑杆')
            def panel(a,b,bottom,top,full=True):
                if b-a<.001:
                    return
                box(piers,'porcelain',(a+b)/2,-.346,(bottom+top)/2,b-a,.692,top-bottom)
                count = max(1,round((b-a)/.72))
                for j in range(count+1):
                    u=a+(b-a)*j/count
                    if j==count:
                        u-=.012
                    elif j==0:
                        u+=.012
                    if full or j in (0,count) or (count>1 and j%2):
                        box(panels,'seam',u,.008,(top+bottom)/2,.019,.019,top-bottom-.012)
                for h in [2.4,4.77,7.12,LINTEL,12.18]:
                    if bottom<h<=top:
                        box(panels,'seam',(a+b)/2,.018,h,b-a-.006,.016,.021)
            panel(-half,half,LINTEL,HEIGHT)
            if side==0:
                bays = [(u,OPENING,'window') for u in NORTH_BAYS]+[(C,11.56,'portal')]
            elif side==2:
                bays = [((j-10)*PITCH,OPENING,'window') for j in range(21)]
            else:
                bays = [(u,2.32,'window') for u in SIDE_BAYS]
            end=-half
            for j,(u,w,kind) in enumerate(sorted(bays)):
                panel(end,u-w/2,-.10,LINTEL,False)
                end=u+w/2
                if kind=='portal':
                    continue
                exit_door = (side in (1,3) and j in (1,11)) or (side==0 and j==3)
                low = DECK if exit_door else .43
                box(piers,'porcelain',u,-.346,(low-.11)/2,w,.692,low+.11)
                box(panels,'seam',u,-.233,low+.009,w-.01,.5,.047)
                deep=-.466
                for f in [-.5,0,.5]:
                    box(transoms,'frame',u+f*(w-.067),deep,(low+LINTEL)/2,.077,.155,LINTEL-low)
                bars = [low+.048]+[z for z in [1.375,2.331,3.321,4.372,5.385,6.394,7.405,8.418]
                                     if not (exit_door and z<3.)]+[LINTEL-.048]
                for z in bars:
                    box(transoms,'frame',u,deep+.003,z,w-.088,.139,.078)
                lit = (side==1 or (side%2==0 and u>5.6))
                for row,(z1,z2) in enumerate(zip(bars,bars[1:])):
                    for k in (-1,1):
                        window_material = 'lightpane' if lit else 'glass'
                        if (side==0 and not lit and u>-12.) or exit_door:
                            window_material='pane'
                        centre = u+k*w*.248
                        h = z2-z1-.053
                        opened = ((side==0 and j in (8,10,12) and row in (4,5) and k==1)
                                  or (lit and row==1 and j%4==0 and k==-1))
                        if not opened:
                            box(glass,window_material,centre,deep-.014,(z1+z2)*.5,
                                w*.5-.055,.018,h)
                        else:
                            bottom,top = (.022,z1+.035),(-.46,z2-.028)
                            for l in (-1,1):
                                a=centre+l*(w*.25-.054)
                                awning.beam('frame',pos(a,*bottom),pos(a,*top),.048)
                                awning.rod('steel',pos(a,-.45,z1+.11),
                                           pos(a,-.04,z1+.17),.012,6)
                            for v,z in (bottom,top):
                                box(awning,'frame',centre,v,z,w*.5-.08,.043,.052)
                            a,b=centre-w*.25+.06,centre+w*.25-.06
                            awning.face('pane',pos(a,*bottom),pos(b,*bottom),pos(b,*top),pos(a,*top))
                if exit_door:
                    for k in (-1,1):
                        a=u+.107*k
                        box(transoms,'steel',a,deep+.133,DECK+1.15,.035,.042,.93)
                        for z in (DECK+.82,DECK+1.48):
                            box(transoms,'steel',a,deep+.058,z,.034,.155,.034)
            panel(end,half,-.10,LINTEL,False)
            piers.finish(.012)
            panels.finish()
            transoms.finish(.004)
            glass.finish()
            if awning.v:
                awning.finish()
        # Return soffit and the back-of-house walls separated from the glazed pool hall.
        p=self.part(self.wall,'西跨 · 内衬与交通带')
        p.box('shade',-17.34,-1.16,.47,44.95,54.23,1.168)
        p.box('shade',-14.7,-2.65,6.2,.2,51.23,11.4)
        p.box('dark',-4.1,-3.8,6.76,.23,47.36,11.55)
        p.box('plaster',-5.17,19.86,5.97,18.8,.18,10.04)
        p.box('plaster',C,27.35,LINTEL+.035,11.58,3.12,.12)
        for a in (C-5.77,C+5.77):
            p.box('return',a,27.44,5.2,.13,2.65,8.46)
        p.finish()
        q=self.part(self.wall,'西北角 · 楼号铭牌与百叶')
        q.box('return',-38.95,29.06,6.21,1.36,.084,.75)
        q.sign('indigo','number',(-38.86,29.116,6.225),(0,1,0),.503,.033)
        q.box('indigo',-39.433,29.118,6.097,.091,.029,.079)
        for u in (-39.53,-38.37):
            for z in (5.916,6.504):
                q.rod('silver',(u,29.104,z),(u,29.134,z),.018,9)
        for u in (26.03,-26.03):
            q.box('frame',-40.54,u,5.28,.059,1.53,.58)
            for i in range(6):
                q.box('seam',-40.58,u,5.04+i*.093,.074,1.54,.035)
        q.finish(.002)

    def roof(self):
        caps=self.part(self.cover,'双跨直立锁边屋盖')
        for a,b in [(-39.82,-11.88),(5.27,39.82)]:
            caps.box('roof',(a+b)/2,0,13.97,b-a,56.7,.36)
            for j in range(1,round((b-a)/.58)):
                x=a+j*.58
                caps.box('white',x,0,14.178,.036,56.59,.061)
            for u in (a,b):
                caps.box('seam',u,0,14.18,.126,56.62,.27)
                caps.box('white',u,0,14.327,.16,56.62,.036)
        caps.box('return',-3.31,0,13.28,17.12,56.66,.24)
        for u in (-11.88,5.27):
            caps.box('seam',u,0,13.84,.164,56.58,.92)
        for s in (-1,1):
            caps.box('white',0,s*28.654,14.923,81.042,.764,.072)
            caps.box('white',s*40.152,0,14.923,.742,56.521,.072)
        caps.finish()
        p=self.part(self.cover,'中间低跨 · 风管、风机与检修带')
        for i in range(6):
            y=-22.45+i*8.98
            p.box('seam',-7.58,y,14.24,6.53,5.23,1.68)
            for j in range(8):
                p.box('shade',-7.58,y-2.25+j*.637,15.092,6.06,.438,.048)
            for s in (-1,1):
                p.box('white',-7.58+s*3.21,y,15.135,.089,5.18,.138)
                p.box('shade',-7.58,y+s*2.622,14.21,5.9,.063,.94)
                for j in range(6):
                    p.box('seam',-7.58,y+s*2.67,13.85+.15*j,5.83,.11,.061)
            p.box('return',1.24,y,14.15,5.43,3.33,1.42)
            for x in (-.01,2.49):
                p.zrod('frame',x,y,14.86,14.923,.936,28)
                p.zrod('steel',x,y,14.923,14.973,.201,16)
                for j in range(12):
                    a=pi*j/6
                    p.beam('seam',(x+.21*cos(a),y+.21*sin(a),14.94),
                           (x+.9*cos(a),y+.9*sin(a),14.94),.031,.034)
            p.box('porcelain',-2.98,y,14.,1.18,8.936,1.18)
            p.box('porcelain',-3.78,y,14.1,1.01,1.74,.92)
            p.box('porcelain',-1.9,y,13.99,1.33,1.71,.85)
        p.finish(.013)
        q=self.part(self.cover,'东檐 · 立体馆名与背架')
        q.sign('blue','roof',(40.11,-11.7,16.14),(1,0,0),1.43,.112)
        for z in (15.53,16.16,16.76):
            q.box('steel',39.99,-11.70,z,.092,12.63,.065)
        for j in range(10):
            y=-17.95+j*1.38
            q.zrod('steel',39.956,y,14.69,16.88,.043,8)
            q.rod('steel',(38.68,y,14.22),(39.95,y,16.4),.034,8)
        q.finish()
        q=self.part(self.wall,'东南角 · 游泳馆、羽毛球馆、击剑馆')
        for j,k in enumerate(('wall1','wall2','wall3')):
            q.sign('indigo',k,(38.23,-29.105,11.55-1.48*j),(0,-1,0),.79,.161,width=3.11)
        q.finish()


    def north_entry(self):
        p=self.part(self.entry,'门厅 · 内凹玻璃通廊和吊顶')
        for s in (-1,1):
            x=C+s*5.58
            p.box('glass',x,27.515,3.025,.037,2.86,3.914)
            p.box('glass',x,27.515,7.324,.034,2.83,3.949)
            for y in [26.16,27.1,28.02,28.911]:
                p.box('frame',x,y,5.231,.107,.092,8.43)
            for z in [1.13,2.6,3.9,4.48,5.4,6.98,8.12,9.29]:
                p.box('frame',x,27.512,z,.102,2.893,.087)
        p.box('white',C,27.534,9.374,11.216,3.03,.123)
        p.box('white',C,26.287,4.913,11.2,.36,.85)
        p.box('glass',C,26.158,7.326,11.32,.04,3.958)
        p.box('plaster',C,23.18,4.601,11.49,6.25,.224)
        p.box('entry',C,23.13,.975,11.37,6.154,.149)
        p.box('return',C,20.085,2.737,11.5,.24,3.427)
        for j in range(9):
            p.box('frame',C+(j-4)*1.385,26.208,7.3,.078,.115,4.046)
        for z in (5.39,5.79,6.64,7.54,8.33,9.205):
            p.box('frame',C,26.216,z,11.143,.109,.082)
        for a in [-3.3,0.,3.3]:
            for i in range(3):
                p.box('light',C+a,21.79+1.36*i,4.475,.76,.298,.041)
        p.box('wood',C,21.34,1.619,5.572,.771,1.166)
        p.box('slate',C,21.341,2.209,5.673,.813,.084)
        p.finish(.008)
        # Recessed reflections continue through the glazed doors. The desk and
        # wall panels are an interpretation, separate from the recorded exterior.
        p=self.part(self.entry,'门厅 · 接待台与背景板（示意）')
        p.box('wood',C,20.221,2.89,6.97,.044,2.98)
        for j in range(47):
            p.box('wood',C+(j-23)*.147,20.256,2.89,.111,.033,2.95)
        p.box('slate',C,20.318,3.227,4.93,.117,1.31)
        p.sign('silver','atrium',(C,20.402,3.28),(0,1,0),.505,.048,width=2.37)
        p.box('seam',C,20.295,3.978,6.23,.246,.127)
        p.box('light',C,20.36,3.903,5.78,.072,.026)
        p.box('frame',C,21.771,1.64,5.267,.074,.765)
        for j in range(36):
            p.box('wood',C+(j-17.5)*.145,21.818,1.64,.121,.049,.755)
        for side in (-1,1):
            x=C+side*1.538
            p.box('frame',x,21.284,2.274,.321,.197,.041)
            p.box('frame',x,21.291,2.369,.066,.077,.176)
            p.box('frame',x,21.33,2.547,.523,.069,.313)
            p.box('silver',x,21.366,2.547,.11,.004,.021)
            x=C+side*3.857
            p.box('frame',x,20.266,2.391,1.272,.105,2.719)
            p.box('glass',x,20.343,2.338,1.132,.073,2.559)
            p.box('seam',x+.436*side,20.39,2.1,.041,.033,.547)
        p.finish()
        rail=self.part(self.entry,'黑色门框与通高不锈钢拉手')
        g=self.part(self.entry,'玻璃门扇与固定亮窗')
        for z in (1.105,3.77,4.474):
            rail.box('frame',C,26.3,z,11.207,.14,.107)
        for j in range(11):
            x=C+(j-5)*1.11
            rail.box('frame',x,26.301,2.795,.085,.137,3.384)
            if j<10:
                g.box('pane',x+.555,26.27,4.113,1.04,.023,.626)
                g.box('door' if 2<=j<8 else 'glass',x+.555,26.273,2.434,1.032,.025,2.586)
                if 2<=j<8:
                    rail.box('frame',x+.555,26.324,1.171,1.058,.084,.071)
                    rail.box('frame',x+.555,26.323,3.681,1.018,.091,.055)
                    for s in (-1,1):
                        rail.box('steel',x+.555+s*.487,26.349,3.612,.067,.056,.112)
        for j in (-1,0,1):
            for s in (-1,1):
                x=C+2.22*j+s*.109
                rail.zrod('handle',x,26.465,1.626,3.083,.0225,16)
                for z in [1.8,2.924]:
                    rail.rod('steel',(x,26.273,z),(x,26.46,z),.018,10)
        g.finish()
        rail.finish(.003)
        p=self.part(self.entry,'乳白雨棚 · 八根挑梁和分段圆边')
        glass=self.part(self.entry,'架空玻璃雨棚 · 分格与三盏筒灯')
        for j in range(8):
            x=C+(j-3.5)*1.466
            p.box('white',x,28.482,5.09,.174,4.389,.25)
        for j in range(6):
            p.box('seam',C,26.569+j*.721,5.221,10.86,.073,.087)
        for j in range(7):
            for i in range(5):
                glass.box('eave',C+(j-3)*1.466,26.931+i*.721,5.269,1.437,.702,.023)
        for d in (-1,1):
            p.box('white',C+d*5.98,29.723,5.132,1.19,1.51,.362)
            p.box('white',C+d*5.575,28.231,5.079,.367,3.6,.44)
        # Connect the centre fascia panel to the two inner cantilevers.
        p.box('white',C,30.242,5.173,13.202,.22,.249)
        for j in range(11):
            x=C+(j-5)*1.215
            # A folded fascia with the radiused upper lip visible from pavement level.
            profile=[(30.229,4.956),(30.581,4.956),(30.929,5.031),
                     (31.22,5.155),(31.3,5.207),(31.332,5.299),
                     (31.307,5.384),(31.223,5.429),(30.229,5.429)]
            rings=[[(x+dx,y,z) for y,z in profile]for dx in (-.605,.605)]
            p.join_rings(rings,'white',smooth=False)
        for j in (-1,0,1):
            x=C+j*2.94
            p.zrod('seam',x,28.632,5.04,5.225,.176,24)
            glass.zrod('light',x,28.632,5.028,5.042,.151,24)
        for x in [C-5.15,C-2.15,C+2.15,C+5.15]:
            p.rod('frame',(x,26.31,7.95),(x,30.31,5.35),.038,10)
        # The lip is already rounded in profile. Bevels collapsed the thin edges.
        p.finish()
        glass.finish()
        p=self.part(self.entry,'馆名 · 方框和斜撑')
        for j in (-1,0,1):
            x=C+j*2.768
            for k in [-1,1]:
                a=x+k*.531
                p.zrod('steel',a,30.569,5.412,6.625,.016,8)
                p.rod('steel',(a,29.591,5.347),(a,30.57,6.573),.012,8)
            for z in (5.43,5.63,6.134,6.618):
                p.box('steel',x,30.569,z,1.076,.024,.026)
        p.finish()
        p=self.part(self.entry,'游  泳  馆 · 独立蓝字')
        # Three custom faces share the axes of their individual steel supports.
        p.sign('blue','canopy',(C,30.641,6.074),(0,1,0),1.024,.121)
        p.finish()
        self.lamp('门厅透光',(C,24.85,4.265),(C,26.,1.),126,(5.,1.2),(1.,.92,.79))
        self.lamp('大厅背景墙',(C,22.14,4.32),(C,20.44,2.57),81,(5.1,1.36),(1.,.89,.74))
        self.lamp('雨棚反光',(C,30.11,4.789),(C,27.59,1.),172,(8.,1.28),(.88,.944,1.))

    def stairs(self):
        step=self.part(self.ground,'正门 · 七级花岗石台阶及拼缝')
        step.box('entry',C,28.052,.529,13.72,3.842,1.062)
        # Horizontal joints and the non-slip edging are proud by a few millimetres.
        for j in range(7):
            z=DECK-.139*j
            y=30.156+j*.372
            step.box('entry',C,y,(z+.024)/2,13.72+.034*j,.37,z-.024)
            step.box('seam',C,y+.128,z+.001,13.652+.034*j,.017,.003)
            for i in range(-6,7):
                step.box('gap',C+i*1.042+(.46 if j%2 else 0.),y+.001,z+.0013,.0048,.356,.0021)
        step.box('cherry',C,26.779,DECK+.006,2.36,.817,.013)
        step.finish(.005)
        # Ramp alongside the recessed exit. Its upper landing is beside the top step.
        p=self.part(self.ground,'西侧坡道与银色扶手')
        a,b=C-6.84,C-17.52
        p.box('entry',a-.714,30.05,.541,1.43,2.117,1.038)
        lo,hi=b,a-1.428
        rings=[[(x,y,z) for y,z in [(29.012,.015),(31.104,.015),(31.104,h),(29.012,h)]]
               for x,h in [(lo,.1),(hi,DECK)]]
        p.join_rings(rings,'concrete',smooth=False)
        for y in (29.099,31.019):
            for k in range(9):
                x=lo+(hi-lo)*k/8
                z=.1+(DECK-.1)*k/8
                p.zrod('steel',x,y,z,z+1.03,.026,10)
                p.zrod('steel',x,y,z,z+.051,.064,12)
            for z in (.17,.38,.59,.8,1.035):
                p.rod('silver',(lo,y,.1+z),(hi,y,DECK+z),.027 if z>1 else .012,10)
                p.rod('silver',(hi,y,DECK+z),(a,y,DECK+z),.027 if z>1 else .012,10)
            p.zrod('steel',a,y,DECK,DECK+1.035,.029)
        p.finish()
        for x0 in (C+6.698,C-6.698):
            p=self.part(self.ground,'台阶侧缘 · 收口')
            p.box('return',x0,29.546,.499,.291,1.078,.96)
            p.finish(.009)

    def exits(self):
        # Two small canopies on each gable and an additional one west of the north doors.
        for side, u in [(1,-17.65),(1,17.65),(-1,-17.65),(-1,17.65),(0,NORTH_BAYS[3])]:
            p=self.part(self.edge,'侧门 · 吊杆玻璃雨篷、栏杆及踏步')
            def pos(a,v,z):
                return (side*(X+v),u+a,z) if side else (u+a,Y+v,z)
            def b(mat,a,v,z,w,d,h):
                p.box(mat,*pos(a,v,z),*((d,w,h) if side else (w,d,h)))
            w=4.03 if side else 6.89
            b('concrete',0,.664,.555,w,2.349,1.009)
            for j in range(6):
                h=.922-j*.138
                b('entry',0,2.006+j*.319,(h+.063)*.5,w-.02,.317,h-.063)
            for j in range(8):
                b('frame',w*(j-3.5)/7,1.361,4.147,.067,2.91,.125)
            b('eave',0,1.348,4.237,w+.138,2.936,.041)
            for v in (.068,2.783):
                b('frame',0,v,4.151,w+.167,.107,.128)
            for s in (-1,1):
                a=s*(w/2-.075)
                p.rod('steel',pos(a,.012,6.518),pos(a,2.678,4.254),.034,9)
                if not side:
                    p.rod('steel',pos(a*.33,.012,6.518),pos(a*.33,2.678,4.254),.034,9)
                for v in (.153,.961,1.757):
                    p.rod('steel',pos(a,v,DECK),pos(a,v,DECK+1.094),.026,10)
                for z in (1.236,1.455,1.674,1.893,2.152):
                    p.rod('silver',pos(a,.065,z),pos(a,1.779,z),.014 if z<2 else .027)
            p.finish(.005)

    def character(self):
        self.cat = make_cat(self.group,CAT,pi+.16,self.fur)
        self.cat.parent = self.root
        x,y,z=CAT
        # These low-output cards imitate the soft reflection from the white soffit.
        self.lamp('猫 · 眼神光',(x+.415,y+.61,z+.695),(x,y,z+.22),4.1,(.38,.51),(1.,.92,.81))
        self.lamp('猫 · 柔边光',(x-.36,y-.29,z+.56),(x,y,z+.2),6.2,(.32,.44),(.8,.895,1.))


    def outside(self):
        import forecourt
        forecourt.outside(self)


    def interior(self):
        import natatorium
        natatorium.interior(self)

    def build(self):
        self.elevations()
        self.roof()
        self.north_entry()
        self.stairs()
        self.exits()
        self.outside()
        self.interior()
        self.character()
        return self
