"""A battle started from a rival encounter must return to a visible map window.

StartSquadApproachScene hides ScreenRoot/Window while the encounter scene plays. The battle intro's
covered hook tears the scene down with ResetTransientPresentation and the covered RESUME_MANUAL return
only re-enables ScreenRoot, so the window has to come back in the reset (2026-10-13 empty-screen bug).
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

ENCOUNTER = ROOT / 'RootDesk/MyDesk/Exploration/Presentation/ManualExplorationEncounterScenePresenterLogic.mlua'


class EncounterBattleMapWindowRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManualExplorationRequestPollSupportLogic', {'SupportResetTransientPresentation'})
        self.lua = self.h.lua
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            function entity(enabled) return {Enable=enabled} end
            _ManualExplorationBagUILogic={CancelDrag=function() end}
            _GameAudioPresentationLogic={SetActivity=function() end}
            window=entity(false)
            local fields={ScreenRoot=entity(true),ActivityRoot=entity(true),EventRoot=entity(false),
                AbandonConfirmRoot=entity(false),EncounterRoot=entity(true),NodeFunctionChoiceRoot=entity(false),
                MiniGamePopup=entity(false),TrapNotice=entity(false),
                GetMapWindow=function() return window end,
                GetTemp=function() return {} end,GetManual=function() return {} end,
                GetEncounterSceneTimerId=function() return 0 end,GetActivityTimerId=function() return 0 end,
                GetMiniGameTimerId=function() return 0 end}
            -- Unlisted accessors (Set*/Get*/ClearSharedBossRecovery...) are no-ops; unlisted entities are absent.
            context=setmetatable(fields,{__index=function(_,key)
                if string.match(key,'^%u%l+%u') and not string.match(key,'Button$') and not string.match(key,'%d$')
                    and not string.match(key,'Slash$') then
                    return function() end
                end
            end})
            local poll=_ManualExplorationRequestPollSupportLogic
            poll.GetContext=function() return context end
            poll.SupportClearPresentationTimers=function() end
        ''')

    def test_encounter_scene_hides_the_window_that_the_reset_must_restore(self):
        source = ENCOUNTER.read_text(encoding='utf-8-sig')
        self.assertIn('mapWindow.Enable = false', source)

    def test_reset_returns_the_hidden_map_window(self):
        self.lua.execute('''
            _ManualExplorationRequestPollSupportLogic:SupportResetTransientPresentation('default', 'BATTLE_INTRO')
            assert(window.Enable == true, 'map window stayed hidden after the encounter teardown')
            assert(context.ActivityRoot.Enable == false and context.EncounterRoot.Enable == false)
        ''')

    def test_context_without_a_map_window_is_left_alone(self):
        self.lua.execute('''
            context.GetMapWindow=nil
            _ManualExplorationRequestPollSupportLogic:SupportResetTransientPresentation('default', 'BATTLE_INTRO')
            assert(window.Enable == false)
        ''')


if __name__ == '__main__':
    unittest.main()
