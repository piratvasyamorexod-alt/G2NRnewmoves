import numpy as np, struct, os
from scipy.spatial.transform import Rotation as R,Slerp
rig=np.load(os.environ.get('G2NR_RIG','ref/r1-final/scene/rig_and_tracks.npz'),allow_pickle=False)
P=rig['parents']; B=rig['bind']; W=rig['weights']; V=rig['vertices']; VI=rig['vertex_indices']; NI=rig['bone_indices']
assert list(P[26:34])==[1,26,27,28,1,30,31,32] and len(P)==34
LEGS=[(26,27,28),(30,31,32)]
IDS=[np.unique(VI[(NI==j)&(W>.99)]) for _,_,j in LEGS]
def fk(m):
    a=np.empty_like(m)
    for j,p in enumerate(P):a[...,j,:,:]=m[...,j,:,:] if p<0 else a[...,p,:,:]@m[...,j,:,:]
    return a
bind=fk(B);local=np.einsum('wij,wj->wi',bind[NI,:3,:3].transpose(0,2,1),V[VI]-bind[NI,:3,3])
def skin(m):
    g=fk(m)
    p=np.einsum('twij,wj->twi',g[:,NI,:3,:3],local)+g[:,:,:3,3][:,NI]
    out=np.zeros((len(m),len(V),3))
    for i,j in enumerate(VI):out[:,j]+=p[:,i]*W[i]
    return out
def interp(m):
    key=np.arange(len(m)); t=np.arange((len(m)-1)*16+1)/16
    z=np.repeat(np.eye(4)[None,None],len(t),axis=0).repeat(34,axis=1)
    for j in range(34):
        z[:,j,:3,:3]=Slerp(key,R.from_matrix(m[:,j,:3,:3]))(t).as_matrix()
        for k in range(3):z[:,j,k,3]=np.interp(t,key,m[:,j,k,3])
    return z
def parse(b):
    pos=0;z={}
    while pos<len(b):
        tag,n=struct.unpack_from('<HI',b,pos)
        assert tag not in z and pos+6+n<=len(b)
        z[tag]=(pos+6,n);pos+=n+6
    assert pos==len(b)
    h,n=z[0xa020];idx=b.index(b'\n',h+2,h+n)+1
    _,nf,nn,fps,fs,mins,step=struct.unpack_from('<III4f',b,idx)
    off,n=z[0xa090]
    assert nn==34 and fps==fs==50 and struct.unpack_from('<I',b,off)[0]==0xc63488c2
    nodes=np.frombuffer(b,dtype='<u4',offset=off+4,count=nn)
    assert np.array_equal(nodes,np.arange(34)) and n==4+nn*4+nf*nn*12
    start=off+4+4*nn
    c=np.frombuffer(b,dtype='<u2',offset=start,count=nf*nn*6).reshape(nf,nn,6)
    box=np.array(struct.unpack_from('<6f',b,idx+28)).reshape(2,3)
    return c,idx+28,start,box,mins,step
def decode(b):
    c,_,_,_,mins,step=parse(b)
    xyz=(c[:,:,:3].astype(float)-32767)*2.1/65535.
    q=np.concatenate([xyz,np.sqrt(np.clip(1-np.sum(xyz*xyz,axis=-1),0,1))[...,None]],axis=-1)
    m=np.repeat(B[None],len(c),axis=0)
    m[:,:,:3,:3]=R.from_quat(q.reshape(-1,4)).as_matrix().reshape(len(c),34,3,3).transpose(0,1,3,2)
    m[:,:,:3,3]=c[:,:,3:]*step+mins
    return m
def quint(x):
    u=np.clip(x,0.,1.);return u**3*(10+u*(-15+6*u))
def unit(x):return x/max(1e-10,np.linalg.norm(x))
def align(a,b):
    a,b=unit(a),unit(b);v=np.cross(a,b);n=np.linalg.norm(v);d=np.clip(a@b,-1,1)
    if n<1e-10:
        return np.eye(3) if d>=0 else R.from_rotvec(np.pi*unit(np.cross(a,[0,1,0] if abs(a[1])<.9 else [1,0,0]))).as_matrix()
    return R.from_rotvec(v/n*np.arctan2(n,d)).as_matrix()
def set_world(m,j,r):
    g=fk(m);m[j,:3,:3]=g[P[j],:3,:3].T@r
def leg_ik(m,side,goal,rotation):
    h,k,j=LEGS[side]
    g=fk(m);hip,knee,ank=g[[h,k,j],:3,3];l1=np.linalg.norm(knee-hip);l2=np.linalg.norm(ank-knee)
    d=goal-hip;ln=np.linalg.norm(d);u=unit(d)
    l=np.clip(ln,abs(l1-l2)+.04,l1+l2-.08)
    pole=knee-hip-u*((knee-hip)@u);pole=unit(pole)
    a=(l1*l1-l2*l2+l*l)/(2*l)
    nk=hip+u*a+pole*np.sqrt(max(0,l1*l1-a*a))
    set_world(m,h,align(knee-hip,nk-hip)@g[h,:3,:3])
    g=fk(m)
    set_world(m,k,align(g[j,:3,3]-g[k,:3,3],hip+u*l-g[k,:3,3])@g[k,:3,:3])
    set_world(m,j,rotation)
    return float(np.linalg.norm(goal-fk(m)[j,:3,3]))
