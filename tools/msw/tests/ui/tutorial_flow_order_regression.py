"""Onboarding order: first expedition first, the scout lesson (synergy confirm, dispatch, instant finish,
recruit film) last.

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
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class("TutorialRequestRecoveryLogic")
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
            "ApplySnapshot", "ObserveNavigation", "ObserveSignal", "OnUpdate", "ScheduleReturnHome",
            "IsOnRequiredScreen", "ShowConfirm", "Confirm", "ShowFilm"})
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
            films = {}
            filmState = "READY"
            _HelpOverlayLogic = { IsOpen = function() return false end,
                FilmState = function() return filmState end,
                OpenHelp = function(_, key, fromIntro) table.insert(films, key); return true end }
            _RecruitRevealUILogic = { Active = nil, Queue = {},
                IsOpen = function(self) return self.Active ~= nil or #self.Queue > 0 end }
            _UIPresentationMotionLogic = { Play = function() end }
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
            confirmShown = 0
            flow.LayoutConfirm = function() end
            flow.TitleText, flow.BodyText, flow.MessagePanel = { Text = "" }, { Text = "" }, {}
            flow.SetConfirmMode = function(self, confirm) if confirm then confirmShown = confirmShown + 1 end end
            -- The closing message frames the current screen's "?" (2026-10-11); mask geometry is outside.
            helpButton = { EnabledInHierarchy = true, VisibleInHierarchy = true }
            _HelpOverlayLogic.NativeButtonPath = function() return "" end
            _HelpOverlayLogic.HelpButton = { Entity = helpButton }
            _HelpOverlayLogic.IntroCardKey = ""
            maskTarget = nil
            flow.PositionMask = function(self, step, target) maskTarget = target; return true end
            flow.FitClosingMessage = function() end
        """)

    def test_flow_starts_with_first_expedition_and_ends_at_scout(self):
        self.lua.execute("""
            local steps = _TutorialFlowLogic.StepsByFlow.FLOW_MAIN
            assert(steps[1].stepId == "ENTER_EXPEDITION", steps[1].stepId)
            -- 2026-10-11: the equip ends on a synergy message whose confirm opens scout; the recruit's contract
            -- film closes the flow after the instant finish.
            assert(steps[#steps].stepId == "EXPLAIN_RECRUIT" and steps[#steps].targetKey == "FILM:SCOUT:RECRUIT_INFO"
                and steps[#steps].expectedAction == "HELP_READ:SCOUT:RECRUIT_INFO")
            assert(steps[#steps - 1].stepId == "FINISH_FIRST_SCOUT" and steps[#steps - 1].expectedAction == "SCOUT_RECRUITED")
            assert(steps[#steps - 2].stepId == "SEND_FIRST_SCOUT" and steps[#steps - 2].expectedAction == "SCOUT_STARTED")
            assert(steps[#steps - 3].stepId == "SKILL_SYNERGY" and steps[#steps - 3].completionMode == "CONFIRM"
                and steps[#steps - 3].expectedAction == "OPEN_SCOUT")
            assert(steps[#steps - 4].stepId == "EQUIP_SKILL_STONE")
            local scoutSteps = { SEND_FIRST_SCOUT = true, FINISH_FIRST_SCOUT = true, EXPLAIN_RECRUIT = true }
            for _, step in ipairs(steps) do
                assert(step.requiredScreen ~= "SCOUT" or scoutSteps[step.stepId], "scout step before the end")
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

    def test_equip_confirms_synergy_then_scout_completes_after_recruit_film(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "MEMBER_DETAIL"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "EQUIP_SKILL_STONE",
                grantGeneration = 1, rewardGranted = true })
            -- A loadout request in flight holds the synergy message back.
            _SkillLoadoutUILogic.PendingId = "req"
            flow:ObserveSignal("SKILL_STONE_EQUIPPED")
            assert(flow.ActiveStepId == "SKILL_SYNERGY", flow.ActiveStepId)
            assert(not flow.TutorialRoot.Enable and confirmShown == 0, "message waits for the apply answer")
            _SkillLoadoutUILogic.PendingId = ""
            flow:ShowIfScreenMatches()
            assert(flow.TutorialRoot.Enable and confirmShown == 1 and #navigations == 0, "no automatic route")
            -- A signal never passes the confirm step; only its button does.
            flow:ObserveSignal("SCOUT_STARTED")
            assert(flow.ActiveStepId == "SKILL_SYNERGY")
            flow:Confirm()
            assert(closed == 1 and navigations[1] == "OPEN_SCOUT", tostring(navigations[1]))
            assert(flow.ActiveStepId == "SEND_FIRST_SCOUT" and not flow.Completed, flow.ActiveStepId)
            flow:Confirm()
            assert(#navigations == 1, "a second press on another step does nothing")
            _UIScreenStateLogic.CurrentScreen = "SCOUT"
            cardBlocking = true
            flow:ObserveNavigation("OPEN_SCOUT", "SCOUT")
            assert(flow.ActiveStepId == "SEND_FIRST_SCOUT" and not flow.Completed, flow.ActiveStepId)
            flow:ObserveSignal("SCOUT_RECRUITED")
            assert(flow.ActiveStepId == "SEND_FIRST_SCOUT", "the instant finish cannot skip the dispatch step")
            flow:ObserveSignal("SCOUT_STARTED")
            assert(flow.ActiveStepId == "FINISH_FIRST_SCOUT" and not flow.Completed, flow.ActiveStepId)
            cardBlocking = false
            _RecruitRevealUILogic.Active = { phase = "REVEAL" }
            flow:ObserveSignal("SCOUT_RECRUITED")
            assert(flow.ActiveStepId == "EXPLAIN_RECRUIT" and not flow.Completed, flow.ActiveStepId)
            assert(#films == 0, "the film waits for the settled contract")
            _RecruitRevealUILogic.Active.phase = "SETTLED"
            flow:ShowIfScreenMatches()
            assert(#films == 1 and films[1] == "SCOUT:RECRUIT_INFO" and not flow.TutorialRoot.Enable)
            flow:ObserveSignal("HELP_READ:MANAGEMENT")
            assert(not flow.Completed, "another film does not finish the step")
            flow:ObserveSignal("HELP_READ:SCOUT:RECRUIT_INFO")
            assert(flow.Completed and not flow.Skipped and flow.CompletionNoticePending)
            assert(_OnboardingPresentationGateLogic.HelpButtonSpotlight == true, "the ? stays shown for the closing frame")
            local function tick() flow.LayoutElapsed = 1; flow:OnUpdate(0.1) end
            -- 2026-10-11: nothing shows over the recruit contract any more.
            tick()
            assert(not flow.ClosingVisible and not flow.TutorialRoot.Enable, "closing waits for the contract to close")
            -- Its 확인 closes the contract; a first-entry card, a popup or a level-up notice still goes first.
            _RecruitRevealUILogic.Active = nil
            cardBlocking = true
            tick()
            assert(not flow.ClosingVisible, "a first-entry card goes first")
            cardBlocking = false
            filmState = "COVERED"
            tick()
            assert(not flow.ClosingVisible, "a popup or notice over the screen goes first")
            filmState = "READY"
            helpButton.EnabledInHierarchy = false
            tick()
            assert(not flow.ClosingVisible, "only a shown ? is framed")
            helpButton.EnabledInHierarchy = true
            tick()
            assert(flow.ClosingVisible and flow.TutorialRoot.Enable and maskTarget == helpButton)
            assert(flow.BodyText.Text == "ui.p2.common.tutorial.complete"
                and flow.TitleText.Text == "ui.p2.common.tutorial.complete.title" and confirmShown == 2)
            flow:Confirm()
            assert(not flow.ClosingVisible and not flow.CompletionNoticePending and not flow.TutorialRoot.Enable)
            assert(_OnboardingPresentationGateLogic.HelpButtonSpotlight == false and #navigations == 1)
            tick()
            assert(not flow.TutorialRoot.Enable and confirmShown == 2, "shown once")
            assert(#notices == 0, "the shared notice popup is no longer used")
        """)

    def test_closing_message_ends_when_the_framed_help_button_is_pressed(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "SCOUT"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "EXPLAIN_RECRUIT", grantGeneration = 1, rewardGranted = true })
            assert(flow.Completed and flow.CompletionNoticePending, "a mid-step save still finishes with the message")
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(flow.ClosingVisible)
            -- Pressing the framed "?" opens the help film: that is what the message pointed at.
            local open = true
            _HelpOverlayLogic.IsOpen = function() return open end
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(not flow.ClosingVisible and not flow.CompletionNoticePending)
            open = false
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(not flow.TutorialRoot.Enable)
        """)

    def test_completed_saves_never_show_the_closing_message(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "SCOUT"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "EXPLAIN_RECRUIT", completed = true,
                grantGeneration = 1, rewardGranted = true })
            flow.LayoutElapsed = 1; flow:OnUpdate(0.1)
            assert(not flow.CompletionNoticePending and not flow.ClosingVisible and not flow.TutorialRoot.Enable)
            -- A pending message from this session is dropped by a reset generation.
            flow.CompletionNoticePending = true
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "ENTER_EXPEDITION", grantGeneration = 2, rewardGranted = true })
            assert(not flow.CompletionNoticePending and _OnboardingPresentationGateLogic.HelpButtonSpotlight == false)
        """)

    def test_missing_skill_stone_skips_the_select_and_apply_lessons(self):
        # 2026-10-10: a tutorial-only operator reset keeps the stone already learned, so its button never appears.
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "MEMBER_DETAIL"
            local loadout = _SkillLoadoutUILogic
            loadout.IsOpen, loadout.PendingId, loadout.Character, loadout.SelectedSlot = true, "", {}, 6
            loadout.Candidates = {}
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "SELECT_SKILL_STONE", grantGeneration = 1, rewardGranted = true })
            assert(flow.ActiveStepId == "SELECT_SKILL_STONE", "the unique-skill slot does not list stones")
            loadout.SelectedSlot = 1
            loadout.Candidates = { { rule = { skillId = "skill_monster_mon_lava_fire_stone_ball" }, count = 1 } }
            flow:ShowIfScreenMatches()
            assert(flow.ActiveStepId == "SELECT_SKILL_STONE", "an owned stone keeps the lesson")
            loadout.Candidates = { { rule = { skillId = "other_stone" }, count = 2 } }
            flow:ShowIfScreenMatches()
            assert(flow.ActiveStepId == "SKILL_SYNERGY", flow.ActiveStepId)
            assert(flow.TutorialRoot.Enable and confirmShown == 1, "the synergy message still shows")
        """)

    def test_catalog_pairs_confirm_and_film_targets_with_their_modes(self):
        self.lua.execute("""
            local catalog = _UIPresentationFeatureCatalogLogic
            assert(catalog:IsAllowedTutorialTarget("CONFIRM") and catalog:IsAllowedTutorialTarget("FILM:SCOUT:RECRUIT_INFO"))
            assert(not catalog:IsAllowedTutorialTarget("FILM:") and not catalog:IsAllowedTutorialTarget("MESSAGE:CONFIRM"))
            local base = { flowId = "FLOW_MAIN", stepId = "A", stepOrder = "1", requiredScreen = "SCOUT|PRODUCT_HOME",
                targetKey = "CONFIRM", completionMode = "CONFIRM", expectedAction = "OPEN_SCOUT", title = "", body = "", enabled = "true" }
            local function build(overrides)
                local row = {}
                for key, value in pairs(base) do row[key] = value end
                for key, value in pairs(overrides) do row[key] = value end
                _DataService = { GetTable = function() return { GetRowCount = function() return 1 end,
                    GetCell = function(_, _, column) return row[column] or "" end } end }
                return catalog:BuildTutorialCatalog()
            end
            assert(build({}) ~= nil, "a multi-screen confirm step is valid")
            assert(build({ completionMode = "SIGNAL" }) == nil, "CONFIRM target needs CONFIRM mode")
            assert(build({ targetKey = "LOADOUT.APPLY" }) == nil, "CONFIRM mode needs the CONFIRM target")
            assert(build({ requiredScreen = "SCOUT|NOWHERE" }) == nil, "every listed screen is checked")
            assert(build({ targetKey = "FILM:SCOUT:RECRUIT_INFO", completionMode = "NAVIGATION" }) == nil)
            assert(build({ targetKey = "FILM:SCOUT:RECRUIT_INFO", completionMode = "SIGNAL",
                expectedAction = "HELP_READ:SCOUT:RECRUIT_INFO" }) ~= nil)
        """)

    def test_recruit_film_passes_when_no_reveal_remains(self):
        # A reconnect after the recruit has no contract on screen: there is nothing left to explain.
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "SCOUT"
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "EXPLAIN_RECRUIT", grantGeneration = 1, rewardGranted = true })
            assert(flow.Completed and #films == 0, flow.ActiveStepId)
        """)

    def test_occupied_first_scout_slot_skips_the_send_lesson(self):
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "SCOUT"
            local function node(enabled, buttonEnabled)
                return { EnabledInHierarchy = enabled, VisibleInHierarchy = enabled, ButtonComponent = { Enable = buttonEnabled } }
            end
            local base = "/ui/FacilityManagementUI/ScreenRoot/Window/"
            local entities = { [base .. "FacilityDialog/ScoutPanel/Confirm"] = node(false, true),
                [base .. "ScoutFocusPanel/Slot1/ActionButton"] = node(true, true),
                [base .. "ScoutFocusPanel/Slot1/InstantButton"] = node(false, true) }
            _EntityService = { GetEntityByPath = function(_, path) return entities[path] end }
            isvalid = function(value) return value ~= nil end
            _FacilityManagementUILogic = { Snapshot = {}, ScoutJobsBySlot = {} }
            flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = "SEND_FIRST_SCOUT", grantGeneration = 1, rewardGranted = true })
            assert(flow.ActiveStepId == "SEND_FIRST_SCOUT", "an empty slot keeps the send lesson")
            -- A finished scout waits for 수령 in slot 1: the slot button is the claim button, not the send button.
            _FacilityManagementUILogic.ScoutJobsBySlot = { [1] = { jobId = "job-ready" } }
            flow:ShowIfScreenMatches()
            assert(flow.ActiveStepId ~= "SEND_FIRST_SCOUT", "the send lesson pointed at the claim button")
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

    def test_retired_return_and_visit_saves_resume_at_the_synergy_message(self):
        # Live saves at the retired hidden return / scout visit steps (2026-10-11) map onto SKILL_SYNERGY.
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            _UIScreenStateLogic.CurrentScreen = "PRODUCT_HOME"
            for _, saved in ipairs({ "RETURN_HOME_AFTER_EQUIP", "VISIT_SCOUT" }) do
                flow:ApplySnapshot({ flowId = "FLOW_MAIN", stepId = saved, grantGeneration = 1, rewardGranted = true })
                assert(flow.ActiveStepId == "SKILL_SYNERGY", saved .. " -> " .. flow.ActiveStepId)
                assert(flow.TutorialRoot.Enable and #navigations == 0)
            end
            _UIScreenStateLogic.CurrentScreen = "MANUAL_DUNGEON"
            flow:ShowIfScreenMatches()
            assert(not flow.TutorialRoot.Enable, "the message shows only on its screens")
        """)

    def prepare_click(self):
        self.h.load_class("TutorialFlowLogic", {"OnTargetClicked", "OnEndPlay", "Skip"})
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
            -- An operator account reset arrives as a newer-generation account snapshot.
            flow:ApplySnapshot({flowId='FLOW_MAIN', stepId='SELECT_SKILL_SLOT',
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
