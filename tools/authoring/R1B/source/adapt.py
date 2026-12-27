"""Rebase only the exit pose into R1B. Preserve native MAN headers, sample count,
root motion, event schedule, untouched bone samples and original phase entry.
User supplied MANs are data, not executable scripts."""
from geometry import *
import hashlib,json,shutil,os
BASE=Path(os.environ['R1B_BASE']).resolve()
OUT=Path(os.environ['R1B_OUT']).resolve()
OUT.mkdir(exist_ok=True)
LEGS=[(26,27,28),(30,31,32)]
IDS=[np.unique(vi[(bi==j)&(w>.99)]) for _,_,j in LEGS]
SHOES=[(v[ix]-bw[j,:3,3])@bw[j,:3,:3] for ix,(_,_,j) in zip(IDS,LEGS)]
def smooth(u):u=np.clip(u,0,1);return u*u*(3-2*u)
def quint(u):u=np.clip(u,0,1);return u**3*(10+u*(-15+6*u))
def unit(v):return v/max(1e-10,np.linalg.norm(v))
def align(u,v):
 u,v=unit(u),unit(v);cr=np.cross(u,v);n=np.linalg.norm(cr); dot=np.clip(u@v,-1,1)
 if n<1e-9:return np.eye(3) if dot>0 else R.from_rotvec(np.pi*unit(np.cross(u,[0,1,0] if abs(u[1])<.9 else [1,0,0]))).as_matrix()
 return R.from_rotvec(cr/n*np.arctan2(n,dot)).as_matrix()
def set_global(m,b,r):
 g=fk(m);m[b,:3,:3]=g[pa[b],:3,:3].T@r
def leg_ik(m,side,goal,rotation):
 h,k,j=LEGS[side];g=fk(m);hip,knee,ank=g[[h,k,j],:3,3]; l1=np.linalg.norm(m[k,:3,3]);l2=np.linalg.norm(m[j,:3,3])
 d=goal-hip;ln=np.linalg.norm(d);u=unit(d);l=np.clip(ln,abs(l1-l2)+.04,l1+l2-.08)
 bend=knee-hip-u*((knee-hip)@u);bend=unit(bend);a1=(l1*l1-l2*l2+l*l)/(2*l);a2=np.sqrt(max(0,l1*l1-a1*a1))
 nk=hip+u*a1+bend*a2; nf=hip+u*l
 set_global(m,h,align(knee-hip,nk-hip)@g[h,:3,:3]);g=fk(m)
 set_global(m,k,align(g[j,:3,3]-g[k,:3,3],nf-g[k,:3,3])@g[k,:3,:3])
 set_global(m,j,rotation)
 return np.linalg.norm(goal-fk(m)[j,:3,3])
def chunks(b):
 i=0
 while i<len(b):
  t,n=struct.unpack_from('<HI',b,i);assert i+6+n<=len(b);yield t,b[i+6:i+6+n];i+=6+n
def chunk(t,b):return struct.pack('<HI',t,len(b))+b
def rawman(path):
 d=dict(chunks(path.read_bytes()));h=d[0xa020];e=h.index(b'\n',2)+1
 _,f,n,fps,fs,mn,s=struct.unpack_from('<III4f',h,e)
 d0=d[0xa090];inds=np.frombuffer(d0[4:4+4*n],'<u4'); assert np.array_equal(inds,np.arange(34))
 x=np.frombuffer(d0[4+4*n:],'<u2').reshape(f,n,6).copy()
 return d,e,mn,s,x
