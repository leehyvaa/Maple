-- Actual catalog encounter construction across all dungeon grades and boss tiers.
local dungeons = _DataService:GetTable("DungeonCatalogData")
local expected = {FOREST="POISON", LAVA="ICE", SNOW="FIRE", UNDERWATER="ELECTRIC", RUINS=""}
local count = 0
for row = 1, dungeons:GetRowCount() do
    local id = dungeons:GetCell(row, "dungeonId")
    local theme = dungeons:GetCell(row, "themeId")
    local grade = tonumber(dungeons:GetCell(row, "gradeOrder"))
    for _, kind in ipairs({"NORMAL", "ELITE", "BOSS", "HIDDEN_BOSS", "DIMENSIONAL_BOSS"}) do
        local encounter = _DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(id, kind, 731 + row, grade, theme, "", false)
        assert(#encounter.monsters > 0, id .. ":" .. kind .. ":empty")
        for _, monster in ipairs(encounter.monsters) do
            assert(monster.element == "" and next(monster.elementResistBp) == nil)
            for _, element in ipairs({"FIRE", "ICE", "ELECTRIC", "POISON"}) do
                local state = kind ~= "DIMENSIONAL_BOSS" and element == expected[theme] and "WEAK" or "NEUTRAL"
                assert(monster.elementDefense[element] == state, id .. ":" .. kind .. ":" .. element)
            end
        end
        count = count + 1
    end
    log("DE-THEME-ENCOUNTER PASS dungeon=" .. id .. " roles=5")
end
assert(count == 100)
log("DE-THEME-ENCOUNTER ALL_PASS encounters=" .. tostring(count))
