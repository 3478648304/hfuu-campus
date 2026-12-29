# SPDX-License-Identifier: MIT
"""Render a continuous flight from the instanced mesh exported by flight_cache.py."""
from pathlib import Path
import argparse
import sys
import json
import time

import numpy as np
import moderngl as gl
import cv2 as cv

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from flight import pose, projection, DURATION, FPS, FRAMES
import flight_shaders as sh

cv.setNumThreads(1)
START = time.monotonic()


def report(*values):
    print(*values,round(time.monotonic()-START,2),flush=True)


def matrix(p,name,m):
    p[name].write(m.T.astype('f4').tobytes())


def unit(v):
    return v / np.linalg.norm(v)


def noise(ctx):
    rng = np.random.default_rng(30156)
    layers = []
    for n in (16,96,464):
        row = np.zeros((1024,1024),'f4')
        for j in range(4):
            n0 = min(1024,n*2**j)
            buf = rng.standard_normal((n0,n0)).astype('f4')
            pad = np.pad(buf,1,mode='wrap')
            m = ((np.arange(1024,dtype='f4')+.5)/1024*n0+.5)
            row += cv.remap(pad,*np.meshgrid(m,m),interpolation=cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)*.57**j
        layers.append(row/row.std())
    data = np.clip(128.+np.stack(layers,axis=2)*43.,0.,255.).astype('u1')
    texture = ctx.texture((1024,1024),3,data.tobytes(),alignment=1)
    texture.build_mipmaps()
    return texture


def shadowview(sun,vertical=False):
    x,y = (0.,0.) if vertical else sun[:2]/sun[2]
    # At the ground plane this projection is axis aligned.
    return np.array([[1/1270.,0.,-x/1270.,325./1270.],
                     [0.,1/875.,-y/875.,0.],
                     [0.,0.,-1/64.,.75],
                     [0.,0.,0.,1.]],'f4')


