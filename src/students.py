# SPDX-License-Identifier: MIT
"""Students with measured footfall, plus an analytic two-link bicycle pose.

Paths and style references are editable in data/students.json. Each body
segment uses a shared mesh, and has ordinary Blender position/quaternion keys.
"""
from math import tau, sin, cos, pi, radians, sqrt
import json

import numpy as np
import bpy
from mathutils import Matrix, Vector
from geometry import Part, layer, pivot, array_mesh, placed, DATA, circle, bezier
from surfaces import surface, rgb

FPS=24
END=145


def track(ob, curves):
    """One layered action. Fill key data in batches to keep headless builds quick."""
    action=bpy.data.actions.new(ob.name)
    slot=action.slots.new('OBJECT',ob.name)
    ob.animation_data_create()
    ob.animation_data.action=action
    ob.animation_data.action_slot=slot
    strip=action.layers.new('运动').strips.new(type='KEYFRAME')
    bag=strip.channelbag(slot,ensure=True)
    linear=bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    for name,frames,values in curves:
        array=np.asarray(values)
        for i,x in enumerate(array.T):
            if np.ptp(x)<.000001:
                getattr(ob,name)[i]=float(x[0])
                continue
            fc=bag.fcurves.new(name,index=i)
            k=fc.keyframe_points
            k.add(len(frames))
            k.foreach_set('co',np.column_stack((frames,x)).astype('f4').ravel())
            k.foreach_set('interpolation',np.full(len(frames),linear,'i4'))
            fc.update()


def face_details(group,owner,costume):
    """Add fine facial detail to the three foreground models. Local X is forward."""
    from mathutils.bvhtree import BVHTree
    if costume not in ('w02','w04','w11'):return
    tree=BVHTree.FromPolygons([v.co for v in owner.data.vertices],
                              [p.vertices for p in owner.data.polygons],all_triangles=True)
    scale={'w02':1.,'w11':1.04,'w04':.978}[costume]
    def skin(y,z):
        point=tree.ray_cast(Vector((.142,y*scale,z*scale)),Vector((-1,0,0)),.077)[0]
        return Vector((.00087,0,0))+point if point is not None else Vector((.085,y*scale,z*scale))
    surface('browline','同学 / 眉梢','412c26',.666)
    surface('cheek','同学 / 唇角','a75e58',.539)
    surface('catch','同学 / 眼神光','fff8e3',.116,emission=.857)
    p=Part('眉眼 · '+costume,group,parent=owner)
    for s in (-1,1):
        if costume!='w11':
            path=[skin(s*(.018+.027*t/10),.018+.0031*sin(pi*t/10)-.0019*t/10) for t in range(11)]
            p.tube('browline',path,[.00174-.000095*i for i in range(len(path))],7)
            p.ball('catch',skin(s*.031,.0038),.00107,8,6)
        path=[skin(s*(.016+.0056*t/5),-.055+.002*(t/5)**2) for t in range(6)]
        p.tube('cheek',path,[.00078-.000105*i for i in range(6)],6)
    p.finish()


def uniform(data,costume,labels):
    parts={}
    for n,label in enumerate(labels):
        k=costume+'_%02d'%n
        v=data[k+'v']
        indices=data[k+'f']
        palette=data[k+'p']
        mats=[]
        for c in palette:
            tone=''.join('%02x'%i for i in c)
            cloth=label not in ('头部','马尾')
            kind='衣料' if cloth else '发肤'
            tint=rgb(tone)
            eyes=label=='头部' and tone in ('15141a','36251d')
            kind='眼睛' if eyes else kind
            surf=surface((kind,tone),kind+' / '+tone,tint,.689 if cloth else .22 if eyes else .54,
                         sheen=.17 if cloth else .018,coat=.32 if eyes else .028,
                         grain=(231,.142,.00026,.189) if label in ('上衣','腰') else None)
            mats.append(surf)
        count=len(indices)//3
        name='校服 · '+costume+' / '+label
        parts[label]=array_mesh(name,v,indices,np.full(count,3,'i4'),data[k+'m'],
                                 np.ones(count,bool),mats)
    return parts


