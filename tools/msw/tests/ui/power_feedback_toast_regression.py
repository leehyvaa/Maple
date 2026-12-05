"""Authored combat-power toast: dispatch entry never toasts an unchanged total over the loading screen."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PowerFeedbackToastRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PowerChangeFeedbackLogic', {'CaptureMutation', 'ConsumePendingDelta', 'PresentDelta',
            'ClearCurrentPending', 'ReplaceToken'})
        self.h.lua.execute('''
            log=function()end;log_warning=function()end
            guid=0;_UtilLogic={NewGuid=function()guid=guid+1;return 'g'..guid end}
            power=100
            _PowerChangeFeedbackSupportLogic={ResolveScope=function()return {power=power,breakdown={}}end,
                CollectReasonKeys=function()return {'FORMATION_CHANGED'}end,ReasonLocaleKey=function(_,k)return k end}
            _PresentationCopyCatalogLogic={Text=function(_,k)return k end}
            toasts={}
            _ToastPresenterLogic={ShowLocalized=function(_,key)table.insert(toasts,key)end,
                ShowText=function(_,text)table.insert(toasts,text)end}
            feedback=_PowerChangeFeedbackLogic
        ''')

    def test_dispatch_unchanged_total_is_silent_but_change_still_toasts(self):
        self.h.lua.execute('''
            local id=feedback:CaptureMutation({},'FORMATION_CHANGED','squad-1','dispatch-set-squad-')
            feedback:PresentDelta(id,{});assert(#toasts==0 and feedback.Pending==nil)
            id=feedback:CaptureMutation({},'FORMATION_CHANGED','squad-1','dispatch-set-squad-')
            power=130;feedback:PresentDelta(id,{});assert(#toasts==1)
        ''')

    def test_maintenance_unchanged_total_still_toasts(self):
        self.h.lua.execute('''
            local id=feedback:CaptureMutation({},'EQUIPMENT_CHANGED','c1','ui-equip-')
            feedback:PresentDelta(id,{});assert(#toasts==1 and toasts[1]=='ui.combat.power.unchanged')
        ''')


if __name__ == '__main__':
    unittest.main()
