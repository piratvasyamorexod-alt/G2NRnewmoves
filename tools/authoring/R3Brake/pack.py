import os,sys,struct,json,hashlib
from pathlib import Path
assert os.environ.get('G2NR_RIG'), 'Set G2NR_RIG to user-supplied rig bundle'
sys.path.insert(0,str(Path(__file__).resolve().parent))
import base as b, numpy as np
from scipy.spatial.transform import Rotation as R
a=Path(os.environ['R3_BRAKE_BASE']);out=Path(os.environ['R3_BRAKE_OUT'])/'compiled';out.mkdir(exist_ok=True)
names=[f'T_{mode}{foot}_2_{mode}' for mode in ('RUN','MAGRUN') for foot in 'LR']
def chunks(buf):
 i=0
 while i<len(buf):
  tag,n=struct.unpack_from('<HI',buf,i);x=buf[i+6:i+6+n];assert len(x)==n;yield tag,x;i+=6+n
 assert i==len(buf)
def write(path,pieces):path.write_bytes(b''.join(struct.pack('<HI',tag,len(x))+x for tag,x in pieces))
GRID=np.mgrid[-2:3,-2:3,-2:3].reshape(3,-1).T
reports={}
for name in names:
 path=a/f'G2NR_SPRINT_R3-{name}.MAN'; old=path.read_bytes();m=np.load(Path(os.environ['R3_BRAKE_OUT'])/(name+'.npz'))['new'];parts=list(chunks(old));d=dict(parts);h=bytearray(d[0xa020]);off=h.index(b'\n',2)+1
 oldraw=np.frombuffer(d[0xa090],dtype='<u2',offset=140).reshape(-1,34,6)
 q=R.from_matrix(m[:,:,:3,:3].transpose(0,1,3,2).reshape(-1,3,3)).as_quat();q*=np.where(q[:,3:]<0,-1.,1.);q=q.reshape(len(m),34,4)
 base=np.rint(32767+q[:,:,:3]*65535/2.1).astype(int)
 for i,j in np.argwhere(q[:,:,3]<.12):
  target=q[i,j];c=base[i,j]+GRID
  if target[3]<.035:
   axis=np.argmax(abs(target[:3]));small=[k for k in range(3) if k!=axis];c=np.tile(base[i,j],(31*31,1));c[:,small]+=np.mgrid[-15:16,-15:16].reshape(2,-1).T
   r=(1-target[3]**2)*(65535/2.1)**2-np.sum((c[:,small]-32767)**2,axis=1)
   c[:,axis]=32767+np.sign(target[axis])*np.sqrt(np.maximum(0,r)).round().astype(int)
  xyz=(c-32767)*2.1/65535;ww=np.sqrt(np.maximum(0,1-np.sum(xyz**2,axis=1)));qq=np.c_[xyz,ww];qq/=np.linalg.norm(qq,axis=1)[:,None]
  base[i,j]=c[np.argmax(np.abs(qq@target))]
 # retain incoming and terminal pose rotations exactly, including rune arm
 base[0]=oldraw[0,:,:3];base[-1]=oldraw[-1,:,:3]
 pos=m[:,:,:3,3];mn=np.float32(pos.min()-.002);step=np.float32((pos.max()-mn+.002)/65535)
 p=np.rint((pos-mn)/step).astype(int);assert 0<=p.min()<=p.max()<=65535
 raw=np.concatenate([base,p],axis=2).astype('<u2');struct.pack_into('<III4f',h,off,1,len(m),34,50.,50.,float(mn),float(step));payload=d[0xa090][:140]+raw.tobytes()
 def save():write(out/path.name,[(tag,bytes(h) if tag==0xa020 else payload if tag==0xa090 else x) for tag,x in parts])
 save();dec=b.decode((out/path.name).read_bytes());g=b.fk(dec);pts=b.skin(dec)-g[:,0,None,:3,3];bbox=np.r_[pts.min((0,1)),pts.max((0,1))];struct.pack_into('<6f',h,off+28,*bbox);save()
 dense=b.interp(dec);skin=b.skin(dense);speed=np.diff(dec[:,0,2,3])*50*.01
 reports[name]={'frames':len(dec),'fps':50,'travel_cm':float(dec[-1,0,2,3]-dec[0,0,2,3]),'floor_min_cm':float(skin[:,:,1].min()),'initial_m_s':float(speed[0]),'terminal_m_s':float(speed[-1]),'monotone_distance':bool(np.all(speed>=-.005)),'seam_first_nonroot_rotations':bool(np.array_equal(raw[0,1:,:3],oldraw[0,1:,:3])),'seam_last_nonroot_rotations':bool(np.array_equal(raw[-1,1:,:3],oldraw[-1,1:,:3]))}
 assert 91<reports[name]['travel_cm']<94 and reports[name]['floor_min_cm']>-.4 and 6.85<speed[0]<7.05 and abs(speed[-1])<.01 and reports[name]['monotone_distance']
# Only stop records and event frames differ. No new names/IDs; same F flag and ordinary/magic idle successors.
path=a/'G2NR_SPRINT_R3.MSB';pieces=[];cur=None;events=[]
for tag,x in chunks(path.read_bytes()):
 if tag==0xf520:
  cur=x.split(b'\n')[0].decode()
  if cur in names:
   end=x.index(b'.ASC\n')+5;end=x.index(b'\n',end)+1;y=bytearray(x);struct.pack_into('<I',y,end+4,25);x=bytes(y)
 if cur in names and tag==0xf5a2:
  event=struct.unpack_from('<I',x)[0];assert event in (1,27,35);x=struct.pack('<I',{1:1,27:12,35:20}[event])+x[4:]
 pieces.append((tag,x))
write(out/path.name,pieces)
(out/'report.json').write_text(json.dumps(reports,indent=2));print(json.dumps(reports,indent=2))
