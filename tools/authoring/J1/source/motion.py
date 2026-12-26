"""Jump landing J1. Refit body, contact, and recovery in cm, +Y up, +Z forward."""
from analyze import *
from scipy.interpolate import PchipInterpolator
def curve(*pairs):
    x,y=zip(*pairs)
    return PchipInterpolator(x,y)
def smooth(v):return np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
def mix(a,b,t):return a+(b-a)*t
def blend(a,b,t):return R.from_rotvec(t*R.from_matrix(b@a.T).as_rotvec()).as_matrix()@a
def turn(axis,x):return R.from_euler(axis,x,degrees=True).as_matrix()
def orient(a,j,r):a[j,:3,:3]=world(a)[parents[j],:3,:3].T@r
def unit(a):return a/np.linalg.norm(a)
def basis(d,p):
    z=unit(d);y=unit(np.cross(z,p));return np.column_stack((np.cross(y,z),y,z))
def smooth_rot(m,sigma):
    q=R.from_matrix(m).as_quat()
    for k in range(1,len(q)):
        if q[k]@q[k-1]<0:q[k]*=-1
    return R.from_quat(gaussian_filter1d(q,sigma,axis=0,mode='nearest')).as_matrix()
def body(v,run,magic):
    p=v.copy()
    t=np.arange(41)
    speed=curve((0,213),(5,183),(12,216),(20,266),(27,312),(31,359),(35,451),(39,520),(40,520))
    z=speed.antiderivative()(t)/50
    z+=(v[-1,0,2,3]-v[0,0,2,3]-z[-1])*smooth((t-4)/33)
    # Target the pelvis rather than assuming it sits on the root during S_JUMP.
    h=curve((0,78.2),(3,75.2),(9,85.6),(14,91.8),(19,93.4),(21,92.9),(25,89.6),(29,91.0),(32,92.4),(36,98.5),(37,99.),(39,97.3),(40,96.67))
    side=CubicSpline([0,4,10,16,21,26,32,36,39,40],[2.6,-1.7,-3.6,-1.6,1.3,3.8,1.3,-.55,-.67,-.5])
    pitch=curve((0,41.8),(2,40.),(6,29.),(12,18.3),(19,15.4),(24,18.7),(30,16.3),(34,14.4),(38,16.4),(40,18.5))
    roll=CubicSpline([0,3,7,12,17,22,25,30,35,39,40],[-8.7,-7.2,-4,-2.5,-.4,1.7,2.7,.7,-.6,-1,-1.2])
    yaw=CubicSpline([0,5,11,16,21,26,32,36,40],[5.9,8,7.2,1.7,-4,-5.7,.7,2,3])
    for j in [0,1,2,3,4,5,6,8,9,10,11,15,16,17,18]:
        m=smooth_rot(v[:,j,:3,:3],1.7)
        for i in range(1,40):
            p[i,j,:3,:3]=blend(v[i,j,:3,:3],m[i],smooth(i/5)*smooth((40-i)/5))
    for i in range(1,40):
        a=p[i]
        a[0,2,3]=v[0,0,2,3]+z[i]
        a[0,0,3]=v[0,0,0,3]
        g=world(a)
        a[0,1,3]+=h(i)-g[1,1,3]
        a[1,:3,3]+=g[0,:3,:3].T@[side(i)-g[1,0,3],0,0]
        g=world(a)
        head=g[6,:3,:3]
        line=g[16,:3,3]-g[9,:3,3]
        diff=np.degrees(np.arctan2(line[2],line[0]))-yaw(i)
        fade=smooth((40-i)/5)
        for j,k in [(2,.46),(3,.34),(4,.2)]:
            orient(a,j,turn('y',diff*k*fade)@world(a)[j,:3,:3])
        for j,k in [(2,.5),(3,.64),(4,1.)]:
            g=world(a);d=g[6,:3,3]-g[1,:3,3]
            px,rz=np.degrees(np.arctan2(d[[2,0]],d[1]))
            orient(a,j,turn('xz',[(pitch(i)-px)*k*fade,(rz-roll(i))*k*fade])@g[j,:3,:3])
        orient(a,6,blend(world(a)[6,:3,:3],head,.66*fade))
    # Transition from balance gesture through left-arm drive into the sprint.
    phase=curve((0,0),(6,2),(12,7),(20,15),(26,20),(32,24),(36,28),(40,32))(t)
    gain=curve((0,0),(5,.12),(12,.42),(20,.74),(26,.77),(32,.86),(37,1.),(40,1.))
    for j in [8,9,10,11,15,16,17,18]:
        sample=RotationSpline(np.arange(33),R.from_matrix(run[:,j,:3,:3]))(phase).as_matrix()
        for i in range(1,40):
            w=gain(i)
            if magic and j>15:w=smooth(i/14)*.76+.24*smooth((i-24)/12)
            p[i,j,:3,:3]=blend(p[i,j,:3,:3],sample[i],w)
    for b in [8,9,10,11,15,16,17,18]:
        track=p[:,b,:3,:3]
        eased=smooth_rot(track,1.4)
        for i in range(1,40):
            track[i]=blend(track[i],eased[i],smooth(i/4)*smooth((40-i)/4))
    for i in range(1,19):
        # Keep the forearm clear of the rising knee.
        outward=(5 if magic else 13)*np.sin(i*np.pi/19)**2
        orient(p[i],16,turn('z',outward)@world(p[i])[16,:3,:3])
    return p
