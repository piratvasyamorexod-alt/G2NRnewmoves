"""G2NR V24. Retuned from supplied V23 generator. World units cm, Y up, Z forward."""
from analyze import *
from scipy.interpolate import PchipInterpolator
def rot_between(a,b):
 a=a/max(np.linalg.norm(a),1e-10);b=b/max(np.linalg.norm(b),1e-10);v=np.cross(a,b);s=np.linalg.norm(v);d=float(np.clip(a@b,-1,1))
 if s<1e-10:
  if d>=0:return np.eye(3)
  axis=np.cross(a,[1,0,0] if abs(a[0])<.9 else [0,1,0]);axis/=np.linalg.norm(axis);return R.from_rotvec(axis*np.pi).as_matrix()
 return R.from_rotvec(v/s*np.arctan2(s,d)).as_matrix()

def unit(v):return v/max(np.linalg.norm(v),1e-8)
def orient(p,i,goal):
 g=global_mats(p,parents);p[i,:3,:3]=g[parents[i],:3,:3].T@goal

def interp_rot(a,b,t):return Slerp([0,1],R.from_matrix([a,b]))(float(np.clip(t,0,1))).as_matrix()
def pole(g,th,cl,ft):
 h,k,a=[g[i,:3,3] for i in [th,cl,ft]];d=unit(a-h);v=k-h-d*np.dot(k-h,d);return unit(v) if np.linalg.norm(v)>1e-6 else np.array([0.,0.,1.])

def solve(p,th,cl,ft,toe,target,rotation,kpole,ref):
 g=global_mats(p,parents);hip=g[th,:3,3];a=np.linalg.norm(p[cl,:3,3]);b=np.linalg.norm(p[ft,:3,3]);ankle=target-rotation@p[toe,:3,3];d=unit(ankle-hip);distance=min(a+b-.15,max(abs(a-b)+.2,np.linalg.norm(ankle-hip)))
 bend=kpole-d*np.dot(kpole,d)
 if np.linalg.norm(bend)<1e-6:bend=np.array([0.,0.,1.])-d*np.dot(np.array([0.,0.,1.]),d)
 k=(a*a+distance*distance-b*b)/(2*distance);h=np.sqrt(max(0,a*a-k*k));knee=hip+d*k+unit(bend)*h;an=hip+d*distance
 for bone,child,v in [(th,cl,knee-hip),(cl,ft,an-knee)]:
  rr=ref[bone,:3,:3];orient(p,bone,rot_between(rr@p[child,:3,3],v)@rr)
 orient(p,ft,rotation)

FPS=50
N=40
DIST=188.
WATER=102.
SUPPORT=.5125
def turn(axis,deg):
    return R.from_euler(axis,deg,degrees=True).as_matrix()

def cycle(keys,vals):
    return CubicSpline(keys,vals,bc_type='periodic',extrapolate='periodic')

def smooth(seq,sigma):
    """Filter a periodic quaternion track on the same hemisphere."""
    for bone in range(seq.shape[1]):
        q=R.from_matrix(seq[:-1,bone,:3,:3]).as_quat()
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0:q[i]*=-1
        assert q[-1]@q[0]>0
        seq[:-1,bone,:3,:3]=R.from_quat(gaussian_filter1d(q,sigma,axis=0,mode='wrap')).as_matrix()
    seq[:-1,1:,:3,3]=gaussian_filter1d(seq[:-1,1:,:3,3],sigma,axis=0,mode='wrap')

def world(p):
    return global_mats(p,parents)

def yaw(line):
    return np.degrees(np.arctan2(line[2],line[0]))

def torso(p,t):
    # Load the new leg after contact, with a small delayed rise at midstance.
    a=t*2*np.pi
    p[0,:3,3]=[0.,88.65-2.1*np.cos(2*a-.70),DIST*(t-.0032*(np.sin(2*a-1.57)+np.sin(1.57)))]
    g=world(p)
    side=-2.94*np.sin(a-.10)
    p[1,:3,3]+=g[0,:3,:3].T@(np.array([side,0.,-.8])-g[1,:3,3]*[1,0,1]+p[0,:3,3]*[1,0,1])
    g=world(p)
    hy=yaw(g[30,:3,3]-g[26,:3,3])
    pelvis=-15.3*np.cos(a+.12)
    orient(p,1,turn('y',hy-pelvis)@g[1,:3,:3])
    g=world(p)
    # Share the twist between the lumbar and thoracic segments.
    sy=yaw(g[16,:3,3]-g[9,:3,3])
    shoulders=12.4*np.cos(a+.13)+.65*np.sin(2*a+.25)
    for bone,w in [(2,.27),(3,.33),(4,.40)]:
        orient(p,bone,turn('y',(sy-shoulders)*w)@world(p)[bone,:3,:3])
    for bone,k in [(2,.52),(3,1.)]:
        g=world(p)
        d=g[6,:3,3]-g[1,:3,3]
        pitch=np.degrees(np.arctan2(d[2],d[1]))
        roll=np.degrees(np.arctan2(-d[0],d[1]))
        lean=21.7+2.55*np.cos(2*a-.67)
        tilt=1.95*np.sin(a-.28)
        orient(p,bone,turn('xz',[(lean-pitch)*k,(tilt-roll)*k])@g[bone,:3,:3])
    gaze=turn('yxz',[-1.3*np.cos(a-.32),4.1+.85*np.cos(2*a-.68),.65*np.sin(a-.35)])
    orient(p,6,gaze@np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]]))

