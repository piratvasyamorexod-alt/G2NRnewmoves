"""Comparison of decoded MAN on supplied MDM armor. Synthetic head for orientation only."""
from analyze import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
import subprocess,os

@lru_cache(None)
def font(size,bold):
    for name in (os.getenv('RUN_BOLD' if bold else 'RUN_FONT'),'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf','arialbd.ttf' if bold else 'arial.ttf'):
        if not name:continue
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    raise RuntimeError('Set RUN_FONT and RUN_BOLD to Cyrillic TTF files')
bg=(18,25,32); ink=(237,241,240);soft=(161,185,197);teal=(109,222,194);sand=(241,187,115)
import base64,io
from pathlib import Path
w,h=1600,960
def txt(d,x,y,s,size=20,col=ink,bold=False,anchor='mm'):
    d.text((x,y),s,font=font(size,bold),anchor=anchor,fill=col)
def head():
    pts=[];tris=[];col=[]
    M=12
    for ring,(y,rx,rz,z) in enumerate([(-2.,5.,6.,2.),(2.,7.,8.,1.5),(9.,8.,9.,1.5),(15.,8.3,9.,1.),(19.,5.,6.,.4),(20.,.2,.2,0.)]):
        for n in range(M):
            a=n*2*np.pi/M
            pts.append([y,rx*np.sin(a),z+rz*np.cos(a)])
            if ring:
                i=ring*M+n;j=ring*M+(n+1)%M
                tris.extend([[i-M,i,j-M],[i,j,j-M]])
                col.extend([[111,94,83] if ring>=4 or (ring>=2 and n in range(3,9)) else [200,164,124]]*2)
    return np.array(pts),np.array(tris),np.array(col)
hp,hf,hc=head()
triangles=np.vstack([faces,hf+len(weights)])
base=np.vstack([np.array([[168,134,95],[197,171,134]])[mats],hc])
def show(g,angle,col,zoom=False):
    W,H=(800,400) if zoom else (400,400)
    fac=2
    im=Image.new('RGB',(W*fac,H*fac),bg)
    d=ImageDraw.Draw(im)
    s=fac*(3.25 if zoom else 2.03)
    cx=W*fac/2;cy=fac*372
    az=np.radians(angle)
    hor=np.array([np.sin(az),0,np.cos(az)])
    depth=np.array([-np.cos(az),0,np.sin(az)])
    rootz=g[0,2,3]
    def xy(v):return np.stack((cx+s*(v@hor),cy-s*v[...,1]),axis=-1)
    vv=np.vstack([skin(g),hp@g[6,:3,:3].T+g[6,:3,3]])-[0,0,rootz]
    d.rectangle((0,cy,W*fac,H*fac),fill=(28,39,47))
    d.line((0,cy,W*fac,cy),fill=(94,119,128),width=3)
    if abs(hor[2])>.01:
        for k in range(-12,80):
            xx=cx+s*(k*25-rootz)*hor[2]
            d.line((xx,cy+4,xx,cy+14+(k%4==0)*14),fill=(75,104,116),width=3)
    for q in foot_groups:
        p=vv[q];y=p[:,1].min()
        if y<=.45:
            xx=xy(p[p[:,1]<y+1.3].mean(0))[0]
            d.line((xx-s*7,cy+4,xx+s*7,cy+4),fill=col if y>=-.4 else (255,100,95),width=8)
    t=vv[triangles];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
    z=(vv@depth)[triangles].mean(1)
    n*=np.where(n@depth<0,-1.,1.)[:,None]
    light=depth*.55+hor*.4+[0,.72,0]
    intensity=.51+.55*np.maximum(0,n@light)+.15*(1-n@depth)**2
    colors=np.clip(base*intensity[:,None]+z[:,None]*.56+[4,8,12],0,255).astype('uint8').tolist()
    polygons=xy(vv)[triangles].reshape(-1,6).tolist()
    for k in np.argsort(z):
        d.polygon(polygons[k],fill=tuple(colors[k]))
    return im.resize((W,H),Image.Resampling.LANCZOS)
