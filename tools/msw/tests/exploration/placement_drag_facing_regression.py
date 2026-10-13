"""Placement board: enemy tap receivers stay on their actor, and spawned actors face their side.

The enemy InspectTarget once used the builder's 1920x1080 stretch default, covering the whole
board above the allies so their drag never received UITouchDownEvent. The .ui check runs the
real UIBuilder; the facing check runs the authored Spawn with local engine ports.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

UI_CHECK = r'''
const { UIBuilder } = require(process.argv[1] + "/.claude/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const b = UIBuilder.read(process.argv[1] + "/ui/ExpeditionPresentationUI" + ".ui");
const grid = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/";
const rows = ["EnemySlimeTemplate", "RivalAvatarTemplate"].map((name) => {
  const t = b.getComponent(grid + name + "/InspectTarget", "MOD.Core.UITransformComponent");
  return { name, min: t.OffsetMin, max: t.OffsetMax, anchorsMin: t.AnchorsMin, anchorsMax: t.AnchorsMax };
});
process.stdout.write(JSON.stringify(rows));
'''


class PlacementDragFacingRegression(unittest.TestCase):
    def test_enemy_inspect_target_does_not_cover_the_board(self):
        out = subprocess.run(['node', '-e', UI_CHECK, str(ROOT)], capture_output=True, text=True, check=True)
        rows = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(len(rows), 2)
        for row in rows:
            # Stretch-to-actor with no margin: the receiver is exactly the actor rect.
            self.assertEqual((row['anchorsMin'], row['anchorsMax']), ({'x': 0, 'y': 0}, {'x': 1, 'y': 1}), row['name'])
            for key in ('min', 'max'):
                self.assertLessEqual(abs(row[key]['x']), 8, row)
                self.assertLessEqual(abs(row[key]['y']), 8, row)

    def test_spawned_allies_face_right_and_opponents_face_left(self):
        h = create_harness()
        h.load_class('PlacementCombatPresenterLogic', {'Spawn'})
        # Spawn registers each actor's authored art preset (identity for unauthored monster ids).
        h.load_class('CombatVisualPresetCatalogLogic')
        h.load_class('CombatVisualPresetLogic')
        h.lua.execute('''
            p=_PlacementCombatPresenterLogic
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            MapleAvatarBodyActionState={Stand='Stand'}
            PreserveSpriteType={None='None',AspectOnly='AspectOnly'}
            _UILogic={GetSiblingIndex=function() return 1 end}
            SpriteGUIAnimPlayerEndEvent='SpriteGUIAnimPlayerEndEvent'
            local function actor(flip)
                local e={Enable=false,Id=tostring(math.random()),UITransformComponent={},
                    AvatarGUIRendererComponent={FlipX=flip},SpriteGUIRendererComponent={FlipX=flip}}
                function e:GetChildByName() return nil end
                -- HP bars clone the authored InspectionStrip template when they lack one.
                function e:Clone(name) local c=actor(false); c.Name=name; return c end
                function e:AttachTo(parent) self.Parent=parent end
                return e
            end
            -- Pooled actors deliberately start with the opposite (stale) facing.
            allies={actor(false),actor(false),actor(false)}
            nodes={}
            function p:Find(path) if not nodes[path] then nodes[path]=actor(true) end return nodes[path] end
            function p:GetContext() return {GetPlacementAvatar=function(i) return allies[i] end} end
            function p:Render() end
            p._T,p.Units,p.PartyCount,p.MonsterCount={},{},0,0
            _PlacementCombatGridLogic={DefaultCell=function() return 1 end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _PlacementCombatEffectsPresenterLogic={ResetSkillEffect=function() end,MonsterState=function() end}
            _PresentationAssetCatalogLogic={GetMonsterVisual=function() return {} end}
            _AvatarAppearanceUILogic={Apply=function() end}
            _PartyStatusHudSinkLogic={RegisterLiveAnalysisMember=function() end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            _CombatInspectionPresenterLogic={Spawn=function() end}
            _PlacementCombatManaLogic={MaxMp=3}
            p:Spawn('default',{type='SPAWN',team='PARTY',unitId='party:1',cell=3})
            p:Spawn('default',{type='SPAWN',team='MONSTER',unitId='mob:1',cell=40,monsterId='m'})
            p:Spawn('default',{type='SPAWN',team='RIVAL',unitId='rival:1',cell=41,appearance={}})
            assert(allies[1].AvatarGUIRendererComponent.FlipX==true,'ally must face right')
            assert(p.Units['mob:1'].entity.SpriteGUIRendererComponent.FlipX==false,'monster must face left')
            assert(p.Units['rival:1'].entity.AvatarGUIRendererComponent.FlipX==false,'rival must face left')
            local mob=p.Units['mob:1'].entity
            assert(mob.SpriteGUIRendererComponent.PreserveSprite=='None')
            assert(mob.UITransformComponent.Pivot.x==.5 and mob.UITransformComponent.Pivot.y==0)
            assert(p.Units['mob:1'].monsterImageBox.x==88 and p.Units['mob:1'].monsterImageBox.y==74)
            -- Boss/normal reuse must clear prior image offsets and retain the two authored size limits.
            mob.UITransformComponent.Pivot=Vector2(.5,.5)
            mob.SpriteGUIRendererComponent.LocalPosition=Vector2(0,800)
            mob.SpriteGUIRendererComponent.LocalScale=Vector2(2,3)
            p.MonsterCount=0
            p:Spawn('default',{type='SPAWN',team='MONSTER',unitId='boss:1',cell=40,monsterId='manon',boss=true})
            assert(p.Units['boss:1'].entity==mob and mob.UITransformComponent.RectSize.x==176)
            assert(mob.UITransformComponent.RectSize.y==148 and mob.UITransformComponent.Pivot.y==0)
            assert(mob.SpriteGUIRendererComponent.LocalPosition.y==0 and mob.SpriteGUIRendererComponent.LocalScale.y==1)
            p.MonsterCount=0
            p:Spawn('default',{type='SPAWN',team='MONSTER',unitId='mob:2',cell=40,monsterId='slime'})
            assert(mob.UITransformComponent.RectSize.x==88 and mob.UITransformComponent.RectSize.y==74)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
