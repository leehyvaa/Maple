"""Check actual skill-stone presentation against live catalogs and recycled icons."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class SkillStoneIcons(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ItemIconFitLogic')
        for name, methods in [('GrowthItemCatalogLogic', {'GetSkillStoneVisual', 'ItemIconRuid', 'LevelGrade', 'ResolveItemGrade'}),
                              ('MonsterSkillCatalogLogic', {'Get'}),
                              ('SkillStoneIconPresentationLogic', {'Apply', 'Clear'}),
                              ('ItemGradePresentationLogic', {'ResolveGrade'})]:
            self.h.load_class(name, only=methods)
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as f:
            self.skills = list(csv.DictReader(f))
        manifest = json.loads((ROOT / 'Assets/UI/SkillStones/manifest.json').read_text(encoding='utf-8'))
        self.ruids = {g['grade']: g['ruid'] for g in manifest['grades']}
        self.h.lua.globals().rules = self.h.lua.table_from({s['skillId']: s for s in self.skills}, recursive=True)
        self.h.lua.globals().gradeRuids = self.h.lua.table_from(self.ruids)
        self.h.lua.execute('''
            _MonsterSkillCatalogLogic.EnsureLoaded=function() return true end
            _MonsterSkillCatalogLogic.Rules=rules
            _MonsterSkillCatalogLogic.LegacyIds={skill_monster_old='skill_monster_mon_slime'}
            _MasterDataValueLogic={CopyValue=function(_,v) return v end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return gradeRuids[key:sub(16)] end,
                GetEquipmentVisual=function()return nil end}
            _GrowthItemCatalogLogic.Resolve=function() return {iconRuid='fallback'} end
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function DataRef(id) return {DataId=id} end
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            Color={white={r=1,g=1,b=1,a=1}};ImageType={Simple=0};PreserveSpriteType={None=0}
            function entity(children)
                local e={Enable=true,children=children or {},UITransformComponent={RectSize=Vector2(86,86)},SpriteGUIRendererComponent={}}
                function e:GetChildByName(name) return self.children[name] end
                return e
            end
            inset=entity({Image=entity()}); icon=entity({SkillStoneSkillIcon=inset})
        ''')

    def test_all_151_skills_use_their_own_grade_and_icon(self):
        self.assertEqual(len(self.ruids), 5)
        for skill in self.skills:
            item_id = 'skill_stone.' + skill['skillId']
            visual = self.h.lua.globals()._GrowthItemCatalogLogic.GetSkillStoneVisual(self.h.lua.globals()._GrowthItemCatalogLogic, item_id)
            self.assertEqual(visual['stoneRuid'], self.ruids[skill['grade']])
            self.assertEqual(visual['iconRuid'], skill['iconRuid'])
            self.h.lua.globals().itemId = item_id
            self.h.lua.execute('''
                assert(_ItemGradePresentationLogic:ResolveGrade(itemId,'SKILL_STONE',0)==rules[itemId:sub(13)].grade)
                assert(_SkillStoneIconPresentationLogic:Apply(icon,itemId))
                assert(inset.Enable and math.abs(inset.UITransformComponent.UIScale.x-46.44)<0.01)
                assert(inset.children.Image.SpriteGUIRendererComponent.ImageRUID.DataId==rules[itemId:sub(13)].iconRuid)
            ''')

    def test_recycled_slot_clears_nonstone_unknown_and_missing_icon(self):
        self.h.lua.execute('''
            assert(_SkillStoneIconPresentationLogic:Apply(icon,'skill_stone.skill_monster_mon_slime'))
            assert(not _SkillStoneIconPresentationLogic:Apply(icon,'mastery_stone'))
            assert(not inset.Enable and inset.children.Image.SpriteGUIRendererComponent.ImageRUID.DataId=='')
            assert(not _SkillStoneIconPresentationLogic:Apply(icon,'skill_stone.skill_monster_missing'))
            rules.skill_monster_mon_slime.iconRuid=''
            assert(_SkillStoneIconPresentationLogic:Apply(icon,'skill_stone.skill_monster_mon_slime'))
            assert(not inset.Enable)
            assert(not _SkillStoneIconPresentationLogic:Apply(nil,'skill_stone.skill_monster_mon_slime'))
        ''')

    def test_retired_alias_and_generic_fallback(self):
        self.h.lua.execute('''
            local visual=_GrowthItemCatalogLogic:GetSkillStoneVisual('skill_stone.skill_monster_old')
            assert(visual.skillId=='skill_monster_mon_slime' and visual.grade=='COMMON')
            assert(_GrowthItemCatalogLogic:ItemIconRuid({},'skill_stone.skill_monster_old')==gradeRuids.COMMON)
            assert(_GrowthItemCatalogLogic:ItemIconRuid({},'mastery_stone')=='fallback')
        ''')

    def test_mixed_death_drops_keep_identity_and_bind_matching_flight(self):
        self.h.load_class('PlacementCombatPresenterLogic', only={'PrepareDrops', 'ShowDeathDrops'})
        self.h.load_class('UIFloatingIconFxLogic', only={'ApplyDropItemIcon'})
        self.h.lua.execute('''
            _ItemGradePresentationLogic.ApplyItemStripe=function(_,e,id) e.gradeItemId=id end
            _GrowthItemCatalogLogic.GetSnapshot=function() return {} end
            _PlacementCombatEffectsPresenterLogic={BasicAttackVisual=function() return {projectileRuid='projectile',hitRuid='hit'} end,
                ResolveDropIcon=function(_,item) return item.templateId:sub(1,12)=='skill_stone.' and gradeRuids.COMMON or 'ore' end}
            _ResourceService={PreloadAsync=function(_,assets) preloaded=assets end}
            flights={};_UIFloatingIconFxLogic.PlayDrop=function(_,owner,root,template,ruid,origin,landing,turns)
                local seq=#flights+1;local visual=entity({SkillStoneSkillIcon=entity({Image=entity()})})
                table.insert(flights,{sequenceId=seq,visual=visual,clone=entity(),ruid=ruid})
                _UIFloatingIconFxLogic.ActiveByOwner[owner.Id]=flights
                return seq
            end
            local p=_PlacementCombatPresenterLogic
            p.DropRoot={Id='owner'};p.DropTemplate=entity()
            p:PrepareDrops({cues={{type='DEATH',unitId='mob',drops={
                {templateId='skill_stone.skill_monster_mon_slime',quantity=1},{templateId='low_ore',quantity=2},
                {templateId='skill_stone.skill_monster_mon_slime',quantity=0}}}}})
            assert(#p.DropIcons.mob==2)
            assert(p.DropIcons.mob[1].itemId=='skill_stone.skill_monster_mon_slime')
            local found=false;for _,ruid in ipairs(preloaded) do if ruid==rules.skill_monster_mon_slime.iconRuid then found=true end end
            assert(found)
            p:ShowDeathDrops('mob',{team='MONSTER',deathPosition={x=10,y=20}},false)
            assert(#flights==2)
            assert(flights[1].visual.children.SkillStoneSkillIcon.Enable)
            assert(not flights[2].visual.children.SkillStoneSkillIcon.Enable)
            assert(flights[1].clone.gradeItemId==nil and flights[2].clone.gradeItemId==nil,'standalone drops must not receive grid borders')
            local prior=#flights;p:ShowDeathDrops('mob',{team='MONSTER',deathPosition={x=10,y=20}},true)
            assert(#flights==prior)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
