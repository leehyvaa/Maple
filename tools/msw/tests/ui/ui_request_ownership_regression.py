"""Actual-body regressions for Headquarters/Maintenance request ownership interleavings.

Run from the repository root with:
    python tools/msw/tests/ui/ui_request_ownership_regression.py

These execute authored mLua bodies through mlua_test_harness. They intentionally model
late responses after route reset/reopen and synchronous bridge callbacks.
"""

from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness  # noqa: E402


def load_authored_handler(harness, class_name, handler_name):
    matches = list((ROOT / "RootDesk" / "MyDesk").rglob(class_name + ".mlua"))
    assert len(matches) == 1, (class_name, matches)
    text = matches[0].read_text(encoding="utf-8-sig")
    found = re.search(
        rf"^\thandler\s+{re.escape(handler_name)}\((.*?)\)[ \t]*\n(.*?)^\tend[ \t]*$",
        text,
        re.M | re.S,
    )
    assert found is not None, (class_name, handler_name)
    params, body = found.groups()
    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]

    def assignment(match):
        lhs, op, rhs = match.groups()
        expression, sep, comment = rhs.partition("--")
        ending = ""
        if expression.rstrip().endswith(" end"):
            expression = expression.rstrip()[:-4]
            ending = " end"
        return (
            lhs
            + " = "
            + lhs
            + " "
            + op
            + " ("
            + expression.rstrip()
            + ")"
            + ending
            + (" --" + comment if sep else "")
        )

    body = re.sub(
        r"([A-Za-z_]\w*(?:\.[A-Za-z_]\w*|\[(?:[^\[\]\n]|\[[^\[\]\n]*\])*\])*)\s*([+*/-])=\s*([^\n]+)",
        assignment,
        body,
    )
    obj = harness.classes[class_name]
    obj[handler_name] = harness.lua.eval(
        "function(self"
        + (", " + ", ".join(names) if names else "")
        + ")\n"
        + body
        + "\nend"
    )
    return obj


