"""Event-started battles: ambush notice, then the same encounter intro as monster-node battles (2026-10-15).

A monster node or rival attack starts the intro at the confirm press. An event choice cannot know a battle
follows (the server rolls the ambush), so the response carrying the battle preparation first shows a
one-button "몬스터의 매복에 당했습니다!" notice with the event's own failure story over the event scene; its
confirm starts the intro and routes the prepared battle, which waits behind the intro like the press case.
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class EventBattleIntroRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            _HttpService={JSONEncode=function(_,v) return 'json' end}
        ''')
        self.h.load_class('ManualExplorationRequestViewPolicyLogic', {'PlanCommandPresentation', 'AttachImmediateRewardSummary',
                                                                     'ClassifyRetreatOutcome'})
        self.h.load_class('ManualExplorationMapGraphRequestPresenterLogic',
                          {'SupportPresentCommandResult', 'SupportPresentEventAmbush', 'SupportBeginEventAmbushBattle',
                           'SupportPresentBattleNotice', 'SupportPresentCommandBranch', 'SupportPresentRetreatSucceeded'})

    def plan(self, command, kind, last=None):
        return self.lua.execute('''
            local command, kind, last = ...
            local p=_ManualExplorationRequestViewPolicyLogic:PlanCommandPresentation(
                {run={combatPreparation={preparation=true,presentationKind=kind}},
                 lastEventResult=last and {eventId=last,choice='CHOICE_2',resolution={success=false}} or nil},
                'raw', command, {eventId='evt_predator_tracks'}, nil)
            return p.action, p.battleIntroSource, p.eventAmbush and p.eventAmbush.eventId or nil
        ''', command, kind, last)

    def test_preparation_from_a_battle_starting_command_requests_the_intro(self):
        self.assertEqual(self.plan('EVENT_CHOICE', 'MONSTER', 'evt_abandoned_cart'), ('REPLAY', 'EVENT_CHOICE', 'evt_abandoned_cart'))
        # Without the server's event result the active event still names the story.
        self.assertEqual(self.plan('EVENT_CHOICE', 'MONSTER'), ('REPLAY', 'EVENT_CHOICE', 'evt_predator_tracks'))
        self.assertEqual(self.plan('NODE_FUNCTION_CHOICE', 'MONSTER'), ('REPLAY', 'NODE_FUNCTION_CHOICE', None))
        self.assertEqual(self.plan('ENCOUNTER_CHOICE', 'RIVAL'), ('REPLAY', 'ENCOUNTER_CHOICE', None))
        # Boss preparations keep their own presentation; placement retries and replay acks are not new battles.
        self.assertEqual(self.plan('EVENT_CHOICE', 'BOSS'), ('REPLAY', None, None))
        self.assertEqual(self.plan('START_COMBAT', 'MONSTER'), ('REPLAY', None, None))
        self.assertEqual(self.plan('ACK_BATTLE_REPLAY', 'MONSTER'), ('REPLAY', None, None))

    def test_ambush_notice_holds_the_event_scene_and_its_confirm_opens_the_intro_then_the_battle(self):
        self.lua.execute('''
            active=false; begun={}; aborted=nil; navigated=nil; notice=nil; released=nil
            _BattleTransitionOverlayLogic={IsIntroActive=function() return active end,
                Abort=function(_,r) aborted=r end}
            _ManualCombatOutcomePresenterLogic={StageCommand=function() end}
            _ExpeditionPresentationSinkLogic={ReleaseCombatPresentation=function() end}
            _UIScreenStateLogic={ManualRewardUnderlay=false,CurrentScreen='MANUAL_DUNGEON',
                Navigate=function(_,a,p) navigated={a,p} end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _ManualExplorationActivityPresenterLogic={GetEventResultStory=function(_,r) return 'story:'..r.eventId end}
            _NoticePopupLogic={ShowNotice=function(_,n) notice=n; return true end}
            plan=nil
            _ManualExplorationRequestViewPolicyLogic={GetPendingCommand=function() return 'EVENT_CHOICE' end,
                PlanCommandPresentation=function() return plan end}
            temp={}; reset=nil
            ctx={ScreenRoot={Enable=true},ActivityRoot={Enable=true},GetRequestPhase=function() return 'COMMAND:EVENT_CHOICE' end,
                GetActiveActivity=function() return nil end,GetPlayerParty=function() return nil end,
                GetRun=function() return {runId='R',version=7} end,GetBridge=function() return nil end,
                GetTemp=function() return temp end,SetPendingRivalOrigins=function() end,
                ResetTransientPresentation=function(r) reset=r end,
                BeginBattleIntro=function(source) table.insert(begun,source); active=true; return true end}
            local p=_ManualExplorationMapGraphRequestPresenterLogic
            p.GetContext=function() return ctx end
            p.SupportStageRewardSummary=function() end
            p.SupportReleasePendingCommand=function(_,_,_,leaves) released=leaves end
            p.SupportPresentRivalRetreatNotice=function() end
            plan={action='REPLAY',payloadJson='prep',battleIntroSource='EVENT_CHOICE',
                eventAmbush={eventId='evt_abandoned_cart'}}
            p:SupportPresentCommandResult('default',{},'raw')
            assert(notice~=nil and notice.message=='ui.manual.event.ambush_title\\nstory:evt_abandoned_cart', tostring(notice and notice.message))
            assert(notice.onCancel==nil and notice.reason=='MANUAL_EVENT_AMBUSH','single confirm button')
            assert(#begun==0 and navigated==nil and aborted==nil and reset==nil,'nothing starts before the confirm')
            assert(ctx.ScreenRoot.Enable==true and released==true and temp.EventAmbushPending==true,'event scene held, input locked')
            notice.onConfirm()
            assert(#begun==1 and begun[1]=='EVENT_CHOICE','confirm opens the battle intro')
            assert(navigated[1]=='START_MANUAL_REPLAY' and navigated[2]=='prep','prepared battle routed behind the intro')
            assert(ctx.ScreenRoot.Enable==true and temp.EventAmbushPending==nil,'the intro clears the scene once black')
            notice.onConfirm(); assert(#begun==1,'a second confirm cannot start another battle')
        ''')

    def test_confirm_without_intro_and_after_leaving_the_dungeon(self):
        self.lua.execute('''
            navigated=nil; reset=nil
            _BattleTransitionOverlayLogic={IsIntroActive=function() return false end}
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',Navigate=function(_,a,p) navigated={a,p} end}
            temp={EventAmbushPending=true}
            ctx={ScreenRoot={Enable=true},GetTemp=function() return temp end,GetBridge=function() return nil end,
                ResetTransientPresentation=function(r) reset=r end,BeginBattleIntro=function() return false end}
            local p=_ManualExplorationMapGraphRequestPresenterLogic
            -- Reduced motion: no intro, the plain black cover route clears the scene.
            p:SupportBeginEventAmbushBattle(ctx,'prep')
            assert(reset=='EVENT_AMBUSH' and ctx.ScreenRoot.Enable==false and navigated[1]=='START_MANUAL_REPLAY')
            -- Another screen took over while the notice was up: resuming the run reopens the preparation.
            navigated=nil; temp.EventAmbushPending=true; _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
            p:SupportBeginEventAmbushBattle(ctx,'prep')
            assert(navigated==nil and temp.EventAmbushPending==nil)
        ''')

    def test_retreat_outcome_classification(self):
        # 2026-10-18: an outrun retreat ends in a battle; a getaway leaves the encounter; a cornered squad stays.
        self.lua.execute('''
            party=nil
            _ManualExplorationMapViewPolicyLogic={GetPlayerParty=function() return party end}
            local p=_ManualExplorationRequestViewPolicyLogic
            party={pendingEncounter={kind='SQUAD'}}
            assert(p:ClassifyRetreatOutcome({run={combatPreparation={}}},{})=='FAILED')
            assert(p:ClassifyRetreatOutcome({replay={},run={}},{})=='FAILED')
            assert(p:ClassifyRetreatOutcome({run={}},{})=='','cornered squad keeps choosing')
            party={pendingEncounter={kind='NONE'}}
            assert(p:ClassifyRetreatOutcome({run={}},{})=='SUCCESS')
        ''')

    def test_outrun_retreat_holds_the_battle_behind_a_notice(self):
        self.lua.execute('''
            active=false; begun={}; navigated=nil; notice=nil; released=nil
            _BattleTransitionOverlayLogic={IsIntroActive=function() return active end,Abort=function() end}
            _ManualCombatOutcomePresenterLogic={StageCommand=function() end}
            _ExpeditionPresentationSinkLogic={ReleaseCombatPresentation=function() end}
            _UIScreenStateLogic={ManualRewardUnderlay=false,CurrentScreen='MANUAL_DUNGEON',
                Navigate=function(_,a,p) navigated={a,p} end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _NoticePopupLogic={ShowNotice=function(_,n) notice=n; return true end}
            plan=nil
            _ManualExplorationRequestViewPolicyLogic={GetPendingCommand=function() return 'ENCOUNTER_CHOICE' end,
                PlanCommandPresentation=function() return plan end}
            temp={RetreatFailedNotice=true}
            ctx={ScreenRoot={Enable=true},ActivityRoot={Enable=false},GetRequestPhase=function() return 'COMMAND:ENCOUNTER_CHOICE' end,
                GetActiveActivity=function() return nil end,GetPlayerParty=function() return nil end,
                GetRun=function() return {runId='R',version=9} end,GetBridge=function() return nil end,
                GetTemp=function() return temp end,SetPendingRivalOrigins=function() end,
                ResetTransientPresentation=function() end,
                BeginBattleIntro=function(source) table.insert(begun,source); active=true; return true end}
            local p=_ManualExplorationMapGraphRequestPresenterLogic
            p.GetContext=function() return ctx end
            p.SupportStageRewardSummary=function() end
            p.SupportReleasePendingCommand=function(_,_,_,leaves) released=leaves end
            p.SupportPresentRivalRetreatNotice=function() end
            plan={action='REPLAY',payloadJson='prep',battleIntroSource='ENCOUNTER_CHOICE'}
            p:SupportPresentCommandResult('default',{},'raw')
            assert(notice~=nil and notice.message=='ui.manual.retreat_failed' and notice.reason=='MANUAL_RETREAT_FAILED')
            assert(#begun==0 and navigated==nil and released==true and temp.EventAmbushPending==true)
            notice.onConfirm()
            assert(#begun==1 and begun[1]=='ENCOUNTER_CHOICE' and navigated[1]=='START_MANUAL_REPLAY')
            -- An already resolved battle (no intro source) waits for the notice too and opens the encounter intro.
            begun={}; active=false; notice=nil; navigated=nil; temp.RetreatFailedNotice=true
            plan={action='REPLAY',payloadJson='done'}
            p:SupportPresentCommandResult('default',{},'raw')
            assert(notice~=nil and notice.reason=='MANUAL_RETREAT_FAILED' and #begun==0 and navigated==nil)
            notice.onConfirm()
            assert(begun[1]=='ENCOUNTER_CHOICE' and navigated[2]=='done')
            plan={action='REPLAY',payloadJson='prep',battleIntroSource='ENCOUNTER_CHOICE'}
            -- A rival attack (not a retreat) still starts the intro at once.
            begun={}; active=false; notice=nil; temp.RetreatFailedNotice=nil
            p:SupportPresentCommandResult('default',{},'raw')
            assert(notice==nil and #begun==1)
            -- A getaway says so.
            p:SupportPresentRetreatSucceeded(ctx)
            assert(notice.message=='ui.manual.retreat_succeeded' and notice.onConfirm==nil)
        ''')

    def test_other_response_battles_still_start_the_intro_at_once(self):
        self.lua.execute('''
            active=false; begun={}; aborted=nil
            _BattleTransitionOverlayLogic={IsIntroActive=function() return active end,Abort=function(_,r) aborted=r end}
            _ManualCombatOutcomePresenterLogic={StageCommand=function() end}
            _ExpeditionPresentationSinkLogic={ReleaseCombatPresentation=function() end}
            _UIScreenStateLogic={ManualRewardUnderlay=false,CurrentScreen='MANUAL_DUNGEON',Navigate=function() end}
            plan=nil
            _ManualExplorationRequestViewPolicyLogic={GetPendingCommand=function() return 'MOVE_PARTY' end,
                PlanCommandPresentation=function() return plan end}
            ctx={ScreenRoot={Enable=true},ActivityRoot={Enable=true},GetRequestPhase=function() return 'COMMAND:MOVE_PARTY' end,
                GetActiveActivity=function() return nil end,GetPlayerParty=function() return nil end,GetBridge=function() return nil end,
                GetTemp=function() return {} end,SetPendingRivalOrigins=function() end,ResetTransientPresentation=function() end,
                BeginBattleIntro=function(source) table.insert(begun,source); active=true; return true end}
            local p=_ManualExplorationMapGraphRequestPresenterLogic
            p.GetContext=function() return ctx end
            p.SupportStageRewardSummary=function() end
            p.SupportReleasePendingCommand=function() end
            p.SupportPresentRivalRetreatNotice=function() end
            plan={action='REPLAY',payloadJson='x',battleIntroSource='MOVE_PARTY'}
            p:SupportPresentCommandResult('default',{},'raw')
            assert(#begun==1 and begun[1]=='MOVE_PARTY' and ctx.ScreenRoot.Enable==true and aborted==nil)
        ''')


if __name__ == '__main__':
    unittest.main()
