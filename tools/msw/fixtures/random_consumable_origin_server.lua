-- Maker-only detached drafts: no aggregate replacement, purchase callback, or persistent write.
if Environment:IsPublishedPlay() then error('Maker fixture only') end
local owner=_UserService.UserEntities.Values[1]
assert(isvalid(owner),'player missing')
local inv=owner:GetComponent('script.PlayerInventoryComponent')
local res=owner:GetComponent('script.PlayerResourceComponent')
local beforeInventory,beforeResources=inv.PayloadJson,res.PayloadJson
local uid=owner.PlayerComponent.UserId
local native=_PaidRandomPolicyLogic:GetView(owner)
assert(native.paidAllowed,'Maker nil must not infer a restriction')
local original=_PaidRandomPolicyLogic.Entries[uid]
local function policy(allowed)
    _PaidRandomPolicyLogic.Entries[uid]={owner=owner,state='READY',paidAllowed=allowed,retryAtUtcMs=0}
end
local function draft(base,freeCount)
    return {schemaVersion=1,dataVersion=1,appliedOps={schemaVersion=1},
        stackables={schemaVersion=1,[base]=4,[base..'_free']=freeCount},
        items={schemaVersion=1,blade={kind='EQUIPMENT',slot='WEAPON',engravingSockets={
            {socketIndex=1,optionType='STAT_STR',tier='T1',value=1,occupied=true}}}}}
end
local ok,failure=pcall(function()
    local shared=_PaidRandomConsumablePolicyLogic
    local pairsChecked=0
    policy(false)
    for base,free in pairs(shared.FreeIds) do
        local balances={[base]=4,[free]=1}
        assert(shared:SelectCost(balances,base,1,false).costs[free]==1,base)
        local restricted=shared:RequiresPaidRandomPolicy(base)
        local selected=shared:SelectCost(balances,base,2,false)
        assert(restricted and selected.code=='PAID_RANDOM_FREE_REQUIRED' or not restricted and selected.ok,base)
        local mixed=shared:SelectCost(balances,base,2,true)
        assert(mixed.costs[free]==1 and mixed.costs[base]==1,base)
        assert((_PaidRandomPolicyLogic:ShopBlockCode(owner,{grantItemId=base})~='')==restricted,base)
        assert(_PaidRandomPolicyLogic:ShopBlockCode(owner,{grantItemId=free})=='',free)
        assert(_ResourceLedgerCatalogLogic:GetStore(base)==_ResourceLedgerCatalogLogic:GetStore(free),base)
        pairsChecked=pairsChecked+1
    end
    assert(pairsChecked==6)
    local products={}
    local shop=_HttpService:JSONDecode(_CommerceApplicationLogic:GetShopSnapshot(owner).payloadJson).shop
    for _,p in ipairs(shop.products) do products[p.productId]=p end
    for _,id in ipairs({'CASH_SCOUT_TICKET',
        'CASH_ENGRAVING_CHAOS','CASH_ENGRAVING_REFINE','CASH_INHERITANCE_BOOSTER'}) do
        assert(not products[id].purchaseAvailable,id)
    end
    assert(products.CASH_SCOUT_INSTANT.purchaseAvailable and products.CASH_PROMOTION_SPEED.purchaseAvailable)
    for _,id in ipairs({'SUPPLY_SCOUT_TICKET','SUPPLY_SCOUT_INSTANT','SUPPLY_PROMOTION_SPEED','SUPPLY_INHERITANCE_BOOSTER'}) do
        assert(products[id].purchaseAvailable and shared:IsFree(products[id].grantItemId),id)
    end
    assert(products.CASH_SCOUT_TICKET.price==1)
    for _,base in ipairs({'engraving_refine_stone','engraving_scroll_chaos'}) do
        local d=draft(base,1)
        local selected=inv:SelectRandomConsumable(d,base,'first')
        assert(selected.ok and selected.itemId==base..'_free',base)
        local result=nil
        if base=='engraving_refine_stone' then
            result=_PlayerInventorySupportLogic:BuildApplyEngravingRefine(d,'blade',1,false,1,'first',selected.itemId)
        else
            result=_PlayerInventorySupportLogic:BuildPrepareChaosEngraving(d,'blade',1,1,'first',selected.itemId)
            assert(d.pendingEngravingChoice.costSnapshot[base..'_free']==1)
        end
        assert(result.ok and d.stackables[base..'_free']==0 and d.stackables[base]==4,base)
        local denied=inv:SelectRandomConsumable(draft(base,0),base,'second')
        assert(denied.code=='PAID_RANDOM_FREE_REQUIRED',base)
        policy(true)
        assert(inv:SelectRandomConsumable(draft(base,0),base,'paid').itemId==base)
        policy(false)
    end
    log('RANDOM_CONSUMABLE_SERVER_PASS pairs=6 freeFirst=true noPaidFallback=true actualEngravingRolls=true shopSources=true scoutPrice=1')
end)
_PaidRandomPolicyLogic.Entries[uid]=original
assert(inv.PayloadJson==beforeInventory and res.PayloadJson==beforeResources,'player changed')
assert(ok,tostring(failure))
log('RANDOM_CONSUMABLE_DRAFTS_UNCHANGED nativeMaker='..native.state)
