"""Authored manual state-recovery paths with read-only transport/UI ports; no live storage."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ManualStateRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("ManualExplorationRequestViewPolicyLogic")
        self.h.load_class("ManualExplorationMapGraphRequestPresenterLogic")
        self.lua.execute("""
            policy=_ManualExplorationRequestViewPolicyLogic
            presenter=_ManualExplorationMapGraphRequestPresenterLogic
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ManualExplorationActivityPresenterLogic={FormatRequestError=function(_,code)return code end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end}
            function snapshot(state)
                return {state=state,version=8,run={runId='R',state=state,version=8,
                    manual={playerPartyId='P',graph={bossNodeId='B',nodeLayout={B={nodeType='BOSS'}}},
                        parties={P={partyId='P',nodeId='B',state='ACTIVE'}},
                        environment={centralGateOpen=true,portsUsed={R=true}}}}}
            end
            function fresh()
                local a=snapshot('ACTIVE_WAITING_INPUT')
                return {now=100,requestTimeoutSeconds=10,sessionActive=true,requestPhase='COMMAND:WAIT',
                    pendingRequestId='old',requestDeadline=101,run=a.run,manual=a.run.manual,
                    pendingMoveFrom='R',pendingMoveTo='B',pendingCommandResult={old=true},
                    startAttemptCount=0,maxStartAttempts=2,moveTargets={},selectedDungeonId='D',selectedSquadId='S'}
            end
            function rejected(s,code)
                return policy:ProcessOwnedResult('ManualCommand',{ok=false,code=code,clientActionId='old'},s)
            end
            function loaded(s,a,op)
                return policy:ProcessOwnedResult(op or 'ManualRunDetail',
                    {ok=true,payloadJson=_HttpService:JSONEncode({activeRun=a})},s)
            end
            routes={};requests={};renders=0;prompt=nil;temp={};ticket=''
            _UIScreenStateLogic={Navigate=function(_,action,payload)table.insert(routes,{action=action,payload=payload})end}
            _IllustratedLoadingLogic={Complete=function()ticket=''end}
			_SupplyBlackoutOverlayLogic={CancelPredictedBlackout=function()end,CancelEscapeWait=function()end}
			_BattleTransitionOverlayLogic={Abort=function()end}
            _NoticePopupLogic={ShowNotice=function(_,notice)prompt=notice;return popupAvailable~=false end}
            _UtilLogic={ElapsedSeconds=100,NewGuid=function()return tostring(#requests+1)end}
            _GameRequestBridgeExplorationLogic={RequestGetManualRunDetail=function(_,bridge,id)
                table.insert(requests,{kind='DETAIL',id=id})end,
                RequestStartRun=function()error('MUST NOT START OR REPLAY A MUTATION')end}
            bridge={RequestLoadCached=function(_,id,force)table.insert(requests,{kind='LOAD',id=id,force=force})end}
            function context(s)
                local c={StatusText={},ScreenRoot={Enable=true},ActivityRoot={Enable=false},EventRoot={Enable=false},
                    MiniGamePopup={Enable=false},GetMapWindow=function()return {Enable=true}end,
                    ClearPresentationTimers=function()end,ClearPollTimer=function()pollCleared=true end,
                    SetActivityActorsEnabled=function()end,SetRunInteractionEnabled=function(v)interaction=v end,
                    Render=function()renders=renders+1 end,PresentPendingActivityIfNeeded=function()end,
                    GetBridge=function()return bridge end,GetTemp=function()return temp end,
                    GetLoadingTicket=function()return ticket end,SetLoadingTicket=function(v)ticket=v end,
                    GetRequestTimeoutSeconds=function()return 10 end,GetMutationDifficulty=function()return nil end}
                for name,key in pairs({SessionActive='sessionActive',RequestPhase='requestPhase',
                    PendingRequestId='pendingRequestId',RequestDeadline='requestDeadline',StartAttemptCount='startAttemptCount',
                    MaxStartAttempts='maxStartAttempts',PendingMoveFrom='pendingMoveFrom',PendingMoveTo='pendingMoveTo',
                    PendingCommandResult='pendingCommandResult',PendingRivalOrigins='pendingRivalOrigins',Run='run',
                    Manual='manual',MoveTargets='moveTargets',ActiveActivity='activeActivity',
                    SelectedDungeonId='selectedDungeonId',SelectedSquadId='selectedSquadId'})do
                    local field=key
                    c['Get'..name]=function()return s[field]end
                    c['Set'..name]=function(v)s[field]=v end
                end
                return c
            end
        """)

    def test_state_and_port_rejections_read_once_without_replaying(self):
        self.lua.execute("""
            for _,code in ipairs({'STATE_INVALID','PARTY_STATE_INVALID','COMMAND_NOT_ALLOWED',
                'PORT_ALREADY_USED','CENTRAL_GATE_CLOSED','INVASION_ESCAPE_BLOCKED',
                'MANUAL_RUN_MISSING','RECOVERY_REQUIRED'})do
                local s=fresh();local before=s.run
                local p=rejected(s,code)
                assert(p.request.kind=='DETAIL' and p.state.requestPhase=='LOADING:STATE_RECOVERY')
                assert(p.action=='NONE' and p.interactionEnabled==false and s.run==before)
                assert(s.pendingMoveFrom=='' and s.pendingMoveTo=='' and s.pendingCommandResult==nil)
                local c=context(s);presenter:SupportApplyPlanRequest(c,p)
                assert(requests[#requests].kind=='DETAIL')
                assert(not presenter:OwnsRequestResult(c,'ManualCommand',{clientActionId='old'}))
            end
            assert(#requests==8)
        """)

    def test_active_state_refreshes_gate_and_pending_battle_routes(self):
        self.lua.execute("""
            for _,pending in ipairs({'NONE','pendingBattleReplay','combatPreparation'})do
                local s=fresh();rejected(s,'STATE_INVALID')
                local a=snapshot('ACTIVE_WAITING_INPUT')
                if pending~='NONE' then a.run[pending]={battleId='B'} end
                local p=loaded(s,a);local c=context(s)
                presenter:SupportApplyPlanNavigation(c,p)
                assert(s.manual.environment.centralGateOpen and s.manual.parties.P.nodeId=='B')
                assert(s.requestPhase=='IDLE' and p.hideActivity and p.hideEvent)
                if pending~='NONE' then assert(routes[#routes].action=='START_MANUAL_REPLAY')end
            end
            assert(renders==1)
        """)

    def test_finished_run_routes_to_existing_settlement_and_claimed_returns_home(self):
        self.lua.execute("""
            local s=fresh();rejected(s,'PARTY_STATE_INVALID')
            local a=snapshot('FINISHED_UNCLAIMED');a.run.injuryCause='DUNGEON_TIMEOUT'
            local p=loaded(s,a)
            assert(p.navigateAction=='SHOW_MANUAL_SETTLEMENT' and p.timeoutNotice and not s.sessionActive)
            assert(_HttpService:JSONDecode(p.navigatePayload).version==8 and s.run.version==8)
            for _,terminal in ipairs({'CLAIMED','NONE'})do
                s=fresh();rejected(s,'STATE_INVALID')
                p=loaded(s,{state=terminal,version=8})
                assert(p.navigateAction=='OPEN_PRODUCT_HOME' and p.request==nil)
                assert(not s.sessionActive and s.run==nil)
            end
            assert(#requests==0)
        """)

    def test_failed_invalid_or_missing_detail_stops_without_losing_the_run(self):
        self.lua.execute("""
            for _,mode in ipairs({'ERROR','INVALID','MISSING_GRAPH','TIMEOUT'})do
                local s=fresh();rejected(s,'STATE_INVALID');local before=s.run
                local p
                if mode=='ERROR' then
                    p=policy:ProcessOwnedResult('ManualRunDetail',{ok=false,code='LOAD_NOT_READY'},s)
                elseif mode=='INVALID' then
                    p=policy:ProcessOwnedResult('ManualRunDetail',{ok=true,payloadJson='{}'},s)
                elseif mode=='MISSING_GRAPH' then
                    local a=snapshot('ACTIVE_WAITING_INPUT');a.run.manual.graph=nil
                    p=loaded(s,a)
                else p=policy:RecoverTimeout(s)end
                assert(p.recoveryChoices and p.request==nil and s.requestPhase=='RECOVERY_REQUIRED')
                assert(s.requestDeadline==0 and s.pendingRequestId=='' and s.run~=nil)
                assert(s.run==before)
            end
        """)

    def test_summary_detail_timeout_cannot_loop_back_to_summary_forever(self):
        self.lua.execute("""
            local s=fresh();local p=policy:RecoverTimeout(s);assert(p.request.kind=='LOAD')
            local a=snapshot('ACTIVE_WAITING_INPUT');a.run.manual.graph=nil
            p=loaded(s,a,'Load');assert(p.request.kind=='DETAIL')
            p=policy:RecoverTimeout(s)
            assert(p.request==nil and p.recoveryChoices and s.requestDeadline==0)
        """)

    def test_malformed_or_future_authority_keeps_previous_snapshot_and_offers_exit(self):
        self.lua.execute("""
            for _,a in ipairs({{state='ACTIVE_WAITING_INPUT',run=5},
                {state='ACTIVE_WAITING_INPUT',run={manual='bad'}},{state='FUTURE_RUN_STATE',run={}}})do
                local s=fresh();local previous=s.run;rejected(s,'STATE_INVALID')
                local p=loaded(s,a)
                assert(p.recoveryChoices and s.run==previous and p.navigateAction==nil)
            end
        """)

    def test_retry_and_home_callbacks_keep_request_ownership_and_never_mutate(self):
        self.lua.execute("""
            local s=fresh();local original=s.run;local c=context(s)
            local p=policy:PauseStateRecovery(s,{state=s},'TIMEOUT')
            presenter:SupportPresentStateRecoveryChoices(c)
            local first=prompt
            first.onConfirm();first.onConfirm();first.onCancel()
            assert(#requests==1 and requests[1].kind=='DETAIL' and #routes==0)
            assert(s.run==original and s.requestPhase=='LOADING:STATE_RECOVERY')
            policy:PauseStateRecovery(s,{state=s},'TIMEOUT')
            presenter:SupportPresentStateRecoveryChoices(c);local second=prompt
            first.onCancel();assert(#routes==0)
            second.onCancel();second.onConfirm()
            assert(#routes==1 and routes[1].action=='OPEN_PRODUCT_HOME' and #requests==1)
            assert(s.run==original and not s.sessionActive and pollCleared)
        """)

    def test_missing_popup_returns_home_and_old_session_callback_is_inert(self):
        self.lua.execute("""
            local s=fresh();local c=context(s)
            policy:PauseStateRecovery(s,{state=s},'TIMEOUT');popupAvailable=false
            presenter:SupportPresentStateRecoveryChoices(c)
            assert(#routes==1 and routes[1].action=='OPEN_PRODUCT_HOME' and #requests==0)
            s=fresh();c=context(s);popupAvailable=true
            policy:PauseStateRecovery(s,{state=s},'TIMEOUT')
            presenter:SupportPresentStateRecoveryChoices(c);s.sessionActive=false
            prompt.onConfirm();prompt.onCancel()
            assert(#routes==1 and #requests==0)
        """)

    def test_unrecognized_and_security_rejections_are_not_replayed_or_promoted(self):
        self.lua.execute("""
            for _,code in ipairs({'NOT_OWNER','INVALID_PAYLOAD','SAVE_FAILED'})do
                local s=fresh();local before=s.run;local p=rejected(s,code)
                assert(p.request==nil and s.run==before and p.navigateAction==nil)
            end
        """)

    def test_missing_transport_still_expires_and_retry_can_return_home(self):
        self.h.load_class('ManualExplorationRequestPollSupportLogic', {'GetContext', 'Install', 'SupportPoll'})
        self.lua.execute("""
            local s=fresh();local original=s.run;local c=context(s)
            c.GetBridge=function()return nil end
            s.requestPhase='LOADING:STATE_RECOVERY';s.requestDeadline=99
            _ManualExplorationRequestPollSupportLogic:Install('test',c)
            _ManualExplorationRequestPollSupportLogic:SupportPoll('test')
            assert(s.requestPhase=='RECOVERY_REQUIRED' and s.requestDeadline==0 and prompt~=nil)
            prompt.onConfirm()
            assert(s.requestPhase=='RECOVERY_REQUIRED' and s.pendingRequestId=='' and #requests==0)
            prompt.onCancel()
            assert(s.run==original and not s.sessionActive and routes[1].action=='OPEN_PRODUCT_HOME')
        """)


class TerminalRunRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.lua=self.h.lua
        self.h.load_class('PlayerRunStateSupportLogic')
        self.h.load_class('ExplorationRunQueryLogic', {'IsPlayerTerminalForSettlement'})
        self.lua.execute("""
            _ExplorationRuleCatalogLogic={GetInteger=function()return 10000 end}
            _DungeonResultReportLogic={Build=function(_,manual,mode,terminal)
                assert(terminal);return {summary={state=manual.parties.P.state}}end}
            domainCalls=0
            _ManualExplorationLogic={ApplyCommand=function()
                domainCalls=domainCalls+1;return {ok=false,code='EXPECTED_NONTERMINAL'}end}
            local support=_PlayerRunStateSupportLogic
            support.SupportRecoverFinishedBossPreparation=function()return false end
            support.SupportRecoverPendingRivalBattle=function()return nil end
            _ExplorationJournalDomainLogic={CommandKind=function()return 'WAIT'end}
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {}end}
            handle={Failure=function(_,code,version)return {ok=false,code=code,version=version}end,
                Success=function(_,run,version,mutated)return {ok=true,run=run,version=version,mutated=mutated}end,
                EncodeData=function(_,data)return _HttpService:JSONEncode(data)end}
            function dataAt(state)
                return {schemaVersion=1,state='ACTIVE_WAITING_INPUT',version=4,lastActionId='previous',
                    receipts={purchase='paid',reward='already-claimed'},
                    run={runId='R',ownerProfileCode='owner',state='ACTIVE_WAITING_INPUT',version=4,
                        manual={state='ACTIVE',playerPartyId='P',parties={P={partyId='P',nodeId='B',state=state,
                            resourceScore=100,retainedRewardBp=10000,recoveredResources={gold=77},
                            injuryCause=state=='FORCED_ROUTED' and 'DUNGEON_TIMEOUT' or 'NONE'}},
                            environment={centralGateOpen=true,portsUsed={R=true}}}}}
            end
            function apply(d,id,version,owner)
                return support:SupportApplyManualCommand(d,nil,handle,owner or 'owner','R','WAIT','',
                    version or d.version,id,nil)
            end
        """)

    def test_legacy_terminal_is_finalized_once_and_retains_loot_receipts_and_reload(self):
        self.lua.execute("""
            for _,state in ipairs({'FINISHED_CENTRAL_GATE','FINISHED_PORT','FORCED_ROUTED','DEFEATED'})do
                local d=dataAt(state)
                local result=apply(d,'once')
                assert(result.ok and result.stopReason=='SETTLEMENT' and d.state=='FINISHED_UNCLAIMED')
                assert(d.version==5 and d.receipts.purchase=='paid' and d.receipts.reward=='already-claimed')
                assert(d.run.manual.parties.P.recoveredResources.gold==77 and d.run.manual.environment.portsUsed.R)
                local reloaded=_HttpService:JSONDecode(result.payloadJson)
                assert(reloaded.run.state=='FINISHED_UNCLAIMED' and reloaded.run.manual.parties.P.recoveredResources.gold==77)
                local duplicate=apply(reloaded,'once',4)
                assert(duplicate.ok and not duplicate.mutated and reloaded.version==5)
                assert(not apply(reloaded,'next').ok)
            end
            assert(domainCalls==0)
        """)

    def test_terminal_repair_keeps_owner_version_and_pending_battle_guards(self):
        self.lua.execute("""
            local d=dataAt('FORCED_ROUTED')
            assert(apply(d,'a',4,'intruder').code=='NOT_OWNER')
            assert(apply(d,'a',3).code=='VERSION_CONFLICT')
            d.run.pendingBattle={battleId='B'}
            assert(apply(d,'a').code=='BATTLE_REPLAY_PENDING')
            assert(d.state=='ACTIVE_WAITING_INPUT' and d.version==4 and domainCalls==0)
        """)

    def test_active_party_is_not_finalized_from_stale_injury_or_rival_exit(self):
        self.lua.execute("""
            local d=dataAt('ACTIVE');d.run.manual.parties.P.injuryCause='DUNGEON_TIMEOUT'
            d.run.manual.parties.Q={state='FINISHED_PORT'}
            assert(apply(d,'a').code=='EXPECTED_NONTERMINAL')
            assert(d.state=='ACTIVE_WAITING_INPUT' and d.version==4 and domainCalls==1)
        """)

    def test_terminal_application_keeps_unclaimed_run_when_settlement_port_fails(self):
        # Reuse the real component/application fixture, replacing only the settlement I/O port.
        import importlib.util
        path = ROOT / 'tools/msw/tests/exploration/manual_command_response_regression.py'
        spec = importlib.util.spec_from_file_location('manual_response_fixture', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        case = module.ManualCommandResponseRegression
        case.setUpClass()
        fixture = case()
        fixture.setUp()
        fixture.lua.execute("""
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=actualApplyManualCommand
            _DungeonResultReportLogic={Build=function()return {summary={exitCode='TIMEOUT'}}end}
            local data=runState:GetAuthoritativeRunData('run-1')
            data.receipts={purchase='paid',reward='already-claimed'}
            local party=data.run.manual.parties.P01
            party.state='FORCED_ROUTED';party.injuryCause='DUNGEON_TIMEOUT';party.pendingActivity=nil
            settlementAttempts={}
            _ExplorationSettlementServiceLogic.ClaimManual=function(_,owner,profile,runId,version,actionId)
                table.insert(settlementAttempts,actionId)
                return runState:Failure('SAVE_FAILED',version)
            end
            for attempt=1,2 do
                local response=_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1','WAIT','',4,'recover-once')
                assert(not response.ok and response.code=='SAVE_FAILED')
                local retained=runState:GetAuthoritativeRunData('run-1')
                assert(retained.state=='FINISHED_UNCLAIMED' and retained.version==5)
                assert(retained.receipts.purchase=='paid' and retained.receipts.reward=='already-claimed')
                assert(retained.run.manual.parties.P01.recoveredResources.gold==2)
                assert(runState:BuildClientRun(retained.run).state=='FINISHED_UNCLAIMED')
            end
            assert(#settlementAttempts==2 and settlementAttempts[1]==settlementAttempts[2])
            assert(save_calls==0 and finalize_calls==0 and runState.PayloadJson==ephemeral_header)
        """)


if __name__ == '__main__':
    unittest.main()

