"""Authored Lua + catalog regression; native UI doubles, not a Maker playtest."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization


def rows(name):
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


class StatusIcons(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        self.h.lua.execute('_CombatVisualPresetCatalogLogic.Presets={}; _CombatVisualPresetCatalogLogic.Scene={}')
        install_native_localization(self.h)
        lua = self.h.lua
        self.assets = {r['assetKey']: r for r in rows('PresentationAssetData')}
        self.skills = {r['skillId']: dict(r, name=r['displayName']) for r in rows('MonsterSkillData')}
        self.stages = {r['stageSkillId']: dict(r, name=r['displayName']) for r in rows('UniqueSkillEvolutionData')}
        lua.globals().skillRows = lua.table_from(self.skills, recursive=True)
        lua.globals().stageRows = lua.table_from(self.stages, recursive=True)
        lua.globals().assetRows = lua.table_from(self.assets, recursive=True)
        # Retain production GetPresentation/GetStatusIconRuid/Visual/RenderSlots methods.
        self.h.load_class('MonsterSkillCatalogLogic', only={'GetPresentation'})
        self.h.load_class('UniqueSkillEvolutionCatalogLogic', only={'GetPresentation'})
        self.h.load_class('PartyStatusHudPresenterLogic', only={'ApplyStatuses', 'MemberRootPath', 'SlotKey'})
        # HUD skill rows map replay units through the sink; with no screen registered it maps nothing.
        self.h.load_class('PartyStatusHudSinkLogic', only={'MapReplayUnit', 'LiveAnalysisSkillRow'})
        self.h.load_class('HeadlessCombatVitalEffectLogic', only={'ApplyStatusKindEffect'})
        self.h.load_class('HeadlessCombatDamageResolutionLogic', only={'AddTemporaryStatus'})
        catalog = self.h.load_class('PartyStatusHudPresentationCatalogLogic')
        catalog.StatusById = lua.table_from({r['statusId']: r for r in rows('CombatStatusPresentationData')}, recursive=True)
        lua.execute('''
            function _MonsterSkillCatalogLogic:Get(id) return skillRows[id] end
            function _UniqueSkillEvolutionCatalogLogic:Get(id) return stageRows[id] end
            -- a68c9f651: presentation reads the exact owned stage through the production GetOwned guard.
            function _UniqueSkillEvolutionCatalogLogic:EnsureLoaded() return true end
            _UniqueSkillEvolutionCatalogLogic.MaximumStage=0
            for _,row in pairs(stageRows) do
                _UniqueSkillEvolutionCatalogLogic.MaximumStage=math.max(_UniqueSkillEvolutionCatalogLogic.MaximumStage,tonumber(row.stage))
            end
            function _PartyStatusHudPresentationCatalogLogic:EnsureLoaded() return true end
            function _PartyStatusHudPresentationCatalogLogic:GetInteger() return 4 end
            _PresentationAssetCatalogLogic={
                GetSkillVisual=function() return nil end,
                GetRuid=function(_,key) return (assetRows[key] or {}).ruid or '' end}
            Color=setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            DataRef=function(v) return v end
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            ImageType={Simple=0};PreserveSpriteType={None=0,AspectOnly=1}
            UITouchEnterEvent='enter';UITouchExitEvent='exit';UITouchUpEvent='up'
            _UILogic={SetSiblingIndex=function() end}
            local sequence=0
            function entity()
                sequence=sequence+1
                local e={Id=tostring(sequence),Enable=true,EnabledInHierarchy=true,children={},events={},
                    UITransformComponent={RectSize=Vector2(100,100)},PolygonGUIRendererComponent={},SpriteGUIRendererComponent={Color={r=.1,g=.1,b=.1,a=.23},Type=1},TextGUIRendererComponent={}}
                function e:GetChildByName(name) if not self.children[name] then self.children[name]=entity() end;return self.children[name] end
                function e:ConnectEvent(kind,fn) self.events[kind]=fn;return fn end
                function e:DisconnectEvent(kind) self.events[kind]=nil end
                return e
            end
            p=_CombatInspectionPresenterLogic
            function p:Find() return nil end
            -- Authored HP label gauges: HP bar (0,-15) and the party mana bar (0,-28), both 108x10 centred.
            function gauges(hp,mana)
                local hb=hp:GetChildByName('HPBar')
                hb.UITransformComponent={anchoredPosition=Vector2(0,-15),RectSize=Vector2(108,10),Pivot=Vector2(.5,.5)}
                local mb=hp:GetChildByName('MPBar')
                mb.UITransformComponent={anchoredPosition=Vector2(0,-28),RectSize=Vector2(108,10),Pivot=Vector2(.5,.5)}
                mb.Enable=mana
            end
        ''')

    def test_common_statuses_use_selected_d3vbo_art_and_matching_variants(self):
        manifest = json.loads((ROOT / 'Assets/UI/StatusIcons/manifest.json').read_text(encoding='utf-8'))
        policy = json.loads((ROOT / 'Assets/UI/StatusIcons/icon_policy.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['groupCode'], 'D3vBO')
        sources = {row['id']: row for row in manifest['items']}
        variants = {r['logicalAssetKey']: r for r in rows('PresentationAssetVariantData')}
        for icon_id in policy['activeIconIds']:
            key = 'STATUS.' + icon_id + '.ICON'
            self.assertEqual(self.assets[key]['ruid'], sources[icon_id]['ruid'])
            self.assertEqual(sources[icon_id]['type'], 'sprite')
            if key in variants:
                self.assertEqual((variants[key]['pcRuid'], variants[key]['mobileRuid']),
                                 (sources[icon_id]['ruid'], sources[icon_id]['ruid']))
        for alias in policy['aliases']:
            key = 'STATUS.' + alias['statusId'] + '.ICON'
            if key in self.assets:
                self.assertEqual(self.assets[key]['ruid'], sources[alias['iconId']]['ruid'])

    def test_all_catalog_skill_icons_reach_inspection_unchanged(self):
        self.h.lua.execute('''
            for id,row in pairs(skillRows) do assert(p:Visual(id).iconRuid==row.iconRuid,id) end
            for id,row in pairs(stageRows) do assert(p:Visual(id).iconRuid==row.iconRuid,id) end
            for _,status in ipairs({'STUN','SLOW','WEAKEN','BLEED','POISON','BURN','VULNERABLE','MANA_SEAL',
                'TEMP_DAMAGE_DONE','TEMP_HEALING_DONE','TEMP_DAMAGE_REDUCTION','SHIELD'}) do
                assert(p:Visual(status).iconRuid==assetRows['STATUS.'..status..'.ICON'].ruid,status)
            end
            assert(p:Visual('MANA_REGEN_STOP').iconRuid==p:Visual('MANA_SEAL').iconRuid)
            assert(p:Visual('V2_ROOT').iconRuid==p:Visual('SLOW').iconRuid)
            assert(p:Visual('old-unknown').iconRuid==assetRows['STATUS.DEFAULT.ICON'].ruid)
        ''')

    def test_party_and_monster_stack_icons_tint_expiry_overflow_and_cleanup(self):
        self.h.lua.execute('''
            p.Active=true
            local function effect(i)
                return {key=tostring(i),skillId='unique_v2_venom_s3',sourceId='party',kind='STACK',count=3,cap=5,expireTick=20,values={}}
            end
            for _,team in ipairs({'PARTY','MONSTER'}) do
                local hp=entity()
                p.Records[team]={record={team=team,hpText=hp,dead=false},data={effects={effect(1),effect(2),effect(3),effect(4),effect(5),effect(6)}}}
            end
            p:Refresh()
            for _,entry in pairs(p.Records) do
                local strip=entry.record.hpText:GetChildByName('InspectionStrip')
                assert(strip.Enable)
                local slot=strip:GetChildByName('Slot1')
                local icon=slot:GetChildByName('Icon').SpriteGUIRendererComponent
                assert(icon.ImageRUID==stageRows.unique_v2_venom_s3.iconRuid and icon.Type==ImageType.Simple)
                assert(icon.Color.r==1 and icon.Color.g==1 and icon.Color.b==1 and icon.Color.a==1)
                assert(icon.PreserveSprite==PreserveSpriteType.None and icon.LocalPosition.x==0 and icon.LocalPosition.y==0)
                assert(slot:GetChildByName('Count').TextGUIRendererComponent.Text=='3')
                local overflow=strip:GetChildByName('Slot5')
                assert(overflow:GetChildByName('Count').TextGUIRendererComponent.Text=='+2')
                assert(not overflow:GetChildByName('Icon').Enable)
            end
            function p:CanInspect() return true end
            p:Select('PARTY');assert(p.SelectedId=='PARTY','party overflow must open all effects')
            p.Tick=20;p:Refresh()
            for _,entry in pairs(p.Records) do assert(not entry.record.hpText:GetChildByName('InspectionStrip').Enable) end
            p:Stop();assert(next(p.Slots)==nil and next(p.Connections)==nil)
        ''')

    def test_party_hud_preserves_art_color_and_tints_only_frame(self):
        self.h.lua.execute('''
            hud=_PartyStatusHudPresenterLogic
            local nodes={}
            function hud:GetEntity(path) if not nodes[path] then nodes[path]=entity() end;return nodes[path] end
            hud:ApplyStatuses('player',1,{{statusId='POISON',polarity='DEBUFF'},{statusId='SHIELD',polarity='BUFF'}},nil)
            for index,status in ipairs({'POISON','SHIELD'}) do
                local slot=hud:GetEntity(hud:MemberRootPath('player',1)..'/StatusStrip/Slot'..index)
                local icon=slot:GetChildByName('Icon').SpriteGUIRendererComponent
                assert(icon.ImageRUID==assetRows['STATUS.'..status..'.ICON'].ruid and icon.Type==ImageType.Simple)
                assert(icon.Color.r==1 and icon.Color.g==1 and icon.Color.b==1 and icon.Color.a==1)
                assert(icon.PreserveSprite==PreserveSpriteType.None and icon.LocalPosition.x==0 and icon.LocalPosition.y==0)
                assert(slot.SpriteGUIRendererComponent.Color.r~=1)
            end
        ''')

    def test_portrait_resets_panel_tint_and_keeps_monster_identity(self):
        self.h.lua.execute('''
            local panel=entity()
            function p:Find() return panel end
            p.Records.monster={record={displayName='슬라임',hp=90,maxHp=100,mp=1,maxMp=3,
                avatar=false,visual={stand='monster-stand'}},data={stats={},effects={}}}
            p:Panel('Selected','monster')
            local portrait=panel:GetChildByName('Portrait')
            local renderer=portrait:GetChildByName('Monster').SpriteGUIRendererComponent
            assert(renderer.ImageRUID=='thumbnail://monster-stand')
            assert(renderer.Type==ImageType.Simple and renderer.PreserveSprite==PreserveSpriteType.AspectOnly)
            assert(renderer.Color==Color.white and renderer.LocalScale.x==1 and renderer.LocalPosition.y==0)
            assert(not portrait:GetChildByName('Avatar').Enable)
            renderer.Color={r=.1,g=.1,b=.1,a=.23};renderer.Type=1
            p:Panel('Selected','monster')
            assert(renderer.Color==Color.white and renderer.Type==ImageType.Simple,'cached portraits still reset tint')
            p.Records.monster.record.visual.stand='next-monster'
            p.Records.other=p.Records.monster
            p:Panel('Selected','other')
            assert(renderer.ImageRUID=='thumbnail://next-monster')
        ''')

    def test_icon_row_centers_visible_slots_and_hangs_under_the_lowest_gauge(self):
        # 2026-10-18: characters no longer wear the row over the head; every unit hangs it 4px under its lowest
        # gauge (party: mana bar, monsters and rival squads: HP bar), whatever the sprite height.
        self.h.load_class('PlacementCombatPresenterLogic', only={'WriteActorPosition'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMonsterPose'})
        self.h.lua.execute('''
            local actor,hp,cue=entity(),entity(),entity()
            local strip=hp:GetChildByName('InspectionStrip')
            gauges(hp,true)
            local rows={}
            for count=1,7 do
                rows[count]={skillId='POISON',kind='DEBUFF',count=1,cap=0}
                p:RenderSlots(strip,'monster',rows,1,5,true)
                assert(strip.UITransformComponent.RectSize.x==math.min(count,5)*38-2)
            end
            -- Full fitted image bounds include tall hats; no avatar-specific 2/3 shortcut.
            for _,geometry in ipairs({{74,0,1,false,74},{159.8,0,1,true,159.8},
                {200,.5,1.5,false,150},{159.8,0,1.5,true,239.7}}) do
                actor.UITransformComponent.RectSize=Vector2(88,geometry[1])
                actor.UITransformComponent.Pivot=Vector2(.5,geometry[2])
                actor.UITransformComponent.UIScale=Vector2(1,geometry[3])
                actor.AvatarGUIRendererComponent=geometry[4] and {} or nil
                local head=geometry[5]
                for _,pos in ipairs({Vector2(10,20),Vector2(-80,-50),Vector2(120,160)}) do
                    _PlacementCombatPresenterLogic:WriteActorPosition(actor,hp,cue,pos)
                    local h=hp.UITransformComponent.anchoredPosition
                    local s=strip.UITransformComponent.anchoredPosition
                    assert(h.x+s.x==pos.x,'strip centered on moving actor')
                    assert(math.abs(h.y+s.y-(pos.y-28-33-4-36))<.001,'icons 4px under the mana bar')
                    assert(strip.UITransformComponent.Pivot.y==0)
                    assert(cue.UITransformComponent.anchoredPosition.y>pos.y+head,'damage cue stays over the head')
                end
            end
            -- Without a shown mana bar the row hangs under the HP bar.
            hp:GetChildByName('MPBar').Enable=false
            _PlacementCombatPresenterLogic:WriteActorPosition(actor,hp,cue,Vector2(10,20))
            local h,s=hp.UITransformComponent.anchoredPosition,strip.UITransformComponent.anchoredPosition
            assert(math.abs(h.y+s.y-(20-28-20-4-36))<.001,'icons 4px under the HP bar')
        ''')

    def test_icon_row_ignores_rotated_scaled_and_shifted_monster_image(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'WriteActorPosition'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMonsterPose'})
        self.h.lua.execute('''
            local actor,hp,cue=entity(),entity(),entity()
            actor.UITransformComponent.RectSize=Vector2(200,80)
            actor.UITransformComponent.Pivot=Vector2(.5,0)
            actor.UITransformComponent.UIScale=Vector3(1.5,1,1)
            actor.UITransformComponent.UIRotation=Vector3(0,0,90)
            gauges(hp,false)
            local function check(expectedX,expectedY)
                _PlacementCombatPresenterLogic:WriteActorPosition(actor,hp,cue,Vector2(10,20))
                local strip=hp:GetChildByName('InspectionStrip').UITransformComponent
                local anchor=hp.UITransformComponent.anchoredPosition
                assert(math.abs(anchor.x+strip.anchoredPosition.x-expectedX)<.001)
                assert(math.abs(anchor.y+strip.anchoredPosition.y-expectedY)<.001,'rotation put icons inside image')
                assert(strip.Pivot.y==0)
            end
            -- The row follows the HP label, not the image: 4px under the HP bar for any image transform.
            check(10,20-28-20-4-100)
            actor.UITransformComponent.UIScale.x=-1.5;check(10,20-28-20-4-100)
            actor.UITransformComponent.UIScale.x=1.5
            actor.SpriteGUIRendererComponent.LocalScale=Vector2(1.2,2)
            actor.SpriteGUIRendererComponent.LocalPosition=Vector2(5,8)
            check(10,20-28-20-4-100)
        ''')

    def test_stationary_knockback_moves_overhead_and_damage_label_with_actor(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'WriteActorPosition','StartHitNudge','UpdateNudges'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ApplyMonsterPose','MonsterBasePosition'})
        self.h.lua.execute('''
            local mt={}
            Vector2=function(x,y) return setmetatable({x=x,y=y},mt) end
            mt.__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end
            mt.__mul=function(a,b) return Vector2(a.x*b,a.y*b) end
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            local actor,hp,cue=entity(),entity(),entity()
            gauges(hp,false)
            actor.UITransformComponent.RectSize=Vector2(88,74)
            actor.UITransformComponent.Pivot=Vector2(.5,0)
            actor.UITransformComponent.UIScale=Vector3(1,1,1)
            actor.UITransformComponent.anchoredPosition=Vector2(10,20)
            local presenter=_PlacementCombatPresenterLogic
            presenter:StartHitNudge({entity=actor,hpText=hp,cueText=cue},Vector2(1,1),10,1)
            presenter:UpdateNudges(.1)
            local position=actor.UITransformComponent.anchoredPosition
            local label=hp.UITransformComponent.anchoredPosition
            local strip=hp:GetChildByName('InspectionStrip').UITransformComponent
            assert(position.x==15 and position.y==25)
            assert(label.x+strip.anchoredPosition.x==position.x)
            assert(label.y+strip.anchoredPosition.y==position.y-28-20-4-100)
            assert(cue.UITransformComponent.anchoredPosition.x==position.x)
            presenter:UpdateNudges(1)
            assert(next(presenter.Nudges)==nil)
            assert(actor.UITransformComponent.anchoredPosition.x==10 and hp.UITransformComponent.anchoredPosition.x==10)
        ''')

    def test_passive_strip_deduplicates_allied_battle_including_old_replay_but_preserves_preview(self):
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={'ShowPassiveIcon'})
        self.h.lua.execute('''
            local effects=_PlacementCombatEffectsPresenterLogic
            local cloned=0
            function effects:ClonePassiveSprite() cloned=cloned+1;return entity() end
            local record={team='PARTY'}
            local visual={iconRuid='verified'}
            p.Active=true;p.Records={party={record=record,data={effects={}}}}
            effects:ShowPassiveIcon(record,'test',visual);assert(cloned==0)
            effects:ShowPassiveIcon({team='PARTY'},'test',visual);assert(cloned==1,'preview is not inspection-owned')
            p.Records.party.data=nil
            effects:ShowPassiveIcon(record,'test',visual);assert(cloned==1,'old allied replay must not restore overhead skills')
            local monster={team='MONSTER'}
            p.Records.monster={record=monster,data=nil}
            effects:ShowPassiveIcon(monster,'test',visual);assert(cloned==2,'old enemy replay keeps its fallback')
        ''')

    def test_applied_status_keeps_skill_identity_through_projection(self):
        self.h.lua.execute('''
            _CombatFormulaLogic={ReduceStatusDuration=function(_,n) return n end}
            _HeadlessCombatResultLogic={PushCue=function() end}
            local source={id='caster'}
            local target={id='victim',alive=true,hp=100,statuses={}}
            local id='skill_monster_mon_evil_eye'
            _HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect(source,target,
                {statusId='STUN',durationTicks=10,skillId=id},{},1,10000)
            local snapshot=_CombatInspectionProjectionLogic:Build(target,{},1)
            assert(snapshot.effects[1].skillId==id)
            assert(p:Visual(snapshot.effects[1].skillId).iconRuid==skillRows[id].iconRuid)
            _HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect(source,target,
                {statusId='SLOW',durationTicks=10},{},1,10000)
            assert(target.statuses.SLOW.skillId==nil,'legacy status remains status-addressable')
            _HeadlessCombatDamageResolutionLogic:AddTemporaryStatus(source,target,
                {kind='TEMP_DAMAGE_DONE',durationTicks=10,valueBp=1000,skillId='skill_monster_mon_manon'},{},1)
            assert(target.statuses.TEMP_DAMAGE_DONE.skillId=='skill_monster_mon_manon')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
