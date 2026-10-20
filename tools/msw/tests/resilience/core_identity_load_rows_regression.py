"""Rows 28-32: actual paid-ledger/core validation and authored load isolation.

All mutations are synthetic in-memory copies of the already-local released fixture.
Native IO, unrelated domain migration and login business hooks remain explicit ports.
No receipt amount, missing owner or public identity is guessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import core_domain_load_isolation_regression as core


class CoreIdentityLoadRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.CoreDomainLoadIsolation.setUpClass()

    @classmethod
    def tearDownClass(cls):
        core.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.fixture = core.CoreDomainLoadIsolation()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class('PlayerCoreDataComponent', {'ValidatePayload'})
        self.h.load_class('PaidCrystalLedgerLogic')
        self.lua.execute('''
            identity_base=_PersistencePayloadCodecLogic:DecodePayload(core_original.PlayerCore,
                _PersistenceDomainRegistryLogic:GetDescriptor('PlayerCore')).logicalJson
            identity_resource=_PersistencePayloadCodecLogic:DecodePayload(core_original.Resources,
                _PersistenceDomainRegistryLogic:GetDescriptor('Resources')).logicalJson
            local originalSession=rewrite_new_session
            rewrite_new_session=function()
                originalSession()
                local target=rewrite_components['script.PlayerCoreDataComponent']
                target.ValidatePayload=_PlayerCoreDataComponent.ValidatePayload
                local ensure=rewrite_manager.EnsurePublicOwnerIdPayload
                rewrite_manager.EnsurePublicOwnerIdPayload=function(self,...)
                    identity_allocations=identity_allocations+1
                    return ensure(self,...)
                end
            end
            function identity_reset()
                core_reset();identity_allocations=0
                local target=rewrite_components['script.PlayerCoreDataComponent']
                target:Hydrate(identity_base)
                assert(target:ValidatePayload(),'released core baseline invalid before injection')
            end
            identity_reset()
        ''')

    def reject_core(self, mutation):
        for enabled in (False, True):
            with self.subTest(flags_enabled=enabled, mutation=mutation):
                self.lua.globals().identity_flags = enabled
                self.lua.execute('''
                    identity_reset()
                    _ResiliencePolicyLogic.IsEnabled=function()return identity_flags end
                    data=_HttpService:JSONDecode(identity_base)
                ''')
                self.lua.execute(mutation)
                self.lua.execute('''
                    local raw=_HttpService:JSONEncode(data)
                    rewrite_durable.PlayerCore=raw
                    rewrite_manager:LoadAndBootstrap()
                    core_assert_preserved('PlayerCore',raw)
                    assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')
                    assert(identity_allocations==0,'rejected identity must not allocate a replacement')
                    assert(not rewrite_coordinator:CanWriteDomains({'Resources'}))
                    assert(rewrite_coordinator:CanWriteDomains({'Inventory'}))
                ''')

    def test_row_28_unknown_or_contradictory_core_version_does_not_recreate_ledger(self):
        for mutation in (
            'data.schemaVersion=999',
            'data.schemaVersion=1',  # A v1 root with an existing v2-era ledger is contradictory.
            'data.paidCrystalLedger.schemaVersion=999',
        ):
            self.reject_core(mutation)
        self.lua.execute('''
            for _,version in ipairs({0,3,999})do
                local root={schemaVersion=version,owned='preserve'}
                local before=_HttpService:JSONEncode(root)
                local result=_PaidCrystalLedgerLogic:MigrateCore(root,{},1234)
                assert(not result.ok and result.code=='PLAYER_CORE_SCHEMA_UNSUPPORTED')
                assert(_HttpService:JSONEncode(root)==before)
            end
        ''')

    def test_row_29_migration_input_failure_does_not_guess_which_economic_root_is_bad(self):
        self.lua.execute('''
            for _,bad in ipairs({false,123,'damaged'})do
                local root=_HttpService:JSONDecode(identity_base)
                local resource=_HttpService:JSONDecode(identity_resource)
                local rootBefore=_HttpService:JSONEncode(root)
                local resourceBefore=_HttpService:JSONEncode(resource)
                local a=_PaidCrystalLedgerLogic:MigrateCore(bad,resource,1234)
                local b=_PaidCrystalLedgerLogic:MigrateCore(root,bad,1234)
                assert(not a.ok and not b.ok and a.code=='PAID_LEDGER_MIGRATION_INPUT'
                    and b.code=='PAID_LEDGER_MIGRATION_INPUT')
                assert(_HttpService:JSONEncode(root)==rootBefore and _HttpService:JSONEncode(resource)==resourceBefore)
            end
            assert(not _PaidCrystalLedgerLogic:MigrateCore(nil,{},1234).ok)
            assert(not _PaidCrystalLedgerLogic:MigrateCore({},nil,1234).ok)
        ''')

    def test_row_30_invalid_lifetime_totals_claims_and_receipts_preserve_paid_rights(self):
        for mutation in (
            'data.paidCrystalLedger=false',
            "data.paidCrystalLedger.coverage='UNKNOWN'",
            'data.paidCrystalLedger.receiptCount=-1',
            'data.paidCrystalLedger.totalBaseQuantity=0.5',
            'data.paidCrystalLedger.totalGrantedQuantity=9007199254740992',
            'data.paidCrystalLedger.totalGrantedQuantity=data.paidCrystalLedger.totalBaseQuantity+data.paidCrystalLedger.totalBonusQuantity+1',
            'data.paidCrystalLedger.benefitEpoch=-1',
            'data.paidCrystalLedger.firstPurchaseClaims.schemaVersion=999',
            "data.paidCrystalLedger.firstPurchaseClaims['product:synthetic']=data.paidCrystalLedger.benefitEpoch+1",
            "data.paidCrystalLedger.legacyReceipts['receipt:synthetic']={schemaVersion=999,keep='raw'}",
        ):
            self.reject_core(mutation)

    def test_row_31_missing_legacy_owner_and_conflicting_receipts_are_not_inferred(self):
        self.lua.execute('''
            for _,owner in ipairs({'',false,123})do
                local root={schemaVersion=1,dataVersion=7,ownerProfileCode=owner}
                local resources={appliedOps={['worldshop-crystal:synthetic']={productId='old-product',
                    baseQuantity=10,grantedQuantity=10,firstPurchaseBonus=false,purchasedAtUtcMs=1}}}
                local before=_HttpService:JSONEncode(root)
                local original=_HttpService:JSONEncode(resources)
                local result=_PaidCrystalLedgerLogic:MigrateCore(root,resources,1234)
                assert(not result.ok and result.code=='LEGACY_PAID_RECEIPT_INVALID')
                assert(_HttpService:JSONEncode(root)==before and _HttpService:JSONEncode(resources)==original)
            end
            local receipt={schemaVersion=1,purchaseId='synthetic',productId='old-product',
                ownerProfileCode='stored-owner',baseQuantity=10,bonusQuantity=0,grantedQuantity=10,
                firstPurchaseBonus=false,purchasedAtUtcMs=1,benefitEpoch=0}
            assert(_PaidCrystalLedgerLogic:ValidateReceipt(receipt))
            local raw=_HttpService:JSONEncode(receipt)
            assert(not _PaidCrystalLedgerLogic:CheckReceipt(receipt,'current-session','synthetic','old-product').ok)
            assert(not _PaidCrystalLedgerLogic:CheckReceipt(receipt,'stored-owner','different','old-product').ok)
            assert(not _PaidCrystalLedgerLogic:CheckReceipt(receipt,'stored-owner','synthetic','new-product').ok)
            assert(_HttpService:JSONEncode(receipt)==raw)
        ''')
        self.reject_core('data.ownerProfileCode=nil')

    def test_row_32_lost_identity_and_initialization_never_generate_a_new_identity(self):
        for mutation in (
            'data.initialized=nil',
            'data.initialized=false',
            'data.publicOwnerId=nil',
            "data.publicOwnerId=''",
            "data.ownerProfileCode=''",
            'data.resetEpoch=nil',
            'data.dataVersion=0',
        ):
            self.reject_core(mutation)

    def test_row_31_existing_legacy_receipt_identity_is_never_overwritten_to_make_it_valid(self):
        self.lua.execute('''
            for _,conflict in ipairs({'owner','purchase'})do
                local root={schemaVersion=1,dataVersion=7,ownerProfileCode='stored-owner'}
                local prior={productId='old-product',baseQuantity=10,grantedQuantity=10,
                    firstPurchaseBonus=false,purchasedAtUtcMs=1}
                if conflict=='owner' then prior.ownerProfileCode='different-owner'
                else prior.purchaseId='different-purchase' end
                local resources={appliedOps={['worldshop-crystal:synthetic']=prior}}
                local rootBefore=_HttpService:JSONEncode(root)
                local resourceBefore=_HttpService:JSONEncode(resources)
                local result=_PaidCrystalLedgerLogic:MigrateCore(root,resources,1234)
                assert(not result.ok and result.code=='LEGACY_PAID_RECEIPT_INVALID',conflict)
                assert(_HttpService:JSONEncode(root)==rootBefore and _HttpService:JSONEncode(resources)==resourceBefore)
            end
            -- Released receipts without these optional identity fields still use the
            -- original persisted core/purchase-key migration and remain repeat safe.
            local root={schemaVersion=1,dataVersion=7,ownerProfileCode='stored-owner'}
            local resources={appliedOps={['worldshop-crystal:synthetic']={productId='old-product',
                baseQuantity=10,grantedQuantity=10,firstPurchaseBonus=false,purchasedAtUtcMs=1}}}
            local before=_HttpService:JSONEncode(resources)
            local result=_PaidCrystalLedgerLogic:MigrateCore(root,resources,1234)
            assert(result.ok and result.changed and root.paidCrystalLedger.coverage=='LEGACY_PARTIAL')
            local receipt=root.paidCrystalLedger.legacyReceipts['receipt:synthetic']
            assert(receipt.ownerProfileCode=='stored-owner' and receipt.purchaseId=='synthetic')
            assert(root.paidCrystalLedger.receiptCount==1 and root.paidCrystalLedger.totalGrantedQuantity==10)
            assert(_HttpService:JSONEncode(resources)==before)
            local saved=_HttpService:JSONEncode(root)
            result=_PaidCrystalLedgerLogic:MigrateCore(root,resources,5678)
            assert(result.ok and not result.changed and _HttpService:JSONEncode(root)==saved)
        ''')

    def test_normal_released_core_keeps_identity_ledger_and_zero_additional_writes(self):
        self.lua.execute('''
            identity_reset();rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)
            assert(rewrite_reads==1 and rewrite_writes==0 and rewrite_kicks==0)
            assert(rewrite_durable.PlayerCore==core_original.PlayerCore)
            local target=rewrite_components['script.PlayerCoreDataComponent']
            assert(target:ValidatePayload())
            local before=_HttpService:JSONDecode(identity_base)
            local loaded=target:GetData()
            assert(loaded.publicOwnerId==before.publicOwnerId and loaded.ownerProfileCode==before.ownerProfileCode)
            assert(_HttpService:JSONEncode(loaded.paidCrystalLedger)==_HttpService:JSONEncode(before.paidCrystalLedger))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
