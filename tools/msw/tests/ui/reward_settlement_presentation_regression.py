"""Run actual settlement presentation methods with controlled asynchronous callbacks."""
import sys
import csv
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from native_localization_test_support import install_native_localization

class RewardSettlementRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('RewardSummaryUILogic', None)
        self.h.load_class('RewardRowPresenterLogic', None)
        self.h.load_class('ManualRewardSummaryHandoffLogic', {'PresentStaged','Consume'})
        data = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        localized = {}
        for file in data.glob('Locale*.csv'):
            with file.open(encoding='utf-8-sig', newline='') as stream:
                for row in csv.DictReader(stream):
                    if row.get('ko'):
                        localized[row.get('Key') or row.get('key')] = row['ko']
        with (data / 'PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as stream:
            assets = {row['assetKey']: row['ruid'] for row in csv.DictReader(stream)}
        self.h.lua.globals().localized = self.h.lua.table_from(localized)
        self.h.lua.globals().assetRuids = self.h.lua.table_from(assets)
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            -- Native Color constructor port; production code owns the status color choice.
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            Vector3=setmetatable({one={x=1,y=1,z=1}},{__call=function(_,x,y,z) return {x=x,y=y,z=z} end})
            function entity()
                local e={Enable=true,EnabledInHierarchy=true,UITransformComponent={anchoredPosition=Vector2(0,0)},CanvasGroupComponent={},children={},
                    FontColor=Color(1,1,1,1),OutlineColor=Color(0,0,0,1),Children={ToTable=function() return {} end}}
                e.Entity=e; e.TextGUIRendererComponent=e
                function e:GetChildByName(name) self.children[name]=self.children[name] or entity();return self.children[name] end
                return e
            end
            now=0; serial=0; timers={}; callbacks={}; ticks={}; navigation=0; complete=0; rewardSounds=0
            _TimerService={SetTimerOnce=function(_,cb,delay) serial=serial+1;timers[serial]={cb=cb,due=now+delay};return serial end,
                ClearTimer=function(_,id) timers[id]=nil end}
            _UIRollingNumberTickerLogic={Cancel=function(_,owner,label) if ticks[label] then _TimerService:ClearTimer(ticks[label]) end end,
                Play=function(_,owner,label,a,b,duration,options)
                    if options.onCompleted then table.insert(callbacks,options.onCompleted) end
                    ticks[label]=_TimerService:SetTimerOnce(function()
                        label.Text=options.formatter and options.formatter(b) or tostring(b)
                        if options.onCompleted then options.onCompleted() end
                    end,duration)
                end}
            _UISequentialItemConsumerLogic={Cancel=function() end,SlideOut=function(_,e) e.UITransformComponent.anchoredPosition=Vector2(700,0) end,SlideUp=function() end}
            _UIFloatingIconFxLogic={CancelOwner=function() end,Play=function() end}
            _UIFlyingProjectileEmitterLogic={CancelOwner=function() end,Emit=function(_,owner,source,target,fx,template,ruid,count,opts,onEach,onDone)
                table.insert(callbacks,onDone);_TimerService:SetTimerOnce(onDone,opts.durationSeconds+(count-1)*opts.staggerSeconds)
            end}
            _UIMotionSequenceSupportLogic={FormatInteger=function(_,v) return tostring(v) end}
            _ResourceHudPresentationLogic={BuildText=function(_,v) return tostring(v) end,ApplyAnimatedGold=function(_,label,v) label.Text=tostring(v) end,
                BuildGoldOnlyText=function(_,v)return tostring(v)end,ApplyGoldOnly=function(_,label,v)label.Text=tostring(v)end}
            _UIMotionOverlayPresenterLogic={PlayReward=function() rewardSounds=rewardSounds+1 end}
            -- The sequence waits for the screen hand-over (2026-10-10); tests run with the transition already idle.
            _UITransitionStatusLogic={IsIdle=function() return transitionBusy~=true end}
            _UIPresentationMotionLogic={Play=function() end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced==true end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return localized[key] or key end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return assetRuids[key] end}
            _ManaStoneSettlementPolicyLogic={IsManaStone=function(_,id) return id:find('mana_stone',1,true)~=nil end}
            _MonsterInfoTooltipPresenterLogic={Hide=function() end}
            _UIScreenStateLogic={Navigate=function(_,action) navigation=navigation+1; lastAction=action end}
            _ManualExplorationPresentationCatalogLogic={GetRecoveredResourcePresentation=function(_,id) return {label=id,assetKey=''} end}
            _GrowthItemCatalogLogic={GetSnapshot=function() return nil end}
            acquired={}
            _RewardAcquireOverlayLogic={Show=function(_,entries,source) table.insert(acquired,{entries=entries,source=source}) end}
            intro={}; liveJob=false
            _FeatureIntroCardLogic={RaiseTrigger=function(_,key) table.insert(intro,'+'..key) end,
                WithdrawTrigger=function(_,key) table.insert(intro,'-'..key) end}
            _LiveAutoExplorationHandoffLogic={HasLiveJob=function() return liveJob end}
            v=_RewardSummaryUILogic
            for _,key in ipairs({'ScreenRoot','TitleText','SubtitleText','RewardWindow','ConfirmButton','SettlementCloseButton','CombatReportButton','EmptyText',
                'SettlementMesoPanel','SettlementMesoLabel','SettlementMesoAmount','SettlementFxRoot','FloatingCoinTemplate','FlyingCoinTemplate',
                'SettlementHudProxy','SettlementHudGoldText','SettlementBreakdown'}) do v[key]=entity() end
            v.RewardRecyclerEntity=entity(); v.RewardRecyclerEntity.RecycleScrollView={SetTotalCount=function(_,n) visibleRows=n end}
            v.HasValidBindings=function() return true end
            function receipt(n,bonus)
                local rows={};for i=1,n do rows[i]={resourceId='low_mana_stone',quantity=1,mesoAmount=100} end
                return {cargo={gold=n*100+200+(bonus or 0),manaSettlement={rows=rows,totalMeso=n*100},
                    mesoBonus={baseMeso=n*100+200,bonusMeso=bonus or 0},walletRewards={low_ore=5},items={}},
                    previousGold=1000,newGold=1000+n*100+200+(bonus or 0),onCompleted=function() complete=complete+1 end}
            end
            function advance(seconds)
                local untilTime=now+seconds
                while now<untilTime do
                    now=math.min(untilTime,now+0.01)
                    local ready={};for id,t in pairs(timers) do if t.due<=now then table.insert(ready,{id=id,cb=t.cb}) end end
                    for _,t in ipairs(ready) do if timers[t.id] then timers[t.id]=nil;t.cb() end end
                    v:OnUpdate(0.01)
                end
            end
        ''')

        install_native_localization(self.h)

    def test_first_press_settles_second_closes_once_without_claim(self):
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(4,300));assert(v.ConfirmButton.Enable)
            assert(v.ConfirmButton.Text=='결과 바로 보기')
            advance(0.2);v:Confirm()
            assert(not v.SettlementSequenceRunning and v.ScreenRoot.Enable and complete==0)
            assert(v.SettlementMesoAmount.Text=='900' and v.SettlementHudGoldText.Text=='1900')
            assert(#v.CurrentSummary.rows==1 and v.CurrentSummary.rows[1].quantity==5)
            assert(v.SettlementBreakdown.Text:find('기본 200 + 마나석 변환 400',1,true))
            v:Confirm();assert(complete==0)
            advance(0.2);v:Confirm();v:Confirm();assert(complete==1 and navigation==0)
            -- Kept settlement cargo reaches the acquired overlay once, after the in-run summary closes.
            assert(#acquired==1 and acquired[1].source=='DUNGEON_SETTLEMENT' and #acquired[1].entries==2)
        ''')

    def test_many_rows_finish_within_three_seconds(self):
        # 0.45 s hand-over settle, then every stone fades at once: the length does not grow with the row count.
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(100,300));advance(2.9)
            assert(not v.SettlementSequenceRunning and #v.CurrentSummary.rows==1)
            assert(v.SettlementMesoAmount.Text=='10500' and complete==0 and rewardSounds==1)
        ''')

    def test_late_callbacks_cannot_reopen_or_mutate_new_receipt(self):
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(0));advance(0.6)
            local old=callbacks[1];assert(old)
            v:Confirm();v:OpenFinalSettlement(receipt(3,400));local generation=v.SettlementGeneration
            old();assert(v.SettlementGeneration==generation and v.AccumulatedConvertedMeso==0)
            advance(2.6);assert(v.SettlementMesoAmount.Text=='900' and complete==0)
        ''')

    def test_missing_callback_and_screen_exit_release_work(self):
        self.h.lua.execute('''
            _UIFlyingProjectileEmitterLogic.Emit=function() end
            v:OpenFinalSettlement(receipt(3));advance(4.6)
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='500')
            v:OpenFinalSettlement(receipt(2));v.ScreenRoot.Enable=false;advance(0.1)
            assert(not v.SettlementSequenceRunning and v.CurrentSummary==nil and v.OnSettlementCompleted==nil)
        ''')

    def test_sequence_waits_for_the_screen_hand_over(self):
        self.h.lua.execute('''
            transitionBusy=true;v:OpenFinalSettlement(receipt(3));advance(1.5)
            assert(v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='0' and #v.CurrentSummary.rows==4)
            transitionBusy=false;advance(0.3);assert(v.SettlementMesoAmount.Text=='0')
            advance(2.6);assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='500')
        ''')

    def test_zero_and_reduced_motion_receipts_keep_final_state(self):
        self.h.lua.execute('''
            reduced=true;v:OpenFinalSettlement(receipt(0))
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='200')
            assert(v.ConfirmButton.Text=='확인' and complete==0)
        ''')

    def test_close_during_slide_restores_recycled_row(self):
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(3));local row=entity()
            row.UITransformComponent.anchoredPosition=Vector2(12,34)
            v.RowEntityByIndex[1]=row;v.SettlementRowOrigins[row]=Vector2(12,34)
            advance(0.8);assert(row.UITransformComponent.anchoredPosition.x==12 and row.UITransformComponent.anchoredPosition.y>34)
            v:ResetSession();assert(row.UITransformComponent.anchoredPosition.x==12)
            assert(row.UITransformComponent.anchoredPosition.y==34)
            v:OpenFinalSettlement(receipt(1));advance(2.1)
            assert(v.SettlementMesoAmount.Text=='300' and complete==0)
        ''')

    def test_empty_zero_receipt_does_not_claim_conversion(self):
        self.h.lua.execute('''
            reduced=true;v:OpenFinalSettlement({cargo={gold=0},previousGold=55,newGold=55})
            assert(v.SettlementMesoAmount.Text=='0' and v.SettlementHudGoldText.Text=='55')
            assert(v.EmptyText.Text=='추가 아이템 없음' and visibleRows==0)
        ''')

    def test_rival_result_raises_plunder_film_and_close_withdraws_it(self):
        self.h.lua.execute('''
            _CombatReportUILogic={CanOpenCapturedReport=function() return false end}
            v.CurrentSummary={sourceKind='MONSTER',rows={}};v:Render();assert(#intro==0)
            v.CurrentSummary={sourceKind='RIVAL',outcome='LOSS',rows={}};v:Render()
            assert(#intro==1 and intro[1]=='+REWARD_SUMMARY:PLUNDER')
            -- A live auto job's rival result never stops for a film.
            liveJob=true;v:Render();assert(#intro==1)
            v:CloseView();assert(#intro==2 and intro[2]=='-REWARD_SUMMARY:PLUNDER')
        ''')

    def test_terminal_loot_integrates_but_middle_loot_and_rival_loss_remain(self):
        self.h.lua.execute('''
            local h=_ManualRewardSummaryHandoffLogic
            local run={runId='R',version=7,state='FINISHED_UNCLAIMED',pendingBattleId='B'}
            _ManualExplorationMapGraphPresenterLogic={GetContext=function() return {GetRun=function() return run end} end}
            _HttpService={JSONEncode=function() return '{}' end}
            h.PendingSummary={sourceKind='BOSS',runId='R',version=7,rows={{quantity=5}}}
            assert(h:PresentStaged() and lastAction=='RESUME_MANUAL' and h.FinalEncounterSummary~=nil)
            assert(not h:PresentStaged())
            run.state='RUNNING';h.PendingSummary={sourceKind='MONSTER',runId='R',version=7,rows={}}
            assert(h:PresentStaged() and lastAction=='OPEN_REWARD_SUMMARY')
            _ManualCombatOutcomePresenterLogic={StageLoss=function() loss=true;return true end}
            run.state='FINISHED_UNCLAIMED';h.PendingSummary={sourceKind='RIVAL',outcome='LOSS',runId='R',version=7,rows={}}
            assert(h:PresentStaged() and lastAction=='RESUME_MANUAL' and loss)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
