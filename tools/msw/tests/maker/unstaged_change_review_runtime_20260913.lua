-- Server-main Maker fixture; requires a loaded player with an existing REGULAR league season.
-- Temporarily substitutes League/ActiveRun in memory under account/readiness guards.
-- Uses DBManager's failed load gate to prevent storage, then restores original state.
local checks = 0
local function check(condition, label)
 if not condition then error("DE-REVIEW ASSERT " .. label) end
 checks = checks + 1
 log("DE-REVIEW PASS " .. label)
end
for _, kind in ipairs({"FARMING", "TREASURE_CHEST"}) do
 local projected = _PlayerRunStateClientProjectionSupportLogic:ProjectClientPendingActivity({
  kind=kind, activityToken="review-token", senseModifierBp=250,
  displayUnits={basisPointsPerPercent=100,minigameScoreMax=100,hidden=999},
  claimToken="private-claim", rewardSeed=987})
 check(projected.activityToken=="review-token" and projected.senseModifierBp==250
  and projected.displayUnits.minigameScoreMax==100 and projected.displayUnits.hidden==nil
  and projected.claimToken==nil and projected.rewardSeed==nil, "MINIGAME_PUBLIC_"..kind)
end
local original = {ok=true,code="OK",version=1,mutated=false,payloadJson="private-run-bytes",run={runId="public-id"}}
local response = _ManualExplorationApplicationLogic:Result(original)
local public = _HttpService:JSONDecode(response.payloadJson)
check(public.payloadJson==nil and public.run.runId=="public-id"
 and original.payloadJson=="private-run-bytes", "MANUAL_RESPONSE_PRIVATE_BYTES_REMOVED")
check(_SettlementLogic:ComputeCargoExperience({}, {}, {exitCause="ABANDON_RUN"})==0, "ABANDON_CHARACTER_XP_ZERO")
for _, owner in ipairs(_UserService.UserEntities.Values) do
 local league=owner:GetComponent("script.PlayerLeagueComponent")
 local runState=owner:GetComponent("script.PlayerRunStateComponent")
 local manager=owner:GetComponent("script.PlayerDBManagerComponent")
 local coordinator=owner:GetComponent("script.PlayerSaveCoordinatorComponent")
 local originalLeague=league.PayloadJson
 local originalRun=runState.PayloadJson
 local originalLoad=manager.LoadSucceeded
 local originalReady=manager.RequestReady
 local originalOperation=coordinator.OperationInProgress
 local generations=_MasterDataValueLogic:CopyValue(coordinator.DomainGenerations)
 local dataGeneration=coordinator.DataGeneration
 manager.RequestReady=false
 coordinator.OperationInProgress=true
 local executed, problem=pcall(function()
  local data=_HttpService:JSONDecode(originalLeague)
  local round=data.season.currentRound
  check(data.hasSeason==true and data.season.phase=="REGULAR", "LEAGUE_FIXTURE_READY")
  data.pendingMatch={active=true,progressMode="MANUAL",phase="REGULAR",roundIndex=round,
   dungeonId="review-dungeon",squadId="squad-league",memberIds={"review-1","review-2","review-3"},
   clientActionId="review-entry"}
  data.pendingSettlement={active=false}
  data.lastSettledRunId=""
  league:RestorePayload(_HttpService:JSONEncode(data))
  local claimed={state="CLAIMED",version=8,lastActionId="review-claim",
   run={state="CLAIMED",runId="review-complete",dungeonId="review-dungeon",squadId="squad-league",
    startActionId="review-entry-run",memberIds={"review-1","review-2","review-3"},
    settlementOutcome="SUCCESS",winner="PARTY",combat={rivalDefeatCount=0},
    settlement={state="COMPLETE",cargo={gold=0,explorationScore=60,walletRewards={expedition_token=3}}}}}
  local claimedBytes=_HttpService:JSONEncode(claimed)
  runState:RestorePayload(claimedBytes)
  -- DBManager's real load gate prevents ALL DataStorage calls in this synchronous fixture.
  manager.LoadSucceeded=false
  local result=_LeagueApplicationLogic:PreserveClaimedRunBeforeDispatch(owner)
  check(not result.ok and result.code=="SAVE_FAILED" and runState.PayloadJson==claimedBytes,
   "LEAGUE_SAVE_GATE_RETAINS_CLAIMED_RUN")
  local recovered=league:GetData()
  check(not recovered.pendingMatch.active and league:HasPendingSettlement(recovered)
   and recovered.season.currentRound==round+1, "LEAGUE_RECOVERED_ONCE_BEFORE_DISPATCH")
  local settlement=league:GetPendingSettlement()
  local score=settlement.playerScoreBreakdown
  check(score.resource==60*_LeagueCatalogLogic:GetRuleInteger("SCORE_RESOURCE_COEFFICIENT")
   and score.token==3*_LeagueCatalogLogic:GetRuleInteger("SCORE_TOKEN_COEFFICIENT"), "LEAGUE_STORED_CARGO_SCORE")
  local retry=_LeagueApplicationLogic:PreserveClaimedRunBeforeDispatch(owner)
  check(not retry.ok and retry.code=="SAVE_FAILED" and runState.PayloadJson==claimedBytes
   and league:GetData().season.currentRound==round+1, "LEAGUE_RETRY_NO_DOUBLE_SCORE")
 end)
 league:RestorePayload(originalLeague)
 runState:RestorePayload(originalRun)
 manager.LoadSucceeded=originalLoad
 manager.RequestReady=originalReady
 coordinator.OperationInProgress=originalOperation
 coordinator.DomainGenerations=generations
 coordinator.DataGeneration=dataGeneration
 check(league.PayloadJson==originalLeague and runState.PayloadJson==originalRun
  and manager.LoadSucceeded==originalLoad and manager.RequestReady==originalReady
  and coordinator.OperationInProgress==originalOperation, "PLAYER_STATE_RESTORED")
 if not executed then error(problem) end
 break
end
log("DE-REVIEW DONE checks="..tostring(checks).." storageCalls=0")
