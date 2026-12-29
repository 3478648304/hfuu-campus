# SPDX-License-Identifier: MIT
"""Small-scale planting and articulated butterflies. All detail is geometry."""
from math import pi,tau,sin,cos,sqrt,exp
import random
from mathutils import Vector
from geometry import Part, layer, placed, pivot, circle, bezier
from surfaces import surface, light
from wildlife import ax,ay,az,spin,motion,bell,base_palette
import squirrel

BLOOM=Vector((16.4,-69.1,.063))


def palette():
    base_palette()
    for i,c in enumerate(['244d29','477523','71922c','8ea646','b3b94a','416629','4d772f']):
        surface('blade'+str(i),'草尖 / '+str(i),c,.682,sheen=.162)
    for k,c in [('gardenSoil','53402c'),('seed','ffb30d'),('pollen','ffe078'),('flower','ee6077'),
                ('pink','ff97a7'),('milk','fff5db'),('lilac','a489dc'),('edge','16141f'),
                ('ink2','342335'),('amber','fe911c'),('apricot','ffb448'),('scarlet','e95812'),
                ('sugar','fff6c7'),('butterflyBlue','4696d3'),('cobalt','284b9f'),('arctic','96e7ee')]:
        surface(k,'花间 / '+k,c,.443,coat=.053,sheen=.158,emission=.064 if k in ('seed','amber','sugar','milk')else 0.)
    surface('dew','叶尖 / 晨露','789d62',.126,.34,.73)


def meadow(group,name,where,radius,number,seed,h):
    """Polar clumps with blades of varying stiffness and narrow seed heads."""
    p=Part(name,group,where)
    rng=random.Random(seed)
    for i in range(number):
        t=sqrt(rng.random())*radius
        a=tau*rng.random()
        c=Vector((t*cos(a),.76*t*sin(a),-.005))
        length=rng.uniform(.48,1.33)*h*(.51+.45*sin(4*c.y+2*c.x)**2)
        if name.startswith('松鼠') and c.length<.29:
            length*=.45
        for j in range(6):
            a+=tau*.382
            up=rng.uniform(.63,1.01)
            x=Vector((cos(a),sin(a),0))
            y=Vector((-sin(a),cos(a),0))*rng.uniform(.00086,.00239)
            start=c+rng.uniform(.002,.011)*x
            end=start+length*(x*sqrt(1.-min(1,up**2))+Vector((0,0,up)))
            end.x+=length*.167
            mid=start.lerp(end,.49)+Vector((0,0,length*.182))
            high=mid.lerp(end,.54)+Vector((0,0,.003))
            tint='blade'+str(rng.choice((0,1,1,2,2,2,3,4,6)))
            p.add(tint,[start-y,start+y,mid-y*.805,mid+y*.805,high-y*.4,high+y*.4,end],
                  [(0,1,3,2),(2,3,5,4),(4,5,6)],True)
        if i%67==0 and t>.43:
            end=c+Vector((.048,.012,length*1.66))
            p.rod('blade3',c,end,.00074,5,.00031)
            p.ball('blade4',end,(.0018,.0018,.012),6,4,ay(.39))
    return p.finish(recenter=False)


