# SPDX-License-Identifier: MIT
"""Rock doves in the west square, swallows over water, Cygnus atratus on the lake."""
from math import sin, cos, pi, tau, atan2, radians
from mathutils import Vector
from geometry import Part, layer, pivot, placed, bezier, circle
from surfaces import surface, bsdf
from wildlife import (base_palette, bright_eye, motion, spin, ax, ay, az, bell,
                      feather, lengthwise, wake)


def colours():
    base_palette()
    labels=(
        ('dove','石板灰','949eb1'),('dove2','灰腹','bec6cf'),('dove3','翼缘','c5cadd'),
        ('ash','次级飞羽','5b647a'),('lead','灰蓝','545976'),('wingSlate','覆羽','717c89'),
        ('ink','飞羽','25293a'),('jade','绿颈','1a786e'),('violet','颈羽','704976'),
        ('throat','前颈','293e4c'),('feet','趾','d56867'),('toe','关节','c54c56'),
        ('gloss','燕背','17243b'),('rust','燕颔','c15b32'),('buff','燕腹','f5e6c6'),
        ('swan','黑天鹅','161a23'),('swan2','天鹅墨羽','222532'),('swan3','天鹅羽缘','343642'),
        ('swan4','颈羽','282a32'),('claret','红喙','c63432'),('lip','喙缘','7c2029'),
        ('swan5','白飞羽','e9e8db'),('pearl','鼻瘤','eeeae3'))
    for key,name,c in labels:
        gl=key in ['jade','violet','gloss']
        detail=key in ['swan','swan2','swan3','swan4','lead','dove','dove2','ash','wingSlate','throat']
        mat=surface(key,'羽衣 / '+name,c,.346 if gl else .523,
                    .23 if gl else 0,coat=.26 if gl else .023,sheen=.261 if detail else .06,
                    grain=(592 if 'swan' not in key else 196,.19,.00018,.31) if detail else None)
        if gl:
            p=bsdf(mat)
            if 'Thin Film Thickness' in p.inputs:
                p.inputs['Thin Film Thickness'].default_value=380 if key=='jade' else 271
    surface('wake','涟漪 / 波峰','558283',.125,.232,.445)
    surface('glint','涟漪 / 碎银','c9ded8',.16,.19,.32,emission=.12)


def wing(group,body,side,phase,swift=False):
    """Shoulder leads hand. Primaries fold as the elbow comes in on the upstroke."""
    s=side
    shoulder=pivot('燕 · 肩' if swift else '鸽 · 肩',group,(.022,s*.039,.022),body,.019)
    w=Part('次级飞羽',group,parent=shoulder)
    key='gloss' if swift else 'dove'
    w.ball(key,(-.017,s*.069,.002),(.071,.109,.022),18,10,az(s*.024))
    for i in range(10):
        t=i/9
        feather(w,'gloss' if swift else ('wingSlate' if i%3 else 'ash'),
                (.012,s*(.006+.116*t),.003),
                (-.117+.023*t,s*(.036+.126*t),-.009+.003*t),.017,seed=i)
        feather(w,key,(.04,s*(.006+.12*t),.011),
                (-.069,s*(.017+.134*t),.012),.015,seed=i)
    w.finish()
    wrist=pivot('翼腕',group,(.01,s*.147,.001),shoulder,.009)
    p=Part('初级飞羽',group,parent=wrist)
    for i in range(10):
        a=i/9
        x=-.057-.066*a+.035*a*a
        y=.186-.052*a-.119*a*a
        if swift:
            x-=.076*(1-a)
            y+=.034*(1-a)
        feather(p,'gloss' if swift else ('ink' if i%3!=0 else 'ash'),
                (.015-.068*a,s*(-.012+.008*a),-.004-.001*a),(x,s*y,-.026+.014*a),
                .0167 if not swift else .0122,seed=i,shaft='wingSlate' if not swift else None)
        feather(p,key,(.027-.051*a,-.012*s,.009),
                (.48*x,s*y*.61,-.009),.0171,seed=i)
    p.finish()
    def flap(t):
        if not swift:
            a=t*tau*3.22+phase
            return a,.944-.444*bell(t,4.21,.72)
        a=t*tau*4.67+phase
        return a,.78-.727*bell((t+.053*phase)%2.57,1.3,.55)
    def top(t):
        a,e=flap(t)
        return s*(.21+e*sin(a)),.13*cos(a)*e,s*(.091-.13*cos(a)*e)
    def hand(t):
        a,e=flap(t)
        rise=max(0,cos(a))
        return (s*(e*.585*sin(a-.742)-.144),.1*e*sin(a),s*e*.347*rise)
    spin(shoulder,top)
    spin(wrist,hand)


