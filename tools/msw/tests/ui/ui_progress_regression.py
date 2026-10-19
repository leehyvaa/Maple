"""Execute production progress methods with explicit native UI ports."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class ProgressRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SlicedButtonPresentationLogic', {'NormalizeEntity'})
        self.h.load_class('ExplorationSupplyGaugePresenterLogic')
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            ImageType={Sliced=1,Filled=3}
            math.clamp=function(v,a,b)return math.max(a,math.min(b,v))end
            function entity(w,h)
                local e={Enable=true,UITransformComponent={RectSize=Vector2(w,h)},children={},
                    SpriteGUIRendererComponent={ImageRUID={DataId='flat'}},TextGUIRendererComponent={Text=''}}
                e.SpriteGUIRendererComponent.Entity=e
                function e:GetChildByName(n)return self.children[n]end
                return e
            end
        ''')

    def test_common_widget_percent_zero_max_and_reenable(self):
        self.h.load_class('UIProgressBar', {'GetPercentValue','RoundValue','UpdateText','SetValue'})
        self.h.load_class('UIFilledProgressBar', {'UpdateImage','TweenValueFunc','TweenBackValueFunc','WriteImageRatio','StopAnimation'})
        self.h.lua.execute('''
            v=_UIProgressBar;f=entity(100,10);v.Img_Value=f.SpriteGUIRendererComponent
            v.Text={};v.RenderTextType=0;v.RenderPrecision=0;v.MaxValue=100;v.UseAnimation=false
            v.UpdateImage=_UIFilledProgressBar.UpdateImage
            v.WriteImageRatio=_UIFilledProgressBar.WriteImageRatio
            v.StopAnimation=_UIFilledProgressBar.StopAnimation
            for _,entry in ipairs({{0,'0%'},{1,'1%'},{50,'50%'},{100,'100%'},{150,'100%'},{-10,'0%'}}) do
                v:SetValue(entry[1]);assert(v.Text.Text==entry[2]);assert(f.Enable==(entry[1]>0))
            end
            v.MaxValue=0;v:SetValue(50);assert(v.Text.Text=='0%' and not f.Enable)
            v.MaxValue=100;v:SetValue(80);assert(f.Enable and f.SpriteGUIRendererComponent.FillAmount==0.8)
            v.Entity=entity(1,1)
            _UIFilledProgressBar.TweenValueFunc(v,0);assert(not f.Enable)
            _UIFilledProgressBar.TweenValueFunc(v,0.2);assert(f.Enable)
        ''')

    def test_mastery_uses_authored_width_and_clears_recycled_zero(self):
        self.h.load_class('SkillMasteryUILogic', {'ApplyFill'})
        self.h.lua.execute('''
            f=entity(300,22);f.Parent=entity(240,22)
            for _,entry in ipairs({{0,100,0},{1,100,0.01},{50,100,0.5},{100,100,1},{200,100,1},{-1,100,0},{0,0,1}}) do
                _SkillMasteryUILogic:ApplyFill(f,entry[1],entry[2])
                assert(math.abs(f.UITransformComponent.RectSize.x-240*entry[3])<0.0001)
                assert(f.Enable==(entry[3]>0))
            end
        ''')

    def test_minigame_zero_and_dynamic_track_width(self):
        self.h.load_class('ManualExplorationMiniGameTimingLogic', {'SetProgress'})
        self.h.lua.execute('''
            t=entity(680,12);f=entity(1,12)
            _ManualExplorationMiniGameMotionLogic={FindPart=function(_,path)return path=='ProgressTrack' and t or f end}
            for _,r in ipairs({1,0,0.01,0.5,2,-1,0}) do
                _ManualExplorationMiniGameTimingLogic:SetProgress(r)
                local ratio=math.clamp(r,0,1)
                assert(f.UITransformComponent.RectSize.x==680*ratio and f.Enable==(ratio>0))
            end
        ''')

    def test_food_track_insets_clamp_and_empty_visibility(self):
        self.h.load_class('ManualExplorationUILogic', {'UpdateExplorationHudLayout'})
        self.h.lua.execute('''
            local v=_ManualExplorationUILogic
            t=entity(572,56);f=entity(564,48);t.children.Fill=f;f.Parent=t;t.EnabledInHierarchy=true
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key) assert(key=='EXPLORATION_SUPPLY_GAUGE_SECONDS');return .2 end}
            local chip=entity(1,1);chip.children.Track=t
            local label=entity(1,1);label.Parent=chip;v.HeaderSupplyText=label.TextGUIRendererComponent
            v.HeaderSupplyText.Entity=label
            -- The fill keeps its solid strip sprite; the dungeon skin no longer swaps it, only the tint changes.
            orders={}
            _UILogic={SetSiblingIndex=function(_,transform,index) orders[#orders+1]={transform,index} end}
            for _,s in ipairs({100,0,1,50,120,-1}) do
                v:UpdateExplorationHudLayout({supply=s,maxSupply=100})
                _ExplorationSupplyGaugePresenterLogic:OnUpdate(.2)
                local r=math.clamp(s/100,0,1)
                assert(f.UITransformComponent.RectSize.x==564*r and f.Enable==(r>0))
                assert(f.SpriteGUIRendererComponent.Color.g==(r<=0.35 and 0.41 or 0.67))
                -- The count label is pinned above the gauge on every refresh.
                assert(orders[#orders][1]==label.UITransformComponent and orders[#orders][2]==1000000)
            end
            t.UITransformComponent.RectSize=Vector2(328,40)
            v:UpdateExplorationHudLayout({supply=50,maxSupply=100})
            _ExplorationSupplyGaugePresenterLogic:OnUpdate(.2)
            assert(f.UITransformComponent.RectSize.x==160 and f.UITransformComponent.RectSize.y==32)
        ''')

    def test_manual_party_zero_then_replay_positive_recovers(self):
        self.h.load_class('PartyStatusHudPresenterLogic', {'ApplyHp'})
        self.h.load_class('UIProgressBar', {'GetPercentValue','SetValue'})
        self.h.load_class('UIFilledProgressBar', {'UpdateImage','WriteImageRatio','StopAnimation'})
        self.h.lua.execute('''
            local v=_PartyStatusHudPresenterLogic
            t=entity(164,34);f=entity(156,26);txt=entity(164,34)
            v.MemberRootPath=function()return 'member'end
            v.GetEntity=function(_,p)if p=='member/HPBar/Fill' then return f elseif p=='member/HPBar/Text' then return txt else return t end end
            _PartyStatusHudPresentationCatalogLogic={GetInteger=function(_,key)return key=='HP_FILL_WIDTH' and 112 or 3500 end}
            _PartyStatusHudViewPolicyLogic={FormatHpText=function(_,hp)return tostring(hp)end}
            owner='MANUAL_MAP';_PartyStatusHudSinkLogic={CurrentOwner=function()return owner end}
            local widget={Img_Value=f.SpriteGUIRendererComponent,MaxValue=10000,UseAnimation=false,
                GetPercentValue=_UIProgressBar.GetPercentValue,SetValue=_UIProgressBar.SetValue,
                UpdateImage=_UIFilledProgressBar.UpdateImage,UpdateText=function()end}
            widget.WriteImageRatio=_UIFilledProgressBar.WriteImageRatio
            widget.StopAnimation=_UIFilledProgressBar.StopAnimation
            function t:GetComponent() return widget end
            t.UIFilledProgressBar=widget
            v:ApplyHp('player',1,5000);assert(f.UITransformComponent.RectSize.x==78 and f.Enable)
            v:ApplyHp('player',1,0);assert(not f.Enable and f.UITransformComponent.RectSize.x==0)
            owner='MANUAL_REPLAY';v:ApplyHp('player',1,10000)
            assert(f.Enable and f.SpriteGUIRendererComponent.FillAmount==1)
        ''')

    def test_growth_probability_clamps_and_zero_reuse_hides_fill(self):
        self.h.load_class('MaintenanceDetailLayoutLogic', {'RenderGrowthControls'})
        self.h.lua.execute('''
            Color=setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a}end})
            ImageType.Simple=0;TransitionType={None=0};function DataRef(id)return {DataId=id}end
            controls={}
            function control(path)
                if not controls[path] then
                    local e=entity(480,88);e.CanvasGroupComponent={};e.ButtonComponent={}
                    e.children.Label=entity(1,1);e.children.Fill=entity(390,12)
                    controls[path]=e
                end
                return controls[path]
            end
            local v=_MaintenanceDetailLayoutLogic
            local probabilities={str=5000,agi=0,int=10000,vit=15000,sense=-100,luck=100}
            local ctx={FindCharacter=function()return {growthPolicy={kind='BALANCED'},stats={}}end,
                GetPolicyEditorMode=function()return 'PRESET'end,GetCustomGroups=function()return {}end,
                GetCustomPrimaryKey=function()return ''end,
                GetSnapshot=function()return {growthPolicyRules={probabilityScale=10000,basisPointsPerPercent=100}}end,
                PresetPanel=control('preset'),ProbabilityText={Text='summary'}}
            v.GetContext=function()return ctx end;v.Control=function(_,path)return control(path)end
            v.SetDetailButton=function()end
            _GrowthPolicyRulesLogic={BuildProbabilityTableWithRules=function()return probabilities end}
            _PresentationAssetCatalogLogic={GetRuid=function()return 'flat'end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ClientDisplaySettingsLogic={StatLabel=function(_,key)return key end}
            v:RenderGrowthControls()
            for i,key in ipairs({'str','agi','int','vit','sense','luck'}) do
                local f=control('GrowthTab/Probability'..tostring(i-1)).children.Fill
                local ratio=math.clamp(probabilities[key]/10000,0,1)
                assert(math.abs(f.UITransformComponent.RectSize.x-390*ratio)<0.001 and f.Enable==(ratio>0))
            end
            probabilities.str=0;v:RenderGrowthControls();assert(not control('GrowthTab/Probability0').children.Fill.Enable)
        ''')

    def test_loading_artwork_margins_and_percent_share_one_ratio(self):
        self.h.load_class('IllustratedLoadingLogic', {'SetProgress'})
        self.h.lua.execute('''
            v=_IllustratedLoadingLogic;f=entity(1740,250);v.Bar=f.SpriteGUIRendererComponent
            v.Bar.ImageRUID={DataId='9c90236aa2d2448e9ebb0836e75025ed'};v.Percent={}
            _UIViewportLayoutLogic={FitLoadingChrome=function()end}
            for _,value in ipairs({0,0.01,0.5,1,2,-1}) do
                v:SetProgress(value);local ratio=math.clamp(value,0,1)
                assert(math.abs((v.Bar.FillAmount*2172-100)/1972-ratio)<0.000001)
                assert(v.Progress==ratio and v.Percent.Text==tostring(math.floor(ratio*100))..'%')
                assert(f.Enable==(ratio>0) and f.UITransformComponent.RectSize.x==1740)
            end
            v.Bar.ImageRUID.DataId='another-artwork';v:SetProgress(0.5);assert(v.Bar.FillAmount==0.5)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