def flowers(group):
    # One large pearl-white cosmos to land on. The surrounding plants reuse
    # smaller meshes with several colours and stages of opening.
    rng=random.Random(400)
    def model(tone,index):
        p=Part('波斯菊 · '+tone+str(index))
        top=Vector((0,0,.352))
        path=bezier((-.04,0,0),(.015,-.024,.151),(-.039,.025,.194),top,15)
        p.tube('blade1',path,[.0023-i*.000069 for i in range(16)],10)
        for j in range(5):
            a=j*2.401+index
            d=Vector((cos(a),sin(a),0))
            e=Vector((-sin(a),cos(a),0))
            start=path[2+j*2]
            axis=start+d*(.121-.011*j)+Vector((0,0,.061))
            p.rod('blade1',start,axis,.0012,7,.00041)
            for n in range(5):
                q=start.lerp(axis,.26+n*.141)
                for s in (-1,1):
                    l=rng.uniform(.024,.052)*(1-n*.129)
                    end=q+(e*s*.72+d*.86+Vector((0,0,.526)))*l
                    mid=q.lerp(end,.5)+Vector((0,0,.0051))
                    edge=e*.0016-d*.0024*s
                    p.add('blade2',[q,mid+edge,mid+Vector((0,0,.0007)),mid-edge,end],
                          [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],True)
        p.ball('blade1',top-Vector((0,0,.003)),(.008,.008,.006),13,8)
        for k in range(13 if index==0 else 9):
            a=k*tau/(13 if index==0 else 9)
            d=Vector((cos(a),sin(a),0))
            e=Vector((-sin(a),cos(a),0))
            reach=rng.uniform(.033,.047)
            lift=rng.uniform(.005,.016)
            if k%2:lift-=.008
            points=[]
            faces=[]
            for j in range(8):
                t=j/7
                w=.001+.011*max(.001,sin(pi*t**1.35))**.41
                for m in range(5):
                    u=(m-2)*.5
                    z=t*lift+(.0031*u*u+.0051)*sin(pi*t)+.001*rng.random()
                    points.append(top+d*(t*reach)+e*(w*u)+Vector((0,0,z)))
                    if m*j:
                        h=5*j+m
                        faces.append((h-6,h-1,h,h-5))
            p.add(tone,points,faces,True)
        p.ball('seed',top+Vector((0,0,.003)),(.009,.009,.0058),18,10)
        for j in range(79 if index==0 else 28):
            a=j*2.4
            r=.009*sqrt(j/(79 if index==0 else 28))
            root=top+Vector((r*cos(a),r*sin(a),.007-.0024*(r/.009)**2))
            tip=root+Vector((r*.081*cos(a),r*.081*sin(a),rng.uniform(.0012,.0032)))
            p.rod('seed',root,tip,.00039,5)
            p.ball('pollen',tip,.000697,7,4)
        return p.mesh()
    types=[model(k,j) for j,k in enumerate(('milk','flower','pink','milk','lilac','pink'))]
    for i in range(125):
        a=rng.random()*tau
        r=.168+sqrt(rng.random())*1.34
        pos=Vector((r*cos(a),.67*r*sin(a),0)) if i else Vector((0,0,0))
        if i and abs(pos.x)<.19 and pos.y<.16:continue
        ob=placed('花圃 · 波斯菊 %03d'%i,rng.choice(types[1:]) if i else types[0],group,BLOOM+pos)
        if i==0:
            spin(ob,lambda t:(.007*cos(t*2.72),.018*sin(3*t),0),3)
        else:
            ob.scale=(rng.uniform(.45,1.16),)*3
            ob.rotation_euler=(rng.uniform(-.15,.15),rng.uniform(-.12,.12),a)
    light(group,'花圃 · 逆光',BLOOM+Vector((-.214,.36,.75)),BLOOM+Vector((0,0,.32)),3.05,.238,(1.,.89,.657))


def monarch(group,i,pos,scale,course):
    root=pivot('蛱蝶 %02d'%i,group,pos,size=.028)
    root.scale=(scale,)*3
    p=Part('蝶 · 触角、足和口器',group,parent=root)
    p.ball('ink2',(0,-.004,.001),(.0023,.014,.002),18,12,ax(.12))
    p.ball('edge',(0,.004,.001),(.0034,.006,.0034),18,10)
    p.ball('edge',(0,.010,.001),.0029,16,10)
    for s in (-1,1):
        p.ball('shiny',(.0022*s,.011,.001),.00137,12,8)
        p.ball('lightSpot',(.0028*s,.0116,.00184),.00028,8,5)
        path=bezier((.001*s,.01,.002),(.002*s,.015,.005),(.006*s,.021,.012),(.009*s,.022,.01),9)
        p.tube('edge',path,.000189,6)
        p.ball('ink2',path[-1],(.00044,.00083,.00048),8,6)
        for j in range(3):
            v=Vector((.003*s,.007-.004*j,0))
            p.tube('edge',[v,v+Vector((.003*s,.001,.0003)),(.007*s,.008-.006*j,-.0078)],.000309,6)
        for j in range(6):
            p.ball('sugar',(.0021*s,-.002-j*.002,0),.000392,8,4)
    p.tube('ink2',bezier((0,.012,.001),(0,.016,-.004),(0,.009,-.007),(0,.007,-.008),9),.000203,6)
    p.finish()
    for s in (-1,1):
        p=Part('蝶 · 前后翅与鳞纹',group,(.0012*s,0,.0016),root)
        for fore in (False,True):
            origin=Vector((.0011*s,.004 if fore else -.002,.00114 if fore else 0))
            def point(t,u=1.,z=0.):
                if fore:
                    a=-.206+1.362*t
                    r=(.0265+.031*sin(pi*t*.83)**.771+.005*sin(pi*t*4.3)*t)
                else:
                    a=-1.487+1.651*t
                    r=.022+.017*max(0,sin(pi*(t*.844+.063)))**.48
                r*=1+.022*cos(t*14*pi)
                return origin+Vector((s*cos(a)*r*u,sin(a)*r*u,z+.054*r*u*sin(a)+.024*r*u*cos(a)))
            # A single two-sided membrane. Both vein edges and scale cells use
            # the same vertices. A thick white spot crosses the membrane once.
            tones=('amber','scarlet','amber','apricot') if i!=2 else (
                'butterflyBlue','arctic','cobalt','butterflyBlue')
            samples=[(0.,.78,'edge')]
            for j in range(8):
                left=(j+.103)/8
                right=(j+.886)/8
                limit=.79 if not fore else .91-.407*bell(j,5.25,2.93)
                a=tones[j%4]
                samples.extend([(left,limit,a),((2*left+right)/3,limit+.021,a),
                                ((left+right)/2,limit+.029,a),((left+2*right)/3,limit+.021,a),
                                (right,limit,'edge')])
                if fore and j in (3,4,5,6):
                    c=(left+right)/2
                    p.ball('sugar',point(c,.718),(.00161,.0028,.000342),12,6,az(-s*(1.26-c)))
            samples.append((1.,.78,'edge'))
            offset=len(p.v)
            p.v.append(origin)
            for t,stop,colour in samples:
                p.v.extend((point(t,.102),point(t,stop),point(t)))
            for j,(_,_,tone) in enumerate(samples[:-1]):
                k=offset+1+j*3
                for mat,face in (('edge',(offset,k,k+3)),(tone,(k,k+1,k+4,k+3)),
                                 ('edge',(k+1,k+2,k+5,k+4))):
                    p._faces([face if s==1 else tuple(reversed(face))],mat,True)
            for j in range(17):
                t=(j+.7)/18
                p.ball('sugar',point(t,.942),(.000744,.000749,.000199),10,6)
        ob=p.finish()
        def flap(t,s=s):
            a=t*tau*4.86+i*2.15
            flight=.5-.5*cos(pi*min(1,max(0,(t-3.2)/.56))) if i==0 else 1.
            angle=(.67+.36*cos(4.617*t)+.083*sin(a))*(1-flight)+(.327+.942*cos(a))*flight
            return (.074,-s*angle,s*.027*sin(a))
        spin(ob,flap)
    def path(t):
        if i==0:
            u=max(0,t-3.26)
            k=1-exp(-u*8)
            dx=.0063*sin(3*t)+u*.196
            dy=-.00246*cos(2.72*t)+.042*sin(7*u)*k
            dz=.3687+k*(.189*u+.033*sin(u*8))
            return BLOOM+Vector((dx,dy,dz)),(.124*k,.25*k*cos(5*t),course+.063*sin(t*3)-.717*k),None
        phi=t*1.44+1.32*i
        return (pos[0]+.31*cos(phi),pos[1]+.21*sin(phi),pos[2]+.079*cos(phi*2.23)),(.21,.33*cos(phi),phi+course),None
    motion(root,path)
    return root


