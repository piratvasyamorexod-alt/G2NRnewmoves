"""Repack J1 with source quantization, rebuild bounding box from decoded armor samples."""
from motion import *
import shutil
bones=[0,1,2,3,4,5,6,8,9,10,11,15,16,17,18,*range(26,34)]
def chunk(tag,b):
    return struct.pack('<HI',tag,len(b))+b
def build(i):
    f=files[i-1]
    orig=load_man(reference/f)
    src=orig['data'];dst=native/f
    a=make(i)
    h=bytearray(src[0xa020]);off=h.index(b'\n',2)+1
    _,count,n,fps,_,minimum,step=struct.unpack_from('<III4f',h,off)
    assert count==len(a) and n==34 and fps==50.
    assert np.array_equal(orig['nodes'],np.arange(34))
    buf=src[0xa090];start=4+4*n
    prev=np.frombuffer(buf[start:],dtype='<u2').reshape(count,n,6)
    vals=prev.copy()
    grid=np.mgrid[-3:4,-3:4,-3:4].reshape(3,-1).T
    for t in range(1,count-1):
        values=np.rint((a[t,:2,:3,3]-minimum)/step)
        assert np.min(values)>=0 and np.max(values)<=65535
        vals[t,:2,3:]=values
        for b in bones:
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
    mesh=points-xyz[:,0,None,:]
    bbox=np.r_[mesh.min(axis=(0,1)),mesh.max(axis=(0,1))]
    struct.pack_into('<6f',h,off+struct.calcsize('<III4f'),*bbox)
    write()
    head=load_man(dst)
    assert np.array_equal(decode(dst),p)
    assert np.max(abs(p-a))<.003
    assert head['name']==orig['name'] and head['next']==orig['next']
    assert orig['data'].keys()==head['data'].keys() and np.allclose(head['bbox'],bbox)
    assert np.array_equal(vals[:,2:,3:],prev[:,2:,3:])
    print(f,'max quantization error in matrix',abs(p-a).max())
def update_msb():
    file='G2NR_SPRINT_LAND.MSB'
    pieces=[];count=0
    for tag,d in chunks((reference/file).read_bytes()):
        if tag==0xf5a2 and d[4:8]==b'RUN\n' and struct.unpack_from('<I',d)[0]==22:
            d=struct.pack('<I',21)+d[4:]
            count+=1
        pieces.append(chunk(tag,d))
    assert count==2
    (native/file).write_bytes(b''.join(pieces))
if __name__=='__main__':
    for i in [1,2]:build(i)
    update_msb()
    (root/'candidate').mkdir(exist_ok=True)
    for f in files[:2]+['G2NR_SPRINT_LAND.MSB']:shutil.copyfile(native/f,root/'candidate'/f)
