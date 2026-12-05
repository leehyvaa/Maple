"""Central boss guard (2026-10-26): the real ManualExplorationBossGuardDomainLogic waits on its seat until a squad
is within BOSS_GUARD_DETECT_RADIUS links, chases it no farther than BOSS_GUARD_CHASE_RADIUS links from the seat,
and walks home once nobody is left. The node domain fights it where it stands and leaves the empty seat quiet.
Graph queries are the authored ExplorationRunQueryLogic; the shared-fight join is a port."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def harness():
    h = create_harness()
    h.lua.execute('''
        _MergedMidBossDomainLogic = { FindLivingAt = function() return '' end,
            HandleRoamingArrival = function() return '' end }
        _ExplorationResourceDeltaDomainLogic = { SetSupply = function(_, party, value) party.supply = value end }
        meets = {}
        _ManualExplorationNodeDomainLogic = { SupportHandleRoamingMainBoss = function(_, run, party, node)
            table.insert(meets, party.partyId .. '@' .. node.nodeId)
            return run.meetReason or 'BOSS_SESSION_WAITING' end }
    ''')
    h.load_class('ExplorationRunQueryLogic', {'GetNodeForRun', 'GetRunNeighbors', 'BuildAvailableMoves',
                                              'GetBossNodeId', 'GetMainBossNodeId', 'IsBossMovementLocked',
                                              'IsSharedBossNode', 'GetEncounterForRun'})
    h.load_class('ManualExplorationBossGuardDomainLogic')
    h.lua.execute('''
        -- Seat H with A1..A3 around it; B1 behind A1, B2 behind A2, a start seat ST behind A3; C1-C2 beyond B1.
        function makeRun()
            local types = { H = 'BOSS', A1 = 'RANDOM', A2 = 'MONSTER', A3 = 'EVENT', B1 = 'MONSTER', B2 = 'FARMING',
                ST = 'START', C1 = 'MONSTER', C2 = 'PORT' }
            local links = { { 'H', 'A1' }, { 'H', 'A2' }, { 'H', 'A3' }, { 'A1', 'B1' }, { 'A2', 'B2' }, { 'A3', 'ST' },
                { 'B1', 'C1' }, { 'C1', 'C2' } }
            local run = { runId = 'R', seed = 3, elapsedTicks = 0, autoMode = true, parties = {}, partyOrder = {},
                playerPartyId = 'P01', rules = { bossCombatMode = 'SHARED_INCREMENTAL_V1' },
                environment = { closedEdges = { schemaVersion = 1 }, bossEncounters = {} },
                frozenNodeLayout = {}, frozenEncounterLayout = { E_BOSS = { encounterId = 'E_BOSS', handlerKind = 'BOSS',
                    supplyDelta = -20, traceDelta = 12 } },
                graph = { adjacency = {}, nodeOrder = {}, edgeOrder = {}, bossNodeId = 'H' } }
            for id, kind in pairs(types) do
                run.frozenNodeLayout[id] = { nodeId = id, nodeType = kind, encounterId = 'E_' .. kind }
                run.graph.adjacency[id] = {}
                table.insert(run.graph.nodeOrder, id)
            end
            for index, link in ipairs(links) do
                table.insert(run.graph.edgeOrder, { edgeId = 'E' .. index, fromNodeId = link[1], toNodeId = link[2] })
                table.insert(run.graph.adjacency[link[1]], link[2])
                table.insert(run.graph.adjacency[link[2]], link[1])
            end
            return run
        end
        function addParty(run, id, nodeId)
            run.parties[id] = { partyId = id, state = 'ACTIVE', nodeId = nodeId, supply = 50, maxSupply = 60, trace = 0 }
            table.insert(run.partyOrder, id)
            return run.parties[id]
        end
        g = _ManualExplorationBossGuardDomainLogic
        q = _ExplorationRunQueryLogic
        function tick(run, n)
            local last = nil
            for _ = 1, n do
                run.elapsedTicks = run.elapsedTicks + 1
                last = g:AdvanceTick(run)
                assert(last.ok, tostring(last.code))
            end
            return last
        end
        pace = _ExplorationRuleCatalogLogic:GetInteger('MANUAL_ACTION_GAUGE_READY')
            // _ExplorationRuleCatalogLogic:GetInteger('HIDDEN_BOSS_DEFAULT_MOBILITY')
    ''')
    return h


class BossGuardChase(unittest.TestCase):
    def test_authored_radii(self):
        h = harness()
        h.lua.execute('''
            assert(_ExplorationRuleCatalogLogic:GetInteger('BOSS_GUARD_DETECT_RADIUS') == 2)
            assert(_ExplorationRuleCatalogLogic:GetInteger('BOSS_GUARD_CHASE_RADIUS') == 2)
        ''')

    def test_it_stays_home_until_a_squad_comes_within_two_links(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            tick(run, pace * 5)
            assert(run.environment.bossGuard == nil and q:GetMainBossNodeId(run) == 'H', 'no squad: no state, no move')
            local far = addParty(run, 'P02', 'C1')
            tick(run, pace * 5)
            assert(q:GetMainBossNodeId(run) == 'H' and run.environment.bossGuard == nil, 'three links is out of sight')
            -- A squad on a start seat two links out is seen but unreachable: the boss never stands on a start seat.
            far.nodeId = 'ST'
            tick(run, pace * 5)
            assert(q:GetMainBossNodeId(run) == 'H')
        ''')

    def test_it_chases_two_links_out_fights_there_and_walks_home(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            local npc = addParty(run, 'P02', 'B1')
            tick(run, pace)
            assert(q:GetMainBossNodeId(run) == 'A1' and run.environment.bossGuard.mode == 'CHASE')
            assert(q:IsSharedBossNode(run, 'A1') and q:IsSharedBossNode(run, 'H'), 'its node and its seat are shared')
            local last = tick(run, pace)
            assert(q:GetMainBossNodeId(run) == 'B1' and meets[1] == 'P02@B1', 'reached the squad two links out')
            assert(last.stopReason == 'BOSS_SESSION_WAITING')
            -- The squad slips past the leash before the fight starts; the boss does not follow.
            npc.nodeId = 'C1'
            tick(run, pace)
            assert(q:GetMainBossNodeId(run) == 'A1' and run.environment.bossGuard.mode == 'RETURN')
            tick(run, pace)
            assert(q:GetMainBossNodeId(run) == 'H' and run.environment.bossGuard == nil, 'home again, guard dropped')
            assert(#meets == 1)
        ''')

    def test_a_running_fight_or_lost_boss_holds_it_still(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            addParty(run, 'P02', 'A2')
            run.environment.bossEncounters['boss:MAIN:3'] = { bossKind = 'MAIN', state = 'ENGAGED' }
            tick(run, pace * 3)
            assert(q:GetMainBossNodeId(run) == 'H', 'an engaged fight freezes it')
            run.environment.bossEncounters['boss:MAIN:3'].state = 'IDLE'
            run.environment.invasionActive = true
            tick(run, pace * 3)
            assert(q:GetMainBossNodeId(run) == 'H', 'withdrawn by the invasion')
            run.environment.invasionActive = false
            run.environment.bossDefeated = true
            tick(run, pace * 3)
            assert(q:GetMainBossNodeId(run) == 'H', 'a slain boss stays put')
            run.environment.bossDefeated = false
            run.rules.bossCombatMode = ''
            tick(run, pace * 3)
            assert(q:GetMainBossNodeId(run) == 'H', 'legacy session runs keep the fixed boss')
        ''')

    def test_reaching_the_player_and_a_busy_squad(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            local busy = addParty(run, 'P02', 'A3')
            busy.pendingActivity = { kind = 'EVENT' }
            tick(run, pace)
            assert(q:GetMainBossNodeId(run) == 'A3' and #meets == 0, 'a busy squad is not met yet')
            busy.pendingActivity = { kind = 'NONE' }
            tick(run, pace)
            assert(meets[1] == 'P02@A3', 'once free, the hunted squad on its node is met')
            run.parties.P02 = nil
            run.partyOrder = {}
            local player = addParty(run, 'P01', 'A2')
            run.meetReason = 'REPLAY'
            local stop = nil
            for _ = 1, pace * 3 do
                stop = tick(run, 1)
                if stop.stopReason == 'REPLAY' then break end
            end
            assert(stop.stopReason == 'REPLAY' and meets[#meets] == 'P01@A2', 'the player gets its placement')
        ''')

    def test_runs_without_a_guard_state_keep_the_boss_on_its_seat(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            assert(q:GetMainBossNodeId(run) == 'H')
            run.environment.bossGuard = { schemaVersion = 1, nodeId = '' }
            assert(q:GetMainBossNodeId(run) == 'H')
            run.environment.bossGuard = nil
            assert(not q:IsBossMovementLocked(run, 'MAIN'))
            run.parties.P01 = { partyId = 'P01', state = 'ACTIVE', nodeId = 'A1',
                pendingSharedBoss = { bossKind = 'MAIN', bossInstanceId = 'boss:MAIN:3' } }
            assert(q:IsBossMovementLocked(run, 'MAIN'), 'a pending placement locks the main boss')
        ''')


class BossGuardNodeHandling(unittest.TestCase):
    def node_harness(self):
        h = harness()
        h.lua.execute('''
            joins = {}
            _SharedBossEncounterDomainLogic = { TryJoinFromLegacy = function(_, run, party, kind)
                table.insert(joins, party.partyId .. ':' .. kind .. '@' .. party.nodeId)
                return { ok = true, joined = true, code = 'OK' } end }
            _ManualExplorationNodeDomainLogic = nil
        ''')
        h.load_class('ManualExplorationNodeDomainLogic', {'SupportHandleRoamingMainBoss', 'SupportHandleCombatNode'})
        return h

    def test_the_empty_seat_is_quiet_and_the_boss_fights_where_it_stands(self):
        h = self.node_harness()
        h.lua.execute('''
            local n = _ManualExplorationNodeDomainLogic
            local run = makeRun()
            local party = addParty(run, 'P02', 'H')
            run.environment.bossGuard = { schemaVersion = 1, nodeId = 'A1' }
            local seat = run.frozenNodeLayout.H
            assert(n:SupportHandleCombatNode(run, party, seat, run.frozenEncounterLayout.E_BOSS, {}) == 'USER_CHOICE')
            assert(party.supply == 50 and party.trace == 0 and #joins == 0, 'no cost and no join on the empty seat')
            assert(n:SupportHandleRoamingMainBoss(run, party, seat) == '', 'the seat itself is not a roaming meet')
            party.nodeId = 'A1'
            assert(n:SupportHandleRoamingMainBoss(run, party, run.frozenNodeLayout.A1) == 'BOSS_SESSION_WAITING')
            assert(joins[1] == 'P02:MAIN@A1' and party.supply == 30 and party.trace == 12, 'the seat costs come along')
            assert(n:SupportHandleRoamingMainBoss(run, party, run.frozenNodeLayout.A2) == '', 'not where it stands')
            -- Home again: the seat fights as before.
            run.environment.bossGuard = nil
            party.nodeId = 'H'
            assert(n:SupportHandleCombatNode(run, party, seat, run.frozenEncounterLayout.E_BOSS, {}) == 'BOSS_SESSION_WAITING')
            assert(joins[2] == 'P02:MAIN@H')
        ''')


if __name__ == '__main__':
    unittest.main()
