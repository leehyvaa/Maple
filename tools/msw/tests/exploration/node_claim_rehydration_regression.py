"""Persisted readiness must not bypass node-function version/claim migration.

Actual activity creation/phase change, node claim, erosion, EncodeData/Hydrate,
schema version checks and manual-command copy-on-success execute in Lua 5.4.
Legacy/future versions and stale claims are explicit saved-input variants.
Sense/trap selection, server minigame score, unrelated environment/party backfills,
command environment refresh and native JSON/GUID delivery are ports. No Maker, actual storage/RPC,
whole-roster validation, loot rolls or complete exploration is exercised.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class NodeClaimRehydrationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        selections = {
            "MasterDataValueLogic": {"CopyValue", "CopyJsonSafe"},
            "PlayerRunStateComponent": {"EncodeData", "BuildPersistenceData", "Hydrate", "RestorePayload", "CreateWorkingCopy", "GetData"},
            "ManualExplorationLogic": {"EnsureActivityToken"},
            "ManualExplorationRunDomainLogic": {"EnsureGraphSchema", "EnsureNodeFunctionCooldownSchema", "EnsureRunGraphPresentation"},
            "ManualExplorationNodeFunctionLedgerSupportLogic": None,
            "ManualExplorationNodeStatusSupportLogic": None,
            "ManualExplorationNodeDomainLogic": {"SupportHandleFarmingNode", "SupportHandleCombatNode"},
            "ManualExplorationActivityDomainLogic": {"CreateFarmingActivity", "SelectFarmingMiniGameKind",
                "SupportCollectFarmingSenseStats", "EnsureActivityToken", "ParseMiniGameArgument", "ResolveMiniGameActivity"},
            "ExplorationRunQueryLogic": {"GetNodeForRun", "GetEncounterForRun", "GetResourceSiteKind", "GetBossNodeId"},
            "ExplorationRunVersionLogic": None,
            "DimensionalInvasionDomainLogic": {"IsEroded", "ErodeNode", "HasPendingPlayerBattle"},
            "AsyncSnapshotLogic": {"CopyValue"},
            "ManualExplorationCommandDomainLogic": {"ApplyCommand", "SupportApplyCommandCore", "ReplaceTableContents",
                "GetCommandAllowList", "ValidateApplyCommandPreconditions", "ResolvePendingActivityGateCode",
                "ExecuteApplyCommandAction", "ExecuteMiniGameCommand", "Failure", "AppendTrace"},
            "ExplorationResourceDeltaDomainLogic": {"Record", "SetSupply"},
        }
        for name, methods in selections.items():
            cls.h.load_class(name, methods)
        cls.lua.globals().canonical_json = lambda raw: json.dumps(json.loads(raw), sort_keys=True)
        cls.lua.execute(SETUP)

    def test_supported_versions_keep_fixed_activity_and_eroded_combat_claims(self):
        for kind in ("FARMING", "ERODED_MONSTER"):
            for version in ("", "node-function-cooldown-v1", "node-function-cooldown-v2", "node-function-cooldown-v3"):
                for ready in (False, True):
                    with self.subTest(kind=kind, version=version, ready=ready):
                        self.lua.globals().makeCheckpoint(kind, version, ready)
                        self.lua.execute("""
                            local activity=canonical_json(encode(p.pendingActivity))
                            local claim=run.nodeStates.N01.activeClaimToken
                            local kind=run.nodeStates.N01.activeClaimKind
                            saveReload()
                            assert(normalize())
                            assert(run.nodeFunctionCooldownRuleVersion=='node-function-cooldown-v3')
                            assert(run.nodeStates.N01.activeClaimToken==claim)
                            assert(run.nodeStates.N01.activeClaimPartyId=='P01' and run.nodeStates.N01.activeClaimKind==kind)
                            assert(canonical_json(encode(p.pendingActivity))==activity)
                            local before=canonical_json(encode(run))
                            assert(normalize() and canonical_json(encode(run))==before)
                        """)

    def test_stale_legacy_claims_are_checked_even_with_persisted_readiness(self):
        for reason in ("TOKEN", "OWNER", "LOCATION", "TERMINAL", "ACTIVITY"):
            with self.subTest(reason=reason):
                self.lua.globals().makeCheckpoint("FARMING", "node-function-cooldown-v2", True)
                self.lua.globals().reason = reason
                self.lua.execute("""
                    if reason=='TOKEN' then run.nodeStates.N01.activeClaimToken='old-claim'
                    elseif reason=='OWNER' then run.nodeStates.N01.activeClaimPartyId='missing-party'
                    elseif reason=='LOCATION' then p.nodeId='N02'
                    elseif reason=='TERMINAL' then p.state='ROUTED'
                    else p.pendingActivity={kind='NONE'} end
                    saveReload()
                    assert(normalize())
                    local state=run.nodeStates.N01
                    assert(state.activeClaimPartyId=='' and state.activeClaimKind=='' and state.activeClaimToken=='')
                    assert(state.activeClaimTurn==0 and run.nodeFunctionCooldownRuleVersion=='node-function-cooldown-v3')
                """)

    def test_legacy_activity_token_and_hydrated_missing_phase_token_keep_valid_claim(self):
        for mode in ("LEGACY_ACTIVITY_ONLY", "MISSING_PHASE_TOKEN"):
            with self.subTest(mode=mode):
                self.lua.globals().makeCheckpoint("FARMING", "node-function-cooldown-v2", True)
                self.lua.globals().mode = mode
                self.lua.execute("""
                    if mode=='LEGACY_ACTIVITY_ONLY' then
                        p.pendingActivity.claimToken=nil
                        run.nodeStates.N01.activeClaimToken=p.pendingActivity.activityToken
                    else p.pendingActivity.activityToken=nil end
                    local claim=run.nodeStates.N01.activeClaimToken
                    saveReload()
                    assert(p.pendingActivity.activityToken~=nil and p.pendingActivity.activityToken~='')
                    assert(normalize() and run.nodeFunctionCooldownRuleVersion=='node-function-cooldown-v3')
                    assert(run.nodeStates.N01.activeClaimPartyId=='P01' and run.nodeStates.N01.activeClaimToken==claim)
                """)

    def test_unsupported_version_rejects_command_before_phase_or_claim_mutation(self):
        for ready in (False, True):
            with self.subTest(ready=ready):
                self.lua.globals().makeCheckpoint("TRAP", "node-function-cooldown-v99", ready)
                self.lua.execute("""
                    saveReload()
                    local before=canonical_json(encode(run))
                    local payload=reader.PayloadJson
                    local token=p.pendingActivity.activityToken
                    local result=submit(token..':SPIKE_PATH:50')
                    assert(not result.ok and result.code=='RECOVERY_REQUIRED',
                        'saved ready flag bypassed unsupported schema: '..encode(result))
                    assert(canonical_json(encode(run))==before and reader.PayloadJson==payload)
                    assert(p.pendingActivity.phase=='TRAP' and run.nodeStates.N01.activeClaimKind=='FARMING')
                """)

    def test_failed_submission_after_migration_does_not_publish_partial_cleanup(self):
        self.lua.globals().makeCheckpoint("FARMING", "node-function-cooldown-v2", True)
        self.lua.execute("""
            run.nodeStates.N01.activeClaimToken='old-claim'
            saveReload()
            local before=canonical_json(encode(run))
            local payload=reader.PayloadJson
            local result=submit('invalid-activity-token:MINING:50')
            assert(not result.ok and result.code=='MINIGAME_ACTIVITY_TOKEN_INVALID')
            assert(result.run.nodeFunctionCooldownRuleVersion=='node-function-cooldown-v3')
            assert(result.run.nodeStates.N01.activeClaimPartyId=='')
            assert(canonical_json(encode(run))==before and reader.PayloadJson==payload)
            assert(run.nodeStates.N01.activeClaimToken=='old-claim')
        """)

    def test_current_cached_schema_keeps_fast_path_and_normal_phase_transition(self):
        self.lua.globals().makeCheckpoint("TRAP", "node-function-cooldown-v3", True)
        self.lua.execute("""
            saveReload();backfills=0
            local claim=run.nodeStates.N01.activeClaimToken
            local token=p.pendingActivity.activityToken
            local result=submit(token..':SPIKE_PATH:50')
            assert(result.ok and result.stopReason=='MINIGAME')
            local current=run.parties.P01.pendingActivity
            assert(current.phase=='SITE' and current.activityToken~=token and current.claimToken==claim)
            assert(run.nodeStates.N01.activeClaimToken==claim and backfills==0)
        """)


SETUP = r"""
_PersonalityPolicyLogic={BuildPartyAdjustedSnapshots=function(self,rows) return copy(rows) end}
_DungeonExplorationRulesLogic={GetExplorationRequiredStat=function() return 40 end,
 GetMiniGameSenseValue=function() return 50 end,GetMiniGameSenseModifierBp=function() return 2500 end,
 ResolveMiniGameEnvelope=function() return {verifiedScore=50,primaryStat='sense',senseValue=50,
  requiredStat=40,successChanceBp=10000,roll=0,success=true} end}
