import sys
import base as b
sys.modules['polish']=b
import preview_water as p
from swim_bridge_v4 import *
import numpy as np
from PIL import Image,ImageDraw
import subprocess
def native(frames):
 m=cycle_sample(sw,frames);m[:,0,1,3]+=65
 n=len(sw);z=sw[:,0,2,3]-sw[0,0,2,3]
 travel=z[-1]+.5*((z[-1]-z[-2])+(z[1]-z[0]))
 m[:,0,2,3]=np.interp(frames%n,np.arange(n+1),np.r_[z,travel])+np.floor(frames/n)*travel
 return m
def concat(parts,labs):
 out=[];labels=[];z=0
 for i,(a,label) in enumerate(zip(parts,labs)):
  a=a.copy();a[:,0,2,3]+=z-a[0,0,2,3];z=a[-1,0,2,3];a=a[:-1] if i<len(parts)-1 else a
  out.append(a);labels.extend([label]*len(a))
 return np.concatenate(out),np.array(labels)
prev=exit_v3();new=exit_v4()
flows=[concat([native(4+(np.arange(21)-20)*.7),v,c],['Плавание','Выход','Мелководье']) for v,c in [(prev,continuation()),(new,continuation())]]
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','50','-i','-','-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart','WATER_EXIT_V4_compare.mp4']
pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for angle,rate in [(90,1),(135,1),(90,.5)]:
 data=[]
 for m,l in flows:
  if rate==.5:m=b.interp(m)[::8];l=np.repeat(l,2)[:len(m)]
  data.append((m,b.skin(m),l))
 for i in range(max(len(item[0]) for item in data)):
  im=Image.new('RGB',(1280,720),(11,19,27));d=ImageDraw.Draw(im)
  d.text((24,16),'Выход из воды · три точки опоры',fill=(221,235,243),font=p.font(28,True))
  d.text((1255,20),f'{"Сбоку" if angle==90 else "3/4"} · ×{rate:g}',fill=(147,181,197),font=p.font(21),anchor='ra')
  for j,(m,v,label) in enumerate(data):
   idx=min(i,len(m)-1);x=5+j*640
   im.paste(p.panel(m[idx],v[idx],angle,m[idx,0,2,3],False,False),(x,64))
   d.text((x+15,75),['V3 · без рук','V4 · ладони и стопа'][j],fill=(245,188,119) if j==0 else (92,223,185),font=p.font(23,True))
   phase=label[idx]
   d.text((x+15,110),phase,fill=(147,181,197),font=p.font(18,True))
   d.rectangle((x,64,x+629,670),outline=(53,76,88),width=1)
   d.text((x+16,678),['1,04 с','1,30 с · три точки в 0,70 с'][j],fill=(147,181,197),font=p.font(18))
  d.text((1255,700),'Офлайн-прототип · дно условное · вода не отображена',fill=(116,147,166),font=p.font(16),anchor='ra')
  pr.stdin.write(np.asarray(im,dtype=np.uint8).tobytes())
pr.stdin.close();assert pr.wait()==0
