"""Authored retirement screen, request correlation and return routing; isolated UI/network ports."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class RetirementJourney(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('SkillChoiceRequestRecoveryLogic')
        self.h.load_class('SkillChoiceUILogic', {'OpenRetirement', 'SubmitRetirementMode',
            'BeginOwnedRequest', 'DispatchOwnedRequest', 'RetryOwnedRequest', 'AdvanceRequestTimeout',
            'OwnsRequestResult', 'InvalidatePendingRequest', 'Close', 'HandleRetirementResult'})
        # Event bodies use the same loader as the existing request-ownership regressions.
        load_authored_handler(self.h, 'SkillChoiceUILogic', 'OnSkillChoiceRequestResult')
        self.h.lua.execute('''
            v=_SkillChoiceUILogic;calls={};routes={};nextId=0
            v.ScreenRoot={Enable=true};v.StatusText={Text=''};v.Mode='RETIREMENT'
            v.CharacterId='C1';v.OfferId='';v.SelectedSkillId='legacy';v.RequestVisit=1
            v.RetirementJobId='';v.PendingRetirementJobId='';v.RetirementMessage='';v._T={}
            local bridge={RequestLoadCached=function(_,id)table.insert(calls,{op='Load',id=id})end}
            v.GetBridge=function()return bridge end
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
                table.insert(calls,{op='ObservedResult',original=id,id=query})end}
            v.Render=function()end;v.ConfigureGrowthLayout=function()end
            v.CloseSkillConfirmPopup=function()end;v.HideRetirementTooltip=function()end
            v.HideLearningSkillTooltip=function()end;v.GetSlotButtons=function()return {}end
            local label={TextGUIRendererComponent={Text=''}}
            v.RetirementEntity=function()return label end
            _CharacterGrowthPresentationLogic={Clear=function()end}
            _SkillInheritancePolicyLogic={BuildCandidates=function()
                return {{allowed=true,skillId='legacy',legacyLevel=2}}end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end,
                FormatLegacy=function(_,text,args)return text..'|'..table.concat(args,',')end}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=2}end}
            _UtilLogic={ElapsedSeconds=100,NewGuid=function()nextId=nextId+1;return tostring(nextId)end}
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='RETIREMENT',Navigate=function(_,action,payload)
                table.insert(routes,{action=action,payload=payload})end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,payload)return payload end,
                DecodeObject=function(_,payload)return type(payload)=='table' and payload or nil end}
            _GameRequestBridgeFacilityLogic={
                RequestStartRetirement=function(_,bridge,character,skill,id)
                    table.insert(calls,{op='StartRetirement',character=character,skill=skill,id=id})end,
                RequestClaimLifecycleJob=function(_,bridge,job,id)
                    table.insert(calls,{op='ClaimLifecycleJob',job=job,id=id})end}
            function reply(op,id,ok,snapshot,code)
                v:OnSkillChoiceRequestResult({Topic='REQUEST_RESULT',Action=op,PayloadJson={
                    clientActionId=id,ok=ok,code=code or 'OK',payloadJson=snapshot}})
            end
            function ready()
                return {lifecycle={jobs={JOB_7={jobId='JOB_7',kind='RETIRE',characterId='C1',
                    state='READY',legacySkillId='legacy'}},instructors={}}}
            end
            function done()
                return {lifecycle={jobs={JOB_7={jobId='JOB_7',kind='RETIRE',characterId='C1',state='CLAIMED'}},
                    instructors={INST_C1={instructorId='INST_C1',sourceCharacterId='C1'}}}}
            end
        ''')

    def test_start_claim_and_instructor_return_are_one_owned_journey(self):
        self.h.lua.execute('''
            v:SubmitRetirementMode('slot1');local start=calls[1].id
            assert(#calls==1 and calls[1].op=='StartRetirement')
            reply('StartRetirement',start,true,ready())
            assert(#routes==0 and v.ScreenRoot.Enable,'start must not route to the clinic')
            assert(#calls==2 and calls[2].op=='ClaimLifecycleJob' and calls[2].job=='JOB_7')
            local claim=calls[2].id
            reply('StartRetirement',start,true,ready());assert(#calls==2)
            reply('ClaimLifecycleJob',claim,true,done())
            assert(#routes==1 and routes[1].action=='OPEN_MANAGEMENT')
            assert(_HttpService:JSONDecode(routes[1].payload).retirementInstructorId=='INST_C1')
            assert(not v.ScreenRoot.Enable)
            reply('ClaimLifecycleJob',claim,true,done());assert(#routes==1)
        ''')

    def test_invalid_success_keeps_original_start_and_reads_without_replaying_it(self):
        self.h.lua.execute('''
            v:SubmitRetirementMode('slot1');local id=calls[1].id
            reply('StartRetirement',id,true,'broken')
            assert(#routes==0 and #calls==1 and v.ScreenRoot.Enable)
            assert(not v.PendingRetryReady and v.PendingRequestId==id)
            v:SubmitRetirementMode('slot1')
            assert(#calls==1)
            _UIRequestWaitLogic:Advance(2)
            assert(#calls==2 and calls[2].op=='Load' and not v.ScreenRoot.Enable)
            assert(_SkillChoiceRequestRecoveryLogic.Intent.id==id)
        ''')

    def test_wrong_skill_or_malformed_lifecycle_never_claims_a_job(self):
        self.h.lua.execute('''
            v:SubmitRetirementMode('slot1');local id=calls[1].id
            local wrong=ready();wrong.lifecycle.jobs.JOB_7.legacySkillId='other'
            reply('StartRetirement',id,true,wrong)
            assert(#calls==1 and #routes==0 and not v.PendingRetryReady)
            v:SubmitRetirementMode('slot1')
            reply('StartRetirement',id,true,{lifecycle={jobs=3,instructors='invalid'}})
            assert(#calls==1 and #routes==0 and not v.PendingRetryReady)
            _UIRequestWaitLogic:Advance(2)
            assert(#calls==2 and calls[2].op=='Load')
        ''')

    def test_claim_failure_and_timeout_never_create_another_retirement(self):
        self.h.lua.execute('''
            v:SubmitRetirementMode('slot1')
            reply('StartRetirement',calls[1].id,true,ready())
            local claim=calls[2].id
            _UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(2)
            v:SubmitRetirementMode('slot1')
            assert(calls[3].op=='ObservedResult' and calls[3].original==claim and #calls==3)
            reply('ClaimLifecycleJob',claim,false,nil,'SAVE_FAILED')
            assert(not v.ScreenRoot.Enable and #routes==1)
            v:SubmitRetirementMode('slot1')
            assert(#calls==3 and _SkillChoiceRequestRecoveryLogic.Intent.id==claim)
            reply('ClaimLifecycleJob',claim,true,done())
            assert(#routes==1 and _SkillChoiceRequestRecoveryLogic.Intent==nil)
        ''')

    def test_server_level_refusal_names_the_required_level_and_allows_a_new_attempt(self):
        self.h.lua.execute('''
            v:OpenRetirement({character={characterId='C1'},requiredLevel=10})
            v:SubmitRetirementMode('slot1');local id=calls[1].id
            reply('StartRetirement',id,false,nil,'RETIRE_LEVEL_REQUIRED')
            assert(v.RetirementMessage=='ui.maintenance.lifecycle.retire_level_required|10',v.RetirementMessage)
            assert(v.PendingRequestId=='' and #routes==0 and v.ScreenRoot.Enable)
            v:OpenRetirement({character={characterId='C1'}})
            v:SubmitRetirementMode('slot1');reply('StartRetirement',calls[2].id,false,nil,'RETIRE_LEVEL_REQUIRED')
            assert(v.RetirementMessage=='ui.skillchoice.retirement.level_required',v.RetirementMessage)
        ''')

    def test_a_tick_inside_request_setup_cannot_strand_the_confirm(self):
        self.h.lua.execute('''
            -- Maker scripts let OnUpdate run between statements; the timeout tick lands mid-setup.
            -- The observed stuck state (no ID/operation, but member/visit/timeout filled) is a tick
            -- between the first writes and the visit capture, i.e. around the screen read.
            local screen=_UIScreenStateLogic;local screenName=screen.CurrentScreen;screen.CurrentScreen=nil
            local ticked,inTick=false,false
            setmetatable(screen,{__index=function(_,key)
                if key~='CurrentScreen' then return nil end
                if not ticked and not inTick and v.PendingOperation~='' then
                    ticked=true;inTick=true;v:AdvanceRequestTimeout(0.016);inTick=false
                end
                return screenName
            end})
            v:SubmitRetirementMode('slot1')
            assert(ticked and #calls==1 and calls[1].op=='StartRetirement' and v.PendingRequestId==calls[1].id)
        ''')

    def test_unsent_confirm_is_released_instead_of_verifying_forever(self):
        self.h.lua.execute('''
            v.ScreenRoot.Enable=false
            v:SubmitRetirementMode('slot1')
            assert(#calls==0 and v.PendingRequestId=='' and v.StatusText.Text=='' and v.RetirementMessage=='')
            v.ScreenRoot.Enable=true
            v:SubmitRetirementMode('slot1');assert(#calls==1)
        ''')

    def test_reopening_a_retained_job_resumes_claim_without_reselecting_or_starting(self):
        self.h.lua.execute('''
            v:OpenRetirement({character={characterId='C1'},retirementJob=ready().lifecycle.jobs.JOB_7})
            v:SubmitRetirementMode('slot1')
            assert(#calls==1 and calls[1].op=='ClaimLifecycleJob' and calls[1].job=='JOB_7')
        ''')

    def test_late_claim_does_not_close_another_visit(self):
        self.h.lua.execute('''
            v:SubmitRetirementMode('slot1');reply('StartRetirement',calls[1].id,true,ready())
            local id=calls[2].id
            v:OpenRetirement({character={characterId='C2'}})
            reply('ClaimLifecycleJob',id,true,done())
            assert(v.ScreenRoot.Enable and v.CharacterId=='C2' and #routes==0)
        ''')

    def test_cancel_returns_to_management_instead_of_a_hidden_retirement_job_panel(self):
        self.h.load_class('UIScreenCoordinatorLogic', {'SupportRegisterReplayActionHandlers'})
        self.h.lua.execute('''
            local coordinator=_UIScreenCoordinatorLogic
            coordinator.InstallExplorationPresentationPorts=function()end
            local registered={};coordinator:SupportRegisterReplayActionHandlers(coordinator,registered)
            local destination=''
            coordinator.Route=function(_,action)destination=action end
            registered.RETURN_SKILL_PARENT('RETIREMENT')
            assert(destination=='OPEN_MANAGEMENT')
        ''')

    def test_retirement_return_selects_new_instructor_from_fresh_snapshot(self):
        self.h.load_class('UIScreenCoordinatorLogic', {'SupportRegisterHubScreenHandlers'})
        self.h.load_class('ExpeditionMaintenanceUILogic', {'PrepareInstructorReturn', 'ApplyLoadedSnapshot', 'OnUpdate'})
        self.h.lua.execute('''
            local view=_ExpeditionMaintenanceUILogic
            view._T={};view.StatusText={Text=''};view.Snapshot=nil;view.SelectedInstructorId='old'
            view.ClearBrowseSelection=function()end;view.RefreshDynamicSelections=function()end
            view.SelectTab=function(_,tab)view.CurrentTab=tab end
            view.Open=function()end;view.Render=function()end
            local previews=0;view.TryApplyCachedPreview=function()previews=previews+1 end
            _MaintenanceDetailLayoutLogic={PrepareShell=function()end}
            _MaintenanceInstructorLayoutLogic={Filter='ASSIGNED',MemberPage=9}
            _UIScreenStateLogic.OpenExclusive=function(_,screen)_UIScreenStateLogic.CurrentScreen=screen end
            _ExpeditionMaintenanceRosterPolicyLogic={FindInstructor=function(_,snapshot,id)return snapshot.lifecycle.instructors[id]end}
            local routes={};_UIScreenCoordinatorLogic:SupportRegisterHubScreenHandlers(routes)
            routes.OPEN_MANAGEMENT({retirementInstructorId='INST_C1'})
            assert(view.CurrentTab=='INSTRUCTOR' and previews==0 and _MaintenanceInstructorLayoutLogic.Filter=='ALL')
            _UtilLogic.ElapsedSeconds=1
            _UITransitionStatusLogic={IsIdle=function()return true end,IsSwapSettled=function()return true end}
            view.ScreenRoot={Enable=true};view.ActiveSkillTooltipIndex=0
            view._T.maintenanceLoadQueued=true;view._T.maintenanceLoadId='fresh-retirement'
            local readId,requireFresh=nil,false
            view.Bridge={RequestLoadCached=function(_,id,fresh)readId=id;requireFresh=fresh end}
            view:OnUpdate(0.016)
            assert(readId=='fresh-retirement' and requireFresh)
            view:ApplyLoadedSnapshot(done())
            assert(view.SelectedInstructorId=='INST_C1' and view._T.retirementInstructorId=='')
            routes.OPEN_MANAGEMENT('')
            assert(view.CurrentTab=='CHARACTER' and previews==1 and view._T.retirementInstructorId=='')
        ''')


class RetirementEntryLevel(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'Install', 'GetContext', 'SupportOpenRetirement'})
        self.h.load_class('ExpeditionMaintenanceRosterPolicyLogic', {'RetirementRequiredLevel', 'InstructorSeats'})
        self.h.lua.execute('''
            notices={};routes={}
            _LaunchFeatureGateLogic={BlockWithNotice=function()return false end}
            _NoticePopupLogic={Show=function(_,msg,key)table.insert(notices,{msg=msg,key=key})end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end,
                FormatLegacy=function(_,text,args)return text..'|'..table.concat(args,',')end}
            _UIScreenStateLogic={Navigate=function(_,action,payload)table.insert(routes,{action=action,payload=payload})end}
            member={characterId='C1',level=9,promotion=0}
            snapshot={lifecycle={jobs={},instructors={}},facilityRules={instructorCapacity=20,
                promotionRules={levelCapByPromotion={['0']=10,['4']=50},byPromotion={['1']={requiredLevel=20}}}}}
            root={Enable=true}
            _ExpeditionMaintenanceLifecycleSupportLogic:Install('default',{ScreenRoot=root,
                FindCharacter=function()return member end,GetSnapshot=function()return snapshot end})
            function open()notices={};routes={};root.Enable=true
                _ExpeditionMaintenanceLifecycleSupportLogic:SupportOpenRetirement('default')end
        ''')

    def test_below_cap_shows_level_notice_and_stays_on_management(self):
        self.h.lua.execute('''
            open()
            assert(#notices==1 and notices[1].msg=='ui.maintenance.lifecycle.retire_level_required|10')
            assert(notices[1].key=='MAINTENANCE_RETIRE_LEVEL_REQUIRED' and #routes==0 and root.Enable)
            member.level=10;open()
            assert(#notices==0 and #routes==1 and routes[1].action=='OPEN_RETIREMENT')
            assert(_HttpService:JSONDecode(routes[1].payload).requiredLevel==10)
        ''')

    def test_cap_follows_promotion_with_legacy_rule_fallback_and_unknown_does_not_block(self):
        self.h.lua.execute('''
            member.promotion=4;member.level=49;open();assert(notices[1].msg:find('|50',1,true))
            member.promotion=1;member.level=19;open();assert(notices[1].msg:find('|20',1,true))
            member.promotion=3;member.level=1;open();assert(#notices==0 and #routes==1)
        ''')

    def test_started_retirement_can_always_be_finished(self):
        self.h.lua.execute('''
            member.level=1
            snapshot.lifecycle.jobs.J={kind='RETIRE',characterId='C1',state='READY'}
            open();assert(#notices==0 and #routes==1)
        ''')


class InstructorJourney(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('MaintenanceInstructorRequestRecoveryLogic')
        self.h.load_class('ExpeditionMaintenanceUILogic', {
            'TrackMaintenanceMutation', 'AcceptMaintenanceMutation', 'MaintenanceMutationContextStamp'})
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {
            'Install', 'GetContext', 'SupportAssignSelectedInstructor', 'SupportUnassignSelectedInstructor',
            'SupportHandleInstructorResult', 'SupportAdvanceInstructorRequest', 'SupportInstructorSnapshotApplied'})
        self.h.load_class('MaintenanceInstructorLayoutLogic', {
            'Install', 'GetContext', 'EnsureWired', 'Render', 'CyclePicker', 'ConfirmTendency', 'CycleTendency',
            'RefreshRequestPresentation', 'ReleaseRequestWait', 'ApplyRequestButton', 'RenderCard'})
        self.h.load_class('ExpeditionMaintenanceRosterPolicyLogic', {
            'BuildInstructorSelections', 'FindInstructor', 'BuildInstructorView', 'CharacterNameById',
            'FindRetiredCareer', 'InstructorDisplayName', 'InstructorGradeName', 'InstructorTendencyName', 'HasInstructorAssignedTo'})
        load_authored_handler(self.h, 'ExpeditionMaintenanceUILogic', 'OnMaintenanceRequestResult')
        load_authored_handler(self.h, 'ExpeditionMaintenanceUILogic', 'OnMaintenanceInstructorMetaResult')
        for name in ('OnObserved','OnWriteConfirmed','OnPresentation'):
            load_authored_handler(self.h, 'MaintenanceInstructorRequestRecoveryLogic', name)
        self.h.lua.execute('''
            waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return true end})
            recovery=_MaintenanceInstructorRequestRecoveryLogic;recovery:OnEndPlay()
            v=_ExpeditionMaintenanceUILogic;support=_ExpeditionMaintenanceLifecycleSupportLogic
            layout=_MaintenanceInstructorLayoutLogic;calls={};loads={};proofs={};notices={};nextId=0
            -- The picker pins its backdrop and frame under the content when it opens (2026-10-09).
            _UILogic={SetSiblingIndex=function() end}
            v.ScreenRoot={Enable=true};v.StatusText={Text=''};v._T={maintenanceRequestIds={}}
            v.SelectedCharacterId='C1';v.SelectedInstructorId='I1';v.SelectedItemId='';v.PolicyEditorMode='PRESET'
            v.CustomCharacterId='';v.CustomPrimaryKey='';v.CustomSecondaryKeys={}
            v.Snapshot={characters={{characterId='C1',name='One',appearance={}},
                {characterId='C2',name='Two',appearance={}}},lifecycle={instructors={
                I1={instructorId='I1',sourceCharacterId='R1',grade='MASTER',tendency='str',
                    tendencyCandidates={'str','agi'},tendencyResolved=false,inheritedSkillId='legacy',
                    inheritedSkillLevel=2,assignedCharacterId=''},
                I2={instructorId='I2',sourceCharacterId='R2',grade='NORMAL',tendency='int',
                    tendencyCandidates={'int'},tendencyResolved=true,assignedCharacterId=''}}}}
            v.Bridge={RequestLoadCached=function(_,id,fresh)table.insert(loads,{id=id,fresh=fresh})end}
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT',Navigate=function()end}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=2}end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id)return id end}
            _ExpeditionMaintenanceInteractionSupportLogic={SupportEquipmentConfirmGeneration=function()return 0 end}
            _UtilLogic={ElapsedSeconds=100,NewGuid=function()nextId=nextId+1;return tostring(nextId)end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,payload)return type(payload)=='table' and payload or nil end,
                DecodePresentationEnvelope=function(_,topic,op,payload,want)return topic==want and payload or nil end}
            _NoticePopupLogic={Show=function(_,msg)table.insert(notices,msg)end}
            Color={FromHexCode=function()return{}end}
            _CharacterDetailUILogic={Snapshot={retiredCareers={}}}
            _AvatarAppearanceUILogic={ApplyVisible=function()end}
            ButtonClickEvent='click'
            controls={}
            function control(path)
                if controls[path]~=nil then return controls[path] end
                local e={Id=path,Enable=true,EnabledInHierarchy=true,ButtonComponent={Enable=true},
                    TextGUIRendererComponent={Text=''},SpriteGUIRendererComponent={Color={}},UITransformComponent={}}
                e.GridViewComponent={Refresh=function()end}
                e.GetChildByName=function(_,name)return control(path..'/'..name)end
                e.ConnectEvent=function(_,kind,fn)e.click=fn;return fn end
                controls[path]=e;return e
            end
            local c={ScreenRoot=v.ScreenRoot,StatusText=v.StatusText,GetTemp=function()return v._T end,
                GetBridge=function()return v.Bridge end,GetSnapshot=function()return v.Snapshot end,
                SetSnapshot=function(value)v.Snapshot=value end,
                GetSelectedCharacterId=function()return v.SelectedCharacterId end,
                GetSelectedInstructorId=function()return v.SelectedInstructorId end,
                SetSelectedInstructorId=function(id)v.SelectedInstructorId=id end,
                GetInstructorIndex=function()return 1 end,RefreshDynamicSelections=function()end,
                TrackMutation=function(op,id)v:TrackMaintenanceMutation(op,id)end,
                AcceptMutation=function(op,id)return v:AcceptMaintenanceMutation(op,id)end,
                RefreshInstructorRequest=function(done)layout:RefreshRequestPresentation(done)end,
                ReleaseInstructorWait=function()layout:ReleaseRequestWait()end,
                RetryInstructorRequest=function()return support:SupportRetryInstructorRequest('default')end,
                ConfirmInstructorTendency=function(tendency)support:SupportBeginInstructorRequest('default','InstructorTendency','',tendency)end,
                SelectCharacter=function(id)v.SelectedCharacterId=id;layout:Render()end,
                SelectInstructor=function(id)v.SelectedInstructorId=id;layout:Render()end,
                Render=function()layout:Render()end,
                AssignSelectedInstructor=function()support:SupportAssignSelectedInstructor('default')end,
                UnassignSelectedInstructor=function()support:SupportUnassignSelectedInstructor('default')end}
            layout:Install('maintenance',c);support:Install('default',c)
            layout:Install('detail',{Control=control,SetGalleryButton=function()end,SetCardSelection=function()end,
                ArmGalleryReveal=function()end})
            local function sent(op,id,instructor,character,tendency)
                assert(recovery.Intent.operation==op and recovery.Intent.requestId==id and recovery.Intent.submitted)
                table.insert(calls,{op=op,id=id,instructor=instructor,character=character,tendency=tendency})
            end
            _GameRequestBridgeFacilityLogic={
                RequestAssignLifecycleInstructor=function(_,bridge,instructor,character,id)sent('AssignLifecycleInstructor',id,instructor,character)end,
                RequestUnassignLifecycleInstructor=function(_,bridge,character,id)sent('UnassignLifecycleInstructor',id,nil,character)end}
            _GameRequestBridgeCharacterLogic={RequestCharacterMetaInstructorTendency=function(_,bridge,instructor,tendency,id)
                sent('InstructorTendency',id,instructor,nil,tendency)end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,bridge,op,id,query)
                table.insert(proofs,{op=op,id=id,query=query})end}
            control('MemberChrome/InstructorPicker').Enable=false
            layout:EnsureWired();layout:Render()
            function assignmentReply(call,ok,payload)
                v:OnMaintenanceRequestResult({Topic='REQUEST_RESULT',Action=call.op,PayloadJson={
                    clientActionId=call.id,ok=ok,code=ok and 'OK' or 'SAVE_FAILED',payloadJson=payload}})
            end
            function tendencyReply(call,ok)
                v:OnMaintenanceInstructorMetaResult({Topic='CHARACTER_META_RESULT',Action='InstructorTendency',PayloadJson={
                    ok=ok,code=ok and 'OK' or 'SAVE_FAILED',payloadJson={requestId=call.id}}})
            end
        ''')

    def test_visible_assignment_button_serializes_and_observes_without_replay(self):
        self.h.lua.execute('''
            local assign=control('Gallery/Instructors/Detail/Assign')
            assign.click();assert(#calls==1 and not assign.ButtonComponent.Enable)
            assign.click();assert(#calls==1,'double click must not dispatch another request')
            waiters:Advance(2);waiters:Advance(8);waiters:Advance(2)
            assert(not assign.ButtonComponent.Enable and assign.TextGUIRendererComponent.Text=='ui.support.persistence_background')
            assign.click();assert(#calls==1 and #proofs==1 and proofs[1].id==calls[1].id)
        ''')

    def test_picker_wait_closes_on_uncertainty_without_repeating_assignment(self):
        self.h.lua.execute('''
            layout:CyclePicker(0);local picker=control('MemberChrome/InstructorPicker')
            picker:GetChildByName('Assign').click();assert(picker.Enable)
            assignmentReply(calls[1],false,nil)
            assert(not picker.Enable and not picker:GetChildByName('Assign').ButtonComponent.Enable and #notices==0)
            picker:GetChildByName('Assign').click()
            local snapshot=_HttpService:JSONDecode(_HttpService:JSONEncode(v.Snapshot))
            snapshot.lifecycle.instructors.I1.assignedCharacterId='C1'
            assert(#calls==1)
            assignmentReply(calls[1],true,snapshot)
            assert(not picker.Enable and v.Snapshot.lifecycle.instructors.I1.assignedCharacterId=='C1')
        ''')

    def test_invalid_assignment_ack_reads_authoritative_state_without_replay(self):
        self.h.lua.execute('''
            control('Gallery/Instructors/Detail/Assign').click();assignmentReply(calls[1],true,'broken')
            assert(v._T.instructorRequest.confirmed and not v._T.instructorRequest.retryReady)
            control('Gallery/Instructors/Detail/Assign').click()
            waiters:Advance(2)
            assert(#calls==1 and #loads==1)
        ''')

    def test_success_without_matching_assignment_does_not_publish_unproven_snapshot(self):
        self.h.lua.execute('''
            layout:CyclePicker(0);control('MemberChrome/InstructorPicker/Assign').click()
            assignmentReply(calls[1],true,v.Snapshot)
            assert(not control('MemberChrome/InstructorPicker').Enable and v._T.instructorRequest.confirmed)
            assert(v.Snapshot.lifecycle.instructors.I1.assignedCharacterId=='')
        ''')

    def test_old_instructor_response_does_not_replace_a_new_selection(self):
        self.h.lua.execute('''
            control('Gallery/Instructors/Detail/Assign').click()
            local original=v.Snapshot;v.SelectedInstructorId='I2'
            assignmentReply(calls[1],true,{lifecycle={instructors={}},marker='old'})
            assert(v.Snapshot==original and v.SelectedInstructorId=='I2' and #loads==0)
            assert(v._T.instructorRequest==nil)
        ''')

    def test_leaving_pending_selection_preserves_original_operation_without_redirecting_it(self):
        self.h.lua.execute('''
            control('Gallery/Instructors/Detail/Assign').click()
            v.SelectedCharacterId='C2'
            support:SupportAdvanceInstructorRequest('default',0.016)
            assert(v._T.instructorRequest==recovery.Intent and #calls==1)
            assert(v._T.maintenanceRequestIds.AssignLifecycleInstructor==nil)
            waiters:Advance(10);waiters:Advance(2)
            assert(#calls==1 and #proofs==1 and proofs[1].id==calls[1].id)
        ''')

    def test_tendency_is_visible_and_owned_then_reloads_before_assignment(self):
        self.h.lua.execute('''
            local cycle=control('Gallery/Instructors/Detail/Tendency')
            local confirm=control('Gallery/Instructors/Detail/ConfirmTendency')
            assert(cycle.Enable and confirm.Enable and not control('Gallery/Instructors/Detail/Record').Enable)
            cycle.click();confirm.click();local first=calls[1]
            assert(first.op=='InstructorTendency' and first.instructor=='I1' and first.tendency=='agi')
            assert(not cycle.ButtonComponent.Enable)
            tendencyReply(first,true);assert(#loads==1 and loads[1].fresh)
            assert(v._T.instructorRequest.confirmed)
            tendencyReply(first,true);assert(#loads==1,'duplicate ACK cannot restart the fresh read')
            v.Snapshot.lifecycle.instructors.I1.tendency='agi';v.Snapshot.lifecycle.instructors.I1.tendencyResolved=true
            recovery:Consume('Load',{clientActionId=loads[1].id,ok=true,payloadJson=v.Snapshot});layout:Render()
            assert(not cycle.Enable and not confirm.Enable and control('Gallery/Instructors/Detail/Record').Enable)
            control('Gallery/Instructors/Detail/Assign').click();assert(#calls==2 and calls[2].op=='AssignLifecycleInstructor')
        ''')

    def test_tendency_read_timeout_rechecks_snapshot_without_reapplying_choice(self):
        self.h.lua.execute('''
            control('Gallery/Instructors/Detail/ConfirmTendency').click();tendencyReply(calls[1],true)
            waiters:Advance(2);waiters:Advance(8);waiters:Advance(2)
            control('Gallery/Instructors/Detail/ConfirmTendency').click()
            assert(#calls==1 and #loads==2 and loads[1].id~=loads[2].id)
        ''')

    def test_picker_never_reassigns_an_already_taught_learner(self):
        self.h.lua.execute('''
            v.Snapshot.lifecycle.instructors.I2.assignedCharacterId='C1'
            v.SelectedInstructorId='I1';layout:CyclePicker(0)
            assert(not control('MemberChrome/InstructorPicker/Assign').ButtonComponent.Enable)
            v.SelectedInstructorId='missing';layout:CyclePicker(0)
            assert(v.SelectedInstructorId=='I2')
            assert(control('MemberChrome/InstructorPicker/Unassign').ButtonComponent.Enable)
        ''')

    def test_unknown_assignment_keeps_other_instructors_browsable_without_retargeting(self):
        self.h.lua.execute('''
            control('Gallery/Instructors/Detail/Assign').click();local original=recovery.Intent
            layout.ApplyPortrait=function()end -- Avatar renderer boundary is unrelated to request ownership.
            local card=control('Gallery/Instructors/TestCard');layout:RenderCard(2,card)
            assert(card.ButtonComponent.Enable)
            card.click();assert(v.SelectedInstructorId=='I2' and recovery.Intent==original)
            control('Gallery/Instructors/Detail/Assign').click()
            assert(#calls==1 and calls[1].instructor=='I1' and calls[1].character=='C1')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