class UIRequestOwnershipRegressionTests(unittest.TestCase):
    def setUp(self):
        self.harness = create_harness()
        self.harness.load_class('UIRequestWaitLogic')
        self.harness.load_class('MaintenanceInstructorRequestRecoveryLogic', {'GetPending'})
        self.lua = self.harness.lua
        # Keep the authored diagnostic wrapper's request-ID passthrough and
        # failure isolation; diagnostic capture itself is not this fixture's subject.
        self.harness.load_class("SupportDiagnosticLogic", {"BeginRequest"})
        self.harness.load_class("ExpeditionProgressionDomainLogic", {"IsLeagueUnlocked", "LeagueUnlockLevel"})
        self.hq = self.harness.load_class(
            "HeadquartersUILogic",
            {
                "OnBeginPlay", "EnsureInitialized", "Open", "ResetSession", "HandleHeadquartersLeagueResult",
                # EnsureInitialized now builds a presentation context and installs it into each support;
                # load the context builders so the real facade path constructs the "default" context.
                "BuildHeadquartersContext",
                "PopulateHeadquartersHandles",
                "PopulateHeadquartersStrategyHandles",
                "PopulateHeadquartersStateAccessors",
                "PopulateHeadquartersNavigationCommands",
                "PopulateHeadquartersAllianceCommands",
                "PopulateHeadquartersChampionsCommands",
                "PopulateHeadquartersSettingsCommands",
                "BeginChampionsMutation", "OpenLeagueTicketPurchase", "SubmitLeagueTicketRecharge", "FormatErrorMessage",
                "RefreshChampionsActionButtons", "ShowChampionsRequestFailure", "GetSeason",
                "PopulateRegistryContext1", "PopulateRegistryContext2", "EnsureStrategySelection",
            },
        )
        load_authored_handler(self.harness, "HeadquartersUILogic", "OnHeadquartersRequestResult")
        self.hq_lifecycle = self.harness.load_class(
            "HeadquartersLifecycleSupportLogic",
            {
                "Install",
                "GetContext",
                "SupportOnBeginPlay",
                "SupportResetSession",
                "SupportWireHeadquartersNavigation",
                "SupportWireHeadquartersFeatureRoutes",
            },
        )
        self.hq_league = self.harness.load_class(
            "HeadquartersLeaguePresenterLogic", {"Install", "GetContext", "RefreshLeague", "RechargeTicket", "SubmitTicketRecharge", "CheckTicketRecharge"}
        )
        self.hq_champions = self.harness.load_class(
            "HeadquartersChampionsPresenterLogic", {"RegisterSeason", "JoinQueue", "SubmitRound", "EnsureRosterIds", "EncodeRosterJson", "BuildActionState"}
        )
        self.maintenance = self.harness.load_class("ExpeditionMaintenanceUILogic", {"Open", "ResetSession", "OnUpdate", "HandleChildSkillMutationResult"})
        load_authored_handler(self.harness, "ExpeditionMaintenanceUILogic", "OnMaintenanceRequestResult")
        self.maintenance_lifecycle = self.harness.load_class(
            "ExpeditionMaintenanceLifecycleSupportLogic",
            {"Install", "GetContext", "SupportOpenReleaseQuote", "SupportConfirmRelease", "SupportCancelRelease", "SupportHandleCharacterActionResult", "SupportClose"},
        )
        self.maintenance_interaction = self.harness.load_class(
            "ExpeditionMaintenanceInteractionSupportLogic", {"Install", "GetContext", "SupportOpen", "SupportResetSession"}
        )
        self.coordinator = self.harness.load_class(
            "UIScreenCoordinatorLogic", {"SupportRegisterHubScreenHandlers"}
        )
        self.harness.load_class("HeadquartersUIViewBindingLogic", {"Resolve"})
        self.harness.load_class("HeadquartersAlliancePresenterLogic", {"Install", "GetContext", "EnsureAllianceInput", "IsAllianceOperation"})
        self.harness.load_class("StrategyPlanSelectionLogic", {"EnsureSelection", "EncodeChampionsSubmitJson"})
        self.lua.execute(
            """
            _PresentationCopyCatalogLogic = { Text = function(self,key) return key end,
                Format=function(_,key,args)return key..':'..table.concat(args,',')end }
            function Vector2(x,y) return {x=x,y=y} end
            _IllustratedLoadingLogic = { Complete = function() end }
            _HeadquartersExplorationEntryLogic = { Install = function() end, ResetSession = function() end }
            _UITransitionStatusLogic = { IsIdle=function() return true end,IsSwapSettled=function() return true end }
            _UIProgressiveFillLogic = { Open = function() end, Cancel = function() end, IsOpen = function() return false end }
            -- Motion playback is outside this request-ownership fixture.
            _UIPresentationMotionLogic = { Cancel = function() end }
            _UIScreenHistoryLogic = { CaptureCurrent = function() end }
            _WarehouseItemDialogLogic = { Close = function() end }
            _WarehousePresentationLogic = { FilterOpen = false }
            _MaintenanceDetailLayoutLogic = { CancelMemberReveal = function() end }
            -- Native button references are not UUID strings once Maker has resolved them.
            -- This ownership fixture has no visual controls; rendering is covered by the flow fixtures.
            _HeadquartersUILogic.RegisterSeasonButton=nil
            _HeadquartersUILogic.JoinChampionsQueueButton=nil
            _HeadquartersUILogic.SubmitChampionsRoundButton=nil
            _HeadquartersUILogic.LeagueStartButton=nil
            _HeadquartersUILogic.LeagueRechargeButton=nil
            _HeadquartersLeaguePresenterLogic.ExpeditionLevel=2
            _FeatureClientLogic = { ApplySnapshot = function() end }
            _HeadquartersLifecycleSupportLogic.ScheduleEntryWarmup = function() end
            -- Supports now receive an installed context via Install(sessionKey, context); the stubs
            -- that stand in for the un-exercised supports must accept that install call.
            _HeadquartersNavigationSupportLogic = { Install = function() end, RefreshResourceHud = function() end, Navigate = function() end }
            _HeadquartersSettingsSupportLogic = { Install = function() end, RefreshChrome = function() end }
            _HeadquartersEnergyPurchaseUILogic = { Install = function() end, Close = function() end, ResetSession = function() end,
                OpenLeagueTicket=function(_,ticket) _test_purchase_ticket=ticket end }
            _CharacterDetailUILogic = {InvalidateMetaVisit=function() end}
            _EntityService={GetEntityByPath=function()return nil end}
            _ExpeditionMaintenanceInteractionSupportLogic.EquipmentConfirmPopup=nil
            _ExpeditionMaintenanceInteractionSupportLogic.EquipmentConfirmButton=nil
            _ExpeditionHeaderUILogic = { HeaderRoot = { Enable = false } }
            _ExpeditionMaintenanceGridPresenterLogic = { ResetSession = function() end, SupportResetStorageMotion = function() end }
            _ExpeditionMaintenanceActionControllerLogic = {
                ConfirmPromotionAction = function() return false end,
                TryAutoClaimPromotion = function() return false end
            }
            _ExpeditionMaintenanceRosterPolicyLogic = {
                FindInstructor = function() return nil end
            }
            -- Mirror the facade's maintenance context: stable handles plus getter/setter closures over
            -- one view object. Support methods read this via GetContext("default") after Install.
            function __build_maint_context(view)
                return {
                    ScreenRoot = view.ScreenRoot,
                    ReleaseConfirm = view.ReleaseConfirm,
                    PromotionConfirmPopup = view.PromotionConfirmPopup,
                    ReleaseConfirmButton = view.ReleaseConfirmButton,
                    ReleaseCancelButton = view.ReleaseCancelButton,
                    ReleaseTitleText = view.ReleaseTitleText,
                    ReleaseQuoteText = view.ReleaseQuoteText,
                    StatusText = view.StatusText,
                    GetTemp = function() return view._T end,
                    GetBridge = function() return view.Bridge end,
                    SetBridge = function(value) view.Bridge = value end,
                    GetSelectedCharacterId = function() return view.SelectedCharacterId end,
                    GetCurrentTab = function() return view.CurrentTab end,
                    GetReturnRoute = function() return view.ReturnRoute end,
                    SetReturnRoute = function(value) view.ReturnRoute = value end,
                    GetPendingCharacterAction = function() return view.PendingCharacterAction end,
                    SetPendingCharacterAction = function(value) view.PendingCharacterAction = value end,
                    GetPendingReleaseVersion = function() return view.PendingReleaseVersion end,
                    SetPendingReleaseVersion = function(value) view.PendingReleaseVersion = value end,
                    GetAvatarSettleTimerId = function() return view.AvatarSettleTimerId end,
                    SetAvatarSettleTimerId = function(value) view.AvatarSettleTimerId = value end,
                    GetCharacterAvatar = function() return view.CharacterAvatar end,
                    BumpSnapshotLoadSerial = function() view.SnapshotLoadSerial = (view.SnapshotLoadSerial or 0) + 1 end,
                    BumpAvatarApplySerial = function() view.AvatarApplySerial = (view.AvatarApplySerial or 0) + 1 end,
                    SetSnapshot = function(value) view.Snapshot = value end,
                    GetSnapshot = function() return view.Snapshot end,
                    FindCharacter = function() return view:FindCharacter() end,
                    Render = function() view:Render() end,
                    RefreshDynamicSelections = function() end,
                }
            end
            _test_decode_calls = 0
            _test_hq_open_calls = 0
            _test_feature_calls = 0
            _test_feature_id = ''
            _test_league_calls = 0
            _test_league_id = ''
            _test_recharge_id = ''
            _test_champion_ids = {}
            _test_quote_id = ''
            _test_release_id = ''
            _test_render_calls = 0
            _test_navigation_calls = 0
            _test_champion_side_effects = 0
            _test_load_id = ''
            -- Mirror the facade's presentation context: a table of stable handles plus getter/setter
            -- and command closures over one view object. Support methods now read this via GetContext
            -- instead of naming the facade, so tests install a "default" context built from their view.
            function __build_hq_context(view)
                local c = {
                    ScreenRoot = view.ScreenRoot,
                    HeaderText = view.HeaderText,
                    StateText = view.StateText,
                    LoadingSpinnerEntity = view.LoadingSpinnerEntity,
                    CloseButton = view.CloseButton,
                    LeagueSummaryText = view.LeagueSummaryText,
                    LeagueStartButton = view.LeagueStartButton,
                    LeagueRechargeButton = view.LeagueRechargeButton,
                    GetTemp = function() return view._T end,
                    GetHandles = function() return view.Handlers end,
                    SetHandles = function(value) view.Handlers = value end,
                    GetScreenEntities = function() return view.ScreenEntities end,
                    SetScreenEntities = function(value) view.ScreenEntities = value end,
                    SetHistory = function(value) view.History = value end,
                    GetCurrentScreen = function() return view.CurrentScreen end,
                    SetCurrentScreen = function(value) view.CurrentScreen = value end,
                    SetCurrentState = function(value) view.CurrentState = value end,
                    GetLatestLeague = function() return view.LatestLeague end,
                    SetLatestLeague = function(value) view.LatestLeague = value end,
                    GetBridge = function() return view:GetBridge() end,
                    OpenLeagueTicketPurchase=function(ticket) view:OpenLeagueTicketPurchase(ticket) end,
                    FormatErrorMessage=function(code) return view:FormatErrorMessage(code) end,
                    ShowToast = function(message) if view.ShowToast ~= nil then view:ShowToast(message) end end,
                    SetState = function(state, message) if view.SetState ~= nil then view:SetState(state, message) end end,
                    Navigate = function(screenId, state, push) if view.Navigate ~= nil then view:Navigate(screenId, state, push) end end,
                    LayoutSettingsChrome = function(screenId) if view.LayoutSettingsChrome ~= nil then view:LayoutSettingsChrome(screenId) end end,
                    RefreshSettingsScreen = function() if view.RefreshSettingsScreen ~= nil then view:RefreshSettingsScreen() end end,
                    RefreshSettingsChrome = function() if view.RefreshSettingsChrome ~= nil then view:RefreshSettingsChrome() end end,
                }
                return c
            end
            """
        )

    def _event(self, action):
        return self.lua.table_from(
            {"Topic": "REQUEST_RESULT", "Action": action, "PayloadJson": "{}"}
        )

    def _prepare_internal_navigation(self):
        self.harness.load_class(
            "HeadquartersNavigationSupportLogic", {"Install", "GetContext", "Navigate"}
        )
        self.lua.execute("""
            local view = _HeadquartersUILogic
            view._T.hqReadIds, view._T.hqReadScreens = {}, {}
            view._T.hqMutationIds, view._T.hqMutationScreens = {}, {}
            view.ScreenEntities = {HOME={}, SETTINGS={}, CHAMPIONS={}}
            view.CurrentScreen, view.History = 'CHAMPIONS', {}
            view.ScreenRoot = {Enable=true}
            view.LoadingSpinnerEntity = nil
            view.HeaderText, view.StateText = {Entity={}}, {Entity={}}
            view.CloseButton = {Entity={}}
            view.LayoutSettingsChrome, view.RefreshSettingsScreen = function() end, function() end
            view.EnsureInitialized = function() end
            -- The navigation support reads an installed "default" context instead of the facade.
            view.Navigate = function(self, screen, state, push)
                _HeadquartersNavigationSupportLogic:Navigate("default", screen, state, push)
            end
            _UIScreenDismissLogic = {Back=function()
                -- Port the completed shared-history dispatch: OpenVisit routes HOME through
                -- OPEN_PRODUCT_HOME, whose coordinator handler calls the authored HQ Open/Navigate path.
                _HeadquartersUILogic:Open('HOME')
            end}
            view.GetBridge = function() return {} end
            view.RefreshResourceHud = function(self)
                _test_home_refreshes = _test_home_refreshes + 1
                _test_screen_at_request = self.CurrentScreen
            end
            view.RefreshLeague = function() end
            _test_home_refreshes = 0
            _HeadquartersLifecycleSupportLogic.ApplyFeatureVisibility = function() end
            _UIScreenStateLogic = {SetProductSection=function() end}
            _GameRequestBridgeSeasonLogic = {RequestGetConvenience=function() end}
            _GameRequestBridgeFeatureLogic = {RequestGetPriority2Features=function() end}
            _HeadquartersNavigationSupportLogic:Install("default", __build_hq_context(view))
        """)
        return self.hq

    def test_internal_round_trip_invalidates_previous_champions_visit(self):
        view = self._prepare_internal_navigation()
        view._T.hqMutationIds.SubmitChampionsRound = "round-old-123"
        view._T.hqMutationScreens.SubmitChampionsRound = "CHAMPIONS"
        view._T.hqReadIds.GetSeason = "season-old-123"
        view._T.hqReadScreens.GetSeason = "CHAMPIONS"
        view._T.hqReadIds.GetPriority2Features = "features-current"
        view._T.hqReadScreens.GetPriority2Features = ""
        view.Navigate(view, "HOME", "CONTENT", False)
        view.Navigate(view, "CHAMPIONS", "CONTENT", True)
        self.assertIsNone(view._T.hqMutationIds.SubmitChampionsRound)
        self.assertIsNone(view._T.hqReadIds.GetSeason)
        self.assertEqual("features-current", view._T.hqReadIds.GetPriority2Features)

    def test_internal_home_return_refreshes_after_establishing_screen_ownership(self):
        view = self._prepare_internal_navigation()
        view.Open(view, "HOME")
        self.assertEqual("HOME", self.lua.globals()._test_screen_at_request)
        self.assertEqual(1, self.lua.globals()._test_home_refreshes)
        view.Navigate(view, "SETTINGS", "CONTENT", True)
        # Back is no longer a navigation-support method; the facade routes Escape/back through the
        # shared dismiss logic, which the fixture wires to reopen HOME (OPEN_PRODUCT_HOME path).
        self.lua.globals()._UIScreenDismissLogic.Back(self.lua.globals()._UIScreenDismissLogic)
        self.assertEqual("HOME", view.CurrentScreen)
        self.assertEqual(2, self.lua.globals()._test_home_refreshes)

    def test_startup_onbeginplay_plus_home_open_issues_one_feature_request(self):
        view = self.hq
        view._T.hqReadIds = self.lua.table()
        view._T.hqReadScreens = self.lua.table()
        view.ScreenRoot = self.lua.table_from({"Enable": False})
        view.ScreenEntities = None
        view.Handlers = None
        view.History = self.lua.table()
        bridge = self.lua.table()
        self.lua.globals()._test_hq_bridge = bridge
        view.GetBridge = self.lua.eval("function() return _test_hq_bridge end")
        view.Navigate = self.lua.eval("function(self,screen) self.CurrentScreen=screen end")
        view.RefreshResourceHud = self.lua.eval("function() end")
        view.RefreshLeague = self.lua.eval("function() end")
        lifecycle = self.hq_lifecycle
        # Supports now hold installed contexts (RegisteredContexts) rather than raw views.
        lifecycle.RegisteredContexts = self.lua.table()
        self.lua.execute(
            """
            _HeadquartersLifecycleSupportLogic.SupportInitializeHeadquartersView = function(self,context)
                context.SetScreenEntities({ HOME = {} })
                context.SetHandles({ featureRoutes = {} })
            end
            _HeadquartersLifecycleSupportLogic.SupportWireHeadquartersAlliance = function() end
            _HeadquartersLifecycleSupportLogic.SupportWireHeadquartersChampions = function() end
            _HeadquartersLifecycleSupportLogic.SupportWireHeadquartersLeague = function() end
            _HeadquartersLifecycleSupportLogic.SupportWireHeadquartersSettings = function() end
            _EntityService = { GetEntityByPath = function() return nil end,
                GetEntity=function()
                    local e={Enable=true,ConnectEvent=function()return {} end,DisconnectEvent=function()end}
                    e.UITransformComponent={anchoredPosition=Vector2(0,0)}
                    e.TextGUIRendererComponent={Entity=e}; e.ButtonComponent={Entity=e}
                    e.SpriteGUIRendererComponent={Entity=e}; e.TextGUIRendererInputComponent={Entity=e}
                    return e
                end }
            _GameRequestBridgeFeatureLogic = {
                RequestGetPriority2Features = function(self,owner,requestId)
                    _test_feature_calls = _test_feature_calls + 1
                    _test_feature_id = requestId
                end
            }
            _GameRequestBridgeSeasonLogic = { RequestGetConvenience = function() end }
            local function button()
                local entity = { Enable = true }
                entity.ConnectEvent = function(self,event,callback) return {} end
                return { Entity = entity }
            end
            _HeadquartersUILogic._T.allianceIdInput={Text=''}
            _HeadquartersUILogic.CloseButton = button()
            _HeadquartersUILogic.ManagementButton = button()
            _HeadquartersUILogic.ManualButton = button()
            _HeadquartersUILogic.TransferMarketButton = button()
            _HeadquartersUILogic.ShopButton = button()
            _HeadquartersUILogic.MailboxButton = button()
            _HeadquartersUILogic.HistoryButton = button()
            _HeadquartersUILogic.OperationsButton = button()
            _HeadquartersUILogic.ReportPreviousButton = button()
            _HeadquartersUILogic.ReportNextButton = button()
            _HeadquartersUILogic.Back = function() end
            _HeadquartersUILogic.OpenHistory = function() end
            _HeadquartersUILogic.ReportPrevious = function() end
            _HeadquartersUILogic.ReportNext = function() end
            """
        )

        view.OnBeginPlay(view)
        view.Open(view, "HOME")

        self.assertEqual(self.lua.globals()._test_feature_calls, 1)
        self.assertEqual(view._T.hqReadIds.GetPriority2Features, self.lua.globals()._test_feature_id)

    def test_restored_product_home_underlay_reopens_hq_after_state_restore(self):
        handlers = self.lua.table()
        coordinator = self.coordinator
        self.lua.execute(
            """
            _UIScreenStateLogic = {
                restored = false,
                RestoreProductHomeUnderlay = function(self) self.restored = true return true end,
                OpenExclusive = function() error('must not open exclusive on restore') end
            }
            _HeadquartersUILogic = {
                Open = function(self,screen)
                    assert(_UIScreenStateLogic.restored == true)
                    assert(screen == 'HOME')
                    _test_hq_open_calls = _test_hq_open_calls + 1
                end
            }
            """
        )
        coordinator.SupportRegisterHubScreenHandlers(coordinator, handlers)
        handlers.OPEN_PRODUCT_HOME("")
        self.assertEqual(self.lua.globals()._test_hq_open_calls, 1)

    def test_hq_league_read_and_recharge_are_correlated_and_consumed_once(self):
        # The production handler now filters alliance replies before other HOME replies.
        self.harness.load_class('HeadquartersAlliancePresenterLogic', {'IsAllianceOperation'})
        view = self.hq
        bridge = self.lua.table()
        self.lua.globals()._test_hq_bridge = bridge
        view.GetBridge = self.lua.eval("function() return _test_hq_bridge end")
        view.SetState = self.lua.eval("function() end")
        view.ScreenRoot = self.lua.table_from({"Enable": True})
        view.CurrentScreen = "HOME"
        view._T.hqReadIds = self.lua.table()
        view._T.hqReadScreens = self.lua.table()
        view._T.hqMutationIds = self.lua.table()
        self.lua.execute(
            """
            _GameRequestBridgeLeagueLogic = {
                RequestGetLeague = function(self,owner,id) _test_league_calls=_test_league_calls+1; _test_league_id=id end,
                RequestRechargeLeagueTicket = function(self,owner,id) _test_recharge_id=id end
            }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function(topic,action,payload,expected)
                    return _test_envelope
                end,
                DecodeObject = function(self,payload,operation)
                    _test_decode_calls = _test_decode_calls + 1
                    return { league = { hasSeason = false } }
                end
            }
            _UIScreenStateLogic = {
                Navigate = function(self,action,payload) _test_navigation_calls=_test_navigation_calls+1 end
            }
            _HeadquartersLeaguePresenterLogic.RenderLeague = function()
                _test_render_calls=_test_render_calls+1
                _UIScreenStateLogic:Navigate('OPEN_EXPEDITION_PROFILE','')
            end
            """
        )
        # The league presenter reads an installed "default" context (GetBridge/GetTemp/SetState)
        # instead of a passed view. Back it by this test's view so _T ownership stays shared.
        self.hq_league.Install(self.hq_league, "default", self.lua.eval("__build_hq_context(_HeadquartersUILogic)"))

        self.hq_league.RefreshLeague(self.hq_league, "default")
        read_id = self.lua.globals()._test_league_id
        self.assertEqual(view._T.hqReadIds.GetLeague, read_id)
        self.assertEqual(view._T.hqReadScreens.GetLeague, "HOME")

        # The exact matching read is obsolete once an internal child owns the visible content.
        # Without screen ownership this reaches RenderLeague and can trigger the first-profile route.
        view.CurrentScreen = "SETTINGS"
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": read_id}
        )
        view.OnHeadquartersRequestResult(view, self._event("GetLeague"))
        self.assertIsNone(view._T.hqReadIds.GetLeague)
        self.assertEqual(self.lua.globals()._test_decode_calls, 0)
        self.assertEqual(self.lua.globals()._test_render_calls, 0)
        self.assertEqual(self.lua.globals()._test_navigation_calls, 0)

        # A fresh HOME request still applies exactly once.
        view.CurrentScreen = "HOME"
        self.hq_league.RefreshLeague(self.hq_league, "default")
        current_id = self.lua.globals()._test_league_id
        self.assertNotEqual(current_id, read_id)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": current_id}
        )
        view.OnHeadquartersRequestResult(view, self._event("GetLeague"))
        self.assertIsNone(view._T.hqReadIds.GetLeague)
        self.assertEqual(self.lua.globals()._test_render_calls, 1)
        self.assertEqual(self.lua.globals()._test_navigation_calls, 1)
        view.OnHeadquartersRequestResult(view, self._event("GetLeague"))
        self.assertEqual(self.lua.globals()._test_render_calls, 1)
        self.assertEqual(self.lua.globals()._test_navigation_calls, 1)

        # Native league lookup is a projection port; provide a valid bundle before dispatch.
        view.LatestLeague = self.lua.eval("{ticket={balance=5,maximum=10,rechargeAmount=5,rechargeRemaining=3}}")
        self.lua.execute("_NoticePopupLogic={Show=function() _test_recharge_popups=(_test_recharge_popups or 0)+1 end}")
        self.hq_league.RechargeTicket(self.hq_league, "default")
        self.assertEqual(self.lua.globals()._test_purchase_ticket.balance, 5)
        self.assertEqual(self.lua.globals()._test_recharge_id, "", 'Opening confirmation must not dispatch a paid mutation')
        view.SubmitLeagueTicketRecharge(view)
        mutation_id = self.lua.globals()._test_recharge_id
        self.assertEqual(view._T.hqMutationIds.RechargeLeagueTicket, mutation_id)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": False, "code": "TEMP", "payloadJson": "", "clientActionId": mutation_id}
        )
        view.FormatErrorMessage = self.lua.eval("function() return 'error' end")
        view.OnHeadquartersRequestResult(view, self._event("RechargeLeagueTicket"))
        self.assertIsNone(view._T.hqMutationIds.RechargeLeagueTicket)
        self.assertEqual(self.lua.globals()._test_recharge_popups, 1)
        previous = self.lua.globals()._test_render_calls
        view.OnHeadquartersRequestResult(view, self._event("RechargeLeagueTicket"))
        self.assertEqual(self.lua.globals()._test_render_calls, previous)
        self.assertEqual(self.lua.globals()._test_recharge_popups, 1)

    def test_ticket_error_formatter_comes_from_owning_context_and_keeps_localized_codes(self):
        self.harness.load_class("HeadquartersNavigationSupportLogic", {"FormatErrorMessage"})
        self.lua.execute("""
            local view=_HeadquartersUILogic
            view.GetBridge=function() return nil end
            view._T.hqMutationIds={}
            local context=view:BuildHeadquartersContext()
            _HeadquartersLeaguePresenterLogic:Install('default',context)
            local shown={}
            _NoticePopupLogic={Show=function(_,message,code) shown[#shown+1]={message,code} end}
            local cases={
                {nil,'LEAGUE_TICKET_NOT_READY','ui.league.recharge_not_ready'},
                {{ticket={balance=10,maximum=10,rechargeRemaining=1}},'LEAGUE_TICKET_FULL','ui.league.recharge_full'},
                {{ticket={balance=0,maximum=10,rechargeRemaining=0}},'LEAGUE_TICKET_RECHARGE_LIMIT','ui.league.recharge_limit'}
            }
            for _,case in ipairs(cases) do
                view.LatestLeague=case[1]
                _HeadquartersLeaguePresenterLogic:RechargeTicket('default')
                assert(shown[#shown][1]==case[3] and shown[#shown][2]==case[2])
                assert(view._T.hqMutationIds.RechargeLeagueTicket==nil)
            end
            view.LatestLeague={ticket={balance=0,maximum=10,rechargeRemaining=1}}
            _HeadquartersLeaguePresenterLogic:SubmitTicketRecharge('default')
            assert(shown[#shown][1]=='ui.league.recharge_not_ready')
            assert(shown[#shown][2]=='LEAGUE_TICKET_NOT_READY')
            assert(view._T.hqMutationIds.RechargeLeagueTicket==nil)
            view._T.hqMutationIds.RechargeLeagueTicket='original-pending'
            _HeadquartersLeaguePresenterLogic:SubmitTicketRecharge('default')
            assert(view._T.hqMutationIds.RechargeLeagueTicket=='original-pending' and #shown==4)
        """)

    def test_hq_champion_mutation_ids_are_owned_before_dispatch_and_reset_invalidates(self):
        view = self.hq
        bridge = self.lua.table()
        self.lua.globals()._test_hq_bridge = bridge
        view.GetBridge = self.lua.eval("function() return _test_hq_bridge end")
        view.SetState = self.lua.eval("function() end")
        self.lua.execute("_test_champion_season={leagues={TRACK_A={state='REGISTRATION'}},playerMatch={},playerRegistration={registered=false}}")
        view.GetSeason = self.lua.eval("function() return _test_champion_season end")
        view.SelectedLeague = "TRACK_A"
        view._T.hqMutationIds = self.lua.table()
        view.ChampionsRosterIds = self.lua.table_from(
            ["c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8", "c9"]
        )
        self.lua.execute(
            """
            _GameRequestBridgeSeasonLogic = {
                RequestRegisterChampionsRoster = function(self,owner,league,roster,id)
                    assert(_HeadquartersUILogic._T.hqMutationIds.RegisterSeason == id)
                    _test_champion_ids.RegisterSeason = id
                end,
                RequestJoinChampionsQueue = function(self,owner,id)
                    assert(_HeadquartersUILogic._T.hqMutationIds.JoinChampionsQueue == id)
                    _test_champion_ids.JoinChampionsQueue = id
                end,
                RequestSubmitChampionsRound = function(self,owner,plan,id)
                    assert(_HeadquartersUILogic._T.hqMutationIds.SubmitChampionsRound == id)
                    _test_champion_ids.SubmitChampionsRound = id
                end
            }
            """
        )

        lifecycle = self.hq_lifecycle
        lifecycle.Install(lifecycle, "default", self.lua.eval("__build_hq_context(_HeadquartersUILogic)"))
        view.CurrentScreen = "CHAMPIONS"
        view.ScreenRoot = self.lua.table_from({"Enable": True})
        context = view.BuildHeadquartersContext(view)
        self.hq_champions.RegisterSeason(self.hq_champions, context)
        self.hq_champions.JoinQueue(self.hq_champions, context)
        self.hq_champions.SubmitRound(self.hq_champions, context)
        ids = self.lua.globals()._test_champion_ids
        self.assertIsNotNone(ids.RegisterSeason)
        self.assertEqual(view._T.hqMutationIds.RegisterSeason, ids.RegisterSeason)
        self.assertIsNone(ids.JoinChampionsQueue, 'Pending registration must serialize other Champions commands')
        self.assertIsNone(ids.SubmitChampionsRound)
        view.ResetSession(view)
        self.assertIsNone(view._T.hqMutationIds.RegisterSeason)
        self.lua.execute("_test_champion_season.leagues.TRACK_A.state='PRELIMINARY';_test_champion_season.playerRegistration={registered=true,league='TRACK_A',rosterMemberIds={'c1','c2','c3','c4','c5','c6','c7','c8','c9'}}")
        self.hq_champions.JoinQueue(self.hq_champions, context)
        self.assertIsNone(ids.JoinChampionsQueue, 'Closing a view cannot authorize a second unconfirmed shared command')
        # The original server success ends the private intent even after its old
        # visual visit was retired. A reset itself is never business confirmation.
        self.lua.execute("""
            _UIPresentationEventBusLogic={}
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function()return _test_envelope end
            _UIPresentationEventBusLogic.DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end
        """)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": '{"season":{"seasonId":"fixture"}}',
             "clientActionId": str(ids.RegisterSeason)})
        view.CurrentScreen = "HOME"
        view.OnHeadquartersRequestResult(view, self._event("RegisterSeason"))
        self.assertIsNone(self.lua.globals()._ChampionsRequestRecoveryLogic.Intent)
        view.CurrentScreen = "CHAMPIONS"
        self.hq_champions.JoinQueue(self.hq_champions, context)
        self.assertIsNotNone(ids.JoinChampionsQueue)
        self.assertEqual(view._T.hqMutationIds.JoinChampionsQueue, ids.JoinChampionsQueue)
        self.hq_champions.SubmitRound(self.hq_champions, context)
        self.assertIsNone(ids.SubmitChampionsRound)
        view.ResetSession(view)
        self.assertIsNone(view._T.hqMutationIds.JoinChampionsQueue)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": '{"season":{"seasonId":"fixture"}}',
             "clientActionId": str(ids.JoinChampionsQueue)})
        view.CurrentScreen = "HOME"
        view.OnHeadquartersRequestResult(view, self._event("JoinChampionsQueue"))
        self.assertIsNone(self.lua.globals()._ChampionsRequestRecoveryLogic.Intent)
        view.CurrentScreen = "CHAMPIONS"
        view.ChampionsRosterIds = self.lua.table_from(["c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8", "c9"])
        self.lua.execute("_test_champion_season.playerMatch={matchId='m',roundIndex=1,active=true}")
        self.hq_champions.SubmitRound(self.hq_champions, context)
        self.assertIsNotNone(ids.SubmitChampionsRound)
        self.assertEqual(view._T.hqMutationIds.SubmitChampionsRound, ids.SubmitChampionsRound)
        old_submit_id = str(ids.SubmitChampionsRound)

        view.ScreenRoot = self.lua.table_from({"Enable": True})
        view.FormatErrorMessage = self.lua.eval("function() return 'error' end")
        self.lua.execute(
            """
            _UIScreenStateLogic = {
                CurrentScreen = 'PRODUCT_HOME',
                Navigate = function(self,action,payload) _test_navigation_calls=_test_navigation_calls+1 end
            }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function() return _test_envelope end,
                DecodeObject = function(self,payload,operation)
                    _test_decode_calls=_test_decode_calls+1
                    return { season=_test_champion_season, championshipJob = { jobId='late', result={ replay={} } } }
                end
            }
            _HeadquartersUILogic.HandleHeadquartersSeasonResult = function(self,operation,result)
                _test_champion_side_effects=_test_champion_side_effects+1
                _UIScreenStateLogic:Navigate('OPEN_AUTO_REPLAY','{}')
            end
            """
        )

        # A matching success validates its season DTO to settle the private intent,
        # but must not render or navigate after Back -> HOME.
        view.CurrentScreen = "HOME"
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": old_submit_id}
        )
        view.OnHeadquartersRequestResult(view, self._event("SubmitChampionsRound"))
        self.assertIsNone(view._T.hqMutationIds.SubmitChampionsRound)
        self.assertEqual(self.lua.globals()._test_decode_calls, 1)
        self.assertIsNone(self.lua.globals()._ChampionsRequestRecoveryLogic.Intent)
        self.assertEqual(self.lua.globals()._test_champion_side_effects, 0)
        self.assertEqual(self.lua.globals()._test_navigation_calls, 0)

        # A newly submitted current CHAMPIONS response still applies exactly once.
        view.CurrentScreen = "CHAMPIONS"
        self.hq_champions.SubmitRound(self.hq_champions, context)
        current_submit_id = self.lua.globals()._test_champion_ids.SubmitChampionsRound
        self.assertNotEqual(current_submit_id, old_submit_id)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": current_submit_id}
        )
        view.OnHeadquartersRequestResult(view, self._event("SubmitChampionsRound"))
        self.assertEqual(self.lua.globals()._test_decode_calls, 2)
        self.assertEqual(self.lua.globals()._test_champion_side_effects, 1)
        self.assertEqual(self.lua.globals()._test_navigation_calls, 1)
        view.OnHeadquartersRequestResult(view, self._event("SubmitChampionsRound"))
        self.assertEqual(self.lua.globals()._test_decode_calls, 2)
        self.assertEqual(self.lua.globals()._test_champion_side_effects, 1)
        self.assertEqual(self.lua.globals()._test_navigation_calls, 1)

        # Matching failures consume their mutation ownership before error rendering as well.
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": False, "code": "TEMP", "payloadJson": "", "clientActionId": ids.RegisterSeason}
        )
        view.OnHeadquartersRequestResult(view, self._event("RegisterSeason"))
        self.assertIsNone(view._T.hqMutationIds.RegisterSeason)
        view.OnHeadquartersRequestResult(view, self._event("RegisterSeason"))
        self.assertIsNone(view._T.hqMutationIds.RegisterSeason)

        lifecycle = self.hq_lifecycle
        lifecycle.Install(lifecycle, "default", self.lua.eval("__build_hq_context(_HeadquartersUILogic)"))
        view._T.hqReadIds = self.lua.table()
        view._T.hqReadScreens = self.lua.table()
        view.Handlers = self.lua.table_from({"sentinel": "keep"})
        lifecycle.SupportResetSession(lifecycle, "default")
        self.assertIsNone(view._T.hqMutationIds.RegisterSeason)
        self.assertIsNone(view._T.hqMutationIds.JoinChampionsQueue)
        self.assertIsNone(view._T.hqMutationIds.SubmitChampionsRound)
        self.assertEqual(view.Handlers.sentinel, "keep")

    def test_maintenance_quote_and_mutation_ids_reject_previous_visit_and_consume_failure(self):
        view = self.maintenance
        lifecycle = self.maintenance_lifecycle
        interaction = self.maintenance_interaction
        view._T.maintenanceRequestIds = self.lua.table()
        view._T.maintenanceLoadId = ""
        view.ScreenRoot = self.lua.table_from({"Enable": True})
        view.Bridge = self.lua.eval(
            "{ RequestLoadCached=function(self,id,fresh) _test_load_id=id end }"
        )
        view.SelectedCharacterId = "character-new"
        view.PendingReleaseVersion = 0
        view.PendingCharacterAction = ""
        # The release quote rows and notes live under the popup (2026-10-09); this fixture has none of them.
        view.ReleaseConfirm = self.lua.eval("{ Enable=false, GetChildByName=function() return nil end }")
        view.PromotionConfirmPopup = self.lua.table_from({"Enable": False})
        view.ReleaseConfirmButton = self.lua.table_from({"Entity": self.lua.table_from({"Enable": True})})
        view.ReleaseCancelButton = self.lua.table_from({"Entity": self.lua.table_from({"Enable": True})})
        view.ReleaseTitleText = self.lua.table_from({"Text": ""})
        view.ReleaseQuoteText = self.lua.table_from({"Text": ""})
        view.StatusText = self.lua.table_from({"Text": ""})
        view.FindCharacter = self.lua.eval("function() return {characterId='character-new'} end")
        view.Render = self.lua.eval("function() _test_render_calls=_test_render_calls+1 end")
        view.SnapshotLoadSerial = 0
        view.AvatarApplySerial = 0
        view.AvatarSettleTimerId = 0
        view.CharacterAvatar = None
        self.lua.execute(
            """
            _GameRequestBridgeMarketLogic = {
                RequestGetMarketReleaseQuote = function(self,owner,character,id)
                    assert(_ExpeditionMaintenanceUILogic._T.maintenanceRequestIds.MarketReleaseQuote == id)
                    _test_quote_id = id
                end,
                RequestReleaseCharacter = function(self,owner,character,version,id)
                    assert(_ExpeditionMaintenanceUILogic._T.maintenanceRequestIds.ReleaseCharacter == id)
                    _test_release_id = id
                end
            }
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function() return _test_envelope end,
                DecodeObject = function(self,payload,operation)
                    _test_decode_calls=_test_decode_calls+1
                    return { characterDataVersion=7, characterName='new', releasePayout=3, startPrice=4 }
                end
            }
            """
        )

        # Facade installs one shared context into both supports; assignments through it mutate view.
        maint_ctx = self.lua.eval("__build_maint_context(_ExpeditionMaintenanceUILogic)")
        lifecycle.Install(lifecycle, "default", maint_ctx)
        interaction.Install(interaction, "default", maint_ctx)

        lifecycle.SupportOpenReleaseQuote(lifecycle, "default")
        quote_a = self.lua.globals()._test_quote_id
        self.assertEqual(view._T.maintenanceRequestIds.MarketReleaseQuote, quote_a)

        # Route reset must discard quote A and all visible release/promotion transient state.
        view.PendingCharacterAction = "START_WAIT"
        view.PendingReleaseVersion = 99
        view.ReleaseConfirm.Enable = True
        view.PromotionConfirmPopup.Enable = True
        view.ResetSession(view)
        self.assertIsNone(view._T.maintenanceRequestIds.MarketReleaseQuote)
        self.assertEqual(view.PendingCharacterAction, "")
        self.assertEqual(view.PendingReleaseVersion, 0)
        self.assertFalse(view.ReleaseConfirm.Enable)
        self.assertFalse(view.PromotionConfirmPopup.Enable)

        view.Open(view)
        view.OnUpdate(view, 0.016)
        self.assertTrue(str(self.lua.globals()._test_load_id).startswith("ui-open-"))
        view.SelectedCharacterId = "character-b"
        view.FindCharacter = self.lua.eval("function() return {characterId='character-b'} end")
        lifecycle.SupportOpenReleaseQuote(lifecycle, "default")
        quote_b = self.lua.globals()._test_quote_id
        self.assertNotEqual(quote_b, quote_a)
        self.assertEqual(view._T.maintenanceRequestIds.MarketReleaseQuote, quote_b)

        # Late quote A from the previous visit must not arm B's confirmation.
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": quote_a}
        )
        view.OnMaintenanceRequestResult(view, self._event("MarketReleaseQuote"))
        self.assertEqual(view.PendingReleaseVersion, 0)
        self.assertFalse(view.ReleaseConfirmButton.Entity.Enable)
        self.assertEqual(self.lua.globals()._test_decode_calls, 0)

        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": quote_b}
        )
        view.OnMaintenanceRequestResult(view, self._event("MarketReleaseQuote"))
        self.assertEqual(view.PendingReleaseVersion, 7)
        self.assertIsNone(view._T.maintenanceRequestIds.MarketReleaseQuote)
        self.assertTrue(view.ReleaseConfirmButton.Entity.Enable)

        # Same-visit cancel also invalidates only the obsolete quote ownership.
        view.SelectedCharacterId = "character-c"
        view.FindCharacter = self.lua.eval("function() return {characterId='character-c'} end")
        lifecycle.SupportOpenReleaseQuote(lifecycle, "default")
        canceled_quote = self.lua.globals()._test_quote_id
        lifecycle.SupportCancelRelease(lifecycle, "default")
        self.assertIsNone(view._T.maintenanceRequestIds.MarketReleaseQuote)
        view.SelectedCharacterId = "character-d"
        view.FindCharacter = self.lua.eval("function() return {characterId='character-d'} end")
        lifecycle.SupportOpenReleaseQuote(lifecycle, "default")
        current_quote = self.lua.globals()._test_quote_id
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": canceled_quote}
        )
        decode_before = self.lua.globals()._test_decode_calls
        view.OnMaintenanceRequestResult(view, self._event("MarketReleaseQuote"))
        self.assertEqual(view.PendingReleaseVersion, 0)
        self.assertFalse(view.ReleaseConfirmButton.Entity.Enable)
        self.assertEqual(self.lua.globals()._test_decode_calls, decode_before)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": True, "code": "OK", "payloadJson": "{}", "clientActionId": current_quote}
        )
        view.OnMaintenanceRequestResult(view, self._event("MarketReleaseQuote"))
        self.assertEqual(view.PendingReleaseVersion, 7)

        lifecycle.SupportConfirmRelease(lifecycle, "default")
        release_id = self.lua.globals()._test_release_id
        self.assertEqual(view._T.maintenanceRequestIds.ReleaseCharacter, release_id)
        lifecycle.SupportCancelRelease(lifecycle, "default")
        # Canceling presentation must not pretend an already-dispatched mutation was canceled.
        self.assertEqual(view._T.maintenanceRequestIds.ReleaseCharacter, release_id)
        self.lua.globals()._test_envelope = self.lua.table_from(
            {"ok": False, "code": "VERSION_CONFLICT", "payloadJson": "", "clientActionId": release_id}
        )
        view.OnMaintenanceRequestResult(view, self._event("ReleaseCharacter"))
        self.assertIsNone(view._T.maintenanceRequestIds.ReleaseCharacter)
        before = view.StatusText.Text
        view.OnMaintenanceRequestResult(view, self._event("ReleaseCharacter"))
        self.assertEqual(view.StatusText.Text, before)

        view._T.maintenanceRequestIds.MarketReleaseQuote = "visit-old"
        view._T.maintenanceRequestIds.ReleaseCharacter = "mutation-old"
        view.PendingCharacterAction = "CLAIM_WAIT"
        view.PendingReleaseVersion = 5
        view.ReleaseConfirm.Enable = True
        view.PromotionConfirmPopup.Enable = True
        view.ResetSession(view)
        self.assertIsNone(view._T.maintenanceRequestIds.MarketReleaseQuote)
        self.assertIsNone(view._T.maintenanceRequestIds.ReleaseCharacter)
        self.assertEqual(view.PendingCharacterAction, "")
        self.assertEqual(view.PendingReleaseVersion, 0)
        self.assertFalse(view.ReleaseConfirm.Enable)
        self.assertFalse(view.PromotionConfirmPopup.Enable)

        view._T.maintenanceRequestIds.MarketReleaseQuote = "visit-close"
        view._T.maintenanceRequestIds.ReleaseCharacter = "mutation-close"
        view.PendingCharacterAction = "RELEASE"
        view.PendingReleaseVersion = 6
        view.ReleaseConfirm.Enable = True
        view.PromotionConfirmPopup.Enable = True
        view.ReturnRoute = "PRODUCT_HOME"
        view.SnapshotLoadSerial = 0
        view.AvatarApplySerial = 0
        view.AvatarSettleTimerId = 0
        view.CharacterAvatar = None
        self.lua.execute(
            """
            _ExpeditionMaintenanceInteractionSupportLogic.SupportCancelEquipmentConfirm = function() end
            _UIScreenStateLogic = { Navigate = function() end }
            """
        )
        lifecycle.SupportClose(lifecycle, "default")
        self.assertIsNone(view._T.maintenanceRequestIds.MarketReleaseQuote)
        self.assertIsNone(view._T.maintenanceRequestIds.ReleaseCharacter)
        self.assertEqual(view.PendingCharacterAction, "")
        self.assertEqual(view.PendingReleaseVersion, 0)
        self.assertFalse(view.ReleaseConfirm.Enable)
        self.assertFalse(view.PromotionConfirmPopup.Enable)


class MaintenanceLifecycleResponseOwnershipRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('MaintenanceInstructorRequestRecoveryLogic')
        self.h.load_class('ExpeditionMaintenanceUILogic', {
            'TrackMaintenanceMutation', 'AcceptMaintenanceMutation', 'MaintenanceMutationContextStamp',
            'HandleChildSkillMutationResult'})
        load_authored_handler(self.h, 'ExpeditionMaintenanceUILogic', 'OnMaintenanceRequestResult')
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {
            'Install', 'GetContext', 'SupportHandleCharacterActionResult',
            'SupportAssignSelectedInstructor', 'SupportUnassignSelectedInstructor', 'SupportHandleInstructorResult'})
        self.h.load_class('ExpeditionMaintenanceActionControllerLogic', {
            'Install', 'GetContext', 'TrackMaintenanceRequest', 'RequestPromotionOperation',
            'RequestAssignFirstInstructor'})
        self.lua = self.h.lua
        self.lua.execute('''
            _MaintenanceInstructorRequestRecoveryLogic:OnEndPlay()
            maintenanceView=_ExpeditionMaintenanceUILogic
            local view=maintenanceView
            view.ScreenRoot={Enable=true};view.Bridge={};view._T={maintenanceRequestIds={}}
            view.SelectedCharacterId='C1';view.SelectedItemId='';view.PolicyEditorMode='PRESET'
            view.CustomCharacterId='';view.CustomPrimaryKey='';view.CustomSecondaryKeys={}
            view.StatusText={Text='before'};view.Snapshot={marker='current'}
            view.SelectedInstructorAssignButton={Enable=true};view.SelectedInstructorUnassignButton={Enable=true}
            maintenanceRenders=0;maintenanceCalls={}
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=2}end}
            _MaintenanceInstructorLayoutLogic={RefreshRequestPresentation=function()maintenanceRenders=maintenanceRenders+1 end}
            _NoticePopupLogic={Show=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _RandomConsumablePresentationLogic={NotifyFailure=function()return false end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,payload)return payload end,
                DecodeObject=function(_,payload)return payload end}
            _ExpeditionMaintenanceInteractionSupportLogic={SupportEquipmentConfirmGeneration=function()return 0 end}
            _ExpeditionMaintenanceRosterPolicyLogic={FindInstructor=function(_,snapshot,id)return snapshot.lifecycle.instructors[id]end}
            _ExpeditionMaintenanceActionControllerLogic.TryAutoClaimPromotion=function()return false end
            _UtilLogic={NewGuid=function()return 'guid-'..tostring(#maintenanceCalls+1)end}
            local context={StatusText=view.StatusText,ScreenRoot=view.ScreenRoot,
                GetTemp=function()return view._T end,
                SelectedInstructorAssignButton=view.SelectedInstructorAssignButton,
                SelectedInstructorUnassignButton=view.SelectedInstructorUnassignButton,
                GetBridge=function()return view.Bridge end,GetSnapshot=function()return view.Snapshot end,
                GetSelectedCharacterId=function()return view.SelectedCharacterId end,
                GetSelectedInstructorId=function()return 'I1' end,
                SetSnapshot=function(value)view.Snapshot=value end,
                GetPendingCharacterAction=function()return view.PendingCharacterAction or '' end,
                SetPendingCharacterAction=function(value)view.PendingCharacterAction=value end,
                RefreshDynamicSelections=function()end,
                Render=function()maintenanceRenders=maintenanceRenders+1 end,
                TrackMutation=function(operation,id)view:TrackMaintenanceMutation(operation,id)end,
                AcceptMutation=function(operation,id)return view:AcceptMaintenanceMutation(operation,id)end,
                RefreshInstructorRequest=function()maintenanceRenders=maintenanceRenders+1 end,
                TrackPromotionClaim=function()end,BeginPromotionGrowth=function()return false end}
            _ExpeditionMaintenanceLifecycleSupportLogic:Install('default',context)
            _ExpeditionMaintenanceActionControllerLogic:Install('default',context)
            function lifecycle_reply(operation,id,ok)
                view:OnMaintenanceRequestResult({Topic='REQUEST_RESULT',Action=operation,
                    PayloadJson={clientActionId=id,ok=ok,code=ok and 'OK' or 'FAIL',payloadJson={marker=id}}})
            end
            function assert_tracked(operation,id)
                local instructor=_MaintenanceInstructorRequestRecoveryLogic.Intent
                assert(view._T.maintenanceRequestIds[operation]==id or (instructor~=nil and instructor.operation==operation
                    and instructor.requestId==id and instructor.submitted),'lifecycle RPC left before request ownership was recorded')
                table.insert(maintenanceCalls,{operation=operation,id=id})
            end
            _GameRequestBridgeFacilityLogic={
                RequestStartLifecycleJob=function(_,bridge,kind,character,id)assert_tracked('StartLifecycleJob',id)end,
                RequestClaimLifecycleJob=function(_,bridge,job,id)assert_tracked('ClaimLifecycleJob',id)end,
                RequestAcceleratePromotionJob=function(_,bridge,job,id)assert_tracked('AcceleratePromotion',id)end,
                RequestAssignLifecycleInstructor=function(_,bridge,instructor,character,id)assert_tracked('AssignLifecycleInstructor',id)end,
                RequestUnassignLifecycleInstructor=function(_,bridge,character,id)assert_tracked('UnassignLifecycleInstructor',id)end}
        ''')

    def test_lifecycle_replies_pass_common_admission_before_rendering(self):
        self.lua.execute('''
            local view=maintenanceView
            for _,operation in ipairs({'StartLifecycleJob','ClaimLifecycleJob','AcceleratePromotion',
                'AssignLifecycleInstructor','UnassignLifecycleInstructor'}) do
                local original=view.Snapshot
                view._T.maintenanceNeedsReload=false
                local count=maintenanceRenders
                lifecycle_reply(operation,'foreign',true)
                assert(view.Snapshot==original and maintenanceRenders==count,
                    'foreign lifecycle result bypassed the common ownership boundary')
                assert(view._T.maintenanceNeedsReload)
                view:TrackMaintenanceMutation(operation,'owned-'..operation)
                lifecycle_reply(operation,'owned-'..operation,true)
                assert(view.Snapshot.marker=='owned-'..operation and maintenanceRenders==count+1)
                assert(view._T.maintenanceRequestIds[operation]==nil)
                lifecycle_reply(operation,'owned-'..operation,true)
                assert(maintenanceRenders==count+1,'duplicate lifecycle result repainted the screen')
                view:TrackMaintenanceMutation(operation,'changed-'..operation)
                view.SelectedCharacterId='C2'
                original=view.Snapshot
                lifecycle_reply(operation,'changed-'..operation,true)
                assert(view.Snapshot==original and maintenanceRenders==count+1)
                assert(view._T.maintenanceRequestIds[operation]==nil)
                view.SelectedCharacterId='C1'
            end
            view:TrackMaintenanceMutation('AssignLifecycleInstructor','failed')
            local count=maintenanceRenders
            lifecycle_reply('AssignLifecycleInstructor','failed',false)
            assert(maintenanceRenders==count+1 and view.StatusText.Text=='ui.facility.045FAIL')
            lifecycle_reply('AssignLifecycleInstructor','failed',false)
            assert(maintenanceRenders==count+1)
        ''')

    def test_all_maintenance_lifecycle_senders_track_before_dispatch(self):
        self.lua.execute('''
            local view=maintenanceView
            local controller=_ExpeditionMaintenanceActionControllerLogic
            local support=_ExpeditionMaintenanceLifecycleSupportLogic
            for _,mode in ipairs({'START','ACCELERATE','CLAIM'}) do
                controller:RequestPromotionOperation('default','C1',mode,'J1')
            end
            view.Snapshot.lifecycle={instructors={I1={assignedCharacterId=''}}}
            controller:RequestAssignFirstInstructor(view.Bridge,view.Snapshot,'C1')
            support:SupportAssignSelectedInstructor('default')
            view.Snapshot.lifecycle.instructors.I1.assignedCharacterId='C1'
            support:SupportHandleInstructorResult('default','AssignLifecycleInstructor',{
                ok=true,clientActionId=maintenanceCalls[5].id,payloadJson=view.Snapshot})
            support:SupportUnassignSelectedInstructor('default')
            assert(#maintenanceCalls==6)
            assert(view.Snapshot.lifecycle.instructors.I1.assignedCharacterId=='C1')
        ''')

    def test_retirement_start_after_popup_dismissal_requests_fresh_management_state(self):
        self.lua.execute('''
            local original=maintenanceView.Snapshot
            lifecycle_reply('StartRetirement','retirement-closed-before-ack',true)
            assert(maintenanceView.Snapshot==original and maintenanceView._T.maintenanceNeedsReload)
        ''')

    def test_release_quote_and_failure_keep_their_existing_exact_request_boundary(self):
        self.lua.execute('''
            local view=maintenanceView
            local context=_ExpeditionMaintenanceLifecycleSupportLogic:GetContext('default')
            context.ReleaseConfirmButton={Entity={Enable=false}}
            context.ReleaseQuoteText={Text='before'}
            context.SetPendingReleaseVersion=function(value)view.PendingReleaseVersion=value end
            _PresentationCopyCatalogLogic.Format=function(_,key,args)return key end
            local function quote(id)
                view:OnMaintenanceRequestResult({Topic='REQUEST_RESULT',Action='MarketReleaseQuote',
                    PayloadJson={clientActionId=id,ok=true,payloadJson={characterDataVersion=7,
                        characterName='C1',releasePayout=10,startPrice=20}}})
            end
            view.PendingReleaseVersion=0
            view._T.maintenanceRequestIds.MarketReleaseQuote='current-quote'
            quote('old-quote')
            assert(view.PendingReleaseVersion==0 and not context.ReleaseConfirmButton.Entity.Enable)
            quote('current-quote')
            assert(view.PendingReleaseVersion==7 and context.ReleaseConfirmButton.Entity.Enable)
            assert(view._T.maintenanceRequestIds.MarketReleaseQuote==nil)
            local text=context.ReleaseQuoteText.Text
            quote('current-quote')
            assert(context.ReleaseQuoteText.Text==text and view.PendingReleaseVersion==7)
            view._T.maintenanceRequestIds.ReleaseCharacter='current-release'
            lifecycle_reply('ReleaseCharacter','current-release',false)
            assert(view._T.maintenanceRequestIds.ReleaseCharacter==nil)
            assert(view.StatusText.Text=='ui.facility.045FAIL')
            view.StatusText.Text='newer-status'
            lifecycle_reply('ReleaseCharacter','current-release',false)
            assert(view.StatusText.Text=='newer-status')
        ''')


if __name__ == "__main__":
    unittest.main()
