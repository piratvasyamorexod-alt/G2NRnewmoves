#!/usr/bin/env python3
"""R1H seven R1-only transition exits. Native binary data in/out; no game scripts.
Usage: python adapt_h.py --base .../assets/animations --target .../native --tracks .../scene/rig_and_tracks.npz --out .../native [--clearance .../clearance.so]
Preserves all chunks except A020 bounds and selected A090 rotations/pelvis translations in the final 16 keys.
"""
import argparse,ctypes,hashlib,json,struct
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R,Slerp
from numpy.ctypeslib import ndpointer

A=argparse.ArgumentParser()
for v in ('base','target','tracks','out'):
    A.add_argument('--'+v,required=True,type=Path)
A.add_argument('--clearance',type=Path)
A.add_argument('--dry',action='store_true')
args=A.parse_args()
rig=np.load(args.tracks,allow_pickle=False)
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
def quantize(mat):
    q=R.from_matrix(mat.T).as_quat(canonical=True); scale=65535/2.1
    raw=np.rint(q[:3]*scale)
    if abs(q[3])>.19:return np.clip(raw+32767,0,65535).astype('<u2')
    i,j,k=np.argsort(abs(q[:3]));d=np.arange(-15,16)
    x,y=np.meshgrid(raw[i]+d,raw[j]+d)
    z=np.rint(np.sign(q[k])*np.sqrt(np.maximum(0,(1-q[3]**2)*scale**2-x*x-y*y)))
    vals=np.stack([x,y,z],axis=-1).reshape(-1,3)[:,np.argsort([i,j,k])]
    pos=np.vstack([raw,vals])/scale;r2=(pos**2).sum(1)
    score=((pos-q[:3])**2).sum(1)+(np.sqrt(np.maximum(0,1-r2))-q[3])**2
    score[r2>1]=10
    return np.clip(np.rint(pos[score.argmin()]*scale)+32767,0,65535).astype('<u2')
def pack(original,m,new,targ,start):
    b=bytearray(original)
    c,boxoff,_,oldbox,mins,step=parse(b)
    target=decode(targ);tc,*_=parse(targ);old=c.copy()
    rot=np.max(abs(m[:,:,:3,:3]-new[:,:,:3,:3]),axis=(2,3))>1.e-10
    assert not rot[:start+1].any() and not rot[:,0].any()
    assert np.array_equal(new[:start+1],m[:start+1])
    for i,j in zip(*np.where(rot)):
        c[i,j,:3]=quantize(new[i,j,:3,:3])
    c[-2,1:,:3]=tc[31,1:,:3]
    c[-1,1:,:3]=tc[0,1:,:3]
    pos=np.rint((new[start+1:,1,:3,3]-mins)/step)
    assert pos.min()>=0 and pos.max()<=65535
    c[start+1:,1,3:]=pos.astype('<u2')
    assert np.array_equal(old[:,:,3:][:,np.arange(34)!=1],c[:,:,3:][:,np.arange(34)!=1])
    assert np.array_equal(old[:,0],c[:,0]) and np.array_equal(old[:start+1],c[:start+1])
    d=decode(b);s=interp(d);pts=skin(s)-s[:,0,None,:3,3]
    # Expand only; do not shrink original renderer bounds. The interpolated
    # geometry is included, not just stored keys.
    box=np.array([np.minimum(oldbox[0],pts.min((0,1))-.01),np.maximum(oldbox[1],pts.max((0,1))+.01)])
    struct.pack_into('<6f',b,boxoff,*box.flat)
    _,_,dataoff,*_=parse(b)
    assert b[:boxoff]==original[:boxoff] and b[boxoff+24:dataoff]==original[boxoff+24:dataoff]
    assert len(b)==len(original) and np.array_equal(c[-2,1:,:3],tc[31,1:,:3]) and np.array_equal(c[-1,1:,:3],tc[0,1:,:3])
    return bytes(b),d,box
def rotstep(m):
    dq=m[1:,:,:3,:3]@m[:-1,:,:3,:3].transpose(0,1,3,2)
    return R.from_matrix(dq.reshape(-1,3,3)).as_rotvec().reshape(-1,34,3)*180/np.pi
