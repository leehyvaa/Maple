"""Authored frozen graph validation and publication preflight; JSON/copy are host ports.

Synthetic V3 snapshots cover stored topology and a nodes/edges-only legacy shape.
No mutable catalog, live DB, Maker, or full simulation is exercised.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class FrozenLayoutTopologyRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('ExplorationFrozenLayoutSupportLogic', {
            'BuildGraphFromLayoutSnapshot', 'ValidateFrozenLayoutNodes',
            'ValidateFrozenLayoutAdjacency', 'ValidateFrozenLayoutReachability',
            'ValidateFrozenLayoutSnapshot', 'ApplyFrozenDispatchSnapshot',
            'ValidateSessionNodeLayoutGraphEdges'})
        cls.lua.globals().canonical_json = lambda raw: json.dumps(json.loads(raw), sort_keys=True)
        cls.lua.execute('''
            _AsyncSnapshotLogic={CopyValue=function(_,value)return copy(value)end}
            _DungeonCatalogLogic={GetNode=function()error('mutable catalog lookup')end}
            _ExplorationFrozenLayoutSupportLogic.ApplyFrozenDispatchMetadata=function(_,run,layout)
                publications=publications+1;run.graph=copy(layout.graph)
                return {ok=true,code='OK'} end
            function fixture()
                publications=0
                return {schemaVersion=3,nodeLayoutVersion=2,partyCount=1,
                    nodeMapId='saved-map',dungeonId='saved-dungeon',layoutFingerprint='retain-me',
                    nodes={{nodeId='S',nodeType='START',deterministicSalt=1},
                        {nodeId='E',nodeType='EVENT',deterministicSalt=2},
                        {nodeId='B',nodeType='BOSS',deterministicSalt=3}},
                    startOrder={'S'},edges={{fromNodeId='S',toNodeId='E',cost=1},
                        {fromNodeId='E',toNodeId='B',cost=1}},
                    graph={schemaVersion=1,nodeOrder={'S','E','B'},startOrder={'S'},
                        nodeCount=3,partyCount=1,activeNodes={S=true,E=true,B=true},
                        adjacency={S={'E'},E={'S','B'},B={'E'}},bossNodeId='B',hiddenBossNodeId='E'}}
            end
            function validate(layout)
                return _ExplorationFrozenLayoutSupportLogic:ValidateFrozenLayoutSnapshot(layout)
            end
            function snapshot(value)return canonical_json(_HttpService:JSONEncode(value))end
        ''')

    def test_supported_embedded_and_legacy_edge_graph_roundtrip_are_pure(self):
        self.lua.execute('''
            for _,embedded in ipairs({true,false}) do
                local layout=fixture();if not embedded then layout.graph=nil end
                local before=snapshot(layout)
                layout=_HttpService:JSONDecode(_HttpService:JSONEncode(layout))
                local result=validate(layout)
                assert(result.ok and #result.graph.nodeOrder==3 and result.graph.bossNodeId=='B')
                assert(result.graph.adjacency.S[1]=='E' and result.graph.adjacency.B[1]=='E')
                assert(snapshot(layout)==before and validate(layout).ok)
                result.graph.adjacency.S[1]='changed-copy'
                assert(snapshot(layout)==before)
            end
        ''')

    def test_node_order_is_a_unique_complete_projection_of_frozen_nodes(self):
        self.lua.execute('''
            for _,order in ipairs({{'S','E','B','B'},{'S','B'}}) do
                local layout=fixture();layout.graph.nodeOrder=order;layout.graph.nodeCount=#order
                local before=snapshot(layout)
                local result=validate(layout)
                assert(not result.ok and result.code=='FROZEN_NODE_REF_INVALID')
                assert(snapshot(layout)==before)
            end
        ''')

    def test_adjacency_edges_are_unique_complete_and_reciprocal(self):
        self.lua.execute('''
            for _,mode in ipairs({'DUPLICATE','MISSING','ASYMMETRIC','FOREIGN','SELF'}) do
                local layout=fixture()
                if mode=='DUPLICATE' then layout.graph.adjacency.S={'E','E'}
                elseif mode=='MISSING' then layout.graph.adjacency.B=nil
                elseif mode=='ASYMMETRIC' then layout.graph.adjacency.B={}
                elseif mode=='FOREIGN' then layout.graph.adjacency.S={'outside'}
                else layout.graph.adjacency.S={'S'} end
                local before=snapshot(layout)
                local result=validate(layout)
                assert(not result.ok and string.sub(result.code,1,17)=='FROZEN_ADJACENCY_',mode)
                assert(snapshot(layout)==before)
            end
        ''')

    def test_malformed_shape_returns_failure_before_any_publication(self):
        self.lua.execute('''
            for _,mode in ipairs({'STARTS','ORDER'}) do
                local layout=fixture()
                if mode=='STARTS' then layout.graph.startOrder=nil
                else layout.graph.nodeOrder={'S','E','B','B'} end
                local run={graph={preserved=true},environment={saved=true}}
                local before=snapshot(run)
                local delivered,result=pcall(_ExplorationFrozenLayoutSupportLogic.ApplyFrozenDispatchSnapshot,
                    _ExplorationFrozenLayoutSupportLogic,run,{dungeonLayout=layout})
                assert(delivered and not result.ok,mode)
                assert(publications==0 and snapshot(run)==before)
            end
        ''')

    def test_new_session_validation_keeps_existing_adjacency_failure_codes(self):
        self.lua.execute('''
            local expected={DUPLICATE='EDGE_INVALID',MISSING='MISSING',
                ASYMMETRIC='ASYMMETRIC',FOREIGN='ROW_INVALID'}
            for mode,code in pairs(expected) do
                local graph=fixture().graph
                if mode=='DUPLICATE' then graph.adjacency.S={'E','E'}
                elseif mode=='MISSING' then graph.adjacency.B=nil
                elseif mode=='ASYMMETRIC' then graph.adjacency.B={}
                else graph.adjacency.outside={} end
                local before=snapshot(graph)
                local result=_ExplorationFrozenLayoutSupportLogic:ValidateSessionNodeLayoutGraphEdges(
                    graph,{S=true,E=true,B=true})
                assert(not result.ok and result.code=='NODE_LAYOUT_ADJACENCY_'..code,mode)
                assert(snapshot(graph)==before)
            end
            local graph=fixture().graph
            assert(_ExplorationFrozenLayoutSupportLogic:ValidateSessionNodeLayoutGraphEdges(
                graph,{S=true,E=true,B=true}).ok)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
