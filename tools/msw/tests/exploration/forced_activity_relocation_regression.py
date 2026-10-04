"""A forced node change cancels only the old node's pending activity.

Runs authored relocation, claim release, and late activity gates through the mLua
host harness. Boss combat, persistence, UI, and Maker are outside this fixture.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class ForcedActivityRelocationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("ManualExplorationPartyDomainLogic", {"AfterPartyRelocated"})
        self.h.load_class("ManualExplorationNodeFunctionLedgerSupportLogic", {
            "SupportReleaseGlobalNodeFunction"})
        self.h.load_class("ManualExplorationActivityDomainLogic", {
            "EnsureActivityToken", "ParseMiniGameArgument", "ResolveMiniGameActivity",
            "ResolveEventActivity"})
        self.lua.execute("""
            -- Trace and intel presentation do not own activity or node claims.
            _ManualExplorationPartyDomainLogic.RecordPartyTrace=function() end
            _ManualExplorationPartyDomainLogic.ResolveDepartureTrace=function() end
            _ManualExplorationPartyDomainLogic.ResolveArrivalTraceIntel=function() end
            _ManualExplorationPartyDomainLogic.RefreshProximityIntelAfterRelocation=function() end
            _ExplorationRuleCatalogLogic={GetInteger=function(self, key)
                if key=='MINIGAME_SCORE_MAX' then return 100 end
                return 10000
            end}
            function makeActivityRun()
                local first={partyId='P1',nodeId='A',state='ACTIVE',
                    pendingActivity={kind='FARMING',nodeId='A',phase='SITE',
                        miniGameKind='MINING',activityToken='activity-p1',claimToken='claim-p1'},
                    recoveredResources={schemaVersion=2,low_ore=7},
                    recoveredItems={rows={{templateId='earned-before',quantity=1}}},
                    resourceScore=13}
                local second={partyId='P2',nodeId='C',state='ACTIVE',
                    pendingActivity={kind='FARMING',nodeId='C',phase='SITE',
                        miniGameKind='MINING',activityToken='activity-p2',claimToken='claim-p2'}}
                local run={turn=8,elapsedTicks=20,parties={P1=first,P2=second},
                    nodeStates={A={activeClaimPartyId='P1',activeClaimKind='FARMING',
                            activeClaimToken='claim-p1',activeClaimTurn=8},
                        C={activeClaimPartyId='P2',activeClaimKind='FARMING',
                            activeClaimToken='claim-p2',activeClaimTurn=8}}}
                return run,first,second
            end
        """)

    def test_same_node_keeps_activity_and_claim(self):
        self.lua.execute("""
            local run,first=makeActivityRun()
            local activity=first.pendingActivity
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,first,'A','A')
            assert(first.pendingActivity==activity)
            assert(run.nodeStates.A.activeClaimPartyId=='P1')
            assert(run.nodeStates.A.activeClaimToken=='claim-p1')
            assert(_ManualExplorationActivityDomainLogic:ParseMiniGameArgument(
                first.pendingActivity,'activity-p1:MINING:70',100).ok)
            assert(first.recoveredResources.low_ore==7 and first.resourceScore==13)
        """)

    def test_other_node_releases_only_own_claim_and_rejects_late_token(self):
        self.lua.execute("""
            local run,first,second=makeActivityRun()
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,first,'B','A')
            assert(first.nodeId=='B' and first.pendingActivity.kind=='NONE')
            assert(run.nodeStates.A.activeClaimPartyId=='')
            assert(run.nodeStates.A.activeClaimToken=='')
            assert(run.nodeStates.C.activeClaimPartyId=='P2')
            assert(run.nodeStates.C.activeClaimToken=='claim-p2')
            assert(second.pendingActivity.activityToken=='activity-p2')
            assert(first.recoveredResources.low_ore==7 and first.resourceScore==13)
            assert(first.recoveredItems.rows[1].templateId=='earned-before')
            local late=_ManualExplorationActivityDomainLogic:ResolveMiniGameActivity(
                run,first,'activity-p1:MINING:70')
            assert(late.ok==false and late.code=='MINIGAME_NOT_PENDING')
            local cross=_ManualExplorationActivityDomainLogic:ResolveMiniGameActivity(
                run,second,'activity-p1:MINING:70')
            assert(cross.ok==false and cross.code=='MINIGAME_ACTIVITY_TOKEN_INVALID')
            assert(run.nodeStates.C.activeClaimToken=='claim-p2')
        """)

    def test_chest_interruption_preserves_unspent_key_and_unopened_chest(self):
        self.lua.execute("""
            local run,first=makeActivityRun()
            first.pendingActivity={kind='TREASURE_CHEST',nodeId='A',phase='UNLOCK',
                miniGameKind='LOCKPICK',activityToken='chest-p1',claimToken='chest-claim-p1'}
            first.treasureKey={schemaVersion=1,held=true,spent=false}
            run.nodeStates.A.activeClaimKind='TREASURE_CHEST'
            run.nodeStates.A.activeClaimToken='chest-claim-p1'
            run.nodeStates.A.consumed=false
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,first,'B','A')
            assert(first.pendingActivity.kind=='NONE')
            assert(run.nodeStates.A.activeClaimPartyId=='')
            assert(run.nodeStates.A.consumed==false)
            assert(first.treasureKey.held==true and first.treasureKey.spent==false)
            local late=_ManualExplorationActivityDomainLogic:ResolveMiniGameActivity(
                run,first,'chest-p1:LOCKPICK:70')
            assert(late.ok==false and late.code=='MINIGAME_NOT_PENDING')
        """)

    def test_event_choice_after_relocation_is_rejected(self):
        self.lua.execute("""
            local run,first=makeActivityRun()
            first.pendingActivity={kind='EVENT',nodeId='A',eventId='event-before'}
            run.nodeStates.A.activeClaimPartyId=''
            run.nodeStates.A.activeClaimToken=''
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,first,'B','A')
            assert(first.pendingActivity.kind=='NONE')
            local late=_ManualExplorationActivityDomainLogic:ResolveEventActivity(run,first,'YES')
            assert(late.ok==false and late.code=='EVENT_NOT_PENDING')
            assert(first.recoveredResources.low_ore==7 and first.resourceScore==13)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)