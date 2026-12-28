"""Add a head-anchored tassel using a Source 2 finite-element rod.

The pivot is a render bone. Its virtual endpoint lives entirely in the
finite-element solver. This is the topology of the Deadpack cable control,
including a maximum offset from its animated goal for sudden movement.
"""
import math
import struct

import kvread
import lz4.block
import s2

BONE = 'santahats_bend'
END = '$cc'+BONE+'_Ctr'
U = kvread.UInt32


def _check(cond, msg):
    if not cond:
        raise ValueError('Hat motion: '+msg)


def token(name):
    """Case-insensitive Source 2 string token."""
    b = name.encode().lower()
    h = 0x31415926 ^ len(b)

    def multiply(x):
        return (x*0x5bd1e995) & 0xffffffff

    for i in range(0,len(b),4):
        word = int.from_bytes(b[i:i+4],'little')
        if i+4 <= len(b):
            k = multiply(word)
            h = multiply(h) ^ multiply(k ^ (k >> 24))
        else:
            h = multiply(h ^ word)
    h = multiply(h ^ (h >> 13))
    return U(h ^ (h >> 15))


def _array(values, subtype=5):
    a = kvread.Array(values)
    a.kind, a.element = (24 if subtype in (6,9,25) else 25), (subtype,0)
    return a


def _pack(phys, old):
    """Recompress KV lanes, retaining every original collision frame verbatim."""
    fmt = kvread._HEADER
    old_h = fmt.unpack_from(old)
    _check(old_h[2:5] in ((1,0,16384),(2,0,0)), 'unknown PHYS compression')
    raw = kvread.dumps(phys)
    h = list(fmt.unpack_from(raw))
    _check(h[13:15] == list(old_h[13:15]), 'unexpected collision blob change')
    split = fmt.size + h[17]
    first = raw[fmt.size:split]
    second = raw[split:split+h[19]]
    end = fmt.size + old_h[18] + old_h[20]
    tail = old[end:]
    if old_h[16]:
        second_old = lz4.block.decompress(old[fmt.size+old_h[18]:end], uncompressed_size=old_h[19])
        n = old_h[16]
        _check(second_old[-n-h[13]*4-4:-n] == second[-h[13]*4-4:], 'changed PHYS blob lengths')
        second += second_old[-n:]
        h[16], h[19], h[11] = n, len(second), len(first)+len(second)
    if old_h[2] == 2:
        import zstandard
        encode = zstandard.ZstdCompressor(level=4).compress
    else:
        encode = lambda b: lz4.block.compress(b,store_size=False)
    one,two = encode(first),encode(second)
    h[2],h[4] = old_h[2],old_h[4]
    h[12],h[18],h[20] = old_h[12]-old_h[18]-old_h[20]+len(one)+len(two),len(one),len(two)
    packed = fmt.pack(*h)+one+two+tail
    _check(kvread.loads(packed) == phys, 'PHYS round trip failed')
    return packed


