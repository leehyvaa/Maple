-- League season-end presentation probe (client, presentation only). Starts the settlement flow with a synthetic
-- final-round settlement (no server request: the ACK is simulated by calling the post-ACK path directly), and a
-- watcher logs every change of the screens that take part, so gaps (no settlement screen visible before the next
-- screen) and double owners show up in the log. Set OUTCOME / TIER below.
-- Lines: LSEP START / STATE t=<sec> screen=<CurrentScreen> idle=<bool> m=<stage1> s=<stage2> p=<reward popup>
-- c=<tier change card> e=<league entry> h=<HQ> / LSEP DONE. Drive the steps with the snippets at the bottom.
local OUTCOME, TIER, NEXT_TIER, PLAYER_RANK = "PROMOTED_DIRECT", "BRONZE", "SILVER", 2
local function rootEnabled(path)
  local e = _EntityService:GetEntityByPath(path)
  return isvalid(e) and e.Enable == true and e.EnabledInHierarchy == true
end
local rows, entries = {}, {}
for i = 1, 12 do
  local isPlayer = i == PLAYER_RANK
  local before = i == PLAYER_RANK and PLAYER_RANK + 1 or (i == PLAYER_RANK + 1 and PLAYER_RANK or i)
  table.insert(rows, { teamIndex = i, teamId = "P" .. i, teamNameId = "", displayName = isPlayer and "PROBE" or ("TEAM " .. i),
    emblemId = "", isPlayer = isPlayer, beforeRank = before, afterRank = i, rankDelta = before - i,
    beforePoints = 230 - i * 12, afterPoints = 240 - i * 12, gainedPoints = 10, beforePerformance = 90000 - i * 3000,
    afterPerformance = 99000 - i * 3000, gainedPerformance = 9000, matchGroup = i <= 6 and "PLAYER" or "OTHER", matchPlacement = 1 })
  if i <= 6 then
    table.insert(entries, { teamIndex = i, teamId = "P" .. i, teamNameId = "", displayName = isPlayer and "PROBE" or ("TEAM " .. i),
      emblemId = "", isPlayer = isPlayer, placement = i, score = 12000 - i * 1000, gainedPoints = 11 - i })
  end
end
local settlement = { available = true, schemaVersion = 1, settlementId = "probe-season-end", seasonIndex = 1, tierId = TIER,
  phase = "REGULAR", roundIndex = 30, postSettlementPhase = "COMPLETE", playerEntries = entries, otherEntries = {},
  transitionRows = rows, playerSummary = { placement = 1, score = 11000, gainedPoints = 10, beforeRank = PLAYER_RANK + 1,
    afterRank = PLAYER_RANK, rankDelta = 1, scoreBreakdown = { base = 8000, resource = 2000, token = 0, rivalDefeat = 1000, bossBonus = 0, total = 11000 } },
  standingsTransition = { available = true, promoteDirectRank = 2, playoffFromRank = 0, playoffToRank = 0, relegateFromRank = 11,
    hasRelegation = TIER ~= "BRONZE" },
  outcome = { available = true, classification = OUTCOME, rank = PLAYER_RANK, playoffRank = 0, nextTierId = NEXT_TIER },
  seasonReward = { available = true, tierId = TIER, rank = PLAYER_RANK, items = {
    { itemId = "engraving_refine_stone_free", amount = 1, iconRuid = "", labelKey = "" },
    { itemId = "expedition_token", amount = 45, iconRuid = "", labelKey = "" } } },
  playoffBoard = { available = false, variant = "", rows = {} }, rewardChest = { available = false } }
local last, started = "", _UtilLogic.ElapsedSeconds
local ticks = 0
local watcher = 0
watcher = _TimerService:SetTimerRepeat(function()
  ticks = ticks + 1
  local state = "screen=" .. tostring(_UIScreenStateLogic.CurrentScreen) .. " idle=" .. tostring(_UITransitionStatusLogic:IsIdle())
    .. " m=" .. tostring(rootEnabled("/ui/LeagueMatchSettlementUI/ScreenRoot"))
    .. " s=" .. tostring(rootEnabled("/ui/LeagueStandingsTransitionUI/ScreenRoot"))
    .. " p=" .. tostring(rootEnabled("/ui/LeagueStandingsTransitionUI/ScreenRoot/SeasonRewardPopup"))
    .. " c=" .. tostring(rootEnabled("/ui/LeagueStandingsTransitionUI/ScreenRoot/TierChangeCard"))
    .. " e=" .. tostring(rootEnabled("/ui/LeagueEntryUI/ScreenRoot"))
    .. " h=" .. tostring(rootEnabled("/ui/HeadquartersUI/ScreenRoot"))
  if state ~= last then
    last = state
    log(string.format("LSEP STATE t=%.2f %s", _UtilLogic.ElapsedSeconds - started, state))
  end
  if ticks > 2400 then _TimerService:ClearTimer(watcher) log("LSEP DONE") end
end, 0.05)
log("LSEP START outcome=" .. OUTCOME .. " tier=" .. TIER)
_LeagueSettlementFlowLogic:TryStartSettlementFlowWithReturn({ settlement = settlement }, nil, "OPEN_LEAGUE_ENTRY")
-- Step snippets (run each as its own maker_execute_script, checking maker_logs between them):
--   _LeagueMatchSettlementUILogic:OnNextButtonClicked()                         -- stage 1 -> standings
--   _LeagueStandingsTransitionUILogic:OnActionButtonClicked()                   -- skip / (after anim) would send the ACK
--   Simulated ACK success instead of the real request:
--     local f = _LeagueSettlementFlowLogic  f.ActiveFlow = nil  f.PresentingReward = true
--     f:PresentSeasonRewards("STAGE2", { { kind = "SEASON", tierId = "BRONZE", rank = 2,
--       items = { { itemId = "expedition_token", amount = 45, iconRuid = "", labelKey = "" } } } },
--       function() f:FinishAcknowledgedFlow("probe-season-end", nil, "OPEN_LEAGUE_ENTRY") end)
--   _LeagueStandingsTransitionUILogic:OnSeasonRewardConfirmClicked()            -- reward popup confirm -> tier card
--   _LeagueStandingsTransitionUILogic:OnTierChangeConfirmClicked()              -- tier card confirm -> return route
-- Expected: s stays true (no blank frame) until the return route's TRANSITION_DONE; DE-LEAGUE STANDINGS_ANIM_START
-- logs after the stage-2 TRANSITION_DONE; SEASON_VERDICT_SHOWN / TIER_CHANGE_CARD_OPEN name the outcome.
