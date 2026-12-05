"""Actual dispatch facade/lifecycle ownership; UI drawing and outbound RPCs are explicit ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler

class DispatchRequestWaitTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('ExpeditionDispatchUILogic','ExpeditionDispatchLifecycleSupportLogic',
                     'ExpeditionDispatchRosterViewSupportLogic','ExpeditionDispatchSelectionPolicyLogic',
                     'ExpeditionDispatchRequestRecoveryLogic','UIRequestWaitLogic','UIScreenRequestSessionLogic'):
            self.h.load_class(name)
        for handler in ('OnObserved','OnWriteConfirmed'):load_authored_handler(self.h,'ExpeditionDispatchRequestRecoveryLogic',handler)
        self.lua.execute("""
            v=_ExpeditionDispatchUILogic;life=_ExpeditionDispatchLifecycleSupportLogic;roster=_ExpeditionDispatchRosterViewSupportLogic
            recovery=_ExpeditionDispatchRequestRecoveryLogic;v._T={};bridge={};calls={};reads={};proofs={};starts=0;enabled=true
            isvalid=function(v)return type(v)=='table'end
            v.ScreenRoot={Enable=true};v.ManualEmergencyConfirmRoot={Enable=false};v.StatusText={};v.EditDifficultyButton={Entity={}}
            v.ConfirmMembersEntity={ButtonComponent={Enable=true}};v.SessionActive=true;v.RequestPhase='IDLE';v.CurrentStep='MEMBERS'
            v.SelectedSquadId='S1';v.SelectedGrade='LOWER';v.SelectedMemberIds={'C1','C2','C3'};v.SelectedPresetSlot=1
            v.Snapshot={dispatchOverview=false,squads={{squadId='S1',version=7,memberIds={'C1','C2','C3'}}},squadRules={regularMemberRequired=3},
                characters={{characterId='C1'},{characterId='C2'},{characterId='C3'}},dispatchPresets={}}
            v.GetBridge=function()return bridge end
            v.RefreshDungeonSelection=function()end;v.RefreshMemberSelectionState=function()end
            v.SetStep=function(_,step)v.CurrentStep=step end;v.SelectEntryStep=function()v.CurrentStep='DUNGEON'end
            v.LoadCatalog=function()return true end;v.StartManual=function()starts=starts+1 end;v.StartAuto=function()starts=starts+1 end
            v.RenderSquadOverview=function()end;v.CancelMemberCascade=function()end
            v.ApplyMutationConfigs=function(_,data)v.MutationConfigs=data end
            roster.RenderPresets=function()end;roster.WarmRosterAvatars=function()end
            _MutationDifficultyEditUILogic={Close=function()end}
            _UIScreenRequestSessionLogic.GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=12}end
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _PowerChangeFeedbackLogic={CaptureMutation=function(_,snapshot,kind,target,prefix)return prefix.._UtilLogic:NewGuid()end}
            _SupportDiagnosticLogic={BeginRequest=function(_,kind,id)return id end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return type(raw)=='table' and raw or _HttpService:JSONDecode(raw)end,Publish=function()end}
            _MutationDifficultyPolicyLogic={ResolveThemeKey=function(_,id)return id end,NormalizeConfig=function(_,value)return value end}
            _GameRequestBridgeCharacterLogic={RequestSetSquad=function(_,b,id,a,c,d,version,request)
                calls[#calls+1]={op=id:sub(1,7)=='PRESET:' and 'SaveDispatchPreset' or 'SetSquad',id=request,target=id,first=a,version=version}end}
            _GameRequestBridgeExplorationLogic={RequestSetMutationConfig=function(_,b,theme,raw,id)
                calls[#calls+1]={op='SetMutationConfig',id=id,target=theme,raw=raw}end,
                RequestManualCommand=function(_,b,run,cmd,payload,version,id)calls[#calls+1]={op='ManualCommand',id=id,target=run,version=version}end,
                RequestClaimResult=function(_,b,run,version,id)calls[#calls+1]={op='ClaimResult',id=id,target=run,version=version}end}
            _GameRequestBridgeSessionLogic={RequestCachedDispatch=function(_,b,scope,id)reads[#reads+1]={cached=true,scope=scope,id=id}end,
                RequestScreenData=function(_,b,scope,id)reads[#reads+1]={cached=false,scope=scope,id=id}end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)proofs[#proofs+1]={op=op,id=id,q=q}end}
            ctx=v:BuildDispatchContext();life:Install('default',ctx);roster:Install('default',ctx);recovery:Install(ctx)
            v._T.dispatchSession=_UIScreenRequestSessionLogic:Begin()
            function step(delta)_UIRequestWaitLogic:Advance(delta);v:OnUpdate(delta)end
            function result(op,id,ok,payload,code)life:ApplyDispatchRequestResult('default',{Action=op},{clientActionId=id,ok=ok,code=code or 'OK',payloadJson=payload or {}})end
            function proof(known,ok)local q=proofs[#proofs];recovery:OnObserved({Operation=q.op,RequestId=q.id,QueryId=q.q,Known=known,Ok=ok})end
            function snapshot(id,payload)result('GetDispatchData',id,true,payload or v.Snapshot)end
        """)

    def test_fast_formation_success_keeps_normal_launch_once(self):
        self.lua.execute("""
            v:ConfirmMembers();local id=calls[1].id;result('SetSquad',id,true,v.Snapshot)
            assert(starts==1 and recovery.Intent==nil and #reads==0)
            result('SetSquad',id,true,v.Snapshot);assert(starts==1)
        """)

    def test_unknown_formation_keeps_original_selection_and_unrelated_snapshot_cannot_unlock(self):
        self.lua.execute("""
            v:ConfirmMembers();local id=calls[1].id
            result('SetSquad',id,false,nil,'SAVE_FAILED');step(2)
            v.SelectedMemberIds={'C3','C2','C1'};v:ConfirmMembers();assert(#calls==1 and calls[1].first=='C1')
            ctx.RequestDispatchSnapshot('DISPATCH_MEMBERS',0);snapshot(reads[1].id)
            assert(recovery.Intent.id==id and v._T.dispatchSession.recovering and starts==0)
            step(2);proof(false,false);assert(recovery.Intent.id==id)
        """)

    def test_exact_formation_proof_uses_uncached_read_without_late_launch(self):
        self.lua.execute("""
            v:ConfirmMembers();local id=calls[1].id;step(2);step(2)
            proof(true,true);step(2)
            assert(#calls==1 and #reads==1 and not reads[1].cached and recovery.Intent==nil and starts==0)
            snapshot(reads[1].id);assert(starts==0 and v.RequestPhase=='IDLE')
        """)

    def test_alliance_war_dispatch_keeps_original_request_and_late_proof_never_navigates(self):
        self.lua.execute("""
            v.DispatchPurpose='ALLIANCE_WAR';v.DispatchAllianceId='alliance1';local routed=0
            _UIScreenStateLogic={Navigate=function()routed=routed+1 end}
            _GameRequestBridgeAllianceLogic={RequestDispatchAllianceWar=function(_,b,a,id)calls[#calls+1]={op='AllianceWarDispatch',id=id,target=a}end}
            v:ConfirmMembers();result('SetSquad',calls[1].id,true,v.Snapshot)
            assert(#calls==2 and calls[2].op=='AllianceWarDispatch');local id=calls[2].id
            step(2);step(2);proof(false,false);v:ConfirmMembers();assert(#calls==2 and recovery.Intent.id==id)
            proof(true,true);step(2)
            assert(recovery.Intent==nil and v.DispatchPurpose=='' and #reads==1 and routed==0)
        """)

    def test_invalid_success_payload_never_replaces_snapshot_or_unlocks_original_mutation(self):
        self.lua.execute("""
            local previous=v.Snapshot;v:ConfirmMembers();local id=calls[1].id
            result('SetSquad',id,true,{})
            assert(recovery.Intent.id==id and v.Snapshot==previous and starts==0)
            v:ConfirmMembers();step(2);assert(#calls==1 and #proofs==1)
        """)

    def test_definitive_fast_failure_releases_only_the_matching_request(self):
        self.lua.execute("""
            v:ConfirmMembers();local id=calls[1].id
            result('SetSquad','foreign',false,nil,'MEMBER_BUSY');assert(recovery.Intent.id==id)
            result('SetSquad',id,false,nil,'MEMBER_BUSY')
            assert(recovery.Intent==nil and v.RequestPhase=='IDLE' and starts==0)
            v:ConfirmMembers();assert(#calls==2 and calls[2].id~=id)
        """)

    def test_read_silence_is_bounded_and_preserves_member_draft(self):
        self.lua.execute("""
            v.RequestPhase='LOADING:REFRESH';life:RequestDispatchData('default',bridge,'DISPATCH_MEMBERS')
            for i=1,10 do step(10);step(2)end
            assert(#reads==3 and reads[1].cached and not reads[2].cached and not reads[3].cached)
            assert(v._T.dispatchReadId=='' and v.RequestPhase=='IDLE' and v.SelectedMemberIds[1]=='C1')
            assert(v._T.dispatchSession.recovering and #calls==0)
        """)

    def test_mutation_config_unknown_never_replays_or_applies_current_draft(self):
        self.lua.execute("""
            v.MutationConfigs={schemaVersion=1,prior=true};local previous=v.MutationConfigs
            v:SaveMutationConfig('theme',{level=4});local id=calls[1].id
            step(2);v:SaveMutationConfig('other',{level=9});step(2)
            assert(#calls==1 and calls[1].target=='theme' and _HttpService:JSONDecode(calls[1].raw).level==4)
            result('SetMutationConfig',id,false,nil,'ATOMIC_COMMIT_UNCERTAIN');assert(recovery.Intent.id==id)
            recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSetMutationConfig',StorageOperation='MUTATION_CONFIG'})
            step(2);assert(#reads==1 and not reads[1].cached and v.MutationConfigs==previous)
        """)

    def test_preset_original_slot_is_preserved_and_only_exact_completion_releases_it(self):
        self.lua.execute("""
            roster:SavePreset('default');local id=calls[1].id;step(2);v.SelectedPresetSlot=2
            roster:SavePreset('default');assert(#calls==1 and calls[1].target=='PRESET:1')
            recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSetSquad',StorageOperation='SQUAD_UPDATE'})
            assert(recovery.Intent~=nil)
            recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSetSquad',StorageOperation='DISPATCH_PRESET_SAVE'})
            step(2);assert(recovery.Intent==nil and #reads==1 and not reads[1].cached)
        """)

    def test_navigation_retains_original_intent_and_late_success_never_launches(self):
        self.lua.execute("""
            v:ConfirmMembers();local id=calls[1].id;life:SupportResetSession('default');v.ScreenRoot.Enable=false
            step(2);step(2);proof(true,true)
            assert(recovery.Intent==nil and starts==0 and #reads==0 and not v.ScreenRoot.Enable)
            result('SetSquad',id,true,v.Snapshot);assert(starts==0)
        """)

    def test_confirmed_emergency_abandon_continues_only_same_fresh_run_with_stable_child_id(self):
        self.lua.execute("""
            v.PendingManualEmergencyRunId='run1';v.Snapshot.activeRun={state='ACTIVE_WAITING_INPUT',version=4,run={runId='run1',version=4}}
            v:ConfirmManualEmergencyExit();local id=calls[1].id;step(2);step(2);proof(true,true);step(2)
            local after={dispatchOverview=true,activeRun={state='FINISHED_UNCLAIMED',version=5,run={runId='run1',version=5}}}
            snapshot(reads[1].id,after)
            assert(#calls==2 and calls[2].op=='ClaimResult' and calls[2].target=='run1' and calls[2].id==id..':claim' and calls[2].version==5)
            snapshot(reads[1].id,after);assert(#calls==2)
        """)

    def test_fast_emergency_abandon_consumes_parent_request_before_single_child_claim(self):
        self.lua.execute("""
            v.PendingManualEmergencyRunId='run1';v.Snapshot.activeRun={state='ACTIVE_WAITING_INPUT',version=4,run={runId='run1'}}
            v:ConfirmManualEmergencyExit();local id=calls[1].id
            life:ApplyDispatchRequestResult('default',{Action='ManualCommand'},{clientActionId=id,ok=true,code='OK',payloadJson={},currentVersion=5})
            assert(#calls==2 and calls[2].id==id..':claim' and recovery.Intent.operation=='ClaimResult')
            result('ManualCommand',id,true,{});assert(#calls==2)
            result('ClaimResult',calls[2].id,true,{})
            assert(recovery.Intent==nil and #reads==1 and not reads[1].cached)
        """)

    def test_confirmed_abandon_never_claims_an_unrelated_fresh_run(self):
        self.lua.execute("""
            v.PendingManualEmergencyRunId='run1';v.Snapshot.activeRun={state='ACTIVE_WAITING_INPUT',version=4,run={runId='run1'}}
            v:ConfirmManualEmergencyExit();step(2);step(2);proof(true,true);step(2)
            snapshot(reads[1].id,{dispatchOverview=true,activeRun={state='FINISHED_UNCLAIMED',version=9,run={runId='other'}}})
            assert(#calls==1)
        """)

    def test_off_exact_deadlines_and_expired_read_cannot_restore_loading_phase(self):
        for phase in ('LOADING:INITIAL', 'LOADING:REFRESH'):
            with self.subTest(phase=phase):
                self.setUp()
                self.lua.globals().phase = phase
                self.lua.execute("""
                    enabled=false;v.RequestPhase=phase;v.CurrentStep='LOADING'
                    life:RequestDispatchData('default',bridge,'DISPATCH_MEMBERS');local id=reads[1].id
                    step(1.99);assert(v.RequestPhase==phase)
                    step(.01);assert(v.RequestPhase=='IDLE' and v.CurrentStep=='DUNGEON')
                    assert(v._T.dispatchReadId==id)
                    step(7.99);assert(v._T.dispatchReadId==id)
                    step(.01);assert(v._T.dispatchReadId=='' and v.RequestPhase=='IDLE')
                    local original=v.Snapshot
                    snapshot(id,{dispatchOverview=false,squads={}})
                    assert(v.Snapshot==original and v.RequestPhase=='IDLE','expired reply restored loading')
                    step(30);assert(#reads==1 and #calls==0 and #proofs==0)
                """)

    def test_consumed_read_render_exception_cannot_strand_loading_after_sdk_completion(self):
        self.lua.execute("""
            enabled=false;v.RequestPhase='LOADING:REFRESH'
            life:RequestDispatchData('default',bridge,'DISPATCH_MEMBERS');local id=reads[1].id
            v.LoadCatalog=function()error('synthetic dispatch catalog display exception')end
            local ok=pcall(function()snapshot(id)end)
            assert(ok,'response consumer escaped its owner')
            assert(recovery.ReadOwner==nil and v._T.dispatchReadId=='' and v.RequestPhase=='IDLE')
            assert(_UIScreenRequestSessionLogic:CanRequest(v._T.dispatchSession),'confirmed read retained a recovery barrier')
            step(30);assert(v.RequestPhase=='IDLE' and #reads==1 and #calls==0)
        """)

    def test_mutation_decode_exception_keeps_exact_intent_without_replay(self):
        self.lua.execute("""
            enabled=false;v:ConfirmMembers();local id=calls[1].id;local before=v.Snapshot
            _UIPresentationEventBusLogic.DecodeObject=function()error('synthetic dispatch payload decode')end
            local ok=pcall(function()result('SetSquad',id,true,{})end)
            assert(ok,'decode escaped the original request owner')
            assert(recovery.Intent.id==id and v.Snapshot==before and starts==0)
            step(2);assert(v.RequestPhase=='IDLE');step(8)
            v:ConfirmMembers();assert(#calls==1 and #reads==0 and #proofs==0)
        """)

    def test_off_keeps_display_finite_and_native_success_cancels_queued_metadata(self):
        self.lua.execute("""
            enabled=false;v:ConfirmMembers();local id=calls[1].id;step(20)
            assert(v.RequestPhase=='IDLE' and #proofs==0 and recovery.Intent.id==id)
            enabled=true;step(1)
            result('SetSquad',id,true,v.Snapshot);step(2)
            assert(#proofs==0 and #reads==1 and starts==0)
        """)

if __name__=='__main__':unittest.main()
