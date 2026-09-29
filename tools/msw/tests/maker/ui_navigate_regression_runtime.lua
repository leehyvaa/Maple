-- Maker client snippet: UI Navigate regression for the dependency-cycle plan (2026-09-27 P0/P3/P4).
-- Execute with maker_execute_script(context="client") while a Play Test is running and the product
-- home is idle. It only opens screens through _UIScreenStateLogic:Navigate (AGENTS.md runtime UI
-- rule) and never presses purchase/claim/commit buttons. Each action waits for the transition to be
-- idle, then records CurrentLayer/CurrentScreen. The whole result is one log line:
--   DE-NAVREG RESULT actions=<action=LAYER/SCREEN;...> unknown=<...> notIdle=<...>
-- Compare the multiset of STEP/RESULT entries between runs (log delivery order is not guaranteed);
-- in the same run also check normal logs for Error entries,
-- ROUTE_UNKNOWN, OWNER_INVARIANT_FAIL, ROOT_MISSING and TRANSITION_ROUTE_FAILED.
local function waitIdle(limit)
	local waited = 0
	wait(0.4)
	while waited < limit do
		if _UITransitionStatusLogic:IsIdle() then return true end
		wait(0.25)
		waited += 0.25
	end
	return false
end

local results, unknown, notIdle = {}, {}, {}
local function step(action, payload)
	local handlers = _UIScreenCoordinatorLogic.ActionHandlers or {}
	if handlers[action] == nil then table.insert(unknown, action) end
	_UIScreenStateLogic:Navigate(action, payload or "")
	local idle = waitIdle(12)
	if not idle then table.insert(notIdle, action) end
	local entry = action .. "=" .. tostring(_UIScreenStateLogic.CurrentLayer) .. "/" .. tostring(_UIScreenStateLogic.CurrentScreen)
	table.insert(results, entry)
	log("DE-NAVREG STEP " .. entry .. " idle=" .. tostring(idle))
end

local sequence = {
	{"OPEN_PRODUCT_HOME"}, {"OPEN_SETTINGS"}, {"OPEN_PRODUCT_HOME"}, {"OPEN_RUN_HISTORY"}, {"OPEN_CHAMPIONS"},
	{"OPEN_MANAGEMENT"}, {"MEMBER_DETAIL_FROM_SELECTION"}, {"APPEARANCE_FROM_SELECTION"}, {"CHARACTER_META_FROM_SELECTION"},
	{"OPEN_MANAGEMENT"}, {"OPEN_WAREHOUSE"}, {"OPEN_MAGIC_ENGRAVING"}, {"RETURN_MAGIC_ENGRAVING_PARENT"},
	{"OPEN_SHOP"}, {"OPEN_DUNGEON_EXPEDITION"}, {"OPEN_RULE_CODEX"}, {"OPEN_LIFECYCLE"}, {"OPEN_SCOUT"},
	{"OPEN_TRANSFER_MARKET"}, {"OPEN_MAILBOX"}, {"OPEN_SUPPORT"}, {"OPEN_SUPPORT_INBOX"}, {"OPEN_LIVEOPS"},
	{"OPEN_OBJECTIVES"}, {"OPEN_LEAGUE_ENTRY"}, {"OPEN_EXPEDITION_PROFILE"}, {"OPEN_OPERATIONS_ADMIN"},
	{"OPEN_SKILL_SHOWCASE"}, {"OPEN_MINIGAME_TEST"}, {"OPEN_COMBAT_REPORT"}, {"OPEN_AUTO"}, {"OPEN_MANUAL"},
	{"SHOW_BASE", "HOME"}, {"OPEN_PRODUCT_HOME"}, {"OPEN_MANAGEMENT"}, {"BACK"}, {"OPEN_PRODUCT_HOME"},
}
for _, item in ipairs(sequence) do
	local action = item[1]
	local selected = _ExpeditionMaintenanceUILogic.SelectedCharacterId or ""
	if action == "MEMBER_DETAIL_FROM_SELECTION" then
		if selected ~= "" then step("OPEN_MEMBER_DETAIL", _HttpService:JSONEncode({characterId = selected, tab = "OVERVIEW"})) end
	elseif action == "APPEARANCE_FROM_SELECTION" then
		if selected ~= "" then step("OPEN_APPEARANCE", selected) end
	elseif action == "CHARACTER_META_FROM_SELECTION" then
		if selected ~= "" then step("OPEN_CHARACTER_META", selected) end
	elseif action == "BACK" then
		_UIScreenDismissLogic:Back()
		local idle = waitIdle(12)
		local entry = "BACK=" .. tostring(_UIScreenStateLogic.CurrentLayer) .. "/" .. tostring(_UIScreenStateLogic.CurrentScreen)
		table.insert(results, entry)
		log("DE-NAVREG STEP " .. entry .. " idle=" .. tostring(idle))
	else
		step(action, item[2])
	end
end
-- JSONEncode rejects these string arrays in Maker (LEA-3001 UnknownType), so the RESULT line is a
-- plain `;`-joined list.
log("DE-NAVREG RESULT actions=" .. table.concat(results, ";") .. " unknown=" .. table.concat(unknown, ";")
	.. " notIdle=" .. table.concat(notIdle, ";"))
