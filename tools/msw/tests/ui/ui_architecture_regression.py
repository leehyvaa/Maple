"""Actual-body regressions for client UI request/session and reset boundaries.

Run from the repository root with:
    python tools/msw/tests/ui/ui_architecture_regression.py

The tests intentionally execute authored .mlua bodies through mlua_test_harness;
they are not Maker runtime/type-check validation.
"""

from pathlib import Path
import re
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness  # noqa: E402


def load_authored_handler(harness, class_name, handler_name):
    """Compile one actual handler body using the same Lua runtime/transforms as the harness."""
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


class UIArchitectureRegressionTests(unittest.TestCase):
    def test_champions_open_uses_the_same_correlated_read_as_refresh(self):
        harness = create_harness()
        harness.load_class("ChampionsRequestRecoveryLogic")
        harness.load_class("HeadquartersUILogic", {"Open", "RefreshSeason", "RequestSeasonRefresh", "InstallChampionsRecovery"})
        harness.lua.execute("""
            local view = _HeadquartersUILogic
            local bridge, calls = {}, 0
            _EntityService={GetEntityByPath=function() return nil end}
            _UtilLogic.ElapsedSeconds=0
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            view.ScreenRoot = {Enable=false}
            view.EnsureInitialized = function() end
            view.GetBridge = function() return bridge end
            view.SetState = function() end
            view.RefreshChampionsActionButtons=function()end
            view.ShowToast=function()end
            view.Navigate = function(self,screen) self.CurrentScreen=screen end
            _HeadquartersEnergyPurchaseUILogic = {Close=function(self,reason) assert(reason == 'HQ_OPEN') end}
            _PresentationCopyCatalogLogic = {Text=function(self,key) return key end}
            _GameRequestBridgeSeasonLogic.RequestGetSeason = function(self,owner,requestId)
                assert(owner == bridge and requestId == view._T.hqReadIds.GetSeason)
                assert(view._T.hqReadScreens.GetSeason == 'CHAMPIONS')
                calls = calls + 1
            end
            view:Open('CHAMPIONS')
            assert(calls == 1 and view.CurrentScreen == 'CHAMPIONS' and view.ScreenRoot.Enable)
            local firstId = view._T.hqReadIds.GetSeason
            view:RefreshSeason()
            assert(calls == 1, "A pending season read must be coalesced")
            _GameRequestBridgeSeasonLogic.RequestObserveSeason=function(self,owner,season,requestId)
                assert(owner==bridge and season=='' and requestId==view._T.hqReadIds.GetSeason)
                calls=calls+1
            end
            _UIRequestWaitLogic:Advance(2)
            _UIRequestWaitLogic:Advance(2)
            assert(calls == 2 and view._T.hqReadIds.GetSeason ~= firstId)
        """)

    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.harness.load_class("UIRequestWaitLogic")
        cls.harness.load_class("ChampionsRequestRecoveryLogic")
        cls.harness.load_class("HeadquartersAlliancePresenterLogic", {"IsAllianceOperation"})
        cls.lua = cls.harness.lua
        cls.maintenance = cls.harness.load_class("ExpeditionMaintenanceUILogic", {"OnUpdate"})
        load_authored_handler(
            cls.harness, "ExpeditionMaintenanceUILogic", "OnMaintenanceRequestResult"
        )
        cls.maintenance_interaction = cls.harness.load_class(
            "ExpeditionMaintenanceInteractionSupportLogic",
            {"Install", "GetContext", "SupportOpen", "SupportResetSession"},
        )
        cls.headquarters = cls.harness.load_class("HeadquartersUILogic", set())
        load_authored_handler(
            cls.harness, "HeadquartersUILogic", "OnHeadquartersRequestResult"
        )
        cls.headquarters_lifecycle = cls.harness.load_class(
            "HeadquartersLifecycleSupportLogic", {"Install", "GetContext", "SupportResetSession"}
        )
        cls.headquarters_navigation = cls.harness.load_class(
            "HeadquartersNavigationSupportLogic", {"Install", "GetContext", "RefreshResourceHud"}
        )
        cls.codex = cls.harness.load_class(
            "RuleCodexUILogic", {"ResetSession", "CloseContext"}
        )
        cls.audio_persistence = cls.harness.load_class(
            "ClientAudioSettingsPersistenceLogic"
        )
        load_authored_handler(
            cls.harness, "ClientAudioSettingsPersistenceLogic", "OnAudioSettingsEvent"
        )
        cls.display_persistence = cls.harness.load_class(
            "ClientDisplaySettingsPersistenceLogic"
        )
        load_authored_handler(
            cls.harness, "ClientDisplaySettingsPersistenceLogic", "OnDisplaySettingsEvent"
        )
        cls.audio_cue = cls.harness.load_class("AudioCueLogic", set())
        load_authored_handler(cls.harness, "AudioCueLogic", "OnAudioSettingsChanged")
        cls.party_hud = cls.harness.load_class("PartyStatusHudUILogic", {"OnEndPlay"})

    def setUp(self):
        # The harness keeps singleton-like objects, matching Maker Logic lifetime.
        # Reset only the transient fields each case owns.
        self.lua.execute(
            """
            function isvalid(value) return type(value) == "table" and value.destroyed ~= true end
            _test_decode_calls = 0
            _test_maintenance_calls = 0
            _test_request_seen_before_dispatch = false
            _test_last_request_id = ''
            _test_retry_calls = 0
            _test_pending_at_retry = 'unset'
            _test_sfx_reconcile_calls = 0
            _test_sink_release_calls = 0
            _test_sink_last_handlers = 'unset'
            _UIRequestWaitLogic:OnEndPlay()
            _PresentationCopyCatalogLogic = { Text = function(self, key) return key end }
            _IllustratedLoadingLogic = { Complete = function() end }
            _HeadquartersExplorationEntryLogic = { ResetSession = function() end }
            _UITransitionStatusLogic = { IsIdle=function() return true end,IsSwapSettled=function() return true end }
            _ExpeditionMaintenanceInteractionSupportLogic = {
                SupportCancelEquipmentConfirm = function() end
            }
            """
        )

    def _event(self, action):
        return self.lua.table_from(
            {"Topic": "REQUEST_RESULT", "Action": action, "PayloadJson": "{}"}
        )

    def _install_maint_context(self, view):
        # Mirror the facade context: stable handles plus getter/setter closures over one view.
        self.lua.globals()._test_maint_view = view
        ctx = self.lua.eval(
            """
            (function(view)
                return {
                    ScreenRoot = view.ScreenRoot,
                    StatusText = view.StatusText,
                    GetTemp = function() return view._T end,
                    GetBridge = function() return view.Bridge end,
                    SetBridge = function(value) view.Bridge = value end,
                    GetCurrentTab = function() return view.CurrentTab end,
                    SetReturnRoute = function(value) view.ReturnRoute = value end,
                    SetPendingReleaseVersion = function(value) view.PendingReleaseVersion = value end,
                    SetPendingCharacterAction = function(value) view.PendingCharacterAction = value end,
                    GetAvatarSettleTimerId = function() return view.AvatarSettleTimerId end,
                    SetAvatarSettleTimerId = function(value) view.AvatarSettleTimerId = value end,
                    GetCharacterAvatar = function() return view.CharacterAvatar end,
                    BumpSnapshotLoadSerial = function() view.SnapshotLoadSerial = (view.SnapshotLoadSerial or 0) + 1 end,
                    BumpAvatarApplySerial = function() view.AvatarApplySerial = (view.AvatarApplySerial or 0) + 1 end,
                    FindCharacter = function() return view.FindCharacter and view:FindCharacter() or nil end,
                }
            end)
            """
        )(view)
        support = self.maintenance_interaction
        support.Install(support, "default", ctx)

    def test_maintenance_rejects_previous_visit_load_before_any_handler_side_effect(self):
        view = self.maintenance
        view.ScreenRoot = self.lua.table_from({"Enable": True})
        view.Bridge = self.lua.table()
        view.StatusText = self.lua.table_from({"Text": "unchanged"})
        view._T.maintenanceLoadId = "ui-open-current"
        self.lua.execute(
            """
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function()
                    return { ok = true, code = 'OK', payloadJson = '{}', clientActionId = 'ui-open-old' }
                end,
                DecodeObject = function()
                    _test_decode_calls = _test_decode_calls + 1
                    return {}
                end
            }
            _ExpeditionMaintenanceLifecycleSupportLogic = {
                SupportHandleCharacterActionResult = function()
                    _test_maintenance_calls = _test_maintenance_calls + 1
                    return false
                end
            }
            """
        )

        view.OnMaintenanceRequestResult(view, self._event("Load"))

        self.assertEqual(view._T.maintenanceLoadId, "ui-open-current")
        self.assertEqual(self.lua.globals()._test_decode_calls, 0)
        self.assertEqual(self.lua.globals()._test_maintenance_calls, 0)
        self.assertEqual(view.StatusText.Text, "unchanged")

    def test_maintenance_records_load_id_before_cache_dispatch(self):
        view = self.maintenance
        view._T.maintenanceLoadId = ""
        view.ReturnRoute = "PRODUCT_HOME"
        view.ScreenRoot = self.lua.table_from({"Enable": False})
        view.SnapshotLoadSerial = 0
        view.AvatarApplySerial = 0
        view.AvatarSettleTimerId = 0
        view.EquipmentConfirmPopup = None
        view.CharacterAvatar = None
        view.StatusText = self.lua.table_from({"Text": ""})
        view.Bridge = self.lua.eval(
            """
            { RequestLoadCached = function(self, requestId)
                _test_last_request_id = requestId
                _test_request_seen_before_dispatch =
                    _ExpeditionMaintenanceUILogic._T.maintenanceLoadId == requestId
            end }
            """
        )
        support = self.maintenance_interaction
        self._install_maint_context(view)

        support.SupportOpen(support, "default")
        self.assertTrue(view._T.maintenanceLoadQueued)
        view.OnUpdate(view, 0.016)

        request_id = self.lua.globals()._test_last_request_id
        self.assertTrue(request_id.startswith("ui-open-"))
        self.assertTrue(self.lua.globals()._test_request_seen_before_dispatch)
        self.assertEqual(view._T.maintenanceLoadId, request_id)

    def test_maintenance_reset_invalidates_load_without_unwiring_lifetime_handlers(self):
        view = self.maintenance
        view._T.maintenanceLoadId = "ui-open-current"
        view.Handlers = self.lua.table_from({"sentinel": "keep"})
        view.AvatarSettleTimerId = 0
        view.EquipmentConfirmPopup = None
        support = self.maintenance_interaction
        self._install_maint_context(view)
        self.lua.execute(
            "_ExpeditionMaintenanceGridPresenterLogic = { ResetSession = function() end }"
        )

        support.SupportResetSession(support, "default")

        self.assertEqual(view._T.maintenanceLoadId, "")
        self.assertEqual(view.Handlers.sentinel, "keep")

    def test_headquarters_rejects_cached_load_owned_by_another_screen(self):
        view = self.headquarters
        view.ScreenRoot = self.lua.table_from({"Enable": True})
        view.CurrentScreen = "HOME"
        self.lua.execute(
            """
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function()
                    return { ok = true, code = 'OK', payloadJson = '{}', clientActionId = 'ui-load-old' }
                end,
                DecodeObject = function()
                    _test_decode_calls = _test_decode_calls + 1
                    return {}
                end
            }
            """
        )

        view.OnHeadquartersRequestResult(view, self._event("Load"))

        self.assertEqual(self.lua.globals()._test_decode_calls, 0)

    def test_headquarters_rejects_stale_or_wrong_internal_screen_read(self):
        view = self.headquarters
        view.ScreenRoot = self.lua.table_from({"Enable": True})
        view.CurrentScreen = "HOME"
        view._T.hqReadIds = self.lua.table_from({"GetSeason": "season-current"})
        view._T.hqReadScreens = self.lua.table_from({"GetSeason": "CHAMPIONS"})
        self.lua.execute(
            """
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function()
                    return { ok = true, code = 'OK', payloadJson = '{}', clientActionId = 'season-old' }
                end,
                DecodeObject = function()
                    _test_decode_calls = _test_decode_calls + 1
                    return {}
                end
            }
            """
        )

        view.OnHeadquartersRequestResult(view, self._event("GetSeason"))
        self.assertEqual(view._T.hqReadIds.GetSeason, "season-current")
        self.assertEqual(self.lua.globals()._test_decode_calls, 0)

        self.lua.execute(
            """
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = true, code = 'OK', payloadJson = '{}', clientActionId = 'season-current' }
            end
            """
        )
        view.OnHeadquartersRequestResult(view, self._event("GetSeason"))
        self.assertEqual(view._T.hqReadIds.GetSeason, "season-current")
        self.assertEqual(self.lua.globals()._test_decode_calls, 0)

    def test_headquarters_records_resource_id_before_dispatch_and_reset_invalidates_it(self):
        view = self.headquarters
        view._T.hqReadIds = self.lua.table()
        view._T.hqReadScreens = self.lua.table()
        bridge = self.lua.table()
        view.GetBridge = self.lua.eval("function() return _test_hq_bridge end")
        self.lua.globals()._test_hq_bridge = bridge
        self.lua.execute(
            """
            _GameRequestBridgeSessionLogic = {
                RequestScreenData = function(self, bridge, scope, requestId)
                    _test_last_request_id = requestId
                    _test_request_seen_before_dispatch =
                        _HeadquartersUILogic._T.hqReadIds.GetResourceHud == requestId
                end
            }
            -- Both supports now read an installed "default" context (GetBridge/GetTemp) instead of a
            -- passed view; back it by this facade so _T ownership bookkeeping stays shared.
            __hq_ctx = {
                GetBridge = function() return _HeadquartersUILogic:GetBridge() end,
                GetTemp = function() return _HeadquartersUILogic._T end,
            }
            _HeadquartersNavigationSupportLogic:Install("default", __hq_ctx)
            _HeadquartersLifecycleSupportLogic:Install("default", __hq_ctx)
            """
        )

        self.headquarters_navigation.RefreshResourceHud(self.headquarters_navigation, "default")

        request_id = self.lua.globals()._test_last_request_id
        self.assertTrue(request_id.startswith("hq-resource-load-"))
        self.assertTrue(self.lua.globals()._test_request_seen_before_dispatch)
        self.assertEqual(view._T.hqReadScreens.GetResourceHud, "HOME")

        lifecycle = self.headquarters_lifecycle
        view.Handlers = self.lua.table_from({"sentinel": "keep"})
        lifecycle.SupportResetSession(lifecycle, "default")
        self.assertIsNone(view._T.hqReadIds.GetResourceHud)
        self.assertEqual(view.Handlers.sentinel, "keep")

    def test_codex_reset_closes_inline_help_without_lifetime_unbind(self):
        codex = self.codex
        panel = self.lua.table_from({"Enable": True})
        codex.ContextPanels = self.lua.table_from(
            {"MANAGEMENT": self.lua.table_from({"panel": panel})}
        )
        codex.OpenContextKey = "MANAGEMENT"
        codex.ScreenRoot = self.lua.table_from({"Enable": True})
        codex.ReturnAction = "RESUME_MANUAL"

        codex.ResetSession(codex)

        self.assertFalse(panel.Enable)
        self.assertEqual(codex.OpenContextKey, "")
        self.assertFalse(codex.ScreenRoot.Enable)
        self.assertEqual(codex.ReturnAction, "OPEN_PRODUCT_HOME")

    def test_audio_settings_failure_consumes_request_before_retry(self):
        owner = self.audio_persistence
        owner.PendingSaveRequestId = "audio-current"
        owner.SaveRetryCount = 0
        owner.RetryLatestSave = self.lua.eval(
            """
            function(self)
                _test_retry_calls = _test_retry_calls + 1
                _test_pending_at_retry = self.PendingSaveRequestId
            end
            """
        )
        self.lua.execute(
            """
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function()
                    return { ok = false, code = 'RATE_LIMITED', clientActionId = 'audio-current' }
                end
            }
            """
        )
        event = self._event("SetAudioSettings")

        owner.OnAudioSettingsEvent(owner, event)
        self.assertEqual(owner.PendingSaveRequestId, "")
        self.assertEqual(self.lua.globals()._test_pending_at_retry, "")
        self.assertEqual(self.lua.globals()._test_retry_calls, 1)

        owner.OnAudioSettingsEvent(owner, event)
        self.assertEqual(self.lua.globals()._test_retry_calls, 1)

    def test_display_settings_failure_consumes_request_before_retry(self):
        owner = self.display_persistence
        owner.PendingSaveRequestId = "display-current"
        owner.SaveRetryCount = 0
        owner.RetryLatestSave = self.lua.eval(
            """
            function(self)
                _test_retry_calls = _test_retry_calls + 1
                _test_pending_at_retry = self.PendingSaveRequestId
            end
            """
        )
        self.lua.execute(
            """
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function()
                    return { ok = false, code = 'RATE_LIMITED', clientActionId = 'display-current' }
                end
            }
            """
        )
        event = self._event("SetDisplaySettings")

        owner.OnDisplaySettingsEvent(owner, event)
        self.assertEqual(owner.PendingSaveRequestId, "")
        self.assertEqual(self.lua.globals()._test_pending_at_retry, "")
        self.assertEqual(self.lua.globals()._test_retry_calls, 1)

        owner.OnDisplaySettingsEvent(owner, event)
        self.assertEqual(self.lua.globals()._test_retry_calls, 1)

    def test_audio_cue_skips_loop_restart_for_irrelevant_or_duplicate_snapshot(self):
        owner = self.audio_cue
        owner.MasterVolume = 0.8
        owner.SFXVolume = 0.6
        owner.SettingsReady = True
        owner.OnSFXVolumeChanged = self.lua.eval(
            "function(self) _test_sfx_reconcile_calls = _test_sfx_reconcile_calls + 1 end"
        )
        self.lua.globals()._test_audio_payload = self.lua.table_from(
            {"masterVolume": 0.8, "sfxVolume": 0.6, "loaded": True}
        )
        self.lua.execute(
            """
            _UIPresentationEventBusLogic = {
                DecodePresentationEnvelope = function() return _test_audio_payload end
            }
            """
        )
        event = self.lua.table_from(
            {"Topic": "AUDIO_SETTINGS", "Action": "LOCAL_CHANGED", "PayloadJson": "{}"}
        )

        owner.OnAudioSettingsChanged(owner, event)
        self.assertEqual(self.lua.globals()._test_sfx_reconcile_calls, 0)

        self.lua.globals()._test_audio_payload = self.lua.table_from(
            {"masterVolume": 0.8, "sfxVolume": 0.5, "loaded": True}
        )
        owner.OnAudioSettingsChanged(owner, event)
        self.assertEqual(self.lua.globals()._test_sfx_reconcile_calls, 1)

    def test_party_hud_lifetime_teardown_releases_sink_closures(self):
        owner = self.party_hud
        self.lua.execute(
            """
            _PartyStatusHudSinkLogic = {
                RegisterHandlers = function(self, handlers)
                    _test_sink_release_calls = _test_sink_release_calls + 1
                    _test_sink_last_handlers = handlers
                end
            }
            _PartyStatusHudPresenterLogic = {
                ClearMapHpPresentation = function() _test_hp_released=true end,
                DisconnectStatusHandlers = function() end,
                HideTooltip = function() end
            }
            _BossStatusCardPresenterLogic = { ReleaseBindings = function() _test_boss_card_released = true end }
            _LowHealthVignettePresenterLogic = {Clear=function(_,reason) assert(reason=="END_PLAY"); _test_vignette_released=true end}
            _SupplyBlackoutOverlayLogic = {Clear=function(_,reason) assert(reason=="END_PLAY"); _test_blackout_released=true end}
            """
        )

        owner.OnEndPlay(owner)

        self.assertEqual(self.lua.globals()._test_sink_release_calls, 1)
        self.assertIsNone(self.lua.globals()._test_sink_last_handlers)
        self.assertTrue(self.lua.globals()._test_boss_card_released)
        self.assertTrue(self.lua.globals()._test_vignette_released)
        self.assertTrue(self.lua.globals()._test_blackout_released)
        self.assertTrue(self.lua.globals()._test_hp_released)


if __name__ == "__main__":
    unittest.main()
