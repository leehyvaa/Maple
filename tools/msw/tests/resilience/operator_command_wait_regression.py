"""UI51 actual connection/console handlers retain opaque intents and bounded proof reads."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from operator_ui_fixture import bind_handlers


class OperatorCommandWaitTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('UIRequestWaitLogic','OperatorReadWaitLogic','OperatorCommandWaitLogic',
                     'OperatorConnectionUILogic','OperatorCommandConsoleUILogic'):
            self.h.load_class(name)
        for name in ('OperatorConnectionUILogic','OperatorCommandConsoleUILogic'):
            bind_handlers(self.h,name)
        self.lua.execute('''
            isvalid=function(v)return type(v)=='table' and not v.deleted end
            _DataStorageService=setmetatable({},{__index=function()error('NO_DATABASE')end})
            _HttpService.PostAndWait=function()error('NO_NETWORK')end
            _HttpService.GetAndWait=function()error('NO_NETWORK')end
            seq=0;_UtilLogic.NewGuid=function()seq=seq+1 return 'guid-'..seq end
            flag=true;waiter=_UIRequestWaitLogic
            waiter:RegisterPolicyPort({enabled=function()return flag end})
            forms={};commands={};candidates={};proofs={};closed=0
            bridge={};actor={GetComponent=function()return bridge end}
            _UserService={LocalPlayer=actor}
            controls={};inputs={};texts={}
            function control(name)
                if not controls[name] then controls[name]={Enable=true,ButtonComponent={Enable=true},
                    TextGUIRendererInputComponent={Enable=true,Text=''},ConnectEvent=function()return {}end,
                    DisconnectEvent=function()end} end
                return controls[name]
            end
            _OperatorWorkspaceViewSupportLogic={Control=function(_,name)return control(name)end,
                SetInput=function(_,name,value)inputs[name]=value end,Input=function(_,name)return inputs[name] or ''end,
                SetText=function(_,name,value)texts[name]=value end,Bridge=function()return bridge end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key=='ui.p2.command.result_timeout' and 'command delayed' or key end}
            _FeatureClientLogic={IsEnabled=function()return true end}
            _GameRequestBridgeFeatureLogic={
                RequestExecuteOperatorForm=function(_,b,raw,id)table.insert(forms,{id=id,data=_HttpService:JSONDecode(raw)})end,
                RequestExecuteOperatorCommand=function(_,b,text,id)table.insert(commands,{id=id})end,
                RequestGetOperatorCandidates=function(_,b,prefix,id)table.insert(candidates,{id=id,prefix=prefix})end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,operation,id,query)
                table.insert(proofs,{operation=operation,id=id,query=query})end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)return _HttpService:JSONDecode(raw)end,
                DecodeObject=function(_,raw)if raw==nil or raw=='' then return nil end return _HttpService:JSONDecode(raw)end}
            _UIScreenStateLogic={Navigate=function(_,action)assert(action=='CLOSE_OVERLAY');closed=closed+1 end}
            connection=_OperatorConnectionUILogic;console=_OperatorCommandConsoleUILogic
            console.ScreenRoot={Enable=false};console.CommandInput={Text='accounts list',Entity=control('cmd')}
            console.ReportOutput={Text=''};console.ResultText={Text=''};console.StatusText={Text=''}
            console.CandidateRecyclerEntity={RecycleScrollView={SetTotalCount=function()end}}
            for _,key in ipairs({'CloseButton','ExecuteButton','DirectoryButton','NextReportButton'})do console[key]={Entity=control(key)}end
            console.PolicyRules={OPS_UI_HISTORY_MAX=10,OPS_UI_COMMAND_TIMEOUT_SECONDS=45}
            function connection_reply(id,ok,code,payload)
                connection:OnConnectionResult({Topic='REQUEST_RESULT',Action='ExecuteOperatorForm',PayloadJson=_HttpService:JSONEncode({
                    clientActionId=id,ok=ok,code=code,payloadJson=_HttpService:JSONEncode(payload or {})})})
            end
            function console_reply(operation,id,ok,code,payload)
                console:OnRequestResult({Topic='REQUEST_RESULT',Action=operation,PayloadJson=_HttpService:JSONEncode({
                    clientActionId=id,ok=ok,code=code,payloadJson=_HttpService:JSONEncode(payload or {})})})
            end
            function authorize_connection()
                connection:Enter();connection_reply(connection.RequestId,true,'CONNECTION_CONFIGURED',{environment='MAKER',origin='safe'})
                assert(connection.Authorized)
            end
            function authorize_console()
                console:OpenAuthorizedConsole(false,{})
                console_reply('GetOperatorCandidates',console.AuthorizationRequestId,true,'OK',{candidates={}})
                assert(console.AuthorizationReady)
            end
            function observed(view,p,known,ok,code)
                view:OnObservedResult({QueryId=p.query,RequestOperation=p.operation,RequestId=p.id,Known=known,Ok=ok,Code=code})
            end
        ''')

    def test_connection_status_releases_at_two_and_expires_at_ten_without_late_authorization(self):
        self.lua.execute('''
            flag=false;connection:Enter();local id=connection.RequestId
            waiter:Advance(2)
            assert(texts[connection.Root..'Status']=='ui.p2.admin2.connection.timeout' and connection.RequestId==id)
            waiter:Advance(8);assert(connection.RequestId=='' and not connection.Authorized and #proofs==0)
            connection_reply(id,true,'CONNECTION_CONFIGURED',{environment='PUBLISHED'})
            assert(not connection.Authorized and #forms==1)
        ''')

    def test_save_clears_credential_once_and_lost_proof_has_two_bounded_reads(self):
        self.lua.execute('''
            authorize_connection();inputs[connection.Root..'Token']='private-credential'
            connection:Request('SAVE');local id=connection.RequestId
            assert(inputs[connection.Root..'Token']=='')
            local record=_OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')
            assert(record.token==nil and record.commandText==nil and record.payloadJson==nil)
            waiter:Advance(2);waiter:Advance(2);assert(#proofs==1 and #forms==2)
            waiter:Advance(10);waiter:Advance(2);waiter:Advance(100)
            assert(#proofs==2 and connection.RequestId==id and #forms==2)
            connection:Request('SAVE');assert(#forms==2)
            observed(connection,proofs[1],true,true,'CONNECTION_SAVED')
            assert(connection.RequestId=='' and _OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')==nil)
        ''')

    def test_connection_unknown_failure_and_check_are_not_replayed_after_navigation(self):
        self.lua.execute('''
            authorize_connection();connection:Request('CHECK');local id=connection.RequestId
            connection_reply(id,false,'CONNECTION_FAILED',{})
            assert(connection.RequestId==id)
            connection:ResetSession();connection:Enter()
            texts[connection.Root..'Status']='new-visit';assert(not connection.Authorized)
            waiter:Advance(2);connection:Request('CHECK');assert(#forms==2 and #proofs==1)
            local p=proofs[1]
            connection:OnObservedResult({QueryId=p.query,RequestOperation='Other',RequestId=id,Known=true,Ok=true,Code='OK'})
            assert(connection.RequestId==id)
            observed(connection,p,true,true,'CONNECTION_VERIFIED')
            assert(connection.RequestId=='' and not connection.Authorized and texts[connection.Root..'Status']=='new-visit')
        ''')

    def test_connection_old_original_reply_does_not_repaint_or_authorize_new_visit(self):
        self.lua.execute('''
            authorize_connection();connection:Request('SAVE');local id=connection.RequestId
            connection:SetVisible(false);connection:Enter();texts[connection.Root..'Status']='current'
            connection_reply(id,true,'CONNECTION_SAVED',{environment='PUBLISHED',origin='old'})
            assert(not connection.Authorized and texts[connection.Root..'Status']=='current' and connection.RequestId=='')
        ''')

    def test_post_save_authorization_failure_is_not_treated_as_no_effect(self):
        self.lua.execute('''
            authorize_connection();connection:Request('SAVE');local id=connection.RequestId
            connection_reply(id,false,'OPERATOR_FORBIDDEN',{})
            assert(not connection.Authorized and connection.RequestId==id)
            connection_reply(id,false,'CONNECTION_SAVE_UNCONFIRMED',{})
            assert(connection.RequestId==id)
        ''')

    def test_console_authorization_and_autocomplete_are_current_visit_bounded_reads(self):
        self.lua.execute('''
            console:OpenAuthorizedConsole(false,{});local id=console.AuthorizationRequestId
            waiter:Advance(2);assert(console.ResultText.Text=='command delayed')
            waiter:Advance(8);assert(console.AuthorizationRequestId=='' and closed==1 and not console.AuthorizationReady)
            console_reply('GetOperatorCandidates',id,true,'OK',{candidates={{keyword='stale'}}})
            assert(not console.AuthorizationReady and #console.Candidates==0)
            authorize_console();console:RequestCandidates('old');local old=console.CandidateRequestId
            console:RequestCandidates('new');local fresh=console.CandidateRequestId
            console_reply('GetOperatorCandidates',old,true,'OK',{candidates={{keyword='old'}}})
            assert(console.CandidateRequestId==fresh and #console.Candidates==0)
            waiter:Advance(10);assert(console.CandidateRequestId=='' and console.AuthorizationReady)
        ''')

    def test_console_timeout_and_reset_keep_original_command_and_metadata_never_rebuilds_report(self):
        self.lua.execute('''
            authorize_console();console:Execute();local id=console.CommandRequestId
            console.Collecting=true;console.CollectPaused=false;console.CollectNext='accounts next old'
            waiter:Advance(2);waiter:Advance(2);console:OnUpdate(60)
            assert(console.CommandRequestId==id and console.CollectPaused and #commands==1)
            console:ResetSession();authorize_console();console.ResultText.Text='new-visit';console.ReportOutput.Text='new-report'
            console:Execute();assert(#commands==1)
            observed(console,proofs[1],true,true,'OK')
            assert(console.CommandRequestId=='' and console.ResultText.Text=='new-visit' and console.ReportOutput.Text=='new-report')
            assert(console.CollectPaused and console.NextReportCommand=='' and #commands==1)
        ''')

    def test_console_same_visit_metadata_ack_keeps_collection_paused_and_does_not_show_report(self):
        self.lua.execute('''
            authorize_console();console:Execute()
            console.Collecting=true;console.CollectPaused=false;console.CollectNext='accounts part old';console.ReportOutput.Text='original'
            waiter:Advance(2);waiter:Advance(2);observed(console,proofs[1],true,true,'OK')
            assert(console.CommandRequestId=='' and console.CollectPaused and console.CollectNext=='')
            assert(console.ReportOutput.Text=='original' and #commands==1)
            console:OnUpdate(100);assert(#commands==1)
        ''')

    def test_ok_unknown_effect_and_unknown_failure_keep_the_same_intent(self):
        self.lua.execute('''
            authorize_console();console:Execute();local id=console.CommandRequestId
            console_reply('ExecuteOperatorCommand',id,true,'OPERATION_OUTCOME_UNKNOWN',{effectState='UNKNOWN'})
            assert(console.CommandRequestId==id)
            console_reply('ExecuteOperatorCommand',id,false,'NEW_POST_EFFECT_FAILURE',{})
            assert(console.CommandRequestId==id);console:Execute();assert(#commands==1)
        ''')

    def test_native_actor_change_and_endplay_discard_observers_without_transport(self):
        self.lua.execute('''
            authorize_console();authorize_connection();connection:Request('SAVE');connection:SetVisible(false)
            _UserService.LocalPlayer={GetComponent=function()error('new actor must not send old query')end}
            console:Execute();console:RequestCandidates('new');assert(not console.AuthorizationReady and #commands==0)
            waiter:Advance(2);assert(#proofs==0)
            assert(_OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')==nil)
            _UserService.LocalPlayer=actor;connection:ResetSession();authorize_connection();connection:Request('CHECK')
            connection:OnEndPlay();waiter:Advance(100)
            assert(connection.RequestId=='' and #proofs==0 and connection.RequestWaitScope.operatorIntents==nil)
        ''')

    def test_connection_metadata_requires_completed_context_and_committed_units(self):
        self.h.load_class('GameRequestBridgeComponent',{'StageObservedResult','FinalizeObservedResult','FindObservedResult',
            'PublishObservedCandidate','PruneObservedResults'})
        self.lua.execute('''
            local b=_GameRequestBridgeComponent;b._T={authorizedRequestId='original'}
            local context={pendingCommit=false};local unit={committed=true}
            local manager={_T={resilienceRequestContext=context}}
            local save={_T={requestUnits={unit}}}
            b.Entity={PlayerComponent={UserId='u'},GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
            end}
            _UtilLogic.ElapsedSeconds=100
            -- 2026-10-21 contract: every completed reply is a candidate, but a failure is final only
            -- when none of its writes committed and no write is uncertain. These are the real
            -- (ok=false) connection/outcome failures; a committed unit means the save may have landed.
            for _,code in ipairs({'CONNECTION_SAVE_UNCONFIRMED','CONNECTION_FAILED','OPERATION_OUTCOME_UNKNOWN'})do
                b:StageObservedResult('ExecuteOperatorForm',false,code,0,'original','u');b:FinalizeObservedResult(true)
                assert(not b:FindObservedResult('ExecuteOperatorForm','original').known)
            end
            -- A request whose write became uncertain (save block) is never a final failure either.
            unit.committed=false;context.writeUncertain=true
            b:StageObservedResult('ExecuteOperatorForm',false,'CONNECTION_SAVE_UNCONFIRMED',0,'original','u');b:FinalizeObservedResult(true)
            assert(not b:FindObservedResult('ExecuteOperatorForm','original').known)
            context.writeUncertain=nil;unit.committed=true
            for _,code in ipairs({'CONNECTION_SAVED','CONNECTION_VERIFIED','CONNECTION_CONFIGURED'})do
                b._T.observedResults=nil;context.pendingCommit=true
                b:StageObservedResult('ExecuteOperatorForm',true,code,0,'original','u');b:FinalizeObservedResult(true)
                assert(not b:FindObservedResult('ExecuteOperatorForm','original').known)
                context.pendingCommit=false;unit.committed=false
                b:StageObservedResult('ExecuteOperatorForm',true,code,0,'original','u');b:FinalizeObservedResult(true)
                assert(not b:FindObservedResult('ExecuteOperatorForm','original').known)
                unit.committed=true
                b:StageObservedResult('ExecuteOperatorForm',true,code,0,'original','u');b:FinalizeObservedResult(false)
                assert(not b:FindObservedResult('ExecuteOperatorForm','original').known)
                b:StageObservedResult('ExecuteOperatorForm',true,code,0,'original','u');b:FinalizeObservedResult(true)
                local result=b:FindObservedResult('ExecuteOperatorForm','original')
                assert(result.known and result.ok and result.code==code and result.payloadJson==nil)
            end
            -- Server metadata may now carry a known non-success code; the connection intent still treats
            -- an unconfirmed save or unknown outcome as uncertain and never completes on it.
            authorize_connection();connection:Request('SAVE');local id=connection.RequestId
            waiter:Advance(2);waiter:Advance(2);assert(#proofs==1 and proofs[1].id==id)
            observed(connection,proofs[1],true,false,'CONNECTION_SAVE_UNCONFIRMED')
            assert(connection.RequestId==id and _OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')~=nil)
            observed(connection,proofs[1],true,true,'OPERATION_OUTCOME_UNKNOWN')
            assert(connection.RequestId==id and _OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')~=nil)
            observed(connection,proofs[1],true,true,'CONNECTION_SAVED')
            assert(connection.RequestId=='' and _OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')==nil)
        ''')

    def test_normal_original_ack_has_no_observation_and_keeps_direct_report(self):
        self.lua.execute('''
            authorize_connection();connection:Request('SAVE')
            connection_reply(connection.RequestId,true,'CONNECTION_SAVED',{environment='MAKER'})
            assert(connection.RequestId=='')
            authorize_console();console:Execute()
            console_reply('ExecuteOperatorCommand',console.CommandRequestId,true,'OK',
                {auditId='audit',auditState='CONFIRMED',report={kind='NORMAL_REPORT',value=3}})
            assert(console.CommandRequestId=='' and string.find(console.ReportOutput.Text,'NORMAL_REPORT',1,true))
            waiter:Advance(100);assert(#proofs==0 and #forms==2 and #commands==1)
        ''')

    def test_off_stops_optional_queries_but_keeps_intent_and_late_ack_cleanup(self):
        self.lua.execute('''
            authorize_console();console:Execute();local id=console.CommandRequestId
            flag=false;waiter:Advance(2);waiter:Advance(100)
            assert(console.CommandRequestId==id and #proofs==0 and #commands==1)
            console:ResetSession();assert(console.CommandRequestId==id)
            console_reply('ExecuteOperatorCommand',id,true,'OK',{})
            assert(console.CommandRequestId=='')
            flag=true;waiter:Advance(100);assert(#proofs==0 and #commands==1)
        ''')

    def test_connection_status_consumer_failure_cannot_skip_same_id_proof_or_release(self):
        self.lua.execute('''
            authorize_connection();connection:Request('SAVE');local id=connection.RequestId
            inputs[connection.Root..'Token']=''
            _OperatorWorkspaceViewSupportLogic.SetText=function()error('NATIVE_TEXT_FAILURE')end
            waiter:Advance(2);waiter:Advance(2)
            assert(#proofs==1 and proofs[1].id==id,'display exception skipped the bounded original proof')
            assert(#forms==2 and connection.RequestId==id)
            assert(pcall(function()observed(connection,proofs[1],true,true,'CONNECTION_SAVED')end))
            assert(connection.RequestId=='' and _OperatorCommandWaitLogic:Current(connection.RequestWaitScope,'connection')==nil)
            assert(inputs[connection.Root..'Token']=='')
            waiter:Advance(100);assert(#forms==2 and #proofs==1)
        ''')

    def test_console_actual_report_consumer_failure_pauses_collection_and_never_replays_command(self):
        self.lua.execute('''
            authorize_console();console:Execute();local id=console.CommandRequestId
            console.Collecting=true;console.CollectPaused=false;console.CollectDelay=0
            console.CollectNext='accounts scan-next original';console.NextReportCommand='accounts next stale'
            -- Execute actual ShowReport; only native output assignment fails.
            console.ReportOutput=setmetatable({},{__newindex=function()error('NATIVE_REPORT_FAILURE')end})
            assert(pcall(function()
                console_reply('ExecuteOperatorCommand',id,true,'OK',{report={kind='DE_ACCOUNT_DIRECTORY',cursor='next'}})
            end),'report consumer exception escaped')
            assert(console.CommandRequestId=='' and _OperatorCommandWaitLogic:Current(console.RequestWaitScope,'command')==nil)
            assert(console.CollectPaused and console.CollectNext=='' and console.NextReportCommand=='')
            console:OnUpdate(100);waiter:Advance(100)
            assert(#commands==1 and #proofs==0)
        ''')

    def test_console_metadata_text_exception_clears_next_steps_before_presentation(self):
        self.lua.execute('''
            authorize_console();console:Execute();local id=console.CommandRequestId
            console.Collecting=true;console.CollectPaused=false
            console.CollectNext='accounts part original';console.NextReportCommand='accounts next stale'
            console.ResultText=setmetatable({},{__newindex=function()error('NATIVE_TEXT_FAILURE')end})
            waiter:Advance(2);waiter:Advance(2);assert(#proofs==1 and console.CollectPaused)
            assert(pcall(function()observed(console,proofs[1],true,true,'OK')end))
            assert(console.CommandRequestId=='' and console.CollectNext=='' and console.NextReportCommand=='')
            console:OnUpdate(100);assert(#commands==1 and #proofs==1)
        ''')


if __name__=='__main__':unittest.main()
