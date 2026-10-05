-- Detached catalog/encounter validation: no account state or persistent storage writes.
assert(_MonsterSkillCatalogLogic:EnsureLoaded())
assert(_SkillDefinitionCatalogLogic:EnsureLoaded())
assert(_DungeonContentRepositoryLogic:EnsureLoaded())
local gradeNames = {"LOW", "MID", "UP", "TOP"}
local skillGrades = {"COMMON", "RARE", "EPIC", "LEGENDARY"}
local themes = {"FOREST", "RUINS", "SNOW", "LAVA", "UNDERWATER"}
local ordinary, bosses, tierBosses = {}, {}, {}
local normalCount, eliteCount, bossCount, loadouts = 0, 0, 0, 0
for _, theme in ipairs(themes) do
    local previousElite = nil
    for grade, prefix in ipairs(gradeNames) do
        local id = "DUN_" .. prefix .. "_" .. theme
        local dungeon = _DungeonCatalogLogic:GetDungeon(id)
        assert(dungeon ~= nil, id)
        local normal = _DungeonContentRepositoryLogic:GetDungeonMonsterPool(id, "NORMAL")
        local elite = _DungeonContentRepositoryLogic:GetDungeonMonsterPool(id, "ELITE")
        local boss = _DungeonContentRepositoryLogic:GetDungeonMonsterPool(id, "BOSS")
        assert(#normal == 2 and #elite == 2 and #boss == 1, id)
        for _, entry in ipairs(normal) do
            ordinary[entry.monsterId] = true
            if previousElite ~= nil then assert(previousElite[entry.monsterId], id) end
            assert(_MonsterSkillCatalogLogic:Get("skill_monster_" .. entry.monsterId).grade == skillGrades[grade], id)
            normalCount = normalCount + 1
        end
        previousElite = {}
        for _, entry in ipairs(elite) do
            ordinary[entry.monsterId], previousElite[entry.monsterId] = true, true
            assert(_MonsterSkillCatalogLogic:Get("skill_monster_" .. entry.monsterId).grade == skillGrades[math.min(4, grade + 1)], id)
            eliteCount = eliteCount + 1
        end
        assert(not bosses[boss[1].monsterId], id)
        bosses[boss[1].monsterId] = true
        bossCount = bossCount + 1
        for _, role in ipairs({"NORMAL", "ELITE", "BOSS"}) do
            local encounter = _DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(id, role, 731 + grade,
                dungeon.gradeOrder, dungeon.themeId, "", false)
            assert(#encounter.monsters >= 1, id .. role)
            if role == "ELITE" then
                assert(#encounter.monsters == 2, id)
                for _, unit in ipairs(encounter.monsters) do assert(unit.elite == true, id) end
            elseif role == "NORMAL" then
                assert(#encounter.monsters >= 3 and #encounter.monsters <= 4, id)
                for _, unit in ipairs(encounter.monsters) do assert(unit.elite ~= true, id) end
            else
                assert(#encounter.monsters == 1, id)
                local run = {dungeonId=id, seed=8731}
                _BossSkillLoadoutPolicyLogic:ApplyToEncounter(encounter, "BOSS", run)
                local unit = encounter.monsters[1]
                assert(unit.bossExtraSkillId ~= unit.bookSkillId, id)
                assert(unit.bossExtraSkillId == _BossSkillLoadoutPolicyLogic:ResolveForRun(run), id)
                local own = _MonsterSkillCatalogLogic:Get(unit.bookSkillId)
                local extra = _MonsterSkillCatalogLogic:Get(unit.bossExtraSkillId)
                assert(own.grade == skillGrades[grade] and extra.grade == skillGrades[math.min(4,grade+1)], id)
                local built = _HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout(unit)
                assert(built ~= nil and #built.skills == 2, id)
                loadouts = loadouts + 1
            end
        end
        for _, role in ipairs({"HIDDEN_BOSS", "DIMENSIONAL_BOSS"}) do
            local entries = role == "HIDDEN_BOSS" and _DungeonContentRepositoryLogic:GetDungeonHiddenBossPool(id)
                or _DungeonContentRepositoryLogic:GetDungeonDimensionalBossPool(id)
            local mid = entries[1].monsterId
            tierBosses[mid] = true
            local owned = _MonsterSkillCatalogLogic:GetMonsterIds(mid)
            assert(#owned == 5, mid)
            for index, sid in ipairs(owned) do
                local rule = _MonsterSkillCatalogLogic:Get(sid)
                assert(rule.parameters.bossSkillOrder == index, sid)
                assert(rule.grade == (index == 5 and "ULTIMATE" or skillGrades[index]), sid)
            end
        end
    end
end
local function countKeys(t)
    local count = 0
    for _, _ in pairs(t) do count = count + 1 end
    return count
end
assert(countKeys(ordinary) == 50 and countKeys(bosses) == 20 and countKeys(tierBosses) == 9)
local ultimates = _SkillDefinitionCatalogLogic:GetSkillIdsByGrade("ULTIMATE")
assert(#ultimates == 9)
for _, id in ipairs(ultimates) do assert(tierBosses[_MonsterSkillCatalogLogic:Get(id).monsterId]) end
local previewCount = 0
for _, id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
    local rule = _MonsterSkillCatalogLogic:Get(id)
    assert(_MonsterSkillCatalogLogic:BuildMasteryPreview(rule, 10).description ~= "", id)
    previewCount = previewCount + 1
end
local uniqueCount = 0
for _, id in ipairs(_UniqueSkillEvolutionCatalogLogic:GetSkillIds()) do
    local entry = _UniqueSkillEvolutionCatalogLogic:Get(id, 1)
    assert((entry.generation_grade == "ULTIMATE") == (entry.stage == 5), id)
    if entry.stage == 5 then uniqueCount = uniqueCount + 1 end
end
assert(uniqueCount > 0, "Fourth-promotion unique capstones must be classified as ULTIMATE")
log("ROSTER79_RUNTIME_PASS ordinary=50 normalBosses=20 tierBosses=9 poolRows="
    .. tostring(normalCount+eliteCount+bossCount) .. " bossLoadouts=" .. tostring(loadouts)
    .. " monsterUltimates=9 previews=" .. tostring(previewCount) .. " uniqueCapstones=" .. tostring(uniqueCount))
