"""Pack approved C6 draft onto both high-pull MANs, preserving all other tracks.
Run from repo root: python tools/authoring/C6/pack.py path/to/draft.npy path/to/leather.MDM
"""
import sys,struct,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
sys.path.insert(0,str(Path('tools/authoring/V6/source').resolve()))
import rig
draft=np.load(sys.argv[1],allow_pickle=False)
A=Path('assets/animations')
names,p,b,*_=rig.load_mdh(A/'G2NR_SPRINT_CLIMB.MDH')
exec(Path('tools/authoring/V6/source/mesh.py').read_text().split("faces,mats,weights=armor")[0])
faces,mats,weights=armor(sys.argv[2])
vid=[];ni=[];ws=[];pos=[]
for i,w in enumerate(weights):
 for n,wt,pt in w:vid.append(i);ni.append(n);ws.append(wt);pos.append(pt)
vid=np.array(vid);ni=np.array(ni);ws=np.array(ws);pos=np.array(pos)
dominant=np.array([max(w,key=lambda x:x[1])[0] for w in weights])
def skin(gl):
 verts=np.zeros((len(weights),3));out=np.einsum('wij,wj->wi',gl[ni,:3,:3],pos)+gl[ni,:3,3];np.add.at(verts,vid,out*ws[:,None]);return verts
def parse(buf):
 off=0;z={}
 while off<len(buf):
  tag,n=struct.unpack_from('<HI',buf,off);z[tag]=(off+6,n);off+=6+n
 h,n=z[0xa020];idx=buf.index(b'\n',h+2,h+n)+1
 _,nf,nn,fps,fs,mins,step=struct.unpack_from('<III4f',buf,idx)
 off,n=z[0xa090];start=off+4+4*nn
 assert nn==34 and nf==62 and fps==fs==50
 assert np.array_equal(np.frombuffer(buf,dtype='<u4',offset=off+4,count=nn),np.arange(nn))
 c=np.frombuffer(buf,dtype='<u2',offset=start,count=nf*nn*6).reshape(nf,nn,6)
 return c,idx+28,mins,step
def decode(buf):
 c,_,mins,step=parse(buf);xyz=(c[:,:,:3].astype(float)-32767)*2.1/65535.
 q=np.concatenate([xyz,np.sqrt(np.clip(1-np.sum(xyz*xyz,axis=-1),0,1))[...,None]],axis=-1)
 m=np.repeat(np.eye(4)[None,None],len(c),axis=0).repeat(34,axis=1)
 m[:,:,:3,:3]=R.from_quat(q.reshape(-1,4)).as_matrix().reshape(len(c),34,3,3).transpose(0,1,3,2)
 m[:,:,:3,3]=c[:,:,3:]*step+mins
 return m
def quantize(mat):
 q=R.from_matrix(mat.T).as_quat(canonical=True); scale=65535/2.1
 raw=np.rint(q[:3]*scale)
 if abs(q[3])>.19:return np.clip(raw+32767,0,65535).astype('<u2')
 i,j,k=np.argsort(abs(q[:3]));d=np.arange(-15,16)
 x,y=np.meshgrid(raw[i]+d,raw[j]+d)
 z=np.rint(np.sign(q[k])*np.sqrt(np.maximum(0,(1-q[3]**2)*scale**2-x*x-y*y)))
 vals=np.stack([x,y,z],axis=-1).reshape(-1,3)[:,np.argsort([i,j,k])]
 pos=np.vstack([raw,vals])/scale;r2=(pos**2).sum(1)
 score=((pos-q[:3])**2).sum(1)+(np.sqrt(np.maximum(0,1-r2))-q[3])**2
 score[r2>1]=10
 return np.clip(np.rint(pos[score.argmin()]*scale)+32767,0,65535).astype('<u2')
def interp(m):
 t=np.arange((len(m)-1)*16+1)/16;k=np.arange(len(m))
 z=np.repeat(np.eye(4)[None,None],len(t),axis=0).repeat(34,axis=1)
 for j in range(34):
  z[:,j,:3,:3]=Slerp(k,R.from_matrix(m[:,j,:3,:3]))(t).as_matrix()
  for a in range(3):z[:,j,a,3]=np.interp(t,k,m[:,j,a,3])
 return z
audit={}
for name in ['G2NR_SPRINT_CLIMB-T_HANG_2_STAND.MAN','G2NR_SPRINT_R3_CLIMB-T_HANG_2_STAND.MAN']:
 f=A/name;orig=f.read_bytes();m=decode(orig);buf=bytearray(orig)
 c,boxoff,*_=parse(buf);old=c.copy()
 rot=np.max(abs(m[:,:,:3,:3]-draft[:,:,:3,:3]),axis=(2,3))>1.e-8
 assert np.array_equal(draft[:,:,:3,3],m[:,:,:3,3])
 assert set(np.where(rot)[1])<={30,31,32} and not rot[0].any() and not rot[27:].any()
 for i,j in zip(*np.where(rot)):c[i,j,:3]=quantize(draft[i,j,:3,:3])
 assert np.array_equal(c[:,:,3:],old[:,:,3:]) and np.array_equal(c[:,:30],old[:,:30]) and np.array_equal(c[:,33:],old[:,33:])
 d=decode(buf);s=interp(d);g=rig.global_mats(s,p);v=np.stack([skin(k) for k in g])
 right=np.isin(dominant,[30,31,32,33]);boots=np.isin(dominant,[32,33]);seg=v[:27*16+1]
 maxz=float(seg[:,:,2][(seg[:,:,1]<272.9)&right].max())
 ankle=g[9*16:16*16+1,32,:3,3];pel=g[9*16:16*16+1,1,:3,3]
 err=float(np.linalg.norm(ankle-ankle[0],axis=1).max())
 print(name,'wall clearance cm',62-maxz,'ankle drift cm',err,'hip rise cm',pel[-1,1]-pel[0,1])
 assert maxz<=62 and err<.3
 box=np.array(struct.unpack_from('<6f',buf,boxoff)).reshape(2,3);v-=s[:,0,None,:3,3]
 box=np.array([np.minimum(box[0],v.min((0,1))-.01),np.maximum(box[1],v.max((0,1))+.01)])
 struct.pack_into('<6f',buf,boxoff,*box.flat)
 assert len(buf)==len(orig)
 f.write_bytes(buf)
 audit[name]={'sha256':hashlib.sha256(buf).hexdigest(),'wall_clearance_cm':62-maxz,'ankle_drift_cm':err,'hip_rise_cm':float(pel[-1,1]-pel[0,1]),'sample_rate_hz':800}
Path('tools/authoring/C6/audit.json').write_text(json.dumps(audit,indent=2)+'\n')
