"""The one item detail popup: a tapped item icon opens the shared centred card, Back closes it first.

Every screen passes a reward-row shaped table to ItemDetailPopupLogic:Open, so the card shows the same
RewardRowPresenterLogic.DetailCard text everywhere (2026-10-13). The reward summary is the first caller.
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ItemDetailPopupRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ItemDetailPopupLogic', {'Bind', 'Open', 'Paint', 'IsOpen', 'Close', 'HandleBack'})
        self.lua = self.h.lua
        self.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            ButtonClickEvent={}
            function makeEntity(name)
                local e={Name=name,Enable=false,children={},UITransformComponent={RectSize=Vector2(420,200)}}
                function e:GetChildByName(n) return self.children[n] end
                function e:ConnectEvent(_,fn) self.click=fn return 1 end
                return e
            end
            root=makeEntity('ScreenRoot');back=makeEntity('Dim');back.Enable=true
            card=makeEntity('Card');card.Enable=true
            root.children.Dim=back;back.children.Card=card;card.children.Icon=makeEntity('Icon')
            root.Parent={UITransformComponent={},Parent={Children={ToTable=function() return {1,2} end}}}
            isvalid=function(e) return e~=nil end
            _EntityService={GetEntityByPath=function(_,p) return p=='/ui/ItemDetailPopupUI/ScreenRoot' and root or nil end}
            painted=nil
            _RewardRowPresenterLogic={DetailCard=function(_,row)
                return {iconRuid='ruid',title='T:'..tostring(row.resourceId or row.templateId),grade='',kind='K',body='B'} end}
            _MonsterInfoTooltipPresenterLogic={Apply=function(_,c,icon,title) painted=title end}
            _SkillStoneIconPresentationLogic={Apply=function() end}
            _UILogic={SetSiblingIndex=function() end}
            _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function() end}
            _AudioCueLogic={Play=function() end}
            _EquipmentSpecPresenterLogic={Get=function() return {} end}
            _TimerService={SetTimerOnce=function() end}
        ''')

    def test_open_shows_the_shared_card_centred(self):
        self.lua.execute('''
            local popup=_ItemDetailPopupLogic
            popup.CardScale=1
            assert(popup:Open({kind='RESOURCE_ITEM',resourceId='ore'}))
            assert(root.Enable and popup:IsOpen())
            assert(painted=='T:ore', 'the card must come from the shared DetailCard')
            local t=card.UITransformComponent
            assert(t.anchoredPosition.x==-210 and t.anchoredPosition.y==100, 'card is not centred')
        ''')

    def test_tap_and_back_close_it(self):
        self.lua.execute('''
            local popup=_ItemDetailPopupLogic
            popup:Open({kind='MATERIAL',templateId='herb'})
            back.click()
            assert(not root.Enable, 'a tap on the dim must close the popup')
            assert(popup:HandleBack()==false)
            popup:Open({kind='MATERIAL',templateId='herb'})
            assert(popup:HandleBack()==true and not root.Enable)
        ''')

    def test_callers_use_the_shared_popup(self):
        summary = (ROOT / 'RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua').read_text(encoding='utf-8')
        self.assertIn('_ItemDetailPopupLogic:Open(data)', summary)
        self.assertIn('cell:ConnectEvent(ButtonClickEvent, function() self:OpenCellDetail(cell) end)', summary)
        ports = (ROOT / 'RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenShellPortsLogic.mlua').read_text(encoding='utf-8')
        overlay = ports[ports.index('"back.overlay"'):]
        self.assertTrue(overlay.split('\n')[2].strip().startswith('return _ItemDetailPopupLogic:HandleBack()'),
                        'the popup must take Back before the overlays below it')


if __name__ == '__main__':
    unittest.main()
