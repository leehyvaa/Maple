"""An eroded port must leave auto and manual-NPC escape candidate lists.

Executes the authored erosion, node projection, and escape-route methods in the
host mLua harness, including landmark projection and exit validation. Persistence and Maker are not exercised.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ErodedPortEscapeCandidatesRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name, methods in {
            "AutoExplorationPathfindingLogic": {"GetKnownEscapeNodes", "FindNearestEscapeRoute"},
            "ExplorationRunQueryLogic": {"GetNodeForRun", "GetBossNodeId"},
            "PlayerRunStateClientProjectionSupportLogic": {"ProjectMapLandmarks"},
            "DimensionalInvasionDomainLogic": {"IsEroded", "ErodeNode"},
            "ManualExplorationNodeFunctionLedgerSupportLogic": {"SupportClearDeferredNodeFunction"},
            "AsyncSnapshotLogic": {"CopyValue"},
        }.items():
            cls.h.load_class(name, methods)
        cls.lua.execute("""
            _AutoExplorationPolicyCatalogLogic = {
                GetInteger = function(_, key)
                    if key == 'DEFAULT_PORT_OPEN_TICK' then return 200 end
                    if key == 'DEFAULT_PORT_OPEN_TURN' then return 20 end
                    if key == 'PATH_COST_INFINITY' or key == 'PATH_COST_10_INFINITY' then return 1000000 end
                    return 30
                end,
                GetEscapeFallbackTicks = function() return 30 end
            }
            function makeRun()
                local player = { partyId = 'P01', state = 'ACTIVE', nodeId = 'S0',
                    knownPortNodes = { schemaVersion = 1, P1 = true, P2 = true },
                    discoveredNodeTypes = { schemaVersion = 1, P1 = 'PORT', P2 = 'PORT', B0 = 'BOSS' },
                    pendingActivity = { kind = 'NONE' } }
                local npc = { partyId = 'P02', state = 'ACTIVE', nodeId = 'P1',
                    knownPortNodes = { schemaVersion = 1, P1 = true },
                    discoveredNodeTypes = { schemaVersion = 1, P1 = 'PORT' },
                    pendingActivity = { kind = 'NONE' } }
                local run = { autoMode = false, playerPartyId = 'P01', elapsedTicks = 100, turn = 5,
                    environment = { portClockVersion = 2, portOpenTick = 200,
                        portsUsed = { schemaVersion = 1, P2 = true }, centralGateOpen = true },
                    frozenNodeLayout = {
                        S0 = { nodeId = 'S0', nodeType = 'START' },
                        P1 = { nodeId = 'P1', nodeType = 'PORT' },
                        P2 = { nodeId = 'P2', nodeType = 'PORT' },
                        P3 = { nodeId = 'P3', nodeType = 'PORT' },
                        B0 = { nodeId = 'B0', nodeType = 'BOSS' } },
                    parties = { P01 = player, P02 = npc }, nodeStates = {} }
                return run, player, npc
            end
            function byId(entries)
                local result = {}
                for _, entry in ipairs(entries) do result[entry.nodeId] = entry end
                return result
            end
        """)

    def setUp(self):
        self.lua.execute("run, player, npc = makeRun()")

    def test_live_discovered_used_unknown_and_central_gate_remain_distinct(self):
        self.lua.execute("""
            local before = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true))
            assert(before.P1 and before.P1.exitKind == 'FORMAL_PORT'
                and before.P1.restOnly and not before.P1.usable)
            -- 2026-10-17: a used port is single-use; it remains only a rest stop, never an exit.
            assert(before.P2 and before.P2.exitKind == 'FORMAL_PORT'
                and before.P2.restOnly and not before.P2.usable)
            assert(before.P3 == nil)
            assert(before.B0 and before.B0.exitKind == 'CENTRAL_GATE' and before.B0.usable)
            local exits = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, false))
            assert(exits.P1 == nil and exits.P2 == nil and exits.B0 and exits.P3 == nil)
            run.elapsedTicks = 200
            local opened = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, false))
            assert(opened.P1 and opened.P1.exitKind == 'FORMAL_PORT' and opened.P1.usable)
            assert(opened.P2 == nil)
        """)

    def test_spent_rest_stop_and_spent_gate_leave_the_shelter_list(self):
        # 2026-10-19: a used port this squad already supplied at gives neither exit nor supply, so the retreat
        # walks to the next rest. 2026-10-24: AI squads never camp, so a closed port supplied at leaves the
        # shelter list too until it opens; then it returns as a usable exit.
        self.lua.execute("""
            player.restSupplyClaimed = { schemaVersion = 1, P1 = true, P2 = true }
            local spent = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true))
            assert(spent.P1 == nil, 'a closed port already supplied at is not a shelter')
            assert(spent.P2 == nil, 'a used port already supplied at is not a shelter')
            run.elapsedTicks = 200
            local opened = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true))
            assert(opened.P1 and opened.P1.usable, 'the supplied port returns once it opens')
            run.elapsedTicks = 100
            player.restSupplyClaimed = { schemaVersion = 1, P1 = true }
            assert(byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true)).P2 ~= nil,
                'a used port still supplies a squad that has not rested there')
            -- The single-use central gate leaves the list once a squad went through.
            run.environment.centralGateUsed = true
            assert(byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true)).B0 == nil)
        """)

    def test_discovered_rest_node_is_a_shelter_until_supplied(self):
        # 2026-10-24: retreats also walk to discovered REST nodes; one this squad supplied at, or an eroded one, is skipped.
        self.lua.execute("""
            run.frozenNodeLayout.R1 = { nodeId = 'R1', nodeType = 'REST' }
            player.discoveredNodeTypes.R1 = 'REST'
            local rests = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true))
            assert(rests.R1 and rests.R1.exitKind == 'REST_NODE' and rests.R1.restOnly and not rests.R1.usable)
            assert(byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, false)).R1 == nil,
                'a rest node is never an exit')
            player.restSupplyClaimed = { schemaVersion = 1, R1 = true }
            assert(byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true)).R1 == nil)
            player.restSupplyClaimed = nil
            run.frozenNodeLayout.R1.nodeType = 'MONSTER'
            assert(byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true)).R1 == nil)
        """)

    def test_actual_erosion_excludes_stale_port_without_erasing_intel_or_gate(self):
        self.lua.execute("""
            assert(_DimensionalInvasionDomainLogic:ErodeNode(run, 'P1', 100))
            assert(player.knownPortNodes.P1 and npc.knownPortNodes.P1)
            assert(player.discoveredNodeTypes.P1 == 'MONSTER')
            assert(_ExplorationRunQueryLogic:GetNodeForRun(run, 'P1').nodeType == 'MONSTER')
            local beforeOpen = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, true))
            assert(beforeOpen.P1 == nil and beforeOpen.P2 and beforeOpen.B0)
            run.elapsedTicks = 200
            local afterOpen = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, false))
            assert(afterOpen.P1 == nil and afterOpen.P2 == nil and afterOpen.B0)
            assert(_DimensionalInvasionDomainLogic:ErodeNode(run, 'P2', 200))
            local onlyGate = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, player, false))
            assert(onlyGate.P1 == nil and onlyGate.P2 == nil and onlyGate.B0)
        """)

    def test_manual_npc_route_rejects_its_current_eroded_port(self):
        self.lua.execute("""
            local shelter = _AutoExplorationPathfindingLogic:FindNearestEscapeRoute(run, npc, npc.nodeId, true)
            assert(shelter.ok and shelter.nodeId == 'P1' and shelter.restOnly)
            assert(_DimensionalInvasionDomainLogic:ErodeNode(run, 'P1', 100))
            assert(npc.knownPortNodes.P1 and npc.nodeId == 'P1')
            local after = _AutoExplorationPathfindingLogic:FindNearestEscapeRoute(run, npc, npc.nodeId, true)
            assert(not after.ok and after.nodeId == '')
            npc.nodeId = 'P3'
            npc.knownPortNodes = { schemaVersion = 1 }
            npc.discoveredNodeTypes = { schemaVersion = 1 }
            local current = byId(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(run, npc, true))
            assert(current.P3 and current.P3.restOnly and current.P1 == nil)
        """)

    def test_eroded_central_gate_disappears_from_landmarks_without_resetting_its_history(self):
        self.h.load_class('ManualExplorationCommandDomainLogic', {'ValidateApplyCommandPreconditions'})
        self.lua.execute("""
            _ManualExplorationRunDomainLogic={EnsureGraphSchema=function()return true end}
            _ManualExplorationPartyDomainLogic={EnsureDiscoveredNodeTypes=function()end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end}
            run.graph={bossNodeId='B0',nodeOrder={'S0','P1','P2','B0'}}
            run.environment.invasionActive=true
            local projection=_PlayerRunStateClientProjectionSupportLogic
            local opened=byId(projection:ProjectMapLandmarks(run))
            assert(opened.B0.kind=='PORT' and opened.B0.state=='OPEN')
            run.environment.centralGateUsed=true
            assert(byId(projection:ProjectMapLandmarks(run)).B0.state=='CLOSED')
            run.environment.centralGateUsed=nil
            assert(_DimensionalInvasionDomainLogic:ErodeNode(run,'B0',100))
            assert(byId(projection:ProjectMapLandmarks(run) or {}).B0==nil)
            player.nodeId='B0'
            local denied=_ManualExplorationCommandDomainLogic:ValidateApplyCommandPreconditions(
                run,'P01','USE_CENTRAL_GATE','',1,'','')
            assert(not denied.ok and denied.failure.code=='INVASION_ESCAPE_BLOCKED')
            run.elapsedTicks=200
            run.environment.centralGateUsed=true
            local before=_HttpService:JSONEncode(run)
            local rows=byId(projection:ProjectMapLandmarks(run))
            assert(rows.B0==nil and rows.P1.state=='OPEN' and rows.P2.state=='CLOSED')
            assert(_HttpService:JSONEncode(run)==before,'projection preserves erosion and gate-use history')
        """)


if __name__ == "__main__":
    unittest.main()
