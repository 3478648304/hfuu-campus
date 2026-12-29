# SPDX-License-Identifier: MIT
"""Cut a 30 fps campus tour in Blender's Video Sequencer.

Only the original renders are needed. Music is an optional local input.
A missing movie is never silently replaced by a still in a final cut.
"""
import argparse
import os
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from tour import S

FPS=30
WIDTH,HEIGHT=1920,1080
PLACES=('south','bridge','phase23','tower','track','activity','library','aerial')


def strip_fade(strip,marks):
    for frame,value in marks:
        strip.blend_alpha=value
        strip.keyframe_insert('blend_alpha',frame=frame)


def artwork(timeline,cards,timing,end):
    def art(key,channel,begin,stop,marks,rise=0):
        file=cards/(key+'.png')
        if not file.is_file():
            raise FileNotFoundError(file)
        layer=timeline.strips.new_image(key,str(file),channel,begin,fit_method='FIT')
        layer.right_handle=stop+1
        layer.blend_type='ALPHA_OVER'
        strip_fade(layer,marks)
        if rise:
            trans=layer.transform
            for frame,pos in ((begin,-rise),(begin+17,-.8),(begin+25,0)):
                trans.offset_y=pos
                trans.keyframe_insert('offset_y',frame=frame)
        return layer
    # Black and wash are full-frame alpha plates. All other cards use straight RGBA.
    art('black',7,1,17,[(1,1.),(17,0.)])
    art('ink',3,1,120,[(1,.99),(85,.91),(120,0.)])
    art('main',4,7,112,[(7,0.),(27,1.),(88,1.),(112,0.)],15.)
    art('subtitle',5,15,108,[(15,0.),(34,1.),(87,1.),(108,0.)],9.)
    for k in PLACES:
        a,b=timing[k]
        a+=2
        b-=2
        art('wash',3,a,b,[(a,0.),(a+8,1.),(b-11,1.),(b,0.)])
        art(k,4,a,b,[(a,0.),(a+10,1.),(b-12,1.),(b,0.)],8.)
    a=timing['last'][0]
    art('ink',3,a,end,[(a,.16),(a+16,.98),(end,1.)])
    art('credit',4,a,end,[(a,0.),(a+11,1.),(end-16,1.),(end,0.)],9.)
    art('black',7,end-21,end,[(end-21,0.),(end,1.)])


def timeline(args):
    if not bpy.app.background:
        raise RuntimeError('Run this command in a separate background instance.')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    if os.environ.get('BLENDER_TEMP'):
        bpy.context.preferences.filepaths.temporary_directory=os.environ['BLENDER_TEMP']
    bpy.context.preferences.system.memory_cache_limit=512
    sc.name='风从锦绣来 · 合肥大学三维校园'
    r=sc.render
    r.fps,r.fps_base=FPS,1.
    r.resolution_x,r.resolution_y=WIDTH,HEIGHT
    r.resolution_percentage=100
    r.use_sequencer=True
    r.use_compositing=False
    r.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'
    sed=sc.sequence_editor_create()
    timing={}
    start=1
    for i,s in enumerate(S):
        key=s.key
        file=(args.clips/(key+'.mp4')).resolve()
        for directory in args.overrides:
            if (directory/file.name).is_file():
                file=(directory/file.name).resolve()
        if file.is_file():
            st=sed.strips.new_movie(key,str(file),i%2+1,start,fit_method='FIT')
            if abs(st.fps-FPS)>.001:
                raise ValueError(f'{key} has {st.fps} fps, expected {FPS}.')
            dims=(st.elements[0].orig_width,st.elements[0].orig_height)
            if dims!=(WIDTH,HEIGHT):
                raise ValueError(f'{key} has size {dims}.')
        elif args.frames and args.boards:
            candidates=[(p/(key+'_050.jpg')).resolve() for p in args.boards]
            file=next((p for p in candidates if p.is_file()), candidates[-1])
            if not file.is_file():
                raise FileNotFoundError(file)
            st=sed.strips.new_image(key,str(file),i%2+1,start,fit_method='FIT')
            st.right_handle=start+s.count
        else:
            raise FileNotFoundError(file)
        if st.left_handle!=start or st.right_handle!=start+s.count:
            raise ValueError(f'{key} has {st.left_handle}…{st.right_handle-1}, expected {start}…{start+s.count-1}.')
        if hasattr(st,'use_proxy'):
            st.use_proxy=False
        print(key,start,st.right_handle-1,file.name,flush=True)
        timing[key]=(start,start+s.count-1)
        start+=s.count
    sc.frame_start,sc.frame_end=1,start-1
    if args.titles:
        artwork(sed,args.titles.resolve(),timing,sc.frame_end)
    if args.audio:
        if not args.audio.is_file():
            raise FileNotFoundError(args.audio)
        s=sed.strips.new_sound('配乐',str(args.audio.resolve()),8,1)
        if s.right_handle<start:
            raise ValueError(f'Need at least {sc.frame_end/FPS:g} seconds of sound.')
        if s.right_handle>start:s.right_handle=start
        for frame,g in ((1,0.),(6,args.gain),(sc.frame_end-28,args.gain),(sc.frame_end,0.)):
            s.volume=g
            s.keyframe_insert('volume',frame=frame)
    sc.frame_set(1)
    return sc


