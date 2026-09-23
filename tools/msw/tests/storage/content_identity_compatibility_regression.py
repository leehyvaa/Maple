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
        self.h.lua.globals()._MasterDataValueLogic = self.h.lua.table_from({
            "CopyValue": lambda _, value: value,
        })
        self.h.lua.globals()._CharacterGenerationCatalogLogic = self.h.lua.table_from({
            "StableHash": lambda _, text: sum(text.encode("utf-8")) % 100000,
        })
        self.h.load_class("SkillCompatibilityCatalogLogic")
        self.h.load_class("CharacterDomainLogic", only={"PreflightCharacterSkills", "ResolveDefaultUniqueSkillId"})
        self.h.lua.execute("""
            _UniqueSkillEvolutionCatalogLogic = {
                EnsureLoaded=function() return true end,
                Get=function(self,id)
                    if id=="unique_v2_vitality" or string.sub(id or "",1,18)=="unique_v2_vitality_" then
                        return {id="unique_v2_vitality"}
                    end
                end
            }
            _MonsterSkillCatalogLogic = {
                EnsureLoaded=function() return true end,
                Get=function(self,id)
                    if string.sub(id or "",1,14)=="skill_monster_" then return {id=id} end
                end
            }
            _SkillDefinitionCatalogLogic = {
                EnsureLoaded=function() return true end,
                CanonicalUniqueSkillId=function() return "" end,
                CanonicalSkillId=function() return "" end,
                GetUniqueSkill=function() return nil end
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

    def test_current_monster_skill_is_not_rewritten(self):
        ok = self.h.lua.eval("""function()
            local current = _CharacterDomainLogic:PreflightCharacterSkills({
                characterId="c2", uniqueSkillId="unique_v2_vitality",
                skillSlots={slot1="skill_monster_mon_slime",slot2="",slot3="",slot4="",slot5=""}
            })
            return current.ok
        end""")()
        self.assertEqual(ok, True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
