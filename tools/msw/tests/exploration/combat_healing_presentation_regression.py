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
        self.lua.execute((ROOT/'tools/msw/fixtures/damage_visual_native_ports.lua').read_text(encoding='utf-8'))
        self.lua.execute('''
            p=_DamageNumberPresenterLogic; p.Sequence=0; p.ActiveVisuals={}
            function p:Rule(key)
                return ({DAMAGE_TEXT_SPREAD_X=8,DAMAGE_TEXT_Y_OFFSET=70,DAMAGE_TEXT_RISE=45,
                    DAMAGE_TEXT_START_SCALE=1.2,DAMAGE_TEXT_END_SCALE=.8,DAMAGE_TEXT_SECONDS=.8})[key]
            end
            parent={Id='board'}; target={UITransformComponent={anchoredPosition=Vector2(0,0)}}
            template=visualTemplate('text-template',true)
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
            assert(#tweens==2)
            tweens[1]:Sample(math.sqrt(.6))
            assert(text.FontColor.g==1 and math.abs(text.FontColor.a-.4)<1e-12)
            tweens[1]:Finish()
            assert(not spawned[1].Enable and not spawned[1].destroyed and spawned[2].Enable)
            p:CancelParent(parent)
            assert(spawned[1].destroyed and spawned[2].destroyed and next(p.ActiveVisuals)==nil)
            assert(tweens[1].destroyed and tweens[2].destroyed and next(p.VisualEntries)==nil)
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
