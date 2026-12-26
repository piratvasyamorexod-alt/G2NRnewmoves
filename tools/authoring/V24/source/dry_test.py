"""Optional Y registration test. Change only vertical translation of the root near S_WALK."""
from measure import *
from pack import chunk,msb
from verify import oversample,compare
def main():
    report={}
    out=root/'optional_dry_Y';out.mkdir(exist_ok=True)
    for i in [2,3]:
        f=files[i-1]
        a=load_man(native/f);src=a['data']
        h=src[0xa020];off=h.index(b'\n',2)+1
        step=struct.unpack_from('<III4f',h,off)[-1]
        buf=src[0xa090];start=4+4*34
        vals=np.frombuffer(buf[start:],dtype='<u2').reshape(-1,34,6).copy()
        t=np.arange(len(vals))
        lift=(1.-ramp((t if i==3 else t[::-1])/6))*2.075
        vals[:,0,4]+=np.rint(lift/step).astype('<u2')
        src[0xa090]=buf[:start]+vals.tobytes()
        (out/f).write_bytes(b''.join(chunk(k,b) for k,b in src.items()))
        p=decode(out/f);v=decode(native/f)
        diff=(p-v).copy();diff[:,0,1,3]=0
        assert np.max(abs(diff))==0
        assert np.array_equal(p[0 if i==2 else -1],v[0 if i==2 else -1])
        dy=np.diff(p[:,0,1,3])
        data=dict(dry_delta_y_cm=float((p-v)[:,0,1,3].max()),peak_root_vertical_step_cm=float(abs(dy).max()))
        for name,(_,low,_),(_,sub,_) in zip(('armor','coat'),meshes(p),meshes(oversample(p))):
            data[name]=dict(min_y_cm=low.min(0).tolist(),min_200hz_cm=float(sub.min()))
            assert sub.min()>=0
        report[f]=data
    (root/'review/dry_test.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