def pigeon(group,index,pos,angle,size=1.,style=0,flight=None):
    phase=index*1.711
    root=pivot('岩鸽 %02d'%index,group,pos,size=.066)
    root.scale=(size,)*3
    root.rotation_euler.z=angle
    hip=pivot('鸽 · 重心',group,(0,0,.103),root,.044)
    coat=('dove','dove2','wingSlate')[style]
    crown=('lead','wingSlate','throat')[style]
    p=Part('岩鸽 · 胸背',group,parent=hip)
    def full(x,y,z):
        return x,y*(1+.231*x),z*(1+.254*x)
    p.ball(coat,(-.004,0,.01),(.132,.061,.064),32,20,ay(-.216),full)
    # The throat is one taper. Offset each band on the chest and layer it
    # with contour feathers, so the glossy patch follows the breastbone.
    rings=[]
    for i in range(17):
        t=i/16
        x=.054+.044*t
        r=.066-.026*t-.004*sin(pi*t)
        rings.append([(x+r*cs,.93*r*sn,.014+.13*t-.012*cs*sin(pi*t)) for cs,sn in circle(32)])
    start=len(p.ids)
    p.join_rings(rings,crown)
    for i in range(16):
        tone=coat if i<4 else 'violet' if i<6 else 'jade' if i<10 else crown
        p.ids[start+32*i:start+32*(i+1)]=[p.slots.setdefault(tone,len(p.slots))]*32
    for k in range(5):
        for i in range(43):
            t=.377+k*.09+.018*sin(i*4.58)
            a=(i+.36*k)*tau/43
            x=.054+.044*t
            r=.066-.026*t-.004*sin(pi*t)
            q=Vector((x+(r-.002)*cos(a),(.93*r-.002)*sin(a),.014+.13*t-.012*cos(a)*sin(pi*t)))
            n=Vector((cos(a),sin(a),0))
            tip=q+n*(.0074+.0012*k)+Vector((-.0037,0,-.019))
            col=coat if k==0 else 'violet' if k==1 else 'jade' if k in (2,3) else crown
            feather(p,col if i%7 else 'throat',q,tip,.00366,.29,n,seed=i)
    for j in range(-5,6):
        feather(p,'ash' if abs(j)<5 else 'wingSlate',(-.052-.001*abs(j),j*.0055,.037-.0022*abs(j)),
                (-.222+.0011*j*j,j*(.017 if flight else .008),.04-.00069*j*j-.0009*abs(j)),
                .0122,seed=j,shaft='wingSlate')
    p.finish()
    head=pivot('鸽 · 张望',group,(.091,0,.138),hip,.037)
    p=Part('鸽 · 头与喙',group,parent=head)
    p.ball(crown,(.003,0,0),(.049,.044,.046),36,22)
    lengthwise(p,'charcoal',[(.04,.012,.012,-.003),(.057,.009,.007,-.006),(.074,.004,.005,-.009),(.08,.0008,.0011,-.015)])
    p.ball('pearl',(.048,.002,.002),(.012,.0088,.0062),16,10,ay(.241))
    p.ball('pearl',(.048,-.003,.002),(.012,.0088,.0062),16,10,ay(.241))
    p.finish()
    for side in (-1,1):
        bright_eye(group,head,'鸽 · 橘瞳',(.021,.038*side,.005),side,.0121,.39,
                   'copper',.42+(index*.27)%1.8)
        if flight:
            wing(group,hip,side,phase)
            continue
        p=Part('鸽 · 趾爪',group,parent=root)
        y=side*.022
        x=.012*side
        p.ball(coat,(-.004,y,.063),(.024,.018,.025),14,8)
        ankle=(x-.01,y,.011)
        p.tube('feet',[(-.003,y,.066),(-.013,y,.041),ankle],[.0059,.004,.0035],10)
        p.ball('toe',(-.013,y,.041),.00524,12,8)
        for u in (-1,0,1,2):
            a=u*.521 if u!=2 else pi
            b=(ankle[0]+.027*cos(a),y+sin(a)*.029,.0035)
            p.tube('feet',[ankle,((ankle[0]+b[0])*.5,(y+b[1])*.5,.005),b],[.004,.0027,.0023],8)
            p.rod('charcoal',b,(b[0]+.006*cos(a),b[1]+.005*sin(a),.001),.00174,7,.00026)
        p.finish()
        p=Part('鸽 · 折翼与双翼带',group,parent=hip)
        p.ball(coat,(-.029,side*.048,.016),(.106,.023,.048),28,16,ay(.078),full)
        for j in range(7):
            a=j/6
            feather(p,'ink' if j<3 else 'ash',(-.017,side*.058,-.006+.061*a),
                    (-.174+.048*a,side*.031,.014+.048*a),.012,seed=j,
                    normal=(0,side,0),shaft='wingSlate')
        for layer_i in range(4):
            q=layer_i
            for j in range(6):
                a=j/5
                x=.046-.024*q
                y=(.0637-.0022*q+.005*sin(pi*a))*side
                feather(p,'ink' if q in (1,3) else coat,(x,y,-.014+a*.049),
                        (x-.066,y-.007*side,-.017+a*.068),.0124,
                        normal=(0,side,0),seed=j)
        # Two oblique transverse bars following the curvature of the coverts.
        for q in (0,1):
            rows=[]
            for j in range(15):
                a=j/14
                z=-.013+a*.064
                x=-.053-.025*q+.034*a
                row=[]
                for d in (-.008,.008):
                    u=(x+d+.029)/.106
                    v=(z-.016+.078*(x+d+.029))/.048
                    y=(.048+.023*(1+.23*u)*max(.021,1-u*u-v*v/(1+.23*u)**2)**.5+.0025)
                    row.append((x+d+.00126*sin(j*3.4),side*y,z))
                rows.append(row)
            for r1,r2 in zip(rows,rows[1:]):
                p.face('ink',r1[0],r1[1],r2[1],r2[0],smooth=True)
        p.finish()
    if flight:
        origin,speed,dy,lift=flight
        def path(t):
            a=t*tau*3.22+phase
            return ((origin[0]+speed*t,origin[1]+dy*t,origin[2]+lift*t+.039*sin(a-1.2)),
                    (.083*sin(1.3*t+phase),-.15+.043*cos(a),atan2(dy,speed)),None)
        motion(root,path)
        hip.rotation_euler.y=.27
        spin(head,lambda t:(.03*cos(t),-.164+.054*sin(t*6),.18*cos(phase+t*2.1)))
    else:
        def peck(t):
            a=(t+index*.673)%4.29
            return bell(a,1.27,.183)+.99*bell(a,1.82,.17)+.993*bell(a,3.09,.213)
        spin(hip,lambda t:(.017*sin(t*4+phase),.023+.949*peck(t)+.011*cos(5*t+phase),0))
        motion(head,lambda t:((.091+.018*peck(t),0,.138-.008*peck(t)),
                               (.096*sin(t*3+phase),.36*peck(t)+.059*sin(3*t+phase),
                                (.62*sin(2.81*t+phase)+.22*cos(5.1*t+phase))*(1-peck(t))),None))
    return root



