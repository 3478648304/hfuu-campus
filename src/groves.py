# SPDX-License-Identifier: MIT
"""Campus-scale planting with shared, deterministic tree prototypes.

Dimensions are kept on the object. Editing one mesh updates all instances of
that species and detail tier. The near trees have individual leaf sprays.
"""
from math import pi, tau, sin, cos, sqrt, exp
import random
from collections import Counter
import csv

from mathutils import Vector
from geometry import Part, placed, layer, DATA, circle
from surfaces import scale, rgb, surface, bsdf, node

SWATCHES = ('558343','649347','487241','66893e','487635','527f43','577834',
            '56753f','8ea440','597739','4f702c','3f7836','64953b','50803b',
            '50742e','48814b','60813c','497738','669348','3f6b34','345c33',
            '597f35','608343','376636')
FEATURES = [(0,8),(-898,114),(-898,180),(-813,210),(-983,247),
            (33,-77),(-321,-161),(208,-267),(-153,-161),(0,-157),
            (331,-510),(394,-558),(389,-602),(-476,-113),(-898,336),(-882.,148.),(29.,-56.),
            (-94,-192),(-264,-192),(-898,371),(-814,210),(-136,-134),(342,-505)]


def tones(number):
    if number>=30:
        return ['3c7036','648837','628b3f','2a5739','b5892d','922f2a'][number-30]
    return SWATCHES[number%len(SWATCHES)]


