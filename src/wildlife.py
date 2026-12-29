# SPDX-License-Identifier: MIT
"""Small helpers for the campus wildlife. Axes on birds are X forward, Z up."""
from math import tau, sin, cos, pi, exp
from mathutils import Vector, Matrix
from geometry import layer, Part, pivot, circle
from surfaces import surface
from students import track


def motion(ob, fn, step=1):
    """Sample local transforms. A one-frame step keeps a flapping wing readable."""
    frames = list(range(1,146,step))
    if frames[-1]!=145:
        frames.append(145)
    values = [fn((i-1)/24.) for i in frames]
    channels = [(prop,frames,[v[j] for v in values])
                for j,prop in enumerate(('location','rotation_euler','scale'))
                if values[0][j] is not None]
    track(ob,channels)
    return ob


def spin(ob,fn,step=1):
    return motion(ob,lambda t:(None,fn(t),None),step)


def bell(t,centre,width):
    return exp(-((t-centre)/width)**2)


def ax(a):return Matrix.Rotation(a,3,'X')
def ay(a):return Matrix.Rotation(a,3,'Y')
def az(a):return Matrix.Rotation(a,3,'Z')


def base_palette():
    surface('shiny','动物 / 瞳孔',(.0028,.0043,.0055),.111,coat=.54)
    surface('lightSpot','动物 / 天光','faffff',.156,emission=2.35)
    surface('bluSpot','动物 / 水光','91c1ff',.162,emission=.54)
    surface('charcoal','动物 / 喙与眼眶','201c26',.37,coat=.112)
    surface('ivory','动物 / 象牙白','f5f0df',.46)
    surface('copper','动物 / 瞳环','e78031',.235,coat=.37)
    surface('sunstone','动物 / 内缘','ffd675',.21,coat=.35)
    surface('berry','动物 / 朱红','c94432',.257,coat=.31)


def bright_eye(group, parent, name, centre, side, size, angle, tint, blink=0, dark=.66):
    """Slight forward cant, coloured limbus, convex cornea and two catchlights."""
    stem=pivot(name,group,centre,parent,.004)
    stem.rotation_euler.z=-side*angle
    eye=Part(name+' · 眼底',group,parent=stem)
    def cap(key,r,y,d):
        eye.ball(key,(0,y*size*side,0),(size*r,size*d,size*r),28,16)
    cap('charcoal',1.1,-.021,.512)
    cap(tint,.97,.14,.449)
    if tint=='copper':cap('sunstone',.778,.213,.396)
    cap('shiny',dark,.334,.319)
    eye.ball('lightSpot',(.245*size,.614*size*side,.221*size),.115*size,14,8)
    eye.ball('bluSpot',(-.245*size,.59*size*side,-.224*size),.061*size,12,8)
    ob=eye.finish()
    if blink:
        def close(t):
            h=1-.95*sum(bell(t,c,.05) for c in (blink,blink+2.82,blink+4.91))
            return None,None,(1,1,h)
        motion(ob,close)
    return ob


def feather(p,key,a,b,width,camber=.13,normal=(0,0,1),seed=0,shaft=None):
    """Concave overlapping vanes with a curved rachis and nearly pointed tips."""
    a,b=Vector(a),Vector(b)
    f=(b-a).normalized()
    edge=Vector(normal).cross(f).normalized()
    up=f.cross(edge)
    bias=sin(seed*2.63)
    path=[]
    rings=[]
    for t,gain in [(0,.24),(.215,.92),(.57,1.),(.81,.76),(.945,.403),(1,.049)]:
        m=a.lerp(b,t)+up*(width*camber*4*t*(1-t))+edge*(width*.14*bias*t*t)
        rings.append([m+width*gain*(edge*x+up*(y*.123-.19*x*x))
                      for x,y in circle(8)])
        path.append(m+up*.116*width*gain)
    p.join_rings(rings,key)
    if shaft:
        p.tube(shaft,path[:-1],[width*q for q in (.031,.027,.02,.014,.009)],5)


def lengthwise(p,key,rows,sides=18):
    """A continuous bill or fruit loft. Rows are x, width, height, z."""
    rings=[[(x,w*u,z+h*v)for u,v in circle(sides)] for x,w,h,z in rows]
    p.join_rings(rings,key)


def wake(p,colour,centre,rx,ry,r,a=0,b=tau):
    arc=abs(b-a)<tau-.001
    n=72
    path=[Vector(centre)+Vector((rx*cos(a+(b-a)*j/n),ry*sin(a+(b-a)*j/n),0))
          for j in range(n+int(arc))]
    p.tube(colour,path,[r*(.12+.88*abs(sin(pi*j/n))**.64) for j in range(n+1)]
           if arc else r,6,closed=not arc)
