"""Behavior contracts for native multi-return and platform API warning cleanup."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class BuildWarningBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()

    def test_json_escaping_round_trips_control_characters_and_unicode(self):
        bridge = self.h.load_class("GameRequestBridgeSupportLogic", only={"JsonString"})
        for value in ('', '"quoted"', '\\path\\', '\b\f\n\r\t', '대원 100% <장비>'):
            with self.subTest(value=value):
                self.assertEqual(json.loads(bridge.JsonString(bridge, value)), value)

    def test_sanitizing_keeps_trimming_and_length_limit(self):
        catalog = self.h.load_class("OperatorAccountFieldCatalogLogic", only={"SanitizeText"})
        self.assertEqual(catalog.SanitizeText(catalog, ' \t<a>\n ', 80), 'a')
        self.assertEqual(catalog.SanitizeText(catalog, 'abcdef', 3), 'abc')
        self.assertEqual(catalog.SanitizeText(catalog, '', 3), '')

    def test_stored_league_groups_retain_valid_tokens_and_reject_malformed(self):
        schedule = self.h.load_class("LeagueScheduleDomainLogic", only={"DecodeGroup", "EncodeGroup"})
        for source, expected in [('1,2,3', '1,2,3'), ('1.0,2e0,3', '1,2,3'), ('', '')]:
            decoded = schedule.DecodeGroup(schedule, source)
            self.assertEqual(schedule.EncodeGroup(schedule, decoded), expected)
        for source in ('1,,3', '1,', '0,2', '1.5,2', 'bad'):
            self.assertIsNone(schedule.DecodeGroup(schedule, source))

    def test_platform_variants_do_not_call_client_api_on_server(self):
        self.h.load_class("PresentationAssetVariantCatalogLogic", only={"Resolve", "OnBeginPlay"})
        self.h.lua.execute('''
            local c = _PresentationAssetVariantCatalogLogic
            local pc, mobile = string.rep("a", 32), string.rep("b", 32)
            c.Ready = true
            c.Entries = { KEY = {enabled=true, pcRuid=pc, mobileRuid=mobile, fallbackKey=""} }
            c.IsClient = function() return false end
            _ApplicationService = {IsMobilePlatform=function() error("server called client API") end}
            assert(c:Resolve("KEY", "") == pc)
            c:OnBeginPlay()
            c.IsClient = function() return true end
            _ApplicationService.IsMobilePlatform = function() return true end
            assert(c:Resolve("KEY", "") == mobile)
            c:OnBeginPlay()
            _ApplicationService.IsMobilePlatform = function() return false end
            assert(c:Resolve("KEY", "") == pc)
        ''')

    def test_platform_touch_and_shake_preserve_pc_mobile_and_reduced_motion(self):
        self.h.load_class("ScrollLogic", only={"IsValidTouch"})
        self.h.load_class("ScreenShakePresenterLogic", only={"ResolveIntensity"})
        self.h.lua.execute('''
            local mobile, reduced = false, false
            _ApplicationService = {IsPCPlatform=function() return not mobile end,
                IsMobilePlatform=function() return mobile end}
            _ClientDisplaySettingsLogic = {IsReducedMotion=function() return reduced end}
            local d = {intensity=20, mobileIntensityBp=5000, reducedMotionBp=2500}
            assert(_ScrollLogic:IsValidTouch(-1))
            assert(not _ScrollLogic:IsValidTouch(0))
            assert(_ScreenShakePresenterLogic:ResolveIntensity(d) == 20)
            mobile = true
            assert(_ScreenShakePresenterLogic:ResolveIntensity(d) == 10)
            reduced = true
            assert(_ScreenShakePresenterLogic:ResolveIntensity(d) == 2.5)
        ''')

    def test_void_context_callbacks_forward_arguments_once(self):
        presentation = self.h.load_class("ExpeditionPresentationUILogic", only={"PopulateRegistryContext2"})
        manual = self.h.load_class("ManualExplorationUILogic", only={"PopulateRegistryContext2", "PopulateRegistryContext3"})
        self.h.lua.globals().presentationAdapter = presentation
        self.h.lua.globals().manualAdapter = manual
        self.h.lua.execute('''
            local groups = {
                {presentationAdapter, "PopulateRegistryContext2", {
                    "ApplyResourceHud", "OnErrorDismiss", "OnHomeStart", "OnResultClaim", "OnSystemMenu"}},
                {manualAdapter, "PopulateRegistryContext2", {
                    "ApplyDungeonTheme", "ApplyMapCamera", "ConfigureGatheringSite", "EnsureNodeHandlers", "EnsurePollTimer"}},
                {manualAdapter, "PopulateRegistryContext3", {
                    "RefreshInventory", "RenderContextActions", "RenderNodeFunctionChoice", "RenderRivalParties",
                    "RenderSquadEncounter", "RenderTraceIntel", "UpdateExplorationHudLayout"}}
            }
            local total = 0
            for _, group in ipairs(groups) do
                local view, context, calls = {}, {}, {}
                for _, name in ipairs(group[3]) do
                    local key = name
                    view[key] = function(self, ...)
                        assert(self == view)
                        calls[key] = (calls[key] or 0) + 1
                        if key == "ApplyResourceHud" then
                            local gold, energy, wallet = ...
                            assert(gold == 7 and energy == 8 and wallet == 9)
                        end
                    end
                end
                group[1][group[2]](view, context)
                for _, name in ipairs(group[3]) do
                    assert(select("#", context[name](7, 8, 9)) == 0)
                    assert(calls[name] == 1)
                    total = total + 1
                end
            end
            assert(total == 17)
        ''')


if __name__ == "__main__":
    unittest.main()
