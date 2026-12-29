# SPDX-License-Identifier: MIT
"""门口的小黑猫 / a self-contained, looping, hand-posed character.

The cat looks towards -Y locally. One root positions the entire character.
Every motion is stored in the .blend as ordinary keys or shape keys.
"""
from math import cos, sin, pi, tau, radians, exp
import random
import numpy as np
from mathutils import Matrix, Vector
from geometry import Part, array_mesh, placed, pivot, layer, bezier, circle, MATERIALS
from surfaces import surface, bsdf

LENGTH = 144       # 24 fps, 6 seconds. Frame 145 repeats frame 1.
HEAD = (0, -.044, .241)
TINY = .00001


def palette():
    # Dark charcoal with cool guard hairs and a warmer, shorter coat on the nose.
    surface('coat','小猫 / 黑绒',( .0065,.0078,.0105),.65,sheen=.52,
            grain=(900,.56,.00052,.46,(1.,1.,.48)))
    surface('catCheek','小猫 / 胡须垫',(.0135,.013,.015),.76,sheen=.48,
            grain=(840,.41,.00025,.3))
    surface('hairA','小猫 / 底绒',(.008,.009,.013),.73,sheen=.7)
    surface('hairB','小猫 / 柔光针毛',(.036,.040,.048),.6,sheen=.8)
    surface('hairC','小猫 / 暖色耳毛','6d5253',.81,sheen=.39)
    surface('ear','小猫 / 耳廓内侧','624049',.76,sheen=.34,grain=(494,.31,.00021))
    surface('ear2','小猫 / 耳根','372631',.81,sheen=.43)
    surface('rose','小猫 / 鼻头','3c272e',.37,coat=.15,grain=(1351,.21,.00007))
    surface('mouth','小猫 / 唇线','09070a',.63)
    surface('thread','小猫 / 银灰胡须','888381',.48,sheen=.26)
    surface('brow','小猫 / 墨灰触须','58535a',.53)
    surface('liner','小猫 / 眼周','101019',.52)
    surface('lash','小猫 / 眼睑','393136',.42)
    surface('rim','小猫 / 角膜外缘','4a4626',.25,coat=.26)
    surface('pupil','小猫 / 瞳孔',(.0013,.0021,.0034),.155,coat=.28)
    surface('dot','小猫 / 窗光','f9ffff',.115,emission=2.15)
    surface('glow','小猫 / 下眼折光','bddeed',.17,emission=.52)
    for i,c in enumerate(['625432','8c782e','b89931','ceb046','e5c667','f1db7b',
                          '9da24d','bcb558','c18237','dd9f4c']):
        surface('iris'+str(i),'小猫 / 琥珀 %02d'%i,c,.28,coat=.15,emission=.082)


def keys(ob, prop, samples, index=-1):
    for t, value in samples:
        if index < 0:
            setattr(ob, prop, value)
        else:
            getattr(ob, prop)[index] = value
        ob.keyframe_insert(data_path=prop, frame=1+t, index=index)


def angles(ob, samples):
    keys(ob, 'rotation_euler', [(t, tuple(radians(a) for a in r)) for t,r in samples])


def hair(name, group, owner, target, count, length, seed, head=False, shades=('hairA','hairB'), comb=None):
    """Short tapered, combed strands sampled on the actual surface of an ellipsoid.

    The ribbons have a bent tip. Their root sits fractionally below the surface.
    The random stream belongs to this part alone so edits to other parts do not
    change the grooming. The effect can be hidden separately in solid view.
    """
    rng = np.random.default_rng(seed)
    m = target.data
    m.calc_loop_triangles()
    pts = np.empty(len(m.vertices)*3, 'f4')
    tri = np.empty(len(m.loop_triangles)*3, 'i4')
    m.vertices.foreach_get('co', pts)
    m.loop_triangles.foreach_get('vertices', tri)
    a, b, c = pts.reshape(-1,3)[tri.reshape(-1,3)].transpose(1,0,2)
    norm = np.cross(b-a,c-a)
    area = np.linalg.norm(norm,axis=1)
    w = rng.choice(len(area), count, p=area.astype('f8')/area.sum(dtype='f8'))
    n = norm[w] / np.maximum(1e-11, area[w,None])
    s = np.sqrt(rng.random((count,1)))
    t = rng.random((count,1))
    p = a[w]*(1-s)+s*(b[w]*(1-t)+c[w]*t)
    def unit(q):
        return q/np.maximum(np.linalg.norm(q,axis=1)[:,None],1e-10)
    if comb is not None:
        flow = comb(p)
    elif head:
        flow = np.column_stack((p[:,0]*15, .85+p[:,1]*9,
                                .6*np.tanh((p[:,2]-.002)*70)-.26))
        length = length * np.where((p[:,1]<-.028)&(np.abs(p[:,0])<.060),.34,1.)[:,None]
    else:
        flow = np.tile([0.,.28,-1.], (count,1))
    flow = unit(flow-n*(n*flow).sum(1)[:,None]+.18*rng.standard_normal(p.shape))
    direction = unit(n*.64+flow*.84)
    length = length*rng.uniform(.53,1.3,(count,1))
    width = unit(np.cross(flow,n)+.34*rng.standard_normal(p.shape))
    width *= rng.uniform(.00008,.000169,(count,1))
    root = p-.00018*n
    mid = p+length*(direction*.48+n*.067)
    tip = p+length*direction
    good = (p[:,2]>.002) if not head and comb is None else np.ones(count,bool)
    vertex = np.stack([root-width, root+width, mid+width*.52, mid-width*.52,tip],axis=1)[good]
    n_good = len(vertex)
    offset = 5*np.arange(n_good)[:,None]
    inds = offset + np.array([0,1,2,3,3,2,4])
    mat = np.repeat((rng.random(n_good)>.8).astype(int), 2)
    me = array_mesh(name, vertex, inds, np.tile([4,3],n_good),
                    mat, np.ones(n_good*2,bool), shades)
    ob = placed(name,me,group,parent=owner)
    ob.display_type = 'TEXTURED'
    return ob


