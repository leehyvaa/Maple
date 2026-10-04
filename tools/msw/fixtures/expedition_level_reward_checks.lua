-- Maker server_main; level-up free scout ticket / free crystal grant on working copies (nothing persisted).
local owner = _UserService.UserEntities.Values[1]
local resourcesComponent = owner:GetComponent("script.PlayerResourceComponent")
local reward = _ExpeditionProgressionDomainLogic:LevelRewardPerLevel()
assert(reward.energy == 100 and reward.scout_ticket_free == 1 and reward.dimension_crystal == 1)
local resources = resourcesComponent:CreateWorkingCopy()
local scoutBefore = resources.wallet.scout_ticket_free or 0
local paidScoutBefore = resources.wallet.scout_ticket or 0
local crystalBefore = resources.wallet.dimension_crystal or 0
local paidCrystalBefore = _DimensionCrystalSplitLogic:Paid(resources)
local core = {dataVersion = 1, expeditionProgression = {level = 1, xp = 290, acknowledgedLevel = 1}}
local progress = _ExpeditionProgressionDomainLogic:ApplySettlement(core, {state = "COMPLETE"}, "STANDARD")
local levels = progress.level - progress.fromLevel
assert(levels >= 1)
local granted = _ExpeditionProgressionDomainLogic:ApplyLevelItems(resources, progress)
assert(granted.scout_ticket_free == levels and granted.dimension_crystal == levels)
assert(resources.wallet.scout_ticket_free == scoutBefore + levels and (resources.wallet.scout_ticket or 0) == paidScoutBefore)
assert(resources.wallet.dimension_crystal == crystalBefore + levels)
assert(_DimensionCrystalSplitLogic:Paid(resources) == paidCrystalBefore)
assert(_DimensionCrystalSplitLogic:Free(resources) == crystalBefore - paidCrystalBefore + levels)
assert(_PlayerResourceSupportLogic:SupportValidatePayload(resources))
local practice = _ExpeditionProgressionDomainLogic:ApplySettlement({expeditionProgression = {level = 1, xp = 290}}, {state = "COMPLETE"}, "PRACTICE")
assert(next(_ExpeditionProgressionDomainLogic:ApplyLevelItems(resources, practice)) == nil)
local header = _PlayerClientSnapshotProjectorLogic:BuildExpeditionHeader(owner)
assert(header.progression.levelReward.scout_ticket_free == 1 and header.progression.levelReward.dimension_crystal == 1)
log("DE-EXPEDITION LEVEL_REWARD_TEST_PASS levels=" .. tostring(levels) .. " scoutFree=" .. tostring(scoutBefore) .. "->"
    .. tostring(resources.wallet.scout_ticket_free) .. " crystal=" .. tostring(crystalBefore) .. "->"
    .. tostring(resources.wallet.dimension_crystal) .. " paidCrystal=" .. tostring(paidCrystalBefore) .. " practice=0 header=ok")