def track(mode,rev):
    read=lambda i:decode(native/files[i-1]) if rev else original(i)
    return {i:world(read(i)) for i in [1+mode,3+mode,5+2*mode,6+2*mode,9+mode,11+mode]}
tracks=[[track(m,v) for v in [0,1]] for m in [0,1]]
def draw(mode,k,i,zoom=False,delta=0):
    im=Image.new('RGB',(w,h),bg)
    d=ImageDraw.Draw(im)
    label='Спринт' if k<=2 else ('Разгон' if k<=4 else ('Торможение' if k<=8 else ('После прыжка' if k<=10 else 'Приземление V6')))
    txt(d,28,34,label+'   /   '+('Магия' if mode else 'Обычный режим'),30,ink,True,'lm')
    txt(d,w-26,34,'Кадр %02d'%i,24,ink,True,'rm')
    txt(d,w-238,34,'G2NRSprint     0.4.3  →  R1',20,soft,False,'rm')
    views=[('Профиль',0),('Три четверти',48)]
    if not zoom:views += [('Спереди',90),('Сзади',-90)]
    W=w//len(views)
    d.line((25,65,w-25,65),fill=(54,78,88),width=2)
    for j,(name,angle) in enumerate(views):
        txt(d,j*W+W//2,90,name,22,soft,True)
        for r,(ver,col) in enumerate([('0.4.3',sand),('R1',teal)]):
            g=tracks[mode][r][k][i].copy()
            g[:,2,3]+=delta
            y=110+r*402
            im.paste(show(g,angle,col,zoom),(j*W,y))
            txt(d,j*W+18,y+28,ver,21,col,True,'lm')
        if j:d.line((j*W,106,j*W,913),fill=(51,68,77),width=2)
    txt(d,24,938,'Отметка под стопой — контакт с плоскостью Y = 0',18,soft,False,'lm')
    txt(d,w-24,938,'Красный — ниже плоскости более чем на 4 мм',18,(245,148,133),False,'rm')
    return im
def viewer(pics):
    tpl=(root/'source'/'viewer_template.html').read_text(encoding='utf-8')
    (root/'Frames.html').write_text(tpl.replace('/*FRAMES*/',json.dumps(pics)),encoding='utf-8')
def encode():
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1600x960','-r','50','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','4','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'Sprint-R1.mp4')],stdin=subprocess.PIPE)
    pics={}
    def emit(im,rep):
        d=ImageDraw.Draw(im)
        txt(d,840,34,('×1' if rep==1 else '×0,25' if rep==4 else '×0,5'),24,teal,True)
        data=im.tobytes()
        for _ in range(rep):proc.stdin.write(data)
    for m in [0,1]:
        k=m+1
        for a,count in [(k,33),(k+2,17)]:
            pics[a]=[]
            for i in range(count):
                im=draw(m,a,i)
                out=io.BytesIO()
                im.save(out,'WEBP',method=2,quality=86)
                pics[a].append(base64.b64encode(out.getvalue()).decode())
        def frames(idx,first,end,rep=1):
            for i in range(first,end):
                im=Image.open(io.BytesIO(base64.b64decode(pics[idx][i]))).convert('RGB')
                emit(im,rep)
        frames(k+2,0,16)
        for loop in range(4):
            for i in range(32):emit(draw(m,k,i,False,tracks[m][0][k+2][-1,0,2,3]+loop*tracks[m][0][k][-1,0,2,3]),1)
        frames(k,0,33,4)
        for a,count in [(k+2,16),(k,33)]:
            for i in range(count):emit(draw(m,a,i,True),4)
        for b in [5+2*m,6+2*m]:
            phase=0 if b%2 else 16
            frames(k,0,32 if not phase else 16)
            
            z=tracks[m][0][k][phase or 32,0,2,3]
            for i in range(26):emit(draw(m,b,i,False,z),2)
        for a,end in [(9+m,40),(11+m,48)]:
            for i in range(end-14,end):emit(draw(m,a,i),2)
            z=tracks[m][0][a][-1,0,2,3]
            for i in range(24):emit(draw(m,k,i,False,z),2)
    proc.stdin.close()
    assert proc.wait()==0
    viewer(pics)
if __name__=='__main__':encode()
