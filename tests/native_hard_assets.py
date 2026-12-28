import struct,hashlib,math
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'assets/animations'
def parts(data):
 i=0
 while i<len(data):
  t,l=struct.unpack_from('<HI',data,i);e=i+6+l;assert e<=len(data);yield t,data[i+6:e];i=e
 assert i==len(data)
def man(file):
 c=dict(parts(file.read_bytes()));h=c[0xa020];o=h.index(b'\n')+1;layer,frames,n,fps,_,minimum,step=struct.unpack_from('<III4f',h,o);assert n==34 and layer==1 and fps==50.;r=c[0xa090];assert struct.unpack_from('<I',r)[0]==0xc63488c2 and struct.unpack_from('<34I',r,4)==tuple(range(34));assert len(r)==140+frames*408;return h,frames,r[140:],minimum,step
rh,rf,r,rm,rs=man(p/'G2NR_SPRINT-S_RUNL.MAN')
for pref,name,succ,n,events in [('G2NR_SPRINT_HARD_RUN','T_FALLDN_2_RUNL','S_RUNL',57,[3,32,45]),('G2NR_SPRINT_HARD_STAND','T_FALLDN_2_STAND','',68,[3])]:
 h,frames,a,minimum,step=man(p/(pref+'-'+name+'.MAN'));assert frames==n and h[h.index(b'\n')+1+28+24:]==(succ+'\n').encode();
 root=[struct.unpack_from('<6H',a,i*408) for i in range(frames)];assert len({x[:5] for x in root})==1
 assert abs((root[-1][5]-root[0][5])*step-(231.2263 if 'RUN' in pref else 0))<.02
 if 'RUN' in pref:
  for i in range(5):
   x=a[(frames-5+i)*408:(frames-4+i)*408];y=r[(rf-5+i)*408:(rf-4+i)*408]
   for j in range(1,34):assert x[j*12:j*12+6]==y[j*12:j*12+6]
  assert abs((root[-1][5]-root[-2][5])*step*50-520)<1
 msb=list(parts((p/(pref+'.MSB')).read_bytes()));definition=next(x for t,x in msb if t==0xf520);assert definition.startswith(name.encode()+b'\n') and definition[len(name)+1+4:].split(b'\n',1)[0].decode()==succ
 o=definition.index(b'F\n')+2;assert struct.unpack_from('<IIf',definition,o)==(0,n-1,50.)
 assert [struct.unpack_from('<I',x)[0] for t,x in msb if t==0xf5a2]==events
 assert (p/(pref+'.MDH')).read_bytes()==(p/'G2NR_SPRINT_FALL.MDH').read_bytes()
print('Hard native: exact names, native hierarchy, stable actor root, contact events and five exact R1 terminal rotation keys')
