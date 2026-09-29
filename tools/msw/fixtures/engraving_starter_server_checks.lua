-- Pure state fixtures; never purchases or writes a player's account.
local checks = 0
local function check(value, label)
    assert(value, label)
    checks = checks + 1
end
local function gear(id, level)
    return {itemInstanceId=id, kind="EQUIPMENT", slot="WEAPON", equipmentLevel=level,
        attack=123, engravingSockets={
        {socketIndex=1, occupied=true, optionType="STAT_STR", tier="T7", value=17},
        {socketIndex=2, occupied=true, optionType="STAT_DEX", tier="T9", value=29},
        {socketIndex=3, occupied=false, optionType="", tier="", value=0}}}
end
local function inventory()
    return {dataVersion=1, capacity=30, items={source=gear("source",3), target=gear("target",7)}}
end
local d=inventory()
d.items.source.accountBound=true
check(_EngravingInheritanceLogic:ApplyState(d,"source","target",1,"test-inherit").ok,"transfer")
check(d.items.source==nil and d.items.target.attack==123 and d.items.target.equipmentLevel==7,"source consumed; base preserved")
check(d.items.target.engravingSockets[2].tier=="T9" and d.items.target.engravingSockets[2].value==29
    and not d.items.target.engravingSockets[3].occupied,"all sockets exact")
check(d.items.target.accountBound and not d.items.target.decomposable,"binding follows source")
check(_EngravingInheritanceLogic:ApplyState(d,"source","target",1,"test-inherit").duplicate,"retry")
check(not _EngravingInheritanceLogic:ApplyState(d,"source","other",2,"test-inherit").ok,"operation reuse")
local cases={
    {"VERSION_CONFLICT",function(x) x.dataVersion=2 end},
    {"INHERIT_LEVEL_OR_SLOT",function(x) x.items.target.equipmentLevel=2 end},
    {"INHERIT_LEVEL_OR_SLOT",function(x) x.items.target.slot="ARMOR" end},
    {"INHERIT_ITEM_BUSY",function(x) x.items.source.locked=true end},
    {"INHERIT_ITEM_BUSY",function(x) x.items.target.boundCharacterId="character" end},
    {"INHERIT_ITEM_BUSY",function(x) x.pendingEngravingChoice={itemInstanceId="target"} end},
    {"INHERIT_EMPTY",function(x) x.items.source.engravingSockets={} end}}
for _,c in ipairs(cases) do
    local x=inventory() c[2](x)
    check(_EngravingInheritanceLogic:ApplyState(x,"source","target",1,"rejected").code==c[1],c[1])
    check(x.items.source~=nil,"failure preserves source")
end
check(not _EngravingInheritanceLogic:ApplyState(inventory(),"source","source",1,"same").ok,"same item")
check(_SkillGrowthRuleCatalogLogic:GetSystemNumber("ENGRAVING_INHERIT_GOLD_COST")==10000,"inherit cost")
local now=20000*86400000+1000
local core={ownerProfileCode="STARTER_TEST_ONLY", dataVersion=1, resetEpoch=0,
    paidCrystalLedger=_PaidCrystalLedgerLogic:NewLedger(true,now)}
local res={wallet={dimension_crystal=100},paidDimensionCrystal=70,dataVersion=1}
local product={productId="CASH_STARTER_WEAPON",grantKind="STARTER",currencyKey="paid_dimension_crystal",price=60,quantity=1,grantLabel="Lv.7"}
check(not _StarterPackageLogic:ApplyPurchase({wallet={dimension_crystal=100},paidDimensionCrystal=59,dataVersion=1},
    {dataVersion=1},product,"starter-test-poor",now).ok,"free crystals never cover the starter price")
local bought=_StarterPackageLogic:ApplyPurchase(res,core,product,"starter-test-receipt-01",now)
check(bought.ok and res.wallet.dimension_crystal==40 and res.paidDimensionCrystal==10,"paid-only price, no crystal grant")
check(core.starterPackage~=nil and not core.starterPackage.weaponClaimed,"permanent pending entitlement")
check(not _StarterPackageLogic:ApplyPurchase(res,core,product,"starter-test-receipt-02",now).ok,"second purchase blocked")
local replay=_StarterPackageLogic:ApplyPurchase(res,core,product,"starter-test-receipt-01",now+1)
check(replay.ok and replay.duplicate and res.wallet.dimension_crystal==40,"order replay")
local choices=_StarterPackageLogic:WeaponChoices()
check(#choices>0,"level seven catalog")
local saved=_HttpService:JSONDecode(_HttpService:JSONEncode(core))
local inv={dataVersion=1,capacity=0,items={}}
check(_StarterPackageLogic:ClaimState(saved,inv,choices[1].templateId).code=="INVENTORY_FULL"
    and not saved.starterPackage.weaponClaimed,"full inventory keeps entitlement")
inv.capacity=30
check(not _StarterPackageLogic:ClaimState(saved,inv,"fake-template").ok,"invalid choice")
check(_StarterPackageLogic:ClaimState(saved,inv,choices[1].templateId).ok,"claim after reconnect")
local item=inv.items["starter-package-weapon"]
check(item.equipmentLevel==7 and item.slot=="WEAPON" and item.accountBound==true,"normal level seven bound weapon")
check(not item.engravingSockets[1].occupied,"empty sockets")
check(_StarterPackageLogic:ClaimState(saved,inv,choices[1].templateId).duplicate and inv.dataVersion==2,"claim retry")
if #choices>1 then check(not _StarterPackageLogic:ClaimState(saved,inv,choices[2].templateId).ok,"cannot switch after claim") end
log("DE-STARTER-INHERIT TEST_PASS checks="..tostring(checks).." weaponChoices="..tostring(#choices))
