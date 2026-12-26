"""Checks on native MAN, original reference and skinned armor."""
from collisions import *
import csv
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def oversample(p):
    t=np.arange((len(p)-1)*4+1)/4
    q=p[t.astype(int)].copy()
    for j in range(34):
        q[:,j,:3,:3]=Slerp(np.arange(len(p)),R.from_matrix(p[:,j,:3,:3]))(t).as_matrix()
        for k in range(3):q[:,j,k,3]=np.interp(t,np.arange(len(p)),p[:,j,k,3])
    return q
def span(pts,a,b,v):
    return float(np.max(np.linalg.norm(pts[a:b+1,None,v,::2]-pts[None,a:b+1,v,::2],axis=2)))
def motioncheck(p,v,n):
    x,pts,l,s,a,k=stats(p)
    g=world(p)
    x4,pts4,l4,*_=stats(oversample(p))
    for t in range(41):
        rows.append([n,v,t,t/50,x[t,0,2],s[t] if t<40 else '',*x[t,1],*l[t],*k[t],*a[t],*pts[t,[36,69,47,16],2]])
    arm_leg=[]
    hand_trunk=[]
    boot_boot=[]
    for i,verts in enumerate(pts4):
        pairs=intersect(verts)
        for tri in pairs:
            names=owner_tri[tri]
            if any('arm' in k for k in names) and any('leg' in k for k in names):
                arm_leg.append(i/4)
            bones=set(owner[faces[tri]].ravel())
            if bones.intersection({11,12,18,19}) and bones.intersection({1,2,3,4}):hand_trunk.append(i/4)
            if bones.intersection({28,29}) and bones.intersection({32,33}):boot_boot.append(i/4)
    cross=check(p)
    joints=R.from_matrix((p[1:,:,:3,:3]@p[:-1,:,:3,:3].swapaxes(-1,-2)).reshape(-1,3,3)).as_rotvec().reshape(-1,34,3)
    result=dict(travel_cm=float(np.ptp(x[:,0,2])),duration_s=.8,
        root_speed_min_first_last_mps=[float(s.min()),float(s[0]),float(s[-1])],
        speed_peak_delta_mps=float(abs(np.diff(s)).max()),pelvis_x_span_cm=float(np.ptp(x[:,1,0])),
        pelvis_min_y_cm=float(x[:,1,1].min()),peak_roll_deg=float(abs(a[:,1]).max()),
        peak_roll_after_frame_6_deg=float(abs(a[7:,1]).max()),peak_pitch_step_deg=float(abs(np.diff(a[:,0])).max()),
        peak_knee_step_deg=abs(np.diff(k,axis=0)).max(0).tolist(),knee_range_deg=[k.min(0).tolist(),k.max(0).tolist()],
        sole_min_cm=l.min(0).tolist(),inside_sole_min_cm=l[1:-1].min(0).tolist(),sole_min_200hz_cm=l4.min(0).tolist(),min_200hz_frames_1_to_39=l4[4:-4].min(0).tolist(),
        support_span_xz_cm={f'{vtx}@{u}-{b}':span(pts,u,b,vtx) for u,b,vtx in [(0,10,36),(11,17,69),(21,23,47),(24,32,16)]},
        segments_in_5mm_band=[[int(t) for t in np.flatnonzero(l[:,k]<=.5)] for k in [0,1]],
        arm_leg_crossing_frames=sorted(set(arm_leg)),boot_boot_crossing_frames=sorted(set(boot_boot)),hand_trunk_crossing_frames=sorted(set(hand_trunk)),
        joint_local_peak_deg=np.degrees(np.linalg.norm(joints,axis=2)).max(0).tolist(),
        all_crossings_by_group_at_50fps=cross)
    return result
def events(data):
    parts={}
    for k,d in chunks(data):
        if k==0xf520:key=d.split(b'\n')[0].decode()
        if k==0xf5a2 and d[4:8]==b'RUN\n':parts.setdefault(key,[]).append(struct.unpack_from('<I',d)[0])
    return parts
out=root/'review';out.mkdir(exist_ok=True)
rows=[];report={'clips':{},'sha256':{f.name:digest(f) for f in native.iterdir()}}
src=json.loads((reference/'original.json').read_text())['clips']
msb='G2NR_SPRINT_LAND.MSB'
b=(reference/msb).read_bytes();c=(native/msb).read_bytes()
assert len(b)==len(c) and [(x,y) for x,y in zip(b,c) if x!=y]==[(22,21)]*2
report['events']={'0.4.3':events(b),'J1':events(c)}
assert all(v==[1,21] for v in events(c).values())
for i,f in enumerate(files,1):
    label=src[i-1]['name'];p=decode(native/f)
    path=(reference if i<=2 else native)/f
    assert digest(path)==src[i-1]['sha256']
    assert np.array_equal(np.load(root/'decoded'/(label+'.npz'))['local_matrices'],p)
    if i>2:continue
    assert digest(native/f)==digest(root/'candidate'/f)
    prev=load_man(path);a=load_man(native/f)
    for key in ['name','next','layer','frames','fps','sourcefps','cs']:assert prev[key]==a[key]
    assert np.array_equal(p[[0,-1]],original(i)[[0,-1]])
    assert np.array_equal(p[:,2:,:3,3],original(i)[:,2:,:3,3])
    x,pts,l,s,ang,k=stats(p)
    bb=pts-x[:,0,None,:]
    assert np.allclose(np.r_[bb.min((0,1)),bb.max((0,1))],a['bbox'],atol=1e-5,rtol=0)
    assert l[1:-1].min()>0 and np.all(s>1.8) and np.all(np.diff(s[5:])>0)
    assert np.array_equal(np.flatnonzero(l[:,0]<.5),np.r_[0:18,40])
    assert np.array_equal(np.flatnonzero(l[:,1]<.5),np.r_[0,21:33])
    run=original(i+2)
    y=world(run[0])[:,:3,3]
    gap=np.linalg.norm((x[-1]-x[-1,0])-(y-y[0]),axis=1).max()*10
    assert gap<.1
    entry={'0.4.3':motioncheck(original(i),'0.4.3',label),'J1':motioncheck(p,'J1',label),
           'exit_gap_mm':float(gap),'exit_speeds_mps':[float(s[-1]),float(stats(run)[3][0])],'bbox_cm':a['bbox']}
    assert not entry['J1']['arm_leg_crossing_frames'] and not entry['J1']['boot_boot_crossing_frames']
    report['clips'][label]=entry
assert np.array_equal(decode(native/files[0])[:,26:],decode(native/files[1])[:,26:])
assert digest(native/msb)==digest(root/'candidate'/msb)
(out/'report.json').write_text(json.dumps(report,indent=2))
with (out/'frames.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('clip version frame time_s root_z_cm next_interval_mps pelvis_x_cm pelvis_y_cm pelvis_z_cm minY_L_cm minY_R_cm kneeFlex_L_deg kneeFlex_R_deg pitch_deg roll_deg heel_L_z_cm toe_L_z_cm heel_R_z_cm toe_R_z_cm'.split())
    for r in rows:w.writerow([round(float(x),5) if isinstance(x,float) else x for x in r])
print('All checks passed')
