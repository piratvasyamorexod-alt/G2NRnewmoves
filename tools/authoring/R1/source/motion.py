"""Refine boot paths in world space with a two-segment IK chain. +Y up, +Z forward, cm."""
from analyze import *
from scipy.optimize import brentq
norm=np.linalg.norm
def unit(a): return a/norm(a)
def turn(deg):return R.from_euler('x',deg,degrees=True).as_matrix()
def between(a,b):
    v=np.cross(unit(a),unit(b))
    q=np.r_[v,1.+np.dot(unit(a),unit(b))]
    return R.from_quat(q).as_matrix()
def rigid(j):return pos[(ni==j)&(ws>.98)]
def solve(p,g,j,target,rot):
    hip,knee,ank=g[j-2:j+1,:3,3]
    a,b=knee-hip,ank-knee
    axis=unit(target-hip)
    length=min(norm(target-hip),norm(a)+norm(b)-.04)
    along=(a@a-b@b+length**2)/(2*length)
    # Preserve the source lateral knee offset when the flexion angle changes.
    off=np.sqrt(max(0.,a@a-along**2))
    lateral=unit(np.cross([0,0,1.],axis))
    forward=unit(np.cross(axis,lateral))
    side=np.clip(a@lateral/max(.01,off),-.5,.5)
    pole=forward*np.sqrt(1.-side**2)+lateral*side
    A=axis*along+pole*np.sqrt(max(0.,a@a-along**2))
    B=axis*length-A
    T=between(a,A)@g[j-2,:3,:3]
    S=between(b,B)@g[j-1,:3,:3]
    p[j-2:j+1,:3,:3]=[g[1,:3,:3].T@T,T.T@S,S.T@rot]
def hit(g,j):
    r=g[j,:3,:3]; v=rigid(j)
    def height(deg):return v@(turn(deg)@r)[1]
    flat=brentq(lambda d:height(d)[v[:,2]<0].min()-height(d)[v[:,2]>0].min(),20,65)
    heel=v[height(0).argmin()]
    ball=v[height(flat+3).argmin()]
    contact=g[j,:3,3]+r@heel
    toe=contact+turn(flat)@r@(ball-heel)
    return r,v,flat,heel,ball,contact,toe
def rollout(p):
    g=world(p)
    for start,j in [(0,28),(16,32)]:
        r,v,flat,heel,ball,c,u=hit(g[start],j)
        for t,deg in enumerate([0,12,26,39,flat,flat+1,flat+3,flat+7,flat+12,flat+19,flat+30,flat+46,flat+66],0):
            if t==0:continue
            f=start+t
            rot=turn(deg)@r
            target=c-rot@heel if t<=4 else u-rot@ball
            target[1]=.055-min(v@rot[1])
            target[2]+=[0,2.35,2.1,1.5,1.05,1.,1.,1.,1.,1.,1.,1.,1.][t]
            if t>=10:
                target[1]+=[.62,10.,26.][t-10]
                target[2]=[53.2,54.1,59.7][t-10]+g[start,0,2,3]
            solve(p[f],g[f],j,target,rot)
        # Limit the change in angular speed during recovery, outside plant and seam.
        for b in range(j-2,j+1):
            order=(np.arange(32)+start)%32
            mats=p[order,b,:3,:3]
            for a,l,sig in [(10,15,.68),(17,29,1.15),(30,30,.97),(31,31,.65)]:
                smooth=gaussian_filter1d(mats,sig,axis=0,mode='wrap')
                p[order[a:l+1],b,:3,:3]=R.from_matrix(smooth[a:l+1]).as_matrix()
    return p
def accelerate(p):
    g=world(p)
    j=28
    v=rigid(j)
    for t in range(1,16):
        a=t/16
        rot=turn(14*np.sin(np.pi*a)**2)@g[t,j,:3,:3]
        target=g[t,j,:3,3].copy()
        target[1]=.055-min(v@rot[1])+[0,.18,.78,2,4,6.6,9,11.3,12.4,12.3,11.2,9.3,7,4.7,2.85,1.5][t]
        target[2]=g[0,j,2,3]+(g[-1,j,2,3]-g[0,j,2,3])*(a*a*(3-2*a))+6.2*16*a*a*(a-1)
        solve(p[t],g[t],j,target,rot)
    j=32
    v=rigid(j);r=g[0,j,:3,:3]
    toe=v[(v@(turn(10)@r)[1]).argmin()]
    c=g[0,j,:3,3]+r@toe
    for t,deg in enumerate([0,0,0,.3,.8,1.6,2.8,4.4,6.6,10,16,27]):
        if not t:continue
        rot=turn(deg)@r
        target=c-rot@toe
        target[1]=.055-min(v@rot[1])
        solve(p[t],g[t],j,target,rot)
    link=np.concatenate([p,rollout(original(1))[1:2]])
    for b in range(30,33):
        key=[9,10,11,16,17]
        p[12:16,b,:3,:3]=RotationSpline(key,R.from_matrix(link[key,b,:3,:3]))([12,13,14,15]).as_matrix()
    return p
