"""Ordinary combat losses retreat two nodes hop by hop; a routed squad retires on its defeat node.

Runs the authored defeat commit with the real relocation/trace/footprint bodies on a N1-N2-N3 line.
Route selection itself is covered by boss_retreat_cases.lua with the real pathfinding class.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exploration_journal_regression import footprint_harness


def defeat_harness():
    h = footprint_harness()
    h.load_class('ExplorationCombatDefeatDomainLogic', None)
    h.load_class('PlayerRunStateClientProjectionSupportLogic', {'ProjectRoutedRivalNotices'})
    h.lua.execute('''
        _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return {} end,
            GetInjuryOutcome=function() return {} end}
        _DeterministicRandomLogic={HashV1=function() return 9999 end}
        _DimensionalInvasionDomainLogic={ApplyFailureLoss=function() end}
        _ManualExplorationPartyDomainLogic:RegisterExitForfeitPort(function() return nil end)
        retreatCalls={}
        _AutoExplorationPathfindingLogic.ChooseDefeatRetreatNode=function(self,run,party,node)
            table.insert(retreatCalls,'TWO_HOP')
            return {nodeId='N3',viaNodeId='N2',distance=2,blocked=false}
        end
        _AutoExplorationPathfindingLogic.ChooseVacantRetreatNeighbor=function(self,run,party,node)
            table.insert(retreatCalls,'LEGACY')
            return {nodeId='N2',blocked=false}
        end
        domain=_ExplorationCombatDefeatDomainLogic
        function defeatRun()
            local run,viewer,mover=scenario()
            run.combatDefeatPolicy=domain:CreateCombatDefeatPolicy()
            run.processedCombatDefeatKeys={schemaVersion=1}
            run.pendingInjuryCauses={schemaVersion=1}
            run.decisionTrace={}
            for _,party in ipairs({viewer,mover}) do party.snapshots[1].injurySeverity='NONE' end
            retreatCalls={}
            return run,viewer,mover
        end
        function edges(rows)
            local result={}
            for _,row in ipairs(rows) do table.insert(result,row.fromNodeId..'>'..row.toNodeId) end
            table.sort(result)
            return table.concat(result,',')
        end
        function traceCount(run)
            local count=0
            for key,rows in pairs(run.traces or {}) do
                if key~='schemaVersion' then count=count+#rows end
            end
            return count
        end
    ''')
    return h


class DefeatRetreatTwoHopRegression(unittest.TestCase):
    def test_policy_freezes_hops_and_validation_accepts_only_one_or_two(self):
        h = defeat_harness()
        h.lua.execute('''
            local policy=domain:CreateCombatDefeatPolicy()
            assert(policy.defeatPushbackHops==2, 'new runs freeze MANUAL_DEFEAT_PUSHBACK_HOPS')
            assert(domain:ValidateCombatDefeatPolicy(policy).ok)
            policy.defeatPushbackHops=nil
            assert(domain:ValidateCombatDefeatPolicy(policy).ok, 'older frozen policies omit the field')
            for _,bad in ipairs({0,3,1.5,'2'}) do
                policy.defeatPushbackHops=bad
                assert(not domain:ValidateCombatDefeatPolicy(policy).ok, tostring(bad))
            end
            assert(domain:ValidateCombatDefeatPolicy(domain:CreateLegacyCombatDefeatPolicy()).ok)
        ''')

    def test_monster_and_rival_losses_walk_both_hops_with_footprints(self):
        h = defeat_harness()
        h.lua.execute('''
            for _,kind in ipairs({'MONSTER','RIVAL'}) do
                local run,viewer=defeatRun()
                local cause=kind=='MONSTER' and 'MONSTER_DEFEAT' or 'RIVAL_DEFEAT'
                local result=domain:ApplyRegularCombatDefeat(run,viewer,'k-'..kind,kind,cause,{})
                assert(result.ok and not result.duplicate and not result.outcome.routed)
                assert(retreatCalls[1]=='TWO_HOP' and #retreatCalls==1)
                assert(viewer.nodeId=='N3' and viewer.lastNodeId=='N2' and viewer.state=='ACTIVE')
                assert(result.outcome.destinationNodeId=='N3' and result.outcome.viaNodeId=='N2')
                assert(result.outcome.pushbackBlocked==false)
                assert(viewer.visited.N3==true and viewer.visited.N2==nil,
                    'the crossed node is passed through, not visited')
                local own=_ExplorationJournalDomainLogic:ProjectOwnFootprints(run,viewer)
                assert(edges(own)=='N1>N2,N2>N3', 'retreat footprints: '..edges(own))
                assert(run.stopReason=='COMBAT_DEFEAT_PUSHBACK')
                assert(run.lastCombatDefeat.viaNodeId=='N2')
                -- A retried battle key returns the stored outcome and never walks again.
                local traces=traceCount(run)
                local again=domain:ApplyRegularCombatDefeat(run,viewer,'k-'..kind,kind,cause,{})
                assert(again.ok and again.duplicate and again.outcome.destinationNodeId=='N3')
                assert(viewer.nodeId=='N3' and traceCount(run)==traces and #retreatCalls==1)
            end
        ''')

    def test_runs_frozen_before_the_rule_keep_the_one_node_pushback(self):
        h = defeat_harness()
        h.lua.execute('''
            local run,viewer=defeatRun()
            run.combatDefeatPolicy.defeatPushbackHops=nil
            local result=domain:ApplyRegularCombatDefeat(run,viewer,'old','MONSTER','MONSTER_DEFEAT',{})
            assert(result.ok and retreatCalls[1]=='LEGACY' and #retreatCalls==1)
            assert(viewer.nodeId=='N2' and viewer.lastNodeId=='N1' and result.outcome.viaNodeId=='')
            assert(edges(_ExplorationJournalDomainLogic:ProjectOwnFootprints(run,viewer))=='N1>N2')
            -- Legacy v1 policies keep their own frozen path as well.
            run,viewer=defeatRun()
            run.combatDefeatPolicy=domain:CreateLegacyCombatDefeatPolicy()
            viewer.combatDefeatCount=0
            local legacy=domain:ApplyRegularCombatDefeat(run,viewer,'v1','MONSTER','MONSTER_DEFEAT',{})
            assert(legacy.ok and retreatCalls[1]=='LEGACY' and viewer.nodeId=='N2')
        ''')

    def test_routed_rival_retires_in_place_and_leaves_a_visible_notice(self):
        h = defeat_harness()
        h.lua.execute('''
            local run,viewer,mover=defeatRun()
            mover.snapshots[1].injurySeverity='HEAVY'
            local result=domain:ApplyRegularCombatDefeat(run,mover,'rout','MONSTER','MONSTER_DEFEAT',{})
            assert(result.ok and result.outcome.routed)
            assert(#retreatCalls==0, 'a retiring squad is never assigned a retreat node')
            assert(mover.state=='FORCED_ROUTED' and mover.nodeId=='N1')
            assert(result.outcome.destinationNodeId=='N1' and result.outcome.viaNodeId=='')
            assert(result.outcome.pushbackBlocked==false)
            assert(#run.routedRivalNotices==1)
            local row=run.routedRivalNotices[1]
            assert(row.partyId=='P02' and row.nodeId=='N1' and row.tick==run.elapsedTicks)
            local projected=_PlayerRunStateClientProjectionSupportLogic:ProjectRoutedRivalNotices(run)
            assert(#projected==1 and projected[1].partyId=='P02' and projected[1].nodeId=='N1' and projected[1].tick==nil)
            -- Retry: same stored outcome, still exactly one notice.
            assert(domain:ApplyRegularCombatDefeat(run,mover,'rout','MONSTER','MONSTER_DEFEAT',{}).duplicate)
            assert(#run.routedRivalNotices==1)
            -- The saved list survives the JSON round trip that persistence performs.
            local decoded=_HttpService:JSONDecode(_HttpService:JSONEncode(run))
            assert(decoded.routedRivalNotices[1].partyId=='P02' and decoded.routedRivalNotices[1].nodeId=='N1')
        ''')

    def test_unseen_or_player_routs_write_no_notice(self):
        h = defeat_harness()
        h.lua.execute('''
            local run,viewer,mover=defeatRun()
            viewer.nodeId='N3'
            mover.snapshots[1].injurySeverity='HEAVY'
            assert(domain:ApplyRegularCombatDefeat(run,mover,'far','RIVAL','RIVAL_DEFEAT',{}).outcome.routed)
            assert(run.routedRivalNotices==nil, 'a rival the player cannot see retires silently')
            run,viewer,mover=defeatRun()
            viewer.snapshots[1].injurySeverity='HEAVY'
            local own=domain:ApplyRegularCombatDefeat(run,viewer,'self','MONSTER','MONSTER_DEFEAT',{})
            assert(own.outcome.routed and viewer.nodeId=='N1' and run.stopReason=='SETTLEMENT')
            assert(own.outcome.destinationNodeId=='N1' and run.routedRivalNotices==nil)
            -- Maker's JSONEncode rejects a nested empty table, so "no notice" must be an absent field.
            assert(_PlayerRunStateClientProjectionSupportLogic:ProjectRoutedRivalNotices(run)==nil)
            assert(_PlayerRunStateClientProjectionSupportLogic:ProjectRoutedRivalNotices({routedRivalNotices={}})==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
