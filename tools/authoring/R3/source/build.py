"""Retarget the previously verified Gothic MAN graph without changing animation IDs.
R3 keys stay at 100 Hz; transition prefixes and native event timing remain 50 Hz.
Bridge uses phase/speed Hermite progression, stance rolling and two-bone IK.
"""
from pathlib import Path
import numpy as np, struct, json, hashlib, re, sys, shutil, os
from scipy.spatial.transform import Rotation as Rot,Slerp
P=Path(os.environ['R3_HANDOFF']).resolve()
a=np.load(P/'scene/rig_and_tracks.npz',allow_pickle=False)
ROOT=Path(os.environ['R3_T2_BASELINE']).resolve(); BASE=P/'integration/baseline'; OUT=P/'integration/assets'
BASE.mkdir(parents=True,exist_ok=True);OUT.mkdir(parents=True,exist_ok=True)
if not (BASE/'manifest.json').exists():
 for f in (ROOT/'assets/animations').iterdir():shutil.copy2(f,BASE/f.name)

PAR=a['parents']; BIND=a['bind']; V=a['vertices']; VI=a['vertex_indices']; BI=a['bone_indices']; W=a['weights']
LEGS=[(26,27,28),(30,31,32)]
def fk(m):
 g=np.empty_like(m)
 for i,p in enumerate(PAR):g[...,i,:,:]=m[...,i,:,:] if p<0 else g[...,p,:,:]@m[...,i,:,:]
 return g
BW=fk(BIND); LP=np.einsum('wij,wj->wi',BW[BI,:3,:3].transpose(0,2,1),V[VI]-BW[BI,:3,3])
SHOES=[]; IDS=[]
for _,_,foot in LEGS:
 ix=np.unique(VI[(BI==foot)&(W>.99)]);IDS.append(ix);SHOES.append((V[ix]-BW[foot,:3,3])@BW[foot,:3,:3])
def skin(g):
 out=np.zeros(g.shape[:-3]+(len(V),3))
 for i,(vi,b,w) in enumerate(zip(VI,BI,W)):out[...,vi,:]+=w*(g[...,b,:3,:3]@LP[i]+g[...,b,:3,3])
 return out
def local_sample(m,t):
 t=np.array(t,dtype=float);out=np.tile(np.eye(4),(len(t),34,1,1));ks=np.arange(len(m))
 for j in range(34):
  out[:,j,:3,:3]=Slerp(ks,Rot.from_matrix(m[:,j,:3,:3]))(np.clip(t,0,len(m)-1)).as_matrix()
  for c in range(3):out[:,j,c,3]=np.interp(t,ks,m[:,j,c,3])
 return out
def mix(a,b,u):
 out=a.copy()
 d=Rot.from_matrix(b[:,:3,:3]@a[:,:3,:3].transpose(0,2,1)).as_rotvec()
 out[:,:3,:3]=Rot.from_rotvec(d*u).as_matrix()@a[:,:3,:3]
 out[:,:3,3]=a[:,:3,3]*(1-u)+b[:,:3,3]*u
 return out
def smooth(u):return u*u*(3-2*u)
def unit(v):return v/max(1e-10,np.linalg.norm(v))
def align(u,v):
 u,v=unit(u),unit(v);cr=np.cross(u,v);n=np.linalg.norm(cr); dot=np.clip(u@v,-1,1)
 if n<1e-9:return np.eye(3) if dot>0 else Rot.from_rotvec(np.pi*unit(np.cross(u,[0,1,0] if abs(u[1])<.9 else [1,0,0]))).as_matrix()
 return Rot.from_rotvec(cr/n*np.arctan2(n,dot)).as_matrix()
def set_global(m,b,r):
 g=fk(m);m[b,:3,:3]=g[PAR[b],:3,:3].T@r
