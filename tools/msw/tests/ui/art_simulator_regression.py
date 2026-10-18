"""Exercise authored preset transforms and asynchronous editor ownership with native ports doubled."""
import csv
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class ArtSimulator(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
        ''')
        for name in ('CombatVisualPresetCatalogLogic', 'CombatVisualPresetLogic', 'SkillShowcaseArtEditorLogic', 'SkillShowcaseSceneLogic', 'DamageNumberPresenterLogic'):
            self.h.load_class(name)
        self.h.lua.execute('''
            c=_CombatVisualPresetCatalogLogic;p=_CombatVisualPresetLogic;e=_SkillShowcaseArtEditorLogic
            -- The shared monster base rate (UIPresentationRuleData) is held at 1 so species presets read directly.
            MONSTER_BASE=1
            local priorRules=_UIPresentationRuleCatalogLogic
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,k)
                if k=='COMBAT_MONSTER_CLIP_BASE_RATE' then return MONSTER_BASE end
                return priorRules~=nil and priorRules:GetNumber(k) or nil end}
            c.Presets={};c.Scene={};c.Draft={};c.PreviewActive=true
            Environment={IsMakerPlay=function() return true end,IsPublishedPlay=function() return false end}
            function preset(x,y,sx,sy,r) return {x=x,y=y,scaleX=sx,scaleY=sy,rotation=r} end
            function entity(id)
                return {Id=id,UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=Vector2(100,100),Pivot=Vector2(.5,0),UIScale=Vector3(1,1,1),UIRotation=Vector3(0,0,0)},
                    GetChildByName=function(self,k) return self[k] end}
            end
        ''')

    def runlua(self, source):
        self.h.lua.execute(source)

    def test_maker_draft_is_not_a_published_or_closed_editor_override(self):
        self.runlua('''
            c.Presets['ACTOR:mon_slime']=preset(1,2,2,2,0)
            c.Draft['ACTOR:mon_slime']=preset(9,9,3,3,0)
            assert(c:Get('ACTOR:mon_slime').scaleX==3)
            Environment.IsPublishedPlay=function() return true end
            assert(c:Get('ACTOR:mon_slime').scaleX==2)
            Environment.IsPublishedPlay=function() return false end;c.PreviewActive=false
            assert(c:Get('ACTOR:mon_slime').x==1)
            local result=c:Get('ACTOR:mon_slime');result.x=500
            assert(c:Get('ACTOR:mon_slime').x==1)
        ''')

    def test_rapid_monster_arrows_keep_every_selection_but_refresh_once(self):
        self.runlua('''
            e.Opened=true;e.Scene={monsterId='a',selectedTarget=1,positions={{monsterId='a'}}}
            e.Catalog={monsterIds={'a','b','c'}}
            local stops,refreshes,painted=0,0,''
            e.View={Stop=function() stops=stops+1 end,Refresh=function(scene)
                refreshes=refreshes+1;painted=scene.positions[1].monsterId end}
            e.Status=function() end;e.Render=function() end
            for i=1,100 do e:Cycle('monsterId',1);e:Update(.01) end
            assert(e.Scene.monsterId=='b' and stops==1 and refreshes==0 and e.EditVersion==100)
            e:Update(.2);assert(refreshes==1 and painted=='b')
            e:Cycle('monsterId',-1);e:FlushSceneRefresh()
            assert(refreshes==2 and painted=='a')
            e:Update(.2);assert(refreshes==2)
        ''')

    def editor_fields(self):
        self.runlua('''
            e.Opened=true;e.Scene={weaponId='UNARMED',monsterId='mon_slime',attackSpeed=1,selectedTarget=1,
                positions={{x=200,y=0,monsterId='mon_slime'}}}
            e.Catalog={weapons={},monsters={}};e.Choice=1;e.Choices={{key='ACTOR:mon_slime',label='monster'}}
            e.BuildChoices=function() end;e.Label=function() end
            inputNodes={}
            for _,field in ipairs({'x','y','scaleX','scaleY','rotation','playRate'}) do
                inputNodes['/Preset/'..field..'/Value']={TextGUIRendererInputComponent={Text=(field=='playRate' or string.sub(field,1,5)=='scale') and '1' or '0'}}
            end
            inputNodes['/Preset/playRate']={Enable=true}
            inputNodes['/Scene/Speed']={TextGUIRendererInputComponent={Text='1'}}
            e.Find=function(_,path) return inputNodes[path] end
        ''')

    def test_focused_numbers_survive_a_refresh_and_typing_versions_a_pending_save(self):
        self.editor_fields()
        self.runlua('''
            local input=inputNodes['/Preset/x/Value']
            local events={};TextInputEndEditEvent='end';TextInputValueChangeEvent='change'
            input.ConnectEvent=function(_,kind,callback) events[kind]=callback;return callback end
            e:Render()
            e:BindInput('/Preset/x/Value',function(text) e:SetValue('x',text) end)
            input.TextGUIRendererInputComponent.IsFocused=true
            input.TextGUIRendererInputComponent.Text='27.'
            e:Render()
            assert(input.TextGUIRendererInputComponent.Text=='27.','render erased a focused number')
            events.change({text='27.'})
            assert(e.Dirty and e.EditVersion==1,'typing did not protect against a late save acknowledgement')
        ''')

    def test_animation_rate_edit_keeps_each_monster_and_inflight_draft_independent(self):
        self.editor_fields()
        self.runlua('''
            e.View={Stop=function() end,Refresh=function() end,Preview=function() end}
            e:Render()
            e:SetValue('playRate','0.65')
            assert(c:GetMonsterPlayRate('mon_slime')==.65 and c:GetMonsterPlayRate('mon_orange_mushroom')==1)
            assert(e.Scene.attackSpeed==1 and e.DirtyKeys['ACTOR:mon_slime'])
            local saved=_HttpService:JSONDecode(e:SavePayload())
            assert(saved.presets['ACTOR:mon_slime'].playRate==.65 and saved.scene.attackSpeed==1)
            e.Ticket=4;e.Pending='SAVE';e.RequestVersion=e.EditVersion
            inputNodes['/Preset/playRate/Value'].TextGUIRendererInputComponent.Text='0.85'
            assert(e:FlushInputs())
            e:Receive(_HttpService:JSONEncode({ok=true,revision='saved',scene=e.Scene,presets={
                ['ACTOR:mon_slime']=saved.presets['ACTOR:mon_slime']}}),4)
            assert(e.Dirty and c:GetMonsterPlayRate('mon_slime')==.85)
            c.PreviewActive=false
            assert(c:GetMonsterPlayRate('mon_slime')==.65,'unsaved preview escaped into game playback')
            c.PreviewActive=true
            e:Revert()
            assert(c:GetMonsterPlayRate('mon_slime')==.65 and not e.Dirty)
        ''')

    def test_animation_rate_invalid_text_and_hidden_fields_cannot_change_another_scope(self):
        self.editor_fields()
        self.runlua('''
            e.View={Stop=function() end,Refresh=function() end,Preview=function() end}
            e:Render()
            e:SetValue('playRate','0.5')
            for _,text in ipairs({'-', '', 'nan', '0', '-1', '0.09', '5.01'}) do
                e:SetValue('playRate',text)
                assert(e.Invalid.playRate and c:GetMonsterPlayRate('mon_slime')==.5)
                inputNodes['/Preset/playRate/Value'].TextGUIRendererInputComponent.Text=text
                assert(not e:FlushInputs())
            end
            e:SetValue('playRate','1.25')
            assert(e:FlushInputs() and c:GetMonsterPlayRate('mon_slime')==1.25)
            e.Choices={{key='HUD:mon_slime:HP',label='hp'}};e:Render()
            assert(not inputNodes['/Preset/playRate'].Enable)
            inputNodes['/Preset/playRate/Value'].TextGUIRendererInputComponent.Text='broken hidden input'
            e:SetValue('playRate','4')
            assert(e:FlushInputs() and c:GetMonsterPlayRate('mon_slime')==1.25)
            assert(c:Get('HUD:mon_slime:HP').playRate==nil)
        ''')

    def test_shared_animation_playback_uses_base_once_and_preserves_pause_and_cadence(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMotionPlaybackRate','MonsterClipRate','UpdateMotion'})
        self.runlua('''
            local fx=_PlacementCombatEffectsPresenterLogic
            fx.ApplyMonsterImageOffset=function() end
            fx.ReleaseBasicMotion=function() end
            local restored=0
            fx.RestoreLocomotion=function() restored=restored+1 end
            c.Presets['ACTOR:mon_slime']=preset(3,4,1.6,1.6,0);c.Presets['ACTOR:mon_slime'].playRate=.5
            c.Draft['ACTOR:mon_slime']=preset(3,4,1.6,1.6,0);c.Draft['ACTOR:mon_slime'].playRate=.8
            c.PreviewActive=false
            local sprite={}
            local record={entity={SpriteGUIRendererComponent=sprite},monsterId='mon_slime',hp=100}
            fx:ApplyMotionPlaybackRate(record,1,1);assert(sprite.PlayRate==.5)
            record.motionKind='ATTACK';record.motionPlayRate=2
            fx:ApplyMotionPlaybackRate(record,3,1.5);assert(sprite.PlayRate==3)
            fx:ApplyMotionPlaybackRate(record,0,0);assert(sprite.PlayRate==0)
            record.dead=true;fx:ApplyMotionPlaybackRate(record,3,1.5);assert(sprite.PlayRate==.75)
            record.dead=false;record.motionKind=nil
            c.PreviewActive=true;fx:ApplyMotionPlaybackRate(record,1,1);assert(sprite.PlayRate==.8)
            Environment.IsPublishedPlay=function() return true end
            fx:ApplyMotionPlaybackRate(record,1,1);assert(sprite.PlayRate==.5)
            local other={entity={SpriteGUIRendererComponent={}},monsterId='mon_orange_mushroom',hp=100}
            fx:ApplyMotionPlaybackRate(other,1,1);assert(other.entity.SpriteGUIRendererComponent.PlayRate==1)
            -- A slow native one-shot must not hit the old wall-clock timeout before finishing.
            _CombatReplayDirectorLogic={IsPaused=false};record.motionKind='ATTACK';record.motionPlayRate=1
            record.motionOneShot=true;record.motionElapsed=0
            fx:UpdateMotion('m',record,3.1)
            assert(record.motionKind=='ATTACK' and math.abs(record.motionElapsed-1.55)<.0001 and restored==0)
            record.motionFinished=true;fx:UpdateMotion('m',record,.01)
            assert(record.motionKind==nil and restored==1)
            assert(c:Get('ACTOR:mon_slime').scaleX==1.6)
        ''')

    def test_authored_monster_rates_follow_calibration_without_freezing_design_choices(self):
        root = Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs'
        with (root / 'CombatVisualPresetData.csv').open(encoding='utf-8-sig', newline='') as source:
            data = list(csv.DictReader(source))
        rows = self.h.lua.table_from(data, recursive=True)
        self.h.lua.globals().preset_rows = rows
        self.runlua('''
            c.Presets=nil;c.Draft=nil;c.PreviewActive=false
            _DataService={GetTable=function(_,name)
                assert(name=='CombatVisualPresetData')
                return {GetRowCount=function() return #preset_rows end,
                    GetCell=function(_,row,column) return preset_rows[row][column] end}
            end}
            c:EnsureLoaded()
        ''')
        authored = {row['presetKey']: json.loads(row['payloadJson']) for row in data}
        catalog = self.h.lua.globals().c
        for key, value in authored.items():
            if key != 'EDITOR:SCENE':
                loaded = catalog.Get(catalog, key)
                for field, expected in value.items():
                    self.assertEqual(loaded[field], expected, (key, field))
        with (root / 'MonsterVisualData.csv').open(encoding='utf-8-sig', newline='') as source:
            for row in csv.DictReader(source):
                monster = row['monsterId']
                expected = authored.get('ACTOR:' + monster, {}).get('playRate', 1)
                self.assertEqual(catalog.GetMonsterPlayRate(catalog, monster), expected, monster)

    def test_legacy_and_animation_rows_round_trip_without_sharing_mutable_drafts(self):
        self.editor_fields()
        self.runlua('''
            c.Presets={['ACTOR:mon_slime']=preset(17,-13,1.2,.8,40),
                ['ACTOR:mon_orange_mushroom']=preset(-8,6,.9,1.4,-17),
                ['HUD:mon_slime:HP']=preset(0,28,1.5,1,0)}
            c.Presets['ACTOR:mon_orange_mushroom'].playRate=.35
            c.Draft=c:CopyPresets()
            -- Merely displaying an old row must not add an optional field to its saved shape.
            local displayed=c:Get('ACTOR:mon_slime')
            assert(displayed.playRate==1 and c.Draft['ACTOR:mon_slime'].playRate==nil)
            displayed.x=777;displayed.playRate=5
            assert(c:Get('ACTOR:mon_slime').x==17 and c:GetMonsterPlayRate('mon_slime')==1)
            local payload=_HttpService:JSONDecode(e:SavePayload())
            for key,value in pairs(c.Presets) do
                for field,expected in pairs(value) do assert(payload.presets[key][field]==expected) end
            end
            assert(payload.presets['ACTOR:mon_slime'].playRate==nil)
            assert(payload.presets['HUD:mon_slime:HP'].playRate==nil)
            c:Commit(payload.presets,payload.scene)
            c.Draft['ACTOR:mon_orange_mushroom'].playRate=2
            c.Draft['ACTOR:mon_slime'].scaleX=3
            assert(c.Presets['ACTOR:mon_orange_mushroom'].playRate==.35)
            assert(c.Presets['ACTOR:mon_slime'].scaleX==1.2)
        ''')

    def test_shared_monster_base_rate_multiplies_every_species_preset(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMotionPlaybackRate','MonsterClipRate'})
        self.runlua('''
            local fx=_PlacementCombatEffectsPresenterLogic
            fx.ApplyMonsterImageOffset=function() end
            c.PreviewActive=false
            c.Presets['ACTOR:mon_slime']=preset(0,0,1,1,0);c.Presets['ACTOR:mon_slime'].playRate=.6
            MONSTER_BASE=.5
            local slime={entity={SpriteGUIRendererComponent={}},monsterId='mon_slime',hp=10}
            local other={entity={SpriteGUIRendererComponent={}},monsterId='mon_orange_mushroom',hp=10}
            fx:ApplyMotionPlaybackRate(slime,1,1);fx:ApplyMotionPlaybackRate(other,2,2)
            assert(math.abs(slime.entity.SpriteGUIRendererComponent.PlayRate-.3)<1e-9)
            assert(other.entity.SpriteGUIRendererComponent.PlayRate==1,'replay speed still multiplies the halved clip')
        ''')

    def test_stationary_scene_applies_rate_edits_to_same_species_on_next_frame(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMotionPlaybackRate','MonsterClipRate'})
        self.runlua('''
            local fx=_PlacementCombatEffectsPresenterLogic
            fx.ApplyMonsterImageOffset=function() end
            fx.UpdateMotion=function() end;fx.TrimPreviewImageResources=function() end
            fx.UpdateImpacts=function() end;fx.UpdateMonsterPoses=function() end
            local s=_SkillShowcaseSceneLogic
            s.Actor={};s.Settings={monsterAttacks=false};s.Layout=function() end
            local function monster(id) return {entity={SpriteGUIRendererComponent={}},monsterId=id,hp=100} end
            s.Units={a=monster('mon_slime'),b=monster('mon_slime'),c=monster('mon_orange_mushroom')}
            c.Draft['ACTOR:mon_slime']=preset(0,0,1,1,0);c.Draft['ACTOR:mon_slime'].playRate=.7
            s:Update(.016)
            assert(s.Units.a.entity.SpriteGUIRendererComponent.PlayRate==.7)
            assert(s.Units.b.entity.SpriteGUIRendererComponent.PlayRate==.7)
            assert(s.Units.c.entity.SpriteGUIRendererComponent.PlayRate==1)
            c.Draft['ACTOR:mon_slime'].playRate=1.3
            s:Update(.016)
            assert(s.Units.a.entity.SpriteGUIRendererComponent.PlayRate==1.3)
        ''')

    def test_preparation_uses_saved_monster_speed_without_running_the_replay_clock(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'PreparePlacement', 'Spawn'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMotionPlaybackRate', 'MonsterClipRate'})
        self.runlua('''
            local board,fx=_PlacementCombatPresenterLogic,_PlacementCombatEffectsPresenterLogic
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            PreserveSpriteType={None='None',AspectOnly='AspectOnly'}
            MapleAvatarBodyActionState={Stand='Stand'}
            _CombatReplayDirectorLogic={IsPaused=true,Speed=3}
            Environment.IsPublishedPlay=function() return true end
            c.Presets['ACTOR:mon_slime']=preset(0,0,1,1,0);c.Presets['ACTOR:mon_slime'].playRate=.65
            c.Draft['ACTOR:mon_slime']=preset(0,0,1,1,0);c.Draft['ACTOR:mon_slime'].playRate=4
            local function actor(id)
                local node=entity(id)
                node.SpriteGUIRendererComponent={PlayRate=1}
                node.AvatarGUIRendererComponent={PlayRate=1}
                return node
            end
            local nodes={};local hero=actor('hero')
            board.Find=function(_,path)
                if not string.match(path,'^/GridSurface/EnemySlime%d+$') then return nil end
                nodes[path]=nodes[path] or actor(path)
                return nodes[path]
            end
            board.Render=function() end;board.RefreshStartButton=function() end
            board.BeginWithCompletion=function()
                board.Units={};board.Active=true;board.Preparing=false
                board.PartyCount=0;board.MonsterCount=0
            end
            local context={SetScreen=function() end,SetCombatPresentation=function() end,
                SetCombatPresentationKind=function() end,GetBattlePanel=function() return {} end,
                GetPlacementAvatar=function() return hero end,SetPlacementCell=function() end,
                SetSelectedPlacementUnit=function() end,RefreshPlacementBoard=function() end}
            board.GetContext=function() return context end
            fx.ResetSkillEffect=function() end;fx.MonsterState=function() end;fx.ApplyMonsterImageOffset=function() end
            _PartyStatusHudSinkLogic={RegisterLiveAnalysisMember=function() end}
            _PlacementCombatManaLogic={MaxMp=3}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            _PresentationAssetCatalogLogic={GetMonsterVisual=function() return {} end}
            _CombatInspectionPresenterLogic={Spawn=function() end}
            _FeatureIntroCardLogic={RaiseTrigger=function() end}
            local preview={preparation=true,cues={
                {type='SPAWN',team='PARTY',unitId='hero',cell=1,maxHp=100},
                {type='SPAWN',team='MONSTER',unitId='first',monsterId='mon_slime',cell=5,maxHp=100},
                {type='SPAWN',team='MONSTER',unitId='second',monsterId='mon_slime',cell=6,maxHp=100},
                {type='SPAWN',team='MONSTER',unitId='third',monsterId='mon_orange_mushroom',cell=7,maxHp=100}}}
            board:PreparePlacement('default',preview)
            assert(board.Preparing and not board.Active,'preparation must not start replay updates')
            assert(board.Units.first.entity.SpriteGUIRendererComponent.PlayRate==.65,'saved speed missing before battle start')
            assert(board.Units.second.entity.SpriteGUIRendererComponent.PlayRate==.65)
            assert(board.Units.third.entity.SpriteGUIRendererComponent.PlayRate==1)
            assert(hero.AvatarGUIRendererComponent.PlayRate==1)
            assert(_CombatReplayDirectorLogic.IsPaused and _CombatReplayDirectorLogic.Speed==3)
            -- Reused actors take the next encounter's species, not the previous actor's rate.
            preview.cues[2].monsterId='mon_orange_mushroom'
            board:PreparePlacement('default',preview)
            assert(board.Units.first.entity.SpriteGUIRendererComponent.PlayRate==1)
            assert(board.Units.second.entity.SpriteGUIRendererComponent.PlayRate==.65)
        ''')

    def test_focused_increment_and_reset_buttons_survive_the_next_save(self):
        self.editor_fields()
        self.runlua('''
            e.View={Stop=function() end,Refresh=function() end,Preview=function() end}
            e:Render()
            local find=e.Find;local clicks={}
            e.Find=function(self,path)
                local node=find(self,path) or {};node.path=path
                node.ConnectEvent=function() return {} end
                return node
            end
            _UIScreenStateLogic={BindClick=function(_,list,node,callback) clicks[node.path]=callback end}
            e.BindPicker=function() end;e:Bind()
            local x=inputNodes['/Preset/x/Value'].TextGUIRendererInputComponent
            x.IsFocused=true;x.Text='12'
            clicks['/Preset/x/Up']()
            assert(c:Get('ACTOR:mon_slime').x==13 and tonumber(x.Text)==13)
            assert(e:FlushInputs() and c:Get('ACTOR:mon_slime').x==13)
            x.Text='99';clicks['/Preset/Reset']()
            assert(tonumber(x.Text)==0 and e:FlushInputs() and c.Draft['ACTOR:mon_slime']==nil)
            local speed=inputNodes['/Scene/Speed'].TextGUIRendererInputComponent
            speed.IsFocused=true;speed.Text='2'
            clicks['/Scene/SpeedUp']()
            assert(e.Scene.attackSpeed==2.1 and tonumber(speed.Text)==2.1)
            assert(e:FlushInputs() and e.Scene.attackSpeed==2.1)
            local rate=inputNodes['/Preset/playRate/Value'].TextGUIRendererInputComponent
            rate.IsFocused=true;rate.Text='.65';clicks['/Preset/playRate/Up']()
            assert(tonumber(rate.Text)==.7 and c:GetMonsterPlayRate('mon_slime')==.7)
            rate.Text='.15';clicks['/Preset/playRate/Down']()
            assert(tonumber(rate.Text)==.1 and e:FlushInputs() and c:GetMonsterPlayRate('mon_slime')==.1)
            rate.Text='4.95';clicks['/Preset/playRate/Up']()
            assert(tonumber(rate.Text)==5 and e:FlushInputs() and c:GetMonsterPlayRate('mon_slime')==5)
            clicks['/Preset/playRate/Up']()
            assert(e.Invalid.playRate and c:GetMonsterPlayRate('mon_slime')==5)
            rate.Text='-';clicks['/Preset/Reset']()
            assert(tonumber(rate.Text)==1 and e:FlushInputs() and c.Draft['ACTOR:mon_slime']==nil)
        ''')

    def test_monster_switch_commits_old_owner_and_rejects_incomplete_numbers(self):
        self.runlua('originalChoices=e.BuildChoices')
        self.editor_fields()
        self.runlua('''
            e.BuildChoices=originalChoices
            e.Catalog={weapons={},monsters={},monsterIds={'mon_slime','mon_orange_mushroom'}}
            _PresentationAssetCatalogLogic={GetRuid=function() return '' end}
            e.View={Stop=function() end,Refresh=function() end,GetEntry=function() return nil end}
            e:Render()
            local input=inputNodes['/Preset/x/Value'];local events={}
            TextInputEndEditEvent='end';TextInputValueChangeEvent='change'
            input.ConnectEvent=function(_,kind,callback) events[kind]=callback;return callback end
            e:BindInput('/Preset/x/Value',function(text) e:SetValue('x',text) end)
            input.TextGUIRendererInputComponent.IsFocused=true
            input.TextGUIRendererInputComponent.Text='-'
            e:Cycle('monsterId',1);e:SelectPreset(2)
            assert(e.Scene.monsterId=='mon_slime' and e.Choice==1)
            assert(input.TextGUIRendererInputComponent.Text=='-')
            input.TextGUIRendererInputComponent.Text='27'
            e:Cycle('monsterId',1);events['end']({text='27'})
            assert(c:Get('ACTOR:mon_slime').x==27 and c:Get('ACTOR:mon_orange_mushroom').x==0)
            assert(e.Scene.monsterId=='mon_orange_mushroom')
        ''')

    def test_closing_commits_caret_text_without_reopening_the_released_scene(self):
        self.editor_fields()
        self.runlua('''
            e:Render()
            inputNodes['/Preset/x/Value'].TextGUIRendererInputComponent.Text='52'
            e.View={Refresh=function() error('close reopened the scene') end}
            e.PickFind=function() return nil end
            _SkillShowcasePresetBridgeLogic={Install=function() end}
            e:Close()
            assert(c.Draft['ACTOR:mon_slime'].x==52 and e.Dirty and not e.Opened)
            assert(not c.PreviewActive)
        ''')

    def test_merged_saved_corrections_refresh_the_visible_scene(self):
        self.runlua('''
            e.Opened=true;e.Ticket=7;e.Pending='LOAD';e.Dirty=true;e.RequestVersion=1;e.EditVersion=2
            e.Scene={skillId='local'};e.DirtyKeys={['ACTOR:mon_slime']=true}
            c.Draft['ACTOR:mon_slime']=preset(19,0,1,1,0)
            local painted=nil
            e.View={Refresh=function(scene,catalog) painted=c:Get('HUD:CHARACTER:HP').x end}
            _HttpService={JSONDecode=function() return {ok=true,revision='new',scene={skillId='saved'},presets={
                ['ACTOR:mon_slime']=preset(3,0,1,1,0),['HUD:CHARACTER:HP']=preset(44,0,1,1,0)}} end}
            e.Copy=function(_,value) return value end;e.Status=function() end;e.Render=function() end
            e:Receive('response',7)
            assert(painted==44 and c.Draft['ACTOR:mon_slime'].x==19 and e.Scene.skillId=='local','merged values were not painted')
        ''')

    def test_rotated_monster_is_picked_in_its_actual_local_rectangle(self):
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            local first,second=entity('first'),entity('rotated')
            first.UITransformComponent.anchoredPosition=Vector2(-200,-60)
            second.UITransformComponent.anchoredPosition=Vector2(200,-60)
            second.UITransformComponent.RectSize=Vector2(88,148)
            second.UITransformComponent.UIRotation=Vector3(0,0,90)
            local stage=entity('stage');local picked=nil
            s.Actor={};s.Settings={selectedTarget=1,positions={{x=-200,y=0},{x=200,y=0}}}
            s.Targets={{entity=first},{entity=second}}
            s.Find=function() return stage end;s.DragTo=function() end
            s.View={Stop=function() end,SelectTarget=function(record) picked=record.entity.Id end}
            _UILogic={ScreenToLocalUIPosition=function(_,point,transform)
                if transform==stage.UITransformComponent then return Vector2(100,-60) end
                if transform==second.UITransformComponent then return Vector2(0,100) end
                return Vector2(1000,1000)
            end}
            s:BeginDrag(-1,Vector2(500,500))
            assert(picked=='rotated' and s.Settings.selectedTarget==2,'rotated sprite picked the wrong actor')
        ''')

    def test_closing_during_a_yielding_weapon_read_cancels_the_old_configuration(self):
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            local actor=entity('hero');actor.CostumeManagerComponent={}
            s.Actor={entity=actor};s.Root={};s.Targets={}
            s.Stop=function() end;s.ReleaseActor=function() end;s.Layout=function() end
            s.View={SelectTarget=function() error('closed configuration selected a target') end}
            p.ApplyActor=function() error('closed configuration touched the actor') end
            _PlacementCombatEffectsPresenterLogic={}
            _PresentationAssetCatalogLogic={GetEquipmentVisual=function() s:Close();return nil end}
            s:Configure({weaponId='new',positions={},selectedTarget=1},{monsters={}})
            assert(s.Actor==nil and not s._T.configuring and s._T.pendingConfiguration==nil)
        ''')

    def test_failed_configuration_does_not_permanently_lock_the_scene(self):
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            s.Actor={};s.Layout=function() end
            s.ApplyConfiguration=function() error('native clone failure') end
            local ok=pcall(function() s:Configure({positions={}},{}) end)
            assert(not ok and not s._T.configuring,'configuration error left the scene locked')
            local retried=false
            s.ApplyConfiguration=function() retried=true end
            s:Configure({positions={}},{})
            assert(retried,'a valid retry was lost after the failure')
        ''')

    def test_failed_or_cancelled_partial_clone_is_destroyed(self):
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            local destroyed=0
            local function clone() return {Destroy=function() destroyed=destroyed+1 end} end
            s.Actor={};s.Layout=function() end
            local template={Clone=function() return clone() end}
            s.ApplyConfiguration=function(self,settings,catalog,operation)
                self:CloneForConfiguration(template,'partial',operation)
                error('second native clone failed')
            end
            assert(not pcall(function() s:Configure({positions={}},{}) end))
            assert(destroyed==1 and not s._T.configuring)
            local operation={epoch=s.SceneEpoch,created={}};s._T.configuring=operation
            template.Clone=function() s.SceneEpoch=s.SceneEpoch+1;s._T.configuring=nil;return clone() end
            assert(s:CloneForConfiguration(template,'late',operation)==nil)
            assert(destroyed==2 and #operation.created==0)
        ''')

    def test_close_during_scene_update_does_not_resume_effects_on_released_actor(self):
        self.h.load_class('SkillShowcaseUILogic', only={'OnUpdate'})
        self.runlua('''
            local ui=_SkillShowcaseUILogic
            ui.IsOpen=true;ui.Actor={};ui._T.root={EnabledInHierarchy=true};ui._T.artScene=true
            _SkillShowcaseSceneLogic.Update=function() ui.IsOpen=false;ui.Actor=nil end
            e.Update=function() end
            _PlacementCombatEffectsPresenterLogic={UpdateSkillProjectile=function() error('released actor updated') end}
            ui:OnUpdate(.1)
        ''')

    def test_late_refresh_cannot_recreate_an_actor_after_navigation_closed_the_showcase(self):
        self.h.load_class('SkillShowcaseUILogic', only={'RefreshArtScene'})
        self.runlua('''
            local ui=_SkillShowcaseUILogic
            _SkillShowcaseSceneLogic.Actor=nil
            _SkillShowcaseSceneLogic.Open=function() error('closed showcase recreated an actor') end
            ui.IsOpen=false;ui.Actor={};ui:RefreshArtScene({}, {})
            ui.IsOpen=true;ui.Actor=nil;ui:RefreshArtScene({}, {})
        ''')

    def test_last_saved_restore_restores_the_actual_selected_skill(self):
        self.runlua('''
            e.Scene={skillId='new'};e.SavedScene={skillId='saved'}
            local selected='new'
            e.Copy=function(_,value) return {skillId=value.skillId} end
            e.View={Stop=function() end,Refresh=function() end,
                SelectSkill=function(id) selected=id end}
            e.Render=function() end;e.Status=function() end
            e:Revert()
            assert(e.Scene.skillId=='saved' and selected=='saved','restore left the actual skill unchanged')
        ''')

    def test_skill_change_during_save_is_retained_as_an_unsaved_edit(self):
        self.h.load_class('SkillShowcaseUILogic', only={'Select'})
        self.runlua('''
            local ui=_SkillShowcaseUILogic
            ui.IsOpen=true;ui._T.artScene=true;ui.Filtered={{sourceSkillKey='new',displayName='new'}}
            ui.StopPlayback=function() end;ui.Find=function() return nil end;ui.Label=function() end
            ui.RenderList=function() end;ui.RenderControls=function() end;ui.S=function() return '' end
            _SkillShowcaseFeedbackLogic={Prepare=function() end}
            e.Scene={skillId='old'};e.Opened=true;e.Dirty=false;e.EditVersion=7
            e.RequestVersion=7;e.Ticket=1;e.Pending='SAVE';e.View={Stop=function() end,Refresh=function() end,SelectSkill=function() end}
            e.Render=function() end;e.Status=function() end;e.Copy=function(_,value) return value end
            ui:Select(1)
            _HttpService={JSONDecode=function() return {ok=true,revision='saved',presets={},scene={skillId='old'}} end}
            e:Receive('ack',1)
            assert(e.Scene.skillId=='new' and e.Dirty and e.EditVersion==8,'save ack discarded the new skill')
        ''')

    def test_skill_effect_edit_previews_skill_even_when_scene_uses_basic_attacks(self):
        self.h.load_class('SkillShowcaseUILogic', only={'PreviewArtSelection'})
        self.runlua('''
            local ui=_SkillShowcaseUILogic
            local normal,skill=0,0
            ui.Play=function() normal=normal+1 end
            ui.PlaySelectedSkill=function() skill=skill+1 end
            e.Scene={basicAttack=true};e.Choice=1;e.Choices={{key='SKILL:chosen:CAST'}}
            ui:PreviewArtSelection()
            assert(skill==1 and normal==0 and e.Scene.basicAttack,'skill preview incorrectly used basic attack mode')
        ''')

    def test_drag_end_event_releases_art_drag_without_requiring_touch_up(self):
        self.h.load_class('SkillShowcaseUILogic', only={'BindBoard','EndPlacement'})
        self.runlua('''
            local ui,s=_SkillShowcaseUILogic,_SkillShowcaseSceneLogic
            UITouchDownEvent='down';UITouchDragEvent='drag';UITouchUpEvent='up';UITouchEndDragEvent='end'
            local events={}
            local board={ConnectEvent=function(_,event,callback) events[event]=callback;return callback end}
            ui.Find=function() return board end;ui._T.artScene=true
            s.Drag={id=-1};s.DragTo=function() end
            ui:BindBoard();events['end']({TouchId=-1,TouchPoint=Vector2(5,6)})
            assert(s.Drag==nil,'art drag stayed locked after native drag end')
        ''')

    def test_scene_removal_is_not_observed_halfway_through_native_destroy(self):
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            local renders=0
            PreserveSpriteType={None=0}
            s.Actor={entity=entity('hero'),hpText=entity('hp'),hp=100,maxHp=100,sceneHp=100,sceneMaxHp=100}
            s.Actor.entity.AvatarGUIRendererComponent={}
            s._T.weaponId='UNARMED'
            s._T.stage={Children={Count=5}}
            s.Settings={weaponId='UNARMED',positions={{x=200,y=0}},selectedTarget=1,monsterId='mon_slime'}
            s.Targets={}
            for i=1,2 do
                local r={entity=entity('m'..i),hpText=entity('h'..i),cueText=entity('c'..i),unitId='TARGET'..i,
                    monsterId='mon_slime',monsterState='stand',hp=100,maxHp=100,sceneHp=100,sceneMaxHp=100}
                r.entity.SpriteGUIRendererComponent={}
                r.entity.Destroy=function() s:Layout() end
                r.hpText.Destroy=function() end;r.cueText.Destroy=function() end
                s.Targets[i]=r
            end
            s.View={SelectTarget=function() end};s.ReleaseActor=function() end
            p.Register=function() end;p.ApplyActor=function() end
            _PlacementCombatEffectsPresenterLogic={FitMonsterImageFrame=function() end,ApplyMonsterImageOffset=function() end}
            _UILogic={SetSiblingIndex=function() end}
            s.WritePosition=function() renders=renders+1 end
            -- A native Destroy/Clone can yield back to the frame loop.
            s:Configure(s.Settings,{monsters={mon_slime={}}})
            assert(#s.Targets==1 and renders==2,'partial scene was rendered during removal')
        ''')

    def test_restoring_saved_skill_does_not_manufacture_unsaved_edits(self):
        self.h.load_class('SkillShowcaseUILogic', only={'RestoreArtSkill'})
        self.runlua('''
            local ui=_SkillShowcaseUILogic
            e.Opened=true;e.Scene={skillId='saved'};e.EditVersion=7;e.Dirty=false
            e.Render=function() end;e.Status=function() end
            ui.Entries={{family='MONSTER',sourceSkillKey='saved'}}
            ui.Filter=function(self)
                self.Filtered=self.Entries
                e:UpdateSelectedSkill('temporary',self._T.restoringArtSkill==true)
            end
            ui.Select=function(self,index) e:UpdateSelectedSkill(self.Filtered[index].sourceSkillKey,self._T.restoringArtSkill==true) end
            ui:RestoreArtSkill('saved')
            assert(e.Scene.skillId=='saved' and not e.Dirty and e.EditVersion==7)
        ''')

    def test_body_timeout_does_not_cut_a_still_playing_skill_effect(self):
        self.h.load_class('SkillShowcaseUILogic', only={'OnUpdate','FinishBodyMotion'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'UpdateSkillEffectLifetime'})
        self.runlua('''
            local ui,f=_SkillShowcaseUILogic,_PlacementCombatEffectsPresenterLogic
            ui.IsOpen=true;ui._T.root={EnabledInHierarchy=true};ui._T.started=true
            ui.Actor={entity=entity('hero'),chargeEffect={Enable=true},effectAge=0}
            f.UpdateSkillProjectile=function() end;f.UpdatePassiveEffects=function() end
            f.ResetSkillEffect=function(_,record) record.chargeEffect.Enable=false;record.effectAge=nil end
            _SkillShowcaseFeedbackLogic={Update=function() end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end};MapleAvatarBodyActionState={Stand=0}
            ui.ReleasePlayback=function(self) self.Actor.chargeEffect.Enable=false;self._T.started=false end
            ui:OnUpdate(4.1)
            assert(not ui._T.started and ui.Actor.chargeEffect.Enable,'body timeout truncated a live effect')
            ui:OnUpdate(4.1)
            assert(not ui.Actor.chargeEffect.Enable,'common effect timeout was not applied')
        ''')

    def test_stationary_preview_does_not_rebuild_pixel_bars_or_reorder_every_frame(self):
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            local bars,huds,reorders=0,0,0
            _PlacementCombatPresenterLogic={RenderBars=function() bars=bars+1 end}
            _PlacementCombatEffectsPresenterLogic={ApplyMonsterPose=function(_,actor,point) return point end,
                ApplyMonsterImageOffset=function() end}
            _UILogic={SetSiblingIndex=function() reorders=reorders+1 end}
            p.LayoutHud=function() huds=huds+1 end
            local hero=entity('hero');hero.AvatarGUIRendererComponent={}
            local mob=entity('mob');mob.SpriteGUIRendererComponent={LocalScale=Vector2(1,1),LocalPosition=Vector2(0,0)}
            local function record(actor,avatar)
                local hp=entity(actor.Id..'hp');hp.TextGUIRendererComponent={}
                return {entity=actor,hpText=hp,avatar=avatar,monsterId='mon_slime',hp=100,maxHp=100}
            end
            s.Actor=record(hero,true);s.Targets={record(mob,false)}
            s.Settings={selectedTarget=1,positions={{x=200,y=0}}}
            s._T.stage={Children={Count=5}}
            p:Register(s.Actor,Vector2(122.4,159.8));p:Register(s.Targets[1],Vector2(88,74))
            for i=1,1000 do s:Layout() end
            assert(bars==2 and huds==2 and reorders==4)
            s.Targets[1].hp=70;s:Layout();assert(bars==3 and huds==2)
            s.Settings.positions[1].y=40;s:Layout();assert(huds==3 and reorders==8)
            -- New effect siblings and edited presets still invalidate the visible layout.
            s._T.stage.Children.Count=6;s:Layout();assert(reorders==12)
            c.Draft['HUD:mon_slime:HP']=preset(0,20,1,1,0)
            s.Targets[1].sceneLayout=nil;s:Layout();assert(huds==4)
        ''')

    def image_reads(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={
            'PrepareMonsterImage','CancelMonsterImageRead','HasMonsterImageWaiter',
            'FinishMonsterImageRead','TrimPreviewImageResources','FitMonsterImageFrame'})
        self.runlua('''
            f=_PlacementCombatEffectsPresenterLogic
            pending={};reads=0;parses=0;releases=0;unloads=0
            ResourceType={AnimationClip=1,Sprite=2};PreserveSpriteType={None=0}
            _ResourceService={
                PreloadAsync=function(_,ruids,callback) pending[#pending+1]=callback end,
                GetTypeAndWait=function() reads=reads+1;return 1 end,
                LoadAnimationClipAndWait=function()
                    return {IsLoadComplete=true,Frames={ToTable=function()
                        parses=parses+1;return {{FrameIndex=0,FrameSprite={Width=50,Height=100,Pivot=Vector2(.5,0)}}} end}} end,
                RemoveCaches=function(_,ruids) assert(#ruids==1);releases=releases+1 end,
                UnloadUnusedResources=function() unloads=unloads+1 end}
            function imageRecord(id)
                local actor=entity(id);actor.SpriteGUIRendererComponent={FlipX=false,LocalPosition=Vector2(0,0)}
                return {entity=actor,artPreview=true,monsterImageBox=Vector2(88,74),monsterImageConnection=true}
            end
        ''')

    def test_obsolete_monster_read_stops_before_native_parse_and_releases_cache(self):
        self.image_reads()
        self.runlua('''
            local actor=imageRecord('actor')
            f:PrepareMonsterImage(actor,'old')
            f:PrepareMonsterImage(actor,'new')
            pending[1]();assert(reads==0 and parses==0 and releases==1)
            pending[2]();assert(reads==1 and parses==1 and releases==2)
            assert(actor.monsterImageFrames.width==50 and next(f._T.monsterImageLoads)==nil)
            f:TrimPreviewImageResources(3,false);assert(unloads==0)
            f:TrimPreviewImageResources(.1,true);assert(unloads==1)
            for i=1,100 do f:TrimPreviewImageResources(.1,true) end
            assert(unloads==1)
        ''')

    def test_monsters_share_one_pending_read_and_dimension_cache_is_bounded(self):
        self.image_reads()
        self.runlua('''
            local a,b=imageRecord('a'),imageRecord('b')
            f:PrepareMonsterImage(a,'same');f:PrepareMonsterImage(b,'same')
            assert(#pending==1);pending[1]()
            assert(reads==1 and a.monsterImageFrames==b.monsterImageFrames)
            f:PrepareMonsterImage(a,'same');assert(#pending==1)
            for i=1,80 do f:PrepareMonsterImage(a,'clip'..i);pending[#pending]() end
            local count=0;for _ in pairs(f._T.monsterImageFrames) do count=count+1 end
            assert(count==64 and #f._T.monsterImageOrder==64 and next(f._T.monsterImageLoads)==nil)
            -- The common dungeon path retains its own preload policy.
            a.artPreview=false;local before=releases
            f:PrepareMonsterImage(a,'dungeon');pending[#pending]();assert(releases==before)
        ''')

    def test_monster_switch_during_native_clip_read_skips_frame_traversal(self):
        self.image_reads()
        self.runlua('''
            local a=imageRecord('a')
            _ResourceService.LoadAnimationClipAndWait=function()
                f:CancelMonsterImageRead(a)
                return {IsLoadComplete=true,Frames={ToTable=function() error('stale clip parsed') end}}
            end
            f:PrepareMonsterImage(a,'old');pending[1]()
            assert(a.monsterImageFrames==nil and releases==1 and next(f._T.monsterImageLoads)==nil)
        ''')

    def test_monster_scale_is_idempotent_and_does_not_change_combat_cells(self):
        self.runlua('''
            c.Draft['ACTOR:mon_slime']=preset(-12,8,1.5,2,0)
            local record={entity=entity('slime'),avatar=false,monsterId='mon_slime',cell=7,hp=100}
            p:Register(record,Vector2(88,74));p:ApplyActor(record);p:ApplyActor(record)
            assert(record.entity.UITransformComponent.RectSize.x==132)
            assert(record.monsterImageBox.y==148 and record.cell==7 and record.hp==100)
            local point=p:ActorPosition(record.entity,Vector2(20,30))
            assert(point.x==8 and point.y==38)
            record.entity.UITransformComponent.anchoredPosition=point
            assert(p:BasePosition(record.entity).x==20 and p:BasePosition(record.entity).y==30)
            p:Unregister(record);assert(p.Actors.slime==nil)
        ''')

    def test_hp_and_status_offsets_are_independent(self):
        self.runlua('''
            local actor=entity('hero');actor.AvatarGUIRendererComponent={}
            local hp=entity('hp');hp.InspectionStrip=entity('strip')
            hp.HPBar=entity('hpbar');hp.HPBar.Enable=true;hp.HPBar.UITransformComponent.anchoredPosition=Vector2(0,-15)
            hp.HPBar.UITransformComponent.RectSize=Vector2(108,10);hp.HPBar.UITransformComponent.Pivot=Vector2(.5,.5)
            hp.MPBar=entity('mpbar');hp.MPBar.Enable=true;hp.MPBar.UITransformComponent.anchoredPosition=Vector2(0,-28)
            hp.MPBar.UITransformComponent.RectSize=Vector2(108,10);hp.MPBar.UITransformComponent.Pivot=Vector2(.5,.5)
            p:Register({entity=actor,avatar=true},Vector2(100,150))
            c.Draft['HUD:CHARACTER:HP']=preset(20,-10,2,2,0)
            c.Draft['HUD:CHARACTER:STATUS']=preset(-5,12,1.5,1.5,0)
            p:LayoutHud(actor,hp,nil,Vector2(100,50))
            assert(hp.UITransformComponent.anchoredPosition.x==120)
            local s=hp.InspectionStrip.UITransformComponent
            -- The row follows the HP label (its own STATUS x offset only), like monsters always did.
            assert(s.UIScale.x==.5 and s.anchoredPosition.x==-2.5)
            -- 2026-10-18: the row hangs 4px under the scaled mana bar bottom (-33*2), plus the STATUS offset.
            assert(hp.UITransformComponent.anchoredPosition.y+s.anchoredPosition.y*2==(50-28-10)+(-33*2)-4-100+12)
        ''')

    def test_status_icon_axes_and_row_spacing_ignore_hp_scale_and_rotation(self):
        self.runlua('''
            local actor=entity('hero');actor.AvatarGUIRendererComponent={}
            local hp=entity('hp');local strip=entity('strip');hp.InspectionStrip=strip
            hp.MPBar=entity('mpbar');hp.MPBar.Enable=true;hp.MPBar.UITransformComponent.anchoredPosition=Vector2(0,-28)
            hp.MPBar.UITransformComponent.RectSize=Vector2(108,10);hp.MPBar.UITransformComponent.Pivot=Vector2(.5,.5)
            for i=1,5 do strip['Slot'..i]=entity('slot'..i) end
            local record={entity=actor,avatar=true};p:Register(record,Vector2(100,150))
            local function vector(t,v)
                local r=math.rad(t.UIRotation.z);local x,y=v.x*t.UIScale.x,v.y*t.UIScale.y
                return Vector2(x*math.cos(r)-y*math.sin(r),x*math.sin(r)+y*math.cos(r))
            end
            local function point(t,v)
                local q=vector(t,v);return Vector2(q.x+t.anchoredPosition.x,q.y+t.anchoredPosition.y)
            end
            local function near(a,b) assert(math.abs(a-b)<.00001,tostring(a)..' ~= '..tostring(b)) end
            for _,hpRotation in ipairs({0,45,90,-130}) do
                for _,statusRotation in ipairs({0,27,90}) do
                    for _,count in ipairs({1,2,5}) do
                        strip.UITransformComponent.RectSize=Vector2(count*38-2,36)
                        c.Draft['HUD:CHARACTER:HP']=preset(20,-10,2,.7,hpRotation)
                        c.Draft['HUD:CHARACTER:STATUS']=preset(-5,12,1.5,.8,statusRotation)
                        p:LayoutHud(actor,hp,nil,Vector2(100,50))
                        local a,b,d=hp.UITransformComponent,strip.UITransformComponent,strip.Slot1.UITransformComponent
                        local expected={UIScale=Vector3(1.5,.8,1),UIRotation=Vector3(0,0,statusRotation)}
                        for _,axis in ipairs({Vector2(1,0),Vector2(0,1)}) do
                            local actual=vector(a,vector(b,vector(d,axis)));local want=vector(expected,axis)
                            near(actual.x,want.x);near(actual.y,want.y)
                        end
                        local actual=point(a,point(b,d.anchoredPosition))
                        local offset=vector(expected,Vector2(-(count*38-2)/2,36))
                        -- The row origin sits under the mana bar along the rotated HP axis (bottom -33 at scaleY .7).
                        local below,r=-33*.7,math.rad(hpRotation)
                        near(actual.x,120-below*math.sin(r)-5+offset.x)
                        near(actual.y,(50-28-10)+below*math.cos(r)-4-36+12+offset.y)
                        local cached=record.artStatusLayout;p:LayoutHud(actor,hp,nil,Vector2(100,50))
                        assert(record.artStatusLayout==cached,'unchanged status layout was rebuilt')
                    end
                end
            end
        ''')

    def test_area_preview_uses_the_authored_dungeon_radius_and_lifetime(self):
        catalogs = Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs'
        with (catalogs / 'MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as stream:
            row = next(r for r in csv.DictReader(stream) if r['skillId'] == 'skill_monster_boss_papulatus')
        self.h.lua.globals().areaParameters = self.h.lua.table_from(json.loads(row['parametersJson']), recursive=True)
        self.h.load_class('SkillShowcaseUILogic', only={'PreviewArtSelection','AreaPreviewSpec'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ShowSkillArea','CreateSkillAreaEffect'})
        self.runlua('''
            local ui,fx=_SkillShowcaseUILogic,_PlacementCombatEffectsPresenterLogic
            local id='skill_monster_boss_papulatus';local entries={};local target={entity=entity('target')}
            ui.Target=target;ui.Filtered={{sourceSkillKey=id,monster=true}};ui.Selected=1
            e.Choice=1;e.Choices={{key='SKILL:'..id..':AREA'}}
            local visual={hitRuid=string.rep('a',32),casterRuid=''}
            _PresentationAssetCatalogLogic={GetSkillVisual=function() return visual end}
            _MonsterSkillCatalogLogic={Get=function() return {parameters=areaParameters} end,GetPresentation=function() return visual end}
            _CombatGridGeometryLogic={Cell=function() return {x=0,y=0} end}
            _CombatRuntimeCatalogLogic={GetInteger=function() return 50 end}
            PreserveSpriteType={AspectOnly=1};Color=function() return {} end
            fx.GetContext=function() return {GetUnits=function() return {TARGET=target} end,GetImpactEffects=function() return entries end} end
            fx.CreateImpactEffect=function()
                local effect=entity('area'..tostring(#entries+1));effect.SpriteGUIRendererComponent={}
                table.insert(entries,{entity=effect,remaining=1});return effect
            end
            ui:PreviewArtSelection()
            local area=areaParameters.v2.ops[1]
            fx:ShowSkillArea({skillId=id,targetId='TARGET',cell=7,radius=area.radius,tick=0,expireTick=area.sec*20})
            assert(entries[1].entity.UITransformComponent.RectSize.x==551)
            assert(entries[1].entity.UITransformComponent.RectSize.x==entries[2].entity.UITransformComponent.RectSize.x)
            assert(entries[1].remaining==4 and entries[1].remaining==entries[2].remaining)
            areaParameters={v2={ops={}}};local status=''
            ui.Label=function(_,path,text) status=text end
            ui:PreviewArtSelection();assert(#entries==2 and status~='','skill without a zone manufactured an area')
        ''')

    def test_corrected_actor_positions_keep_the_common_attack_facing(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'RequestMotionWithCadence'})
        self.runlua('''
            local s,fx=_SkillShowcaseSceneLogic,_PlacementCombatEffectsPresenterLogic
            local hero,mob=entity('hero'),entity('mob');hero.AvatarGUIRendererComponent={};mob.SpriteGUIRendererComponent={}
            local function record(actor,avatar)
                local hp=entity(actor.Id..'hp');hp.TextGUIRendererComponent={}
                return {entity=actor,hpText=hp,avatar=avatar,monsterId='mon_slime',hp=100,maxHp=100,dead=false}
            end
            s.Actor=record(hero,true);s.Targets={record(mob,false)}
            s.Settings={selectedTarget=1,positions={{x=20,y=0}}};s._T.stage={Children={Count=5}}
            p:Register(s.Actor,Vector2(122.4,159.8));p:Register(s.Targets[1],Vector2(88,74))
            c.Draft['ACTOR:CHARACTER']=preset(60,0,1,1,0);p.LayoutHud=function() end
            _PlacementCombatPresenterLogic={RenderBars=function() end};_UILogic={SetSiblingIndex=function() end}
            _CombatReplayDirectorLogic={IsPaused=false};_AvatarMotionPresenterLogic={PlayBasicAttack=function() end}
            fx.GetContext=function() return {IsPreview=true,GetGeneration=function() return 1 end,
                GetUnits=function() return {CASTER=s.Actor,TARGET=s.Targets[1]} end} end
            fx.ApplyMonsterPose=function(_,actor,position) return position end
            fx.ObserveMotion=function() end;fx.ApplyMotionPlaybackRate=function() end
            s:Layout()
            fx:RequestMotionWithCadence('CASTER',s.Actor,'ATTACK','TARGET','',nil,1000)
            assert(not hero.AvatarGUIRendererComponent.FlipX)
            s:Layout();assert(not hero.AvatarGUIRendererComponent.FlipX and mob.SpriteGUIRendererComponent.FlipX)
            c.Draft['ACTOR:CHARACTER']=preset(0,0,1,1,0);c.Draft['ACTOR:mon_slime']=preset(-60,0,1,1,0)
            s:Layout();assert(not hero.AvatarGUIRendererComponent.FlipX and mob.SpriteGUIRendererComponent.FlipX)
        ''')

    def test_skill_resource_and_receiver_presets_compose_with_facing(self):
        self.runlua('''
            local fx=entity('fx');fx.SpriteGUIRendererComponent={LocalScale=Vector2(2,3),FlipX=false}
            c.Draft['SKILL:spell:HIT']=preset(10,20,2,1,5)
            c.Draft['EFFECT:ruid']=preset(3,4,1,.5,2)
            c.Draft['HIT:CHARACTER']=preset(7,8,.5,2,3)
            p:ApplyEffect(fx,'SKILL:spell:HIT','ruid',{avatar=true},true)
            local r=fx.SpriteGUIRendererComponent
            assert(r.LocalPosition.x==-6 and r.LocalPosition.y==32)
            assert(r.LocalScale.x==2 and r.LocalScale.y==3)
            assert(fx.UITransformComponent.UIRotation.z==-4)
        ''')

    def test_bad_transform_and_stale_save_response_preserve_draft(self):
        self.runlua('''
            assert(not c:Valid(preset(0,0,0,1,0)))
            assert(not c:Valid(preset(0/0,0,1,1,0)))
            e.Opened=true;e.Ticket=4;e.Pending='SAVE';e.Dirty=true
            c.Draft.keep=preset(9,0,1,1,0)
            e:Receive('must not be decoded',3)
            assert(e.Pending=='SAVE' and e.Dirty and c.Draft.keep.x==9)
            e.Opened=false;e:Receive('must not be decoded',4)
            assert(e.Pending=='SAVE' and c.Draft.keep.x==9)
        ''')

    def test_refresh_merges_unrelated_saved_presets_without_discarding_local_edits(self):
        self.runlua('''
            e.Opened=true;e.Ticket=7;e.Pending='LOAD';e.Dirty=true;e.RequestVersion=1;e.EditVersion=2
            e.View={Refresh=function() end}
            e.DirtyKeys={['ACTOR:mon_slime']=true}
            c.Draft['ACTOR:mon_slime']=preset(19,0,1,1,0)
            local response={ok=true,revision='new',scene={weaponId='UNARMED'},presets={
                ['ACTOR:mon_slime']=preset(3,0,1,1,0),['HUD:CHARACTER:HP']=preset(44,0,1,1,0)}}
            _HttpService={JSONDecode=function() return response end}
            e.Copy=function(_,value) return value end;e.Status=function() end;e.Render=function() end
            e:Receive('response',7)
            assert(e.Revision=='new' and e.Dirty)
            assert(c.Draft['ACTOR:mon_slime'].x==19 and c.Draft['HUD:CHARACTER:HP'].x==44)
            c.PreviewActive=false;assert(c:Get('ACTOR:mon_slime').x==3)
        ''')

    def test_save_flushes_focused_input_and_rejects_partial_invalid_edits(self):
        self.runlua('''
            e.Scene={attackSpeed=1};e.Choices={{key='ACTOR:mon_slime'}};e.Choice=1
            e.Status=function(self,v) self._T.status=v end;e.Render=function() end
            e.View={Refresh=function() end}
            local values={x='12.5',y='-3.25',scaleX='1.25',scaleY='2',rotation='0'}
            e.Find=function(_,path)
                local field=string.match(path,'/Preset/(%w+)/Value')
                return {TextGUIRendererInputComponent={Text=field and values[field] or '1.7'}}
            end
            assert(e:FlushInputs());assert(e.Dirty and e.Scene.attackSpeed==1.7)
            assert(c.Draft['ACTOR:mon_slime'].x==12.5 and c.Draft['ACTOR:mon_slime'].y==-3.25)
            values.x='777';values.y='-';assert(not e:FlushInputs())
            assert(c.Draft['ACTOR:mon_slime'].x==12.5)
        ''')

    def test_monster_frame_fit_preserves_independent_axis_calibration(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'FitMonsterImageFrame'})
        self.runlua('''
            local record={entity=entity('slime'),avatar=false,monsterId='mon_slime'}
            record.entity.SpriteGUIRendererComponent={FlipX=false,LocalPosition=Vector2(0,0)}
            record.monsterImageFrames={width=50,height=100,first=Vector2(50,100),sizes={}}
            p:Register(record,Vector2(88,74))
            PreserveSpriteType={None=0}
            _PlacementCombatEffectsPresenterLogic:FitMonsterImageFrame(record,0)
            local t,r=record.entity.UITransformComponent,record.entity.SpriteGUIRendererComponent
            local baseWidth,baseHeight=t.RectSize.x*r.LocalScale.x,t.RectSize.y*r.LocalScale.y
            assert(baseWidth>=37 and baseHeight>=74)
            c.Draft['ACTOR:mon_slime']=preset(0,0,1.5,2,0)
            p:ApplyActor(record)
            _PlacementCombatEffectsPresenterLogic:FitMonsterImageFrame(record,0)
            assert(math.abs(t.RectSize.x*r.LocalScale.x-baseWidth*1.5)<.0001)
            assert(math.abs(t.RectSize.y*r.LocalScale.y-baseHeight*2)<.0001)
        ''')

    def test_damage_number_tween_keeps_calibration_and_releases_ownership(self):
        fixture=Path(__file__).resolve().parents[2]/'fixtures/damage_visual_native_ports.lua'
        self.runlua(fixture.read_text(encoding='utf-8'))
        self.runlua('''
            local d=_DamageNumberPresenterLogic
            local parent=entity('board')
            local entry=d:AcquireVisual(visualTemplate('digit-template',false),parent,'digit','damage')
            local fx=entry.entity
            d.VisualPresets[fx.Id]=preset(0,0,2,3,15)
            assert(d:Animate(entry,Vector2(1,2),Vector2(1,22),1.2,.8,.5))
            assert(math.abs(fx.UITransformComponent.UIScale.x-2.4)<.000001)
            tweens[1]:Sample(1)
            assert(math.abs(fx.UITransformComponent.UIScale.y-2.4)<.000001)
            assert(fx.UITransformComponent.UIRotation.z==15)
            d:ReleaseVisual(fx)
            assert(not fx.Enable and not fx.destroyed and tweens[1].destroyed)
            assert(d.VisualPresets[fx.Id]==nil and d.ActiveVisuals[fx.Id]==nil)
            d:CancelParent(parent); assert(fx.destroyed and next(d.VisualEntries)==nil)
        ''')

    def test_preset_dataset_passes_the_real_startup_manifest_validator(self):
        catalogs = Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs'
        def read(name):
            with (catalogs / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
                return list(csv.DictReader(stream))
        manifest = read('DataSetManifestData')
        original_self = next(r for r in manifest if r['dataSetName'] == 'DataSetManifestData')
        self.assertEqual(int(original_self['minRows']), len(manifest))
        scoped = [dict(original_self), next(r for r in manifest if r['dataSetName'] == 'CombatVisualPresetData')]
        scoped[0]['minRows'] = '2'
        self.h.load_class('ContentValidatorLogic', only={'BuildIdSet', 'ValidateDataSetManifest'})
        self.h.lua.globals().tables = self.h.lua.table_from({
            'DataSetManifestData': scoped, 'CombatVisualPresetData': read('CombatVisualPresetData')}, recursive=True)
        self.runlua('''
            _DataService={GetTable=function(_,name)
                local rows=tables[name]
                return {GetRowCount=function() return #rows end,GetCell=function(_,i,column) return rows[i][column] end}
            end}
            local result=_ContentValidatorLogic:ValidateDataSetManifest()
            assert(result.ok and result.categories.ASSET==1,result.code)
            tables.DataSetManifestData[2].category='PRESENTATION'
            assert(_ContentValidatorLogic:ValidateDataSetManifest().code=='DATASET_MANIFEST_CATEGORY_INVALID')
        ''')

    def test_cloned_health_trail_is_ready_before_monster_asset_loading_yields(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'RenderHealthTrail', 'UpdateHealthTrail'})
        self.runlua('''
            local s=_SkillShowcaseSceneLogic
            s.Actor={entity=entity('hero'),avatar=true};s._T.weaponId='UNARMED'
            local target=entity('target');target.SpriteGUIRendererComponent={}
            local hp=entity('hp');hp.HPBar=entity('bar')
            hp.HPBar.Fill=entity('fill');hp.HPBar.DamageTrail=entity('clonedTrail')
            local children={['/Stage/Target']=target,['/Stage/TargetHP']=hp,['/Stage/TargetCue']=entity('caption')}
            s.Find=function(_,path) return children[path] end
            s.Layout=function() end;s.View={SelectTarget=function() end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            _PresentationAssetCatalogLogic={GetMonsterVisual=function() return {} end}
            PreserveSpriteType={None=0}
            local checked=false
            _PlacementCombatEffectsPresenterLogic={ReleaseMotion=function() end,MonsterState=function(_,record)
                assert(s.Units.TARGET1==record)
                _PlacementCombatPresenterLogic:UpdateHealthTrail(record,.016)
                assert(record.hpTrailRatio==1 and record.hpTrailTarget==1 and not record.hpTrail.Enable)
                checked=true
            end}
            s:Configure({weaponId='UNARMED',monsterId='mon_slime',selectedTarget=1,positions={{x=200,y=0}}},
                {monsters={mon_slime={}}})
            assert(checked and s.Targets[1].hpTrail==hp.HPBar.DamageTrail)
        ''')

    def test_monster_projectile_profile_matches_dungeon_damage_type(self):
        self.h.load_class('SkillShowcasePresetBridgeLogic', only={'Catalog'})
        self.runlua('''
            local rows={{monsterId='physical',damageType='PHYSICAL'}, {monsterId='magical',damageType='MAGICAL'}}
            _DataService={GetTable=function(_,name)
                return {GetRowCount=function() return name=='MonsterFullData' and 2 or 0 end,
                    GetCell=function(_,i,key) return rows[i][key] or '' end}
            end}
            _HttpService={JSONDecode=function() return {projectile=true} end,JSONEncode=function(_,v) return v end}
            local catalog=_SkillShowcasePresetBridgeLogic:Catalog()
            assert(catalog.monsters.physical.projectileKind=='ARROW')
            assert(catalog.monsters.magical.projectileKind=='MAGIC')
            local s=_SkillShowcaseSceneLogic;s.Catalog=catalog;s.Settings={attackSpeed=1}
            local cue=nil
            _PlacementCombatEffectsPresenterLogic={BeginBasicImpact=function(_,v) cue=v end,RequestMotionWithCadence=function() end}
            s:Attack({monsterId='physical',unitId='monster'},{unitId='hero'})
            assert(cue.basicProjectile and cue.projectileKind=='ARROW' and cue.skillId=='BASIC_ATTACK')
            s:Attack({monsterId='magical',unitId='monster'},{unitId='hero'})
            assert(cue.basicProjectile and cue.projectileKind=='MAGIC' and cue.skillId=='BASIC_MAGIC')
        ''')

    def test_dungeon_health_trail_survives_native_yield_during_first_color_upload(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'RenderHealthTrail', 'UpdateHealthTrail'})
        self.runlua('''
            local board=_PlacementCombatPresenterLogic
            local hp=entity('hp');hp.HPBar=entity('bar');hp.HPBar.Fill=entity('fill')
            local record={hpText=hp,hp=80,maxHp=100}
            local checked=false
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            _UILogic={SetSiblingIndex=function() end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            hp.HPBar.Fill.Clone=function()
                local trail=entity('trail')
                trail.PixelGUIRendererComponent={ResetWithColor=function()
                    board:UpdateHealthTrail(record,.016)
                    checked=true
                end}
                return trail
            end
            board:RenderHealthTrail(record)
            assert(checked and record.hpTrailRatio==.8 and not record.hpTrail.Enable)
        ''')

    def test_save_after_revert_encodes_empty_presets_as_an_explicit_json_object(self):
        self.runlua('''
            e.Revision='r';e.Scene={weaponId='UNARMED',attackSpeed=1,monsterId='mon_slime',positions={{x=1,y=2}},
                selectedTarget=1,monsterAttacks=false,basicAttack=false,showSamples=true,skillId='',nativeHandle=entity('not-data')}
            c.Draft={}
            _HttpService={JSONEncode=function(_,value)
                assert(next(value)~=nil,'native encoder cannot infer empty table type')
                assert(value.schema==1 and value.scene.nativeHandle==nil)
                assert(value.scene.positions[1].monsterId=='mon_slime')
                return '{"schema":1,"revision":"r","scene":{"positions":[{"x":1,"y":2,"monsterId":"mon_slime"}]}}'
            end}
            encoded=e:SavePayload()
        ''')
        payload = json.loads(self.h.lua.globals().encoded)
        self.assertEqual(payload['presets'], {})
        self.assertEqual(payload['scene']['positions'][0]['monsterId'], 'mon_slime')

    def test_serialization_failure_keeps_editor_retryable_without_sending_a_partial_save(self):
        self.runlua('''
            e.Opened=true;e.Revision='r';e.Pending='';e.Ticket=9;e.Dirty=true;e.Scene={}
            e.FlushInputs=function() return true end
            e.Status=function(_,value) status=value end
            e.View={GetEntry=function() return nil end}
            e.SavePayload=function() error('serialization failed') end
            local sent=false
            _SkillShowcasePresetBridgeLogic={Request=function() sent=true end}
            e:Request('SAVE')
            assert(not sent and e.Pending=='' and e.Ticket==9 and e.Dirty)
            assert(status~=nil)
        ''')

    def test_repeated_dungeon_hit_nudges_do_not_accumulate_actor_offsets(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'StartHitNudge'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'MonsterBasePosition'})
        self.runlua('''
            c.Draft['ACTOR:mon_slime']=preset(12,9,1,1,0)
            local record={entity=entity('slime'),avatar=false,monsterId='mon_slime'}
            p:Register(record,Vector2(88,74))
            record.entity.UITransformComponent.anchoredPosition=Vector2(112,59)
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            local board=_PlacementCombatPresenterLogic
            board:StartHitNudge(record,Vector2(1,0),8,.1)
            assert(board.Nudges.slime.base.x==100 and board.Nudges.slime.base.y==50)
            record.entity.UITransformComponent.anchoredPosition=Vector2(120,59)
            board:StartHitNudge(record,Vector2(1,0),8,.1)
            assert(board.Nudges.slime.base.x==100)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