def swallow(group,j,origin):
    # A banking dive with a short glide at the bottom of the arc.
    rng=j*1.835
    root=pivot('家燕 %02d'%j,group,origin,size=.062)
    root.scale=(.483,)*3
    p=Part('燕 · 蓝背与深叉尾',group,parent=root)
    p.ball('gloss',(0,0,0),(.126,.047,.048),26,14,ay(-.106))
    p.ball('buff',(.008,0,-.02),(.101,.043,.035),22,14,ay(.059))
    p.ball('gloss',(.069,0,-.01),(.038,.047,.038),20,12)
    p.ball('gloss',(.091,0,.014),(.055,.046,.042),24,16)
    p.ball('rust',(.104,0,-.004),(.043,.045,.031),20,12)
    p.ball('rust',(.131,0,.031),(.013,.032,.015),16,10)
    lengthwise(p,'charcoal',[(.122,.032,.011,.013),(.15,.021,.006,.016),(.173,.002,.001,.015)])
    for side in (-1,1):
        bright_eye(group,root,'燕 · 眼',(.117,.038*side,.022),side,.01,.37,'shiny')
        wing(group,root,side,rng,True)
        for i in range(6):
            t=i/5
            reach=.161+.049*t+.14*t**5
            feather(p,'gloss',(-.066-.002*i,side*(.0064+.0045*i),.006-.0027*i),
                    (-reach,side*(.0074+.096*t+.018*t**4),-.022*t+.0035),
                    .0104 if i<5 else .0086,seed=i)
    p.finish()
    def path(t):
        a=t*1.78+rng
        x=origin[0]+(t-3)*6.68
        y=origin[1]+.17*sin(a)+.79*(t-3)
        z=origin[2]+.196*(t-3)**2+.18*cos(a*.8)
        pitch=-atan2(.392*(t-3)-.257*sin(a*.8),6.68)
        return (x,y,z),(.43*cos(a*.7),pitch,.126+.04*cos(a)),None
    motion(root,path)
    return root


