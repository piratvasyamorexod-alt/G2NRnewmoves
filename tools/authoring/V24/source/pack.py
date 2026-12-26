"""Repack the three MAN and existing MSB for the G2NR_SPRINT_WADE overlay."""
from transitions import *
from measure import *
import shutil
base_dir=root/'baseline'
msb='G2NR_SPRINT_WADE.MSB'
def chunk(k,d):return struct.pack('<HI',k,len(d))+d
def pack(i,a):
    file=files[i-1]
    orig=load_man(base_dir/file)
    src=orig['data'];dst=native/file
    h=bytearray(src[0xa020]);off=h.index(b'\n',2)+1
    layer,count,n,fps,fs,_,_=struct.unpack_from('<III4f',h,off)
    assert n==34 and fps==50 and np.array_equal(orig['nodes'],np.arange(34))
    src[0xa010]=src[0xa010].replace(f' F 0 {count-1})'.encode(),f' F 0 {len(a)-1})'.encode())
    count=len(a)
    # Share one position grid across all three files. Exactly 59000 cells per stride.
    step=float(np.float32(188./59000))
    minimum=float(np.float32(-6500*step))
    struct.pack_into('<III4f',h,off,layer,count,n,fps,fs,minimum,step)
    buf=src[0xa090];start=4+4*n
    vals=np.empty((count,n,6),dtype='<u2')
    xyz=np.rint((a[:,:,:3,3]-minimum)/step)
    assert xyz.min()>=0 and xyz.max()<=65535
    vals[:,:,3:]=xyz
    grid=np.mgrid[-3:4,-3:4,-3:4].reshape(3,-1).T
    for t in range(count):
        for b in range(n):
            q=R.from_matrix(a[t,b,:3,:3].T).as_quat()
            if q[3]<0:q=-q
            cand=(32767+q[:3]*65535/2.1).round().astype(int)+grid
            if q[3]<.07:
                # Fit the missing W on the quantization sphere.
                axis=abs(q[:3]).argmax()
                small=[k for k in range(3) if k!=axis]
                cand=np.tile(cand[len(cand)//2],(31*31,1))
                cand[:,small]+=np.mgrid[-15:16,-15:16].reshape(2,-1).T
                rad=(1-q[3]**2)*(65535/2.1)**2-((cand[:,small]-32767)**2).sum(1)
                cand[:,axis]=32767+np.sign(q[axis])*np.sqrt(rad).round()
            q3=(cand-32767)*(2.1/65535)
            q4=np.sqrt(np.clip(1.-(q3*q3).sum(1),0,1))
            choices=np.column_stack([q3,q4])
            choices/=np.linalg.norm(choices,axis=1)[:,None]
            vals[t,b,:3]=cand[np.abs(choices@q).argmax()]
    payload=buf[:start]+vals.tobytes()
    def write():
        dst.write_bytes(b''.join(chunk(k,{0xa090:payload,0xa020:bytes(h)}.get(k,b)) for k,b in src.items()))
    write()
    p=decode(dst)
    xyz,points,*_=stats(p)
    mesh=np.concatenate([m[0] for m in meshes(p)],axis=1)-xyz[:,0,None,:]
    bbox=np.r_[mesh.min(axis=(0,1)),mesh.max(axis=(0,1))]
    struct.pack_into('<6f',h,off+struct.calcsize('<III4f'),*bbox)
    write()
    head=load_man(dst)
    assert np.array_equal(decode(dst),p)
    assert np.max(abs(p-a))<.003
    assert head['name']==orig['name'] and head['next']==orig['next']
    assert orig['data'].keys()==head['data'].keys() and np.allclose(head['bbox'],bbox)
    stem=file[:-4]
    np.savez_compressed(root/'decoded'/(stem+'.npz'),seq=p,local_matrices=p,world_matrices=world(p),names=names,parents=parents,fps=50.,time_s=np.arange(count)/fps,water_cm=WATER)
    travel=xyz[-1,0]-xyz[0,0]
    return dict(file=file,name=head['name'],frames=count,fps=fps,duration_s=(count-1)/fps,root_travel_cm=travel.tolist(),speed_m_s=float(travel[2]*.5/(count-1)),next=head['next'],sha256=hashlib.sha256(dst.read_bytes()).hexdigest(),bbox_cm=bbox.tolist())
def write_msb(info):
    pieces=[]
    for tag,d in chunks((base_dir/msb).read_bytes()):
        if tag==0xf520:
            name=d.split(b'\n')[0].decode()
            a=next(x for x in info if x['name']==name)
            assert d[-22:-20]==b'F\n' and struct.unpack_from('<I',d,len(d)-20)[0]==0
            d=d[:-16]+struct.pack('<I',a['frames']-1)+d[-12:]
        pieces.append(chunk(tag,d))
    (native/msb).write_bytes(b''.join(pieces))
if __name__=='__main__':
    q=build()
    data=[pack(i,p) for i,p in enumerate([q,transition(q,False),transition(q,True)],1)]
    write_msb(data)
    for f in files+[msb]:shutil.copyfile(native/f,root/'candidate'/f)
    (root/'decoded/manifest.json').write_text(json.dumps(dict(source='Wade V24 based on G2NRSprint 0.4.5',clips=data),indent=2))
    print([(a['frames'],a['speed_m_s']) for a in data])
