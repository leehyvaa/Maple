"""Exercise the equipment application gate against live exploration reservation queries."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EquipmentExplorationReservationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("InventoryEquipmentBindingPolicyLogic", {"FindEquippedOwner"})
        self.h.load_class("PlayerInventorySupportLogic", {"FindEquippedOwner", "EquipmentSlotField"})
        self.h.load_class("PlayerRunStateComponent", {
            "ReservationBlocksEquipment", "CheckExplorationEquipmentReservation"
        })
        self.h.load_class("ExplorationEquipmentReservationDomainLogic")
        self.h.load_class("SkillEquipmentApplicationLogic", {
            "EquipmentResult", "CheckEquipmentReservation", "EquipItem", "SwapEquipment", "UnequipItem"
        })
        self.lua = self.h.lua
        self.lua.execute('''
            _PersistenceDomainRegistryLogic = {
                InventoryKey='Inventory', CharactersKey='Characters', GameplayFactOutboxKey='GameplayFactOutbox'
            }
            _PersistenceUnitOfWorkLogic = {
                Begin=function() return {ok=true, code='OK'} end
            }
            inventoryData = {
                dataVersion=7, lastActionId='old',
                items={blade={kind='EQUIPMENT',slot='WEAPON'},
                    spare={kind='EQUIPMENT',slot='WEAPON'}},
                equippedByCharacter={a={weapon='blade'},b={weapon='spare'},c={weapon=''}}
            }
            applyEquipCalls=0; applySwapCalls=0; applyUnequipCalls=0; queryCalls=0
            inventory={
                GetData=function() return inventoryData end,
                ApplyEquip=function(_, _, _, expectedVersion, actionId)
                    applyEquipCalls=applyEquipCalls+1
                    if inventoryData.lastActionId==actionId then
                        return {ok=true,code='OK',mutated=false,version=inventoryData.dataVersion}
                    end
                    if inventoryData.dataVersion~=expectedVersion then
                        return {ok=false,code='VERSION_CONFLICT',mutated=false,version=inventoryData.dataVersion}
                    end
                    return {ok=true,code='OK',mutated=false,version=inventoryData.dataVersion}
                end,
                ApplySwapEquipment=function(_, _, _, expectedVersion, actionId)
                    applySwapCalls=applySwapCalls+1
                    if inventoryData.lastActionId==actionId then
                        return {ok=true,code='OK',mutated=false,version=inventoryData.dataVersion}
                    end
                    if inventoryData.dataVersion~=expectedVersion then
                        return {ok=false,code='VERSION_CONFLICT',mutated=false,version=inventoryData.dataVersion}
                    end
                    return {ok=true,code='OK',mutated=false,version=inventoryData.dataVersion}
                end,
                ApplyUnequip=function()
                    applyUnequipCalls=applyUnequipCalls+1
                    return {ok=true,code='OK',mutated=false,version=inventoryData.dataVersion}
                end
            }
            pending={_T={ephemeralAutoRuns={}}}
            runs=_PlayerRunStateComponent
            local realCheck=runs.CheckExplorationEquipmentReservation
            runs.CheckExplorationEquipmentReservation=function(self, itemId, targetId)
                queryCalls=queryCalls+1
                return realCheck(self,itemId,targetId)
            end
            owner={Id='reservation-fixture',GetComponent=function(_, name)
                if name=='script.PlayerInventoryComponent' then return inventory end
                if name=='script.CharacterDataComponent' then return {} end
                if name=='script.PlayerGameplayFactOutboxComponent' then return {} end
                if name=='script.PlayerRunStateComponent' then return runs end
                if name=='script.PendingJobComponent' then return pending end
            end}
            runs.Entity=owner
            app=_SkillEquipmentApplicationLogic
            function reserveAuto(jobId, memberId, itemId, state)
                pending._T.ephemeralAutoRuns[jobId]={job={state=state or 'RUNNING'},
                    equipmentReservation={memberIds={memberId},itemIdsByMember={[memberId]={itemId}}}}
            end
        ''')

    def test_equip_blocks_other_squad_but_allows_same_squad(self):
        self.lua.execute('''
            reserveAuto('job','a','blade')
            pending._T.ephemeralAutoRuns.job.equipmentReservation.memberIds={'a','b'}
            -- The original squad has since put the item in storage; its frozen recipe still uses it.
            inventoryData.equippedByCharacter.a.weapon=''
            local denied=app:EquipItem(owner,'c','blade',7,'new')
            assert(denied.code=='EQUIPMENT_RESERVED_FOR_EXPLORATION')
            assert(applyEquipCalls==0 and inventoryData.dataVersion==7)
            assert(app:EquipItem(owner,'b','blade',7,'same').ok)
            assert(applyEquipCalls==1)
        ''')

    def test_completed_receipt_and_version_conflict_precede_query(self):
        self.lua.execute('''
            reserveAuto('job','a','blade')
            inventoryData.lastActionId='done'
            assert(app:EquipItem(owner,'c','blade',6,'done').ok)
            assert(app:SwapEquipment(owner,'c','blade',6,'done').ok)
            assert(queryCalls==0)
            assert(app:EquipItem(owner,'c','blade',6,'stale').code=='VERSION_CONFLICT')
            assert(app:SwapEquipment(owner,'c','blade',6,'stale').code=='VERSION_CONFLICT')
            assert(queryCalls==0 and applyEquipCalls==2 and applySwapCalls==2)
        ''')

    def test_swap_checks_selected_and_displaced_item_destinations(self):
        self.lua.execute('''
            reserveAuto('selected','a','blade')
            assert(app:SwapEquipment(owner,'b','blade',7,'first').code=='EQUIPMENT_RESERVED_FOR_EXPLORATION')
            assert(applySwapCalls==0)
            pending._T.ephemeralAutoRuns={}
            reserveAuto('displaced','b','spare')
            assert(app:SwapEquipment(owner,'b','blade',7,'second').code=='EQUIPMENT_RESERVED_FOR_EXPLORATION')
            assert(applySwapCalls==0 and queryCalls==3)
            pending._T.ephemeralAutoRuns={}
            assert(app:SwapEquipment(owner,'b','blade',7,'allowed').ok)
            assert(applySwapCalls==1 and queryCalls==5)
        ''')

    def test_manual_reservation_and_unrelated_lifecycle_job(self):
        self.lua.execute('''
            runs._T={ephemeralRuns={run={data={state='ACTIVE'},
                equipmentReservation={memberIds={'a'},itemIdsByMember={a={'blade'}}}}}}
            inventoryData.equippedByCharacter.a.weapon=''
            assert(app:EquipItem(owner,'c','blade',7,'manual').code=='EQUIPMENT_RESERVED_FOR_EXPLORATION')
            runs._T.ephemeralRuns={}
            pending._T.ephemeralAutoRuns={}
            pending.jobs={heal={jobType='HEAL_LIGHT',state='RUNNING',characterId='a'}}
            assert(app:EquipItem(owner,'c','blade',7,'healing').ok)
            assert(applyEquipCalls==1)
        ''')

    def test_plain_unequip_does_not_query_reservation(self):
        self.lua.execute('''
            reserveAuto('job','a','blade')
            assert(app:UnequipItem(owner,'a','WEAPON',7,'remove').ok)
            assert(applyUnequipCalls==1 and queryCalls==0)
        ''')


if __name__ == "__main__":
    unittest.main()