def swan(group,j,origin,course,scale):
    a=radians(course)
    root=pivot('黑天鹅 %02d'%j,group,origin,size=.25)
    root.scale=(scale,)*3
    def glide(t):
        u=(t-3)*.494
        return ((origin[0]+u*cos(a),origin[1]+u*sin(a),origin[2]),(0,0,a+.054*sin(1.25*t+j)),None)
    motion(root,glide,3)
    hull=pivot('浮沉',group,(0,0,0),root,.121)
    motion(hull,lambda t:((0,0,.006*sin(4.28*t+j)),(.013*cos(2.8*t+j),.023*sin(2.69*t+j),0),None),2)
    p=Part('天鹅 · 身体与尾羽',group,parent=hull)
    p.ball('swan',(-.013,0,.065),(.457,.223,.203),40,22,ay(.029),
           lambda x,y,z:(x,y*(1+.183*x),z*(1+.126*x)))
    for i in range(-5,6):
        feather(p,'swan2',(-.168,.021*i,.177),(-.575+.0037*i*i,.029*i,.133),.034,.26,seed=i)
    p.finish()
    for s in (-1,1):
        half=pivot('天鹅 · 翼',group,(0,.142*s,.161),hull,.084)
        spin(half,lambda t:(s*(.036*sin(2.217*t+1.9*j)+.177*bell(t,3.+j*.36,.481)),.025*cos(t*2),0),2)
        p=Part('天鹅 · 卷翘覆羽',group,parent=half)
        p.ball('swan2',(-.092,.006*s,.016),(.313,.092,.111),28,16,ay(.173))
        for i in range(10):
            f=i/9
            feather(p,'swan5',(-.12,s*.051,.067*f),(-.434+.072*f,s*(.025+.045*f),-.012+.12*f),
                    .032,.33,(0,s,.3),i)
        for j2 in range(5):
            for i in range(11):
                t=i/10
                x=.237-.455*t+.013*sin(j2*4.3+i*2.38)
                y=(.086-.039*(2*t-1)**2-.0042*j2*j2)*s
                z=-.068+j2*.036+.045*t
                start=(x,y,z)
                end=(x-.177-.081*t, y+s*(.014-.013*j2),z+.047+.104*t*t+.009*j2+.017*cos(i*4.53+j2*2.02))
                material='swan' if (j2+i)%3 else 'swan3' if j2>3 else 'swan2'
                feather(p,material,start,end,.041,.72,(0,s,.37*j2),i,'swan3')
        p.finish()
    neck=pivot('天鹅 · 颈根',group,(.264,0,.107),hull,.078)
    spin(neck,lambda t:(.054*sin(1.62*t+j),.071*sin(1.69*t+j)+.225*bell(t,1.62+j,.8),
                        .102*cos(1.9*t+j)),2)
    p=Part('天鹅 · 曲颈',group,parent=neck)
    path=bezier((0,0,0),(.132,0,.19),(-.107,0,.356),(-.009,0,.526),24)
    path+=bezier(path[-1],(.03,0,.59),(.071,0,.647),(.17,0,.624),15)[1:]
    radii=[.047+.087*(1-k/39)**5+.003*(k/39)**11 for k in range(40)]
    p.tube('swan4',path,radii,30)
    for i in range(8):
        c=i*tau/8
        quill=[]
        for k in range(16,27):
            tangent=(path[k+1]-path[k-1]).normalized()
            across=Vector((tangent.z,0,-tangent.x))
            out=across*cos(c)+Vector((0,sin(c),0))
            quill.append(path[k]+out*(radii[k]-.00089))
        p.tube('swan2',quill,.00164,6)
    p.finish()
    head=pivot('天鹅 · 顾盼',group,path[-1],neck,.055)
    spin(head,lambda t:(.128*sin(1.62*t+j),.021+.139*sin(2.24*t+j)+.152*bell(t,1.73+j,.61),
                         .57*sin(2.04*t+j*2.36)),2)
    p=Part('天鹅 · 白斑红喙',group,parent=head)
    p.ball('swan',(.013,0,.008),(.104,.074,.078),36,22,ay(.182))
    lengthwise(p,'lip',[(.058,.05,.032,-.013),(.109,.036,.026,-.033),(.185,.031,.014,-.052),(.24,.019,.006,-.057)])
    start=len(p.ids)
    lengthwise(p,'claret',[(.068,.0498,.039,.002),(.109,.039,.031,-.007),(.164,.029,.02,-.027),
                           (.205,.028,.013,-.035),(.224,.026,.012,-.037),
                           (.24,.022,.013,-.043),(.247,.013,.006,-.053)])
    p.ids[start+54:start+72]=[p.slots.setdefault('ivory',len(p.slots))]*18
    for s in (-1,1):
        p.ball('lip',(.152,.026*s,-.015),(.016,.005,.0045),16,8,ay(.285))
        bright_eye(group,head,'天鹅 · 赤瞳',(.056,.062*s,.015),s,.0189,.43,'berry',.79+j*.46,.713)
    p.finish()
    # Bow wave anchored at the waterline. Successive half rings spread out,
    # then descend under the surface before recycling.
    p=Part('水线 · 弓形波',group,parent=root)
    for k in range(3):
        wake(p,'wake',(-.182,0,-.0022),.643+.051*k,.288+.047*k,.0079-.0008*k,-2.031,2.031)
    for s in (-1,1):
        for k in range(4):
            y=s*(.264+k*.046)
            path=bezier((-.079,y,0),(-.437,y+s*.037,.002),(-.763,y+.28*s,-.001),(-1.58,y+.448*s,-.002),26)
            p.tube('wake',path,[.001+.0058*abs(sin(i*pi/26))**.71 for i in range(27)],6)
            if k<2:
                p.tube('glint',[q+Vector((0,s*.006,.002)) for q in path[3:8]],.00195,6)
    p.finish()
    for k in range(4):
        p=Part('涟漪 · 延散',group,parent=root)
        wake(p,'wake',(0,0,0),.61,.566,.005)
        ob=p.finish()
        def expand(t):
            u=(t*.355+k*.25)%1.
            return (-.22-u*1.29,0,-.0068+.007*sin(pi*u)),None,(.38+u,.33+1.24*u,1.)
        motion(ob,expand)
    return root