GRID=np.mgrid[-2:3,-2:3,-2:3].reshape(3,-1).T
def pack_rot(m):
 q=R.from_matrix(m.transpose(0,1,3,2).reshape(-1,3,3)).as_quat()
 q*=np.where(q[:,3:]<0,-1.,1.)
 q=q.reshape(m.shape[:2]+(4,));base=np.rint(32767+q[:,:,:3]*65535/2.1).astype(int)
 for i,j in np.argwhere(q[:,:,3]<.12):
  target=q[i,j];c=base[i,j]+GRID
  if target[3]<.035:
   axis=np.argmax(abs(target[:3]));small=[k for k in range(3) if k!=axis]
   c=np.tile(base[i,j],(31*31,1));c[:,small]+=np.mgrid[-15:16,-15:16].reshape(2,-1).T
   r=(1-target[3]**2)*(65535/2.1)**2-np.sum((c[:,small]-32767)**2,axis=1)
   c[:,axis]=32767+np.sign(target[axis])*np.sqrt(np.maximum(0,r)).round().astype(int)
  xyz=(c-32767)*2.1/65535;ww=np.sqrt(np.maximum(0,1-np.sum(xyz**2,axis=1)));qq=np.c_[xyz,ww];qq/=np.linalg.norm(qq,axis=1)[:,None]
  base[i,j]=c[np.argmax(np.abs(qq@target))]
 assert base.min()>=0 and base.max()<=65535
 return base.astype('<u2')
def pack(path,original,m,start,target_run):
 d,e,mn,s,x=rawman(original); _,_,mn2,s2,x2=rawman(target_run); old,_=man(original)
 legs=[26,27,28,30,31,32]
 x[start+1:,legs,:3]=pack_rot(m[start+1:,legs,:3,:3])
 # Preserve exact target rotations: engine's omitted quaternion component recovers same values.
 x[-2,legs,:3]=x2[31,legs,:3]
 x[-1,legs,:3]=x2[0,legs,:3]
 pt=np.rint((m[start+1:,1,:3,3]-mn)/s)
 assert pt.min()>=0 and pt.max()<=65535
 x[start+1:,1,3:]=pt.astype('<u2')
 # exact native root and all other samples, same scalar, no MSB change
 h=bytearray(d[0xa020]); payload=d[0xa090][:140]+x.tobytes()
 parts=list(chunks(original.read_bytes()))
 def write():path.write_bytes(b''.join(chunk(tag,bytes(h) if tag==0xa020 else payload if tag==0xa090 else data) for tag,data in parts))
 write()
 dec,fps=man(path)
 g=fk(dec);pts=skin(g)-g[:,0,None,:3,3]
 box=np.r_[pts.min((0,1)),pts.max((0,1))]
 struct.pack_into('<6f',h,e+28,*box);write()
 assert np.array_equal(dec[:start+1],old[:start+1])
 assert np.array_equal(dec[:,0],old[:,0])
 assert np.array_equal(dec[:,2:26],old[:,2:26])
 assert np.array_equal(dec[:,29],old[:,29]) and np.array_equal(dec[:,33],old[:,33])
 return dec
