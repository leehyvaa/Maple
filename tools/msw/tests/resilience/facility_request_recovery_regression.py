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


if __name__ == '__main__':
    unittest.main()