def _empty(stem):
    """A collider-free solver for rigs with no current FE controls."""
    arrays = """
    CtrlHash CtrlName Ropes NodeBases SimdNodeBases Quads SimdQuads SimdTris
    Prisms PrismVolumes SimdPrisms SimdPrismVolumes SimdRods SimdRodsAnim
    InitPose Rods Twists HingeLimits AntiTunnelBytecode DynKinLinks BoneMergeLinks
    AntiTunnelProbes AntiTunnelTargetNodes NodeStrayBoxes AxialEdges NodeInvMasses
    CtrlOffsets CtrlOsOffsets FollowNodes CollisionPlanes NodeIntegrator
    SpringIntegrator SimdSpringIntegrator WorldCollisionParams LegacyStretchForce
    NodeCollisionRadii DynNodeFriction LocalRotation LocalForce TaperedCapsuleStretches
    TaperedCapsuleRigids SphereRigids WorldCollisionNodes TreeParents TreeCollisionMasks
    TreeChildren FreeNodes FitMatrices FitWeights ReverseOffsets AnimStrayRadii
    SimdAnimStrayRadii KelagerBends CtrlSoftOffsets JiggleBones SourceElems
    GoalDampedSpringIntegrators Tris SDFRigids BoxRigids DynNodeVertexSet
    VertexSetNames RigidColliderPriorities MorphLayers MorphSetData VertexMaps
    VertexMapValues Effects LockToParent LockToGoal SkelParents DynNodeWindBases
    SelfCollisionLayers"""
    uints = """
    StaticNodeFlags DynamicNodeFlags NodeCount StaticNodes RotLockStaticNodes
    FirstPositionDrivenNode SimdTriCount1 SimdTriCount2 SimdQuadCount1 SimdQuadCount2
    QuadCount1 QuadCount2 TreeDepth NodeBaseJiggleboneDependsCount RopeCount
    TriCount1 TriCount2 ReservedUint8 ExtraPressureIterations ExtraGoalIterations
    ExtraIterations RodVelocitySmoothIterations QuadVelocitySmoothIterations"""
    floats = """
    LocalForce LocalRotation InternalPressure DefaultTimeDilation Windage WindDrag
    DefaultSurfaceStretch DefaultThreadStretch DefaultGravityScale DefaultVelAirDrag
    DefaultExpAirDrag DefaultVelQuadAirDrag DefaultExpQuadAirDrag RodVelocitySmoothRate
    QuadVelocitySmoothRate AddWorldCollisionRadius DefaultVolumetricSolveAmount
    MotionSmoothCDT LocalDrag1"""
    f = {'m_'+k:[] for k in arrays.split()}
    f.update({'m_n'+k:U(0) for k in uints.split()})
    f.update({'m_fl'+k:0. for k in floats.split()})
    f.update(m_flLocalForce=1., m_flDefaultGravityScale=1., m_flAddWorldCollisionRadius=2.,
             m_nStaticNodeFlags=U(128), m_nDynamicNodeFlags=U(8320),
             m_VertexSetNames=_array([token(stem)],12),
             m_SourceElems=_array([0]*4,12))
    return f


# Static nodes precede all dynamic nodes. Insert a new static pivot and
# a new dynamic endpoint together at that boundary. Existing dynamic nodes
# then all move by exactly two, including every vertex-map span.
_IDS = {'nNode','nNodeX0','nNodeX1','nNodeY0','nNodeY1','nNodeOrient','nNodeEnd',
        'nCtrlParent','nCtrlChild','nBoneCtrl','nTargetNode','nChildNode',
        'nVertexBase','nScaleSourceNode'}
_NODE_LISTS = ('m_SkelParents','m_FreeNodes','m_WorldCollisionNodes','m_LockToGoal')
_OPTIONAL_DYNAMIC = ('m_NodeCollisionRadii','m_DynNodeFriction','m_DynNodeVertexSet')
_RESERVED = """Prisms PrismVolumes SimdPrisms SimdPrismVolumes AntiTunnelBytecode
DynKinLinks BoneMergeLinks AntiTunnelProbes AntiTunnelTargetNodes NodeStrayBoxes
AxialEdges CtrlOsOffsets FollowNodes SpringIntegrator SimdSpringIntegrator
LegacyStretchForce LocalRotation LocalForce TaperedCapsuleStretches JiggleBones
GoalDampedSpringIntegrators SDFRigids MorphLayers MorphSetData SelfCollisionLayers""".split()


def _shift(f, st, n):
    def move(x):
        if isinstance(x,list):
            x[:] = [move(k) for k in x]
            return x
        _check(-1 <= x < n,'invalid node reference')
        return U(x+2) if x>=st else x

    _check(all(not f['m_'+k] for k in _RESERVED), 'unknown solver data')
    _check(all(item['nVertexBase'] >= st for item in f['m_VertexMaps']), 'static vertex map')
    for rows in f.values():
        if isinstance(rows,list) and rows and isinstance(rows[0],dict):
            for row in rows:
                for field in _IDS.intersection(row):
                    row[field] = move(row[field])
    for k in _NODE_LISTS:
        move(f[k])
    src = f['m_SourceElems']
    _check(len(src) == 4+sum(i*m for i,m in enumerate(src[:4],1)), 'unknown source topology')
    src[4:] = move(src[4:])
    ropes = f['m_Ropes']
    r = f['m_nRopeCount']
    _check((not ropes and not r) or (r and ropes[r-1]==len(ropes)), 'bad rope table')
    ropes[:] = [U(x+1) for x in ropes[:r]]+[U(len(ropes)+3)]+move(ropes[r:])+[U(st),U(st+1)]
    f['m_nRopeCount'] = U(r+1)


