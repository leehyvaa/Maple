"""Old wallet gold moves losslessly or blocks; all records are synthetic copies."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MisfiledGoldMigrationRegression(unittest.TestCase):
    def test_invalid_misfiled_gold_never_rounds_deletes_or_partially_repairs(self):
        h = create_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function(_,key)
                return (key=='gold' or key=='legacyGold') and 'GOLD' or 'WALLET'
            end}
            local repair=_PlayerResourceMigrationSupportLogic
            for _,bad in ipairs({-1,1.5,math.huge,0/0,'1000',false}) do
                local data={gold=77,wallet={schemaVersion=1,gold=bad,legacyGold=10,ore=7}}
                local result=repair:SupportRepairMisfiledWalletKeys(data)
                assert(not result.ok and result.code=='RESOURCE_MISFILED_GOLD_INVALID')
                assert(data.gold==77 and data.wallet.legacyGold==10 and data.wallet.ore==7)
                assert(data.wallet.gold==bad or (bad~=bad and data.wallet.gold~=data.wallet.gold))
            end
            for _,data in ipairs({{gold=9007199254740991,wallet={gold=1}},
                {gold=1.5,wallet={gold=1}}, {gold=-1,wallet={gold=1}},
                {gold=9007199254740981,wallet={gold=6,legacyGold=6}}}) do
                local before=_HttpService:JSONEncode(data)
                local result=repair:SupportRepairMisfiledWalletKeys(data)
                assert(not result.ok and _HttpService:JSONEncode(data)==before)
            end
        ''')

    def test_valid_old_balance_roundtrip_preserves_receipts_and_is_repeat_safe(self):
        h = create_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function(_,key)return key=='gold' and 'GOLD' or 'WALLET'end}
            old={schemaVersion=4,dataVersion=7,gold=77,wallet={schemaVersion=1,gold=1000,ore=5},
                appliedOps={schemaVersion=1,['mail:welcome']=true},
                financialOps={schemaVersion=1,['market:pending']={status='DEBITED',fingerprint='same'}},
                future={enabled=false,amount=123}}
            local result=_PlayerResourceMigrationSupportLogic:SupportRepairMisfiledWalletKeys(old)
            assert(result.ok and result.changed and result.moved==1000 and old.gold==1077 and old.wallet.gold==nil)
            local stored=_HttpService:JSONEncode(old)
            local cold=_HttpService:JSONDecode(stored)
            local again=_PlayerResourceMigrationSupportLogic:SupportRepairMisfiledWalletKeys(cold)
            assert(again.ok and not again.changed and again.moved==0)
            roundtrip=_HttpService:JSONEncode(cold)
        ''')
        record = json.loads(h.lua.globals().roundtrip)
        self.assertEqual(record['gold'], 1077)
        self.assertEqual(record['wallet']['ore'], 5)
        self.assertTrue(record['appliedOps']['mail:welcome'])
        self.assertEqual(record['financialOps']['market:pending']['status'], 'DEBITED')
        self.assertEqual(record['future'], {'enabled': False, 'amount': 123})

    def test_migration_failure_does_not_publish_the_resource_working_copy(self):
        h = create_harness()
        h.load_class('PlayerResourceMigrationSupportLogic')
        h.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function(_,key)return key=='gold' and 'GOLD' or 'WALLET'end}
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()return true end,
                BuildInitialWallet=function()return {schemaVersion=1}end,
                GetNumber=function(_,key)return key=='ENERGY_MAX' and 100 or 1000 end}
            -- Unrelated migration services must not run after the failed repair.
            _EntitlementStateDomainLogic={EnsureData=function()error('must stop before entitlement migration')end}
            local resource=_PlayerResourceComponent
            -- The composed save-state port reads the owning entity; no coordinator means no blocked domain.
            resource.Entity={GetComponent=function() return nil end}
            resource.PayloadJson='{"schemaVersion":4,"dataVersion":7,"gold":77,"wallet":{"schemaVersion":1,"gold":1.5}}'
            local before=resource.PayloadJson
            local result=resource:MigrateToCurrent(nil,nil)
            assert(not result.ok and result.code=='RESOURCE_MISFILED_GOLD_INVALID')
            assert(resource.PayloadJson==before,'failed migration must keep exact stored bytes')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
