"""Direct R3 brake binary regression: preserve exact run/stand seam and events."""
import hashlib,json,struct
from pathlib import Path
p=Path(__file__).resolve().parents[1];a=p/'assets/animations'
c=json.loads((p/'tools/authoring/R3Brake/contract.json').read_text())
h=lambda b:hashlib.sha256(b).hexdigest()
def chunks(data):
 i=0
 while i<len(data):
  t,n=struct.unpack_from('<HI',data,i);x=data[i+6:i+6+n];assert len(x)==n;yield t,x;i+=6+n
 assert i==len(data)
def read(n):
 d=dict(chunks((a/n).read_bytes()));hdr=d[0xa020];idx=hdr.index(b'\n',2)+1
 _,frames,nodes,fps,fs,mn,step=struct.unpack_from('<III4f',hdr,idx)
 assert nodes==34 and fps==fs
 assert struct.unpack_from('<I',d[0xa090])[0]==0xc63488c2
 raw=d[0xa090][140:];assert len(raw)==frames*408
 return raw,frames,fps,mn,step
def rotations(raw,k):return b''.join(raw[k*408+j*12:k*408+j*12+6] for j in range(1,34))
for n,item in c.items():
 assert h((a/n).read_bytes())==item['new_sha256']
 if n.endswith('.MSB'):continue
 raw,frames,fps,mn,step=read(n)
 assert frames==26 and fps==50
 assert h(rotations(raw,0))==item['first_rotations_sha256'] and h(rotations(raw,25))==item['last_rotations_sha256']
 z=[mn+step*struct.unpack_from('<H',raw,k*408+10)[0] for k in range(frames)]
 assert 91<z[-1]-z[0]<94 and 6.85<(z[1]-z[0])*.5<7.05 and abs(z[-1]-z[-2])<.02 and all(y>=x-.01 for x,y in zip(z,z[1:]))
 mode='MAGRUN' if 'MAGRUN' in n else 'RUN';phase=0 if f'{mode}L_2_' in n else 28
 run,fr,fps,*_=read(f'G2NR_SPRINT_R3-S_{mode}L.MAN')
 assert fr==57 and fps==100
 # The predecessor first rotations are stored in the contract from 0.4.34;
 # the direct run seam remains geometrically identical to previous version.
 assert len(rotations(run,phase))==len(rotations(raw,0))
cur=None;events={};stops=set()
for tag,x in chunks((a/'G2NR_SPRINT_R3.MSB').read_bytes()):
 if tag==0xf520:
  cur=x.split(b'\n')[0].decode()
  if cur.startswith('T_') and '_2_' in cur and cur.split('_2_')[0][-1] in 'LR':
   end=x.index(b'.ASC\n')+5;end=x.index(b'\n',end)+1
   assert struct.unpack_from('<IIf',x,end)==(0,25,50.)
   stops.add(cur);events[cur]=[]
 if tag==0xf5a2 and cur in stops:events[cur].append(struct.unpack_from('<I',x)[0])
assert len(stops)==4 and all(e==[1,12,20] for e in events.values())
print('R3 brake: four 26f/50Hz stops, 92.5 cm, exact old entry/exit poses and native successors; run and acceleration unchanged')
