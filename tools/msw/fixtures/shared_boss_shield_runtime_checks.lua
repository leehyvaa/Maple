-- Maker server_main. Isolated battle: no player account or storage mutations.
log("SHIELD_SHARED_BEGIN")
local pair = _CombatDeterminismFixtureLogic:BuildActionFixturePair(0, 1000, 1000000)
-- Isolate expiry/clock behavior from attacks and skill balance.
for _, unit in ipairs(pair.units) do
    unit.nextDecisionTick = 1000000
    unit.nextActionTick = 1000000
end
pair.archer.shieldStacks = nil
pair.archer.participationId = "verify-party"
pair.monster.shieldStacks = {{amount = 10, expireTick = 3}}
local state = {units = pair.units, cues = {}, projectiles = {}, coverage = {},
    rng = {state = 1, drawIndex = 0}, currentTick = 0, nextTickToProcess = 1, maxTicks = 1000}
local encounter = {bossInstanceId = "RM1", bossKind = "MAIN", hp = 500, maxHp = 500,
    state = "ENGAGED", limitTick = 1000, runtime = state, slots = {"verify-party", "", ""},
    participantsByParty = {VERIFY = {active = true, participationId = "verify-party"}}, contributionLedger = {}}
local run = {environment = {bossEncounters = {VERIFY = encounter}}}
for tick = 1, 20 do
    run = _MasterDataValueLogic:CopyValue(run)
    _SharedBossEncounterDomainLogic:AdvanceActiveCombats(run, 1)
end
state = run.environment.bossEncounters.VERIFY.runtime
local expiries = 0
for _, cue in ipairs(state.cues) do
    if cue.type == "SHIELD_EXPIRE" then expiries = expiries + 1 end
end
assert(state.units[1].shieldStacks ~= nil, "SHIELD_VERIFY_LIST_NOT_RESTORED")
assert(state.currentTick == 20, "SHIELD_VERIFY_CLOCK_STALLED")
assert(expiries == 1, "SHIELD_VERIFY_EXPIRY_COUNT")
log("SHIELD_SHARED_PASS tick=" .. tostring(state.currentTick)
    .. " restored=true expiryCount=" .. tostring(expiries))