def ik(a,initial,j,ank,rot,i):
    g=world(a)
    h=g[j-2,:3,3]
    H,K,A=initial[j-2:j+1,:3,3]
    # The knee is a hinge rotating about its local Y axis. Preserve the
    # incoming pole then point it forwards with a small outward bias.
    old=unit(K-H-unit(A-H)*(unit(A-H)@(K-H)))
    pole=mix(old,np.array([-.071 if j==28 else .071,0.,1.]),smooth(i/10))
    upper,lower=a[j-1:j+1,:3,3]
    d=ank-h
    dist=min(np.linalg.norm(d),np.linalg.norm(upper)+np.linalg.norm(lower)-.055)
    knee=np.degrees(np.arccos(np.clip((dist**2-upper@upper-lower@lower)/(2*np.linalg.norm(upper)*np.linalg.norm(lower)),-1.,1.)))
    bend=turn('y',knee)
    orient(a,j-2,basis(d,pole)@basis(upper+bend@lower,upper).T)
    a[j-1,:3,:3]=bend
    orient(a,j,rot)
def sole(j):return pos[(ni==j)&(ws>.98)]
def feet(p,v):
    start=world(v[0])
    for j in [28,32]:
        init=start[j,:3,:3];ank0=start[j,:3,3]
        pts=sole(j)
        if j==28:
            end=28
            ph=curve((0,0),(6,1.3),(10,3),(13,7),(16,16),(18,28),(21,49),(25,76),(28,78))
            toe=pts[(pts@(turn('x',21)@init)[1]).argmin()]
            anchor=ank0+init@toe
            clearance=curve((0,0),(1,.11),(17,.12),(18,.95),(21,8.2),(25,23.5),(28,25.5))
            swing=CubicSpline([16,17,19,22,25,28],[0,0,-1.,-3.,10.,37.])
        else:
            end=32
            ph=curve((0,0),(3,3),(8,15),(11,18),(16,-4),(19,-14),(21,-9),(23,-2),(25,0),(27,.6),(30,5),(32,16))
            clearance=curve((0,.19),(1,.8),(4,4),(9,10.5),(13,12.6),(17,7.1),(19,2.4),(21,.12),(32,.12))
            flat=turn('y',5.)@np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
            heel=pts[(pts@(turn('x',-9)@flat)[1]).argmin()]
            toe=pts[(pts@(turn('x',12)@flat)[1]).argmin()]
            anchor=np.array([11.,0.,119.])
            swing=curve((0,ank0[2]),(3,20.5),(7,29),(11,50),(15,83),(19,111),(21,(anchor+flat@heel-turn('x',-9)@flat@heel)[2]))
        for i in range(1,end+1):
            if j==28:
                rot=turn('x',ph(i))@init
                target=anchor-rot@toe
                if i>=17:
                    target[2]+=swing(i)
                    target[0]=mix(target[0],-10.,smooth((i-17)/10))
                    rot=blend(rot,turn('x',ph(i)-3)@turn('y',-3)@np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]]),smooth((i-17)/10))
            else:
                rot=turn('x',ph(i))@blend(init,flat,smooth(i/17))
                pivot=heel if i<=25 else toe
                target=anchor+flat@pivot-rot@pivot
                if i<21:
                    target[0]=mix(ank0[0],target[0],smooth(i/20))
                    target[2]=swing(i)
            target[1]=clearance(i)-min(pts@rot[1])
            ik(p[i],start,j,target,rot,i)
        if j==32:
            # Toe-off and recovery, avoiding a backward pull at release.
            for i,z,y,ang in [(33,126.1,23.9,25),(34,127.6,31.8,38),(35,129.8,43.5,53),(36,135.2,55.8,70)]:
                ik(p[i],start,j,np.array([11.-.27*(i-32),y,z]),turn('x',ang)@flat,i)
        for b in range(j-2,j+1):
            keys=([26,27,28,31,34,37,38,39,40] if j==28 else [30,31,32,33,34,35,36,37,38,39,40])
            m=RotationSpline(keys,R.from_matrix(p[keys,b,:3,:3]))(np.arange(end+1,40)).as_matrix()
            p[end+1:40,b,:3,:3]=m
    for b in (26,27,28,29,30,31,32,33):
        a,bend=(20,39) if b<30 else (33,39)
        track=p[:,b,:3,:3]
        eased=smooth_rot(track,1.22 if b<30 else 1.07)
        for i in range(a,bend+1):
            track[i]=blend(track[i],eased[i],smooth((i-a+1)/3)*smooth((40-i)/2.6))
    return p
def make(i):
    v=original(i)
    p=feet(body(v,original(i+2),i==2),v)
    p[[0,-1]]=v[[0,-1]]
    return p
