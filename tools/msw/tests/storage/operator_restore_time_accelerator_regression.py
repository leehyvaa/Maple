"""Legacy reclaim receipts restore immediately usable Time Accelerator stock.

Executes actual Restore/ReadRestoreReceipt/ApplyRestore/audit/receipt/UoW from
the existing player-management host setup, then actual promotion acceleration,
SelectCost and PlayerResource SpendWalletOnce. Only catalog hydration, account
scheduling, native JSON/storage and save success/rejection are ports. The
promotion call is the lower PendingJobs boundary, not Application/Claim/RPC.
No live operator effect, native Transact or platform reconnect is exercised.
"""
import csv
import unittest

import operator_player_management_regression as player_management
from mlua_test_harness import ROOT


class OperatorRestoreTimeAcceleratorRegression(unittest.TestCase):
    def setUp(self):
        case = player_management.OperatorAssetRestoreTests(
            methodName="test_restore_retries_failed_save_with_the_same_operation"
        )
        case.setUp()
        self.h = case.h
        self.lua = self.h.lua
        self.h.load_class("PendingJobSupportLogic", {"SupportAcceleratePromotionJob"})
        self.h.load_class("PlayerResourceMigrationSupportLogic", {"SupportMergeTimeAcceleratorWallet"})
        catalogs = ROOT / "RootDesk/MyDesk/Data/Catalogs"

        def rows(name):
            with (catalogs / name).open(encoding="utf-8-sig", newline="") as source:
                return list(csv.DictReader(source))

        stores = {row["itemId"]: row["store"] for row in rows("ResourceLedgerData.csv")
                  if row["enabled"] == "true"}
        limits = {row["policyKey"]: int(row["numberValue"])
                  for row in rows("PersistenceRuntimePolicyData.csv")
                  if row["enabled"] == "true" and row["valueType"] == "INTEGER"}
        acceleration = next(row for row in rows("LifecycleJobData.csv")
                            if row["ruleId"] == "PROMOTION_ACCELERATOR")
        self.assertEqual(acceleration["cost1Id"], "promotion_speed_ticket")
        self.assertEqual(int(acceleration["cost1Amount"]), 1)
        self.lua.globals().fixtureStores = self.lua.table_from(stores)
        self.lua.globals().fixtureLimits = self.lua.table_from(limits)
        self.lua.globals().fixtureAcceleration = self.lua.table_from({
            "itemId": acceleration["cost1Id"],
            "itemAmount": int(acceleration["cost1Amount"]),
            "reductionMs": int(acceleration["durationMs"]),
        })
        self.lua.execute(r'''
            _ResourceLedgerCatalogLogic={AcceptsIntoStore=function(_,store,id)
                return fixtureStores[id]==store
            end}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function(_,key)
                return assert(fixtureLimits[key],key)
            end
            _FacilityLogic={GetPromotionAccelerationRule=function() return copy(fixtureAcceleration) end}
            resources.CreateWorkingCopy=_PlayerResourceComponent.CreateWorkingCopy
            resources.RestorePayload=_PlayerResourceComponent.RestorePayload
            setmetatable(resources,{__index=_PlayerResourceComponent})
            resources.Entity=target
            resources:Hydrate(_HttpService:JSONEncode({schemaVersion=4,dataVersion=1,gold=10,
                wallet={schemaVersion=1,token=2,dimension_crystal=0,
                    promotion_speed_ticket=2,promotion_speed_ticket_free=0,
                    scout_instant_ticket=0,scout_instant_ticket_free=0},
                appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'}}))
            effectCore={restore=ops.Restore,apply=ops.ApplyRestore,
                receipt=ops.ReadRestoreReceipt,commit=_PersistenceUnitOfWorkLogic.Commit,
                consume=_PendingJobSupportLogic.SupportAcceleratePromotionJob,
                spend=_PlayerResourceComponent.SpendWalletOnce,
                select=_PaidRandomConsumablePolicyLogic.SelectCost}
            function seedLegacy()
                -- Rebuild the authored committed-change shape from pre-migration stock.
                local evaluated=_OperatorAssetMutationLogic:Evaluate({wallet={
                    scout_instant_ticket=3,scout_instant_ticket_free=2}}, {}, nil, nil, {
                    {kind='WALLET',id='scout_instant_ticket',quantity='3'},
                    {kind='WALLET',id='scout_instant_ticket_free',quantity='2'}
                },true)
                assert(evaluated.ok,evaluated.code)
                assert(evaluated.changes[1].before=='3' and evaluated.changes[1].after=='0')
                seedReclaim(evaluated.changes)
                sourceReceiptKey=receipt:Key('reclaim-source-1','RECLAIM')
                sourceReceiptRaw=stores['target-profile'][sourceReceiptKey]
                sourceIntentKey=audit:EventKey('reclaim-source-1','INTENT','')
                sourceIntentRaw=stores['actor-profile'][sourceIntentKey]
            end
            function assertOriginalEvidence(operationId)
                assert(stores['target-profile'][sourceReceiptKey]==sourceReceiptRaw)
                assert(stores['actor-profile'][sourceIntentKey]==sourceIntentRaw)
                assert(restoreBinding()==operationId)
                local bound=_HttpService:JSONDecode(stores['actor-profile'][
                    audit:EventKey('','BIND','restore-reclaim-source-1')])
                assert(bound.correctionOf=='reclaim-source-1' and bound.operationId==operationId)
                local applied=ops:ReadEffectReceipt('target-profile',operationId,'RESTORE','actor-profile')
                assert(applied.ok and not applied.missing)
                assert(applied.data.changes[1].id=='scout_instant_ticket'
                    and applied.data.changes[1].quantity==3)
                assert(applied.data.changes[2].id=='scout_instant_ticket_free'
                    and applied.data.changes[2].quantity==2)
            end
            function assertCounts(paid,free)
                local wallet=resources:GetData().wallet
                assert(wallet.promotion_speed_ticket==paid and wallet.promotion_speed_ticket_free==free)
                assert(wallet.scout_instant_ticket==0 and wallet.scout_instant_ticket_free==0)
            end
            promotionData={schemaVersion=1,dataVersion=1,lifecycle={schemaVersion=1,
                jobs={},appliedOps={schemaVersion=1}}}
            pending={EnsureLifecycle=function() return promotionData.lifecycle end}
            function accelerate(id,action)
                if promotionData.lifecycle.jobs[id]==nil then
                    promotionData.lifecycle.jobs[id]={jobId=id,kind='PROMOTE',state='RUNNING',
                        completeAtUtcMs=DateTime.UtcNow.Elapsed+86400000}
                end
                local result=_PendingJobSupportLogic:SupportAcceleratePromotionJob(
                    promotionData,target,pending,id,action,resources)
                if result.ok then assert(result.job.state=='READY') end
                return result
            end
            assert(ops.Restore==effectCore.restore and ops.ApplyRestore==effectCore.apply)
            assert(ops.ReadRestoreReceipt==effectCore.receipt)
            assert(_PersistenceUnitOfWorkLogic.Commit==effectCore.commit)
            assert(_PendingJobSupportLogic.SupportAcceleratePromotionJob==effectCore.consume)
            assert(resources.SpendWalletOnce==effectCore.spend)
            assert(_PaidRandomConsumablePolicyLogic.SelectCost==effectCore.select)
        ''')

    def test_mixed_sources_restore_current_stock_and_consume_free_first_immediately(self):
        self.lua.execute(r'''
            -- Legacy-only stock is not read by today's cost selector before load migration.
            local old={scout_instant_ticket=3,scout_instant_ticket_free=2}
            assert(_PaidRandomConsumablePolicyLogic:Counts(old,'promotion_speed_ticket').total==0)
            seedLegacy()
            local result=restore()
            assert(result.ok and result.code=='COMPLETED',result.code)
            assertCounts(5,2)
            assertOriginalEvidence(result.operationId)
            local preview=ops:PreviewRestore('actor-user',{
                sourceOperationId='reclaim-source-1',reason='controlled restoration'})
            assert(preview.ok and preview.changes[1].id=='scout_instant_ticket')
            assert(accelerate('P1','speed-1').ok)
            assertCounts(5,1)
            assert(promotionData.lifecycle.jobs.P1.promotionAcceleratorCostSnapshot.promotion_speed_ticket_free==1)
            local afterFirst=resources.PayloadJson
            local replay=accelerate('P1','speed-1')
            assert(replay.ok and replay.duplicate and resources.PayloadJson==afterFirst)
            assert(accelerate('P2','speed-2').ok)
            assert(accelerate('P3','speed-3').ok)
            assertCounts(4,0)
            assert(promotionData.lifecycle.jobs.P3.promotionAcceleratorCostSnapshot.promotion_speed_ticket==1)
            assert(resources:GetData().appliedOps['promotion-speed-cost:speed-3']==true)
            local consumed=resources.PayloadJson
            local duplicate=restore()
            assert(duplicate.ok and duplicate.idempotent and saveCalls==1)
            assert(resources.PayloadJson==consumed)
            assertOriginalEvidence(result.operationId)
            local merged=_PlayerResourceMigrationSupportLogic:SupportMergeTimeAcceleratorWallet(
                resources:CreateWorkingCopy().wallet)
            assert(merged.ok and not merged.changed and merged.moved==0)
        ''')

    def test_failed_restore_save_rolls_back_and_exact_binding_retry_restores_once(self):
        self.lua.execute(r'''
            seedLegacy()
            local beforeResources,beforeInventory=resources.PayloadJson,inventory.PayloadJson
            failSave=true
            local first=restore()
            assert(not first.ok and first.code=='SAVE_FAILED',first.code)
            local operationId=restoreBinding()
            assert(resources.PayloadJson==beforeResources and inventory.PayloadJson==beforeInventory)
            assert(stores['target-profile'][receipt:Key(operationId,'RESTORE')]==nil)
            assert(stores['target-profile'][sourceReceiptKey]==sourceReceiptRaw)
            failSave=false
            local retried=restore()
            assert(retried.ok and retried.operationId==operationId and saveCalls==2)
            assertCounts(5,2)
            assertOriginalEvidence(operationId)
            assert(accelerate('P1','speed-retry').ok)
            local consumed=resources.PayloadJson
            assert(restore().idempotent and resources.PayloadJson==consumed and saveCalls==2)
        ''')

    def test_source_currency_authorization_still_blocks_before_binding_or_mutation(self):
        self.lua.execute(r'''
            seedLegacy()
            _OperatorAuthorizationLogic.HasCapability=function(_,userId,capability)
                return capability=='ASSET_RECLAIM_ITEM'
            end
            _OperatorAuthorizationLogic.ResolveCapability=function()
                return {ok=true,entry={capabilities={ASSET_RECLAIM_ITEM=true}}}
            end
            local original=resources.PayloadJson
            local blocked=restore()
            assert(not blocked.ok and blocked.code=='OPERATOR_FORBIDDEN',blocked.code)
            assert(resources.PayloadJson==original and saveCalls==0)
            assert(stores['actor-profile'][audit:EventKey('','BIND','restore-reclaim-source-1')]==nil)
            assert(stores['target-profile'][sourceReceiptKey]==sourceReceiptRaw)
        ''')

    def test_current_wallet_ids_and_graded_crystal_origin_are_preserved(self):
        self.lua.execute(r'''
            seedReclaim({
                {kind='WALLET',id='scout_instant_ticket',quantity=3},
                {kind='WALLET',id='scout_instant_ticket_free',quantity=2},
                {kind='WALLET',id='token',quantity=4},
                {kind='WALLET',id='dimension_crystal',quantity=5},
                {kind='WALLET',id='paid_dimension_crystal',quantity=2},
                {kind='GOLD',id='gold',quantity=7}
            })
            local result=restore()
            assert(result.ok,result.code)
            assertCounts(5,2)
            local data=resources:GetData()
            assert(data.wallet.token==6 and data.gold==17)
            assert(data.wallet.dimension_crystal==7 and data.paidDimensionCrystal==2)
            local receiptResult=ops:ReadEffectReceipt('target-profile',result.operationId,'RESTORE','actor-profile')
            assert(receiptResult.ok and receiptResult.data.changes[3].id=='token')
            local original=resources.PayloadJson
            assert(restore().idempotent and resources.PayloadJson==original and saveCalls==1)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
