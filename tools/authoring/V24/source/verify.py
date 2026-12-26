"""Validate the exact MAN, overlay events, stride and both supplied skinned meshes."""
from measure import *
from pack import msb,base_dir
import csv
def oversample(p):
    t=np.arange((len(p)-1)*4+1)/4
    q=p[t.astype(int)].copy()
    for j in range(34):
        q[:,j,:3,:3]=Slerp(np.arange(len(p)),R.from_matrix(p[:,j,:3,:3]))(t).as_matrix()
        for k in range(3):q[:,j,k,3]=np.interp(t,np.arange(len(p)),p[:,j,k,3])
    return q
def slip(verts,ww,j,lo,hi):
    # Same point on both frames, selected by lowest average height.
    ids=[i for i,w in enumerate(ww) if any(n==28+j*4 and v>.99 for n,v,q in w)]
    v=verts[lo:hi+1,ids]
    idx=(v[:-1,:,1]+v[1:,:,1]).argmin(1)
    drift=10*np.diff(v,axis=0)[np.arange(len(idx)),idx,::2]
    s=np.vstack((np.zeros(2),np.cumsum(drift,axis=0)))
    return dict(foot='LR'[j],interval=[lo,hi],peak_mm_per_frame=float(np.linalg.norm(drift,axis=1).max()),accumulated_span_mm=float(np.linalg.norm(s[:,None]-s[None],axis=-1).max()),total_path_mm=float(np.linalg.norm(drift,axis=1).sum()))
def compare(a,b):
    x=world(a)[:,:3,3];y=world(b)[:,:3,3]
    return float(np.linalg.norm((x-x[0])-(y-y[0]),axis=-1).max()*10)
