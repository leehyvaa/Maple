"""Exercise the authored farming trap lifecycle with Lua 5.4 method bodies.

Catalog rolls, reward materialization, and native transport are local ports.
This does not exercise Stage3 RAM ownership, durable storage, or Maker runtime.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class FarmingTrapConsumptionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("ManualExplorationActivityDomainLogic", {
            "CreateFarmingActivity", "SupportCollectFarmingSenseStats",
            "SupportResolveFarmingTrapContext", "SelectFarmingMiniGameKind",
            "EnsureActivityToken", "ParseMiniGameArgument", "ResolveMiniGameActivity",
            "GetObstacleRewardPenaltyBp", "ApplyMiniGameSiteRewards",
            "SupportApplyFarmingResourceStage", "BuildTrapDamageScaledOperations",
            "SupportResolveMiniGameTrapFailure", "BuildMiniGameRewardResult",
        })
        self.h.load_class("ManualExplorationCommandDomainLogic", {
            "GetCommandAllowList", "ValidateApplyCommandPreconditions",
            "ResolvePendingActivityGateCode", "ExecuteApplyCommandAction",
            "ExecuteMiniGameCommand", "ApplyCommand", "SupportApplyCommandCore",
            "ReplaceTableContents", "AppendTrace", "Failure",
        })
        self.h.load_class("ManualExplorationNodeDomainLogic", {"SupportHandleFarmingNode"})
        self.lua.execute(PORTS)
        # Existing cases exercise the retained manual-score branch via a catalog input port.
        # Published defaults are unchanged; the separate automatic case below checks that gate.
        self.lua.execute("""
            local getInteger=_ExplorationRuleCatalogLogic.GetInteger
            _ExplorationRuleCatalogLogic.GetInteger=function(self,key)
                if string.sub(key,1,20)=='MANUAL_MINIGAME_AUTO' then return autoResolveScore and 1 or 0 end
                return getInteger(self,key)
            end
        """)

    def test_automatic_score_ignores_client_score_and_preserves_phase_token(self):
        self.h.load_class("AutoExplorationCombatLogic", {"BuildMiniGameScore"})
        self.h.load_class("AutoExplorationPartyIdentityLogic", {"ParsePartyNumber", "TreatAsPlayerParty"})
        self.h.load_class("AutoExplorationPolicyCatalogLogic", {"GetInteger"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            scalars = {row["ruleId"]: int(row["integerValue"]) for row in csv.DictReader(stream)}
        self.lua.globals()._AutoExplorationPolicyCatalogLogic = self.lua.table_from({"GetInteger": lambda _, key: scalars[key]})
        self.lua.execute("""
            makeRun(false);p().commandIndex=1;autoResolveScore=true
            local activity=start('N01')
            local expected=_AutoExplorationCombatLogic:BuildMiniGameScore(run,p(),activity.miniGameKind)
            assert(expected>=0 and expected<=100)
            local wrong=submit('wrong-token',activity.miniGameKind,100)
            assert(not wrong.ok and wrong.code=='MINIGAME_ACTIVITY_TOKEN_INVALID')
            local result=submit(activity.activityToken,activity.miniGameKind,0)
            assert(result.ok and p().pendingActivity.trapScore==expected)
            assert(p().trapChecks.N01.consumed==true)
        """)

    def test_first_trap_success_and_failure_each_resolve_once(self):
        self.lua.execute("""
            for _, score in ipairs({80, 20}) do
                makeRun(false)
                local first = start('N01')
                assert(first.phase == 'TRAP' and first.trapTriggered and not first.trapDetected)
                assert(p().trapChecks.N01 ~= nil and p().trapChecks.N01.consumed ~= true)
                local claim, token = first.claimToken, first.activityToken
                local escaped = submit(token, first.miniGameKind, score)
                assert(escaped.ok and escaped.stopReason == 'MINIGAME')
                local site = p().pendingActivity
                assert(p().trapChecks.N01.consumed == true)
                assert(site.phase == 'SITE' and site.claimToken == claim and site.activityToken ~= token)
                assert(site.trapScore == score and failureCalls == 0)
                local finished = submit(site.activityToken, site.miniGameKind, 70)
                assert(finished.ok and run.resourceStages.N01 == 1)
                assert(p().pendingActivity.kind == 'NONE')
                assert(failureCalls == (score < authoredExplorationRules.MANUAL_TRAP_ESCAPE_SCORE_THRESHOLD and 1 or 0))
            end
            makeRun(true)
            local detected = start('N01')
            assert(detected.phase == 'SITE' and detected.trapDetected and detected.trapTriggered)
            assert(submit(detected.activityToken, detected.miniGameKind, 70).ok)
            assert(failureCalls == 0)
        """)

    def test_same_node_next_gather_does_not_reapply_consumed_trap(self):
        self.lua.execute("""
            makeRun(false)
            local first = start('N01')
            assert(submit(first.activityToken, first.miniGameKind, 20).ok)
            local site = p().pendingActivity
            assert(submit(site.activityToken, site.miniGameKind, 70).ok)
            assert(failureCalls == 1 and run.resourceStages.N01 == 1)
            local nextActivity = start('N01')
            assert(nextActivity.stage == 2 and nextActivity.phase == 'SITE')
            assert(nextActivity.trapTriggered == false and nextActivity.trapScore == 0)
            assert(p().trapChecks.N01.consumed == true)
            assert(submit(nextActivity.activityToken, nextActivity.miniGameKind, 70).ok)
            assert(run.resourceStages.N01 == 2 and failureCalls == 1)
        """)

    def test_other_node_gets_its_own_first_trap(self):
        self.lua.execute("""
            makeRun(false)
            local first = start('N01')
            assert(submit(first.activityToken, first.miniGameKind, 80).ok)
            local site = p().pendingActivity
            assert(submit(site.activityToken, site.miniGameKind, 70).ok)
            local second = start('N02')
            assert(second.stage == 1 and second.phase == 'TRAP' and second.trapTriggered)
            assert(p().trapChecks.N01.consumed == true)
            assert(p().trapChecks.N02 ~= nil and p().trapChecks.N02.consumed ~= true)
        """)

    def test_replayed_phase_token_cannot_resolve_again(self):
        self.lua.execute("""
            makeRun(false)
            local first = start('N01')
            local oldToken, oldKind = first.activityToken, first.miniGameKind
            assert(submit(oldToken, oldKind, 20).ok)
            local site = p().pendingActivity
            local replay = submit(oldToken, oldKind, 20)
            assert(not replay.ok and replay.code == 'MINIGAME_ACTIVITY_TOKEN_INVALID')
            assert(p().pendingActivity.activityToken == site.activityToken and failureCalls == 0)
            assert(submit(site.activityToken, site.miniGameKind, 70).ok)
            local finishedReplay = submit(site.activityToken, site.miniGameKind, 70)
            assert(not finishedReplay.ok and finishedReplay.code == 'MINIGAME_NOT_PENDING')
            assert(run.resourceStages.N01 == 1 and failureCalls == 1)
        """)

    def test_failed_trap_operation_rolls_back_manual_command_copy(self):
        self.lua.execute("""
            makeRun(false)
            local first = start('N01')
            assert(submit(first.activityToken, first.miniGameKind, 20).ok)
            local site = p().pendingActivity
            rejectTrapOperation = true
            local before = _HttpService:JSONEncode(run)
            local rejected = submit(site.activityToken, site.miniGameKind, 70)
            assert(not rejected.ok and rejected.code == 'TRAP_OPERATION_REJECTED')
            assert(_HttpService:JSONEncode(run) == before)
            assert(p().pendingActivity.phase == 'SITE' and p().pendingActivity.activityToken == site.activityToken)
            assert(run.resourceStages.N01 == nil and failureCalls == 1)
            rejectTrapOperation = false
            assert(submit(site.activityToken, site.miniGameKind, 70).ok)
            assert(run.resourceStages.N01 == 1 and failureCalls == 2)
        """)


PORTS = r"""
_AsyncSnapshotLogic = { CopyValue = function(self, value) return copy(value) end }
_PersonalityPolicyLogic = {
 BuildPartyAdjustedSnapshots = function(self, snapshots) return copy(snapshots) end,
 GetDungeonPartyModifiers = function() return {trapCheckBonusBp=0} end
}
_DungeonContentRepositoryLogic = { GetTrapPool = function()
 return {{weight=1, data={trapId='TRAP_TEST', stat='sense', aggregation='MAX', difficulty=1,
   failure={{op='PARTY_MAX_HP_DAMAGE_RATE', value=1000}}, majorFailEnabled=false}}}
end }
_DungeonEventLogic = {
 GetEffectiveStat = function() return 50 end,
 ApplyCanonicalOperations = function(self, run, party, activity, operations, result, cause)
  failureCalls = failureCalls + 1
  if rejectTrapOperation then return {ok=false, code='TRAP_OPERATION_REJECTED'} end
  party.hp = party.hp - 10
  return {ok=true, code='OK'}
 end
}
_DungeonExplorationRulesLogic = {
 HashDeterministic = function() return 0 end,
 ResolveExplorationCheck = function() return {success=detectSuccess, majorFail=false} end,
 GetExplorationRequiredStat = function() return 40 end,
 GetMiniGameSenseValue = function() return 50 end,
 GetMiniGameSenseModifierBp = function() return 0 end,
 ResolveMiniGameEnvelope = function(self, seed, turn, nodeId, kind, snapshots, grade, theme, score)
  return {verifiedScore=score, majorFail=false, primaryStat='sense', senseValue=50,
   requiredStat=40, successChanceBp=10000, roll=0, success=true}
 end
}
_ExplorationRunQueryLogic = {
 GetResourceSiteKind = function() return 'ORE' end,
 GetEncounterForRun = function() return {supplyDelta=0, traceDelta=0} end,
 GetNodeForRun = function(self, run, nodeId) return {nodeId=nodeId, nodeType='FARMING', encounterId='E_FARM'} end,
 GetBossNodeId = function() return 'BOSS' end
}
_ExplorationResourceDeltaDomainLogic = {
 SetSupply = function(self, party, value) party.supply=value end
}
_DungeonCatalogLogic = { GetDungeon = function() return {gradeOrder=1} end }
_ManualRewardSummaryDomainLogic = {
 CaptureParty = function() return {} end,
 BuildMiningResourceBundleWithDungeon = function() return {resources={}, totalUnits=0} end,
 AddRecoveredResources = function() end,
 TryBuildImmediateCandidate = function() return {ok=true, candidate=nil} end
}
_DungeonExperienceLogic = { RecordMining = function() end }
_ManualExplorationNodeFunctionLedgerSupportLogic = {
 GetNodeFunctionStatus = function() return {available=true} end,
 SupportClaimGlobalNodeFunction = function() return {ok=true} end,
 SupportReleaseGlobalNodeFunction = function() end,
 SupportStartGlobalCooldown = function() end
}
_ManualExplorationPartyDomainLogic = {
 EnsureDiscoveredNodeTypes = function() end,
 FreezeActionGauge = function() end
}
_ManualExplorationRunDomainLogic = { EnsureGraphSchema = function() return true end }
_ManualExplorationEnvironmentDomainLogic = {
 UpdateEarthquake = function() end,
 UpdateEnvironment = function() return {ok=true} end
}
_DimensionalInvasionDomainLogic = {
 IsEroded = function() return false end,
 HasPendingPlayerBattle = function() return false end,
 ApplyFailureLoss = function() end
}
_AutoExplorationPartyIdentityLogic = {
 TreatAsPlayerParty = function(self, run, party) return party.partyId == run.playerPartyId end
}
_ManualExplorationActivityDomainLogic.SupportComputeFarmingStagedReward = function()
 return {stagedReward=10, stageRewardBp=10000, baseReward=10, miningEfficiencyBp=10000,
  rareAwarded=false, extraBundleAwarded=false, fractionalMiningBp=0, fractionalMiningRoll=0,
  rareBaseChanceBp=0, rareChanceBp=0, rareRoll=0, extraBundleChanceBp=0, extraBundleRoll=0}