_ManualExplorationActivityDomainLogic.SupportResolveFarmingTrapContext=function()
 return {trapTriggered=true,trapDetected=false,trapMiniGameKind='SPIKE_PATH'}
end
-- These unrelated backfills cannot change node claims or decide version acceptance.
_ManualExplorationRunDomainLogic.EnsureRunEnvironmentSchema=function() backfills=backfills+1 end
_ManualExplorationRunDomainLogic.EnsureRunPartySchema=function() backfills=backfills+1;return {ok=true} end
_ManualExplorationPartyDomainLogic={EnsureDiscoveredNodeTypes=function() end}
_ManualExplorationEnvironmentDomainLogic={UpdateEarthquake=function() end,UpdateEnvironment=function() end}
_AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(self,r,party) return r.playerPartyId==party.partyId end}
-- Keep the current automatic-resolution gate enabled; this fixture isolates claim/token migration.
_AutoExplorationCombatLogic={BuildMiniGameScore=function() return 50 end}
function encode(value) return _HttpService:JSONEncode(value) end
function normalize() return _ManualExplorationRunDomainLogic:EnsureGraphSchema(run,8,'fixture','fixture') end
function submit(argument)
 return _ManualExplorationCommandDomainLogic:ApplyCommand(run,'P01','MINIGAME_COMPLETE',argument,8,'fixture','fixture')
