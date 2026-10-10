"""Production floating healing: overlap, style, lifecycle and unchanged damage policy."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class HealingPresentation(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('DamageNumberPresenterLogic',{'PlayHealAt','PlayOutcomeText','PlayFloatingText','PlayFloatingTextAt','Animate','ReleaseVisual','CancelParent','ResolveOutcome'})
        # Floating text resolves the target's authored DAMAGE HUD preset (identity when unregistered).
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        self.lua=self.h.lua
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            local vmt={__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end}
            function Vector2(x,y) return setmetatable({x=x,y=y},vmt) end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            Color=setmetatable({white={r=1,g=1,b=1,a=1}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            TextHorizontalAlignmentOption={Center=2}; TextVerticalAlignmentOption={Middle=512}
            EaseType={QuadEaseOut=1,QuadEaseIn=2}
            _UILogic={SetSiblingIndex=function() end}
            _EntityService={Destroy=function(_,e) e.destroyed=true end}
            spawned={}; tweens={}
            _SpawnService={SpawnByEntity=function(_,template,name,pos,parent)
                local e={Id=name,Name=name,Parent=parent,UITransformComponent={},TextGUIRendererComponent={},SpriteGUIRendererComponent={}}
                table.insert(spawned,e); return e
            end}
            _TweenLogic={PlayTween=function(_,from,to,duration,ease,update)
                local t={update=update,to=to,SetOnEndCallback=function(self,fn) self.done=fn end}
                table.insert(tweens,t); return t
            end}
            p=_DamageNumberPresenterLogic; p.Sequence=0; p.ActiveVisuals={}
            function p:Rule(key)
                return ({DAMAGE_TEXT_SPREAD_X=8,DAMAGE_TEXT_Y_OFFSET=70,DAMAGE_TEXT_RISE=45,
                    DAMAGE_TEXT_START_SCALE=1.2,DAMAGE_TEXT_END_SCALE=.8,DAMAGE_TEXT_SECONDS=.8})[key]
            end
            parent={}; target={UITransformComponent={anchoredPosition=Vector2(0,0)}}; template={}
        ''')

    def test_overlapping_heals_keep_color_until_fade_and_cleanup(self):
        self.lua.execute('''
            assert(p:PlayHealAt(target,template,parent,125))
            assert(p:PlayHealAt(target,template,parent,30))
            assert(#spawned==2 and spawned[1].TextGUIRendererComponent.Text=='+125')
            assert(spawned[2].TextGUIRendererComponent.Text=='+30')
            local text=spawned[1].TextGUIRendererComponent
            assert(text.Font=='Maple' and text.FontColor.g==1 and text.FontColor.r==.35)
            assert(spawned[1].UITransformComponent.anchoredPosition.x~=spawned[2].UITransformComponent.anchoredPosition.x)
            tweens[3].update(.4)
            assert(text.FontColor.g==1 and text.FontColor.a==.4)
            tweens[3].done()
            assert(spawned[1].destroyed and not spawned[2].destroyed)
            p:CancelParent(parent); assert(spawned[2].destroyed and next(p.ActiveVisuals)==nil)
        ''')

    def test_zero_heal_and_outcome_style_stay_distinct(self):
        self.lua.execute('''
            p:PlayHealAt(target,template,parent,0); assert(#spawned==0)
            p:PlayOutcomeText(target,template,parent,'MISS')
            assert(spawned[1].TextGUIRendererComponent.Text=='MISS')
            assert(spawned[1].TextGUIRendererComponent.FontColor.r==.85)
            assert(p:ResolveOutcome({amount=30,critical=true})=='CRITICAL')
            assert(p:ResolveOutcome({amount=30})=='NORMAL')
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
