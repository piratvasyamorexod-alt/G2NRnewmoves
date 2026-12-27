"""Combine separately verified R1 and R3 assets, preserving native IDs and potion VFX."""
import argparse, pathlib,struct,hashlib,json,shutil
def chunks(s):
 i=0
 while i<len(s):
  t,l=struct.unpack_from('<HI',s,i);b=s[i+6:i+6+l];i+=6+l;assert i<=len(s);yield t,b
def chunk(t,b):return struct.pack('<HI',t,len(b))+b
def r3msb(data,main):
 out=[];cur=''
 for t,b in chunks(data):
  if t==0xf520:cur=b.split(b'\n')[0].decode()
  if t in (0xf100,0xf520):b=b.replace(b'G2NR_SPRINT',b'G2NR_SPRINT_R3')
  if main and cur in ('S_RUNL','S_MAGRUNL') and t==0xf5a0:b=struct.pack('<I',4)
  out.append((t,b))
  if main and cur in ('S_RUNL','S_MAGRUNL') and t==0xf5a2:
   f=struct.unpack_from('<I',b)[0];assert f in (1,29)
   foot=b'BIP01 L FOOT' if f==1 else b'BIP01 R FOOT'
   out.append((0xf5a4,struct.pack('<II',f,0)+b'MFX_SPEED_FOOTSTEPS\n'+foot+b'\n'+struct.pack('<f',1.0)))
 return b''.join(chunk(t,b) for t,b in out)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('r1',type=pathlib.Path);p.add_argument('r3',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
 assert a.out.resolve() not in (a.r1.resolve(),a.r3.resolve());a.out.mkdir(parents=True,exist_ok=True)
 m=json.loads((a.r1/'manifest.json').read_text());m['version']='0.4.23'
 for k in ('source_vdf_sha256','release_zip_sha256'):m.pop(k,None)
 for e in m['entries']:
  f=a.r1/e['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==e['sha256'];shutil.copy2(f,a.out/f.name)
 for f in sorted(a.r3.glob('G2NR_SPRINT*')):
  if 'WADE' in f.name:continue
  name=f.name.replace('G2NR_SPRINT','G2NR_SPRINT_R3',1)
  data=f.read_bytes()
  if f.suffix=='.MSB':data=r3msb(data,f.name=='G2NR_SPRINT.MSB')
  if f.suffix=='.MAN':data=b''.join(chunk(t,b.replace(b'G2NR_SPRINT',b'G2NR_SPRINT_R3') if t==0xa010 else b) for t,b in chunks(data))
  (a.out/name).write_bytes(data)
  m['entries'].append(dict(path='_WORK/DATA/ANIMS/_COMPILED/'+name,file=name,size=len(data),sha256=hashlib.sha256(data).hexdigest(),attributes=32))
 assert len(m['entries'])==69
 (a.out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
