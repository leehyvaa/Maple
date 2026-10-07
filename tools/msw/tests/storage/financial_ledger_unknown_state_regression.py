"""Unknown financial states are evidence, not terminal receipts eligible for eviction."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class FinancialLedgerUnknownStateRegression(unittest.TestCase):
    def test_mutation_index_cannot_evict_receipts_before_owner_pins_are_available(self):
        h = create_harness()
        h.load_class('PlayerResourceComponent', only={'CollectLedgerPinSet'})
        h.lua.execute('''
            local limit=_PersistenceRuntimePolicyCatalogLogic:GetInteger('RESOURCE_OPERATION_HISTORY_MAX')
            assert(limit>2)
            local data={appliedOps={schemaVersion=1,active=true,pending=true},
                appliedOpOrder={'__ORDER_SENTINEL__','active','pending'},
                energySpendAmounts={schemaVersion=1,active=10,pending=17},energyRefunds={schemaVersion=1}}
            for index=1,limit-2 do
                local id='ordinary:'..index
                data.appliedOps[id]=true;table.insert(data.appliedOpOrder,id)
            end
            -- Ordinary mutation writers have no run/job context. The owner collects it at save preparation.
            _PlayerResourceSupportLogic:SupportIndexAppliedOperation(data,'new',true,nil)
            local ownerPins=_PlayerResourceComponent:CollectLedgerPinSet(data,
                {run={entryChargeOperationId='active'}},
                {jobs={schemaVersion=1,old={entryEnergyOperationId='pending'}}})
            local prepared=_PlayerResourceSupportLogic:SupportNormalizeAppliedLedger(data,ownerPins)
            assert(prepared.ok and data.appliedOps.active and data.appliedOps.pending,
                'save-time pin collection cannot recover evidence already removed by an ordinary writer')
            assert(data.energySpendAmounts.active==10 and data.energySpendAmounts.pending==17)
            _PlayerResourceSupportLogic:SupportIndexAppliedOperation(data,'newer',true,nil)
            _PlayerResourceSupportLogic:SupportIndexAppliedOperation(data,'newest',true,nil)
            prepared=_PlayerResourceSupportLogic:SupportNormalizeAppliedLedger(data,ownerPins)
            assert(prepared.ok and prepared.removed==1)
            local ordinary=0
            for id in pairs(data.appliedOps) do
                if id~='schemaVersion' and not ownerPins[id] then ordinary=ordinary+1 end
            end
            assert(ordinary==limit and data.appliedOps.active and data.appliedOps.pending)
            local cold=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
            assert(not _PlayerResourceSupportLogic:SupportNormalizeAppliedLedger(cold,ownerPins).changed)
            assert(cold.energySpendAmounts.active==10 and cold.energySpendAmounts.pending==17)
            -- The actual aggregate save preparation applies the same count and byte policy before publication.
            cold.wallet={schemaVersion=1};cold.gold=100;cold.dataVersion=7
            _PlayerResourceSupportLogic:SupportIndexAppliedOperation(cold,'save-boundary',true,nil)
            local aggregate=_PlayerResourceComponent
            aggregate.PayloadJson=_HttpService:JSONEncode(cold)
            local result=aggregate:PrepareForPersistence({run={entryChargeOperationId='active'}},
                {jobs={schemaVersion=1,old={entryEnergyOperationId='pending'}}})
            assert(result.ok and result.changed)
            local stored=_HttpService:JSONDecode(aggregate.PayloadJson)
            ordinary=0
            for id in pairs(stored.appliedOps) do
                if id~='schemaVersion' and not ownerPins[id] then ordinary=ordinary+1 end
            end
            assert(ordinary==limit and stored.appliedOps.active and stored.appliedOps.pending)
            assert(stored.energySpendAmounts.active==10 and stored.energySpendAmounts.pending==17)
            local before=aggregate.PayloadJson
            result=aggregate:PrepareForPersistence({run={entryChargeOperationId='active'}},
                {jobs={schemaVersion=1,old={entryEnergyOperationId='pending'}}})
            assert(result.ok and not result.changed and aggregate.PayloadJson==before)
        ''')

    def test_compensation_rejection_preserves_all_balances_and_debited_receipt(self):
        h = create_harness()
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function(_,key)return key=='gold' and 'GOLD' or 'WALLET'end,
                AcceptsIntoStore=function(_,store,key)return store=='WALLET' and key=='ore'end}
            for _,failure in ipairs({'amount','range'}) do
                local amounts={gold=10,ore=10}
                local last=nil
                for key in pairs(amounts) do last=key end
                local data={schemaVersion=4,dataVersion=7,gold=100,wallet={schemaVersion=1,ore=100},
                    financialOps={schemaVersion=1,op={fingerprint='same',status='DEBITED',unknown='keep'}},
                    unknown={keep=true}}
                -- Put failure after a valid destination using the same table's iteration order.
                if failure=='amount' then amounts[last]=-1
                elseif last=='gold' then data.gold=9007199254740991
                else data.wallet.ore=9007199254740991 end
                local before=_HttpService:JSONEncode(data)
                local result=_PlayerResourceSupportLogic:SupportCompensateWalletDebit(data,'op','same',amounts)
                assert(not result.ok and not result.mutated)
                assert(result.code==(failure=='amount' and 'AMOUNT_INVALID' or 'RESOURCE_RANGE_INVALID'))
                assert(_HttpService:JSONEncode(data)==before,'rejected compensation must not leave any unreceipted credit')
            end
        ''')

    def test_multi_balance_compensation_roundtrip_keeps_one_terminal_transition(self):
        h = create_harness()
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function(_,key)return key=='gold' and 'GOLD' or 'WALLET'end,
                AcceptsIntoStore=function(_,store,key)return store=='WALLET' and key=='ore'end}
            local data={schemaVersion=4,dataVersion=7,gold=90,wallet={schemaVersion=1,ore=83},
                financialOps={schemaVersion=1,op={fingerprint='same',status='DEBITED',unknown='keep'}},
                unknown={keep=true}}
            local result=_PlayerResourceSupportLogic:SupportCompensateWalletDebit(data,'op','same',{gold=10,ore=17})
            assert(result.ok and result.mutated and data.gold==100 and data.wallet.ore==100)
            assert(data.dataVersion==8 and data.financialOps.op.status=='COMPENSATED')
            local cold=_HttpService:JSONDecode(result.payloadJson)
            local before=_HttpService:JSONEncode(cold)
            local duplicate=_PlayerResourceSupportLogic:SupportCompensateWalletDebit(cold,'op','same',{gold=10,ore=17})
            assert(duplicate.ok and duplicate.duplicate and not duplicate.mutated)
            assert(_HttpService:JSONEncode(cold)==before and cold.financialOps.op.unknown=='keep' and cold.unknown.keep)
        ''')

    def test_debit_replay_accepts_only_known_debit_lifecycle_states(self):
        h = create_harness()
        h.lua.execute('''
            local logic=_PlayerResourceSupportLogic
            for _,entry in ipairs({{fingerprint='same'},
                {fingerprint='same',status='FUTURE_PENDING'},
                {fingerprint='same',status='GRANTED'},
                {fingerprint='same',status=false}}) do
                local data={schemaVersion=4,dataVersion=7,gold=100,wallet={schemaVersion=1},
                    financialOps={schemaVersion=1,op=entry},unknown={keep=true}}
                local before=_HttpService:JSONEncode(data)
                local result=logic:SupportBeginWalletDebit(data,'op','same',{gold=10})
                assert(not result.ok and result.code=='OPERATION_STATE_INVALID' and not result.mutated,
                    'a matching fingerprint is not proof that an unsupported receipt contains a debit')
                assert(_HttpService:JSONEncode(data)==before)
            end
            for _,status in ipairs({'DEBITED','COMMITTED','COMPENSATED'}) do
                local data={dataVersion=7,gold=90,wallet={schemaVersion=1},
                    financialOps={schemaVersion=1,op={fingerprint='same',status=status}}}
                local before=_HttpService:JSONEncode(data)
                local duplicate=logic:SupportBeginWalletDebit(data,'op','same',{gold=10})
                assert(duplicate.ok and duplicate.duplicate and not duplicate.mutated and duplicate.status==status)
                assert(_HttpService:JSONEncode(data)==before)
            end
        ''')

    def test_receipt_order_tracks_present_operations_once_without_counting_metadata_or_missing_ids(self):
        h = create_harness()
        h.lua.execute('''
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function()return 2 end
            local logic=_PlayerResourceSupportLogic
            local applied={appliedOps={schemaVersion=1,alpha=true,beta=true,gamma=true,
                    ['trusted-entitlement:ticket']=true},
                appliedOpOrder={'__ORDER_SENTINEL__','schemaVersion','missing-id','beta','beta','alpha'},
                energySpendAmounts={schemaVersion=1,beta=10},energyRefunds={schemaVersion=1,beta='refund'}}
            local result=logic:SupportNormalizeAppliedLedger(applied,{})
            assert(result.removed==1 and applied.appliedOps.schemaVersion==1)
            assert(applied.appliedOps.alpha and applied.appliedOps.gamma and applied.appliedOps['trusted-entitlement:ticket'])
            assert(applied.appliedOps.beta==nil and applied.energySpendAmounts.beta==nil and applied.energyRefunds.beta==nil)
            assert(table.concat(applied.appliedOpOrder,',')=='__ORDER_SENTINEL__,alpha,gamma,trusted-entitlement:ticket')
            local cold=_HttpService:JSONDecode(_HttpService:JSONEncode(applied))
            assert(not logic:SupportNormalizeAppliedLedger(cold,{}).changed)

            local financial={financialOps={schemaVersion=1,
                    beta={status='COMPENSATED'},alpha={status='COMMITTED'},
                    future={status='FUTURE_PENDING'},newest={status='GRANTED'}},
                financialOpOrder={'__ORDER_SENTINEL__','schemaVersion','missing-id','beta','beta','alpha'}}
            assert(logic:SupportNormalizeFinancialLedger(financial)==2)
            assert(financial.financialOps.schemaVersion==1 and financial.financialOps.newest~=nil)
            assert(financial.financialOps.future.status=='FUTURE_PENDING')
            assert(financial.financialOps.alpha==nil and financial.financialOps.beta==nil)
            assert(table.concat(financial.financialOpOrder,',')=='__ORDER_SENTINEL__,future,newest')
            assert(logic:SupportNormalizeFinancialLedger(financial)==0)
        ''')

    def test_trim_only_known_terminal_unpinned_receipts_and_preserve_retry_evidence(self):
        h = create_harness()
        h.lua.execute('''
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function(_,key)
                assert(key=='RESOURCE_OPERATION_HISTORY_MAX');return 2
            end
            local logic=_PlayerResourceSupportLogic
            data={schemaVersion=4,dataVersion=9,gold=77,wallet={schemaVersion=1,ore=123},
                financialOps={schemaVersion=1,
                    unknown={fingerprint='future-operation',status='FUTURE_PENDING',future={keep=true}},
                    missing={fingerprint='missing-state'},malformed=true,
                    debit={fingerprint='debit',status='DEBITED'},
                    ack={fingerprint='ack',status='COMMITTED',marketAckPending=true},
                    committed={fingerprint='terminal',status='COMMITTED'},
                    compensated={fingerprint='terminal2',status='COMPENSATED'},
                    granted={fingerprint='terminal3',status='GRANTED'}},
                financialOpOrder={'__ORDER_SENTINEL__','unknown','missing','malformed','debit',
                    'ack','committed','compensated','granted'}}
            local removed=logic:SupportNormalizeFinancialLedger(data)
            assert(removed==3,'only known terminal unpinned receipts can be removed')
            for _,key in ipairs({'unknown','missing','malformed','debit','ack'}) do
                assert(data.financialOps[key]~=nil,key..' receipt evidence must survive')
            end
            local raw=_HttpService:JSONEncode(data)
            local cold=_HttpService:JSONDecode(raw)
            assert(logic:SupportNormalizeFinancialLedger(cold)==0)
            local duplicate=logic:SupportBeginWalletDebit(cold,'unknown','future-operation',{ore=10})
            assert(not duplicate.ok and duplicate.code=='OPERATION_STATE_INVALID' and not duplicate.mutated)
            assert(cold.wallet.ore==123 and cold.gold==77 and cold.dataVersion==9)
            retained=_HttpService:JSONEncode(cold)
        ''')
        stored = json.loads(h.lua.globals().retained)
        self.assertEqual(stored['financialOps']['unknown']['future'], {'keep': True})
        self.assertEqual(stored['financialOps']['unknown']['status'], 'FUTURE_PENDING')
        self.assertTrue(stored['financialOps']['ack']['marketAckPending'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
