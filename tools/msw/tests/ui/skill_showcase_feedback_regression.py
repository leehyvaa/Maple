"""Actual preview mLua against authored catalogs; native audio/UI ports are test doubles."""
import csv
import json
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT


class ShowcaseFeedback(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for cls in ('MonsterInfoTooltipPresenterLogic', 'SkillShowcaseStatusLogic', 'SkillShowcaseFeedbackLogic'):
            self.h.load_class(cls)
        self.h.load_class('CombatInspectionPresenterLogic', only={'StatColor'})
        catalogs = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        def read_rows(name):
            return list(csv.DictReader(io.StringIO((catalogs / name).read_text(encoding='utf-8-sig'))))
        monsters = read_rows('MonsterSkillData.csv')
        uniques = read_rows('UniqueSkillEvolutionData.csv')
        cues = read_rows('AudioCueData.csv')
        rules = {}
        for r in monsters:
            rules[r['skillId']] = dict(parameters=json.loads(r['parametersJson']), monster=True, kind=r['kind'], iconRuid=r['iconRuid'])
        for r in uniques:
            rules[r['stageSkillId']] = dict(parameters=json.loads(r['parametersJson']), family=r['familyId'],
                                           activationMode=r['activationMode'], iconRuid=r['iconRuid'])
        self.h.lua.globals().rules = self.h.lua.table_from(rules, recursive=True)
        self.h.lua.globals().expected_skill_count = len(monsters) + len(uniques)
        self.h.lua.globals().cues = self.h.lua.table_from({r['cueKey']: dict(ruid=r['ruid'], volumeScale=float(r['volumeScale']),
                                                                           enabled=r['enabled']=='true') for r in cues}, recursive=True)
        self.h.lua.execute('''
            f=_SkillShowcaseFeedbackLogic; s=_SkillShowcaseStatusLogic
            Vector2=function(x,y) return {x=x,y=y} end
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            DataRef=function(id) return {DataId=id} end
            function speaker()
                return {loaded=true,plays=0,playing=false,stops=0,
                    Play=function(self) self.plays=self.plays+1; self.playing=true end,
                    Stop=function(self) self.stops=self.stops+1; self.playing=false end,
                    IsAudioClipLoaded=function(self) return self.loaded end,
                    IsPlaying=function(self) return self.playing end,
                    GetTotalTime=function() return 1 end}
            end
            function entity(children)
                return {UITransformComponent={RectSize={x=122.4,y=159.8}}, children=children or {},
                    GetChildByName=function(self,name) return self.children[name] end}
            end
            ImageType={Filled=3}; FillMethodType={Radial360=4}
            nodes={}
            for _,phase in ipairs({'CAST','HIT'}) do nodes['/Audio/'..phase]={SoundComponent=speaker()} end
            for _,side in ipairs({'Caster','Target'}) do
                local strip=entity()
                for i=1,5 do
                    local slot=entity({Icon={SpriteGUIRendererComponent={}},Count={TextGUIRendererComponent={},UITransformComponent={}},CountBackground=entity()})
                    slot.SpriteGUIRendererComponent={}; strip.children['Slot'..i]=slot
                end
                nodes['/Stage/'..side]=entity({PreviewStatus=strip})
            end
            nodes['/SkillIcon']=entity({Cooldown={SpriteGUIRendererComponent={}},CooldownText={TextGUIRendererComponent={}}})
            actor={entity=nodes['/Stage/Caster']}
            local root=entity({Audio=entity({CAST=nodes['/Audio/CAST'],HIT=nodes['/Audio/HIT']}),
                Stage=entity({Caster=nodes['/Stage/Caster'],Target=nodes['/Stage/Target']}),SkillIcon=nodes['/SkillIcon']})
            f:Install(root)
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _MonsterSkillCatalogLogic={Get=function(self,id) return rules[id] end}
            _UniqueSkillEvolutionCatalogLogic={Get=function(self,id) return rules[id] end}
            _CombatInspectionPresenterLogic.Visual=function(self,id) return rules[id] end
            _AutoBattlerAdoptionCatalogLogic={GetAudioCue=function(self,key) return cues[key] end}
            _SoundService={LoadSound=function() end}
            _UILogic={SetSiblingIndex=function(self,transform,index) transform.siblingIndex=index end}
            _AudioCueLogic={SettingsReady=true,MasterVolume=1,SFXVolume=1,
                OutputVolume=function(self,v) return v*self.MasterVolume*self.SFXVolume end}
            function selectSkill(id) f:Clear(); f:Prepare({sourceSkillKey=id,monster=rules[id].monster==true}) end
            function recast() f:Prepare({sourceSkillKey=f.SkillId,monster=rules[f.SkillId].monster==true});f:Launch(actor) end
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_cooldown_progress_completion_restart_and_selection_reset(self):
        self.runlua("""
            selectSkill('skill_monster_mon_orange_mushroom'); f:Launch(actor)
            local duration=f.CooldownDuration
            local icon=nodes['/SkillIcon']
            local overlay=icon.children.Cooldown
            assert(duration>0 and overlay.Enable and overlay.SpriteGUIRendererComponent.FillAmount==1)
            f:Update(duration/2,actor)
            assert(math.abs(overlay.SpriteGUIRendererComponent.FillAmount-.5)<.00001)
            assert(overlay.SpriteGUIRendererComponent.FillOrigin==2)
            assert(not overlay.SpriteGUIRendererComponent.FillClockWise)
            f:Update(duration/2,actor)
            assert(not overlay.Enable and icon.children.CooldownText.TextGUIRendererComponent.Text=='')
            recast(); assert(overlay.Enable and overlay.SpriteGUIRendererComponent.FillAmount==1)
            f:Clear(); assert(not overlay.Enable)
            for id,rule in pairs(rules) do
                if rule.monster and rule.kind=='PASSIVE' then
                    selectSkill(id); f:Launch(actor); assert(not overlay.Enable); break
                end
            end
        """)

    def test_all_current_catalog_profiles_and_audio_are_resolvable(self):
        self.runlua('''
            local count=0
            for id,_ in pairs(rules) do
                selectSkill(id); assert(f:Ready()); assert(f.Tracks.CAST and f.Tracks.HIT)
                f:Launch(actor); f:Update(2,actor); count=count+1
            end
            assert(count==expected_skill_count,count)
        ''')

    def test_cast_and_damage_hit_use_authored_distinct_sounds(self):
        self.runlua('''
            selectSkill('skill_monster_mon_orange_mushroom'); f:Launch(actor)
            assert(f.Tracks.CAST.ruid~=f.Tracks.HIT.ruid)
            assert(f.Tracks.CAST.speaker.plays==1 and f.Tracks.HIT.speaker.plays==1)
        ''')

    def test_active_and_passive_projectile_wait_until_landing(self):
        for passive in (False, True):
            self.setUp()
            self.runlua('''
                selectSkill('skill_monster_mon_orange_mushroom')
                actor.'''+('passiveLayers={{skillProjectile={}}}' if passive else 'skillProjectile={}')+'''
                f:Launch(actor); f:Update(.1,actor)
                assert(f.Tracks.HIT.speaker.plays==0)
                actor.skillProjectile=nil; actor.passiveLayers={}; f:Update(.2,actor)
                assert(f.Tracks.HIT.speaker.plays==1)
                f:Update(.3,actor); assert(f.Tracks.HIT.speaker.plays==1)
            ''')

    def test_loading_gate_and_stop_cancel_pending_audio(self):
        self.runlua('''
            selectSkill('skill_monster_mon_orange_mushroom')
            f.Tracks.HIT.speaker.loaded=false; assert(not f:Ready())
            f:Clear(); nodes['/Audio/HIT'].SoundComponent.loaded=true
            f:Update(1,actor); assert(nodes['/Audio/HIT'].SoundComponent.plays==0)
            assert(next(f.Tracks)==nil)
        ''')

    def test_master_and_sfx_mute_are_respected_and_updated(self):
        self.runlua('''
            selectSkill('skill_monster_mon_orange_mushroom')
            _AudioCueLogic.MasterVolume=.5; _AudioCueLogic.SFXVolume=.4; f:Launch(actor)
            assert(math.abs(f.Tracks.CAST.speaker.Volume-f.Tracks.CAST.volume*.2)<.00001)
            _AudioCueLogic.SFXVolume=0; f:Update(.1,actor); recast()
            assert(f.Tracks.CAST.speaker.Volume==0 and f.Tracks.CAST.speaker.plays==1)
            _AudioCueLogic.SettingsReady=false; assert(not f:Ready())
        ''')

    def test_same_ruid_buff_does_not_double_play(self):
        self.runlua('''
            selectSkill('skill_monster_mon_slime'); f:Launch(actor)
            assert(f.Tracks.CAST.speaker.plays==1 and f.Tracks.HIT.speaker.plays==0)
            assert(f.Profile.selfTarget and f.Rows['Caster:HIT_SHIELD'].count==1)
        ''')

    def test_pulse_stacks_advance_then_expire(self):
        self.runlua('''
            selectSkill('skill_monster_mon_green_mushroom'); f:Launch(actor)
            assert(f.Rows['Target:STAT:attack'].count==1)
            f:Update(1,actor); assert(f.Rows['Target:STAT:attack'].count==2)
            f:Update(1,actor); assert(f.Rows['Target:STAT:attack'].count==3)
            local strip=nodes['/Stage/Target'].children.PreviewStatus
            assert(strip.Enable and strip.children.Slot1.children.Count.TextGUIRendererComponent.Text=='3')
            assert(strip.children.Slot1.children.CountBackground.Enable)
            assert(strip.children.Slot1.children.Count.UITransformComponent.siblingIndex==1000000)
            assert(math.abs(strip.UITransformComponent.anchoredPosition.y-(159.8*2/3+4))<.00001)
            f:Update(3.1,actor); assert(next(f.Rows)==nil and not strip.Enable)
        ''')

    def test_recasts_preserve_stacks_but_never_exceed_cap(self):
        self.runlua('''
            selectSkill('unique_v2_venom_s5'); f:Launch(actor)
            for i=1,9 do recast() end
            assert(f.Rows['Target:venom'].count==5)
            f:Update(6.1,actor); recast(); assert(f.Rows['Target:venom'].count==1)
        ''')

    def test_self_buffs_and_enemy_debuffs_are_separate(self):
        self.runlua('''
            selectSkill('unique_v2_vitality_s3'); f:Launch(actor)
            assert(f.Profile.selfTarget and f.Rows['Caster:REGEN'] and f.Rows['Caster:VITALITY'])
            selectSkill('skill_monster_mon_forest_curse_eye'); f:Launch(actor)
            assert(not f.Profile.selfTarget and f.Rows['Target:CURSE'])
            assert(not nodes['/Stage/Caster'].children.PreviewStatus.Enable)
        ''')

    def test_pure_damage_has_no_fake_status_and_clear_discards_pulses(self):
        self.runlua('''
            selectSkill('skill_monster_mon_orange_mushroom'); f:Launch(actor); assert(next(f.Rows)==nil)
            selectSkill('skill_monster_mon_green_mushroom'); f:Launch(actor); assert(#f.Jobs==2)
            f:Clear(); f:Update(5,actor); assert(#f.Jobs==0 and next(f.Rows)==nil)
        ''')

    def test_status_owner_can_differ_from_damage_target(self):
        self.runlua('''
            selectSkill('unique_v2_resonance_s5'); f:Launch(actor)
            assert(not f.Profile.selfTarget and f.Rows['Caster:RESONANCE'].count==1)
            selectSkill('unique_v2_gravity_s5'); f:Launch(actor); recast(); recast(); recast()
            assert(f.Rows['Target:PRESSURE'].count==3)
            selectSkill('skill_monster_boss_dimensional_forest')
            assert(f.Profile.selfTarget and #f.Profile.effects==0)
            selectSkill('skill_monster_invader_g2_elite'); f:Launch(actor)
            assert(f.Profile.allyTarget and f.Rows['Target:ARM_ALLIES:NEXT_ACTIVE'].buff)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
