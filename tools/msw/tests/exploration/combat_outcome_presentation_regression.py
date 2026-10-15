"""Execute authored closing, committed injury projection and map-only loss feedback."""
import sys
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class CombatOutcomeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualCombatOutcomePresenterLogic', None)
        self.h.load_class('PlacementCombatPresenterLogic', {'BeginOutro', 'FinishOutro', 'OnUpdate', 'UpdateHealthTrail', 'BuildPresenterContext'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', {'Install', 'GetContext', 'QueueImpact', 'ReleasePassiveEffects', 'ClearImpactEffects'})
        self.h.load_class('ManualExplorationProjectionPolicyLogic', {'ProjectClientCombatDefeat'})
        self.h.load_class('ManualRewardSummaryHandoffLogic', {'PresentStaged', 'Consume'})
        self.h.load_class('BossVictoryOverlayLogic', {'HasStaged', 'StageVictory'})
        def normalize(text):
            # Mirrors PresentationCopyCatalogLogic:NormalizeText — whitespace-sensitive
            # Locale*Data cells keep literal CSV transport quotes that the client strips.
            text = text or ''
            if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
                text = text[1:-1]
            return text.replace('\\n', '\n')

        locale = {}
        for path in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('Locale*Data.csv'):
            with path.open(encoding='utf-8-sig', newline='') as stream:
                locale.update({row['Key']: normalize(row['ko']) for row in csv.DictReader(stream)})
        self.h.lua.globals()._PresentationCopyCatalogLogic = self.h.lua.table_from(
            {'Text': lambda _, key: locale.get(key, key)})
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            Vector3={zero={x=0,y=0,z=0}}
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            _UILogic={SetSiblingIndex=function() end}
            _EntityService={Destroy=function(_,e) e.destroyed=true end}
            _CombatReplayDirectorLogic={Speed=1,IsPaused=false}
            _UITransitionLogic={State='IDLE'}
            _UITransitionStyleSupportLogic={IsBusy=function() return false end}
            _UITransitionStatusLogic={IsIdle=function() return _UITransitionLogic.State=='IDLE' end}
            _UIScreenStateLogic={CurrentScreen='NODE',Navigate=function(_,action) navigation=action end}
            _CharacterLifecycleCatalogLogic={GetOrderedInjuryCauses=function() return {} end}
            function entity()
                local e={Enable=true, UITransformComponent={}, CanvasGroupComponent={GroupAlpha=1},
                    TextGUIRendererComponent={},children={}}
                function e:GetChildByName(name)
                    if not self.children[name] then self.children[name]=entity() end
                    return self.children[name]
                end
                return e
            end
            _SpawnService={SpawnByEntity=function() return entity() end}
            _ManualExplorationProjectionPolicyLogic.SupportApplyInventoryCell=function() end
            _ManualExplorationInventoryPresentationLogic={ApplyInventoryCell=function() end}
            p=_PlacementCombatPresenterLogic
            fx=_PlacementCombatEffectsPresenterLogic
            fx:Install('default', p:BuildPresenterContext())
            p.Units={}; p.Active=true; p.ImpactEffects={}; p.OutcomePanel=entity()
            p.OutroStarted=false; p.OutroFinished=false; p.OutroArmed=false
            p.Generation=1; finished=0; sounds=0
            p.CompletionCallback=function() finished=finished+1 end
            function p:Find() return nil end
            function fx:ResetSkillEffect() end
            function fx:ReleaseMotion() end
            function fx:RestoreLocomotion() end
            _AudioCueLogic={Play=function() sounds=sounds+1 end}
            f=_ManualCombatOutcomePresenterLogic
            f.EffectLayer=entity(); f.EffectTemplate=entity(); f.Notice=entity()
            view={Run={runId='RUN'},SessionActive=true,ScreenRoot=entity(),
                InventoryRows={{resourceId='low_ore',quantity=5}}}
            view._T={InventoryCellRows={}}
            _ManualExplorationUILogic=view
            f:Install('default', {
                GetRun=function() return view.Run end,
                GetManual=function() return view.Manual end,
                GetSessionActive=function() return view.SessionActive end,
                GetTemp=function() return view._T end,
                GetPlayerParty=function() return view.PlayerParty end,
                ScreenRoot=view.ScreenRoot,
                IsPlacementCombatActive=function() return p.Active end })
            f:UseRun('RUN')
        ''')

    def run_lua(self, source):
        self.h.lua.execute(source)

    def test_boss_closing_is_short_paused_scaled_and_exactly_once(self):
        self.run_lua('''
            p.Units.boss={boss=true}
            p:BeginOutro({winner='PARTY'})
            local seconds=_UIPresentationRuleCatalogLogic:GetNumber('BOSS_VICTORY_OUTRO_SECONDS')
            assert(p.OutroRemaining==seconds and finished==0 and sounds==0)
            _CombatReplayDirectorLogic.IsPaused=true
            p:OnUpdate(2); assert(finished==0)
            _CombatReplayDirectorLogic.IsPaused=false
            _CombatReplayDirectorLogic.Speed=4
            -- Outro playback is deliberately capped at 1.5x even when the replay runs at 4x.
            p:OnUpdate(seconds/1.5-0.01); assert(finished==0)
            p:OnUpdate(0.02); assert(finished==1)
            p:FinishOutro(); p:BeginOutro({winner='PARTY'}); assert(finished==1 and sounds==0)
        ''')

    def test_staged_boss_recap_owns_fanfare_without_skipping_outro(self):
        self.run_lua('''
            _UtilLogic.ElapsedSeconds=10
            _BossVictoryOverlayLogic:StageVictory({bossInstanceId='boss',rows={{partyId='P01'}}})
            p.Units.boss={boss=true}
            p:BeginOutro({winner='PARTY'})
            local seconds=_UIPresentationRuleCatalogLogic:GetNumber('BOSS_VICTORY_OUTRO_SECONDS')
            assert(p.OutroRemaining==seconds and finished==0 and sounds==0,
                'staged recap duplicated fanfare or bypassed closing')
            p:OnUpdate(seconds+0.01)
            assert(finished==1 and sounds==0)
        ''')

    def test_skip_omits_sound_and_wait(self):
        self.run_lua("p:BeginOutro({winner='MONSTER',suppressAudio=true}); assert(finished==1 and sounds==0)")

    def test_completed_shared_replay_uses_committed_defeat_without_waiting_for_live_chunks(self):
        self.run_lua('''
            view.Manual={combatDefeat={latest={newHeavyCount=1,defeatKind='BOSS'}}}
            view.PlayerParty={partyId='P01',journalSequence=7}
            local result={replay={streamMode='LIVE',terminal=true,winner='MONSTER'}}
            local plan={action='REPLAY',ownedClientActionId='auto:boss:1',
                payloadJson=_HttpService:JSONEncode(result)}
            f:StageCommand('default',plan,result)
            assert(f.Pending and not f.Pending.live and f.Pending.confirmed)
            assert(f.Pending.defeat==view.Manual.combatDefeat.latest)
            local payload=_HttpService:JSONDecode(plan.payloadJson)
            assert(payload.replay.defeatPresentation.newHeavyCount==1)
        ''')

    def test_invasion_withdrawal_has_neutral_copy_no_defeat_audio_and_completes_once(self):
        self.run_lua('''
            p.Units.boss={boss=true}
            p:BeginOutro({winner='CANCELLED',reason='INVASION'})
            assert(p.OutcomePanel:GetChildByName('Title').TextGUIRendererComponent.Text
                ==_PresentationCopyCatalogLogic:Text('ui.combat.placement.ended'))
            assert(p.OutcomePanel:GetChildByName('Detail').TextGUIRendererComponent.Text
                ==_PresentationCopyCatalogLogic:Text('ui.manual.invasion.boss_withdrawn'))
            assert(p.OutroArmed and finished==0 and sounds==0)
            p:OnUpdate(1.2)
            assert(finished==1 and sounds==0)
            p:FinishOutro();assert(finished==1)
        ''')

    def test_late_cues_are_consumed_after_outro_and_skip_finishes_once(self):
        self.run_lua('''
            p:BeginOutro({winner='PARTY'})
            assert(fx:QueueImpact('default', {type='DAMAGE',targetId='a',amount=99}))
            assert(fx:QueueImpact('default', {type='HEAL',targetId='a',amount=99}))
            assert(finished==0)
            assert(fx:QueueImpact('default', {type='END',suppressAudio=true}))
            assert(fx:QueueImpact('default', {type='END',suppressAudio=true}))
            assert(finished==1)
        ''')

    def test_replacement_during_native_cleanup_cannot_arm_old_outro(self):
        self.run_lua('''
            p.Units.a={}
            function fx:RestoreLocomotion() p.Generation=2; p.Active=false end
            p:BeginOutro({winner='PARTY'})
            assert(not p.OutroArmed and finished==0 and sounds==0)
        ''')

    def test_projection_exposes_names_severity_and_newness_not_rolls(self):
        self.run_lua('''
            manual={combatDefeatPolicy={algorithm='player-combat-injury-v3'},
                lastCombatDefeat={battleKey='B',defeatKind='MONSTER',newHeavyCount=1},
                resolvedCombatInjuries={['B:A']={severity='HEAVY',roll=42}}}
            party={snapshots={{characterId='A',displayName='가온',injurySeverity='HEAVY'},
                {characterId='B',displayName='나래',injurySeverity='LIGHT'},
                {characterId='C',displayName='다온',injurySeverity='NONE'}}}
            out=_ManualExplorationProjectionPolicyLogic:ProjectClientCombatDefeat(manual,party).latest
            assert(out.injuryResolved and out.members[1].newInjury and out.members[1].severity=='HEAVY')
            assert(not out.members[2].newInjury and out.members[2].severity=='LIGHT')
            assert(out.battleKey==nil and out.members[1].roll==nil)
            text=f:InjuryText(out)
            assert(text:find('가온 중상',1,true) and text:find('나래 경상',1,true))
            assert(not text:find('다온',1,true))
        ''')

    def test_missing_member_name_is_localized_only_by_client_presenter(self):
        self.run_lua('''
            _PresentationCopyCatalogLogic={Text=function() error('server called client localization') end}
            local manual={combatDefeatPolicy={algorithm='player-combat-injury-v3'},
                lastCombatDefeat={battleKey='B'}}
            local party={snapshots={{injurySeverity='HEAVY'},
                {characterId='B',displayName='Named',injurySeverity='LIGHT'}}}
            local projected=_ManualExplorationProjectionPolicyLogic:ProjectClientCombatDefeat(manual,party).latest
            assert(projected.members[1].displayName==nil and projected.members[1].severity=='HEAVY')
            assert(projected.members[2].displayName=='Named')
            -- Native translation is a port; actual client fallback/formatting executes.
            _PresentationCopyCatalogLogic.Text=function(_,key) return '['..key..']' end
            local rendered=f:InjuryText(projected)
            assert(rendered:find('[ui.manual.projection.member_fallback]',1,true))
            assert(rendered:find('Named',1,true))
        ''')

    def test_no_injury_and_unresolved_legacy_are_distinct(self):
        self.run_lua('''
            assert(f:InjuryText({injuryResolved=true,members={{severity='NONE'}}})=='부상자 없음')
            assert(f:InjuryText({injuryResolved=false}):find('정산',1,true))
        ''')

    def stage_boss_replay(self, replay):
        self.run_lua('''
            view.Manual={combatDefeat={latest={kind='RIVAL',injuryResolved=true,
                members={{displayName='Old',severity='LIGHT',newInjury=true}}}}}
            view.PlayerParty={journalSequence=7}
            plan={action='REPLAY',ownedClientActionId='BOSS-ACTION',payloadJson='{}'}
        ''' + "replay=" + replay + '''
            f:StageCommand('default',plan,{replay=replay})
        ''')

    def test_boss_preparation_does_not_schedule_defeat_notice(self):
        self.stage_boss_replay("{preparation=true,presentationKind='BOSS'}")
        self.run_lua('assert(f.Pending==nil)')

    def test_unknown_finite_result_is_not_defeat(self):
        self.stage_boss_replay("{presentationKind='MONSTER'}")
        self.run_lua('assert(f.Pending==nil)')

    def test_live_boss_victory_cancels_notice_after_real_outro(self):
        self.stage_boss_replay("{streamMode='LIVE',presentationKind='BOSS'}")
        self.run_lua('''
            assert(f.Pending~=nil and not f.Pending.ready and f.Pending.defeat==nil)
            f:ArmReturn(); assert(not f.Pending.ready)
            p.Units.boss={boss=true}
            p:BeginOutro({winner='PARTY'})
            f:ArmReturn()
            p.Active=false; f.Notice.Enable=false
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
            f:OnUpdate(0.1)
            assert(f.Pending==nil and not f.Notice.Enable and f.NoticeRemaining==0)
        ''')

    def test_live_defeat_uses_new_map_projection_not_previous_defeat(self):
        self.stage_boss_replay("{streamMode='LIVE',presentationKind='BOSS'}")
        self.run_lua('''
            p:BeginOutro({winner='MONSTER'})
            f:ArmReturn()
            assert(f.Pending.ready and f.Pending.defeat==nil)
            view.Manual.combatDefeat.latest={kind='BOSS',injuryResolved=true,routed=true,
                members={{displayName='New',severity='HEAVY',newInjury=true}}}
            p.Active=false; _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
            f:OnUpdate(0.1)
            local text=f.Notice:GetChildByName('Text').TextGUIRendererComponent.Text
            assert(f.Notice.Enable and text:find('New',1,true))
            assert(not text:find('Old',1,true))
            assert(text:find('전투 패배',1,true))
            assert(not text:find('부상 결과는 탐험 정산',1,true))
            f.Notice.Enable=false; f.NoticeRemaining=0
            f:ArmReturn(); f:OnUpdate(0.1); assert(not f.Notice.Enable)
        ''')

    def test_finite_defeat_keeps_committed_projection(self):
        self.run_lua('''
            view.Manual={combatDefeat={latest={kind='RIVAL',injuryResolved=true,members={}}}}
            view.PlayerParty={journalSequence=8}
            local replay={winner='RIVAL'}
            f:StageCommand('default',{action='REPLAY',ownedClientActionId='FINITE',payloadJson='{}'},
                {replay=replay})
            assert(f.Pending.confirmed and f.Pending.defeat==view.Manual.combatDefeat.latest)
            f:ArmReturn(); assert(f.Pending.ready)
        ''')

    def test_losses_wait_for_map_then_preserve_partial_stack_and_dedupe(self):
        self.run_lua('''
            summary={runId='RUN',sourceActionId='ACT',rows={{kind='RESOURCE_ITEM',resourceId='low_ore',quantity=-5},
                {kind='MATERIAL',itemKey='MATERIAL:x',templateId='x',quantity=-1}}}
            assert(f:StageLoss(summary))
            f:OnUpdate(2); assert(#f.Active==0 and f.Pending~=nil)
            p.Active=false; _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
            _UITransitionLogic.State='CROSS_FADING'
            f:OnUpdate(1); assert(#f.Active==0)
            _UITransitionLogic.State='IDLE'
            f:OnUpdate(0.2); assert(#f.Active==2 and f.Pending==nil)
            local q=f.Active[1].entity:GetChildByName('Quantity').TextGUIRendererComponent
            assert(q.Text=='-5' and q.FontSize==44 and q.FontColor.r==1)
            assert(view.InventoryRows[1].quantity==5)
            assert(f.Active[1].entity.CanvasGroupComponent.GroupAlpha<1)
            assert(f.Active[1].entity.UITransformComponent.anchoredPosition.y>f.Active[1].y)
            f:StageLoss(summary); f:OnUpdate(0.1); assert(#f.Active==2)
            f:OnUpdate(2); assert(#f.Active==0)
            f:StageLoss(summary); f:OnUpdate(0.1); assert(#f.Active==0)
        ''')

    def test_run_change_discards_old_feedback_and_screen_exit_cleans_clones(self):
        self.run_lua('''
            p.Active=false; _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
            summary={runId='RUN',sourceActionId='ACT',rows={{kind='RESOURCE_ITEM',resourceId='low_ore',quantity=-5}}}
            f:StageLoss(summary); f:OnUpdate(0.1); local e=f.Active[1].entity
            view.ScreenRoot.Enable=false; f:OnUpdate(0.1); assert(e.destroyed and #f.Active==0)
            f:StageLoss(summary); view.Run.runId='NEXT'; f:OnUpdate(0.1)
            assert(f.Pending==nil and f.RunId=='NEXT')
            assert(not f:StageLoss(summary))
        ''')

    def test_routed_loss_finishes_bag_effect_before_settlement_resume(self):
        self.run_lua('''
            p.Active=false; _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
            f:StageLoss({runId='RUN',sourceActionId='ROUT',rows={{kind='RESOURCE_ITEM',resourceId='low_ore',quantity=-5}}})
            assert(f:DeferSettlement())
            f:OnUpdate(0.2); assert(#f.Active==1 and f.AwaitSettlement and navigation==nil)
            f:OnUpdate(1.1); assert(#f.Active==0 and not f.AwaitSettlement and navigation=='RESUME_MANUAL')
            assert(not f:DeferSettlement())
        ''')

    def test_loss_journal_keeps_each_item_and_committed_injury(self):
        self.h.load_class('ExplorationJournalPresenterLogic', {'BuildJournalRows', 'AppendJournalLine', 'FormatRow'})
        self.run_lua('''
            local j=_ExplorationJournalPresenterLogic
            j.Grid={CellSize={x=1264}}; j.RowText=nil
            j.Copy=function(_,key) return key end
            _GrowthItemCatalogLogic={GetSnapshot=function() return {} end}
            _ManualExplorationPresentationCatalogLogic={GetRecoveredResourcePresentation=function() return {label='철광석'} end}
            local rows=j:BuildJournalRows({{nodeId='N01',kind='RIVAL_LOSS',details={
                defeat={injuryResolved=true,members={{displayName='전사',severity='LIGHT',newInjury=true}}},
                rows={{kind='RESOURCE_ITEM',resourceId='low_ore',quantity=-5},
                    {kind='MATERIAL',displayName='마법 가루',templateId='dust',quantity=-2}}}}})
            assert(#rows==4)
            assert(rows[2].text:find('전사 경상',1,true))
            assert(rows[3].text=='손실: 철광석 -5')
            assert(rows[4].text=='손실: 마법 가루 -2')
        ''')

    def test_rival_loss_handoff_returns_to_map_instead_of_reward_popup(self):
        self.run_lua('''
            h=_ManualRewardSummaryHandoffLogic
            h.PendingSummary={sourceKind='RIVAL',outcome='LOSS',runId='RUN',sourceActionId='A',rows={}}
            assert(h:PresentStaged() and navigation=='RESUME_MANUAL')
            assert(h.PendingSummary==nil and not h:PresentStaged())
        ''')

    def test_event_battle_victory_ends_like_a_monster_battle(self):
        # 2026-10-15: an event choice that turned into a battle keeps an EVENT reward window, but its loot is
        # the battle's drops; after the replay it returns to the map without the item-list popup.
        self.run_lua('''
            _ManualExplorationMapGraphPresenterLogic={GetContext=function() return {GetRun=function()
                return {runId='RUN',state='ACTIVE_WAITING_INPUT',version=3} end} end}
            _HttpService={JSONEncode=function() return '{}' end}
            h=_ManualRewardSummaryHandoffLogic
            for _,kind in ipairs({'EVENT','MONSTER'}) do
                navigation=nil
                h.PendingSummary={sourceKind=kind,outcome='WIN',runId='RUN',version=3,sourceActionId='A',rows={{kind='ITEM'}}}
                h._T.replayStaged=true
                assert(h:PresentStaged() and navigation=='RESUME_MANUAL', kind)
            end
            -- Outside a replay (a plain event reward) the popup still opens.
            navigation=nil
            h.PendingSummary={sourceKind='EVENT',runId='RUN',version=3,sourceActionId='A',rows={{kind='ITEM'}}}
            h._T.replayStaged=false
            assert(h:PresentStaged() and navigation=='OPEN_REWARD_SUMMARY')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
