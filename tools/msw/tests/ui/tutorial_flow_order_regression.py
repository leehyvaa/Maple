"""Onboarding order: first expedition first, scout visit last.

Runs the authored TutorialStepData catalog and TutorialFlowLogic step machine in Lua 5.4.
Screen rendering, dimmer geometry and server persistence are outside this fixture.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class TutorialFlowOrderRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/TutorialStepData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            rows = list(csv.DictReader(source))
        dataset = self.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, column: rows[index - 1].get(column, ""),
        })
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": lambda _, name: dataset})
        self.h.load_class("UIPresentationFeatureCatalogLogic", {"BuildTutorialCatalog"})
        self.h.load_class("TutorialFlowLogic", {
            "ApplySnapshot", "ObserveNavigation", "ObserveSignal", "OnUpdate", "ScheduleReturnHome"})
        self.lua.execute("""
            log = log or function() end
            log_warning = log_warning or function() end
            timers, nextTimer, navigations, notices, closed = {}, 0, {}, {}, 0
            _TimerService = {
                SetTimerOnce = function(_, fn, delay) nextTimer = nextTimer + 1; timers[nextTimer] = fn; return nextTimer end,
                SetTimerRepeat = function(_, fn, delay) nextTimer = nextTimer + 1; return nextTimer end,
                ClearTimer = function(_, id) timers[id] = nil end }
            function fireTimers()
                local pending = timers; timers = {}
                for _, fn in pairs(pending) do fn() end
            end
            _UIScreenStateLogic = { CurrentScreen = "PRODUCT_HOME",
                Navigate = function(_, action) table.insert(navigations, action) end }
            _UITransitionStatusLogic = { IsIdle = function() return true end }
            _SkillLoadoutUILogic = { PendingId = "", IsOpen = true,
                Close = function(self) self.IsOpen = false; closed = closed + 1 end }
            _QuestAchievementUILogic = { IsObjectiveClaimed = function() return false end }
            cardBlocking = false
            _OnboardingPresentationGateLogic = { IsScreenSettled = function() return true end,
                IsIntroBlocking = function() return cardBlocking end, HelpOpen = false,
                LocalizedOrRaw = function(_, v) return v end }
            _FeatureIntroCardLogic = { IsBlockingTutorial = function() return cardBlocking end }
            _HelpOverlayLogic = { IsOpen = function() return false end }
            _NoticePopupLogic = { Show = function(_, text, reason) table.insert(notices, reason) end }
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            _UIPresentationRuleCatalogLogic = { GetNumber = function() return 0.2 end }
            local flow = _TutorialFlowLogic
            local catalog = _UIPresentationFeatureCatalogLogic:BuildTutorialCatalog()
            assert(catalog ~= nil, "TutorialStepData failed catalog validation")
            flow.StepsByFlow, flow.StepIndexById = catalog.stepsByFlow, catalog.stepIndexById
            flow.TargetHandlers, flow.TargetEntities, flow.Targets = {}, {}, {}
            flow.TutorialRoot = { Enable = false }
            flow.Ready, flow.GrantGeneration = true, 1
            flow._T.requestTimeoutSeconds = 15
            persisted = {}
            flow.Persist = function(self) table.insert(persisted, self.ActiveStepId) end
            flow.Hide = function(self) self.TutorialRoot.Enable = false end
            flow.ResolveTarget = function() return nil end
            flow.ScheduleTargetRetry = function() end
            flow.ClearTargetRetry = function() end
        """)

    def test_flow_starts_with_first_expedition_and_ends_at_scout(self):
        self.lua.execute("""
            local steps = _TutorialFlowLogic.StepsByFlow.FLOW_MAIN
            assert(steps[1].stepId == "ENTER_EXPEDITION", steps[1].stepId)
            assert(steps[#steps].stepId == "VISIT_SCOUT" and steps[#steps].expectedAction == "OPEN_SCOUT")
            assert(steps[#steps - 1].stepId == "RETURN_HOME_AFTER_EQUIP")
            assert(steps[#steps - 2].stepId == "EQUIP_SKILL_STONE")
            for _, step in ipairs(steps) do
                assert(step.requiredScreen ~= "SCOUT" or step.stepId == "VISIT_SCOUT", "scout step before the end")
            end
        """)

    def test_member_cards_only_select_and_onboarding_moves_to_the_quick_detail_button(self):
        h = create_harness()
        h.load_class("MaintenanceDetailLayoutLogic", {"SelectCard", "NavigateDetail"})
        h.load_class("TutorialFlowLogic", {"ResolveTarget"})
        h.load_class("UIPresentationFeatureCatalogLogic", {"IsAllowedTutorialTarget"})
        h.lua.execute("""
            local layout, flow = _MaintenanceDetailLayoutLogic, _TutorialFlowLogic
            local selected, selections = 'other', 0
            local card, detail = {}, {}
            local routes = {}
            layout.Members = {{characterId='char-mage'}, {characterId='other'}}
            layout.InstalledContexts = {maintenance={
                GetSelectedCharacterId=function() return selected end,
                SelectCharacter=function(id) selected=id; selections=selections+1 end}}
            layout.SelectedCharacter=function() return {characterId=selected} end
            layout.FindCardEntity=function(_, id) assert(id=='char-mage'); return card end
            _EntityService={GetEntityByPath=function(_, path)
                assert(path=='/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/Gallery/Quick/Detail')
                return detail end}
            _UIScreenStateLogic={Navigate=function(_, action, payload)
                table.insert(routes,{action=action,payload=payload}) end}
            flow.Targets={}
            assert(_UIPresentationFeatureCatalogLogic:IsAllowedTutorialTarget('MANAGEMENT.DETAIL:char-mage'))
            assert(not _UIPresentationFeatureCatalogLogic:IsAllowedTutorialTarget('MANAGEMENT.DETAIL:'))
            assert(flow:ResolveTarget('MANAGEMENT.DETAIL:char-mage')==card)
            -- FIRST follows the gallery's first card (here char-mage) through the same card -> Detail switch.
            assert(flow:ResolveTarget('MANAGEMENT.DETAIL:FIRST')==card)
            layout:SelectCard(1)
            assert(selected=='char-mage' and selections==1 and #routes==0)
            assert(flow:ResolveTarget('MANAGEMENT.DETAIL:char-mage')==detail)
            assert(flow:ResolveTarget('MANAGEMENT.DETAIL:FIRST')==detail)
            layout:SelectCard(1); layout:SelectCard(1); layout:SelectCard(99)
            assert(selections==1 and #routes==0, 'reselecting cards must never open details')
            -- The quick panel's actual button callback calls NavigateDetail, which retains its route.
            layout:NavigateDetail('OVERVIEW')
            assert(#routes==1 and routes[1].action=='OPEN_MEMBER_DETAIL')
            local payload=_HttpService:JSONDecode(routes[1].payload)
            assert(payload.characterId=='char-mage' and payload.tab=='OVERVIEW')
            -- FIRST is the gallery order, not the mage: re-sorted with another member first, it targets that card.
            local members=layout.Members
            layout.Members={{characterId='char-other'},members[1]}
            local asked=nil
            layout.FindCardEntity=function(_, id) asked=id; return card end
            assert(flow:ResolveTarget('MANAGEMENT.DETAIL:FIRST')==card and asked=='char-other')
            layout.Members={}
            assert(flow:ResolveTarget('MANAGEMENT.DETAIL:FIRST')==nil)
            layout.Members=members
        """)

    def test_old_scout_saves_resume_at_first_expedition(self):
        self.lua.execute("""
            for _, saved in ipairs({ "OPEN_SCOUT", "RETURN_HOME", "START_SCOUT_1", "DISMISS_SCOUT_1" }) do
                _TutorialFlowLogic:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = saved,
                    grantGeneration = 1, rewardGranted = true })
                assert(_TutorialFlowLogic.ActiveStepId == "ENTER_EXPEDITION", saved .. " -> " .. _TutorialFlowLogic.ActiveStepId)
            end
        """)

    def test_equip_returns_home_then_scout_completes_after_card(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "MEMBER_DETAIL"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "EQUIP_SKILL_STONE",
                grantGeneration = 1, rewardGranted = true })
            flow:ObserveSignal("SKILL_STONE_EQUIPPED")
            assert(flow.ActiveStepId == "RETURN_HOME_AFTER_EQUIP", flow.ActiveStepId)
            assert(flow.ReturnHomeTimerId > 0 and #navigations == 0, "return must wait a beat")
            -- A loadout request in flight postpones the automatic return.
            _SkillLoadoutUILogic.PendingId = "req"
            fireTimers()
            assert(#navigations == 0 and flow.ReturnHomeTimerId > 0)
            _SkillLoadoutUILogic.PendingId = ""
            fireTimers()
            assert(closed == 1 and navigations[1] == "OPEN_PRODUCT_HOME")
            _UIScreenStateLogic.CurrentScreen = "PRODUCT_HOME"
            flow:ObserveNavigation("OPEN_PRODUCT_HOME", "PRODUCT_HOME")
            assert(flow.ActiveStepId == "VISIT_SCOUT", flow.ActiveStepId)
            _UIScreenStateLogic.CurrentScreen = "SCOUT"
            cardBlocking = true
            flow:ObserveNavigation("OPEN_SCOUT", "SCOUT")
            assert(flow.Completed and not flow.Skipped)
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(#notices == 0, "completion notice must wait for the scout card")
            cardBlocking = false
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(#notices == 1 and notices[1] == "TUTORIAL_COMPLETE")
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(#notices == 1, "notice shown once")
        """)

    def test_run_ending_before_the_first_move_passes_the_message_step(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "MANUAL_DUNGEON"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "MOVE_NODE",
                grantGeneration = 1, rewardGranted = true })
            persisted = {}
            -- Unrelated navigation keeps the message step.
            flow:ObserveNavigation("OPEN_PRODUCT_HOME", "PRODUCT_HOME")
            assert(flow.ActiveStepId == "MOVE_NODE" and #persisted == 0)
            flow:ObserveNavigation("SHOW_MANUAL_SETTLEMENT", "MANUAL_SETTLEMENT")
            local steps = flow.StepsByFlow.FLOW_MAIN
            local after = steps[flow.StepIndexById["FLOW_MAIN:FINISH_FIRST_RUN"] + 1].stepId
            assert(flow.ActiveStepId == after, flow.ActiveStepId)
            assert(#persisted == 1 and persisted[1] == after, "only the final position is saved")
        """)

    def test_hidden_return_step_from_home_just_advances(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "PRODUCT_HOME"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "RETURN_HOME_AFTER_EQUIP",
                grantGeneration = 1, rewardGranted = true })
            assert(flow.ActiveStepId == "VISIT_SCOUT" and #navigations == 0)
        """)

    def prepare_click(self):
        self.h.load_class("TutorialFlowLogic", {"OnTargetClicked", "OnEndPlay", "ReceiveResetResult", "Skip"})
        self.lua.execute("""
            _UIPresentationMotionLogic = { Play = function() end }
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = 'MEMBER_DETAIL'
            flow:ApplySnapshot({flowId='FLOW_MAIN', stepId='SELECT_SKILL_SLOT',
                grantGeneration=1, rewardGranted=true})
            persisted = {}
            flow:OnTargetClicked('LOADOUT.SLOT_1')
            oldClick = timers[flow.AdvanceTimerId]
            assert(type(oldClick)=='function')
        """)

    def test_click_completion_is_consumed_once(self):
        self.prepare_click()
        self.lua.execute("""
            oldClick(); oldClick()
            assert(_TutorialFlowLogic.ActiveStepId=='SELECT_SKILL_STONE')
            assert(#persisted==1, 'duplicate completion must not skip the stone choice')
        """)

    def test_skip_consumes_the_pending_click(self):
        self.prepare_click()
        self.lua.execute("""
            local flow=_TutorialFlowLogic
            flow:Skip(); oldClick()
            assert(flow.Completed and flow.Skipped, 'pending click must preserve skip outcome')
            assert(#persisted==1 and not flow.CompletionNoticePending)
        """)

    def test_reset_generation_cannot_inherit_an_old_click(self):
        self.prepare_click()
        self.lua.execute("""
            local flow=_TutorialFlowLogic
            flow:ReceiveResetResult({flowId='FLOW_MAIN', stepId='SELECT_SKILL_SLOT',
                grantGeneration=2, rewardGranted=true})
            oldClick()
            assert(flow.GrantGeneration==2 and flow.ActiveStepId=='SELECT_SKILL_SLOT')
            assert(#persisted==0, 'old click must not write progress in the reset generation')
        """)

    def test_newer_snapshot_cannot_inherit_an_old_click(self):
        self.prepare_click()
        self.lua.execute("""
            local flow=_TutorialFlowLogic
            flow:ApplySnapshot({flowId='FLOW_MAIN', stepId='SELECT_SKILL_STONE',
                grantGeneration=1, rewardGranted=true})
            oldClick()
            assert(flow.ActiveStepId=='SELECT_SKILL_STONE' and #persisted==0)
        """)

    def test_replaced_click_and_end_release_only_their_own_reservation(self):
        self.prepare_click()
        self.lua.execute("""
            local flow=_TutorialFlowLogic
            flow:OnTargetClicked('LOADOUT.SLOT_1')
            local currentId=flow.AdvanceTimerId
            oldClick()
            assert(flow.AdvanceTimerId==currentId and #persisted==0)
            local current=timers[currentId]
            flow:OnEndPlay(); current()
            assert(flow.AdvanceTimerId==0 and #persisted==0)
        """)

    def test_failed_click_timer_reservation_settles_the_clicked_step(self):
        self.prepare_click()
        self.lua.execute("""
            local flow=_TutorialFlowLogic
            _TimerService.SetTimerOnce=function() return 0 end
            flow:OnTargetClicked('LOADOUT.SLOT_1')
            assert(flow.AdvanceTimerId==0 and flow.ActiveStepId=='SELECT_SKILL_STONE')
            assert(#persisted==1)
            oldClick()
            assert(#persisted==1)
        """)


if __name__ == "__main__":
    unittest.main()
