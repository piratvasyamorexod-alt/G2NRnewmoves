"""Experimental three-point water exit: both palms + compact right support.
Offline flat-bed preview; hand contacts are authored, not collision detection."""
from swim_bridge_v3 import *
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial.transform import Slerp
ARMS=[(9,10,11),(16,17,18)]
TOUCH4=35; END4=65; PLANTS=[28,29]; LIFTS=[40,39]
def worlds(x):return b.fk(x)
def warp3():
 a=exit_v3();t=np.arange(END4+1)
 # Slow down the support/load portion, but preserve motion velocity at both seams.
 x=np.r_[t[:36],35+CubicHermiteSpline([35,50,65],[0,8,17],[1.,.35,1.])(t[36:])]
 out=np.copy(a[np.floor(x+1e-8).astype(int)])
 for k in range(34):
  out[:,k,:3,:3]=Slerp(np.arange(len(a)),R.from_matrix(a[:,k,:3,:3]))(x).as_matrix()
  for j in range(3):out[:,k,j,3]=np.interp(x,np.arange(len(a)),a[:,k,j,3])
 return out
def frame_from_axis(x,normal):
 x=b.unit(x);y=b.unit(normal-x*(x@normal));z=b.unit(np.cross(x,y));return np.column_stack([x,y,z])
def solve_arm(m,side,goal,hand_rot,pole,amount):
 h,e,j=ARMS[side];g=b.fk(m);sh,el,wr=g[[h,e,j],:3,3]
 l1=np.linalg.norm(el-sh);l2=np.linalg.norm(wr-el)
 u=b.unit(goal-sh);d=np.clip(np.linalg.norm(goal-sh),abs(l1-l2)+.1,l1+l2-.8)
 # Elbows point rearward/outward, never through the trunk.
 native=b.unit(el-sh-u*((el-sh)@u));desired=b.unit(pole-u*(pole@u))
 p=b.unit((1-amount)*native+amount*desired)
 if np.linalg.norm(p)<.1:p=desired
 aa=(l1*l1-l2*l2+d*d)/(2*d);el2=sh+u*aa+p*np.sqrt(max(0,l1*l1-aa*aa));wr2=sh+u*d
 upper=b.unit(el2-sh);lower=b.unit(wr2-el2);n=b.unit(np.cross(upper,lower))
 b.set_world(m,h,frame_from_axis(upper,n));b.set_world(m,e,frame_from_axis(lower,n));b.set_world(m,j,hand_rot)
 return np.linalg.norm(wr2-goal)

