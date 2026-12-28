"""Pack the original Santa hat as a rigid Source 2 model and lit material.

The MDAT, CTRL and material fields follow the moddable client schemas for
f01138fa (modellib and materialsystem2). No other models are read or patched.
One UV atlas lets the crown, band and bobble share a single draw call.
"""
from math import ceil, floor, hypot, isfinite, sin, tau
from struct import Struct, pack

from s2 import Resource, kv3, red2, resource, rerl

MODEL = "models/santahats/cap.vmdl"
BASE = "materials/santahats/cap"
MATERIAL = BASE + ".vmat"
SIDE = 256
# Each row range reserves padding between the three UV islands at small mips.
BANDS = [(0, 128, 16), (128, 192, 10), (192, 256, 10)]
MASK = (1 << 64) - 1
# DXGI format IDs 6, 2, 16 = float3, float4, float2.
VERTEX = Struct("<12f")
FIELDS = (
    ("POSITION", "PosXyz", "vPositionOs", 6, 0),
    ("NORMAL", "Normal", "vNormalOs", 6, 12),
    ("TANGENT", "TangentU_SignV", "vTangentUOs_flTangentVSign", 2, 24),
    ("TEXCOORD", "LowPrecisionUv", "vTexCoord", 16, 40),
)


RIGID_FIELDS = (
    ("POSITION", "PosXyz", "vPositionOs", 6, 0),
    ("TEXCOORD", "LowPrecisionUv", "vTexCoord", 37, 12),
    ("NORMAL", "CompressedTangentFrame", "nPackedFrame", 42, 16),
    ("BLENDINDICES", "BlendIndices", "vBlendIndices", 30, 20),
)


def _atlas_uv(vertices, triangles):
    # Find islands independently of tessellation. Their order in hat.mesh()
    # is crown, cuff, bobble. The three charts each cover their full UV square.
    parent = list(range(len(vertices)))

    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c, _ in triangles:
        parent[find(b)] = parent[find(c)] = find(a)
    islands = {}
    uv = []
    for i, point in enumerate(vertices):
        island = islands.setdefault(find(i), len(islands))
        lo, hi, pad = BANDS[island]
        u, v = point[6:8]
        uv.append((u, (lo + pad + v * (hi - lo - 2 * pad)) / SIDE))
    if len(islands) != len(BANDS):
        raise ValueError("Expected three separate UV islands")
    return uv


def _byte(value):
    return min(255, max(0, round(value)))


def _fabric(vertices, triangles, uv):
    """Interpolate the artist's sRGB fold shadows and add fine pile variation."""
    colors = [None] * (SIDE * SIDE)
    pixels = [(u * SIDE - .5, v * SIDE - .5) for u, v in uv]
    for a, b, c, _ in triangles:
        x0, y0 = pixels[a]
        x1, y1 = pixels[b]
        x2, y2 = pixels[c]
        xlo, xhi = ceil(min(x0, x1, x2)), floor(max(x0, x1, x2))
        ylo, yhi = ceil(min(y0, y1, y2)), floor(max(y0, y1, y2))
        det = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)
        if det <= 0:
            raise ValueError("Hat surface requires positive UV winding")
        for y in range(ylo, yhi + 1):
            for x in range(xlo, xhi + 1):
                s = ((x-x0)*(y2-y0) - (x2-x0)*(y-y0)) / det
                t = ((x1-x0)*(y-y0) - (x-x0)*(y1-y0)) / det
                if min(s, t, 1 - s - t) >= -1e-7:
                    colors[y*SIDE + x] = tuple(
                        vertices[a][i]*(1-s-t) + vertices[b][i]*s + vertices[c][i]*t
                        for i in range(8, 11))

    # Extend island edges through the gutter. Treat the pinched poles as edges.
    for lo, hi, pad in BANDS:
        for x in range(SIDE):
            mid = (lo + hi) // 2
            for direction in (-1, 1):
                last = colors[mid*SIDE+x]
                if last is None:
                    raise ValueError("Missing fabric colour at island centre")
                for y in range(mid, lo-1 if direction < 0 else hi, direction):
                    idx = y*SIDE+x
                    last = colors[idx] = colors[idx] or last
    albedo, normal = bytearray(), bytearray()
    state = 317
    for i, rgb in enumerate(colors):
        y, x = divmod(i, SIDE)
        fur = y >= BANDS[1][0]
        state = (1664525*state + 1013904223) & 0xffffffff
        fiber = ((state >> 16)/32768 - 1)
        grain = (state & 65535)/32768 - 1
        tuft = sin(tau*x/8 + 2*sin(tau*y/16) + .43*fiber)
        strength = .021 if fur else .012
        weight = 1 + strength*(.82*fiber + .63*tuft)
        albedo.extend(_byte(channel*255*weight) for channel in rgb)
        albedo.append(0)  # Alpha stores metalness on opaque PBR materials.
        # PBR samples R/G as a hemi-octahedral tangent-space normal and B
        # as isotropic roughness. Keep fur softer than the velvet.
        amplitude = 5 if fur else 2
        normal.extend((_byte(127.5 + amplitude*grain), _byte(127.5 + amplitude*fiber),
                       _byte((229 if fur else 198) + 7*tuft), 255))
    return bytes(albedo), bytes(normal)


