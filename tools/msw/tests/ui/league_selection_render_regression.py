"""Authored league lineup selection (shared dispatch member panel) and icon-backed energy copy with native UI ports.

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
    """League lineup (2026-10-11) on the shared dispatch member panel: cards, presets, recommend, analysis."""

    def setUp(self):
        self.h = create_harness()
        self.h.load_class('LeagueEntryUILogic')
        self.h.load_class('MemberSelectionPanelPresenterLogic')
        self.h.load_class('ExpeditionDispatchSelectionPolicyLogic', {
            'BuildMemberCardEntry', 'BlockedCodeLabel', 'FormatSelectionText', 'RecommendMemberIds',
            'ResolvePresetMembers', 'EligibleMemberLabel', 'InjuryLabel'})
        self.h.load_class('ExpeditionDispatchRosterPresenterLogic',
                          {'ApplyRosterCard', 'ApplyDispatchRosterCard', 'ResolveColor'})
        install_native_localization(self.h)
        self.h.lua.execute(r'''
            isvalid = function(v) return type(v) == 'table' and v.destroyed ~= true end
            Color = setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            Vector2 = function(x,y) return {x=x,y=y} end
            DataRef = function(ruid) return {DataId=ruid} end
            ImageType = {Simple=0,Sliced=1}
            ButtonClickEvent = {}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key)return key end}
            _ExpeditionPresentationRuleCatalogLogic={GetColor=function()return {r=1,g=1,b=1,a=1}end}
            _CharacterAbilityStarPresenterLogic={Render=function()end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,id)
                if id=='MEMBER_ANALYSIS_STAT_SCALE_MIN' then return 40 end
                if id=='MEMBER_ANALYSIS_STAT_SCALE_STEP' then return 20 end
                error('unexpected rule '..tostring(id)) end}
            _ClientDisplaySettingsLogic={StatLabel=function(_,key) return key end}
            _UIScreenStateLogic={CurrentScreen='LEAGUE_ENTRY'}
            _LeagueRewardTablePresenterLogic={Hide=function() end}
            avatarCalls, recyclerCalls, toastCalls, cardCalls, saves = 0, 0, 0, 0, {}
            local paintCard = _ExpeditionDispatchRosterPresenterLogic.ApplyDispatchRosterCard
            _ExpeditionDispatchRosterPresenterLogic.ApplyDispatchRosterCard = function(self,entry,entity,name,badge,stars)
                cardCalls = cardCalls + 1
                return paintCard(self,entry,entity,name,badge,stars)
            end
            _ExpeditionDispatchRosterPresenterLogic.ApplyRosterAvatarCell=function() avatarCalls=avatarCalls+1 end
            _ToastPresenterLogic={ShowText=function(_,text)toastCalls=toastCalls+1;lastToast=text end}
            _UtilLogic={NewGuid=function() return 'guid' end}
            _GameRequestBridgeCharacterLogic={RequestSetSquad=function(_,bridge,key,a,b,c,version,actionId)
                table.insert(saves,{key=key,a=a,b=b,c=c,version=version,actionId=actionId}) end}
            -- Every child exists on demand; renderers write into plain tables.
            function node(name, strict)
                local e={Name=name,Enable=true,children={},strict=strict,TextGUIRendererComponent={Text=''},
                    SpriteGUIRendererComponent={Color=Color.white},ButtonComponent={Enable=true,Colors={}},
                    UITransformComponent={}}
                e.ButtonComponent.Entity=e
                function e:GetChildByName(child)
                    if self.children[child]==nil and not self.strict then self.children[child]=node(child) end
                    return self.children[child]
                end
                function e:ConnectEvent(_,callback) return callback end
                return e
            end
            view=_LeagueEntryUILogic
            view.Selected={};view.Candidates={};view.MemberEntries={};view.Presets={}
            view.MemberAvatarEntities={};view.MemberCellIndexes={};view.MemberCellBindings={}
            view.SessionActive=true;view.ScreenRoot={Enable=true};view.PendingActionId=''
            view.League={rosterSize=3,recommendedPower=90}
            view.SelectionText={Text=''};view.StateText={Text=''};view.Toolbar=node('Toolbar',true);view.SquadAnalysis=node('SquadAnalysis')
            view.RecommendButton={Enable=true};view.AutoProgressButton=nil
            view.StartButton={Enable=false};view.SelectedDetailCharacterId='';view.SelectedPresetSlot=1
            view.GetBridge=function() return {} end
            for _,name in ipairs({'Preset1','Preset2','Preset3','SavePreset'}) do view.Toolbar.children[name]=node(name) end
            view.MemberRecycler={SetTotalCount=function()recyclerCalls=recyclerCalls+1 end}
            for index=1,6 do table.insert(view.Candidates,{characterId='member-'..index,displayName='Member '..index,
                level=1,power=index*10,stats={str=index},available=index<5,
                blockedCode=index==5 and 'CHARACTER_HEAVY_INJURY' or (index==6 and 'CHARACTER_BUSY' or '')}) end
            cells={node('cell-1'),node('cell-2'),node('cell-3'),node('cell-4'),node('cell-5'),node('cell-6')}
            for index,entity in ipairs(cells) do entity.Id='cell-'..index end
            view:RenderCandidates()
            for index,entity in ipairs(cells) do view:UpdateCandidateCell(index,entity) end
            function selected(index)
                return cells[index].SpriteGUIRendererComponent.ImageRUID.DataId=='UI.DISPATCH_MEMBER_CARD.SELECTED'
            end
            function badge(index) return cells[index]:GetChildByName('StateBadge').TextGUIRendererComponent.Text end
        ''')

    def test_cards_use_dispatch_power_card_and_injury_reads_heavy(self):
        self.h.lua.execute(r'''
            assert(cardCalls==6 and avatarCalls==6 and recyclerCalls==1)
            local power=cells[2]:GetChildByName('PowerText').TextGUIRendererComponent.Text
            assert(power:find('20',1,true), power)
            assert(badge(1)=='출정 가능', badge(1))
            -- Injured members read 중상 like dispatch; any other blocked reason keeps 출전 불가.
            assert(badge(5)=='중상', badge(5))
            assert(badge(6)=='출전 불가', badge(6))
        ''')

    def test_click_repaints_only_changed_card_and_fills_analysis(self):
        self.h.lua.execute(r'''
            local calls, avatars, cards=recyclerCalls,avatarCalls,cardCalls
            view.MemberCellBindings['cell-1'].connection()
            assert(view.Selected[1]=='member-1' and view.MemberEntries[1].selected and selected(1))
            assert(recyclerCalls==calls and avatarCalls==avatars and cardCalls==cards+1)
            assert(view.StartButton.Enable==false)
            view:ToggleCandidate(2);view:ToggleCandidate(3)
            assert(view.StartButton.Enable and selected(2) and selected(3))
            assert(view.SelectionText.Text:find('3 / 3',1,true), view.SelectionText.Text)
            local text=view.SquadAnalysis:GetChildByName('Power').TextGUIRendererComponent.Text
            assert(text:find('60',1,true) and text:find('90',1,true), text)
            assert(view.SquadAnalysis:GetChildByName('Stat1'):GetChildByName('Value').TextGUIRendererComponent.Text=='6')
            assert(recyclerCalls==calls and avatarCalls==avatars)
            -- A blocked member is never added; a full lineup refuses a fourth.
            view:ToggleCandidate(5);view:ToggleCandidate(4)
            assert(#view.Selected==3 and toastCalls==2)
        ''')

    def test_recommend_and_hidden_reference_power(self):
        self.h.lua.execute(r'''
            view:RecommendMembers()
            assert(table.concat(view.Selected,',')=='member-4,member-3,member-2', table.concat(view.Selected,','))
            view.League.recommendedPower=0
            view:RenderSelection()
            local text=view.SquadAnalysis:GetChildByName('Power').TextGUIRendererComponent.Text
            assert(text:find('권장',1,true)==nil and not view.SquadAnalysis:GetChildByName('PowerBar').Enable, text)
        ''')

    def test_shared_presets_load_skip_unavailable_and_save_through_dispatch_request(self):
        self.h.lua.execute(r'''
            view.Presets={['PRESET:2']={memberIds={'member-5','member-1','member-2'},version=4}}
            view:SelectPreset(2)
            assert(table.concat(view.Selected,',')=='member-1,member-2' and lastToast:find('Member 5',1,true), lastToast)
            local preset2=view.Toolbar:GetChildByName('Preset2')
            assert(preset2.SpriteGUIRendererComponent.ImageRUID.DataId=='UI.DISPATCH_CHOICE.SELECTED')
            assert(not view.Toolbar:GetChildByName('SavePreset').ButtonComponent.Enable)
            view:ToggleCandidate(3)
            assert(view.Toolbar:GetChildByName('SavePreset').ButtonComponent.Enable)
            view:SavePreset()
            assert(#saves==1 and saves[1].key=='PRESET:2' and saves[1].version==4 and saves[1].c=='member-3')
            -- While the save is in flight the lineup is locked and the start button stays off.
            assert(not view.StartButton.Enable and view:IsBusy())
            view:ToggleCandidate(4); assert(#view.Selected==3)
            _UIPresentationEventBusLogic={DecodeObject=function() return {dispatchPresets={['PRESET:2']={memberIds={'member-1','member-2','member-3'},version=5}}} end}
            view:ApplyPresetResult({clientActionId='other',ok=true})
            assert(view:IsBusy(),'a foreign acknowledgement released the save')
            view:ApplyPresetResult({clientActionId=saves[1].actionId,ok=true,payloadJson='{}'})
            assert(not view:IsBusy() and view.Presets['PRESET:2'].version==5 and view.StartButton.Enable)
        ''')
    def test_lost_preset_reply_releases_display_and_observes_original_without_replaying_save(self):
        self.h.lua.execute(r'''
            reads,proofs=0,0
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function()proofs=proofs+1 end}
            _GameRequestBridgeLeagueLogic={RequestObserveLeagueEntry=function()reads=reads+1 end}
            view:RecommendMembers()
            local chosen=table.concat(view.Selected,',')
            view:SavePreset()
            local expired=saves[1].actionId
            _UIRequestWaitLogic:Advance(0.5)
            assert(view:IsBusy() and reads==0)
            _UIRequestWaitLogic:Advance(1.5)
            assert(view._T.presetRequest.background and not view.StartButton.Enable)
            _UIRequestWaitLogic:Advance(2)
            assert(proofs==1 and reads==0 and #saves==1, 'recovery observes the original result before reading presets')
            assert(table.concat(view.Selected,',')==chosen)
            _UIRequestWaitLogic:Advance(30)
            assert(proofs==1, 'timeout recovery must be bounded')
            _UtilLogic.NewGuid=function() return 'next-guid' end
            view:SavePreset()
            view:ApplyPresetResult({clientActionId='other',ok=true,payloadJson='{}'})
            assert(#saves==1 and view:IsBusy() and view._T.presetRequest.actionId==expired,
                'unknown save must retain its original identity')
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
