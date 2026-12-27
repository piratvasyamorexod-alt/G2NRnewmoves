from pathlib import Path
import sys,struct,json
sys.path.insert(0,str(Path('r1g-work').resolve()))
import polish as p
from scipy.spatial.transform import Rotation as R,Slerp,RotationSpline
from scipy.interpolate import CubicHermiteSpline
import numpy as np
root=Path('r1-final-release')
def solve(m,h,k,j,goal,rot):
 g=p.fk(m);hip,knee,ank=g[[h,k,j],:3,3].copy();d=goal-hip;l=np.linalg.norm(d);u=p.unit(d)
 upper=np.linalg.norm(knee-hip);lower=np.linalg.norm(ank-knee)
 assert abs(upper-lower)+.005<l<upper+lower-.005,(j,l,upper,lower)
 pole=p.unit(knee-hip-u*np.dot(knee-hip,u));a=(upper**2-lower**2+l**2)/(2*l)
 nk=hip+u*a+pole*np.sqrt(max(0,upper**2-a*a))
 p.set_world(m,h,p.align(knee-hip,nk-hip)@g[h,:3,:3]);g2=p.fk(m)
 p.set_world(m,k,p.align(g2[j,:3,3]-g2[k,:3,3],goal-g2[k,:3,3])@g2[k,:3,:3]);p.set_world(m,j,rot)
def pack(src,dst,m):
 b,c,orig,bounds=p.read(src);dec,rep=p.pack(src,dst,m)
 sv=p.sample(dec,np.arange((len(dec)-1)*16+1)/16);vv=p.skin(sv)-sv[:,0,None,:3,3]
 box=np.array([np.minimum(bounds[0],vv.min((0,1))-.01),np.maximum(bounds[1],vv.max((0,1))+.01)])
 buf=bytearray(dst.read_bytes());ch=p.chunks(buf);off,n=ch[0xa020];idx=buf.index(b'\n',off+2,off+n)+1
 struct.pack_into('<6f',buf,idx+28,*box.ravel());dst.write_bytes(buf)
 return dec
def peak(m):
 z=R.from_matrix((m[1:,26:,:3,:3]@m[:-1,26:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(-1,8,3)*180/np.pi
 return float(np.linalg.norm(z,axis=-1).max()),float(np.linalg.norm(np.diff(z,axis=0),axis=-1).max())
out=root/'polished_norm';out.mkdir(exist_ok=True)
for f in root.joinpath('target').glob('*_2_*.MAN'):
 if '_2_RUN.MAN' not in f.name and '_2_MAGRUN.MAN' not in f.name:continue
 m=p.read(f)[2];g=p.fk(m);old=m.copy()
 j=28 if 'RUNL_' in f.name else 32
 v=p.skin(m);heel=9 if j==28 else 45
 for i,dy,deg in [(1,.42,8),(2,.20,4),(3,.10,1)]:
  q=g[i,j,:3,:3];r=R.from_euler('x',deg,degrees=True).as_matrix()@q
  local=q.T@(v[i,heel]-g[i,j,:3,3])
  goal=g[i,j,:3,3]+[0,dy,0]+(q-r)@local
  solve(m[i],j-2,j-1,j,goal,r)
 b=pack(f,out/f.name,m);print(f.name,peak(old),peak(b),p.skin(p.sample(b,np.arange((len(b)-1)*16+1)/16))[:,:,1].min()*10)
for name in ['G2NR_SPRINT_MCLIMB-T_RUN_2_RUNL.MAN','G2NR_SPRINT_LCLIMB-T_RUN_2_RUNL.MAN']:
 f=root/'exits_norm26'/name;m=p.read(f)[2];old=m.copy();g=p.fk(m)
 # right foot is stationary just before the push-off; retain the final two R1 keys.
 end=len(m)-2;start=end-4
 q=g[:,32,:3,3];rot=g[:,32,:3,:3]
 t=np.arange(start+1,end);h=CubicHermiteSpline([start,end],q[[start,end]],np.array([q[start]-q[start-1],q[end+1]-q[end]]))
 rr=RotationSpline([start-1,start,end,end+1],R.from_matrix(rot[[start-1,start,end,end+1]]))
 for i,x,r in zip(t,h(t),rr(t).as_matrix()):solve(m[i],30,31,32,x,r)
 b=pack(f,out/f.name,m);print(name,peak(old),peak(b),p.skin(p.sample(b,np.arange((len(b)-1)*16+1)/16))[:,:,1].min()*10)
