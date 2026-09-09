local elements = { "FIRE", "ICE", "ELECTRIC", "POISON" }
for _, element in ipairs(elements) do
    local effect = { element = element, elementShareBp = 3000 }
    for _, oldState in ipairs({ "", "HALF", "IMMUNE" }) do
        local defender = { element = element, elementDefense = { [element] = oldState }, elementResistBp = { [element] = 5000 } }
        assert(_CombatFormulaLogic:ApplyElementResistance(100, effect, defender, {}, 10000, 0) == 85, element .. " old state")
        defender.elementResistBp[element] = 10000
        assert(_CombatFormulaLogic:ApplyElementResistance(100, effect, defender, {}, 10000, 0) == 73, element .. " cap")
    end
    local attacker = { elementAttackFlat = { [element] = 100 } }
    assert(_CombatFormulaLogic:ApplyElementResistance(100, effect, {}, attacker, 10000, 0) == 130, element .. " enhancement")
    local weak = { elementDefense = { [element] = "WEAK" } }
    assert(_CombatFormulaLogic:ApplyElementResistance(100, effect, weak, {}, 10000, 0) == 130, element .. " weakness")
end
for _, element in ipairs({ "LIGHT", "DARK", "NATURE", "WATER" }) do
    assert(_CombatFormulaLogic:ApplyElementResistance(100, { element = element }, { element = element }, {}, 10000, 0) == 100, element .. " unsupported")
end
log("DE-ELEMENT-ONLY ALL_PASS fourElements=true enhancement=true resistCap=true legacyIgnored=true themeWeakness=true")
