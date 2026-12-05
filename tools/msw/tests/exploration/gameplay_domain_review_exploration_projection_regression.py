"""Targeted Exploration regressions found by the gameplay domain review.

Executes authored mLua method bodies through mlua_test_harness; this is not a
substitute for Maker compilation.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class GameplayDomainReviewExplorationProjectionRegression(unittest.TestCase):
    def test_live_hidden_boss_projects_percent_not_boolean(self):
        h = create_harness()
        # Danger skulls (2026-10-24) are covered by exploration_danger_sense_regression.py.
        h.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildAdjacentDangerReads = function() return {tier = 'NONE', reads = {}} end}")
        h.load_class("PlayerRunStateClientProjectionSupportLogic", {"ProjectClientEnvironment", "IsBossEngagedForProjection", "CopyClientSafe"})
        h.lua.execute("""
            _ExplorationRuleCatalogLogic = {GetInteger=function(self, key)
                if key == 'MANUAL_BOSS_INITIAL_HP' then return 1000 end
                if key == 'MANUAL_DEFAULT_PORT_OPEN_TICK' then return 0 end
                if key == 'MANUAL_DEFAULT_PORT_OPEN_TURN' then return 0 end
                return 0
            end}
            _SystemTextCatalogLogic = {Get=function(self, key) return key end}
            local projected = _PlayerRunStateClientProjectionSupportLogic:ProjectClientEnvironment({
                bossHp=1000, bossMaxHp=1000,
                hiddenBoss={active=true, defeated=false, hp=250, maxHp=1000},
                weeklyMutation={id='NONE'}, earthquakeState={}, fogState={}
            })
            assert(type(projected.hiddenBossHealth.hpPercent) == 'number',
                'live hidden-boss hpPercent must remain a numeric percentage')
            assert(projected.hiddenBossHealth.hpPercent == 25,
                'hidden-boss percentage must be derived from persistent hp/maxHp')
        """)


class ResourceSiteFogProjectionRegression(unittest.TestCase):
    """Synthetic DTO coverage, not Maker/native JSON or normal-play evidence.

    HUD, environment and movement presentation are isolated. Authored fog sets,
    frozen-node lookup, graph projection, run wrapping and live auto response
    serialization are executed through the host harness.
    """

    def setUp(self):
        self.h = create_harness()
        # Danger skulls (2026-10-24) are covered by exploration_danger_sense_regression.py.
        self.h.lua.execute("_ExplorationDangerSensePolicyLogic = {BuildAdjacentDangerReads = function() return {tier = 'NONE', reads = {}} end}")
        self.h.load_class("ExplorationRunQueryLogic", {"GetNodeForRun", "IsRandomNode", "GetRandomNodeReveal", "GetBossNodeId"})
        self.h.load_class("PlayerRunStateClientProjectionSupportLogic", {"ProjectClientManual"})
        self.h.load_class("PlayerRunStateComponent", {"BuildClientRun"})
        self.h.load_class("MasterDataValueLogic", {"CopyJsonSafe"})
        self.h.load_class("ExplorationResultCodecLogic", {"Result"})
        self.h.load_class("ExplorationCheckpointCodecLogic", {"PendingBattle"})
        self.h.load_class("LiveAutoExplorationApplicationLogic", {"Response"})
        self.h.lua.execute("""
            local support = _PlayerRunStateClientProjectionSupportLogic
            support.BuildClientPartyProjection = function() return { schemaVersion = 1 } end
            support.ProjectClientEnvironment = function() return { schemaVersion = 1 } end
            support.ProjectClientNodeStates = function() return { schemaVersion = 1 } end
            _ManualExplorationProjectionPolicyLogic = { ProjectClientCombatDefeat = function() return nil end }
            -- The graph's "!" port; fog disclosure is what these tests judge.
            _ManualExplorationNodeFunctionLedgerSupportLogic = { IsArrivalReady = function() return false end }
            _ExplorationRunQueryLogic.BuildAvailableMoves = function() return {} end
            function fogRun()
                return { playerPartyId = 'P01', partyOrder = { 'P01' }, state = 'ACTIVE',
                    parties = { P01 = { nodeId = 'N01', visited = { N01 = true } } },
                    graph = { nodeOrder = { 'N01', 'N02', 'N03', 'N04' },
                        adjacency = { N01 = { 'N02', 'N03' }, N02 = { 'N01' },
                            N03 = { 'N01', 'N04' }, N04 = { 'N03' } } },
                    frozenNodeLayout = {
                        N01 = { nodeType = 'START', resourceSiteKind = 'NONE' },
                        N02 = { nodeType = 'FARMING', resourceSiteKind = 'ORE' },
                        N03 = { nodeType = 'FARMING', resourceSiteKind = 'SEALED_CHEST' },
                        N04 = { nodeType = 'FARMING', resourceSiteKind = 'ORE' }
                    }, environment = {} }
            end
            function fogNode(node, nodeType, kind)
                assert(node ~= nil and node.nodeType == nodeType)
                assert(node.resourceSiteKind == kind)
            end
        """)

    def test_unvisited_neighbors_mask_both_resource_types(self):
        self.h.lua.execute("""
            local run = fogRun()
            local graph = _PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(run).graph
            fogNode(graph.nodeLayout.N02, 'UNKNOWN', 'NONE')
            fogNode(graph.nodeLayout.N03, 'UNKNOWN', 'NONE')
            assert(graph.nodeLayout.N04 == nil)
            assert(run.frozenNodeLayout.N03.resourceSiteKind == 'SEALED_CHEST')
        """)

    def test_visited_and_current_nodes_preserve_resource_types(self):
        self.h.lua.execute("""
            local run = fogRun()
            run.parties.P01.visited.N02 = true
            run.parties.P01.nodeId = 'N03'
            local graph = _PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(run).graph
            fogNode(graph.nodeLayout.N02, 'FARMING', 'ORE')
            fogNode(graph.nodeLayout.N03, 'FARMING', 'SEALED_CHEST')
            fogNode(graph.nodeLayout.N04, 'UNKNOWN', 'NONE')
            assert(run.parties.P01.visited.N03 == nil)
        """)

    def test_event_disclosure_preserves_type_without_visiting(self):
        self.h.lua.execute("""
            local run = fogRun()
            run.parties.P01.eventRevealedNodes = { N03 = true }
            local graph = _PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(run).graph
            fogNode(graph.nodeLayout.N03, 'FARMING', 'SEALED_CHEST')
            fogNode(graph.nodeLayout.N02, 'UNKNOWN', 'NONE')
            fogNode(graph.nodeLayout.N04, 'UNKNOWN', 'NONE')
            assert(run.parties.P01.visited.N03 == nil)
            assert(run.parties.P01.eventRevealedNodes.N03 == true)
        """)

    def test_manual_projection_has_no_nested_empty_table(self):
        # Maker's JSONEncode rejects any nested empty table (LEA-3001 UnknownType). On 2026-10-11 an empty
        # routedRivalNotices list failed RequestGetManualRunDetail and blocked the account's saves.
        self.h.lua.execute("""
            _ExplorationRunQueryLogic.BuildAvailableMoves = function() return { 'N02' } end
            _PlayerRunStateClientProjectionSupportLogic.BuildClientPartyProjection = function()
                return { schemaVersion = 1, P01 = { partyId = 'P01' } }
            end
            local function noEmpty(value, path, depth)
                if type(value) ~= 'table' then return end
                assert(depth == 0 or next(value) ~= nil, 'LuaTableToJsonType.UnknownType at ' .. path)
                for key, child in pairs(value) do noEmpty(child, path .. '.' .. tostring(key), depth + 1) end
            end
            -- The synthetic fog graph has no presentation edges (a real frozen graph always does), so the
            -- graph subtree is left to the fog tests above; every other manual field is checked.
            local function noEmptyOutsideGraph(manual)
                for key, child in pairs(manual) do
                    if key ~= 'graph' then noEmpty(child, 'manual.' .. tostring(key), 1) end
                end
            end
            local run = fogRun()
            run.matchSummary = { partyCount = 1 }
            noEmptyOutsideGraph(_PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(run))
            run.routedRivalNotices = {}
            noEmptyOutsideGraph(_PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(run))
            run.routedRivalNotices = { { partyId = 'P02', nodeId = 'N02', tick = 3 } }
            local notices = _PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(run).routedRivalNotices
            assert(#notices == 1 and notices[1].partyId == 'P02' and notices[1].tick == nil)
        """)

    def test_live_auto_response_uses_same_disclosure_gate(self):
        self.h.lua.execute("""
            local run = fogRun()
            run.parties.P01.eventRevealedNodes = { N03 = true }
            local owner = { PlayerComponent = { ProfileCode = 'PRIVATE_OWNER' },
                GetComponent = function() return _PlayerRunStateComponent end }
            local job = { jobId = 'AUTO_FOG', seed = 123, version = 7,
                snapshot = { squadId = 'S01', memberIds = { 'C01' } } }
            local result = _LiveAutoExplorationApplicationLogic:Response(owner, job, { run = run })
            assert(result.ok and result.updateActiveVersion == false)
            local dto = _HttpService:JSONDecode(result.payloadJson)
            assert(dto.liveAuto == true and dto.version == 7 and dto.run.runId == 'AUTO_FOG')
            fogNode(dto.run.manual.graph.nodeLayout.N02, 'UNKNOWN', 'NONE')
            fogNode(dto.run.manual.graph.nodeLayout.N03, 'FARMING', 'SEALED_CHEST')
            fogNode(dto.run.manual.graph.nodeLayout.N04, 'UNKNOWN', 'NONE')
            assert(dto.run.seed == nil and dto.run.ownerProfileCode == nil)
            assert(run.frozenNodeLayout.N02.resourceSiteKind == 'ORE')
            assert(run.parties.P01.visited.N03 == nil)
        """)



if __name__ == "__main__":
    unittest.main(verbosity=2)
