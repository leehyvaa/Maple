"""Roaming merged mid-boss (2026-10-26): the real MergedMidBossDomainLogic patrols within
MERGED_MID_BOSS_PATROL_RADIUS of its seat, chases a squad on a connected node only inside
MERGED_MID_BOSS_CHASE_RADIUS, walks back afterwards, fights whoever it meets or who meets it, and opens its
port on the node it falls on. Graph queries are the authored ExplorationRunQueryLogic; combat is a port."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def harness():
    h = create_harness()
    h.lua.execute('''
        _ExplorationRunVersionLogic = { BuildMonsterBattleKeyV1 = function(_, run, party, pending)
            return 'K:' .. party.partyId .. ':' .. pending.nodeId end }
        _ExplorationResourceDeltaDomainLogic = { SetSupply = function(_, party, value) party.supply = value end }
        _DungeonCatalogLogic = { GetEncounter = function(_, id) return { encounterId = id, handlerKind = 'PORT' } end }
        npcFights = {}
        _AutoExplorationCombatLogic = { ResolveAutoMonsterBattle = function(_, run, party)
            table.insert(npcFights, party.partyId .. '@' .. party.nodeId)
            party.pendingNodeBattle = nil
            return 'NONE' end }
    ''')
    h.load_class('DeterministicRandomLogic', {'HashV1'})
    h.load_class('ExplorationRunQueryLogic', {'GetNodeForRun', 'GetRunNeighbors', 'BuildAvailableMoves',
                                              'IsSharedBossNode', 'GetEncounterForRun'})
    h.load_class('MergedMidBossDomainLogic')
    h.lua.execute('''
        -- Seat S0 heads a chain S0-C1-C2-C3-C4-C5; C1 also links to a start seat ST and C2 to the boss BS.
        -- The other lair Z0 hangs off C5.
        function makeRun()
            local types = { S0 = 'MID_BOSS', C1 = 'RANDOM', C2 = 'MONSTER', C3 = 'FARMING', C4 = 'EVENT',
                C5 = 'MONSTER', ST = 'START', BS = 'BOSS', Z0 = 'MID_BOSS' }
            local links = { { 'S0', 'C1' }, { 'C1', 'C2' }, { 'C2', 'C3' }, { 'C3', 'C4' }, { 'C4', 'C5' },
                { 'C1', 'ST' }, { 'C2', 'BS' }, { 'C5', 'Z0' } }
            local run = { runId = 'R', dungeonId = 'DUN_MERGED', seed = 7, elapsedTicks = 0,
                environment = { closedEdges = { schemaVersion = 1 } },
                parties = {}, partyOrder = {}, playerPartyId = 'P01', frozenNodeLayout = {},
                frozenEncounterLayout = { E_MID_BOSS = { encounterId = 'E_MID_BOSS', handlerKind = 'MID_BOSS',
                    supplyDelta = -16, traceDelta = 10 } },
                graph = { adjacency = {}, nodeOrder = {}, edgeOrder = {}, bossNodeId = 'BS' } }
            for id, kind in pairs(types) do
                run.frozenNodeLayout[id] = { nodeId = id, nodeType = kind,
                    encounterId = kind == 'MID_BOSS' and 'E_MID_BOSS' or ('E_' .. kind) }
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
        -- Runs ticks until the seat's mid-boss has moved `steps` more times; returns the nodes it stood on.
        function walk(run, seat, steps)
            local m = _MergedMidBossDomainLogic
            local path = {}
            local start = (m:GetState(run, seat).actionIndex or 0)
            local guard = 0
            while (m:GetState(run, seat).actionIndex or 0) < start + steps do
                guard = guard + 1
                assert(guard < 100000, 'mid-boss never acted')
                run.elapsedTicks = run.elapsedTicks + 1
                local result = m:AdvanceTick(run)
                assert(result.ok, tostring(result.code))
                if (m:GetState(run, seat).actionIndex or 0) > start + #path then
                    table.insert(path, m:GetNodeId(run, seat))
                end
            end
            return path
        end
        m = _MergedMidBossDomainLogic
    ''')
    return h


class MergedMidBossRoaming(unittest.TestCase):
    def test_authored_radii(self):
        h = harness()
        h.lua.execute('''
            assert(_ExplorationRuleCatalogLogic:GetInteger('MERGED_MID_BOSS_PATROL_RADIUS') == 2)
            assert(_ExplorationRuleCatalogLogic:GetInteger('MERGED_MID_BOSS_CHASE_RADIUS') == 3)
        ''')

    def test_patrols_inside_two_links_of_its_seat_and_off_landmarks(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            local seen = {}
            for _, nodeId in ipairs(walk(run, 'S0', 200)) do
                assert(nodeId == 'S0' or nodeId == 'C1' or nodeId == 'C2', 'left the patrol radius: ' .. nodeId)
                seen[nodeId] = true
            end
            assert(seen.S0 and seen.C1 and seen.C2, 'patrol covers its radius')
            -- Gauge pace is the hidden boss's: one step per MANUAL_ACTION_GAUGE_READY / HIDDEN_BOSS_DEFAULT_MOBILITY.
            local pace = _ExplorationRuleCatalogLogic:GetInteger('MANUAL_ACTION_GAUGE_READY')
                // _ExplorationRuleCatalogLogic:GetInteger('HIDDEN_BOSS_DEFAULT_MOBILITY')
            assert(run.elapsedTicks == 200 * pace, 'ticks ' .. run.elapsedTicks)
            -- The far lair is a seat too and patrols on its own.
            assert(m:GetState(run, 'Z0').actionIndex == 200)
        ''')

    def test_chases_onto_a_squad_but_never_past_three_links_then_walks_home(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            -- Only one lair here: the far one would patrol onto C4 itself.
            run.frozenNodeLayout.Z0.nodeType = 'MONSTER'
            local npc = addParty(run, 'P02', 'C3')
            local state = m:GetState(run, 'S0')
            state.nodeId = 'C2'
            walk(run, 'S0', 1)
            assert(m:GetNodeId(run, 'S0') == 'C3', 'chased onto the squad at three links')
            assert(npcFights[1] == 'P02@C3', 'the AI squad fought it there')
            assert(npc.supply == 34 and npc.trace == 10, 'the lair costs come with the fight')
            -- Beyond the leash: the boss at C3 sees a squad on C4 (four links) and does not follow.
            npc.nodeId = 'C4'
            local before = #npcFights
            local path = walk(run, 'S0', 1)
            assert(path[1] == 'C2', 'walks back toward its seat, got ' .. tostring(path[1]))
            assert(#npcFights == before, 'no fight beyond the leash')
            assert(state.mode == 'RETURN')
            walk(run, 'S0', 1)
            assert(state.mode == 'PATROL', 'back inside the patrol radius')
        ''')

    def test_reaching_the_player_stops_the_clock_with_a_seat_tagged_fight(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            local player = addParty(run, 'P01', 'C1')
            m:GetState(run, 'S0').actionGauge = 99
            local result = m:AdvanceTick(run)
            assert(result.ok and result.stopReason == 'REPLAY')
            local pending = player.pendingNodeBattle
            assert(pending.encounterKind == 'MID_BOSS' and pending.nodeId == 'C1' and pending.midBossSeatId == 'S0')
            assert(m:GetSeatId(pending, 'C1') == 'S0')
            -- While that fight is pending the mid-boss holds still.
            for _ = 1, 100 do assert(m:AdvanceTick(run).stopReason == 'NONE') end
            assert(m:GetNodeId(run, 'S0') == 'C1' and m:IsEngaged(run, 'S0'))
        ''')

    def test_stepping_onto_it_fights_first_and_the_empty_lair_is_quiet(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            local party = addParty(run, 'P02', 'C2')
            m:GetState(run, 'S0').nodeId = 'C2'
            assert(m:HandleRoamingArrival(run, party, run.frozenNodeLayout.C2) == 'REPLAY')
            assert(party.pendingNodeBattle.midBossSeatId == 'S0' and party.supply == 34)
            local other = addParty(run, 'P03', 'S0')
            assert(m:HandleRoamingArrival(run, other, run.frozenNodeLayout.S0) == '', 'nothing roams on the lair')
            assert(m:HandleArrival(run, other, run.frozenNodeLayout.S0) == 'NODE_CONSUMED', 'empty lair')
            assert(other.pendingNodeBattle == nil and other.supply == 50, 'no lair cost without the fight')
            -- Home again, the lair seat fights as before.
            m:GetState(run, 'S0').nodeId = 'S0'
            assert(m:HandleArrival(run, other, run.frozenNodeLayout.S0) == 'REPLAY')
            assert(other.pendingNodeBattle.nodeId == 'S0' and other.pendingNodeBattle.midBossSeatId == 'S0')
        ''')

    def test_the_port_opens_where_it_falls(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            local party = addParty(run, 'P01', 'C1')
            m:GetState(run, 'S0').nodeId = 'C1'
            m:Engage(run, party, 'S0', 'C1')
            party.lastCombatReplay = { bossMaxHpTotal = 100, bossHpRemaining = 0 }
            m:ResolveBattle(run, party, true)
            local state = m:GetState(run, 'S0')
            assert(state.defeated == true and state.nodeId == 'C1')
            local port = run.frozenNodeLayout.C1
            assert(port.nodeType == 'PORT' and port.encounterId == 'E_PORT' and port.midBossPort == true
                and port.randomOrigin == nil)
            assert(m:IsMidBossPortOpen(run, 'C1') and not m:IsMidBossPortOpen(run, 'S0'))
            assert(run.frozenNodeLayout.S0.nodeType == 'MID_BOSS', 'the lair keeps its name')
            assert(m:FindLivingAt(run, 'C1') == '' and m:FindLivingAt(run, 'S0') == '')
            local visitor = addParty(run, 'P02', 'S0')
            assert(m:HandleArrival(run, visitor, run.frozenNodeLayout.S0) == 'NODE_CONSUMED')
            local before = state.actionIndex or 0
            for _ = 1, 100 do m:AdvanceTick(run) end
            assert((state.actionIndex or 0) == before, 'a slain mid-boss never moves')
        ''')

    def test_runs_and_fights_saved_before_roaming_still_read(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun()
            -- 2026-10-24 state: no position, gauge or index; a pending fight keyed only by the seat node.
            run.environment.midBosses = { schemaVersion = 1, S0 = { remainingBp = 4000, defeated = false } }
            assert(m:GetNodeId(run, 'S0') == 'S0' and m:FindLivingAt(run, 'S0') == 'S0')
            local party = addParty(run, 'P01', 'S0')
            party.pendingNodeBattle = { nodeId = 'S0', encounterKind = 'MID_BOSS', repeatRewardBp = 10000 }
            assert(m:GetSeatId(party.pendingNodeBattle, 'S0') == 'S0' and m:IsEngaged(run, 'S0'))
            local encounter = { monsters = { { boss = true, maxHp = 1000, hp = 1000 } } }
            m:ApplyPersistentHpToEncounter(run, encounter, m:GetSeatId(party.pendingNodeBattle, 'S0'))
            assert(encounter.monsters[1].hp == 400)
            party.lastCombatReplay = { bossMaxHpTotal = 1000, bossHpRemaining = 0 }
            m:ResolveBattle(run, party, true)
            assert(run.frozenNodeLayout.S0.nodeType == 'PORT' and m:IsMidBossPortOpen(run, 'S0'))
            -- A classic layout has no MID_BOSS seat and no mid-boss state, so nothing is listed or created.
            local classic = makeRun()
            classic.frozenNodeLayout.S0.nodeType = 'MONSTER'
            classic.frozenNodeLayout.Z0.nodeType = 'MONSTER'
            assert(#m:ListSeats(classic) == 0 and m:AdvanceTick(classic).stopReason == 'NONE')
            assert(classic.environment.midBosses == nil)
        ''')


if __name__ == '__main__':
    unittest.main()
