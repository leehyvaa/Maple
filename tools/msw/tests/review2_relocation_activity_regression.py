"""Regression coverage for collapse idle forced-relocation activity guards.

Executes the authored CheckCollapseIdleForcedRelocation mLua body through the
shared Lua 5.4 harness. This is intentionally narrower than Maker/runtime
verification and protects the state-shape semantics used by manual/auto play.
"""
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class CollapseIdleForcedRelocationGuardRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        cls.harness.load_class(
            "ManualExplorationEnvironmentDomainLogic",
            {"CheckCollapseIdleForcedRelocation"},
        )

    def setUp(self):
        self.lua.execute(
            """
            _ExplorationRuleCatalogLogic = {
                GetInteger = function(self, key)
                    if key == 'COLLAPSE_IDLE_FORCE_MOVE_TICKS' then return 30 end
                    return 0
                end
            }
            collapse_calls = {}
            relocation_calls = {}
            _DungeonExplorationRulesLogic = {
                GetCollapseDestination = function(self, seed, tick, partyId, nodeIds, currentNodeId)
                    table.insert(collapse_calls, {
                        seed=seed, tick=tick, partyId=partyId,
                        currentNodeId=currentNodeId,
                        nodes={nodeIds[1], nodeIds[2], nodeIds[3]}
                    })
                    if currentNodeId == 'A' then return 'B' end
                    return 'A'
                end
            }
            _ManualExplorationPartyDomainLogic = {
                AfterPartyRelocated = function(self, run, party, targetNodeId, previousNodeId, forced)
                    table.insert(relocation_calls, {
                        partyId=party.partyId, targetNodeId=targetNodeId,
                        previousNodeId=previousNodeId, forced=forced
                    })
                    party.nodeId = targetNodeId
                end
            }

            function idleParty(partyId, nodeId)
                return {
                    partyId=partyId, state='ACTIVE', nodeId=nodeId or 'A',
                    bossEngaged=false, pendingActivity={kind='NONE'},
                    pendingEncounter={kind='NONE'}, collapseLastRelocationTick=0
                }
            end

            function relocationRun(parties, partyOrder, pendingRivalBattle)
                return {
                    seed=4242, elapsedTicks=60,
                    environment={collapseActive=true},
                    graph={nodeOrder={'A','B','C'}},
                    parties=parties, partyOrder=partyOrder,
                    pendingRivalBattle=pendingRivalBattle
                }
            end
            """
        )

    def test_active_pending_activity_blocks_relocation_but_none_sentinel_is_idle(self):
        self.lua.execute(
            """
            for _, kind in ipairs({'FARMING', 'EVENT', 'TREASURE_CHEST'}) do
                collapse_calls, relocation_calls = {}, {}
                local party = idleParty('activity-' .. kind, 'A')
                party.pendingActivity = {kind=kind}
                local run = relocationRun({[party.partyId]=party}, {party.partyId}, nil)
                local result = _ManualExplorationEnvironmentDomainLogic:CheckCollapseIdleForcedRelocation(run)
                assert(result.forced == false, 'active pendingActivity ' .. kind .. ' must block forced relocation')
                assert(party.nodeId == 'A', 'active pendingActivity ' .. kind .. ' was warped')
                assert(#collapse_calls == 0 and #relocation_calls == 0,
                    'active pendingActivity ' .. kind .. ' reached relocation selection')
            end

            collapse_calls, relocation_calls = {}, {}
            local idle = idleParty('none-idle', 'A')
            local run = relocationRun({['none-idle']=idle}, {'none-idle'}, nil)
            local result = _ManualExplorationEnvironmentDomainLogic:CheckCollapseIdleForcedRelocation(run)
            assert(result.forced == true and idle.nodeId == 'B',
                'pendingActivity NONE sentinel must remain eligible for idle relocation')
            assert(#collapse_calls == 1 and #relocation_calls == 1,
                'NONE sentinel should use the ordinary relocation path exactly once')
            """
        )

    def test_pending_squad_encounter_blocks_relocation(self):
        self.lua.execute(
            """
            local party = idleParty('encounter', 'A')
            party.pendingEncounter = {kind='SQUAD', otherPartyId='rival'}
            local run = relocationRun({encounter=party}, {'encounter'}, nil)
            local result = _ManualExplorationEnvironmentDomainLogic:CheckCollapseIdleForcedRelocation(run)
            assert(result.forced == false, 'pending SQUAD encounter must block forced relocation')
            assert(party.nodeId == 'A', 'pending SQUAD encounter was warped')
            assert(#collapse_calls == 0 and #relocation_calls == 0,
                'pending SQUAD encounter reached relocation selection')
            """
        )

    def test_in_progress_rival_battle_blocks_only_its_participants(self):
        self.lua.execute(
            """
            local attacker = idleParty('attacker', 'A')
            local defender = idleParty('defender', 'B')
            local unrelated = idleParty('unrelated', 'A')
            local run = relocationRun(
                {attacker=attacker, defender=defender, unrelated=unrelated},
                {'attacker','defender','unrelated'},
                {attackerPartyId='attacker', defenderPartyId='defender', rivalPartyId='defender'}
            )
            local result = _ManualExplorationEnvironmentDomainLogic:CheckCollapseIdleForcedRelocation(run)
            assert(result.forced == true, 'unrelated idle party should still relocate')
            assert(attacker.nodeId == 'A' and defender.nodeId == 'B',
                'party-encounter combat participants must not warp')
            assert(unrelated.nodeId == 'B', 'unrelated idle party should relocate normally')
            assert(#collapse_calls == 1 and collapse_calls[1].partyId == 'unrelated',
                'rival battle participants reached relocation RNG selection')
            assert(#relocation_calls == 1 and relocation_calls[1].partyId == 'unrelated',
                'only unrelated party should be relocated')
            """
        )

    def test_absent_activity_and_existing_exclusions_preserve_idle_determinism_inputs(self):
        self.lua.execute(
            """
            local idle = idleParty('idle', 'A')
            idle.pendingActivity = nil
            local boss = idleParty('boss', 'A')
            boss.bossEngaged = true
            local nodeBattle = idleParty('node-battle', 'A')
            nodeBattle.pendingNodeBattle = {nodeId='A', encounterKind='MONSTER'}
            local retired = idleParty('retired', 'A')
            retired.state = 'ROUTED'
            local run = relocationRun(
                {idle=idle, boss=boss, ['node-battle']=nodeBattle, retired=retired},
                {'idle','boss','node-battle','retired'}, nil)

            local result = _ManualExplorationEnvironmentDomainLogic:CheckCollapseIdleForcedRelocation(run)
            assert(result.forced == true and idle.nodeId == 'B',
                'absent pendingActivity must remain an eligible idle state')
            assert(boss.nodeId == 'A' and nodeBattle.nodeId == 'A' and retired.nodeId == 'A',
                'existing boss/node-battle/non-ACTIVE exclusions regressed')
            assert(#collapse_calls == 1 and #relocation_calls == 1,
                'only the eligible idle party should select a collapse destination')
            local call = collapse_calls[1]
            assert(call.seed == 4242 and call.tick == 60 and call.partyId == 'idle'
                and call.currentNodeId == 'A', 'deterministic collapse target inputs changed')
            assert(call.nodes[1] == 'A' and call.nodes[2] == 'B' and call.nodes[3] == 'C',
                'deterministic node-order input changed')
            assert(idle.lastNodeId == 'A' and idle.lastMoveRequestedNodeId == 'A'
                and idle.lastMoveActualNodeId == 'B' and idle.collapseLastRelocationTick == 60,
                'ordinary forced-relocation bookkeeping changed')
            """
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
