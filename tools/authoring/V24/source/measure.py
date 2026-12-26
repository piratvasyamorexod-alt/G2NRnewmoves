from motion import *
ci,cn,cw,cp=map(np.asarray,zip(*[(i,node,wt,p) for i,ww in enumerate(coat_weights) for node,wt,p in ww]))
def skin_coat(g):
    v=np.zeros((len(coat_weights),3))
    out=np.einsum('wij,wj->wi',g[cn,:3,:3],cp)+g[cn,:3,3]
    np.add.at(v,ci,out*cw[:,None])
    return v
def meshes(p):
    g=world(p)
    for fn,ww in [(skin,weights),(skin_coat,coat_weights)]:
        pts=np.array([fn(x) for x in g])
        def indices(j):
            return np.array([i for i,w in enumerate(ww) if any(n==j for n,v,q in w)])
        soles=np.stack([pts[:,indices(j),1].min(1) for j in [28,32]],axis=1)
        hands=[pts[:,indices(j)] for j in [11,18]]
        yield pts,soles,hands
def changes(p):
    m=p[:,:,:3,:3]
    return np.degrees(R.from_matrix((m[1:]@m[:-1].swapaxes(-1,-2)).reshape(-1,3,3)).as_rotvec()).reshape(len(p)-1,34,3)
