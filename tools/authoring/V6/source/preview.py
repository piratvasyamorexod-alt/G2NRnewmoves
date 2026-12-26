"""Render both modes from re-opened MAN files, with the original sprint tail."""
from landing_v6 import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import subprocess,os

@lru_cache(None)
def font(size,bold):
    for name in (os.getenv('V6_BOLD' if bold else 'V6_FONT'),'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf','arialbd.ttf' if bold else 'arial.ttf'):
        if not name:continue
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    raise RuntimeError('Set V6_FONT and V6_BOLD to Cyrillic TTF files')
bg=(18,25,32); ink=(237,241,240);soft=(161,185,197);teal=(109,222,194);sand=(241,187,115)
width=480
def txt(d,x,y,s,size=20,col=ink,bold=False,anchor='mm'):
    d.text((x,y),s,font=font(size,bold),anchor=anchor,fill=col)
def extend(clip,run):
    tail=run[1:].copy()
    tail[:,0,2,3]+=clip[-1,0,2,3]-run[0,0,2,3]
    return world(np.concatenate([clip,tail]))
def show(d,g,cx,angle,col):
    az=np.radians(angle)
    h=np.array([np.sin(az),0,np.cos(az)])
    depth=np.array([-np.cos(az),0,np.sin(az)])
    up=np.array([0,1,0])
    rootz=g[0,2,3]
    def xy(v):return np.stack((cx+2.10*(v@h),515-2.10*(v@up)),axis=-1)
    vv=skin(g)-[0,0,rootz]
    d.rectangle((cx-237,516,cx+237,546),fill=(28,39,47))
    d.line((cx-237,515,cx+237,515),fill=(94,119,128),width=2)
    for k in range(-10,36):
        xx=cx+2.1*(k*25-rootz)*h[2]
        if abs(xx-cx)<231:d.line((xx,518,xx,527+(k%4==0)*10),fill=(75,104,116),width=2)
    for ix,q in enumerate(foot_groups):
        p=vv[q];x=xy(p[p[:,1]<p[:,1].min()+4].mean(0))[0]
        if p[:,1].min()<.45:
            d.line((x-18,516,x+18,516),fill=col,width=4)
    t=vv[faces];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
    intensity=.43+.65*abs(n@[-.35,.76,.53])
    base=np.array([[131,103,75],[160,135,105]])[mats]
    colors=np.clip(base*intensity[:,None]+(vv@depth)[faces].mean(1)[:,None]*.44+12,0,255).astype('uint8').tolist()
    polygons=xy(vv)[faces].reshape(-1,6).tolist()
    for k in np.argsort((vv@depth)[faces].mean(1)):
        d.polygon(polygons[k],fill=tuple(colors[k]))
    v=g[6,:3,3]-[0,0,rootz]+g[6,:3,:3]@[7.,0.,1.5]
    x,y=xy(v)
    d.ellipse((x-17,y-22,x+17,y+22),fill=(175,133,98))
    d.ellipse((x-18,y-23,x+17,y),fill=(86,62,47))
    d.ellipse((x+10*h[2]-3,y-2,x+10*h[2]+3,y+1),fill=(64,50,37))
def draw(mode,i,slow):
    a,b=tracks[mode]
    im=Image.new('RGB',(1440,672),bg)
    d=ImageDraw.Draw(im)
    txt(d,34,41,'Приземление с переходом в спринт',31,ink,True,'lm')
    txt(d,1402,41,('Магия' if mode else 'Обычный режим')+('    /    ×0,5' if slow else '    /    ×1'),24,teal,True,'rm')
    d.line((30,76,1410,76),fill=(58,79,91),width=2)
    for j,(track,name,angle,col) in enumerate([(a,'V5   /   Профиль',0,sand),(b,'V6   /   Профиль',0,teal),(b,'V6   /   Три четверти',56,teal)]):
        cx=240+width*j
        txt(d,cx,108,name,21,col,True)
        show(d,track[i],cx,angle,col)
        if j<2:
            speed=np.diff(track[:,0,2,3])[max(0,i-1)]*.5
            text=('%.2f м/с'%speed).replace('.',',')
        else:
            text='Переход' if i<48 else 'Исходный спринт'
        txt(d,cx,570,text,22,col,True)
        if j:d.line((j*width,94,j*width,589),fill=(50,69,80),width=2)
    pos=lambda v:42+v/80*1356
    d.line((42,612,1398,612),fill=(58,77,83),width=4)
    d.line((42,612,pos(i),612),fill=teal,width=4)
    for k,s in [(3,'Левая'),(16,'Правая'),(26,'Левая'),(36,'Правая'),(48,'Спринт')]:
        x=pos(k)
        d.ellipse((x-5,607,x+5,617),fill=teal if k<=i else soft)
        txt(d,x,641,s,16,soft)
    txt(d,1402,641,('V6    /    %02d    /    %.2f с'%(i,i/50)).replace('.',','),17,ink,False,'rm')
    return im
tracks=[]
for mode in (False,True):
    f,v,run=unpack(mode)
    tracks.append((extend(v,run),extend(decode(native/f),run)))
if __name__=='__main__':
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1440x672','-r','50','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','4','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'Landing-V5-V6.mp4')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for mode in [0,1]:
        for slow in (False,True):
            for i in range(81):
                data=draw(mode,i,slow).tobytes()
                proc.stdin.write(data)
                if slow:proc.stdin.write(data)
    proc.stdin.close()
    assert proc.wait()==0
