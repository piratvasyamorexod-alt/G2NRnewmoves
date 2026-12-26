"""Pack only the two V6 MAN streams and their matching RUN events."""
from landing_v6 import *
from vdf import read_vdf,write_vdf
import hashlib,json
patch=root/'Data'/'G2NRSprint_Landing_V6_Test.vdf'
patch.parent.mkdir(exist_ok=True)
events=[3,16,26,36]
def chunk(tag,b):
    return struct.pack('<HI',tag,len(b))+b

def stats(p):
    g=world(p)
    points=np.array([skin(x) for x in g])
    soles=np.stack([points[:,q,1].min(axis=1) for q in foot_groups],axis=1)
    velocity=np.diff(g[:,0,2,3])*.5
    joints={}
    for j in (26,30):
        bones=np.diff(g[:,j:j+3,:3,3],axis=1)
        bones/=np.linalg.norm(bones,axis=2,keepdims=True)
        theta=np.degrees(np.arccos(np.clip(np.sum(bones[:,0]*bones[:,1],axis=1),-1,1)))
        joints['left' if j==26 else 'right']=round(float(np.max(abs(np.diff(theta)))),3)
    return g,points,soles,velocity,joints
def build(mode):
    f,old,sprint=unpack(mode)
    orig=load_man(reference/f)
    src=orig['data'];dst=native/f
    a=make(mode)
    h=bytearray(src[0xa020]);off=h.index(b'\n',2)+1
    _,count,n,fps,_,minimum,step=struct.unpack_from('<III4f',h,off)
    assert (count,n,fps)==(49,34,50.)
    assert np.array_equal(orig['nodes'],np.arange(34))
    scale=(a[:,:,:3,3]-minimum)/step
    assert scale.min()>=-.5 and scale.max()<65535.5
    q=R.from_matrix(a[:,:,:3,:3].swapaxes(-1,-2).reshape(-1,3,3)).as_quat()
    xyz=(q[:,:3]*np.where(q[:,3:]<0,-1.,1.)).reshape(49,n,3)
    vals=np.concatenate((32767+xyz*65535/2.1,scale),axis=-1).round().astype('<u2')
    # MAN stores three components only. Very close to a half-turn, the
    # nearest component grid point can produce a poor reconstructed W.
    # Select the neighbouring triplet with least full quaternion error.
    grid=np.mgrid[-4:5,-4:5,-4:5].reshape(3,-1).T
    for i,j in np.argwhere(np.linalg.norm(xyz,axis=-1)>.992):
        coords=vals[i,j,:3].astype(int)+grid
        q3=(coords-32767)*(2.1/65535)
        q4=np.sqrt(np.clip(1.-(q3*q3).sum(1),0,1))
        choices=np.column_stack([q3,q4])
        choices/=np.linalg.norm(choices,axis=1)[:,None]
        vals[i,j,:3]=coords[np.abs(choices@q[n*i+j]).argmax()]
    buf=src[0xa090];start=4+4*n
    prev=np.frombuffer(buf[start:],dtype='<u2').reshape(count,n,6)
    vals[[0,-1]]=prev[[0,-1]]
    payload=buf[:start]+vals.tobytes()
    def write():
        dst.write_bytes(b''.join(chunk(k,{0xa090:payload,0xa020:bytes(h)}.get(k,b)) for k,b in src.items()))
    write()
    p=decode(dst)
    g,points,soles,speeds,joints=stats(p)
    mesh=points-g[:,0,None,:3,3]
    bbox=np.r_[mesh.min(axis=(0,1)),mesh.max(axis=(0,1))]
    struct.pack_into('<6f',h,off+struct.calcsize('<III4f'),*bbox)
    write()
    assert np.array_equal(decode(dst),p)
    assert np.array_equal(p[[0,-1]],old[[0,-1]])
    assert np.max(abs(p-a))<.015
    head=load_man(dst)
    assert head['name']=='T_FALLDN_2_RUNL' and head['next']==('S_MAGRUNL' if mode else 'S_RUNL')
    assert orig['data'].keys()==head['data'].keys() and np.allclose(head['bbox'],bbox)
    eventfile=f.split('-')[0]+'.MSB'
    parts=list(chunks((reference/eventfile).read_bytes()))
    idx=next(i for i,(tag,b) in enumerate(parts) if tag==0xf5a0)
    assert [t for t,b in parts[idx:idx+4]]==[0xf5a0,0xf5a2,0xf5a2,0xf5af]
    tail=parts[idx+1][1][4:];assert tail.startswith(b'RUN\n')
    new=parts[:idx]+[(0xf5a0,struct.pack('<I',4))]+[(0xf5a2,struct.pack('<I',i)+tail) for i in events]+parts[idx+3:]
    (native/eventfile).write_bytes(b''.join(chunk(*pair) for pair in new))
    msb=list(chunks((native/eventfile).read_bytes()))
    assert [b for tag,b in msb if tag==0xf520]==[b for tag,b in parts if tag==0xf520]
    assert [struct.unpack_from('<I',b)[0] for tag,b in msb if tag==0xf5a2]==events
    tracks=[]
    for j,(lo,hi) in enumerate([(3,14),(16,24),(26,33),(36,40)]):
        idx=j%2; toe=g[lo:hi+1,29+4*idx,:3,3][:,[0,2]]
        drift=np.linalg.norm(toe-toe[0],axis=1).max()
        floor=soles[lo:hi+1,idx]
        assert drift<.1 and np.max(np.abs(floor-.16))<.07
        tracks.append(dict(foot='LR'[idx],frames=[lo,hi],drift_mm=round(float(drift*10),3)))
    assert np.min(soles)>=-.015
    actual=[np.where(np.diff(np.r_[False,soles[:,j]<.30].astype(int))>0)[0].tolist() for j in range(2)]
    assert actual==[[3,26,48],[16,36]],actual
    assert speeds.min()>1.3 and abs(speeds[-1]-5.2)<.01
    err=world(sprint[0])[:,:3,3]-g[-1,:,:3,3]
    seam=np.linalg.norm(err-err[0],axis=1).max()
    assert seam<.025
    print(f,joints,tracks,actual,seam)
    report=dict(file=f,frames=49,fps=50,seconds=.96,transition=head['next'],
                speed_min_m_s=round(float(speeds.min()),4),exit_m_s=round(float(speeds[-1]),4),
                travel_cm=round(float(g[-1,0,2,3]-g[0,0,2,3]),4),sole_min_mm=round(float(soles.min()*10),4),
                supports=tracks,events=events,max_knee_change_degrees_per_frame=joints,
                v5_max_knee_change_degrees_per_frame=stats(old)[-1],
                exit_max_joint_error_mm=round(float(10*seam),4),v5_first_last_exact=True)
    return [f,eventfile],report
if __name__=='__main__':
    files={};reports=[]
    for mode in [False,True]:
        paths,rep=build(mode);reports.append(rep)
        for f in paths:
            files[('_WORK','DATA','ANIMS','_COMPILED',f)]=((native/f).read_bytes(),32)
    # Gothic II VDFS, version 80. The test overlay has no DLLs.
    ts=((2026-1980)<<25)|(12<<21)|(27<<16)
    write_vdf(patch,b'PSVDSC_V2.00\n\r\n\r',ts,files)
    patch.write_bytes(b'G2NRSprint 0.4.2 | Landing V6 | Animation-only test'.ljust(256,b'\x1a')+patch.read_bytes()[256:])
    assert read_vdf(patch)[2]==files and len(files)==4
    (root/'verification.json').write_text(json.dumps({'vdf':patch.name,'sha256':hashlib.sha256(patch.read_bytes()).hexdigest(),'clips':reports},indent=2))
