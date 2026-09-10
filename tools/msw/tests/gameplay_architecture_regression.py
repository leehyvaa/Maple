"""Run production mLua bodies for collection, schema, and active-run boundaries.

Uses the shared Lua harness; this is not a substitute for Maker compilation.
Run with PYTHONPATH pointing at a pinned lupa installation when needed.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mlua_test_harness import create_harness


class GameplayArchitectureTests(unittest.TestCase):
    def test_grid_geometry_and_candidate_order_without_per_candidate_dispatch(self):
        h = create_harness()
        h.load_class("PlacementCombatGridLogic")
        h.lua.execute("""
            local grid = _PlacementCombatGridLogic
            grid:EnsureGeometry()
            local distance = grid.Distance
            local calls = 0
            grid.Distance = function(self, first, second)
                calls = calls + 1
                return distance(self, first, second)
            end
            for sourceCell = 1, 33 do
                local units = {}
                for cell = 1, 33 do
                    table.insert(units, {id='U'..cell, cell=cell, team='ENEMY', alive=cell%3~=0})
                end
                local source = {cell=sourceCell, team='PARTY'}
                local expected, a = {}, grid:Cell(sourceCell)
                for _, unit in ipairs(units) do
                    local b = grid:Cell(unit.cell)
                    local q,r = a.q-b.q, a.r-b.r
                    local expectedDistance = math.max(math.abs(q), math.abs(r), math.abs(q+r))
                    assert(distance(grid, sourceCell, unit.cell) == expectedDistance)
                    if unit.alive and expectedDistance == 1 then table.insert(expected,unit) end
                end
                local actual = grid:Candidates(units, source, 'ENEMY')
                assert(#actual == #expected)
                for i = 1, #expected do assert(actual[i] == expected[i]) end
                source.team = 'ENEMY'
                assert(#grid:Candidates(units, source, 'ENEMY') == 22)
            end
            assert(calls == 0, 'candidate filtering still dispatches Distance for every unit')
        """)

    def test_grid_initialization_reuses_each_computed_point(self):
        h = create_harness()
        h.load_class("PlacementCombatGridLogic")
        h.lua.execute("""
            local grid = _PlacementCombatGridLogic
            local units = {{id='a',team='PARTY'}, {id='b',team='PARTY'}, {id='c',team='PARTY'},
                {id='d',team='ENEMY'}, {id='e',team='ENEMY'}}
            local cell, calls = grid.Cell, 0
            grid.Cell = function(self, index) calls = calls + 1; return cell(self,index) end
            grid:InitializeUnits(units, {{},{},{}})
            assert(calls == #units, 'initialization recomputes a point already held locally')
            for index, expected in ipairs({28,30,32,5,12}) do
                local unit, point = units[index], cell(grid,expected)
                assert(unit.cell == expected and unit.gridQ == point.q and unit.gridR == point.r)
                assert(unit.positionMilli == math.floor(point.x*10))
            end
            grid:EnsureGeometry()
            calls = 0
            for _, unit in ipairs(units) do unit.alive=true; unit.statuses={}; unit.state='IDLE' end
            local source, target = units[4], units[1]
            local expectedNext = grid:NextCell(units,source,target)
            local cues = {}
            local ctx={units=units,tick=1,basisPoints=10000,decisionIntervalTicks=1,
                setState=function(unit,state) unit.state=state end,
                pushCue=function(cue) table.insert(cues,cue) end}
            assert(grid:Approach(ctx,source,target))
            assert(source.cell == expectedNext and #cues == 1)
            assert(calls == 1, 'movement recomputes the new point')
        """)

    def test_dense_array_checks_membership_not_only_lua_length(self):
        h = create_harness()
        h.lua.execute("""
            local schema = _CoreSchemaLogic
            for mask = 0, 127 do
                for mode = 1, 2 do
                    local values = mode == 1 and {} or {false,false,false,false,false,false,false}
                    local count = 0
                    for index = 1, 7 do
                        if math.floor(mask / 2^(index-1)) % 2 == 1 then
                            values[index] = false
                            count = count + 1
                        else
                            values[index] = nil
                        end
                    end
                    local dense = true
                    for index = 1, count do if values[index] == nil then dense = false end end
                    assert(schema:IsDenseArray(values, 7) == dense,
                        'sparse array accepted: mask=' .. mask .. ' mode=' .. mode)
                end
            end
            assert(not schema:IsDenseArray({[0]=false}, 7))
            assert(not schema:IsDenseArray({named=false}, 7))
            assert(not schema:IsDenseArray({1,2,3}, 2))
        """)

    def test_priority_queue_preserves_false_and_isolates_instances(self):
        h = create_harness()
        h.load_class("CollectionFactoryLogic")
        h.lua.execute("""
            local first = _CollectionFactoryLogic:GetPriorityQueue()
            local other = _CollectionFactoryLogic:GetPriorityQueue()
            first:Enqueue(false, 0)
            first:Enqueue('later', 1)
            assert(first:Peek() == false, 'Peek lost a legitimate false value')
            assert(first:Dequeue() == false and first:Count() == 1)
            assert(first:Peek() == 'later' and other:IsEmpty())
            first:Clear()
            assert(first:IsEmpty() and first:Peek() == nil)
            first:Enqueue({tieKey='b', id=1}, 4)
            first:Enqueue({tieKey='a', id=2}, 4)
            first:Enqueue({tieKey='a', id=3}, 4)
            assert(first:Dequeue().id == 2 and first:Dequeue().id == 3 and first:Dequeue().id == 1)
        """)

    def test_integer_parser_never_reports_success_without_an_integer(self):
        h = create_harness()
        h.lua.execute("""
            local schema = _CoreSchemaLogic
            assert(schema:ParseInteger('7', 0, 10).value == 7)
            assert(not schema:ParseInteger('7.5', 0, 10).ok)
            assert(not schema:ParseInteger('9223372036854775808', math.mininteger, math.maxinteger).ok,
                'out-of-representation number returned ok with nil value')
            assert(not schema:ParseInteger(math.huge, 0, 10).ok)
        """)

    def test_active_run_rejects_nonfinite_versions(self):
        h = create_harness()
        h.load_class("PlayerRunStateComponent", {"IsNonNegativeInteger"})
        h.lua.execute("""
            local state = _PlayerRunStateComponent
            assert(state:IsNonNegativeInteger(0) and state:IsNonNegativeInteger(10))
            assert(not state:IsNonNegativeInteger(math.huge))
            assert(not state:IsNonNegativeInteger(0/0) and not state:IsNonNegativeInteger(-1))
            assert(not state:IsNonNegativeInteger('1') and not state:IsNonNegativeInteger(1.5))
        """)

    def test_active_run_nested_corruption_is_rejected_without_indexing_scalars(self):
        h = create_harness()
        h.load_class("PlayerRunStateComponent", {"ValidatePayload", "IsNonNegativeInteger", "ValidateRunMemberIds"})
        h.lua.execute("""
            _ExplorationRuleCatalogLogic = {GetInteger=function() return 3 end}
            local state = _PlayerRunStateComponent
            local payload = {schemaVersion=1,dataVersion=1,ownerProfileCode='OWNER',version=1,state='ACTIVE',
                run={schemaVersion=1,runId='R',ownerProfileCode='OWNER',version=1,state='ACTIVE',
                    dungeonId='D',squadId='S',memberIds={'a','b','c'},rewardMode='STANDARD',
                    manual={playerPartyId='P',parties={P={snapshots={}}}}}}
            state.GetData = function() return payload end
            assert(state:ValidatePayload())
            for _, invalid in ipairs({false, 1, 'corrupt'}) do
                payload.run.manual.parties = invalid
                assert(not state:ValidatePayload(), 'scalar parties must fail validation')
                payload.run.manual.parties = {P=invalid}
                assert(not state:ValidatePayload(), 'scalar party must fail validation')
            end
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
