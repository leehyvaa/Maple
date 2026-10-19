"""Chest base + additive bonus rewards, atomic unlock, and persisted cargo compatibility.

Runs authored mLua and CSVs through the Lua host; no account or live DB writes.
Maker verification is separate from these host checks.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
from tools.msw.balance.power_host import PowerHost
from credit_full_flow_probe import CodecMeter


class TreasureChestRewards(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, verify_each_snapshot=False, gates={})
        self.chest = self.h.load('TreasureChestDomainLogic')
        self.original_hash = self.h.load('DungeonExplorationRulesLogic').HashDeterministic

    def scenario(self, tier='LOW', theme='FOREST', carried=True):
        grade = dict(LOW='LOWER', MID='MIDDLE', UP='UPPER', TOP='HIGHEST')[tier]
        run = dict(runId='chest-regression', seed=913, turn=1,
                   dungeonId=f'DUN_{tier}_{"UNDERWATER" if theme == "CANYON" else theme}', dungeonGrade=grade,
                   dungeonTheme=theme, nodeStates={})
        if carried:
            run['carriedItemRuleVersion'] = 'manual-carried-items-v1'
        party = dict(partyId='party-a', supply=20, maxSupply=100,
                     treasureKey=dict(schemaVersion=1, held=True, spent=False))
        return self.h.table(run), self.h.table(party), self.h.table(dict(nodeId='chest-1', activityToken='open-1'))

    def force_bonus_roll(self, roll):
        rules = self.h.load('DungeonExplorationRulesLogic')
        original = self.original_hash
        rules.HashDeterministic = lambda obj, seed, salt: roll if salt.startswith('TREASURE_BONUS_SKILL_STONE:') else original(obj, seed, salt)

    def stones(self, party):
        return [row for row in self.h.plain(party.recoveredItems.rows) if row['kind'] == 'SKILL_STONE']

    def test_base_and_bonus_grades_all_dungeons_and_boundaries(self):
        for tier, base, bonus in [('LOW', 'COMMON', 'RARE'), ('MID', 'RARE', 'EPIC'),
                                  ('UP', 'EPIC', 'LEGENDARY'), ('TOP', 'LEGENDARY', None)]:
            for theme in ['FOREST', 'RUINS', 'SNOW', 'LAVA', 'CANYON']:
                for roll in [0, 799, 800, 9999]:
                    with self.subTest(tier=tier, theme=theme, roll=roll):
                        self.force_bonus_roll(roll)
                        run, party, activity = self.scenario(tier, theme)
                        result = self.chest.ResolveUnlock(self.chest, run, party, activity, 0)
                        self.assertTrue(result.ok, result.code)
                        expected = [base] + ([bonus] if bonus and roll < 800 else [])
                        self.assertEqual([r['grade'] for r in self.stones(party)], expected)
                        for item in self.stones(party):
                            pool = self.h.call('SkillDefinitionCatalogLogic', 'GetSkillIdsByGrade', item['grade'])
                            self.assertIn(item['skillId'], list(pool.values()))
                            self.assertEqual(item['quantity'], 1)
                        self.assertIsNone(party.pendingTreasureBonusSkillStoneRewards)

    def test_resources_equipment_and_score_scaling(self):
        self.force_bonus_roll(9999)
        for tier, mana, units, max_bonus, equip, rare in [
            ('LOW', 'low_mana_stone', 48, 4000, 1, 1),
            ('MID', 'mid_mana_stone', 19, 4500, 1, 1),
            ('UP', 'mid_mana_stone', 40, 5000, 2, 2),
            ('TOP', 'high_mana_stone', 10, 5500, 2, 2)]:
            maximum = self.h.call('ExplorationRuleCatalogLogic', 'GetInteger', 'MINIGAME_SCORE_MAX')
            for score in [0, maximum]:
                run, party, activity = self.scenario(tier)
                party.recoveredResources = self.h.table(dict(schemaVersion=2, low_ore=7, high_ore=3,
                                                              dimension_crystal_fragment=2))
                self.assertTrue(self.chest.ResolveUnlock(self.chest, run, party, activity, score).ok)
                resources = self.h.plain(party.recoveredResources)
                self.assertEqual(resources[mana], units * (10000 + (max_bonus if score else 0)) // 10000)
                self.assertEqual(resources['dimension_crystal_fragment'], 12)
                self.assertEqual((resources['low_ore'], resources['high_ore']), (7, 3))
                self.assertEqual(resources['rare_resource'], rare)
                equipment = [r for r in self.h.plain(party.recoveredItems.rows) if r['kind'] == 'EQUIPMENT']
                self.assertEqual(sum(r['quantity'] for r in equipment), equip)

    def test_exact_eight_percent_is_additive_and_top_has_no_roll(self):
        # Exhaust the basis-point domain at the payout boundary, without expensive item generation.
        self.h.lua.execute('''
            local original = _DungeonExplorationRulesLogic.HashDeterministic
            local roll = 0
            local bonusCalls = 0
            _DungeonExplorationRulesLogic.HashDeterministic = function(self, seed, salt)
                if string.sub(salt, 1, #'TREASURE_BONUS_SKILL_STONE:') == 'TREASURE_BONUS_SKILL_STONE:' then
                    bonusCalls = bonusCalls + 1
                    return roll
                end
                return 9999
            end
            for _, grade in ipairs({'LOWER', 'MIDDLE', 'UPPER', 'HIGHEST'}) do
                local reward = _TreasureChestRewardCatalogLogic:GetReward(grade)
                local bonusCount = 0
                bonusCalls = 0
                for value = 0, 9999 do
                    roll = value
                    local party = {partyId='p', supply=0, maxSupply=100}
                    local result = _TreasureChestDomainLogic:SupportApplyPayout(
                        {seed=1, turn=1}, party, {nodeId='n'}, reward, 0)
                    assert(result.skillStoneAwarded and party.pendingEventSkillStoneRewards == 1)
                    bonusCount = bonusCount + (party.pendingTreasureBonusSkillStoneRewards or 0)
                end
                assert(bonusCount == (grade == 'HIGHEST' and 0 or 800), grade .. ':' .. bonusCount)
                assert(bonusCalls == (grade == 'HIGHEST' and 0 or 10000))
            end
            _DungeonExplorationRulesLogic.HashDeterministic = original
        ''')

    def test_retry_and_shared_chest_are_idempotent(self):
        self.force_bonus_roll(0)
        run, party, activity = self.scenario()
        self.assertTrue(self.chest.ResolveUnlock(self.chest, run, party, activity, 0).ok)
        saved = self.h.plain(party)
        self.assertEqual(self.chest.ResolveUnlock(self.chest, run, party, activity, 0).code, 'NODE_CONSUMED')
        self.assertEqual(self.h.plain(party), saved)
        _, rival, _ = self.scenario()
        self.assertEqual(self.chest.ResolveUnlock(self.chest, run, rival, activity, 0).code, 'NODE_CONSUMED')
        self.assertTrue(rival.treasureKey.held)

    def test_bonus_generation_failure_keeps_original_state(self):
        self.force_bonus_roll(0)
        policy = self.h.load('SettlementRewardPolicyLogic')
        original = policy.AppendSkillStoneDrop
        policy.AppendSkillStoneDrop = lambda obj, req: False if req.gradeSource == 'DUNGEON_NORMAL_MONSTER_UPGRADE' else original(obj, req)
        run, party, activity = self.scenario()
        before = (self.h.plain(run), self.h.plain(party))
        result = self.chest.ResolveUnlock(self.chest, run, party, activity, 0)
        self.assertFalse(result.ok)
        self.assertEqual((self.h.plain(run), self.h.plain(party)), before)
        policy.AppendSkillStoneDrop = original
        self.assertTrue(self.chest.ResolveUnlock(self.chest, run, party, activity, 0).ok)

    def test_persistence_roundtrip_preserves_old_promises_and_new_cargo(self):
        self.force_bonus_roll(0)
        codec = CodecMeter(active_run_packed_8191=True)
        for carried in [False, True]:
            run, party, activity = self.scenario(carried=carried)
            party.pendingSkillStoneRewards = 1
            party.pendingEventSkillStoneRewards = 1
            # The released old-format promise survives the real ActiveRun codec before opening.
            prior = dict(schemaVersion=1, run=self.h.plain(run), party=self.h.plain(party), receipt={'settled': False})
            wire = codec.encode('ActiveRun', json.dumps(prior))
            self.assertEqual(json.loads(codec.decode('ActiveRun', wire)), prior)
            self.assertTrue(self.chest.ResolveUnlock(self.chest, run, party, activity, 0).ok)
            after = dict(schemaVersion=1, run=self.h.plain(run), party=self.h.plain(party), receipt=prior['receipt'])
            decoded = json.loads(codec.decode('ActiveRun', codec.encode('ActiveRun', json.dumps(after))))
            self.assertEqual(decoded, after)
            loaded_party = self.h.table(decoded['party'])
            if carried:
                self.assertEqual(sum(r['quantity'] for r in self.stones(loaded_party)), 4)
                before = copy.deepcopy(decoded['party'])
                replay = self.h.call('ManualProgressionCargoSupportLogic', 'MaterializePendingRewards',
                                     dict(runId=run.runId, seed=run.seed, dungeonId=run.dungeonId,
                                          dungeonGrade=run.dungeonGrade, manual=decoded['run']),
                                     loaded_party, 'treasure-chest:chest-1:party-a:open-1')
                self.assertTrue(replay.ok)
                self.assertEqual(self.h.plain(loaded_party), before)
            else:
                self.assertEqual(loaded_party.pendingSkillStoneRewards, 1)
                self.assertEqual(loaded_party.pendingEventSkillStoneRewards, 2)
                self.assertEqual(loaded_party.pendingTreasureBonusSkillStoneRewards, 1)
                wrapper = dict(runId=run.runId, seed=run.seed, dungeonId=run.dungeonId,
                               dungeonGrade=run.dungeonGrade, manual=decoded['run'])
                items = self.h.call('SettlementRewardSupportLogic', 'SupportBuildProgressionDropItems',
                                    wrapper, loaded_party, 10000)
                self.assertEqual(sum(r['quantity'] for r in self.h.plain(items) if r['kind'] == 'SKILL_STONE'), 4)


if __name__ == '__main__':
    unittest.main(verbosity=2)