def sample_report(m):
 s=interp(m);g=fk(s);pts=skin(g);floor=pts[:,:,1].min(1)
 # detect contiguous planted windows; no floor threshold extrapolation into air
 slips=[]
 for side,ix in enumerate(IDS):
  f=pts[:,ix];contact=(f[:,:,1].min(1)<.45)
  starts=np.where(contact & ~np.r_[False,contact[:-1]])[0]
  for i in starts:
   j=i
   while j+1<len(f) and contact[j+1]:j+=1
   if j-i<16:continue
   z=f[i:j+1]
   choose=(z[:-1,:,1]+z[1:,:,1]).argmin(1)
   delta=np.diff(z,axis=0)[np.arange(j-i),choose][:,::2]
   slips.append((side,round(i/16,2),round(j/16,2),float(np.linalg.norm(delta.cumsum(0),axis=-1).max()*10)))
 delta=R.from_matrix((m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).magnitude().reshape(-1,34)*180/np.pi
 return dict(floor_mm=float(floor.min()*10),max_leg_step_deg=float(delta[:,[26,27,28,30,31,32]].max()),contacts=slips)
def adapt(f):
 magic='MAGRUN' in f.name or '_MFALL-' in f.name
 run='G2NR_SPRINT-S_'+('MAGRUNL' if magic else 'RUNL')+'.MAN'
 o,_=man(BASE/run);n,_=man(p/'native'/run);m,fps=man(f)
 g0=fk(m);v0=skin(g0);out=m.copy();last=len(m)-1
 # Use the final half gait only; never change initial landing or the climb pull.
 start=last-16 if last>=18 else 1
 base_phase=np.arange(start,last+1)+32-last
 idxs=np.arange(start,last+1)
 # relative style correction. Phase 32 matches exact new frame zero, no extra steps.
 for k,ph in zip(idxs,base_phase):
  if k==start:continue
  t=(k-start)/(last-start);amount=quint(t)
  for b in [26,27,28,30,31,32]:
   d=R.from_matrix(n[ph,b,:3,:3]@o[ph,b,:3,:3].T).as_rotvec()
   out[k,b,:3,:3]=R.from_rotvec(d*amount).as_matrix()@m[k,b,:3,:3]
  # Retain exact root Y; reproduce the reference's vertical visual change in
  # pelvis, smoothly returning to the sampled target pelvis at the seam.
  dy=(n[ph,0,1,3]-o[ph,0,1,3])*quint((last-k)/3)
  out[k,1,:3,3]+=amount*((n[ph,1,:3,3]-o[ph,1,:3,3])+m[k,0,:3,:3].T@np.array([0,dy,0]))
 # target end nonroot leg rotations exactly. Pelvis target new local, same
 # root tracks as before (0.296 cm root-Y delta from R1B is not root motion).
 out[-1,1,:3,3]=n[0,1,:3,3]
 out[-1,[26,27,28,30,31,32],:3,:3]=n[0,[26,27,28,30,31,32],:3,:3]
 # Preserve the existing support with a world-space rolling sole.
 # Each interval keeps the same material point planted; changes of contact
 # vertex do not change the anchor (no per-frame re-anchoring).
 reach=[]
 for side,(_,_,j) in enumerate(LEGS):
  ix=IDS[side];shoe=SHOES[side]
  contacts=v0[:,ix,1].min(1)<.45
  initial=fk(out)
  starts=np.flatnonzero(contacts & ~np.r_[False,contacts[:-1]])
  for first in starts:
   end=first
   while end+1<len(m) and contacts[end+1]:end+=1
   first=max(first,start)
   if end<=first or first>=last:continue
   end=min(end,last-1)
   Q=initial[first:end+1,j,:3,:3]
   vv=np.einsum('tij,vj->tvi',Q,shoe)
   chosen=np.argmin(vv[:-1,:,1]+vv[1:,:,1],axis=1)
   rolls=-np.einsum('tij,tj->ti',np.diff(Q,axis=0),shoe[chosen])
   ankle=np.vstack([np.zeros((1,3)),rolls.cumsum(0)])+initial[first,j,:3,3]
   ankle[:,1]=np.maximum(.055,v0[first:end+1,ix,1].min(1))-vv[:,:,1].min(1)
   for k in range(first,end+1):
    if k<=start:continue
    reach.append(leg_ik(out[k],side,ankle[k-first],Q[k-first]))
   # Keep the launch derivative continuous: carry the ankle correction
   # into the swing and dissolve it before the incoming R1B touchdown.
   offset=fk(out[end])[j,:3,3]-initial[end,j,:3,3]
   duration=min(5,last-end)
   for k in range(end+1,min(end+duration,last)):
    if contacts[k]:break
    dim=1-quint((k-end)/duration)
    q=initial[k,j,:3,:3]
    goal=initial[k,j,:3,3]+offset*dim
    foot=shoe@q.T
    # Roll through toe-off before translating the foot, then follow the
    # already-authored lift profile. Prevent sliding while below 4.5 mm.
    if k==end+1:
     last_q=fk(out[end])[j,:3,:3]
     last_ank=fk(out[end])[j,:3,3]
     prev=shoe@last_q.T;vertex=(prev[:,1]+foot[:,1]).argmin()
     roll=last_ank+prev[vertex]-foot[vertex]
     goal[[0,2]]=roll[[0,2]]*.85+goal[[0,2]]*.15
    goal[1]=max(goal[1], max(.65, v0[k,ix,1].min()*.9)-foot[:,1].min())
    reach.append(leg_ik(out[k],side,goal,q))
  # Clearance and avoid a second ground catch for the swing foot.
  for k in range(start+1,last):
   g=fk(out[k]);pts=skin(g[None])[0]
   miny=pts[ix,1].min()
   needed=max(.04,min(v0[k,ix,1].min(),.35))
   if miny<needed-.013:
    goal=g[j,:3,3].copy();goal[1]+=needed-miny;reach.append(leg_ik(out[k],side,goal,g[j,:3,:3]))
 # V6 has a faster airborne swing after toe-off. A single right-thigh
 # key was accelerating more than the original; smooth it while it is
 # fully airborne, without altering the grounded release or seam.
 if '_FALL-' in f.name or '_MFALL-' in f.name:
  k=last-6
  b=30
  target=Slerp([0,2],R.from_matrix(out[[k-1,k+1],b,:3,:3]))([1]).as_matrix()[0]
  q=R.from_matrix(target@out[k,b,:3,:3].T).as_rotvec()
  out[k,b,:3,:3]=R.from_rotvec(q*.8).as_matrix()@out[k,b,:3,:3]
 # The last two samples match the incoming R1B gait phase exactly in
 # joint rotation, not merely the last key. Blend over the preceding flight
 # interval so low/mid climb do not kick into a new velocity at the seam.
 for k in range(last-4,last):
  ph=32+k-last
  q=quint((k-(last-4))/3)
  for b in [26,27,28,30,31,32]:
   delta=R.from_matrix(n[ph,b,:3,:3]@out[k,b,:3,:3].T).as_rotvec()
   out[k,b,:3,:3]=R.from_rotvec(delta*q).as_matrix()@out[k,b,:3,:3]
  # preserve vertical root, local pelvis can absorb a small offset;
  # at last-1 the reference pelvis itself is restored for smooth blending.
  out[k,1,:3,3]=(1-q)*out[k,1,:3,3]+q*n[ph,1,:3,3]
 # Ensure subkey ground clearance through bounded pelvis adjustment at interior
 # keys, retaining the existing contact height where it was already below floor.
 # Avoid exaggerated vertical changes: a fraction of a cm is enough for interpolation.
 for _ in range(3):
  ts=interp(out);floor=skin(fk(ts))[:,:,1].min(1); fl0=skin(fk(interp(m)))[:,:,1].min(1)
  lift=np.zeros(len(m))
  for i in range((start+1)*16,last*16):
   allowed=min(-.025,fl0[i]-.015)
   if floor[i]>=allowed:continue
   k=i//16;u=(i%16)/16;free=(1-u if k>start else 0)+(u if k+1<last else 0)
   if free<=1e-10:continue
   x=(allowed-floor[i])/free
   if k>start:lift[k]=max(lift[k],x)
   if k+1<last:lift[k+1]=max(lift[k+1],x)
  if lift.max()<.0001:break
  for k in range(start+1,last):out[k,1,:3,3]+=out[k,0,:3,:3].T@np.array([0,lift[k],0])
 d=pack(OUT/f.name,f,out,start,p/'native'/run)
 ep=d[-1].copy();target=n[0].copy()
 ep[0,:3,3]=target[0,:3,3] # actor root origin alignment, no position jump applied
 gd,gn=fk(ep),fk(target)
 diff=np.linalg.norm(gd[:,:3,3]-gn[:,:3,3],axis=1).max()*10
 rot=R.from_matrix(d[-1,1:,:3,:3]@n[0,1:,:3,:3].transpose(0,2,1)).magnitude().max()*180/np.pi
 report=dict(start=start,frames=len(d),fps=fps,seam_joint_mm=float(diff),seam_rotation_deg=float(rot),max_ik_error_cm=float(max(reach,default=0)),old=sample_report(m),new=sample_report(d))
 return report
def main():
 for f in BASE.iterdir():shutil.copy2(f,OUT/f.name)
 for f in (p/'native').glob('*'):shutil.copy2(f,OUT/f.name)
 report={}
 for f in sorted(BASE.glob('G2NR_SPRINT_*-T_*.MAN')):
  if 'R3' in f.name or 'WADE' in f.name or not ('2_RUNL' in f.name or '2_MAGRUNL' in f.name):continue
  report[f.name]=adapt(f)
 manifest=json.loads((BASE/'manifest.json').read_text())
 manifest['version']='0.4.25'
 for e in manifest['entries']:
  z=OUT/e['file'];e['size']=z.stat().st_size;e['sha256']=hashlib.sha256(z.read_bytes()).hexdigest()
 (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 print(json.dumps(report,indent=2))
 (OUT.parent/'report.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
