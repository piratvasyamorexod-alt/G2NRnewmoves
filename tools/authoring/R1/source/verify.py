"""QA on packed MAN. No game runtime dependencies."""
from build import *
import csv
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def oversample(p):
    t=np.arange((len(p)-1)*4+1)/4
    q=p[t.astype(int)].copy()
    for j in range(34):
        q[:,j,:3,:3]=Slerp(np.arange(len(p)),R.from_matrix(p[:,j,:3,:3]))(t).as_matrix()
        for k in range(3):q[:,j,k,3]=np.interp(t,np.arange(len(p)),p[:,j,k,3])
    return q
def measure(p,i,name,v):
    x,pts,l,s,a,k=stats(p)
    for t in range(len(p)):
        rows.append([name,v,t,t/50,x[t,0,2],*l[t],*k[t],*pts[t,[9,45],2],*pts[t,[196,16],2],*a[t]])
    q=p[:,bones,:3,:3]
    change=np.degrees(R.from_matrix((q[1:]@q[:-1].swapaxes(-1,-2)).reshape(-1,3,3)).magnitude()).reshape(-1,6)
    d=dict(sole_min_cm=l.min(0).tolist(),knee_peak_delta_deg=abs(np.diff(k,axis=0)).max(0).tolist(),local_joint_peak_delta_deg=change.max(0).tolist(),mesh_bbox_minY_cm=float((pts-x[:,0,None,:])[:,:,1].min()),speed_first_last_mps=s[[0,-1]].tolist(),max_trunk_roll_deg=float(abs(a[:,1]).max()),travel_z_cm=float(x[-1,0,2]-x[0,0,2]))
    if i<=4:
        l4=stats(oversample(p))[2]
        d['min_at_200hz_cm']=l4.min(0).tolist()
        d['interior_min_at_50hz_cm']=l[1:-1].min(0).tolist()
        d['left_swing_max_cm']=float(l[:,0].max())
    if i<=2:
        assert np.array_equal(p[0,1:],p[-1,1:])
        assert np.allclose(p[0,0,:3,:3],p[-1,0,:3,:3])
        d['wrist_z_range_cm']=np.ptp(x[:-1,[11,18],2]-x[:-1,0:1,2],axis=0).tolist()
        d['support']=[]
        for t,heel,ball,j in [(0,9,196,0),(16,45,16,1)]:
            d['support'].append(dict(heel_vertex=heel,toe_vertex=ball,heel_z_signed_0_4_cm=float(pts[t+4,heel,2]-pts[t,heel,2]),heel_z_span_0_4_cm=float(np.ptp(pts[t:t+5,heel,2])),toe_z_span_6_7_cm=float(np.ptp(pts[t+6:t+8,ball,2])),toe_z_span_4_9_cm=float(np.ptp(pts[t+4:t+10,ball,2])),minY_0_9_cm=l[t:t+10,j].tolist()))
    return d
def seam(p,q):
    u=world(p[-1])[:,:3,3];v=world(q[0])[:,:3,3]
    diff=norm((u-u[0])-(v-v[0]),axis=1).max()*10
    a,b=stats(p),stats(q)
    return dict(max_joint_offset_mm=float(diff),root_speed_in_out_mps=[float(a[3][-1]),float(b[3][0])],knee_delta_in_out_deg=np.array([a[-1][-1]-a[-1][-2],b[-1][1]-b[-1][0]]).tolist())
out=root/'review';out.mkdir(exist_ok=True)
rows=[];report={'clips':{},'seams':{},'MSB_RUN_events':{},'sha256':{}}
old={i:original(i) for i in range(1,13)}
new={i:decode(native/f) for i,f in enumerate(files,1)}
src=json.loads((reference/'original.json').read_text())['clips']
for i,f in enumerate(files,1):
    label=src[i-1]['name']
    path=(reference if i<=4 else native)/f
    assert digest(path)==src[i-1]['sha256']
    assert np.array_equal(np.load(root/'decoded'/(label+'.npz'))['local_matrices'],new[i])
    if i<=4:
        assert digest(native/f)==digest(root/'candidate'/f)
        for key in ['name','next','layer','frames','fps','sourcefps','cs']:
            assert load_man(path)[key]==load_man(native/f)[key]
        assert np.array_equal(old[i][:,:,:,3],new[i][:,:,:,3])
        assert np.array_equal(np.delete(old[i],bones,axis=1),np.delete(new[i],bones,axis=1))
        idx=[0,16,32] if i<=2 else [0,16]
        assert np.array_equal(old[i][idx],new[i][idx])
        assert stats(new[i])[2].min()> (-.04 if i<=2 else -.24)
        if i>=3:assert stats(new[i])[2][1:-1].min()>0
    report['clips'][label]={v:measure(p[i],i,label,v) for v,p in [('0.4.3',old),('R1',new)]}
assert np.array_equal(new[1][:,26:],new[2][:,26:])
for n in (1,2):
    for k,j in [(n,0),(n+2,0),(2*n+3,0),(2*n+4,16),(n+8,0),(n+10,0)]:
        key=('%02d to %02d at %d'%(n,k,j)) if 5<=k<=8 else ('%02d to %02d at %d'%(k,n,j))
        res={}
        for v,c in [('0.4.3',old),('R1',new)]:
            if 5<=k<=8:res[v]=seam(c[n][:(j or 32)+1],c[k])
            else:res[v]=seam(c[k],c[n])
        assert res['R1']['max_joint_offset_mm']<.1
        for field in ('max_joint_offset_mm','root_speed_in_out_mps'):assert res['0.4.3'][field]==res['R1'][field]
        report['seams'][key]=res
for k,d in chunks((native/'G2NR_SPRINT.MSB').read_bytes()):
    if k==0xf520:label=d.split(b'\n')[0].decode()
    if k==0xf5a2 and d[4:8]==b'RUN\n':report['MSB_RUN_events'].setdefault(label,[]).append(struct.unpack_from('<I',d)[0])
for f in ['S_RUNL','S_MAGRUNL']:assert report['MSB_RUN_events'][f]==[1,17]
for f in sorted(native.iterdir()): report['sha256'][f.name]=digest(f)
assert digest(native/'G2NR_SPRINT.MSB')==digest(root/'candidate'/'G2NR_SPRINT.MSB')
(out/'report.json').write_text(json.dumps(report,indent=2))
with (out/'frames.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow('clip version frame time_s root_z_cm minY_L_cm minY_R_cm kneeFlex_L_deg kneeFlex_R_deg heel_L_z_cm heel_R_z_cm toe_L_z_cm toe_R_z_cm trunk_pitch_deg trunk_roll_deg'.split())
    for r in rows:w.writerow([round(float(v),5) if isinstance(v,float) else v for v in r])
print('All checks passed')
