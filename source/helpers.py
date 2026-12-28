"""Follow the four equipped abilities into the supplied unit and particle data."""
import re

import kvread
import s2
import skin

SLOTS = {
    'utility_turret': ('hero_forge', 1, 'citadel_ability_shieldedsentry'),
    'utility_assistant': ('hero_magician', 2, 'ability_magician_cloneturret'),
    'utility_rabbit': ('hero_magician', 3, 'ability_magician_animalhexarea'),
    'utility_nibbler': ('hero_ratking', 2, 'ability_ratking_ratnibble'),
}
DEBUFF = 'particles/abilities/ratking/ratking_nibble_debuff.vpcf'
BITER = 'particles/abilities/ratking/ratking_nibble_debuff_model.vpcf'
MODELS = {
    'utility_turret': 'models/heroes_wip/mcginnis/turret/turret.vmdl_c',
    'utility_assistant': 'models/abilities/magician_cloneturret_model.vmdl_c',
    'utility_rabbit': 'models/abilities/rabbit/rabbit.vmdl_c',
    'utility_nibbler': 'models/heroes_wip/ratking/ratking_minion_nibbler.vmdl_c',
}


def require(value, why):
    if not value:
        raise ValueError(why)


def mouse_renderer(system):
    """Use the single attached rat. Never replace a swarm or a generic NPC."""
    emitter, = system['m_Emitters']
    count = emitter['m_nParticlesToEmit']
    require(emitter['_class']=='C_OP_InstantaneousEmitter' and
            count['m_nType']=='PF_TYPE_LITERAL' and count['m_flLiteralValue']==1,
            'Expected one mouse per effect')
    renderer, = system['m_Renderers']
    require(renderer['_class']=='C_OP_RenderModels', 'Expected a mouse model renderer')
    model, = renderer['m_ModelList']
    path = model['m_model']
    require(path+'_c'==MODELS['utility_nibbler'], 'Unexpected mouse variant')
    return path


def resolve(read, heroes):
    def block(path):
        return dict(s2.blocks(read(path)))
    def script(stem):
        return kvread.loads(block('scripts/'+stem+'.vdata_c')['DATA'])
    def particle(path, target):
        data=block(path+'_c')
        require(target in skin.dependencies(data['RERL']), 'Missing particle dependency '+target)
        return kvread.loads(data['DATA'])

    roster, abilities, units = map(script, ('heroes', 'abilities', 'npc_units'))
    active={name:item['m_strModelName']+'_c' for name,item in roster.items()
            if re.fullmatch('hero_[a-z0-9_]+', name) and isinstance(item,dict)
            and item.get('m_eHeroDevelopmentState')=='EHeroDevState_Release' and not item.get('m_bDisabled')}
    require(active==heroes, 'Utility export does not match the hero roster')
    equipped={}
    for key,(hero,slot,expected) in SLOTS.items():
        name=roster[hero]['m_mapBoundAbilities']['ESlot_Signature_'+str(slot)]
        require(name==expected, 'Unexpected equipped ability for '+hero)
        equipped[key]=abilities[name]

    turret=units['npc_shielded_sentry']['m_sModelName']
    require(turret==equipped['utility_turret']['m_deploymentInfo']['m_previewModel'],
            'Sentry model changed between preview and deployment')
    rabbit=equipped['utility_rabbit']['m_HexAreaModifier']['m_HexModifier']['m_CursedModel']['m_ModelName']
    assistant=equipped['utility_assistant']['m_TurretModel']
    effect=equipped['utility_nibbler']['m_EnemyModifier']['m_RatParticle']
    require(effect==DEBUFF, 'Missing attached mouse effect')
    parent=particle(DEBUFF, BITER)
    require(sum(c.get('m_ChildRef')==BITER for c in parent['m_Children'])==1,
            'Missing or ambiguous attached mouse child')
    mouse=mouse_renderer(particle(BITER,MODELS['utility_nibbler'][:-2]))
    paths=dict(utility_turret=turret+'_c',utility_assistant=assistant+'_c',
               utility_rabbit=rabbit+'_c',utility_nibbler=mouse+'_c')
    require(paths==MODELS, 'Equipped model paths changed')
    return paths


def attach_all(archive, fit_table, heroes):
    import build
    import hat
    def read(path):
        return build.read_entry(archive, path)
    paths=resolve(read, heroes)
    require(set(paths)==set(fit_table), 'Missing or unexpected utility fit')
    files={}
    for key,path in paths.items():
        row=fit_table[key]
        require(row.get('rigid', False)==(key=='utility_rabbit'), 'Unexpected helper physics')
        require(len(list(skin.placements(row)))==1, 'Expected one hat per helper')
        print('Checking',key,flush=True)
        files.update(build.attach(read(path),key,path,row,hat.mesh(row['profile'])))
    return files
