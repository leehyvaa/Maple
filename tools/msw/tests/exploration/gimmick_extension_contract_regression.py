"""Event operations execute through the shared manual and auto resolver."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


def bind_event_ports(h):
    h.load_class("DungeonEventLogic", only={
        "ApplyCanonicalOperation", "ApplyCanonicalOperations", "ResolveActivity",
        "IsEventCandidateEligible", "AddRecovered", "SupportApplyCanonicalResourceOp", "SupportApplyCanonicalPartyEffectOp",
        "SupportApplyCanonicalRevealOp", "SupportApplyCanonicalEncounterOp",
    })
    h.load_class("ManualExplorationActivityDomainLogic", only={"ResolveEventActivity"})
    h.load_class("AutoExplorationSimulationLogic", only={"ResolveAutoStop"})
    h.lua.execute("""
        _ExplorationRuleCatalogLogic={GetInteger=function(self,key)
            local values={MANUAL_BP_FULL=10000, START_MAX_SUPPLY_BASE=10, MANUAL_PARTY_PERCENT_CAP=100,
                MANUAL_EVENT_INVESTIGATE_TRACE_GAIN=1, DETERMINISTIC_TURN_SALT=17, ROLL_PERCENT_TO_BP=100,
                MAJOR_FAIL_ROLL=1}
            return values[key] or 1
        end, GetDifficulty=function() return {majorFailMinRoll=100} end}
        _ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function(self,p,r) if type(r)=='table' and r.supplyAfter~=nil then self:SetSupply(p,r.supplyAfter) end return r end,SetSupply=function(self,party,value) party.supply=value end}
        _ManualRewardSummaryDomainLogic={CaptureParty=function() return {} end,
            EnsureRecoveredResources=function(self, party) party.recoveredResources = party.recoveredResources or {} end}
        _DungeonContentRepositoryLogic={GetEventDefinition=function() return nil end}
        _MasterDataValueLogic={CopyValue=function(self,value) return _HttpService:JSONDecode(_HttpService:JSONEncode(value)) end}
        _DungeonExplorationRulesLogic={HashDeterministic=function()
            return rollMode=="major" and 0 or 5000
        end,
            ApplyPartyHpDeltaBp=function(self, party, delta) party.hp=(party.hp or 100)+delta return {ok=true} end}
        _ManualExplorationEnvironmentDomainLogic={
            IsEarthquakeActive=function() return false end,
            SupportCollectEarthquakeEdgeCandidates=function() return {"E1"} end,
            -- The production gate minus its zone pick (earthquake_zone_regression.py covers that).
            CanTriggerEarthquake=function(self, run) return not self:IsEarthquakeActive(run)
                and #self:SupportCollectEarthquakeEdgeCandidates(run) > 0 end
        }
    """)


class GimmickExtension(unittest.TestCase):
    def test_resolved_event_roundtrip_does_not_reapply_on_reconnect(self):
        h = create_harness()
        bind_event_ports(h)
        result = h.lua.eval("""function()
            _ManualExplorationActivityDomainLogic.GetObstacleRewardPenaltyBp=function()return 0 end
            _ManualExplorationNodeFunctionLedgerSupportLogic={SupportStartEventCooldown=function()end}
            _DungeonExplorationRulesLogic.ShouldActivateHiddenBoss=function()return false end
            _ManualRewardSummaryDomainLogic.TryBuildImmediateCandidate=function()
                return {ok=true,candidate=nil} end
            _DungeonEventLogic.BuildChoiceCheckPreview=function()
                return {effectiveStat=1,requiredStat=1,hasStatCheck=true,successChanceBp=10000}
            end
            rollMode="success"
            local choice={choiceId="take",difficulty="EASY",stat="VIT",cost={},
                success={{op="RESOURCE_FLAT",value=4,resource_id="low_ore"}},
                failure={},majorFailure={},majorFailEnabled=false}
            local run={seed=1,turn=1,nodeStates={},environment={},
                eventHistory={schemaVersion=2,consumed={schemaVersion=1},rows={}}}
            local party={supply=3,maxSupply=10,trace=1,hp=100,resourceScore=0,
                recoveredResources={low_ore=5},
                pendingActivity={kind="EVENT",eventId="evt_fixture_combo",nodeId="N",choices={choice}}}
            local first=_ManualExplorationActivityDomainLogic:ResolveEventActivity(run,party,"CHOICE_1")
            local frozen=_HttpService:JSONEncode({run=run,party=party})
            local restored=_HttpService:JSONDecode(frozen)
            local before=_HttpService:JSONEncode(restored)
            local retry=_ManualExplorationActivityDomainLogic:ResolveEventActivity(
                restored.run,restored.party,"CHOICE_1")
            return {first.ok,party.recoveredResources.low_ore,run.nodeStates.N.uses,
                retry.code,before==_HttpService:JSONEncode(restored),
                restored.party.recoveredResources.low_ore,restored.run.nodeStates.N.uses}
        end""")()
        self.assertEqual(list(result.values()), [True, 9, 1, "EVENT_NOT_PENDING", True, 9, 1])

    def test_combined_existing_operations_publish_success_failure_and_major_failure(self):
        h = create_harness()
        bind_event_ports(h)
        result = h.lua.eval("""function()
            local function party()
                return {supply=3, maxSupply=10, trace=1, hp=100, recoveredResources={low_ore=5},
                    pendingActivity={kind="EVENT", eventId="evt_fixture_combo", nodeId="N", choices={}}}
            end
            local function choice(kind)
                return {choiceId="take", difficulty="EASY", stat="VIT",
                    cost={{op="SUPPLY_FLAT", value=-1}},
                    success={{op="RESOURCE_FLAT", value=4, resource_id="low_ore"}},
                    failure={{op="SUPPLY_FLAT", value=-2}},
                    majorFailure={{op="RESOURCE_FLAT", value=-3, resource_id="low_ore"}},
                    majorFailEnabled=true}
            end
            local function resolve(mode)
                rollMode=mode
                local run={seed=1, turn=1, eventHistory={schemaVersion=2, consumed={schemaVersion=1}, rows={}}}
                local body=party()
                local picked=choice()
                _DungeonEventLogic.BuildChoiceCheckPreview=function()
                    return {effectiveStat=1, requiredStat=1, hasStatCheck=true,
                        successChanceBp=mode=="success" and 10000 or 0}
                end
                local activity={eventId="evt_fixture_combo", choice=picked, resultKind="CHECK"}
                return _DungeonEventLogic:ResolveActivity(run, body, activity, true, picked), body
            end
            local won, wonParty = resolve("success")
            local lost, lostParty = resolve("failure")
            local major, majorParty = resolve("major")
            return {won.summaryCode, wonParty.supply, wonParty.recoveredResources.low_ore,
                lost.summaryCode, lostParty.supply, major.summaryCode, majorParty.recoveredResources.low_ore}
        end""")()
        self.assertEqual(list(result.values()), ["EVENT_SUCCESS", 2, 9, "EVENT_FAILURE", 0, "EVENT_FAILURE", 2])

    def test_new_earthquake_event_uses_the_effect_flag(self):
        h = create_harness()
        bind_event_ports(h)
        eligible = h.lua.eval("""function()
            local run={environment={}}
            local fresh=_DungeonEventLogic:IsEventCandidateEligible(run, {id="evt_new_quake", containsEarthquakeOp=true})
            _ManualExplorationEnvironmentDomainLogic.IsEarthquakeActive=function() return true end
            local blocked=_DungeonEventLogic:IsEventCandidateEligible(run, {id="evt_new_quake", containsEarthquakeOp=true})
            local ordinary=_DungeonEventLogic:IsEventCandidateEligible(run, {id="evt_new_quake", containsEarthquakeOp=false})
            return {fresh, blocked, ordinary}
        end""")()
        self.assertEqual(list(eligible.values()), [True, False, True])

    def test_unknown_operation_does_not_publish_and_auto_uses_the_same_resolver(self):
        h = create_harness()
        bind_event_ports(h)
        result = h.lua.eval("""function()
            local party={partyId='P',supply=3, maxSupply=10, trace=1, resourceScore=0,
                pendingActivity={kind="EVENT", eventId="evt_fixture", nodeId="N", choices={}}}
            local result={appliedOps={}}
            _DungeonEventLogic:ApplyCanonicalOperation({}, party, {}, {op="NOT_A_REAL_OP"}, result, "S")
            local rejected=result.failureCode
            local calls=0
            _ManualExplorationActivityDomainLogic.ResolveEventActivity=function(self, run, body, choice)
                calls=calls+1
                seenChoice=choice
                return {ok=false, code="UNSUPPORTED_EVENT_OPERATION"}
            end
            local auto=_AutoExplorationSimulationLogic:ResolveAutoStop({parties={P=party}}, party, "EVENT_PRESENTATION",
                "SAFE", "DUN_LOW_FOREST", {eventCount=0, nodeResolutionCount=0})
            local restored=_ManualExplorationActivityDomainLogic
            return {rejected, auto, calls, seenChoice, party.supply}
        end""")()
        values = list(result.values())
        self.assertEqual(values[0], "UNSUPPORTED_EVENT_OPERATION")
        self.assertEqual(values[1], "EVENT_FAILED")
        self.assertEqual(values[2], 1)
        self.assertEqual(values[3], "AUTO")
        self.assertEqual(values[4], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
