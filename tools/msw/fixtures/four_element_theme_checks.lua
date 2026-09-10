-- Detached catalog checks; no player data or replay writes.
local attacks = {FOREST="EARTH", LAVA="FIRE", SNOW="ICE", RUINS="", CANYON="WIND"}
local function checkEffect(effect, element)
    if not effect then return end
    if effect.kind == "DAMAGE" then
        assert(effect.element == element, "skill theme element")
        assert(effect.elementShareBp == (element ~= "" and _CombatRuntimeCatalogLogic:GetInteger("DUNGEON_THEME_ELEMENT_SHARE_BP") or 0))
    end
    checkEffect(effect.effect, element)
    for _, child in ipairs(effect.effects or {}) do checkEffect(child, element) end
end
local data = _DataService:GetTable("DungeonCatalogData")
for row=1,data:GetRowCount() do
    local id=data:GetCell(row,"dungeonId")
    local theme=data:GetCell(row,"themeId")
    local grade=tonumber(data:GetCell(row,"gradeOrder"))
    if theme == "CANYON" then
        local total, flying = 0, 0
        for _, entry in ipairs(_DungeonContentRepositoryLogic:GetDungeonMonsterPool(id,"NORMAL")) do
            total=total+entry.weight
            if entry.monsterId == "mon_stige" or entry.monsterId == "mon_blood_harp" then flying=flying+entry.weight end
        end
        assert(flying*10 == total*7, "canyon flying weight")
    end
    for _, kind in ipairs({"NORMAL","ELITE","BOSS","HIDDEN_BOSS","DIMENSIONAL_BOSS"}) do
        local encounter=_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(id,kind,998,grade,theme,"",false)
        for _, monster in ipairs(encounter.monsters) do
            local definition=_DungeonCombatCatalogLogic:MonsterDefinition(monster.monsterId)
            local bonus=(theme == "CANYON" and kind ~= "DIMENSIONAL_BOSS") and 500 or 0
            assert(monster.dodgeBp == math.min(_CombatRuntimeCatalogLogic:GetInteger("DAMAGE_DODGE_CAP_BP"),definition.dodgeBp+bonus), "dodge bonus")
            local basic=_HeadlessCombatLoadoutCatalogLogic:BuildMonsterBasicSkill(monster)
            if kind ~= "DIMENSIONAL_BOSS" then
                checkEffect(basic.effect,attacks[theme])
                for _, skill in ipairs(monster.skills) do checkEffect(skill.effect,attacks[theme]) end
            else
                assert(monster.attackElement == "" and monster.elementShareBp == 0, "dimension must not inherit theme")
                assert(basic.effect.element == string.upper(definition.basicAttack.element or ""), "dimension basic preserved")
            end
        end
    end
end
assert(_CombatFormulaLogic:GetElementResistanceBp({elementResistBp={ELECTRIC=2000}},"WIND") == 2000)
assert(_CombatFormulaLogic:GetElementResistanceBp({elementResistBp={POISON=3000}},"EARTH") == 3000)
assert(_CombatFormulaLogic:ReadElementValue({WIND=10,ELECTRIC=20},"WIND") == 10)
log("DE-FOUR-ELEMENT ALL_PASS attacks=true dodge=true flyingWeight70=true dimensionExcluded=true saveAliases=true")