def move_root(ob,centre,heading,speed,duration=6.):
    a=radians(heading)
    ob.rotation_euler.z=a
    path=Vector((cos(a),sin(a),0.))*speed*(duration/2)
    track(ob,[('location',(1,END),[Vector(centre)-path,Vector(centre)+path])])


def support_run(seq, parts):
    """Use the lower shoe as a contact constraint, retaining the flight phase."""
    bottoms=[]
    for frames,(label,mesh) in zip(seq,parts.items()):
        if not label.endswith('鞋'):
            continue
        xyz=np.empty(len(mesh.vertices)*3,'f4')
        mesh.vertices.foreach_get('co',xyz)
        w,x,y,z=frames[:,3:].T
        # Third row of the local quaternion's rotation matrix.
        up=np.column_stack((2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)))
        bottoms.append((up @ xyz.reshape(-1,3).T).min(axis=1)+frames[:,2])
    height=np.minimum(*bottoms)
    release=height-np.quantile(height,.61)
    clearance=.5*(release+np.sqrt(release**2+.004**2))
    seq=seq.copy()
    seq[:,:,2]+=clearance+.001-height
    return seq


def walk(row,seq,parts,group,number):
    if row['zone']=='跑道':
        seq=support_run(seq,parts)
    name='同学 %02d'%number
    rig=pivot(name+' · '+row['zone'],group,size=.17)
    rig['步速 m/s']=row['speed']
    move_root(rig,row['center'],row['yaw'],row['speed'])
    for channel,(label,mesh) in zip(seq,parts.items()):
        ob=placed(name+' · '+label,mesh,group,parent=rig)
        if label=="头部":face_details(group,ob,row["look"])
        ob.rotation_mode='QUATERNION'
        frames=np.linspace(1,END,len(channel))
        track(ob,[('location',frames,channel[:,:3]),('rotation_quaternion',frames,channel[:,3:])])
    return rig


def joint(a,b,l1,l2,pole):
    # Solve in the hip–ankle or shoulder–wrist plane.
    axis=b-a
    dist=max(1.e-7,axis.length)
    axis/=dist
    tilt=(pole-axis*pole.dot(axis)).normalized()
    x=(dist*dist+l1*l1-l2*l2)/(2.*dist)
    return a+axis*x+tilt*sqrt(max(0,l1*l1-x*x))


def orient(a,b):
    return Vector((0,0,-1)).rotation_difference((b-a).normalized())