def leg_ik(m,side,goal,rotation):
 h,k,j=LEGS[side];g=fk(m);hip,knee,ank=g[[h,k,j],:3,3]; l1=np.linalg.norm(m[k,:3,3]);l2=np.linalg.norm(m[j,:3,3])
 d=goal-hip;ln=np.linalg.norm(d);u=unit(d);l=np.clip(ln,abs(l1-l2)+.04,l1+l2-.08)
 bend=knee-hip-u*((knee-hip)@u);bend=unit(bend);a1=(l1*l1-l2*l2+l*l)/(2*l);a2=np.sqrt(max(0,l1*l1-a1*a1))
 nk=hip+u*a1+bend*a2; nf=hip+u*l
 set_global(m,h,align(knee-hip,nk-hip)@g[h,:3,:3]);g=fk(m)
 set_global(m,k,align(g[j,:3,3]-g[k,:3,3],nf-g[k,:3,3])@g[k,:3,:3])
 set_global(m,j,rotation)
 return np.linalg.norm(goal-fk(m)[j,:3,3])
def chunk(tag,b):return struct.pack('<HI',tag,len(b))+b
def chunks(b):
 i=0
 while i<len(b):
  t,n=struct.unpack_from('<HI',b,i);assert i+6+n<=len(b);yield t,b[i+6:i+6+n];i+=6+n
def man(p):
 parts=list(chunks(p.read_bytes()));d=dict(parts);h=d[0xa020];e=h.index(b'\n',2)+1
 la,f,n,fps,fs,mn,s=struct.unpack_from('<III4f',h,e);b=d[0xa090];nd=np.frombuffer(b[4:4+4*n],'<u4');x=np.frombuffer(b[4+4*n:],'<u2').reshape(f,n,6).astype(float);xyz=(x[:,:,:3]-32767)*2.1/65535;w=np.sqrt(np.clip(1-np.sum(xyz*xyz,axis=-1),0,1));q=np.dstack((xyz,w));m=np.tile(BIND,(f,1,1,1));m[:,:,:3,:3][:,nd]=Rot.from_quat(q.reshape((-1,4))).as_matrix().reshape(f,n,3,3).transpose(0,1,3,2);m[:,:,:3,3][:,nd]=x[:,:,3:]*s+mn
 return m,fps,parts,e,nd
def shift(m,offset):
 out=m.copy();out[:,0,2,3]+=offset;return out
# sample periodic source at normalized phase including unwrapped root position
def periodic(m,phase):
 phase=np.asarray(phase);q=np.floor(phase+1e-10).astype(int);r=phase-q
 out=local_sample(m,r*(len(m)-1));out[:,0,2,3]+=q*(m[-1,0,2,3]-m[0,0,2,3]);return out
