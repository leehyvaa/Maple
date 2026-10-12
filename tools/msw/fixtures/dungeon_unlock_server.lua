-- Maker server_main probe (progressive dungeon unlock, 2026-10-11): detached copies only. It reads the live
-- catalog and rule data, runs the record helper and start gate on a detached resource copy, and never calls
-- DataStorage, a save coordinator or any player component.
-- Expected normal logs:
--   [VRF] DE-UNLOCK START_REJECTED dungeon=DUN_LOW_SNOW            (before the clear)
--   [VRF] DE-UNLOCK RECORD dungeon=DUN_LOW_FOREST bp=3000          (once; the repeat is ALREADY_RECORDED)
--   [VRF] DE-UNLOCK START_REJECTED dungeon=DUN_LOW_LAVA            (no skipping ahead)
--   UNLOCKFIX_SERVER order=20 first=DUN_LOW_FOREST second=DUN_LOW_SNOW threshold=3000
--   UNLOCKFIX_SERVER_DONE reason=PASS
local policy = _DungeonUnlockPolicyLogic
local support = _SettlementRewardSupportLogic
local order = policy:GetServerChainOrder()
local threshold = _ExplorationRuleCatalogLogic:GetInteger("DUNGEON_UNLOCK_BOSS_CONTRIBUTION_BP")
log("UNLOCKFIX_SERVER order=" .. tostring(#order) .. " first=" .. tostring(order[1]) .. " second=" .. tostring(order[2])
    .. " threshold=" .. tostring(threshold))
local function run(state, displayBp, extra)
    extra = extra or {}
    return { dungeonId = order[1], rewardMode = extra.rewardMode or "STANDARD", squadId = extra.squadId or "UNLOCKFIX_SQUAD",
        manual = { playerPartyId = "P1", rules = { bossCombatMode = "SHARED_INCREMENTAL_V1" },
            parties = { P1 = { state = state, bossContributionForfeited = extra.forfeited == true } },
            environment = { bossEncounters = { main = { bossKind = "MAIN", state = "DEFEATED",
                settlementReceipt = { bossInstanceId = "main", bossKind = "MAIN",
                    rows = { { partyId = "P1", displayBp = displayBp, eligible = true } } } } } } } }
end
-- Detached representative resource copy (no field except the ones this probe reads/writes).
local data = { schemaVersion = 4, dataVersion = 1, gold = 5,
    dungeonProgress = { schemaVersion = 1, bossClears = { schemaVersion = 1 } } }
local function fail(reason) log("UNLOCKFIX_SERVER_DONE reason=" .. reason) end
local checks = {
    { run("FINISHED_PORT", threshold - 1), "CONTRIBUTION_LOW" },
    { run("FINISHED_ESCAPE", threshold), "NOT_ESCAPED" },
    { run("FINISHED_PORT", threshold, { forfeited = true }), "FORFEITED" },
    { run("FINISHED_PORT", threshold, { squadId = _SquadRuleCatalogLogic:GetLeagueSquadId() }), "LEAGUE_EXCLUDED" },
}
for index, check in ipairs(checks) do
    local result = support:SupportRecordDungeonBossClearOnce(data, check[1])
    if result.mutated or result.code ~= check[2] then return fail("CASE_" .. index .. "_" .. tostring(result.code)) end
end
if data.dataVersion ~= 1 then return fail("NON_QUALIFYING_MUTATED") end
if policy:EvaluateStartGate(order[2], "UNLOCKFIX_SQUAD", data).code ~= "DUNGEON_LOCKED" then return fail("GATE_OPEN_EARLY") end
local recorded = support:SupportRecordDungeonBossClearOnce(data, run("FINISHED_PORT", threshold))
if not recorded.mutated then return fail("RECORD_" .. tostring(recorded.code)) end
local repeated = support:SupportRecordDungeonBossClearOnce(data, run("FINISHED_PORT", threshold))
if repeated.code ~= "ALREADY_RECORDED" or data.dataVersion ~= 2 then return fail("NOT_IDEMPOTENT") end
local cold = _HttpService:JSONDecode(_HttpService:JSONEncode(data))
if not policy:EvaluateStartGate(order[2], "UNLOCKFIX_SQUAD", cold).ok then return fail("GATE_STILL_LOCKED") end
if policy:EvaluateStartGate(order[3], "UNLOCKFIX_SQUAD", cold).code ~= "DUNGEON_LOCKED" then return fail("SKIPPED_AHEAD") end
local snapshot = policy:BuildClientUnlockSnapshot(cold)
if snapshot.unlockedCount ~= 2 then return fail("SNAPSHOT_" .. tostring(snapshot.unlockedCount)) end
log("UNLOCKFIX_SERVER_DONE reason=PASS")
