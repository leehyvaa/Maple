"""Authored manual command owner with native UI/transport ports; no Maker result claimed."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'))
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments, lower_continue

class ManualRequestRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        for name in ('UIRequestWaitLogic','ManualRequestRecoveryLogic','ManualExplorationRequestViewPolicyLogic'):
            cls.h.load_class(name)
        cls.h.load_class('ManualExplorationRequestPollSupportLogic',{'Install','SupportSendCommand','PredictsSupplyRout'})
        cls.h.load_class('ManualExplorationMapGraphRequestPresenterLogic')
        source=(ROOT/'RootDesk/MyDesk/Exploration/UI/ManualRequestRecoveryLogic.mlua').read_text(encoding='utf-8-sig')
        for name in ('OnObservedResult','OnWriteConfirmed'):
            converted=source.replace('handler '+name+'(', 'method void '+name+'(',1)
            body=next(b for n,_,b in method_bodies(converted)if n==name)
            cls.lua.globals()._ManualRequestRecoveryLogic[name]=cls.lua.eval('function(self,event)\n'+lower_continue(lower_compound_assignments(body))+'\nend')

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end;function isvalid(v)return v~=nil end
            _UtilLogic.ElapsedSeconds=0
            temp={};phase='IDLE';id='';deadline=0;active=true;run={runId='run-1',version=7};policy=true
            proofReads={};detailReads={};commands={};loadingCancelled=0;coverReleased=0
            waitOwner=_UIRequestWaitLogic;waitOwner:OnEndPlay();waitOwner:RegisterPolicyPort({enabled=function()return policy end})
            recovery=_ManualRequestRecoveryLogic;recovery.Context=nil
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON'}
            _SupplyBlackoutOverlayLogic={CancelEscapeWait=function()coverReleased=coverReleased+1 end,CancelPredictedBlackout=function()end}
            _IllustratedLoadingLogic={Mode='MANUAL',Ticket='ticket',Cancel=function()loadingCancelled=loadingCancelled+1 end}
            bridge={}
            c={GetTemp=function()return temp end,GetRun=function()return run end,GetManual=function()return {} end,
                GetBridge=function()return bridge end,GetSessionActive=function()return active end,
                GetRequestPhase=function()return phase end,SetRequestPhase=function(v)phase=v end,
                GetPendingRequestId=function()return id end,SetPendingRequestId=function(v)id=v end,
                GetRequestDeadline=function()return deadline end,SetRequestDeadline=function(v)deadline=v end,
                GetRequestTimeoutSeconds=function()return 10 end,
                GetLoadingTicket=function()return 'ticket' end,SetLoadingTicket=function()end,
                SetRunInteractionEnabled=function()end,GetPlayerParty=function()return {} end,
                CloseButton={Enable=false,Entity={Enable=false}},InventoryButton={Enable=false},RuleCodexButton={Enable=false},StatusText={Text=''}}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,rid,q)table.insert(proofReads,{operation=op,id=rid,query=q})end}
            _GameRequestBridgeExplorationLogic={RequestGetManualRunDetail=function(_,b,rid)table.insert(detailReads,rid)end,
                RequestManualCommand=function(_,b,rid,cmd,arg,ver,req)table.insert(commands,{runId=rid,command=cmd,argument=arg,version=ver,id=req})end}
            _UIPresentationEventBusLogic={DecodeObject=function()return decoded end}
            _SupportDiagnosticLogic={BeginRequest=function(_,op,rid)return rid end}
            _GameAudioPresentationLogic={TrackManualCommand=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ManualExplorationRequestPollSupportLogic:Install('default',c)
            function tick(dt)waitOwner:Advance(dt);recovery:OnUpdate(dt)end
            function track(op,rid)
                phase=op=='StartRun' and 'STARTING' or ((op=='Load' or op=='ManualRunDetail') and 'LOADING:INITIAL' or 'COMMAND:MOVE_PARTY')
                id=rid;deadline=10;return recovery:Track(c,op,rid)
            end
            function prove(row)recovery:OnObservedResult({Operation=row.operation,RequestId=row.id,QueryId=row.query,Known=true,Ok=true})end
        ''')

    def check(self,code):self.lua.execute(code)

    def test_normal_result_keeps_existing_presentation_and_adds_no_reads(self):
        self.check("assert(track('ManualCommand','one'));assert(not recovery:Consume('ManualCommand',{clientActionId='one',ok=true}));tick(20);assert(#proofReads==0 and #detailReads==0 and not recovery:Owns(c))")

    def test_two_second_cover_release_and_ten_second_cleanup_even_off(self):
        self.check("policy=false;track('ManualCommand','one');tick(1.99);assert(not c.CloseButton.Enable);tick(.01);assert(c.CloseButton.Enable and c.InventoryButton.Enable and coverReleased==1 and loadingCancelled==1);tick(8);assert(phase=='RECOVERING' and id=='' and temp.manualRequestRecovery.intent.id=='one' and #proofReads==0)")

    def test_missing_reply_never_resends_mutation(self):
        self.check("_ManualExplorationRequestPollSupportLogic:SupportSendCommand('default','MOVE_PARTY','N02');for i=1,20 do tick(20);_ManualExplorationRequestPollSupportLogic:SupportSendCommand('default','MOVE_PARTY','N02')end;assert(#commands==1 and commands[1].argument=='N02' and commands[1].version==7 and #proofReads==1 and #detailReads==0)")

    def test_exact_proof_then_fresh_detail_releases_original_guard(self):
        self.check("track('ManualCommand','one');tick(10);tick(2);prove(proofReads[1]);tick(2);assert(#detailReads==1 and #proofReads==1);decoded={activeRun={run={runId='run-1'}}};assert(not recovery:Consume('ManualRunDetail',{clientActionId=detailReads[1],ok=true,payloadJson='fixture'}));assert(not recovery:Owns(c))")

    def test_wrong_run_detail_cannot_release_confirmed_original(self):
        self.check("track('ManualCommand','one');tick(10);tick(2);prove(proofReads[1]);tick(2);decoded={activeRun={run={runId='different'}}};assert(recovery:Consume('ManualRunDetail',{clientActionId=detailReads[1],ok=true,payloadJson='fixture'}));assert(temp.manualRequestRecovery.intent.id=='one' and phase=='RECOVERING')")

    def test_unknown_response_does_not_allow_a_second_start(self):
        self.check("track('StartRun','one');assert(recovery:Consume('StartRun',{clientActionId='one',ok=false,code='SAVE_FAILED'}));assert(not track('StartRun','two'));tick(2);assert(#proofReads==1 and proofReads[1].id=='one')")

    def test_late_result_after_leaving_never_reads_or_reopens(self):
        self.check("track('ManualCommand','one');recovery:Leave(c,false);active=false;_UIScreenStateLogic.CurrentScreen='PRODUCT_HOME';assert(recovery:Consume('ManualCommand',{clientActionId='one',ok=true}));tick(20);assert(#proofReads==0 and #detailReads==0 and _UIScreenStateLogic.CurrentScreen=='PRODUCT_HOME')")

    def test_reentry_keeps_original_intent_and_read_budget(self):
        self.check("track('ManualCommand','one');tick(10);tick(2);recovery:Leave(c,false);active=false;recovery:Consume('ManualCommand',{clientActionId='one',ok=true});active=true;assert(recovery:Enter(c));tick(2);assert(#proofReads==1 and #detailReads==1);assert(temp.manualRequestRecovery.intent.waitReads==2)")

    def test_read_only_recovery_is_at_most_two_reads(self):
        self.check("track('Load','one');for i=1,20 do tick(20)end;assert(#proofReads==0 and #detailReads==2 and next(waitOwner.Entries)==nil)")

    def test_known_failure_proof_releases_the_command_guard_immediately(self):
        # A never-admitted command (REQUEST_NOT_STARTED) must not block new commands for the session.
        self.check("track('ManualCommand','one');tick(10);tick(2);local p=proofReads[1];recovery:OnObservedResult({Operation=p.operation,RequestId=p.id,QueryId=p.query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'});assert(temp.manualRequestRecovery.intent==nil);assert(track('ManualCommand','two'))")

    def test_late_definite_rejection_releases_the_command_guard(self):
        self.check("track('ManualCommand','one');tick(10);assert(recovery:Consume('ManualCommand',{clientActionId='one',ok=false,code='RUN_VERSION_CONFLICT'}));assert(temp.manualRequestRecovery.intent==nil)")

    def test_unanswered_proof_is_asked_again_on_reentry_after_thirty_seconds(self):
        self.check("track('ManualCommand','one');tick(10);tick(2);assert(#proofReads==1);recovery:Leave(c,false);_UtilLogic.ElapsedSeconds=20;assert(recovery:Enter(c));tick(2);assert(#proofReads==1);recovery:Leave(c,false);_UtilLogic.ElapsedSeconds=31;assert(recovery:Enter(c));tick(2);assert(#proofReads==2 and proofReads[2].id=='one')")

    def test_confirmed_intent_with_failed_view_is_released_on_reentry(self):
        self.check("track('ManualCommand','one');tick(10);tick(2);prove(proofReads[1]);tick(2);decoded={activeRun={run={runId='different'}}};recovery:Consume('ManualRunDetail',{clientActionId=detailReads[1],ok=true,payloadJson='fixture'});assert(temp.manualRequestRecovery.intent~=nil);recovery:Leave(c,false);assert(not recovery:Enter(c));assert(temp.manualRequestRecovery.intent==nil and track('ManualCommand','two'))")

    def test_unknown_proofs_keep_being_asked_after_the_read_budget_is_spent(self):
        # Two unknown/unanswered proofs used to spend the budget and leave the command guard for the session.
        self.check('''
            track('ManualCommand','one');tick(10);tick(2);assert(#proofReads==1)
            local function later(s)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+s;tick(s)end
            later(29);assert(#proofReads==1)
            later(1);assert(#proofReads==2 and proofReads[2].id=='one')
            temp.manualRequestRecovery.intent.waitReads=2
            later(30);assert(#proofReads==3 and #commands==0)
            policy=false;later(60);assert(#proofReads==3);policy=true
            local p=proofReads[3];recovery:OnObservedResult({Operation=p.operation,RequestId=p.id,QueryId=p.query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
            assert(temp.manualRequestRecovery.intent==nil,'known failure releases the command guard')
        ''')

    def test_wrong_proof_request_is_ignored(self):
        self.check("track('ManualCommand','one');tick(10);tick(2);local p=proofReads[1];recovery:OnObservedResult({Operation=p.operation,RequestId='wrong',QueryId=p.query,Known=true,Ok=true});tick(2);assert(#detailReads==0)")

    def test_account_confirmation_requires_the_exact_rpc(self):
        self.check("track('ManualCommand','one');tick(10);recovery:OnWriteConfirmed({RequestId='one',RequestOperation='RequestStartRun'});assert(not temp.manualRequestRecovery.intent.confirmed);recovery:OnWriteConfirmed({RequestId='one',RequestOperation='RequestManualCommand'});tick(2);assert(#detailReads==1 and #proofReads==0)")

    def test_session_end_retires_automatic_work(self):
        self.check("track('ManualCommand','one');tick(10);recovery:OnEndPlay();tick(20);assert(#proofReads==0 and #detailReads==0 and recovery.Context==nil)")

    def test_completed_runtime_replaces_queued_metadata_with_one_fresh_view(self):
        self.check("track('StartRun','one');tick(10);recovery:ConfirmRuntime('one','RequestStartRun','MANUAL_DISPATCH_RUNTIME','MANUAL_RUNTIME');tick(2);assert(#detailReads==1 and #proofReads==0 and temp.manualRequestRecovery.intent.confirmed and temp.manualRequestRecovery.intent.waitReads==1)")

    def test_unrelated_runtime_or_closed_visit_never_takes_over_screen(self):
        self.check("track('StartRun','one');tick(10);recovery:ConfirmRuntime('other','RequestStartRun','MANUAL_DISPATCH_RUNTIME','MANUAL_RUNTIME');recovery:ConfirmRuntime('one','RequestStartLeagueMatch','LEAGUE_DISPATCH_RUNTIME','MANUAL_RUNTIME');recovery:ConfirmRuntime('one','RequestStartRun','OTHER','MANUAL_RUNTIME');assert(not temp.manualRequestRecovery.intent.confirmed);recovery:Leave(c,false);active=false;recovery:ConfirmRuntime('one','RequestStartRun','MANUAL_DISPATCH_RUNTIME','MANUAL_RUNTIME');tick(10);assert(#detailReads==0 and #commands==0)")

    def install_presenter_context(self):
        """Real presenter/policy; named facade state, renderer and native route are ports."""
        self.check('''
            presenter=_ManualExplorationMapGraphRequestPresenterLogic
            _LiveAutoExplorationHandoffLogic={HandleResult=function()return false end}
            _ManualRewardSummaryHandoffLogic={Reset=function()end}
            projection={StartAttemptCount=0,MaxStartAttempts=1,PendingMoveFrom='',PendingMoveTo='',
                MoveTargets={},SelectedDungeonId='dungeon',SelectedSquadId='squad'}
            for _,name in ipairs({'StartAttemptCount','MaxStartAttempts','PendingMoveFrom','PendingMoveTo',
                'PendingCommandResult','PendingRivalOrigins','MoveTargets','ActiveActivity','SelectedDungeonId','SelectedSquadId'}) do
                c['Get'..name]=function()return projection[name]end
                c['Set'..name]=function(value)projection[name]=value end
            end
            c.SetSessionActive=function(value)active=value end
            c.SetRun=function(value)run=value end;c.SetManual=function(value)manual=value end
            c.ScreenRoot={Enable=true};c.ClearPresentationTimers=function()end
            renderCalls=0;navigationCalls=0
            c.Render=function()renderCalls=renderCalls+1 end;c.PresentPendingActivityIfNeeded=function()end
            _UIScreenStateLogic.Navigate=function()navigationCalls=navigationCalls+1 end
            _IllustratedLoadingLogic.Complete=function()end
            presenter:Install('default',c)
            -- A stored ActiveRun state with a rendered map; invalid states now pause into explicit recovery.
            decoded={activeRun={state='ACTIVE_WAITING_INPUT',version=7,run={runId='run-1',version=7,manual={graph={}}}}}
        ''')

    def test_actual_release_fault_cannot_skip_two_second_controls_or_hard_cleanup_off(self):
        self.check('''
            policy=false;track('ManualCommand','original')
            _SupplyBlackoutOverlayLogic.CancelEscapeWait=function()error('cover consumer')end
            _IllustratedLoadingLogic.Cancel=function()error('loading consumer')end
            tick(1.99);assert(not c.CloseButton.Enable);tick(.01)
            assert(c.CloseButton.Enable and c.InventoryButton.Enable and c.RuleCodexButton.Enable)
            tick(8);assert(phase=='RECOVERING' and id=='' and deadline==0)
            assert(temp.manualRequestRecovery.intent.id=='original' and #commands==0 and #proofReads==0)
        ''')

    def test_actual_presenter_decode_fault_retains_acknowledged_identity_without_replay(self):
        self.install_presenter_context()
        self.check('''
            track('ManualCommand','original');local before=run
            _UIPresentationEventBusLogic.DecodeObject=function()error('decode consumer')end
            assert(pcall(function()presenter:SupportHandleRequestResult('default','ManualCommand',
                {clientActionId='original',ok=true,payloadJson='invalid'})end))
            assert(run==before and phase=='RECOVERING' and id=='' and c.CloseButton.Enable)
            assert(temp.manualRequestRecovery.intent.id=='original' and temp.manualRequestRecovery.intent.confirmed)
            tick(2);assert(#detailReads==1 and #proofReads==0 and #commands==0)
            recovery:OnEndPlay();tick(20);assert(#detailReads==1 and recovery.Context==nil)
        ''')

    def test_actual_presenter_render_and_route_faults_preserve_bounded_read_owner(self):
        for boundary in ('render', 'route'):
            with self.subTest(boundary=boundary):
                self.setUp();self.install_presenter_context()
                self.check(f"boundary='{boundary}'")
                self.check('''
                    track('ManualRunDetail','read-original');phase='LOADING:DETAIL:TIMEOUT_RECOVERY'
                    if boundary=='render' then c.Render=function()error('render consumer')end
                    else
                        decoded.activeRun.run.pendingBattleReplay={battleId='battle'}
                        _UIScreenStateLogic.Navigate=function()navigationCalls=navigationCalls+1;error('route consumer')end
                    end
                    assert(pcall(function()presenter:SupportHandleRequestResult('default','ManualRunDetail',
                        {clientActionId='read-original',ok=true,payloadJson='fixture'})end))
                    assert(phase=='RECOVERING' and deadline==0 and c.CloseButton.Enable)
                    assert(temp.manualRequestRecovery.active.id=='read-original' and #commands==0)
                    for i=1,12 do tick(20)end
                    assert(#detailReads==2 and #proofReads==0)
                    recovery:Leave(c,false);active=false;_UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
                    local before=navigationCalls;tick(20);assert(navigationCalls==before and #detailReads==2)
                ''')

    def test_confirmed_detail_decode_failure_keeps_parent_and_normal_presenter_has_no_extra_read(self):
        self.install_presenter_context()
        self.check('''
            track('ManualRunDetail','normal');phase='LOADING:DETAIL:TIMEOUT_RECOVERY'
            presenter:SupportHandleRequestResult('default','ManualRunDetail',
                {clientActionId='normal',ok=true,payloadJson='fixture'})
            tick(20);assert(renderCalls==1 and not recovery:Owns(c) and #detailReads==0 and #proofReads==0)
            track('ManualCommand','unknown');tick(10);tick(2);prove(proofReads[1]);tick(2)
            _UIPresentationEventBusLogic.DecodeObject=function()error('confirmed decode')end
            assert(pcall(function()recovery:Consume('ManualRunDetail',
                {clientActionId=detailReads[1],ok=true,payloadJson='fixture'})end))
            assert(temp.manualRequestRecovery.intent.id=='unknown' and temp.manualRequestRecovery.intent.confirmed)
            for i=1,10 do tick(20)end
            assert(#detailReads==1 and #proofReads==1 and #commands==0 and phase=='RECOVERING')
        ''')

    def install_prepared_node_ack_context(self):
        """Actual command/event/presenter/policy; transport, widgets and final route are ports."""
        self.install_presenter_context()
        for name in ('UIPresentationBridgeSupportLogic','UIPresentationEventBusLogic',
                     'ManualExplorationMapViewPolicyLogic','ManualExplorationPresentationCatalogLogic',
                     'ExpeditionPresentationRuleCatalogLogic'):
            self.lua.globals()['_' + name]=self.h.load_class(name)
        self.check('_UIPresentationEventBusLogic:OnEndPlay()')
        source=(ROOT/'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua').read_text(encoding='utf-8-sig')
        converted=source.replace('handler OnManualRequestResult(', 'method void OnManualRequestResult(',1)
        body=next(b for n,_,b in method_bodies(converted) if n=='OnManualRequestResult')
        self.check('''
            manual={playerPartyId='P01',parties={P01={nodeId='N17'}},turn=1}
            run={runId='run-1',version=59,manual=manual,combatPreparation={preparation=true}}
            c.GetManual=function()return manual end
            c.GetPlayerParty=function()return manual.parties.P01 end
            c.PresentCommandResult=function(result,json)presenter:SupportPresentCommandResult('default',result,json)end
            c.ResetTransientPresentation=function()end
            bridge.InvalidateSnapshotCache=function()end
            _ManualCombatOutcomePresenterLogic={StageCommand=function()end}
            _BattleTransitionOverlayLogic={IsIntroActive=function()return false end,Abort=function()end}
            routeAction='';routePayload=''
            _UIScreenStateLogic.Navigate=function(_,action,payload)
                navigationCalls=navigationCalls+1;routeAction=action;routePayload=payload
            end
            receiver={HandleRequestResult=function(_,op,envelope)
                presenter:SupportHandleRequestResult('default',op,envelope)
            end}
            _UIScreenStateLogic.CurrentScreen='NODE'
            function startPrepared()
                _ManualExplorationRequestPollSupportLogic:SupportSendCommand('default','START_COMBAT','[1,2,3]')
                return id
            end
            function ackPrepared(requestId)
                local payload={run={runId='run-1',version=60,manual=manual},
                    version=60,replay={battleId='battle-1',runId='run-1',cues={}}}
                receiver:OnManualRequestResult({Topic='REQUEST_RESULT',Action='ManualCommand',
                    PayloadJson=_HttpService:JSONEncode({clientActionId=requestId,ok=true,code='OK',
                    currentVersion=60,payloadJson=_HttpService:JSONEncode(payload)})})
            end
        ''')
        self.lua.globals().receiver.OnManualRequestResult=self.lua.eval(
            'function(self,event)\n'+lower_continue(lower_compound_assignments(body))+'\nend')

    def test_prepared_node_start_ack_reaches_actual_replay_route_without_extra_reads(self):
        self.install_prepared_node_ack_context()
        self.check('''
            local original=startPrepared()
            assert(phase=='COMMAND:START_COMBAT' and #commands==1 and commands[1].id==original)
            ackPrepared(original)
            assert(phase=='IDLE' and id=='' and run.version==60,
                'ACK state '..tostring(phase)..'/'..tostring(id)..'/'..tostring(run.version))
            assert(routeAction=='START_MANUAL_REPLAY' and navigationCalls==1)
            local projected=_HttpService:JSONDecode(routePayload)
            assert(projected.replay.battleId=='battle-1' and projected.run.version==60)
            assert(not recovery:Owns(c))
            tick(20);assert(#proofReads==0 and #detailReads==0 and #commands==1)
        ''')

    def test_prepared_node_timeout_keeps_exact_snapshot_and_unrelated_screen_stays_closed(self):
        self.install_prepared_node_ack_context()
        self.check('''
            local original=startPrepared()
            tick(10);assert(phase=='RECOVERING' and id=='')
            ackPrepared(original);tick(2)
            assert(#commands==1 and #detailReads==1)
            local payload={activeRun={state='ACTIVE_WAITING_INPUT',version=60,
                run={runId='run-1',version=60,manual=manual,
                    pendingBattleReplay={battleId='battle-1',runId='run-1',cues={}}}}}
            receiver:OnManualRequestResult({Topic='REQUEST_RESULT',Action='ManualRunDetail',
                PayloadJson=_HttpService:JSONEncode({clientActionId=detailReads[1],ok=true,code='OK',
                payloadJson=_HttpService:JSONEncode(payload)})})
            assert(run.version==60 and phase=='IDLE' and not recovery:Owns(c))
            assert(routeAction=='START_MANUAL_REPLAY' and navigationCalls==1)
        ''')
        for changed in ('screen', 'run', 'command', 'preparation', 'visit'):
            with self.subTest(changed=changed):
                self.setUp();self.install_prepared_node_ack_context()
                self.check(f"changed='{changed}'")
                self.check('''
                    if changed=='preparation' then run.combatPreparation=nil end
                    if changed=='command' then
                        _ManualExplorationRequestPollSupportLogic:SupportSendCommand('default','WAIT','')
                    else startPrepared() end
                    local original=id
                    if changed=='screen' then _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
                    elseif changed=='run' then run={runId='different',version=1}
                    elseif changed=='visit' then recovery:Leave(c,false);active=false end
                    local before=run
                    ackPrepared(original);tick(20)
                    assert(run==before and navigationCalls==0 and #detailReads==0 and #proofReads==0)
                    assert(#commands==1)
                ''')

if __name__=='__main__':unittest.main()
