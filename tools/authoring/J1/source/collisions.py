"""Non-coplanar edge vs face crossings of non-neighbour triangles."""
from analyze import *
from collections import Counter
owner=np.array([max(w,key=lambda x:x[1])[0] for w in weights])
group=np.array(['body']*8+['Larm']*7+['Rarm']*11+['Lleg']*4+['Rleg']*4)
owner_tri=np.array([Counter(j).most_common(1)[0][0] for j in group[owner[faces]]])
def dot(x,y):return np.sum(x*y,axis=-1)
def crosscheck(a,b):
    # Moller-Trumbore. Ignore coplanar contact and edges touching only at endpoints.
    u=b[:,1]-b[:,0];v=b[:,2]-b[:,0]
    hit=np.zeros(len(b),bool)
    for k in range(3):
        d=a[:,k-2]-a[:,k];s=a[:,k]-b[:,0]
        h=np.cross(d,v);q=np.cross(s,u)
        det=dot(u,h);inv=1/np.where(abs(det)<1e-8,1,det)
        x=dot(s,h)*inv;y=dot(d,q)*inv;t=dot(v,q)*inv
        hit|=(abs(det)>1e-8)&(x>1e-6)&(y>1e-6)&(x+y<1-1e-6)&(t>1e-6)&(t<1-1e-6)
    return hit
def intersect(v):
    tri=v[faces];lo=tri.min(1);hi=tri.max(1)
    # Sweep on the vertical axis
    order=np.argsort(lo[:,1]);counts=np.searchsorted(lo[order,1],hi[order,1],side='right')-np.arange(len(order))-1
    counts=np.maximum(counts,0)
    row=np.repeat(np.arange(len(order)),counts)
    col=row+1+np.arange(len(row))-np.repeat(np.cumsum(counts)-counts,counts)
    i,j=order[row],order[col]
    ok=(lo[i]<=hi[j]).all(1)&(lo[j]<=hi[i]).all(1)
    i=i[ok];j=j[ok]
    ok=~(faces[i,:,None]==faces[j,None,:]).any((1,2))
    i=i[ok];j=j[ok]
    ok=crosscheck(tri[i],tri[j])|crosscheck(tri[j],tri[i])
    return np.stack((i[ok],j[ok]),axis=1)
def check(p):
    r=[]
    for g in world(p):
        hit=intersect(skin(g))
        counts=Counter('-'.join(sorted(pair)) for pair in owner_tri[hit])
        r.append(dict(counts))
    return r
if __name__=='__main__':
    from motion import *
    for p in (original(1),make(1),make(2)):
        r=check(p)
        print([(k,[i for i,d in enumerate(r) if k in d]) for k in sorted(set().union(*r))])
