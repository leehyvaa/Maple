"""Host checks for data-driven consumable use resolution."""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT

DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"


class ConsumableUseCatalog(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        with (DATA / "ItemUseData.csv").open(encoding="utf-8-sig", newline="") as handle:
            source = list(csv.DictReader(handle))
        self.source = source
        def get_table(_, name):
            if name != "ItemUseData":
                return None
            return self.h.lua.table_from({
                "GetRowCount": lambda _: len(source),
                "GetCell": lambda _, index, key: source[index - 1].get(key, ""),
            })
        self.h.lua.globals()._DataService = self.h.lua.table_from({"GetTable": get_table})
        self.h.lua.globals()._MasterDataValueLogic = self.h.lua.table_from({"CopyValue": lambda _, value: value})
        self.h.load_class("ItemUseCatalogLogic")

    def test_mastery_stone_reuses_the_existing_rule_reference(self):
        use = self.h.lua.eval("""function()
            return _ItemUseCatalogLogic:Resolve("mastery_stone")
        end""")()
        self.assertEqual(use["useKind"], "MASTERY")
        self.assertEqual(use["parameterSource"], "SKILL_SYSTEM_RULE")
        self.assertEqual(use["parameterKey"], "MASTERY_STONE_EXP")
        self.assertEqual(use["targetKind"], "CHARACTER")

    def test_skill_book_prefix_resolves_without_hiding_the_exact_stone(self):
        kind = self.h.lua.eval("""function()
            local book=_ItemUseCatalogLogic:Resolve("skill_stone.skill_monster_mon_slime")
            local stone=_ItemUseCatalogLogic:Resolve("mastery_stone")
            return book.useKind .. ":" .. stone.useKind
        end""")()
        self.assertEqual(kind, "SKILL_BOOK:MASTERY")

    def test_low_balance_and_request_conflict_leave_the_original_stack(self):
        self.h.load_class("PlayerInventoryComponent", only={"UseMasteryItem", "MasterySpendFingerprint"})
        self.h.lua.execute("""
            _SkillMasteryProgressPolicyLogic = {
                PlanStoneSpend=function() return {ok=true, total=3, entries={}} end,
                ApplyStoneSpendPlan=function() return {ok=false, code="SAVE_FAILED"} end
            }
            local component=_PlayerInventoryComponent
            component.PayloadJson=_HttpService:JSONEncode({dataVersion=4, appliedOps={schemaVersion=1},
                stackables={mastery_stone=1}})
            component.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            component.RestorePayload=function(self, payload) self.PayloadJson=payload end
        """)
        outcome = self.h.lua.eval("""function()
            local character={characterId="c1"}
            local spends={{slot="slot1", count=3}}
            local low=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone", spends, 4, "req-low")
            local lowBalance=_HttpService:JSONDecode(_PlayerInventoryComponent.PayloadJson).stackables.mastery_stone
            _PlayerInventoryComponent.PayloadJson=_HttpService:JSONEncode({dataVersion=4, appliedOps={schemaVersion=1},
                stackables={mastery_stone=5}})
            _SkillMasteryProgressPolicyLogic.ApplyStoneSpendPlan=function() return {ok=false, code="SAVE_FAILED"} end
            local failed=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone", spends, 4, "req-fail")
            local failedBalance=_HttpService:JSONDecode(_PlayerInventoryComponent.PayloadJson).stackables.mastery_stone
            _SkillMasteryProgressPolicyLogic.ApplyStoneSpendPlan=function() return {ok=true, levelsGained=0, results={}} end
            local spent=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone", spends, 4, "req-ok")
            local conflict=_PlayerInventoryComponent:UseMasteryItem(character, "mastery_stone_b", spends,
                _HttpService:JSONDecode(_PlayerInventoryComponent.PayloadJson).dataVersion, "req-ok")
            local after=_HttpService:JSONDecode(_PlayerInventoryComponent.PayloadJson).stackables.mastery_stone
            return {low.code, lowBalance, failed.code, failedBalance, spent.ok, spent.spent, conflict.code, after}
        end""")()
        self.assertEqual(list(outcome.values()), ["MASTERY_STONE_LOW", 1, "SAVE_FAILED", 5, True, 3, "REQUEST_CONFLICT", 2])

    def test_application_uow_failure_retry_and_reload_debit_once(self):
        fixture = dict(next(row for row in self.source if row["itemId"] == "mastery_stone"))
        fixture["itemId"] = "mastery_stone_b"
        fixture["sortOrder"] = "999"
        self.source.append(fixture)
        self.h.load_class("PlayerInventoryComponent", only={"UseMasteryItem", "MasterySpendFingerprint"})
        self.h.load_class("SkillEquipmentApplicationLogic", only={
            "UseMasteryItem", "FindCharacterInData", "Result"})
        self.h.load_class("PersistenceUnitOfWorkLogic", only={
            "Begin", "Commit", "ChangedEntries", "Rollback", "CanBufferExploration"})
        result = self.h.lua.eval("""function()
            _SkillMasteryProgressPolicyLogic={
                PlanStoneSpend=function()return {ok=true,total=2,entries={}} end,
                ApplyStoneSpendPlan=function(_,character)
                    character.masteryExp=(character.masteryExp or 0)+2
                    return {ok=true,levelsGained=0,results={}}
                end}
            local inventory=_PlayerInventoryComponent
            inventory.PayloadJson=_HttpService:JSONEncode({dataVersion=4,appliedOps={schemaVersion=1},
                stackables={mastery_stone=4,mastery_stone_b=4}})
            inventory.CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson) end
            inventory.RestorePayload=function(self,text)self.PayloadJson=text end
            local characters={PayloadJson=_HttpService:JSONEncode({dataVersion=1,
                characters={{characterId="c1",masteryExp=0}}})}
            characters.CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson) end
            characters.ReplaceData=function(self,data)self.PayloadJson=_HttpService:JSONEncode(data) end
            characters.RestorePayload=function(self,text)self.PayloadJson=text end
            local coordinator={WriteInProgress=false}
            saveOk=false;saveCount=0
            local manager={LoadComplete=true,LoadSucceeded=true,
                MarkDomainsDirty=function()end,
                SaveDomainsAtomicAndWait=function()
                    saveCount=saveCount+1
                    return saveOk
                end,
                BuildClientSnapshotJson=function()return "snapshot" end}
            _UtilLogic={NewGuid=function()return "observation" end}
            _PersistenceDomainRegistryLogic={InventoryKey="Inventory",CharactersKey="Characters",
                GetDescriptor=function(_,key)
                    if key=="Inventory" then return {componentType="script.PlayerInventoryComponent"} end
                    if key=="Characters" then return {componentType="script.CharacterDataComponent"} end
                end}
            local components={
                ["script.PlayerInventoryComponent"]=inventory,
                ["script.CharacterDataComponent"]=characters,
                ["script.PlayerDBManagerComponent"]=manager,
                ["script.PlayerSaveCoordinatorComponent"]=coordinator}
            local owner={GetComponent=function(_,key)return components[key] end}
            local initialInventory,initialCharacters=inventory.PayloadJson,characters.PayloadJson
            local spends={{slot="slot1",count=2}}
            local failed=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"c1","mastery_stone_b",spends,4,"req-1")
            local restored=inventory.PayloadJson==initialInventory and characters.PayloadJson==initialCharacters
            saveOk=true
            local success=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"c1","mastery_stone_b",spends,4,"req-1")
            -- A fresh decoded component after reconnect must still recognize the saved receipt.
            inventory.PayloadJson=tostring(inventory.PayloadJson)
            characters.PayloadJson=tostring(characters.PayloadJson)
            local duplicate=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"c1","mastery_stone_b",spends,4,"req-1")
            local conflict=_SkillEquipmentApplicationLogic:UseMasteryItem(owner,"c1","mastery_stone",spends,5,"req-1")
            local amounts=_HttpService:JSONDecode(inventory.PayloadJson).stackables
            local mastery=_HttpService:JSONDecode(characters.PayloadJson).characters[1].masteryExp
            return {failed.code,restored,success.ok,duplicate.ok,conflict.code,
                amounts.mastery_stone_b,amounts.mastery_stone,mastery,saveCount}
        end""")()
        self.assertEqual(list(result.values()), ["SAVE_FAILED", True, True, True,
                                                  "REQUEST_CONFLICT", 2, 4, 2, 2])


if __name__ == "__main__":
    unittest.main(verbosity=2)
