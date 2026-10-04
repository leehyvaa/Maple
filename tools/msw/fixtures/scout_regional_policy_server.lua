-- Maker-only in-memory verification. No aggregate replacement, purchase callback or save is invoked.
if Environment:IsPublishedPlay() then error("Maker fixture only") end
local owner = _UserService.UserEntities.Values[1]
assert(isvalid(owner), "player missing")
local userId = owner.PlayerComponent.UserId
local nativeView = _PaidRandomPolicyLogic:GetView(owner)
assert(nativeView.paidAllowed == true, "Maker nil must not infer a restriction")
local original = _PaidRandomPolicyLogic.Entries[userId]
local resources = owner:GetComponent("script.PlayerResourceComponent")
local before = resources.PayloadJson
local function policy(allowed)
    _PaidRandomPolicyLogic.Entries[userId] = {owner=owner,state="READY",paidAllowed=allowed,retryAtUtcMs=0}
end
local success, failure = pcall(function()
    policy(false)
    local view = _HttpService:JSONDecode(_CommerceApplicationLogic:GetShopSnapshot(owner).payloadJson).shop
    local products = {}
    for _, product in ipairs(view.products) do products[product.productId] = product end
    assert(products.CASH_SCOUT_TICKET.price == 1 and not products.CASH_SCOUT_TICKET.purchaseAvailable)
    assert(products.CASH_SCOUT_TICKET.policyBlockCode == "PAID_RANDOM_RESTRICTED")
    assert(products.SUPPLY_SCOUT_TICKET.grantItemId == "scout_ticket_free" and products.SUPPLY_SCOUT_TICKET.purchaseAvailable)
    assert(products.CASH_SCOUT_INSTANT.purchaseAvailable and products.SUPPLY_PROMOTION_SPEED.purchaseAvailable)
    assert(products.SUPPLY_PROMOTION_SPEED.grantItemId == 'promotion_speed_ticket_free')
    local freeJob = {kind="SCOUT",state="RUNNING",costSnapshot={scout_ticket_free=1}}
    local paidJob = {kind="SCOUT",state="READY",costSnapshot={scout_ticket=1}}
    assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,freeJob,false)=="OK")
    assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,freeJob,true)=="OK")
    assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,paidJob,false)=="PAID_RANDOM_RESTRICTED")
    assert(_ScoutTicketPolicyLogic:SelectCost({scout_ticket_free=1,scout_ticket=5},{scout_ticket=1},false).costs.scout_ticket_free==1)
    assert(not _ScoutTicketPolicyLogic:SelectCost({scout_ticket_free=0,scout_ticket=5},{scout_ticket=1},false).ok)
    policy(true)
    for _, paid in ipairs({0,5,10}) do
        local draft = resources:CreateWorkingCopy()
        draft.wallet.dimension_crystal=10
        draft.paidDimensionCrystal=paid
        draft.wallet.scout_ticket=0
        draft.wallet.scout_ticket_free=0
        draft.wallet.expedition_token=2400
        local operation="shop-v" .. tostring(draft.dataVersion) .. ":policy-fixture-" .. _UtilLogic:NewGuid()
        local result=_CommerceEntitlementDomainLogic:PurchaseShopProductState(draft,{}, {},"CASH_SCOUT_TICKET",3,operation,DateTime.UtcNow.Elapsed,"")
        assert(result.ok,result.code)
        assert(draft.wallet.dimension_crystal==7 and draft.wallet.scout_ticket==3 and draft.wallet.scout_ticket_free==0)
        local repeated=_CommerceEntitlementDomainLogic:PurchaseShopProductState(draft,{}, {},"CASH_SCOUT_TICKET",3,operation,DateTime.UtcNow.Elapsed,"PAID_RANDOM_RESTRICTED")
        assert(repeated.ok and repeated.duplicate and draft.wallet.scout_ticket==3)
        local tokenOp="shop-v" .. tostring(draft.dataVersion) .. ":policy-token-" .. _UtilLogic:NewGuid()
        local free=_CommerceEntitlementDomainLogic:PurchaseShopProductState(draft,{}, {},"SUPPLY_SCOUT_TICKET",2,tokenOp,DateTime.UtcNow.Elapsed,"")
        assert(free.ok,free.code)
        assert(draft.wallet.scout_ticket_free==2 and draft.wallet.expedition_token==0)
    end
    assert(_PaidRandomPolicyLogic:CheckScoutJob(owner,paidJob,true)=="OK")
end)
_PaidRandomPolicyLogic.Entries[userId] = original
assert(resources.PayloadJson == before, "fixture changed player resources")
assert(success, tostring(failure))
log("SCOUT_POLICY_SERVER_PASS price=1 crystalOrigins=3 freeTokenGrant=true restrictedGuards=true duplicate=true playerUnchanged=true nativeMaker=" .. nativeView.state)