end
function p() return run.parties.P01 end
function makeRun(detected)
 detectSuccess=detected; failureCalls=0; rejectTrapOperation=false
 run={seed=7, turn=1, elapsedTicks=20, state='ACTIVE', stopReason='NONE',
  dungeonId='DUN_FOREST_LOWER', dungeonGrade='LOWER', dungeonTheme='FOREST',
  playerPartyId='P01', partyOrder={'P01'}, resourceStages={schemaVersion=1},
  nodeStates={schemaVersion=3}, environment={}, decisionTrace={},
  parties={P01={partyId='P01', nodeId='N01', state='ACTIVE', snapshots={{stats={sense=50}}},
   pendingActivity={kind='NONE'}, supply=100, maxSupply=150, trace=0, hp=100,
   resourceScore=0, resourceClears=0}}}
end
function start(nodeId)
 local party=p(); party.nodeId=nodeId
 local node={nodeId=nodeId, nodeType='FARMING', encounterId='E_FARM'}
 local state=run.nodeStates[nodeId] or {consumed=false}
 assert(_ManualExplorationNodeDomainLogic:SupportHandleFarmingNode(run, party, node, state)=='MINIGAME')
 return party.pendingActivity
end
function submit(token, kind, score)
 return _ManualExplorationCommandDomainLogic:ApplyCommand(run, 'P01', 'MINIGAME_COMPLETE',
  token..':'..kind..':'..tostring(score), 8, 'fixture', 'fixture')
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
