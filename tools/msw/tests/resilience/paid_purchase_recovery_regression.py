"""Real paid purchase application/domain/UoW/recovery with synthetic aggregates and native IO ports.

The product definition and response projection are fixed ports. Grant arithmetic,
permanent ledger/receipt validation, write participant selection and recovery run
the authored code; this is not a platform payment authorization test.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import request_exception_recovery_regression as base


class PaidPurchaseRecovery(unittest.TestCase):
    def setUp(self):
        fixture = base.RequestExceptionRecoveryRegression()
        fixture.setUp()
        self.h, self.lua = fixture.h, fixture.lua
        for name in ('PaidCrystalLedgerLogic', 'PaidCrystalReceiptStorageLogic',
                     'WorldShopCrystalDomainLogic', 'DimensionCrystalSplitLogic',
                     'EntitlementStateDomainLogic', 'CoreSchemaLogic', 'DeterministicRandomLogic'):
            self.lua.globals()['_' + name] = self.h.load_class(name)
        self.h.load_class('CommerceEntitlementLogic', {'ApplyWorldShopCrystalPurchaseState'})
        self.h.load_class('CommerceApplicationLogic', {'ApplyWorldShopCrystalPurchase'})
        self.lua.execute('''
            product={category='CHARGE',grantKind='ITEM',currencyKey='world_coin',
                grantItemId='dimension_crystal',maxOrderQuantity=1,quantity=50}
            _MonetizationCatalogLogic={EnsureLoaded=function()return true end,
                GetEntitlementPolicy=function()return {entitlementIdMinLength=1,entitlementIdMaxLength=120}end,
                GetWalletDefaults=function()return {dimension_crystal=0}end,
                FindPaidShopProduct=function(_,id)return id=='fixture-paid-product' and product or nil end}
            _CommerceEntitlementDomainLogic={BuildShopSnapshot=function()return {ok=true}end}
            _CommerceApplicationLogic.BuildClientShopSnapshot=function()return {fixture=true}end
            DateTime={UtcNow={Elapsed=123456789}}
            local function aggregate(data)
                return {PayloadJson=_HttpService:JSONEncode(data),_T={},
                    GetData=function(self)return _HttpService:JSONDecode(self.PayloadJson)end,
                    CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson)end,
                    ReplaceData=function(self,value)self.PayloadJson=_HttpService:JSONEncode(value)end,
                    RestorePayload=function(self,raw)self.PayloadJson=raw end,
                    PrepareForPersistence=function()end}
            end
            resources=aggregate({schemaVersion=4,dataVersion=1,gold=123,wallet={dimension_crystal=25},
                paidDimensionCrystal=5,unknown={retained='original'}})
            core=aggregate({schemaVersion=2,dataVersion=1,ownerProfileCode=owner.PlayerComponent.ProfileCode,
                resetEpoch=0,paidCrystalLedger=_PaidCrystalLedgerLogic:NewLedger(true,1),unknown={retained=true}})
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PlayerResourceComponent' then return resources end
                if name=='script.PlayerCoreDataComponent' then return core end
                if name=='script.CharacterDataComponent' then return {GetData=function()return {fixture=true}end} end
                if name=='script.PlayerInventoryComponent' then return nil end
                return resolve(self,name)
            end
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'PlayerCore','Resources','League'}end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                local names={PlayerCore='script.PlayerCoreDataComponent',Resources='script.PlayerResourceComponent',League='script.PlayerLeagueComponent'}
                return names[key] and {componentType=names[key],warnBytes=100000,maxBytes=200000} or nil
            end
            _ResilienceRequestDomainPolicyLogic.DomainsForOperation=function()
                return {known=true,reads={'PlayerCore','Resources'},writes={'PlayerCore','Resources'}}end
            manager.SavePaidCrystalAndWait=function(_,keys,reason,receipt)
                return coordinator:SavePaidCrystalAndWait(keys,reason,receipt)end
            coordinator:Initialize()
            coordinator._T.accountLayout={bundles={},confirmed={},physicalConfirmed={
                Resources=resources.PayloadJson,PlayerCore=core.PayloadJson,League=league.PayloadJson}}
            stored.Resources,stored.PlayerCore=resources.PayloadJson,core.PayloadJson
            paid_reads=0;paid_submitted={};paid_mode='ACK';paid_commit=true
            storage.GetAndWait=function(_,key)
                paid_reads=paid_reads+1
                if stored[key]==nil then return 1000002,nil end
                return 0,stored[key]
            end
            storage.TransactSetByInfoAndWait=function(_,tagged)
                writes=writes+1;local keys,values={},{}
                for info,raw in pairs(tagged)do
                    values[info.Key]=raw;table.insert(keys,info)
                    if paid_commit then stored[info.Key]=raw end
                end
                table.insert(paid_submitted,copy(values))
                if paid_mode=='THROW' then error('native response unavailable')end
                if paid_mode=='ACK' then return 0,keys end
                return tonumber(paid_mode),{}
            end
            function purchase()
                return _CommerceApplicationLogic:ApplyWorldShopCrystalPurchase(owner,'fixture-paid-receipt','fixture-paid-product')
            end
            function paid_tick()
                local pending=coordinator._T.pendingWriteRecovery;assert(pending~=nil)
                _UtilLogic.ElapsedSeconds=pending.nextCheckAt;pending.rounds=pending.rounds+1
                coordinator:ResumeWriteRecovery(pending.incidentId)
            end
            function assert_paid_once()
                local data,ledger=resources:GetData(),core:GetData().paidCrystalLedger
                assert(data.wallet.dimension_crystal==125 and data.paidDimensionCrystal==105)
                assert(data.unknown.retained=='original' and core:GetData().unknown.retained)
                assert(ledger.receiptCount==1 and ledger.totalGrantedQuantity==100)
                local receipt=stored[_PaidCrystalLedgerLogic:ReceiptKey('fixture-paid-receipt')]
                assert(receipt~=nil and _PaidCrystalLedgerLogic:ValidateReceipt(_HttpService:JSONDecode(receipt)))
                assert(manager.RequestReady and not manager.UnsafeSession and coordinator._T.pendingWriteRecovery==nil)
            end
        ''')

    def test_normal_and_duplicate_preserve_permanent_receipt_without_regrant(self):
        self.lua.execute('''
            assert(purchase().ok);assert_paid_once();assert(writes==1 and paid_reads==1)
            product.quantity=999
            assert(purchase().duplicate);assert_paid_once();assert(writes==1 and paid_reads==2)
        ''')

    def test_unknown_write_protects_economic_scope_and_replays_only_frozen_strings(self):
        for mode, committed in (('1000001', True), ('1000001', False), ('THROW', True)):
            with self.subTest(mode=mode, committed=committed):
                self.setUp()
                self.lua.globals().paid_mode = mode
                self.lua.globals().paid_commit = committed
                self.lua.execute('''
                    assert(not purchase().ok and writes==1 and paid_reads==1)
                    assert(resources:GetData().wallet.dimension_crystal==25)
                    assert(not coordinator:CanWriteDomains({'Resources'}) and coordinator:CanWriteDomains({'League'}))
                    assert(not purchase().ok and writes==1 and paid_reads==1)
                    product.quantity=999;paid_mode='ACK';paid_commit=true
                    paid_tick();assert_paid_once()
                    assert(purchase().duplicate and core:GetData().paidCrystalLedger.receiptCount==1)
                    if #paid_submitted==2 then
                        for key,raw in pairs(paid_submitted[1])do assert(paid_submitted[2][key]==raw)end
                    end
                ''')

    def test_native_exception_never_blindly_replays_and_late_commit_is_reconciled(self):
        self.lua.execute('''
            paid_mode='THROW';paid_commit=false
            assert(not purchase().ok)
            for i=1,4 do paid_tick()end
            assert(writes==1 and paid_reads==1 and manager.RequestReady)
            for key,raw in pairs(paid_submitted[1])do stored[key]=raw end
            paid_tick();assert_paid_once();assert(writes==1)
        ''')

    def test_empty_or_conflicting_receipt_never_grants_or_overwrites(self):
        self.lua.execute('''
            local key=_PaidCrystalLedgerLogic:ReceiptKey('fixture-paid-receipt')
            stored[key]=''
            assert(not purchase().ok and writes==0 and stored[key]=='')
            assert(resources:GetData().wallet.dimension_crystal==25 and manager.RequestReady)
            stored[key]=nil;assert(purchase().ok)
            local raw=stored[key];local receipt=_HttpService:JSONDecode(raw);receipt.productId='another-product'
            stored[key]=_HttpService:JSONEncode(receipt)
            assert(not purchase().ok and writes==1 and core:GetData().paidCrystalLedger.receiptCount==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