def metric(m,m0,newrun,start):
    s=interp(m);s0=interp(m0);vm=skin(s);vo=skin(s0);kf=start*16
    floors=[float(vm[:,:,1].min()*10),float(vm[kf:,:,1].min()*10)]
    oldfloors=[float(vo[:,:,1].min()*10),float(vo[kf:,:,1].min()*10)]
    contacts=[]
    for side,ix in enumerate(IDS):
        z0=vo[:,ix];z=vm[:,ix];c=z0[:,:,1].min(1)<.45
        starts=np.where(c & ~np.r_[False,c[:-1]])[0]
        for i in starts:
            j=i
            while j+1<len(c) and c[j+1]:j+=1
            if j<kf or j-i<16:continue
            def slip(x):
                x=x[i:j+1]
                ind=(x[:-1,:,1]+x[1:,:,1]).argmin(1)
                dt=np.diff(x,axis=0)[np.arange(j-i),ind][:,::2]
                return float(np.linalg.norm(dt.cumsum(0),axis=-1).max()*10)
            contacts.append(dict(side=side,from_key=float(i/16),to_key=float(j/16),old_mm=slip(z0),new_mm=slip(z),min_floor_old_mm=float(z0[i:j+1,:,1].min()*10),min_floor_new_mm=float(z[i:j+1,:,1].min()*10),max_world_sole_delta_mm=float(np.linalg.norm(z[i:j+1]-z0[i:j+1],axis=2).max()*10)))
    u=m[-1].copy();t=newrun[0].copy()
    u[0,:3,3]=t[0,:3,3]
    seam_mm=float(np.linalg.norm(fk(u)[:,:3,3]-fk(t)[:,:3,3],axis=1).max()*10)
    ang=float(np.rad2deg((R.from_matrix(u[1:,:3,:3]).inv()*R.from_matrix(t[1:,:3,:3])).magnitude().max()))
    # Seam second-order of rotations relative to root, in degrees per 20ms-step.
    seq=np.concatenate([m[-4:],newrun[1:3]],axis=0)
    v=rotstep(seq)
    targetv=rotstep(newrun[np.array([29,30,31,32,1,2])])
    seam_err=float(np.max(np.linalg.norm(v[2]-targetv[2],axis=1))) # last penultimate -> endpoint
    seam_step_jump=float(np.max(np.linalg.norm(v[3]-v[2],axis=1)))
    oldv=rotstep(m0)[start:]; nv=rotstep(m)[start:]
    def peaks(v,bones):
        return [float(np.linalg.norm(v[:,bones],axis=2).max()),float(np.linalg.norm(np.diff(v[:,bones],axis=0),axis=2).max())]
    return dict(floors_old_mm=oldfloors,floors_new_mm=floors,contacts=contacts,seam_pos_mm=seam_mm,seam_rot_deg=ang,seam_last_interval_error_deg=seam_err,seam_step_jump_deg=seam_step_jump,
                old_leg_steps=peaks(oldv,list(range(26,34))),new_leg_steps=peaks(nv,list(range(26,34))),old_upper_steps=peaks(oldv,list(range(1,26))),new_upper_steps=peaks(nv,list(range(1,26))))
