# SPDX-License-Identifier: MIT
"""Typeset transparent cards at 1080p for the film. No photographic inputs."""
from pathlib import Path
import argparse, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W,H=1920,1080
paper=(255,253,243,255)
gold=(255,222,148,255)
fonts=Path(os.environ.get("WINDIR","/usr/share"))/"Fonts"
def font(sz,weight=500,serif=False):
    f=ImageFont.truetype(str(fonts/('NotoSerifSC-VF.ttf' if serif else 'NotoSansSC-VF.ttf')),sz)
    f.set_variation_by_axes([weight])
    return f

def card():
    return Image.new('RGBA',(W,H),(0,0,0,0))

def write(im,xy,line,ft,tracking=0,center=False,color=paper):
    x,y=xy
    d=ImageDraw.Draw(im)
    if center:
        x-=(sum(ft.getlength(ch) for ch in line)+(len(line)-1)*tracking)/2
    for ch in line:
        d.text((round(x),y),ch,font=ft,fill=color,anchor='ls')
        x+=ft.getlength(ch)+tracking

def save(im,key,shade=True):
    if shade:
        a=im.getchannel('A')
        base=card()
        for dx,dy,r,gain in [(1,6,13,.7),(0,2,2,.55)]:
            layer=Image.new('RGBA',(W,H),(5,20,25,255))
            layer.putalpha(a.filter(ImageFilter.GaussianBlur(r)).point(lambda x:int(x*gain)))
            base.alpha_composite(layer,(dx,dy))
        im=Image.alpha_composite(base,im)
    im.save(out/(key+'.png'),compress_level=6)

def flight(im,x,y,r,angle):
    # Tapered, swept wings and forked tail in a single hand-drawn mark.
    path=[(0,-.11),(-.21,-.37),(-.55,-.55),(-.88,-.62),(-1,-.64),(-.79,-.52),
          (-.56,-.39),(-.4,-.25),(-.3,-.08),(-.09,.095),(-.20,.38),(-.04,.29),
          (.04,.199),(.23,.36),(.115,.072),(.29,-.078),(.42,-.20),(.57,-.27),
          (.83,-.31),(1,-.314),(.84,-.377),(.62,-.399),(.39,-.354),(.205,-.273),(.086,-.176),
          (.047,-.223),(.01,-.211)]
    c,s=math.cos(angle),math.sin(angle)
    q=5
    local=Image.new("RGBA",(4*r*q,4*r*q))
    ImageDraw.Draw(local).polygon([((2+c*u-s*v)*r*q,(2+c*v+s*u)*r*q) for u,v in path],fill=gold)
    im.alpha_composite(local.resize((4*r,4*r),Image.Resampling.LANCZOS),(x-2*r,y-2*r))


def draw_cards(directory,font_dir):
    global fonts,out
    out=directory
    out.mkdir(parents=True,exist_ok=True)
    fonts=font_dir
    for f in ('NotoSerifSC-VF.ttf','NotoSansSC-VF.ttf'):
        if not (fonts/f).is_file():
            raise FileNotFoundError(f'Pass --fonts with a folder containing {f}.')
    Y,X=np.mgrid[0:H,0:W].astype('float32')
    def tint(key,a,rgb=(7,25,34)):
        im=Image.new('RGBA',(W,H),rgb+(255,))
        im.putalpha(Image.fromarray(np.clip(a*255+.5,0,255).astype('uint8')))
        save(im,key,False)

    tint('ink',.06+.52*np.exp(-((X-960.)/940)**2-((Y-544.)/415)**2))
    tint('wash',.62*np.exp(-(X/579)**2-((Y-959.)/198)**2))
    tint('black',np.ones_like(X),rgb=(5,13,18))
    im=card()
    write(im,(W//2,573),'风从锦绣来',font(119,635,True),22,True)
    save(im,'main')
    im=card()
    flight(im,950,407,43,.015)
    flight(im,1001,376,19,.235)
    d=ImageDraw.Draw(im)
    d.line([(759,405),(869,405)],fill=gold,width=2)
    d.line([(1051,405),(1161,405)],fill=gold,width=2)
    write(im,(W//2,664),'合肥大学  ·  校园三维漫游',font(35,510),7,True)
    save(im,'subtitle')
    im=card()
    flight(im,957,419,47,-.1)
    flight(im,1016,382,22,.127)
    write(im,(W//2,541),'合肥大学',font(79,610,True),16,True)
    write(im,(W//2,620),'HFUU Campus Contributors',font(35,475),2,True)
    write(im,(W//2,676),'非官方三维重建',font(25,460),8,True,gold)
    save(im,'credit')
    places={
        'south':('一期南门','锦绣大道 158 号'),
        'bridge':('善思楼连廊','一期'),
        'phase23':('二、三期校区','锦绣大道 99 号'),
        'tower':('教学楼','35 栋'),
        'track':('体育馆与田径场','29 栋'),
        'activity':('大学生活动中心','59 栋'),
        'library':('图书馆','31 栋'),
        'aerial':('游泳馆','52 栋'),
    }
    for key,(big,small) in places.items():
        im=card()
        d=ImageDraw.Draw(im)
        d.line([(112,893),(159,893)],fill=gold,width=3)
        write(im,(177,903),small,font(28,530),3,False,gold)
        write(im,(109,975),big,font(51,615,True),4)
        save(im,key)
    print(out)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path('build/titles'))
    parser.add_argument('--fonts',type=Path,default=fonts,help='Directory of local Noto SC variable fonts')
    args=parser.parse_args()
    draw_cards(args.out,args.fonts)