def measure(p,i,v,rows):
    x,_,_,s,ang,k=stats(p)
    n=len(p)-1
    d=changes(p)
    result=dict(frames=n+1,fps=50,seconds=n/50,distance_cm=float(s.sum()*2),speed_mps=float(s.mean()),speed_range_mps=[float(s.min()),float(s.max())],edge_speeds_mps=s[[0,-1]].tolist(),
        peak_knee_change_degrees=abs(np.diff(k,axis=0)).max(0).tolist(),peak_second_difference_knee_deg=abs(np.diff(k,n=2,axis=0)).max(0).tolist(),
        knee_angle_range_deg=[k.min(0).tolist(),k.max(0).tolist()],peak_local_rotation_deg=float(np.linalg.norm(d,axis=2).max()),
        pelvis_lateral_range_cm=float(np.ptp(x[:,1,0])),head_vertical_range_cm=float(np.ptp(x[:,6,1])),trunk_pitch_deg=[float(ang[:,0].min()),float(ang[:,0].max())])
    if i==1:
        result['pelvis_shoulder_yaw_correlation']=float(np.corrcoef(*[yaw_pair(x,j,b) for j,b in [(26,30),(9,16)]])[0,1])
    supports=[(0,0,n//2),(1,n//2,n)] if i==1 else [(0,0,n),(1,17,n)] if i==2 else [(1,0,n)]
    lows=[]
    for label,ww,(pts,l,hands),(_,l4,_) in zip(('armor','coat'),(weights,coat_weights),meshes(p),meshes(oversample(p))):
        lows.append(l)
        m=dict(min_sole_y_cm=l.min(0).tolist(),max_sole_y_cm=l.max(0).tolist(),largest_lower_foot_clearance_cm=float(l.min(1).max()),min_200hz_cm=float(l4.min()),peak_lower_foot_200hz_cm=float(l4.min(1).max()),below_floor_frames=np.where(l.min(1)<0)[0].tolist())
        if v=='V24' or i==1:m['contact_slip']=[slip(pts,ww,*args) for args in supports]
        if i==1:
            win=[(27,36),(6,15)] if v=='V24' else [(35,46),(9,20)]
            m['stroke']=[]
            for h,(a,b) in zip(hands,win):
                z=h[a:b+1,:,2].mean(1)
                m['stroke'].append(dict(interval=[a,b],backward_world_cm=float(z[0]-z[-1]),highest_vertex_cm=float(h[a:b+1,:,1].max()),reverse_steps=int((np.diff(z)>=0).sum())))
        result[label]=m
    for t in range(n+1):
        rows.append([v,files[i-1],t,t/50,x[t,0,2],s[t] if t<n else '',*lows[0][t],*lows[1][t],*k[t],*ang[t],*x[t,[11,18],1]])
    return result
def yaw_pair(x,j,b):
    d=x[:,b]-x[:,j]
    return np.degrees(np.arctan2(d[:,2],d[:,0]))
def main():
    report={};rows=[]
    for v,seqs in [('V23',[original(i) for i in [1,2,3]]),('V24',[decode(native/f) for f in files])]:
        loop,ex,en=seqs
        clips={files[i-1]:measure(p,i,v,rows) for i,p in enumerate(seqs,1)}
        report[v]=dict(clips=clips,seams_mm={'entry_loop':compare(en[-1],loop[0]),'loop_loop':compare(loop[-1],loop[0]),'loop_exit':compare(loop[-1],ex[0]),'dry_in_vs_V23':compare(en[0],original(3)[0]),'dry_out_vs_V23':compare(ex[-1],original(2)[-1])})
    assert np.array_equal(loop[0,1:],loop[-1,1:]) and np.array_equal(loop[0,1:],en[-1,1:]) and np.array_equal(loop[0],ex[0])
    assert max(report['V24']['seams_mm'].values())<.2
    assert (np.diff(ex[:,0,2,3])>0).all() and (np.diff(en[:,0,2,3])>0).all()
    assert abs(clips[files[0]]['speed_mps']-2.35)<.0001
    for key in ('armor','coat'):
        r=clips[files[0]][key]
        assert min(r['min_sole_y_cm'])>0
        assert all(m['backward_world_cm']>29 and m['highest_vertex_cm']<102 and m['reverse_steps']==0 for m in r['stroke'])
    report['vanilla_speeds_mps']={}
    for path in reference.glob('HUMANS-*.MAN'):
        a=load_man(path)
        report['vanilla_speeds_mps'][path.stem]=float(np.diff(decode(path)[:,0,2,3]).mean()*a['fps']/100)
    for f in files:
        a=load_man(native/f);b=load_man(base_dir/f)
        assert all(a[k]==b[k] for k in ('name','next','layer','cs','fps','sourcefps'))
        assert a['data'][0xa010].endswith(f" F 0 {a['frames']-1})\n".encode())
        assert np.array_equal(a['nodes'],b['nodes'])
        p=decode(native/f)
        assert np.array_equal(np.load(root/'decoded'/(Path(f).stem+'.npz'))['seq'],p)
        bb=np.concatenate([m[0] for m in meshes(p)],axis=1)-world(p)[:,0,None,:3,3]
        assert np.allclose(np.r_[bb.min((0,1)),bb.max((0,1))],a['bbox'],rtol=0,atol=.00001)
    assert (native/'G2NR_SPRINT_WADE.MDH').read_bytes()==(base_dir/'G2NR_SPRINT_WADE.MDH').read_bytes()
    m=(native/msb).read_bytes();old=(base_dir/msb).read_bytes()
    assert len(m)==len(old) and [(a,b) for a,b in zip(old,m) if a!=b]==[(52,40)]
    for tag,d in chunks(m):
        if tag==0xf520:
            name=d.split(b'\n')[0].decode()
            a=load_man(native/('G2NR_SPRINT_WADE-'+name+'.MAN'))
            assert struct.unpack_from('<II',d,len(d)-20)==(0,a['frames']-1)
        if tag==0xf5a1:
            assert name=='S_WALKWL' and d[:4]==struct.pack('<I',1) and d[4:].startswith(b'WALK_WATER\n')
    for f in files+[msb]:assert (root/'candidate'/f).read_bytes()==(native/f).read_bytes()
    (root/'review/report.json').write_text(json.dumps(report,indent=2))
    with (root/'review/frames.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('version clip frame t_s z_cm next_mps armor_L_cm armor_R_cm coat_L_cm coat_R_cm knee_L_deg knee_R_deg pitch_deg roll_deg wrist_L_y_cm wrist_R_y_cm'.split())
        for row in rows:w.writerow([round(float(v),5) if isinstance(v,float) else v for v in row])
    print('Checks passed')
if __name__=='__main__':main()
