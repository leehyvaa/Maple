"""Actual appearance request owners with controlled native RPC/UI/asset ports; no Maker claim."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import appearance_async_regression as fixture
from ui_request_ownership_regression import load_authored_handler

class AppearanceRequestWaitTests(unittest.TestCase):
    def setUp(self):
        fixture.AppearanceAsyncRegression.setUp(self)
        self.load_detail_reply_handler=lambda:fixture.AppearanceAsyncRegression.load_detail_reply_handler(self)
        self.load_preset_methods=lambda:fixture.AppearanceAsyncRegression.load_preset_methods(self)
        for name in ('OnObserved','OnWriteConfirmed'):
            load_authored_handler(self.h,'CharacterAppearanceRequestRecoveryLogic',name)
        self.lua.execute("""
            recovery=_CharacterAppearanceRequestRecoveryLogic;proofs={};enabled=true
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return enabled end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                proofs[#proofs+1]={op=op,id=id,q=q}end}
            function step(delta)
                _UIRequestWaitLogic:Advance(delta);recovery:OnUpdate(delta);support:OnUpdate(delta)
                if view~=nil and view.OnUpdate~=nil then view:OnUpdate(delta) end
                if layout~=nil then layout:OnUpdate(delta) end
            end
            function proof(known,ok)
                local row=proofs[#proofs]
                recovery:OnObserved({Operation=row.op,RequestId=row.id,QueryId=row.q,Known=known,Ok=ok})
            end
        """)

    def test_apply_silence_releases_confirmation_but_never_replays_frozen_draft(self):
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);local p=support.PendingApply
            step(2);assert(not ctx.AppearanceConfirmPopup.Enable and not state.purchase)
            state.HairIndex=5;support:RequestAppearanceChange(ctx);support:SendPendingApply(ctx)
            step(2);step(30);assert(#requests==1 and #proofs==1 and proofs[1].id==p.requestId)
            proof(false,false);assert(support.PendingApply==p and p.selectionCode==requests[1].code)
        """)

    def test_exact_apply_proof_requests_one_snapshot_and_preserves_original_until_it_arrives(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);local p=support.PendingApply
            step(2);step(2);proof(true,true);step(2)
            assert(#requests==1 and #snapshots==1 and p.operationApplied and p.refreshRequestId==snapshots[1])
            support:ReceiveApplySnapshot(ctx,{ok=true,payloadJson=_HttpService:JSONEncode({requestId='foreign'})})
            assert(support.PendingApply==p)
            metaReply('Snapshot',snapshots[1]);assert(support.PendingApply==nil)
            step(30);assert(#snapshots==1)
        """)

    def test_paid_proof_after_navigation_cannot_apply_or_open_previous_character(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            state.tokens=0;ready();support:PurchaseAppearanceToken(ctx);local id=purchases[1].action
            view:ResetSession();ctx.ScreenRoot.Enable=false;character.characterId='C002'
            step(2);step(2);assert(proofs[1].id==id);proof(true,true)
            assert(support.PendingApply==nil and #requests==0 and not ctx.ScreenRoot.Enable and #snapshots==0)
        """)

    def test_purchase_proof_advances_preallocated_apply_once_without_repricing_or_new_purchase(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            state.tokens=0;ready();support:PurchaseAppearanceToken(ctx);local p=support.PendingApply
            local applyId=p.applyId;local frozen=p.selectionCode
            step(2);step(2);state.HairIndex=4;proof(true,true)
            assert(#purchases==1 and #requests==1 and requests[1].action==applyId and requests[1].code==frozen)
            proof(true,true);support:SendPendingApply(ctx);assert(#requests==1 and #purchases==1)
        """)

    def test_off_keeps_ui_expiry_and_on_resumes_only_the_original_observation(self):
        self.lua.execute("""
            enabled=false;ready();support:SaveAppearance(ctx);local id=requests[1].action
            step(30);assert(#proofs==0 and support.PendingApply.requestId==id)
            enabled=true;step(1);step(2);assert(#proofs==1 and proofs[1].id==id and #requests==1)
        """)

    def test_snapshot_loss_is_bounded_and_old_member_reply_never_replaces_current_owner(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            view.TargetCharacterId='C002';view:RequestAppearanceSnapshot();local old=snapshots[1]
            step(2);step(2);metaReply('Snapshot',old);assert((state.appliedResults or 0)==0)
            for i=1,10 do step(10);step(2) end
            assert(#snapshots==3 and view.SnapshotRequestId=='' and view.SnapshotRetryReady)
            assert(view._T.appearanceLoading,'old member became actionable as a default')
        """)

    def test_preview_loss_keeps_exact_selection_and_two_read_budget(self):
        self.lua.execute("""
            support:RequestAppearancePreview(ctx);local old=state.action;local code=previews[1].code
            for i=1,10 do step(10);step(2) end
            assert(#previews==3 and previews[3].code==code and not support.PreviewReady)
            reply(old,true,{hairRuid='STALE'});assert(#preloads==0 and #requests==0 and #purchases==0)
        """)

    def test_preset_unknown_preserves_slot_and_new_visit_cannot_replace_or_replay_write(self):
        self.load_detail_reply_handler();self.load_preset_methods()
        self.lua.execute("""
            ready();layout.PresetPending={characterId='C001',slot=1,expectedRevision=2,selectionCode='frozen',wingCosmeticId='NONE',useCurrent=false}
            presetCalls=0;_GameRequestBridgeCharacterLogic.RequestSaveAppearancePreset=function()presetCalls=presetCalls+1 end
            layout:SendPresetSave();local p=layout.PresetPending
            step(2);step(2);layout:SendPresetSave();proof(false,false)
            assert(presetCalls==1 and layout.PresetPending==p and p.slot==1 and p.expectedRevision==2)
            view:ResetSession();_UIScreenStateLogic.CurrentScreen='HOME';proof(true,true)
            assert(layout.PresetPending==nil and layout.PresetRequestId=='' and #snapshots==0)
        """)

    def test_preset_exact_account_proof_uses_fresh_read_without_trusting_old_slot(self):
        self.load_detail_reply_handler();self.load_preset_methods()
        self.lua.execute("""
            ready();layout.PresetPending={characterId='C001',slot=1,expectedRevision=2,selectionCode='frozen',wingCosmeticId='NONE',useCurrent=false}
            layout:SendPresetSave();local id=layout.PresetRequestId
            recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSaveAppearancePreset',StorageOperation='OTHER'})
            assert(layout.PresetRequestId==id)
            recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestSaveAppearancePreset',StorageOperation='APPEARANCE_PRESET'})
            step(2);assert(layout.PresetRequestId=='' and #snapshots==1 and view._T.preserveAppearanceDraftRead==snapshots[1])
            assert(not support.PreviewReady)
        """)

    def test_lost_confirmed_refresh_releases_paid_intent_without_unlocking_stale_member(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);step(2);step(2);proof(true,true);step(2)
            step(10);step(20)
            assert(support.PendingApply==nil and #snapshots==1 and view._T.appearanceLoading and #requests==1)
        """)


    def test_failed_confirmed_refresh_releases_apply_lock(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);step(2);step(2);proof(true,true);step(2)
            local p=support.PendingApply;assert(p.operationApplied and #snapshots==1)
            support:ReceiveApplySnapshot(ctx,{ok=false,code='LOAD_NOT_READY',payloadJson=_HttpService:JSONEncode({requestId=snapshots[1]})})
            assert(support.PendingApply==nil and #requests==1)
        """)

    def test_confirmed_refresh_left_with_the_visit_releases_apply_lock(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);step(2);step(2);proof(true,true);step(2)
            assert(support.PendingApply.refreshRequestId==snapshots[1])
            support:DetachPaidPresentation();step(1)
            assert(support.PendingApply==nil and #requests==1)
        """)

    def test_unknown_apply_is_asked_again_and_known_failure_is_final(self):
        # A dropped apply never replies; the paid lock must resolve by a later final answer, never a resend.
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            step(2);step(2);assert(#proofs==1 and proofs[1].id==id)
            proof(false,false);step(1);assert(#proofs==1,'re-query is rate limited')
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+30;step(1)
            assert(#proofs==2 and proofs[2].id==id and proofs[2].q~=proofs[1].q)
            proof(true,false)
            assert(support.PendingApply==nil and #requests==1)
        """)

    def test_navigation_during_purchase_completion_render_never_submits_the_next_paid_phase(self):
        self.lua.execute("""
            state.tokens=0;ready();support:PurchaseAppearanceToken(ctx);local id=purchases[1].action
            ctx.RenderActionLabels=function()
                if support.PendingApply~=nil and support.PendingApply.phase=='APPLY' then support:DetachPaidPresentation() end
            end
            support:ReceivePurchaseResult(ctx,{ok=true,clientActionId=id,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1}}})})
            assert(#purchases==1 and #requests==0 and support.PendingApply==nil)
        """)

    def test_native_success_supersedes_queued_unknown_query_without_spending_its_read_budget(self):
        self.load_detail_reply_handler()
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);local id=requests[1].action
            support:ReceiveApplyResult(ctx,{ok=false,code='SAVE_FAILED',payloadJson=_HttpService:JSONEncode({requestId=id})})
            local owner=support.PendingApply.waitOwner;assert(_UIRequestWaitLogic.PendingReads[owner]~=nil)
            support:ReceiveApplyResult(ctx,{ok=true,payloadJson=_HttpService:JSONEncode({requestId=id})})
            step(2);assert(#proofs==0 and #snapshots==1 and owner.waitReads==1 and #requests==1)
        """)

    def load_page(self):
        self.load_detail_reply_handler();self.load_preset_methods()
        self.h.load_class('MaintenanceAppearanceLayoutLogic',{'RequestPage','ReceivePage'})
        self.lua.execute("""
            pages={};layout.Page=0;layout.PageKey='';layout.PageCategoryKey=function()return 'HAIR' end
            layout.SelectedPartPage=function()return 1 end
            layout.RenderCards=function()state.cards=(state.cards or 0)+1 end
            _GameRequestBridgeCharacterLogic.RequestCharacterAppearancePage=function(_,b,c,k,p,id)pages[#pages+1]={character=c,id=id}end
            function pageReply(id)layout:ReceivePage({ok=true,payloadJson=_HttpService:JSONEncode({requestId=id,category='HAIR',page=1,totalCount=1,options={{id='one'}}})})end
        """)

    def test_page_loss_is_finite_and_late_previous_character_page_never_renders(self):
        self.load_page()
        self.lua.execute("""
            layout:RequestPage();local old=pages[1].id
            character={characterId='C002'};pageReply(old);assert(state.cards==nil)
            layout.PageKey='';layout:RequestPage();local next=pages[2].id
            pageReply(old);assert(state.cards==nil);pageReply(next);assert(state.cards==1)
            layout.PageKey='';layout.PageCache={};layout:RequestPage();local before=#pages
            for i=1,10 do step(10);step(2)end
            assert(#pages==before+2 and layout.PageRequestId=='')
        """)

    def test_navigation_cancels_pending_page_and_preview_reads_without_resetting_paid_identity(self):
        self.load_page()
        self.lua.execute("""
            layout:RequestPage();support:RequestAppearancePreview(ctx)
            ctx.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='HOME';step(30);step(30)
            assert(#pages==1 and #previews==1 and #proofs==0)
            assert(next(recovery.Pending)==nil)
        """)

    def test_purchase_completion_render_failure_still_submits_only_the_preallocated_apply(self):
        self.lua.execute("""
            ready();support:PurchaseAppearanceToken(ctx);local pending=support.PendingApply
            local buyId=pending.requestId;local applyId=pending.applyId;local frozen=pending.selectionCode
            ctx.RenderActionLabels=function()error('injected appearance label renderer')end
            local ok=pcall(function()support:ReceivePurchaseResult(ctx,{ok=true,clientActionId=buyId,
                payloadJson=_HttpService:JSONEncode({shop={wallet={appearance_token=1}}})})end)
            assert(ok,'presentation failure interrupted the confirmed purchase continuation')
            assert(#purchases==1 and #requests==1 and requests[1].action==applyId and requests[1].code==frozen)
            assert(support.PendingApply==pending and pending.requestId==applyId and pending.sentId==applyId)
            support:SendPendingApply(ctx);assert(#requests==1 and #purchases==1)
            enabled=false;step(2);assert(pending.waitOwner.nonblocking and not state.purchase)
            step(8);assert(_UIRequestWaitLogic.Retired[applyId].hard and #proofs==0)
        """)

    def test_actual_appearance_endplay_clears_owned_intent_before_native_timer_failure(self):
        self.lua.execute("""
            ready();support:PurchaseAppearanceToken(ctx);local pending=support.PendingApply
            local owner=pending.waitOwner;state.timer=99
            _TimerService.ClearTimer=function()error('injected native clear')end
            assert(pcall(function()support:OnEndPlay()end),'native cleanup prevented owner teardown')
            assert(support.PendingApply==nil and support.InstalledContexts==nil and state.timer==0)
            assert(owner.active==false and recovery.Pending[owner.id]==nil)
            assert(not ctx.AppearanceConfirmPopup.Enable and not state.purchase)
            recovery:OnWriteConfirmed({RequestId=owner.id,RequestOperation='RequestPurchaseShopProduct',StorageOperation='SHOP_PURCHASE'})
            step(30);assert(#requests==0 and #purchases==1 and #proofs==0)
        """)

    def test_actual_paid_transports_throw_off_without_extending_two_ten_deadlines_or_replaying(self):
        for phase in ('BUY', 'APPLY'):
            with self.subTest(phase=phase):
                self.setUp()
                self.lua.globals().faultPhase=phase
                self.lua.execute("""
                    ready();enabled=false;nativeCalls=0
                    _DataStorageService=setmetatable({},{__index=function()nativeCalls=nativeCalls+1;error('native IO forbidden')end})
                    local name=faultPhase=='BUY' and 'RequestPurchaseShopProduct' or 'RequestCharacterMetaCustomizeParts'
                    local bridge=faultPhase=='BUY' and _GameRequestBridgeSeasonLogic or _GameRequestBridgeCharacterLogic
                    local original=bridge[name]
                    bridge[name]=function(...)original(...);error('injected transport after dispatch')end
                    local ok=pcall(function()
                        if faultPhase=='BUY' then support:PurchaseAppearanceToken(ctx)else support:SaveAppearance(ctx)end
                    end)
                    assert(not ok);local pending=support.PendingApply;local id=pending.requestId
                    local frozen=pending.selectionCode;local owner=pending.waitOwner
                    ctx.AppearanceConfirmPopup.Enable=true
                    step(1.5);assert(ctx.AppearanceConfirmPopup.Enable and not owner.nonblocking)
                    step(0.5);assert(not ctx.AppearanceConfirmPopup.Enable and owner.nonblocking and not state.purchase)
                    step(7.5);assert(_UIRequestWaitLogic.Entries[id]~=nil)
                    step(0.5);assert(_UIRequestWaitLogic.Entries[id]==nil and _UIRequestWaitLogic.Retired[id].hard)
                    support:SendPendingApply(ctx);support:RequestAppearanceChange(ctx)
                    assert(support.PendingApply==pending and pending.requestId==id and pending.selectionCode==frozen)
                    assert(#requests+#purchases==1 and #proofs==0 and nativeCalls==0)
                    enabled=true;step(1);step(2)
                    assert(#proofs==1 and proofs[1].id==id and #requests+#purchases==1)
                    support:OnEndPlay();recovery:OnEndPlay();step(30)
                    assert(next(recovery.Pending)==nil and nativeCalls==0)
                """)

    def test_preview_page_and_snapshot_transport_exceptions_have_exact_off_deadlines(self):
        for kind in ('PreviewAppearance', 'AppearancePage', 'Snapshot'):
            with self.subTest(kind=kind):
                self.setUp();self.load_page()
                self.lua.globals().faultKind=kind
                self.lua.execute("""
                    enabled=false;nativeCalls=0;calls=0
                    _DataStorageService=setmetatable({},{__index=function()nativeCalls=nativeCalls+1;error('native IO forbidden')end})
                    local name=faultKind=='PreviewAppearance' and 'RequestCharacterAppearancePartsPreview'
                        or (faultKind=='AppearancePage' and 'RequestCharacterAppearancePage' or 'RequestCharacterMetaSnapshot')
                    local original=_GameRequestBridgeCharacterLogic[name]
                    _GameRequestBridgeCharacterLogic[name]=function(...)calls=calls+1;original(...);error('injected read transport')end
                    assert(not pcall(function()
                        if faultKind=='PreviewAppearance' then support:RequestAppearancePreview(ctx)
                        elseif faultKind=='AppearancePage' then layout:RequestPage()
                        else view:RequestAppearanceSnapshot()end
                    end))
                    local owner=faultKind=='PreviewAppearance' and support._T.previewWaitOwner
                        or (faultKind=='AppearancePage' and layout._T.pageOwner or view._T.appearanceSnapshot)
                    local id=owner.id;step(1.5);assert(not owner.nonblocking)
                    step(0.5);assert(owner.nonblocking)
                    step(7.5);assert(_UIRequestWaitLogic.Entries[id]~=nil)
                    step(0.5);assert(_UIRequestWaitLogic.Retired[id].hard)
                    if faultKind=='PreviewAppearance' then assert(state.action=='' and support.PreviewRequest==nil and not support.PreviewReady)
                    elseif faultKind=='AppearancePage' then assert(layout.PageRequestId=='')
                    else assert(view.SnapshotRequestId=='' and view.SnapshotRetryReady and view._T.appearanceLoading)end
                    assert(calls==1 and #proofs==0 and #requests==0 and #purchases==0 and nativeCalls==0)
                    view:ResetSession();ctx.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='HOME'
                    recovery:OnUpdate(0);enabled=true;step(30)
                    assert(next(recovery.Pending)==nil and calls==1 and nativeCalls==0)
                """)

    def test_preview_page_and_apply_decoder_exceptions_preserve_owner_until_mandatory_expiry(self):
        for kind in ('PreviewAppearance', 'AppearancePage', 'Customize', 'PurchaseShop'):
            with self.subTest(kind=kind):
                self.setUp();self.load_page()
                self.lua.globals().faultKind=kind
                self.lua.execute("""
                    enabled=false
                    if faultKind=='PreviewAppearance' then support:RequestAppearancePreview(ctx)
                    elseif faultKind=='AppearancePage' then layout:RequestPage()
                    else ready();if faultKind=='Customize' then support:SaveAppearance(ctx)else support:PurchaseAppearanceToken(ctx)end end
                    local pending=support.PendingApply
                    local owner=pending~=nil and pending.waitOwner or (faultKind=='AppearancePage' and layout._T.pageOwner or support._T.previewWaitOwner)
                    local id=owner.id;local decoder=_UIPresentationEventBusLogic.DecodeObject
                    _UIPresentationEventBusLogic.DecodeObject=function()error('injected owned payload decoder')end
                    local ok=pcall(function()
                        if faultKind=='PreviewAppearance' then reply(id,true,{hairRuid='NEW'})
                        elseif faultKind=='AppearancePage' then pageReply(id)
                        elseif faultKind=='Customize' then support:ReceiveApplyResult(ctx,{ok=true,payloadJson='synthetic'})
                        else support:ReceivePurchaseResult(ctx,{ok=true,clientActionId=id,payloadJson='synthetic'})end
                    end)
                    assert(not ok and recovery.Pending[id]==owner)
                    step(2);assert(owner.nonblocking and not ctx.AppearanceConfirmPopup.Enable and not state.purchase)
                    step(8);assert(_UIRequestWaitLogic.Retired[id].hard and #proofs==0)
                    if pending~=nil then assert(support.PendingApply==pending and pending.requestId==id and #requests+#purchases==1)
                    else assert(#requests+#purchases==0)end
                    _UIPresentationEventBusLogic.DecodeObject=decoder
                    view:ResetSession();ctx.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='HOME'
                    if faultKind=='PreviewAppearance' then reply(id,true,{hairRuid='STALE'})
                    elseif faultKind=='AppearancePage' then pageReply(id)end
                    assert((state.cards or 0)==0 and ctx.ScreenRoot.Enable==false)
                """)

    def test_owned_snapshot_decoder_failure_cannot_unlock_the_previous_character_projection(self):
        self.load_detail_reply_handler()
        self.lua.execute('view.ApplyCharacterMetaResult=nil')
        self.h.load_class('CharacterDetailUILogic',{'ApplyCharacterMetaResult'})
        self.lua.execute("""
            enabled=false;view.Snapshot={characterDataVersion=0,characters={character}}
            view:RequestAppearanceSnapshot();local id=snapshots[1];local previous=view.Snapshot
            local decoder=_UIPresentationEventBusLogic.DecodeObject;local decodes=0
            _UIPresentationEventBusLogic.DecodeObject=function(...)
                decodes=decodes+1
                if decodes==2 then error('injected projection decoder after ownership acceptance')end
                return decoder(...)
            end
            assert(pcall(function()metaReply('Snapshot',id)end))
            assert(decodes==2,'actual projection decoder was not executed')
            assert(view.Snapshot==previous and view._T.appearanceLoading and view.SnapshotRetryReady,
                'consumed failed projection unlocked the previous character')
            assert(view.SnapshotRequestId=='' and not support:CanApply(ctx))
            step(2);step(8);assert(#snapshots==1 and #requests+#purchases==0)
        """)

    def test_preset_dispatch_and_consumer_exceptions_keep_frozen_slot_without_replay(self):
        self.load_detail_reply_handler();self.load_preset_methods()
        self.h.load_class('MaintenanceAppearanceLayoutLogic',{'ClosePresetConfirm'})
        self.lua.execute("""
            enabled=false;ready();local controls={}
            layout.Control=function(_,path)controls[path]=controls[path] or {Enable=true,TextGUIRendererComponent={}};return controls[path]end
            layout.PresetPending={characterId='C001',slot=2,expectedRevision=7,selectionCode='frozen',wingCosmeticId='NONE',useCurrent=false}
            presetCalls=0;_GameRequestBridgeCharacterLogic.RequestSaveAppearancePreset=function()presetCalls=presetCalls+1;error('injected preset RPC')end
            assert(not pcall(function()layout:SendPresetSave()end))
            local pending=layout.PresetPending;local id=pending.id;layout.PresetConfirmMode='SAVE'
            step(1.5);assert(layout.PresetConfirmMode=='SAVE')
            step(0.5);assert(layout.PresetConfirmMode=='' and pending.waitOwner.nonblocking)
            step(7.5);assert(_UIRequestWaitLogic.Entries[id]~=nil)
            step(0.5);assert(_UIRequestWaitLogic.Retired[id].hard and #proofs==0)
            layout:SendPresetSave();assert(presetCalls==1 and pending.slot==2 and pending.expectedRevision==7)
            local decoder=_UIPresentationEventBusLogic.DecodeObject
            _UIPresentationEventBusLogic.DecodeObject=function()error('injected preset decoder')end
            assert(not pcall(function()layout:ReceivePreset({ok=true,payloadJson='synthetic'})end))
            assert(layout.PresetPending==pending)
            _UIPresentationEventBusLogic.DecodeObject=decoder
            view:ResetSession();_UIScreenStateLogic.CurrentScreen='HOME';ctx.ScreenRoot.Enable=false
            layout:ReceivePreset({ok=true,payloadJson=_HttpService:JSONEncode({requestId=id})})
            assert(layout.PresetPending==nil and layout.PresetRequestId=='' and #snapshots==0 and presetCalls==1)
        """)

    def test_confirmed_apply_snapshot_render_failure_ends_only_its_refresh_and_keeps_projection_unavailable(self):
        self.load_detail_reply_handler()
        self.lua.execute('view.ApplyCharacterMetaResult=nil')
        self.h.load_class('CharacterDetailUILogic',{'ApplyCharacterMetaResult'})
        self.lua.execute("""
            ready();support:SaveAppearance(ctx);local pending=support.PendingApply
            step(2);step(2);proof(true,true);step(2);local id=snapshots[1]
            assert(pending.operationApplied and pending.refreshRequestId==id)
            local previous={characterDataVersion=0,characters={character}};view.Snapshot=previous
            view.RenameInput={};view.TargetCharacterId='C001';renderCalls=0
            view.Render=function()renderCalls=renderCalls+1;error('injected actual roster renderer')end
            assert(pcall(function()metaReply('Snapshot',id)end))
            assert(renderCalls==1 and view.Snapshot==previous and view._T.appearanceLoading and view.SnapshotRetryReady)
            assert(support.PendingApply==nil and not support:CanApply(ctx))
            metaReply('Snapshot',id);step(30)
            assert(renderCalls==1 and #snapshots==1 and #requests==1 and #purchases==0)
        """)

    def test_actual_detail_endplay_invalidates_snapshot_before_native_clear_exception(self):
        self.load_detail_reply_handler()
        self.h.load_class('CharacterDetailUILogic',{'OnEndPlay'})
        self.lua.execute("""
            view:RequestAppearanceSnapshot();local id=snapshots[1];local owner=view._T.appearanceSnapshot
            view.AvatarSettleTimerId=98;view.Handlers=nil
            _TimerService.ClearTimer=function()error('injected detail native clear')end
            assert(pcall(function()view:OnEndPlay()end))
            assert(view.AvatarSettleTimerId==0 and view.SnapshotRequestId=='' and owner.active==false)
            assert(recovery.Pending[id]==nil and next(view._T.metaRequests)==nil)
            metaReply('Snapshot',id);step(30)
            assert((state.appliedResults or 0)==0 and #snapshots==1 and #requests+#purchases==0)
        """)


class CharacterMetaCompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import observed_result_regression as proof_fixture
        proof_fixture.ObservedResultTests.setUpClass.__func__(cls)
        cls.h.load_class('CharacterMetaLogic')
        cls.h.load_class('ServerApplicationCompositionLogic',{'InstallCharacterMetaObservationPorts'})

    def setUp(self):
        import observed_result_regression as proof_fixture
        proof_fixture.ObservedResultTests.setUp(self)
        self.lua.execute("""
            _ServerApplicationCompositionLogic:InstallCharacterMetaObservationPorts()
            channel=_CharacterMetaLogic;lost={}
            channel.ReceiveMetaResult=function(_,op,ok,code,json,user)
                lost[#lost+1]={op=op,ok=ok,code=code,json=json,user=user}end
            save.RunAccountOperation=function(_,name,ready,invoke)return invoke()end
        """)

    def test_actual_meta_channel_stages_success_only_after_queue_completion_and_lost_transport_can_be_observed(self):
        self.lua.execute("""
            for _,operation in ipairs({'Customize','SaveAppearancePreset'}) do
                bridge._T.authorizedRequestId=operation..'-original'
                local id=bridge._T.authorizedRequestId
                local payload=_HttpService:JSONEncode({requestId=id,resourceDataVersion=7,characters={{private='do-not-retain'}}})
                support:RunQueuedRequest(bridge,'u','RequestCharacterMetaCustomizeParts',function()
                    bridge._T.authorizedRequestId=id
                    if operation=='Customize' then channel:DispatchAppearanceResult({operation=operation,ok=true,code='OK',payloadJson=payload},id,'u')
                    else channel:DispatchResult({operation=operation,ok=true,code='OK',payloadJson=payload},'u') end
                    assert(not bridge:FindObservedResult(operation,id).known)
                end,'','','')
                query(operation,id,'proof-'..operation)
                assert(events[#events].Known and events[#events].RequestId==id and events[#events].OriginalVersion==7)
                local row=bridge._T.observedResults.values[operation..':'..id]
                assert(row.payloadJson==nil and row.characters==nil and row.context==nil)
                assert(lost[#lost].ok and lost[#lost].code=='OK')
            end
        """)

    def test_meta_unknown_pending_or_forged_identity_never_creates_completion_and_original_failure_is_preserved(self):
        self.lua.execute("""
            local result={operation='Customize',ok=false,code='SAVE_FAILED',payloadJson=''}
            channel:DispatchAppearanceResult(result,'original','u');bridge:FinalizeObservedResult(true)
            assert(not bridge:FindObservedResult('Customize','original').known)
            assert(not lost[1].ok and lost[1].code=='SAVE_FAILED' and _HttpService:JSONDecode(lost[1].json).requestId=='original')
            result.ok=true;result.code='OK';context.pendingCommit=true
            channel:DispatchAppearanceResult(result,'original','u');bridge:FinalizeObservedResult(true)
            assert(not bridge:FindObservedResult('Customize','original').known)
            context.pendingCommit=false
            channel:DispatchAppearanceResult(result,'other','u');bridge:FinalizeObservedResult(true)
            assert(not bridge:FindObservedResult('Customize','other').known)
        """)

if __name__=='__main__':unittest.main()