def headshape(x,y,z):
    # Flatten the curve at eye level, broaden cheeks and taper into the chin.
    cheek = exp(-((z+.26)/.38)**2)
    return x*(1+.075*cheek+.075*min(z,0)), y*(1+.045*cheek), z+.054*y*y*(1-z*z)


def ears(group, head, side):
    # Layered triangular pinna with a woolly rim. Front is -Y.
    s = side
    which = '右' if s < 0 else '左'
    ear = pivot('小猫 · '+which+'耳控制',group,(s*.055,-.001,.041),head,.012)
    p = Part('小猫 · '+which+'耳廓',group,parent=ear)
    # Quadratic sides, slightly rounded tip. A loop travels CCW as seen from the front.
    outline = [(-.038,-.004),(-.033,-.014),(-.021,-.019),(-.007,-.023),(.014,-.024),
               (.028,-.019),(.032,-.006),(.033,.013),(.032,.027),(.029,.047),
               (.025,.062),(.022,.066),(.017,.064),(.009,.060),(-.008,.047),
               (-.024,.030),(-.033,.016)]
    rings = []
    for shrink,y0 in [(.2,.021),(.7,.016),(.97,.005),(1.,-.005),(.975,-.011),
                      (.86,-.015),(.779,-.0145),(.71,-.009),(.54,-.004),(.21,.003)]:
        ring = [(s*(x*shrink+.002*(1-shrink)),y0-.29*z-.07*x+.0017*cos(93*x),
                 .014+(z-.014)*shrink)for x,z in outline]
        if s<0:
            ring.reverse()
        rings.append(ring)
    for index, row in enumerate(rings):
        p.v.extend(row)
        k = len(row)
        if index:
            j0 = (index-1)*k
            mat = 'coat' if index<=5 else 'catCheek' if index==6 else 'ear' if index<9 else 'ear2'
            p._faces(((j0+j,j0+(j+1)%k,j0+k+(j+1)%k,j0+k+j) for j in range(k)),mat,True)
    p._faces([range(k-1,-1,-1)],'coat',True)
    p._faces([range(len(p.v)-k,len(p.v))],'ear2',True)
    p.finish(subd=2)
    tufts = Part('小猫 · '+which+'耳尖细绒',group,parent=ear)
    rng = random.Random(156+s)
    for j in range(100):
        t = rng.random()
        z = -.002+t*.056
        x = .024-.005*t+rng.uniform(-.006,.0025)
        if j%4==1:
            x = -.029+t*.044
            d = .008
        else:
            d = -.010
        y = -.014-z*.26
        q = (s*x, y, z-.005)
        tip = (s*(x+d*rng.uniform(.4,1.45)),y-rng.uniform(.001,.006),z+rng.uniform(.001,.008))
        tufts.rod('hairC' if j%5==0 else 'hairB', q, tip, rng.uniform(.00012,.0004),4,.000026)
    for j in range(13):
        x = s*(.02+rng.uniform(-.003,.003))
        tufts.rod('hairB',(x,-.024,.062),(x+s*.002,-.026,.066+rng.random()*.006),.00019,4,.000018)
    tufts.finish()
    base = (1,-5*s,13*s)
    f = 20 if s>0 else 25
    angles(ear,[(0,base),(f-4,base),(f,(-8,3*s,26*s)),(f+7,(-1,-4*s,16*s)),
                (59,(-4,-6*s,11*s)),(82,(3,-7*s,9*s)),(92,(-3,-2*s,23*s)),
                (96,(4,-7*s,12*s)),(122,base),(144,base)])


