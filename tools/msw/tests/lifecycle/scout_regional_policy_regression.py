"""Execute authored policy, lifecycle charges/refunds and shop grants with controlled MSW ports.

The native PolicyService is the only policy double. This is not a release-environment API test.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lifecycle_retention_test_support import install_lifecycle_retention
from pathlib import Path
import importlib.util
import unittest

path = Path(__file__).with_name('lifecycle_start_cost_binding_regression.py')
spec = importlib.util.spec_from_file_location('scout_cost_fixture', path)
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
h, lua, g = fixture.h, fixture.lua, fixture.g
for name, methods in {
    'PaidRandomPolicyLogic': None,
    'ScoutTicketPolicyLogic': None,
    'FacilityJobApplicationLogic': {'CancelLifecycleJob'},
    'PendingJobComponent': {'CancelLifecycleJob', 'ClaimLifecycleJob'},
    'PendingJobSupportLogic': {'SupportCancelLifecycleJob', 'SupportClaimLifecycleJob'},
    'FacilityLogic': {'CancelJob'},
    'FacilityJobDomainLogic': {'CancelJob'},
    'ResourceLedgerSupportLogic': {'Grant'},
    'CommerceEntitlementDomainLogic': {'PurchaseShopProductState'},
    'CommerceShopPurchaseSupportLogic': None,
    'EntitlementStateDomainLogic': None,
    'ResourceLedgerDomainLogic': {'ApplyToPayloads'},
    'FacilityManagementLifecycleSupportLogic': {'Install', 'SupportRefreshScoutCountdowns'},
}.items():
    h.load_class(name, methods)
install_lifecycle_retention(h)

g._MonetizationCatalogLogic.Rules = lua.table_from({r['ruleId']: {'integerValue': int(r['integerValue'])}
    for r in fixture.rows('CommerceRuleData.csv')}, recursive=True)
g._MonetizationCatalogLogic.CatalogReady = True

lua.execute('''
notifications = 0
_PolicyService = {GetPolicyInfoForUserAsync = function(_, userId, callback)
    table.insert(policyRequests, {userId=userId, callback=callback})
end}
function resetScout(free, paid)
    DateTime.UtcNow.Elapsed = 100000
    owner.PlayerComponent = {UserId="policy-user"}
    policyRequests = {}
    _PaidRandomPolicyLogic:OnEndPlay()
    _PaidRandomPolicyLogic:RegisterChangedPort({changed=function() notifications = notifications + 1 end})
    local state = _FacilityStatePolicyLogic:CreateState()
    state.facilities.scout = 4
    pending:Hydrate(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,jobs={schemaVersion=1},lifecycle=state}))
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion=4,dataVersion=1,gold=0,
        wallet={schemaVersion=1,scout_ticket_free=free,scout_ticket=paid,promotion_speed_ticket=1},
        appliedOps={schemaVersion=1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,items={}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion=2,dataVersion=1,characters={}}))
    saved, commits = payloads(), 0
end
function setPolicy(restricted)
    _PaidRandomPolicyLogic:GetView(owner)
    policyRequests[#policyRequests].callback({ArePaidRandomItemsRestricted=restricted})
end
function onlyJob()
    for id, job in pairs(pending:GetData().lifecycle.jobs) do
        if type(job)=="table" then return job end
    end
end
''')


class ScoutRegionalPolicyRegression(unittest.TestCase):
    def test_countdown_tick_preserves_refund_label_and_acceleration_gate(self):
        lua.execute('''
        _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
        DataRef=function(value)return value end
        _PresentationAssetCatalogLogic={GetRuid=function(_,key)return key end}
        Vector2=function(x,y)return {x=x,y=y}end
        local function node()
            return {Enable=true,ButtonComponent={Enable=true},TextGUIRendererComponent={Text=""},SpriteGUIRendererComponent={},
                Parent={GetChildByName=function()return nil end},
                UITransformComponent={anchoredPosition={x=0,y=0},RectSize={x=300,y=88}}}
        end
        local action,instant,status=node(),node(),node()
        local job={kind="SCOUT",state="READY",completeAtUtcMs=0,costSnapshot={scout_ticket=1}}
        local snapshot={wallet={scout_ticket=4,promotion_speed_ticket=3},
            facilityRules={profile={slots=1},paidRandomPolicy={state="READY",paidAllowed=false}}}
        local context={GetScoutJobsBySlot=function()return {[1]=job}end,GetSnapshot=function()return snapshot end,
            ScoutSlotActionEntities={action},ScoutSlotInstantEntities={instant},ScoutSlotStatusEntities={status},
            FormatScoutRemaining=function()return "00:01"end}
        local support=_FacilityManagementLifecycleSupportLogic
        support:Install("timer-test",context)
        support:SupportRefreshScoutCountdowns("timer-test")
        assert(action.ButtonComponent.Enable and action.TextGUIRendererComponent.Text=="ui.scout.cancel_refund")
        job.state="RUNNING";job.completeAtUtcMs=DateTime.UtcNow.Elapsed+1000
        job.costSnapshot={scout_ticket_free=1}
        support:SupportRefreshScoutCountdowns("timer-test")
        assert(not action.ButtonComponent.Enable and instant.Enable and instant.ButtonComponent.Enable)
        snapshot.facilityRules.paidRandomPolicy.paidAllowed=true
        support:SupportRefreshScoutCountdowns("timer-test")
        assert(instant.ButtonComponent.Enable)
        snapshot.facilityRules.paidRandomPolicy={state="UNAVAILABLE",paidAllowed=false}
        DateTime.UtcNow.Elapsed=job.completeAtUtcMs
        support:SupportRefreshScoutCountdowns("timer-test")
        assert(action.ButtonComponent.Enable and not instant.Enable)
        ''')

    def test_restricted_free_charge_refund_and_retry_keep_origin(self):
        lua.execute('''
        resetScout(1,4); setPolicy(true)
        local started=app:StartLifecycleJob(owner,"SCOUT","1","free-start")
        assert(started.ok, started.code)
        local job=onlyJob()
        assert(job.costSnapshot.scout_ticket_free==1 and job.costSnapshot.scout_ticket==nil)
        assert(resources:GetData().wallet.scout_ticket_free==0 and resources:GetData().wallet.scout_ticket==4)
        local retry=app:StartLifecycleJob(owner,"SCOUT","1","free-start")
        assert(retry.ok and resources:GetData().wallet.scout_ticket==4)
        local denied=app:StartLifecycleJob(owner,"SCOUT","2","paid-start")
        assert(not denied.ok and denied.code=="SCOUT_FREE_TICKET_REQUIRED",denied.code)
        local cancelled=app:CancelLifecycleJob(owner,job.jobId,"free-cancel")
        assert(cancelled.ok,cancelled.code)
        assert(resources:GetData().wallet.scout_ticket_free==1 and resources:GetData().wallet.scout_ticket==4)
        assert(app:CancelLifecycleJob(owner,job.jobId,"free-cancel").ok)
        assert(resources:GetData().wallet.scout_ticket_free==1)
        ''')

    def test_false_uses_free_first_then_paid_and_refunds_paid(self):
        lua.execute('''
        resetScout(1,2); setPolicy(false)
        assert(app:StartLifecycleJob(owner,"SCOUT","1","first").ok)
        assert(app:StartLifecycleJob(owner,"SCOUT","2","second").ok)
        local wallet=resources:GetData().wallet
        assert(wallet.scout_ticket_free==0 and wallet.scout_ticket==1)
        for _,job in pairs(pending:GetData().lifecycle.jobs) do
            if type(job)=="table" and job.scoutSlotIndex==2 then
                assert(job.costSnapshot.scout_ticket==1 and job.costSnapshot.scout_ticket_free==nil)
                assert(app:CancelLifecycleJob(owner,job.jobId,"paid-refund").ok)
            end
        end
        assert(resources:GetData().wallet.scout_ticket==2)
        ''')

    def test_nil_pending_exception_and_retry_do_not_infer_a_restriction(self):
        lua.execute('''
        resetScout(0,9)
        local first=_PaidRandomPolicyLogic:GetView(owner)
        assert(first.state=="PENDING" and first.paidAllowed and #policyRequests==1)
        assert(_PaidRandomPolicyLogic:GetView(owner).paidAllowed==true and #policyRequests==1)
        policyRequests[1].callback(nil)
        assert(_PaidRandomPolicyLogic:GetView(owner).state=="UNAVAILABLE")
        local started=app:StartLifecycleJob(owner,"SCOUT","1","nil-start")
        assert(started.ok,started.code)
        assert(resources:GetData().wallet.scout_ticket==8 and onlyJob()~=nil)
        DateTime.UtcNow.Elapsed=130001
        assert(_PaidRandomPolicyLogic:GetView(owner).state=="PENDING" and #policyRequests==2)
        policyRequests[1].callback({ArePaidRandomItemsRestricted=true})
        assert(_PaidRandomPolicyLogic:GetView(owner).paidAllowed)
        policyRequests[2].callback({ArePaidRandomItemsRestricted=false})
        assert(_PaidRandomPolicyLogic:GetView(owner).paidAllowed)
        local native=_PolicyService.GetPolicyInfoForUserAsync
        _PolicyService.GetPolicyInfoForUserAsync=function() error("network") end
        _PaidRandomPolicyLogic:OnEndPlay()
        assert(_PaidRandomPolicyLogic:GetView(owner).state=="UNAVAILABLE")
        _PolicyService.GetPolicyInfoForUserAsync=function(_,id,callback)
            callback({ArePaidRandomItemsRestricted=false}); error("dispatch failed after callback")
        end
        _PaidRandomPolicyLogic:OnEndPlay()
        local afterError=_PaidRandomPolicyLogic:GetView(owner)
        assert(afterError.state=="READY" and afterError.paidAllowed)
        _PolicyService.GetPolicyInfoForUserAsync=function(_,id,callback)
            callback({ArePaidRandomItemsRestricted=true}); error("after valid true")
        end
        _PaidRandomPolicyLogic:OnEndPlay()
        assert(_PaidRandomPolicyLogic:GetView(owner).code=="PAID_RANDOM_RESTRICTED")
        _PolicyService.GetPolicyInfoForUserAsync=native
        ''')

    def test_free_draw_can_finish_or_accelerate_regardless_of_policy(self):
        lua.execute('''
        resetScout(1,5)
        assert(app:StartLifecycleJob(owner,"SCOUT","1","unknown-free").ok)
        local job=onlyJob()
        assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,job,false)=="OK")
        assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,job,true)=="OK")
        setPolicy(true)
        assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,job,false)=="OK")
        assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,job,true)=="OK")
        ''')

    def test_replacement_owner_and_world_end_ignore_old_callback(self):
        lua.execute('''
        resetScout(0,1)
        _PaidRandomPolicyLogic:GetView(owner)
        local old=policyRequests[1].callback
        local other={PlayerComponent={UserId="policy-user"}}
        assert(_PaidRandomPolicyLogic:GetView(other).paidAllowed)
        old({ArePaidRandomItemsRestricted=true})
        assert(_PaidRandomPolicyLogic:GetView(other).paidAllowed)
        policyRequests[2].callback({ArePaidRandomItemsRestricted=true})
        assert(_PaidRandomPolicyLogic:GetView(other).code=="PAID_RANDOM_RESTRICTED")
        _PaidRandomPolicyLogic:OnEndPlay()
        policyRequests[2].callback({ArePaidRandomItemsRestricted=false})
        assert(_PaidRandomPolicyLogic:GetView(other).paidAllowed)
        ''')

    def test_legacy_paid_claim_denied_before_generation_or_write(self):
        lua.execute('''
        resetScout(0,2); setPolicy(false)
        assert(app:StartLifecycleJob(owner,"SCOUT","1","legacy").ok)
        local job=onlyJob()
        DateTime.UtcNow.Elapsed=job.completeAtUtcMs+1
        setPolicy(true)
        local before=pending.PayloadJson
        local squads={GetData=function()return {} end}
        local result=pending:ClaimLifecycleJob(job.jobId,"claim-paid",characters,squads,inventory,resources)
        assert(not result.ok and result.code=="PAID_RANDOM_RESTRICTED",result.code)
        assert(before==pending.PayloadJson and #characters:GetData().characters==0)
        assert(app:CancelLifecycleJob(owner,job.jobId,"cancel-legacy").ok)
        assert(resources:GetData().wallet.scout_ticket==2)
        ''')

    def test_failed_save_rolls_back_free_ticket_then_retry_charges_once(self):
        lua.execute('''
        resetScout(1,3); setPolicy(true)
        local save=manager.SaveDomainsAtomicAndWait
        manager.SaveDomainsAtomicAndWait=function()return false end
        local failed=app:StartLifecycleJob(owner,"SCOUT","1","save-retry")
        manager.SaveDomainsAtomicAndWait=save
        assert(not failed.ok and resources:GetData().wallet.scout_ticket_free==1 and onlyJob()==nil)
        assert(app:StartLifecycleJob(owner,"SCOUT","1","save-retry").ok)
        assert(resources:GetData().wallet.scout_ticket_free==0 and resources:GetData().wallet.scout_ticket==3)
        ''')

    def test_shop_crystal_price_and_free_token_grants_with_policy_and_duplicate(self):
        catalog = g._MonetizationCatalogLogic
        data = fixture.dataset
        rules = catalog.LoadMonetizationRules(catalog, data('CommerceRuleData.csv'), data('EntitlementPolicyData.csv'))
        entitlements = catalog.LoadEntitlementProductCatalog(catalog, data('EntitlementProductData.csv'))
        shop = catalog.LoadShopProductCatalog(catalog, data('ShopProductData.csv'))
        self.assertTrue(rules.ok and entitlements.ok and shop.ok)
        catalog.Rules, catalog.EntitlementPolicy = rules.rules, rules.entitlementPolicySnapshot
        catalog.WalletDefaults, catalog.WalletDisplayOrder = entitlements.walletDefaults, entitlements.walletDisplayOrder
        catalog.EntitlementProducts = entitlements.entitlementProducts
        catalog.ShopProducts, catalog.ShopProductById = shop.shopProducts, shop.shopProductById
        catalog.CatalogReady = True
        # Label formatting is a presentation port. Prices, IDs, grants, balances and receipts execute production code.
        g._SystemTextCatalogLogic = lua.eval('{Format=function(_,key,args)return key end}')
        lua.execute('''
        resetScout(0,0); setPolicy(false)
        local function buy(data, productId, quantity, operation)
            local product=_MonetizationCatalogLogic:FindShopProduct(productId)
            local block=_PaidRandomPolicyLogic:ShopBlockCode(owner,product)
            return _CommerceEntitlementDomainLogic:PurchaseShopProductState(data,{}, {},
                productId,quantity,operation,100000,block)
        end
        assert(_MonetizationCatalogLogic:FindShopProduct("CASH_SCOUT_TICKET").price==1)
        for _,paid in ipairs({0,2,10}) do
            local data={schemaVersion=4,dataVersion=1,wallet={dimension_crystal=10,
                scout_ticket=0,scout_ticket_free=0,expedition_token=2000},paidDimensionCrystal=paid}
            local result=buy(data,"CASH_SCOUT_TICKET",3,"shop-v1:paid")
            assert(result.ok,result.code)
            assert(data.wallet.dimension_crystal==7 and data.wallet.scout_ticket==3 and data.wallet.scout_ticket_free==0)
            setPolicy(true)
            local duplicate=buy(data,"CASH_SCOUT_TICKET",3,"shop-v1:paid")
            assert(duplicate.ok and duplicate.duplicate and data.wallet.scout_ticket==3)
            local blocked=buy(data,"CASH_SCOUT_TICKET",1,"shop-v2:blocked")
            assert(not blocked.ok and blocked.code=="PAID_RANDOM_RESTRICTED")
            assert(data.wallet.dimension_crystal==7 and data.wallet.scout_ticket==3)
            local free=buy(data,"SUPPLY_SCOUT_TICKET",2,"shop-v2:free")
            assert(free.ok,free.code)
            assert(data.wallet.scout_ticket_free==2 and data.wallet.scout_ticket==3 and data.wallet.expedition_token==0)
            setPolicy(false)
        end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
