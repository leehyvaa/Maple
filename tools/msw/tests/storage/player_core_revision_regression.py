"""Core admission/profile publication preserve receipts and exact revisions.

Authored component/cache/paid-ledger validation runs over representative JSON
copies. This uses host JSON and does not claim live DB or Maker verification.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PlayerCoreRevisionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.classes.pop('PaidCrystalLedgerLogic', None)
        for name in ('PlayerCoreDataComponent', 'PersistencePayloadCacheLogic', 'PaidCrystalLedgerLogic'):
            self.h.load_class(name)
        self.lua.execute('''
            core = setmetatable({PayloadJson='',CachedJson='',CachedData=nil}, {__index=_PlayerCoreDataComponent})
            function seedCore(version)
                local ledger = _PaidCrystalLedgerLogic:NewLedger(false, 1000)
                ledger.receiptCount,ledger.totalBaseQuantity,ledger.totalGrantedQuantity = 1,100,100
                ledger.legacyReceipts['receipt:prior'] = {schemaVersion=1,purchaseId='prior',productId='old-product',
                    ownerProfileCode='owner-profile',baseQuantity=100,bonusQuantity=0,grantedQuantity=100,
                    firstPurchaseBonus=false,purchasedAtUtcMs=1000,benefitEpoch=0}
                core:Hydrate(_HttpService:JSONEncode({schemaVersion=2,dataVersion=version,initialized=true,
                    ownerProfileCode='owner-profile',publicOwnerId='legacy-public-id',resetEpoch=0,
                    paidCrystalLedger=ledger,ownedEmblemIds={'RETIRED_MARK'}, audit={stamp='keep'}}))
            end
        ''')

    def test_unrepresentable_revision_is_rejected_without_mutating_bytes(self):
        self.lua.execute('''
            seedCore(1e308)
            local before=core.PayloadJson
            assert(1e308+1 == 1e308, 'fixture must reproduce ineffective revision increments')
            assert(not core:ValidatePayload(), 'unrepresentable revision was admitted')
            assert(core.PayloadJson==before)
        ''')

    def test_legacy_ledger_and_identity_survive_profile_save_reload(self):
        self.lua.execute('''
            seedCore(17)
            assert(core:ValidatePayload())
            assert(core:ApplyExpeditionProfile('New Name','RETIRED_MARK'))
            local saved=core.PayloadJson
            core:Hydrate(saved)
            assert(core:ValidatePayload() and core:GetData().dataVersion==18)
            local data=core:GetData()
            assert(data.publicOwnerId=='legacy-public-id' and data.ownedEmblemIds[1]=='RETIRED_MARK')
            assert(data.paidCrystalLedger.coverage=='LEGACY_PARTIAL' and data.paidCrystalLedger.totalGrantedQuantity==100)
            assert(data.paidCrystalLedger.legacyReceipts['receipt:prior'].purchaseId=='prior')
            assert(data.audit.stamp=='keep')
        ''')


if __name__ == '__main__':
    unittest.main()