def eye(group, head, s):
    which = '左' if s>0 else '右'
    eye_root = pivot('小猫 · '+which+'眼眨眼',group,(s*.034,-.066,.0028),head,.007)
    eye_root.rotation_euler.z = s*.30
    p = Part('小猫 · '+which+'眼轮廓',group,parent=eye_root)
    p.ball('liner',(0,.00065,0),(.0248,.0108,.02425),48,24)
    p.ball('rim',(0,-.00048,.0003),(.0237,.0106,.0234),48,24)
    p.finish()
    iris = Part('小猫 · '+which+'眼虹膜',group,parent=eye_root)
    # Radial gold, hazel and lime fibres beneath a clear curved lens.
    rng = random.Random(654+s)
    count = 128
    for row,r in enumerate((.48,.63,.71,.8,.91,.959,1.0)):
        for j,(x,z) in enumerate(circle(count)):
            iris.v.append((r*.0228*x,-.01185+.007*(r**2),r*.0223*z))
        if row:
            for j,(x,z) in enumerate(circle(count)):
                tone = [0,8,8,2,3,4,1][row]
                tone = min(5,max(0,tone+rng.choice((-1,0,0,0,1)))) if tone<8 else tone+rng.randrange(2)
                if z>.32:
                    tone = 0 if row in (1,2,6) else rng.choice((0,1,1,2,6))
                if -.4<z<.35 and row in (4,5) and j%3:
                    tone = rng.choice((6,7,2,4))
                j1 = row*count+j
                j2 = row*count+(j+1)%count
                iris._faces([(j1-count,j1,j2,j2-count)],'iris'+str(tone),True)
    iris.finish()
    p = Part('小猫 · '+which+'眼瞳光',group,parent=eye_root)
    p.ball('pupil',(-s*.0006,-.009,.0006),(.0148,.0049,.01845),48,26)
    p.ball('dot',(-.0064,-.01375,.0074),(.00315,.00055,.00315),20,12)
    p.ball('dot',(-.0018,-.01335,.0101),(.001,.00028,.0010),16,9)
    p.ball('glow',(.0088,-.01168,-.0088),(.00123,.00055,.00117),12,8)
    p.finish()
    line = Part('小猫 · '+which+'眼睑',group,parent=eye_root)
    path = [(.023*cos(t),-.0059-.0007*sin(t),.023*sin(t)) for t in np.linspace(3.4,5.8,16)]
    line.tube('lash',path,.00063,6)
    line.finish()
    frames = [(0,1),(10,1),(12,.072),(13,.056),(16,1),(34,1),(62,1),(77,.94),
              (80,.046),(82,.04),(86,.98),(99,1),(111,1),(113,.055),(116,1),(144,1)]
    keys(eye_root,'scale',frames,2)


def muzzle(group, head):
    p = Part('小猫 · 双颊和下巴',group,parent=head)
    for s in (-1,1):
        p.ball('catCheek',(s*.0118,-.067,-.0194),(.0194,.0119,.0146),30,18)
    p.ball('catCheek',(0,-.0615,-.031),(.0195,.0126,.0117),30,16)
    p.finish()
    p = Part('小猫 · 鼻尖',group,parent=head)
    p.ball('rose',(0,-.0799,-.014),(.0091,.0041,.0059),32,16,
           shape=lambda x,y,z:(x*(1.+.66*z),y,z))
    for s in (-1,1):
        p.ball('mouth',(s*.0056,-.0831,-.0141),(.00184,.0006,.00112),14,8)
        path = bezier((0,-.0792,-.0247),(s*.004,-.0803,-.029),
                      (s*.009,-.079,-.0323),(s*.0176,-.0759,-.0261),16)
        p.tube('mouth',path,[.00078-.000036*i for i in range(17)],8)
    p.tube('mouth',[(0,-.0808,-.017),(0,-.079,-.021),(0,-.0792,-.0247)],.00071)
    p.finish()
    # Both white and smoky whiskers; tapered tips to avoid a wire-like look.
    w = Part('小猫 · 触须与眉须',group,parent=head)
    for s in (-1,1):
        for i in range(8):
            x = .0195+.002*(i%3)
            z = -.0168-.00177*i
            p0 = (s*x,-.0771,z)
            q = bezier(p0,(s*.046,-.091,z+.0088-i*.00092),
                       (s*.075,-.1,z+.023-i*.0056),
                       (s*(.101-.004*(i%3)),-.089-(i%3)*.003,z+.019-i*.0071),15)
            w.tube('thread' if i in (1,3,5) else 'brow',q,np.linspace(.000205,.000025,16),5)
            w.ball('mouth',p0,.00054,8,5)
        for i in range(3):
            q = bezier((s*.042,-.056,.029),(s*.048,-.063,.045+i*.003),
                       (s*.061,-.064,.054+i*.005),(s*(.077-i*.011),-.062,.058+i*.006),10)
            w.tube('brow',q,np.linspace(.000167,.000021,11),5)
    w.finish()


