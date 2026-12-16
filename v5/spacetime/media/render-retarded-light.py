#!/usr/bin/env python3
"""Landau V5 L5-01 original procedural film. Python 3 + Pillow + NumPy + FFmpeg.
No stock textures, models, music or external asset paths. Noto CJK is a system font.
Run from repo root:
  python v5/spacetime/media/render-retarded-light.py --out v5/spacetime/media
"""
from __future__ import annotations
import argparse, math, shutil, subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W,H,FPS,DURATION=1280,720,24,15
INTRO=2*FPS
FRAMES_PER_MODEL_SECOND=4*FPS
A_FRAME=INTRO+FRAMES_PER_MODEL_SECOND
B_FRAME=INTRO+2*FRAMES_PER_MODEL_SECOND
BEACONS=np.array([[0.,0.,0.],[1.,0.,0.],[2.,0.,0.]])
ICE=(146,223,243)
FOG=(112,153,187)
TEAL=(108,255,216)
GOLD=(255,198,131)
WHITE=(233,245,255)
NAVY=(8,18,28)
FONT_REG='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FONT_BOLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'

@lru_cache(None)
def font(size, bold=False):
    f=Path(FONT_BOLD if bold else FONT_REG)
    if f.is_file():
        return ImageFont.truetype(str(f),size,index=2)
    proc=subprocess.run(['fc-match','-f','%{file}','sans:lang=zh-cn'],capture_output=True,text=True,check=True)
    return ImageFont.truetype(proc.stdout.strip(),size)

def model(frame):
    # 1 world length unit = 1 light-second; the wave propagates at 1 world unit / s.
    # Event semantics use integers, avoiding floating-point arrival boundary wobble.
    return max(0,(frame-INTRO)/FRAMES_PER_MODEL_SECOND), frame>=INTRO, frame>=A_FRAME, frame>=B_FRAME

def smooth(a,b,x):
    q=max(0,min(1,(x-a)/(b-a)))
    return q*q*(3-2*q)

def sky():
    """Seeded procedural dark sky, soft dust band, and a deliberately non-model horizon."""
    rng=np.random.default_rng(1749)
    y,x=np.mgrid[0:360,0:640]
    dust=np.maximum(0,1-np.abs(y-(228-.18*x))/145.0)
    radial=np.exp(-(((x-515)/205)**2+((y-135)/160)**2))
    halo=np.exp(-(((x-123)/170)**2+((y-240)/165)**2))
    horizon=np.sqrt(((x-358)/1.05)**2+(y-538)**2)
    edge=np.exp(-((horizon-284)/8)**2)
    cut=1-.79*(horizon<281)
    grain=rng.normal(0,0.64,x.shape)
    rgb=np.stack([(3+3*dust+6*radial+2*halo+6*edge)*cut+grain,
                  (8+6*dust+9*radial+5*halo+13*edge)*cut+grain,
                  (18+13*dust+10*radial+13*halo+19*edge)*cut+0.9*grain],axis=-1)
    im=Image.fromarray(np.uint8(np.clip(rgb,0,255))).resize((W,H),Image.Resampling.BICUBIC)
    d=ImageDraw.Draw(im)
    for _ in range(156):
        sx,sy=rng.uniform(0,W),rng.uniform(0,575)
        if (((sx/2-358)/1.05)**2+(sy/2-538)**2)<283**2 or (540<sx<760 and sy<210):
            continue
        a=int(rng.uniform(19,91))
        col=(a,min(255,a+14),min(255,a+35))
        d.point((int(sx),int(sy)), fill=col)
        if a>87:
            d.ellipse((sx-1.1,sy-1.1,sx+1.1,sy+1.1),fill=col)
    return im
SKY=sky()
DEG=math.pi/180
TH=np.linspace(0,2*math.pi,93)
COS=np.cos(TH)
SIN=np.sin(TH)

def camera(video):
    # Convenience parameters only. This view transforms no physical state or event.
    move=smooth(0.0,9.,video)
    settle=smooth(10.,14.8,video)
    a=(-112+27*move-7*settle)*DEG
    b=(17+4*move-2*settle)*DEG
    target=np.array([.97+0.13*move,0.,0.0])
    offset=(5.51+0.7*move+0.15*settle)*np.array([math.cos(b)*math.cos(a),math.cos(b)*math.sin(a),math.sin(b)])
    pos=target+offset
    forward=-offset/np.linalg.norm(offset)
    right=np.cross(forward,np.array([0.,0.,1.]))
    right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    def project(points):
        delta=np.asarray(points)-pos
        dist=delta@forward
        # All visible assets stay in front of the camera over this sequence.
        sx=640+1135*(delta@right)/np.maximum(.01,dist)
        sy=344-1135*(delta@up)/np.maximum(.01,dist)
        return [(float(x),float(y)) for x,y in zip(sx,sy)]
    return project