def exit_v4():
 m=warp3();base=m.copy();g0=b.fk(m);t=np.arange(len(m));n=len(m)-1
 # Keep chest and shoulders down until both palms catch the bottom; raise
 # only after the right foot is loaded. Reach using the hip hinge, not neck.
 # Desired absolute neck height relative to spine root.
 for f in range(1,n):
  g=b.fk(m[f]);orig=g[5,:3,3]-g[2,:3,3]
  elev=np.arctan2(orig[1],orig[2])
  strength=b.quint((f-7)/15)*(1-b.quint((f-39)/22))
  # level-to-slight-down torso, then rising chest before hand release.
  want=np.deg2rad(PchipInterpolator([0,24,30,35,39,43,50,65],[8,-18,-22,-23,-17,-1,32,73])(f))
  diff=np.clip(elev-want,0,np.deg2rad(85))*strength
  # Hip hinge shares motion with the lumbar spine.
  spine_rot=R.from_rotvec([diff,0,0]).as_matrix()@g[2,:3,:3]
  b.set_world(m[f],1,R.from_rotvec([diff*.55,0,0]).as_matrix()@g[1,:3,:3])
  b.set_world(m[f],2,spine_rot)
  if diff>.0001:
   for side,(h,k,j) in enumerate(b.LEGS):
    old=g0[f,j];ik_forward(m[f],side,old[:3,3],old[:3,:3])
    gg=b.fk(m[f]);upper=b.unit(gg[k,:3,3]-gg[h,:3,3]);lower=b.unit(gg[j,:3,3]-gg[k,:3,3]);norm=b.unit(np.cross(upper,lower))
    if np.linalg.norm(norm)>.9:
     for node,axis in [(h,upper),(k,lower)]:
      gg=b.fk(m[f]);cur=b.unit(gg[node,:3,1]-axis*(gg[node,:3,1]@axis))
      ang=np.arctan2(axis@np.cross(cur,norm),np.clip(cur@norm,-1,1))
      b.set_world(m[f],node,R.from_rotvec(axis*ang*.85*strength).as_matrix()@gg[node,:3,:3])
     b.set_world(m[f],j,old[:3,:3])
  # A swimmer looks toward the bank, not straight at the bottom.
  gg=b.fk(m[f]);b.set_world(m[f],5,R.from_rotvec([-np.deg2rad(10)*strength,0,0]).as_matrix()@gg[5,:3,:3])
  gg=b.fk(m[f]);b.set_world(m[f],6,R.from_rotvec([-np.deg2rad(17)*strength,0,0]).as_matrix()@gg[6,:3,:3])
 # Palm-facing orientations: x = fingers forward, z = inward palm downward.
 g=b.fk(m);v=b.skin(m)
 for side,(h,e,j) in enumerate(ARMS):
  sign=-1 if side==0 else 1
  plant=PLANTS[side];lift=LIFTS[side]
  # Clavicle + shoulder are close to neutral, wrists beneath chest and
  # about 25cm outside the midline to clear the knee.
  rot=R.from_rotvec([0,np.deg2rad(sign*12),0]).as_matrix()@np.array([[0,-1,0],[0,0,-1],[1,0,0]],float)
  ids=np.unique(b.VI[(b.NI==j)&(b.W>.90)])
  local=(v[plant,ids]-g[plant,j,:3,3])@g[plant,j,:3,:3]
  points=local@rot.T
  # Contact reference is wrist. Palm surface rests ~0.3 cm above preview floor.
  target=np.array([sign*28.,.34-points[:,1].min(),g[plant,h,2,3]+11.])
  # use one stable world coordinate until lift; no sliding hand.
  # Early trajectory: arm dives diagonally; retain native stroke first 5 frames.
  start=5 if side==0 else 7
  pose_rot=g[start,j,:3,:3]
  for f in range(start+1,n):
   if f<=plant:
    s=b.quint((f-start)/(plant-start))
    hand_rot=mixrot(pose_rot,rot,s)
    # interpolate moving native hand to a fixed ground point, avoiding penetration.
    goal=(1-s)*g[f,j,:3,3]+s*target
    clearance= max(.34, 3*np.sin(np.pi*s))
    pts=local@hand_rot.T
    goal[1]=max(goal[1],clearance-pts[:,1].min())
    amount=s
   elif f<=lift:
    goal=target.copy();hand_rot=rot;amount=1.
   else:
    # push directly off the palms, then relax the arms into V24 swing.
    s=b.quint((f-lift)/(n-lift-3));goal=(1-s)*target+s*g0[f,j,:3,3]
    hand_rot=mixrot(rot,g0[f,j,:3,:3],s);amount=1-s
    if f>=n-1:continue
    pts=local@hand_rot.T;goal[1]=max(goal[1],.34-pts[:,1].min())
   pole=np.array([sign*.65,.12,-.75])
   before=m[f,[h,e,j],:3,:3].copy()
   solve_arm(m[f],side,goal,hand_rot,pole,amount)
   gain=b.quint((f-start)/10)*(1-b.quint((f-lift)/22))
   for k,joint in enumerate([h,e,j]):
    m[f,joint,:3,:3]=mixrot(before[k],m[f,joint,:3,:3],gain)
 # Reduce the stroke-to-plant angular spike without modifying the locked palms.
 for _ in range(2):
  old=m.copy()
  for f in range(8,25):
   k=.55*b.quint((f-7)/5)*(1-b.quint((f-20)/5))
   for j in [9,10,11,16,17,18]:
    middle=mixrot(old[f-1,j,:3,:3],old[f+1,j,:3,:3],.5)
    m[f,j,:3,:3]=mixrot(old[f,j,:3,:3],middle,k)
 return m

if __name__=='__main__':
 m=exit_v4();np.save('swim_wade_v4.npy',m);g=b.fk(m);v=b.skin(m)
 print('floor',b.skin(b.interp(m)[::2])[:,:,1].min())
 delta=R.from_matrix((m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)).reshape(-1,3,3)).as_rotvec().reshape(-1,34,3)
 mag=np.rad2deg(np.linalg.norm(delta,axis=-1))
 print('max rotation/frame',mag.max(),np.unravel_index(mag.argmax(),mag.shape))
 for f in range(0,len(m),3):
  print(f,'hips',g[f,1,:3,3].round(1),'neck',g[f,5,:3,3].round(1),'palms',[(g[f,j,:3,3].round(1).tolist(),round(v[f,np.unique(b.VI[(b.NI==j)&(b.W>.9)]),1].min(),1)) for _,_,j in ARMS],'sole',round(v[f,b.IDS[1],1].min(),1))
