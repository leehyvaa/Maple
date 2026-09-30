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
        self.h.load_class("CharacterMetaLogic", only={"DispatchAppearanceResult"})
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
            _UtilLogic={NewGuid=function()state.guid=state.guid+1;return tostring(state.guid)end}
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
        self.h.load_class("CharacterDetailUILogic", only={"ResetSession", "OnUpdate", "RequestAppearanceSnapshot"})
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
        self.h.load_class("MaintenanceAppearanceLayoutLogic", only={"ReceivePreset", "SendPresetSave", "OnUpdate", "RequestPresetSave"})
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

    def test_member_reload_also_blocks_free_preset_save(self):
        self.load_preset_methods()
        self.lua.execute('''
            ready();view._T.appearanceLoading=true
            layout:RequestPresetSave()
            assert(layout.PresetPending==nil and layout.PresetRequestId=='')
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
            view:OnUpdate(8)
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
            layout:OnUpdate(8)
            assert(layout.PresetRequestId=='' and state.layoutRenders>before)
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

    def test_duplicate_confirmation_is_blocked_and_timeout_reuses_receipt(self):
        self.lua.execute('''
            ready();support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx)
            assert(#requests==1 and support:IsPaidBusy())
            local first=requests[1]
            support:RequestAppearanceChange(ctx);support:ConfirmAppearanceChange(ctx);support:SaveAppearance(ctx)
            assert(#requests==1)
            support:OnUpdate(8);assert(support.PendingApply.retryReady)
            state.HairIndex=2
            support:RequestAppearanceChange(ctx)
            assert(#requests==2 and requests[2].action==first.action and requests[2].code==first.code)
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
            assert(#purchases==2 and purchases[2].action==purchaseId)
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
            assert(ctx.StatusText.Text=="ui.character.appearance.preview_retry")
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
