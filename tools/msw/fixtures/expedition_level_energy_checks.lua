-- Maker server_main; copies account data without persisting test changes.
local owner = _UserService.UserEntities.Values[1]
local component = owner:GetComponent("script.PlayerResourceComponent")
local now = 20000 * 86400000
local interval = _ResourceEconomyCatalogLogic:GetNumber("ENERGY_RECHARGE_INTERVAL_MS")
local function resourcesAt(amount)
    local value = component:CreateWorkingCopy()
    value.energy = {current = amount, max = 100, rechargeIntervalMs = interval, nextRechargeAtUtcMs = 0}
    return value
end
local resources = resourcesAt(30)
local core = {dataVersion = 1, expeditionProgression = {level = 1, xp = 90, acknowledgedLevel = 1}}
local receipt = {state = "COMPLETE"}
local progress = _ExpeditionProgressionDomainLogic:ApplySettlement(core, receipt, "STANDARD")
assert(progress.level == 2)
assert(_ExpeditionProgressionDomainLogic:ApplyLevelEnergy(resources, progress, now) == 100)
assert(resources.energy.current == 130 and resources.energy.nextRechargeAtUtcMs == 0)
assert(_PlayerResourceSupportLogic:SupportValidatePayload(resources))
local duplicate = _ExpeditionProgressionDomainLogic:ApplySettlement(core, receipt, "STANDARD")
assert(_ExpeditionProgressionDomainLogic:ApplyLevelEnergy(resources, duplicate, now) == 0)
assert(resources.energy.current == 130)
_PlayerResourceSupportLogic:SupportRefreshEnergy(resources, now + 86400000)
assert(resources.energy.current == 130 and resources.energy.nextRechargeAtUtcMs == 0)
local decoded = _HttpService:JSONDecode(_PlayerResourceSupportLogic:SupportEncodePayload(resources))
_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(decoded, {})
assert(decoded.energy.current == 130 and _PlayerResourceSupportLogic:SupportValidatePayload(decoded))
for index = 1, 3 do
    assert(_PlayerResourceSupportLogic:SupportConsumeEnergy(resources, "level-energy-" .. tostring(index), now).ok)
    assert(resources.energy.nextRechargeAtUtcMs == 0)
end
assert(resources.energy.current == 100)
_PlayerResourceSupportLogic:SupportRefreshEnergy(resources, now + interval * 10)
assert(resources.energy.current == 100)
_PlayerResourceSupportLogic:SupportConsumeEnergy(resources, "level-energy-4", now + interval * 10)
assert(resources.energy.current == 90 and resources.energy.nextRechargeAtUtcMs == now + interval * 11)
_PlayerResourceSupportLogic:SupportRefreshEnergy(resources, now + interval * 11 - 1)
assert(resources.energy.current == 90)
_PlayerResourceSupportLogic:SupportRefreshEnergy(resources, now + interval * 11)
assert(resources.energy.current == 91)
_PlayerResourceSupportLogic:SupportRefreshEnergy(resources, now + interval * 100)
assert(resources.energy.current == 100 and resources.energy.nextRechargeAtUtcMs == 0)
local refund = resourcesAt(130)
_PlayerResourceSupportLogic:SupportConsumeEnergy(refund, "level-energy-refund-spend", now)
assert(refund.energy.current == 120)
_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(refund, "level-energy-refund-spend", "level-energy-refund", now)
assert(refund.energy.current == 130)
_PlayerResourceSupportLogic:SupportRefundConsumedEnergy(refund, "level-energy-refund-spend", "level-energy-refund", now)
assert(refund.energy.current == 130)
local multi = {expeditionProgression = {level = 1, xp = 290}}
local multiResult = _ExpeditionProgressionDomainLogic:ApplySettlement(multi, {state = "COMPLETE"}, "STANDARD")
local multiEnergy = resourcesAt(130)
assert(_ExpeditionProgressionDomainLogic:ApplyLevelEnergy(multiEnergy, multiResult, now) == 200)
assert(multiEnergy.energy.current == 330)
local practice = _ExpeditionProgressionDomainLogic:ApplySettlement(core, {state = "COMPLETE"}, "PRACTICE")
assert(_ExpeditionProgressionDomainLogic:ApplyLevelEnergy(resources, practice, now) == 0)
local noLevel = _ExpeditionProgressionDomainLogic:ApplySettlement(core, {state = "COMPLETE"}, "STANDARD")
assert(_ExpeditionProgressionDomainLogic:ApplyLevelEnergy(resources, noLevel, now) == 0)
log("DE-EXPEDITION ENERGY_TEST_PASS levelUp=30->130 duplicate=0 persisted=130 regenAboveCap=0 resume=90->91 cap=100 refund=130 multiLevel=330 practice=0 noLevel=0")
