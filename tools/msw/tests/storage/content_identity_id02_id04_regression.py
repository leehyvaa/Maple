"""ID02 and ID04 on the character skill resolution and migration paths.

Catalog CSV is read into memory. ID02 flips acquisition flags only on that copy.
This is a host harness run, not a Maker build or account write.
"""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT

DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"
OWNED_SLOT = "skill_monster_mon_slime"
LEGACY_SLOT = "skill_power_strike"


def read_rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def historical_hash(value):
    state = 5381
    for byte in value.encode("utf-8"):
        state = (state * 33 + byte) % 2147483647
    return max(1, state)


class IdentityResolution(unittest.TestCase):
    def load(self, monster_rows=None, unique_rows=None):
        h = create_harness()
        cache = {}

        def table(_, name):
            if name not in cache:
                if name == "MonsterSkillData" and monster_rows is not None:
                    cache[name] = monster_rows
                elif name == "UniqueSkillEvolutionData" and unique_rows is not None:
                    cache[name] = unique_rows
                else:
                    path = DATA / (name + ".csv")
                    if not path.exists():
                        return None
                    cache[name] = read_rows(name)
            rows = cache[name]
            return h.lua.table_from({
                "GetRowCount": lambda _, data=rows: len(data),
                "GetCell": lambda _, index, key, data=rows: data[index - 1].get(key, ""),
            })

        h.lua.globals()._DataService = h.lua.table_from({"GetTable": table})
        for name in (
            "ValidationResultLogic", "SkillCatalogCodecLogic", "MasterDataValueLogic",
            "MonsterSkillCatalogLogic", "UniqueSkillEvolutionCatalogLogic",
            "SkillCompatibilityCatalogLogic", "SkillDefinitionCatalogLogic",
            "SkillGrowthRuleCatalogLogic", "SkillLoadoutPolicyLogic",
            "SkillSelectionPolicyLogic", "DeterministicRandomLogic",
        ):
            h.load_class(name)
        h.load_class("CharacterGenerationCatalogLogic", only={"StableHash"})
        h.load_class("CharacterDomainLogic", only={
            "PreflightCharacterSkills", "ResolveDefaultUniqueSkillId",
            "BackfillCharacterSkills", "MigrateRetiredSlotSkills",
            "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
            "GetUnlockedSkillSlotCount",
        })
        h.lua.execute("""
            _MonsterSkillCatalogLogic.IsServer=function() return true end
            _SkillSourceCatalogLogic={EnsureFirstJobUniqueSkills=function() return true end,
                GetFirstJobUnique=function() return nil end, GetFirstJobUniqueIds=function() return {} end}
            _DiagnosticLogLogic={ShouldLogServer=function() return false end}
            assert(_SkillCompatibilityCatalogLogic:EnsureLoaded())
            assert(_MonsterSkillCatalogLogic:EnsureLoaded())
            assert(_UniqueSkillEvolutionCatalogLogic:EnsureLoaded())
            assert(_SkillDefinitionCatalogLogic:EnsureLoaded())
            assert(_SkillGrowthRuleCatalogLogic:EnsureLoaded())
        """)
        return h

    def test_id02_stopped_acquisition_still_resolves_owned_skill_ids(self):
        # Unique generation retirement stays in content_identity_compatibility_regression.
        monsters = [dict(row) for row in read_rows("MonsterSkillData")]
        self.assertTrue(any(row["skillId"] == OWNED_SLOT for row in monsters))
        for row in monsters:
            if row["skillId"] == OWNED_SLOT:
                row["acquisitionEnabled"] = "false"
        h = self.load(monsters)
        result = h.lua.eval("""function()
            local character={characterId="owned", uniqueSkillId="unique_v2_vitality",
                skillSlots={slot1="skill_monster_mon_slime",slot2="",slot3="",slot4="",slot5=""}}
            local preflight=_CharacterDomainLogic:PreflightCharacterSkills(character)
            local offeredSlot = false
            for _, id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds()) do
                if id=="skill_monster_mon_slime" then offeredSlot=true end
            end
            for _, id in ipairs(_SkillDefinitionCatalogLogic:GetSkillIdsByGrade("COMMON")) do
                if id=="skill_monster_mon_slime" then offeredSlot=true end
            end
            local ownedSlot=_MonsterSkillCatalogLogic:Get("skill_monster_mon_slime")
            return {preflight.ok, preflight.code, offeredSlot,
                ownedSlot ~= nil and ownedSlot.skillId or ""}
        end""")()
        self.assertEqual(list(result.values()), [True, "OK", False, OWNED_SLOT])

    def test_id04_verified_legacy_slot_matches_authored_kind_grade_pool(self):
        # Unique backfill stays in content_identity_compatibility_regression.
        # skill_power_strike remains an ACTIVE/COMMON row in SkillCatalogData, so the
        # retired-slot pool is that kind and grade, not the PASSIVE/RARE default.
        authored = next(row for row in read_rows("SkillCatalogData") if row["skillId"] == LEGACY_SLOT)
        self.assertEqual((authored["kind"], authored["grade"]), ("ACTIVE", "COMMON"))
        # Keep frozen order, but evaluate the current definition after the explicit development
        # replacement. Old rarity values must not equip a newly-ultimate (ULTIMATE grade) skill in a normal slot.
        import json
        current = {row['skillId']: row for row in read_rows('MonsterSkillData')}
        replacements = {old: row['skillId'] for row in current.values()
                        for old in json.loads(row['parametersJson']).get('replacesSkillIds', [])}
        slot_pool = []
        for row in sorted((row for row in read_rows('SkillLegacyPoolData')
                           if row['ruleId'] == 'LEGACY_SLOT_V1'), key=lambda row: int(row['sortOrder'])):
            skill_id = replacements.get(row['candidateId'], row['candidateId'])
            skill = current.get(skill_id)
            if (skill and skill['kind'] == authored['kind'] and skill['grade'] == authored['grade']
                    and skill['grade'] != 'ULTIMATE' and skill['acquisitionEnabled'] != 'false'):
                slot_pool.append(skill_id)
        self.assertGreater(len(slot_pool), 0)
        slot_seed = historical_hash("monster-skill-migration:" + LEGACY_SLOT)
        expected_slot = slot_pool[slot_seed % len(slot_pool)]
        h = self.load()
        migrated = h.lua.eval("""function()
            local character={characterId="owned-1", templateId="legacy", baseName="Ada", promotion=4,
                uniqueSkillId="unique_v2_vitality",
                skillSlots={slot1="skill_power_strike",slot2="",slot3="",slot4="",slot5=""}}
            local knownSlot=_SkillCompatibilityCatalogLogic:IsKnownLegacySlot("skill_power_strike")
            _CharacterDomainLogic:BackfillCharacterSkills(character)
            local slotId=character.skillSlots.slot1
            _CharacterDomainLogic:BackfillCharacterSkills(character)
            return {knownSlot, slotId, character.skillSlots.slot1}
        end""")()
        values = list(migrated.values())
        self.assertEqual(values[0], True)
        self.assertEqual(values[1], expected_slot)
        self.assertEqual(values[2], expected_slot)


if __name__ == "__main__":
    unittest.main(verbosity=2)
