"""Execute authored appearance decisions with controlled RPC, preload and timer completion."""
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments


class AppearanceAsyncRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("CharacterAppearanceSelectionSupportLogic")
        self.h.load_class("CharacterAppearanceRequestRecoveryLogic")
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class("CharacterMetaLogic", only={"DispatchAppearanceResult", "ObserveResult"})
        self.lua = self.h.lua
        self.lua.execute('''
            support=_CharacterAppearanceSelectionSupportLogic
            state={HairIndex=1,FaceIndex=1,CapIndex=0,CoatIndex=1,LongcoatIndex=0,PantsIndex=1,
                GloveIndex=1,ShoesIndex=1,CapeIndex=0,WingIndex=1,BodyIndex=1,EyeAccessoryIndex=0,
                FaceAccessoryIndex=0,EarAccessoryIndex=0,EarIndex=0,OutfitMode="COAT_PANTS",
                serial=0,timer=0,action="",purchase=false,confirm="",tokens=2,guid=0,renders=0}
            character={characterId="C001",appearance={hairIndex=1,outfitIndex=1,hairRuid="SAVED"}}
            snapshot={appearanceTokens=2,dimensionCrystals=10}
            ctx={ScreenRoot={Enable=true},AvatarPreview={Entity={Enable=true}},StatusText={},
                AppearanceConfirmPopup={Enable=false},AppearanceConfirmOwnedText={},AppearanceConfirmMessage={},
                AppearanceConfirmYesButton={Entity={TextGUIRendererComponent={}}},
                AppearanceConfirmNoButton={Entity={TextGUIRendererComponent={}}},
                CurrentCharacter=function()return character end,GetBridge=function()return {} end,
                GetSnapshot=function()snapshot.appearanceTokens=state.tokens;return snapshot end,
                RenderActionLabels=function()state.renders=state.renders+1 end,CodeMessage=function(code)return code end,
                BumpAvatarApplySerial=function()state.serial=state.serial+1 end,
                GetAvatarApplySerial=function()return state.serial end,
                GetAvatarSettleTimerId=function()return state.timer end,SetAvatarSettleTimerId=function(v)state.timer=v end,
                SetAppearancePreviewActionId=function(v)state.action=v end,GetAppearancePreviewActionId=function()return state.action end,
                GetAppearancePurchaseInFlight=function()return state.purchase end,SetAppearancePurchaseInFlight=function(v)state.purchase=v end,
                GetAppearanceConfirmMode=function()return state.confirm end,SetAppearanceConfirmMode=function(v)state.confirm=v end}
            for _,field in ipairs({"HairIndex","FaceIndex","CapIndex","CoatIndex","LongcoatIndex","PantsIndex",
                "GloveIndex","ShoesIndex","CapeIndex","WingIndex","BodyIndex","EyeAccessoryIndex",
                "FaceAccessoryIndex","EarAccessoryIndex","EarIndex","OutfitMode"})do
                local captured=field;ctx["Get"..field]=function()return state[captured]end
                ctx["Set"..field]=function(value)state[captured]=value end
            end
            preloads={};timers={};applies={};requests={};previews={};purchases={}
            _AvatarAppearanceUILogic={IsApplied=function()return false end,
                PreloadAppearance=function(_,appearance,callback)table.insert(preloads,{appearance=appearance,callback=callback})end,
                Apply=function(_,entity,appearance)table.insert(applies,appearance);entity.applied=appearance end}
            _TimerService={SetTimerOnce=function(_,callback)table.insert(timers,callback);return #timers end,ClearTimer=function()end}
            _UIPresentationRuleCatalogLogic={GetNumber=function()return 0.1 end}
            _OperationsPolicyCatalogLogic={GetRules=function()return {UI_APPEARANCE_TIMEOUT_SECONDS=8}end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UIScreenStateLogic={CurrentScreen="APPEARANCE"}
            _UtilLogic={ElapsedSeconds=100,NewGuid=function()state.guid=state.guid+1;return tostring(state.guid)end}
            _GameRequestBridgeCharacterLogic={
                RequestCharacterMetaCustomizeParts=function(_,bridge,id,code,wing,action)
                    table.insert(requests,{id=id,code=code,wing=wing,action=action})end,
                RequestCharacterAppearancePartsPreview=function(_,bridge,id,code,wing,action)
                    table.insert(previews,{code=code,action=action})end}
            _GameRequestBridgeSeasonLogic={RequestPurchaseShopProduct=function(_,bridge,id,count,action)
                table.insert(purchases,{id=id,action=action})end}
            _SupportDiagnosticLogic={BeginRequest=function(_,kind,action)return action end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,json)
                if json=="" then return nil end;return _HttpService:JSONDecode(json)end}
            support:Install("default",ctx)
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function()end}
            function advance(delta)
                _UIRequestWaitLogic:Advance(delta);_CharacterAppearanceRequestRecoveryLogic:OnUpdate(delta);support:OnUpdate(delta)
                if view~=nil and view.OnUpdate~=nil then view:OnUpdate(delta)end
                if layout~=nil then layout:OnUpdate(delta)end
            end
            function reply(requestId,ok,appearance)
                support:ApplyAppearancePreviewResult(ctx,{ok=ok,code=ok and "OK" or "INVALID_SELECTION",
                    payloadJson=_HttpService:JSONEncode({requestId=requestId,appearance=appearance})})
            end
            function ready()
                support:RequestAppearancePreview(ctx)
                reply(state.action,true,{hairRuid="LOOK"})
                preloads[#preloads].callback(true);timers[#timers]()
                assert(support:CanApply(ctx))
            end
        ''')

    def load_detail_reply_handler(self):
        """Keep the authored event body; event delivery and renderer are native presentation ports."""
        self.h.load_class("CharacterDetailUILogic", only={"ResetSession", "OnUpdate", "RequestAppearanceSnapshot",
            "InvalidateMetaVisit", "TrackMetaRequest", "AcceptMetaRequest"})
        source = (TOOLS.parents[1] / "RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua").read_text(encoding="utf-8-sig")
        source = source.replace("handler OnCharacterDetailMetaResult(", "method void OnCharacterDetailMetaResult(")
        name, params, body = next(x for x in method_bodies(source) if x[0] == "OnCharacterDetailMetaResult")
        self.lua.globals()._CharacterDetailUILogic[name] = self.lua.eval(
            "function(self,event)\n" + lower_compound_assignments(body) + "\nend")
        source = source.replace("handler OnLocalizationChanged(", "method void OnLocalizationChanged(")
        name, params, body = next(x for x in method_bodies(source) if x[0] == "OnLocalizationChanged")
        self.lua.globals()._CharacterDetailUILogic[name] = self.lua.eval(
            "function(self,event)\n" + lower_compound_assignments(body) + "\nend")
        self.lua.execute('''
            view=_CharacterDetailUILogic
            view.ScreenRoot=ctx.ScreenRoot;view.StatusText=ctx.StatusText
            view.GetAppearanceContext=function()return ctx end
            view.GetBridge=ctx.GetBridge
            view.CurrentCharacter=ctx.CurrentCharacter
            view.RenderActionLabels=ctx.RenderActionLabels
            view.GetContext=function()return nil end
            ctx.GetAppearanceLoading=function()return view._T.appearanceLoading==true end
            ctx.RequestAppearanceSnapshot=function(reads)view:RequestAppearanceSnapshot(reads);return view.SnapshotRequestId end
            view.ApplyCharacterMetaResult=function(_,action,envelope)
                state.appliedResults=(state.appliedResults or 0)+1 end
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,json,expected)
                if topic~=expected then return nil end
                return _HttpService:JSONDecode(json)end
            function metaReply(action,requestId)
                view:OnCharacterDetailMetaResult({Topic="CHARACTER_META_RESULT",Action=action,
                    PayloadJson=_HttpService:JSONEncode({ok=true,code="OK",
                        payloadJson=_HttpService:JSONEncode({requestId=requestId,characters={character}})})})
            end
            snapshots={}
            _GameRequestBridgeCharacterLogic.RequestCharacterMetaSnapshot=function(_,bridge,id)
                table.insert(snapshots,id)end
        ''')

    def load_preset_methods(self):
        self.h.load_class("MaintenanceAppearanceLayoutLogic", only={"ReceivePreset", "SendPresetSave", "OnUpdate", "RequestPresetSave", "RequestPresetLoad", "OpenPresetConfirm"})
        self.lua.execute('''
            layout=_MaintenanceAppearanceLayoutLogic
            layout.Render=function()state.layoutRenders=(state.layoutRenders or 0)+1 end
            layout.RenderPresets=function()end
            layout.GetOperationsPolicy=function()return {UI_APPEARANCE_TIMEOUT_SECONDS=8}end
            layout.Control=function()return {TextGUIRendererComponent={}}end
            view=_CharacterDetailUILogic or {}
			_CharacterDetailUILogic=view
            view._T=view._T or {};view.TargetCharacterId=''
            view.Snapshot=snapshot;view.StatusText=ctx.StatusText
            view.CurrentCharacter=ctx.CurrentCharacter;view.GetAppearanceContext=function()return ctx end
            view.GetBridge=ctx.GetBridge
            layout.SelectedPreset=function()return nil end
            ctx.GetAppearancePresetBusy=function()return layout.PresetRequestId~="" or layout.PresetConfirmMode~="" end
            _GameRequestBridgeCharacterLogic.RequestSaveAppearancePreset=function()end
        ''')

    def test_cold_render_does_not_expire_a_preview_before_dispatch(self):
        self.lua.execute('''
            ctx.RenderActionLabels=function()support:OnUpdate(20)end
            support:RequestAppearancePreview(ctx)
            assert(#previews==1 and state.action==previews[1].action)
            assert(support.PreviewRequest.requestId==state.action and support.PreviewTimeout==8)
            reply(state.action,true,{hairRuid='LOOK'})
            assert(#preloads==1)
        ''')

    def test_navigation_during_cold_render_cancels_the_unsent_preview(self):
        self.lua.execute('''
            ctx.RenderActionLabels=function()support:InvalidatePreview(ctx)end
            support:RequestAppearancePreview(ctx)
            assert(#previews==0 and support.PreviewRequest==nil and support.PreviewTimeout==0)
        ''')

    def test_member_reload_also_blocks_free_preset_save(self):
        self.load_preset_methods()
        self.lua.execute('''
            ready();view._T.appearanceLoading=true
            layout:RequestPresetSave()
            assert(layout.PresetPending==nil and layout.PresetRequestId=='')
        ''')

    def test_unchanged_preview_cannot_buy_or_spend_but_can_save_a_free_preset(self):
        self.load_preset_methods()
        self.lua.execute('''
            state.tokens=0
            support:RequestAppearancePreview(ctx)
            reply(state.action,true,{hairRuid='SAVED',oneHandRuid='EQUIPMENT_ONLY'})
            preloads[#preloads].callback(true);timers[#timers]()
            assert(support.PreviewReady and not support:CanApply(ctx),'unchanged look authorized payment')
            support:RequestAppearanceChange(ctx);support:SaveAppearance(ctx);support:PurchaseAppearanceToken(ctx)
            assert(#requests==0 and #purchases==0 and not ctx.AppearanceConfirmPopup.Enable)
            layout:RequestPresetSave()
            assert(layout.PresetRequestId~='','free preset save was blocked by the paid no-change guard')
        ''')

    def test_ready_preset_overwrite_must_revalidate_before_payment(self):
        self.load_preset_methods()
        self.lua.execute('''
            support.PresetSourceSlot=1;support.PresetSourceRevision=1;ready()
            local before=#previews
            layout.PresetRequestId='overwrite-ready'
            layout:ReceivePreset({ok=true,payloadJson=_HttpService:JSONEncode({requestId='overwrite-ready',
                slot=1,presets={['1']={revision=2,available=true}}})})
            assert(#previews==before+1 and not support.PreviewReady,'ready preview merely relabeled its revision')
            support:RequestAppearanceChange(ctx);assert(state.confirm=='')
            reply(state.action,true,{hairRuid='REVALIDATED'});preloads[#preloads].callback(true);timers[#timers]()
            assert(support:CanApply(ctx))
        ''')

    def test_late_preset_projection_cannot_replace_newer_account_slots(self):
        self.load_preset_methods()
        self.lua.execute('''
            snapshot.resourceDataVersion=20
            snapshot.appearancePresets={['1']={revision=4,available=true}}
            layout.PresetRequestId='late-preset'
            layout:ReceivePreset({ok=true,payloadJson=_HttpService:JSONEncode({requestId='late-preset',slot=1,
                resourceDataVersion=19,presets={['1']={revision=3,available=true}}})})
            assert(snapshot.appearancePresets['1'].revision==4 and snapshot.resourceDataVersion==20)
            layout.PresetRequestId='new-preset'
            layout:ReceivePreset({ok=true,payloadJson=_HttpService:JSONEncode({requestId='new-preset',slot=1,
                resourceDataVersion=21,presets={['1']={revision=5,available=true}}})})
            assert(snapshot.appearancePresets['1'].revision==5 and snapshot.appearancePresetsVersion==21)
            assert(snapshot.resourceDataVersion==20,'slot-only response advanced an unprojected wallet')
        ''')

    def test_source_revision_update_does_not_replace_current_comparison(self):
        self.lua.execute('''
            support.PresetSourceSlot=1;support.PresetSourceRevision=1
            support:ApplyAvatarPreview(ctx)
            local before=#previews
            support:UpdatePresetRevision(ctx,1,2)
            assert(#previews==before and support.PreviewSource=='SNAPSHOT')
            preloads[#preloads].callback(true);timers[#timers]()
            assert(support.PreviewReady and support.ReadySelectionCode=='' and not support:CanApply(ctx))
            support:UpdatePresetRevision(ctx,1,3)
            assert(#previews==before and support.ReadySelectionCode=='')
        ''')

    def test_category_opens_selected_part_page_without_changing_draft(self):
        self.h.load_class('MaintenanceAppearanceLayoutLogic', only={'SelectCategory','SelectedPartPage','CategoryFields'})
        self.lua.execute('''
            _CharacterDetailUILogic=state
            local layout=_MaintenanceAppearanceLayoutLogic
            layout.Render=function()end
            for _,case in ipairs({{1,'HairIndex',25,3},{2,'FaceIndex',12,1},
                {3,'CapIndex',0,1},{3,'CapIndex',12,2},{11,'BodyIndex',12,1},
                {12,'FaceAccessoryIndex',12,2},{15,'EarIndex',0,1},{16,'HairIndex',200,1}})do
                state[case[2]]=case[3]
                layout:SelectCategory(case[1])
                assert(layout.Page==case[4] and state[case[2]]==case[3])
            end
        ''')

    def test_preset_load_protects_loading_draft_and_current_comparison(self):
        self.load_preset_methods()
        self.lua.execute('''
            character.appearance={hairIndex=1,faceIndex=1,outfitIndex=1,capIndex=0,coatIndex=1,
                longcoatIndex=0,pantsIndex=1,gloveIndex=1,shoesIndex=1,capeIndex=0,outfitMode='COAT_PANTS',
                bodyIndex=1,eyeAccessoryIndex=0,faceAccessoryIndex=0,earAccessoryIndex=0,earIndex=0}
            layout.SelectedPreset=function()return {available=true,appearance={hairIndex=8}}end
            layout.LoadSelectedPreset=function()state.autoLoads=(state.autoLoads or 0)+1 end
            state.HairIndex=2;support:RequestAppearancePreview(ctx)
            assert(not support.PreviewReady)
            layout:RequestPresetLoad()
            assert(layout.PresetConfirmMode=='LOAD' and (state.autoLoads or 0)==0,'loading draft was discarded')
            layout.PresetConfirmMode='';layout.PresetPending=nil
            support:ApplyAvatarPreview(ctx);preloads[#preloads].callback(true);timers[#timers]()
            assert(support.ReadySelectionCode=='')
            layout:RequestPresetLoad()
            assert(layout.PresetConfirmMode=='LOAD' and (state.autoLoads or 0)==0,'comparison hid the unsaved draft')
            layout.PresetConfirmMode='';layout.PresetPending=nil;state.HairIndex=1
            layout:RequestPresetLoad()
            assert(layout.PresetConfirmMode=='' and state.autoLoads==1,'unchanged draft required a discard confirmation')
        ''')

    def test_history_draft_queues_its_preview_until_old_paid_receipt_finishes(self):
        self.load_detail_reply_handler()
        self.h.load_class("UIScreenHistoryExpeditionAdaptersLogic", only={"AppearanceAdapter"})
        self.lua.execute('''
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            view:ResetSession()
            _CharacterDetailUILogic=state
            state.Snapshot={};state.TargetCharacterId=''
            state.GetAppearanceContext=function()return ctx end
            state.CurrentCharacter=ctx.CurrentCharacter
            _MaintenanceAppearanceLayoutLogic={Render=function()end}
            local adapter=_UIScreenHistoryExpeditionAdaptersLogic:AppearanceAdapter()
            assert(adapter.apply({character='C001',category=1,page=1,current=false,selection={HairIndex=4}},
                {beforeData={}}))
            assert(#previews==1)
            support:ReceiveApplyResult(ctx,{ok=true,payloadJson=_HttpService:JSONEncode({requestId=id})})
            assert(#previews==2 and previews[2].code:sub(1,1)=='4','restored draft never reached the preview server')
            reply(state.action,true,{hairRuid='RESTORED'});preloads[#preloads].callback(true);timers[#timers]()
            assert(support:CanApply(ctx))
        ''')

    def test_detached_purchase_updates_wallet_but_not_a_newer_wallet_snapshot(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ctx.GetSnapshot=function()return snapshot end
            snapshot.appearanceTokens=0;snapshot.resourceDataVersion=2
            ready();support:PurchaseAppearanceToken(ctx);local id=support.PendingApply.requestId
            view:ResetSession();ctx.ScreenRoot.Enable=true
            support:ReceivePurchaseResult(ctx,{ok=true,currentVersion=3,clientActionId=id,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1,dimension_crystal=9}}})})
            assert(#requests==0 and snapshot.appearanceTokens==1 and snapshot.dimensionCrystals==9,
                'new visit still offered an unnecessary second token purchase')
            assert(snapshot.resourceDataVersion==3)
            snapshot.appearanceTokens=0;snapshot.resourceDataVersion=7
            ready();support:PurchaseAppearanceToken(ctx);id=support.PendingApply.requestId
            view:ResetSession();snapshot.appearanceTokens=5;snapshot.dimensionCrystals=30;snapshot.resourceDataVersion=9
            support:ReceivePurchaseResult(ctx,{ok=true,currentVersion=8,clientActionId=id,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1,dimension_crystal=9}}})})
            assert(#requests==0 and snapshot.appearanceTokens==5 and snapshot.dimensionCrystals==30
                and snapshot.resourceDataVersion==9)
        ''')

    def test_stale_preset_failure_explains_reload_or_reset(self):
        self.h.load_class('CharacterPersonalityDisplaySupportLogic',only={'CodeMessage'})
        self.lua.execute('''
            assert(_CharacterPersonalityDisplaySupportLogic:CodeMessage('PRESET_CHANGED')
                =='ui.character.appearance.preset_changed')
        ''')

    def test_queued_preview_is_canceled_on_visit_or_member_change(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            state.HairIndex=5;support:RequestAppearancePreview(ctx)
            assert(support.DeferredPreview~=nil and #previews==1)
            view:ResetSession()
            support:ReceiveApplyResult(ctx,{ok=true,payloadJson=_HttpService:JSONEncode({requestId=id})})
            assert(support.DeferredPreview==nil and #previews==1)
            ready();support:SaveAppearance(ctx);id=requests[2].action
            state.HairIndex=6;support:RequestAppearancePreview(ctx)
            character.characterId='C002'
            support:ReceiveApplyResult(ctx,{ok=true,payloadJson=_HttpService:JSONEncode({requestId=id})})
            assert(support.DeferredPreview==nil and #previews==2)
        ''')

    def test_failed_old_purchase_also_resumes_restored_draft(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            state.tokens=0;ready();support:PurchaseAppearanceToken(ctx)
            local id=support.PendingApply.requestId
            view:ResetSession();state.HairIndex=5;support:RequestAppearancePreview(ctx)
            assert(support.DeferredPreview~=nil)
            support:ReceivePurchaseResult(ctx,{ok=false,code='SHOP_PRODUCT_INVALID',clientActionId=id,payloadJson=''})
            assert(not support:IsPaidBusy() and #previews==2 and previews[2].code:sub(1,1)=='5')
            assert(#requests==0)
        ''')

    def test_committed_apply_with_failed_projection_reads_once_without_replaying_receipt(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            local accepted=support:ReceiveApplyResult(ctx,{ok=false,code='LOAD_NOT_READY',
                payloadJson=_HttpService:JSONEncode({requestId=id,operationApplied=true})})
            assert(not accepted and support:IsPaidBusy() and support.PendingApply.operationApplied,
                'committed operation was forgotten after its snapshot failed')
            assert(not support:ReceiveApplyResult(ctx,{ok=false,code='CHARACTER_BUSY',
                payloadJson=_HttpService:JSONEncode({requestId=id})}))
            assert(support:IsPaidBusy() and support.PendingApply.operationApplied==true)
            support:RequestAppearanceChange(ctx);advance(2)
            assert(#requests==1 and #snapshots==1 and support.PendingApply.requestId==id,
                'known completion retried its paid command instead of its projection')
            metaReply('Snapshot',snapshots[1])
            assert(not support:IsPaidBusy())
        ''')

    def bind_detail_methods(self, *names):
        """Replace fixture presentation stubs with exact authored bodies for integration checks."""
        source = (TOOLS.parents[1] / 'RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua').read_text(encoding='utf-8-sig')
        for name, params, body in method_bodies(source):
            if name in names:
                arguments = ','.join(p.strip().split()[-1] for p in params.split(',') if p.strip())
                self.lua.globals()._CharacterDetailUILogic[name] = self.lua.eval(
                    'function(self' + (',' + arguments if arguments else '') + ')\n'
                    + lower_compound_assignments(body) + '\nend')

    def test_missing_appearance_target_never_falls_back_to_another_member(self):
        self.load_detail_reply_handler()
        self.bind_detail_methods('ApplyCharacterMetaResult','CurrentCharacter','CareerRecords')
        self.lua.execute('''
            view.Snapshot=snapshot;view.AppearanceCharacterId='C002';view.TargetCharacterId='C002'
            ctx.CurrentCharacter=function()return view:CurrentCharacter()end
            view.RenameInput={};view.Render=function()end;view.CodeMessage=function(_,code)return code end
            view:ApplyCharacterMetaResult('Snapshot',{ok=true,payloadJson=_HttpService:JSONEncode({
                characters={character},retiredCareers={},characterDataVersion=1})})
            assert(view.TargetCharacterId=='' and view:CurrentCharacter()==nil,
                'missing member silently selected another member')
            assert(view.StatusText.Text=='CHARACTER_NOT_FOUND')
            view.AppearanceCharacterId='C001';view.SelectedIndex=99
            assert(view:CurrentCharacter().characterId=='C001')
            view.Snapshot.characters={{characterId='C003'},character}
            assert(view:CurrentCharacter().characterId=='C001' and view.SelectedIndex==2)
        ''')

    def test_confirmed_completion_after_navigation_preserves_restored_draft_without_old_refresh(self):
        self.load_detail_reply_handler()
        self.bind_detail_methods('ApplyCharacterMetaResult')
        self.lua.execute('''
            view.Snapshot=snapshot;view.RenameInput={};view.CodeMessage=function(_,code)return code end
            view.CareerRecords=function()return {character}end
            view.Render=function()support:ApplyAvatarPreview(ctx)end
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            support:ReceiveApplyResult(ctx,{ok=false,code='LOAD_NOT_READY',
                payloadJson=_HttpService:JSONEncode({requestId=id,operationApplied=true})})
            view:ResetSession();state.HairIndex=4
            support:RequestAppearancePreview(ctx)
            assert(support.DeferredPreview~=nil)
            support:RequestAppearanceChange(ctx);advance(2)
            assert(#requests==1 and #snapshots==0)
            assert(not support:IsPaidBusy() and state.HairIndex==4,'projection reset restored draft')
            assert(#previews==2 and previews[2].code:sub(1,1)=='4','restored draft was not resumed')
        ''')

    def test_stale_correlated_snapshot_keeps_the_read_recoverable(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            view.Snapshot={characterDataVersion=5}
            view:RequestAppearanceSnapshot();local id=view.SnapshotRequestId
            metaReply('Snapshot',id)
            assert(view.SnapshotRequestId==id and view._T.appearanceLoading,
                'obsolete response consumed the current read without refreshing data')
            assert((state.appliedResults or 0)==0)
            advance(10)
            assert(view.SnapshotRetryReady and view.SnapshotRequestId=='')
        ''')

    def test_confirmed_old_visit_preserves_hidden_current_comparison_without_forcing_snapshot(self):
        self.load_detail_reply_handler()
        self.bind_detail_methods('ApplyCharacterMetaResult')
        self.lua.execute('''
            view.Snapshot=snapshot;view.RenameInput={};view.CareerRecords=function()return {character}end
            view.Render=function()support:ApplyAvatarPreview(ctx)end
            view.GetContext=function(_,key)
                if key=='appearanceLayout' then return {IsCurrentPreview=function()return true end,
                    HandleResult=function()end} end
            end
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            support:ReceiveApplyResult(ctx,{ok=false,code='LOAD_NOT_READY',
                payloadJson=_HttpService:JSONEncode({requestId=id,operationApplied=true})})
            view:ResetSession();state.HairIndex=4
            support:ApplyAvatarPreview(ctx);preloads[#preloads].callback(true);timers[#timers]()
            assert(support.ReadySelectionCode=='' and support.DeferredPreview==nil)
            local before=#preloads
            support:RequestAppearanceChange(ctx);advance(2)
            assert(not support:IsPaidBusy() and state.HairIndex==4,'comparison hid a draft that refresh discarded')
            assert(#preloads==before and #snapshots==0,'old completion refreshed the new comparison')
            preloads[#preloads].callback(true);timers[#timers]()
            assert(support.ReadySelectionCode=='' and not support:CanApply(ctx))
            support:RequestAppearancePreview(ctx)
            assert(previews[#previews].code:sub(1,1)=='4' and #requests==1)
            reply(state.action,true,{hairRuid='LOOK4'});preloads[#preloads].callback(true);timers[#timers]()
            support:SaveAppearance(ctx);local attached=requests[2].action
            support:ReceiveApplyResult(ctx,{ok=false,code='LOAD_NOT_READY',
                payloadJson=_HttpService:JSONEncode({requestId=attached,operationApplied=true})})
            support:RequestAppearanceChange(ctx);advance(2);metaReply('Snapshot',snapshots[1])
            assert(state.HairIndex==1,'ordinary completion did not reset its own submitted draft')
        ''')

    def test_history_restores_wing_identity_after_catalog_reordering(self):
        self.h.load_class('UIScreenHistoryExpeditionAdaptersLogic',only={'AppearanceAdapter'})
        self.lua.execute('''
            local wings={{id='NONE'},{id='WING_A'}}
            snapshot.appearanceOptions={wingCosmetics=wings}
            state.WingIndex=2;state.TargetCharacterId='';state.Snapshot=snapshot
            state.CurrentCharacter=ctx.CurrentCharacter;state.GetAppearanceContext=function()return ctx end
            _CharacterDetailUILogic=state
            _MaintenanceAppearanceLayoutLogic={Category=10,CategoryGroup=3,Page=1,CurrentPreview=false,
                PresetSlot=1,Render=function()end}
            local adapter=_UIScreenHistoryExpeditionAdaptersLogic:AppearanceAdapter()
            local saved=adapter.capture()
            snapshot.appearanceOptions.wingCosmetics={{id='NONE'},{id='WING_B'},{id='WING_A'}}
            assert(adapter.apply(saved,{beforeData={}}))
            assert(state.WingIndex==3 and support:CurrentWingCosmeticId(ctx)=='WING_A','restored another wing by its old index')
            snapshot.appearanceOptions.wingCosmetics={{id='NONE'},{id='WING_B'}}
            assert(adapter.apply(saved,{beforeData={}}))
            assert(state.WingIndex==1 and support:CurrentWingCosmeticId(ctx)=='NONE','unowned wing fell back to another owned wing')
        ''')

    def test_history_does_not_restore_edits_onto_a_missing_or_different_member(self):
        self.h.load_class('UIScreenHistoryExpeditionAdaptersLogic',only={'AppearanceAdapter'})
        self.lua.execute('''
            local member=nil
            _CharacterDetailUILogic={Snapshot={},TargetCharacterId='',HairIndex=1,
                CurrentCharacter=function()return member end}
            _MaintenanceAppearanceLayoutLogic={Render=function()error('rendered foreign draft')end}
            local adapter=_UIScreenHistoryExpeditionAdaptersLogic:AppearanceAdapter()
            local saved={character='C001',selection={HairIndex=4},category=1,page=1,current=false}
            assert(adapter.apply(saved,{beforeData={}}))
            assert(_CharacterDetailUILogic.HairIndex==1)
            member={characterId='C002'}
            assert(adapter.apply(saved,{beforeData={}}))
            assert(_CharacterDetailUILogic.HairIndex==1 and #previews==0)
        ''')

    def test_uncertain_apply_keeps_original_identity_without_retransmitting(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            support:OnUpdate(8);support:RequestAppearanceChange(ctx)
            assert(#requests==1 and requests[1].action==id)
            for _,code in ipairs({'SAVE_FAILED','ATOMIC_COMMIT_UNCERTAIN','WRITE_UNCONFIRMED','REQUEST_EXCEPTION'})do
                assert(not support:ReceiveApplyResult(ctx,{ok=false,code=code,
                    payloadJson=_HttpService:JSONEncode({requestId=id,operationApplied=false})}))
                assert(support:IsPaidBusy() and support.PendingApply.requestId==id,'forgot receipt after '..code)
            end
            assert(not support:ReceiveApplyResult(ctx,{ok=true,payloadJson=_HttpService:JSONEncode({requestId=id})}))
            advance(2);metaReply('Snapshot',snapshots[1]);assert(not support:IsPaidBusy())
        ''')

    def test_transient_purchase_rejection_retains_original_purchase_id(self):
        self.lua.execute('''
            state.tokens=0;ready();support:PurchaseAppearanceToken(ctx)
            local id=support.PendingApply.requestId
            support:OnUpdate(8);support:RequestAppearanceChange(ctx)
            support:ReceivePurchaseResult(ctx,{ok=false,code='SAVE_FAILED',clientActionId=id,payloadJson=''})
            assert(support:IsPaidBusy() and support.PendingApply.requestId==id,'forgot an in-flight purchase')
            support:RequestAppearanceChange(ctx)
            assert(#purchases==1 and purchases[1].action==id)
            support:ReceivePurchaseResult(ctx,{ok=true,clientActionId=id,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1}}})})
            assert(#requests==1 and support.PendingApply.phase=='APPLY')
        ''')

    def test_delayed_roster_snapshot_preserves_newer_wallet_projection(self):
        self.h.load_class('CharacterDetailUILogic',only={'ApplyCharacterMetaResult'})
        self.lua.execute('''
            local view=_CharacterDetailUILogic
            snapshot.resourceDataVersion=9;snapshot.appearanceTokens=3;snapshot.dimensionCrystals=25
            snapshot.appearancePresetsVersion=11;snapshot.appearancePresets={['1']={revision=5}}
            view.Snapshot=snapshot;view.TargetCharacterId='';view.SelectedIndex=1
            view.RenameInput={};view.StatusText={};view.CareerRecords=function()return {character}end
            view.GetAppearanceContext=function()return ctx end
            view.Render=function()end
            support.ResetAppearanceSelection=function()end
            view:ApplyCharacterMetaResult('Snapshot',{ok=true,payloadJson=_HttpService:JSONEncode({
                characters={character},resourceDataVersion=8,appearanceTokens=0,dimensionCrystals=24,
                appearancePresets={['1']={revision=3}}})})
            assert(view.Snapshot.appearanceTokens==3 and view.Snapshot.dimensionCrystals==25
                and view.Snapshot.resourceDataVersion==9,'older roster read rolled back wallet')
            assert(view.Snapshot.appearancePresets['1'].revision==5 and view.Snapshot.appearancePresetsVersion==11)
            view:ApplyCharacterMetaResult('Snapshot',{ok=true,payloadJson=_HttpService:JSONEncode({
                characters={character},resourceDataVersion=10,appearanceTokens=2,dimensionCrystals=26})})
            assert(view.Snapshot.appearanceTokens==2 and view.Snapshot.dimensionCrystals==26
                and view.Snapshot.resourceDataVersion==10)
            assert(view.Snapshot.appearancePresets['1'].revision==5,'newer wallet still predated the preset write')
            view:ApplyCharacterMetaResult('Snapshot',{ok=true,payloadJson=_HttpService:JSONEncode({
                characters={character},resourceDataVersion=12,appearancePresets={['1']={revision=6}}})})
            assert(view.Snapshot.appearancePresets['1'].revision==6,'fresh roster could not update presets')
        ''')

    def test_locale_refresh_preserves_ready_draft_and_preview(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ready();local code=support.ReadySelectionCode
            view.Render=function()support:ApplyAvatarPreview(ctx)end
            local before=state.renders
            view:OnLocalizationChanged({Topic='LOCALIZATION',Action='LOCALE_CHANGED'})
            assert(support.PreviewReady and support.ReadySelectionCode==code and #preloads==1)
            assert(state.renders>before)
        ''')

    def test_auth_failures_preserve_snapshot_preset_and_paid_request_identity(self):
        self.h.load_class("GameRequestBridgeSupportLogic", only={"DispatchMetaMutation"})
        self.lua.execute('''
            local bridgeSupport=_GameRequestBridgeSupportLogic
            bridgeSupport.AuthorizeMutation=function()return 'NOT_OWNER'end
            _CharacterMetaLogic.ReceiveMetaResult=function(_,operation,ok,code,json,user)
                state.authReply={operation=operation,ok=ok,code=code,payload=_HttpService:JSONDecode(json)}end
            for _,operation in ipairs({'Customize','Snapshot','SaveAppearancePreset'})do
                bridgeSupport:DispatchMetaMutation({},operation,'owner','correlated-failure',function()error('unauthorized invoke')end)
                assert(state.authReply.operation==operation and state.authReply.ok==false)
                assert(state.authReply.payload.requestId=='correlated-failure')
            end
        ''')

    def test_leaving_and_reentering_same_member_never_auto_applies_old_purchase(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            state.tokens=0;ready();support:PurchaseAppearanceToken(ctx)
            local id=support.PendingApply.requestId
            view:ResetSession();ctx.ScreenRoot.Enable=false;ctx.ScreenRoot.Enable=true
            support:ApplyAvatarPreview(ctx);preloads[#preloads].callback(true);timers[#timers]()
            local before=state.renders
            support:ReceivePurchaseResult(ctx,{ok=true,clientActionId=id,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1}}})})
            assert(#requests==0,'a canceled visit applied its old purchase after reentry')
            assert(not support:IsPaidBusy() and state.renders>before,'the new visit stayed locked')
        ''')

    def test_late_apply_reply_cannot_reset_same_member_new_visit_or_leave_foreign_visit_locked(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            view:ResetSession();ctx.ScreenRoot.Enable=false;ctx.ScreenRoot.Enable=true
            local before=state.renders
            metaReply('Customize',id)
            assert((state.appliedResults or 0)==0,'old apply response reset a new visit')
            assert(not support:IsPaidBusy() and state.renders>before)
            ready();support:SaveAppearance(ctx);id=requests[2].action
            view:ResetSession();character.characterId='C002'
            before=state.renders;metaReply('Customize',id)
            assert(not support:IsPaidBusy() and state.renders>before,'other member stayed disabled')
        ''')

    def test_old_snapshot_cannot_consume_new_visit_loading_slot(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            view.SnapshotRequestId='latest-snapshot';view._T.appearanceLoading=true
            view:TrackMetaRequest('Snapshot','latest-snapshot','APPEARANCE','C001')
            metaReply('Snapshot','old-snapshot')
            assert((state.appliedResults or 0)==0 and view._T.appearanceLoading)
            metaReply('Snapshot','latest-snapshot')
            assert(state.appliedResults==1 and not view._T.appearanceLoading)
        ''')

    def test_snapshot_timeout_keeps_previous_member_locked_and_retries_fresh_read(self):
        self.load_detail_reply_handler()
        self.lua.execute('''
            ready();view.TargetCharacterId='C002'
            view:RequestAppearanceSnapshot();local old=view.SnapshotRequestId
            support:SaveAppearance(ctx);assert(#requests==0)
            support:RequestAppearancePreview(ctx);assert(not support.PreviewReady)
            advance(10)
            assert(view.SnapshotRetryReady and view.SnapshotRequestId=='' and view._T.appearanceLoading)
            metaReply('Snapshot',old);assert((state.appliedResults or 0)==0)
            view:RequestAppearanceSnapshot();assert(#snapshots==2 and snapshots[2]~=old)
            metaReply('Snapshot',snapshots[2]);assert(state.appliedResults==1 and not view._T.appearanceLoading)
        ''')

    def test_preset_write_blocks_paid_change_and_refreshes_controls_after_timeout(self):
        self.load_preset_methods()
        self.lua.execute('''
            ready()
            layout.PresetPending={characterId=character.characterId,slot=1,expectedRevision=0,
                selectionCode=support.ReadySelectionCode,wingCosmeticId='NONE',useCurrent=false}
            layout:SendPresetSave()
            support:RequestAppearanceChange(ctx)
            assert(state.confirm=='','paid confirmation was allowed during a preset write')
            assert((state.layoutRenders or 0)>0,'save controls were not disabled')
            local before=state.layoutRenders
            advance(10)
            assert(layout.PresetRequestId~='' and state.layoutRenders>before)
        ''')

    def test_preset_revision_change_revalidates_inflight_draft(self):
        self.load_preset_methods()
        self.lua.execute('''
            support.PresetSourceSlot=1;support.PresetSourceRevision=1;ready()
            state.HairIndex=2;support:RequestAppearancePreview(ctx)
            reply(state.action,true,{hairRuid='B'})
            local oldPreload=preloads[#preloads]
            layout.PresetRequestId='save-preset'
            layout:ReceivePreset({ok=true,payloadJson=_HttpService:JSONEncode({requestId='save-preset',
                slot=1,presets={['1']={revision=2}}})})
            oldPreload.callback(true)
            assert(previews[#previews].code:sub(-4)=='|1|2','draft kept the overwritten preset revision')
            assert(not support.PreviewReady)
            reply(state.action,true,{hairRuid='B2'});preloads[#preloads].callback(true);timers[#timers]()
            assert(support:CanApply(ctx))
        ''')

    def test_known_preset_conflict_blocks_payment_and_old_preload(self):
        for stage in ('READY', 'LOADING'):
            with self.subTest(stage=stage):
                if stage == 'LOADING':
                    self.setUp()
                self.load_preset_methods()
                self.lua.globals().conflictStage = stage
                self.lua.execute('''
                    state.tokens=0;support.PresetSourceSlot=1;support.PresetSourceRevision=1;ready()
                    layout.PresetPending={slot=1,expectedRevision=1,characterId=character.characterId,
                        selectionCode=support.ReadySelectionCode,wingCosmeticId='NONE',useCurrent=false}
                    layout:SendPresetSave();local id=layout.PresetRequestId
                    local oldPreload=nil
                    if conflictStage=='LOADING' then
                        state.HairIndex=2;support:RequestAppearancePreview(ctx)
                        reply(state.action,true,{hairRuid='LOADING'});oldPreload=preloads[#preloads]
                    end
                    local hair=state.HairIndex;local before=#applies
                    layout:ReceivePreset({ok=false,code='PRESET_CHANGED',payloadJson=_HttpService:JSONEncode({
                        requestId=id,slot=1,presets={['1']={revision=2,available=true}}})})
                    assert(not support.PreviewReady and not support:CanApply(ctx),'known stale preset still authorized payment')
                    if oldPreload~=nil then oldPreload.callback(true);assert(#applies==before)end
                    support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx)
                    assert(#purchases==0 and #requests==0 and state.HairIndex==hair)
                    assert(ctx.StatusText.Text=='ui.character.appearance.preset_changed')
                ''')

    def test_other_slot_acknowledgement_checks_the_current_source(self):
        for source in ('CHANGED', 'UNAVAILABLE', 'MISSING', 'UNCHANGED', 'NO_SOURCE'):
            with self.subTest(source=source):
                if source != 'CHANGED':
                    self.setUp()
                self.load_preset_methods()
                self.lua.globals().sourceState=source
                self.lua.execute('''
                    support.PresetSourceSlot=sourceState=='NO_SOURCE' and 0 or 1
                    support.PresetSourceRevision=1;ready()
                    layout.PresetPending={slot=2,expectedRevision=0,characterId=character.characterId,
                        selectionCode=support.ReadySelectionCode,wingCosmeticId='NONE',useCurrent=false}
                    layout:SendPresetSave()
                    local projected={['2']={revision=1,available=true}}
                    if sourceState~='MISSING' then projected['1']={revision=sourceState=='CHANGED' and 2 or 1,
                        available=sourceState~='UNAVAILABLE'}end
                    layout:ReceivePreset({ok=true,code='OK',payloadJson=_HttpService:JSONEncode({
                        requestId=layout.PresetRequestId,slot=2,presets=projected})})
                    local valid=sourceState=='UNCHANGED' or sourceState=='NO_SOURCE'
                    assert(support:CanApply(ctx)==valid,'source validity did not match the latest account slots')
                    if not valid then assert(ctx.StatusText.Text=='ui.character.appearance.preset_changed')end
                ''')

    def test_source_preset_save_timeout_requires_a_fresh_preview(self):
        self.load_preset_methods()
        self.lua.execute('''
            support.PresetSourceSlot=1;support.PresetSourceRevision=1;ready()
            layout.PresetPending={slot=1,expectedRevision=1,characterId=character.characterId,
                selectionCode=support.ReadySelectionCode,wingCosmeticId='NONE',useCurrent=false}
            layout:SendPresetSave();advance(10)
            assert(layout.PresetRequestId~='' and not support.PreviewReady and not support:CanApply(ctx),
                'uncertain source overwrite still authorized a token purchase')
            support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx)
            assert(#purchases==0 and #requests==0)
            layout:ReceivePreset({ok=true,payloadJson=_HttpService:JSONEncode({requestId=layout.PresetRequestId})})
            support:RequestAppearancePreview(ctx)
            reply(state.action,true,{hairRuid='REVALIDATED'})
            preloads[#preloads].callback(true);timers[#timers]()
            assert(support:CanApply(ctx),'unchanged source did not recover after a fresh validation')
        ''')

    def test_new_selection_cancels_old_preload_and_settle_callbacks(self):
        self.lua.execute('''
            state.HairIndex=2;support:RequestAppearancePreview(ctx)
            reply(state.action,true,{hairRuid="A"})
            state.HairIndex=3;support:RequestAppearancePreview(ctx)
            preloads[1].callback(true)
            assert(#applies==0 and not support.PreviewReady)
            reply(state.action,true,{hairRuid="B"});preloads[2].callback(true)
            state.HairIndex=4;support:RequestAppearancePreview(ctx)
            timers[1]()
            assert(not support.PreviewReady)
            support:SaveAppearance(ctx);assert(#requests==0)
            reply(state.action,true,{hairRuid="C"});preloads[3].callback(true);timers[2]()
            assert(support:CanApply(ctx) and support.ReadySelectionCode:sub(1,1)=="4")
        ''')

    def test_confirmation_and_loading_cannot_purchase_or_apply_unseen_draft(self):
        self.lua.execute('''
            state.tokens=0
            support:OpenAppearanceConfirm(ctx,"BUY");support:PurchaseAppearanceToken(ctx)
            support:SaveAppearance(ctx)
            assert(#purchases==0 and #requests==0)
            ready();support:OpenAppearanceConfirm(ctx,"BUY")
            state.HairIndex=2
            support:ConfirmAppearanceChange(ctx)
            assert(#purchases==0 and state.confirm=="")
            support:ApplyAvatarPreview(ctx);preloads[#preloads].callback(true);timers[#timers]()
            assert(support.PreviewReady and not support:CanApply(ctx))
        ''')

    def test_duplicate_confirmation_and_timeout_cannot_replay_receipt(self):
        self.lua.execute('''
            ready();support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx)
            assert(#requests==1 and support:IsPaidBusy())
            local first=requests[1]
            support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx);support:SaveAppearance(ctx)
            assert(#requests==1)
            support:OnUpdate(8);assert(support.PendingApply.sentId==first.action)
            state.HairIndex=2
            support:RequestAppearanceChange(ctx)
            assert(#requests==1 and requests[1].action==first.action and requests[1].code==first.code)
            local wrong={ok=true,payloadJson=_HttpService:JSONEncode({requestId="unrelated"})}
            assert(not support:ReceiveApplyResult(ctx,wrong) and support:IsPaidBusy())
            local result={ok=true,payloadJson=_HttpService:JSONEncode({requestId=first.action})}
            assert(support:ReceiveApplyResult(ctx,result) and not support:IsPaidBusy())
            assert(not support:ReceiveApplyResult(ctx,result))
        ''')

    def test_purchase_response_matches_identity_and_applies_frozen_payload_once(self):
        self.lua.execute('''
            state.tokens=0;ready();support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx)
            assert(#purchases==1 and state.purchase)
            local first=support.PendingApply.selectionCode
            local purchaseId=support.PendingApply.requestId
            support:ReceivePurchaseResult(ctx,{ok=true,clientActionId="other",payloadJson="{}"})
            assert(#requests==0 and state.purchase)
            support:OnUpdate(8);support:RequestAppearanceChange(ctx)
            assert(#purchases==1 and purchases[1].action==purchaseId)
            state.HairIndex=3
            local result={ok=true,clientActionId=purchaseId,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1,dimension_crystal=9}}})}
            support:ReceivePurchaseResult(ctx,result)
            assert(#requests==1 and requests[1].code==first and not state.purchase)
            support:ReceivePurchaseResult(ctx,result);assert(#requests==1)
        ''')

    def test_preview_timeout_allows_retry_and_drops_old_success_or_failure(self):
        self.lua.execute('''
            support:RequestAppearancePreview(ctx);local old=state.action
            support:OnUpdate(8)
            assert(state.action=="" and not support.PreviewReady and support.PreviewTimeout==0)
            assert(ctx.StatusText.Text=="ui.support.domain_unavailable")
            support:RequestAppearancePreview(ctx);local latest=state.action
            reply(old,true,{hairRuid="STALE"});reply(old,false,nil)
            assert(state.action==latest and #preloads==0)
            reply(latest,true,{hairRuid="RECOVERED"});preloads[1].callback(true);timers[1]()
            assert(support:CanApply(ctx))
        ''')

    def test_closed_visit_invalidates_preload_but_retains_pending_paid_identity(self):
        self.lua.execute('''
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            support:InvalidatePreview(ctx);ctx.ScreenRoot.Enable=false
            assert(support:IsPaidBusy())
            timers[1]();assert(not support.PreviewReady)
            assert(support:ReceiveApplyResult(ctx,{ok=false,payloadJson=_HttpService:JSONEncode({requestId=id})}))
            assert(not support:IsPaidBusy())
            ctx.ScreenRoot.Enable=true;state.tokens=0;ready();support:PurchaseAppearanceToken(ctx)
            id=support.PendingApply.requestId
            ctx.ScreenRoot.Enable=false;support:InvalidatePreview(ctx)
            support:ReceivePurchaseResult(ctx,{ok=true,clientActionId=id,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1}}})})
            assert(#requests==1 and not support:IsPaidBusy())
        ''')

    def test_preview_asset_failure_and_hung_preload_leave_no_paid_route(self):
        self.lua.execute('''
            support:RequestAppearancePreview(ctx);reply(state.action,true,{hairRuid="FAIL"})
            preloads[1].callback(false)
            assert(not support:CanApply(ctx) and support.PreviewTimeout==0)
            support:RequestAppearanceChange(ctx);assert(state.confirm=="")
            support:RequestAppearancePreview(ctx);reply(state.action,true,{hairRuid="HUNG"})
            support:OnUpdate(8);preloads[2].callback(true)
            assert(#applies==0 and not support.PreviewReady)
        ''')

    def test_result_channel_round_trips_identity_for_snapshot_and_empty_failure(self):
        self.lua.execute('''
            local channel=_CharacterMetaLogic
            channel.ReceiveMetaResult=function(_,operation,ok,code,json,user)
                response={operation=operation,ok=ok,code=code,payload=_HttpService:JSONDecode(json),user=user}end
            channel:DispatchAppearanceResult({operation="Customize",ok=true,code="OK",
                payloadJson=_HttpService:JSONEncode({characters={{characterId="C001"}}})},"paid-id","owner")
            assert(response.ok and response.payload.requestId=="paid-id" and #response.payload.characters==1)
            channel:DispatchAppearanceResult({operation="PreviewAppearance",ok=false,code="INVALID_SELECTION",payloadJson=""},"preview-id","owner")
            assert(not response.ok and response.operation=="PreviewAppearance" and response.payload.requestId=="preview-id")
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
