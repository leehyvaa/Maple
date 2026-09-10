-- Detached state only: no player saves, rewards, or league records are written.
local pools = _DataService:GetTable("DungeonMonsterPoolData")
local count = 0
for row = 1, pools:GetRowCount() do
    if string.find(pools:GetCell(row, "dungeonId"), "UNDERWATER", 1, true)
        and pools:GetCell(row, "monsterRole") == "NORMAL" then
        assert(tonumber(pools:GetCell(row, "weight")) == 100, "flying preference remains")
        count = count + 1
    end
end
assert(count > 0, "canyon pools missing")
local terrain = _DataService:GetTable("ChampionsTerrainData")
local canyon = false
for row = 1, terrain:GetRowCount() do
    local theme = terrain:GetCell(row, "dungeonTheme")
    assert(theme ~= "UNDERWATER", "legacy league theme")
    if theme == "CANYON" then canyon = true end
end
assert(canyon, "canyon league terrain missing")
for _, theme in ipairs({"CANYON", "UNDERWATER"}) do
    local party = _HttpService:JSONDecode('{"supply":100,"snapshots":[],"underwaterPostCombatSupplyExemptions":1}')
    local r = _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party, theme, "COMBAT_END")
    assert(r.ok and party.supply == 100, "old save exemption lost")
    assert(party.underwaterPostCombatSupplyExemptions == nil and party.canyonPostCombatSupplyExemptions == 0)
    _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party, theme, "COMBAT_END")
    assert(party.supply == 95, "exemption consumed more than once")
    _DungeonEventLogic:SupportApplyCanonicalEncounterOp({}, party, {}, {count=1}, {}, "audit", 10000, "IGNORE_POST_COMBAT_SUPPLY_COST")
    assert(party.canyonPostCombatSupplyExemptions == 1, "camp did not grant charge")
    _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party, theme, "MOVE")
    assert(party.canyonPostCombatSupplyExemptions == 1, "movement consumed charge")
    _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party, "RUINS", "COMBAT_END")
    assert(party.canyonPostCombatSupplyExemptions == 1, "other theme consumed charge")
    party = _HttpService:JSONDecode('{"supply":95,"snapshots":[],"canyonPostCombatSupplyExemptions":1}')
    _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party, theme, "COMBAT_END")
    assert(party.supply == 95 and party.canyonPostCombatSupplyExemptions == 0, "new save charge lost")
end
log("DE-CANYON-AUDIT ALL_PASS equalWeights=true leagueTheme=true oldNewSaveDecode=true oneShotExemption=true")
