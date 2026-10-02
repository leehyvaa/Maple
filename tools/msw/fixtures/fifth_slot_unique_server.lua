-- Run in server_main. Existing operation serialization excludes autosave until the roster draft is restored.
log("DE-TEST FIFTH_SLOT_UNIQUE_START")
local owner = nil
for _, candidate in pairs(_UserService.UserEntities.Values) do owner = candidate break end
assert(isvalid(owner), "player required")
---@type CharacterDataComponent
local characters = owner:GetComponent("script.CharacterDataComponent")
assert(isvalid(characters), "character aggregate required")
---@type PlayerSaveCoordinatorComponent
local coordinator = owner:GetComponent("script.PlayerSaveCoordinatorComponent")
assert(isvalid(coordinator), "save coordinator required")
local outcome = coordinator:RunAccountOperation("FIFTH_SLOT_UNIQUE_FIXTURE", false, function()
local original = characters.PayloadJson
assert(original ~= "", "loaded roster required")
local ok, failure = pcall(function()
    local data = _HttpService:JSONDecode(original)
    local ch = data.characters[1]
    assert(ch ~= nil, "character required")
    ch.promotion, ch.uniqueSkillLevel = 4, 5
    ch.runLockId, ch.retired = "", false
    ch.uniqueSkillId, ch.equippedUniqueSkillId = "unique_v2_vitality_s1", "unique_v2_vitality_s1"
    ch.uniqueSkillsByStage = {stage1="unique_v2_vitality_s1",stage2="unique_v2_vitality_s2",
        stage3="unique_v2_vitality_s3",stage4="unique_v2_vitality_s4",stage5="unique_v2_vitality_s5"}
    ch.skillSlots = {slot1="",slot2="",slot3="",slot4="",slot5="unique_v2_vitality_s2"}
    ch.skillSlotMetadata = {schemaVersion=1,slot5={skillId="unique_v2_vitality_s2",source="OWNED_UNIQUE",masteryLevel=3,masteryExp=20}}
    data.lastActionId = ""
    characters:RestorePayload(_HttpService:JSONEncode(data))
    local r = characters:EquipFifthSlotUniqueSkill(ch.characterId,"unique_v2_vitality_s5",data.dataVersion,"fixture-fifth-a",false)
    assert(r.ok and r.mutated, "free fifth-slot selection failed")
    local draft = characters:CreateWorkingCopy()
    ch = draft.characters[1]
    assert(ch.skillSlotMetadata.slot5.masteryLevel==1 and ch.skillSlotMetadata.slot5.masteryExp==0, "mastery reset")
    assert(_CharacterDomainLogic:PreflightCharacterSkills(ch).ok, "save preflight")
    local snapshot = _CharacterDataSupportLogic:BuildCombatantSnapshotCore(ch,{},
        _CharacterDataSupportLogic:BuildCombatSkillSlotContext(ch),10000)
    local frozen = _AsyncSnapshotLogic:ProjectPublicCombatant(snapshot,1)
    assert(frozen.ownedSlotUniqueSkillIds[1]=="unique_v2_vitality_s5", "frozen identity")
    local unit = {team="PARTY",hp=1000,maxHp=1000,uniqueSkillId=snapshot.uniqueSkillId,uniqueSkillLevel=snapshot.uniqueSkillLevel,
        inheritedUniqueSkillIds=snapshot.inheritedUniqueSkillIds,ownedSlotUniqueSkillIds=snapshot.ownedSlotUniqueSkillIds,
        skillMastery=snapshot.skillMastery}
    assert(_UniqueSkillEvolutionCombatLogic:Initialize(unit), "combat initialize")
    assert(#unit.evolutions==2 and unit.evolutions[2].rule.stage==5 and unit.maxMp==3, "stage five/shared mana")
    assert(not characters:EquipFifthSlotUniqueSkill(ch.characterId,"unique_v2_vitality_s5",data.dataVersion,"fixture-fifth-a",false).mutated,"retry")
    assert(not characters:EquipFifthSlotUniqueSkill(ch.characterId,"unique_v2_vitality_s5",r.version,"fixture-fifth-same",false).mutated,"same skill")
    assert(characters:EquipUniqueSkill(ch.characterId,"unique_v2_vitality_s5",r.version,"fixture-native-duplicate",false).code=="SKILL_DUPLICATE","native duplicate")
    assert(characters:EquipFifthSlotUniqueSkill(ch.characterId,"unique_v2_frost_s2",r.version,"fixture-unowned",false).code=="UNIQUE_SKILL_INVALID","ownership")
    log("DE-TEST FIFTH_SLOT_UNIQUE_PASS reset=true samePreserved=true retry=true owned=true frozenStage=5 states=2 sharedMaxMp=3")
end)
characters:RestorePayload(original)
assert(characters.PayloadJson==original, "roster restoration")
log("DE-TEST FIFTH_SLOT_UNIQUE_RESTORED directStorageCalls=0")
return {ok=ok,code=tostring(failure)}
end)
assert(outcome.ok, tostring(outcome.code))
