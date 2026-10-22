"""Committed map HP, the existing animated gauge, and combat floating-number ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MapHpFeedback(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIProgressBar', {'GetPercentValue', 'SetValue'})
        self.h.load_class('UIFilledProgressBar')
        self.h.load_class('PartyStatusHudPresenterLogic', {
            'ApplyMapHp', 'ApplyHp', 'ClearMapHpPresentation'})
        self.lua = self.h.lua
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            ImageType={Sliced=1,Filled=3}
            EaseType={Linear=1}
            math.clamp=function(v,a,b) return math.max(a,math.min(b,v)) end
            function isvalid(v) return type(v)=='table' and not v.destroyed end
            reduced=false;numbers={};tweens={};cancelled=0
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return reduced end}
            _PartyStatusHudSinkLogic={CurrentOwner=function()return 'MANUAL_MAP' end}
            _PartyStatusHudPresentationCatalogLogic={GetInteger=function(_,k) return k=='HP_FILL_WIDTH' and 112 or 2500 end}
            _PartyStatusHudViewPolicyLogic={FormatHpText=function(_,n) return tostring(n)..'bp' end}
            _DamageNumberPresenterLogic={PlayFloatingTextAt=function(_,template,parent,label,color,position)
                table.insert(numbers,{label=label,color=color,position=position});return true end,
                CancelParent=function()cancelled=cancelled+1 end}
            _TweenLogic={MakeTween=function(_,from,to,duration,ease,update)
                local t={from=from,to=to,duration=duration,
                    update=function(value)update(value)end,IsPlaying=false}
                function t:Stop() self.IsPlaying=false;self.stopped=true end
                function t:Destroy() self.destroyed=true end
                function t:SetOnEndCallback(cb)self.done=cb end
                function t:Play()self.IsPlaying=true end
                table.insert(tweens,t);return t end}
            function renderEntity(w,h)
                local e={Enable=true,EnabledInHierarchy=true,UITransformComponent={RectSize=Vector2(w,h)},children={}}
                e.SpriteGUIRendererComponent={Entity=e,FillAmount=1}
                e.TextGUIRendererComponent={Text=''}
                function e:GetChildByName(n)return self.children[n]end
                return e
            end
            card=renderEntity(304,132);card.UITransformComponent.Pivot=Vector2(0,1)
            function card.UITransformComponent:ToLocalPoint(v)return v end
            bar=renderEntity(162,30);front=renderEntity(154,22);back=renderEntity(154,22);text=renderEntity(162,30)
            function bar.UITransformComponent:GetWorldCorners()return {Vector2(132,-118),{},Vector2(294,-88)}end
            card.children.HPBar=bar;bar.children.Fill=front;bar.children.Text=text;bar.children.Img_BackValue=back
            gauge=setmetatable({Entity=bar,Img_Value=front.SpriteGUIRendererComponent,
                Img_BackValue=back.SpriteGUIRendererComponent,UseWidthResize=false,
                Value=10000,MaxValue=10000,UseAnimation=false,AnimationDuration=.2}, {__index=_UIFilledProgressBar})
            gauge.GetPercentValue=_UIProgressBar.GetPercentValue
            gauge.SetValue=_UIProgressBar.SetValue
            function gauge:Init() end
            function gauge:UpdateText() end
            function bar:GetComponent()return gauge end
            p=_PartyStatusHudPresenterLogic
            function p:MemberRootPath()return 'card'end
            function p:GetEntity(path)
                if path=='card' then return card elseif path=='card/HPBar' then return bar
                elseif path=='card/HPBar/Fill' then return front elseif path=='card/HPBar/Text' then return text end
            end
            function apply(bp,hp,max)p:ApplyMapHp(1,{hpBp=bp,currentHp=hp,maxHp=max})end
            function tick(t,ratio)t.update(t.from+(t.to-t.from)*ratio)end
        ''')

    def test_heal_damage_and_duplicate_snapshots_keep_the_same_live_curve(self):
        self.lua.execute('''
            apply(5000,50,100);assert(#numbers==0 and #tweens==0 and front.UITransformComponent.RectSize.x==77)
            apply(7200,72,100)
            local heal=tweens[1]
            assert(#numbers==1 and numbers[1].label=='+22' and numbers[1].color.g==1)
            assert(front.UITransformComponent.RectSize.x==77 and back.UITransformComponent.RectSize.x==154*.72)
            tick(heal,.5);local width=front.UITransformComponent.RectSize.x
            assert(width>77 and width<154*.72)
            apply(7200,72,100);assert(#numbers==1 and #tweens==1 and not heal.stopped)
            tick(heal,1);heal.done(gauge)
            apply(4000,40,100);local hurt=tweens[2]
            assert(numbers[2].label=='-32' and numbers[2].color.r==1)
            assert(front.UITransformComponent.RectSize.x==154*.4 and back.SpriteGUIRendererComponent.Color.r==1)
            tick(hurt,.5);assert(back.UITransformComponent.RectSize.x>154*.4 and back.UITransformComponent.RectSize.x<154*.72)
            apply(0,0,100);assert(not front.Enable and numbers[3].label=='-40')
            apply(2200,22,100);assert(numbers[4].label=='+22' and not tweens[3].IsPlaying)
        ''')

    def test_reduced_motion_maximum_changes_and_session_reset(self):
        self.lua.execute('''
            apply(5000,50,100);reduced=true;apply(7200,72,100)
            assert(#tweens==0 and front.UITransformComponent.RectSize.x==154*.72 and #numbers==1)
            apply(7200,144,200);assert(#numbers==1,'max HP changes are not healing')
            reduced=false;apply(8000,160,200);assert(#tweens==1)
            p:ClearMapHpPresentation()
            assert(tweens[1].stopped and next(p.MapHpStates)==nil and cancelled==3)
            assert(not gauge.UseWidthResize and not gauge.UseAnimation)
            apply(9000,180,200);assert(#numbers==2,'new session starts with a quiet baseline')
        ''')

    def test_projection_preserves_real_hp_and_legacy_equipment_fallback(self):
        self.h.load_class('PlayerRunStateClientProjectionSupportLogic', {'BuildPlayerMemberHud'})
        self.h.load_class('PartyStatusHudViewPolicyLogic', {'BuildManualPresentDto', 'FormatHpText'})
        self.lua.execute('''
            local server=_PlayerRunStateClientProjectionSupportLogic
            function server:BuildExplorationStatusRefs()return {}end
            _AppearanceCodeLogic={EnsureCode=function()return ''end,Decode=function()return {}end}
            _AvatarEquipmentAppearanceLogic={BuildWithWeaponTemplate=function()return {}end,BuildWithEquipment=function()return {}end}
            _CombatFormulaLogic={ComputeMaxHp=function()return 100 end}
            _EquipmentOptimizationPolicyLogic={ApplyMaxHp=function(_,hp,equipment)return hp*2 end}
            _ExplorationPartyHpDomainLogic={GetInjuryHealCapBp=function(_,severity)
                return severity=='LIGHT' and 8000 or 10000 end}
            local party={snapshots={{maxHp=100,injurySeverity='LIGHT'},{equipmentBonuses={maxHp=10,optimizationMaxHpBp=10000}}}}
            party.memberHud=server:BuildPlayerMemberHud(party,{{memberIndex=1,hpBp=7200},{memberIndex=2,hpBp=5000}})
            local dto=_PartyStatusHudViewPolicyLogic:BuildManualPresentDto(party)
            assert(dto.playerRows[1].currentHp==72 and dto.playerRows[1].maxHp==100)
            assert(dto.playerRows[2].currentHp==110 and dto.playerRows[2].maxHp==220)
            assert(dto.playerRows[1].hpBp==7200,'projection cannot mutate authoritative percent HP')
            -- 2026-10-17: the injury heal ceiling rides along for the hatched HP-bar overlay.
            assert(dto.playerRows[1].healCapBp==8000 and dto.playerRows[2].healCapBp==10000)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
