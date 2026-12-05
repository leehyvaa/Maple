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
        self.h.load_class("SkillProjectionDomainLogic", only={"AttachMasteryRefundResult"})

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
            inventory.GetData=inventory.CreateWorkingCopy
            inventory.RestorePayload=function(self,text)self.PayloadJson=text end
            local characters={PayloadJson=_HttpService:JSONEncode({dataVersion=1,
                characters={{characterId="c1",masteryExp=0}}})}
            characters.CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson) end
            characters.ReplaceData=function(self,data)self.PayloadJson=_HttpService:JSONEncode(data) end
            characters.RestorePayload=function(self,text)self.PayloadJson=text end
            local coordinator={WriteInProgress=false,_T={}}
            saveOk=false;saveCount=0
            local manager={LoadComplete=true,LoadSucceeded=true,RequestReady=true,_T={},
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

    def test_new_mastery_item_is_listed_then_used_and_saved_through_the_ui_request(self):
        fixture = dict(next(row for row in self.source if row["itemId"] == "mastery_stone"))
        fixture["itemId"] = "mastery_stone_b"
        fixture["sortOrder"] = "999"
        self.source.append(fixture)
        self.h.load_class("ExpeditionMaintenanceGrowthItemPolicyLogic", only={"AppendUnlistedOwnedSlots", "OwnedCount"})
        self.h.load_class("PlayerInventoryComponent", only={"UseMasteryItem", "MasterySpendFingerprint"})
        self.h.load_class("SkillEquipmentApplicationLogic", only={"UseMasteryItem", "FindCharacterInData", "Result"})
        self.h.load_class("PersistenceUnitOfWorkLogic", only={
            "Begin", "Commit", "ChangedEntries", "Rollback", "CanBufferExploration"})
        self.h.load_class("SkillMasteryUILogic", only={"Confirm", "Close", "SetOpen", "TotalSpend"})
        self.h.load_class("UIRequestWaitLogic")
        result = self.h.lua.eval("""function()
            _ExpeditionMaintenanceRosterPolicyLogic={StackableCount=function(_, snapshot, itemId)
                return (snapshot.stackables or {})[itemId] or 0
            end}
            local catalog={entries={mastery_stone_b={itemId="mastery_stone_b", storageCategory="CONSUMABLE",
                quantitySource="STACKABLE", matchMode="EXACT"}}}
            local slots={}
            local function push(entry) table.insert(slots, entry) end
            _ExpeditionMaintenanceGrowthItemPolicyLogic:AppendUnlistedOwnedSlots(
                {stackables={mastery_stone_b=4}}, catalog, "CONSUMABLE", true, slots, push)
            local listed=slots[1]
            _SkillMasteryProgressPolicyLogic={
                PlanStoneSpend=function() return {ok=true, total=2, entries={}} end,
                ApplyStoneSpendPlan=function(_, character)
                    character.masteryExp=(character.masteryExp or 0)+2
                    return {ok=true, levelsGained=0, results={}}
                end}
            local inventory=_PlayerInventoryComponent
            inventory.PayloadJson=_HttpService:JSONEncode({dataVersion=4, appliedOps={schemaVersion=1},
                stackables={mastery_stone=4, mastery_stone_b=4}})
            inventory.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            inventory.GetData=inventory.CreateWorkingCopy
            inventory.RestorePayload=function(self, text) self.PayloadJson=text end
            local characters={PayloadJson=_HttpService:JSONEncode({dataVersion=1,
                characters={{characterId="c1", masteryExp=0}}})}
            characters.CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end
            characters.ReplaceData=function(self, data) self.PayloadJson=_HttpService:JSONEncode(data) end
            characters.RestorePayload=function(self, text) self.PayloadJson=text end
            saveCount=0
            local manager={LoadComplete=true, LoadSucceeded=true, RequestReady=true,_T={}, MarkDomainsDirty=function() end,
                SaveDomainsAtomicAndWait=function() saveCount=saveCount+1 return true end,
                BuildClientSnapshotJson=function() return "snapshot" end}
            -- This catalog/UI fixture ports account scheduling; authored RPC, item debit and UoW still execute.
            local coordinator={WriteInProgress=false,_T={},RunAccountOperation=function(_,kind,write,invoke)return invoke()end}
            local entity={Id="entity-1", PlayerComponent={UserId="user-1", ProfileCode="profile-1"}, _T={}}
            local bridge={Entity=entity, _T={}, ValidateCaller=function() return "OK" end,
                SendApplicationResult=function() end, SendLegacyResult=function() end}
            local components={
                ["script.PlayerInventoryComponent"]=inventory,
                ["script.CharacterDataComponent"]=characters,
                ["script.PlayerDBManagerComponent"]=manager,
                ["script.PlayerSaveCoordinatorComponent"]=coordinator,
                ["script.GameRequestBridgeComponent"]=bridge}
            entity.GetComponent=function(_, key) return components[key] end
            senderUserId="user-1"
            _UserService={GetUserEntityByUserId=function(_, userId)
                if userId=="user-1" then return entity end
            end}
            _OperatorRestrictionLogic={Check=function() return "OK" end}
            _OperationalRequestApplicationLogic.IsRequestAllowed=function() return true end
            local policy=_PersistenceRuntimePolicyCatalogLogic
            policy.GetRequestRateLimitSpec=function() return {maxCalls=8, refillPerSecond=8} end
            local getInteger=policy.GetInteger
            policy.GetInteger=function(self, key)
                if key=="RPC_TOTAL_MAX_CALLS" or key=="RPC_TOTAL_REFILL_PER_SECOND" then return 64 end
                return getInteger(self, key)
            end
            _UtilLogic={NewGuid=function() return "observation" end, ElapsedSeconds=0}
            _PersistenceDomainRegistryLogic.InventoryKey="Inventory"
            _PersistenceDomainRegistryLogic.CharactersKey="Characters"
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_, key)
                if key=="Inventory" then return {componentType="script.PlayerInventoryComponent"} end
                if key=="Characters" then return {componentType="script.CharacterDataComponent"} end
            end
            local ui=_SkillMasteryUILogic
            local tracked=0
            _ExpeditionMaintenanceUILogic={TrackChildSkillMutation=function(_,operation,action,characterId)
                assert(operation=="UseMasteryItem" and characterId=="c1" and action~="")
                tracked=tracked+1
                return {current=function()return true end,read=function()end,release=function()end,failed=function()end}
            end}
            ui.MutationRequestPort=function(op,id,character,screen)
                return _ExpeditionMaintenanceUILogic:TrackChildSkillMutation(op,id,character,screen)
            end
            ui.ItemId="mastery_stone_b"
            ui.CharacterId="c1"
            ui.InventoryVersion=4
            ui.bridgeHandle=bridge
            ui.RowViews=function() return {{trainable=true, slot="slot1", spendCount=2}} end
            ui:Confirm()
            assert(tracked==1, "mastery request is tracked by the parent UI")
            local amounts=_HttpService:JSONDecode(inventory.PayloadJson).stackables
            local mastery=_HttpService:JSONDecode(characters.PayloadJson).characters[1].masteryExp
            return {listed.itemId, listed.kind, listed.count, listed.usable,
                amounts.mastery_stone_b, amounts.mastery_stone, mastery, saveCount}
        end""")()
        self.assertEqual(list(result.values()), ["mastery_stone_b", "MASTERY", 4, True, 2, 4, 2, 1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
