"""Execute authored music routing; no claim of native audio playback."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class BGMGrowthRouteRegression(unittest.TestCase):
    def test_growth_summary_uses_result_without_masking_unknown_or_overlay_routes(self):
        h = create_harness()
        h.load_class('BGMStateLogic', {'BuildRouteStateMaps', 'ResolveState', 'ApplyNavigation', 'ResolveMusic'})
        h.load_class('AudioCueLogic', {'SetNavigationScreen'})
        h.lua.execute('''
            local music = _BGMStateLogic
            local warnings = {}
            log_warning = function(message) table.insert(warnings, message) end
            music:BuildRouteStateMaps()
            music.CurrentState = 'MANAGEMENT'
            assert(music:ResolveState('OPEN_LEVEL_UP_SUMMARY', 'SKILL_CHOICE') == 'RESULT')
            assert(music:ResolveState('SHOW_EXPEDITION_LEVEL_UP', 'SKILL_CHOICE') == 'RESULT')
            assert(music:ResolveState('OPEN_REWARD_SUMMARY', 'REWARD_SUMMARY') == 'RESULT')
            assert(music:ResolveState('OPEN_APPEARANCE', 'APPEARANCE') == 'APPEARANCE')
            music.CurrentState = 'APPEARANCE'
            assert(music:ResolveState('OPEN_MEMBER_DETAIL', 'MEMBER_DETAIL') == 'MANAGEMENT')
            assert(music:ResolveState('OPEN_MANAGEMENT', 'MANAGEMENT') == 'MANAGEMENT')
            assert(music:ResolveState('OPEN_SHOWCASE_MENU', 'SHOWCASE_MENU') == 'HOME')
            music.CurrentState = 'MANAGEMENT'
            assert(music:ResolveState('OPEN_RULE_CODEX', 'RULE_CODEX') == 'MANAGEMENT')
            assert(#warnings == 0)
            local applied = {}
            music.ApplyState = function(self, state) table.insert(applied, state) end
            music.SettingsReady = false
            music:ApplyNavigation('OPEN_LEVEL_UP_SUMMARY', 'SKILL_CHOICE')
            assert(music.PendingState == 'RESULT' and #applied == 0)
            music.SettingsReady = true
            music.Ready = true
            music:ApplyNavigation('OPEN_LEVEL_UP_SUMMARY', 'SKILL_CHOICE')
            assert(#applied == 1 and applied[1] == 'RESULT')
            assert(music:ResolveState('NOT_A_ROUTE', 'NOT_A_SCREEN') == '')
            assert(#warnings == 1 and string.find(warnings[1], 'BGM_ROUTE_UNKNOWN', 1, true))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
