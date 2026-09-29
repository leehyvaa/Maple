-- Stage3 IC-NATIVE Maker client driver (reusable probe).
-- Run with maker_execute_script context=client after replacing __LABEL__/__RSVER__/__SQVER__/__M1..3__.
-- Uses only the handlers real buttons call: RequestSetSquad/RequestStartRun RPCs, view:SendCommand,
-- _PlacementCombatPresenterLogic:StartPreparedBattle, _RewardSummaryUILogic:Confirm, _ExpeditionPresentationUILogic:OnResultClaim.
-- Do NOT drive ManualCommand/ClaimManual from a server_main script: *AndWait storage never resumes there and the script hangs.
-- Settlement screen name is RESULT; post-claim expedition level-up opens SKILL_CHOICE (_SkillChoiceUILogic:Close does not dismiss it).
-- Progress is kept in _UIScreenStateLogic._T.s3n so a later client script can read it even when the log was cleared:
--   local s=_UIScreenStateLogic._T.s3n; log("S3N STATE final="..tostring(s.final).." play="..tostring(s.playSeconds))
local LABEL = "__LABEL__"
local RSVER = __RSVER__
local SQVER = __SQVER__
local st0 = { label = LABEL, final = "RUNNING", sent = 0, starts = 0, confirms = 0, claims = 0 }
_UIScreenStateLogic._T.s3n = st0
local v0 = _ManualExplorationMapGraphPresenterLogic:GetRegisteredView("default")
local bridge = v0 and v0:GetBridge() or nil
if bridge == nil then st0.final = "NO_BRIDGE" log("S3N D " .. LABEL .. " NO_BRIDGE") return end
if SQVER >= 0 then
  _GameRequestBridgeCharacterLogic:RequestSetSquad(bridge, "squad-01", "__M1__", "__M2__", "__M3__", SQVER, "s3n-sq-" .. _UtilLogic:NewGuid())
  wait(4)
end
if RSVER >= 0 then
  _GameRequestBridgeExplorationLogic:RequestStartRun(bridge, RSVER, "s3n-start-" .. _UtilLogic:NewGuid(), "MANUAL", "DUN_LOW_FOREST", "squad-01")
  st0.startAt = _UtilLogic.ElapsedSeconds
  log("S3N D " .. LABEL .. " START_SENT t=" .. string.format("%.1f", st0.startAt))
  wait(5)
  _UIScreenStateLogic:Navigate("OPEN_MANUAL", "")
  wait(6)
end
-- RSVER < 0 continues an already running session. NOTE: any other client execute_script stops this one;
-- poll progress from server_main (or read _T.s3n only after the run ends).
local t0 = _UtilLogic.ElapsedSeconds
local visited, lastCmd, lastNode = {}, "", ""
local idle = 0
local claimAt = nil
for tick = 1, 1200 do
  wait(1)
  local v = _ManualExplorationMapGraphPresenterLogic:GetRegisteredView("default")
  local screen = tostring(_UIScreenStateLogic.CurrentScreen)
  local run = v and v.Run or nil
  local st = run and tostring(run.state) or "NIL"
  st0.lastScreen, st0.lastState, st0.tick = screen, st, tick
  if screen == "REWARD_SUMMARY" then
    _RewardSummaryUILogic:Confirm(); st0.confirms = st0.confirms + 1; wait(2)
  elseif screen == "RESULT" or screen == "SKILL_CHOICE" then
    if claimAt == nil then
      wait(3)
      if screen == "RESULT" then _ExpeditionPresentationUILogic:OnResultClaim() end
      st0.claims = st0.claims + 1; claimAt = tick; st0.claimAt = _UtilLogic.ElapsedSeconds
      log("S3N D " .. LABEL .. " CLAIM_CLICK state=" .. st .. " t=" .. string.format("%.1f", st0.claimAt))
    elseif tick - claimAt > 10 then
      st0.final = "RESULT_CLAIMED:" .. st; break
    end
  elseif v == nil or run == nil then
    idle = idle + 1
    if idle > 40 then st0.final = "NO_VIEW screen=" .. screen; break end
  elseif v.RequestPhase ~= "IDLE" then
  elseif st == "CLAIMED" or st == "NONE" then
    if claimAt ~= nil then st0.final = "DONE:" .. st; break end
    idle = idle + 1
    if idle > 60 then st0.final = "STUCK:" .. st .. " screen=" .. screen; break end
  elseif st == "FINISHED_UNCLAIMED" then
  elseif run.combatPreparation ~= nil then
    _PlacementCombatPresenterLogic:StartPreparedBattle(); st0.starts = st0.starts + 1; wait(2)
  elseif (run.pendingBattleId or "") ~= "" then
  else
    local m = v.Manual
    local p = m and m.parties and m.parties[m.playerPartyId] or nil
    if p ~= nil then
      local cmd, arg = nil, ""
      if p.deferredNodeFunction == true and p.deferredNodeReason == "NODE_FUNCTION_CHOICE" then cmd, arg = "NODE_FUNCTION_CHOICE", "USE"
      elseif p.pendingEncounter ~= nil and p.pendingEncounter.kind == "SQUAD" then cmd, arg = "ENCOUNTER_CHOICE", "ATTACK"
      elseif type(p.pendingActivity) == "table" and (p.pendingActivity.kind == "FARMING" or p.pendingActivity.kind == "TREASURE_CHEST") then
        cmd, arg = "MINIGAME_COMPLETE", tostring(p.pendingActivity.activityToken or "") .. ":" .. tostring(p.pendingActivity.miniGameKind) .. ":" .. tostring(_ExplorationRuleCatalogLogic:GetInteger("MINIGAME_SCORE_MAX"))
      elseif type(p.pendingActivity) == "table" and p.pendingActivity.kind == "EVENT" then
        cmd, arg = "EVENT_CHOICE", p.pendingActivity.isAltar == true and "PASS" or "CHOICE_1"
      else
        local cur = tostring(p.nodeId or "")
        if cur ~= "" then visited[cur] = true end
        local choices = {}
        for _, n in ipairs(m.moveTargets or {}) do table.insert(choices, tostring(n)) end
        table.sort(choices)
        local target = ""
        for _, n in ipairs(choices) do if visited[n] ~= true then target = n break end end
        if target == "" and #choices > 0 then target = choices[1] end
        cmd, arg = target ~= "" and "MOVE_PARTY" or "WAIT", target
        if p.bossEngaged == true then cmd, arg = "RESOLVE_BOSS_TICK", "" end
        if cmd == "MOVE_PARTY" and lastCmd == "MOVE_PARTY" and lastNode == cur then cmd, arg = "WAIT", "" end
        lastCmd, lastNode = cmd, cur
      end
      v:SendCommand(cmd, arg); st0.sent = st0.sent + 1; wait(2)
    end
  end
end
if st0.final == "RUNNING" then st0.final = "TIMEOUT" end
st0.playSeconds = _UtilLogic.ElapsedSeconds - t0
st0.endAt = _UtilLogic.ElapsedSeconds
log("S3N D " .. LABEL .. " END final=" .. st0.final .. " sent=" .. st0.sent .. " starts=" .. st0.starts .. " confirms=" .. st0.confirms
  .. " claims=" .. st0.claims .. " playSeconds=" .. string.format("%.1f", st0.playSeconds) .. " t=" .. string.format("%.1f", st0.endAt))
