"""Authored league selection and icon-backed energy copy with native UI ports.

Host state tests do not prove Maker rendering or frame timing.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization


class LeagueSelectionRenderTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('LeagueEntryUILogic')
        self.h.load_class('ExpeditionDispatchRosterPresenterLogic', {'ApplyRosterCard', 'ResolveColor'})
        install_native_localization(self.h)
        self.h.lua.execute(r'''
            isvalid = function(v) return type(v) == 'table' and v.destroyed ~= true end
            Color = setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            DataRef = function(ruid) return {DataId=ruid} end
            ImageType = {Simple=0,Sliced=1}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key)return key end}
            _ExpeditionPresentationRuleCatalogLogic={GetColor=function()return {r=1,g=1,b=1,a=1}end}
            _CharacterAbilityStarPresenterLogic={Render=function()end}
            _UILogic={SetSiblingIndex=function(_,rect,index)rect.sibling=index end}
            _UIScreenStateLogic={CurrentScreen='LEAGUE_ENTRY'}
            avatarCalls, recyclerCalls, detailCalls, toastCalls, cardCalls = 0, 0, 0, 0, 0
            local paintCard = _ExpeditionDispatchRosterPresenterLogic.ApplyRosterCard
            _ExpeditionDispatchRosterPresenterLogic.ApplyRosterCard = function(self,entry,entity,name,badge,stars)
                cardCalls = cardCalls + 1
                return paintCard(self,entry,entity,name,badge,stars)
            end
            _ExpeditionDispatchRosterPresenterLogic.ApplyRosterAvatarCell=function() avatarCalls=avatarCalls+1 end
            _ToastPresenterLogic={ShowText=function()toastCalls=toastCalls+1 end}
            view=_LeagueEntryUILogic
            view.RenderCandidateDetail=function(_,candidate)detailCalls=detailCalls+1;lastDetail=candidate end
            view.Selected={};view.Candidates={};view.MemberEntries={}
            view.MemberAvatarEntities={};view.MemberCellIndexes={};view.MemberCellBindings={}
            view.SessionActive=true;view.ScreenRoot={Enable=true};view.PendingActionId=''
            view.League={rosterSize=3};view.PowerText={Text=''};view.SelectionText={Text=''}
            view.AutoProgressButton=nil;view.StartButton={Enable=false};view.SelectedDetailCharacterId=''
            view.MemberRecycler={SetTotalCount=function()recyclerCalls=recyclerCalls+1 end}
            for index=1,6 do table.insert(view.Candidates,{characterId='member-'..index,displayName='Member '..index,
                level=1,power=index*10,available=index~=6}) end
            function cell(id)
                local children={NameLevelText={TextGUIRendererComponent={Text=''}},StateBadge={TextGUIRendererComponent={Text=''}},Avatar={Enable=true}}
                return {Id=id,Enable=true,SpriteGUIRendererComponent={Color=Color.white},ButtonComponent={Enable=true},
                    GetChildByName=function(_,name)return children[name] end,
                    ConnectEvent=function(_,event,callback)return callback end}
            end
            ButtonClickEvent={}
            cells={cell('cell-1'),cell('cell-2'),cell('cell-3'),cell('cell-4')}
            view:RenderCandidates()
            for index,entity in ipairs(cells) do view:UpdateCandidateCell(index,entity) end
            function selected(index)return cells[index].SpriteGUIRendererComponent.ImageRUID.DataId=='UI.DISPATCH_ROSTER_CARD.SELECTED' end
        ''')

    def test_click_keeps_grid_and_avatars_and_updates_only_changed_card(self):
        self.h.lua.execute(r'''
            local calls, avatars, cards=recyclerCalls,avatarCalls,cardCalls
            view.MemberCellBindings['cell-1'].connection()
            assert(view.Selected[1]=='member-1' and view.MemberEntries[1].selected)
            assert(recyclerCalls==calls and avatarCalls==avatars and detailCalls==1 and cardCalls==cards+1)
            assert(selected(1) and not selected(2) and view.StartButton.Enable==false)
            view:ToggleCandidate(2);view:ToggleCandidate(3);view:OnUpdate(1)
            assert(view.StartButton.Enable and selected(2) and selected(3))
            assert(view.PowerText.Text:find('60',1,true))
            assert(recyclerCalls==calls and avatarCalls==avatars)
        ''')

    def test_rapid_toggling_and_clearing_never_rebuilds_the_grid(self):
        self.h.lua.execute(r'''
            view:ToggleCandidate(1)
            assert(selected(1))
            view:ToggleCandidate(1)
            assert(not selected(1) and #view.Selected==0)
            view:ToggleCandidate(1);view:ToggleCandidate(2);view:OnUpdate(1)
            view:ClearSelection();view:OnUpdate(1)
            assert(not selected(1) and not selected(2) and #view.Selected==0)
            assert(recyclerCalls==1 and avatarCalls==4)
        ''')

    def test_recycled_cell_uses_its_new_member_and_offscreen_selection_is_retained(self):
        self.h.lua.execute(r'''
            view:ToggleCandidate(1)
            view:UpdateCandidateCell(5,cells[1])
            assert(view.MemberCellIndexes['cell-1']==5 and view.MemberAvatarEntities[1]==nil)
            assert(not selected(1) and view.MemberEntries[1].selected)
            view.MemberCellBindings['cell-1'].connection()
            assert(view.Selected[2]=='member-5' and view.MemberEntries[5].selected)
            assert(selected(1))
            view:UpdateCandidateCell(1,cells[1]);assert(selected(1))
            view:ResetSession();assert(not view.SessionActive)
        ''')

    def test_locked_or_full_roster_keeps_selection_and_refreshes_detail(self):
        self.h.lua.execute(r'''
            view:ToggleCandidate(6);assert(#view.Selected==0 and lastDetail.characterId=='member-6' and toastCalls==1)
            for index=1,3 do view:ToggleCandidate(index)end
            view:OnUpdate(1)
            view:ToggleCandidate(4)
            assert(#view.Selected==3 and lastDetail.characterId=='member-4' and toastCalls==2)
            assert(not selected(4) and avatarCalls==4 and recyclerCalls==1)
        ''')


class EnergyIconCopyTests(unittest.TestCase):
    def test_icons_have_number_only_values_and_cost_keeps_localized_owned_count(self):
        h = create_harness()
        h.load_class('HeadquartersEnergyPurchaseUILogic', {'Render'})
        locale = install_native_localization(h)
        h.lua.execute(r'''
            isvalid=function(v)return type(v)=='table'end
            energy=_HeadquartersEnergyPurchaseUILogic
            for _,field in ipairs({'TitleText','DescText','GainText','QuantityText','EnergyText','CostText','StatusText'})do energy[field]={Text=''}end
            for _,field in ipairs({'MinusButton','PlusButton','ConfirmButton','CancelButton'})do
                energy[field]={Entity={TextGUIRendererComponent={Text=''}}}
            end
            energy.Bundles=3;energy.BundleAmount=100;energy.CrystalCost=1
            energy.EnergyCurrent=91;energy.Crystals=1000;energy.HoldMax=1000;energy.PurchaseMaxBundles=10
        ''')
        for language in ('ko','en','ja','zh-cn','zh-tw','es'):
            locale['CurrentLocaleId'] = language
            h.lua.execute(r'''
                energy:Render()
                assert(energy.DescText.Text=='1' and energy.GainText.Text=='100')
                -- Summary rows read "owned + gain" (green) and "owned - cost" (red).
                assert(energy.EnergyText.Text:find('91',1,true) and energy.EnergyText.Text:find('<color=#2E9E4F>+ 300</color>',1,true))
                assert(energy.CostText.Text:find('1000',1,true) and energy.CostText.Text:find('<color=#D24040>- 3</color>',1,true))
                assert(energy.CostText.Text:find('Dimension',1,true)==nil)
                assert(energy.CostText.Text:find('차원',1,true)==nil)
                assert(energy.CostText.Text:find('次元',1,true)==nil)
                assert(energy.CostText.Text:find('dimensionales',1,true)==nil)
                assert(energy.ConfirmButton.Enable==true)
            ''')


if __name__ == '__main__':
    unittest.main()
