"""Running promotion: started notice, countdown, Time Accelerator confirm and the 완료 claim (2026-10-16/17).

Release request: the member window's promote button did nothing while a promotion ran, and nothing told the
player that a confirmed promotion takes time. Now the confirm shows a started notice, the quick panel and the
promote button show "승급중 : HH:MM:SS" (the button disabled), and the quick panel's 완료 asks in the scout-style
Time Accelerator popup before it spends one. A promotion whose time ran out is claimable even before the client
snapshot says READY (the server's ClaimJob refreshes RUNNING to READY).

2026-10-17 follow-up: spending the Time Accelerator used to claim at once. The reply landed after the player had
left the screen, so the promotion completed unseen and the personality comparison saved "keep" on its own. The
finished job now waits for 완료. The claim also grants a level, and its level-up popups run before the comparison.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PromotionInstantCompleteRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('ExpeditionMaintenanceActionControllerLogic', {
            'FindPromotionJobId', 'CanAcceleratePromotion', 'PromotionTicketCount', 'FindClaimablePromotionJobId',
            'BuildPromotionPlan', 'OpenPromotionAction', 'OpenInstantPromotion', 'ConfirmInstantPromotion',
            'ConfirmPromotionAction', 'TryAutoClaimPromotion'})
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'SupportHandleCharacterActionResult'})
        self.lua.execute('''
            now=1000000
            DateTime={UtcNow={}}
            setmetatable(DateTime.UtcNow,{__index=function(_,k) if k=='Elapsed' then return now end end})
            notices={}; requests={}
            _NoticePopupLogic={Show=function(_,text,reason) notices[#notices+1]={text=text,reason=reason}; return true end,
                ShowNotice=function(_,n) notices[#notices+1]=n; return true end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end,
                FormatLegacy=function(_,t,args) return t..'|'..table.concat(args,',') end}
            _PaidRandomConsumablePolicyLogic={Available=function(_,snap,id)
                return (snap.wallet[id] or 0)+(snap.wallet[id..'_free'] or 0) end}
            _RandomConsumablePresentationLogic={NotifyFailure=function() return false end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,json) return {} end}
            function job(state,completeAt) return {kind='PROMOTE',characterId='C1',state=state,completeAtUtcMs=completeAt} end
            snapshot={wallet={promotion_speed_ticket=0,promotion_speed_ticket_free=1},
                facilityRules={promotionAcceleration={itemId='promotion_speed_ticket',itemAmount=1}},
                lifecycle={jobs={J1=job('RUNNING',now+3600000)}}}
            pending=''; renders=0; selected='C1'
            context={StatusText={Text=''},GetBridge=function() return {} end,GetSnapshot=function() return snapshot end,
                GetSelectedCharacterId=function() return selected end,FindCharacter=function() return {characterId='C1'} end,
                GetPendingCharacterAction=function() return pending end,SetPendingCharacterAction=function(v) pending=v end,
                GetTemp=function() return {} end,SetSnapshot=function(v) snapshot=v end,RefreshDynamicSelections=function() end,
                Render=function() renders=renders+1 end}
            ctl=_ExpeditionMaintenanceActionControllerLogic
            ctl.GetContext=function() return context end
            ctl.RequestPromotionOperation=function(_,key,id,mode,jobId) requests[#requests+1]=mode..':'..jobId; return 'sent' end
            sup=_ExpeditionMaintenanceLifecycleSupportLogic
            sup.GetContext=function() return context end
        ''')

    def test_running_promotion_quotes_a_free_time_accelerator_and_spends_only_on_yes(self):
        self.lua.execute('''
            -- The free ticket counts: the server spends it first.
            assert(ctl:PromotionTicketCount(snapshot)==1)
            local quote=ctl:OpenInstantPromotion('default')
            assert(#requests==0 and #notices==0, 'the press only opens the confirm popup')
            assert(quote.characterId=='C1' and quote.itemId=='promotion_speed_ticket' and quote.itemAmount==1 and quote.owned==1)
            assert(ctl:ConfirmInstantPromotion('default','C1'))
            assert(pending=='ACCELERATE_WAIT' and requests[1]=='ACCELERATE:J1')
            -- A second press while the request is in flight neither quotes nor sends.
            assert(ctl:OpenInstantPromotion('default')==nil)
            assert(not ctl:ConfirmInstantPromotion('default','C1') and #requests==1)
        ''')

    def test_confirm_rechecks_the_live_promotion(self):
        self.lua.execute('''
            assert(ctl:OpenInstantPromotion('default')~=nil)
            snapshot.lifecycle.jobs.J1=job('READY',now)
            assert(not ctl:ConfirmInstantPromotion('default','C1'))
            assert(#requests==0 and pending=='', 'finished meanwhile: no ticket spent')
            -- The selection moved under the popup: the quote belongs to someone else.
            snapshot.lifecycle.jobs.J1=job('RUNNING',now+1000)
            selected='C2'
            assert(not ctl:ConfirmInstantPromotion('default','C1') and #requests==0)
        ''')

    def test_missing_ticket_explains_instead_of_confirming(self):
        self.lua.execute('''
            snapshot.wallet.promotion_speed_ticket_free=0
            assert(ctl:OpenInstantPromotion('default')==nil)
            assert(#notices==1 and notices[1].text=='ui.facility.039' and #requests==0)
        ''')

    def test_time_accelerator_never_claims_behind_the_player(self):
        self.lua.execute('''
            pending='ACCELERATE_WAIT'
            snapshot.lifecycle.jobs.J1=job('READY',now)
            assert(not ctl:TryAutoClaimPromotion('default','AcceleratePromotion'))
            assert(#requests==0 and pending=='ACCELERATE_WAIT')
            -- The success reply only releases the wait; the READY job stays for 완료.
            assert(sup:SupportHandleCharacterActionResult('default','AcceleratePromotion',{ok=true,payloadJson='{}'}))
            assert(pending=='' and #requests==0)
        ''')

    def test_complete_claims_a_finished_promotion(self):
        self.lua.execute('''
            snapshot.lifecycle.jobs.J1=job('READY',now)
            assert(ctl:OpenInstantPromotion('default')==nil)
            assert(requests[1]=='CLAIM:J1' and #notices==0)
        ''')

    def test_time_ran_out_is_claimable_before_the_snapshot_says_ready(self):
        self.lua.execute('''
            assert(ctl:BuildPromotionPlan(snapshot,{characterId='C1'}).mode=='RUNNING')
            now=now+3600000
            local plan=ctl:BuildPromotionPlan(snapshot,{characterId='C1'})
            assert(plan.mode=='CLAIM' and plan.jobId=='J1')
        ''')

    def test_started_notice_and_refused_instant_completion(self):
        self.lua.execute('''
            -- Start accepted; the job runs for hours, so no auto-claim and the player is told it takes time.
            pending='START_WAIT'
            assert(sup:SupportHandleCharacterActionResult('default','StartLifecycleJob',{ok=true,payloadJson='{}'}))
            assert(#notices==1 and notices[1].text=='ui.maintenance.promotion.started' and pending=='')
            -- A refused instant completion releases the wait and says why.
            pending='ACCELERATE_WAIT'; local before=renders
            assert(sup:SupportHandleCharacterActionResult('default','AcceleratePromotion',{ok=false,code='JOB_NOT_RUNNING'}))
            assert(pending=='' and renders==before+1)
            assert(notices[2].text=='ui.facility.045JOB_NOT_RUNNING')
        ''')

    def test_quick_panel_and_footer_show_the_countdown(self):
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/MaintenanceDetailLayoutLogic.mlua').read_text(encoding='utf-8')
        self.assertIn('["Gallery/Quick/Promotion/Instant"] = function() self:PressPromotionComplete() end', source)
        self.assertIn('["PromotionInstantPopup/Panel/Confirm"] = function() self:ConfirmPromotionInstant() end', source)
        status = source[source.index('method void RenderPromotionStatus'):source.index('method void TickPromotionStatus')]
        self.assertIn('promote.ButtonComponent.Enable = false', status)
        self.assertIn('"ui.maintenance.promotion.running_timer"', status)
        self.assertIn('"ui.maintenance.promotion.ready"', status)
        self.assertIn('"CLOCK_HHMMSS"', status)
        self.assertIn('panel.Enable = job ~= nil', status, 'a READY promotion keeps 완료 in the same place')
        detail = source[source.index('for _, name in ipairs({"Promote","Instructor","Retire","Release"})'):]
        self.assertTrue(detail.split('\n')[1].strip() == 'self:RenderPromotionStatus()',
                        'the countdown runs after the footer enable loop so it can disable Promote')

    def test_complete_row_and_scout_style_popup_layout(self):
        # 2026-10-17: only UIScale was 0.4 at first; Maker renders the serialized Scale, so the button showed at full
        # size. Then the request: timer moved left, 완료 to its right, and the Time Accelerator popup laid out like
        # the scout one. Structured UI is inspected through its builder, never raw JSON.
        result = subprocess.run(['node', '-e', r'''
const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui');
const s=UIBuilder.read('ui/FacilityManagementUI.ui');
const P='ScreenRoot/Window/Gallery/Quick/Promotion';
const t=p=>b.getComponent(P+p,'MOD.Core.UITransformComponent');
const panel={}, scout={};
for (const n of ['','/Title','/Cost','/Cost/Icon','/Cost/Name','/Cost/Amount','/Cancel','/Confirm','/Close']) {
  const x=b.getComponent('ScreenRoot/Window/PromotionInstantPopup/Panel'+n,'MOD.Core.UITransformComponent');
  const y=s.getComponent('ScreenRoot/Window/FacilityDialog/ScoutPanel'+n,'MOD.Core.UITransformComponent');
  const xt=b.getComponent('ScreenRoot/Window/PromotionInstantPopup/Panel'+n,'MOD.Core.TextGUIRendererComponent');
  const yt=s.getComponent('ScreenRoot/Window/FacilityDialog/ScoutPanel'+n,'MOD.Core.TextGUIRendererComponent');
  panel[n]={rs:x.RectSize,ap:x.anchoredPosition,fs:xt&&xt.FontSize}; scout[n]={rs:y.RectSize,ap:y.anchoredPosition,fs:yt&&yt.FontSize};
}
const safe=require('./tools/msw/builders/lib/ui_nine_slice_policy.cjs').safeButtons;
console.log(JSON.stringify({timer:t('/Timer'),instant:t('/Instant'),
  safeArt:safe.has(b.getComponent(P+'/Instant','MOD.Core.SpriteGUIRendererComponent').ImageRUID.DataId),
  align:b.getComponent(P+'/Timer','MOD.Core.TextGUIRendererComponent').Alignment,panel,scout}));
'''], cwd=ROOT, check=True, capture_output=True, text=True)
        data = json.loads(result.stdout.strip().splitlines()[-1])
        timer, instant = data['timer'], data['instant']
        for field in ('Scale', 'UIScale'):
            self.assertEqual((instant[field]['x'], instant[field]['y']), (0.4, 0.4), field)
        self.assertEqual((instant['Pivot']['x'], instant['Pivot']['y']), (1, 1))
        # 2026-10-18: the 156px original sliced this short button with blocky side seams; it uses the safe copy.
        self.assertTrue(data['safeArt'])
        # One row: the right-aligned countdown ends just left of the button, both on the Lv line.
        self.assertEqual(timer['anchoredPosition']['y'], instant['anchoredPosition']['y'])
        self.assertLess(timer['anchoredPosition']['x'], instant['anchoredPosition']['x'])
        self.assertEqual(data['align'], 5)
        self.assertEqual(data['panel'], data['scout'], 'the Time Accelerator popup copies the scout confirm panel')


class PromotionPersonalityCardLayoutRegression(unittest.TestCase):
    def test_personality_description_draws_above_its_box(self):
        # 2026-10-17: the description and effects were set but drawn under the opaque OptionBox, so the
        # comparison showed only the personality names. Sibling order follows displayOrder.
        result = subprocess.run(['node', '-e', r'''
const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui');
const out={};
for (const card of ['PreviousCard','CandidateCard']) {
  const order=n=>b._entityJson(b.find('ScreenRoot/PromotionPersonalityPopup/Window/'+card+'/'+n)).displayOrder;
  out[card]={box:order('OptionBox'),detail:order('DetailText'),
    boxEnabled:b._entityJson(b.find('ScreenRoot/PromotionPersonalityPopup/Window/'+card+'/OptionBox')).enable};
}
console.log(JSON.stringify(out));
'''], cwd=ROOT, check=True, capture_output=True, text=True)
        data = json.loads(result.stdout.strip().splitlines()[-1])
        for card, order in data.items():
            self.assertGreater(order['detail'], order['box'], card)
            # 2026-10-18: the text sits straight on the card; the inner box read as a panel inside a panel.
            self.assertFalse(order['boxEnabled'], card)


class PromotionGrowthHandoffRegression(unittest.TestCase):
    """The promotion's level-up popups run first; the personality comparison opens after, on the same screen."""

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('PromotionPersonalityUILogic', {
            'TrackClaim', 'ResetSession', 'IsHandingOffGrowth', 'BeginGrowthBeforeChoice', 'ResumeAfterGrowth',
            'AbandonGrowthHandoff', 'TickGrowthHandoff', 'OpenComparison', 'HandleClaimResult', 'CloseWithPrevious',
            'SetBusy', 'Retry', 'OnUpdate', 'GetOperationsPolicy'})
        self.lua.execute('''
            local function entity() return {Enable=false,EnabledInHierarchy=true,Text=''} end
            ui=_PromotionPersonalityUILogic
            ui._T={}
            ui.PopupRoot=entity(); ui.OwnerRoot=entity()
            for _,k in ipairs({'TitleText','StatusText','PreviousName','PreviousDetail','CandidateName','CandidateDetail'}) do ui[k]=entity() end
            for _,k in ipairs({'KeepButton','ApplyButton','CloseButton'}) do ui[k]={Enable=true} end
            ui.RetryButton={Entity=entity()}
            ui.OperationsPolicy={UI_PROMOTION_TIMEOUT_SECONDS=5}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _UtilLogic={NewGuid=function() return 'g' end}
            screen='MANAGEMENT'; visit=1; reopened=nil; metaReads=0; personalitySaves=0
            _UIScreenStateLogic=setmetatable({},{__index=function(_,k) if k=='CurrentScreen' then return screen end end})
            _GameRequestBridgeCharacterLogic={RequestCharacterMetaSnapshot=function() metaReads=metaReads+1 end,
                RequestCharacterMetaPersonality=function() personalitySaves=personalitySaves+1 end}
            decoded=nil
            _UIPresentationEventBusLogic={DecodeObject=function() return decoded end}
            queue={Active=false}
            _PostSettlementGrowthQueueLogic=queue
            function queue:CountPendingOffers(s) local n=0 for _,c in ipairs(s.characters or {}) do n=n+((c.pendingLevelUps or {}).count or 0) end return n end
            function queue:BeginWithCompletion(s,c) self.Active=true; self.completion=c; return true end
            owner={bridge={},currentVisit=function() return visit end,refresh=function() end,
                reopen=function(s) reopened=s end}
            assert(ui:TrackClaim('C1','claim-1',owner))
        ''')

    def test_level_up_popups_run_before_the_comparison_and_never_keep_by_themselves(self):
        self.lua.execute('''
            decoded={characters={{characterId='C1',pendingLevelUps={count=1}}}}
            ui:HandleClaimResult({clientActionId='claim-1',ok=true,payloadJson='{}'})
            assert(queue.Active and not ui.PopupRoot.Enable and metaReads==0, 'growth first, comparison later')
            -- The level-up summary is another screen; that is part of the flow, not a close.
            screen='LEVEL_UP_SUMMARY'
            ui:OnUpdate(1)
            assert(personalitySaves==0 and not ui.Dismissed)
            assert(not ui:TrackClaim('C2','claim-2',owner), 'a second claim cannot replace the handoff')
            queue.Active=false; queue.completion.Run()
            assert(reopened=='MANAGEMENT')
            -- Opens once the maintenance screen owns the display again, under its new visit stamp.
            ui:OnUpdate(0.1)
            assert(not ui.PopupRoot.Enable)
            screen='MANAGEMENT'; visit=2
            ui:OnUpdate(0.1)
            assert(ui.PopupRoot.Enable and metaReads==1 and ui.OwnerVisitStamp==2 and personalitySaves==0)
        ''')

    def test_without_a_level_up_the_comparison_opens_at_once(self):
        self.lua.execute('''
            decoded={characters={{characterId='C1',pendingLevelUps={count=0}}}}
            ui:HandleClaimResult({clientActionId='claim-1',ok=true,payloadJson='{}'})
            assert(ui.PopupRoot.Enable and metaReads==1 and not queue.Active)
        ''')

    def test_leaving_the_level_up_flow_saves_nothing(self):
        self.lua.execute('''
            decoded={characters={{characterId='C1',pendingLevelUps={count=1}}}}
            ui:HandleClaimResult({clientActionId='claim-1',ok=true,payloadJson='{}'})
            queue.Active=false; queue.completion.Cancel()
            assert(personalitySaves==0 and ui.CharacterId=='' and not ui:IsHandingOffGrowth())
        ''')

    def test_a_queue_that_drops_its_continuation_still_reopens_the_choice(self):
        self.lua.execute('''
            decoded={characters={{characterId='C1',pendingLevelUps={count=1}}}}
            ui:HandleClaimResult({clientActionId='claim-1',ok=true,payloadJson='{}'})
            queue.Active=false
            ui:OnUpdate(0.1)
            assert(reopened=='MANAGEMENT' and personalitySaves==0)
        ''')


if __name__ == '__main__':
    unittest.main()
