"""Re-author the medium fall using only the supplied V5 and sprint data.
Centimetres, +Y up, +Z forwards. Contact indices are zero-based.
"""
from mesh import *
from scipy.interpolate import PchipInterpolator as Curve, CubicSpline
from scipy.spatial.transform import Slerp,RotationSpline
from scipy.ndimage import gaussian_filter1d
root=reference.parent
native=root/'native'
names,parents,bind,_,_,_,crc=load_mdh(native/'G2NR_SPRINT_FALL.MDH')
assert crc==0xc63488c2
def decode(path):
    a=load_man(path)
    assert a['cs']==crc
    seq=np.tile(bind,(a['frames'],1,1,1))
    seq[:,a['nodes']]=a['local']
    seq[:,:,:3,:3]=seq[:,:,:3,:3].swapaxes(-1,-2)
    return seq
def world(p):return global_mats(p,parents)
def unit(v):return v/np.linalg.norm(v)
def between(a,b):
    a,b=unit(a),unit(b)
    v=np.cross(a,b)
    return R.from_rotvec(v*np.arctan2(np.linalg.norm(v),a@b)/max(1e-10,np.linalg.norm(v))).as_matrix()
def turn(axis,x):return R.from_euler(axis,x,degrees=True).as_matrix()
def orient(p,j,m):p[j,:3,:3]=world(p)[parents[j],:3,:3].T@m
def blend(a,b,t):return (R.from_rotvec(t*R.from_matrix(b@a.T).as_rotvec()).as_matrix()@a)
def ramp(t):
    x=np.clip(t,0.,1.);return x*x*(3-2*x)
def curve(*pairs):
    x,y=zip(*pairs)
    return Curve(x,y)
def unpack(mode):
    base='G2NR_SPRINT_'+('M' if mode else '')+'FALL'
    f=base+'-T_FALLDN_2_RUNL.MAN'
    run=decode(native/('G2NR_SPRINT-S_'+('MAG' if mode else '')+'RUNL.MAN'))
    return f,decode(reference/f),run
def smooth(p,keys,width):
    for j in keys:
        q=R.from_matrix(p[:,j,:3,:3]).as_quat()
        for i in range(1,len(q)):
            if q[i]@q[i-1]<0:q[i]*=-1
        q=gaussian_filter1d(q,width,axis=0,mode='nearest')
        p[:,j,:3,:3]=R.from_quat(q).as_matrix()
def body(v):
    p=v.copy()
    smooth(p,range(26),1.9)
    # Integrate velocity. Adjust the centre of the curve to preserve travel
    # and keep the last two intervals at sprint speed.
    speed=curve((0,310),(3,270),(9,135),(16,150),(24,178),(32,225),(36,279),(41,395),(46,520),(48,520))
    z=speed.antiderivative()(np.arange(49))/50
    z+=(v[-1,0,2,3]-v[0,0,2,3]-z[-1])*ramp((np.arange(49)-4)/39)
    height=curve((0,v[0,0,1,3]),(3,92.4),(7,81.9),(14,90.6),(18,87.7),(24,92.8),(28,90.7),(34,94.6),(38,91.),(41,93.2),(45,99.1),(47,v[47,0,1,3]),(48,v[48,0,1,3]))
    side=CubicSpline([0,5,10,15,20,25,30,35,39,45,48],[.5,-2.5,-4.4,-.9,3.8,.4,-2.5,.1,1.9,0.,-.5])
    pitch=curve((0,15.2),(3,18.3),(8,23.),(15,16.9),(19,18.8),(25,15.6),(30,17.1),(36,15.3),(40,16.4),(44,15.3),(48,18.5))
    roll=CubicSpline([0,7,14,19,25,30,36,39,45,48],[-.9,-2.7,-.7,1.9,.2,-1.5,.2,1.3,-.6,-1.2])
    yaw=CubicSpline([0,6,15,26,36,43,48],[2.7,6,-5.8,6.8,-6.5,.7,3.])
    # Match the sprint's alternating arm swing progressively. Keep the
    # magic hand on its original aiming track instead of swinging it.
    for i in range(1,48):
        a=p[i]
        a[0,:3,3]=[v[0,0,0,3],height(i),v[0,0,2,3]+z[i]]
        w=ramp(i/5)*(1-ramp((i-41)/7))
        for j in range(26):
            a[j,:3,:3]=blend(v[i,j,:3,:3],a[j,:3,:3],w)
        g=world(a)
        a[1,:3,3]+=g[0,:3,:3].T@(np.array([side(i)-g[1,0,3],0,0])*w)
        g=world(a)
        line=g[16,:3,3]-g[9,:3,3]
        diff=np.degrees(np.arctan2(line[2],line[0]))-yaw(i)
        head=g[6,:3,:3]
        for j,k in [(2,.45),(3,.33),(4,.22)]:
            orient(a,j,turn('y',w*diff*k)@world(a)[j,:3,:3])
        for j,k in [(2,.55),(3,.85),(4,.75)]:
            g=world(a);d=g[6,:3,3]-g[1,:3,3]
            px,rz=np.degrees(np.arctan2(d[[2,0]],d[1]))
            orient(a,j,turn('xz',[(pitch(i)-px)*w*k,(rz-roll(i))*w*k])@g[j,:3,:3])
        orient(a,6,blend(world(a)[6,:3,:3],head,.66*w))
    return p
