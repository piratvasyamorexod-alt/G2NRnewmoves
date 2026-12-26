"""Portable skinned GLB export of the exact V24 animation and preview costume.
ZenGin centimetres -> glTF metres; original joint names, skin and root travel.
The original weighted points differ slightly per influence in bind space;
glTF LBS uses their weighted average (max 2.91 mm discrepancy).
"""
from analyze import *
src=reference
import json, struct
from pathlib import Path
out=root/'scene';out.mkdir(exist_ok=True)
seq,exit_clip,entry=[decode(native/f) for f in files]
def join(*seqs):
    p=seqs[0].copy()
    for x in seqs[1:]:
        tail=x[1:].copy()
        tail[:,0,2,3]+=p[-1,0,2,3]-x[0,0,2,3]
        p=np.concatenate([p,tail])
    return p
clips={'01_Wade_loop':seq,'02_Entry':entry,'03_Exit':exit_clip,'04_Entry_cycle_exit':join(entry,seq,exit_clip)}
faces,mats,weights=armor(src/'KM_TRAVELER_COAT_04.MDM')
b=bind.copy();b[:,:3,3]*=.01
q=seq.copy();q[:,:,:3,3]*=.01
gb=global_mats(b,parents)
points=[];joints=[];wts=[]
for ww in weights:
    ws=np.array([w for _,w,_ in ww]); ws/=ws.sum()
    pts=np.array([gb[n,:3,:3]@(p*.01)+gb[n,:3,3] for n,_,p in ww])
    points.append((pts*ws[:,None]).sum(0))
    joints.append([n for n,_,_ in ww]+[0]*(4-len(ww)))
    wts.append(list(ws)+[0.]*(4-len(ww)))
points=np.asarray(points,dtype=np.float32);joints=np.asarray(joints,dtype=np.uint16);wts=np.asarray(wts,dtype=np.float32)
blob=bytearray()
doc={'asset':{'version':'2.0','generator':'G2NR Wading animation export'},'scene':0,'scenes':[{'name':'V24 urgent waist-deep wading','nodes':[]}],'nodes':[],'meshes':[],'materials':[],'skins':[],'animations':[],'bufferViews':[],'accessors':[]}
def acc(data,kind,component,*,target=None,bounds=False):
    a=np.ascontiguousarray(data);pad=(-len(blob))%4;blob.extend(b'\0'*pad);offset=len(blob);blob.extend(a.tobytes())
    view={'buffer':0,'byteOffset':offset,'byteLength':a.nbytes}
    if target:view['target']=target
    idx=len(doc['bufferViews']);doc['bufferViews'].append(view)
    item={'bufferView':idx,'componentType':component,'count':int(a.shape[0]),'type':kind}
    if bounds:item.update(min=np.min(a,axis=0).reshape(-1).astype(float).tolist(),max=np.max(a,axis=0).reshape(-1).astype(float).tolist())
    doc['accessors'].append(item);return len(doc['accessors'])-1
def material(name,color,rough=1.,alpha=False):
    x={'name':name,'pbrMetallicRoughness':{'baseColorFactor':color,'metallicFactor':0.,'roughnessFactor':rough},'doubleSided':True}
    if alpha:x['alphaMode']='BLEND'
    doc['materials'].append(x);return len(doc['materials'])-1
coatmat=[material('Leather trim',[.23,.20,.16,1]),material('Traveler coat',[.38,.33,.26,1])]
headmat=material('Head preview proxy',[.56,.36,.23,1]);watermat=material('Waterline - proxy only',[.06,.32,.4,.30],.35,True);bedmat=material('Waterbed',[.12,.15,.16,1.])
def normals(p,f):
    n=np.zeros_like(p)
    t=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    for i in range(3):np.add.at(n,f[:,i],t)
    return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-8)
pa=acc(points,'VEC3',5126,target=34962,bounds=True)
na=acc(normals(points,faces).astype('<f4'),'VEC3',5126,target=34962)
ja=acc(joints,'VEC4',5123,target=34962);wa=acc(wts,'VEC4',5126,target=34962)
prims=[]
for i in range(len(coatmat)):
    ia=acc(faces[mats==i].astype('<u2').reshape(-1),'SCALAR',5123,target=34963)
    prims.append({'attributes':{'POSITION':pa,'NORMAL':na,'JOINTS_0':ja,'WEIGHTS_0':wa},'indices':ia,'material':coatmat[i]})
