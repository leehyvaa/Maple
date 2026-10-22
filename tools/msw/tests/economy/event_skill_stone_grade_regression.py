"""Event-choice skill stones follow the run dungeon's normal-monster skill grade.

DROP_SKILL_STONE rows no longer carry a grade. At materialization the stone grade is the
skill grade of a normal monster from the run dungeon's authored pool (mutation runs use the
base dungeon of the chosen monster tier). Catalog access is served from the current CSVs;
drop retention and the deterministic roll are fixed so the grade band is what is asserted.
This Lua harness does not prove Maker build/play.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness

CATALOGS = ROOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs"


def rows(filename):
    with (CATALOGS / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class EventSkillStoneGradeRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill_grades = {row["skillId"]: row["grade"] for row in rows("MonsterSkillData.csv")}
        cls.normal_pools = {}
        for row in rows("DungeonMonsterPoolData.csv"):
            if row["monsterRole"] == "NORMAL":
                cls.normal_pools.setdefault(row["dungeonId"], []).append(
                    {"monsterId": row["monsterId"], "weight": int(row["weight"])})
        cls.mutation_bases = {(row["mutationDungeonId"], row["monsterTier"]): row["baseDungeonId"]
                              for row in rows("MutationEncounterPoolData.csv")}

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("SettlementRewardPolicyLogic", {
            "ResolveDungeonNormalMonsterSkillGrade", "AppendSkillStoneDrop", "RetainDiscreteDrop",
            "SelectDroppedSkillId", "ReportRewardFault", "RollSkillStoneGrade", "StableRewardRoll"})
        g = self.lua.globals()
        g.fixturePools = self.lua.table_from(self.normal_pools, recursive=True)
        g.fixtureGrades = self.lua.table_from(self.skill_grades)
        g.fixtureMutationBases = self.lua.table_from(
            {f"{key[0]}:{key[1]}": value for key, value in self.mutation_bases.items()})
        self.lua.execute("""
            faults = {}
            log_error = function(message) table.insert(faults, message) end
            _ResourceEconomyCatalogLogic = {GetSettlementNumber=function(self, key)
                assert(key == 'BASIS_POINTS', key) return 10000 end}
            _DungeonContentRepositoryLogic = {GetDungeonMonsterPool=function(self, dungeonId, role)
                assert(role == 'NORMAL', role)
                local copy = {}
                for _, entry in ipairs(fixturePools[dungeonId] or {}) do
                    table.insert(copy, {monsterId=entry.monsterId, weight=entry.weight})
                end
                return copy
            end}
            _MutationDifficultyPolicyLogic = {ResolveEncounterDungeonId=function(self, id, tier)
                return fixtureMutationBases[id .. ':' .. tier] end}
            _MonsterSkillCatalogLogic = {Get=function(self, id)
                local grade = fixtureGrades[id]
                return grade ~= nil and {id=id, grade=grade} or nil end}
            _SkillDefinitionCatalogLogic = {EnsureLoaded=function() return true end,
                GetSkillIdsByGrade=function(self, grade)
                    local ids = {}
                    for id, skillGrade in pairs(fixtureGrades) do
                        if skillGrade == grade then table.insert(ids, id) end
                    end
                    table.sort(ids)
                    return ids
                end}
            _SkillEconomyCatalogLogic = {EnsureLoaded=function() return true end,
                LowerGrade=function() return '' end}
            -- Fixed roll: the first weighted normal monster and the first skill of the resolved grade.
            actualStableRewardRoll = _SettlementRewardPolicyLogic.StableRewardRoll
            gradeRoll = 800
            _SettlementRewardPolicyLogic.StableRewardRoll = function(self, run, salt, maximum)
                if string.sub(salt, -6) == ':grade' then return gradeRoll end
                return 0
            end
            function chestStone(run)
                local items = {}
                local ok = _SettlementRewardPolicyLogic:AppendSkillStoneDrop({items=items, run=run,
                    grade='LOW', retainedBp=10000, salt='chest'})
                return ok, items[1]
            end
            function eventStone(run)
                local items = {}
                local ok = _SettlementRewardPolicyLogic:AppendSkillStoneDrop({items=items, run=run,
                    grade='LOW', retainedBp=10000, salt='event', gradeSource='DUNGEON_NORMAL_MONSTER'})
                return ok, items[1]
            end
        """)

    def normal_grade(self, dungeon_id):
        grades = {self.skill_grades["skill_monster_" + entry["monsterId"]]
                  for entry in self.normal_pools[dungeon_id]}
        self.assertEqual(len(grades), 1, dungeon_id)
        return grades.pop()

    def test_event_stone_grade_matches_each_dungeon_normal_monsters(self):
        for dungeon_id in sorted(self.normal_pools):
            with self.subTest(dungeon=dungeon_id):
                self.lua.globals().runDungeon = dungeon_id
                ok, item = self.lua.eval("eventStone({dungeonId=runDungeon, seed=1})")
                expected = self.normal_grade(dungeon_id)
                self.assertTrue(ok)
                self.assertEqual(item["grade"], expected)
                self.assertEqual(self.skill_grades[item["skillId"]], expected)
                self.assertEqual(item["kind"], "SKILL_STONE")

    def test_grade_scales_with_dungeon_tier(self):
        grades = {prefix: self.normal_grade(f"DUN_{prefix}_FOREST") for prefix in ("LOW", "MID", "UP", "TOP")}
        self.assertEqual(grades, {"LOW": "COMMON", "MID": "RARE", "UP": "EPIC", "TOP": "LEGENDARY"})

    def test_mutation_run_uses_selected_monster_tier_base_dungeon(self):
        for tier, base in (("LOWER", "DUN_LOW_LAVA"), ("HIGHEST", "DUN_TOP_LAVA")):
            with self.subTest(tier=tier):
                self.lua.globals().mutationTier = tier
                ok, item = self.lua.eval("""eventStone({dungeonId='DUN_MUT_LAVA', seed=1,
                    manual={environment={mutationDifficulty={monsterTier=mutationTier}}}})""")
                self.assertEqual(self.mutation_bases[("DUN_MUT_LAVA", tier)], base)
                self.assertTrue(ok)
                self.assertEqual(item["grade"], self.normal_grade(base))

    def test_missing_dungeon_or_pool_drops_nothing_and_names_the_fault(self):
        for run in ("{seed=1}", "{dungeonId='DUN_UNKNOWN', seed=1}"):
            with self.subTest(run=run):
                ok, item = self.lua.eval(f"eventStone({run})")
                self.assertFalse(ok)
                self.assertIsNone(item)
        faults = list(self.lua.globals().faults.values())
        self.assertTrue(any("EVENT_STONE_DUNGEON_MISSING" in fault for fault in faults))
        self.assertTrue(any("EVENT_STONE_NORMAL_POOL_EMPTY" in fault for fault in faults))

    def test_chest_stones_use_real_skill_grades(self):
        self.lua.execute("""
            otherItems = {}
            otherOk = _SettlementRewardPolicyLogic:AppendSkillStoneDrop({items=otherItems,
                run={dungeonId='DUN_LOW_FOREST', seed=1}, grade='LOW', retainedBp=10000, salt='chest'})
        """)
        g = self.lua.globals()
        self.assertTrue(g.otherOk)
        self.assertEqual(g.otherItems[1]["grade"], "COMMON")

    def test_chest_upgrade_boundaries_for_every_authored_dungeon(self):
        upgrades = {"COMMON": "RARE", "RARE": "EPIC", "EPIC": "LEGENDARY", "LEGENDARY": "LEGENDARY"}
        for dungeon in sorted(self.normal_pools):
            base = self.normal_grade(dungeon)
            for roll in (0, 799, 800, 9999):
                with self.subTest(dungeon=dungeon, roll=roll):
                    self.lua.globals().gradeRoll = roll
                    self.lua.globals().runDungeon = dungeon
                    ok, item = self.lua.eval("chestStone({dungeonId=runDungeon, seed=1})")
                    self.assertTrue(ok)
                    expected = upgrades[base] if roll < 800 else base
                    self.assertEqual(item['grade'], expected)
                    self.assertEqual(self.skill_grades[item['skillId']], expected)
                    self.assertEqual(item['quantity'], 1)
                    self.assertNotEqual(item['grade'], 'ULTIMATE')

    def test_chest_exact_eight_percent_and_ultimate_cap(self):
        self.lua.execute("""
            for _, base in ipairs({'COMMON','RARE','EPIC','LEGENDARY','ULTIMATE'}) do
                _SettlementRewardPolicyLogic.ResolveDungeonNormalMonsterSkillGrade = function() return base end
                local counts = {}
                for roll = 0, 9999 do
                    gradeRoll = roll
                    local ok, item = chestStone({seed=1})
                    assert(ok and item.grade ~= 'ULTIMATE')
                    counts[item.grade] = (counts[item.grade] or 0) + 1
                end
                if base == 'LEGENDARY' or base == 'ULTIMATE' then
                    assert(counts.LEGENDARY == 10000)
                else
                    assert(counts[base] == 9200)
                    local nextGrade = ({COMMON='RARE', RARE='EPIC', EPIC='LEGENDARY'})[base]
                    assert(counts[nextGrade] == 800)
                end
            end
        """)

    def test_chest_auto_mutation_uses_nested_dungeon_and_monster_tier(self):
        self.lua.globals().gradeRoll = 799
        ok, item = self.lua.eval("""chestStone({seed=1, autoSimulation={run={dungeonId='DUN_MUT_LAVA',
            environment={mutationDifficulty={monsterTier='HIGHEST'}}}}})""")
        self.assertTrue(ok)
        self.assertEqual(item['grade'], 'LEGENDARY')

    def test_chest_missing_dungeon_never_uses_old_progression_weights(self):
        for run in ('{}', "{dungeonId='DUN_UNKNOWN'}"):
            ok, item = self.lua.eval(f'chestStone({run})')
            self.assertFalse(ok)
            self.assertIsNone(item)

    def test_chest_retry_is_deterministic_and_retention_is_preserved(self):
        self.h.load_class('DeterministicRandomLogic', {'Djb2HashFromSeedV1'})
        self.lua.execute("""
            _SettlementRewardPolicyLogic.StableRewardRoll = actualStableRewardRoll
            for seed = 1, 200 do
                local run = {runId='retry-' .. tostring(seed), seed=seed, dungeonId='DUN_TOP_FOREST'}
                local ok, first = chestStone(run)
                local again, second = chestStone(run)
                assert(ok and again and first.skillId == second.skillId and first.grade == second.grade)
                local lost = {}
                assert(not _SettlementRewardPolicyLogic:AppendSkillStoneDrop({items=lost, run=run,
                    retainedBp=0, salt='chest'}))
                assert(#lost == 0)
            end
        """)

    def test_chest_materializes_in_bag_once_and_event_keeps_base_grade(self):
        self.h.load_class('AsyncSnapshotLogic', {'CopyValue'})
        self.h.load_class('InventoryOperationCatalogLogic', {'IsRetiredUnusedMaterial', 'CanonicalEngravingScrollId'})
        self.h.load_class('ManualProgressionCargoSupportLogic', {'MaterializePendingRewards',
            'StoreCarriedProgressionItems', 'AddRecoveredItem', 'EnsureRecoveredItems',
            'CreateRecoveredItems', 'BuildRecoveredItemKey'})
        self.lua.execute("""
            _SettlementRewardPolicyLogic.NormalizeProgressionGrade = function(self, grade) return grade end
            _GrowthItemCatalogLogic = {GetSnapshot=function() return {} end}
            _SkillDefinitionCatalogLogic.GetSkill = function(self, id) return {name=id, grade=fixtureGrades[id]} end
            -- Durable cargo labels resolve through the owned-skill read (current definitions only).
            _SkillDefinitionCatalogLogic.GetOwnedSkill = _SkillDefinitionCatalogLogic.GetSkill
            gradeRoll = 0
            -- Current UP normal monsters are EPIC; a chest upgrade and event base stone stay distinct.
            local run = {seed=1, dungeonId='DUN_UP_FOREST', dungeonGrade='UP',
                manual={carriedItemRuleVersion='manual-carried-items-v1'}}
            local party = {pendingSkillStoneRewards=1, pendingEventSkillStoneRewards=1}
            local cargo = _ManualProgressionCargoSupportLogic
            local first = cargo:MaterializePendingRewards(run, party, 'chest-award')
            assert(first.ok and first.added == 2)
            assert(party.pendingSkillStoneRewards == 0 and party.pendingEventSkillStoneRewards == 0)
            assert(#party.recoveredItems.rows == 2)
            assert(party.recoveredItems.rows[1].grade == 'LEGENDARY')
            assert(party.recoveredItems.rows[2].grade == 'EPIC')
            local retry = cargo:MaterializePendingRewards(run, party, 'chest-award')
            assert(retry.ok and retry.added == 0)
            party.pendingSkillStoneRewards = 1
            party.pendingEventSkillStoneRewards = 1
            local replay = cargo:MaterializePendingRewards(run, party, 'chest-award')
            assert(replay.ok and replay.added == 0)
            assert(party.recoveredItems.rows[1].quantity == 1 and party.recoveredItems.rows[2].quantity == 1)
        """)

    def test_event_rows_and_counter_no_longer_fix_a_grade(self):
        stone_rows = [row for row in rows("EventEffectData.csv") if row["op"] == "DROP_SKILL_STONE"]
        self.assertTrue(stone_rows)
        self.assertTrue(all(row["grade"] == "" for row in stone_rows))
        event_source = (ROOT / "RootDesk/MyDesk/Exploration/Domain/DungeonEventLogic.mlua").read_text(encoding="utf-8")
        self.assertIn("party.pendingEventSkillStoneRewards = (party.pendingEventSkillStoneRewards or 0) + 1", event_source)
        for path in ("RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua",
                     "RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua"):
            source = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn("party.pendingEventSkillStoneRewards", source, path)
            self.assertIn('gradeSource = "DUNGEON_NORMAL_MONSTER"', source, path)


if __name__ == "__main__":
    unittest.main(verbosity=2)
