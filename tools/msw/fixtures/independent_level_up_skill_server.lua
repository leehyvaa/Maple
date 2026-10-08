-- Maker server_main: detached working copies only; no ReplaceData, save, wallet or inventory mutation.
local owner = nil
for _, user in ipairs(_UserService.UserEntities.Values) do owner = user break end
assert(isvalid(owner), "Player not ready")
local component = owner:GetComponent("script.CharacterDataComponent")
assert(component ~= nil, "Character data missing")
local source = component:CreateWorkingCopy()
assert(source ~= nil and source.characters[1] ~= nil, "Account load not ready")
local liveBefore = component.PayloadJson
local clone = function(value) return _HttpService:JSONDecode(_HttpService:JSONEncode(value)) end
local build = function()
    local ch = clone(source.characters[1])
    ch.characterId = "vrf-independent-member"
    ch.levelVersion, ch.level, ch.promotion = 2, 21, 2
    ch.skillSlots = {slot1="",slot2="",slot3="",slot4="",slot5=""}
    ch.skillSlotMetadata = {schemaVersion=1}
    ch.instructorId, ch.skillFailStreak = "vrf-teacher", 0
    ch.runLockId = ""
    ch.pendingLevelUps = {schemaVersion=1,count=1,offersById={schemaVersion=1,
        vrf={offerId="vrf",level=21,state="PENDING"}}}
    return ch
end
assert(_SkillGrowthRuleCatalogLogic:GetSystemNumber("OFFER_CANDIDATE_COUNT") == 1)
local generalOnly = build()
generalOnly.promotion, generalOnly.level, generalOnly.instructorId = 0, 3, ""
generalOnly.pendingLevelUps.offersById.vrf.level = 3
local one = _GrowthLogic:ResolvePendingOffer(generalOnly,{},"vrf","BALANCED",35)
assert(one.ok and #(one.result.generalSkillCandidates or {}) == 1)
assert(one.result.generalSkillId2 == "" and generalOnly.pendingLevelUps.count == 1)
log("[VRF] GROWTH_NATIVE_GENERAL_ONE_PASS")

local lifecycle = {instructors={ ["vrf-teacher"]={instructorId="vrf-teacher",grade="LEGEND",
    inheritedSkillId="unique_v2_vitality",inheritedSkillLevel=4,tendency="vit"}}}
local character, chosenSeed = nil, 0
local chance = _GrowthLogic:InheritedSkillChance("LEGEND",4)
for seed=1,10000 do
    if _GrowthLogic:Roll(seed+4,100) < 20 and _GrowthLogic:Roll(seed+5,10000) < chance then
        local candidate = build()
        local resolved = _GrowthLogic:ResolvePendingOffer(candidate,lifecycle,"vrf","BALANCED",seed)
        assert(resolved.ok, resolved.code)
        if candidate.pendingLevelUps.offersById["vrf:inherited"] ~= nil then
            character, chosenSeed = candidate, seed
            break
        end
    end
end
assert(character ~= nil,"No simultaneous successful seed")
local id = character.pendingLevelUps.offersById.vrf.result.generalSkillId
assert(character.pendingLevelUps.count == 2 and id ~= "")
local first = _GrowthChoiceLogic:ResolveSkillChoice(character,"vrf",id,"slot1",false)
assert(first.ok,first.code)
assert(character.pendingLevelUps.count == 1 and character.pendingLevelUps.offersById["vrf:inherited"].state == "SKILL_CHOICE")

local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor("Characters")
assert(descriptor ~= nil,"Characters codec descriptor missing")
local detached = clone(source)
detached.characters = {character}
local encoded = _PersistencePayloadCodecLogic:EncodePayload(_HttpService:JSONEncode(detached),descriptor)
assert(encoded.ok,encoded.code)
local decoded = _PersistencePayloadCodecLogic:DecodePayload(encoded.storedJson,descriptor)
assert(decoded.ok,decoded.code)
character = _HttpService:JSONDecode(decoded.logicalJson).characters[1]
character = _CharacterDomainLogic:NormalizeCharacter(character)
assert(character.pendingLevelUps.count == 1)
local duplicate = _GrowthChoiceLogic:ResolveSkillChoice(character,"vrf",id,"slot1",false)
assert(duplicate.ok and duplicate.duplicate and character.pendingLevelUps.count == 1)
local second = _GrowthChoiceLogic:ResolveSkillChoice(character,"vrf:inherited","unique_v2_vitality","slot3",false)
assert(second.ok,second.code)
assert(character.pendingLevelUps.count == 0 and character.skillSlots.slot1 == id and character.skillSlots.slot3 == "unique_v2_vitality")
log("[VRF] GROWTH_NATIVE_BOTH_PASS seed="..tostring(chosenSeed).." codec="..tostring(descriptor.codecId).." reload=true retry=true")

local declined = build()
declined.pendingLevelUps.offersById.vrf.state = "SKILL_CHOICE"
declined.pendingLevelUps.offersById.vrf.result = {generalSkillId="skill_monster_mon_slime",
    generalSkillId2="skill_monster_mon_green_mushroom",
    generalSkillCandidates={"skill_monster_mon_slime","skill_monster_mon_green_mushroom"},
    inheritedSkillId="unique_v2_vitality",inheritedSkillLevel=4,inheritedOriginInstructorId="vrf-teacher"}
assert(_SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(declined))
assert(#declined.pendingLevelUps.offersById.vrf.result.generalSkillCandidates == 2)
assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(declined))
local no = _GrowthChoiceLogic:RejectSkillChoice(declined,"vrf","skill_monster_mon_slime")
assert(no.ok and no.fragmentAmount == 0 and declined.pendingLevelUps.count == 1)
assert(_GrowthChoiceLogic:RejectSkillChoice(declined,"vrf","skill_monster_mon_slime").duplicate)
local inherited = _GrowthChoiceLogic:ResolveSkillChoice(declined,"vrf:inherited","unique_v2_vitality","slot3",false)
assert(inherited.ok,inherited.code)
assert(declined.pendingLevelUps.count == 0)
assert(component.PayloadJson == liveBefore,"Live account mutated by fixture")
log("[VRF] GROWTH_NATIVE_LEGACY_DECLINE_PASS alternativesPreserved=true teacherIndependent=true liveUntouched=true")
