"""Audition ownership, async playback and search run against authored mLua."""
import unittest
import game_audio_integration_regression as audio_fixture
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from native_localization_test_support import install_native_localization
from shop_request_ownership_regression import load_authored_handler


class SoundShowcase(unittest.TestCase):
    def setUp(self):
        audio_fixture.GameAudio.setUp(self)
        install_native_localization(self.h)
        self.h.load_class('SoundShowcaseUILogic')
        self.h.load_class('SoundShowcaseCatalogLogic')
        self.h.load_class('SoundVolumeEditorLogic')
        self.h.lua.execute('''
            Environment={IsMakerPlay=function() return true end,IsPublishedPlay=function() return false end}
            Color=setmetatable({white={r=1,g=1,b=1,a=1}},{__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            DataRef=DataRef or function(id) return {DataId=id} end
            _PresentationAssetCatalogLogic=_PresentationAssetCatalogLogic or {}
            _PresentationAssetCatalogLogic.GetRuid=_PresentationAssetCatalogLogic.GetRuid or function(_,key) return key end
            s=_SoundShowcaseUILogic
            s.IsOpen=true
            root={Enable=true,EnabledInHierarchy=true}
            grid={Refresh=function() end}
            function s:Find(path)
                if path=='' then return root end
                return {GridViewComponent=grid,SpriteGUIRendererComponent={},TextGUIRendererComponent={},SliderComponent={},ButtonComponent={}}
            end
            labels={};function s:Label(path,text) labels[path]=text end
            loaded=false;playing=false;plays=0
            s.Speaker={Stop=function() playing=false end,Play=function() playing=true;plays=plays+1 end,
                IsAudioClipLoaded=function() return loaded end,IsPlaying=function() return playing end,
                GetTotalTime=function() return .3 end}
            s.Entries={{key='ADVICE',name='안내 표시',ruid=ruid('ADVICE_SHOW'),volume=.38,category='COMMON',subcategory='UI',source='클릭 원본',bgm=false},
                {key='SKILL_CAST:test',name='화염 스킬',ruid=ruid('FIRE_BURST'),volume=.4,category='SKILL',subcategory='CAST',source='플레임 오브',bgm=false}}
        ''')

    def test_neutral_50_and_shared_ruid_drafts_then_save_apply_to_real_playback(self):
        self.h.lua.execute('''
            e=_SoundVolumeEditorLogic;v=_SoundVolumeCatalogLogic
            s:Filter();assert(s.PreviewVolume==50)
            s:SetSelectedVolume(51);assert(e:GetPercent(s.Filtered[1].ruid)==51)
            assert(v:GetPercent(s.Filtered[1].ruid)==50,'draft must not leak to gameplay')
            s:Play();loaded=true;s:OnUpdate(.01)
            assert(math.abs(s.Speaker.Volume-.38*1.02)<.000001)
            s.Entries[#s.Entries+1]={key='ADVICE_SHARED',name='공유',ruid=ruid('ADVICE_SHOW'),volume=.2,category='COMMON',subcategory='UI',bgm=false}
            s:Filter();s:Select(2);assert(s.PreviewVolume==51)
            s:Select(1);assert(s.PreviewVolume==51 and e:DirtyCount()==1)
            assert(v:Commit({[ruid('ADVICE_SHOW')]=51}))
            s:RenderVolumeControls()
            assert(labels['/VolumeLabel']=='개별 음량 51% · 저장값 51%')
            s:ResetSession();advance(10)
            a:Play('ADVICE_SHOW');a:OnUpdate(.01)
            local cue=_AutoBattlerAdoptionCatalogLogic:GetAudioCue('ADVICE_SHOW')
            assert(math.abs(played[#played].volume-cue.volumeScale*1.02)<.000001)
            assert(a.MasterVolume==1 and a.SFXVolume==1)
        ''')

    def test_save_ack_keeps_newer_draft_and_conflict_never_changes_runtime(self):
        self.h.lua.execute('''
            e=_SoundVolumeEditorLogic;v=_SoundVolumeCatalogLogic
            _TimerService.SetTimerOnce=function(_,fn) timeout=fn;return 999 end
            local key=ruid('ADVICE_SHOW')
            e.Revision=string.rep('a',64)
            e.RequestLocal=function(_,action,payload,ticket) sent={action=action,payload=payload,ticket=ticket} end
            e:SetPercent(key,51);e:Save();assert(e.Busy and sent.action=='SAVE')
            e:SetPercent(key,60)
            local reply={ok=true,schema=1,revision=string.rep('b',64),volumes={[key]=51}}
            _HttpService.JSONDecode=function() return reply end
            e:Respond('{}',sent.ticket)
            assert(not e.Busy and v:GetPercent(key)==51 and e:GetPercent(key)==60 and e:DirtyCount()==1)
            e:Save();reply={ok=false,error='REVISION_CONFLICT'};e:Respond('{}',sent.ticket)
            assert(e.Revision=='' and v:GetPercent(key)==51 and e:GetPercent(key)==60)
            e:Connect();reply={ok=true,schema=1,revision=string.rep('c',64),volumes={[key]=55}}
            e:Respond('{}',sent.ticket);assert(v:GetPercent(key)==55 and e:GetPercent(key)==60)
            e:Save();local oldTicket=sent.ticket;timeout()
            reply={ok=true,schema=1,revision=string.rep('d',64),volumes={[key]=60}}
            e:Respond('{}',oldTicket);assert(v:GetPercent(key)==55 and e:DirtyCount()==1 and not e.Busy)
        ''')

    def test_shared_bgm_mix_survives_bus_changes_route_fades_and_native_ceiling(self):
        self.h.lua.execute('''
            local v=_SoundVolumeCatalogLogic
            b:ApplyState('HOME');local ruid=b.CurrentRuid;local baseline=volume
            assert(v:GetPercent(ruid)==50)
            assert(_SoundVolumeEditorLogic:ApplySavedVolumes({[ruid]=51}));assert(math.abs(volume-baseline*1.02)<.000001)
            b:OnVolumeSettingsChanged(.5,.4,true);assert(math.abs(volume-baseline*1.02*.2)<.000001)
            b:ApplyState('SHOP');advance(.3);advance(.3)
            b:ApplyState('HOME');advance(.3);advance(.3)
            assert(math.abs(volume-baseline*1.02*.2)<.000001)
            assert(_SoundVolumeEditorLogic:ApplySavedVolumes({[ruid]=0}));assert(volume==0)
            assert(_SoundVolumeEditorLogic:ApplySavedVolumes({[ruid]=100}));assert(math.abs(volume-baseline*2*.2)<.000001)
            assert(a:OutputVolume(2)==1)
            Environment.IsPublishedPlay=function() return true end
            assert(not v:Commit({[ruid]=12}))
            _SoundVolumeEditorLogic:Connect();assert(not _SoundVolumeEditorLogic.Busy)
        ''')

    def test_audition_mutes_other_cues_respects_volume_and_restores_home(self):
        self.h.lua.execute('''
            b:ApplyState('HOME');local home=b.CurrentRuid
            b:BeginAudition();a.AuditionActive=true;assert(volume==0 and not a:Play('UI_CLICK_PRIMARY'))
            assert(b:PlayAudition(ruid('ADVICE_SHOW'),.5))
            b:SetAuditionVolume(.4);b:OnVolumeSettingsChanged(.5,.3,true)
            assert(math.abs(volume-.06)<.0001)
            b:StopAudition();assert(volume==0 and b.AuditionActive)
            s:ResetSession();assert(not b.AuditionActive and not a.AuditionActive and b.CurrentRuid==home and volume>0)
            assert(a:Play('MELEE_SWING'))
            b:BeginAudition();local n=#music;b:EndAudition(false)
            assert(#music==n and volume==0,'teardown must not restart home music')
        ''')

    def test_cancel_pending_load_then_replay_and_live_sfx_volume(self):
        self.h.lua.execute('''
            b:BeginAudition();s:Filter();s:Play();assert(s.State=='LOADING' and plays==0)
            s:Stop();loaded=true;s:OnUpdate(.1);assert(plays==0)
            s.Repeat=true;s:Play();s:OnUpdate(.01)
            assert(s.State=='PLAYING' and playing and s.Speaker.Loop and plays==1)
            a.MasterVolume=.5;a.SFXVolume=.25;s:SetSelectedVolume(25);s:OnUpdate(.2)
            assert(math.abs(s.Speaker.Volume-.02375)<.0001)
            a.MasterVolume=0;s:OnUpdate(.1);assert(s.Speaker.Volume==0)
            s:ResetSession();assert(not s.IsOpen and not root.Enable and not playing and not b.AuditionActive)
        ''')

    def test_category_literal_search_empty_result_and_selection_wrap(self):
        self.h.lua.execute('''
            s:Filter();assert(#s.Filtered==1 and s.Filtered[1].key=='ADVICE')
            s.Category='SKILL';s.Query='cast:test';s:Filter();assert(#s.Filtered==1)
            s:Select(2);assert(s.Selected==1)
            s.Query='[';s:Filter();assert(#s.Filtered==0 and s.Selected==0)
            s:Play();assert(s.State=='STOPPED' and plays==0)
            s.Query='화염';s:Filter();assert(#s.Filtered==1)
        ''')

    def test_subfilters_compose_with_search_cancel_loading_and_reset_on_tab_change(self):
        self.h.lua.execute('''
            s.Entries[#s.Entries+1]={key='SKILL_HIT:test',name='화염 적중',ruid=ruid('FIRE_BURST'),
                volume=.4,category='SKILL',subcategory='HIT',source='플레임 오브',bgm=false}
            s.Category='SKILL';s.Subcategory='CAST';s.Query='플레임';s:Filter()
            assert(#s.Filtered==1 and s.Filtered[1].key=='SKILL_CAST:test')
            s:Play();assert(s.State=='LOADING')
            s.Subcategory='HIT';s:Filter();loaded=true;s:OnUpdate(.1)
            assert(plays==0 and s.State=='STOPPED' and s.Filtered[1].key=='SKILL_HIT:test')
            s.Category='COMMON';s.Query='';s:Filter()
            assert(s.Subcategory=='ALL' and #s.Filtered==1)
            s.Subcategory='COMBAT';s:Filter();assert(#s.Filtered==0 and s.Selected==0)
        ''')

    def test_catalog_keeps_all_common_sfx_in_visible_purpose_groups(self):
        skill_keys = self.h.lua.execute('''
            _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id) return id end,
                EnsureLoaded=function() return false end}
            local entries=_SoundShowcaseCatalogLogic:Build()
            local allowed={UI=true,COMBAT=true,MAGIC=true,STATUS=true,REWARD=true,RECRUIT_PREVIEW=true,MINING_PREVIEW=true}
            local counts={};local n=0;local skills=0;local skillKeys={}
            for _,entry in ipairs(entries) do
                assert(entry.source~='' and entry.source~=nil)
                if entry.category=='COMMON' then
                    assert(allowed[entry.subcategory],entry.key)
                    counts[entry.subcategory]=(counts[entry.subcategory] or 0)+1;n=n+1
                elseif entry.category=='SKILL' then
                    assert(entry.subcategory=='CAST' or entry.subcategory=='HIT' or entry.subcategory=='PROC')
                    assert(not skillKeys[entry.key],entry.key)
                    skillKeys[entry.key]=true
                    skills=skills+1
                end
            end
            assert(n==106 and skills==717)
            for _,filter in ipairs(_SoundShowcaseCatalogLogic:Filters('COMMON')) do
                assert(filter.key~='AMBIENT')
            end
            for key in pairs(allowed) do assert(counts[key]>0) end
            return skillKeys
        ''')
        ids = [row['skillId'] for row in audio_fixture.rows('MonsterSkillData')]
        ids += [row['stageSkillId'] for row in audio_fixture.rows('UniqueSkillEvolutionData')]
        self.assertEqual(len(ids), 239)
        self.assertEqual(len(set(ids)), 239)
        expected = {f'SKILL_{phase}:{skill}' for skill in ids for phase in ('CAST', 'HIT', 'PROC')}
        self.assertEqual(set(skill_keys.keys()), expected)

    def test_recruitment_candidates_are_numbered_searchable_and_audition_only(self):
        self.h.lua.execute('''
            _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id) return id end,
                EnsureLoaded=function() return false end,GetRuid=function(_,key) return key end}
            s.Entries=_SoundShowcaseCatalogLogic:Build()
            s.Category='COMMON';s.Subcategory='RECRUIT_PREVIEW';s.Query='';s:Filter()
            assert(#s.FilterOptions==8 and s.FilterOptions[7].label=='영입')
            assert(#s.Filtered==10 and s.Selected==1)
            local seen={}
            for i,entry in ipairs(s.Filtered) do
                local number=string.format('%02d',i)
                assert(entry.key=='RECRUIT_PREVIEW_'..number)
                assert(string.sub(entry.name,1,2)==number and not string.find(entry.name,'ui.sound.',1,true))
                assert(not entry.bgm and not seen[entry.ruid] and entry.volume==.55)
                seen[entry.ruid]=true
            end
            s:Select(11);assert(s.Selected==1)
            s:Select(0);assert(s.Selected==10)
            s:Play();assert(s.State=='LOADING' and plays==0)
            loaded=true;s:OnUpdate(.01);assert(playing and plays==1)
            s.Query='폭죽';s:Filter();assert(#s.Filtered==3 and not playing)
            s.Query='09';s:Filter();assert(#s.Filtered==1 and s.Filtered[1].key=='RECRUIT_PREVIEW_09')
            s.Category='SKILL';s:Filter();assert(s.Subcategory=='ALL')
        ''')

    def test_minigame_tab_lists_lock_arrow_then_pickaxe_candidates(self):
        self.h.lua.execute('''
            _PresentationAssetCatalogLogic={GetSkillDisplayName=function(_,id) return id end,
                EnsureLoaded=function() return false end,GetRuid=function(_,key) return key end}
            s.Entries=_SoundShowcaseCatalogLogic:Build()
            s.Category='COMMON';s.Subcategory='MINING_PREVIEW';s.Query='';s:Filter()
            -- 2026-10-16: the tab (곡괭이 -> 미니게임) lists 30 lock/chest/success/fail/arrow candidates, then the 10 pickaxe ones.
            assert(#s.FilterOptions==8 and s.FilterOptions[8].label=='미니게임')
            assert(#s.Filtered==40 and s.Selected==1)
            local seen={}
            for i,entry in ipairs(s.Filtered) do
                local number=string.format('%02d',i<=30 and i or i-30)
                assert(entry.key==(i<=30 and 'MINIGAME_SOUND_PREVIEW_' or 'MINING_PICKAXE_PREVIEW_')..number)
                assert(string.sub(entry.name,1,2)==number and not string.find(entry.name,'ui.sound.',1,true))
                assert(not entry.bgm and not seen[entry.ruid] and entry.volume==.55)
                seen[entry.ruid]=true
            end
            s.Query='광석 파괴';s:Filter();assert(#s.Filtered==3)
            s.Query='01';s:Filter();assert(#s.Filtered==2 and s.Filtered[1].key=='MINIGAME_SOUND_PREVIEW_01')
            s.Query='화살 발사';s:Filter();assert(#s.Filtered==5)
            s.Query='자물쇠 찰칵';s:Filter();assert(#s.Filtered==5 and s.Filtered[1].key=='MINIGAME_SOUND_PREVIEW_01')
        ''')

    def test_language_refresh_preserves_audio_and_selection_state(self):
        load_authored_handler(self.h, 'SoundShowcaseUILogic', 'OnLocalizationChanged')
        self.h.lua.execute('''
            s.Filtered={s.Entries[1]};s.Selected=1;s.Query='advice';s.State='PLAYING';s.Age=3
            s.Repeat=true;s:SetSelectedVolume(25);playing=true
            local original=s.Entries
            _SoundShowcaseCatalogLogic.Build=function() return original end
            s:OnLocalizationChanged({Topic='LOCALIZATION',Action='LOCALE_CHANGED'})
            assert(s.State=='PLAYING' and playing and plays==0 and s.Age==3)
            assert(s.Selected==1 and s.Query=='advice' and s.Repeat and s.PreviewVolume==25)
            assert(labels['/Count']=='1개의 사운드 · 목록에서 선택 후 재생')
        ''')

    def test_loading_timeout_and_recycled_row_selects_current_item(self):
        self.h.lua.execute('''
            b:BeginAudition();s:Filter();s:Play();s:OnUpdate(11)
            assert(s.State=='STOPPED' and plays==0)
            ButtonClickEvent='click'
            local row={Id='row',TextGUIRendererComponent={},SpriteGUIRendererComponent={},
                ConnectEvent=function(self,event,callback) self.callback=callback;return callback end}
            s.Filtered=s.Entries;s:RenderRow(1,row);local callback=row.callback
            s:RenderRow(2,row);assert(row.callback==callback)
            callback({});assert(s.Selected==2)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
