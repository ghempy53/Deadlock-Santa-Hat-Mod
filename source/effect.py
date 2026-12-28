"""Render a single rigid hat at a model attachment. All distances in Source units."""
from math import isfinite
import re

from model import MODEL
from s2 import Resource, kv3, red2, rerl, resource

BASE_RADIUS = 6.0


def vector(values):
    if len(values) != 3 or any(not isfinite(v) for v in values):
        raise ValueError('Invalid vector')
    return dict(m_nType='PVEC_TYPE_LITERAL', m_vLiteralValue=list(map(float, values)))


def definition(cp, old, radius, offset, angles):
    if not 2 <= cp < 64 or not 1.0 <= radius <= 20.0:
        raise ValueError('Invalid CP or fit')
    if old and (not re.fullmatch(r'particles/[a-zA-Z0-9_/.\-]+\.vpcf',old)
                or '..' in old or old.startswith('particles/santahats/')):
        raise ValueError('Invalid child reference')
    control = dict(m_nType='PT_TYPE_CONTROL_POINT',m_nControlPoint=cp,m_bUseOrientation=True)
    renderer = dict(_class='C_OP_RenderModels', m_ModelList=[dict(m_model=Resource(MODEL))],
                    m_bAnimated=False, m_bIgnoreNormal=True, m_bIgnoreRadius=True, m_bLocalScale=True,
                    m_bCenterOffset=False, m_bDisableShadows=True, m_bAcceptsDecals=False,
                    m_vecComponentScale=vector([radius/BASE_RADIUS]*3))
    # No lifespan decay during play. EndCapDecay drains the single particle on stop.
    data = dict(_class='CParticleSystemDefinition', m_nBehaviorVersion=10,
                m_nMaxParticles=1, m_flConstantRadius=radius, m_flConstantLifespan=0.05,
                m_BoundingBoxMin=[-28.]*3, m_BoundingBoxMax=[28.]*3,
                m_Emitters=[dict(_class='C_OP_InstantaneousEmitter',
                                 m_nParticlesToEmit=dict(m_nType='PF_TYPE_LITERAL',m_flLiteralValue=1.0))],
                m_Initializers=[dict(_class='C_INIT_CreateWithinBox',m_nControlPointNumber=cp,
                                     m_vecMin=vector([0]*3),m_vecMax=vector([0]*3),m_bUseNewCode=True)],
                m_Operators=[
                    dict(_class='C_OP_SetToCP',m_nControlPointNumber=cp,
                         m_vecOffset=vector(offset)['m_vLiteralValue'],m_bOffsetLocal=True),
                    dict(_class='C_OP_RemapTransformOrientationToRotations',m_TransformInput=control,
                         m_vecRotation=vector(angles)['m_vLiteralValue'],m_bUseQuat=True),
                    dict(_class='C_OP_EndCapDecay')],
                m_Renderers=[renderer])
    if old:
        data['m_Children'] = [dict(m_ChildRef=Resource(old))]
    return data


def compile_particle(cp, old, radius, offset, angles):
    data = definition(cp,old,radius,offset,angles)
    deps = [MODEL] + ([old] if old else [])
    return resource(1, [('RERL',rerl(deps)),('RED2',red2('CompileParticle')),('DATA',kv3(data))])
