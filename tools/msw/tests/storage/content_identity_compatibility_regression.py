"""Host checks for frozen skill migration and unresolved owned ids."""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT

DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class IdentityCompatibility(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        tables = {
            "SkillCompatibilityData": rows("SkillCompatibilityData"),
            "SkillLegacyPoolData": rows("SkillLegacyPoolData"),
            "UniqueSkillEvolutionData": rows("UniqueSkillEvolutionData"),
            "PromotionProgressionData": rows("PromotionProgressionData"),
            "DataSetManifestData": rows("DataSetManifestData"),
        }
        def get_table(_, name):
            source = tables.get(name)
            if source is None:
                return None
            return self.h.lua.table_from({
                "GetRowCount": lambda _, source=source: len(source),
                "GetCell": lambda _, index, key, source=source: source[index - 1].get(key, ""),
            })
        self.h.lua.globals()._DataService = self.h.lua.table_from({"GetTable": get_table})
        self.h.lua.globals()._CharacterGenerationCatalogLogic = self.h.lua.table_from({
            "StableHash": lambda _, text: sum(text.encode("utf-8")) % 100000,
        })
        self.h.load_class("SkillCompatibilityCatalogLogic")
        self.h.load_class("UniqueSkillEvolutionCatalogLogic")
        self.h.load_class("CharacterDomainLogic", only={"PreflightCharacterSkills", "ResolveDefaultUniqueSkillId"})
        # a68c9f651/32926403c: preflight reads through the authored owned readers and
        # checks retained growth ceilings first; only their base catalogs are stubbed.
        self.h.load_class("MonsterSkillCatalogLogic", only={"GetOwned"})
        self.h.load_class("SkillDefinitionCatalogLogic", only={
            "CanonicalOwnedSkillId", "GetOwnedUniqueSkill", "CanonicalOwnedUniqueSkillId"})
        self.h.lua.execute("""
            _MonsterSkillCatalogLogic.EnsureLoaded=function() return true end
            _MonsterSkillCatalogLogic.Get=function(self,id)
                if string.sub(id or "",1,14)=="skill_monster_" then return {id=id} end
            end
            _SkillDefinitionCatalogLogic.EnsureLoaded=function() return true end
            _SkillDefinitionCatalogLogic.CanonicalUniqueSkillId=function() return "" end
            _SkillDefinitionCatalogLogic.CanonicalSkillId=function() return "" end
            _SkillDefinitionCatalogLogic.GetUniqueSkill=function() return nil end
            _SkillGrowthRuleCatalogLogic = {
                GetMaximumPowerScoreLevel=function(self,kind) assert(kind=="UNIQUE_LEVEL") return 5 end,
                GetMasteryMaxLevel=function() return 10 end
            }
        """)

    def test_unknown_unique_and_slot_ids_do_not_resolve(self):
        result = self.h.lua.eval("""function()
            local unknown = _CharacterDomainLogic:PreflightCharacterSkills({
                characterId="c1", uniqueSkillId="unique_v2_not_a_family",
                skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""}
            })
            local slot = _CharacterDomainLogic:PreflightCharacterSkills({
                characterId="c1", uniqueSkillId="unique_v2_vitality",
                skillSlots={slot1="skill_not_real",slot2="",slot3="",slot4="",slot5=""}
            })
            return {unknown.code, slot.code}
        end""")()
        self.assertEqual(list(result.values()), ["CONTENT_REFERENCE_UNRESOLVED", "CONTENT_REFERENCE_UNRESOLVED"])

    def test_frozen_pool_gaps_reject_before_publishing_migration_candidates(self):
        original = rows("SkillLegacyPoolData")
        rules = rows("SkillCompatibilityData")
        catalog = self.h.lua.globals()._SkillCompatibilityCatalogLogic
        for rule_id in ("LEGACY_UNIQUE_V1", "LEGACY_SLOT_V1"):
            selected = [row for row in original if row["ruleId"] == rule_id]
            for orders in ((1, 3), (3, 1), (2,), (1, 1000)):
                with self.subTest(rule_id=rule_id, orders=orders):
                    altered = [dict(row) for row in original if row["ruleId"] != rule_id]
                    altered.extend({**selected[index], "sortOrder": str(order)}
                                   for index, order in enumerate(orders))
                    before = [dict(row) for row in altered]
                    tables = {"SkillCompatibilityData": rules, "SkillLegacyPoolData": altered}
                    def get_table(_, name):
                        source = tables.get(name)
                        if source is None:
                            return None
                        return self.h.lua.table_from({
                            "GetRowCount": lambda _: len(source),
                            "GetCell": lambda _, index, key: source[index - 1].get(key, ""),
                        })
                    self.h.lua.globals()._DataService = self.h.lua.table_from({"GetTable": get_table})
                    for field in ("LegacyUnique", "LegacySlot", "UniqueCandidates", "SlotCandidates"):
                        catalog[field] = None
                    self.assertIsNone(catalog.ReadLegacyPool(catalog, get_table(None, "SkillLegacyPoolData")))
                    self.assertIs(catalog.EnsureLoaded(catalog), False)
                    for field in ("LegacyUnique", "LegacySlot", "UniqueCandidates", "SlotCandidates"):
                        self.assertIsNone(catalog[field], field)
                    self.assertEqual(altered, before)

    def test_known_legacy_unique_stays_on_the_frozen_pool(self):
        first = self.h.lua.eval("""function()
            local legacy = _CharacterDomainLogic:PreflightCharacterSkills({
                characterId="owned-1", templateId="legacy", uniqueSkillId="unique_guard_stance",
                skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""}
            })
            local character={characterId="owned-1", templateId="legacy", baseName="Ada", uniqueSkillId=""}
            return {legacy.ok, _CharacterDomainLogic:ResolveDefaultUniqueSkillId(character),
                _CharacterDomainLogic:ResolveDefaultUniqueSkillId(character),
                #_SkillCompatibilityCatalogLogic:GetLegacyUniqueCandidates()}
        end""")()
        values = list(first.values())
        self.assertEqual(values[0], True)
        self.assertEqual(values[1], values[2])
        self.assertEqual(values[3], 10)
        self.assertTrue(str(values[1]).startswith("unique_v2_"))

    def test_id02_retired_from_generation_keeps_owned_unique_definition(self):
        # Retiring an offer must not retire the persisted family or any of its stage IDs.
        h = create_harness()
        unique = rows("UniqueSkillEvolutionData")
        for row in unique:
            if row["familyId"] == "vitality":
                row["generationEnabled"] = "false"
        tables = {"UniqueSkillEvolutionData": unique,
                  "PromotionProgressionData": rows("PromotionProgressionData"),
                  "DataSetManifestData": rows("DataSetManifestData")}

        def get_table(_, name):
            source = tables.get(name)
            if source is None:
                return None
            return h.lua.table_from({
                "GetRowCount": lambda _: len(source),
                "GetCell": lambda _, index, key: source[index - 1].get(key, ""),
            })

        h.lua.globals()._DataService = h.lua.table_from({"GetTable": get_table})
        h.load_class("UniqueSkillEvolutionCatalogLogic", only={"EnsureLoaded", "Get", "GetIds", "GetGenerationIds"})
        result = h.lua.eval("""function()
            assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
            local offered = _UniqueSkillEvolutionCatalogLogic:GetGenerationIds()
            for _, id in ipairs(offered) do assert(id ~= "unique_v2_vitality") end
            local owned = _UniqueSkillEvolutionCatalogLogic:Get("unique_v2_vitality", 5)
            local stage = _UniqueSkillEvolutionCatalogLogic:Get("unique_v2_vitality_s5")
            return {#_UniqueSkillEvolutionCatalogLogic:GetIds(), #offered,
                owned ~= nil and owned.stageSkillId, stage ~= nil and stage.id}
        end""")()
        self.assertEqual(list(result.values()), [10, 9, "unique_v2_vitality_s5", "unique_v2_vitality"])

    def test_id04_legacy_unique_matches_pre_extension_selection(self):
        # 14a6978f: CharacterDomain.ResolveDefaultUniqueSkillId used DJB2-v1 over
        # "unique-first-job-backfill:<characterId>:<templateId>:<name>" and
        # CombatSkillCatalogLogic.SelectUniqueSkillId selected seed % 10.
        frozen = [row["candidateId"] for row in rows("SkillLegacyPoolData")
                  if row["ruleId"] == "LEGACY_UNIQUE_V1"]
        self.assertEqual(frozen, ["unique_v2_" + family for family in (
            "vitality", "bulwark", "flurry", "ignition", "frost", "lightning",
            "venom", "shadow", "gravity", "resonance")])

        def historical_hash(value):
            state = 5381
            for byte in value.encode("utf-8"):
                state = (state * 33 + byte) % 2147483647
            return max(1, state)

        self.h.load_class("DeterministicRandomLogic", only={
            "Djb2HashFromSeedV1", "Djb2HashV1", "LegacyCharacterHashV1"})
        self.h.load_class("CharacterGenerationCatalogLogic", only={"StableHash"})
        for character_id, template_id, base_name in (
            ("owned-1", "legacy", "Ada"), ("owned-2", "legacy", "Bora"),
            ("owned-3", "warrior", "Cai"), ("owned-4", "", "Dara"),
        ):
            with self.subTest(character_id=character_id):
                seed = historical_hash("unique-first-job-backfill:"
                                       + character_id + ":" + template_id + ":" + base_name)
                expected = frozen[seed % len(frozen)]
                actual = self.h.lua.globals()._CharacterDomainLogic.ResolveDefaultUniqueSkillId(
                    self.h.lua.globals()._CharacterDomainLogic,
                    self.h.lua.table_from({"characterId": character_id, "templateId": template_id,
                                           "baseName": base_name, "uniqueSkillId": "unique_guard_stance"}))
                self.assertEqual(actual, expected)

    def test_current_monster_skill_is_not_rewritten(self):
        ok = self.h.lua.eval("""function()
            local current = _CharacterDomainLogic:PreflightCharacterSkills({
                characterId="c2", uniqueSkillId="unique_v2_vitality",
                skillSlots={slot1="skill_monster_mon_slime",slot2="",slot3="",slot4="",slot5=""}
            })
            return current.ok
        end""")()
        self.assertEqual(ok, True)

    def test_alias_cycle_class_mismatch_and_missing_target_are_rejected(self):
        h = create_harness()

        def bind(rule_rows):
            tables = {"SkillCompatibilityData": rule_rows, "SkillLegacyPoolData": rows("SkillLegacyPoolData")}

            def get_table(_, name):
                source = tables.get(name)
                if source is None:
                    return None
                return h.lua.table_from({
                    "GetRowCount": lambda _, source=source: len(source),
                    "GetCell": lambda _, index, key, source=source: source[index - 1].get(key, ""),
                })
            h.lua.globals()._DataService = h.lua.table_from({"GetTable": get_table})
            h.lua.globals()._SkillCompatibilityCatalogLogic.LegacyUnique = None
            h.lua.globals()._SkillCompatibilityCatalogLogic.UniqueCandidates = None

        h.load_class("SkillCompatibilityCatalogLogic")
        base = {
            "skillClass": "UNIQUE_FAMILY", "resolutionKind": "ALIAS", "migrationRuleId": "", "targetId": "unique_v2_b",
        }
        cases = [
            ("cycle", [
                {**base, "sourceId": "unique_v2_a", "targetId": "unique_v2_b"},
                {**base, "sourceId": "unique_v2_b", "targetId": "unique_v2_a"},
            ]),
            ("class", [
                {**base, "sourceId": "unique_v2_a", "targetId": "skill_monster_mon_slime"},
                {**base, "sourceId": "skill_monster_mon_slime", "skillClass": "SLOT", "targetId": "unique_v2_a"},
            ]),
            ("missing", [{**base, "sourceId": "unique_v2_a", "targetId": "unique_v2_missing"}]),
        ]
        for name, rule_rows in cases:
            with self.subTest(name=name):
                bind(rule_rows)
                loaded = h.lua.eval("function() return _SkillCompatibilityCatalogLogic:EnsureLoaded() end")()
                self.assertEqual(loaded, False)

    def test_alias_and_canonical_skillbooks_merge_once(self):
        h = create_harness()
        h.load_class("SkillProjectionDomainLogic", only={"NormalizeSkillStoneStackables"})
        h.lua.execute("""
            _SkillDefinitionCatalogLogic={
                EnsureLoaded=function() return true end,
                CanonicalSkillId=function(self, id)
                    return (id=="MONSTER_mon_slime" or id=="skill_monster_mon_slime") and "skill_monster_mon_slime" or ""
                end,
                GetSlotSkillIds=function() return {"skill_monster_mon_slime"} end,
                LegacyAlias=function(self, skillId)
                    return skillId=="skill_monster_mon_slime" and "MONSTER_mon_slime" or ""
                end
            }
        """)
        amounts = h.lua.eval("""function()
            local stackables={["skill_stone.skill_monster_mon_slime"]=2, ["skill_stone.MONSTER_mon_slime"]=3}
            local first=_SkillProjectionDomainLogic:NormalizeSkillStoneStackables(stackables)
            local second=_SkillProjectionDomainLogic:NormalizeSkillStoneStackables(stackables)
            return {first, second, stackables["skill_stone.skill_monster_mon_slime"], stackables["skill_stone.MONSTER_mon_slime"] == nil}
        end""")()
        self.assertEqual(list(amounts.values()), [True, False, 5, True])

    def test_deleting_an_owned_id_is_an_identity_break(self):
        import subprocess
        script = r"""
const {compareCatalogs}=require('./tools/msw/lib/content_compatibility.cjs');
const diffs=compareCatalogs(
  [{skillId:'owned_new', displayName:'Owned'}],
  [],
  'skillId',
  ['skillId']);
if (diffs.length!==1 || diffs[0].kind!=='IDENTITY_BREAK' || diffs[0].id!=='owned_new') process.exit(2);
"""
        completed = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
