"""Authored audio adapters/catalogs with native sound, timer and UI event ports."""
import csv
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

def rows(name):
    with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

class GameAudio(unittest.TestCase):
    def load_audio_settings_handler(self):
        import re
        source=(ROOT/'RootDesk/MyDesk/Shared/Presentation/AudioCueLogic.mlua').read_text(encoding='utf-8')
        body=re.search(r'handler OnAudioSettingsChanged\(UIPresentationEvent event\)\n(.*?)\n\tend',source,re.S).group(1)
        self.h.lua.globals().a.OnAudioSettingsChanged=self.h.lua.eval('function(self,event)\n'+body+'\nend')
        self.h.load_class('UIPresentationEventBusLogic',{'DecodePresentationEnvelope'})

    def setUp(self):
        self.h=create_harness()
        lua=self.h.lua
        tables={}
        for name in ['AudioCueData','BGMTrackData','SoundVolumeData']:
            data=rows(name)
            tables[name]=lua.table_from({'GetRowCount':lambda _,r=data:len(r),
                'GetCell':lambda _,i,c,r=data:r[int(i)-1][c]})
        lua.globals()._DataService=lua.table_from({'GetTable':lambda _,n:tables.get(n)})
        lua.globals().audioRuidRules=lua.table_from({
            row['ruleId']:float(row['value']) for row in rows('UIPresentationRuleData')
            if row['ruleId'].startswith('AUDIO_RUID_') and row['enabled']=='true'
        })
        for name in ['SoundVolumeCatalogLogic','AutoBattlerAdoptionCatalogLogic','AudioCueLogic','GameAudioPresentationLogic','BGMStateLogic','UIAudioFeedbackLogic']:
            self.h.load_class(name)
        self.h.load_class('UIPresentationFeatureCatalogLogic',{'BuildBGMTracks'})
        lua.execute('''
            -- Routing scenarios use the neutral mix; authoring gains have separate save/reload cases.
            _SoundVolumeCatalogLogic.PercentByKey={}
            played={}; stopped={}; music={}; serviceMusic={}; serviceBgm=false; timers={};volume=0
            _UtilLogic.ElapsedSeconds=10
            _SoundService={LoadSound=function() end,
                PlaySound=function(_,id,v) table.insert(played,{id=id,volume=v}) end,
                PlayLoopSound=function(_,id,v) table.insert(played,{id=id,volume=v,loop=true}) end,
                StopSound=function(_,id) table.insert(stopped,id) end,
                PlayBGM=function(_,id,v) table.insert(music,id);table.insert(serviceMusic,id);serviceBgm=true;volume=v end,
                SetBGMVolume=function(_,v) volume=v end,
                IsPlayBGM=function() return serviceBgm end,
                StopBGM=function() serviceBgm=false;volume=0 end}
            _TimerService={SetTimerRepeat=function(_,fn) table.insert(timers,fn);return #timers end,
                ClearTimer=function(_,id) timers[id]=false end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key) return audioRuidRules[key] or .5 end}
            _UIScreenStateLogic={CurrentScreen='HOME'}
            _IllustratedLoadingLogic={Mode=''}
            _CombatReplayDirectorLogic={IsPaused=false}
            _ManualExplorationPresentationCatalogLogic={GetThemeForDungeon=function(_,id)
                return {themeId=({boss_dimensional_forest='LOTUS',boss_dimensional_snow='DAMIEN',
                    boss_dimensional_lava='LUCID',boss_dimensional_ruins='WILL',DUN_LOW_LAVA='LAVA'})[id] or 'DEFAULT'} end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,payload) return payload end}
            a=_AudioCueLogic;g=_GameAudioPresentationLogic;b=_BGMStateLogic;u=_UIAudioFeedbackLogic
            speakerState={loaded=true,playing=false,position=0,duration=200,seeks={},stops=0,plays=0}
            b.Speaker=setmetatable({
                Stop=function() speakerState.playing=false;speakerState.stops=speakerState.stops+1;volume=0 end,
                Play=function(self)
                    assert(not self.Bgm,'seekable clips must use the component source, not the global BGM bus')
                    assert(volume==0,'load request must be silent')
                    speakerState.plays=speakerState.plays+1
                    if speakerState.loadOnPlay then speakerState.loaded=true end
                    speakerState.playing=true;speakerState.position=0;table.insert(music,self.AudioClipRUID)
                end,
                SetTimePosition=function(_,seconds)
                    assert(speakerState.loaded,'seek before load');assert(volume==0,'intro must remain silent')
                    speakerState.position=seconds;table.insert(speakerState.seeks,seconds)
                end,
                GetTotalTime=function() assert(speakerState.loaded);return speakerState.duration end,
                IsAudioClipLoaded=function() return speakerState.loaded end,
                IsPlaying=function() return speakerState.playing end
            },{__index=function(_,key) if key=='Volume' then return volume end end,
               __newindex=function(self,key,value) if key=='Volume' then volume=value else rawset(self,key,value) end end})
            a:OnBeginPlay();a.SettingsReady=true;a.MasterVolume=1;a.SFXVolume=1
            b:OnBeginPlay();b:OnVolumeSettingsChanged(1,1,true)
            function advance(seconds)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
                for _,fn in pairs(timers) do if fn then fn() end end
            end
            function lastId() return played[#played].id end
            function ruid(key) return _AutoBattlerAdoptionCatalogLogic:GetAudioCue(key).ruid end
        ''')

    def test_same_resource_alias_burst_across_hit_and_proc_plays_once(self):
        self.h.lua.execute('''
            local skills={'skill_monster_boss_normal_king_clang','skill_monster_boss_normal_riche',
                'skill_monster_boss_normal_red_wyvern'}
            for _,id in ipairs(skills) do
                g:OnCue({type='DAMAGE',amount=10,skillId=id},{})
                g:ProcSound('alias-'..id,id,true)
            end
            assert(#played==1, 'cue aliases must not multiply the same sound in one frame')
            assert(a:ActiveRuidCount(played[1].id,10000)==1)
            assert(#stopped==0, 'coalescing must not cut the first sound')
        ''')

    def test_resource_interval_is_shared_and_rejections_do_not_extend_it(self):
        self.h.lua.execute('''
            local first='SKILL_HIT:unique_v2_ignition_s1'
            local alias='SKILL_PROC:unique_v2_ignition_s2'
            assert(ruid(first)==ruid(alias))
            assert(a:Play(first))
            local admittedAt=a.LastPlayedAtMsByRuid[ruid(first)]
            advance((audioRuidRules.AUDIO_RUID_COOLDOWN_MS-1)/1000)
            assert(not a:Play(alias))
            assert(a.LastPlayedAtMsByRuid[ruid(first)]==admittedAt)
            assert(a.LastPlayedAtMsByCue[alias]==nil)
            advance(.002)
            assert(a:Play(alias) and #played==2)
        ''')

    def test_resource_voice_cap_spans_groups_and_expires_without_stopping_other_sounds(self):
        self.h.lua.execute('''
            local keys={'SKILL_HIT:skill_monster_boss_normal_king_clang',
                'SKILL_HIT:skill_monster_boss_normal_riche',
                'SKILL_PROC:skill_monster_boss_normal_red_wyvern'}
            local step=(audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000
            assert(a:Play(keys[1])); advance(step)
            assert(a:Play(keys[2])); advance(step)
            assert(a:Play(keys[3])); advance(step)
            local alias='SKILL_PROC:skill_monster_boss_normal_king_clang'
            local sound=ruid(alias)
            local last=a.LastPlayedAtMsByRuid[sound]
            assert(not a:Play(alias) and #played==3 and #stopped==0)
            assert(a:ActiveRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==3)
            assert(a.LastPlayedAtMsByRuid[sound]==last)
            local first=_AutoBattlerAdoptionCatalogLogic:GetAudioCue(keys[1])
            advance((first.occupancyMs+1)/1000-3*step)
            assert(a:Play(alias) and #played==4 and #stopped==0)
            assert(a:ActiveRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==3)
        ''')

    def test_dynamic_override_shares_the_static_resource_budget(self):
        self.h.lua.execute('''
            local key='SKILL_HIT:unique_v2_ignition_s1'
            local sound=ruid(key)
            assert(a:Play(key))
            assert(not a:PlayDynamic('COMBAT_MONSTER_HIT',sound))
            advance((audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000)
            assert(a:PlayDynamic('COMBAT_MONSTER_HIT',sound))
            assert(#played==2 and played[1].id==played[2].id)
        ''')

    def test_partial_group_cleanup_keeps_surviving_native_voices_in_shared_budget(self):
        self.h.lua.execute('''
            local first='SKILL_HIT:skill_monster_boss_normal_king_clang'
            local second='SKILL_HIT:skill_monster_boss_normal_riche'
            local third='SKILL_PROC:skill_monster_boss_normal_red_wyvern'
            local step=(audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000
            local sound=ruid(first)
            assert(a:Play(first));advance(step)
            assert(a:Play(second));advance(step)
            assert(a:Play(third));advance(step)
            a:StopGroups({SKILL=true})
            assert(#a.ActiveWindowsByGroup.SKILL==0 and #stopped==0)
            assert(a:OwnedRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==1)
            assert(a:ActiveRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==3)
            assert(not a:Play(first), 'cleared group ownership does not stop native shared voices')
            assert(#played==3 and #stopped==0)
            a:StopGroups({COMBAT_MAJOR=true})
            assert(#stopped==1 and stopped[1]==sound)
            assert(a:ActiveRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==0)
            assert(a:Play(first) and #played==4)
        ''')

    def test_detached_voices_block_loops_until_expiry_and_are_stopped_on_mute_or_end(self):
        self.h.lua.execute('''
            local sound=ruid('RECRUIT_HEARTBEAT')
            local step=(audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000
            -- The longer dynamic cue stays audible after its group is released.
            assert(a:PlayDynamic('COMBAT_MONSTER_HIT',sound));advance(step)
            assert(a:PlayDynamic('UI_CLICK_DYNAMIC',sound));a:OnUpdate(.01)
            assert(#played==2)
            a:StopGroups({COMBAT_HIT=true});assert(#stopped==0)
            advance(1)
            assert(a:OwnedRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==0)
            assert(not a:StartLoop('RECRUIT_HEARTBEAT','probe',''))
            advance(3)
            assert(a:StartLoop('RECRUIT_HEARTBEAT','probe',''))
            a:StopLoop('probe');advance(1)
            for _,cleanup in ipairs({'mute','end'}) do
                assert(a:PlayDynamic('COMBAT_MONSTER_HIT',sound));advance(step)
                assert(a:PlayDynamic('UI_CLICK_DYNAMIC',sound));a:OnUpdate(.01)
                a:StopGroups({COMBAT_HIT=true});advance(1)
                local before=#stopped
                if cleanup=='mute' then
                    a.MasterVolume=0;a:OnSFXVolumeChanged()
                    a.MasterVolume=1;a:OnSFXVolumeChanged()
                else
                    a:OnEndPlay()
                end
                assert(#stopped>before and stopped[#stopped]==sound)
                assert(a:ActiveRuidCount(sound,math.floor(_UtilLogic.ElapsedSeconds*1000))==0)
                advance(3)
            end
        ''')

    def test_distinct_resources_and_existing_cue_cooldown_keep_their_own_rules(self):
        self.h.lua.execute('''
            assert(a:Play('SKILL_HIT:unique_v2_ignition_s1'))
            assert(a:Play('SKILL_HIT:unique_v2_frost_s1'))
            assert(#played==2 and played[1].id~=played[2].id)
            advance((audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000)
            assert(not a:Play('SKILL_HIT:unique_v2_ignition_s1'), '150ms cue cooldown still applies')
            advance(.08)
            assert(a:Play('SKILL_HIT:unique_v2_ignition_s1'))
        ''')

    def test_muted_or_resource_rejected_requests_do_not_steal_group_voices(self):
        self.h.lua.execute('''
            for _,family in ipairs({'frost','venom','bulwark'}) do
                assert(a:Play('SKILL_CAST:unique_v2_'..family..'_s1'))
            end
            local hit='SKILL_HIT:skill_monster_boss_normal_king_clang'
            assert(not a:PlayDynamicScaled(hit,'',0))
            assert(#stopped==0 and #played==3 and a.LastPlayedAtMsByRuid[ruid(hit)]==nil)
            assert(a:Play(hit) and #stopped==1, 'audible higher priority still replaces one voice')
            g:StopCombatSounds()
            advance(10)
            for i,id in ipairs({'king_clang','riche','red_wyvern'}) do
                assert(a:Play('SKILL_HIT:skill_monster_boss_normal_'..id))
                advance((audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000)
            end
            assert(a:Play('COMBAT_KILL_IMPACT'))
            assert(a:PlayDynamic('COMBAT_MONSTER_DEATH',string.rep('a',32)))
            local stoppedBefore=#stopped
            assert(not a:Play('SKILL_PROC:skill_monster_boss_normal_king_clang'))
            assert(#stopped==stoppedBefore and #a.ActiveWindowsByGroup.COMBAT_MAJOR==2)
        ''')

    def test_loop_and_one_shot_transitions_share_the_resource_interval(self):
        self.h.lua.execute('''
            local sound=ruid('RECRUIT_HEARTBEAT')
            assert(a:PlayDynamic('COMBAT_MONSTER_HIT',sound))
            a:StopGroups({COMBAT_HIT=true})
            assert(not a:StartLoop('RECRUIT_HEARTBEAT','recruit-reveal',''))
            advance((audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000)
            assert(a:StartLoop('RECRUIT_HEARTBEAT','recruit-reveal',''))
            assert(not a:PlayDynamic('COMBAT_MONSTER_ATTACK',sound), 'playing loop stays exclusive')
            a:StopLoop('recruit-reveal')
            assert(not a:PlayDynamic('COMBAT_MONSTER_ATTACK',sound))
            advance((audioRuidRules.AUDIO_RUID_COOLDOWN_MS+1)/1000)
            assert(a:PlayDynamic('COMBAT_MONSTER_ATTACK',sound))
        ''')

    def test_muted_loop_intent_resumes_and_session_end_releases_resource_history(self):
        self.h.lua.execute('''
            local sound=ruid('RECRUIT_HEARTBEAT')
            a.MasterVolume=0
            assert(a:StartLoop('RECRUIT_HEARTBEAT','recruit-reveal',''))
            assert(#played==0 and a.LastPlayedAtMsByRuid[sound]==nil)
            a.MasterVolume=1; a:OnSFXVolumeChanged()
            assert(#played==1 and a.LoopByOwner['recruit-reveal'].playing)
            assert(a.LastPlayedAtMsByRuid[sound]==10000)
            a:OnEndPlay()
            assert(a.LastPlayedAtMsByRuid==nil)
            a:OnBeginPlay()
            assert(a:PlayDynamic('COMBAT_MONSTER_HIT',sound), 'previous session cannot suppress this one')
        ''')

    def test_resource_guard_preserves_authored_personal_and_shared_sound_volume(self):
        self.h.lua.execute('''
            local hit='SKILL_HIT:unique_v2_ignition_s1'
            local sound=ruid(hit)
            a.MasterVolume=.5; a.SFXVolume=.4
            assert(a:Play(hit))
            assert(math.abs(played[1].volume-.36*.5*.4)<1e-9)
            _SoundVolumeCatalogLogic.PercentByKey[sound]=51
            advance(1)
            assert(a:Play(hit))
            assert(math.abs(played[2].volume-.36*1.02*.5*.4)<1e-9)
        ''')

    def test_all_authored_skills_have_three_verified_audio_phases(self):
        cue={r['cueKey']:r for r in rows('AudioCueData')}
        import json
        verified=json.loads((ROOT/'Docs/Assets/AudioCueSources.json').read_text(encoding='utf-8'))['assets']
        ids=[r['skillId'] for r in rows('MonsterSkillData')]+[r['stageSkillId'] for r in rows('UniqueSkillEvolutionData')]
        self.assertEqual(len(ids),239)
        self.assertEqual(len(ids),len(set(ids)),"Audio coverage must include distinct authored skill identities")
        for id in ids:
            for phase in ['CAST','HIT','PROC']:
                entry=cue[f'SKILL_{phase}:{id}']
                self.assertIn(entry['ruid'],verified)
                self.assertGreaterEqual(int(entry['occupancyMs']),round(verified[entry['ruid']]['seconds']*1000))
        self.assertGreater(len({cue[f'SKILL_CAST:{id}']['ruid'] for id in ids}), 80, 'generic family-only fallback must not replace skill sources')
        for family in ['vitality','ignition','frost','lightning','venom','shadow','gravity','resonance']:
            entry=cue[f'SKILL_HIT:unique_v2_{family}_s1']
            self.assertEqual(verified[entry['ruid']]['type'],'effect')
            self.assertNotIn(verified[entry['ruid']]['path'],['_audio/Loop','_audio/End'])
        self.h.lua.execute("assert(_AutoBattlerAdoptionCatalogLogic:EnsureAudioLoaded());assert(b:StateCount()==20)")

    def test_appearance_owns_former_home_track_and_detail_return_restores_home(self):
        self.h.lua.execute('''
            b:ApplyNavigation('OPEN_PRODUCT_HOME','PRODUCT_HOME')
            assert(b.CurrentState=='HOME' and b.CurrentRuid=='8d329b0f7c38425ea3865dd805facea9')
            b:ApplyNavigation('OPEN_APPEARANCE','APPEARANCE');advance(.3);advance(.3)
            assert(b.CurrentState=='APPEARANCE' and b.CurrentRuid=='6b68d1ba391643fab60cd5f726cad64c')
            local count=#music
            b:ApplyNavigation('OPEN_RULE_CODEX','RULE_CODEX');assert(#music==count)
            b:ApplyNavigation('OPEN_MEMBER_DETAIL','MEMBER_DETAIL');advance(.3);advance(.3)
            assert(b.CurrentState=='HOME' and b.CurrentRuid=='8d329b0f7c38425ea3865dd805facea9')
            count=#music
            b:ApplyNavigation('OPEN_MANAGEMENT','MANAGEMENT');assert(#music==count)
        ''')

    def test_regular_placement_to_battle_keeps_music_position_and_boss_music_stays_separate(self):
        self.h.lua.execute('''
            for _,kind in ipairs({'MONSTER','RIVAL'}) do
                b:ApplyNavigation('OPEN_PRODUCT_HOME','PRODUCT_HOME');advance(.3);advance(.3)
                g:BeginCombat({preparation=true,presentationKind=kind,cues={{type='SPAWN',boss=false}}})
                b:ApplyNavigation('START_MANUAL_REPLAY','NODE');advance(.3);advance(.3)
                assert(b.CurrentRuid=='bc730b6f06c7434880ff08cd1d112634')
                local plays=speakerState.plays;local musicCount=#music
                speakerState.position=17.25
                -- BeginWithCompletion resets the prior presentation, then begins the real replay.
                g:EndCombat()
                g:BeginCombat({presentationKind=kind,cues={{type='SPAWN',boss=false}}})
                b:ApplyNavigation('START_MANUAL_REPLAY','NODE');advance(.3)
                assert(speakerState.plays==plays and #music==musicCount and speakerState.position==17.25)
                assert(a.BattleIntroSoundEnabled)
            end
            g:BeginCombat({cues={{type='SPAWN',boss=true,monsterId='boss_dimensional_forest'}}})
            b:ApplyNavigation('START_MANUAL_REPLAY','NODE');advance(.3);advance(.3)
            assert(b.CurrentState=='COMBAT_LOTUS' and b.CurrentRuid=='82a6606e1a074934be368b8e4a642b45')
        ''')

    def test_battle_intro_and_victory_use_enabled_authored_sounds(self):
        from mlua_test_harness import method_bodies, lower_compound_assignments
        # Exercise the actual audio decisions with native animation ports isolated.
        self.h.lua.execute('_BattleTransitionOverlayLogic={Mode=""};_BossVictoryOverlayLogic={Serial=0}')
        for name, method, param in [('BattleTransitionOverlayLogic', 'ShowResult', 'won'), ('BossVictoryOverlayLogic', 'Begin', 'victory'), ('BattleTransitionOverlayLogic', 'BeginIntro', 'source,hooks')]:
            source=(ROOT/'RootDesk/MyDesk/Shared/UIShell/Motion'/f'{name}.mlua').read_text(encoding='utf-8')
            body=next(body for member, _, body in method_bodies(source) if member==method)
            self.h.lua.globals()['_'+name][method]=self.h.lua.eval('function(self,'+param+')\n'+lower_compound_assignments(body)+'\nend')
        self.h.lua.execute('''
            assert(a.BattleVictorySoundEnabled)
            local cue=_AutoBattlerAdoptionCatalogLogic:GetAudioCue('BATTLE_RESULT_VICTORY')
            assert(cue.ruid=='18316ad4461f4f4ea3c85f92ac69e2b0' and cue.occupancyMs>=4000)
            local f=_BattleTransitionOverlayLogic
            f.Root={};f.ResultLabel=nil
            f.CancelPreparation=function()end
            f.ResetParts=function()end;f.Show=function()end;f.TickResult=function()end
            f:ShowResult(true)
            assert(lastId()==cue.ruid)
            advance(5)
            local boss=_BossVictoryOverlayLogic
            Vector3={one={x=1,y=1,z=1}}
            boss.ScreenRoot={CanvasGroupComponent={}};boss.RowTemplate={};boss.RewardTemplate={}
            boss.Stage={UITransformComponent={}};boss.Particle=nil
            boss.RaiseToFront=function()end
            _BossVictoryPresenterLogic={ClearClones=function()end,ApplyFrame=function()end,
                Prepare=function()return {interactiveAt=1,rewardAt=.5,rows={},rewards={}}end}
            _RewardRowPresenterLogic={SummaryRowEntries=function()return {}end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return false end}
            Environment={IsPublishedPlay=function()return false end}
            boss:Begin({rewardRows={},bossInstanceId='fixture',bossKind='BOSS'})
            assert(lastId()==cue.ruid and #played==2)
            assert(ruid('UI_REWARD_FANFARE')~=cue.ruid,'non-battle reward cue stays independent')
            advance(5)
            f.Mode='';f.TickIntro=function()end
            _IllustratedLoadingLogic.IsCoveredRouteActive=function()return false end
            _UITransitionStatusLogic={SetBusy=function() end,SetCoverSettling=function() end}
            assert(a.BattleIntroSoundEnabled)
            assert(f:BeginIntro('MONSTER',{}))
            assert(lastId()=='b1c44a5a98194b809e33ee7e55bf4135' and #played==3,
                'the supplied sword/shield clip plays once without the legacy slash layered over it')
            assert(not f:BeginIntro('MONSTER',{}) and #played==3,'duplicate intro guard')
        ''')

    def test_skill_healing_proc_launch_and_element_impacts_keep_their_identity(self):
        self.h.lua.execute('''
            local seen={}
            for i,family in ipairs({'vitality','ignition','frost','lightning','venom','gravity','resonance'}) do
                local id='unique_v2_'..family..'_s1'
                advance(10)
                g:OnCue({type='MANA_SKILL',unitId='p',tick=i,skillId=id},{})
                assert(lastId()==ruid('SKILL_CAST:'..id))
                advance(10)
                g:OnCue({type=family=='vitality' and 'HEAL' or 'DAMAGE',amount=20,skillId=id},{})
                assert(lastId()==ruid('SKILL_HIT:'..id))
                assert(not seen[lastId()],'different elemental skills must not share one fallback')
                seen[lastId()]=true
                advance(10);g:ProcSound('proc-'..family,id,false)
                assert(lastId()==ruid('SKILL_CAST:'..id),'proc launch must use this skill')
            end
        ''')

    def test_ui_custom_native_and_back_coalesce(self):
        self.h.lua.execute('''
            a:Play('UI_CLICK_PRIMARY');a:PlayDynamic('UI_CLICK_DYNAMIC',ruid('UI_CLICK'))
            a:Play('UI_BACK');assert(#played==0)
            a:OnUpdate(.01);assert(#played==1 and lastId()==ruid('UI_BACK'))
            a.MasterVolume=0;a:Play('UI_CONFIRM');a:OnUpdate(.01);assert(#played==1)
        ''')

    def test_combat_node_blocks_click_hover_and_widget_but_keeps_gameplay_sounds(self):
        self.h.lua.execute('''
            b:ApplyNavigation('','NODE')
            for _,key in ipairs({'UI_CLICK_PRIMARY','UI_CLICK','UI_HOVER'}) do
                assert(not a:Play(key))
            end
            assert(not a:PlayDynamic('UI_CLICK_DYNAMIC',ruid('UI_CLICK')))
            a:OnUpdate(.01);assert(#played==0 and a.PendingUI==nil)
            g:OnCue({type='DAMAGE',amount=10},{})
            assert(lastId()==ruid('BASIC_HIT'))
            a:Play('UI_REPORT_OPEN');a:OnUpdate(.01)
            assert(lastId()==ruid('UI_REPORT_OPEN'))
            advance(4);b:ApplyNavigation('','HOME')
            assert(a:Play('UI_CLICK_PRIMARY'));a:OnUpdate(.01)
            assert(lastId()==ruid('UI_CLICK_PRIMARY'))
        ''')

    def test_click_queued_before_entering_combat_node_is_discarded(self):
        self.h.lua.execute('''
            a:Play('UI_CLICK_PRIMARY');assert(a.PendingUI~=nil)
            b:ApplyNavigation('','NODE')
            a:OnUpdate(.01);assert(#played==0 and a.PendingUI==nil)
            b:ApplyNavigation('','MANUAL_DUNGEON')
            a:OnUpdate(.01);assert(#played==0)
            a:Play('UI_CLICK');a:OnUpdate(.01);assert(#played==1)
        ''')

    def test_transport_and_save_failure_events_cannot_disable_loaded_sfx(self):
        self.load_audio_settings_handler()
        self.h.lua.execute('''
            local function settings(action,payload)
                a:OnAudioSettingsChanged({Topic='AUDIO_SETTINGS',Action=action,PayloadJson=_HttpService:JSONEncode(payload)})
            end
            settings('LOADED',{loaded=true,masterVolume=.8,sfxVolume=.5})
            a:Play('UI_CLICK_PRIMARY')
            settings('SERVER_LOADED',{masterVolume=1,sfxVolume=1})
            settings('SAVE_FAILED',{})
            settings('LOADED',{})
            assert(a.SettingsReady and a.MasterVolume==.8 and a.SFXVolume==.5)
            a:OnUpdate(.01);assert(#played==1)
            assert(math.abs(played[1].volume-.3*.8*.5)<.0001)
            advance(2);a:Play('MELEE_SWING');assert(#played==2)
            settings('LOCAL_CHANGED',{loaded=true,masterVolume=0,sfxVolume=.5})
            advance(2);assert(not a:Play('MELEE_SWING') and #played==2)
        ''')

    def test_server_snapshot_alone_does_not_unlock_sfx_before_owner_acceptance(self):
        self.load_audio_settings_handler()
        self.h.lua.execute('''
            a.SettingsReady=false;a.MasterVolume=0;a.SFXVolume=0
            a:OnAudioSettingsChanged({Topic='AUDIO_SETTINGS',Action='SERVER_LOADED',
                PayloadJson=_HttpService:JSONEncode({masterVolume=1,sfxVolume=1})})
            assert(not a:Play('MELEE_SWING') and #played==0)
            a:OnAudioSettingsChanged({Topic='AUDIO_SETTINGS',Action='LOADED',
                PayloadJson=_HttpService:JSONEncode({loaded=true,masterVolume=1,sfxVolume=1})})
            assert(a:Play('MELEE_SWING') and #played==1)
        ''')

    def test_first_bgm_survives_every_catalog_settings_and_navigation_order(self):
        import itertools
        actions={
            'catalog': 'b:OnBeginPlay()',
            'settings': 'b:OnVolumeSettingsChanged(.8,.5,true)',
            'navigation': "b:ApplyNavigation('SHOW_BASE','PRODUCT_HOME')",
        }
        for order in itertools.permutations(actions):
            with self.subTest(order=order):
                self.h.lua.execute('''
                    music={};b.Ready=false;b.SettingsReady=false;b.PendingState=''
                    b.CurrentState='';b.CurrentRuid='';b.StateByScreen=nil;b.StateByAction=nil
                ''')
                for action in order:
                    self.h.lua.execute(actions[action])
                self.h.lua.execute('''
                    assert(#music==1 and b.CurrentState=='HOME' and b.PendingState=='')
                    assert(math.abs(volume-.25*.8*.5)<.0001)
                ''')

    def test_bgm_same_resource_and_node_repaint_do_not_restart(self):
        self.h.lua.execute('''
            b:ApplyNavigation('SHOW_BASE','HOME');assert(#music==1)
            b:ApplyNavigation('','MANAGEMENT');assert(#music==1)
            b:ApplyNavigation('','MANUAL_DUNGEON')
            g:ObserveManual({environment={}},'DUN_LOW_LAVA',false)
            advance(.3);advance(.3);local count=#music
            for i=1,20 do g:ObserveManual({environment={}},'DUN_LOW_LAVA',false) end
            assert(#music==count and b.CurrentState=='THEME_LAVA')
            g:ObserveManual({environment={invasionActive=true}},'DUN_LOW_LAVA',false)
            assert(b.CurrentState=='NODE_DANGER')
        ''')

    def test_home_family_preserves_position_and_inflight_fade(self):
        self.h.lua.execute('''
            b:ApplyState('COMBAT');b:ApplyState('HOME');advance(.1)
            local generation,timer=b.Generation,b.TimerId
            for _,screen in ipairs({'DIALOG','MANAGEMENT','SOCIAL'}) do
                b:ApplyState(screen)
                assert(b.Generation==generation and b.TimerId==timer)
            end
            advance(.2);advance(.3)
            speakerState.position=37
            local count,stops=#music,speakerState.stops
            for _,screen in ipairs({'DIALOG','MANAGEMENT','SOCIAL','HOME'}) do b:ApplyState(screen) end
            assert(#music==count and speakerState.stops==stops and speakerState.position==37)
            assert(b.CurrentState=='HOME')
        ''')

    def test_shop_owns_its_track(self):
        # Playtest 2026-10-02: the shop no longer folds into the home track.
        self.h.lua.execute('''
            b:ApplyState('HOME');advance(.3);advance(.3)
            local homeRuid=b.CurrentRuid
            b:ApplyState('SHOP');advance(.3);advance(.3)
            assert(b.CurrentState=='SHOP' and b.CurrentRuid~=homeRuid)
        ''')

    def test_route_switches_use_speaker_not_late_native_bgm_bus(self):
        # Playtest 2026-10-14: shop/combat/boss/dungeon music started audibly late via PlayBGM switches.
        self.h.lua.execute('''
            serviceBgm=true
            b:ApplyState('HOME');assert(b.PlaybackBackend=='SPEAKER' and not serviceBgm,'map BGM channel must be silenced')
            for _,state in ipairs({'SHOP','COMBAT','BOSS','THEME_FOREST','HOME'}) do
                b:ApplyState(state);advance(.3);advance(.3)
                assert(b.CurrentState==state and b.PlaybackBackend=='SPEAKER' and b.Speaker.Loop)
                assert(speakerState.playing and #speakerState.seeks==0 and math.abs(volume-b:OutputVolume(b.CurrentBaseVolume))<.0001)
            end
            assert(#serviceMusic==0)
        ''')

    def test_offset_tracks_start_and_repeat_from_requested_position(self):
        self.h.lua.execute('''
            -- Keep verifying future per-theme seek support with an explicit fixture override.
            b.TracksByState.THEME_RUINS[1].startSeconds=10
            for state,offset in pairs({EXPLORATION=16,NODE_DANGER=5,THEME_RUINS=10}) do
                b:ApplyState(state);advance(.3);advance(.3)
                assert(speakerState.position==offset and not b.Speaker.Loop)
                local count=#music
                speakerState.playing=false
                b:OnUpdate(.2)
                assert(#music==count+1 and speakerState.position==offset)
                b:OnVolumeSettingsChanged(0,1,true)
                speakerState.playing=false;b:OnUpdate(.2)
                assert(volume==0 and speakerState.position==offset)
                b:OnVolumeSettingsChanged(1,1,true)
            end
        ''')

    def test_loading_seek_cancellation_and_audition_use_same_offsets(self):
        self.h.lua.execute('''
            speakerState.loaded=false
            b:ApplyState('EXPLORATION');b:OnUpdate(1)
            assert(#music==1 and #speakerState.seeks==0 and volume==0)
            b:OnVolumeSettingsChanged(.8,.5,true);assert(volume==0)
            b:ApplyState('NODE_DANGER');advance(.3);advance(.3)
            speakerState.loaded=true;b:OnUpdate(.1)
            assert(#music==2 and speakerState.position==5)
            assert(math.abs(volume-.22*.8*.5)<.0001)
            b:BeginAudition();local count=#music
            b:OnUpdate(1);assert(#music==count)
            assert(b:PlayAudition(b.TracksByState.EXPLORATION[1].ruid,.2))
            assert(speakerState.position==16)
            b:StopAudition();b:OnUpdate(1);assert(not speakerState.playing)
            b:EndAudition(false);b:OnEndPlay();b:OnUpdate(1)
            assert(b.PlaybackRuid=='' and not speakerState.playing)
        ''')

    def test_invalid_offset_and_load_timeout_do_not_play_intro(self):
        self.h.lua.execute('''
            speakerState.duration=16
            b:ApplyState('EXPLORATION');assert(#music==1 and b.PlaybackRuid=='' and volume==0)
            speakerState.duration=200;speakerState.loaded=false
            b:StartPlayback(b.TracksByState.EXPLORATION[1].ruid,.22,16)
            b:OnUpdate(16);speakerState.loaded=true;b:OnUpdate(1)
            assert(#music==2 and b.PlaybackRuid=='' and volume==0 and not speakerState.playing)
        ''')

    def test_bgm_recovers_when_clip_load_requires_a_play_request(self):
        self.h.lua.execute('''
            speakerState.loaded=false;speakerState.loadOnPlay=true
            b:ApplyState('EXPLORATION')
            assert(speakerState.plays==1 and speakerState.position==16)
            assert(not b.PlaybackLoading and volume>0)
            assert(#speakerState.seeks==1,'must not restart Play after seeking')
            for i=1,10 do b:OnUpdate(.1) end
            assert(speakerState.plays==1 and #speakerState.seeks==1)
        ''')

    def test_home_music_does_not_depend_on_ui_speaker_loading(self):
        self.h.lua.execute('''
            b.Speaker=nil;speakerState.loaded=false
            _EntityService={GetEntityByPath=function() return nil end}
            b:ApplyState('HOME');assert(#music==1 and volume==.25 and b.PlaybackBackend=='SERVICE')
            b:OnVolumeSettingsChanged(.8,.5,true);assert(math.abs(volume-.1)<.0001)
            b:ApplyState('DIALOG');b:ApplyState('MANAGEMENT');b:ApplyState('SHOP');b:ApplyState('SOCIAL')
            assert(#music==1 and b.CurrentState=='HOME')
            b:OnEndPlay();assert(volume==0)
        ''')

    def test_offset_waits_for_late_speaker_and_retries_after_timeout(self):
        self.h.lua.execute('''
            local source=b.Speaker;b.Speaker=nil
            local entity=nil
            _EntityService={GetEntityByPath=function(_,path)
                assert(path=='/ui/CommonBackgroundUI/BGMSpeaker');return entity end}
            b:ApplyState('EXPLORATION');b:OnUpdate(.1)
            assert(#music==0 and b.PlaybackLoading)
            entity={SoundComponent=source};b:OnUpdate(.1)
            assert(#music==1 and speakerState.position==16 and volume>0)
            b:StopPlayback();speakerState.loaded=false
            b:ApplyState('EXPLORATION');advance(.3);advance(.3);b:OnUpdate(16)
            assert(b.PlaybackRuid=='' and not speakerState.playing)
            speakerState.loaded=true
            b:ApplyState('EXPLORATION');advance(.3);advance(.3)
            assert(b.PlaybackRuid~='' and speakerState.position==16 and volume>0)
        ''')

    def test_same_clip_with_different_offset_restarts_at_the_new_segment(self):
        self.h.lua.execute('''
            b.TracksByState.NODE_DANGER[1].ruid=b.TracksByState.EXPLORATION[1].ruid
            b:ApplyState('EXPLORATION');assert(speakerState.position==16)
            local count=#music
            b:ApplyState('NODE_DANGER');advance(.3);advance(.3)
            assert(#music==count+1 and speakerState.position==5)
        ''')

    def test_bgm_catalog_rejects_invalid_offsets(self):
        self.h.lua.execute('''
            local data=_DataService:GetTable('BGMTrackData')
            local original=data.GetCell
            for _,bad in ipairs({'-1','no-number',''}) do
                data.GetCell=function(self,row,column)
                    if column=='startSeconds' then return bad end
                    return original(self,row,column)
                end
                assert(_UIPresentationFeatureCatalogLogic:BuildBGMTracks()==nil)
            end
            data.GetCell=original
            local tracks=_UIPresentationFeatureCatalogLogic:BuildBGMTracks()
            assert(tracks.EXPLORATION[1].startSeconds==16)
            assert(tracks.NODE_DANGER[1].startSeconds==5)
            for _,theme in ipairs({'FOREST','SNOW','LAVA','RUINS','CANYON'}) do
                local track=tracks['THEME_'..theme][1]
                assert(track.startSeconds==0 and track.ruid==tracks.THEME_CANYON[1].ruid)
                assert(track.trackId=='MAPLE_THEME_'..theme)
            end
        ''')

    def test_four_dimensional_boss_tracks_and_generic_boss(self):
        self.h.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='NODE'
            for id,theme in pairs({forest='LOTUS',snow='DAMIEN',lava='LUCID',ruins='WILL'}) do
                g:BeginCombat({cues={{type='SPAWN',boss=true,monsterId='boss_dimensional_'..id}}})
                assert(g.CombatMusic=='COMBAT_'..theme)
                assert(b:ResolveState('START_MANUAL_REPLAY','NODE')=='COMBAT_'..theme)
            end
            g:BeginCombat({cues={{type='SPAWN',boss=true,monsterId='ordinary_boss'}}});assert(g.CombatMusic=='BOSS')
            g:EndCombat();assert(g.CombatMusic=='')
        ''')

    def test_expedition_selection_loading_then_all_five_themes(self):
        self.h.load_class('IllustratedLoadingLogic', {'Cancel'})
        self.h.lua.execute('''
            local loading=_IllustratedLoadingLogic
            loading.Root={};loading.StartupBlackout={};loading.StartupBlackoutCanvas={};loading.Canvas={}
            _UIViewportLayoutLogic={StopLoadingLayout=function() end}
            _UITransitionStatusLogic={SetBusy=function() end,SetCoverSettling=function() end}
            _ManualExplorationPresentationCatalogLogic.GetThemeForDungeon=function(_,id) return {themeId=id} end
            for _,theme in ipairs({'FOREST','SNOW','LAVA','RUINS','CANYON'}) do
                _UIScreenStateLogic.CurrentScreen='DUNGEON_EXPEDITION'
                -- Native navigation/loading producers supply their explicit music ports.
                b:ApplyNavigation('', 'DUNGEON_EXPEDITION')
                g:RefreshMusic();advance(.3);advance(.3)
                assert(b.CurrentState=='EXPLORATION')
                loading.Mode='MANUAL';loading.QueuedAction=''
                b:SetLoadingMode('MANUAL')
                _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
                b:ApplyNavigation('', 'MANUAL_DUNGEON')
                g:ObserveManual({environment={}},theme,false)
                assert(b.CurrentState=='EXPLORATION','theme must wait until overlay closes')
                loading:Cancel('DONE');advance(.3);advance(.3)
                assert(b.CurrentState=='THEME_'..theme)
                assert(b.CurrentRuid==b.TracksByState.THEME_CANYON[1].ruid and b.PlaybackStartSeconds==0)
                local count=#music
                g:SetActivity(true);g:SetActivity(false);g:ObserveManual({environment={}},theme,false)
                assert(#music==count and b.CurrentState=='THEME_'..theme)
            end
            loading.Mode='AUTO';b:SetLoadingMode('AUTO');g:RefreshMusic();assert(b.CurrentState=='EXPLORATION')
            _UIScreenStateLogic.CurrentScreen='AUTO_REPLAY'
            b:ApplyNavigation('', 'AUTO_REPLAY')
            g:ObserveManual({environment={}},'RUINS',false)
            loading:Cancel('DONE');advance(.3);advance(.3)
            assert(b.CurrentState=='THEME_RUINS' and b.PlaybackStartSeconds==0)
        ''')

    def test_immediate_reward_over_dungeon_keeps_dungeon_track(self):
        # Mining/chest rewards pop over the dungeon map; only a receipt away from it plays RESULT (2026-10-14).
        self.h.lua.execute('''
            b:SetSceneMusic('', 'THEME_FOREST')
            b:ApplyNavigation('RESUME_MANUAL', 'MANUAL_DUNGEON');advance(.3);advance(.3)
            assert(b.CurrentState=='THEME_FOREST')
            local ruid=b.CurrentRuid
            b:SetRewardUnderlay(true)
            b:ApplyNavigation('OPEN_REWARD_SUMMARY', 'REWARD_SUMMARY');advance(.3);advance(.3)
            assert(b.CurrentState=='THEME_FOREST' and b.CurrentRuid==ruid)
            b:SetSceneMusic('', 'THEME_FOREST')
            assert(b.CurrentState=='THEME_FOREST','scene refresh under the popup keeps the dungeon track')
            b:SetRewardUnderlay(false)
            assert(b:ResolveState('OPEN_REWARD_SUMMARY','REWARD_SUMMARY')=='RESULT')
            assert(b:ResolveState('SHOW_MANUAL_SETTLEMENT','REWARD_SUMMARY')=='RESULT')
        ''')

    def test_screen_owner_publishes_reward_underlay_before_music_observers_run(self):
        self.h.load_class('UIScreenStateLogic', {
            'OpenExclusive', 'HideModalRoots', 'HideModalRootsExcept', 'ReleaseModalUnderlay'})
        self.h.lua.execute('''
            local screen=_UIScreenStateLogic
            local manual={Enable=true,CanvasGroupComponent={Interactable=true}}
            local roots={MANUAL_DUNGEON=manual,REWARD_SUMMARY={Enable=false},RULE_CODEX={Enable=false}}
            _UIScreenRegistryLogic={ResolveModalRootPath=function(_,name) return name end}
            screen.Find=function(_,path) return roots[path] end
            screen.GetModalRootPaths=function() return {'MANUAL_DUNGEON','REWARD_SUMMARY','RULE_CODEX'} end
            screen.SetEnabled=function(_,path,value) if roots[path] then roots[path].Enable=value end end
            screen.IsMediumScreen=function() return false end
            screen.ResolveModalUnderlayPath=function() return '' end
            screen.HideLegacyControls=function() end
            screen.LogOwnershipInvariant=function() end
            _UIScreenFocusPresenterLogic={ApplyOwner=function() end}
            _UIPresentationMotionLogic={PrepareScreenEnter=function() end}
            local observed={}
            screen.PublishStateChanged=function(self)
                assert(b.NavigationManualRewardUnderlay==self.ManualRewardUnderlay,
                    'music observers saw the previous underlay state')
                table.insert(observed,b:ResolveState('',self.CurrentScreen))
            end
            screen.CurrentLayer='MODAL';screen.CurrentScreen='MANUAL_DUNGEON'
            screen.ImmediatePresentation=true
            b:SetSceneMusic('', 'THEME_FOREST')
            b:ApplyNavigation('RESUME_MANUAL','MANUAL_DUNGEON');advance(.3);advance(.3)
            local before=#music
            for _,nextScreen in ipairs({'REWARD_SUMMARY','RULE_CODEX','REWARD_SUMMARY'}) do
                screen:OpenExclusive(nextScreen)
                assert(manual.Enable and not manual.CanvasGroupComponent.Interactable)
                assert(screen.ManualRewardUnderlay and b.NavigationManualRewardUnderlay)
                assert(#music==before,'underlay state publication started playback')
                b:ApplyNavigation('',nextScreen);advance(.3);advance(.3)
                assert(b.CurrentState=='THEME_FOREST' and #music==before)
                assert(observed[#observed]=='THEME_FOREST')
            end
            screen.ImmediatePresentation=false
            screen:OpenExclusive('REWARD_SUMMARY')
            assert(not manual.Enable and manual.CanvasGroupComponent.Interactable)
            assert(not screen.ManualRewardUnderlay and not b.NavigationManualRewardUnderlay)
            assert(observed[#observed]=='RESULT' and #music==before)
            b:ApplyNavigation('SHOW_MANUAL_SETTLEMENT','REWARD_SUMMARY');advance(.3);advance(.3)
            assert(b.CurrentState=='RESULT' and #music==before+1)
        ''')

    def test_mute_during_fade_and_restore_use_live_music_bus(self):
        self.h.lua.execute('''
            b:ApplyState('HOME');b:ApplyState('COMBAT');advance(.1)
            b:OnVolumeSettingsChanged(0,1,true);assert(volume==0)
            advance(.1);assert(volume==0);advance(.4);assert(volume==0)
            b:OnVolumeSettingsChanged(.5,.4,true);advance(.4)
            assert(math.abs(volume-.32*.5*.4)<.0001)
            b:OnEndPlay();assert(volume==0)
        ''')

    def test_skipped_paused_and_cast_identity_gate(self):
        self.h.lua.execute('''
            local c={type='MANA_SKILL',unitId='p',tick=1,skillId='unique_v2_frost_s1'}
            c.suppressAudio=true;g:OnCue(c,{});assert(#played==0)
            c.suppressAudio=false;g.CombatPaused=true;g:OnCue(c,{});assert(#played==0)
            g.CombatPaused=false;g:OnCue(c,{})
            assert(#played==1 and lastId()==ruid('SKILL_CAST:unique_v2_frost_s1'))
            advance(4);g:OnCue(c,{});assert(#played==1)
            g:EndCombat();g:OnCue(c,{});assert(#played==2)
        ''')

    def test_damage_and_heal_only_after_valid_result_and_monster_override(self):
        self.h.lua.execute('''
            local target={avatar=false,visual={damageSfx='12345678901234567890123456789012'}}
            g:OnCue({type='MISS',targetId='m',amount=10},{m=target});assert(#played==0)
            g:OnCue({type='DAMAGE',targetId='m',amount=0},{m=target});assert(#played==0)
            g:OnCue({type='DAMAGE',targetId='m',amount=10},{m=target})
            assert(#played==1 and lastId()==target.visual.damageSfx)
            advance(4);g:OnCue({type='HEAL',amount=20},{})
            assert(lastId()==ruid('HEAL_BUFF'))
        ''')

    def test_status_snapshot_refresh_does_not_replay_sound(self):
        self.h.lua.execute('''
            local old={key='poison',kind='DEBUFF',count=1,skillId='unique_v2_venom_s1'}
            _CombatInspectionPresenterLogic.Records={m={data={effects={old}}}}
            g:OnCue({type='INSPECTION',unitId='m',inspection={effects={old}}},{},{effects={old}})
            assert(#played==0)
            local row={key='shield',kind='BUFF',count=1,skillId='unique_v2_bulwark_s1'}
            g:OnCue({type='INSPECTION',unitId='m',inspection={effects={old,row}}},{},{effects={old}})
            assert(#played==1 and lastId()==ruid('SKILL_HIT:unique_v2_bulwark_s1'))
        ''')

    def test_request_feedback_ignores_poll_and_deduplicates_response(self):
        # Use the authored subscriber and real envelope guard, not a permissive decoder port.
        import re
        source=(ROOT/'RootDesk/MyDesk/Shared/Presentation/GameAudioPresentationLogic.mlua').read_text(encoding='utf-8')
        body=re.search(r'handler OnResult\(UIPresentationEvent event\)\n(.*?)\n\tend',source,re.S).group(1)
        self.h.lua.globals().g.OnResult=self.h.lua.eval('function(self,event)\n'+body+'\nend')
        self.h.load_class('UIPresentationEventBusLogic',{'DecodePresentationEnvelope'})
        self.h.lua.execute('''
            local e={Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson=_HttpService:JSONEncode({ok=true,clientActionId='read'})}
            g:OnResult(e);assert(a.PendingUI==nil)
            e.Action='CommitOperatorAction';e.PayloadJson=_HttpService:JSONEncode({ok=false,clientActionId='action'})
            g:OnResult(e);a:OnUpdate(.01);assert(lastId()==ruid('UI_ERROR'))
            advance(4);g:OnResult(e);a:OnUpdate(.01);assert(#played==1)
            e.PayloadJson=_HttpService:JSONEncode({ok=true,clientActionId='action2'})
            g:OnResult(e);a:OnUpdate(.01);assert(lastId()==ruid('UI_CONFIRM'))
        ''')

    def test_activity_has_music_without_environment_sfx_and_proc_phases_once(self):
        self.h.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON';g.Theme='LAVA';g:SetActivity(true)
            assert(g.NodeMusic=='THEME_LAVA' and #played==0)
            advance(80);g:SetActivity(false);assert(#played==0 and g.NodeMusic=='THEME_LAVA')
            for _,key in ipairs({'FOREST_AMBIENT','WIND_AMBIENT','LAVA_AMBIENT','NODE_PULSE','BOSS_WARNING'}) do
                assert(_AutoBattlerAdoptionCatalogLogic:GetAudioCue(key)==nil)
            end
            local count=#played
            advance(10);g:ProcSound('p1','unique_v2_lightning_s1',false)
            g:ProcSound('p1','unique_v2_lightning_s1',true)
            assert(lastId()==ruid('SKILL_PROC:unique_v2_lightning_s1'))
            count=#played;advance(10);g:ProcSound('p1','unique_v2_lightning_s1',true);assert(#played==count)
        ''')

    def test_manual_acknowledgements_and_danger_survive_activity(self):
        self.h.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON'
            g:ObserveManual({environment={invasionActive=true}},'DUN_LOW_LAVA',false)
            g:SetActivity(true);assert(g.NodeMusic=='THEME_LAVA')
            g:SetActivity(false);assert(g.NodeMusic=='NODE_DANGER')
            g:TrackManualCommand('rest','REST');assert(#played==0)
            g:HandleResult('ManualCommand',{clientActionId='rest',ok=true})
            assert(lastId()==ruid('HEAL_BUFF'))
            g:TrackManualCommand('wait','WAIT');g:HandleResult('ManualCommand',{clientActionId='wait',ok=true})
            assert(#played==1)
            g:TrackManualCommand('bad','REST');g:HandleResult('ManualCommand',{clientActionId='bad',ok=false})
            a:OnUpdate(.01);assert(lastId()==ruid('UI_ERROR'))
        ''')

    def test_group_cleanup_mute_and_invalid_ui_override(self):
        self.h.lua.execute('''
            a:Play('MELEE_SWING');a:Play('UI_CONFIRM');a:OnUpdate(.01)
            g:StopCombatSounds();assert(stopped[1]==ruid('MELEE_SWING'))
            assert(#a.ActiveWindowsByGroup.UI==1)
            a:Play('UI_CLICK_PRIMARY');assert(not a:PlayDynamic('UI_CLICK_DYNAMIC','invalid'))
            assert(a.PendingUI.key=='UI_CLICK_PRIMARY')
            a.MasterVolume=0;a:OnSFXVolumeChanged()
            assert(a.PendingUI==nil and next(a.ActiveWindowsByGroup)==nil)
            assert(stopped[#stopped]==ruid('UI_CONFIRM'))
        ''')

    def test_actual_presenter_waits_for_impact_and_replay_pause_cleans_voices(self):
        self.h.load_class('PlacementCombatPresenterLogic',{'ApplyCue'})
        self.h.load_class('CombatReplayDirectorLogic',{'SetPaused','Skip','StopReplay'})
        self.h.lua.execute('''
            local view=_PlacementCombatPresenterLogic
            view.Active=true;view.Units={};view.ImpactJobs={}
            local blocked=true
            _PlacementCombatEffectsPresenterLogic={QueueImpact=function() return blocked end,
                BeginBasicImpact=function() end}
            _CombatInspectionPresenterLogic.Apply=function() end
            _PartyStatusHudSinkLogic={ApplyLiveAnalysisCue=function() end}
            local hit={type='DAMAGE',targetId='m',sourceId='p',amount=10,tick=3}
            view:ApplyCue('test',hit);assert(#played==0)
            blocked=false;view:ApplyCue('test',hit);assert(lastId()==ruid('BASIC_HIT'))
            _CombatReplayDirectorLogic:SetPaused(true);assert(stopped[#stopped]==ruid('BASIC_HIT'))
            view:ApplyCue('test',hit);assert(#played==1)
            _CombatReplayDirectorLogic:SetPaused(false)
            advance(4)
            view:ApplyCue('test',{type='WINDUP',sourceId='p',tick=4,basicAttackId='x',basicProjectile=true})
            assert(#played==1)
            view:ApplyCue('test',{type='PROJECTILE',sourceId='p',tick=5,basicAttackId='x',projectileKind='MAGIC'})
            assert(lastId()==ruid('MAGIC_RELEASE'))
            advance(4);view:ApplyCue('test',{type='PROJECTILE',sourceId='p',tick=5,basicAttackId='x',projectileKind='MAGIC'})
            assert(#played==2)
            _CombatReplayDirectorLogic:Skip();assert(stopped[#stopped]==ruid('MAGIC_RELEASE'))
        ''')

    def test_mail_and_announcement_refresh_do_not_repeat_notifications(self):
        self.h.load_class('NotificationBadgeLogic',{'SetSourceCount'})
        self.h.load_class('GMMessageBannerUILogic',{'Show'})
        self.h.lua.execute('''
            local badge=_NotificationBadgeLogic
            badge.Ready=true;badge.Definitions={MAIL_UNCLAIMED={}};badge.SourceCounts={MAIL_UNCLAIMED={}}
            badge.RenderAll=function() end
            badge:SetSourceCount('SERVER_SUMMARY','MAIL_UNCLAIMED',2);assert(a.PendingUI==nil)
            badge:SetSourceCount('SERVER_SUMMARY','MAIL_UNCLAIMED',3);a:OnUpdate(.01);assert(#played==1)
            advance(4);badge:SetSourceCount('SERVER_SUMMARY','MAIL_UNCLAIMED',3);a:OnUpdate(.01);assert(#played==1)
            local notice=_GMMessageBannerUILogic
            notice.MessageText={};notice.BannerRoot={};_TimerService.SetTimerOnce=function() return 1 end
            notice:Show('n1','message',3);a:OnUpdate(.01);assert(#played==2)
            advance(4);notice:Show('n1','message',3);a:OnUpdate(.01);assert(#played==2)
        ''')

    def test_dynamic_ui_buttons_bind_once_and_disconnect(self):
        self.h.load_class('UIInteractionFeedbackLogic', {'Wire', 'Classify', 'HasWord', 'Unwire', 'OnEndPlay'})
        self.h.lua.execute('''
            _UIInteractionFeedbackLogic.Wired={};_UIInteractionFeedbackLogic.Handlers={}
            _UICompoundButtonStyleLogic={GetPressMotionOwnerTypeName=function() return 'compound' end}
            for _,key in ipairs({'ButtonPressedEvent','EntityAddChildrenEvent','EntityEndPlayEvent','ButtonClickEvent','UITouchEnterEvent',
              'UITouchExitEvent','UITouchDownEvent','UITouchUpEvent','UITouchBeginDragEvent','SliderValueChangedEvent','TextInputSubmitEvent','TextInputEndEditEvent'}) do _G[key]=key end
            function entity(id,button)
                local e={Id=id,Name=id,Children={ToTable=function(self) return self end},EnabledInHierarchy=true,events={},ButtonComponent=button and {} or nil}
                function e:GetComponent() return nil end
                function e:ConnectEvent(kind,fn) self.events[kind]=fn return fn end
                function e:DisconnectEvent(kind,fn) self.events[kind]=nil end
                return e
            end
            local root=entity('ui',false);local button=entity('Close',true);root.Children={button,ToTable=function(self) return self end}
            _EntityService={GetEntityByPath=function() return root end}
            u:OnUpdate(.01);local handler=button.events.ButtonClickEvent;u:BindTree(root)
            assert(button.events.ButtonClickEvent==handler)
            handler({});a:OnUpdate(.01);assert(lastId()==ruid('UI_CLICK_BACK'))
            local clone=entity('CloneButton',true);root.events.EntityAddChildrenEvent({AddedChildren=clone})
            u:OnUpdate(.01);assert(clone.events.ButtonClickEvent~=nil)
            advance(4);clone.TextInputComponent={Text='before'}
            u:Unbind(clone.Id);u:BindTree(clone)
            clone.events.TextInputEndEditEvent({text='after'});a:OnUpdate(.01);assert(lastId()==ruid('UI_CLICK_PRIMARY'))
            local count=#played;advance(4);clone.events.TextInputEndEditEvent({text='after'});a:OnUpdate(.01);assert(#played==count)
            u:OnEndPlay();assert(next(root.events)==nil and next(clone.events)==nil and next(u.Bound)==nil)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