end
function makeCheckpoint(kind,version,ready)
 backfills=0
 local node={nodeId='N01',nodeType='FARMING',encounterId='E_FARM',resourceSiteKind='ORE',deterministicSalt=1}
 p={partyId='P01',nodeId='N01',state='ACTIVE',snapshots={{characterId='member',stats={sense=50}}},
  commandIndex=0,supply=100,trace=0,pendingActivity={kind='NONE'}}
 run={schemaVersion=1,graphSchemaVersion=8,nodeLayoutVersion=2,runRuleVersion='fixture',runRulesVersion='fixture',
  nodeFunctionCooldownRuleVersion=_ExplorationRunVersionLogic.NodeFunctionCooldownRuleVersion,
  seed=7,turn=1,elapsedTicks=20,state='ACTIVE',stopReason='NONE',playerPartyId='P01',partyOrder={'P01'},parties={P01=p},
  graph={nodeOrder={'N01','N02'},adjacency={N01={'N02'},N02={'N01'}},bossNodeId='N02',hiddenBossNodeId='N02',
   presentationNodes={{nodeId='N01'},{nodeId='N02'}},presentationEdges={{from='N01',to='N02'}}},
  frozenNodeLayout={N01=node,N02={nodeId='N02',nodeType='START',deterministicSalt=2}},
  frozenEncounterLayout={E_FARM={handlerKind='FARMING',supplyDelta=0,traceDelta=0}},
  resourceStages={schemaVersion=1},nodeStates={schemaVersion=3},eventHistory={schemaVersion=2,consumed={schemaVersion=1}},
  environment={schemaVersion=1},decisionTrace={{turn=0,command='RUN_START'}}}
 local state=_ManualExplorationNodeFunctionLedgerSupportLogic:SupportEnsureNodeState(run,node)
 assert(_ManualExplorationNodeDomainLogic:SupportHandleFarmingNode(run,p,node,state)=='MINIGAME')
 assert(normalize() and run.runtimeGraphSchemaReady)
 if kind=='FARMING' then
  local activity=p.pendingActivity
  local oldToken,claim=activity.activityToken,activity.claimToken
  local result=_ManualExplorationActivityDomainLogic:ResolveMiniGameActivity(run,p,oldToken..':SPIKE_PATH:50')
  assert(result.ok and result.continueMiniGame and activity.phase=='SITE')
  assert(activity.activityToken~=oldToken and activity.claimToken==claim)
 elseif kind=='ERODED_MONSTER' then
  assert(_DimensionalInvasionDomainLogic:ErodeNode(run,'N01',20))
  local effective=_ExplorationRunQueryLogic:GetNodeForRun(run,'N01')
  local encounter=_ExplorationRunQueryLogic:GetEncounterForRun(run,effective.encounterId)
  assert(_ManualExplorationNodeDomainLogic:SupportHandleCombatNode(run,p,effective,encounter,state)=='REPLAY')
 end
 -- Model an older/newer saved version independently from the persisted readiness bit.
 run.nodeFunctionCooldownRuleVersion=version
 run.runtimeGraphSchemaReady=ready
end
function saveReload()
 local writer=setmetatable({},{__index=_PlayerRunStateComponent})
 local encoded=writer:EncodeData({schemaVersion=1,run={runId='rehydration-probe',manual=run}},'MANUAL_COMMAND')
 assert(encoded~='')
 reader=setmetatable({},{__index=_PlayerRunStateComponent})
 reader:Hydrate(encoded)
 run=reader:CreateWorkingCopy().run.manual;p=run.parties.P01
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