def _tree(f, dyn):
    """Keep the old collision tree as one exact subtree. Add an excluded leaf."""
    parents, masks, children = (f['m_'+s] for s in ('TreeParents','TreeCollisionMasks','TreeChildren'))
    if not dyn:
        _check(not parents and not masks and not children, 'unexpected collision tree')
        parents.append(U(65535))
        masks.append(U(0))
        return
    _check(len(parents)==len(masks)==2*dyn-1 and parents[-1]==65535 and
           len(children)==dyn-1, 'bad tree dimensions')
    depths = [0]*dyn
    for i,row in enumerate(children):
        a,b = row['nChild']
        _check(a!=b and parents[a]==parents[b]==dyn+i,'bad tree link')
        depths.append(max(depths[a],depths[b])+1)
        row['nChild'][:] = [U(a+1), U(b+1)]
    _check(depths[-1]==f['m_nTreeDepth'],'tree depth mismatch')
    root = 2*dyn
    parents[:] = [U(root)]+[U(x+1) for x in parents[:-1]]+[U(root),U(65535)]
    masks[:] = [U(0)]+masks+[masks[-1]]
    children.append(dict(nChild=_array([root-1,0],12)))
    f['m_nTreeDepth'] = U(depths[-1]+1)


def _tassel(f, pivot, tip, q, length, name, travel_limit):
    endpoint = '$cc'+name+'_Ctr'
    n,st = f['m_nNodeCount'],f['m_nStaticNodes']
    dyn = n-st
    _check(0<=f['m_nRotLockStaticNodes']<=st<=f['m_nFirstPositionDrivenNode']<=n,
           'unexpected node ranges')
    _check(all(token(k)==v for k,v in zip(f['m_CtrlName'],f['m_CtrlHash'])),
           'unrecognized node hashes')
    _check(not {token(name),token(endpoint)}.intersection(f['m_CtrlHash']), 'duplicate FE node')
    _shift(f,st,n)
    _tree(f,dyn)
    a,b = U(st),U(st+1)

    def integrator():
        return dict(flPointDamping=0.,flAnimationForceAttraction=.091125,
                    flAnimationVertexAttraction=.10988,flGravity=360.)

    insert = dict(m_CtrlName=[name,endpoint],m_CtrlHash=[token(name),token(endpoint)],
                  m_InitPose=[_array(list(p)+[1.]+q) for p in (pivot,tip)],
                  m_NodeInvMasses=[0.,1/(8.*length)],
                  m_SkelParents=[-1,int(a)],m_NodeIntegrator=[integrator(),integrator()])
    for k,values in insert.items():
        _check(len(f[k])==n, 'bad '+k+' count')
        f[k][st:st] = values
    wind = f['m_DynNodeWindBases']
    _check(len(wind)==dyn, 'bad wind table')
    wind.insert(0,dict(nNodeX0=b,nNodeX1=a,nNodeY0=U(0),nNodeY1=U(0)))
    for k in _OPTIONAL_DYNAMIC:
        if f[k]:
            _check(len(f[k])==dyn,'bad '+k+' count')
            f[k].insert(0,U(0) if k=='m_DynNodeVertexSet' else 0.)
    f['m_nNodeCount'] = U(n+2)
    f['m_nStaticNodes'] = U(st+1)
    f['m_nFirstPositionDrivenNode'] = U(f['m_nFirstPositionDrivenNode']+2)
    f['m_nDynamicNodeFlags'] = U(f['m_nDynamicNodeFlags']|128)
    f['m_CtrlOffsets'].append(dict(vOffset=_array([length,0.,0.]), nCtrlParent=a,nCtrlChild=b))

    # One independent SIMD batch, padded by repeating the final rod as in
    # native controls. Leave all pre-existing solver batches in their order.
    def lane(x):
        return _array([x]*4)
    def pair(x,y):
        return _array([_array([v]*4,12) for v in (x,y)],25)

    f['m_Rods'].append(dict(nNode=_array([a,b],12), flMinDist=length, flMaxDist=length,
                            flWeight0=0., flRelaxationFactor=1.))
    f['m_SimdRods'].append(dict(nNode=pair(a,b), f4MinDist=lane(length), f4MaxDist=lane(length),
                                f4Weight0=lane(0.), f4RelaxationFactor=lane(1.)))
    travel = min(travel_limit, .4*length)
    f['m_AnimStrayRadii'].append(dict(nNode=_array([b,b],12), flMaxDist=travel,
                                      flRelaxationFactor=.85))
    f['m_SimdAnimStrayRadii'].append(dict(nNode=pair(b,b),flMaxDist=lane(travel),
                                          flRelaxationFactor=lane(.85)))


