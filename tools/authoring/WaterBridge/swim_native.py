import base as b, numpy as np, struct, zipfile, os
from scipy.spatial.transform import Rotation as R
from pathlib import Path
Z=zipfile.ZipFile(os.environ.get('G2NR_NATIVE_ZIP','water-work/native_stock.zip'))
def decode_native(file,vol='KM_Anims.mod'):
 data=Z.read('Data/'+vol+'/'+file);i=0;d={}
 while i<len(data):
  t,n=struct.unpack_from('<HI',data,i);d[t]=data[i+6:i+6+n];i+=6+n
 assert i==len(data)
 h=d[0xa020];e=h.index(b'\n',2)+1
 layer,nf,nn,fps,fs,mins,step=struct.unpack_from('<III4f',h,e)
 s=d[0xa090];cs=struct.unpack_from('<I',s,0)[0];assert cs==0xc63488c2
 ix=np.frombuffer(s,dtype='<u4',offset=4,count=nn)
 c=np.frombuffer(s,dtype='<u2',offset=4+4*nn,count=nf*nn*6).reshape(nf,nn,6)
 xyz=(c[:,:,:3].astype(float)-32767)*2.1/65535.
 q=np.concatenate([xyz,np.sqrt(np.clip(1-np.sum(xyz*xyz,axis=-1),0,1))[...,None]],axis=-1)
 m=np.repeat(b.B[None],nf,axis=0)
 m[:,ix,:3,:3]=R.from_quat(q.reshape(-1,4)).as_matrix().reshape(nf,nn,3,3).transpose(0,1,3,2)
 m[:,ix,:3,3]=(c[:,:,3:]*step+mins).transpose(1,0,2)
 return m,fps,ix,d
if __name__=='__main__':
 for f in ['HUMANS-S_SWIMF.MAN','HUMANS-S_WALKWL.MAN','HUMANS-S_SWIM.MAN']:
  a,fps,ix,d=decode_native(f);g=b.fk(a);mesh=b.skin(a)
  print(f,'fps',fps,'nodes absent',np.setdiff1d(np.arange(34),ix),'root travel',a[[0,-1],0,:3,3])
  for i in range(len(a)):
   print(i,*np.round([a[i,0,1,3],a[i,0,2,3],g[i,1,1,3],g[i,6,1,3],g[i,6,2,3]-a[i,0,2,3],*[mesh[i,k,1].min() for k in b.IDS]],1))
