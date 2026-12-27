import struct,hashlib
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'assets/animations'
def parts(data):
 i=0
 while i<len(data):
  t,length=struct.unpack_from('<HI',data,i);e=i+6+length;assert e<=len(data)
  yield t,data[i+6:e];i=e
 assert i==len(data)
for old,new,nextani in [('G2NR_SPRINT_FALL','G2NR_SPRINT_FAITH','S_RUNL'),('G2NR_SPRINT_MFALL','G2NR_SPRINT_MFAITH','S_MAGRUNL')]:
 n='-T_FALLDN_2_RUNL.MAN';a=dict(parts((p/(old+n)).read_bytes()));b=dict(parts((p/(new+n)).read_bytes()));
 assert a.keys()==b.keys();assert b[0xa020].endswith((nextani+'\n').encode());o=b[0xa020].index(b'\n')+1
 assert struct.unpack_from('<III4f',a[0xa020],o)==struct.unpack_from('<III4f',b[0xa020],o)
 q,r=a[0xa090],b[0xa090];assert len(q)==len(r)==140+49*408 and q[:140]==r[:140]
 assert q[:140+2*408]==r[:140+2*408] and q[140+22*408:]==r[140+22*408:]
 assert all(q[i:i+12]==r[i:i+12] for i in range(140,len(r),408)) and q!=r
 assert (p/(old+'.MDH')).read_bytes()==(p/(new+'.MDH')).read_bytes()
 aa=list(parts((p/(old+'.MSB')).read_bytes()));bb=list(parts((p/(new+'.MSB')).read_bytes()));assert [(x,y.replace(old.encode(),new.encode())) for x,y in aa]==bb
 assert new.encode()+b'.ASC' in b[0xa010]
print('Native Faith2: both modes, old existing ID and exact base root, 49 keys, contact events and transition')