def bicycle(group,parts,position,angle,speed,n):
    name='骑行 %02d'%n
    rig=pivot(name+' · 行进方向',group,size=.14)
    move_root(rig,position,angle,speed)
    surface('bike','单车 / 孔雀蓝','31a0a6',.32,.39,.23)
    frame=Part(name+' · 车架',group,parent=rig)
    radius=.335
    rear,fore=(-.531,0,radius),(.531,0,radius)
    crank=(-.049,0,.325)
    saddle=(-.186,0,.862)
    stem=(.377,0,.804)
    for a,b,d in [(rear,crank,.019),(rear,saddle,.013),(saddle,crank,.022),
                  (stem,crank,.026),(stem,saddle,.017),(stem,fore,.023),
                  (stem,(.351,0,1.045),.016)]:
        frame.rod('bike',a,b,d)
    frame.ball('rubber',saddle,(.123,.082,.033),22,10)
    frame.rod('steel',(.351,-.324,1.045),(.351,.324,1.045),.013)
    for s in (-1,1):
        frame.rod('rubber',(.351,s*.164,1.045),(.351,s*.317,1.045),.022)
    frame.rod('frame',(-.531,-.037,.379),(-.049,-.037,.41),.007)
    frame.rod('frame',(-.531,-.037,.291),(-.049,-.037,.24),.007)
    frame.rod('steel',(-.049,-.042,.325),(-.049,-.033,.325),.089,24)
    frame.finish()
    for j,v in enumerate((rear,fore)):
        p=Part(name+' · 车轮 '+str(j+1),group,v,rig)
        for r,d,m in [(.316,.019,'rubber'),(.291,.007,'steel')]:
            p.tube(m,[(r*x,0,r*z)for x,z in circle(56)],d,8,closed=True)
        for i,(x,z) in enumerate(circle(22)):
            p.rod('steel',(0,(-1)**i*.025,0),(.292*x,0,.292*z),.0018,5)
        p.rod('steel',(0,-.041,0),(0,.041,0),.024)
        ob=p.finish()
        track(ob,[('rotation_euler',(1,END),[(0,0,0),(0,6*speed/radius,0)])])
    hip=Vector((-.177,0,.962))
    rot=Matrix.Rotation(.371,3,'Y')
    for k,loc,ry in [('腰',hip,.16),('上衣',hip,.371),
                     ('头部',hip+rot@Vector((.022,0,.641)),.072),
                     ('马尾',hip+rot@Vector((-.097,0,.699)),.03)]:
        if k in parts:
            ob=placed(name+' · '+k,parts[k],group,loc,rig)
            ob.rotation_euler.y=ry
            if k=="头部":face_details(group,ob,"w04")
    for s,side in [(-1,'右'),(1,'左')]:
        a=hip+rot@Vector((0,.166*s,.418))
        b=Vector((.337,.218*s,1.055))
        elbow=joint(a,b,.264,.31,Vector((0,.29*s,-1)))
        for k,loc,to in [('上臂',a,elbow),('前臂',elbow,b)]:
            ob=placed(name+' · '+side+k,parts[side+k],group,loc,rig)
            ob.rotation_mode='QUATERNION'
            ob.rotation_quaternion=orient(loc,to)
        p=Part(name+' · '+side+'脚踏',group,crank,rig)
        p.rod('steel',(0,.05*s,0),(.162,.05*s,0),.013)
        p.rod('frame',(.162,.05*s,0),(.162,.148*s,0),.017)
        crank_ob=p.finish()
        phase0=pi if s<0 else 0.
        omega=tau*speed/3.64
        track(crank_ob,[('rotation_euler',(1,END),
                         [(0,phase0,0),(0,phase0+omega*6,0)])])
        parts_ob={k:placed(name+' · '+side+k,parts[side+k],group,parent=rig)
                  for k in ('鞋','大腿','小腿')}
        frames=np.linspace(1,END,121)
        points={k:[] for k in parts_ob}
        for t in frames:
            phase=phase0+omega*(t-1)/FPS
            pedal=Vector(crank)+Vector((.162*cos(phase),s*.108,-.162*sin(phase)))
            shoe=pedal+Vector((-.068,0,.023))
            ankle=shoe+Vector((0,0,.077))
            thigh=hip+Vector((0,s*.083,0))
            knee=joint(thigh,ankle,.407,.417,Vector((1,.041*s,0)))
            points['鞋'].append([*shoe,1,0,0,0])
            points['大腿'].append([*thigh,*orient(thigh,knee)])
            points['小腿'].append([*knee,*orient(knee,ankle)])
        for k,v in points.items():
            ob=parts_ob[k]
            ob.rotation_mode='QUATERNION'
            a=np.array(v)
            track(ob,[('location',frames,a[:,:3]),('rotation_quaternion',frames,a[:,3:])])


def students(parent=None):
    group=layer('07　同学们｜步行、跑步、骑行',parent,2)
    index=json.loads((DATA/'students.json').read_text(encoding='utf8'))
    groups={}
    with np.load(DATA/'walks.npz',allow_pickle=False) as data:
        costumes={k:uniform(data,k,v) for k,v in index['looks'].items()}
        actors=index['actors']
        for j,loc,angle in [(0,(344.21,-521.51,.081),180),(1,(345.,-522.56,.081),180),
                            (3,(385.86,-532.97,.063),90)]:
            row=actors[j].copy()
            row.update(zone='游泳馆外',center=loc,yaw=angle)
            actors.append(row)
        for i,row in enumerate(actors):
            zone=row['zone']
            if zone not in groups:
                groups[zone]=layer('学生 / '+zone,group)
            walk(row,data[row['pose']],costumes[row['look']],groups[zone],i+1)
    bikes=layer('学生 / 骑行',group)
    bicycle(bikes,costumes['w04'],(343.52,-507.23,.052),0.,3.18,1)
    bicycle(bikes,costumes['w04'],(-895.36,159.21,.097),90.,2.82,2)
    return group