def adapt(f):
    orig=f.read_bytes();m0=decode(orig);m=m0.copy()
    magic='MAGRUN' in f.name or '_MFALL-' in f.name
    target='G2NR_SPRINT-S_'+('MAGRUNL' if magic else 'RUNL')+'.MAN'
    o=decode((args.base/target).read_bytes());tar=(args.target/target).read_bytes();n=decode(tar)
    assert len(o)==len(n)==33
    last=len(m)-1;start=max(1,last-16)
    # V6 has an inherited brief inter-leg crossing around its grounded
    # transfer. Freeze lower body through that window (including adjacent
    # sample) so no new intersection is introduced by this rebase.
    lower_start=(last-7) if ('_FALL-' in f.name or '_MFALL-' in f.name) else ((last-9) if '_CLIMB-' in f.name else start)
    # Carry the actual difference between authored gaits into the final
    # half stride instead of interpolating arbitrarily to a future pose.
    for i in range(start+1,last+1):
        ph=32+i-last;q=quint((i-start)/(last-start))
        d=R.from_matrix(n[ph,1:,:3,:3]@o[ph,1:,:3,:3].transpose(0,2,1)).as_rotvec()
        qlow=quint((i-lower_start)/(last-lower_start))
        m[i,1:26,:3,:3]=R.from_rotvec(d[:25]*q).as_matrix()@m0[i,1:26,:3,:3]
        m[i,26:,:3,:3]=R.from_rotvec(d[25:]*qlow).as_matrix()@m0[i,26:,:3,:3]
        # Smooth root-relative pelvis difference while the root track is untouched.
        dy=(n[ph,0,1,3]-o[ph,0,1,3])*quint((last-i)/3)
        m[i,1,:3,3]+=qlow*((n[ph,1,:3,3]-o[ph,1,:3,3])+m0[i,0,:3,:3].T@np.array([0,dy,0]))
    # Blend the already authored leg motion into the final two R1H keys.
    # Preserve the upper style correction and solve a small smooth residual
    # instead of pulling the whole upper pose toward the gait prematurely.
    for i in range(max(lower_start+1,last-6),last+1):
        ph=32+i-last
        q=quint((i-max(lower_start,last-7))/(last-1-max(lower_start,last-7)))
        delta=R.from_matrix(n[ph,26:,:3,:3]@m[i,26:,:3,:3].transpose(0,2,1)).as_rotvec()
        m[i,26:,:3,:3]=R.from_rotvec(delta*q).as_matrix()@m[i,26:,:3,:3]
        m[i,1,:3,3]=(1-q)*m[i,1,:3,3]+q*n[ph,1,:3,3]
    # Minimize correction acceleration and approach the target derivative
    # without changing start/first following key. Only solve endpoint-residual
    # smoothing, and mildly regularize actual local angular acceleration
    # on the torso/clavicle/arm (not hand sockets, fingers, magic right arm).
    length=last-start+1
    I=np.eye(length);D1=np.diff(I,axis=0);D2=np.diff(I,n=2,axis=0)
    bones=list(range(1,26))
    a=rotstep(m[start:])[:,bones]*np.pi/180.
    accel=np.diff(a,axis=0)
    for j in bones:
        residual=np.zeros((length,3))
        active=j in ([2,3,4,5,6,8,9,10,15]+([] if magic else [16,17]))
        count=3 if active else 2
        # The third exact active upper key constrains approach acceleration
        # while avoiding forced earlier socket or magic-right-arm motion.
        fixed=np.array(list(range(0,lower_start-start+1)) if j==1 and lower_start>start else [0,1])
        fixed=np.unique(np.r_[fixed,list(range(length-count,length))])
        free=np.setdiff1d(np.arange(length),fixed)
        for k in range(count,0,-1):
            residual[-k]=R.from_matrix(n[(33-k)%32,j,:3,:3]@m[-k,j,:3,:3].T).as_rotvec()
        # Regularize actual angular acceleration on the active upper bones
        # and residual-only acceleration on sockets and others.
        mix=12. if active else 0.
        H=(1+mix)*(D2.T@D2)+.08*I+.24*(D1.T@D1)
        rhs=-mix*D2.T@accel[:,j-1]
        rhs=rhs[free]-H[np.ix_(free,fixed)]@residual[fixed]
        residual[free]=np.linalg.solve(H[np.ix_(free,free)],rhs)
        # Limit the adjustment to 16° except at exact incoming endpoint. This
        # limits stylistic drift, not the existing authored gait difference.
        rs=np.linalg.norm(residual[free],axis=1)
        residual[free]*=np.minimum(1.,np.deg2rad(16)/np.maximum(rs,1e-10))[:,None]
        m[start:,j,:3,:3]=R.from_rotvec(residual).as_matrix()@m[start:,j,:3,:3]
    # Preserve the old planted foot in world space, including shoe rotation.
    # Only the free leg and the pelvis need acquire the new gait. Fade contact
    # difference around the release to avoid changing velocity discontinuously.
    oldg=fk(m0);oldv=skin(m0);g=fk(m);reach=[]
    for side,(_,_,j) in enumerate(LEGS):
        yy=oldv[:,IDS[side],1].min(1)
        contact=np.flatnonzero(yy<.45)
        for i in range(lower_start+1,last-1):
            if not len(contact):continue
            dist=int(np.abs(contact-i).min())
            # Fade 3 neighboring keys (60ms), but never alter final 2 target keys.
            w=1. if dist<=1 else (1-quint((dist-1)/3.0))*quint((last-1-i)/3.)
            if w<=1e-12:continue
            g0,g1=oldg[i,j],g[i,j]
            goal=(1-w)*g1[:3,3]+w*g0[:3,3]
            q=R.from_rotvec(w*R.from_matrix(g0[:3,:3]@g1[:3,:3].T).as_rotvec()).as_matrix()@g1[:3,:3]
            reach.append(leg_ik(m[i],side,goal,q))
    # Keep old prefix literally (not requantized), all non-root translations
    # except pelvis, and exact final 2 R1H body rotations.
    m[:start+1]=m0[:start+1]
    m[-2:,1:,:3,:3]=n[[31,0],1:,:3,:3]
    m[-2:,1,:3,3]=n[[31,0],1,:3,3]
    out,d,box=pack(orig,m0,m,tar,start)
    result=metric(d,m0,n,start)
    result.update(target=target,frames=len(d),prefix_frames=start+1,ik_max_mm=float(max(reach,default=0)*10),source_sha256=hashlib.sha256(orig).hexdigest(),
                  output_sha256=hashlib.sha256(out).hexdigest(),target_sha256=hashlib.sha256(tar).hexdigest())
    # Exact shared socket rotations (source→target unchanged across most keys);
    # report any local changes so magic hand is explicitly checked.
    bc,*_=parse(orig);dc,*_=parse(out)
    result['changed_nodes']=np.flatnonzero(np.any(bc!=dc,axis=(0,2))).tolist()
    result['socket_rot_delta_max_deg']=float(np.max(np.rad2deg((R.from_matrix(m0[:,[7,13,14,20,21,22,23,24,25],:3,:3].reshape(-1,3,3)).inv()*R.from_matrix(d[:,[7,13,14,20,21,22,23,24,25],:3,:3].reshape(-1,3,3))).magnitude())))
    if args.clearance:
        result['clearance_suffix_mm']={}
        hv=np.ascontiguousarray(skin(interp(d))[start*16:]);ov=np.ascontiguousarray(skin(interp(m0))[start*16:])
        for label,(g1,g2) in groups.items():
            fa,fb=ctypes.c_int(),ctypes.c_int()
            old=lib.check(ov,len(ov),len(V),g1,len(g1),g2,len(g2),ctypes.byref(fa))*10
            new=lib.check(hv,len(hv),len(V),g1,len(g1),g2,len(g2),ctypes.byref(fb))*10
            result['clearance_suffix_mm'][label]=[float(old),float(new),float(start+fa.value/16),float(start+fb.value/16)]
    # Emit binary invariant hashes for regression test in main repo.
    code_start=parse(out)[2]
    node=lambda code,j:hashlib.sha256(code[:,j].tobytes()).hexdigest()
    result['prefix_sha256']=hashlib.sha256(out[code_start:code_start+(start+1)*34*12]).hexdigest()
    result['root_sha256']=node(dc,0)
    result['original_non_pelvis_translation_sha256']=hashlib.sha256(dc[:,np.arange(34)!=1,3:].tobytes()).hexdigest()
    if not args.dry:
        (args.out/f.name).write_bytes(out)
    return result

