"""Check stock physics and the new single-bone tassel after decoding PHYS."""
import math
import motion


def _require(ok, field):
    if not ok:
        raise ValueError('PHYS validation failed for '+field)


def _ropes(f):
    table = f['m_Ropes']
    n = f['m_nRopeCount']
    start = n
    ropes = []
    for end in table[:n]:
        _require(start < end <= len(table), 'rope offsets')
        ropes.append([f['m_CtrlName'][i] for i in table[start:end]])
        start = end
    _require(start==len(table), 'rope entries')
    return ropes


def _tree(f):
    parents, children, masks = [f['m_'+k] for k in ('TreeParents','TreeChildren','TreeCollisionMasks')]
    dynamic = f['m_nNodeCount'] - f['m_nStaticNodes']
    _require(dynamic > 0 and len(parents)==len(masks)==2*dynamic-1 and
             len(children)==dynamic-1 and parents[-1]==65535,'tree geometry')
    tree = [(mask,n) for mask,n in zip(masks,f['m_CtrlName'][f['m_nStaticNodes']:])]
    depth = [0]*dynamic
    visited = set()
    for row in children:
        a,b = row['nChild']
        _require(0<=a<len(tree) and 0<=b<len(tree) and a!=b and
                 parents[a]==parents[b]==len(tree) and not visited.intersection([a,b]),
                 'tree parents')
        visited.update((a,b))
        depth.append(1+max(depth[a],depth[b]))
        tree.append((masks[len(tree)],tree[a],tree[b]))
    _require(len(visited)==len(parents)-1 and depth[-1]==f['m_nTreeDepth'], 'tree coverage')
    return tree[-1]


def _reference(name, old_id, new_id, first):
    if isinstance(old_id,list):
        _require(len(old_id)==len(new_id),name)
        for a,b in zip(old_id,new_id):
            _reference(name,a,b,first)
    else:
        _require(new_id == old_id + (2 if old_id>=first else 0), name)


def _same_rows(key, old, new, first):
    _require(len(old)==len(new), key+' length')
    for x,y in zip(old,new):
        if not isinstance(x,dict):
            _require(x==y,key)
            continue
        _require(x.keys()==y.keys(),key+' fields')
        for k,v in x.items():
            if (k.startswith('nNode') and not k.startswith('nNodeList')) or k in {
                'nCtrlParent','nCtrlChild','nBoneCtrl','nTargetNode',
                'nVertexBase','nScaleSourceNode','nChildNode'}:
                _reference(key+'.'+k,v,y[k],first)
            else:
                _require(v==y[k],key+'.'+k)


def verify(before, after, name, stem):
    """Check existing PHYS data using node identities, tree topology and values."""
    endpoint = '$cc'+name+'_Ctr'
    _require(before.keys()==after.keys(), 'top-level fields')
    for key, old in before.items():
        if key!='m_pFeModel':
            _require(old==after[key],key)
    f = after['m_pFeModel']
    old = before['m_pFeModel'] or motion._empty(stem)
    _require(old.keys()==f.keys(), 'solver schema')
    i = old['m_nStaticNodes']
    j = i+1
    _require(f['m_CtrlName'][i:i+2]==[name,endpoint] and
             f['m_CtrlHash'][i:i+2]==list(map(motion.token,[name,endpoint])),
             'new controls')
    _require(f['m_SkelParents'][i:i+2]==[-1,i] and f['m_NodeInvMasses'][i]==0. and
             f['m_NodeInvMasses'][j]>0.,'tassel parent and masses')
    _require(_ropes(f)==_ropes(old)+[[name,endpoint]],'rope identities')
    root = _tree(f)
    if old['m_nNodeCount']:
        _require(root[1]==_tree(old) and root[2]==(0,endpoint) and
                 root[0]==root[1][0],'original collision tree')
    else:
        _require(root==(0,endpoint),'single endpoint without collision')
    _require(f['m_nDynamicNodeFlags']==old['m_nDynamicNodeFlags']|128,'solver options')
    _require(f['m_nNodeCount']==old['m_nNodeCount']+2 and f['m_nStaticNodes']==j and
             f['m_nFirstPositionDrivenNode']==old['m_nFirstPositionDrivenNode']+2,
             'solver ranges')
    poses = f['m_InitPose']
    length = math.dist(poses[i][:3],poses[j][:3])
    x,y,z,w = poses[i][4:]
    direction = (1.-2.*(y*y+z*z),2.*(x*y+w*z),2.*(x*z-w*y))
    _require(1.-1.e-4 <= length <= 64.01 and abs(math.hypot(x,y,z,w)-1)<1.e-4 and
             all(abs(poses[i][k]+length*direction[k]-poses[j][k])<1.e-3 for k in range(3)),
             'rest pose direction')
    ctrl = f['m_CtrlOffsets'][-1]
    rod = f['m_Rods'][-1]
    radius = f['m_AnimStrayRadii'][-1]
    _require(ctrl['nCtrlParent']==i and ctrl['nCtrlChild']==j and
             math.dist(ctrl['vOffset'],[length,0.,0.]) < .001 and rod['nNode']==[i,j]
             and abs(rod['flMaxDist']-length)<.001 and rod['flMaxDist']==rod['flMinDist']
             and rod['flWeight0']==0. and radius['nNode']==[j,j]
             and 0.<radius['flMaxDist']<=.4001*length, 'constrained endpoint')
    for key,single in [('m_SimdRods',rod),('m_SimdAnimStrayRadii',radius)]:
        item = f[key][-1]
        _require(item['nNode']==[[n]*4 for n in single['nNode']], key+' endpoints')
        for field,values in item.items():
            if field!='nNode':
                _require(values==[single[field.replace('f4','fl')]]*4, key+'.'+field)
    for key, a in old.items():
        b = f[key]
        if key in ('m_nNodeCount','m_nStaticNodes','m_nDynamicNodeFlags',
                   'm_nFirstPositionDrivenNode','m_nTreeDepth','m_TreeParents',
                   'm_TreeCollisionMasks','m_TreeChildren','m_Ropes','m_nRopeCount'):
            continue
        if not isinstance(a,list):
            _require(a==b,key)
            continue
        if key in ('m_CtrlName','m_CtrlHash','m_NodeIntegrator','m_InitPose',
                   'm_NodeInvMasses','m_SkelParents'):
            b = b[:i]+b[i+2:]
        if key=='m_DynNodeWindBases' or (key in ('m_NodeCollisionRadii','m_DynNodeFriction',
                                                 'm_DynNodeVertexSet') and a):
            b = b[1:]
        if key in ('m_CtrlOffsets','m_Rods','m_SimdRods','m_AnimStrayRadii','m_SimdAnimStrayRadii'):
            b = b[:-1]
        if key in ('m_SkelParents','m_FreeNodes','m_WorldCollisionNodes','m_LockToGoal'):
            _reference(key,a,b,i)
        elif key=='m_SourceElems':
            _require(a[:4]==b[:4],key+' counts')
            _reference(key,a[4:],b[4:],i)
        else:
            _same_rows(key,a,b,i)
