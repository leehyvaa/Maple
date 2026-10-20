"""Actual entry facade/SDK/observer; outbound RPCs and drawing are explicit host ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler

class LeagueEntryWaitTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('LeagueEntryUILogic','LeagueEntryRequestRecoveryLogic','LeagueEntryObservationLogic','UIRequestWaitLogic'):
            self.h.load_class(name)
        for name in ('OnObserved','OnWriteConfirmed','OnBusinessConfirmed'):load_authored_handler(self.h,'LeagueEntryRequestRecoveryLogic',name)
        load_authored_handler(self.h,'LeagueEntryUILogic','OnLeagueEntryRequestResult')
        self.lua.execute("""
            v=_LeagueEntryUILogic;r=_LeagueEntryRequestRecoveryLogic;bridge={};calls={};reads={};proofs={};entered={};enabled=true
            v._T={entryVisit=1};v.SessionActive=true;v.ScreenRoot={Enable=true};v.StartButton={Enable=true};v.PendingActionId=''
            v.League={entryVersion=4,rosterSize=3};v.Selected={'A','B','C'};v.Presets={};v.SelectedPresetSlot=1
            v.Candidates={};v.Rivals={};v.RenderGeneration=0;v.SelectedDetailCharacterId='';v.RivalIndex=1
            v.GetBridge=function()return bridge end;v.RenderSelection=function()end;v.RenderAutoProgress=function()end
            v.SetState=function(_,state)v._T.state=state end;v.ShowFailure=function(_,code)v._T.failure=code end
            v.ShowNotice=function()end;v.EnterStartedMatch=function(_,payload)entered[#entered+1]=payload end
            v.ApplyEntryOptions=function(_,data)v.League=data;v.Presets=data.dispatchPresets or {} end
            _UIScreenStateLogic={CurrentScreen='LEAGUE_ENTRY',Navigate=function()error('unexpected route')end}
            _LeagueRewardTablePresenterLogic={Hide=function()end};_PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return type(raw)=='table' and raw or _HttpService:JSONDecode(raw)end,
                DecodePresentationEnvelope=function(_,topic,op,payload)return payload end}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _GameRequestBridgeLeagueLogic={RequestStartLeagueMatch=function(_,b,raw,auto,id)calls[#calls+1]={op='StartLeagueMatch',id=id,raw=raw,auto=auto}end,
                RequestGetLeagueEntry=function(_,b,id)reads[#reads+1]={id=id,legacy=true}end,
                RequestObserveLeagueEntry=function(_,b,original,id)reads[#reads+1]={id=id,original=original}end}
            _GameRequestBridgeCharacterLogic={RequestSetSquad=function(_,b,slot,a,c,d,version,id)calls[#calls+1]={op='SaveDispatchPreset',slot=slot,a=a,id=id,version=version}end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)proofs[#proofs+1]={op=op,id=id,q=q}end}
            v:InstallRecovery()
            function tick(dt)_UIRequestWaitLogic:Advance(dt);r:OnUpdate(dt);v:OnUpdate(dt)end
            function reply(op,id,ok,payload,code)v:OnLeagueEntryRequestResult({Action=op,Topic='REQUEST_RESULT',PayloadJson={clientActionId=id,ok=ok,payloadJson=payload or {},code=code or 'OK'}})end
            function proof(ok)local q=proofs[#proofs];r:OnObserved({Operation=q.op,RequestId=q.id,QueryId=q.q,Known=true,Ok=ok})end
            function entry(id)return {entryActionId=id,dungeonId='D',squadId='squad-league',progressMode='MANUAL',run={runId='R'}}end
        """)

    def test_fast_start_keeps_normal_navigation_and_no_recovery_queries(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;reply('StartLeagueMatch',id,true,entry(id));assert(#entered==1 and #reads==0 and #proofs==0 and r.Intent==nil);reply('StartLeagueMatch',id,true,entry(id));assert(#entered==1)")

    def test_silent_start_releases_display_at_two_seconds_without_mutation_replay(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;tick(2);assert(v.PendingActionId=='' and v._T.state=='ERROR' and r.Intent.id==id);for i=1,20 do tick(10);v:StartMatch()end;assert(#calls==1 and #proofs==1 and #reads==0)")

    def test_exact_metadata_queries_same_entry_once_and_never_resubmits_ticket(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;tick(2);tick(2);proof(true);tick(2);assert(#reads==1 and reads[1].original==id and not reads[1].legacy);reply('ObserveLeagueEntry',reads[1].id,true,{entry=entry(id),league={}});assert(#entered==1 and #calls==1 and r.Intent==nil)")

    def test_wrong_account_phase_proof_cannot_complete_whole_entry(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;r:OnWriteConfirmed({RequestId=id,RequestOperation='RequestStartLeagueMatch',StorageOperation='EPHEMERAL_RUN_START'});assert(r.Intent.id==id and not r.Intent.confirmed and #entered==0)")

    def test_unknown_and_invalid_payload_keep_original_roster_and_do_not_accept_refresh_as_proof(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;reply('StartLeagueMatch',id,false,nil,'LEAGUE_RESPONSE_UNCERTAIN');v.Selected={'C','B','A'};v:StartMatch();r:Read(false,0);reply('ObserveLeagueEntry',reads[1].id,true,{league={entryVersion=10}});reply('StartLeagueMatch',id,true,{});assert(r.Intent.id==id and #calls==1 and #entered==0 and _HttpService:JSONDecode(calls[1].raw).memberIds[1]=='A')")

    def test_close_and_reopen_preserve_intent_without_late_navigation_or_retarget(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;v:ResetSession();v.ScreenRoot.Enable=false;tick(2);proof(true);assert(r.Intent==nil and #reads==0 and #entered==0);reply('StartLeagueMatch',id,true,entry(id));assert(#entered==0)")

    def test_new_visit_does_not_reuse_old_mutation_identity_or_navigation(self):
        self.lua.execute("v:StartMatch();local id=calls[1].id;v:ResetSession();v.SessionActive=true;v.ScreenRoot.Enable=true;v:StartMatch();assert(#calls==1);reply('StartLeagueMatch',id,true,entry(id));assert(r.Intent==nil and #entered==0)")

    def test_initial_read_recovery_uses_only_two_pure_queries_and_keeps_selection(self):
        self.lua.execute("v:Refresh();for i=1,10 do tick(10);tick(2)end;assert(#reads==3 and reads[1].legacy and not reads[2].legacy and not reads[3].legacy and v.Selected[1]=='A' and v._T.state=='ERROR' and #calls==0)")

    def test_preset_keeps_frozen_slot_and_exact_receipt_cancels_queued_metadata(self):
        self.lua.execute("v:SavePreset();local id=calls[1].id;tick(2);v.SelectedPresetSlot=2;v:SavePreset();r:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSetSquad',StorageOperation='SQUAD_UPDATE'});assert(not r.Intent.confirmed);r:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSetSquad',StorageOperation='DISPATCH_PRESET_SAVE'});tick(2);assert(#calls==1 and calls[1].slot=='PRESET:1' and #proofs==0 and #reads==1 and reads[1].original=='');reply('ObserveLeagueEntry',reads[1].id,true,{league={dispatchPresets={saved=true}}});assert(r.Intent==nil and v.Presets.saved)")

    def test_off_does_not_extend_wait_and_late_negative_metadata_cannot_reverse_success(self):
        self.lua.execute("enabled=false;v:StartMatch();local id=calls[1].id;tick(30);assert(v.PendingActionId=='' and #proofs==0 and r.Intent.id==id);enabled=true;tick(2);tick(2);proof(true);proof(false);assert(r.Intent.confirmed);tick(2);assert(#calls==1 and #reads==1)")

    def test_navigation_cancels_queued_confirmed_read_before_old_view_can_reappear(self):
        self.lua.execute("v:StartMatch();tick(2);tick(2);proof(true);v:ResetSession();v.ScreenRoot.Enable=false;tick(2);assert(r.Intent==nil and #reads==0 and #entered==0 and #calls==1)")

    def test_duplicate_proof_does_not_postpone_the_reserved_read(self):
        self.lua.execute("v:StartMatch();tick(2);tick(2);proof(true);tick(1);proof(true);tick(1);assert(#reads==1 and #calls==1)")

    def test_only_exact_whole_manual_business_proof_cancels_metadata_and_reads_same_entry(self):
        self.lua.execute("""
            v:StartMatch();local id=calls[1].id;tick(2)
            local event={RequestId=id,RequestOperation='RequestStartLeagueMatch',Family='MANUAL_RUNTIME',StorageOperation='MANUAL_DISPATCH_RUNTIME'}
            r:OnBusinessConfirmed(event);assert(not r.Intent.confirmed)
            event.StorageOperation='LEAGUE_DISPATCH_RUNTIME';event.RequestOperation='RequestStartManualRun'
            r:OnBusinessConfirmed(event);assert(not r.Intent.confirmed)
            event.RequestOperation='RequestStartLeagueMatch';r:OnBusinessConfirmed(event);tick(2)
            assert(#proofs==0 and #reads==1 and reads[1].original==id and #calls==1)
            r:OnBusinessConfirmed(event);tick(2);assert(#reads==1)
        """)

    def test_diamond_whole_business_proof_uses_original_registration_id(self):
        self.lua.execute("""
            v:StartMatch();local id=calls[1].id;tick(2)
            local event={RequestId=id,RequestOperation='RequestStartLeagueMatch',Family='DIAMOND_REGISTRATION',StorageOperation='DIAMOND_MEMBERSHIP_PENDING'}
            r:OnBusinessConfirmed(event);assert(not r.Intent.confirmed)
            event.StorageOperation='DIAMOND_ROSTER_REGISTERED';r:OnBusinessConfirmed(event);tick(2)
            assert(#proofs==0 and #reads==1 and reads[1].original==id and #calls==1)
        """)

    def test_registered_read_start_and_preset_transports_throw_with_exact_off_deadlines(self):
        for operation in ('GetLeagueEntry','StartLeagueMatch','SaveDispatchPreset'):
            with self.subTest(operation=operation):
                self.setUp();self.lua.globals().operation=operation
                self.lua.execute("""
                    enabled=false;nativeCalls=0
                    _DataStorageService=setmetatable({},{__index=function()nativeCalls=nativeCalls+1;error('unexpected storage')end})
                    local target=operation=='SaveDispatchPreset' and _GameRequestBridgeCharacterLogic or _GameRequestBridgeLeagueLogic
                    local name=operation=='GetLeagueEntry' and 'RequestGetLeagueEntry'
                        or (operation=='StartLeagueMatch' and 'RequestStartLeagueMatch' or 'RequestSetSquad')
                    local send=target[name];target[name]=function(...)send(...);error('after native submission')end
                    assert(not pcall(function()
                        if operation=='GetLeagueEntry'then v:Refresh()elseif operation=='StartLeagueMatch'then v:StartMatch()else v:SavePreset()end
                    end))
                    local owner=r.Intent or r.ReadOwner;local original=owner.id
                    tick(1.5);assert(not owner.background);tick(.5)
                    assert(owner.background and v.PendingActionId=='' and v._T.state=='ERROR')
                    tick(7.5);assert(_UIRequestWaitLogic.Entries[original]~=nil);tick(.5)
                    assert(_UIRequestWaitLogic.Retired[original].hard and #proofs==0)
                    assert(#calls+#reads==1 and nativeCalls==0)
                    if r.Intent~=nil then v.Selected={'C','B','A'};v:StartMatch();v:SavePreset();assert(#calls==1 and r.Intent==owner)end
                    r:OnEndPlay();tick(30);assert(#calls+#reads==1 and #proofs==0 and r.Intent==nil and r.ReadOwner==nil)
                """)

    def test_owned_read_start_and_preset_decoder_faults_keep_original_until_deadline(self):
        for operation in ('GetLeagueEntry','StartLeagueMatch','SaveDispatchPreset'):
            with self.subTest(operation=operation):
                self.setUp();self.lua.globals().operation=operation
                self.lua.execute("""
                    enabled=false
                    if operation=='GetLeagueEntry'then v:Refresh()elseif operation=='StartLeagueMatch'then v:StartMatch()else v:SavePreset()end
                    local owner=r.Intent or r.ReadOwner;local previous=v.League
                    _UIPresentationEventBusLogic.DecodeObject=function()error('owned payload decode')end
                    assert(not pcall(function()reply(operation,owner.id,true,{})end))
                    tick(2);tick(8)
                    assert(v.PendingActionId=='' and v._T.state=='ERROR' and v.League==previous and #entered==0)
                    assert((r.Intent or r.ReadOwner)==owner and #calls+#reads==1 and #proofs==0)
                """)

    def test_confirmed_start_render_failure_cannot_prevent_original_entry_delivery(self):
        self.lua.execute("""
            v:StartMatch();local id=calls[1].id
            v.RenderSelection=function()error('entry toolbar renderer')end
            assert(pcall(function()reply('StartLeagueMatch',id,true,entry(id))end))
            assert(r.Intent==nil and #entered==1 and entered[1].entryActionId==id and v.PendingActionId=='')
            reply('StartLeagueMatch',id,true,entry(id));tick(30)
            assert(#entered==1 and #calls==1 and #proofs+#reads==0)
        """)

    def test_consumed_read_option_failure_does_not_leave_resolved_loading_owner(self):
        self.lua.execute("""
            v._T.state='LOADING';v:Refresh();local id=reads[1].id;local previous=v.League
            v.ApplyEntryOptions=function()error('entry options consumer')end
            pcall(function()reply('GetLeagueEntry',id,true,{league={entryVersion=5}})end)
            assert(r.ReadOwner==nil and v.League==previous and v._T.state=='ERROR',
                'consumed read left loading after retiring its observation')
            tick(30);assert(#reads==1 and #calls==0)
        """)

    def test_actual_entry_navigation_failure_retains_confirmed_intent_without_new_ticket_or_hidden_screen(self):
        self.lua.execute('v.EnterStartedMatch=nil')
        self.h.load_class('LeagueEntryUILogic',{'EnterStartedMatch'})
        self.lua.execute("""
            _PresentationCopyCatalogLogic.ContentText=function(_,kind,id)return id end
            loading=0;_IllustratedLoadingLogic={Begin=function()loading=loading+1 end,Complete=function()end}
            navigation=0;_UIScreenStateLogic.Navigate=function()navigation=navigation+1;error('entry native navigation')end
            v:StartMatch();local original=r.Intent;local id=original.id
            assert(pcall(function()reply('StartLeagueMatch',id,true,entry(id))end))
            assert(r.Intent==original and original.confirmed and v.ScreenRoot.Enable and v.SessionActive,
                'confirmed entry delivery failure hid the screen or released original write identity')
            assert(v.PendingActionId=='' and v._T.state=='ERROR' and navigation==1)
            v:StartMatch();v:SavePreset();tick(2)
            assert(#calls==1 and #proofs==0 and #reads==1 and reads[1].original==id)
            reply('ObserveLeagueEntry',reads[1].id,true,{entry=entry(id),league={}})
            assert(r.Intent==original and navigation==2 and v.ScreenRoot.Enable)
            for i=1,4 do tick(30)end
            assert(#calls==1 and #reads==1 and navigation==2,'navigation failure extended its query/delivery budget')
            v:ResetSession();v.ScreenRoot.Enable=false;tick(2)
            assert(r.Intent==nil and navigation==2)
        """)

    def test_registered_start_and_preset_display_failure_cannot_lose_or_retarget_one_submission(self):
        for operation in ('StartLeagueMatch','SaveDispatchPreset'):
            with self.subTest(operation=operation):
                self.setUp();self.lua.globals().operation=operation
                self.lua.execute("""
                    v.RenderSelection=function()v.Selected={'C','B','A'};error('entry pre-send renderer')end
                    v.ShowNotice=function()error('preset pre-send notice')end
                    assert(pcall(function()if operation=='StartLeagueMatch'then v:StartMatch()else v:SavePreset()end end))
                    assert(#calls==1 and r.Intent~=nil and r.Intent.id==calls[1].id)
                    if operation=='StartLeagueMatch'then assert(_HttpService:JSONDecode(calls[1].raw).memberIds[1]=='A')
                    else assert(calls[1].a=='A' and calls[1].slot=='PRESET:1')end
                    tick(2);tick(8);v:StartMatch();v:SavePreset();assert(#calls==1)
                """)

    def test_normal_registration_keeps_original_preparation_read_after_confirmed_delivery(self):
        self.lua.execute('v.EnterStartedMatch=nil')
        self.h.load_class('LeagueEntryUILogic',{'EnterStartedMatch'})
        self.lua.execute("""
            v.ClearSelection=function()v.Selected={}end
            v:StartMatch();local id=calls[1].id
            reply('StartLeagueMatch',id,true,{registrationOnly=true})
            assert(r.Intent==nil and #calls==1 and #proofs==0 and #reads==1 and reads[1].legacy,
                'normal confirmed registration changed its existing GetLeagueEntry preparation read')
        """)

    def test_actual_read_observer_has_no_storage_mutation_and_requires_current_runtime(self):
        self.lua.execute("""
            _DataStorageService=setmetatable({},{__index=function()error('storage forbidden')end})
            data={hasSeason=true,dataVersion=4,season={},pendingMatch={active=true,clientActionId='original',squadId='S',dungeonId='D',progressMode='MANUAL'}}
            header={state='ACTIVE',run={runId='R',startActionId='original-run'}}
            runtime={state='ACTIVE',run={runId='R',startActionId='original-run',squadId='S',dungeonId='D'}}
            domains={league={GetData=function()return data end},squads={GetData=function()return {} end},
                runState={GetData=function()return header end,GetAuthoritativeRunData=function()return runtime end,BuildClientRun=function(_,run)return run end}}
            _LeagueApplicationSupportLogic={ResolveDomains=function()return domains end,ResolveProfile=function()return {} end,ResolveProgressMode=function(_,p)return p.progressMode end}
            _LeagueProjectionSupportLogic={BuildLeagueView=function()return {dungeonGrade=''}end,BuildCandidateList=function()return {}end,
                BuildRivalRosters=function()return {}end,BuildDispatchPresetView=function()return {}end,BuildRewardTableView=function()return {}end}
            local before=_HttpService:JSONEncode(data)
            local result=_LeagueEntryObservationLogic:Observe({},'original',{actionId='original',autoProgress=false})
            assert(result.ok and result.entry.run.runId=='R' and _HttpService:JSONEncode(data)==before)
            runtime=nil;result=_LeagueEntryObservationLogic:Observe({},'original',{actionId='original',autoProgress=false});assert(not result.ok)
            result=_LeagueEntryObservationLogic:Observe({},'original',nil);assert(not result.ok and result.code=='LEAGUE_ENTRY_ID_MISMATCH')
            result=_LeagueEntryObservationLogic:Observe({},'',nil);assert(result.ok and result.entry==nil)
            data.diamondRoster={registeredActionId='registration',setupComplete=true}
            result=_LeagueEntryObservationLogic:Observe({},'registration',nil)
            assert(result.ok and result.entry.registrationOnly and result.entry.run==nil)
            result=_LeagueEntryObservationLogic:Observe({},'old-registration',nil);assert(not result.ok)
        """)

if __name__=='__main__':unittest.main()
