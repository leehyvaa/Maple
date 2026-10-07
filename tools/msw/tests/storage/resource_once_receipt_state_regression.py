"""Boolean once receipts use an explicit presence state; structured receipts keep their own contract."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ResourceOnceReceiptStateRegression(unittest.TestCase):
    def energy_harness(self):
        h = create_harness()
        h.load_class('ResourceEconomyCatalogLogic', only={'GetNumber'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PlayerResourceRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            rules = {row['ruleId']: int(row['numberValue']) for row in csv.DictReader(stream)
                     if row['enabled'] == 'true'}
        h.lua.globals()._ResourceEconomyCatalogLogic.NumberRules = h.lua.table_from(rules)
        h.lua.execute('_ResourceEconomyCatalogLogic.EnsureLoaded=function()return true end')
        return h

    def test_energy_refund_rejects_unsupported_evidence_before_refresh_or_overwrite(self):
        h = self.energy_harness()
        h.lua.execute('''
            local function fresh()
                return {schemaVersion=4,dataVersion=7,gold=100,unknown={keep='yes'},
                    energy={current=80,max=100,rechargeIntervalMs=360000,nextRechargeAtUtcMs=0},
                    appliedOps={schemaVersion=1,consume=true},appliedOpOrder={'consume'},
                    energySpendAmounts={schemaVersion=1,consume=10},energyRefunds={schemaVersion=1}}
            end
            for _,entry in ipairs({false,123,'future-marker',{schemaVersion=2,keep='receipt'}}) do
                for _,field in ipairs({'consume','refund','binding'}) do
                    local data=fresh()
                    if field=='binding' then data.energyRefunds.consume=entry
                    else data.appliedOps[field]=entry end
                    local before=_HttpService:JSONEncode(data)
                    local result=_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(data,'consume','refund',1000)
                    -- Nonempty legacy string bindings are completed refunds, independent of their operation name.
                    if field=='binding' and type(entry)=='string' then
                        assert(result.ok and result.duplicate and not result.mutated)
                    else
                        assert(not result.ok and result.code=='OPERATION_RECEIPT_UNSUPPORTED' and not result.mutated,
                            field..' cannot reinterpret an unsupported receipt')
                        assert(_HttpService:JSONEncode(data)==before,'rejection must precede recharge and map defaults')
                    end
                end
            end
            local empty=fresh(); empty.energyRefunds.consume=''
            local before=_HttpService:JSONEncode(empty)
            local result=_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(empty,'consume','refund',1000)
            assert(not result.ok and result.code=='OPERATION_RECEIPT_UNSUPPORTED')
            assert(_HttpService:JSONEncode(empty)==before)
        ''')

    def test_energy_refund_never_treats_invalid_recorded_spend_as_a_credit_or_default(self):
        h = self.energy_harness()
        h.lua.execute('''
            for _,amount in ipairs({-10,0,0.5,false,'10',9007199254740992}) do
                local data={schemaVersion=4,dataVersion=7,gold=100,
                    energy={current=100,max=100,rechargeIntervalMs=360000,nextRechargeAtUtcMs=0},
                    appliedOps={schemaVersion=1,consume=true},appliedOpOrder={'consume'},
                    energySpendAmounts={schemaVersion=1,consume=amount},energyRefunds={schemaVersion=1}}
                local before=_HttpService:JSONEncode(data)
                local result=_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(data,'consume','refund',1000)
                assert(not result.ok and result.code=='ENERGY_COST_INVALID' and not result.mutated)
                assert(_HttpService:JSONEncode(data)==before,'invalid spend amount must not debit, credit, or receipt')
            end
        ''')

    def test_energy_refund_legacy_and_recorded_cost_roundtrip_bind_each_spend_once(self):
        h = self.energy_harness()
        h.lua.execute('''
            for _,recorded in ipairs({false,17}) do
                local data={schemaVersion=4,dataVersion=7,gold=100,unknown={keep='yes'},
                    energy={current=100,max=100,rechargeIntervalMs=360000,nextRechargeAtUtcMs=0},
                    appliedOps={schemaVersion=1,consume=true},appliedOpOrder={'consume'},
                    energySpendAmounts={schemaVersion=1},energyRefunds={schemaVersion=1}}
                if recorded then data.energySpendAmounts.consume=recorded end
                local cost=recorded or _ResourceEconomyCatalogLogic:GetNumber('ENERGY_COST_PER_EXPEDITION')
                local applied=_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(data,'consume','refund',1000)
                assert(applied.ok and applied.mutated and applied.cost==cost and data.energy.current==100+cost)
                local cold=_HttpService:JSONDecode(applied.payloadJson)
                local before=_HttpService:JSONEncode(cold)
                local duplicate=_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(cold,'consume','retry',1000)
                assert(duplicate.ok and duplicate.duplicate and not duplicate.mutated)
                assert(_HttpService:JSONEncode(cold)==before and cold.energyRefunds.consume=='refund')
                assert(cold.appliedOps.refund==true and cold.appliedOps.retry==nil and cold.unknown.keep=='yes')
            end
            -- Released evidence may have only the refund marker or only the consume-to-refund binding.
            for _,bindingOnly in ipairs({false,true}) do
                local data={schemaVersion=4,dataVersion=7,gold=100,
                    energy={current=110,max=100,rechargeIntervalMs=360000,nextRechargeAtUtcMs=0},
                    appliedOps={schemaVersion=1,consume=true},appliedOpOrder={'consume'},
                    energySpendAmounts={schemaVersion=1,consume=10},energyRefunds={schemaVersion=1}}
                if bindingOnly then data.energyRefunds.consume='old-refund'
                else data.appliedOps.refund=true end
                local before=_HttpService:JSONEncode(data)
                local result=_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(data,'consume','refund',1000)
                assert(result.ok and result.duplicate and not result.mutated)
                assert(_HttpService:JSONEncode(data)==before)
            end
        ''')

    def test_combined_wallet_alias_overflow_preserves_the_entire_unreceipted_draft(self):
        h = create_harness()
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function(_,store,key)return store=='WALLET'end}
            local data={schemaVersion=4,dataVersion=7,gold=100,
                wallet={schemaVersion=1,promotion_speed_ticket=9007199254740983},
                appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'}}
            local before=_HttpService:JSONEncode(data)
            local rejected=_PlayerResourceSupportLogic:SupportAddWalletOnce(data,'overflow',
                {scout_instant_ticket=5,promotion_speed_ticket=5})
            assert(not rejected.ok and rejected.code=='RESOURCE_RANGE_INVALID' and not rejected.mutated)
            assert(_HttpService:JSONEncode(data)==before,'an unreceipted partial credit cannot survive refusal')
        ''')

    def test_wallet_alias_credit_plan_roundtrip_combines_once_without_rewriting_legacy_keys(self):
        h = create_harness()
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function(_,store,key)return store=='WALLET'end}
            local data={schemaVersion=4,dataVersion=7,gold=100,
                wallet={schemaVersion=1,promotion_speed_ticket=20,scout_instant_ticket=0},
                appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'}}
            local result=_PlayerResourceSupportLogic:SupportAddWalletOnce(data,'alias',
                {scout_instant_ticket=5,promotion_speed_ticket=5})
            assert(result.ok and result.mutated and data.wallet.promotion_speed_ticket==30)
            assert(data.wallet.scout_instant_ticket==0 and data.dataVersion==8)
            local cold=_HttpService:JSONDecode(result.payloadJson)
            local duplicate=_PlayerResourceSupportLogic:SupportAddWalletOnce(cold,'alias',
                {scout_instant_ticket=5,promotion_speed_ticket=5})
            assert(duplicate.ok and not duplicate.mutated and cold.wallet.promotion_speed_ticket==30)
            assert(cold.appliedOps.alias and cold.wallet.schemaVersion==1)
        ''')

    def test_existing_unsupported_receipts_never_spend_grant_exchange_or_replace_evidence(self):
        h = create_harness()
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function(_,store,key)return store=='WALLET' and key=='ore'end}
            local logic=_PlayerResourceSupportLogic
            local actions={
                function(data)return logic:SupportSpendWalletOnce(data,'op',{ore=10})end,
                function(data)return logic:SupportAddWalletOnce(data,'op',{ore=10})end,
                function(data)return logic:SupportSpendGoldOnce(data,'op',10)end,
                function(data)return logic:SupportConsumeEnergy(data,'op',1000)end,
                function(data)return logic:SupportRefundRewardCharge(data,'op',1000)end,
                function(data)return logic:SupportPurchaseEnergy(data,'op',1,1000)end,
                function(data)return logic:SupportExchangeDimensionFragments(data,'op')end}
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()error('unsupported receipt must stop before refresh')end}
            for _,entry in ipairs({false,123,'future-marker',{schemaVersion=2,purchaseId='preserve'}}) do
                for _,invoke in ipairs(actions) do
                    local data={schemaVersion=4,dataVersion=7,gold=100,
                        wallet={schemaVersion=1,ore=100,dimension_crystal=10,dimension_crystal_fragment=500},
                        energy={current=100,max=100,rechargeIntervalMs=1000,nextRechargeAtUtcMs=0},
                        appliedOps={schemaVersion=1,op=entry,['dimension-fragment-exchange:op']=entry}}
                    local before=_HttpService:JSONEncode(data)
                    local result=invoke(data)
                    assert(not result.ok and result.code=='OPERATION_RECEIPT_UNSUPPORTED' and not result.mutated)
                    assert(_HttpService:JSONEncode(data)==before,'existing evidence cannot be replaced by a new operation')
                end
            end
        ''')

    def test_released_boolean_receipt_roundtrip_stays_a_noop_and_new_receipt_applies_once(self):
        h = create_harness()
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function(_,store,key)return store=='WALLET' and key=='ore'end}
            local logic=_PlayerResourceSupportLogic
            local data={schemaVersion=4,dataVersion=7,gold=100,wallet={schemaVersion=1,ore=100},
                appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'},
                energySpendAmounts={schemaVersion=1},energyRefunds={schemaVersion=1}}
            local applied=logic:SupportSpendWalletOnce(data,'spend',{ore=10})
            assert(applied.ok and applied.mutated and data.wallet.ore==90)
            local cold=_HttpService:JSONDecode(applied.payloadJson)
            local duplicate=logic:SupportSpendWalletOnce(cold,'spend',{ore=10})
            assert(duplicate.ok and not duplicate.mutated and cold.wallet.ore==90)
            local gold=logic:SupportSpendGoldOnce(cold,'gold',10)
            assert(gold.ok and gold.mutated and cold.gold==90)
            assert(logic:SupportSpendGoldOnce(cold,'gold',10).mutated==false and cold.gold==90)
            local granted=logic:SupportAddWalletOnce(cold,'grant',{ore=10})
            assert(granted.ok and granted.mutated and cold.wallet.ore==100)
            assert(not logic:SupportAddWalletOnce(cold,'grant',{ore=10}).mutated and cold.wallet.ore==100)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