class Site:
    def __init__(self,folder,ctx):
        d=np.load(folder/'scene.npz',allow_pickle=False)
        self.world=d['world'].copy()
        self.ids=d['ids']
        self.tree=d['tree']
        self.offsets=d['offset'].reshape(-1,3,2)
        self.dyn=d['dyn']
        self.moves=np.load(folder/'motion.npy',allow_pickle=False)
        self.names=json.loads((folder/'meshes.json').read_text('utf-8'))
        self.ctx=ctx
        bb=d['bounds']
        self.length=len(self.world)
        centre=np.column_stack([bb.mean(axis=1),np.ones(self.length,'f4')])
        self.centre=np.einsum('nij,nj->ni',self.world,centre)
        self.size=np.linalg.norm(np.ptp(bb,axis=1)*np.linalg.norm(self.world[:,:3,:3],axis=1),axis=1)*.505
        self.size[self.dyn]+=12.
        self.skip=np.array([self.names[i].startswith(('小猫 · 胸背短毛','小猫 · 脸颊短毛','松鼠 · 尾毫','松鼠 · 身毛','松鼠 · 绒毛','松鼠 · 林下细草','波斯菊 ·','花境 ·','花圃 · 林下细草','蛱蝶 ·','花间 ·'))for i in self.ids])
        self.firstTime=np.zeros(len(self.dyn),'f4')
        # Locate each moving group along the shot. Play the available animation
        # near closest approach, then hold the endpoints out of view.
        moments=np.arange(0,DURATION,.5)
        centres=np.stack([pose(t)[0]for t in moments])
        # Freeze each tree at the highest detail needed along the whole path.
        nearest_camera=np.full(self.length,1.e9)
        for pos in centres[::2]:
            nearest_camera=np.minimum(nearest_camera,np.linalg.norm(self.centre[:,:3]-pos,axis=1))
        self.level=np.where(self.tree,(nearest_camera>158.).astype('i4')+(nearest_camera>380.),0)
        nearest=np.sum((centres[:,None]-self.centre[self.dyn,:3])**2,axis=2).argmin(axis=0)
        self.firstTime=moments[nearest]
        for i in range(len(nearest)):
            x,y,z=self.centre[self.dyn[i],:3]
            if y>80 and x<-685:self.firstTime[i]=8.2
            elif x<-480 and y<20:self.firstTime[i]=30.
            elif y<-490 and x>257:self.firstTime[i]=79.1
            elif x>125 and y<-173:self.firstTime[i]=67.9
            elif x>-58 and y>-208:self.firstTime[i]=60.
            elif x<-72 and x>-222:self.firstTime[i]=48.4
        with (folder/'model.bin').open('rb') as f:
            data=np.fromfile(f,dtype='u1')
        self.vbo=ctx.buffer(data)
        del data
        rows=(len(self.ids)+127)//128
        self.tbuf=ctx.texture((384,rows),4,dtype='f4')
        self.tbuf.filter=(gl.NEAREST,gl.NEAREST)
        self.batch=np.zeros((128*rows,3,4),dtype='f4')
        self.tbuf.use(0)
        self.depth=ctx.program(vertex_shader=sh.SHADOW,fragment_shader=sh.DEPTH)
        self.color=ctx.program(vertex_shader=sh.VERTEX,fragment_shader=sh.SURFACE)
        self.mirror=ctx.program(vertex_shader=sh.VERTEX,fragment_shader=sh.MIRROR)
        self.sky=ctx.program(vertex_shader=sh.TRIANGLE,fragment_shader=sh.SKY)
        self.triangle=ctx.vertex_array(self.sky,[])
        self.vao={
            self.depth:ctx.vertex_array(self.depth,[(self.vbo,'3f 8x','point')]),
            self.mirror:ctx.vertex_array(self.mirror,[(self.vbo,'3f 4f1 4f1','point','paint','direction')]),
            self.color:ctx.vertex_array(self.color,[(self.vbo,'3f 4f1 4f1','point','paint','direction')])
        }
        self.sun=unit(np.array([.748,-.59,.724],dtype='f4'))
        for p in (self.depth,self.color,self.mirror):p['matrices']=0
        self.color['sunMap']=1
        self.color['heights']=2
        self.color['grain']=3
        self.color['mirrorMap']=4
        self.mirror['sun'].value=self.sky['sun'].value=self.color['sun'].value=tuple(self.sun)
        self.noise=noise(ctx)
        self.noise.use(3)
        self.orth=shadowview(self.sun,True)
        self.light=shadowview(self.sun)
        matrix(self.color,'sunlight',self.light)
        matrix(self.color,'overhead',self.orth)
        report('Loaded',self.length,'instances')

    def animate(self,s):
        timecode=np.clip((s-self.firstTime)*8.+24.,0.,48.)
        a=np.minimum(timecode.astype('i4'),47)
        ids=np.arange(len(a))
        k=(timecode-a).astype('f4')[:,None,None]
        self.world[self.dyn]=self.moves[a,ids]*(1-k)+self.moves[a+1,ids]*k

    def selected(self,proj=None,eye=None):
        if proj is None:
            subset=np.flatnonzero(~self.skip)
            level=self.level[subset]
        else:
            # Conservative world-space sphere test on the four sides of the
            # frustum. Screen coverage can change without a cell-by-cell pop.
            planes=proj[[2,2,2,2]]+proj[[0,0,1,1]]*np.array([[1],[-1],[1],[-1]],'f4')
            planes/=np.linalg.norm(planes[:,:3],axis=1)[:,None]
            visible=((self.centre @ planes.T)>=-self.size[:,None]).all(1)
            distance=np.linalg.norm(self.centre[:,:3]-eye,axis=1)
            visible&=(distance-self.size<max(1430.,eye[2]*6.6))
            subset=np.flatnonzero(visible&~self.skip)
            level=self.level[subset]
        key=self.ids[subset]*3+level
        order=np.argsort(key,kind='stable')
        groups,n=np.unique(key[order],return_counts=True)
        slices=self.offsets.reshape(-1,2)[groups]
        return subset[order],slices,n

    def draw(self,program,batch,cam):
        chosen,ranges,n=batch
        self.batch[:len(chosen)]=self.world[chosen,:3,:4]
        self.tbuf.write(self.batch.tobytes())
        matrix(program,'camera',cam)
        base=program['startAt']
        vao=self.vao[program]
        ptr=0
        for (first,count),instances in zip(ranges,n):
            base.value=int(ptr)
            vao.render(vertices=int(count),first=int(first),instances=int(instances))
            ptr+=instances

    def shadows(self,res):
        ctx=self.ctx
        ctx.enable(gl.DEPTH_TEST)
        ctx.depth_func='<'
        batch=self.selected()
        def lightpass(size,cam):
            tex=ctx.depth_texture((size,size))
            tex.repeat_x=tex.repeat_y=False
            fb=ctx.framebuffer(depth_attachment=tex)
            fb.use()
            fb.clear(depth=1.)
            self.draw(self.depth,batch,cam)
            ctx.finish()
            fb.release()
            return tex
        self.keys=lightpass(res,self.light)
        self.keys.compare_func='<='
        self.keys.filter=(gl.LINEAR,gl.LINEAR)
        self.keys.use(1)
        self.height=lightpass(min(res,4096),self.orth)
        self.height.compare_func=''
        self.height.build_mipmaps()
        self.height.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        self.height.use(2)
        report('Shadow and sky occlusion',res)

    def target(self,width,samples):
        self.W=width
        self.H=width*9//16
        wh=(self.W,self.H)
        ctx=self.ctx
        self.frame=ctx.framebuffer([ctx.renderbuffer(wh,4,samples=samples)],
                                   depth_attachment=ctx.depth_renderbuffer(wh,samples=samples))
        self.resolve=ctx.framebuffer([ctx.texture(wh,4,dtype='f1')])

        mw=(self.W//2,self.H//2)
        self.reflection=ctx.texture(mw,3,dtype='f1')
        self.reflection.repeat_x=self.reflection.repeat_y=False
        self.water=ctx.framebuffer([self.reflection],depth_attachment=ctx.depth_renderbuffer(mw))
        self.color['pixel'].value=(1./width,1./self.H)

    def render(self,s):
        ctx=self.ctx
        proj,eye=projection(s)
        batch=self.selected(proj.astype('f4'),eye)
        self.animate(s)
        clip=5.
        cam=np.vstack([proj,proj[-1]])
        cam[2,3]-=2*clip
        # Reflect the world in the model's water plane z = 0.044 m.
        plane=cam.copy()
        plane[:,3]+=.088*plane[:,2]
        plane[:,2]*=-1.
        self.water.use()
        self.water.clear(.68,.797,.904,1.,depth=1.)
        ctx.enable(gl.DEPTH_TEST)
        self.mirror['eye'].value=tuple(eye)
        mirror_view=proj.copy()
        mirror_view[:,3]+=.088*mirror_view[:,2]
        mirror_view[:,2]*=-1.
        self.draw(self.mirror,self.selected(mirror_view.astype('f4'),eye),plane)
        self.reflection.use(4)
        self.frame.use()
        self.frame.clear(.72,.855,.95,1.,depth=1.)
        ctx.disable(gl.DEPTH_TEST)
        self.sky['moment'].value=s
        matrix(self.sky,'screenRay',np.linalg.inv(proj[:,:3]))
        self.triangle.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        self.color['moment'].value=s
        self.color['eye'].value=tuple(eye)
        self.color['farMist'].value=624.+eye[2]*2.73+max(0.,eye[2]-145.)*2.59
        self.draw(self.color,batch,cam)
        ctx.copy_framebuffer(self.resolve,self.frame)
        raw=self.resolve.read(components=4,alignment=1)
        a=np.frombuffer(raw,'u1').reshape(self.H,self.W,4)
        return cv.cvtColor(a[::-1],cv.COLOR_RGBA2BGR),int(batch[1][:,1] @ batch[2]//3)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--output-width',type=int,default=0)
    ap.add_argument('--shutter',type=float,default=0.,help='Two-sample shutter fraction of a frame (0..1)')
    ap.add_argument('--samples',type=int,default=4)
    ap.add_argument('--shadow',type=int,default=6144)
    ap.add_argument('--times',type=float,nargs='+')
    ap.add_argument('--start',type=int,default=0)
    ap.add_argument('--end',type=int,default=FRAMES)
    args=ap.parse_args()
    if not (args.width>0 and args.width%16==0):ap.error('Select a positive multiple of 16.')
    if not (0<=args.output_width<=args.width and args.output_width%16==0):ap.error('Invalid output width.')
    if not (0<=args.start<args.end<=FRAMES and 0<=args.shutter<=1):ap.error('Check frame range and shutter.')
    args.out.mkdir(parents=True,exist_ok=True)
    ctx=gl.create_standalone_context(require=330)
    print('GPU',ctx.info['GL_RENDERER'],ctx.max_samples,flush=True)
    site=Site(args.cache,ctx)
    site.shadows(args.shadow)
    site.target(args.width,args.samples)
    ts=args.times if args.times else [i/FPS for i in range(args.start,args.end)]
    for i,s in enumerate(ts):
        name=('view_%05d'%round(s*100) if args.times else '%05d'%round(s*FPS))+'.jpg'
        target=args.out/name
        if target.is_file():continue
        if args.shutter:
            dt=args.shutter/(4*FPS)
            image,tris=site.render(max(0.,s-dt))
            image=cv.addWeighted(image,.5,site.render(min(s+dt,DURATION))[0],.5,0.)
        else:
            image,tris=site.render(s)
        if args.output_width:
            image=cv.resize(image,(args.output_width,args.output_width*9//16),interpolation=cv.INTER_AREA)
        raw=cv.imencode('.jpg',image,[cv.IMWRITE_JPEG_QUALITY,97])[1]
        tmp=target.with_suffix('.partial')
        tmp.write_bytes(raw.tobytes())
        tmp.replace(target)
        if args.times or i%30==0:report('Rendered',name,tris,'triangles')
    report('Finished',len(ts))


if __name__=='__main__':
    main()