def encode(sc,target,sound):
    r=sc.render
    r.image_settings.media_type='VIDEO'
    r.image_settings.file_format='FFMPEG'
    f=r.ffmpeg
    f.format='MPEG4'
    f.codec='H264'
    f.ffmpeg_preset='GOOD'
    f.gopsize=30
    f.use_max_b_frames=True
    f.max_b_frames=2
    if hasattr(f,'custom_constant_rate_factor'):
        f.constant_rate_factor='CUSTOM'
        f.custom_constant_rate_factor=17
    else:
        f.constant_rate_factor='PERC_LOSSLESS'
    f.audio_codec='AAC' if sound else 'NONE'
    if sound:
        f.audio_channels='STEREO'
        f.audio_mixrate=48000
        f.audio_bitrate=256
    print('Encoding',f.constant_rate_factor,f.audio_codec,flush=True)
    r.filepath=str(target)
    if 'FINISHED' not in bpy.ops.render.render(animation=True):
        raise RuntimeError('Blender did not finish video output.')
    if not target.is_file():
        raise RuntimeError(f'Missing video: {target}')


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--clips',type=Path,default=Path('build/tour'))
    a.add_argument('--overrides',type=Path,nargs='+',default=[],help='Take directories. Later takes have priority.')
    a.add_argument('--audio',type=Path)
    a.add_argument('--gain',type=float,default=1.)
    a.add_argument('--titles',type=Path,help='Optional RGBA card directory')
    a.add_argument('--out',type=Path,required=True)
    a.add_argument('--frames',type=int,nargs='+',help='Review as JPEGs in the output directory')
    a.add_argument('--boards',type=Path,nargs='+',help='Still stand-ins allowed for JPEG review only')
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:])
    path=args.out.resolve()
    if args.boards and not args.frames:
        a.error('Movie assembly requires a complete set of video clips.')
    if args.frames:
        path.mkdir(exist_ok=True,parents=True)
    else:
        if path.suffix.lower()!='.mp4':a.error('Video destination must end with .mp4')
        if path.exists():raise FileExistsError(path)
        path.parent.mkdir(exist_ok=True,parents=True)
    sc=timeline(args)
    if args.frames:
        r=sc.render
        r.image_settings.file_format='JPEG'
        r.image_settings.quality=96
        for frame in args.frames:
            if not 1<=frame<=sc.frame_end:a.error('Frame out of range.')
            sc.frame_set(frame)
            r.filepath=str(path/f'{frame:04d}.jpg')
            if 'FINISHED' not in bpy.ops.render.render(write_still=True):
                raise RuntimeError(frame)
    else:
        encode(sc,path,bool(args.audio))


if __name__=='__main__':
    main()