def prototype(number,near,variant):
    rng=random.Random(7104+number*217+near*37+variant)
    low=number in (8,9,10,11,12,31)
    pine=number==33
    tall=number in (0,1,2,3,32)
    name='灌木' if low else '松柏' if pine else '乔木'
    p=Part('%s %02d · %s.%d'%(name,number,'近景' if near else '林冠',variant))
    color=tones(number)
    slots=[]
    for j,fac in enumerate([.63,.897,1.19,1.48,1.74]):
        key=('tree',number,j)
        tint=list(scale(color,fac))
        tint[0]*=(.94+j*.05)
        m=surface(key,'树冠 %02d / %d'%(number,j),tint,.79,sheen=.09,
                  grain=(26.,.85,.015,.48),emission=.048)
        if not m.get('leaf_filter'):
            # Soft light transmitted through a group of thin leaves.
            g=m.node_tree
            tx=node(g,'BsdfTranslucent',160,-310)
            ramp=next(n for n in g.nodes if n.type=='VALTORGB')
            ramp.color_ramp.elements[0].position=.36
            ramp.color_ramp.elements[1].position=.64
            g.links.new(ramp.outputs[0],tx.inputs[0])
            mix=node(g,'MixShader',412,300)
            mix.inputs[0].default_value=.24
            g.links.new(bsdf(m).outputs[0],mix.inputs[1])
            g.links.new(tx.outputs[0],mix.inputs[2])
            out=next(n for n in g.nodes if n.type=='OUTPUT_MATERIAL')
            out.location=(672,281)
            g.links.new(mix.outputs[0],out.inputs[0])
            m['leaf_filter']=True
        slots.append(key)
    surface('trunk','香樟 / 灰褐树皮','554738',.84,grain=(19,.37,.007,.38,(2.,2.,.51)))
    surface('paint','园林 / 树干刷白','c6c7b2',.81)
    axis=Vector((rng.uniform(-.036,.036),rng.uniform(-.038,.038),0))
    if not low:
        h=0.82 if not pine else .969
        r=.017 if not tall else .025
        root=Vector((0,0,-.018))
        p.rod('paint' if (number%3 or tall or number==21) else 'trunk',root,(0,0,.111),r*1.24,12,r)
        p.rod('trunk',(0,0,.111),axis+Vector((0,0,h)),r,12,.004)
        if near:
            for a,b in circle(7):
                p.rod('trunk',(a*.038,b*.038,-.002),(0,0,.012),.006,6,.011)
    count=(15 if low else 22 if tall else 24) if near else (9 if low else 14)
    if pine:
        count=20
    for j in range(count):
        z=(j+.33)/count
        a=tau*(j*.38196601125+rng.uniform(-.065,.065))
        az=Vector((cos(a),sin(a),0))
        if low:
            crown=.538+.262*z
            width=.307*(1-z**2)**.5
            lobe=Vector((.24,.235,.326))
        elif pine:
            crown=.204+.733*z
            width=(1.-z)*.325
            lobe=Vector((.234*(1-z*.73),.24*(1-z*.73),.132))
        else:
            crown=(.432+.458*z) if tall else (.542+.308*z)
            width=.299*(1-(z-.386)**2*1.85)**.5
            lobe=Vector((.189 if near else .217,.187 if near else .201,.127 if near else .148))
            if j==count-1: width=.037
        width*=rng.uniform(.69,1.043)
        tip=axis+az*width+Vector((0,0,crown+rng.uniform(-.052,.039)))
        root=axis*.64+Vector((0,0,crown*.704 if not low else .088))
        elbow=root.lerp(tip,.46)+Vector((.011,-.027,.019-.085*(not pine)))
        if near:
            p.rod('trunk',root,elbow,.013,6,.009)
            p.rod('trunk',elbow,tip,.009,6,.004)
        else:
            p.rod('trunk',root,tip,.014,4,.004)
        lobe*=rng.uniform(.834,1.23)
        def tuft(x,y,h):
            d=rng.uniform(.791,1.125)
            return x*d,y*d,h*d
        tone=slots[min(4,max(0,rng.choice((0,1,1,2))+int(z*2.42)))]
        p.ball(tone,tip,lobe*(.854 if near else .937),9 if near else 6,6 if near else 4,
               shape=tuft,smooth=True)
        if not near:
            for side in range(5):
                aa=side*2.388+1.4*j
                b=side*.392-.73
                x=tip+Vector((lobe.x*cos(aa)*.86, lobe.y*sin(aa)*.88,lobe.z*b))
                p.ball(slots[max(0,min(4,int(2.1+1.65*b+rng.uniform(-1,1))))],x,lobe*.427,5,3,shape=tuft)
            # Silhouette variation visible at aerial scale.
            for k in range(5):
                a=rng.uniform(0,tau)
                start=tip+Vector((cos(a)*lobe.x*.73,sin(a)*lobe.y*.73,lobe.z*rng.uniform(-.49,.49)))
                rad=Vector((cos(a)*.103,sin(a)*.103,rng.uniform(-.084,.084)))
                edge=Vector((-sin(a)*.071,cos(a)*.071,.012))
                p.face(tone,start-edge,start+rad,start+edge,start-Vector((0,0,.073)))
            continue
        # Small offset branchlets, inclined sprays and a folded leaf profile.
        for k in range(25):
            a=tau*rng.random()
            up=rng.uniform(-.85,.985)
            radius=sqrt(1-up*up)
            vec=Vector((lobe.x*radius*cos(a),lobe.y*radius*sin(a),lobe.z*up))
            start=tip+vec*rng.uniform(.754,1.126)
            if vec.length>.005:
                p.rod('trunk',tip+vec*.481,start,.0028,4,.00134)
            color_id=min(4,max(0,int(2.25+.95*up+rng.uniform(-1.04,1.33))))
            p.ball(slots[color_id],start,lobe*.242,5,3,shape=tuft)
            for i in range(11):
                ang=a+2.4*i
                direction=Vector((cos(ang),sin(ang),rng.uniform(-.838,.721)))
                offset=start+Vector((lobe.x*rng.uniform(-.139,.139),lobe.y*rng.uniform(-.139,.139),
                                     lobe.z*rng.uniform(-.142,.142)))
                leaf=direction*rng.uniform(.024,.053)
                span=Vector((-sin(ang),cos(ang),rng.uniform(-.32,.65)))*rng.uniform(.009,.019)
                mid=offset+.49*leaf+Vector((0,0,.011))
                col=slots[min(4,max(0,color_id+rng.choice((-1,0,0,1))))]
                p.add(col,[offset,mid-span,mid,mid+span,offset+leaf],
                      [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],True)
    # Match crown envelope dimensions, preserving the planting point at the origin.
    lo=min(q.z for q in p.v)
    height=max(q.z for q in p.v)
    width=max(abs(q.x) for q in p.v)*2
    depth=max(abs(q.y) for q in p.v)*2
    p.v=[(q.x/width,q.y/depth,q.z/height)for q in p.v]
    return p.mesh()