def ring3(center, r, plane):
    a=np.zeros((len(TH),3))
    a[:,plane[0]]=COS*r
    a[:,plane[1]]=SIN*r
    return a+center

def mix(a,b,t):
    return tuple(int(x+(y-x)*t) for x,y in zip(a,b))

def label(draw,xy,msg,sz,fill=WHITE,b=False,anchor='mm'):
    draw.text(xy,msg,font=font(sz,b),fill=fill,anchor=anchor,stroke_width=0)

def diamond(d,x,y,r,stroke,fill=NAVY):
    d.polygon([(x-r,y),(x,y-r*.65),(x+r,y),(x,y+r*.65)],fill=fill,outline=stroke,width=2)

def frame(i):
    sec=i/FPS
    t,firing,a,b=model(i)
    im=SKY.copy()
    beam=Image.new('RGBA',(W,H))
    glow=Image.new('RGBA',(W//2,H//2))
    p=camera(sec)
    d=ImageDraw.Draw(im)
    bd=ImageDraw.Draw(beam)
    gd=ImageDraw.Draw(glow)
    sx,sy=p(BEACONS)[0]
    # Oblique, bounded local grid with physically equidistant divisions.
    for lane in np.arange(-1.55,1.551,.32):
        d.line(p([[-.62,lane,-.28],[2.72,lane,-.28]]),fill=(26,47,67),width=1)
    for col in np.arange(-.60,2.641,.20):
        d.line(p([[col,-1.51,-.28],[col,1.51,-.28]]),fill=(24,43,62),width=1)
    base=p([[0,0,-.12],[2,0,-.12]])
    d.line(base, fill=(85,152,179), width=2)
    dashed=p([[2,0,-.12],[2.72,0,-.12]])
    d.line(dashed, fill=(40,70,92), width=1)

    if firing and t>0:
        radius=t
        # These are three great-circle sections of the same spherical wave surface.
        alpha=1-.35*smooth(1.9,2.8,t)
        for plane,shade in [((0,1),(100,220,255)),((0,2),(131,189,255)),((1,2),(112,156,255))]:
            curve=p(ring3(BEACONS[0],radius,plane))
            bd.line(curve,fill=(*shade,int(105*alpha)),width=2)
            gd.line([(x/2,y/2) for x,y in curve],fill=(*shade,int(145*alpha)),width=4)
        wx,wy=p([[t,0,0]])[0]
        bd.ellipse((wx-4,wy-4,wx+4,wy+4),fill=(193,246,255,240))
        gd.ellipse((wx/2-9,wy/2-9,wx/2+9,wy/2+9),fill=(95,225,255,180))

    for j,(x,y) in enumerate(p(BEACONS)):
        center=BEACONS[j]
        lit=[True,a,b][j]
        tint=[GOLD,TEAL,TEAL][j] if lit else FOG
        # Detector scaffold depth is a visual symbol, not an object-size measurement.
        outline=p(ring3(center,0.105,(1,2)))
        outer=p(ring3(center+np.array([.022,0,0]),.147,(1,2)))
        d.line(outline,fill=mix((25,52,71),tint,.68),width=2)
        d.line(outer,fill=mix((21,41,59),tint,.37),width=1)
        d.line(p([center+[0,0,-.18],center+[0,0,.19]]),fill=mix(FOG,tint,.3),width=1)
        rad=7 if j==0 else 5
        d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=NAVY if not lit else tint,outline=tint,width=2)
        if lit:
            from_event=(i-[INTRO,A_FRAME,B_FRAME][j])/FPS
            if 0<=from_event<0.80:
                flare=9+from_event*36
                bd.ellipse((x-flare,y-flare,x+flare,y+flare),outline=(*tint,int(190*(1-from_event/.80))),width=2)
            r0=13 if j==0 else 10
            gd.ellipse((x/2-r0,y/2-r0,x/2+r0,y/2+r0),fill=(*tint,146))
    glow=glow.filter(ImageFilter.GaussianBlur(6)).resize((W,H),Image.Resampling.BILINEAR)
    im=Image.alpha_composite(im.convert('RGBA'),glow)
    im=Image.alpha_composite(im,beam).convert('RGB')
    d=ImageDraw.Draw(im)

    # All teaching text is inside the central safe area; optional HTML/WEBVTT
    # supplies the same operation and event information at narrower layouts.
    title='光需要多久才能抵达？'
    tag='LANDAU  V   /   L5–01  ·  场的传播延迟'
    label(d,(640,44),tag,17,ICE)
    label(d,(640,91),title,40,WHITE,True)
    timer=f'模型时间   t = {t:0.2f} s'
    d.rounded_rectangle((451,123,829,174),radius=8,fill=(9,24,36),outline=(70,124,151),width=1)
    label(d,(640,147),timer,27,ICE,True)
    label(d,(640,204),'静止的同一惯性系   /   真空   /   距离刻度：光秒',20,FOG)
    points=p(BEACONS)
    for j,(x,y) in enumerate(points):
        tx=(438,640,842)[j]
        ty=481
        states=['待发射' if not firing else '发射 0.00 s','到达 1.00 s' if a else '等待信号','到达 2.00 s' if b else '等待信号']
        ts=['源   ·   0','A   ·   1 光秒','B   ·   2 光秒']
        st=[firing,a,b][j]
        line_col=(94,148,164) if st else (55,83,107)
        d.line([(x,y+20),(x,412),(tx,441)],fill=line_col,width=1)
        width=184
        d.rounded_rectangle((tx-width//2,441,tx+width//2,520),radius=8, fill=(9,23,36),
                outline=(90,145,158) if st else (48,83,108),width=2 if st else 1)
        label(d,(tx,461),ts[j],22,GOLD if j==0 else ICE,True)
        label(d,(tx,495),states[j],21,TEAL if st and j else WHITE if st else FOG,st)
    msg='先看距离，再预测谁会先收到。'
    if firing:msg='波前向外传播；相机移动不会改变距离或到达时刻。'
    if a:msg='A 先响：它离源只有 1 光秒。'
    if b:msg='距离翻倍，单程延迟也翻倍：Δt = d/c。'
    label(d,(640,571),msg,25,WHITE,True)
    label(d,(640,610),'距离按物理单位标注；设备图标大小为示意。时间为慢放的模型时间。',18,FOG)
    d.line((280,646,1000,646),fill=(55,89,118),width=1)
    d.line((280,646,280+int(720*min(sec/DURATION,1)),646),fill=(98,187,205),width=2)
    for tick,txt in [(2,'发射'),(6,'A 收到'),(10,'B 收到')]:
        x=280+720*tick/DURATION
        done=sec>=tick
        diamond(d,x,646,5,TEAL if done else FOG,TEAL if done else NAVY)
        label(d,(x,675),txt,18,TEAL if done else FOG)
    return im

VTT="""WEBVTT

00:00:00.000 --> 00:00:02.000
真空中，源和两台探测器在同一惯性系静止；A、B 距源分别为 1、2 光秒。

00:00:02.000 --> 00:00:06.000
模型时间 t = 0：波前从源发出。时钟是模型读数，镜头变化不改变物理距离。

00:00:06.000 --> 00:00:10.000
模型时间 t = 1 秒：A 收到，B 尚未收到。

00:00:10.000 --> 00:00:13.000
模型时间 t = 2 秒：B 收到。真空中单程传播时间等于距离除以光速。

00:00:13.000 --> 00:00:15.000
距离翻倍，传播延迟翻倍。设备大小是示意；读物理距离时看光秒标签。
"""

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path(__file__).parent)
    parser.add_argument('--stills-only',action='store_true')
    parser.add_argument('--verify-stills',type=Path,
        help='Optional work folder for first/second-arrival and adjacent frame inspection')
    args=parser.parse_args()
    if not shutil.which('ffmpeg') and not args.stills_only:
        raise SystemExit('ffmpeg is required for WebM')
    args.out.mkdir(parents=True,exist_ok=True)
    assert model(A_FRAME-1)[2:] == (False,False)
    assert model(A_FRAME) == (1.0,True,True,False)
    assert model(B_FRAME-1)[2:] == (True,False)
    assert model(B_FRAME) == (2.0,True,True,True)
    frame(A_FRAME+14).save(args.out/'retarded-light-poster.png',optimize=True)
    (args.out/'retarded-light.vtt').write_text(VTT,encoding='utf-8')
    if args.verify_stills:
        args.verify_stills.mkdir(parents=True,exist_ok=True)
        for i in [0, INTRO, A_FRAME-1, A_FRAME, B_FRAME-1, B_FRAME]:
            frame(i).save(args.verify_stills/f'wave-{i:03d}.png',optimize=True)
    if args.stills_only:
        return
    dest=args.out/'retarded-light.webm'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
         '-r',str(FPS),'-i','pipe:0','-an','-c:v','libvpx-vp9','-deadline','good','-cpu-used','5',
         '-row-mt','1','-threads','4','-pix_fmt','yuv420p','-b:v','425k','-crf','32',
         '-g','72','-metadata','title=LANDAU V L5-01 retarded light','-f','webm',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for i in range(DURATION*FPS):
            ff.stdin.write(frame(i).tobytes())
        ff.stdin.close()
        if ff.wait():
            raise SystemExit('ffmpeg failed')
    print(f'{dest} {dest.stat().st_size} bytes; {W}x{H}, {FPS} fps, {DURATION}s; arrival frames A={A_FRAME}, B={B_FRAME}')
if __name__=='__main__':
    main()
