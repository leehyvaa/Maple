"""Rear wave staggered entry (2026-10-25): real ManualExplorationRunDomainLogic.ApplyMergedWaves /
SupportEnterRearWave and MergedDungeonPolicyLogic.GetPartyRearEntryTick / PickRearSpawnNode over a synthetic
outer ring. Rule values come from the current ExplorationNumericRuleData; catalogs and the map tick are ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def harness():
    h = create_harness()
    h.load_class('DeterministicRandomLogic', {'HashV1', 'MixHashV2'})
    h.load_class('ExplorationRunQueryLogic', {'GetNodeForRun', 'IsRandomNode', 'GetRandomNodeReveal'})
    h.load_class('MergedDungeonPolicyLogic', {'GetPartyRearEntryTick', 'PickRearSpawnNode', 'NormalizeWave',
                                              'GetWavePartyCount'})
    h.load_class('ManualExplorationRunDomainLogic', {'ApplyMergedWaves', 'SupportEnterRearWave'})
    h.lua.execute('''
        local m = _MergedDungeonPolicyLogic
        m.GetSources = function() return { dungeon = { partyCount = 8 } } end
        m.GetRearEntryTick = function() return 430 end
        _ManualExplorationPartyDomainLogic = { RefreshProximityIntelAfterRelocation = function() end }
        -- Outer ring R1..R24 (START every third seat, ore at R2/R14), one inner node linked to R1.
        function makeRun(seed)
            local run = { runId = 'T', seed = seed, elapsedTicks = 0, environment = {}, parties = {}, partyOrder = {},
                graph = { adjacency = {}, nodeOrder = {} }, frozenNodeLayout = {} }
            for i = 1, 24 do
                local id = 'R' .. i
                local kind = (i % 3 == 1) and 'START' or ((i == 2 or i == 14) and 'FARMING' or 'MONSTER')
                run.frozenNodeLayout[id] = { nodeId = id, nodeType = kind, depthBand = 'OUTER' }
                run.graph.adjacency[id] = { 'R' .. ((i % 24) + 1), 'R' .. (((i + 22) % 24) + 1) }
                table.insert(run.graph.nodeOrder, id)
            end
            run.frozenNodeLayout.IN = { nodeId = 'IN', nodeType = 'FARMING', depthBand = 'INNER' }
            run.graph.adjacency.IN = { 'R1' }
            table.insert(run.graph.adjacency.R1, 'IN')
            table.insert(run.graph.nodeOrder, 'IN')
            for p = 1, 8 do
                local id = 'P0' .. p
                local start = 'R' .. ((p - 1) * 3 + 1)
                run.parties[id] = { partyId = id, state = 'ACTIVE', nodeId = start, lastNodeId = start,
                    visited = { schemaVersion = 1, [start] = true }, discoveredNodeTypes = { schemaVersion = 1, [start] = 'START' } }
                table.insert(run.partyOrder, id)
            end
            run.playerPartyId = 'P01'
            return run
        end
        function hops(run, a, b)
            local dist, queue, head = { [a] = 0 }, { a }, 1
            while head <= #queue do
                local n = queue[head]; head = head + 1
                for _, x in ipairs(run.graph.adjacency[n]) do
                    if dist[x] == nil then dist[x] = dist[n] + 1; table.insert(queue, x) end
                end
            end
            return dist[b]
        end
        d = _ManualExplorationRunDomainLogic
    ''')
    return h


class RearWaveStaggeredEntry(unittest.TestCase):
    def test_each_rear_party_gets_a_seeded_tick_inside_the_window(self):
        h = harness()
        h.lua.execute('''
            local spread = _ExplorationRuleCatalogLogic:GetInteger('MERGED_REAR_ENTRY_SPREAD_TICKS')
            assert(spread == 100, 'authored spread')
            local distinct, seen = 0, {}
            for seed = 1, 20 do
                local run = makeRun(seed)
                assert(d:ApplyMergedWaves(run, 'REAR'))
                local w = run.waves
                assert(w.schemaVersion == 2 and w.rearEntered == false)
                local first, last = 99999, 0
                for _, id in ipairs(run.partyOrder) do
                    local p = run.parties[id]
                    local tick = w.entryTicks[id]
                    if p.wave == 'REAR' then
                        assert(p.state == 'STANDBY' and tick >= 430 - spread / 2 and tick <= 430 + spread / 2, id .. ' ' .. tostring(tick))
                        first, last = math.min(first, tick), math.max(last, tick)
                        if not seen[tick] then seen[tick] = true; distinct = distinct + 1 end
                    else
                        assert(tick == nil and p.state == 'ACTIVE', 'advance parties never wait')
                    end
                end
                assert(w.rearEntryTick == first and w.lastEntryTick == last, 'earliest and latest tick')
                local again = makeRun(seed)
                d:ApplyMergedWaves(again, 'REAR')
                for id, tick in pairs(w.entryTicks) do assert(again.waves.entryTicks[id] == tick, 'deterministic') end
            end
            assert(distinct > 30, 'ticks spread across the window, got ' .. distinct)
        ''')

    def test_parties_enter_one_by_one_away_from_squads_on_the_map(self):
        h = harness()
        h.lua.execute('''
            local minDistance = _ExplorationRuleCatalogLogic:GetInteger('MERGED_REAR_SPAWN_MIN_DISTANCE')
            local spawnSeats, moved = {}, 0
            for seed = 1, 30 do
                local run = makeRun(seed)
                d:ApplyMergedWaves(run, 'ADVANCE')
                -- The advance wave camps next to three start seats; the rest wander somewhere per seed.
                run.parties.P01.nodeId = 'R2'; run.parties.P02.nodeId = 'R5'; run.parties.P03.nodeId = 'R8'
                run.parties.P04.nodeId = 'R' .. ((seed * 5) % 24 + 1); run.parties.P05.nodeId = 'IN'
                local order = {}
                for id, tick in pairs(run.waves.entryTicks) do if id ~= 'schemaVersion' then table.insert(order, tick) end end
                for tick = 1, run.waves.lastEntryTick do
                    run.elapsedTicks = tick
                    d:SupportEnterRearWave(run)
                    for id, entry in pairs(run.waves.entryTicks) do
                        if id ~= 'schemaVersion' then
                            local p = run.parties[id]
                            assert((p.state == 'ACTIVE') == (tick >= entry), id .. ' enters exactly at its tick')
                        end
                    end
                end
                assert(run.waves.rearEntered == true)
                for id, entry in pairs(run.waves.entryTicks) do
                    if id ~= 'schemaVersion' then
                        local p = run.parties[id]
                        local node = run.frozenNodeLayout[p.nodeId]
                        assert(node.depthBand == 'OUTER' and (node.nodeType == 'START' or node.nodeType == 'FARMING'), p.nodeId)
                        assert(p.visited[p.nodeId] == true and p.lastNodeId == p.nodeId, 'knowledge starts at the spawn')
                        if 'R' .. ((tonumber(id:sub(3)) - 1) * 3 + 1) ~= p.nodeId then moved = moved + 1 end
                        spawnSeats[p.nodeId] = true
                        for _, otherId in ipairs(run.partyOrder) do
                            local other = run.parties[otherId]
                            -- Squads present when this party entered: the advance wave and earlier rear entrants.
                            if other ~= p and (other.wave == 'ADVANCE' or run.waves.entryTicks[otherId] < entry) then
                                assert(hops(run, p.nodeId, other.nodeId) >= minDistance,
                                    id .. '@' .. p.nodeId .. ' too close to ' .. otherId .. '@' .. other.nodeId)
                            end
                        end
                    end
                end
            end
            local count = 0
            for _ in pairs(spawnSeats) do count = count + 1 end
            assert(count >= 6, 'spawns spread over many seats, got ' .. count)
            assert(moved > 0, 'rear parties leave their authored start seat')
        ''')

    def test_crowded_map_falls_back_to_the_farthest_free_seat(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun(7)
            d:ApplyMergedWaves(run, 'ADVANCE')
            -- Squads on every other ring node: no free seat is two links away from all of them.
            for i, id in ipairs({ 'P01', 'P02', 'P03', 'P04', 'P05' }) do run.parties[id].nodeId = 'R' .. (i * 4) end
            local party = run.parties.P06
            local pick = _MergedDungeonPolicyLogic:PickRearSpawnNode(run, party)
            local node = run.frozenNodeLayout[pick]
            assert(node.nodeType == 'START' or node.nodeType == 'FARMING', pick)
            for _, id in ipairs({ 'P01', 'P02', 'P03', 'P04', 'P05' }) do
                assert(run.parties[id].nodeId ~= pick, 'never on an occupied seat')
            end
        ''')

    def test_schema_one_waves_enter_together_on_their_start_nodes(self):
        h = harness()
        h.lua.execute('''
            local run = makeRun(3)
            d:ApplyMergedWaves(run, 'REAR')
            -- A run saved before 2026-10-25 carries no per-party ticks.
            run.waves = { schemaVersion = 1, playerWave = 'REAR', rearEntered = false, rearEntryTick = 430 }
            run.elapsedTicks = 429
            d:SupportEnterRearWave(run)
            assert(run.parties.P01.state == 'STANDBY')
            run.elapsedTicks = 430
            d:SupportEnterRearWave(run)
            assert(run.waves.rearEntered == true)
            for index, id in ipairs(run.partyOrder) do
                local p = run.parties[id]
                assert(p.state == 'ACTIVE' and p.nodeId == 'R' .. ((index - 1) * 3 + 1), id .. ' keeps its start node')
            end
        ''')


if __name__ == '__main__':
    unittest.main()
