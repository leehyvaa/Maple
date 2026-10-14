"""Execute production floating visuals with native ports doubled; no Maker/FPS claim."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

PORTS = ROOT / 'tools/msw/fixtures/damage_visual_native_ports.lua'
GOLDEN = ROOT / 'tools/msw/fixtures/damage_visual_golden.json'


def visual_harness():
    h = create_harness()
    h.load_class('DamageNumberPresenterLogic')
    h.lua.execute(PORTS.read_text(encoding='utf-8'))
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    rules = {row['ruleId']: float(row['value']) for row in rows if row['ruleId'].startswith(('DAMAGE_TEXT_', 'DAMAGE_DIGIT_'))}
    h.lua.globals().damageRules = h.lua.table_from(rules)
    h.lua.execute('''
        p=_DamageNumberPresenterLogic
        _ExpeditionPresentationRuleCatalogLogic={GetNumber=function(_,key) assert(damageRules[key],key); return damageRules[key] end}
        currentPreset={x=0,y=0,scaleX=1,scaleY=1,rotation=0}
        _CombatVisualPresetLogic={HudPreset=function() return currentPreset end}
        parent={Id='board'}; otherParent={Id='hud'}
        target={Id='target',UITransformComponent={anchoredPosition=Vector2(32,-14)}}
        digitTemplate=visualTemplate('digits',false); textTemplate=visualTemplate('text',true)
        p.DigitRuids={NORMAL={},CRITICAL={}}; p.DigitMetrics={NORMAL={},CRITICAL={}}
        p.PreloadReady=true
        for _,style in ipairs({'NORMAL','CRITICAL'}) do
            for digit=0,9 do
                local key=tostring(digit)
                p.DigitRuids[style][key]=style..key
                p.DigitMetrics[style][key]={width=17+digit,height=style=='NORMAL' and 29 or 35}
            end
        end
        function finishActive()
            local count=#tweens
            for i=1,count do if not tweens[i].destroyed then tweens[i]:Finish() end end
        end
    ''')
    return h


def sample_visuals(h, scenario):
    """Shared stimulus/snapshot only; expected frames come from pre-pooling source."""
    h.lua.globals().scenario = h.lua.table_from(scenario, recursive=True)
    h.lua.execute('''
        currentPreset=scenario.preset
        p.Sequence=scenario.sequence
        damageRules.DAMAGE_TEXT_SECONDS=scenario.duration
        if scenario.kind=='NORMAL' or scenario.kind=='CRITICAL' then
            assert(p:PlayAt(target,digitTemplate,parent,{amount=scenario.amount,critical=scenario.kind=='CRITICAL'}))
        elseif scenario.kind=='HEAL' then
            assert(p:PlayHealAt(target,textTemplate,parent,scenario.amount))
        elseif scenario.kind=='HUD' then
            assert(p:PlayFloatingTextAt(textTemplate,parent,'HP +20',Color(.2,.8,.4,1),Vector2(17,29)))
        else assert(p:PlayOutcomeText(target,textTemplate,parent,scenario.kind)) end
        snapshots={}
        for _,progress in ipairs(scenario.progress) do
            for _,tween in ipairs(tweens) do tween:Sample(progress) end
            local frame={}
            for _,entity in ipairs(spawned) do
                local t=entity.UITransformComponent
                local r=entity.TextGUIRendererComponent or entity.SpriteGUIRendererComponent
                local color=r.FontColor or r.Color
                table.insert(frame,{
                    position={t.anchoredPosition.x,t.anchoredPosition.y},
                    scale={t.UIScale.x,t.UIScale.y,t.UIScale.z},rotation=t.UIRotation.z,
                    size={t.RectSize.x,t.RectSize.y},color={color.r,color.g,color.b,color.a},
                    label=r.Text or r.ImageRUID.DataId,frontOrder=t.frontOrder,
                    font=r.Font,fontSize=r.FontSize,outline=r.OutlineWidth,
                    horizontal=r.HorizontalAlignment,vertical=r.VerticalAlignment})
            end
            table.insert(snapshots,frame)
        end
    ''')
    # Avoid relying on the harness's JSON internals for snapshots.
    return json.loads(h.lua.eval('_HttpService:JSONEncode(snapshots)'))


class DamageVisualPool(unittest.TestCase):
    def setUp(self):
        self.h = visual_harness()
        self.runlua = self.h.lua.execute

    def test_warm_repeated_hits_reuse_entities_and_use_one_tween_per_visual(self):
        self.runlua('''
            for cycle=1,100 do
                assert(p:PlayAt(target,digitTemplate,parent,{amount=1023456789}))
                assert(p:PlayAt(target,digitTemplate,parent,{amount=1023456789,critical=true}))
                assert(p:PlayHealAt(target,textTemplate,parent,125))
                assert(p:PlayOutcomeText(target,textTemplate,parent,'MISS'))
                assert(p:PlayOutcomeText(target,textTemplate,parent,'BLOCK'))
                assert(entryCount(p.ActiveVisuals)==23)
                for _,entity in pairs(p.ActiveVisuals) do
                    local r=entity.TextGUIRendererComponent or entity.SpriteGUIRendererComponent
                    assert((r.FontColor or r.Color).a==1 and entity.Enable)
                end
                finishActive()
                assert(next(p.ActiveVisuals)==nil and next(p.VisualPresets)==nil)
                assert(#p.VisualPools.board.idle==23 and spawnCalls==23 and destroyCalls==0)
            end
            assert(makeTweenCalls==2300)
            for _,t in ipairs(tweens) do assert(t.destroyed and t.duration==.5) end
            p:CancelParent(parent)
            assert(destroyCalls==23 and next(p.VisualEntries)==nil and next(p.VisualPools)==nil)
        ''')

    def test_old_callbacks_cannot_change_a_reused_visual(self):
        self.runlua('''
            callbacksOnDestroy=true
            assert(p:PlayHealAt(target,textTemplate,parent,9))
            local entity,old=spawned[1],tweens[1]
            old:Finish()
            currentPreset={x=8,y=-3,scaleX=2,scaleY=.7,rotation=31}
            assert(p:PlayOutcomeText(target,textTemplate,parent,'BLOCK'))
            assert(spawnCalls==1 and entryCount(p.ActiveVisuals)==1)
            local before=_HttpService:JSONEncode(entity.UITransformComponent)
            old.update(.99); old.done(); old.done()
            assert(before==_HttpService:JSONEncode(entity.UITransformComponent))
            assert(entity.Enable and entity.TextGUIRendererComponent.Text=='BLOCK')
            assert(entity.TextGUIRendererComponent.FontColor.r==.55 and entity.TextGUIRendererComponent.FontColor.a==1)
            assert(not tweens[2].destroyed)
            p:CancelParent(parent)
            tweens[2].update(.5); tweens[2].done()
            assert(entity.destroyed and next(p.ActiveVisuals)==nil and next(p.VisualEntries)==nil)
        ''')

    def test_idle_cap_does_not_limit_overlapping_visuals(self):
        self.runlua('''
            p.MaxIdlePerParent=2
            for i=1,6 do assert(p:PlayHealAt(target,textTemplate,parent,i)) end
            assert(spawnCalls==6 and entryCount(p.ActiveVisuals)==6)
            finishActive()
            assert(destroyCalls==4 and #p.VisualPools.board.idle==2)
            assert(entryCount(p.VisualEntries)==2)
            assert(p:PlayHealAt(target,textTemplate,parent,99) and spawnCalls==6)
            p:OnEndPlay(); assert(destroyCalls==6 and next(p.VisualEntries)==nil)
            p.MaxIdlePerParent=0
            assert(p:PlayHealAt(target,textTemplate,parent,1)); finishActive()
            assert(spawnCalls==7 and destroyCalls==7 and #p.VisualPools.board.idle==0)
        ''')

    def test_parent_template_and_digit_style_are_isolated(self):
        self.runlua('''
            assert(p:PlayAt(target,digitTemplate,parent,{amount=1})); finishActive()
            local original=spawned[1]
            assert(p:PlayAt(target,digitTemplate,parent,{amount=1,critical=true})); finishActive()
            assert(p:PlayAt(target,digitTemplate,parent,{amount=2})); finishActive()
            assert(p:PlayAt(target,digitTemplate,otherParent,{amount=1})); finishActive()
            local otherTemplate=visualTemplate('other-digits',false)
            assert(p:PlayAt(target,otherTemplate,parent,{amount=1})); finishActive()
            assert(spawnCalls==5)
            assert(p:PlayAt(target,digitTemplate,parent,{amount=1}))
            assert(spawnCalls==5 and p.ActiveVisuals[original.Id]==original)
            assert(original.SpriteGUIRendererComponent.ImageRUID.DataId=='NORMAL1')
            p:CancelParent(parent)
            assert(destroyCalls==4 and p.VisualPools.hud~=nil)
            p:OnEndPlay(); assert(destroyCalls==5 and next(p.VisualEntries)==nil)
        ''')

    def test_partial_spawn_failure_returns_only_that_hits_checkouts(self):
        self.runlua('''
            failSpawnAt=3
            assert(not p:PlayAt(target,digitTemplate,parent,{amount=1234}))
            assert(next(p.ActiveVisuals)==nil and #p.VisualPools.board.idle==2)
            assert(tweens[1].destroyed and tweens[2].destroyed)
            failSpawnAt=nil
            assert(p:PlayAt(target,digitTemplate,parent,{amount=12}) and spawnCalls==3)
            assert(entryCount(p.ActiveVisuals)==2)
        ''')

    def test_partial_failure_does_not_cancel_a_reused_earlier_digit(self):
        self.runlua('''
            spawnHook=function(entity)
                if spawnCalls==2 then
                    spawnHook=nil
                    tweens[1]:Finish()
                    assert(p:PlayAt(target,digitTemplate,parent,{amount=1}))
                    entity.SpriteGUIRendererComponent=nil
                end
            end
            assert(not p:PlayAt(target,digitTemplate,parent,{amount=12}))
            assert(entryCount(p.ActiveVisuals)==1 and spawned[1].Enable)
            assert(spawned[2].destroyed and not tweens[2].destroyed)
            p:OnEndPlay(); assert(next(p.VisualEntries)==nil)
        ''')

    def test_closing_during_native_spawn_or_tween_creation_drops_pending_work(self):
        self.runlua('''
            spawnHook=function() p:CancelParent(parent) end
            assert(not p:PlayHealAt(target,textTemplate,parent,5))
            assert(spawned[1].destroyed and next(p.VisualEntries)==nil and next(p.VisualPools)==nil)
            spawnHook=nil
            makeTweenHook=function() p:CancelParent(parent) end
            assert(not p:PlayAt(target,digitTemplate,parent,{amount=123}))
            assert(spawned[2].destroyed and tweens[1].destroyed and next(p.VisualPools)==nil)
            makeTweenHook=nil
            assert(p:PlayAt(target,digitTemplate,parent,{amount=123}))
            assert(entryCount(p.ActiveVisuals)==3)
            p:OnEndPlay(); assert(next(p.VisualEntries)==nil)
        ''')

    def test_missing_or_destroyed_native_objects_are_cleaned(self):
        self.runlua('''
            failTweenAt=1
            assert(not p:PlayHealAt(target,textTemplate,parent,1))
            assert(next(p.ActiveVisuals)==nil and #p.VisualPools.board.idle==1)
            failTweenAt=nil
            assert(p:PlayHealAt(target,textTemplate,parent,2))
            spawned[1].destroyed=true
            tweens[1]:Finish()
            assert(tweens[1].destroyed and next(p.VisualEntries)==nil)
            assert(p:PlayHealAt(target,textTemplate,parent,3)); finishActive()
            assert(p:PlayAt(target,digitTemplate,parent,{amount=123}))
            parent.destroyed=true
            tweens[#tweens]:Finish()
            assert(next(p.VisualPools)==nil and next(p.VisualEntries)==nil)
            for _,t in ipairs(tweens) do assert(t.destroyed) end
        ''')

    def test_late_failed_tween_creation_does_not_return_a_new_checkout(self):
        self.runlua('''
            local make=_TweenLogic.MakeTween
            _TweenLogic.MakeTween=function()
                _TweenLogic.MakeTween=make
                p:ReleaseVisual(spawned[1])
                assert(p:PlayOutcomeText(target,textTemplate,parent,'MISS'))
                return nil
            end
            assert(not p:PlayHealAt(target,textTemplate,parent,1))
            assert(spawnCalls==1 and entryCount(p.ActiveVisuals)==1)
            assert(spawned[1].Enable and spawned[1].TextGUIRendererComponent.Text=='MISS')
            assert(not tweens[1].destroyed)
            p:OnEndPlay(); assert(tweens[1].destroyed and next(p.VisualEntries)==nil)
        ''')

    def test_invalid_idle_entity_and_replaced_template_are_not_reused(self):
        self.runlua('''
            assert(p:PlayHealAt(target,textTemplate,parent,1)); finishActive()
            spawned[1].destroyed=true
            assert(p:PlayHealAt(target,textTemplate,parent,2)); finishActive()
            textTemplate.destroyed=true
            textTemplate=visualTemplate('text',true)
            assert(p:PlayHealAt(target,textTemplate,parent,3))
            assert(spawnCalls==3 and spawned[2].destroyed and entryCount(p.VisualEntries)==1)
            p:CancelParent(parent); p:CancelParent(parent); p:OnEndPlay()
            assert(next(p.VisualEntries)==nil)
        ''')

    def test_sampled_visuals_match_pre_pooling_golden(self):
        golden=json.loads(GOLDEN.read_text(encoding='utf-8'))
        for case in golden['cases']:
            with self.subTest(kind=case['scenario']['kind'], sequence=case['scenario']['sequence']):
                actual=sample_visuals(visual_harness(),case['scenario'])
                self.compare_frame_values(actual,case['frames'])

    def compare_frame_values(self, actual, expected):
        if isinstance(expected,dict):
            self.assertEqual(actual.keys(),expected.keys())
            for key in expected: self.compare_frame_values(actual[key],expected[key])
        elif isinstance(expected,list):
            self.assertEqual(len(actual),len(expected))
            for value,want in zip(actual,expected): self.compare_frame_values(value,want)
        elif isinstance(expected,(float,int)):
            self.assertAlmostEqual(actual,expected,delta=1e-6)
        else: self.assertEqual(actual,expected)


if __name__=='__main__': unittest.main(verbosity=2)