def bridge(src,dst,start,span,frames):
 # phase derivatives at the edges match the old/new authored timebases.
 T=(frames-1)/50.;u=np.linspace(0,1,frames)
 d0=T*100/(len(src)-1);d1=T*100/(len(dst)-1)
 ph=start+span*smooth(u)+d0*u*(1-u)**2+d1*u*u*(u-1)
 s=periodic(src,ph);d=periodic(dst,ph);w=smooth(u)
 m=np.array([mix(x,y,k) for x,y,k in zip(s,d,w)])
 v0=(src[-1,0,2,3]-src[0,0,2,3])*100/(len(src)-1);v1=(dst[-1,0,2,3]-dst[0,0,2,3])*100/(len(dst)-1)
 # exact integral of the eased forward speed, zero root origin.
 if v1<v0: # brake promptly in first stance rather than postpone deceleration
  cutoff=.55; x=np.minimum(u/cutoff,1.)
  integ=cutoff*(x**3-.5*x**4)+np.maximum(u-cutoff,0)
 else:integ=u**3-.5*u**4
 m[:,0,2,3]=T*(v0*u+(v1-v0)*integ)
 # in each step, use the actual blended contact window and track the rolling sole.
 # First/last samples are not modified; endpoints match the accepted cycles exactly.
 g=fk(m);v=skin(g)
 corrected=[]
 for side,(_,_,j) in enumerate(LEGS):
  foot=v[:,IDS[side]]
  near=foot[:,:,1].min(1)
  # identify contiguous near-ground windows; roll over the lowest vertex.
  contact=near<1.6
  # The first braking stance is bounded by the phase of lift-off.
  if v1<v0:
   support_side=int(start*2)%2
   if side==support_side:
    contact &= np.arange(frames)<=7
   else:contact &= np.arange(frames)>=frames-2
  starts=np.flatnonzero(contact & ~np.r_[False,contact[:-1]])
  for first in starts:
   last=first
   while last+1<len(contact) and contact[last+1]:last+=1
   if last-first<2:continue
   g=fk(m);Q=g[first:last+1,j,:3,:3]; shoe=SHOES[side]
   yy=np.einsum('tij,vj->tvi',Q,shoe)
   idx=np.argmin(yy[:-1,:,1]+yy[1:,:,1],axis=1)
   dif=-np.einsum('tij,tj->ti',np.diff(Q,axis=0),shoe[idx])
   roll=np.vstack([np.zeros((1,3)),dif.cumsum(0)])+g[first,j,:3,3]
   roll[:,1]=.055-yy[:,:,1].min(1)
   for k in range(first,last+1):
    if k==0 or k==frames-1:continue
    blend=1.
    # fade entry/exit only away from actual support; continuity on first touch.
    if first>0:blend*=smooth(min(1,(k-first+1)/2))
    if last<frames-1:blend*=smooth(min(1,(last-k+1)/2))
    if first==0:blend*=smooth(min(1,k/2))
    if last==frames-1:blend*=smooth(min(1,(frames-1-k)/2))
    current=fk(m[k])[j,:3,3]
    target=current*(1-blend)+roll[k-first]*blend
    corrected.append(leg_ik(m[k],side,target,Q[k-first]))
 # Limit additional floor penetration by a small smooth vertical root correction.
 for i in range(1,len(m)-1):
  # Prevent a second toe catch immediately after the braking push-off.
  if v1<v0 and 7<=i<=10:
   side=int(start*2)%2
   g=fk(m[i]); j=LEGS[side][2]; f=skin(g)[IDS[side],1].min()
   lower=[2.5,5.,9.,13.][i-7]
   if f<lower:
    target=g[j,:3,3].copy();target[1]+=lower-f
    leg_ik(m[i],side,target,g[j,:3,:3])
  floor=skin(fk(m[i]))[:,1].min()
  if floor<-.02:m[i,0,1,3]+= -.02-floor
 # enforce exact phase boundary, excluding displacement.
 for idx,x in [(0,s[0]),(-1,d[-1])]:
  z=m[idx,0,2,3];m[idx]=x;m[idx,0,2,3]=z
 # Check the exact slerp/interpolated 50-Hz geometry at 800 Hz. Small
 # vertical clearance corrections keep internal bridge samples above the
 # plane, without touching either agreed boundary or any original prefix.
 peak_raise=0.
 for _ in range(3):
  ts=np.arange((frames-1)*16+1)/16
  floor=skin(fk(local_sample(m,ts)))[:,:,1].min(1)
  lift=np.zeros(frames)
  for t,y in zip(ts,floor):
   if y>=-.03 or t<=0 or t>=frames-1:continue
   n=int(t);u=t-n
   free=(1-u if n>0 else 0)+(u if n+1<frames-1 else 0)
   if free<=1e-8:continue
   c=(-.03-y)/free
   if n>0:lift[n]=max(lift[n],c)
   if n+1<frames-1:lift[n+1]=max(lift[n+1],c)
  if lift.max()<1e-5:break
  peak_raise+=float(lift.max())
  m[:,0,1,3]+=lift
 return m,{'max_stance_reach_error_cm':max(corrected,default=0),'duration':T,'max_vertical_clearance_adjustment_cm':peak_raise}
