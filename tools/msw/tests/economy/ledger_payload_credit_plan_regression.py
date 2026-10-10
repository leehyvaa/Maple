"""A raw reward plans every destination before changing either persisted aggregate."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LedgerPayloadCreditPlanRegression(unittest.TestCase):
    def test_free_and_paid_crystal_restore_reject_invalid_amount_or_overflow_without_mutation(self):
        self.h.lua.execute('''
            local split=_DimensionCrystalSplitLogic
            for _,asset in ipairs({'dimension_crystal','paid_dimension_crystal'}) do
                for _,amount in ipairs({-1,0.5,9007199254740992}) do
                    local data={schemaVersion=4,dataVersion=7,wallet={schemaVersion=1,dimension_crystal=10},
                        paidDimensionCrystal=4,appliedOps={schemaVersion=1,old=true},unknown='keep'}
                    local before=_HttpService:JSONEncode(data)
                    local result=split:CreditGraded(data,asset,amount)
                    assert(not result.ok and result.code=='AMOUNT_INVALID')
                    assert(_HttpService:JSONEncode(data)==before)
                end
                local data={schemaVersion=4,dataVersion=7,
                    wallet={schemaVersion=1,dimension_crystal=9007199254740991},paidDimensionCrystal=4,
                    appliedOps={schemaVersion=1,old=true},unknown='keep'}
                local before=_HttpService:JSONEncode(data)
                local result=split:CreditGraded(data,asset,1)
                assert(not result.ok and result.code=='RESOURCE_RANGE_INVALID')
                assert(_HttpService:JSONEncode(data)==before)
            end
        ''')

    def test_crystal_restore_cold_roundtrip_preserves_the_original_paid_and_free_shares(self):
        self.h.lua.execute('''
            local split=_DimensionCrystalSplitLogic
            local data={schemaVersion=4,dataVersion=7,wallet={schemaVersion=1,dimension_crystal=10},
                paidDimensionCrystal=4,appliedOps={schemaVersion=1,old=true},unknown='keep'}
            assert(split:CreditGraded(data,'dimension_crystal',3).ok)
            assert(split:Total(data)==13 and split:Paid(data)==4 and split:Free(data)==9)
            local cold=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
            assert(split:CreditGraded(cold,'paid_dimension_crystal',2).ok)
            assert(split:Total(cold)==15 and split:Paid(cold)==6 and split:Free(cold)==9)
            local before=_HttpService:JSONEncode(cold)
            assert(split:CreditGraded(cold,'dimension_crystal',0).ok)
            assert(split:CreditGraded(cold,'paid_dimension_crystal',0).ok)
            assert(_HttpService:JSONEncode(cold)==before and cold.appliedOps.old and cold.unknown=='keep')
        ''')

    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ResourceLedgerDomainLogic')
        self.h.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function(_,id)
                return ({gold='GOLD',ore='WALLET',IRON='STACKABLE'})[id] or '' end}
            function payloads()
                return {schemaVersion=4,dataVersion=7,gold=10,wallet={schemaVersion=1,ore=20},
                    appliedOps={schemaVersion=1,old=true},unknown='preserve'},
                    {schemaVersion=1,dataVersion=9,stackables={schemaVersion=1,IRON=30},
                    equipment={old={instanceId='preserve'}}}
            end
        ''')

    def test_one_overflow_refuses_the_complete_reward_without_partial_mutation(self):
        self.h.lua.execute('''
            for _,store in ipairs({'GOLD','WALLET','STACKABLE'}) do
                local resources,inventory=payloads()
                if store=='GOLD' then resources.gold=9007199254740991
                elseif store=='WALLET' then resources.wallet.ore=9007199254740991
                else inventory.stackables.IRON=9007199254740991 end
                local beforeR,beforeI=_HttpService:JSONEncode(resources),_HttpService:JSONEncode(inventory)
                local result=_ResourceLedgerDomainLogic:ApplyToPayloads(resources,inventory,{gold=1,ore=1,IRON=1})
                assert(not result.ok and result.code=='RESOURCE_RANGE_INVALID')
                assert(_HttpService:JSONEncode(resources)==beforeR and _HttpService:JSONEncode(inventory)==beforeI)
            end
        ''')

    def test_invalid_stored_balance_cannot_be_floored_or_reinterpreted(self):
        self.h.lua.execute('''
            for _,balance in ipairs({false,'20',-1,1.5}) do
                local resources,inventory=payloads()
                resources.wallet.ore=balance
                local beforeR,beforeI=_HttpService:JSONEncode(resources),_HttpService:JSONEncode(inventory)
                local result=_ResourceLedgerDomainLogic:ApplyToPayloads(resources,inventory,{gold=1,ore=1,IRON=1})
                assert(not result.ok and result.code=='RESOURCE_RANGE_INVALID')
                assert(_HttpService:JSONEncode(resources)==beforeR and _HttpService:JSONEncode(inventory)==beforeI)
            end
            -- Non-finite memory cannot be serialized as JSON; observe the original fields directly.
            local resources,inventory=payloads()
            resources.wallet.ore=math.huge
            local rejected=_ResourceLedgerDomainLogic:ApplyToPayloads(resources,inventory,{gold=1,ore=1,IRON=1})
            assert(not rejected.ok and rejected.code=='RESOURCE_RANGE_INVALID')
            assert(resources.wallet.ore==math.huge and resources.gold==10 and inventory.stackables.IRON==30)
            assert(resources.dataVersion==7 and inventory.dataVersion==9)
        ''')

    def test_valid_released_payloads_keep_metadata_receipts_and_cold_roundtrip(self):
        self.h.lua.execute('''
            local resources,inventory=payloads()
            local result=_ResourceLedgerDomainLogic:ApplyToPayloads(resources,inventory,{gold=1,ore=2,IRON=3})
            assert(result.ok and result.resourceMutated and result.inventoryMutated)
            assert(resources.gold==11 and resources.wallet.ore==22 and inventory.stackables.IRON==33)
            assert(resources.dataVersion==7 and inventory.dataVersion==10)
            local coldR=_HttpService:JSONDecode(_HttpService:JSONEncode(resources))
            local coldI=_HttpService:JSONDecode(_HttpService:JSONEncode(inventory))
            assert(coldR.appliedOps.old and coldR.unknown=='preserve' and coldR.wallet.schemaVersion==1)
            assert(coldI.equipment.old.instanceId=='preserve' and coldI.stackables.schemaVersion==1)
            local empty=_ResourceLedgerDomainLogic:ApplyToPayloads(coldR,coldI,{schemaVersion=1})
            assert(empty.ok and not empty.resourceMutated and not empty.inventoryMutated)
            coldR.gold=9007199254740990; coldR.wallet.ore=nil; coldI.stackables.IRON=nil
            local edge=_ResourceLedgerDomainLogic:ApplyToPayloads(coldR,coldI,{gold=1,ore=2,IRON=3})
            assert(edge.ok and coldR.gold==9007199254740991 and coldR.wallet.ore==2 and coldI.stackables.IRON==3)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