def build(parent=None,fur=True):
    palette()
    sq=layer('松鼠 · 林下拾果',parent,2)
    squirrel.create(sq,fur=fur)
    meadow(sq,'松鼠 · 林下细草',squirrel.TREE,1.89,3492,782,.113)
    ac=squirrel.acorn(sq,None,Vector(squirrel.TREE)+Vector((-.13,-.119,.019)))
    ac.rotation_euler=(1.4,.11,-.5)
    bed=layer('花圃 · 蛱蝶',parent,3)
    flowers(bed)
    for j,offset in enumerate([(0,0,.37),(.25,.35,.406),(-.29,.417,.359),(.82,-.025,.584)]):
        monarch(bed,j,BLOOM+Vector(offset),1.-.054*j,-.376+j*.82)
    meadow(bed,'花圃 · 林下细草',BLOOM,1.973,1711,438,.135)
    return sq,bed



def verges(group):
    import csv
    from geometry import DATA
    source=[]
    for j,tone in enumerate(('flower','seed','pink')):
        p=Part('花境 · '+str(j))
        for t in range(3):
            ang=t*2.37+.57*j
            side=Vector((cos(ang),sin(ang),0))
            top=side*(.023+.092*t)+Vector((0,0,1.-.163*t))
            p.rod('blade2',(0,0,0),top,.0122,6,.0064)
            for n in range(5):
                start=top*(.12+.132*n)
                a=n*2.383+t*1.8
                end=start+Vector((.203*cos(a),.203*sin(a),.176))
                mid=start.lerp(end,.53)+Vector((0,0,.084))
                span=Vector((-.054*sin(a),.054*cos(a),0))
                p.add('blade'+str(1+(t+n)%3),[start,mid+span,mid+Vector((0,0,.029)),mid-span,end],
                      [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],True)
            for u in range(8):
                angle=tau*u/8
                c=Vector((cos(angle),sin(angle),0))
                e=Vector((-sin(angle),cos(angle),0))
                q=top+c*.076+Vector((0,0,.047))
                p.add(tone,[top,q-.036*e,q+Vector((0,0,.02)),q+.036*e,q+c*.045],
                      [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],True)
            p.ball('pollen',top+Vector((0,0,.031)),(.036,.036,.024),7,4)
        source.append(p.mesh())
    with (DATA/'flowers.csv').open(encoding='utf8') as f:
        for j,row in enumerate(csv.DictReader(f)):
            x,y,z=map(float,(row['x'],row['y'],row['height']))
            m=source[int(row['palette'])]
            ob=placed('花境 %03d'%j,m,group,(x,y,.062))
            ob.rotation_euler.z=j*1.48
            ob.scale=(z-.057,)*3