# Actual vertices of the boots in the supplied Traveler coat.
coat_faces,coat_mats,coat_weights=armor(reference/'KM_TRAVELER_COAT_04.MDM')
feet=[np.array([v for ww in coat_weights+weights for n,w,v in ww if n==j and w>.99]) for j in (28,32)]
walk=decode(reference/'HUMANS-S_WALKL.MAN')
gw=world(walk)
flat=[gw[4,28,:3,:3],gw[16,32,:3,:3]]
# Orient the sole so the low heel and forefoot can share the load.
def foot_level(j):
    pts=feet[j]@flat[j].T
    heel=pts[pts[:,2]<0]
    ball=pts[pts[:,2]>0]
    def height(deg):
        up=turn('x',deg)[1]
        return min(heel@up)-min(ball@up)
    from scipy.optimize import brentq
    return brentq(height,-15,15)
flat[1]=turn('z',2.2)@flat[1]
level=[foot_level(j) for j in range(2)]
def rolling_path(j):
    # Integrate the arc of the currently loaded part of the boot sole.
    # This avoids pivoting around an imaginary joint above the ground.
    angles=np.linspace(-6,46,1041)
    r=R.from_euler('x',angles[:,None]+level[j],degrees=True).as_matrix()@flat[j]
    pts=np.einsum('tij,kj->tki',r,feet[j])
    idx=pts[:,:,1].argmin(1)
    dz=np.diff(pts[:,:,2],axis=0)[np.arange(len(idx)-1),idx[:-1]]
    offset=-np.r_[0,np.cumsum(dz)]
    return CubicSpline(angles,offset-offset[120])
paths=[rolling_path(j) for j in range(2)]
def ramp(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)
def leg(p,t,j,ref):
    th=26+4*j
    cl,ft,toe=th+1,th+2,th+3
    sign=2*j-1
    k=np.floor(t-.5*j)
    u=t-.5*j-k
    anchor=35.7+DIST*(k+.5*j)
    lift=outward=0.
    # Continue rolling the heel after the toe leaves the bed so the knee
    # can flex without briefly straightening in early swing.
    roll=40.*ramp((u-.35)/.252)
    if u<=SUPPORT:
        angle=-5.0*(1-ramp(u/.075))+roll
    else:
        v=(u-SUPPORT)/(1-SUPPORT)
        # Gently break contact, then carry forward steadily before settling.
        # Integrate a trapezoid with smooth shoulders to avoid a speed spike.
        b=.238
        def integral(z):
            if z<b:
                x=z/b
                return b*x**3*(1-.5*x)
            if z>1-b:return 1-b-integral(1-z)
            return z-.5*b
        anchor+=DIST*integral(v)/(1-b)
        lift=(14.3+.28*j)*np.sin(np.pi*v)**2*(1+.28*np.cos(np.pi*v))
        outward=1.75*np.sin(np.pi*v)**2
        angle=roll-45.*ramp((v-.14)/.64)-2.4*np.sin(np.pi*v)**2
    rot=turn('x',angle+level[j])@flat[j]
    pts=feet[j]@rot.T
    goal=np.array([sign*(13.45+outward),.112+lift-pts[:,1].min(),anchor+paths[j](angle)])+rot@p[toe,:3,3]
    pole=unit(np.array([sign*(.069+.022*outward),0.,1.]))
    solve(p,th,cl,ft,toe,goal,rot,pole,ref)

