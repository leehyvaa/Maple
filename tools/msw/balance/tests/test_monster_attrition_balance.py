"""Production mLua contracts for the current monster calibration scenarios."""
import copy
import json
import unittest
from pathlib import Path
from tools.msw.balance.dungeon_combat_bench import DungeonBenchHost
from tools.msw.balance.monster_attrition_balance import monster_duel, AttritionHost

ROOT=Path(__file__).resolve().parents[4]


class EliteDamageContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.host=DungeonBenchHost(ROOT)

    def test_exactly_two_elites_share_next_grade_normal_stats(self):
        h=self.host
        grades=['LOW','MID','UP','TOP']
        dungeons={d['dungeon_id']:d for d in h.dungeons()}
        keys=['maxHp','attack','magic','defense','resist','physicalReductionBp','magicReductionBp',
              'dodgeBp','statusReductionBp','speedPerTick','rangeMilli']
        for d in dungeons.values():
            elites=h.encounter(d,'ELITE',7919)['monsters']
            self.assertEqual(len(elites),2)
            units=h.plain(h.call('HeadlessCombatUnitTargetLogic','BuildUnits',[],{'kind':'ELITE','themeId':d['theme'],'monsters':elites}))
            for unit in units:
                self.assertEqual(unit['entryDamageDoneBp'],5000)
                self.assertEqual(unit['entryDamageTakenBp'],15000)
            for elite in elites:
                self.assertEqual(elite['entryDamageDoneBp'],5000)
                self.assertEqual(elite['entryDamageTakenBp'],15000)
                if d['grade_order']==4:continue
                nxt=dungeons['DUN_'+grades[d['grade_order']]+'_'+d['dungeon_id'].split('_',2)[2]]
                match=None
                for seed in range(1,60):
                    match=next((m for m in h.encounter(nxt,'NORMAL',seed)['monsters'] if m['monsterId']==elite['monsterId']),None)
                    if match:break
                self.assertIsNotNone(match,elite['monsterId'])
                for key in keys:self.assertEqual(elite[key],match[key],(d['dungeon_id'],elite['monsterId'],key))

    def test_complete_physical_magic_and_true_damage_multipliers(self):
        h=self.host
        source={'attack':100,'magic':80,'criticalBp':0,'criticalDamageBp':20000}
        target={'physicalReductionBp':2500,'magicReductionBp':4000,'vulnerableBp':10000,'dodgeBp':0}
        for kind in ['PHYSICAL','MAGICAL','TRUE']:
            effect={'damageType':kind,'coefficientBp':10000,'flatDamage':20}
            base=h.plain(h.call('CombatFormulaLogic','ResolveDamage',source,target,effect,9000,9000))['amount']
            done=h.plain(h.call('CombatFormulaLogic','ResolveDamage',dict(source,entryDamageDoneBp=5000),target,effect,9000,9000))['amount']
            taken=h.plain(h.call('CombatFormulaLogic','ResolveDamage',source,dict(target,entryDamageTakenBp=15000),effect,9000,9000))['amount']
            self.assertEqual(done,h.call('CombatFormulaLogic','MulBp',base,5000))
            self.assertEqual(taken,h.call('CombatFormulaLogic','MulBp',base,15000))

    def test_deferred_offense_and_temporary_defender_keep_permanent_entry_multipliers(self):
        h=self.host
        source={'attack':100,'entryDamageDoneBp':5000,'modifiers':{}}
        snapshot=h.plain(h.call('CombatDamageCalculationLogic','CaptureOffense',source))
        self.assertEqual(snapshot['entryDamageDoneBp'],5000)
        target=h.table({'physicalReductionBp':2500,'magicReductionBp':2000,'entryDamageTakenBp':15000})
        scratch=h.table({})
        h.call('CombatDamageCalculationLogic','PopulateDamageDefenderScratch',scratch,target,1000)
        self.assertEqual(scratch.entryDamageTakenBp,15000)
        self.assertEqual(scratch.physicalReductionBp,3500)

    def test_monster_duel_initializes_left_boss_and_separates_copied_actor_ids(self):
        h=self.host
        dungeon=next(d for d in h.dungeons() if d['dungeon_id']=='DUN_LOW_SNOW')
        boss=h.encounter(dungeon,'BOSS',11)['monsters']
        normal=h.encounter(dungeon,'NORMAL',11)['monsters'][0]
        elite=h.encounter(dungeon,'ELITE',11)['monsters'][0]
        opponents=[copy.deepcopy(normal) for _ in range(6)]+[elite]
        result=monster_duel(h,boss,opponents,dungeon['theme'],19)
        self.assertEqual(result['actorCount'],8)
        self.assertGreater(result['leftCasts'],0)
        self.assertGreater(result['endTick'],0)
        self.assertLess(result['rightHp'],result['rightMaxHp'])

    def test_reference_growth_equips_the_owned_promotion_stage(self):
        fixture=json.loads((ROOT/'tools/msw/fixtures/monster_attrition_reference.json').read_text(encoding='utf-8'))
        host=AttritionHost(ROOT,fixture['initial_state'])
        state={'promotion':4,'level':40,'gear':8,'slots':['LEGENDARY']*5}
        squad=host.squad(state,seed=17)
        for member in squad:
            self.assertTrue(member['uniqueSkillId'].endswith('_s5'))
        self.assertNotIn('uniqueSkillsByStage',fixture['initial_state']['characters']['characters'][0])


if __name__=='__main__':unittest.main()
