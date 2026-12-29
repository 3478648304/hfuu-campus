# SPDX-License-Identifier: MIT
"""泳馆内部。池宽、池长、层高为比例估计，不用于工程。"""
from math import pi, tau, sin, cos
from geometry import Part, circle
from hall import DECK

CENTER = 22.41
WEST, EAST = CENTER-12.5, CENTER+12.5
BOTTOM = -.99
LEVEL = DECK-.094


def pool(h):
    shell=h.part(h.inside,'池体 · 下沉底板与四面瓷砖壁')
    shell.box('tile',CENTER,0,BOTTOM-.102,25.32,50.32,.204)
    for s in (-1,1):
        shell.box('tile',CENTER+12.596*s,0,.035,.192,50.38,2.05)
        shell.box('tile',CENTER,25.096*s,.035,25.,.192,2.05)
    shell.finish()
    floor=h.part(h.inside,'池岸 · 蓝灰防滑地面、浅色排水带')
    for a,b in [(5.136,WEST-.192),(EAST+.192,39.821)]:
        floor.box('deck',(a+b)/2,0,.491,b-a,56.629,1.138)
    for s in (-1,1):
        floor.box('deck',CENTER,26.749*s,.491,25.384,3.115,1.138)
        x=CENTER+s*12.965
        floor.box('straw',x,0,DECK+.003,.251,50.967,.006)
        floor.box('tile',CENTER+s*12.667,0,DECK+.004,.319,50.38,.008)
        for j in range(3):
            floor.box('joint',x+s*(j-1)*.065,0,DECK+.007,.012,50.912,.004)
        floor.box('tile',CENTER,25.145*s,DECK+.006,25.01,.275,.012)
        floor.box('straw',CENTER,25.408*s,DECK+.002,25.637,.217,.004)
        for j in (-1,0,1):
            floor.box('joint',CENTER,s*(25.408+.052*j),DECK+.006,25.527,.013,.004)
        floor.box('plaster',39.486,14.17*s,1.308,.705,28.246,.508)
        floor.box('plaster',22.18,28.056*s,1.322,34.195,.595,.52)
    for i in range(4):
        for s in (-1,1):
            x=CENTER+s*(13.662+i*.728)
            floor.box('joint',x,0,DECK+.001,.008,56.,.002)
    for j in range(-37,38):
        for s in (-1,1):
            floor.box('joint',CENTER+s*15.04,j*.743,DECK+.001,3.7,.005,.002)
    floor.finish()
    grid=h.part(h.inside,'浅色砖缝 · 池壁与底板')
    for i in range(1,100):
        x=WEST+i*.25
        grid.box('joint',x,0,BOTTOM+.0006,.005,49.997,.0012)
        for s in (-1,1):
            grid.box('joint',x,s*24.999,.04,.005,.002,2.03)
    for j in range(1,200):
        y=-25+j*.25
        grid.box('joint',CENTER,y,BOTTOM+.001,24.998,.005,.002)
        for s in (-1,1):
            grid.box('joint',CENTER+s*12.499,y,.04,.002,.005,2.03)
    for z in [DECK-i*.25 for i in range(1,9)]:
        for s in (-1,1):
            grid.box('joint',CENTER,24.998*s,z,24.998,.004,.005)
            grid.box('joint',CENTER+s*12.498,0,z,.004,49.998,.005)
    grid.finish()
    p=h.part(h.inside,'十道黑线 · 转身十字与池底 T 线')
    for j in range(10):
        x=WEST+1.25+j*2.5
        p.box('lane',x,0,BOTTOM+.003,.212,46.04,.006)
        for s in (-1,1):
            p.box('lane',x,23.042*s,BOTTOM+.004,1.028,.209,.008)
            p.box('lane',x,s*24.994,.026,.215,.012,2.024)
            p.box('lane',x,s*24.991,.622,.503,.018,.215)
        for i in (-2,-1,0,1,2):
            p.box('lane',x, i*7.5,BOTTOM+.004,.423,.138,.008)
    p.finish()
    # The water and fittings are a separate collection to show the supplied empty-pool view.
    p=h.part(h.water,'水面 · 关闭本组可查看空池')
    p.face('water',(WEST,-25,LEVEL),(EAST,-25,LEVEL),(EAST,25,LEVEL),(WEST,25,LEVEL))
    p.finish()
    p=h.part(h.water,'浮标 · 交替色与转身区')
    for lane in range(11):
        x=WEST+lane*2.5
        if lane==0:x+=.086
        if lane==10:x-=.086
        key = 'ropeBlue' if lane in [1,2,3,7,8,9] else 'ropeYellow'
        p.rod('steel',(x,-24.974,LEVEL),(x,24.974,LEVEL),.012,6)
        for j in range(250):
            y=(j-124.5)*.2
            tone='ropeRed' if abs(y)>20. or j in (124,125) else 'stripe' if j%5==0 else key
            p.rod(tone,(x,y-.089,LEVEL),(x,y+.089,LEVEL),.056,8)
    p.finish()
    p=h.part(h.water,'南岸 · 十座出发台')
    for j in range(10):
        x=WEST+1.25+j*2.5
        p.box('steel',x,-25.678,DECK+.084,.615,.565,.163)
        p.box('white',x,-25.551,DECK+.349,.425,.645,.443)
        p.box('blue',x,-25.463,DECK+.595,.552,.875,.071)
        p.box('white',x,-25.468,DECK+.556,.59,.903,.057)
        p.sign('indigo','block'+str(10-j),(x,-25.217,DECK+.347),(0,1,0),.225,.026)
        for s in (-1,1):
            p.rod('silver',(x+s*.197,-25.245,DECK+.508),
                  (x+s*.197,-25.032,DECK+.221),.018)
        p.rod('steel',(x-.211,-25.029,DECK+.224),(x+.211,-25.029,DECK+.224),.019)
    p.finish(.006)
    p=h.part(h.inside,'池边 · 双弯扶梯')
    for x0,d in [(EAST,1),(WEST,-1)]:
        for y0 in (-19.61,19.61):
            for s in (-1,1):
                y=y0+s*.284
                path=[(x0+.511*d,y,DECK),(x0+.511*d,y,DECK+.648)]
                for i in range(1,17):
                    a=pi*i/16
                    path.append((x0+d*(.211+.3*cos(a)),y,DECK+.648+.301*sin(a)))
                path.append((x0-.089*d,y,.06))
                p.tube('silver',path,.0215,10)
                p.zrod('steel',x0+.511*d,y,DECK,DECK+.043,.065,16)
            for z in (.162,.429,.695):
                p.box('steel',x0-.119*d,y0,z,.129,.548,.04)
    p.finish(.004)


