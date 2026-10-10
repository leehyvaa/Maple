"""Current shop application/Resources/UoW/CAS with explicit host storage ports.

Pending paid delivery receipts survive trim and reload; only shared DELIVERED
releases them. The captured old normalizer is a compatibility input, not a
replacement for current application behavior. No native DB or Maker claims.
"""
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
import alliance_shop_commit_outcome_regression as SHOP
from mlua_test_harness import lower_compound_assignments


# Captured pre-integration normalizer; SHA256=3a97c26afb0347e6f7b95a72951014148215eb6851f63f3f3e324772f5e37282
OLD_NORMALIZER = '\t\t-- Trims only terminal financial receipts (COMMITTED/COMPENSATED/GRANTED) past the count\n\t\t-- budget. DEBITED entries are left untouched so two-phase refund/retry safety survives.\n\t\tif data == nil or type(data.financialOps) ~= "table" then return 0 end\n\t\tlocal order = self:SupportBuildReceiptOrder(data.financialOps, data.financialOpOrder)\n\t\tlocal limit = self:SupportGetResourceOperationLimit()\n\t\tlocal excess = limit > 0 and math.max(0, #order - 1 - limit) or 0\n\t\tlocal rebuilt, removed = { "__ORDER_SENTINEL__" }, 0\n\t\tfor index = 2, #order do\n\t\t\tlocal candidate = order[index]\n\t\t\tlocal entry = data.financialOps[candidate]\n\t\t\tlocal status = type(entry) == "table" and entry.status or ""\n\t\t\tlocal terminal = status == "COMMITTED" or status == "COMPENSATED" or status == "GRANTED"\n\t\t\tif excess > 0 and terminal and entry.marketAckPending ~= true then\n\t\t\t\tdata.financialOps[candidate] = nil\n\t\t\t\tremoved += 1\n\t\t\t\texcess -= 1\n\t\t\telse\n\t\t\t\ttable.insert(rebuilt, candidate)\n\t\t\tend\n\t\tend\n\t\tdata.financialOpOrder = rebuilt\n\t\treturn removed\n\t'

class PendingShopAckRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        SHOP.AllianceShopCommitOutcome.setUpClass()
        cls.h,cls.lua=SHOP.AllianceShopCommitOutcome.h,SHOP.AllianceShopCommitOutcome.lua
        cls.h.load_class('EndgameApplicationSupportLogic', {'SupportAcknowledgeAllianceShopGrant'})
        cls.h.load_class('PlayerResourceComponent', {'AcknowledgeWalletGrantOperation'})

    def setUp(self):
        SHOP.AllianceShopCommitOutcome().setUp()
        self.lua.execute('''
            originalShopExecute=_EndgameAllianceCommandLogic.ExecuteAllianceCommand
            assert(#'alliance-shop:'==14)
            function failOnlySharedAck()
                _EndgameAllianceCommandLogic.ExecuteAllianceCommand=function(self,alliance,member,action,...)
                    if action=='SHOP_ACK' then shared_mode='ERROR' end
                    return originalShopExecute(self,alliance,member,action,...)
                end
            end
            function restoreSharedAck()
                _EndgameAllianceCommandLogic.ExecuteAllianceCommand=originalShopExecute
                shared_mode='OK'
            end
            function laterGrants(prefix)
                prefix=prefix or 'later-grant:'
                local uow=_PersistenceUnitOfWorkLogic:Begin(owner,{
                    {target=resources,domainKey=_PersistenceDomainRegistryLogic.ResourcesKey}})
                assert(uow.ok)
                for n=1,probe_limit do
                    assert(resources:GrantWalletOperation(prefix..n,prefix..n,{expedition_token=1}).ok)
                end
                assert(_PersistenceUnitOfWorkLogic:Commit(uow,{reason='PENDING_ACK_TRIM',forceSave=false}).ok)
            end
        ''')

    def test_pending_ack_survives_trim_cold_retry_and_does_not_pay_twice(self):
        self.lua.execute('''
            failOnlySharedAck()
            local failed=purchase()
            restoreSharedAck()
            assert(not failed.ok and failed.personalSaveOk)
            assertReservation('RESERVED',20)
            laterGrants()
            local pending=_HttpService:JSONDecode(durable).financialOps[financial_key]
            fresh_load()
            local before=_HttpService:JSONDecode(durable).wallet.expedition_token
            assert(purchase().ok)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==before,
                'pending paid shop granted twice after receipt eviction')
            assert(pending~=nil and pending.marketAckPending==true)
            assertReservation('DELIVERED',20)
            laterGrants('later-after-ack:')
            assert(_HttpService:JSONDecode(durable).financialOps[financial_key]==nil,
                'confirmed old receipt no longer obeys terminal trim')
            local savedWrites=writes
            assert(purchase().ok and writes==savedWrites)
        ''')

    def test_cleanup_write_failures_leave_shared_completion_and_retry_only_the_pin(self):
        for mode in ('CODEC','ERROR','ERROR_COMMITTED','ACK_COMMITTED','EXCEPTION','EXCEPTION_COMMITTED'):
            with self.subTest(mode=mode):
                self.setUp();self.lua.globals().cleanupMode=mode
                self.lua.execute('''
                    _EndgameAllianceCommandLogic.ExecuteAllianceCommand=function(self,alliance,member,action,...)
                        local result=originalShopExecute(self,alliance,member,action,...)
                        if action=='SHOP_ACK' and result.ok then stage_modes.GRANTED=cleanupMode end
                        return result
                    end
                    local failed=purchase()
                    restoreSharedAck()
                    assert(not failed.ok,'cleanup write error falsely completed')
                    assertReservation('DELIVERED',20)
                    local saved=_HttpService:JSONDecode(durable)
                    assert(saved.wallet.expedition_token==110,'cleanup changed grant funds')
                    local committed=cleanupMode:find('COMMITTED',1,true)~=nil
                    assert(saved.financialOps[financial_key].marketAckPending==(not committed))
                    fresh_load();stage_modes={}
                    assert(purchase().ok)
                    saved=_HttpService:JSONDecode(durable)
                    assert(saved.wallet.expedition_token==110)
                    assert(saved.financialOps[financial_key].marketAckPending==false)
                    local savedWrites=writes
                    assert(purchase().ok and writes==savedWrites)
                ''')

    def test_shared_ack_lost_response_reloads_delivered_without_regrant(self):
        self.lua.execute('''
            _EndgameAllianceCommandLogic.ExecuteAllianceCommand=function(self,alliance,member,action,...)
                local result=originalShopExecute(self,alliance,member,action,...)
                if action=='SHOP_ACK' and result.ok then result.ok=false;result.code='ACK_RESPONSE_LOST' end
                return result
            end
            assert(not purchase().ok)
            restoreSharedAck()
            assertReservation('DELIVERED',20)
            local saved=_HttpService:JSONDecode(durable)
            assert(saved.financialOps[financial_key].marketAckPending==true)
            fresh_load()
            assert(purchase().ok)
            saved=_HttpService:JSONDecode(durable)
            assert(saved.wallet.expedition_token==110 and saved.financialOps[financial_key].marketAckPending==false)
        ''')

    def test_available_legacy_receipt_is_pinned_and_upgraded_without_losing_extensions(self):
        self.lua.execute('''
            failOnlySharedAck();assert(not purchase().ok);restoreSharedAck()
            local legacy=_HttpService:JSONDecode(durable)
            local receipt=legacy.financialOps[financial_key]
            receipt.marketAckPending=nil
            receipt.privateExtension={schemaVersion=7,kept='opaque'}
            durable=_HttpService:JSONEncode(legacy);fresh_load()
            laterGrants();fresh_load()
            local before=_HttpService:JSONDecode(durable).wallet.expedition_token
            failOnlySharedAck();assert(not purchase().ok);restoreSharedAck()
            local upgraded=_HttpService:JSONDecode(durable)
            assert(upgraded.wallet.expedition_token==before,'legacy grant repeated')
            assert(upgraded.financialOps[financial_key].marketAckPending==true)
            assert(upgraded.financialOps[financial_key].privateExtension.kept=='opaque')
            assert(upgraded.financialOps[financial_key].privateExtension.schemaVersion==7)
            fresh_load();assert(purchase().ok)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==before)
        ''')

    def test_receipt_ack_fingerprint_state_and_unknown_fields_fail_without_mutation(self):
        self.lua.execute('''
            local data={schemaVersion=4,dataVersion=7,wallet={expedition_token=100},
                financialOps={schemaVersion=1},financialOpOrder={'__ORDER_SENTINEL__',financial_key}}
            for _,bad in ipairs({{fingerprint='other',status='GRANTED',marketAckPending=true},
                {fingerprint='same',status='FUTURE',marketAckPending=true},
                {fingerprint='same',status='GRANTED',marketAckPending='FUTURE'},
                {fingerprint='same',status='GRANTED',schemaVersion=9,marketAckPending=false}}) do
                data.financialOps[financial_key]=bad
                local before=_HttpService:JSONEncode(data)
                assert(not _PlayerResourceSupportLogic:SupportGrantWalletOperation(data,financial_key,'same',
                    {expedition_token=10}).ok)
                assert(not _PlayerResourceSupportLogic:SupportAcknowledgeWalletGrantOperation(data,financial_key,'same').ok)
                assert(_HttpService:JSONEncode(data)==before,'unknown receipt rewritten')
            end
            data.financialOps[financial_key]=nil
            local before=_HttpService:JSONEncode(data)
            assert(_PlayerResourceSupportLogic:SupportAcknowledgeWalletGrantOperation(data,financial_key,'same').ok)
            assert(_HttpService:JSONEncode(data)==before,'missing completed receipt recreated')
            data.financialOps[financial_key]={fingerprint='same',status='GRANTED',marketAckPending=false,
                extension='kept'}
            before=_HttpService:JSONEncode(data)
            local result=_PlayerResourceSupportLogic:SupportAcknowledgeWalletGrantOperation(data,financial_key,'same')
            assert(result.ok and not result.mutated and _HttpService:JSONEncode(data)==before)
        ''')

    def test_trim_keeps_unknown_shop_record_even_with_false_ack_bit(self):
        self.lua.execute('''
            local data={financialOps={schemaVersion=1},financialOpOrder={'__ORDER_SENTINEL__'}}
            data.financialOps[financial_key]={fingerprint='kept',status='GRANTED',schemaVersion=9,
                marketAckPending=false,extension={held='future'}}
            table.insert(data.financialOpOrder,financial_key)
            for n=1,probe_limit+1 do
                local id='ordinary:'..n
                data.financialOps[id]={fingerprint=id,status='GRANTED'}
                table.insert(data.financialOpOrder,id)
            end
            local raw=_HttpService:JSONEncode(data.financialOps[financial_key])
            assert(_PlayerResourceSupportLogic:SupportNormalizeFinancialLedger(data)>0)
            assert(_HttpService:JSONEncode(data.financialOps[financial_key])==raw,'future receipt trimmed')
            assert(data.financialOps['ordinary:1']==nil)
        ''')

    def test_old_normalizer_keeps_new_pending_bit_and_trims_confirmed_receipt(self):
        support = self.h.classes['PlayerResourceSupportLogic']
        current = support.SupportNormalizeFinancialLedger
        old = self.lua.eval('function(self,data)\n' + lower_compound_assignments(OLD_NORMALIZER) + '\nend')
        try:
            support.SupportNormalizeFinancialLedger = old
            self.lua.execute('''
                failOnlySharedAck();assert(not purchase().ok);restoreSharedAck()
                local saved=_HttpService:JSONDecode(durable)
                assert(saved.financialOps[financial_key].marketAckPending==true)
                laterGrants()
                saved=_HttpService:JSONDecode(durable)
                assert(saved.financialOps[financial_key].marketAckPending==true)
                fresh_load();assert(purchase().ok)
                laterGrants('after-old-ack:')
                assert(_HttpService:JSONDecode(durable).financialOps[financial_key]==nil)
            ''')
        finally:
            support.SupportNormalizeFinancialLedger = current



    def test_shared_read_failure_retains_original_error_bytes_and_pending_receipt(self):
        self.lua.execute('''
            failOnlySharedAck();assert(not purchase().ok);restoreSharedAck();fresh_load()
            local before,shared,savedWrites=durable,shared_durable,writes
            shared_read_mode='ERROR'
            local failed=purchase()
            assert(not failed.ok and failed.code=='ALLIANCE_LOAD_1000001',failed.code)
            assert(durable==before and shared_durable==shared and writes==savedWrites)
            assert(_HttpService:JSONDecode(durable).financialOps[financial_key].marketAckPending==true)
            shared_read_mode='OK';assert(purchase().ok)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==110)
        ''')

    def test_unconfirmed_ack_response_does_not_release_pin(self):
        self.lua.execute('''
            local execute=_EndgameAllianceCommandLogic.ExecuteAllianceCommand
            _EndgameAllianceCommandLogic.ExecuteAllianceCommand=function(self,alliance,member,action,...)
                if action=='SHOP_ACK' then return {ok=true,code='OK',deliveryStatus='RESERVED'} end
                return execute(self,alliance,member,action,...)
            end
            local failed=purchase()
            _EndgameAllianceCommandLogic.ExecuteAllianceCommand=execute
            assert(not failed.ok and failed.code=='ALLIANCE_SHOP_ACK_PENDING' and failed.personalSaveOk)
            assertReservation('RESERVED',20)
            assert(_HttpService:JSONDecode(durable).financialOps[financial_key].marketAckPending==true)
            fresh_load();assert(purchase().ok)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==110)
        ''')

    def test_delivered_mismatched_or_future_receipt_is_preserved_without_cleanup_save(self):
        for field, value, code in (
                ('fingerprint', 'unrelated-fingerprint', 'OPERATION_FINGERPRINT_CONFLICT'),
                ('status', 'FUTURE_STATE', 'OPERATION_STATE_INVALID'),
                ('schemaVersion', 2, 'OPERATION_STATE_INVALID'),
                ('marketAckPending', 'future-marker', 'OPERATION_STATE_INVALID')):
            with self.subTest(field=field):
                self.setUp()
                self.assertTrue(self.lua.eval('purchase().ok'))
                data = self.lua.eval('_HttpService:JSONDecode(durable)')
                data.financialOps[self.lua.globals().financial_key][field] = value
                self.lua.globals().durable = self.lua.globals()._HttpService.JSONEncode(
                    self.lua.globals()._HttpService, data)
                self.lua.execute('fresh_load()')
                before = self.lua.globals().durable
                writes = self.lua.globals().writes
                result = self.lua.eval('purchase()')
                self.assertFalse(result.ok)
                self.assertEqual(result.code, code)
                self.assertEqual(self.lua.globals().durable, before)
                self.assertEqual(self.lua.globals().writes, writes)
                self.lua.execute("assertReservation('DELIVERED',20)")

if __name__=='__main__':unittest.main(verbosity=2)
