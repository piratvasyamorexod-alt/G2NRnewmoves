"""Preserve original R1 world pose while maintaining proven 0.4.27 root-Y handling.
Only root/pelvis translations are re-encoded (same MAN range)."""
import sys,struct,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path('r1g-work').resolve()))
import polish as p
root=Path('r1-final-release');out=root/'normalized';out.mkdir(exist_ok=True)
report={}
for f in sorted((root/'combined').glob('G2NR_SPRINT-*.MAN')):
 buf,c,m,bounds=p.read(f);o=p.read(root/'base'/f.name)[2]
 ch=p.chunks(buf);off,n=ch[0xa020];idx=buf.index(b'\n',off+2,off+n)+1
 _,nf,nn,fps,fs,mins,step=struct.unpack_from('<III4f',buf,idx)
 new=m.copy();new[:,0,1,3]=o[:,0,1,3]
 new[:,1,:3,3]+=np.einsum('tij,tj->ti',m[:,0,:3,:3].transpose(0,2,1),m[:,0,:3,3]-new[:,0,:3,3])
 oldc=c.copy()
 z=((new[:,:2,:3,3]-mins)/step).round()
 assert z.min()>=0 and z.max()<=65535
 c[:,:2,3:]=z.astype('<u2')
 assert np.array_equal(c[:,:,0:3],oldc[:,:,0:3])
 assert np.array_equal(c[:,2:],oldc[:,2:])
 dst=out/f.name;dst.write_bytes(buf)
 d=p.read(dst)[2]
 err=float(np.linalg.norm(p.fk(d)[:,1:,:3,3]-p.fk(m)[:,1:,:3,3],axis=-1).max()*10)
 assert err<.1,err
 # Bounds root-relative (changed root Y) recomputed at 800 Hz.
 ss=p.sample(d,np.arange((len(d)-1)*16+1)/16)
 vv=p.skin(ss)-ss[:,0,None,:3,3]
 box=np.array([np.minimum(bounds[0],vv.min((0,1))-.01),np.maximum(bounds[1],vv.max((0,1))+.01)])
 struct.pack_into('<6f',buf,idx+28,*box.ravel());dst.write_bytes(buf)
 report[f.name]={'absolute_pose_max_mm':err,'root_y_diff_from_0427_mm':float(abs(d[:,0,1,3]-o[:,0,1,3]).max()*10)}
 print(f.name,report[f.name],flush=True)
 if len(m)==33:assert np.ptp(d[:,0,1,3])==0
(root/'root-normalization.json').write_text(json.dumps(report,indent=2))
