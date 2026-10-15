"""Socket and chaos comparison text must show player units without changing saved values."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EngravingSocketPresentationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("MagicEngravingPresenterLogic", {"FormatSocketLine"})
        self.h.load_class("MagicEngravingUILogic", {"OpenChaosChoicePopup", "CloseChaosChoicePopup"})
        self.h.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _ClientDisplaySettingsLogic={StatLabel=function(_,key) return key end}
        ''')

    def test_percentage_details_match_display_units_without_mutating_sockets(self):
        self.h.lua.execute('''
            local p=_MagicEngravingPresenterLogic
            for _,option in ipairs({'PHYSICAL_REDUCTION','MAGIC_REDUCTION','CRITICAL_CHANCE_BP',
                'ACCURACY','EVASION','ELEMENT_RESIST_FIRE','FIRE_RESIST_BP'}) do
                local socket={occupied=true,optionType=option,value=500,tier='T5',socketIndex=2}
                local before=_HttpService:JSONEncode(socket)
                local text=p:FormatSocketLine(socket)
                assert(string.find(text.title,'+5.0%',1,true),option)
                assert(string.find(text.detail,'+5.0%',1,true),option..' exposed basis points')
                assert(not string.find(text.detail,'500',1,true),option)
                assert(_HttpService:JSONEncode(socket)==before,'display modified saved socket')
            end
        ''')

    def test_flat_and_empty_sockets_keep_their_existing_meaning(self):
        self.h.lua.execute('''
            local p=_MagicEngravingPresenterLogic
            local flat=p:FormatSocketLine({occupied=true,optionType='STAT_STR',value=7,tier='T2'})
            assert(flat.detail=='str +7' and flat.title=='str +7 (T2)')
            local empty=p:FormatSocketLine(nil)
            assert(not empty.occupied and empty.detail=='ui.engraving.empty_socket_desc')
        ''')

    def test_chaos_choice_shows_both_options_in_the_same_units(self):
        self.h.lua.execute('''
            local v=_MagicEngravingUILogic
            v.ChaosChoicePopup={Enable=false}
            v.ChaosPrevOptionText={};v.ChaosPrevDetailText={}
            v.ChaosCandOptionText={};v.ChaosCandDetailText={}
            local previous={occupied=true,optionType='PHYSICAL_REDUCTION',value=500,tier='T5'}
            local candidate={occupied=true,optionType='MAGIC_REDUCTION',value=750,tier='T7'}
            local before=_HttpService:JSONEncode({previous,candidate})
            v:OpenChaosChoicePopup('owned-pending-token',previous,candidate)
            assert(v.ChaosChoicePopup.Enable and v.PendingChaosToken=='owned-pending-token')
            assert(string.find(v.ChaosPrevOptionText.Text,'+5.0%',1,true))
            assert(string.find(v.ChaosPrevDetailText.Text,'+5.0%',1,true))
            assert(string.find(v.ChaosCandOptionText.Text,'+7.5%',1,true))
            assert(string.find(v.ChaosCandDetailText.Text,'+7.5%',1,true))
            assert(_HttpService:JSONEncode({previous,candidate})==before)
            v:CloseChaosChoicePopup()
            assert(not v.ChaosChoicePopup.Enable and v.PendingChaosToken=='')
        ''')


if __name__ == "__main__":
    unittest.main()
