"""Quake zones (2026-10-24): real ManualExplorationEnvironmentDomainLogic over a synthetic 3x3 map, not Maker.

A quake turns a seeded quarter fan of the map red, drains the HP of squads standing in it every interval,
then collapses those nodes for the rest of the run and throws anyone left inside to the nearest open node.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


RING_NODES = ('N01:START:0:500 N02:START:500:0 N03:START:0:-500 N04:START:-500:0 N09:FARMING:250:433 '
              'N10:PORT:433:250 N11:RANDOM:433:-250 N12:FARMING:250:-433 N13:TREASURE:-250:-433 N14:PORT:-433:-250 '
              'N15:PORT:-433:250 N16:PORT:-250:433 N17:RANDOM:0:360 N18:ELITE:-231:276 N19:ALTAR:-123:338 '
              'N20:RANDOM:0:-160 N21:BOSS:0:0 N22:MONSTER:123:338 N23:RANDOM:312:180 N24:RANDOM:355:63 '
              'N25:RANDOM:312:-180 N26:RANDOM:231:-276 N27:PORT:0:-360 N28:MONSTER:-123:-338 N29:MONSTER:-312:-180 '
              'N30:RANDOM:-355:-63 N31:MONSTER:-312:180 N32:RANDOM:129:483 N33:RANDOM:-129:-483 N34:ELITE:0:240 '
              'N35:RANDOM:120:208 N36:PORT:240:0 N37:FARMING:208:-120 N38:RANDOM:0:-240 N39:FARMING:-120:-208 '
              'N40:MONSTER:-240:0 N41:MONSTER:-208:120 N42:FARMING:113:113 N43:RANDOM:-160:0')
RING_LINKS = ('N17-N22 N22-N23 N23-N24 N24-N25 N25-N26 N26-N27 N27-N28 N28-N29 N29-N30 N30-N31 N31-N18 N18-N19 '
              'N19-N17 N01-N17 N02-N24 N03-N27 N04-N30 N09-N22 N10-N23 N11-N25 N12-N26 N13-N28 N14-N29 N15-N31 '
              'N16-N19 N32-N22 N33-N28 N34-N35 N35-N36 N36-N37 N37-N38 N38-N39 N39-N40 N40-N41 N34-N17 N35-N22 '
              'N36-N24 N37-N25 N38-N27 N39-N28 N40-N30 N41-N18 N42-N34 N20-N39 N43-N41 N20-N21 N41-N34 N42-N21 '
              'N43-N21')


def quake_harness():
    h = create_harness()
    h.load_class('DeterministicRandomLogic', {'HashV1'})
    h.load_class('ExplorationRunQueryLogic', {'GetRunNeighbors', 'IsEdgeClosed', 'BuildAvailableMoves',
                                              'IsAvailableMove', 'BuildRunEdgeIndex'})
    h.load_class('ManualExplorationEnvironmentDomainLogic')
    h.load_class('AutoExplorationPathIndexDomainLogic', {'MaskQuakeWarningEdges'})
    h.lua.execute('''
        q = _ManualExplorationEnvironmentDomainLogic
        quakeLogs = {}
        function log(message) table.insert(quakeLogs, tostring(message)) end
        _ExplorationRunQueryLogic.GetNodeForRun = function(_, run, nodeId) return run.frozenNodeLayout[nodeId] end
        _ExplorationRunQueryLogic.GetDiscoveryNodeType = function(_, run, nodeId) return run.frozenNodeLayout[nodeId].nodeType end
        _DungeonExplorationRulesLogic = { ApplyPartyHpDeltaBp = function(_, party, deltaBp)
            party.hpLossBp = (party.hpLossBp or 0) - deltaBp
            return { ok = true, averageAfterBp = 10000 - party.hpLossBp } end }
        _ManualExplorationPartyDomainLogic = { AfterPartyRelocated = function(_, run, party, target, previous)
            party.nodeId = target party.lastNodeId = previous end }
        -- 3x3 grid: the boss in the middle, the start in a corner.
        function makeRun(seed)
            local layout, order = {}, {}
            local kinds = { N1 = 'MONSTER', N2 = 'EVENT', N3 = 'FARMING', N4 = 'REST', C = 'BOSS', N6 = 'MONSTER',
                N7 = 'TREASURE', N8 = 'MONSTER', S = 'START' }
            local grid = { { 'N1', 'N2', 'N3' }, { 'N4', 'C', 'N6' }, { 'N7', 'N8', 'S' } }
            local adjacency, edges = {}, {}
            for row = 1, 3 do
                for col = 1, 3 do
                    local id = grid[row][col]
                    table.insert(order, id)
                    layout[id] = { nodeId = id, nodeType = kinds[id], x = (col - 2) * 200, y = (row - 2) * 200 }
                    adjacency[id] = adjacency[id] or {}
                    for _, delta in ipairs({ { 0, 1 }, { 1, 0 } }) do
                        local r, c = row + delta[1], col + delta[2]
                        if r <= 3 and c <= 3 then
                            local other = grid[r][c]
                            adjacency[other] = adjacency[other] or {}
                            table.insert(adjacency[id], other)
                            table.insert(adjacency[other], id)
                            table.insert(edges, { edgeId = id .. '-' .. other, fromNodeId = id, toNodeId = other,
                                closeable = true })
                        end
                    end
                end
            end
            return { seed = seed, turn = 5, elapsedTicks = 100, playerPartyId = 'P01', partyOrder = { 'P01', 'P02' },
                parties = { P01 = { partyId = 'P01', nodeId = 'S', state = 'ACTIVE' },
                            P02 = { partyId = 'P02', nodeId = 'S', state = 'ACTIVE' } },
                graph = { nodeOrder = order, adjacency = adjacency, edgeOrder = edges, startOrder = { 'S' },
                    bossNodeId = 'C' },
                frozenNodeLayout = layout,
                environment = { closedEdges = {}, earthquakeState = { schemaVersion = 3, cycle = 0,
                    overrides = { schemaVersion = 1 }, restoreTicks = { schemaVersion = 1 } } } }
        end
        function connectedWithout(run, removed)
            return q:SupportIsOpenGraphConnected(run, removed)
        end
        function zoneList(run)
            local ids = {}
            for id, flag in pairs(run.environment.earthquakeState.zone.nodes) do
                if id ~= 'schemaVersion' and flag == true then table.insert(ids, id) end
            end
            table.sort(ids)
            return ids
        end
    ''')
    return h


class EarthquakeZone(unittest.TestCase):
    def test_trigger_picks_a_connected_fan_without_starts_or_the_boss(self):
        h = quake_harness()
        h.lua.execute('''
            local sizes = {}
            for seed = 1, 24 do
                local run = makeRun(seed)
                assert(q:CanTriggerEarthquake(run), 'gate opens on a fresh map')
                assert(q:TriggerEarthquake(run))
                local state = run.environment.earthquakeState
                assert(state.zone.status == 'WARNING' and state.zoneCount == 1 and state.cycle == 1)
                assert(state.zone.closeTick == 170, 'seventy-tick warning')
                local ids = zoneList(run)
                assert(#ids >= 1 and #ids <= 4, 'about a quarter of nine nodes, got ' .. #ids)
                sizes[#ids] = (sizes[#ids] or 0) + 1
                zonesSeen = (zonesSeen or '') .. table.concat(ids, '+') .. ' '
                local removed = {}
                for _, id in ipairs(ids) do
                    assert(id ~= 'C', 'the boss seat never collapses')
                    removed[id] = true
                end
                assert(connectedWithout(run, removed), 'the rest of the map stays connected')
                assert(q:IsEarthquakeActive(run) and not q:CanTriggerEarthquake(run), 'one quake at a time')
                -- No edge closes while the zone only warns.
                assert(#_ExplorationRunQueryLogic:BuildAvailableMoves(run, 'N2') == #run.graph.adjacency.N2)
                local again = makeRun(seed)
                q:TriggerEarthquake(again)
                assert(table.concat(zoneList(again), ',') == table.concat(ids, ','), 'seeded and stable')
            end
        ''')
        seen = set(str(self_zone) for self_zone in str(h.lua.globals().zonesSeen).split())
        self.assertGreater(len(seen), 3, msg=seen)

    def test_real_ring_map_loses_about_a_quarter(self):
        # DUN_LOW_FOREST seed 101 as Maker generated it (2026-10-24): rings around the boss, the outer
        # leaves mostly starts and rest ports. Sparing those leaves once shrank the zone to 3 of 39 nodes.
        h = quake_harness()
        h.lua.globals().ringNodes = RING_NODES
        h.lua.globals().ringLinks = RING_LINKS
        h.lua.execute('''
            function ringRun(seed)
                local run = makeRun(seed)
                run.graph = { nodeOrder = {}, adjacency = {}, edgeOrder = {}, startOrder = {}, bossNodeId = 'N21',
                    hiddenBossNodeId = 'N20' }
                run.frozenNodeLayout = {}
                for row in string.gmatch(ringNodes, '%S+') do
                    local id, kind, x, y = string.match(row, '([^:]+):([^:]+):([^:]+):([^:]+)')
                    table.insert(run.graph.nodeOrder, id)
                    run.graph.adjacency[id] = {}
                    run.frozenNodeLayout[id] = { nodeId = id, nodeType = kind, x = tonumber(x), y = tonumber(y) }
                    if kind == 'START' then table.insert(run.graph.startOrder, id) end
                end
                for link in string.gmatch(ringLinks, '%S+') do
                    local a, b = string.match(link, '([^-]+)-([^-]+)')
                    table.insert(run.graph.adjacency[a], b)
                    table.insert(run.graph.adjacency[b], a)
                    table.insert(run.graph.edgeOrder, { edgeId = a .. '-' .. b, fromNodeId = a, toNodeId = b, closeable = true })
                end
                run.parties.P01.nodeId = 'N21' run.parties.P02.nodeId = 'N21'
                return run
            end
            ringSizes = {}
            for seed = 1, 16 do
                local run = ringRun(seed)
                assert(q:TriggerEarthquake(run))
                local ids = zoneList(run)
                local removed = {}
                for _, id in ipairs(ids) do
                    assert(id ~= 'N21' and id ~= 'N19' and id ~= 'N20', 'boss, altar and hidden seat stay')
                    removed[id] = true
                end
                assert(connectedWithout(run, removed))
                table.insert(ringSizes, #ids)
            end
        ''')
        sizes = list(h.lua.globals().ringSizes.values())
        self.assertGreaterEqual(min(sizes), 5, msg=sizes)
        self.assertLessEqual(max(sizes), 13, msg=sizes)
        self.assertGreaterEqual(sum(sizes) / len(sizes), 7, msg=sizes)

    def test_drain_takes_one_step_per_interval_inside_the_zone(self):
        h = quake_harness()
        h.lua.execute('''
            local run = makeRun(7)
            q:TriggerEarthquake(run)
            local zoneNode = zoneList(run)[1]
            local p1, p2 = run.parties.P01, run.parties.P02
            p1.nodeId = zoneNode
            p2.nodeId = 'C'
            q:UpdateEarthquake(run)              -- arrival at tick 100 starts the clock
            run.elapsedTicks = 109 q:UpdateEarthquake(run)
            assert((p1.hpLossBp or 0) == 0, 'no step before a full interval')
            run.elapsedTicks = 135 q:UpdateEarthquake(run)
            assert(p1.hpLossBp == 3000, 'three intervals, ten percent each: ' .. tostring(p1.hpLossBp))
            run.elapsedTicks = 139 q:UpdateEarthquake(run)
            assert(p1.hpLossBp == 3000, 'steps are not paid twice')
            assert((p2.hpLossBp or 0) == 0, 'a squad outside the zone is untouched')
            p1.nodeId = 'C' q:UpdateEarthquake(run)
            p1.nodeId = zoneNode run.elapsedTicks = 145 q:UpdateEarthquake(run)
            run.elapsedTicks = 154 q:UpdateEarthquake(run)
            assert(p1.hpLossBp == 3000, 'walking out resets the clock')
            run.elapsedTicks = 400 q:UpdateEarthquake(run)
            -- The drain stops at the collapse tick (170): 145 -> 170 is two more steps.
            assert(p1.hpLossBp == 5000, 'drain is capped at the collapse tick: ' .. tostring(p1.hpLossBp))
        ''')

    def test_collapse_closes_nodes_for_good_and_throws_squads_out(self):
        h = quake_harness()
        h.lua.execute('''
            local run = makeRun(3)
            q:TriggerEarthquake(run)
            local ids = zoneList(run)
            local p1, p2 = run.parties.P01, run.parties.P02
            p1.nodeId = ids[1]
            p2.nodeId = ids[#ids]
            p2.pendingNodeBattle = { encounterKind = 'MONSTER' }
            run.elapsedTicks = 170
            q:UpdateEarthquake(run)
            local state = run.environment.earthquakeState
            assert(state.zone.status == 'CLOSED' and not q:IsQuakeZoneWarningActive(run))
            for _, id in ipairs(ids) do assert(q:IsQuakeClosedNode(run, id), id .. ' collapsed') end
            for _, edge in ipairs(run.graph.edgeOrder) do
                local touches = q:IsQuakeClosedNode(run, edge.fromNodeId) or q:IsQuakeClosedNode(run, edge.toNodeId)
                assert((state.overrides[edge.edgeId] == true) == touches, edge.edgeId)
                assert(state.restoreTicks[edge.edgeId] == nil, 'permanent closes never restore')
            end
            assert(not q:IsQuakeClosedNode(run, p1.nodeId), 'the free squad was thrown to an open node')
            assert(p1.lastNodeId == p1.nodeId, 'a later retreat cannot walk back into the collapse')
            assert(p1.pendingWorldNotificationLocaleKey == 'event.earthquake.zone_evicted')
            assert(q:IsQuakeClosedNode(run, p2.nodeId), 'a squad mid-fight stays until the fight ends')
            p2.pendingNodeBattle = nil
            run.elapsedTicks = 171 q:UpdateEarthquake(run)
            assert(not q:IsQuakeClosedNode(run, p2.nodeId))
            for _, nodeId in ipairs(run.graph.nodeOrder) do
                for _, target in ipairs(_ExplorationRunQueryLogic:BuildAvailableMoves(run, nodeId)) do
                    assert(not q:IsQuakeClosedNode(run, target), 'no move enters a collapsed node')
                end
            end
            -- Collapse stays after any number of updates and no longer keeps the quake active.
            run.elapsedTicks = 9999 q:UpdateEarthquake(run)
            assert(q:IsQuakeClosedNode(run, ids[1]) and not q:IsEarthquakeActive(run))
            -- A second quake picks only still-open nodes; the per-run cap then closes the event.
            if q:TriggerEarthquake(run) then
                for _, id in ipairs(zoneList(run)) do assert(not q:IsQuakeClosedNode(run, id)) end
                run.elapsedTicks = run.environment.earthquakeState.zone.closeTick
                q:UpdateEarthquake(run)
            end
            run.environment.earthquakeState.zoneCount = 2
            assert(not q:CanTriggerEarthquake(run) and not q:TriggerEarthquake(run), 'zone cap')
        ''')

    def test_pre_zone_saves_and_rollback_shape_stay_readable(self):
        h = quake_harness()
        h.lua.execute('''
            -- A save from before zones: one temporary close still pending restore.
            local legacy = makeRun(5)
            legacy.environment.earthquakeState.overrides['N1-N2'] = true
            legacy.environment.earthquakeState.restoreTicks['N1-N2'] = 150
            assert(q:IsEarthquakeActive(legacy) and not q:CanTriggerEarthquake(legacy))
            legacy.elapsedTicks = 150 q:UpdateEarthquake(legacy)
            assert(legacy.environment.earthquakeState.overrides['N1-N2'] == nil and not q:IsEarthquakeActive(legacy))
            assert(q:CanTriggerEarthquake(legacy), 'the zone quake takes over once the old close expired')
            -- Collapse overrides carry no restore tick, so a pre-zone build reading them keeps the links closed.
            local run = makeRun(5)
            q:TriggerEarthquake(run)
            run.elapsedTicks = 170 q:UpdateEarthquake(run)
            local state = run.environment.earthquakeState
            assert(state.schemaVersion == 3, 'schema version unchanged for older readers')
            local closedLinks = 0
            for edgeId, closed in pairs(state.overrides) do
                if edgeId ~= 'schemaVersion' and closed == true then closedLinks = closedLinks + 1 end
            end
            assert(closedLinks > 0)
        ''')

    def test_ai_routes_walk_around_the_red_zone_but_can_leave_it(self):
        h = quake_harness()
        h.lua.execute('''
            local run = makeRun(11)
            q:TriggerEarthquake(run)
            local ids = zoneList(run)
            local zone = run.environment.earthquakeState.zone.nodes
            local index = _ExplorationRunQueryLogic:BuildRunEdgeIndex(run)
            _AutoExplorationPathIndexDomainLogic:MaskQuakeWarningEdges(run, index)
            for fromId, row in pairs(index.openByNode) do
                if fromId ~= 'schemaVersion' then
                    for toId, open in pairs(row) do
                        if toId ~= 'schemaVersion' and zone[toId] == true and zone[fromId] ~= true then
                            assert(open == false, 'AI may not enter ' .. toId .. ' from ' .. fromId)
                        end
                        if toId ~= 'schemaVersion' and zone[fromId] == true and zone[toId] ~= true then
                            assert(open == true, 'AI may leave ' .. fromId .. ' toward ' .. toId)
                        end
                    end
                end
            end
            -- The exit step leads out of the red zone over an open link.
            local step = q:FindQuakeExitStep(run, ids[1], true)
            assert(step ~= '' and _ExplorationRunQueryLogic:IsAvailableMove(run, ids[1], step))
            _ExplorationRuleCatalogLogic.GetInteger = (function(base) return function(self, key)
                if key == 'MANUAL_NPC_ROUTE_PARTY_WEIGHT' or key == 'MANUAL_NPC_ROUTE_COMMAND_WEIGHT' then return 1 end
                return base(self, key) end end)(_ExplorationRuleCatalogLogic.GetInteger)
            for seed = 1, 24 do
                local walk = makeRun(seed)
                q:TriggerEarthquake(walk)
                local safeRoad = false
                for _, id in ipairs(walk.graph.adjacency.S) do
                    if not q:IsQuakeWarnedNode(walk, id) then safeRoad = true end
                end
                walk.parties.P02.commandIndex = 0
                local npcStep = q:ChooseNpcNextNode(walk, walk.parties.P02)
                assert(npcStep ~= '')
                assert(not safeRoad or not q:IsQuakeWarnedNode(walk, npcStep),
                    'the legacy NPC walk avoids the red zone when another road is open')
            end
        ''')


if __name__ == '__main__':
    unittest.main()
