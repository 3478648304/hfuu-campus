# SPDX-License-Identifier: MIT
"""Render one or more shots from a saved scene, without changing that file.

Example: blender -b build/HFUU-Campus.blend -P src/capture.py -- --shots cat
"""
import sys,time,argparse,math
from pathlib import Path

import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tour import SHOTS,S,animate_camera,positions


def grade(sc):
    """Mist is depth driven. Keep the colour of the sky, even for close-ups."""
    tree=bpy.data.node_groups.new('锦绣 · 空气透视','CompositorNodeTree')
    sc.compositing_node_group=tree
    sc.view_layers[0].use_pass_mist=True
    sc.render.use_compositing=True
    sc.world.mist_settings.falloff='LINEAR'
    tree.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    def node(k,x,y):
        p=tree.nodes.new(k)
        p.location=(x,y)
        return p
    def live(sockets,tag):
        return next(x for x in sockets if x.enabled and x.name==tag)
    rl=node('CompositorNodeRLayers',-650,124)
    strength=node('ShaderNodeMath',-325,-185)
    strength.operation='MULTIPLY'
    blend=node('ShaderNodeMix',-69,111)
    blend.data_type='RGBA'
    to=node('NodeGroupOutput',278,155)
    link=tree.links.new
    link(rl.outputs['Mist'],strength.inputs[0])
    link(strength.outputs[0],live(blend.inputs,'Factor'))
    link(rl.outputs['Image'],live(blend.inputs,'A'))
    link(live(blend.outputs,'Result'),to.inputs['Image'])
    return strength.inputs[1],live(blend.inputs,'B')


