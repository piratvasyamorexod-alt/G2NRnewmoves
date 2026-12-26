"""One step from the native S_WALK pose and one step back to it."""
from motion import *
from scipy.interpolate import CubicHermiteSpline
def relative(a):
    p=a.copy()
    p[0,[0,2],3]=0
    return p
def contact(rots,j,ank):
    # Transport the shoe without translating the loaded point on the bed.
    v=feet[j]
    positions=np.einsum('tij,kj->tki',rots,v)
    mid=(positions[:-1]+positions[1:])*.5
    k=mid[:,:,1].argmin(1)
    drift=-np.diff(positions,axis=0)[np.arange(len(k)),k]
    tr=ank+np.vstack((np.zeros(3),np.cumsum(drift,axis=0)))
    tr[:,1]=.105-positions[:,:,1].min(1)
    return tr
def transition(loop,entry):
    v=original(3 if entry else 2)
    a=relative(v[0] if entry else loop[0])
    b=relative(loop[0] if entry else v[-1])
    n=len(v)-1
    t=np.arange(n+1);u=t/n
    ga,gb=world(a),world(b)
    j=int(entry);ft=28+j*4
    start=ga[ft,:3,:3];end=gb[ft,:3,:3]
    # Stand on the right while stepping in. Brake on the left on exit.
    if entry:
        # Replicate the terminal roll of the loop, including its angular rate.
        gloop=world(loop)
        rots=[interp_rot(start,gloop[max(25,N-n+k),ft,:3,:3],ramp(k/5)) for k in t]
    else:
        rots=[turn('x',-3.6*ramp(k/4)*(1-ramp((k-16)/5)))@interp_rot(start,end,ramp(k/5)) for k in t]
    rots=np.array(rots)
    support=contact(rots,j,ga[ft,:3,3])
    travel=support[-1,2]-gb[ft,2,3]
    support[:,0]+=ramp(u)*(gb[ft,0,3]-support[-1,0])
    dx1=loop[1,0,2,3]-loop[0,0,2,3]
    dx0=loop[-1,0,2,3]-loop[-2,0,2,3]
    rate=dx0 if entry else dx1
    if entry:
        speed=PchipInterpolator([0,5,11,18,23,24],[.2,.65,2.,3.55,rate,rate])
    else:
        speed=PchipInterpolator([0,1,6,12,17,21],[rate,rate,2.77,1.25,.4,0])
    z=speed.antiderivative()(t)
    z+=(travel-z[-1])*ramp((t-1)/(n-2))
    h0,h1=a[0,1,3],b[0,1,3]
    if entry:
        height=CubicHermiteSpline([0,6,13,19,n],[h0,96.3,93,89.9,h1],[0,-.34,-.53,-.63,-.43])(t)
    else:
        height=CubicHermiteSpline([0,4,10,16,n],[h0,86.6,92.,96.2,h1],[-.43,.44,.88,.52,0])(t)
    seq=[]
    for i in t:
        if entry:
            w=ramp((i-1)/23)
            phase=-(n-i)*ramp((i-4)/18)
        else:
            w=1-ramp(i/n)
            phase=i*(1-ramp(i/24)*.67)
        f=int(np.floor(phase))
        ref0,ref1=loop[f%N],loop[(f+1)%N]
        dry=a if entry else b
        p=dry.copy()
        p[:,:3,3]+=w*((ref0[:,:3,3]*(1-phase+f)+ref1[:,:3,3]*(phase-f))-p[:,:3,3])
        for bone in range(34):
            x=interp_rot(ref0[bone,:3,:3],ref1[bone,:3,:3],phase-f)
            p[bone,:3,:3]=interp_rot(p[bone,:3,:3],x,w)
        p[0,:3,3]=[0.,height[i],z[i]]
        seq.append(p)
    seq=np.array(seq)
    seq[0]=a;seq[n]=b;seq[n,0,2,3]=travel
    for side in [0,1]:
        th=26+side*4;ft=th+2;toe=th+3
        A=ga[ft,:3,3].copy();B=gb[ft,:3,3].copy();B[2]+=travel
        rA=ga[ft,:3,:3];rB=gb[ft,:3,:3]
        if side!=j and not entry:
            srot=world(loop[1])[ft,:3,:3]
            rvel=R.from_matrix(srot@rA.T).as_rotvec()
        for i in range(1,n):
            p=seq[i];ref=world(p)
            if side==j:
                target=support[i].copy()
                rot=rots[i]
            else:
                if entry:
                    v=ramp((i-2)/(n-2))
                    rot=turn('x',7*np.sin(np.pi*v)**2)@interp_rot(rA,rB,v)
                    lift=11.2*np.sin(np.pi*(i-1)/(n-1))**2
                else:
                    v=ramp(i/17.)
                    rot=interp_rot(R.from_rotvec(i*rvel).as_matrix()@rA,rB,ramp(i/15))
                    lift=11.4*np.sin(np.pi*min(i/17.,1))**2
                target=A+v*(B-A)
                target[1]=.105+lift-min(feet[side]@rot[1])
            # Keep both immutable dry registration poses. Spread their existing
            # sole offset over a few samples to avoid a sudden knee pop.
            dry=ga if entry else gb
            offset=dry[ft,1,3]+min(feet[side]@dry[ft,1,:3])-.105
            target[1]+=offset*(1-ramp((i if entry else n-i)/3.3))
            poleA=pole(ga,th,th+1,ft)
            poleB=pole(gb,th,th+1,ft)
            kp=unit(poleA*(1-ramp(u[i]))+poleB*ramp(u[i]))
            solve(p,th,th+1,ft,toe,target+rot@p[toe,:3,3],rot,kp,ref)
    return seq