def _unit(v):
    n = math.hypot(*v)
    _check(math.isfinite(n) and n>1e-9,'degenerate rotation')
    return [x/n for x in v]


def _orientation(frame):
    """Convert a proper row-major 3x3 rotation to XYZW, including half-turns."""
    (a,b,c),(d,e,f),(g,h,i) = frame
    candidates = [(1+a-e-i, b+d, c+g, h-f), (b+d,1+e-a-i,f+h,c-g),
                  (c+g,f+h,1+i-a-e,d-b), (h-f,c-g,d-b,1+a+e+i)]
    return _unit(max(candidates,key=lambda r:math.hypot(*r)))


def _dot(x,y):
    return sum(a*b for a,b in zip(x,y))


def _basis(pivot, tip):
    """Rope controls point their local positive X at the free endpoint."""
    delta = [b-a for a,b in zip(pivot,tip)]
    length = math.hypot(*delta)
    _check(1.<=length<=64.,'tip must be 1 to 64 units from pivot')
    x = _unit(delta)
    y = _unit([-x[1],x[0],0.] if abs(x[2])<.99 else [0.,x[2],-x[1]])
    z = [x[1]*y[2]-x[2]*y[1], x[2]*y[0]-x[0]*y[2], x[0]*y[1]-x[1]*y[0]]
    return [x,y,z],length


def install(blocks,data,head_index,head_bone,pivot,tip,name=BONE,travel_limit=4.):
    """Mutate the skeleton in DATA and replace only PHYS in blocks.

    Return the appended skeleton index and its corresponding MDAT bone.
    Both input points are in model space, before skinning.
    """
    sk = data['m_modelSkeleton']
    names = sk['m_boneName']
    index = len(names)
    _check(names[head_index]==head_bone['m_boneName'] and name not in names,
           'wrong parent or duplicate hat')
    _check(len(pivot)==len(tip)==3,'expected xyz')
    pivot,tip = list(map(float,pivot)),list(map(float,tip))
    axes,length = _basis(pivot,tip)
    q = _orientation(zip(*axes))
    inv = head_bone['m_invBindPose']
    rows = [inv[i:i+3] for i in (0,4,8)]
    _check(len(inv)==12 and all(abs(math.hypot(*r)-1.)<1.e-4 for r in rows),
           'non-unit bind transform')
    position = [_dot(row,pivot)+inv[4*i+3] for i,row in enumerate(rows)]
    rotation = _orientation([[_dot(row,col) for col in axes] for row in rows])
    inverse = [v for axis in axes for v in (*axis,-_dot(axis,pivot))]
    radius = length+4.
    bone = dict(m_boneName=name,m_parentName=names[head_index],m_invBindPose=inverse,
                m_bbox=dict(m_vecCenter=[length*.5,0.,0.],m_vecSize=[length*.5+4.,4.,4.]),
                m_flSphereRadius=radius)
    # Procedural, cloth-driven bone. Preserve the head's active detail levels.
    flags = U((sk['m_nFlag'][head_index]&0x7c00)|0x400088)
    fields = dict(m_boneName=name,m_nParent=head_index,m_boneSphere=radius,m_nFlag=flags,
                  m_bonePosParent=_array(position),m_boneRotParent=_array(rotation),
                  m_boneScaleParent=1.)
    _check(set(sk)==set(fields) and all(len(v)==index for v in sk.values()),'unexpected skeleton')
    indices = [i for i,(k,_) in enumerate(blocks) if k=='PHYS']
    _check(len(indices)==1,'expected one PHYS block')
    pos = indices[0]
    old = blocks[pos][1]
    phys = kvread.loads(old)
    if phys['m_pFeModel'] is None:
        phys['m_pFeModel'] = _empty(data['m_name'].split('/')[-1].split('.')[0])
    _check(0 < travel_limit <= 4., 'unsafe tip travel')
    _tassel(phys['m_pFeModel'],pivot,tip,q,length,name,travel_limit)
    packed = _pack(phys,old)
    for k,value in fields.items():
        sk[k].append(value)
    blocks[pos] = ('PHYS',packed)
    return index,bone
