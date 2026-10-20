"""Actual facility UI ownership and bounded proof recovery. Native UI/RPC/catalog are ports."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class FacilityRequestRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('UIRequestWaitLogic', 'FacilityRequestRecoveryLogic', 'FacilityManagementUILogic', 'FacilityClinicUILogic'):
            self.h.load_class(name)
        load_authored_handler(self.h, 'FacilityManagementUILogic', 'OnFacilityPresentationResult')
        self.lua = self.h.lua
        self.lua.execute('''
            log=function()end;log_warning=function()end
            isvalid=function(x)return x~=nil end
            local serial=0
            _UtilLogic.NewGuid=function()serial=serial+1;return tostring(serial)end
            _UIRequestWaitLogic.Entries={};_UIRequestWaitLogic.Retired={};_UIRequestWaitLogic.RetiredOrder={}
            _UIRequestWaitLogic.PendingReads={};_UIRequestWaitLogic.Counters={}
            enabled=true
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            view,clinic=_FacilityManagementUILogic,_FacilityClinicUILogic
            view._T={};clinic._T={};view.ScreenRoot={Enable=true};view.StatusText={Text=''}
            view.OpenMode='SCOUT';view.SelectedCharacterId='';view.Handlers={}
            view.PendingScoutClaimJobId='';view.PendingInstantScoutJobId='';view.PendingUpgradeId=''
            view.ScoutJobsBySlot={};view.ScoutClockTimerId=0
            view.Snapshot={gold=100,characters={},wallet={scout_ticket=3,promotion_speed_ticket=3},
                facilityRules={profile={slots=3}},lifecycle={jobs={},facilities={clinic=1},appliedOps={}}}
            initial=view.Snapshot; mutations={};reads={};proofs={};renders=0;reveals=0
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _CharacterPersonalityDisplaySupportLogic={CodeMessage=function(_,code)return code end}
            _RandomConsumablePresentationLogic={NotifyBlocked=function()return false end,
                IsRestricted=function()return false end,NotifyFailure=function()return false end}
            _PaidRandomConsumablePolicyLogic={Available=function()return 3 end}
            _DimensionCrystalTooltipPresenterLogic={HideScoutTooltips=function()end}
            _ScoutSkillOddsPresenterLogic={Hide=function()end}
            _FacilityProgressPresentationLogic={Clear=function()end,Show=function()end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end,
                DecodePresentationEnvelope=function(_,topic,action,raw,expected)return _HttpService:JSONDecode(raw)end,
                Publish=function()end}
            view.GetBridge=function()return {}end
            view.Render=function()renders=renders+1 end;view.RenderScoutSlots=view.Render
            view.RebuildCharacterIds=function()end
            view.ShowScoutReveal=function()reveals=reveals+1 end
            clinic.Show=function()end;clinic.RenderDialog=function()end;clinic.RenderPickerButton=function()end
            clinic.DialogMode='';clinic.PendingOperation='';clinic.PendingActionId='';clinic.Busy=false
            clinic.Context=view:BuildClinicContext()
            _GameRequestBridgeFacilityLogic={
                RequestStartLifecycleJob=function(_,b,kind,target,id)mutations[#mutations+1]={operation='StartLifecycleJob',target=target,id=id}end,
                RequestClaimLifecycleJob=function(_,b,job,id)mutations[#mutations+1]={operation='ClaimLifecycleJob',target=job,id=id}end,
                RequestGetLifecycle=function(_,b,id,scout)reads[#reads+1]={id=id,scout=scout}end}
            _GameRequestBridgeCharacterLogic={RequestCharacterMetaInstantScout=function(_,b,job,id)
                mutations[#mutations+1]={operation='InstantScout',target=job,id=id}end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                proofs[#proofs+1]={operation=op,id=id,query=q}end}
            DateTime.UtcNow.Elapsed=1000
            function response(op,id,ok,payload,code)
                view:OnFacilityPresentationResult({Topic='REQUEST_RESULT',Action=op,PayloadJson=_HttpService:JSONEncode({
                    ok=ok,code=code or 'OK',clientActionId=id,payloadJson=_HttpService:JSONEncode(payload or {})})})
            end
            function advance(n)_UIRequestWaitLogic:Advance(n);view:OnUpdate(n)end
            function observed(known,ok)
                local q=proofs[#proofs]
                _FacilityRequestRecoveryLogic:Observed(view:RecoveryState(),q.query,q.operation,q.id,known,ok,'OK',view:RecoveryPorts())
            end
        ''')

    def test_scout_silence_bounds_display_and_never_resubmits_even_off(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local intent=view:RecoveryState().intent
            clinic.Busy=true;enabled=false;advance(2)
            assert(not clinic.Busy and intent.nonblocking and #mutations==1)
            advance(8);advance(30);view:StartJob('SCOUT','1');view:StartJob('SCOUT','2')
            assert(view:RecoveryState().intent==intent and view.StatusText.Text=='' and #mutations==1 and #proofs==0)
            enabled=true;view:OnUpdate(0);advance(2)
            assert(#proofs==1 and proofs[1].id==intent.requestId and #reads==0)
            advance(30);assert(#proofs==1 and #mutations==1 and view.Snapshot==initial)
        ''')

    def test_unknown_then_exact_metadata_proof_uses_reserved_read_and_keeps_snapshot(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local intent=view:RecoveryState().intent
            response('StartLifecycleJob',intent.requestId,false,{},'ATOMIC_COMMIT_UNCERTAIN')
            advance(2);observed(false,false);advance(30)
            assert(view:RecoveryState().intent==intent and #proofs==1 and #reads==0 and view.Snapshot==initial)
            observed(true,true);advance(2)
            assert(#reads==1 and #mutations==1 and intent.waitReads==2)
            response('GetLifecycle',reads[1].id,true,{scoutOnly=true,lifecycle={jobs={},facilities={}},characters={}})
            assert(view:RecoveryState().intent==nil and view._T.scoutStarts[1]==nil)
            advance(30);assert(#reads==1 and #mutations==1 and reveals==0)
        ''')

    def test_late_other_visit_does_not_apply_payload_or_reopen_and_reentry_keeps_budget(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local intent=view:RecoveryState().intent
            advance(10);advance(2);assert(#proofs==1)
            view:ResetSession();view.ScreenRoot.Enable=false
            response('StartLifecycleJob',intent.requestId,true,{gold=999,lifecycle={jobs={}}})
            assert(intent.confirmed and view.Snapshot==initial and #reads==0 and not view.ScreenRoot.Enable)
            view.ScreenRoot.Enable=true
            _FacilityRequestRecoveryLogic:Enter(view:RecoveryState(),'SCOUT',view._T.facilityEpoch,view:RecoveryPorts())
            advance(2);assert(#reads==1 and intent.waitReads==2 and #mutations==1)
        ''')

    def test_read_only_silence_has_two_recoveries_and_finite_status(self):
        self.lua.execute('''
            view:Refresh();assert(#reads==1)
            for i=1,8 do advance(10);advance(2)end
            assert(#reads==3 and #mutations==0 and #proofs==0 and view.StatusText.Text=='')
            assert(view.Snapshot==initial)
        ''')

    def test_normal_fast_result_clears_only_matching_intent(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local id=mutations[1].id
            response('StartLifecycleJob','other',true,{gold=999})
            assert(view:RecoveryState().intent~=nil and view.Snapshot==initial)
            response('StartLifecycleJob',id,true,{scoutOnly=true,characters={},lifecycle={jobs={},facilities={}}})
            assert(view:RecoveryState().intent==nil and view._T.scoutStarts[1]==nil)
            advance(30);assert(#proofs==0 and #reads==0)
        ''')

    def test_exact_account_proof_accepts_only_final_facility_commit(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local state=view:RecoveryState();local id=mutations[1].id
            assert(not _FacilityRequestRecoveryLogic:AccountProof(state,id,'RequestStartLifecycleJob','LIFECYCLE_LAZY_READY'))
            assert(not _FacilityRequestRecoveryLogic:AccountProof(state,id,'RequestClaimLifecycleJob','LIFECYCLE_START'))
            assert(_FacilityRequestRecoveryLogic:AccountProof(state,id,'RequestStartLifecycleJob','LIFECYCLE_START'))
            _FacilityRequestRecoveryLogic:Confirm(state,id,view:RecoveryPorts());advance(2)
            assert(#reads==1 and #proofs==0 and #mutations==1)
        ''')

    def prepare_clinic_batch(self):
        self.lua.execute('''
            view.OpenMode='ALL'
            view.Snapshot.facilityRules.clinicSlots=2
            view.Snapshot.characters={{characterId='member1',injury={severity='HEAVY'}},
                {characterId='member2',injury={severity='HEAVY'}}}
            _ClinicSlotPolicyLogic={BuildSlots=function(_,lifecycle)
                local result={}
                for _,job in pairs(lifecycle.jobs or {})do result[job.clinicSlotIndex]=job end
                return result
            end}
            clinic.Eligible=function()return true end
            clinic.DialogMode='SELECT';clinic.SelectedCharacters={'member1','member2'}
            clinic:Confirm()
            assert(#mutations==1 and mutations[1].target=='member1' and #clinic._T.batch==1)
        ''')

    def test_clinic_batch_waits_for_proof_and_postproof_snapshot_before_next_slot(self):
        self.prepare_clinic_batch()
        self.lua.execute('''
            local first=view:RecoveryState().intent
            advance(2);assert(not clinic.Busy and #mutations==1)
            clinic:Confirm();clinic:RetryRecoveryRequest();assert(#mutations==1)
            advance(8);advance(2);observed(false,false)
            -- Empty or unrelated read results never prove the original bed assignment.
            clinic:RecoverSnapshot({clientActionId='unowned'},{lifecycle={jobs={}}})
            assert(#mutations==1 and clinic._T.recoveryRequest.requestId==first.requestId)
            observed(true,true);advance(2);assert(#reads==1 and #mutations==1)
            local current={characters=view.Snapshot.characters,facilityRules={clinicSlots=2},
                lifecycle={jobs={first={characterId='member1',clinicSlotIndex=1,state='RUNNING'}},facilities={clinic=1}}}
            response('GetLifecycle',reads[1].id,true,current)
            assert(#mutations==2 and mutations[2].target=='member2' and mutations[2].id~=first.requestId)
            assert(view.Snapshot.lifecycle.jobs.first.characterId=='member1')
            observed(true,true);assert(#mutations==2)
        ''')

    def test_clinic_navigation_abandons_only_unsent_batch_and_preserves_submitted_id(self):
        self.prepare_clinic_batch()
        self.lua.execute('''
            local first=view:RecoveryState().intent
            view:ResetSession();view.ScreenRoot.Enable=false
            assert(clinic._T.batch==nil and clinic._T.recoveryRequest.requestId==first.requestId)
            response('StartLifecycleJob',first.requestId,true,{characters={},lifecycle={jobs={}}})
            advance(30)
            assert(first.confirmed and #mutations==1 and #reads==0 and view.Snapshot==initial)
        ''')

    def test_navigation_before_deadline_never_treats_old_payload_as_current(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local intent=view:RecoveryState().intent
            view:ResetSession()
            _FacilityRequestRecoveryLogic:Enter(view:RecoveryState(),'SCOUT',view._T.facilityEpoch,view:RecoveryPorts())
            response('StartLifecycleJob',intent.requestId,true,{gold=999,scoutOnly=true,lifecycle={jobs={}}})
            assert(view.Snapshot==initial and intent.confirmed and #mutations==1)
        ''')

    def test_instant_scout_keeps_job_and_request_identity_and_late_result_has_no_reveal(self):
        self.lua.execute('''
            view.ScoutJobsBySlot[1]={jobId='job1',state='RUNNING',completeAtUtcMs=90000}
            view:HandleScoutSlotInstant(1);local intent=view:RecoveryState().intent
            assert(#mutations==1 and mutations[1].target=='job1' and intent.operation=='InstantScout')
            advance(10);advance(2);view:HandleScoutSlotInstant(1)
            assert(#mutations==1 and proofs[1].operation=='InstantScout' and proofs[1].id==intent.requestId)
            view:ApplyFacilityCharacterMetaEnvelope('InstantScout',{ok=true,clientActionId='wrong',payloadJson='{}'})
            assert(not intent.confirmed and reveals==0)
            view:ApplyFacilityCharacterMetaEnvelope('InstantScout',{ok=true,clientActionId=intent.requestId,
                payloadJson=_HttpService:JSONEncode({reveal={characterId='new'}})})
            assert(intent.confirmed and reveals==0 and view.Snapshot==initial)
            advance(2);assert(#reads==1 and #mutations==1)
            response('GetLifecycle',reads[1].id,true,{scoutOnly=true,characters={},lifecycle={jobs={}}})
            assert(view:RecoveryState().intent==nil and view.PendingInstantScoutJobId=='' and reveals==0)
        ''')

    def test_final_failure_frees_intent_without_replaying_original_and_postproof_read_failure_keeps_it(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');advance(10);advance(2)
            local first=mutations[1].id
            observed(true,false)
            assert(view:RecoveryState().intent==nil and view._T.scoutStarts[1]==nil and #mutations==1)
            view:StartJob('SCOUT','1');assert(#mutations==2 and mutations[2].id~=first)
            local pending=view:RecoveryState().intent
            _FacilityRequestRecoveryLogic:Confirm(view:RecoveryState(),pending.requestId,view:RecoveryPorts())
            advance(2);response('GetLifecycle',reads[1].id,false,{},'STORAGE_READ_FAILED')
            assert(view:RecoveryState().intent==pending and pending.confirmed and view.Snapshot==initial)
            view:Refresh();response('GetLifecycle',reads[2].id,true,{scoutOnly=true,characters={},lifecycle={jobs={}}})
            assert(view:RecoveryState().intent==nil and #mutations==2)
        ''')

    def test_scout_success_decode_failure_preserves_confirmed_original_and_never_replays_or_reveals(self):
        for kind in ('START','CLAIM','INSTANT'):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().scenarioKind=kind
                self.lua.execute('''
                    nativeAttempts=0
                    _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
                    if scenarioKind=='START'then view:StartJob('SCOUT','1')
                    elseif scenarioKind=='CLAIM'then
                        view.ScoutJobsBySlot[1]={jobId='job-original',state='READY'}
                        view:HandleScoutSlotAction(1)
                    else
                        view.ScoutJobsBySlot[1]={jobId='job-original',state='RUNNING',completeAtUtcMs=90000}
                        view:HandleScoutSlotInstant(1)
                    end
                    local intent=view:RecoveryState().intent;local decoder=_UIPresentationEventBusLogic.DecodeObject
                    clinic.Busy=true;enabled=false
                    _UIPresentationEventBusLogic.DecodeObject=function()error('FACILITY_PAYLOAD_DECODE')end
                    pcall(function()
                        if scenarioKind=='INSTANT'then
                            view:ApplyFacilityCharacterMetaEnvelope('InstantScout',{ok=true,clientActionId=intent.requestId,payloadJson='{}'})
                        else response(intent.operation,intent.requestId,true,{})end
                    end)
                    advance(2);advance(8)
                    assert(not clinic.Busy and intent.confirmed and intent.nonblocking,'confirmed decode failure must retire display')
                    assert(view:RecoveryState().intent==intent and #mutations==1 and #proofs==0 and #reads==0)
                    assert(view.Snapshot==initial and reveals==0)
                    _UIPresentationEventBusLogic.DecodeObject=decoder
                    enabled=true;view:OnUpdate(0);advance(2)
                    assert(#reads==1 and #mutations==1)
                    response('GetLifecycle',reads[1].id,true,{scoutOnly=true,characters={},lifecycle={jobs={},facilities={}}})
                    assert(view:RecoveryState().intent==nil and #mutations==1 and reveals==0 and nativeAttempts==0)
                ''')

    def test_clinic_confirmed_decode_failure_waits_for_owned_snapshot_before_dispatching_next_member(self):
        self.prepare_clinic_batch()
        self.lua.execute('''
            local first=view:RecoveryState().intent;local decoder=_UIPresentationEventBusLogic.DecodeObject
            enabled=false;_UIPresentationEventBusLogic.DecodeObject=function()error('CLINIC_PAYLOAD_DECODE')end
            pcall(function()response('StartLifecycleJob',first.requestId,true,{})end)
            advance(2);advance(8)
            assert(not clinic.Busy and first.confirmed and #mutations==1 and #clinic._T.batch==1)
            assert(view.Snapshot==initial and clinic._T.recoveryRequest.requestId==first.requestId)
            clinic:Confirm();assert(#mutations==1)
            _UIPresentationEventBusLogic.DecodeObject=decoder;enabled=true;view:OnUpdate(0);advance(2)
            assert(#reads==1 and #mutations==1)
            response('GetLifecycle',reads[1].id,true,{characters=view.Snapshot.characters,facilityRules={clinicSlots=2},
                lifecycle={jobs={first={characterId='member1',clinicSlotIndex=1,state='RUNNING'}},facilities={clinic=1}}})
            assert(#mutations==2 and mutations[2].target=='member2' and mutations[2].id~=first.requestId)
        ''')

    def test_actual_facility_endplay_detaches_pending_owner_before_timer_error_and_late_response(self):
        self.lua.execute('''
            view:StartJob('SCOUT','1');local intent=view:RecoveryState().intent
            advance(10);assert(next(_UIRequestWaitLogic.PendingReads)~=nil)
            view.ScoutClockTimerId=99;view.Handlers={}
            _UIScreenStateLogic={UnbindAll=function()return 0 end}
            _TimerService={ClearTimer=function()error('FACILITY_TIMER_CLEAR')end}
            local ended=pcall(function()view:OnEndPlay()end)
            assert(ended and not intent.active and view.ScoutClockTimerId==0,'native teardown must detach the owner first')
            assert(view:RecoveryState().intent==nil and next(_UIRequestWaitLogic.PendingReads)==nil)
            response('StartLifecycleJob',intent.requestId,true,{gold=999,scoutOnly=true,lifecycle={jobs={}}})
            advance(100)
            assert(view.Snapshot==initial and #mutations==1 and #reads==0 and #proofs==0 and reveals==0)
        ''')

    def test_actual_scout_start_claim_instant_transport_throw_off_has_exact_two_ten_deadlines(self):
        for kind in ('START','CLAIM','INSTANT'):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().scenarioKind=kind
                self.lua.execute('''
                    for _,key in ipairs({'RequestStartLifecycleJob','RequestClaimLifecycleJob'})do
                        local original=_GameRequestBridgeFacilityLogic[key]
                        _GameRequestBridgeFacilityLogic[key]=function(...)original(...);error('SCOUT_TRANSPORT')end
                    end
                    local instant=_GameRequestBridgeCharacterLogic.RequestCharacterMetaInstantScout
                    _GameRequestBridgeCharacterLogic.RequestCharacterMetaInstantScout=function(...)instant(...);error('INSTANT_TRANSPORT')end
                    assert(not pcall(function()
                        if scenarioKind=='START'then view:StartJob('SCOUT','1')
                        elseif scenarioKind=='CLAIM'then
                            view.ScoutJobsBySlot[1]={jobId='job-original',state='READY'};view:HandleScoutSlotAction(1)
                        else
                            view.ScoutJobsBySlot[1]={jobId='job-original',state='RUNNING',completeAtUtcMs=90000};view:HandleScoutSlotInstant(1)
                        end
                    end))
                    local intent=view:RecoveryState().intent;local original=intent.requestId
                    enabled=false;advance(1.99);assert(not intent.nonblocking)
                    advance(.01);assert(intent.nonblocking and not clinic.Busy)
                    advance(8);assert(_UIRequestWaitLogic.Entries[intent.waitToken]==nil)
                    assert(intent.expired and not intent.confirmed and #mutations==1 and mutations[1].id==original)
                    view:ResetSession();view.ScreenRoot.Enable=false
                    advance(100);assert(#mutations==1 and #proofs==0 and #reads==0 and view.Snapshot==initial)
                ''')

    def test_actual_clinic_claim_instant_cancel_transport_throw_off_preserves_treatment_identity(self):
        for mode in ('CLAIM','INSTANT','CANCEL'):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().clinicMode=mode
                self.lua.execute('''
                    view.OpenMode='ALL';clinic.SelectedJob='treatment-original'
                    view.Snapshot.facilityRules.clinicSlots=1
                    _SupportDiagnosticLogic={BeginRequest=function(_,operation,id)return id end}
                    _ClinicSlotPolicyLogic={BuildSlots=function()return {{jobId='treatment-original',state='READY'}}end}
                    local claim=_GameRequestBridgeFacilityLogic.RequestClaimLifecycleJob
                    _GameRequestBridgeFacilityLogic.RequestClaimLifecycleJob=function(...)claim(...);error('CLINIC_CLAIM_TRANSPORT')end
                    _GameRequestBridgeFacilityLogic.RequestInstantCompleteClinicJob=function(_,bridge,job,id)
                        mutations[#mutations+1]={operation='InstantCompleteClinicJob',target=job,id=id};error('CLINIC_INSTANT_TRANSPORT')end
                    _GameRequestBridgeFacilityLogic.RequestCancelLifecycleJob=function(_,bridge,job,id)
                        mutations[#mutations+1]={operation='CancelLifecycleJob',target=job,id=id};error('CLINIC_CANCEL_TRANSPORT')end
                    assert(not pcall(function()
                        if clinicMode=='CLAIM'then clinic:SlotAction(1)
                        else clinic.DialogMode=clinicMode;clinic:Confirm()end
                    end))
                    local intent=view:RecoveryState().intent
                    assert(intent~=nil and clinic.Busy and #mutations==1 and mutations[1].target=='treatment-original')
                    enabled=false;advance(1.99);assert(clinic.Busy)
                    advance(.01);assert(not clinic.Busy and intent.nonblocking)
                    advance(8);assert(_UIRequestWaitLogic.Entries[intent.waitToken]==nil and intent.expired)
                    clinic:CloseDialog();assert(clinic._T.recoveryRequest.requestId==intent.requestId)
                    clinic:Confirm();clinic:SlotAction(1);advance(100)
                    assert(#mutations==1 and #proofs==0 and #reads==0)
                    _UIScreenStateLogic={UnbindAll=function()return 0 end}
                    view:OnEndPlay()
                    assert(view:RecoveryState().intent==nil and clinic.PendingActionId=='' and clinic._T.recoveryRequest==nil)
                ''')

    def test_confirmed_scout_claim_reveal_exception_cannot_reopen_or_reclaim_same_job(self):
        self.lua.execute('''
            view.ScoutJobsBySlot[1]={jobId='job-original',state='READY'}
            view:HandleScoutSlotAction(1);local intent=view:RecoveryState().intent
            view.ShowScoutReveal=function()reveals=reveals+1;error('SCOUT_REVEAL_CONSUMER')end
            local payload={scoutOnly=true,characters={},lifecycle={facilities={},jobs={
                ['job-original']={kind='SCOUT',state='CLAIMED',result={characterId='known-recruit'}}}}}
            assert(not pcall(function()response('ClaimLifecycleJob',intent.requestId,true,payload)end))
            assert(view:RecoveryState().intent==nil and view.PendingScoutClaimJobId=='')
            assert(view.Snapshot.lifecycle.jobs['job-original'].state=='CLAIMED' and reveals==1)
            response('ClaimLifecycleJob',intent.requestId,true,payload)
            advance(2);advance(8);advance(100)
            assert(reveals==1 and #mutations==1 and #proofs==0 and #reads==0)
        ''')

    def test_clinic_confirmed_batch_render_failure_keeps_next_original_request_without_duplicate_assignment(self):
        self.prepare_clinic_batch()
        self.lua.execute('''
            local first=view:RecoveryState().intent
            clinic.RenderPickerButton=function()error('CLINIC_BATCH_RENDER_CONSUMER')end
            local payload={characters=view.Snapshot.characters,facilityRules={clinicSlots=2},
                lifecycle={jobs={first={characterId='member1',clinicSlotIndex=1,state='RUNNING'}},facilities={clinic=1}}}
            assert(not pcall(function()response('StartLifecycleJob',first.requestId,true,payload)end))
            local second=view:RecoveryState().intent
            assert(second~=nil and second~=first and mutations[2].target=='member2' and #mutations==2)
            enabled=false;advance(2);advance(8);assert(not clinic.Busy and second.expired)
            response('StartLifecycleJob',first.requestId,true,payload)
            advance(100);assert(#mutations==2 and #reads==0 and #proofs==0 and view:RecoveryState().intent==second)
        ''')


if __name__ == '__main__':
    unittest.main()
