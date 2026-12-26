"""Comparison of decoded MAN on supplied MDM armor. Synthetic head for orientation only."""
from measure import *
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
triangles=np.vstack([coat_faces,hf+len(coat_weights)])
base=np.vstack([np.array([[168,134,95],[197,171,134]])[coat_mats],hc])
from scipy.spatial.transform import Slerp
def read(rev,n):
    return original(n) if rev==0 else decode(native/files[n-1])
def concatenate(*clips):
    p=clips[0].copy()
    for x in clips[1:]:
        tail=x[1:].copy()
        tail[:,0,2,3]+=p[-1,0,2,3]-x[0,0,2,3]
        p=np.concatenate([p,tail])
    return p
def track(r,edges):
    q=read(r,1)
    if edges:return world(concatenate(read(r,3),q,read(r,2)))
    return world(concatenate(q,q,q))
tracks={(r,e):track(r,e) for r in range(2) for e in range(2)}
def number(v):return ('%.2f'%v).replace('.',',')
def render(g,angle,scale,start,bed,rev,t,edges,width,ht,focus=False):
    m=2
    im=Image.new('RGB',(width*m,ht*m),bg)
    d=ImageDraw.Draw(im)
    s=m*scale
    az=np.radians(angle)
    hor=np.array([np.sin(az),0,np.cos(az)])
    depth=np.array([-np.cos(az),0,np.sin(az)])
    center=g[0,2,3] if focus else 0
    def xy(v):return np.stack(((start+scale*(v@hor))*m,m*(bed-scale*v[...,1])),axis=-1)
    vv=np.vstack([skin_coat(g),hp@g[6,:3,:3].T+g[6,:3,3]])-[0,0,center]
    cy=m*bed;wy=cy-s*WATER
    d.rectangle((0,wy,width*m,cy),fill=(15,46,57))
    for k in range(-4,18):
        x=start*m+s*(k*50-center)*hor[2]
        if abs(hor[2])>.01:d.line((x,wy,x,cy),fill=(22,59,68),width=2)
    d.rectangle((0,cy,width*m,ht*m),fill=(16,30,39))
    d.line((0,cy,width*m,cy),fill=(91,124,134),width=3)
    v=vv[triangles]
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(1e-8,np.linalg.norm(n,axis=1)[:,None])
    z=(vv@depth)[triangles].mean(1)
    n*=np.where(n@depth<0,-1.,1.)[:,None]
    light=depth*.55+hor*.4+[0,.72,0]
    intensity=.54+.57*np.maximum(0,n@light)+.14*(1-n@depth)**2
    col=np.clip(base*intensity[:,None]+(z-g[0,2,3]*depth[2]*(not focus))[:,None]*.44+[9,11,12],0,255).astype('uint8').tolist()
    polygons=xy(vv)[triangles].reshape(-1,6).tolist()
    for k in np.argsort(z):d.polygon(polygons[k],fill=tuple(col[k]))
    d=ImageDraw.Draw(im,'RGBA')
    d.rectangle((0,wy,width*m,cy),fill=(27,115,137,72))
    d.line((0,wy,width*m,wy),fill=(101,213,218,165),width=3)
    for k in range(1,9):
        yy=wy+k*11*s
        for xx in np.arange((k*153-s*center*hor[2])%287-287,m*width,287):
            d.line((xx,yy,xx+67,yy),fill=(125,211,219,28),width=2)
    for j in (1,11,18):
        pos=g[j,:3,3]-[0,0,center]
        x=xy(pos)[0]
        wet=1 if j==1 else np.clip(1.-abs(pos[1]-102)/21,0,1)
        if wet>.02:
            for k in range(2):
                age=(t/23+.5*k+j*.19)%1;radius=(10+age*32)*s
                d.arc((x-radius,wy-8-7*age,x+radius,wy+8+7*age),5,175,fill=(163,244,238,int(160*(1-age)*wet)),width=3)
    accent=sand if not rev else teal
    for j in (28,32):
        foot=vv[ci[cn==j]]
        lo=foot[:,1].min()
        if lo<.5:
            x=xy(foot[foot[:,1]<lo+.8].mean(0))[0]
            d.line((x-6*s,cy,x+6*s,cy),fill=accent,width=6)
    if not focus:
        x=xy(g[0,:3,3])[0]
        d.polygon([(x-9,cy+18),(x+9,cy+18),(x,cy+3)],fill=accent)
        for k in range(0,13):
            x=m*(start+scale*k*50*hor[2])
            d.line((x,cy+5,x,cy+(18 if k%2 else 26)),fill=(97,138,150),width=2)
    return im.resize((width,ht),Image.Resampling.LANCZOS)
def draw(i,mode,slow=1):
    im=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(im)
    edges=int(mode==2);focus=mode==3
    label=['Брод по пояс   /   Профиль','Брод по пояс   /   Три четверти','Вход, два шага и выход','Гребок и перенос веса'][mode]
    txt(d,28,40,label,30,ink,True,'lm')
    txt(d,1570,40,('×1' if slow==1 else '×0,5')+'     /     '+number(i/50)+' с',24,teal,True,'rm')
    txt(d,998,40,('Камера следует за корнем' if focus else 'Камера неподвижна'),19,soft)
    for rev in range(2):
        accent=sand if not rev else teal
        track=tracks[rev,edges]
        y=82+rev*412
        g=track[min(i,len(track)-1)]
        if focus:
            for x,angle in enumerate([0,44,-90,90]):
                im.paste(render(g,angle,2.1,200,384,rev,i,edges,400,404,True),(x*400,y))
                if x:d.line((x*400,y,x*400,y+404),fill=(48,71,82),width=2)
        else:
            angle=38 if mode==1 else 0
            scale=2.06;start=270 if not edges else 420;bed=367
            im.paste(render(g,angle,scale,start,bed,rev,i,edges,1600,408),(0,y))
            for k in range(0,7):
                x=start+scale*k*100*np.cos(np.radians(angle))
                if x<1570:txt(d,x,y+393,str(k)+' м',17,soft)
            txt(d,30,y+103,'Путь корня',17,soft,False,'lm')
            txt(d,30,y+139,number((g[0,2,3]-track[0,0,2,3])/100)+' м',28,ink,True,'lm')
        txt(d,27,y+37,'V24' if rev else 'V23',28,accent,True,'lm')
        if not focus:
            phase=('Вход' if i<24 else 'Брод' if i<24+(40 if rev else 52) else 'Выход' if i<len(track)-1 else 'Стойка')
            txt(d,32,y+70,phase if edges else ('2,35 м/с' if rev else '1,54 м/с'),21,accent,True,'lm')
        d.line((24,y-6,1576,y-6),fill=(59,79,91),width=2)
    txt(d,26,932,'Вода 1,02 м     /     50 кадров/с',19,soft,False,'lm')
    txt(d,1574,932,'Слева направо — профиль, три четверти, сзади, спереди' if focus else 'Треугольник отмечает корень     /     Деления через 50 см',18,soft,False,'rm')
    return im
if __name__=='__main__':
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1600x960','-r','50','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','4','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'Wade-V23-V24.mp4')],stdin=subprocess.PIPE)
    for mode,count,slow in [(0,105,1),(1,105,1),(2,98,1),(3,105,1),(3,105,2),(2,98,2),(0,105,1)]:
        for i in range(count):
            frame=draw(i,mode,slow).tobytes()
            for k in range(slow):proc.stdin.write(frame)
    proc.stdin.close()
    assert proc.wait()==0