def sculpt_body(group, torso, pieces):
    """Fuse paws, haunches and shoulder volumes before combing the short coat."""
    import bpy
    import bmesh
    bm = bmesh.new()
    for piece in pieces:
        bm.from_mesh(piece.data)
    me = bpy.data.meshes.new('小猫 · 躯干与四爪')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MATERIALS['coat'])
    for piece in pieces:
        bpy.data.objects.remove(piece,do_unlink=True)
    cat = placed('小猫 · 躯干与四爪',me,group,parent=torso)
    me.remesh_voxel_size = .00175
    me.remesh_voxel_adaptivity = 0.
    me.use_remesh_preserve_volume = True
    bpy.context.view_layer.objects.active = cat
    cat.select_set(True)
    bpy.ops.object.voxel_remesh()
    cat.select_set(False)
    bm = bmesh.new()
    bm.from_mesh(cat.data)
    for _ in range(5):
        bmesh.ops.smooth_vert(bm,verts=bm.verts[:],factor=.68,
                              use_axis_x=True,use_axis_y=True,use_axis_z=True)
    for vert in bm.verts:
        if vert.co.z < .004:
            vert.co.z = max(.00003,vert.co.z-.0023)
    for face in bm.faces:
        face.material_index=0
        face.smooth=True
    bm.to_mesh(cat.data)
    bm.free()
    return cat



def legs(group, body):
    pieces=[]
    for s in (-1,1):
        side = '左' if s>0 else '右'
        back = Part('小猫 · '+side+'后腿',group,parent=body)
        back.ball('coat',(s*.044,.058,.069),(.048,.062,.065),34,24)
        back.ball('coat',(s*.065,.009,.0214),(.026,.044,.0204),32,19)
        for i in range(3):
            back.ball('catCheek',(s*(.065+i*.011-.011),-.019,.0134),(.0108,.0147,.0125),16,12)
        pieces.append(back.finish())
        front = Part('小猫 · '+side+'前腿',group,parent=body)
        rings=[]
        for z,x,y,r in [(.018,.036,-.057,.014),(.037,.035,-.054,.0175),(.065,.034,-.049,.0181),
                        (.107,.038,-.036,.024),(.149,.042,-.021,.022),(.163,.04,-.012,.012)]:
            rings.append([(s*x+r*a,y+r*b,z)for a,b in circle(22)])
        front.join_rings(rings,'coat')
        pieces.append(front.finish())
        front = Part('小猫 · '+side+'前爪和趾尖',group,parent=body)
        x,y = s*.035,-.068-s*.0045
        front.ball('coat',(x,y,.019),(.0231,.033,.0186),32,18)
        for i in range(-1,2):
            # A soft raised seam between three individually modelled toes.
            front.ball('catCheek',(x+.0128*i,y-.0205+.003*abs(i),.0123),
                       (.0108,.0156,.01201),20,14)
        pieces.append(front.finish())
    return pieces


