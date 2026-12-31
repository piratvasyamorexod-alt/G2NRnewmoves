from pathlib import Path
import numpy as np,sys,struct
BASE=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(BASE/'tools/authoring/V6/source'));import rig
P=rig.load_mdh(BASE/'assets/animations/G2NR_SPRINT.MDH')[1]
m=np.load(Path(__file__).with_name('poses.npy'));g=rig.global_mats(m,P)
# Load original user-supplied leather model weights in rig-local coordinates.
def armor(f):
 d=Path(f).read_bytes();p=0;geometry=None
 while p+6<=len(d):
  typ,n=struct.unpack_from('<HI',d,p);pos=p+6
  if typ==0xb100:
   ver,size=struct.unpack_from('<HI',d,pos);st=pos+6;meta=st+size;ns=d[meta];voff,vc,*_=struct.unpack_from('<4I',d,meta+1);faces=[];mats=[]
   for i in range(ns):
    triOff,triN,wOff,wN,*_=struct.unpack_from('<20I',d,meta+17+80*i)
    wedges=np.array([struct.unpack_from('<H',d,st+wOff+24*j+20)[0] for j in range(wN)])
    tris=np.frombuffer(d[st+triOff:st+triOff+6*triN],dtype='<u2').reshape(-1,3);faces.extend(wedges[tris].tolist());mats.extend([i]*triN)
   geometry=(vc,np.array(faces),np.array(mats))
  elif typ==0xb1ff and geometry:
   vc,faces,mats=geometry;k=pos+4;weights=[]
   for i in range(vc):
    c=struct.unpack_from('<I',d,k)[0];k+=4;v=[]
    for j in range(c):
     w,x,y,z,node=struct.unpack_from('<4fB',d,k);k+=17;v.append((node,w,np.array([x,y,z])))
    weights.append(v)
   return faces,mats,weights
  p=pos+n
 raise ValueError(f)
faces,mats,weights=armor(Path(sys.argv[1]));vid=[];ni=[];ws=[];pos=[]
for i,w in enumerate(weights):
 for node,wt,pt in w:vid.append(i);ni.append(node);ws.append(wt);pos.append(pt)
vid=np.array(vid);ni=np.array(ni);ws=np.array(ws);pos=np.array(pos)
dominant=np.array([max(w,key=lambda x:x[1])[0] for w in weights])
def skin(gl):
 verts=np.zeros((len(weights),3));out=np.einsum('wij,wj->wi',gl[ni,:3,:3],pos)+gl[ni,:3,3];np.add.at(verts,vid,out*ws[:,None]);return verts
if __name__=='__main__':
 for i,gg in enumerate(g):
  v=skin(gg);on=(v[:,2]>=0)&(v[:,2]<=32)
  bad=on&(v[:,1]<80)
  if bad.any():print(i,'obstacle',v[bad,1].min(),np.unique(dominant[bad]))
  if i in range(14,22):
   print(i,'right hand min',v[np.isin(dominant,[18,19]),1].min(),'foot min',v[np.isin(dominant,[28,29,32,33]),1].min())