# quantize with optimal missing quaternion W near a half-turn.
GRID=np.mgrid[-2:3,-2:3,-2:3].reshape(3,-1).T
def pack(name,m,fps):
 old,_,parts,off,nodes=man(BASE/name);d=dict(parts);h=bytearray(d[0xa020]);n=len(nodes);assert n==34 and np.array_equal(nodes,np.arange(34))
 q=Rot.from_matrix(m[:,:,:3,:3].transpose(0,1,3,2).reshape(-1,3,3)).as_quat()
 q*=np.where(q[:,3:]<0,-1.,1.)
 q=q.reshape(len(m),n,4);base=np.rint(32767+q[:,:,:3]*65535/2.1).astype(int)
 for i,j in np.argwhere(q[:,:,3]<.12):
  target=q[i,j];c=base[i,j]+GRID
  if target[3]<.035:
   axis=np.argmax(abs(target[:3]));small=[k for k in range(3) if k!=axis]
   c=np.tile(base[i,j],(31*31,1));c[:,small]+=np.mgrid[-15:16,-15:16].reshape(2,-1).T
   r=(1-target[3]**2)*(65535/2.1)**2-np.sum((c[:,small]-32767)**2,axis=1)
   c[:,axis]=32767+np.sign(target[axis])*np.sqrt(np.maximum(0,r)).round().astype(int)
  xyz=(c-32767)*2.1/65535;ww=np.sqrt(np.maximum(0,1-np.sum(xyz**2,axis=1)));qq=np.c_[xyz,ww];qq/=np.linalg.norm(qq,axis=1)[:,None]
  base[i,j]=c[np.argmax(np.abs(qq@target))]
 pos=m[:,:,:3,3];mn=np.float32(pos.min()-.002);step=np.float32((pos.max()-mn+.002)/65535)
 p=np.rint((pos-mn)/step).astype(int);assert 0<=p.min()<=p.max()<=65535
 x=np.concatenate([base,p],axis=2).astype('<u2')
 struct.pack_into('<III4f',h,off,1,len(m),n,fps,fps,float(mn),float(step))
 oldbuf=d[0xa090];payload=oldbuf[:4+4*n]+x.tobytes()
 path=OUT/name
 def save():path.write_bytes(b''.join(chunk(tag,bytes(h) if tag==0xa020 else payload if tag==0xa090 else b) for tag,b in parts))
 save();decoded,ff,_,_,_=man(path);g=fk(decoded);pts=skin(g)-g[:,0,None,:3,3];bbox=np.r_[pts.min((0,1)),pts.max((0,1))]
 struct.pack_into('<6f',h,off+28,*bbox);save()
 assert ff==fps and len(decoded)==len(m)
 return decoded,float(np.max(abs(m-decoded)))
def event_list(p):
 # read metadata keyed by anim name, keep event byte metadata for all unmodified records.
 out={};cur=None
 for tag,b in chunks(p.read_bytes()):
  if tag==0xf520:cur=b.split(b'\n')[0].decode();out[cur]=[]
  elif tag==0xf5a2:out[cur].append(struct.unpack_from('<I',b)[0])
 return out
def update_msb(p,changes):
 src=list(chunks((BASE/p).read_bytes()));out=[];i=0
 while i<len(src):
  tag,b=src[i]
  if tag!=0xf520:out.append((tag,b));i+=1;continue
  name=b.split(b'\n')[0].decode();j=i+1
  while j<len(src) and src[j][0]!=0xf520 and src[j][0]!=0xf5ff:j+=1
  if name not in changes:out.extend(src[i:j]);i=j;continue
  count,fps,events=changes[name]
  # six newline delimiters: name,next,flags,asc,dir; binary fractions may include newline.
  end=b.index(b'.ASC\n')+5;end=b.index(b'\n',end)+1
  bb=bytearray(b);struct.pack_into('<II',bb,end,0,count-1);struct.pack_into('<f',bb,end+8,fps)
  out.append((tag,bytes(bb)))
  # Replace only event block; preserve any global chunks after events.
  tail=next((x[1][4:] for x in src[i+1:j] if x[0]==0xf5a2 and x[1][4:8]==b'RUN\n'),b'RUN\n'+struct.pack('<2f',1000.,1.))
  oldev=[t for t,_ in src[i+1:j] if t in (0xf5a0,0xf5a2,0xf5af)]
  if oldev:assert oldev[0]==0xf5a0 and oldev[-1]==0xf5af and all(t==0xf5a2 for t in oldev[1:-1])
  if events:out.append((0xf5a0,struct.pack('<I',len(events))));out.extend((0xf5a2,struct.pack('<I',k)+tail) for k in events);out.append((0xf5af,b''))
  out.extend((t,x) for t,x in src[i+1:j] if t not in (0xf5a0,0xf5a2,0xf5af))
  i=j
 (OUT/p).write_bytes(b''.join(chunk(t,b) for t,b in out))
