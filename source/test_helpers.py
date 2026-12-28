"""Regression checks for the four physical helper hats, without client files."""
import json
from pathlib import Path
import unittest

import helpers
import model
import s2
import skin

BITING_MOUSE = 'models/heroes_wip/ratking/ratking_minion_nibbler.vmdl'
SHARED_MOUSE = 'models/heroes_wip/ratking/ratking_minion.vmdl'


def mouse(model_path=BITING_MOUSE, count=1, mode='PF_TYPE_LITERAL'):
    emitter = dict(_class='C_OP_InstantaneousEmitter',
                   m_nParticlesToEmit=dict(m_nType=mode, m_flLiteralValue=count))
    renderer = dict(_class='C_OP_RenderModels', m_ModelList=[dict(m_model=model_path)])
    return dict(m_nMaxParticles=8, m_Emitters=[emitter], m_Renderers=[renderer])


def resource(data, *references):
    return s2.resource(1, [('DATA', s2.kv3(data)), ('RERL', s2.rerl(references))])


class HelperTests(unittest.TestCase):
    def test_single_mouse_per_effect(self):
        self.assertEqual(helpers.mouse_renderer(mouse()), BITING_MOUSE)
        for bad in (mouse(SHARED_MOUSE), mouse(count=2), mouse(mode='PF_TYPE_RANDOM_BIASED'),
                    dict(mouse(), m_Emitters=mouse()['m_Emitters']*2),
                    dict(mouse(), m_Renderers=mouse()['m_Renderers']*2)):
            with self.subTest(system=bad), self.assertRaises(ValueError):
                helpers.mouse_renderer(bad)

    def test_equipped_helpers_only(self):
        models = {k: v[:-2] for k, v in helpers.MODELS.items()}
        roster, abilities = {}, {}
        for key, (hero, slot, name) in helpers.SLOTS.items():
            actor = roster.setdefault(hero, dict(m_strModelName='models/'+hero+'.vmdl',
                m_eHeroDevelopmentState='EHeroDevState_Release', m_mapBoundAbilities={}))
            actor['m_mapBoundAbilities']['ESlot_Signature_'+str(slot)] = name
            abilities[name] = {
                'utility_turret': dict(m_deploymentInfo=dict(m_previewModel=models[key])),
                'utility_rabbit': dict(m_HexAreaModifier=dict(m_HexModifier=dict(
                    m_CursedModel=dict(m_ModelName=models[key])))),
                'utility_assistant': dict(m_TurretModel=models[key]),
                'utility_nibbler': dict(m_EnemyModifier=dict(m_RatParticle=helpers.DEBUFF)),
            }[key]
        heroes = {k: v['m_strModelName']+'_c' for k, v in roster.items()}
        units = dict(npc_shielded_sentry=dict(m_sModelName=models['utility_turret']))
        child = dict(m_ChildRef=helpers.BITER)
        files = {
            'scripts/heroes.vdata_c': resource(roster),
            'scripts/abilities.vdata_c': resource(abilities),
            'scripts/npc_units.vdata_c': resource(units),
            helpers.DEBUFF+'_c': resource(dict(m_Children=[child]), helpers.BITER),
            helpers.BITER+'_c': resource(mouse(), BITING_MOUSE),
        }
        self.assertEqual(helpers.resolve(files.__getitem__, heroes), helpers.MODELS)
        for path, bad in (
            (helpers.DEBUFF, resource(dict(m_Children=[child, child]), helpers.BITER)),
            (helpers.BITER, resource(mouse(), SHARED_MOUSE)),
            (helpers.BITER, resource(mouse(SHARED_MOUSE), BITING_MOUSE, SHARED_MOUSE)),
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                helpers.resolve((files | {path+'_c': bad}).__getitem__, heroes)

    def test_fit_coverage(self):
        fits = json.loads(Path(helpers.__file__).with_name('utility.json').read_text())
        self.assertEqual({k: f['path'] for k, f in fits.items()}, helpers.MODELS)
        self.assertEqual(fits['utility_turret']['bone'], 'camera_flap')
        self.assertEqual(fits['utility_nibbler']['bone'], 'nibbler_head_0')
        self.assertEqual(fits['utility_rabbit']['bone'], 'Head')
        self.assertEqual(fits['utility_assistant']['bone'], 'head')
        for key, fit in fits.items():
            self.assertEqual(list(skin.placements(fit)), [('', fit)])
            self.assertEqual(fit.get('rigid', False), key == 'utility_rabbit')
            if not fit.get('rigid'):
                self.assertGreater(fit['travel'], 0)

    def test_turret_placement_and_destruction(self):
        base = 'models/heroes_wip/mcginnis/turret/materials/'
        marker = 'models/props_gameplay/turret/materials/turret_range_markers.vmat'
        for name, tint in (
            ('preview_good', base+'turret_preview_good.vmat'),
            ('preview_bad', base+'turret_preview_bad.vmat'),
            ('destroyed', 'models/npc/boss_tier_02/material/boss_tier_02_head_destroyed.vmat'),
        ):
            group = dict(m_name=name, m_materials=[tint, marker])
            self.assertEqual(skin.material_for(group), tint)
            self.assertEqual(skin.material_for(dict(group, m_name='default')), model.MATERIAL)
            self.assertEqual(skin.material_for(dict(group, m_materials=[tint])), model.MATERIAL)
            self.assertEqual(group['m_materials'], [tint, marker])