# Catch just after opposite foot contact, sweep back while submerged,
# lift the elbow behind the ribs, then fold the forearm for the return.
keys=[0.,.07,.145,.225,.31,.39,.465,.54,.625,.715,.805,.90,1.]
upper=cycle(keys,[45,43,33,10,-21,-48,-62,-60,-41,-14,13,36,45])
lower=cycle(keys,[94,80,63,41,11,-15,-23,0,43,83,111,111,94])
flare=cycle(keys,[9,10,11,12,13,14,16,17,16,14,11,9,9])
reach=cycle(keys,[22,25,30,35,39,39,37,34,30,26,22,20,22])
twist=cycle(keys,[55,52,61,73,83,72,51,30,15,16,30,44,55])
def aligned(direction):
    # In bind space the long axis of each segment is +X, with local
    # +Y facing left. Use a continuous roll reference even at full reach.
    x=unit(direction)
    z=unit(np.cross(x,[-1.,0.,0.]))
    y=unit(np.cross(z,x))
    return np.column_stack((x,y,z))
def arm(p,t,j):
    up=9+7*j
    el,hand=up+1,up+2
    sign=2*j-1
    u=(t+.5*(1-j)+sign*.008)%1
    def arc(deg,lateral,length):
        q=np.radians(deg)
        r=np.sqrt(length**2-lateral**2)
        return np.array([lateral,-r*np.cos(q),r*np.sin(q)])
    # Lift the recovering elbow at the shoulder before sending the
    # hand forward. The opposite shoulder stays low through the press.
    g=world(p)
    shrug=9.5*np.exp(-((u-.56)/.115)**2)
    orient(p,up-1,turn('z',sign*shrug)@g[up-1,:3,:3])
    g=world(p)
    s=g[up,:3,3];hip=g[1,:3,3]
    ua=arc(upper(u)+sign*.9,sign*flare(u),np.linalg.norm(p[el,:3,3]))
    dx=hip[0]+sign*(reach(u)+.85*sign)-s[0]-ua[0]
    fa=arc(lower(u)-sign*.8,dx,np.linalg.norm(p[hand,:3,3]))
    # Aim the elbow crease along the hinge plane, avoiding a twist flip.
    bend=unit(fa-unit(ua)*(unit(ua)@fa))
    basis=aligned(ua)
    roll=np.arctan2(bend@basis[:,1],-bend@basis[:,2])
    orient(p,up,basis@R.from_rotvec([.62*roll,0,0]).as_matrix())
    orient(p,el,aligned(fa)@turn('x',-sign*(12+.28*twist(u))))
    # Present the palm to the back during the drive, then feather the return.
    # Roll about the long axis without using a singular world normal.
    lag=.026
    finger=arc(lower(u-lag)-9-4*np.sin(2*np.pi*u),dx*.75,27.8)
    orient(p,hand,aligned(finger)@turn('x',-sign*(90.-twist(u-lag))))
def build():
    seq=np.load(reference/'wade_base_v20.npz')['seq'].copy()
    smooth(seq,2.1)
    # Resample the periodic reference at 50 Hz for the shorter stride.
    seq[-1]=seq[0]
    from scipy.spatial.transform import Slerp
    x=np.linspace(0,1,len(seq))
    tnew=np.linspace(0,1,N+1)
    sampled=np.tile(np.eye(4),(N+1,seq.shape[1],1,1))
    sampled[:,:,:3,3]=CubicSpline(x,seq[:,:,:3,3],bc_type='periodic')(tnew)
    for b in range(seq.shape[1]):
        sampled[:,b,:3,:3]=Slerp(x,R.from_matrix(seq[:,b,:3,:3]))(tnew).as_matrix()
    seq=sampled
    for i,p in enumerate(seq[:-1]):
        t=i/N
        ref=world(p).copy()
        torso(p,t)
        for j in range(2):
            leg(p,t,j,ref)
            arm(p,t,j)
    # Smooth joint motion only on free legs. Leave every loaded pose untouched.
    for j in (0,1):
        for b in range(26+4*j,29+4*j):
            m=seq[:-1,b,:3,:3]
            q=R.from_matrix(m).as_quat()
            for i in range(1,len(q)):
                if q[i]@q[i-1]<0:q[i]*=-1
            filt=R.from_quat(gaussian_filter1d(q,1.14,axis=0,mode='wrap')).as_matrix()
            for d in range(1,20):
                i=(d+20*(1-j))%40
                m[i]=interp_rot(m[i],filt[i],ramp(min(d,20-d)/1.95))
        # Give the free knee a little more time to decelerate into contact.
        th=26+4*j
        for d,dh,dz in [(15,.14,0.),(16,.40,-.2),(17,.72,-.5),(18,.96,-.8),(19,.68,-.52)]:
            p=seq[(d+20*(1-j))%40]
            g=world(p)
            solve(p,th,th+1,th+2,th+3,g[th+3,:3,3]+[0,dh,dz],g[th+2,:3,:3],
                  pole(g,th,th+1,th+2),g)
    seq[-1]=seq[0]
    seq[-1,0,2,3]+=DIST
    return seq
