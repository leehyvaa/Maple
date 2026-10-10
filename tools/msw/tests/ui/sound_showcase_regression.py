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
        self.h.lua.execute('''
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
                return {GridViewComponent=grid,SpriteGUIRendererComponent={},TextGUIRendererComponent={}}
            end
            labels={};function s:Label(path,text) labels[path]=text end
            loaded=false;playing=false;plays=0
            s.Speaker={Stop=function() playing=false end,Play=function() playing=true;plays=plays+1 end,
                IsAudioClipLoaded=function() return loaded end,IsPlaying=function() return playing end,
                GetTotalTime=function() return .3 end}
            s.Entries={{key='ADVICE',name='안내 표시',ruid=ruid('ADVICE_SHOW'),volume=.38,category='COMMON',subcategory='UI',source='클릭 원본',bgm=false},
                {key='SKILL_CAST:test',name='화염 스킬',ruid=ruid('FIRE_BURST'),volume=.4,category='SKILL',subcategory='CAST',source='플레임 오브',bgm=false}}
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
            a.MasterVolume=.5;a.SFXVolume=.25;s.PreviewVolume=.5;s:OnUpdate(.2)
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
            local allowed={UI=true,COMBAT=true,MAGIC=true,STATUS=true,REWARD=true,RECRUIT_PREVIEW=true}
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
            assert(n==60 and skills==717)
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
            assert(#s.FilterOptions==7 and s.FilterOptions[7].label=='영입')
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

    def test_language_refresh_preserves_audio_and_selection_state(self):
        load_authored_handler(self.h, 'SoundShowcaseUILogic', 'OnLocalizationChanged')
        self.h.lua.execute('''
            s.Filtered={s.Entries[1]};s.Selected=1;s.Query='advice';s.State='PLAYING';s.Age=3
            s.Repeat=true;s.PreviewVolume=.5;playing=true
            local original=s.Entries
            _SoundShowcaseCatalogLogic.Build=function() return original end
            s:OnLocalizationChanged({Topic='LOCALIZATION',Action='LOCALE_CHANGED'})
            assert(s.State=='PLAYING' and playing and plays==0 and s.Age==3)
            assert(s.Selected==1 and s.Query=='advice' and s.Repeat and s.PreviewVolume==.5)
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
