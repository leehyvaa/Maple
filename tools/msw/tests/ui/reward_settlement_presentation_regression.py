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
        self.h.load_class('UIMotionRunnerSupportLogic', {'Ease'})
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
            Vector3=setmetatable({one={x=1,y=1,z=1},zero={x=0,y=0,z=0}},{__call=function(_,x,y,z) return {x=x,y=y,z=z} end})
            function DataRef(id) return {DataId=id} end
            ImageType={Simple=0}
            function entity()
                local e={Enable=true,EnabledInHierarchy=true,UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=Vector2(100,100),
                    WorldPosition={x=0,y=0,z=0},UIScale=Vector3.one,UIRotation=Vector3.zero},CanvasGroupComponent={},children={},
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
            -- 2026-10-15: the receipt's own meso total is final; no coins fly to a top-right wallet panel.
            _UIFlyingProjectileEmitterLogic={CancelOwner=function() end,Emit=function() error('settlement coins must not fly') end}
            _UIMotionSequenceSupportLogic={FormatInteger=function(_,v) return tostring(v) end}
            _ResourceHudPresentationLogic={BuildText=function(_,v) return tostring(v) end,ApplyAnimatedGold=function(_,label,v) label.Text=tostring(v) end,
                BuildGoldOnlyText=function(_,v)return tostring(v)end,ApplyGoldOnly=function(_,label,v)label.Text=tostring(v)end}
            _UIMotionOverlayPresenterLogic={PlayReward=function() rewardSounds=rewardSounds+1 end}
            cues={}
            _AudioCueLogic={Play=function(_,key) table.insert(cues,key) end}
            -- The sequence waits for the screen hand-over (2026-10-10); tests run with the transition already idle.
            _UITransitionStatusLogic={IsIdle=function() return transitionBusy~=true end,SetRevealHold=function(_,k,v) revealHold=v end,IsRevealHeld=function() return revealHold==true end}
            _UIPresentationMotionLogic={Play=function() end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced==true end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return localized[key] or key end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return assetRuids[key] end}
            _ManaStoneSettlementPolicyLogic={IsManaStone=function(_,id) return id:find('mana_stone',1,true)~=nil end}
            _MonsterInfoTooltipPresenterLogic={Hide=function() end}
            _ItemDetailPopupLogic={Open=function() end,Close=function() end}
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
                'SettlementMesoPanel','SettlementMesoLabel','SettlementMesoAmount','SettlementFxRoot','FloatingCoinTemplate',
                'SettlementBreakdown'}) do v[key]=entity() end
            v.RewardRecyclerEntity=entity(); v.RewardRecyclerEntity.RecycleScrollView={SetTotalCount=function(_,n) visibleRows=n end,
                ChangedScroll=function(view) view.IsScrollable=true end}
            v.RewardWindow.UITransformComponent.RectSize=Vector2(760,840)
            vrf={}
            function log(message) if tostring(message):sub(1,5)=='[VRF]' then table.insert(vrf,message) end end
            spawned={}; destroyed=0
            _SpawnService={SpawnByEntity=function(_,template,name,pos,parent)
                local chip=entity(); chip.Enable=false; chip.name=name
                chip.SpriteGUIRendererComponent={Color=Color(1,1,1,1)}
                table.insert(spawned,chip); return chip end}
            _EntityService={Destroy=function(_,e) e.destroyed=true; destroyed=destroyed+1 end}
            -- Binds pooled cells like RecycleScrollView.Refresh (6 per row, 94+8 pitch) for the motion tests.
            function bindCells()
                pool={}; totals={}
                local view=v.RewardRecyclerEntity.RecycleScrollView
                view.CrossAxisItemCount=6; view.Spacing=Vector2(8,8); view.Item=entity()
                view.Item.UITransformComponent.RectSize=Vector2(94,94)
                v.RewardRecyclerEntity.UITransformComponent.RectSize=Vector2(650,340)
                view.SetTotalCount=function(_,n)
                    visibleRows=n; table.insert(totals,n); v.RowEntityByIndex={}
                    for i=1,n do
                        local cell=pool[i] or entity(); pool[i]=cell; cell.Enable=true
                        v:ReleaseCellFx(cell,false)
                        cell.UITransformComponent.anchoredPosition=Vector2(((i-1)%6)*102,-math.floor((i-1)/6)*102)
                        v.RowEntityByIndex[i]=cell
                    end
                end
            end
            function lostReceipt()
                return {cargo={gold=600,manaSettlement={rows={{resourceId='low_mana_stone',quantity=1,mesoAmount=100},
                    {resourceId='low_mana_stone',quantity=1,mesoAmount=100}},totalMeso=200},
                    mesoBonus={baseMeso=600,bonusMeso=0},walletRewards={low_ore=5},
                    items={{kind='EQUIPMENT',templateId='kept-sword',quantity=1}},
                    lostRows={{kind='RESOURCE_ITEM',resourceId='low_ore',quantity=3},
                        {kind='RESOURCE_ITEM',resourceId='low_mana_stone',quantity=2},
                        {kind='EQUIPMENT',templateId='lost-axe',quantity=1,itemLevel=3}}},
                    previousGold=1000,newGold=1600,onCompleted=function() complete=complete+1 end}
            end
            function vrfIndex(fragment)
                for i,line in ipairs(vrf) do if line:find(fragment,1,true) then return i end end
                return nil
            end
            -- Steps frames until a [VRF] phase line appears; returns the elapsed seconds (nil past the limit).
            function advanceUntil(fragment,limit)
                local started=now
                while not vrfIndex(fragment) and now-started<limit do advance(0.01) end
                return vrfIndex(fragment) and now-started or nil
            end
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
            assert(v.RewardWindow.CanvasGroupComponent.GroupAlpha==1 and v.RewardWindow.CanvasGroupComponent.Interactable)
            assert(v.SettlementMesoAmount.Text=='900')
            assert(#v.CurrentSummary.rows==1 and v.CurrentSummary.rows[1].quantity==5)
            assert(v.SettlementBreakdown.Text:find('기본 200 + 마나석 변환 400',1,true))
            v:Confirm();assert(complete==0)
            advance(0.2);v:Confirm();v:Confirm();assert(complete==1 and navigation==0)
            -- Kept settlement cargo reaches the acquired overlay once, after the in-run summary closes.
            assert(#acquired==1 and acquired[1].source=='DUNGEON_SETTLEMENT' and #acquired[1].entries==2)
        ''')

    def test_many_rows_finish_within_four_seconds(self):
        # 2026-10-11 sequence: 0.7 s lowered entrance, a capped deal, a 1 s hold, then every stone fades at once.
        # The length does not grow with the row count, and the shared REWARD_POP burst is no longer played.
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(100,300));advance(4.0)
            assert(not v.SettlementSequenceRunning and #v.CurrentSummary.rows==1)
            assert(v.SettlementMesoAmount.Text=='10500' and complete==0 and rewardSounds==0)
            assert(vrfIndex('COMPLETE phase=MESO') and not vrfIndex('CRUMBLE'))
        ''')

    def test_late_callbacks_cannot_reopen_or_mutate_new_receipt(self):
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(0));advance(1.8)
            local old=callbacks[1];assert(old)
            v:Confirm();v:OpenFinalSettlement(receipt(3,400));local generation=v.SettlementGeneration
            old();assert(v.SettlementGeneration==generation and v.AccumulatedConvertedMeso==0)
            advance(4.2);assert(v.SettlementMesoAmount.Text=='900' and complete==0)
        ''')

    def test_missing_callback_and_screen_exit_release_work(self):
        self.h.lua.execute('''
            -- A meso count whose completion callback never arrives still reaches the final state.
            _UIRollingNumberTickerLogic.Play=function() end
            -- The safety deadline is the planned phase sum plus slack (7.41 s for three stones).
            v:OpenFinalSettlement(receipt(3));advance(7.0);assert(v.SettlementSequenceRunning)
            advance(0.6);assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='500')
            v:OpenFinalSettlement(receipt(2));v.ScreenRoot.Enable=false;advance(0.1)
            assert(not v.SettlementSequenceRunning and v.CurrentSummary==nil and v.OnSettlementCompleted==nil)
        ''')

    def test_sequence_waits_for_the_screen_hand_over(self):
        self.h.lua.execute('''
            transitionBusy=true;v:OpenFinalSettlement(receipt(3));advance(1.5)
            assert(v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='0' and #v.CurrentSummary.rows==4)
            -- The window waits above the screen until the hand-over, then is lowered into its authored place.
            assert(v.RewardWindow.UITransformComponent.anchoredPosition.y>900 and not vrfIndex('DROP_DONE'))
            transitionBusy=false;advance(0.3);assert(v.SettlementMesoAmount.Text=='0')
            assert(v.RewardWindow.UITransformComponent.anchoredPosition.y>0)
            advance(0.5);assert(vrfIndex('DROP_DONE') and v.RewardWindow.UITransformComponent.anchoredPosition.y==0)
            assert(v.RewardWindow.UITransformComponent.UIRotation.z==0)
            advance(3.0);assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='500')
        ''')

    def test_zero_and_reduced_motion_receipts_keep_final_state(self):
        self.h.lua.execute('''
            reduced=true;v:OpenFinalSettlement(receipt(0))
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='200')
            assert(v.RewardWindow.CanvasGroupComponent.GroupAlpha==1 and v.RewardWindow.CanvasGroupComponent.Interactable)
            assert(v.ConfirmButton.Text=='확인' and complete==0)
        ''')

    def test_close_during_slide_restores_recycled_row(self):
        self.h.lua.execute('''
            v:OpenFinalSettlement(receipt(3));local row=entity()
            row.UITransformComponent.anchoredPosition=Vector2(12,34)
            v.RowEntityByIndex[1]=row;v.SettlementRowOrigins[row]=Vector2(12,34)
            -- 2.2 s: entrance (0.7) + one dealt card + 1 s hold are over, the mana fade is under way.
            advance(2.2);assert(row.UITransformComponent.anchoredPosition.x==12 and row.UITransformComponent.anchoredPosition.y>34)
            v:ResetSession();assert(row.UITransformComponent.anchoredPosition.x==12)
            assert(row.UITransformComponent.anchoredPosition.y==34)
            v:OpenFinalSettlement(receipt(1));advance(4.0)
            assert(v.SettlementMesoAmount.Text=='300' and complete==0)
        ''')

    def test_lost_cards_crumble_then_survivors_slide_and_mana_converts(self):
        self.h.lua.execute('''
            bindCells();v:OpenFinalSettlement(lostReceipt())
            -- Lost rows sit right after the kept stack of the same identity; unknown ones are appended.
            local order={}
            for _,row in ipairs(v.CurrentSummary.rows) do
                table.insert(order,(row.lost and 'x' or '')..(row.resourceId or row.templateId))
            end
            assert(table.concat(order,',')=='low_mana_stone,low_mana_stone,xlow_mana_stone,low_ore,xlow_ore,kept-sword,xlost-axe')
            assert(pool[1].FontColor.a==0 and pool[1].UITransformComponent.UIScale.x==0)
            advance(0.3);assert(v.RewardWindow.UITransformComponent.anchoredPosition.y>0)
            local drop=advanceUntil('DROP_DONE',1);assert(drop and drop>0.3)
            assert(v.RewardWindow.UITransformComponent.anchoredPosition.y==0)
            -- Seven cards 0.07 s apart, each a 0.26 s flip: the deal takes about 0.68 s.
            local dealt=advanceUntil('CARDS_DEALT n=7 rows=7 lost=3',1.5);assert(dealt and dealt>0.6 and dealt<0.8)
            assert(#cues==7 and pool[7].FontColor.a==1 and pool[7].UITransformComponent.UIScale.x==1)
            advance(1.2);assert(#spawned==24 and spawned[1].Enable)
            assert(pool[5].FontColor.a<1 and pool[4].FontColor.a==1)
            assert(advanceUntil('CRUMBLE n=3 chips=24',1) and destroyed==24)
            advance(0.15);local x=pool[4].UITransformComponent.anchoredPosition.x;assert(x>204 and x<306)
            assert(advanceUntil('REFLOW_DONE reason=LOST moved=2 removed=3 rows=4',1))
            assert(totals[#totals]==4 and pool[3].UITransformComponent.anchoredPosition.x==204)
            assert(vrfIndex('MANA_CONVERT n=2 meso=200'))
            assert(advanceUntil('REFLOW_DONE reason=CONVERT moved=2 removed=2 rows=2',1.5))
            assert(advanceUntil('COMPLETE phase=MESO rows=2',2) and not v.SettlementSequenceRunning)
            assert(v.SettlementMesoAmount.Text=='600')
            assert(vrfIndex('DROP_DONE')<vrfIndex('CARDS_DEALT') and vrfIndex('CARDS_DEALT')<vrfIndex('CRUMBLE')
                and vrfIndex('CRUMBLE')<vrfIndex('MANA_CONVERT') and vrfIndex('MANA_CONVERT')<vrfIndex('COMPLETE'))
            assert(v.RewardRecyclerEntity.RecycleScrollView.IsScrollable==true)
            -- Lost cards never reach the acquired overlay; only the credited meso, ore and sword do.
            _PresentationAssetCatalogLogic.GetEquipmentVisual=function() return nil end
            advance(0.2);v:Confirm();assert(complete==1 and #acquired==1 and #acquired[1].entries==3)
        ''')

    def test_skip_during_crumble_lands_on_the_same_final_state(self):
        self.h.lua.execute('''
            bindCells();v:OpenFinalSettlement(lostReceipt());advance(2.7)
            assert(#spawned>0 and v.RewardRecyclerEntity.RecycleScrollView.IsScrollable==false)
            v:Confirm()
            assert(not v.SettlementSequenceRunning and vrfIndex('COMPLETE phase=CRUMBLE rows=2'))
            assert(destroyed==#spawned and #v.CurrentSummary.rows==2 and totals[#totals]==2)
            assert(v.SettlementMesoAmount.Text=='600')
            for i=1,2 do
                local cell=pool[i].UITransformComponent
                assert(pool[i].FontColor.a==1 and cell.UIScale.x==1 and cell.UIRotation.z==0)
            end
            assert(v.RewardWindow.UITransformComponent.anchoredPosition.y==0)
            assert(v.RewardRecyclerEntity.RecycleScrollView.IsScrollable==true)
            -- A skip during the entrance puts the window straight back in place as well.
            v:OpenFinalSettlement(lostReceipt());advance(0.3);v:Confirm()
            assert(v.RewardWindow.UITransformComponent.anchoredPosition.y==0 and #v.CurrentSummary.rows==2)
        ''')

    def test_reduced_motion_skips_entrance_and_crumble(self):
        self.h.lua.execute('''
            reduced=true;bindCells();v:OpenFinalSettlement(lostReceipt())
            assert(not v.SettlementSequenceRunning and #v.CurrentSummary.rows==2 and #spawned==0)
            assert(v.RewardWindow.UITransformComponent.anchoredPosition.y==0 and v.SettlementMesoAmount.Text=='600')
        ''')

    def test_empty_zero_receipt_does_not_claim_conversion(self):
        self.h.lua.execute('''
            reduced=true;v:OpenFinalSettlement({cargo={gold=0},previousGold=55,newGold=55})
            assert(v.SettlementMesoAmount.Text=='0')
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

    # League score-only receipt (2026-10-11): cards come from cargo.leagueConversion, vanish one by one and
    # the bottom total counts up to the committed final score; nothing converts to meso or reaches the overlay.
    def league_ports(self):
        self.h.lua.execute('''
            leagueRules={LEAGUE_SCORE_VANISH_STEP_SECONDS=0.14,LEAGUE_SCORE_VANISH_FADE_SECONDS=0.45,
                LEAGUE_SCORE_VANISH_MAX_SPAN_SECONDS=2.4,LEAGUE_SCORE_COUNT_MIN_SECONDS=0.8}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,id) local value=leagueRules[id];assert(value,id);return value end}
            -- Each card's grade strip (a pixel raster the tint fade cannot reach).
            _ItemGradePresentationLogic={GetGradeFrame=function(_,cell) cell.stripe=cell.stripe or entity();return cell.stripe end}
            function leagueReceipt(n,score)
                local rows={}
                for i=1,n do rows[i]={kind='RESOURCE_ITEM',resourceId=i%2==0 and 'low_mana_stone' or 'low_ore',
                    quantity=i,isManaStone=i%2==0} end
                return {cargo={gold=0,manaSettlement={rows={},totalMeso=0},mesoBonus={baseMeso=0,bonusMeso=0,totalMeso=0},
                    walletRewards={schemaVersion=1,low_ore=0},explorationScore=40,
                    leagueConversion={schemaVersion=1,rule='LEAGUE_SCORE_ONLY_V1',rows=rows,forfeitedGold=900}},
                    leagueScore=score,previousGold=1000,newGold=1000,onCompleted=function() complete=complete+1 end}
            end
        ''')

    def test_league_receipt_vanishes_cards_one_by_one_and_counts_final_score(self):
        self.league_ports()
        self.h.lua.execute('''
            bindCells()
            v:OpenFinalSettlement(leagueReceipt(5,{base=100,resource=400,rivalDefeat=50,bossBonus=0,total=550}))
            assert(#v.CurrentSummary.rows==5)
            assert(v.SettlementMesoLabel.Text=='최종점수' and v.TitleText.Text=='리그 경기 정산')
            assert(advanceUntil('LEAGUE_VANISH n=5',5))
            local cells={};for i=1,5 do cells[i]=v.RowEntityByIndex[i] end
            advance(0.2)
            -- Staggered: the first cards are fading while the later ones are still whole.
            assert(cells[1].FontColor.a<1 and cells[2].FontColor.a<1 and cells[5].FontColor.a==1)
            assert(v.SettlementMesoAmount.Text=='0')
            assert(advanceUntil('COMPLETE phase=LEAGUE_SCORE',5))
            assert(v.SettlementMesoAmount.Text=='550' and #v.CurrentSummary.rows==0 and visibleRows==0)
            assert(v.EmptyText.Text=='모든 획득물이 리그 점수로 환산되었습니다')
            assert(v.SettlementBreakdown.Text:find('기본 100 + 탐험 400',1,true))
            assert(not vrfIndex('MANA_CONVERT') and not vrfIndex('CRUMBLE') and not vrfIndex('REFLOW_DONE'))
            advance(0.3);v:Confirm();assert(complete==1 and #acquired==0)
        ''')

    def test_league_grade_strip_leaves_as_its_card_starts_to_vanish(self):
        # 2026-10-18: the grade strip kept full opacity while its card faded, so it vanished last.
        self.league_ports()
        self.h.lua.execute('''
            bindCells()
            v:OpenFinalSettlement(leagueReceipt(5,{base=100,resource=0,rivalDefeat=0,bossBonus=0,total=100}))
            assert(advanceUntil('LEAGUE_VANISH n=5',5))
            local cells={};for i=1,5 do cells[i]=v.RowEntityByIndex[i] end
            advance(0.02)
            assert(cells[1].stripe and not cells[1].stripe.Enable and cells[1].FontColor.a>0.8,
                'the strip goes first, while its card is still almost opaque')
            assert(cells[5].stripe==nil,'a card that has not started keeps its strip')
            local strips={};for i=1,5 do strips[i]=cells[i] end
            assert(advanceUntil('COMPLETE phase=LEAGUE_SCORE',5))
            for i=1,5 do assert(strips[i].stripe and strips[i].stripe.Enable,'recycled cells get their strip back '..i) end
        ''')

    def test_league_skip_and_reduced_motion_land_on_final_score(self):
        self.league_ports()
        self.h.lua.execute('''
            bindCells()
            v:OpenFinalSettlement(leagueReceipt(3,{base=100,resource=0,rivalDefeat=0,bossBonus=0,total=100}))
            advance(0.3);v:Confirm()
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='100' and #v.CurrentSummary.rows==0)
            reduced=true
            -- A claim reply without the league view still never shows meso; the score reads as unknown.
            v:OpenFinalSettlement(leagueReceipt(2,nil))
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='-' and v.SettlementBreakdown.Text=='')
            assert(v.SettlementMesoLabel.Text=='최종점수')
        ''')

    def test_league_receipt_without_conversion_keeps_meso_sequence(self):
        # Pre-rule (unpinned) league matches and every exploration receipt still convert mana stones to meso.
        self.league_ports()
        self.h.lua.execute('''
            local r=receipt(2);r.leagueScore={total=999}
            v:OpenFinalSettlement(r);assert(v.SettlementMesoLabel.Text~='최종점수')
            advance(4.5);assert(vrfIndex('COMPLETE phase=MESO') and v.SettlementMesoAmount.Text=='400')
            assert(not vrfIndex('LEAGUE_VANISH'))
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