def build(parent=None):
    base=layer('06　林荫、灌木与湖畔',parent,4)
    groups=[layer(a,base)for a in ['景观 · 一期','景观 · 二三期','景观 · 街区','景观 · 场馆近旁']]
    library={}
    def plant(index,key,x,y,z,w,d,h,angle,zone=None):
        if zone is None:
            zone=0 if -1148<x<-690 and 85<y<634 else 1 if -690<x<510 and -610<y<53 else 2
        distance=min((x-a)**2+(y-b)**2 for a,b in FEATURES)
        near=int((zone==3 or distance<20**2) and h>1.73)
        variant=(index%2) if not near else 0
        proto=key,near,variant
        if proto not in library:
            library[proto]=prototype(*proto)
        ob=placed('林木 %05d'%index,library[proto],groups[zone],(x,y,z))
        ob.scale=(w,d,h)
        ob.rotation_euler.z=angle
    with (DATA/'groves.csv').open(encoding='utf8',newline='') as rows:
        it=csv.reader(rows)
        next(it)
        for i,row in enumerate(it):
            plant(i,int(row[0]),*map(float,row[1:]))
    rng=random.Random(5204)
    # Densely planted eastern boundary, and the intermittent tree line beyond the fence.
    i=20000
    for j in range(18):
        x=395.8+rng.uniform(-1.,1.)
        y=-595.14+j*4.31
        h=rng.uniform(6.04,10.79)
        plant(i,13+j%2,x,y,.0,h*.58,h*.62,h,j*1.1,3)
        i+=1
        plant(i,9,x-.97,y+1.26,.0,3.91,4.03,1.58,j*1.26,3)
        i+=1
    for j in range(10):
        x=296.31+j*8.09
        if abs(x-325)<8:continue
        h=rng.uniform(5.11,7.62)
        plant(i,14,x,-515.97,.066,h*.603,h*.661,h,j*.74,3)
        i+=1
    for j in range(9):
        plant(i,8,303.+j*8.32,-599.03,.041,1.79,1.24,.73,j*.71,3)
        i+=1
    horizon=layer('远景示意 · 街区林带',base,8)
    groups.append(horizon)
    rng=random.Random(742903)
    j=0
    occupied=set()
    for ob in groups[2].objects:
        x,y,z=ob.location
        occupied.add((round(x/3),round(y/3)))
    def edge(x,y,span=7.7):
        nonlocal j
        u,v=round(x/3),round(y/3)
        if any((u+a,v+b) in occupied for a in (-1,0,1) for b in (-1,0,1)):
            return
        occupied.add((u,v))
        h=span*rng.uniform(.684,1.32)
        plant(30000+j,rng.choice((0,1,4,5,15,16,22,23)),x,y,-.124,
              .735*h,.699*h,h,rng.uniform(-pi,pi),4)
        j+=1
    # Stay clear of existing roads and the roof outlines of the background.
    for y in (153.,184.,218.,226.,294.,334.,376.,429.5,467.,508.):
        for k in range(94):
            x=-353.+8.17*k+rng.uniform(-.91,.91)
            if abs(x)<11.6 or abs(x-146)<6.1 or rng.random()<.19:continue
            edge(x,y+rng.uniform(-1.26,1.26))
    for y in (-313.,-348.,-383.,-418.,-453.,-488.,-523.,-558.):
        for k in range(49):
            x=-544.+6.68*k+rng.uniform(-.73,.73)
            if min(abs(x-a) for a in (-489.,-351.,-213.))<6:continue
            if rng.random()<.16:continue
            edge(x,y+rng.uniform(-1.44,1.44),6.73)
    # Follow the outer street axes. No new planting sites inside the campus.
    for side in (-1,1):
        for k in range(62):
            if rng.random()>.16:
                edge(-1183.+side*19.+rng.uniform(-.8,.8),-607.+k*9.67,8.55)
        for k in range(50):
            if rng.random()>.2:
                edge(-699.+side*24.+rng.uniform(-.7,.7),691.+k*9.31,8.26)
        for k in range(55):
            if rng.random()>.18:
                edge(-1208.-k*9.08,71.+side*31.+rng.uniform(-1.05,1.05),8.28)
    print('Distant tree instances',j,flush=True)
    print('Tree prototypes',len(library),flush=True)
    return base
