"""Exercise actual presentation methods without mutating account data."""
import sys
import unittest
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ProgressPresentationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CharacterAbilityStarPresenterLogic')
        for name in ('CharacterGrowthPresentationLogic', 'FacilityProgressPresentationLogic'):
            self.h.load_class(name, None)
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic',
                          {'SupportConfirmRelease', 'SupportCancelRelease', 'SupportHandleCharacterActionResult', 'Install', 'GetContext',
                           'SupportAdvanceReleaseReturn', 'FinishReleaseReturn'})
        self.h.load_class('ExpeditionMaintenanceInteractionSupportLogic', {'SupportSwapToFinal', 'SupportRestoreFromFinal'})
        self.h.load_class('ClinicSlotPolicyLogic')
        self.h.load_class('CharacterLifecycleCatalogLogic', {'GetLifecycleRule'})
        self.h.load_class('FacilityManagementUILogic', {'Upgrade', 'OnFacilityPresentationResult', 'TrackFacilityRequest', 'Refresh', 'ResetSession'})
        source = (ROOT / 'RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua').read_text(encoding='utf-8')
        body = re.search(r'\thandler OnFacilityPresentationResult\([^\n]+\)\n(.*?)^\tend', source, re.M | re.S).group(1)
        self.h.lua.globals()._FacilityManagementUILogic.OnFacilityPresentationResult = self.h.lua.eval(
            'function(self,event)\n' + body + '\nend')
        self.h.load_class('FacilityClinicUILogic',
                          {'BeginRequestOwnership', 'ClearRequestOwnership', 'OwnsResult', 'SlotAction',
                           'Confirm', 'CloseDialog', 'OnResult', 'Install', 'ResetSession'})
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function entity()
                local e={Enable=true,UITransformComponent={},CanvasGroupComponent={},children={}}
                e.Entity=e; e.TextGUIRendererComponent=e
                function e:GetChildByName(n) self.children[n]=self.children[n] or entity();return self.children[n] end
                return e
            end
            timers={}; timerId=0; preload=nil; applied=0; requests=0
            _TimerService={ClearTimer=function(_,i) timers[i]=nil end,
                SetTimerOnce=function(_,cb) timerId=timerId+1;timers[timerId]=cb;return timerId end}
            function flush() local old=timers;timers={};for _,cb in pairs(old) do cb() end end
            _AvatarAppearanceUILogic={PreloadAppearance=function(_,a,cb) preload=cb end,
                Apply=function() applied=applied+1 end,IsApplied=function() return true end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced==true end,
                StatLabel=function(_,k) return k end,FormatStatPair=function() return 'stats' end}
            _ExpeditionMaintenancePresenterLogic={RenderRadarSurface=function(_,r,s,m) drawn=s; maximum=m end}
            _SkillChoiceUILogic={ScreenRoot=entity()}
            _FacilityManagementUILogic.ScreenRoot=entity()
            _FacilityManagementUILogic.GetBridge=function() return {} end
            _GameRequestBridgeFacilityLogic={RequestGetLifecycle=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _UIPresentationMotionLogic={Play=function() end,Cancel=function() end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,p) return p end}
            _FacilityPresentationRuleCatalogLogic={GetNumber=function() return .15 end}
            _ExpeditionMaintenanceActionControllerLogic={ConfirmPromotionAction=function() return false end}
            _UtilLogic={NewGuid=function() return 'id' end}
            _GameRequestBridgeMarketLogic={RequestReleaseCharacter=function() requests=requests+1 end}
            g=_CharacterGrowthPresentationLogic
            for _,k in ipairs({'PortraitPanel','Avatar','NameText','LevelRoll','StatsPanel','Radar','GainText'}) do g[k]=entity() end
            function growth() return {characterId='a',previousLevel=4,level=5,
                previousStats={str=9,agi=8,int=7,vit=6,sense=5,luck=4},
                stats={str=11,agi=8,int=7,vit=6,sense=5,luck=4}} end
            f=_FacilityProgressPresentationLogic
            for _,k in ipairs({'Banner','Background','LevelRoll','FacilityName','EffectText'}) do f[k]=entity() end
            v={_T={},ScreenRoot=entity(),
                PendingReleaseVersion=0,PendingCharacterAction='',SelectedCharacterId='a'}
            for _,k in ipairs({'StatusText','ReleaseTitleText','ReleaseQuoteText','ReleaseConfirm','ReleaseConfirmButton','ReleaseCancelButton'}) do v[k]=entity() end
            v.Bridge={RequestLoadCached=function() end}
            r=_ExpeditionMaintenanceLifecycleSupportLogic
            local maintContext={
                ScreenRoot=v.ScreenRoot,
                StatusText=v.StatusText,
                ReleaseTitleText=v.ReleaseTitleText,
                ReleaseQuoteText=v.ReleaseQuoteText,
                ReleaseConfirm=v.ReleaseConfirm,
                ReleaseConfirmButton=v.ReleaseConfirmButton,
                ReleaseCancelButton=v.ReleaseCancelButton,
                PromotionConfirmPopup=v.PromotionConfirmPopup,
                GetTemp=function() return v._T end,
                GetBridge=function() return v.Bridge end,
                GetSelectedCharacterId=function() return v.SelectedCharacterId end,
                GetPendingCharacterAction=function() return v.PendingCharacterAction end,
                SetPendingCharacterAction=function(value) v.PendingCharacterAction=value end,
                GetPendingReleaseVersion=function() return v.PendingReleaseVersion end,
                SetPendingReleaseVersion=function(value) v.PendingReleaseVersion=value end,
                SetSnapshot=function(value) v.Snapshot=value end,
                Render=function() end,
                RefreshDynamicSelections=function() end,
            }
            r:Install('default', maintContext)
        ''')
        self.h.load_class('SkillChoiceUILogic', {'ResetSession'})
        self.h.lua.execute('''
            local s=_SkillChoiceUILogic
            s.ScreenRoot=entity()
            for _,k in ipairs({'GeneralButton','InheritedButton','RejectButton','GuideText','SelectedText','StatusText','Slot1Button','Slot2Button','Slot3Button','Slot4Button','Slot5Button'}) do s[k]=entity() end
            s.GeneralButton.Entity.Parent=entity()
            _DimensionCrystalTooltipPresenterLogic={HideScoutTooltips=function() end}
            _ScoutSkillOddsPresenterLogic={Hide=function() end}
            _FacilityClinicUILogic.Show=function(_,path,visible) assert(path=='FacilityDialog' and not visible) end
        ''')

    def test_graph_uses_fixed_scale_and_settles_exactly(self):
        self.h.lua.execute('''
            g:Begin(growth());assert(drawn.str==9 and maximum==20)
            g:Draw(.6);assert(drawn.str>9 and drawn.str<11 and maximum==20)
            assert(g:FinishAnimation());assert(not g:FinishAnimation())
            assert(drawn.str==11 and g.LevelRoll:GetChildByName('Current').Text=='Lv.5')
            g:ShowSkills();assert(not g.StatsPanel.Enable and g.PortraitPanel.Enable)
        ''')

    def test_late_avatar_cannot_restore_closed_or_replaced_growth(self):
        self.h.lua.execute('''
            local p=growth();p.appearance={};g:Begin(p);local old=preload
            g:Clear();old(true);assert(applied==0 and not g.PortraitPanel.Enable)
            g:Begin(growth());old(true);assert(applied==0)
            _SkillChoiceUILogic.ScreenRoot.Enable=false;_SkillChoiceUILogic:ResetSession();g:OnUpdate(.1);assert(g.Payload==nil)
        ''')

    def test_reduced_motion_and_missing_appearance_finish(self):
        self.h.lua.execute('''
            local p=growth();p.appearance={};g:Begin(p)
            g:OnUpdate(1);assert(g.Animating);g:OnUpdate(3);assert(not g.Animating)
            reduced=true;g:Begin(growth());g:OnUpdate(.01);assert(not g.Animating and drawn.str==11)
        ''')

    def test_facility_reel_and_exit_cleanup(self):
        self.h.lua.execute('''
            f:Show('clinic',3,4,{},{});assert(f.Running and f.Banner.Enable)
            f:Draw(.4);assert(f.LevelRoll:GetChildByName('Current').UITransformComponent.anchoredPosition.y>0)
            f:Draw(1);assert(f.LevelRoll:GetChildByName('Current').Text=='Lv.4')
            _FacilityManagementUILogic.ScreenRoot.Enable=false;_FacilityManagementUILogic:ResetSession();f:OnUpdate(.1)
            assert(not f.Running and not f.Banner.Enable)
            f:Show('clinic',4,4,{},{});assert(not f.Running)
        ''')

    def test_release_success_closes_popup_and_shows_both_meso_cards_once(self):
        # Since 2026-10-09 the farewell / payout steps are gone: the popup closes and the shared reward overlay
        # shows the transfer bonus. The bound-equipment sale is mailed since 2026-10-10; only when the mail could not
        # be kept (saleMailed absent) was it credited directly and shown as a second meso card. Nothing is requested again.
        self.h.lua.execute('''
            local shown={}
            _RewardIconStripPresenterLogic={FormatAmount=function(_,n) return 'x'..tostring(n) end}
            local overlayOpen=false
            _RewardAcquireOverlayLogic={Show=function(_,entries,source) table.insert(shown,{entries=entries,source=source}); overlayOpen=true; return true end,
                IsOpen=function() return overlayOpen end}
            local loads=0;v.Bridge.RequestLoadCached=function() loads=loads+1 end
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
            v.ReleaseConfirm.Enable=true;v.PendingCharacterAction='RELEASE';v.PendingReleaseVersion=7
            r:SupportHandleCharacterActionResult('default','ReleaseCharacter',{ok=true,payloadJson={releasePayout=2500,saleGold=300}})
            assert(not v.ReleaseConfirm.Enable and v.PendingCharacterAction=='' and v.PendingReleaseVersion==0)
            assert(#shown==1 and shown[1].source=='MARKET_RELEASE' and #shown[1].entries==2)
            assert(shown[1].entries[1].itemId=='gold' and shown[1].entries[1].amount==2500)
            -- The roster read waits for the overlay: a large decode mid-animation made the cards stutter.
            assert(shown[1].entries[2].amount==300 and loads==0 and v._T.releaseReturnPending==true)
            r:SupportAdvanceReleaseReturn('default'); assert(loads==0, 'nothing reloads while the overlay plays')
            overlayOpen=false
            r:SupportAdvanceReleaseReturn('default'); assert(loads==1 and v._T.releaseReturnPending==false)
            r:SupportAdvanceReleaseReturn('default'); assert(loads==1, 'the deferred return runs once')
            r:SupportConfirmRelease('default')
            assert(requests==0 and #shown==1 and v._T.releaseReceipt==nil)
        ''')

    def test_release_success_leaves_the_member_detail_for_the_gallery(self):
        # 2026-10-10: the released member is gone, so its detail closes onto the 정비 gallery. Coming from the
        # gallery, history Back restores it (page / filter, no stale detail visit); otherwise the gallery opens.
        self.h.lua.execute('''
            _RewardIconStripPresenterLogic={FormatAmount=function(_,n) return 'x'..tostring(n) end}
            local shown=0
            _RewardAcquireOverlayLogic={Show=function() shown=shown+1 end}
            local loads,invalidated=0,0
            v.Bridge.RequestLoadCached=function() loads=loads+1 end
            v.Bridge.InvalidateSnapshotCache=function(_,reason) assert(reason=='ReleaseCharacter'); invalidated=invalidated+1 end
            local routes,backs={},0
            _UIScreenStateLogic={CurrentScreen='MEMBER_DETAIL',Navigate=function(_,action,payload) table.insert(routes,action) end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            -- The live stack records the detail on top; ForgetCurrent drops it before the route is chosen.
            local forgets=0
            _UIScreenHistoryLogic={Visits={{screen='PRODUCT_HOME'},{screen='MANAGEMENT'},{screen='MEMBER_DETAIL'}},
                Back=function() backs=backs+1 end,
                ForgetCurrent=function(self) forgets=forgets+1; table.remove(self.Visits) end,
                IsRestoring=function() return false end}
            local function release()
                v.ReleaseConfirm.Enable=true;v.PendingCharacterAction='RELEASE';v.PendingReleaseVersion=7
                r:SupportHandleCharacterActionResult('default','ReleaseCharacter',{ok=true,payloadJson={releasePayout=2500}})
            end
            release()
            assert(backs==1 and #routes==0 and invalidated==1 and loads==0 and shown==1,
                'gallery entry: history Back with a fresh roster read, then the payout card')
            _UIScreenHistoryLogic.Visits={{screen='PRODUCT_HOME'},{screen='SQUAD_FORMATION'},{screen='MEMBER_DETAIL'}}
            release()
            assert(backs==1 and #routes==1 and routes[1]=='OPEN_MANAGEMENT' and invalidated==2 and loads==0 and shown==2,
                'any other entry opens the gallery directly')
            -- Back would be ignored while a history restore runs, so the gallery opens directly then.
            _UIScreenHistoryLogic.Visits={{screen='PRODUCT_HOME'},{screen='MANAGEMENT'},{screen='MEMBER_DETAIL'}}
            _UIScreenHistoryLogic.IsRestoring=function() return true end
            release()
            assert(backs==1 and #routes==2 and routes[2]=='OPEN_MANAGEMENT', 'a running restore opens the gallery directly')
            assert(forgets==3, 'every route drops the released detail from history first')
        ''')

    def test_upgrade_response_requires_matching_success_and_only_plays_once(self):
        self.h.lua.execute('''
            local view=_FacilityManagementUILogic
            view.StatusText=entity();view.OpenMode='ALL';view.PendingScoutClaimJobId=''
            view.RebuildCharacterIds=function() end;view.Render=function() end
            view.PendingUpgradeId='request';view.PendingUpgradeFacility='clinic'
            view:TrackFacilityRequest('UpgradeLifecycleFacility','request')
            view.PendingUpgradeSnapshot={lifecycle={facilities={clinic=3}}}
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,p) return p end
            _FacilityClinicUILogic={OnResult=function() end,Text=function() end,OwnsResult=function() return false end}
            local count=0;f.Show=function(_,facility,a,b) count=count+1;assert(a==3 and b==4) end
            local payload={lifecycle={facilities={clinic=4}}}
            local event={Topic='REQUEST_RESULT',Action='UpgradeLifecycleFacility',
                PayloadJson={clientActionId='other',ok=false,payloadJson=payload}}
            view:OnFacilityPresentationResult(event);assert(count==0 and view.PendingUpgradeId=='request')
            event.PayloadJson.clientActionId='request';event.PayloadJson.ok=true;view:OnFacilityPresentationResult(event)
            view:OnFacilityPresentationResult(event);assert(count==1 and view.PendingUpgradeId=='')
            view.PendingUpgradeId='failed';view:TrackFacilityRequest('UpgradeLifecycleFacility','failed');event.PayloadJson={clientActionId='failed',ok=false,code='COST'}
            view:OnFacilityPresentationResult(event);assert(count==1 and view.PendingUpgradeId=='')
        ''')

    def test_unrelated_facility_response_cannot_close_or_unlock_clinic_dialog(self):
        # A later dialog must open through the authored open path (which refuses while a request is
        # still owned and clears ownership before opening). Only node placement is a display port.
        self.h.lua.execute("_FacilityClinicUILogic.ShowDialog=function(self) self:Show('FacilityDialog',true) end")
        self.h.load_class('FacilityClinicUILogic', {'OpenUpgrade'})
        self.h.lua.execute('''
            local view=_FacilityManagementUILogic
            local clinic=_FacilityClinicUILogic
            clinic:Install({
                GetSnapshot=function() return view.Snapshot end,
                GetOpenMode=function() return view.OpenMode end,
                TrackRequest=function(operation,id)
                    view:TrackFacilityRequest(operation,id)
                    view._T.facilityRequests[operation].clinic=true
                end,
                GetHandlers=function() return view.Handlers end,
                GetBridge=function() return view:GetBridge() end,
                Upgrade=function(facility) view:Upgrade(facility) end
            })
            view.StatusText=entity();view.OpenMode='ALL';view.PendingScoutClaimJobId=''
            view.PendingUpgradeId='';view.PendingUpgradeFacility='';view.PendingUpgradeSnapshot=nil
            view.RebuildCharacterIds=function() end;view.Render=function() end
            clinic.Show=function(self,path,visible) if path=='FacilityDialog' then clinicVisible=visible end end
            clinic.RenderDialog=function() end;clinic.Text=function() end
            clinic.DialogMode='SELECT';clinicVisible=true;clinic:ClearRequestOwnership()
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,p) return p end
            _UIPresentationEventBusLogic.DecodeObject=function() return {lifecycle={facilities={},jobs={}},characters={},wallet={}} end

            local unrelated={Topic='REQUEST_RESULT',Action='SetScoutPreference',
                PayloadJson={clientActionId='scout-preference-old',ok=true,payloadJson={}}}
            view:OnFacilityPresentationResult(unrelated)
            assert(clinic.DialogMode=='SELECT' and clinicVisible and not clinic.Busy)

            clinicSummary='unchanged'
            clinic.Text=function(self,path,value) if path=='FacilityDialog/Panel/Summary' then clinicSummary=value end end
            unrelated.PayloadJson={clientActionId='scout-preference-old',ok=false,code='STALE'}
            view:OnFacilityPresentationResult(unrelated)
            assert(clinic.DialogMode=='SELECT' and clinicVisible and clinicSummary=='unchanged')

            clinic:BeginRequestOwnership('StartLifecycleJob','clinic-start-owned')
            local stale={Topic='REQUEST_RESULT',Action='StartLifecycleJob',
                PayloadJson={clientActionId='clinic-start-stale',ok=true,payloadJson={}}}
            view:OnFacilityPresentationResult(stale)
            assert(clinic.DialogMode=='SELECT' and clinicVisible and clinic.Busy)

            local owned={Topic='REQUEST_RESULT',Action='StartLifecycleJob',
                PayloadJson={clientActionId='clinic-start-owned',ok=true,payloadJson={}}}
            view:OnFacilityPresentationResult(owned)
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy)

            clinic.DialogMode='SELECT';clinicVisible=true
            clinic:BeginRequestOwnership('StartLifecycleJob','clinic-start-closed')
            assert(clinic:CloseDialog())
            -- 37542912c: closing hides and unlocks the dialog but keeps the exact request owned
            -- so its unknown outcome can still be proven; no later dialog may open meanwhile.
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy)
            assert(clinic.PendingActionId=='clinic-start-closed')
            clinic:OpenUpgrade('clinic')
            assert(clinic.DialogMode=='' and not clinicVisible)
            local lateClosed={Topic='REQUEST_RESULT',Action='StartLifecycleJob',
                PayloadJson={clientActionId='clinic-start-closed',ok=true,payloadJson={}}}
            view:OnFacilityPresentationResult(lateClosed)
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy and clinic.PendingActionId=='')
            -- A later dialog opened through the real path is never closed or unlocked by that response.
            clinic:OpenUpgrade('clinic')
            assert(clinic.DialogMode=='UPGRADE' and clinicVisible and not clinic.Busy)
            view:OnFacilityPresentationResult(lateClosed)
            assert(clinic.DialogMode=='UPGRADE' and clinicVisible and not clinic.Busy)

            clinic.DialogMode=''
            clinic:BeginRequestOwnership('ClaimLifecycleJob','clinic-claim-closed')
            assert(not clinic:CloseDialog() and not clinic.Busy and clinic.PendingActionId=='clinic-claim-closed')
            view:OnFacilityPresentationResult({Topic='REQUEST_RESULT',Action='ClaimLifecycleJob',
                PayloadJson={clientActionId='clinic-claim-closed',ok=true,payloadJson={}}})
            assert(clinic.DialogMode=='' and not clinic.Busy and clinic.PendingActionId=='')

            view.GetBridge=function() return {} end
            clinic.DialogMode='CANCEL';clinic.SelectedJob='job-inline';clinicVisible=true
            clinic.RenderDialog=function() inlineRender=(inlineRender or 0)+1 end
            _UtilLogic.NewGuid=function() return 'inline' end
            _GameRequestBridgeFacilityLogic={
                RequestCancelLifecycleJob=function(_,bridge,job,actionId)
                    assert(job=='job-inline' and clinic.Busy and clinic.PendingActionId==actionId)
                    view:OnFacilityPresentationResult({Topic='REQUEST_RESULT',Action='CancelLifecycleJob',
                        PayloadJson={clientActionId=actionId,ok=true,payloadJson={}}})
                end
            }
            inlineRender=0
            clinic:Confirm()
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy and inlineRender==0)
        ''')

    def test_clinic_dispatch_owns_action_before_inline_response_for_every_mutation(self):
        self.h.lua.execute('''
            local view=_FacilityManagementUILogic
            local clinic=_FacilityClinicUILogic
            clinic:Install({
                GetSnapshot=function() return view.Snapshot end,
                GetOpenMode=function() return view.OpenMode end,
                TrackRequest=function(operation,id)
                    view:TrackFacilityRequest(operation,id)
                    view._T.facilityRequests[operation].clinic=true
                end,
                GetHandlers=function() return view.Handlers end,
                GetBridge=function() return view:GetBridge() end,
                Upgrade=function(facility) view:Upgrade(facility) end
            })
            view.ScreenRoot=entity();view.StatusText=entity();view.OpenMode='ALL'
            view.PendingUpgradeId='';view.PendingUpgradeFacility='';view.PendingUpgradeSnapshot=nil
            view.PendingScoutClaimJobId='';view.Snapshot={facilityRules={clinicSlots=5},lifecycle={facilities={clinic=1},jobs={}},characters={},wallet={}}
            view.GetBridge=function() return {} end
            view.RebuildCharacterIds=function() end;view.Render=function() end
            clinic.Show=function(self,path,visible) if path=='FacilityDialog' then clinicVisible=visible end end
            clinic.RenderDialog=function() inlineRender=(inlineRender or 0)+1 end
            clinic.Text=function() end
            -- f45d4c543: the batch path re-renders the picker button through Node(); the native
            -- scene lookup is a display port with no authored control in this fixture.
            _EntityService={GetEntityByPath=function() return nil end}
            clinic.Character=function(self,id) return {characterId=id,injury={severity='HEAVY'}} end
            clinic.Eligible=function() return true end
            _FacilityProgressPresentationLogic.Show=function() end
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,p) return p end
            _UIPresentationEventBusLogic.DecodeObject=function() return {lifecycle={facilities={clinic=2},jobs={}},characters={},wallet={}} end
            _UtilLogic.NewGuid=function() guid=(guid or 0)+1;return 'g'..tostring(guid) end
            _SupportDiagnosticLogic={BeginRequest=function(_,operation,id) return id end}

            function deliver(operation, actionId)
                assert(clinic:OwnsResult(operation,{clientActionId=actionId}),
                    operation..' dispatch reached bridge before clinic owned action id')
                view:OnFacilityPresentationResult({Topic='REQUEST_RESULT',Action=operation,
                    PayloadJson={clientActionId=actionId,ok=true,payloadJson={}}})
            end
            function reset(mode)
                clinic:ClearRequestOwnership();clinic.DialogMode=mode;clinicVisible=true;inlineRender=0
            end

            _GameRequestBridgeFacilityLogic={
                RequestStartLifecycleJob=function(_,bridge,kind,characterId,actionId)
                    assert(kind=='HEAL_HEAVY:1' and characterId=='A');deliver('StartLifecycleJob',actionId)
                end,
                RequestCancelLifecycleJob=function(_,bridge,jobId,actionId)
                    assert(jobId=='job-cancel');deliver('CancelLifecycleJob',actionId)
                end,
                RequestInstantCompleteClinicJob=function(_,bridge,jobId,actionId)
                    assert(jobId=='job-instant');deliver('InstantCompleteClinicJob',actionId)
                end,
                RequestUpgradeLifecycleFacility=function(_,bridge,facility,actionId)
                    assert(facility=='clinic');deliver('UpgradeLifecycleFacility',actionId)
                end,
                RequestClaimLifecycleJob=function(_,bridge,jobId,actionId)
                    assert(jobId=='job-ready');deliver('ClaimLifecycleJob',actionId)
                end,
            }

            reset('SELECT');clinic.SelectedCharacters={'A'};clinic.SelectedCharacter='A';clinic.SelectedSlot=1
            clinic:Confirm()
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy and inlineRender==0)

            reset('CANCEL');clinic.SelectedJob='job-cancel'
            clinic:Confirm()
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy and inlineRender==0)

            reset('INSTANT');clinic.SelectedJob='job-instant'
            clinic:Confirm()
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy and inlineRender==0)

            reset('UPGRADE');clinic.UpgradeFacility='clinic';view.PendingUpgradeId='';view.Snapshot={lifecycle={facilities={clinic=1},jobs={}},characters={},wallet={}}
            clinic:Confirm()
            assert(clinic.DialogMode=='' and not clinicVisible and not clinic.Busy and inlineRender==0)

            reset('');view.Snapshot={lifecycle={}}
            _ClinicSlotPolicyLogic={BuildSlots=function() return {[3]={jobId='job-ready',state='READY',completeAtUtcMs=0}} end}
            clinic:SlotAction(3)
            assert(not clinic.Busy and clinic.PendingActionId=='')
        ''')


if __name__ == '__main__':
    unittest.main()
