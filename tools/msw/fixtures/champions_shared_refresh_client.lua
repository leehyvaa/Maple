-- Maker-only UI request ownership check. Enter with Navigate("OPEN_CHAMPIONS", "") first,
-- confirm TRANSITION_DONE in normal logs, then run this after the initial GetSeason response.
assert(not Environment:IsPublishedPlay(), "Maker-only fixture")
local view = _HeadquartersUILogic
assert(_UIScreenStateLogic.CurrentLayer == "MODAL"
    and _UIScreenStateLogic.CurrentScreen == "PRODUCT_HOME" and view.CurrentScreen == "CHAMPIONS", "wrong screen owner")
local season = view:GetSeason()
assert(season ~= nil and season.seasonId ~= nil, "wait for season read")
assert(not view:NeedsSeasonRefresh(), "wait for outstanding request")
-- This only simulates a lost CLIENT acknowledgement. It does not send a queue/submit command.
assert(view:BeginChampionsMutation("JoinChampionsQueue", "verify-client-ack"), "pending command")
assert(not view:BeginChampionsMutation("JoinChampionsQueue", "verify-duplicate"), "duplicate command accepted")
view._T.championsMutationStartedAt.JoinChampionsQueue = _UtilLogic.ElapsedSeconds
    - _UIPresentationRuleCatalogLogic:GetNumber("CHAMPIONS_READ_TIMEOUT_SECONDS") - 1
view._T.championsReadAt = nil
_ChampionsSeasonRefreshLogic:InvalidateSeason(season.seasonId)
_ChampionsSeasonRefreshLogic:Tick()
assert(view._T.hqMutationIds.JoinChampionsQueue == nil, "expired command still blocks")
assert(view._T.hqReadIds.GetSeason ~= nil, "reconciliation read not issued")
assert(view:NeedsSeasonRefresh(), "pending read was prematurely accepted")
log("DE-CHAMPIONS VERIFY_ACK_TIMEOUT duplicateBlocked=true commandRetired=true readOnly=true")
-- After normal logs show GetSeason completion, inspect NeedsSeasonRefresh again: it must be false.