def tail(group, base):
    """A grounded curl with delayed motion concentrated near the tip."""
    def sweep(phase):
        path = bezier((.021,.089,.054),(.065,.154,.025),
                      (.148,.091,.019),(.152,.025,.019),21)
        curl = .5-.5*cos(phase)
        path.extend(bezier(path[-1],(.155,-.044,.019),(.128,-.092,.0188),
                           (.092+.018*curl,-.104-.021*curl,.0188+.034*curl),19)[1:])
        path.extend(bezier(path[-1],(.078+.034*curl,-.116-.030*curl,.019+.061*curl),
                           (.069+.056*curl,-.124-.041*curl,.019+.088*curl),
                           (.050+.077*curl,-.124-.044*curl,.019+.096*curl),14)[1:])
        for j,q in enumerate(path):
            q.x += .015*sin(phase*2-j*.049)*((j/54)**2)
            q.z += .003*(1+sin(phase*3-j*.09))*((j/54)**4)
        radii = [.019+.001*cos(.12*j) for j in range(55)]
        radii[-6:] = [.017,.0163,.0149,.012,.008,.003]
        part = Part('小猫 · 绕爪的尾巴',group,parent=base)
        part.tube('coat',path,radii,n=16)
        # Same deterministic strand coordinates in every shape key. This keeps
        # guard hairs attached to the curl even while the tip changes direction.
        rng = np.random.default_rng(750)
        K = 9800
        t = rng.uniform(.5,53.6,K)
        angle = rng.uniform(0,16,K)
        rows, columns = t.astype(int), angle.astype(int)
        def mix(a,b,c):
            return a+(b-a)*c[:,None]
        def normalized(vec):
            return vec/np.maximum(np.linalg.norm(vec,axis=1)[:,None],1e-9)
        tube = np.array(part.v).reshape(55,16,3)
        a = mix(tube[rows,columns],tube[rows,(columns+1)%16],angle-columns)
        b = mix(tube[rows+1,columns],tube[rows+1,(columns+1)%16],angle-columns)
        loc = mix(a,b,t-rows)
        centre = np.array(path)
        norm = normalized(loc-mix(centre[rows],centre[rows+1],t-rows))
        direct = normalized(b-a)+.72*norm+.21*rng.standard_normal((K,3))
        tangent = normalized(np.cross(norm,direct)) * rng.uniform(.00010,.00022,(K,1))
        start = loc-.00012*norm
        end = loc+direct*rng.uniform(.0015,.0036,(K,1))
        end[:,2] = np.maximum(end[:,2],.00005)
        offset = len(part.v)
        part.v.extend(np.stack([start-tangent,start+tangent,end],axis=1).reshape(-1,3))
        if not phase:
            for j in range(K):
                a = offset+3*j
                part._faces([(a,a+1,a+2)],'hairB' if j%5==1 else 'hairA',False)
        return part
    initial = sweep(0)
    ob = initial.finish()
    ob.shape_key_add(name='静坐')
    count=12
    for i in range(1,count):
        sk = ob.shape_key_add(name='尾尖 %02d'%i, from_mix=False)
        sk.data.foreach_set('co',np.array(sweep(tau*i/count).v,'f4').ravel())
        f = i*(LENGTH//count)
        keys(sk,'value',[(f-12,0),(f,1),(f+12,0)])
    return ob


def make_cat(parent, position, yaw=pi, fur=True):
    palette()
    group = layer('52.8 · 门口小黑猫',parent,6)
    groom = layer('52.8b · 短绒毛｜可隐藏',group)
    base = pivot('小猫 · 移动整只猫',group,position,size=.065)
    base.rotation_euler.z = yaw
    base['说明'] = '根节点，朝局部 −Y。24 帧/秒，1–144 循环，145 与 1 相同。'
    base['来源'] = '按门口常见黑猫的描述创作，眼色与动作是美术设定。'
    torso = pivot('小猫 · 呼吸',group,parent=base,size=.038)
    keys(torso,'scale',[(t,(1+.013*v,1+.016*v,1+.017*v))
                         for t,v in [(0,0),(19,.85),(44,0),(62,1),(86,.05),(113,.88),(144,0)]])
    p = Part('小猫 · 背部和胸口',group,parent=torso)
    def shape(x,y,z):
        return x*(1-.32*z), y*(1-.27*z)-.59*z, z
    p.ball('coat',(0,.022,.1215),(.065,.062,.106),52,38,shape=shape)
    chest = p.finish()
    chest = sculpt_body(group,torso,[chest]+legs(group,torso))
    tail(group,base)
    head = pivot('小猫 · 转头',group,HEAD,torso,.047)
    angles(head, [(0,(5,-4,0)),(12,(3,-3,1)),(21,(5,-4,1)),(29,(11,6,21)),
                  (38,(16,10,27)),(54,(18,11,25)),(67,(8,2,7)),(79,(2,1,2)),
                  (93,(6,-7,-14)),(103,(11,-9,-20)),(114,(8,-6,-19)),
                  (126,(5,-2,-6)),(138,(5,-4,0)),(144,(5,-4,0))])
    p = Part('小猫 · 圆脸',group,parent=head)
    p.ball('coat',(0.,0.,0.),(.085,.071,.073),72,44,shape=headshape)
    face = p.finish()
    if fur:
        hair('小猫 · 胸背短毛',groom,torso,chest,81000,.0053,180)
        hair('小猫 · 脸颊短毛',groom,head,face,61000,.0051,502,True)
    for s in (-1,1):
        ears(group,head,s)
        eye(group,head,s)
    muzzle(group,head)
    return base
