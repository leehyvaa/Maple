"""Production live-auto capture, projection and journal methods with explicit simulation ports."""
import json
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
            ('ManualRewardSummaryDomainLogic', None),
            ('ManualProgressionCargoSupportLogic', {'GetOrderedResourceIds', 'CreateRecoveredItems', 'BuildRecoveredItemDeltaRows'}),
        ):
            self.h.load_class(name, methods)
        self.lua.execute('''
            run={liveAuto=true,autoMode=true,playerPartyId='P01',turn=3,parties={}}
            party={partyId='P01',nodeId='N01',state='ACTIVE',pendingActivity={kind='EVENT',
                eventId='evt',nodeId='N01',seed=123,choices={{secret='private'}},displayName='Event'}}
            run.parties.P01=party
            -- The narrow client-party projection is an explicit port in these simulation tests.
            _PlayerRunStateClientProjectionSupportLogic.ProjectClientPlayerParty=function(_,r,p)
                return {partyId=p.partyId,nodeId=p.nodeId,hpPercent=p.hpPercent,supply=p.supply}
            end
            summary={eventCount=0,nodeResolutionCount=0}
            _ManualExplorationActivityDomainLogic={ResolveEventActivity=function(_,r,p,choice)
                p.pendingActivity={kind='NONE'}
                p.lastEventResult={eventId='evt',choice=choice,resolution={outcome='SUCCESS',seed=42}}
                return {ok=true,stopReason='NONE',rewardSummaryCandidate={schemaVersion=2,sourceKind='EVENT',
                    rows={{kind='RESOURCE_ITEM',resourceId='low_mana_stone',quantity=2}}}} end}
            _ManualProgressionCargoSupportLogic.MaterializeAutomaticRewards=function() return {ok=true} end
            _ExplorationRunQueryLogic={FindOtherPartyAtNode=function()return nil end,
                GetNodeForRun=function()return {nodeType='REST'} end}
            _AutoExplorationTraceLogic={AppendAutoTrace=function()end}
            _AutoExplorationCombatLogic={ResolveAutoMiniGameWithPresentation=function(_,r,p)
                p.pendingActivity={kind='NONE'};return 'NONE' end}
            _DungeonEventLogic={BuildActivityCheckPreviews=function()return {choice1={successChanceBp=7000}} end}
            _ManualExplorationCommandDomainLogic={ApplyAutomaticActivityCommand=function(_,r,id,command,arg)
                assert(id==r.playerPartyId and command=='EVENT_CHOICE')
                return _ManualExplorationActivityDomainLogic:ResolveEventActivity(r,r.parties[id],arg)
            end}
        ''')

    def test_event_snapshot_survives_resolution_and_projection_hides_private_inputs(self):
        self.lua.execute('''
            assert(_AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'EVENT_PRESENTATION','SAFE','d',summary)=='NONE')
            assert(party.pendingActivity.kind=='NONE' and run.livePresentationSequence==1)
            local dto=_LiveAutoExplorationApplicationLogic:ProjectNodePresentation(run,'job',4)
            assert(dto.activity.kind=='EVENT' and dto.eventResult.choice=='AUTO')
            assert(dto.activity.seed==nil and dto.activity.choices==nil and dto.eventResult.resolution.seed==nil)
            assert(dto.activity.eventChecks.choice1.successChanceBp==7000)
            assert(dto.rewardSummary.sourceActionId=='job:node:1' and dto.rewardSummary.runId=='job')
            assert(dto.rewardSummary.version==4 and dto.rewardSummary.rows[1].quantity==2)
            assert(run.liveNodePresentation.rewardSummaryCandidate.sourceActionId==nil)
            local next=_LiveAutoExplorationApplicationLogic:ProjectNodePresentation(run,'job',5)
            assert(next.rewardSummary.sourceActionId==dto.rewardSummary.sourceActionId and next.rewardSummary.version==5)
        ''')

    def test_rival_events_do_not_replace_player_foreground(self):
        self.lua.execute('''
            party.partyId='P02';run.parties.P02=party
            _AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'EVENT_PRESENTATION','SAFE','d',summary)
            assert(run.liveNodePresentation==nil)
        ''')

    def test_event_display_states_are_frozen_and_only_shared_projection_crosses_rpc(self):
        self.lua.execute('''
            party.hpPercent=40;party.supply=20;party.seed=123
            local resolve=_ManualExplorationActivityDomainLogic.ResolveEventActivity
            _ManualExplorationActivityDomainLogic.ResolveEventActivity=function(self,r,p,choice)
                local result=resolve(self,r,p,choice);p.hpPercent=80;p.supply=12;return result end
            _AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'EVENT_PRESENTATION','SAFE','d',summary)
            party.hpPercent=5;party.supply=10
            assert(run.liveNodePresentation.partyBefore.hpPercent==40)
            assert(run.liveNodePresentation.partyAfter.hpPercent==80)
            local dto=_LiveAutoExplorationApplicationLogic:ProjectNodePresentation(run,'job',4)
            assert(dto.partyBefore.hpPercent==40 and dto.partyBefore.supply==20)
            assert(dto.partyAfter.hpPercent==80 and dto.partyAfter.supply==12)
            assert(dto.partyBefore.seed==nil and dto.partyAfter.seed==nil)
            assert(dto.partyBefore.pendingActivity==nil)
        ''')

    def test_encounter_choice_uses_existing_trace_without_adding_persisted_fields(self):
        self.lua.execute('''
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            local kind='';_ExplorationJournalDomainLogic.RecordOutcome=function(_,r,p,b,node,k)kind=k end
            _AutoExplorationPolicyCatalogLogic={GetInteger=function()return 100 end}
            run.decisionTrace={}
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                table.insert(run.decisionTrace,{partyId='P02',command='AUTO_ENCOUNTER',argument='RETREAT',otherPartyId='SECRET'})
                table.insert(run.decisionTrace,{partyId='P01',command='AUTO_ENCOUNTER',argument='COOPERATE',otherPartyId='P02'})
                return {ok=true,shouldContinue=true,progressChanged=true,partyId='P01',command='AUTO_ACTIVITY_CONTINUE'} end
            local session={run=run,steps=0,summary=summary}
            local app=_LiveAutoExplorationApplicationLogic
            assert(app:Advance(session,{directive='SAFE',dungeonId='d'}).ok)
            assert(session.liveEncounterChoice.sequence==1 and session.liveEncounterChoice.action=='COOPERATE')
            assert(session.liveEncounterChoice.otherPartyId=='P02' and kind=='ENCOUNTER_CHOICE')
            assert(run.liveEncounterChoice==nil and #run.decisionTrace==2)
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                return {ok=true,shouldContinue=true,progressChanged=true,partyId='P02',command='WAIT'} end
            assert(app:Advance(session,{directive='SAFE',dungeonId='d'}).ok)
            assert(session.liveEncounterChoice==nil)
        ''')

    def test_live_encounter_is_left_pending_for_the_shared_manual_prompt(self):
        self.lua.execute('''
            party.pendingActivity={kind='NONE'};party.pendingEncounter={kind='SQUAD',otherPartyId='P02'}
            _AutoExplorationEncounterLogic={ResolveAutoEncounter=function()error('prompt must be shown first')end}
            _ExplorationRunQueryLogic.FindOtherPartyAtNode=function()return {partyId='P02'}end
            _ManualExplorationEncounterDomainLogic={PrepareSquadEncounter=function()error('frozen choice must not be prepared twice')end}
            assert(_AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'SQUAD_ENCOUNTER','SAFE','d',summary)=='NONE')
            assert(party.pendingEncounter.kind=='SQUAD')
        ''')

    def test_pending_live_input_resumes_without_selecting_or_advancing_an_action_turn(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            run.turn=7;run.elapsedTicks=110;party.commandIndex=3;party.actionGauge=17
            party.pendingActivity={kind='FARMING',phase='SITE'}
            _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function()error('input is not a new turn')end}
            local completed=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
            assert(completed.ok and completed.progressChanged and completed.command=='AUTO_ACTIVITY_CONTINUE')
            assert(run.turn==7 and run.elapsedTicks==110 and party.commandIndex==3 and party.actionGauge==17)
            party.pendingEncounter={kind='SQUAD'}
            _AutoExplorationEncounterLogic={ResolveAutoEncounter=function(_,r,p)
                p.pendingEncounter={kind='NONE'};return 'NONE' end}
            local encounter=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
            assert(encounter.ok and encounter.progressChanged)
            assert(run.turn==7 and run.elapsedTicks==110 and party.commandIndex==3 and party.actionGauge==17)
        ''')

    def test_pending_rival_resolution_failure_is_not_a_successful_scheduler_step(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            run.liveAuto=false;party.pendingActivity={kind='NONE'}
            party.pendingEncounter={kind='SQUAD',otherPartyId='P02'}
            _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function()return party end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end,IsManualMiniGameAutoResolved=ManualMiniGameAutoResolvedByRules}
            _AutoExplorationPolicyCatalogLogic={HasStrategyPlan=function()return true end}
            _AutoExplorationEncounterLogic={ResolveActingDirective=function()return 'SAFE'end,
                ResolveAutoEncounter=function()return 'RIVAL_PLUNDER_PARTY_INVALID'end}
            local result=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
            assert(not result.ok and result.code=='RIVAL_PLUNDER_PARTY_INVALID')
        ''')

    def test_encounter_arrival_obstacle_failure_remains_a_gameplay_outcome(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            party.pendingActivity={kind='NONE'}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end}
            _AutoExplorationPolicyCatalogLogic={HasStrategyPlan=function()return true end}
            _AutoExplorationEncounterLogic={ResolveActingDirective=function()return 'SAFE'end,
                ResolveAutoEncounter=function(_,r,p)
                    p.pendingEncounter={kind='NONE'}
                    p.lastObstacle={kind='PHYSICAL_OBSTACLE'}
                    return 'OBSTACLE_FAILED'
                end}
            for _,live in ipairs({false,true}) do
                run.liveAuto=live
                local npc={partyId='P02',nodeId='N02',state='ACTIVE',
                    pendingActivity={kind='NONE'},pendingEncounter={kind='SQUAD',otherPartyId='P03'}}
                run.parties.P02=npc
                _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function()return npc end}
                summary.obstacleRetryCount=0
                local result=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
                assert(result.ok and result.shouldContinue, tostring(result.code))
                assert(summary.obstacleRetryCount==1 and npc.pendingEncounter.kind=='NONE')
                assert(npc.state=='ACTIVE')
            end
        ''')

    def test_clock_completed_boss_replay_stops_before_the_selected_actor_spends_its_action(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            party.pendingActivity={kind='NONE'};party.actionGauge=100
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end}
            _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function(_,r)
                r.autoBattleReplays={{partyId='P01',encounterKind='BOSS',replay={winner='PARTY'}}}
                return party
            end}
            _ManualExplorationCommandDomainLogic.ApplyCommandForAutoSimulation=function()
                error('next action ran before boss playback acknowledgement')end
            local result=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
            assert(result.ok and result.shouldContinue and result.reason=='BOSS_REPLAY_READY')
            assert(result.partyId=='P01' and party.actionGauge==100 and run.turn==3)
        ''')

    def test_missing_rival_replay_side_is_a_failure_and_keeps_the_pending_battle(self):
        self.lua.execute('''
            party.pendingActivity={kind='NONE'};party.pendingEncounter={kind='NONE'}
            run.pendingRivalBattle={rivalPartyId='MISSING',defenderPartyId='MISSING'}
            local stop=_AutoExplorationSimulationLogic:ResolveAutoStop(run,party,'RIVAL_REPLAY','SAFE','d',summary)
            assert(stop=='RIVAL_PLUNDER_PARTY_MISSING')
            assert(_AutoExplorationSimulationLogic:IsAutoSimulationHardFailure(stop))
            assert(run.pendingRivalBattle.rivalPartyId=='MISSING' and summary.eventCount==0)
        ''')

    def test_live_input_resolution_rejects_non_suffix_failure_codes(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'ResumeLivePlayerActivity'})
        self.lua.execute('''
            party.pendingActivity={kind='NONE'};party.pendingEncounter={kind='SQUAD'}
            _AutoExplorationEncounterLogic={ResolveAutoEncounter=function()return 'RIVAL_PLUNDER_RESOURCE_INVALID'end}
            local result=_AutoExplorationSimulationLogic:ResumeLivePlayerActivity(run,summary,'SAFE','d')
            assert(not result.ok and result.code=='RIVAL_PLUNDER_RESOURCE_INVALID')
        ''')

    def test_pending_encounter_continues_its_arrival_event_in_the_same_step(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            run.liveAuto=false;party.pendingEncounter={kind='SQUAD'}
            _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function()return party end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end,IsManualMiniGameAutoResolved=ManualMiniGameAutoResolvedByRules}
            _AutoExplorationPolicyCatalogLogic={HasStrategyPlan=function()return true end}
            _AutoExplorationEncounterLogic={ResolveActingDirective=function()return 'SAFE'end,
                ResolveAutoEncounter=function(_,r,p)p.pendingEncounter={kind='NONE'};return 'EVENT_PRESENTATION'end}
            local result=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
            assert(result.ok and summary.eventCount==1 and party.pendingActivity.kind=='NONE')
        ''')

    def test_stale_encounter_resumes_the_players_deferred_arrival_without_another_scheduler_turn(self):
        self.h.load_class('AutoExplorationEncounterLogic', {'ResolveAutoEncounter'})
        self.h.load_class('ManualExplorationEncounterDomainLogic', {'SupportResolvePostEncounterArrival'})
        self.lua.execute('''
            _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(_,r,p)return p.partyId==r.playerPartyId end}
            arrived=0
            _ManualExplorationNodeDomainLogic={HandlePlayerArrivalNode=function(_,r,p)
                arrived=arrived+1;p.pendingActivity={kind='EVENT'};return 'EVENT_PRESENTATION'end}
            run.elapsedTicks=110;run.turn=7;party.actionGauge=17;party.commandIndex=3
            for _,case in ipairs({'MOVED','INACTIVE','MISSING'})do
                party.pendingActivity={kind='NONE'};party.pendingEncounter={kind='SQUAD',otherPartyId='P02',postStop='NODE_DEFERRED'}
                party.deferredNodeFunction=true;party.deferredNodeId='N01';party.deferredNodeReason='SQUAD_ENCOUNTER'
                run.parties.P02=case~='MISSING' and {partyId='P02',nodeId=case=='MOVED' and 'N02' or 'N01',
                    state=case=='INACTIVE' and 'FINISHED_PORT' or 'ACTIVE'} or nil
                local stop=_AutoExplorationEncounterLogic:ResolveAutoEncounter(run,party,'SAFE',summary)
                assert(stop=='EVENT_PRESENTATION' and party.pendingEncounter.kind=='NONE')
                assert(not party.deferredNodeFunction and party.pendingActivity.kind=='EVENT')
                assert(run.elapsedTicks==110 and run.turn==7 and party.actionGauge==17 and party.commandIndex==3)
            end
            assert(arrived==3)
        ''')

    def test_resolved_rival_battle_cannot_leave_player_or_npc_waiting_for_a_cleared_encounter(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            run.liveAuto=false;run.turn=7;run.elapsedTicks=110
            _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function()return party end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end,IsManualMiniGameAutoResolved=ManualMiniGameAutoResolvedByRules}
            _AutoExplorationPolicyCatalogLogic={HasStrategyPlan=function()return false end,GetInteger=function()return 100 end}
            _AutoExplorationEncounterLogic={ResolveActingDirective=function()return 'SAFE'end}
            _ManualExplorationCommandDomainLogic.ApplyCommandForAutoSimulation=function()
                error('a resolved encounter must resume arrival rather than wait')end
            _ManualExplorationNodeFunctionLedgerSupportLogic={GetNodeFunctionStatus=function()
                return {available=true,statusCode='OK'}end}
            arrived=0
            _ManualExplorationNodeDomainLogic={HandlePlayerArrivalNode=function(_,r,p)
                arrived=arrived+1;p.pendingActivity={kind='EVENT'};return 'EVENT_PRESENTATION'end}
            for _,id in ipairs({'P01','P02'})do
                party.partyId=id;run.parties[id]=party
                party.pendingEncounter={kind='NONE'};party.pendingActivity={kind='NONE'}
                party.deferredNodeFunction=true;party.deferredNodeReason='SQUAD_ENCOUNTER';party.deferredNodeId='N01'
                party.actionGauge=17;party.commandIndex=3
                local step=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
                assert(step.ok and step.command=='ARRIVAL_WINDOW' and not party.deferredNodeFunction)
                assert(party.pendingActivity.kind=='NONE' and run.turn==7 and run.elapsedTicks==110)
                assert(party.commandIndex==3 and party.actionGauge==17)
            end
            assert(arrived==2 and summary.eventCount==2)
        ''')

    def test_strategy_cannot_skip_any_deferred_destination_arrival(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.lua.execute('''
            run.liveAuto=false;run.turn=7;run.elapsedTicks=110
            _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function()return party end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end}
            _AutoExplorationPolicyCatalogLogic={HasStrategyPlan=function()return useStrategyPlan end}
            _AutoExplorationEncounterLogic={ResolveActingDirective=function()return 'SAFE'end}
            _AutoExplorationDecisionLogic={TickStrategyPlan=function()error('AI skipped arrival')end}
            arrived=0
            _ManualExplorationNodeDomainLogic={HandlePlayerArrivalNode=function(_,r,p)
                arrived=arrived+1;return 'NONE'end}
            for _,strategy in ipairs({false,true})do
              useStrategyPlan=strategy
              for _,id in ipairs({'P01','P02'})do
                party.partyId=id;run.parties[id]=party
                party.pendingActivity={kind='NONE'};party.deferredNodeFunction=true
                party.deferredNodeReason='ARRIVAL_WINDOW';party.deferredNodeId='N01'
                party.actionGauge=17;party.commandIndex=3
                local step=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,summary,'SAFE','d')
                assert(step.ok and step.command=='ARRIVAL_WINDOW' and not party.deferredNodeFunction,id)
                assert(run.turn==7 and run.elapsedTicks==110 and party.actionGauge==17 and party.commandIndex==3)
              end
            end
            assert(arrived==4)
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
            assert(payload.nodePresentation.rewardSummary.version==2)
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

    def test_combined_combat_reward_window_is_session_only_and_owned_by_its_last_replay(self):
        self.lua.execute('''
            party.pendingActivity={kind='NONE'};party.recoveredResources={schemaVersion=2,low_mana_stone=2}
            local before=_ManualRewardSummaryDomainLogic:CaptureParty(party)
            party.recoveredResources.low_mana_stone=7
            run.autoBattleReplays={{partyId='P01',encounterKind='NORMAL',replay={winner='PARTY'}}}
            run.livePresentationSequence=1;run.liveNodePresentation={activity={kind='EVENT'}}
            local session={run=run,acknowledgedBattles=0}
            local app=_LiveAutoExplorationApplicationLogic
            app:CaptureBattleReward(session,before,0,0)
            assert(session.liveBattleRewards['1'].sourceKind=='EVENT')
            assert(run.liveBattleRewards==nil)
            local projected=app:ProjectBattleReward(session,'job',4)
            assert(projected.sourceActionId=='job:battle:1' and projected.version==4)
            assert(projected.rows[1].quantity==5 and projected.sourceKind=='EVENT')
            local reloaded=app:ProjectBattleReward(session,'job',5)
            assert(reloaded.sourceActionId==projected.sourceActionId and reloaded.version==5)
            assert(session.liveBattleRewards['1'].sourceActionId==nil)
            session.acknowledgedBattles=1;assert(app:ProjectBattleReward(session,'job',5)==nil)
            run.autoBattleReplays[2]={partyId='P02',encounterKind='NORMAL',replay={winner='PARTY'}}
            app:CaptureBattleReward(session,before,1,1)
            assert(session.liveBattleRewards['2']==nil)
        ''')

    def test_retreat_uses_shared_signed_loss_summary_without_a_battle_or_persisted_field(self):
        self.lua.execute('''
            party.recoveredResources={schemaVersion=2,low_mana_stone=5};party.supply=20
            _ExplorationJournalDomainLogic.RecordOutcome=function()end
            -- 2026-10-16: a scheduler continuation names nothing of its own; only changed state is journaled.
            local changed=0;_ExplorationJournalDomainLogic.RecordChangedOutcome=function()changed=changed+1 end
            _AutoExplorationPolicyCatalogLogic={GetInteger=function()return 1000 end}
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                party.recoveredResources.low_mana_stone=3;party.supply=18
                return {ok=true,partyId='P01',reason='RETREAT_SUCCESS',command='AUTO_ACTIVITY_CONTINUE',
                    shouldContinue=true,progressChanged=true} end
            local session={run=run,steps=0,summary=summary}
            local app=_LiveAutoExplorationApplicationLogic
            assert(app:Advance(session,{directive='SAFE',dungeonId='d'}).ok)
            assert(changed==1)
            local reward=app:ProjectActivityReward(session,'job',4)
            assert(reward.outcome=='LOSS' and reward.sourceKind=='RIVAL' and reward.rows[1].quantity==-2)
            assert(reward.sourceActionId=='job:input:1' and run.liveActivityRewardCandidate==nil)
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                return {ok=true,partyId='P02',command='WAIT',shouldContinue=true,progressChanged=true} end
            assert(app:Advance(session,{directive='SAFE',dungeonId='d'}).ok)
            assert(app:ProjectActivityReward(session,'job',5)==nil)
        ''')


class AutoMiniGamePresentationBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('MasterDataValueLogic')
        cls.h.load_class('AutoExplorationCombatLogic', {'ResolveAutoMiniGame', 'ResolveAutoMiniGameWithPresentation'})
        cls.h.load_class('AutoExplorationSimulationLogic', {'BuildFrozenSimulationResult'})
        cls.h.load_class('ManualExplorationCommandDomainLogic', {'ApplyCommand', 'ApplyAutomaticActivityCommand'})
        cls.h.load_class('ExplorationCheckpointCodecLogic', {'PendingBattle'})

    def setUp(self):
        self.lua.execute('''
            run={liveAuto=true,parties={P01={partyId='P01',pendingActivity={kind='FARMING',phase='TRAP',nodeId='N01',miniGameKind='SPIKE_PATH',seed=99}}}}
            party=run.parties.P01;presentation={activity=party.pendingActivity};summary={miniGameCount=0}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function()return 2 end}
            _AutoExplorationCombatLogic.BuildMiniGameScore=function()return 73 end
            _AutoExplorationTraceLogic={AppendAutoTrace=function()end}
            phases=0
            _ManualExplorationActivityDomainLogic={EnsureActivityToken=function(_,a)a.activityToken='token' end,
                ResolveMiniGameActivity=function(_,r,p,argument)
                    phases=phases+1;p.lastMiniGameEnvelope={verifiedScore=61}
                    if p.pendingActivity.phase=='TRAP' then
                        p.pendingActivity.phase='SITE';p.pendingActivity.miniGameKind='MINING'
                        return {ok=true,continueMiniGame=true}
                    end
                    p.pendingActivity={kind='NONE'}
                    return {ok=true,rewardSummaryCandidate={schemaVersion=2,sourceKind='MINING',rows={{quantity=2}}}}
                end}
        ''')

    def install_command_ports(self):
        self.lua.execute('''
            run.playerPartyId='P01';run.autoMode=true;run.state='ACTIVE';run.environment={};run.turn=7;run.decisionTrace={}
            party.state='ACTIVE';party.commandIndex=3;party.actionGauge=17
            _AsyncSnapshotLogic={CopyValue=function(_,v)return _MasterDataValueLogic:CopyValue(v)end}
            _ExplorationRunVersionLogic={GraphSchemaVersion=1,RunRuleVersion='v',RunRulesVersion='v'}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                if key=='MANUAL_MINIGAME_AUTO_RESOLVE' then return 1 end
                return 100 end,IsManualMiniGameAutoResolved=ManualMiniGameAutoResolvedByRules}
            _ManualExplorationRunDomainLogic={EnsureGraphSchema=function()return true end}
            _ManualExplorationPartyDomainLogic={EnsureDiscoveredNodeTypes=function()end}
            _ExplorationRunQueryLogic={GetNodeForRun=function()return {nodeType='FARMING'}end,GetBossNodeId=function()return 'B'end}
            _DimensionalInvasionDomainLogic={IsEroded=function()return false end,HasPendingPlayerBattle=function()return false end}
            _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(_,r,p)return p.partyId==r.playerPartyId end}
            earthquakeUpdates=0;environmentUpdates=0
            _ManualExplorationEnvironmentDomainLogic={UpdateEarthquake=function()earthquakeUpdates=earthquakeUpdates+1 end,
                UpdateEnvironment=function()environmentUpdates=environmentUpdates+1;return {ok=true}end}
        ''')

    def test_trap_and_site_are_captured_once_from_pre_resolution_snapshots(self):
        self.lua.execute('''
            assert(_AutoExplorationCombatLogic:ResolveAutoMiniGameWithPresentation(run,party,summary,presentation)=='NONE')
            assert(phases==2 and summary.miniGameCount==2 and party.pendingActivity.kind=='NONE')
            assert(#presentation.gatheringPhases==2 and presentation.gatheringPhases[1].activity.phase=='TRAP')
            assert(presentation.gatheringPhases[2].activity.phase=='SITE')
            assert(presentation.gatheringPhases[1].score==61 and presentation.rewardSummaryCandidate.sourceKind=='MINING')
        ''')

    def test_batch_entry_retains_no_watching_data(self):
        self.lua.execute('''
            assert(_AutoExplorationCombatLogic:ResolveAutoMiniGame(run,party,summary)=='NONE')
            assert(phases==2 and run.liveNodePresentation==nil)
        ''')

    def test_phase_budget_exhaustion_is_a_failure_not_a_successful_unresolved_activity(self):
        self.lua.execute('''
            _AutoExplorationPolicyCatalogLogic.GetInteger=function()return 1 end
            assert(_AutoExplorationCombatLogic:ResolveAutoMiniGameWithPresentation(run,party,summary,presentation)=='MINIGAME_PHASE_LIMIT_FAILED')
            assert(party.pendingActivity.phase=='SITE' and phases==1)
        ''')

    def test_live_completions_use_manual_validation_clock_and_scoring_without_extra_trace_bytes(self):
        self.install_command_ports()
        self.lua.execute('''
            local manual=_MasterDataValueLogic:CopyValue(run);manual.autoMode=false;manual.liveAuto=false
            local first=_ManualExplorationCommandDomainLogic:ApplyCommand(manual,'P01','MINIGAME_COMPLETE','token:SPIKE_PATH:0',1,'v','v')
            assert(first.ok and first.stopReason=='MINIGAME')
            local second=_ManualExplorationCommandDomainLogic:ApplyCommand(first.run,'P01','MINIGAME_COMPLETE','token:MINING:0',1,'v','v')
            assert(second.ok and second.run.parties.P01.pendingActivity.kind=='NONE')
            assert(_AutoExplorationCombatLogic:ResolveAutoMiniGameWithPresentation(run,party,summary,presentation)=='NONE')
            assert(earthquakeUpdates==4 and environmentUpdates==4)
            assert(run.turn==7 and party.commandIndex==3 and party.actionGauge==17)
            assert(#run.decisionTrace==0 and #second.run.decisionTrace==2)
            assert(_HttpService:JSONEncode(party.lastMiniGameEnvelope)==_HttpService:JSONEncode(second.run.parties.P01.lastMiniGameEnvelope))
            party.pendingActivity={kind='EVENT'}
            assert(_ManualExplorationCommandDomainLogic:ApplyAutomaticActivityCommand(run,'P01','WAIT','').code=='COMMAND_NOT_ALLOWED')
            assert(_ManualExplorationCommandDomainLogic:ApplyAutomaticActivityCommand(run,'P02','EVENT_CHOICE','AUTO').code=='COMMAND_NOT_ALLOWED')
        ''')

    def test_encounter_completion_shares_validation_and_environment_without_spending_a_turn(self):
        self.install_command_ports()
        self.lua.execute('''
            party.pendingActivity={kind='NONE'};party.pendingEncounter={kind='SQUAD'}
            _ManualExplorationEncounterDomainLogic={ResolveEncounterChoice=function(_,r,p,choice)
                assert(choice=='COOPERATE');p.pendingEncounter={kind='NONE'};return 'NONE' end}
            local result=_ManualExplorationCommandDomainLogic:ApplyAutomaticActivityCommand(run,'P01','ENCOUNTER_CHOICE','COOPERATE')
            assert(result.ok and result.stopReason=='NONE' and party.pendingEncounter.kind=='NONE')
            assert(earthquakeUpdates==1 and environmentUpdates==1)
            assert(run.turn==7 and party.commandIndex==3 and party.actionGauge==17 and #run.decisionTrace==0)
        ''')

    def test_new_watching_data_never_expands_terminal_storage_payload(self):
        self.h.load_class('SharedBossEncounterDomainLogic', {'ClearAutoReplayObservers'})
        self.lua.execute('''
            run.liveNodePresentation={activity={kind='FARMING'},gatheringPhases={{activity={phase='TRAP'}}},rewardSummaryCandidate={rows={1}}}
            run.liveNodePresentation.partyBefore={snapshots={{seed=100,payload=string.rep('x',12000)}}}
            run.liveNodePresentation.partyAfter={snapshots={{seed=100,payload=string.rep('y',12000)}}}
            run.playerPartyId='P01';run.parties.P01.state='FINISHED_PORT'
            run.environment={};run.matchSummary={};run.decisionTrace={};run.turn=2
            run.environment.bossEncounters={boss={hp=123,
                autoReplayObservers={P02={privateCursor=77,roster=string.rep('z',12000)}}}}
            _ManualProgressionCargoSupportLogic={MaterializeAllAutomaticRewards=function()return {ok=true}end}
            _DungeonResultReportLogic={Build=function()return {summary={}}end}
            _ManualExplorationRunDomainLogic={BuildSignature=function()return 'same'end}
            local original=_MasterDataValueLogic:CopyValue(run)
            original.liveNodePresentation.gatheringPhases=nil;original.liveNodePresentation.rewardSummaryCandidate=nil
            original.liveNodePresentation.partyBefore=nil;original.liveNodePresentation.partyAfter=nil
            original.environment.bossEncounters.boss.autoReplayObservers=nil
            local baseline=_AutoExplorationSimulationLogic:BuildFrozenSimulationResult(original,summary,'SAFE',{})
            local result=_AutoExplorationSimulationLogic:BuildFrozenSimulationResult(run,summary,'SAFE',{})
            assert(result.ok and result.run.liveNodePresentation.activity.kind=='FARMING')
            assert(result.run.liveNodePresentation.gatheringPhases==nil and result.run.liveNodePresentation.rewardSummaryCandidate==nil)
            assert(result.run.liveNodePresentation.partyBefore==nil and result.run.liveNodePresentation.partyAfter==nil)
            assert(result.run.environment.bossEncounters.boss.autoReplayObservers==nil)
            storedBaseline=_HttpService:JSONEncode(baseline);storedAfter=_HttpService:JSONEncode(result)
        ''')
        baseline = self.lua.globals().storedBaseline
        after = self.lua.globals().storedAfter
        self.assertEqual(json.loads(after), json.loads(baseline))
        self.assertEqual(len(after.encode('utf-8')), len(baseline.encode('utf-8')))

    def test_pending_battle_location_and_legacy_rows_use_the_same_non_mutating_projection(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'PendingBattle'})
        self.lua.execute('''
            local session={jobId='job',acknowledgedBattles=0,run={autoBattleReplays={
                {nodeId='BATTLE_NODE',replay={winner='MONSTER'}},{replay={winner='PARTY'}}}}}
            local original=_HttpService:JSONEncode(session)
            for _,logic in ipairs({_AutoExplorationSimulationLogic,_ExplorationCheckpointCodecLogic})do
                local first=logic:PendingBattle(session)
                assert(first.battleId=='job:1' and first.nodeId=='BATTLE_NODE')
                session.acknowledgedBattles=1
                local legacy=logic:PendingBattle(session)
                assert(legacy.battleId=='job:2' and legacy.nodeId=='' and legacy.replay.winner=='PARTY')
                session.acknowledgedBattles=0
            end
            assert(_HttpService:JSONEncode(session)==original)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
