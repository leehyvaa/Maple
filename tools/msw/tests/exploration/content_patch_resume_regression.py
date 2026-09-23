"""A stored run keeps its start version and layout when later content appears."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class ContentPatchResume(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("LiveAutoExplorationApplicationLogic", only={"BuildRun"})
        self.h.load_class("ManualExplorationRunDomainLogic", only={"ConfigureDungeonSession"})
        self.h.load_class("ContentBuildCatalogLogic")
        self.h.lua.execute("""
            _HeadlessCombatLogic={SimRuleVersion="V2-LIVE"}
            _ManualExplorationLogic={BalanceVersion="V2-LIVE", ContentVersion="V2-LIVE"}
        """)

    def test_added_dungeon_does_not_replace_a_stored_run(self):
        versions = self.h.lua.eval("""function()
            local owner={PlayerComponent={ProfileCode="profile"}}
            local stored={parties={player={nodeId="N1", pendingRewardId="reward-v1"}}, playerPartyId="player",
                dungeonId="DUN_LOW_FOREST", graph={graphId="GRAPH_39_LOWER", nodeOrder={"N1"}},
                contentVersion="V1", balanceVersion="V1", simRuleVersion="V1", runRulesVersion="V1",
                contentBundleId="bundle-v1", patchPolicyId="LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
                pendingChoiceId="choice-v1"}
            local run=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
                {jobId="auto:1", seed=1, dungeonId="DUN_LOW_FOREST_B", snapshot={squadId="S", memberIds={"C"}}},
                {run=stored}, 2)
            return {run.dungeonId, run.manual.dungeonId, run.contentVersion, run.contentBundleId, run.patchPolicyId,
                run.manual.parties.player.nodeId, run.manual.graph.graphId, run.manual.pendingChoiceId,
                run.manual.parties.player.pendingRewardId}
        end""")()
        self.assertEqual(list(versions.values()), [
            "DUN_LOW_FOREST", "DUN_LOW_FOREST", "V1", "bundle-v1", "LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
            "N1", "GRAPH_39_LOWER", "choice-v1", "reward-v1"])

    def test_missing_version_stays_unknown_and_a_missing_definition_is_not_replaced(self):
        outcome = self.h.lua.eval("""function()
            local owner={PlayerComponent={ProfileCode="profile"}}
            local legacy={parties={player={nodeId="N9"}}, playerPartyId="player", dungeonId="DUN_OLD"}
            local run=_LiveAutoExplorationApplicationLogic:BuildRun(owner,
                {jobId="auto:old", seed=1, dungeonId="DUN_OLD", snapshot={squadId="S", memberIds={"C"}}},
                {run=legacy}, 2)
            _DungeonCatalogLogic={GetDungeon=function(self, id) return id=="DUN_LOW_FOREST" and {nodeMapId="GRAPH_39_LOWER"} or nil end}
            local payload={dungeonId="DUN_OLD", rewardId="reward-kept", energy=4, graph={graphId="GRAPH_OLD"}}
            local before=_HttpService:JSONEncode(payload)
            local refused=_ManualExplorationRunDomainLogic:ConfigureDungeonSession(payload, "DUN_OLD", "FOREST", "LOWER")
            return {run.contentVersion, run.balanceVersion, run.simRuleVersion, run.contentBundleId,
                run.patchPolicyId, refused.code, payload.dungeonId, payload.rewardId, payload.energy,
                payload.graph.graphId, before == _HttpService:JSONEncode(payload)}
        end""")()
        self.assertEqual(list(outcome.values()), [
            "LEGACY_UNKNOWN", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN", "LEGACY_UNKNOWN",
            "CONTENT_REFERENCE_UNRESOLVED", "DUN_OLD", "reward-kept", 4, "GRAPH_OLD", True])

    def test_cold_component_roundtrip_keeps_frozen_layout_reward_and_value_isolation(self):
        h = create_harness()
        h.load_class("PlayerRunStateComponent", only={
            "EncodeData", "Hydrate", "RestorePayload", "GetData", "CreateWorkingCopy"})
        h.lua.execute("""
            _MasterDataValueLogic={CopyJsonSafe=function(_,value) return value end}
            _ManualExplorationLogic={EnsureActivityToken=function() return false end}
            _PersistencePayloadCacheLogic={Resolve=function(_,_,payload)
                return _HttpService:JSONDecode(payload)
            end}
            local saved={schemaVersion=1,dataVersion=1,ownerProfileCode="profile",version=9,
                state="ACTIVE",run={runId="run-1",schemaVersion=1,ownerProfileCode="profile",
                state="ACTIVE",version=9,dungeonId="DUN_RETIRED",squadId="S",
                memberIds={"A","B","C"},rewardMode="STANDARD",
                contentVersion="V1",contentBundleId="bundle-v1",
                graph={graphId="GRAPH_OLD",nodeOrder={"N1"}},
                confirmedRewards={receiptId="reward-v1",gold=7},
                manual={playerPartyId="party",parties={party={snapshots={},nodeId="N1"}},
                    pendingChoiceId="choice-v1",preparedCombat={confirmed=true,encounter={monsters={
                        {monsterId="mon_slime",bookSkillId="skill_monster_mon_slime"},
                        {monsterId="mon_orange_mushroom",skills={{id="OLD_PATTERN"}}}
                    }}}}}}
            local writer=_PlayerRunStateComponent
            local bytes=writer:EncodeData(saved,"START_RUN")
            local cold={PayloadJson="",CachedJson="",CachedData=nil}
            setmetatable(cold,{__index=_PlayerRunStateComponent})
            cold:Hydrate(bytes)
            local loaded=cold:GetData()
            local draft=cold:CreateWorkingCopy()
            draft.run.confirmedRewards.gold=99
            draft.run.graph.nodeOrder[1]="CHANGED"
            local reread=cold:GetData()
            roundtrip={bytes==cold.PayloadJson,loaded.run.dungeonId,loaded.run.contentVersion,
                loaded.run.contentBundleId,loaded.run.graph.graphId,
                reread.run.confirmedRewards.gold,reread.run.graph.nodeOrder[1],
                reread.run.manual.pendingChoiceId,
                reread.run.manual.preparedCombat.encounter.monsters[1].bookSkillId,
                reread.run.manual.preparedCombat.encounter.monsters[2].bookSkillId == nil,
                reread.run.manual.preparedCombat.encounter.monsters[2].skills[1].id}
        """)
        self.assertEqual(list(h.lua.globals().roundtrip.values()), [
            True, "DUN_RETIRED", "V1", "bundle-v1", "GRAPH_OLD", 7, "N1", "choice-v1",
            "skill_monster_mon_slime", True, "OLD_PATTERN"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