def arm_motion(p,run,magic):
    key=[0,3,7,11,15,20,26,31,36,42,48]
    phase=[0,1,5,10,16,24,32,40,48,56,64]
    u=curve(*zip(key,phase))(np.arange(49))
    gain=curve((0,0),(6,.13),(14,.60),(23,.73),(33,.88),(44,1.),(48,1.))
    for j in [8,9,10,11,15,16,17,18]:
        sample=RotationSpline(np.arange(65),R.from_matrix(run[np.arange(65)%32,j,:3,:3]))(u).as_matrix()
        for i in range(1,48):
            scale=gain(i)
            if magic and j>=15:scale*=.23+.77*ramp((i-33)/13)
            p[i,j,:3,:3]=blend(p[i,j,:3,:3],sample[i],scale)
    return p
def pole(g,th):
    h,k,a=g[th:th+3,:3,3];d=unit(a-h)
    return unit(k-h-d*(d@(k-h)))
def solve(p,j,toe,foot,ref,initial,i):
    th=26+4*j;cl=th+1;ft=th+2
    hip=world(p)[th,:3,3]
    target=toe-foot@p[ft+1,:3,3]
    la,lb=np.linalg.norm(p[[cl,ft],:3,3],axis=1)
    d=unit(target-hip);dist=min(la+lb-.1,np.linalg.norm(target-hip))
    f=ramp(i/7)
    polevec=(1-f)*pole(initial,th)+f*np.array([.055*(2*j-1),0.,1.])
    bend=unit(polevec-d*(d@polevec))
    proj=(la*la+dist*dist-lb*lb)/(2*dist)
    knee=d*proj+bend*np.sqrt(max(0.,la*la-proj*proj))
    for bone,vec in [(th,knee),(cl,d*dist-knee)]:
        rr=ref[bone,:3,:3]
        orient(p,bone,between(rr@p[bone+1,:3,3],vec)@rr)
    orient(p,ft,foot)
def legs(p,v):
    # Horizontal anchors are fixed in the world while loaded. Toe roll
    # follows the sole vertices of ARMOR_LEATHER_L rather than the bone height.
    initial=world(p[0]);g=world(p)
    for j in range(2):
        th=26+4*j;ft=th+2;toe=th+3
        first=initial[toe,:3,3]
        sole=[skin(initial)[foot_groups[j],1].min()]
        if j==0:
            end=34
            x=curve((0,first[0]),(3,-16),(14,-16),(26,-11),(34,-11))
            z=curve((0,first[2]),(3,31),(14,31),(26,125),(34,125))
            y=curve((0,sole[0]),(3,.16),(14,.16),(20,13.2),(26,.16),(33,.16),(34,1.2))
            pitch=curve((0,18.9),(3,12),(7,2),(9,0),(14,24),(17,35),(22,7),(26,-3),(28,0),(31,0),(34,18))
        else:
            end=40
            x=curve((0,first[0]),(16,13.5),(24,13.5),(36,10),(41,10))
            z=curve((0,first[2]),(16,87),(24,87),(36,150),(41,150))
            y=curve((0,sole[0]),(7,15),(16,.16),(24,.16),(30,15),(36,.16),(41,.16))
            pitch=curve((0,10.),(6,23),(16,-4),(18,0),(21,0),(24,14),(28,34),(32,10),(36,0),(38,3),(40,16))
        flat=turn('y',(2*j-1)*7.)@np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
        for i in range(1,end+1):
            rot=blend(initial[ft,:3,:3],turn('x',pitch(i))@flat,ramp(i/(4+j*5)))
            target=np.array([x(i),1.,z(i)])
            for _ in range(3):
                solve(p[i],j,target,rot,g[i],initial,i)
                target[1]+=y(i)-skin(world(p[i]))[foot_groups[j],1].min()
        # In free flight, blend in joint space towards the approved sprint.
        # This avoids re-solving an almost straight leg at the exit.
        if j==0:
            times=[32,33,34,37,40,43,45,46,47,48]
            refs=[32,33,34,37,40,43,45,46,47,48]
        else:
            times=[39,40,42,44,46,47,48]
            refs=[39,40,42,44,46,47,48]
        for bone in range(th,ft+1):
            vals=[p[t,bone,:3,:3] if t<=end else v[r,bone,:3,:3] for t,r in zip(times,refs)]
            if j in (0,1):
                keys=([(3,27,94,55),(4,46,96,35),(5,42,49,-12)] if j==0 else
                      [(2,-17,47,44),(3,-21,62,77)])
                for k,thigh,knee,ankle in keys:
                    a=times[k]
                    if bone==th:
                        direction=turn('x',-thigh)@np.array([.035*(2*j-1),-1.,0.])
                        gg=world(v[a])
                        goal=between(gg[th,:3,:3]@v[a,th+1,:3,3],direction)@gg[th,:3,:3]
                        vals[k]=world(p[a])[parents[th],:3,:3].T@goal
                    elif bone==th+1:
                        vals[k]=turn('y',knee)
                    else:
                        rr=turn('x',ankle)@flat
                        vals[k]=world(p[a])[th+1,:3,:3].T@rr
            p[end+1:48,bone,:3,:3]=RotationSpline(times,R.from_matrix(np.array(vals)))(np.arange(end+1,48)).as_matrix()
    return p
def make(mode):
    f,v,run=unpack(mode)
    p=legs(arm_motion(body(v),run,mode),v)
    p[[0,48]]=v[[0,48]]
    return p
