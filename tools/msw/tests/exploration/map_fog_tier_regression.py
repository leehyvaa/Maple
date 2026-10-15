"""Map darkness tiers: what the party saw stays as a dim, anonymous memory.

The node in view and its neighbors are BRIGHT; visited nodes and nodes seen from a visited node are DIM;
the rest of the server's disclosure stays dark. A DIM node the party never stood on shows only that it
exists (no kind, no RANDOM "!", no altar flash) (2026-10-13).
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MapFogTierRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationMapViewPolicyLogic', {'NodeFogTier', 'BuildNodeDTOs'})
        self.lua = self.h.lua
        self.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _DimensionalInvasionDomainLogic={IsEroded=function() return false end}
            local policy=_ManualExplorationMapViewPolicyLogic
            policy.GetPresentationNodes=function(_,m) return m.graph.presentationNodes end
            policy.GetNodePosition=function() return Vector2(0,0) end
            policy.GetCanonicalNodeType=function(_,m,id) return m.graph.nodeLayout[id].nodeType end
            policy.BuildBossNodeHealth=function() return {visible=false} end
            -- A(start) - C(current); A also leads to D (RANDOM, ready) and B; C leads to E. F is disclosed
            -- by the server but joined to nothing the party stood on.
            function fogRun()
                local manual={graph={
                    adjacency={A={'C','D','B'},C={'A','E'}},
                    activeNodes={A=true,B=true,C=true,D=true,E=true,F=true},
                    nodeLayout={A={nodeType='START'},B={nodeType='REST'},C={nodeType='FARMING'},
                        D={nodeType='RANDOM',randomNode=true,randomReady=true},E={nodeType='ALTAR'},F={nodeType='REST'}},
                    presentationNodes={{nodeId='A'},{nodeId='B'},{nodeId='C'},{nodeId='D'},{nodeId='E'},{nodeId='F'}}},
                    environment={hiddenBossHealth={summonNodeId='B',spawnFlashTick=9}}}
                local party={nodeId='C',visited={A=true,C=true},discoveredNodeTypes={A='START',C='FARMING'}}
                return manual,party
            end
            function dtos(manual,party,moves)
                local byId={}
                for _,dto in ipairs(policy:BuildNodeDTOs(manual,party,moves or {E=true,A=true})) do byId[dto.nodeId]=dto end
                return byId
            end
        ''')

    def test_neighbors_of_visited_nodes_are_remembered(self):
        self.lua.execute('''
            local m,p=fogRun();local d=dtos(m,p)
            assert(d.C.fogTier=='BRIGHT' and d.E.fogTier=='BRIGHT' and d.A.fogTier=='BRIGHT')
            assert(d.B.fogTier=='DIM' and d.B.active, 'neighbor of a visited node must stay as a dim memory')
            assert(d.D.fogTier=='DIM' and d.D.active)
            assert(d.F.fogTier=='HIDDEN' and not d.F.active, 'a node joined to nothing visited stays dark')
        ''')

    def test_remembered_node_reveals_nothing_about_its_kind(self):
        self.lua.execute('''
            local m,p=fogRun();local d=dtos(m,p)
            assert(d.D.randomReady==false, 'RANDOM "!" leaked on a remembered node')
            assert(d.B.altarFlashTick==0, 'altar flash leaked on a remembered node')
            assert(d.B.wasVisited==false and d.D.wasVisited==false)
            assert(d.B.discoveredType==nil and d.D.discoveredType==nil)
        ''')

    def test_destination_neighbors_wait_for_arrival(self):
        self.lua.execute('''
            local m,p=fogRun()
            -- Walking C -> E: the snapshot already stands on E, the camera still observes C.
            m.adjacency=nil;m.graph.adjacency.E={'C','F'};p.nodeId='E';p.visited.E=true
            m.presentationObservationNodeId='C'
            local d=dtos(m,p,{})
            assert(d.F.fogTier=='HIDDEN', 'destination neighbor revealed before arrival')
            m.presentationObservationNodeId=nil
            d=dtos(m,p,{})
            assert(d.F.fogTier=='BRIGHT')
        ''')


if __name__ == '__main__':
    unittest.main()