def relight(sc,s,inputs):
    sun=next(o for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN')
    sun.rotation_euler=(-Vector(s.sun)).to_track_quat('-Z','Y').to_euler()
    sun.data.energy=3.03 if s.key!='last' else 3.857
    sun.data.angle=.093 if s.key not in ('last','pair','wide') else .064
    k=s.warm
    sun.data.color=(1.,.993-.397*k,.967-.626*k)
    sc.world.mist_settings.start=s.haze[0]
    sc.world.mist_settings.depth=s.haze[1]
    reduction={'wide':.322,'phase1':.385,'phase23':.318,'last':.406,
               'squirrel':.157,'doves':.216,'wings':.0,'cat':.0,'landing':.0}
    inputs[0].default_value=s.haze[2]*reduction.get(s.key,.571)
    inputs[1].default_value=(.552+.42*k,.73-.036*k,.97-.412*k,1.)
    sc.view_settings.exposure=s.expo
    sc.render.motion_blur_shutter=.28 if s.key in ('wings','swallows','takeoff','doves') else .414
    # The twilight shot is lit by the same sky at a lower intensity.
    worldbg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
    worldbg.inputs['Strength'].default_value=.62 if s.key=='last' else .962


def configure(sc,width,stills):
    r=sc.render
    r.resolution_x=width
    r.resolution_y=width*9//16
    r.resolution_percentage=100
    r.use_persistent_data=True
    r.use_motion_blur=not stills
    r.fps=30
    r.fps_base=1
    r.frame_map_old=24
    r.frame_map_new=30
    sc.frame_step=1
    r.use_file_extension=True
    r.use_sequencer=False
    r.image_settings.color_mode='RGB'
    if stills:
        r.image_settings.file_format='JPEG'
        r.image_settings.quality=96
    else:
        r.image_settings.media_type='VIDEO'
        r.ffmpeg.format='MPEG4'
        r.ffmpeg.codec='H264'
        r.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
        r.ffmpeg.ffmpeg_preset='GOOD'
        r.ffmpeg.gopsize=30
        r.ffmpeg.audio_codec='NONE'
        r.ffmpeg.use_max_b_frames=True
        r.ffmpeg.max_b_frames=2
    c=sc.cycles
    c.use_adaptive_sampling=False
    c.use_denoising=True
    c.denoising_prefilter='FAST'
    c.denoising_quality='BALANCED' if stills else 'HIGH'
    c.caustics_reflective=False
    c.caustics_refractive=False
    c.sample_clamp_indirect=2.49
    c.max_bounces=3
    c.diffuse_bounces=1
    c.glossy_bounces=2
    c.transmission_bounces=2
    c.transparent_max_bounces=7
    c.seed=305
    c.use_animated_seed=False
    return grade(sc)


def inventory(sc):
    # Cache bounds before changing any visibility. The scene on disk is never overwritten.
    sc.frame_set(90)
    items=[]
    for o in sc.objects:
        if o.type not in ('LIGHT','MESH') or (o.type=='LIGHT' and o.data.type=='SUN'):continue
        name=o.name
        if name.startswith('连续草地'):continue
        pos=o.matrix_world.translation.copy()
        if o.get('campus_id') or o.get('参考体块') or (o.type=='MESH' and o.parent is None and not name.startswith('林木')):
            size=.561*o.dimensions.length
        else:
            size=1.71
        if name.startswith('52 · '):size=max(size,54.)
        items.append((o,pos,size))
    return items


def cull(s,objects):
    key=s.key
    loc,aim=positions(s,.5)
    direction=(aim-loc).normalized()
    margin,reach=74,1230
    if key in ('cat','landing','pool','entry'):
        margin,reach=27,182 if key=='entry' else 135
    elif key in ('squirrel','wings','doves','pair','swallows'):
        margin,reach=24,229
    elif key in ('phase1','phase23','wide','last'):
        margin,reach=1402,5800
    else:
        margin+=.52*(Vector(s.eye_end)-Vector(s.eye)).length
    visible=0
    for ob,pos,size in objects:
        vec=pos-loc
        d=vec.length
        name=ob.name
        r=size+margin
        hidden=d>reach+size or direction.dot(vec)<-r
        if name.startswith('林木') and d>margin and direction.dot(vec)<.55*d-margin:
            hidden=True
        # Hair, small birds and ground litter disappear below a pixel when high above.
        if name.startswith(('小猫','松鼠','蛱蝶','蝶 ·','花圃 ·','花境 ')) and d>125:hidden=True
        if ob.hide_render!=hidden:ob.hide_render=hidden
        visible+=not hidden
    print(f'{key}: {visible} visible objects',flush=True)


def capture(sc,out,chosen,width,stills,samples=None,fast=False,limit=0):
    if not bpy.app.background or not sc.get('项目'):
        raise RuntimeError('Open the generated campus with Blender in background mode.')
    assert sum(s.count for s in S)==64*30
    import os
    if 'BLENDER_TEMP' in os.environ:
        bpy.context.preferences.filepaths.temporary_directory=os.environ['BLENDER_TEMP']
    out.mkdir(parents=True,exist_ok=True)
    inputs=configure(sc,width,bool(stills))
    objects=inventory(sc) if not fast else None
    for key in chosen:
        s=SHOTS[key]
        sc.cycles.samples=samples or s.samples
        sc.cycles.max_bounces=3 if s.key in ('pool','cat','entry','landing') else 2
        sc.cycles.glossy_bounces=2 if s.key in ('pool','cat','entry','landing') else 1
        if not fast:cull(s,objects)
        relight(sc,s,inputs)
        cam=animate_camera(sc,s)
        begin=time.monotonic()
        if stills:
            for part in stills:
                sc.frame_set(s.start+round(part*(s.count-1)))
                target=out/(s.key+'_%03d.jpg'%round(part*100))
                sc.render.filepath=str(target)
                if 'FINISHED' not in bpy.ops.render.render(write_still=True):raise RuntimeError(str(target))
        else:
            target=out/(key+'.mp4')
            if target.exists():raise FileExistsError(str(target))
            if limit:sc.frame_end=min(sc.frame_end,s.start+limit-1)
            sc.render.filepath=str(out/(key+'_'))
            sc.frame_set(s.start)
            print('START',key,sc.frame_start,sc.frame_end,sc.cycles.samples,width,flush=True)
            if 'FINISHED' not in bpy.ops.render.render(animation=True):raise RuntimeError(key)
            matches=list(out.glob(key+'_*.mp4'))
            if len(matches)!=1:raise RuntimeError('Expected a single video for '+key)
            matches[0].rename(target)
        print('FINISHED',key,round(time.monotonic()-begin,2),flush=True)


def main():
    a=argparse.ArgumentParser()
    a.add_argument('--out',type=Path,default=Path('build/tour'))
    a.add_argument('--shots',nargs='+',default=list(SHOTS),choices=list(SHOTS))
    a.add_argument('--width',type=int,default=1920)
    a.add_argument('--stills',type=float,nargs='+',help='positions from 0 to 1')
    a.add_argument('--samples',type=int)
    a.add_argument('--fast',action='store_true',help='skip culling for a quick multi-camera review')
    a.add_argument('--limit',type=int,default=0,help='short encoding test only')
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if args.width<32 or args.width%32: a.error('Width must be positive and divisible by 32.')
    if args.samples is not None and args.samples<1: a.error('Need at least one sample.')
    if args.limit<0: a.error('Frame limit cannot be negative.')
    if args.stills and any(k<0 or k>1 for k in args.stills):a.error('Use values from 0 to 1.')
    capture(bpy.context.scene,args.out.resolve(),args.shots,args.width,args.stills,args.samples,args.fast,args.limit)


if __name__=='__main__':main()
