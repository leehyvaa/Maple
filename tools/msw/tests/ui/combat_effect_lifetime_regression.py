"""Production presenter lifetime methods; native events/timers are deterministic ports."""
import csv
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


class CombatEffectLifetime(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatPresenterLogic', only={'BuildPresenterContext'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={
            'GetContext', 'UpdateMotion', 'ObserveMotion', 'ReleaseBasicMotion', 'StartBasicFlight',
            'ShowCue', 'ResetSkillEffect', 'UpdateSkillEffectLifetime'})
        self.h.lua.execute('''
            p=_PlacementCombatEffectsPresenterLogic
            p.Generation=0
            p.Timers={}
            p.InstalledContexts={default=_PlacementCombatPresenterLogic.BuildPresenterContext(p)}
            isvalid=function(v) return v~=nil and v.valid~=false end
            _CombatReplayDirectorLogic={IsPaused=false}
            _TimerService={next=0, callbacks={}, cleared={},
                ClearTimer=function(self,id) self.cleared[id]=true end,
                SetTimerOnce=function(self,fn,delay) self.next=self.next+1; self.callbacks[self.next]=fn; return self.next end}
            p.RestoreLocomotion=function() end
            -- 5cdc0d432: monster clip time scales by the authored species and shared base rates.
            _CombatVisualPresetCatalogLogic={GetMonsterPlayRate=function() return 1 end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                assert(key=='COMBAT_MONSTER_CLIP_BASE_RATE') return .5 end}
            record={entity={},hp=100,dead=false,chargeEffect={Enable=true},skillEffect={Enable=true},
                motionKind='SKILL',motionFinished=true,motionElapsed=.4,motionOneShot=true,
                motionSkillId='test',effectAge=.4,cueText={Enable=false,TextGUIRendererComponent={}}}
            record.skillEffect.Parent=record.entity
            p.Units={A=record}
        ''')

    def test_body_completion_keeps_effects_and_projectile(self):
        self.h.lua.execute('''
            record.skillProjectile={elapsed=.1}
            p:UpdateMotion('A',record,.1)
            assert(record.motionKind==nil)
            assert(record.chargeEffect.Enable and record.skillEffect.Enable)
            assert(record.skillProjectile~=nil)
        ''')

    def test_native_body_end_does_not_reset_clip(self):
        self.h.lua.execute('''
            SpriteAnimClipPlayType={Onetime='once'}
            ActionStateChangedEvent={}
            local body={ConnectEvent=function(self,event,fn) self.callback=fn; return fn end}
            record.avatar=true
            record.entity.AvatarGUIRendererComponent={GetBodyEntity=function() return body end}
            p:ObserveMotion(record)
            body.callback({PlayType='loop'})
            assert(record.motionFinished and record.chargeEffect.Enable and record.skillEffect.Enable)
        ''')

    def test_timer_replacement_and_stale_callback(self):
        self.h.lua.execute('''
            p.Timers={}
            p:ShowCue('A','first',{})
            local first=p.Timers['cue:A']
            p:ShowCue('A','second',{})
            local second=p.Timers['cue:A']
            assert(_TimerService.cleared[first])
            _TimerService.callbacks[first]()
            assert(p.Timers['cue:A']==second and record.cueText.Enable)
            _TimerService.callbacks[second]()
            assert(p.Timers['cue:A']==nil and not record.cueText.Enable)
            p.Units=nil; p:ShowCue('missing','ignored',{})
        ''')

    def test_late_timer_cannot_touch_new_battle(self):
        self.h.lua.execute('''
            p:ShowCue('A','old',{})
            local fn=_TimerService.callbacks[p.Timers['cue:A']]
            p.Generation=p.Generation+1; p.Timers=nil
            fn()
            assert(record.cueText.Enable)
        ''')

    def test_missing_native_end_is_bounded(self):
        self.h.lua.execute('''
            p:UpdateSkillEffectLifetime(record,1)
            assert(record.chargeEffect.Enable)
            p:UpdateSkillEffectLifetime(record,8)
            assert(not record.chargeEffect.Enable and not record.skillEffect.Enable)
            assert(record.effectAge==nil)
        ''')

    def test_native_end_releases_watchdog(self):
        self.h.lua.execute('''
            record.chargeEffect.Enable=false; record.skillEffect.Enable=false
            p:UpdateSkillEffectLifetime(record,.1)
            assert(record.effectAge==nil)
        ''')


class MissingBuffPresentation(unittest.TestCase):
    def test_missing_buffs_have_distinct_clips_without_overriding_source(self):
        h = create_harness()
        h.load_class('SkillSourceCatalogLogic', only={'GetSourcePresentation', 'GetPresentationFallback', 'EnsurePresentationFallbacks'})
        with (DATA / 'SkillSourcePresentationFallbackData.csv').open(encoding='utf-8-sig', newline='') as f:
            fallback_rows = list(csv.DictReader(f))
        fallbacks = {r['fallbackKey']: {
            'ruid': r['animationRuid'], 'reference': r['presentationReference'],
            'slot': r['slot'], 'frameCount': int(r['frameCount'])} for r in fallback_rows}
        h.lua.globals().fallbacks = h.lua.table_from(fallbacks, recursive=True)
        h.lua.execute('''
            local c=_SkillSourceCatalogLogic
            c.PresentationFallbacks=fallbacks
            c.PresentationFallbacksChecked=true;c.PresentationFallbacksReady=true
            c.EnsureLoaded=function() return true end
            local source={sourceSkillKey='test',sourceSkillId='2001003',displayName='Armor',skillKind='ACTIVE'}
            local clips={}
            c.Get=function() return source end
            c.GetAnimations=function() return clips end
            local armor=c:GetSourcePresentation('test')
            source.sourceSkillId='3001003'
            local focus=c:GetSourcePresentation('test')
            assert(#armor.casterRuid==32 and #focus.casterRuid==32)
            assert(armor.casterRuid~=focus.casterRuid)
            source.sourceSkillId='1001003'
            local iron=c:GetSourcePresentation('test')
            assert(iron.casterRuid=='e9c90ecd65224980b56903dba89ef856')
            assert(iron.casterRuid~=armor.casterRuid and iron.casterRuid~=focus.casterRuid)
            assert(armor.hitRuid=='' and focus.hitRuid=='')
            clips={{relativePath='effect',animationRuid='original'}}
            assert(c:GetSourcePresentation('test').casterRuid=='original')
            clips={}; source.skillKind='PASSIVE'
            assert(c:GetSourcePresentation('test').sourceKind=='PASSIVE')
            source.skillKind='ACTIVE'; source.sourceSkillId='unmapped'
            assert(c:GetSourcePresentation('test').casterRuid=='')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
