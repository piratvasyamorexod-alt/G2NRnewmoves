"""Pack the approved clip as a candidate MAN, not an installed overlay.
Usage: python tools/authoring/VaultV1/pack.py /path/to/ARMOR_LEATHER_L.MDM
"""
from audit import *
from scipy.spatial.transform import Rotation as R,Slerp
import json,hashlib
D=BASE/'assets/animations'
ref=rig.load_man(D/'G2NR_SPRINT-S_RUNL.MAN')
d=ref['data']
# Root starts at z=0. Preserve absolute root-Y convention used by R1.
m=m.copy(); m[:,0,2,3]+=165
pmin=float(m[:,:,:3,3].min())-.01
pmax=float(m[:,:,:3,3].max())+.01
step=(pmax-pmin)/65535
q=R.from_matrix(m[:,:,:3,:3].swapaxes(-1,-2).reshape(-1,3,3)).as_quat(canonical=True)
xyz=q[:,:3]*65535/2.1
rot=np.rint(xyz+32767).astype('<u2')
grid=np.mgrid[-8:9,-8:9,-8:9].reshape(3,-1).T
for i in np.where(q[:,3]<.19)[0]:
    coords=rot[i].astype(int)+grid
    q3=(coords-32767)*(2.1/65535);r2=np.sum(q3*q3,axis=1)
    score=np.sum((q3-q[i,:3])**2,axis=1)+(np.sqrt(np.maximum(0,1-r2))-q[i,3])**2
    score[r2>1]=10
    rot[i]=coords[score.argmin()]
pos=np.rint((m[:,:,:3,3]-pmin)/step).astype('<u2')
v=np.concatenate([rot.reshape(len(m),34,3),pos],axis=-1)
# Preserve exact entry/exit rotations from R1.
src=np.frombuffer(d[0xa090],dtype='<u2',offset=140).reshape(33,34,6)
v[0,:,:3]=src[4,:,:3];v[-1,:,:3]=src[0,:,:3]
def chunk(t,b):return struct.pack('<HI',t,len(b))+b
def make(box):
 h=d[0xa020][:2]+b'T_G2NR_VAULT_R1\n'+struct.pack('<III4f',1,len(m),34,50,50,pmin,step)+struct.pack('<6f',*box)+b'S_RUNL\n'
 payload=d[0xa090][:140]+v.tobytes()
 return b''.join(chunk(t,{0xa020:h,0xa090:payload}.get(t,b)) for t,b in d.items())
f=Path(__file__).with_name('T_G2NR_VAULT_R1.MAN');f.write_bytes(make([0]*6))
decoded=rig.load_man(f)['local'];decoded[:,:,:3,:3]=decoded[:,:,:3,:3].swapaxes(-1,-2)
time=np.arange((len(m)-1)*16+1)/16;k=np.arange(len(m))
z=np.tile(np.eye(4),(len(time),34,1,1))
for j in range(34):
 z[:,j,:3,:3]=Slerp(k,R.from_matrix(decoded[:,j,:3,:3]))(time).as_matrix()
 for a in range(3):z[:,j,a,3]=np.interp(time,k,decoded[:,j,a,3])
g=rig.global_mats(z,P);verts=np.stack([skin(k) for k in g])
relative=verts-g[:,0,None,:3,3];box=np.r_[relative.min((0,1))-.1,relative.max((0,1))+.1]
f.write_bytes(make(box))
# Clip actual mesh triangles against front/back Z planes; not just vertices.
# For a linear triangle, minimum Y inside the slab occurs at a vertex or edge-plane intersection.
min_y=1.e6
for vtx in verts:
 slab=(vtx[:,2]>=165)&(vtx[:,2]<=197)
 if slab.any():min_y=min(min_y,float(vtx[slab,1].min()))
 tri=vtx[faces]
 for a,b in [(0,1),(1,2),(2,0)]:
  p,q=tri[:,a],tri[:,b];dz=q[:,2]-p[:,2]
  for plane in [165,197]:
   hit=(p[:,2]-plane)*(q[:,2]-plane)<0
   if hit.any():
    t=(plane-p[hit,2])/dz[hit]
    min_y=min(min_y,float((p[hit,1]+(q[hit,1]-p[hit,1])*t).min()))
ankle=g[16*16:20*16+1,18,:3,3]
report={'frames':len(m),'fps':50,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'travel_cm':float(decoded[-1,0,2,3]-decoded[0,0,2,3]),'triangle_clearance_cm':min_y-80,'sample_rate_hz':800,'palm_drift_cm':float(np.linalg.norm(ankle-ankle[0],axis=1).max()),'minimum_floor_cm':float(verts[:,:,1].min())}
print(report)
Path(__file__).with_name('audit.json').write_text(json.dumps(report,indent=2)+'\n')
