"""Production live-auto capture, projection and journal methods with explicit simulation ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LiveAutoNodePresentation(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name, methods in (
            ('MasterDataValueLogic', None),
            ('ExplorationJournalDomainLogic', {'Append', 'CommandKind', 'RememberTrace', 'GetTraceKey'}),
            ('AutoExplorationSimulationLogic', {'ResolveAutoStop', 'IsAutoSimulationHardFailure'}),
            ('LiveAutoExplorationApplicationLogic', {'Advance', 'ProjectNodePresentation', 'Response'}),
            ('ExplorationResultCodecLogic', {'Result', 'Failure'}),
            ('PlayerRunStateClientProjectionSupportLogic', {'CopyClientSafe', 'ProjectClientPendingActivity'}),
        ):
            self.h.load_class(name, methods)
        self.lua.execute('''
            run={liveAuto=true,autoMode=true,playerPartyId='P01',turn=3,parties={}}
            party={partyId='P01',nodeId='N01',state='ACTIVE',pendingActivity={kind='EVENT',
                eventId='evt',nodeId='N01',seed=123,choices={{secret='private'}},displayName='Event'}}
            run.parties.P01=party
            summary={eventCount=0,nodeResolutionCount=0}
            _ManualExplorationActivityDomainLogic={ResolveEventActivity=function(_,r,p,choice)
                p.pendingActivity={kind='NONE'}
                p.lastEventResult={eventId='evt',choice=choice,resolution={outcome='SUCCESS',seed=42}}
                return {ok=true,stopReason='NONE'} end}
            _ManualProgressionCargoSupportLogic={MaterializeAutomaticRewards=function() return {ok=true} end}
            _ExplorationRunQueryLogic={FindOtherPartyAtNode=function()return nil end,
                GetNodeForRun=function()return {nodeType='REST'} end}
            _AutoExplorationTraceLogic={AppendAutoTrace=function()end}
            _AutoExplorationCombatLogic={ResolveAutoMiniGame=function(_,r,p)
                p.pendingActivity={kind='NONE'};return 'NONE' end}
            _DungeonEventLogic={BuildActivityCheckPreviews=function()return {choice1={successChanceBp=7000}} end}
        ''')

    def test_event_snapshot_survives_resolution_and_projection_hides_private_inputs(self):
        self.lua.execute('''
            assert(_AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'EVENT_PRESENTATION','SAFE','d',summary)=='NONE')
            assert(party.pendingActivity.kind=='NONE' and run.livePresentationSequence==1)
            local dto=_LiveAutoExplorationApplicationLogic:ProjectNodePresentation(run)
            assert(dto.activity.kind=='EVENT' and dto.eventResult.choice=='AUTO')
            assert(dto.activity.seed==nil and dto.activity.choices==nil and dto.eventResult.resolution.seed==nil)
            assert(dto.activity.eventChecks.choice1.successChanceBp==7000)
        ''')

    def test_rival_events_do_not_replace_player_foreground(self):
        self.lua.execute('''
            party.partyId='P02';run.parties.P02=party
            _AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'EVENT_PRESENTATION','SAFE','d',summary)
            assert(run.liveNodePresentation==nil)
        ''')

    def test_node_presentation_is_inside_serialized_rpc_payload(self):
        self.lua.execute('''
            _AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'EVENT_PRESENTATION','SAFE','d',summary)
            _MasterDataValueLogic.CopyJsonSafe=_MasterDataValueLogic.CopyValue
            local app=_LiveAutoExplorationApplicationLogic
            app.BuildRun=function()return {runId='job'} end
            app.PendingBattle=function()return nil end
            local owner={GetComponent=function()return {BuildClientRun=function(_,r)return r end} end}
            local response=app:Response(owner,{jobId='job',version=2},{run=run})
            local payload=_HttpService:JSONDecode(response.payloadJson)
            assert(payload.nodePresentation.sequence==1 and payload.nodePresentation.activity.kind=='EVENT')
            assert(payload.nodePresentation.eventResult.choice=='AUTO')
        ''')

    def test_gathering_keeps_prompt_without_starting_a_client_minigame(self):
        self.lua.execute('''
            party.pendingActivity={kind='FARMING',siteKind='ORE',nodeId='N01',miniGameKind='MINING'}
            _AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'MINIGAME','SAFE','d',summary)
            assert(run.liveNodePresentation.activity.kind=='FARMING' and party.pendingActivity.kind=='NONE')
        ''')

    def test_auto_journal_includes_player_but_excludes_unseen_rival(self):
        self.lua.execute('''
            _ExplorationJournalDomainLogic:Append(run,party,'N01','EVENT',{})
            assert(party.journalSequence==1 and party.explorationJournal[1].kind=='EVENT')
            local rival={partyId='P02'}
            _ExplorationJournalDomainLogic:Append(run,rival,'N02','EVENT',{})
            assert(rival.explorationJournal==nil)
            _DungeonExplorationRulesLogic={GetTraceTierIndex=function()return 1 end}
            local trace={partyId='P02',createdTurn=2,expiresTurn=9,fromNodeId='N00',toNodeId='N01'}
            assert(_ExplorationJournalDomainLogic:RememberTrace(run,party,trace,'PRESENCE_ONLY','N01')=='TRACE')
            assert(_ExplorationJournalDomainLogic:RememberTrace(run,party,trace,'PRESENCE_ONLY','N01')=='')
        ''')

    def test_live_step_records_manual_event_kind_once(self):
        self.lua.execute('''
            records={}
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            _ExplorationJournalDomainLogic.RecordOutcome=function(_,r,p,before,node,kind)
                table.insert(records,{node=node,kind=kind}) end
            _AutoExplorationPolicyCatalogLogic={GetInteger=function()return 100 end}
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                run.livePresentationSequence=1
                run.liveNodePresentation={activity={kind='EVENT'}}
                return {ok=true,shouldContinue=true,progressChanged=true,partyId='P01',command='USE_NODE'} end
            local session={run=run,steps=0,summary=summary}
            assert(_LiveAutoExplorationApplicationLogic:Advance(session,{directive='SAFE',dungeonId='d'}).ok)
            assert(#records==1 and records[1].kind=='EVENT' and records[1].node=='N01')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
