-- Maker server_main, detached encounter tables; no account or replay writes.
local function checkTheme(theme, weak)
    local elements = {"FIRE", "ICE", "WIND", "EARTH"}
    for _, kind in ipairs({"NORMAL", "ELITE", "BOSS", "HIDDEN_BOSS", "DIMENSIONAL_BOSS"}) do
        local defense = _DungeonCombatCatalogLogic:BuildThemeElementDefense(theme, kind)
        for _, element in ipairs(elements) do
            local expected = kind ~= "DIMENSIONAL_BOSS" and element == weak and "WEAK" or "NEUTRAL"
            assert(defense[element] == expected, theme .. ":" .. kind .. ":" .. element)
        end
        -- Deliberately conflicting legacy fields must not create resistance or a second multiplier.
        local spec = {id="M01", monsterId="legacy-test", maxHp=1000, attack=10, element="FIRE",
            elementResistBp={FIRE=9000, ICE=9000, WIND=9000, EARTH=9000},
            elementDefense={FIRE="IMMUNE"}, skills={}}
        local units = {}
        _HeadlessCombatUnitTargetLogic:AppendMonsterUnits(units,
            {kind=kind, themeId=theme, monsters={spec}}, kind, 1000, 1000, 10000)
        local unit = units[1]
        assert(unit ~= nil and unit.element == "" and next(unit.elementResistBp) == nil)
        for _, element in ipairs(elements) do
            local effect = {element=element, elementShareBp=10000}
            local expected = kind ~= "DIMENSIONAL_BOSS" and element == weak and 200 or 100
            assert(_CombatFormulaLogic:ApplyElementResistance(100, effect, unit, {}, 10000, 0) == expected)
            effect.elementShareBp = 3000
            assert(_CombatFormulaLogic:ApplyElementResistance(100, effect, unit, {}, 10000, 0) == (expected == 200 and 130 or 100))
        end
        assert(spec.elementResistBp.FIRE == 9000 and spec.elementDefense.FIRE == "IMMUNE")
    end
    log("DE-THEME-WEAKNESS PASS theme=" .. theme .. " weak=" .. weak .. " roles=5 elements=4 legacyOverride=true partialDamage=true")
end
assert(_DungeonContentRepositoryLogic:EnsureLoaded())
assert(_CombatRuntimeCatalogLogic:EnsureLoaded())
assert(_CombatSpatialCatalogLogic:EnsureLoaded())
assert(_CombatDefinitionRepositoryLogic:EnsureLoaded())
checkTheme("FOREST", "WIND")
checkTheme("LAVA", "ICE")
checkTheme("SNOW", "FIRE")
checkTheme("CANYON", "EARTH")
checkTheme("UNDERWATER", "EARTH")
checkTheme("RUINS", "")
assert(_DungeonCombatCatalogLogic:BuildThemeElementDefense("VOLCANO", "NORMAL").ICE == "WEAK")
assert(_DungeonCombatCatalogLogic:BuildThemeElementDefense("GLACIER", "BOSS").FIRE == "WEAK")
local dimension = _DungeonCombatCatalogLogic:BuildThemeElementDefense("", "DIMENSIONAL_BOSS")
assert(dimension.FIRE == "NEUTRAL" and dimension.ICE == "NEUTRAL")
log("DE-THEME-WEAKNESS ALL_PASS aliases=true dimensionWithoutThemeNeutral=true")
