"""Regression for the replay exception reproduced by the actual Maker QA suite."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class ChampionsReplayReview(unittest.TestCase):
    def test_versioned_party_map_retains_metadata_without_duplicate_battles(self):
        h = create_harness()
        h.load_class("ChampionsSimulationDomainLogic", {"BuildChampionshipRawReplay"})
        h.lua.execute("""
            _DungeonCatalogLogic = {GetDungeon=function() return {displayName='fixture'} end}
            _ChampionsSimulationDomainLogic.ProjectReplayNodeLayout = function() return {} end
            local battle = {winner='PARTY', cues={{type='END'}}}
            local party = {partyId='P01', hpPercent=70, snapshots={{characterId='C1'}},
                lastCombatReplay=battle}
            local simulation = {run={parties={schemaVersion=1, P01=party},
                autoBattleReplays={battle}}}
            local replay = _ChampionsSimulationDomainLogic:BuildChampionshipRawReplay(
                {memberIds={'C1'}}, {dungeonId='fixture'}, simulation, 'SAFE', 1)
            assert(replay.parties.schemaVersion == 1, 'party map schema metadata was lost')
            assert(replay.parties.P01.hpPercent == 70)
            assert(replay.parties.P01.lastCombatReplay == nil, 'last battle was duplicated')
            assert(#replay.battleReplays == 1 and replay.battleReplays[1].winner == 'PARTY')
            replay.parties.P01.snapshots[1].characterId = 'changed'
            replay.battleReplays[1].winner = 'changed'
            assert(party.snapshots[1].characterId == 'C1', 'projection exposed mutable run state')
            assert(battle.winner == 'PARTY' and party.lastCombatReplay == battle)
        """)


    def test_raw_replay_uses_array_frozen_session_roles(self):
        h = create_harness()
        h.load_class("AutoExplorationSimulationLogic", {"BuildDungeonLayoutSnapshotForSession"})
        h.load_class("ChampionsSimulationDomainLogic", {"BuildChampionshipRawReplay"})
        h.lua.execute("""
            local reads=0
            _DungeonCatalogLogic={
                GetDungeon=function() return {displayName='fixture'} end,
                GetNode=function() reads=reads+1;return {nodeId='N1',nodeType='MONSTER',x=100,y=0} end}
            local graph={nodeOrder={'N1'},presentationNodes={{nodeId='N1'}}}
            local frozenNode={nodeId='N1',nodeType='FARMING',x=100,y=0,presentationOrder=1}
            _ExplorationRunVersionLogic={RunRuleVersion='fixture',GraphSchemaVersion=1,AutoSnapshotRuleVersion=1}
            _DungeonCatalogLogic.GetGraph=function() return graph end
            _DungeonCatalogLogic.BuildEnvironmentDeclarationForLayout=function() return {} end
            _DungeonExplorationRulesLogic={BuildSessionNodeLayout=function()
                return {ok=true,graph=graph,nodeLayout={N1=frozenNode},metadata={}} end}
            local layout=_AutoExplorationSimulationLogic:BuildDungeonLayoutSnapshotForSession(1,
                {dungeonId='fixture',nodeMapId='fixture'},'champions:fixture')
            assert(layout.nodes[1].nodeId=='N1' and layout.nodes.N1==nil,'producer must yield an array')
            local context={dungeonId='fixture',frozenInput={dungeonLayout=layout}}
            local replay=_ChampionsSimulationDomainLogic:BuildChampionshipRawReplay(
                {memberIds={'C1'}},context,{run={graph=graph,parties={P01={partyId='P01'}}}},'SAFE',1)
            assert(replay.graph.nodeLayout.N1.nodeType=='FARMING','session role replaced by catalog role')
            assert(replay.graph.nodeLayout.N1.x==100 and reads==0)
            replay.graph.nodeLayout.N1.nodeType='changed'
            assert(frozenNode.nodeType=='FARMING' and layout.nodes[1].nodeType=='FARMING',
                'projection mutated frozen source')
        """)

    def test_layout_projection_uses_retained_map_and_legacy_fallbacks(self):
        h = create_harness()
        h.load_class("ChampionsSimulationDomainLogic", {"ProjectReplayNodeLayout"})
        h.lua.execute("""
            local reads=0
            _DungeonCatalogLogic={GetNode=function(_,id) reads=reads+1
                return {nodeId=id,nodeType='MONSTER',x=100,y=0} end}
            local graph={nodeOrder={'N1'}}
            local retained={N1={nodeId='N1',nodeType='ALTAR',x=100,y=0}}
            local p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,{},
                {graph=graph,frozenNodeLayout=retained})
            assert(p.N1.nodeType=='ALTAR' and reads==0)
            local keyed={dungeonLayout={nodes={N1={nodeId='N1',nodeType='PORT',x=100,y=0}}}}
            p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,keyed,{graph=graph})
            assert(p.N1.nodeType=='PORT' and reads==0)
            p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,{},
                {graph={nodes={{nodeId='N1',nodeType='EVENT',x=100,y=0}}}})
            assert(p.N1.nodeType=='EVENT' and reads==0)
            p=_ChampionsSimulationDomainLogic:ProjectReplayNodeLayout(graph,{}, {graph=graph})
            assert(p.N1.nodeType=='MONSTER' and reads==1)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