def build(parent=None):
    colours()
    g=layer('鸟类 · 一期广场',parent,3)
    for i,(x,y,r,q) in enumerate([(-898.21,181.94,-28,1.),(-897.84,182.32,129,.97),
                                 (-898.78,182.14,-57,.946),(-899.19,183.04,15,1.09),
                                 (-895.17,184.3,88,.97),(-895.68,184.2,54,.89),
                                 (-899.43,181.36,-76,.979),(-902.71,180.81,34,1.),
                                 (-897.59,183.24,-110,.98),(-902.19,181.09,-122,.95)]):
        pigeon(g,i,(x,y,.123 if abs(x+898)<.17 else .1195),radians(r),q,i%3)
    for j in range(5):
        start=(-912+j*1.39,179.61+j*.69,1.05+.31*j)
        pigeon(g,10+j,start,0,1.,j%3,(start,4.41+.12*j,.83-.14*j,.54+.241*j))
    h=layer('鸟类 · 湖上',parent,5)
    swan(h,1,(205.49,-267.03,.044),3.5,1.06)
    swan(h,2,(207.82,-265.69,.044),-10.15,.95)
    for j,xyz in enumerate([(-134.8,-168.3,1.46),(-135.6,-165.74,2.08),(-136.4,-166.1,1.11),
                            (-131.81,-167.19,1.75),(-139.29,-164.68,3.94)]):
        swallow(h,j,xyz)
    return g,h
