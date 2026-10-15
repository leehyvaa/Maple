-- Maker server_main after account load: one-shot callback avoids slow direct-script stepping.
-- Detached state only; the callback clears automatically and the final RESULT must be checked in logs.
local timer = _TimerService:SetTimerOnce(function()
local ok, err = pcall(function()
log("[VRF] INHERITANCE_ONLY_BEGIN_TIMER")
local owner = nil
for _, user in ipairs(_UserService.UserEntities.Values) do owner = user break end
assert(isvalid(owner), "Player not ready")
local component = owner:GetComponent("script.CharacterDataComponent")
assert(component ~= nil, "Character data missing")
local source = component:CreateWorkingCopy()
assert(source ~= nil and source.characters[1] ~= nil, "Account load not ready")
local liveBefore = component.PayloadJson
local clone = function(value) return _SkillCatalogCodecLogic:CopyValue(value) end
local build = function(promotion, level, streak)
    local ch = clone(source.characters[1])
    ch.characterId = "vrf-inheritance-member"
    ch.levelVersion, ch.level, ch.promotion = 2, level or 21, promotion or 2
    ch.stats = {str=10,agi=10,int=10,vit=10,sense=10,luck=10}
    ch.ability, ch.potential = 60, 120
    ch.skillSlots = {slot1="",slot2="",slot3="",slot4="",slot5=""}
    ch.skillSlotMetadata = {schemaVersion=1}
    ch.instructorId, ch.skillFailStreak = "", streak or 0
    ch.runLockId, ch.retired = "", false
    ch.pendingLevelUps = {schemaVersion=1,count=1,offersById={schemaVersion=1,
        vrf={offerId="vrf",level=ch.level,state="PENDING"}}}
    return ch
end
local noTeacherCases = 0
for _, pair in ipairs({{0,2},{0,3},{0,10},{1,11},{1,20},{2,21},{2,30},{3,31},{3,40},{4,41},{4,50}}) do
    for _, streak in ipairs({0,2,3,100}) do
        local ch = build(pair[1],pair[2],streak)
        local r = _GrowthLogic:ResolvePendingOffer(ch,{},"vrf","BALANCED",pair[2]*97+streak)
        assert(r.ok and r.offer.state == "RESOLVED" and ch.pendingLevelUps.count == 0)
        assert((r.result.generalSkillId or "") == "" and (r.result.generalSkillId2 or "") == "")
        assert(#(r.result.generalSkillCandidates or {}) == 0 and (r.result.inheritedSkillId or "") == "")
        assert(ch.skillFailStreak == streak and ch.ability > 60)
        noTeacherCases = noTeacherCases + 1
    end
end
log("[VRF] INHERITANCE_ONLY_NO_TEACHER_PASS cases="..tostring(noTeacherCases).." lv3Guarantee=false pity=false stats=true")

local lifecycle = {instructors={teacher={instructorId="teacher",grade="LEGEND",
    inheritedSkillId="unique_v2_vitality",inheritedSkillLevel=4,tendency="vit"}}}
local salt = _SkillGrowthRuleCatalogLogic:GetSystemNumber("INHERITED_SKILL_SEED_SALT")
local scale = _SkillGrowthRuleCatalogLogic:GetSystemNumber("PROBABILITY_BP_SCALE")
local chance = _GrowthLogic:InheritedSkillChance("LEGEND",4)
assert(chance > 0 and chance < scale, "Teacher chance catalog missing")
local hitSeed, missSeed = nil, nil
for seed=1,10000 do
    if _GrowthLogic:Roll(seed+salt,scale) < chance then hitSeed = hitSeed or seed
    else missSeed = missSeed or seed end
    if hitSeed ~= nil and missSeed ~= nil then break end
end
assert(hitSeed ~= nil and missSeed ~= nil)
local taught = build()
taught.instructorId = "teacher"
local success = _GrowthLogic:ResolvePendingOffer(taught,lifecycle,"vrf","BALANCED",hitSeed)
assert(success.ok and success.offer.state == "SKILL_CHOICE" and taught.pendingLevelUps.count == 1)
assert(success.result.inheritedSkillId == "unique_v2_vitality" and success.result.inheritedSkillLevel == 4)
assert(success.offer.skillAcquisitionSource == "INHERITED" and taught.pendingLevelUps.offersById["vrf:inherited"] == nil)
assert((success.result.generalSkillId or "") == "" and #(success.result.generalSkillCandidates or {}) == 0)
local missed = build()
missed.instructorId = "teacher"
local failure = _GrowthLogic:ResolvePendingOffer(missed,lifecycle,"vrf","BALANCED",missSeed)
assert(failure.ok and failure.offer.state == "RESOLVED" and missed.pendingLevelUps.count == 0)
local boosted = build()
boosted.instructorId = "teacher"
local boostedResult = _GrowthLogic:ResolvePendingOfferWithInheritanceBonus(boosted,lifecycle,"vrf","BALANCED",missSeed,scale)
assert(boostedResult.ok and boostedResult.result.requiresSkillChoice and boostedResult.result.inheritanceBoosterApplied)
log("[VRF] INHERITANCE_ONLY_TEACHER_PASS success=true failure=true booster=true chanceBp="..tostring(chance))

local preview = {characterId=taught.characterId,displayName="VRF",level=taught.level,promotion=taught.promotion,
    stats=clone(taught.stats),skillSlots=clone(taught.skillSlots),skillSlotMetadata={schemaVersion=1},
    pendingLevelUps=clone(taught.pendingLevelUps)}
log("[VRF] INHERITANCE_ONLY_UI_DTO ".._HttpService:JSONEncode(preview))
local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor("Characters")
assert(descriptor ~= nil,"Characters descriptor missing")
local roundTrip = function(data, oldCodec)
    local raw = _HttpService:JSONEncode(data)
    local encoded = oldCodec and _PersistenceTextKeyCodecLogic:EncodePayload(raw,
        {codecId=oldCodec,schemaVersion=descriptor.schemaVersion}) or _PersistencePayloadCodecLogic:EncodePayload(raw,descriptor)
    assert(encoded.ok,encoded.code)
    local decoded = _PersistencePayloadCodecLogic:DecodePayload(encoded.storedJson,descriptor)
    assert(decoded.ok,decoded.code)
    return _HttpService:JSONDecode(decoded.logicalJson)
end
local current = roundTrip({schemaVersion=2,dataVersion=31,characters={taught},
    appliedOps={schemaVersion=1,paidReceipt=true}})
taught = _CharacterDomainLogic:NormalizeCharacter(current.characters[1])
assert(taught.pendingLevelUps.count == 1 and taught.pendingLevelUps.offersById.vrf.skillAcquisitionSource == "INHERITED")
local abilityBefore = taught.ability
assert(_GrowthLogic:ResolvePendingOffer(taught,lifecycle,"vrf","BALANCED",missSeed).duplicate)
assert(taught.ability == abilityBefore and current.appliedOps.paidReceipt)
local equipped = _GrowthChoiceLogic:ResolveSkillChoice(taught,"vrf","unique_v2_vitality","slot3",false)
assert(equipped.ok,equipped.code)
assert(taught.pendingLevelUps.count == 0 and taught.skillSlots.slot3 == "unique_v2_vitality")
assert(taught.skillSlotMetadata.slot3.source == "INHERITED" and taught.skillSlotMetadata.slot3.inheritedLevel == 4)
assert(_GrowthChoiceLogic:ResolveSkillChoice(taught,"vrf","unique_v2_vitality","slot3",false).duplicate)
log("[VRF] INHERITANCE_ONLY_EQUIP_RELOAD_PASS codec="..descriptor.codecId.." savedOffer=true retry=true metadata=true")

local legacyCases = 0
for _, schema in ipairs({1,2}) do
    for _, codec in ipairs({"CHARACTERS_TEXT_KEYS_2","CHARACTERS_TEXT_KEYS_3"}) do
        local ch = build()
        ch.pendingLevelUps.offersById.vrf.state = "SKILL_CHOICE"
        ch.pendingLevelUps.offersById.vrf.result = {generalSkillId="skill_monster_mon_slime",
            generalSkillId2="skill_monster_mon_green_mushroom",
            generalSkillCandidates={"skill_monster_mon_slime","skill_monster_mon_green_mushroom"},
            inheritedSkillId="unique_v2_vitality",inheritedSkillLevel=4,inheritedOriginInstructorId="old-teacher",
            requiresSkillChoice=true,unlockedSlotCount=3,gainedStats={"str","vit"}}
        ch.pendingLevelUps.offersById.done = {offerId="done",level=20,state="RESOLVED",
            result={generalSkillId="skill_guard",selectedSkillId="skill_guard"}}
        local data = roundTrip({schemaVersion=schema,dataVersion=31,characters={ch},
            appliedOps={schemaVersion=1,paidReceipt=true},
            pendingJobs={training={state="RUNNING",completeAtUtcMs=2000000}}},codec)
        ch = _CharacterDomainLogic:NormalizeCharacter(data.characters[1])
        local offers = ch.pendingLevelUps.offersById
        assert(ch.pendingLevelUps.count == 2 and #offers.vrf.result.generalSkillCandidates == 2)
        assert(offers.vrf.skillChoiceSplitOriginalResult.inheritedSkillId == "unique_v2_vitality")
        assert(offers.done.result.selectedSkillId == "skill_guard")
        assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
        data.characters[1] = ch
        data = roundTrip(data)
        ch = _CharacterDomainLogic:NormalizeCharacter(data.characters[1])
        assert(data.appliedOps.paidReceipt and data.pendingJobs.training.state == "RUNNING")
        local first = _GrowthChoiceLogic:ResolveSkillChoice(ch,"vrf","skill_monster_mon_slime","slot1",false)
        assert(first.ok,first.code)
        assert(ch.pendingLevelUps.count == 1)
        assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,"vrf","skill_monster_mon_slime","slot1",false).duplicate)
        local second = _GrowthChoiceLogic:ResolveSkillChoice(ch,"vrf:inherited","unique_v2_vitality","slot3",false)
        assert(second.ok,second.code)
        assert(ch.pendingLevelUps.count == 0 and ch.skillSlots.slot1 == "skill_monster_mon_slime")
        legacyCases = legacyCases + 1
    end
end
assert(component.PayloadJson == liveBefore,"Fixture changed the live account")
log("[VRF] INHERITANCE_ONLY_LEGACY_PASS cases="..tostring(legacyCases).." alternatives=true history=true receipts=true jobs=true retry=true")
log("[VRF] INHERITANCE_ONLY_SERVER_PASS accountUnchanged=true storageWrites=0")

end)
log("[VRF] INHERITANCE_ONLY_RESULT ok="..tostring(ok).." error="..tostring(err))
end,0.1)
log("[VRF] INHERITANCE_ONLY_QUEUED id="..tostring(timer))