def _texture(pixels, side, linear=False):
    """Uncompressed RGBA8888. The smallest mip follows the resource header."""
    levels = []
    n = side
    while n > 0:
        if len(pixels) != n*n*4:
            raise ValueError("Texture size mismatch")
        levels.append(pixels)
        n //= 2
        if n:
            down = bytearray()
            for y in range(n):
                for x in range(n):
                    p = (y*2*(2*n) + x*2)*4
                    for k in range(p, p+4):
                        down.append((pixels[k] + pixels[k+4] +
                                     pixels[k+n*8] + pixels[k+n*8+4] + 2)//4)
            pixels = bytes(down)
    avg = [c/255.0 for c in levels[-1]]
    # VTEX version, linear API flag, reflectivity, width/height/depth, format,
    # mip count, picmip, optional metadata offset and count.
    header = pack("<HH4fHHHBBIII", 1, 512 if linear else 0, *avg,
                  side, side, 1, 4, len(levels), 0, 0, 0)
    container = resource(1, [("RED2", red2("CompileTexture")), ("DATA", header)])
    return container + b"".join(reversed(levels))


def _material(layout=FIELDS):
    bindings = {
        "g_tColor": BASE + "_color.vtex",
        "g_tNormalRoughness": BASE + "_normal.vtex",
        "g_tAmbientOcclusion": BASE + "_white.vtex",
        "g_tTintMaskRimLightMask": BASE + "_white.vtex",
        "g_tNprOutlineMask": BASE + "_white.vtex",
        "g_tNprTransmissiveColor": BASE + "_black.vtex",
    }
    textures = [dict(m_name=name, m_pValue=Resource(path))
                for name, path in bindings.items()]
    ints = {"F_USE_NPR_LIGHTING": 1, "F_USE_STATUS_EFFECTS_PROXY": 1,
            "g_bMaskColorTint1": 1}
    attrs = {"RepresentativeTextureWidth": SIDE, "RepresentativeTextureHeight": SIDE,
             "BindlessResources": 1, "ForwardLayerOnly": 1, "NprLitOutline": 1,
             "PerVertexLighting": 0, "SupportsLightmapping": 0, "translucent": 0}
    vecs = ["g_vColorTint1", "g_vAlbedoContrastSaturationBrightness1",
            "g_vNPRRimLightTint1", "g_vAlbedoTexcoordScale1", "g_vNormalTexcoordScale1"]
    data = dict(
        m_materialName=MATERIAL, m_shaderName="pbr.vfx",
        m_intParams=[dict(m_name=k, m_nValue=v) for k, v in ints.items()],
        m_floatParams=[], m_vectorParams=[dict(m_name=k, m_value=[1.]*4) for k in vecs],
        m_textureParams=textures, m_dynamicParams=[], m_dynamicTextureParams=[],
        m_intAttributes=[dict(m_name=k, m_nValue=v) for k, v in attrs.items()],
        m_floatAttributes=[], m_vectorAttributes=[],
        m_textureAttributes=[dict(m_name="RepresentativeTexture",
                                  m_pValue=Resource(bindings["g_tColor"]))],
        m_stringAttributes=[], m_renderAttributesUsed=[])
    fields = [dict(m_pName=name, m_pSemantic=shader, m_pD3DSemanticName=sem,
                   m_nD3DSemanticIndex=0) for sem, shader, name, _, _ in layout]
    signature = dict(m_elems=fields, m_depth_elems=[f for f in fields if f['m_pD3DSemanticName'] in ('POSITION','BLENDINDICES')])
    return resource(1, [("RERL", rerl(sorted(set(bindings.values())))),
                        ("RED2", red2("CompileMaterial")), ("DATA", kv3(data)),
                        ("INSG", kv3(signature))])


def _vertices(vertices, triangles, uv, radius, lift):
    tangents = [[0., 0., 0.] for _ in vertices]
    for a, b, c, _ in triangles:
        du1, dv1 = (uv[b][j]-uv[a][j] for j in range(2))
        du2, dv2 = (uv[c][j]-uv[a][j] for j in range(2))
        inv = 1 / (du1*dv2 - du2*dv1)
        for j in range(3):
            tangent = ((vertices[b][j]-vertices[a][j])*dv2 -
                       (vertices[c][j]-vertices[a][j])*dv1)*inv
            for k in (a, b, c):
                tangents[k][j] += tangent
    data = bytearray()
    for vert, tangent, tex in zip(vertices, tangents, uv):
        x, y, z, nx, ny, nz = vert[:6]
        d = sum(t*n for t, n in zip(tangent, (nx, ny, nz)))
        ortho = [t-d*n for t, n in zip(tangent, (nx, ny, nz))]
        length = hypot(*ortho)
        tangent = [q/length for q in ortho]
        data += VERTEX.pack(x*radius, y*radius, z*radius+lift, nx, ny, nz,
                            *tangent, 1., *tex)
    return bytes(data)


def _buffer(block, count, size, usage, fields=()):
    return dict(m_nBlockIndex=block, m_nElementCount=count, m_nElementSizeInBytes=size,
                m_bMeshoptCompressed=False, m_bMeshoptIndexSequence=False,
                m_nMeshoptMeshletEncodeVersion=-1, m_bCompressedZSTD=False,
                m_bCreateBufferSRV=True, m_bCreateBufferUAV=False,
                m_bCreateRawBuffer=True, m_bCreatePooledBuffer=False, m_nBufferUsage=usage,
                m_inputLayoutFields=[dict(
                    m_pSemanticName=sem, m_nSemanticIndex=0, m_nOffset=offset,
                    m_nSlot=0, m_nSlotType="RENDER_SLOT_PER_VERTEX",
                    m_Format=fmt, m_nInstanceStepRate=0, m_szShaderSemantic=shader)
                    for sem, shader, _, fmt, offset in fields])


def _model(verts, indices, model_path, radius):
    n, m = len(verts)//VERTEX.size, len(indices)//2
    axes = list(zip(*(v[:3] for v in VERTEX.iter_unpack(verts))))
    low, high = [min(x) for x in axes], [max(x) for x in axes]
    info = dict(m_nFlags=8388608, m_vHullMin=low, m_vHullMax=high, m_vViewMin=low,
                m_vViewMax=high, m_flMass=0., m_vEyePosition=[0.]*3,
                m_flMaxEyeDeflection=0., m_sSurfaceProperty="cloth", m_keyValueText="")
    data = dict(
        m_name=model_path, m_modelInfo=info, m_ExtParts=[],
        m_refMeshes=[Resource("")], m_refMeshGroupMasks=[MASK],
        m_refPhysGroupMasks=[], m_refLODGroupMasks=[255], m_lodGroupSwitchDistances=[],
        m_refPhysicsData=[], m_refPhysicsHitboxData=[], m_refAnimGroups=[],
        m_refSequenceGroups=[], m_meshGroups=[], m_materialGroups=[],
        m_nDefaultMeshGroupMask=MASK,
        m_modelSkeleton=dict(m_boneName=[], m_nParent=[], m_boneSphere=[], m_nFlag=[],
                             m_bonePosParent=[], m_boneRotParent=[], m_boneScaleParent=[]),
        m_remappingTable=[], m_remappingTableStarts=[0], m_boneFlexDrivers=[],
        m_pModelConfigList=None, m_BodyGroupsHiddenInTools=[], m_refAnimIncludeModels=[],
        m_AnimatedMaterialAttributes=[], m_animGraph2Refs=[], m_vecNmSkeletonRefs=[])
    binding = dict(m_hBuffer=0, m_nBindOffsetBytes=0)
    draw = dict(
        m_nPrimitiveType="RENDER_PRIM_TRIANGLES", m_nBaseVertex=0, m_nVertexCount=n,
        m_nStartIndex=0, m_nIndexCount=m, m_flUvDensity=1/(5*radius),
        m_bUseCompressedNormalTangent=False, m_nFlags=0, m_vTintColor=[1.]*3,
        m_flAlpha=1., m_nNumMeshlets=0, m_nFirstMeshlet=0, m_nAppliedIndexOffset=0,
        m_nEmissivePrimitiveCount=-1, m_nDepthVertexBufferIndex=255,
        m_nMeshletPackedIVBIndex=255, m_rigidMeshParts=[], m_rootBvhNodes=[],
        m_vertexBuffers=[binding], m_indexBuffer=binding, m_material=Resource(MATERIAL))
    bounds = dict(m_vMinBounds=low, m_vMaxBounds=high)
    scene = dict(**bounds, m_drawCalls=[draw], m_drawBounds=[bounds], m_meshlets=[],
                 m_rtProxyDrawCalls=[], m_vTintColor=[1.]*4)
    mesh = dict(_class="CRenderMesh", m_sceneObjects=[scene], m_constraints=[],
                m_skeleton=dict(m_bones=[], m_boneParents=[], m_nBoneWeightCount=0),
                m_attachments=[], m_hitboxsets=[], m_bUseUV2ForCharting=False,
                m_bEmbeddedMapMesh=False, m_pGroomData=None)
    # Block references are zero-based indexes in the resource directory.
    embedded = dict(m_Name="cap", m_nMeshIndex=0, m_nDataBlock=4, m_nMorphBlock=-1,
                    m_vertexBuffers=[_buffer(5, n, VERTEX.size, 1, FIELDS)],
                    m_indexBuffers=[_buffer(6, m, 2, 2)], m_toolsBuffers=[],
                    m_nVBIBBlock=-1, m_nToolsVBBlock=-1)
    return resource(1, [("RERL", rerl([MATERIAL])), ("RED2", red2("CompileModel")),
                        ("DATA", kv3(data)), ("CTRL", kv3(dict(embedded_meshes=[embedded]))),
                        ("MDAT", kv3(mesh)), ("MVTX", verts), ("MIDX", indices)])


def build(vertices, triangles, radius, lift, model_path=MODEL):
    """Return the finished game-path-to-bytes mapping. Distances in Source units."""
    if not (radius > 0 and isfinite(radius) and isfinite(lift)):
        raise ValueError("Invalid radius or lift")
    if not (0 < len(vertices) <= 65535 and triangles):
        raise ValueError("Expected a nonempty 16-bit indexed mesh")
    uv = _atlas_uv(vertices, triangles)
    verts = _vertices(vertices, triangles, uv, radius, lift)
    indices = b"".join(pack("<3H", a, b, c) for a, b, c, _ in triangles)
    albedo, normal = _fabric(vertices, triangles, uv)
    return {
        model_path + "_c": _model(verts, indices, model_path, radius),
        MATERIAL + "_c": _material(),
        BASE + "_color.vtex_c": _texture(albedo, SIDE),
        BASE + "_normal.vtex_c": _texture(normal, SIDE, True),
        BASE + "_white.vtex_c": _texture(bytes([255]*4)*16, 4, True),
        BASE + "_black.vtex_c": _texture(bytes([0, 0, 0, 255])*16, 4),
    }
