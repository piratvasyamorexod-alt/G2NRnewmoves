from rig import *
reference=Path(__file__).resolve().parents[1]/"reference"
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
faces,mats,weights=armor(reference/'ARMOR_LEATHER_L.MDM')
vid=[];ni=[];ws=[];pos=[]
for i,w in enumerate(weights):
 for n,wt,pt in w:vid.append(i);ni.append(n);ws.append(wt);pos.append(pt)
vid=np.array(vid);ni=np.array(ni);ws=np.array(ws);pos=np.array(pos)
def skin(g):
 verts=np.zeros((len(weights),3));out=np.einsum('wij,wj->wi',g[ni,:3,:3],pos)+g[ni,:3,3];np.add.at(verts,vid,out*ws[:,None]);return verts

foot_groups=[np.array([i for i,w in enumerate(weights) if max(w,key=lambda x:x[1])[0] in nodes]) for nodes in (set(range(26,30)),set(range(30,34)))]