def gallery(h):
    p=h.part(h.inside,'西侧 · 二层回廊和门洞')
    # Back wall recedes behind openings. No speculative locker rooms are modelled.
    p.box('plaster',.185,0,6.135,.22,55.706,10.99)
    p.box('plaster',3.434,0,9.93,6.588,55.51,.417)
    p.box('plaster',6.527,0,9.35,.366,55.51,.793)
    for n in range(15):
        p.box('white',3.802,-21.12+n*3.01,9.679,2.073,.061,.083)
    p.box('plaster',3.876,0,4.698,6.986,45.807,.356)
    p.box('plaster',3.517,0,4.039,4.19,55.62,.976)
    p.box('return',3.7,0,1.071,2.94,55.502,.039)
    doors=[-23.82,-17.52,-15.75,-8.86,-7.05,.36,2.10,8.5,10.36]
    start=-28.32
    for y in doors:
        p.box('porcelain',5.39,(start+y-.67)/2,2.327,.46,y-.67-start,2.531)
        for s in (-1,1):
            p.box('seam',5.613,y+.681*s,2.346,.129,.078,2.557)
        p.box('seam',5.619,y,3.553,.135,1.44,.089)
        p.box('dark',3.581,y,2.346,.174,1.26,2.611)
        start=y+.67
    p.box('porcelain',5.396,(13.12+start)/2,2.33,.461,13.12-start,2.52)
    for i in range(5):
        y=14.63+i*3.018
        p.box('glass',5.24,y,2.325,.051,3.008,2.498)
        for z in (1.145,2.83,3.53):
            p.box('frame',5.303,y,z,.112,3.02,.061)
        p.box('plaster',5.403,y-1.511,2.328,.447,.32,2.515)
    for j in range(8):
        p.box('plaster',6.872,-22.41+6.401*j,7.267,.516,.496,4.82)
    for s in (-1,1):
        p.box('plaster',6.31,25.444*s,7.34,1.91,5.812,5.454)
        p.box('shade',8.58,27.841*s,3.184,2.43,.197,4.253)
    p.box('shade',3.173,0,7.3,.187,45.614,4.916)
    p.finish(.009)
    p=h.part(h.inside,'二层回廊 · 细杆护栏')
    for z in (4.915,5.979):
        p.box('steel',7.263,0,z,.066,45.35,.074)
    for j in range(277):
        p.box('seam',7.268,-22.493+j*.163,5.443,.041,.033,1.053)
    p.finish()
    p=h.part(h.inside,'东侧窗间柱与横梁')
    for side in (-1,1):
        p.box('plaster',22.28,27.821*side,9.41,34.83,1.07,.924)
    for j in range(12):
        p.box('plaster',39.551,(j-5.5)*3.53,5.68,.712,.918,8.468)
    p.finish(.015)


def ceiling(h):
    p=h.part(h.inside,'顶棚 · 三角桁架和线性天光')
    for j in range(9):
        y=-25.61+6.403*j
        for z in (10.974,12.622):
            p.box('white',22.92,y,z,33.953,.18,.169)
        p.box('led',22.921,y,10.862,33.48,.145,.053)
        for k in range(20):
            x=6.096+1.673*k
            p.beam('white',(x,y,10.954+(k%2)*1.666),
                   (x+1.673,y,12.622-(k%2)*1.666),.129,.126)
    for j in range(7):
        p.box('white',6.4+j*5.512,0,13.148,.175,56.137,.509)
    p.finish(.005)
    # Each batten follows a sinusoid running along the pool. Their edges catch light.
    p=h.part(h.inside,'波浪顶 · 白色铝方通')
    for j in range(38):
        x=7.05+.856*j
        grid=[]
        for k in range(141):
            y=-27.969+55.938*k/140
            z=9.958+.469*cos(y*.875+.193*cos(x*.405))+.086*cos(1.73*y)
            grid.append([(x-d,y,z+a)for d,a in
                         [(-.356,-.039),(.356,-.039),(.356,.039),(-.356,.039)]])
        p.join_rings(grid,'plaster',smooth=False)
    p.finish()
    for x in [13.23,29.62]:
        for y in [-17.16,0.,17.16]:
            h.lamp('顶棚漫射光',(x,y,9.091),(x,y,0.),957,(11.5,11.9),(.9,.956,1.))
    h.lamp('西廊漫反射',(4.56,0.,8.39),(10.,1.,3.56),191,(1.56,32.),(1.,.891,.771))


def interior(h):
    pool(h)
    gallery(h)
    ceiling(h)
