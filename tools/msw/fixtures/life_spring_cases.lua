-- Production event resolver against isolated parties only; safe to run in Maker without account writes.
local definition = _DungeonContentRepositoryLogic:GetEventDefinition("evt_life_spring")
assert(definition ~= nil and #definition.choices == 2, "life spring catalog")
local choice = definition.choices[1]
assert(choice.actionId == "rest" and definition.choices[2].actionId == "pass")
local function fixture(seed)
    local party = { partyId = "LIFE_TEST", supply = 100, injurySeverity = "HEAVY", exhaustionInjuryPending = true,
        snapshots = {{ characterId = "LIFE_A", maxHp = 100, injurySeverity = "LIGHT" },
            { characterId = "LIFE_B", maxHp = 200, injurySeverity = "HEAVY" },
            { characterId = "LIFE_C", maxHp = 300, injurySeverity = "NONE" }},
        memberHpBp = { schemaVersion = 2, LIFE_A = 1000, LIFE_B = 4000, LIFE_C = 9000 } }
    local run = { seed = seed, turn = 0, elapsedTicks = 10, playerPartyId = party.partyId,
        parties = { [party.partyId] = party }, pendingInjuryCauses = { MONSTER_DEFEAT = true },
        resolvedCombatInjuries = { old = { characterId = "LIFE_B", severity = "HEAVY" } },
        processedCombatDefeatKeys = { old = true } }
    return run, party
end
local outcomes = {}
for seed = 0, 1000 do
    local roll = _DungeonExplorationRulesLogic:HashDeterministic(seed, "SUCCESS:evt_life_spring__rest:1") % 100
    local kind = roll < 70 and "SUCCESS" or "FAILURE"
    if outcomes[kind] == nil then
        local run, party = fixture(seed)
        local activity = { kind = "EVENT", eventId = "evt_life_spring", resultKind = "LIFE_SPRING", choice = choice }
        local result = _DungeonEventLogic:ResolveActivity(run, party, activity, true, choice)
        assert(result.success == (kind == "SUCCESS") and result.successChanceBp == 7000, "weighted outcome")
        if kind == "SUCCESS" then
            assert(result.fullRecovery and party.memberHpBp.LIFE_A == 10000 and party.memberHpBp.LIFE_B == 10000)
            assert(party.injurySeverity == "NONE" and not party.exhaustionInjuryPending)
            for _, snapshot in ipairs(party.snapshots) do assert(snapshot.injurySeverity == "NONE") end
            assert(run.resolvedCombatInjuries.old.healed and run.processedCombatDefeatKeys.old)
            assert(not run.pendingInjuryCauses.MONSTER_DEFEAT and party.curedInjuryCharacterIds.LIFE_B)
        else
            assert(party.memberHpBp.LIFE_A == 0 and party.memberHpBp.LIFE_B == 1000 and party.memberHpBp.LIFE_C == 6000)
            assert(party.snapshots[2].injurySeverity == "HEAVY" and not run.resolvedCombatInjuries.old.healed)
            assert(party.eventEffects.TEMP_DAMAGE_TAKEN.valueBp == 2000 and party.eventEffects.TEMP_DAMAGE_TAKEN.expiresTick == 60)
            local statuses = _HeadlessCombatUnitTargetLogic:BuildEventCombatStatuses({ characterId = "LIFE_B",
                eventCombatStatuses = _ExplorationResourceDeltaDomainLogic:BuildEventCombatStatuses(party) })
            local unit = { statuses = statuses, vulnerableBp = 10000 }
            assert(_HeadlessCombatDamageResolutionLogic:BuildDamageDefender(unit, 0).vulnerableBp == 12000)
            assert(unit.vulnerableBp == 10000, "permanent stats untouched")
            run.elapsedTicks = 59
            _ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run, party)
            assert(_ExplorationPartyHpDomainLogic:ScaleIncomingHpDeltaBp(party, "LIFE_B", -1000) == -1200)
            run.elapsedTicks = 60
            _ExplorationResourceDeltaDomainLogic:ExpireEventEffects(run, party)
            assert(party.eventEffects.TEMP_DAMAGE_TAKEN == nil)
            assert(_ExplorationPartyHpDomainLogic:ScaleIncomingHpDeltaBp(party, "LIFE_B", -1000) == -1000)
            assert(statuses.EVENT_TEMP_DAMAGE_TAKEN.eventSource, "existing battle follows pinned event status contract")
        end
        outcomes[kind] = true
        log("DE-LIFE-SPRING-VERIFY " .. kind .. " chanceBp=" .. tostring(result.successChanceBp)
            .. " hp=" .. tostring(party.memberHpBp.LIFE_A) .. "," .. tostring(party.memberHpBp.LIFE_B) .. "," .. tostring(party.memberHpBp.LIFE_C))
    end
    if outcomes.SUCCESS and outcomes.FAILURE then break end
end
assert(outcomes.SUCCESS and outcomes.FAILURE, "both real deterministic branches")
local run, party = fixture(1)
local before = _HttpService:JSONEncode(party)
local passed = _DungeonEventLogic:ResolveActivity(run, party, { eventId = "evt_life_spring" }, false, nil)
assert(passed.passed and _HttpService:JSONEncode(party) == before, "pass must not mutate party")
log("DE-LIFE-SPRING-VERIFY PASS unchanged=true active49=true expired50=true")