if args.clearance:
    lib=ctypes.CDLL(str(args.clearance.resolve()))
    lib.check.argtypes=[ndpointer(np.float64,flags='C_CONTIGUOUS'),ctypes.c_int,ctypes.c_int,ndpointer(np.int32,flags='C_CONTIGUOUS'),ctypes.c_int,ndpointer(np.int32,flags='C_CONTIGUOUS'),ctypes.c_int,ctypes.POINTER(ctypes.c_int)]
    lib.check.restype=ctypes.c_double
    weights=np.zeros((len(V),34));np.add.at(weights,(VI,NI),W);dom=weights.argmax(axis=1);tris=rig['faces'].astype(np.int32)
    def group(b):return np.ascontiguousarray(tris[np.isin(dom[tris],b).sum(1)>=2])
    groups={'L_arm_body':(group([10,11,12]),group([1,2,3,4,5,6,26,30])),'R_arm_body':(group([17,18,19]),group([1,2,3,4,5,6,26,30])),
            'shin_boots':(group([27,28,29]),group([31,32,33])),'L_boot_other_leg':(group([28,29]),group([30,31,32,33])),'R_boot_other_leg':(group([32,33]),group([26,27,28,29]))}

if __name__=='__main__':
    files=[f for f in sorted(args.base.glob('G2NR_SPRINT_*-T_*.MAN')) if 'R3' not in f.name and 'WADE' not in f.name and ('2_RUNL' in f.name or '2_MAGRUNL' in f.name)]
    assert len(files)==7
    if not args.dry:args.out.mkdir(parents=True,exist_ok=True)
    rep={}
    for f in files:
        r=adapt(f);rep[f.name]=r
        print(f.name,json.dumps(r,ensure_ascii=False),flush=True)
    if not args.dry:
        (args.out.parent/'report.json').write_text(json.dumps(rep,indent=2,ensure_ascii=False)+'\n')

