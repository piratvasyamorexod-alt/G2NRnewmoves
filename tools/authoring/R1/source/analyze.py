from mesh import *
import json,hashlib
from scipy.spatial.transform import Slerp, RotationSpline
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
root=reference.parent
native=root/'native'
names,parents,bind,_,_,_,cs=load_mdh(native/'G2NR_SPRINT.MDH')
files=[p['native_file'] for p in json.loads((reference/'original.json').read_text())['clips']]
def world(p):return global_mats(p,parents)
def decode(path):
 a=load_man(path)
 assert a['cs']==cs and a['fps']==50.
 p=np.tile(bind,(a['frames'],1,1,1))
 p[:,a['nodes']]=a['local']
 p[:,:,:3,:3]=p[:,:,:3,:3].swapaxes(-1,-2)
 return p
def original(i):
 file=files[i-1]
 return decode((reference if i<=4 else native)/file)
def stats(p):
 g=world(p)
 xyz=g[:,:,:3,3]
 pts=np.array([skin(x) for x in g])
 low=np.stack([pts[:,q,1].min(1) for q in foot_groups],axis=1)
 speed=np.diff(xyz[:,0,2])*.5
 h=xyz[:,6]-xyz[:,1]
 angles=np.degrees(np.arctan2(h[:,[2,0]],h[:,1:2]))
 knees=[]
 for j in [26,30]:
  v=np.diff(xyz[:,j:j+3],axis=1);v/=np.linalg.norm(v,axis=-1,keepdims=True)
  knees.append(np.degrees(np.arccos(np.clip(np.sum(v[:,0]*v[:,1],axis=1),-1,1))))
 return xyz,pts,low,speed,angles,np.array(knees).T