doc['meshes'].append({'name':'KM Traveler Coat 04 - original rigged preview mesh','primitives':prims})
for i,name in enumerate(names):
    node={'name':name,'translation':b[i,:3,3].tolist(),'rotation':R.from_matrix(b[i,:3,:3]).as_quat().tolist()}
    children=[j for j,p in enumerate(parents) if p==i]
    if children:node['children']=children
    doc['nodes'].append(node)
ib=acc(np.linalg.inv(gb).transpose(0,2,1).astype('<f4').reshape(-1,16),'MAT4',5126)
doc['skins'].append({'name':'Original Gothic 34-joint skeleton','inverseBindMatrices':ib,'joints':list(range(len(names))),'skeleton':0})
doc['scenes'][0]['nodes'].append(0)
doc['nodes'].append({'name':'Traveler coat skin','mesh':0,'skin':0})
doc['scenes'][0]['nodes'].append(len(doc['nodes'])-1)
def rigid_mesh(name,p,f,mat,parent=None):
    p=np.asarray(p,dtype='<f4');f=np.asarray(f,dtype='<u2')
    pp=acc(p,'VEC3',5126,target=34962,bounds=True)
    nn=acc(normals(p,f).astype('<f4'),'VEC3',5126,target=34962)
    ii=acc(f.reshape(-1),'SCALAR',5123,target=34963)
    mesh=len(doc['meshes']);doc['meshes'].append({'name':name,'primitives':[{'attributes':{'POSITION':pp,'NORMAL':nn},'indices':ii,'material':mat}]})
    node=len(doc['nodes']);doc['nodes'].append({'name':name,'mesh':mesh})
    if parent is None:doc['scenes'][0]['nodes'].append(node)
    else:doc['nodes'][parent].setdefault('children',[]).append(node)
# Simple 3D head proxy replacing the 2D silhouette used in GIFs. Not a game head asset.
p=[];f=[];rows=12;cols=20
for i in range(rows+1):
    phi=np.pi*i/rows
    for j in range(cols):
        th=2*np.pi*j/cols
        p.append([.071+.108*np.cos(phi),.078*np.sin(phi)*np.cos(th),.091*np.sin(phi)*np.sin(th)])
for i in range(rows):
    for j in range(cols):
        a=i*cols+j;b0=i*cols+(j+1)%cols;c=(i+1)*cols+j;d=(i+1)*cols+(j+1)%cols
        if i>0:f.append([a,c,b0])
        if i<rows-1:f.append([b0,c,d])
rigid_mesh('Head - illustrative proxy',p,f,headmat,parent=6)
# Water plane is just a reference plane; it can be hidden in Blender.
def plane(name,y,mat):
    rigid_mesh(name,[[-1.8,y,-1.2],[1.8,y,-1.2],[1.8,y,3.8],[-1.8,y,3.8]],[[0,2,1],[0,3,2]],mat)
level=1.02
plane(f'Water level ({level:.2f} m)',level,watermat);plane('Waterbed',-.002,bedmat)
for label,clip in clips.items():
    q=clip.copy()
    q[:,:,:3,3]*=.01
    ts=acc((np.arange(len(q),dtype=np.float32)/50),'SCALAR',5126,bounds=True)
    anim={'name':label,'samplers':[],'channels':[]}
    for j in range(len(names)):
        qr=R.from_matrix(q[:,j,:3,:3]).as_quat()
        for i in range(1,len(qr)):
            if qr[i]@qr[i-1]<0:qr[i]*=-1
        for path,arr,kind in [('translation',q[:,j,:3,3],'VEC3'),('rotation',qr,'VEC4')]:
            output=acc(arr.astype('<f4'),kind,5126)
            sampler=len(anim['samplers']);anim['samplers'].append({'input':ts,'output':output,'interpolation':'LINEAR'})
            anim['channels'].append({'sampler':sampler,'target':{'node':j,'path':path}})
    doc['animations'].append(anim)
doc['buffers']=[{'byteLength':len(blob)}]
js=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8');js+=b' '*((-len(js))%4);blob+=b'\0'*((-len(blob))%4)
f=out/'G2NR-wading-V24.glb';f.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(blob))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
# Save actual per-frame world skeleton for Blender import validation.
np.savez_compressed(out/'reference.npz',names=names,**{label:global_mats(clip,parents)[:,:,:3,3]*.01 for label,clip in clips.items()})
print(f,'bytes',f.stat().st_size,'joints',len(names),'vertices',len(points),'clips',len(clips))