def verify_clip(m,fps):
 ts=np.arange((len(m)-1)*int(800/fps)+1)/int(800/fps);s=local_sample(m,ts);g=fk(s);pts=skin(g)
 speed=np.diff(m[:,0,2,3])*fps*.01
 return {'frames':len(m),'fps':fps,'min_floor_mm':float(pts[...,1].min()*10),'speed_start_m_s':float(speed[0]),'speed_end_m_s':float(speed[-1]),'rot_step_deg':float(np.max(np.rad2deg(np.linalg.norm(Rot.from_matrix((m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec(),axis=1))))}
def run():
 for f in BASE.iterdir():shutil.copy2(f,OUT/f.name)
 reports={};changes={}
 for magic in (False,True):
  src=a['magic_r1' if magic else 'r1'];dst=a['magic_r3' if magic else 'r3'];base='MAGRUN' if magic else 'RUN'
  name=f'G2NR_SPRINT-S_{base}L.MAN';d,err=pack(name,dst,100)
  reports[name]=dict(verify_clip(d,100),quantization=err)
  changes.setdefault('G2NR_SPRINT.MSB',{})[f'S_{base}L']=(57,100,[1,29])
  # full cycle acceleration bridge, and half-cycle brake bridges.
  b,br=bridge(src,dst,0,1,31)
  reports[f'bridge_acc_{base}']=br
  names=[f'G2NR_SPRINT-T_{base}_2_{base}L.MAN',f'G2NR_SPRINT_LAND-T_JUMP_2_{base}L.MAN',f'G2NR_SPRINT_{"MFALL" if magic else "FALL"}-T_FALLDN_2_RUNL.MAN']
  if not magic:names += [f'G2NR_SPRINT_{v}-T_RUN_2_RUNL.MAN' for v in ['CLIMB','MCLIMB','LCLIMB']]
  for name in names:
   old,fps,*_=man(BASE/name)
   assert fps==50
   out=np.concatenate([old,shift(b[1:],old[-1,0,2,3])])
   d,err=pack(name,out,fps);msb=name.split('-')[0]+'.MSB';clip=name.split('-')[1][:-4]
   ev=event_list(BASE/msb)[clip]+[len(old),len(old)+15]
   changes.setdefault(msb,{})[clip]=(len(out),fps,ev)
   reports[name]=dict(verify_clip(d,fps),quantization=err,prefix=len(old),seam_max=float(np.max(abs(d[-1,1:]-dst[0,1:]))))
  for foot,other,start in [('L','R',0.),('R','L',.5)]:
   name=f'G2NR_SPRINT-T_{base}{foot}_2_{base}.MAN';oldname=f'G2NR_SPRINT-T_{base}{other}_2_{base}.MAN';old,fps,*_=man(BASE/oldname)
   b,br=bridge(dst,src,start,.5,16);reports[f'bridge_brake_{base}{foot}']=br
   out=np.concatenate([b,shift(old[1:],b[-1,0,2,3]-old[0,0,2,3])])
   d,err=pack(name,out,fps)
   clip=name.split('-')[1][:-4];otherclip=oldname.split('-')[1][:-4];msb='G2NR_SPRINT.MSB'
   ev=[1]+[15+e for e in event_list(BASE/msb)[otherclip]]
   changes.setdefault(msb,{})[clip]=(len(out),fps,ev)
   reports[name]=dict(verify_clip(d,fps),quantization=err,brake_native_offset=15,seam_max=float(np.max(abs(d[0,1:]-dst[int(start*56),1:]))))
 for p,ch in changes.items():update_msb(p,ch)
 print(json.dumps(reports,indent=2));(P/'integration/verification.json').write_text(json.dumps(reports,indent=2))
if __name__=='__main__':run()
