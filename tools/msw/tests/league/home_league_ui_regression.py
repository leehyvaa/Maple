"""Authored HOME templates + real mLua pool/layout/render methods; no Maker emulation."""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"


class HomeLeagueUIRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        code = r"""
const assert = require('node:assert/strict');
const {UIBuilder} = require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {apply} = require('./tools/msw/builders/patch_headquarters_entity_budget.cjs');
const b = UIBuilder.read('ui/HeadquartersUI.ui');
const prefix = 'ScreenRoot/Window/ContentRoot/HOME/LeaguePanel';
const initial = b.listEntities().length;
apply(b); apply(b);
assert.equal(b.listEntities().length, initial, 'budget patch must preserve all restored parts');
assert(b.find('ScreenRoot/Window/ObjectivesButton/ThemeIcon'));
const entities = b.listEntities().filter(e => e.path.startsWith('/ui/HeadquartersUI/'+prefix+'/'));
assert.equal(entities.filter(e => /Template$/.test(e.name)).length, 6);
assert.equal(entities.filter(e => /^Column/.test(e.name) && e.enable).length, 5);
console.log(JSON.stringify(entities.map(e => ({name:e.name, pos:e.pos, size:e.size,
  sprite:!!b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent'),
  text:!!b.getComponent(e.path,'MOD.Core.TextGUIRendererComponent')}))));
"""
        output = subprocess.check_output(["node", "-e", code], cwd=ROOT, encoding="utf-8")
        cls.entities = json.loads(output.strip().splitlines()[-1])

    def test_pool_keeps_columns_and_does_not_rescale_on_refresh(self):
        h = create_harness()
        h.load_class("HeadquartersLeaguePresenterLogic", {"EnsureRows", "RenderRows", "ResolveDisplayRows", "FormatTeamName", "FormatScore"})
        h.load_class("UISafeContentLayoutLogic", {"ResizeTree"})
        h.lua.globals().templateJson = json.dumps(self.entities)
        h.lua.execute(r'''
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            function DataRef(value) return value end
            paths = {}; cloneCount = 0
            panel = {Name='LeaguePanel', children={}}
            function panel:GetChildByName(name) return self.children[name] end
            _EntityService={GetEntityByPath=function(self,path) return paths[path] end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return '위' end}
            _LeagueEmblemCatalogLogic={GetEmblemRuid=function() return 'emblem' end}
            local prefix='/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeaguePanel'
            paths[prefix]=panel
            function add(spec, name)
                local entity={Name=name,Id=name,Parent=panel,Enable=false}
                entity.UITransformComponent={anchoredPosition=Vector2(spec.pos[1],spec.pos[2]),
                    RectSize=Vector2(spec.size[1],spec.size[2]),AnchorsMin=Vector2(0,1),AnchorsMax=Vector2(0,1)}
                entity.Children={ToTable=function() return {} end}
                if spec.text then entity.TextGUIRendererComponent={Text=''} end
                if spec.sprite then entity.SpriteGUIRendererComponent={} end
                function entity:Clone(newName) cloneCount=cloneCount+1 return add(spec,newName) end
                panel.children[name]=entity;paths[prefix..'/'..name]=entity
                return entity
            end
            for _,spec in ipairs(_HttpService:JSONDecode(templateJson)) do add(spec,spec.name) end
            local presenter=_HeadquartersLeaguePresenterLogic
            presenter.RowCount=12; presenter.RowPathPrefix=prefix..'/Row'
            presenter:EnsureRows()
            assert(cloneCount==72, 'each row needs five text columns and an emblem')
            local layout=_UISafeContentLayoutLogic;layout.Geometry={}
            for _,factor in ipairs({1.3,0.8,1.0,1.3}) do
                for _,entity in pairs(panel.children) do layout:ResizeTree(entity,factor,{},false) end
                local first=panel.children.Row1.UITransformComponent
                local last=panel.children.Row12.UITransformComponent
                local width,x=first.RectSize.x,first.anchoredPosition.x
                assert(math.abs(width-924*factor)<0.01)
                assert(math.abs(x-26*factor)<0.01)
                assert(first.anchoredPosition.y-last.anchoredPosition.y==11*54)
                presenter:EnsureRows()
                assert(cloneCount==72, 'refresh must reuse the pool')
                assert(first.RectSize.x==width and first.anchoredPosition.x==x, 'refresh reset fitted geometry')
            end
            presenter:RenderRows({standings={{rank=1,displayName='긴 원정대 이름',played=30,points=91,performance=123456,isPlayer=true}}})
            assert(panel.children.Row1.TextGUIRendererComponent.Text=='1위')
            assert(panel.children.Row1Name.TextGUIRendererComponent.Text=='긴 원정대 이름')
            assert(panel.children.Row1Played.TextGUIRendererComponent.Text=='30')
            assert(panel.children.Row1Points.TextGUIRendererComponent.Text=='91')
            assert(panel.children.Row1Score.TextGUIRendererComponent.Text=='123,456')
            assert(panel.children.Row1.SpriteGUIRendererComponent.Enable)
            assert(not panel.children.Row2Emblem.Enable)
            assert(panel.children.Row2Score.TextGUIRendererComponent.Text=='')
        ''')

    def test_dynamic_objective_copy_is_translated_and_registered(self):
        with (DATA / "LocaleLiveServiceData.csv").open(encoding="utf-8-sig", newline="") as source:
            rows = {row["Key"]: row for row in csv.DictReader(source)}
        with (DATA / "ContentLocaleKeys.csv").open(encoding="utf-8-sig", newline="") as source:
            registered = {row["localeKey"] for row in csv.DictReader(source)}
        keys = "achievements_summary claim_all claim_short claim_success claimed completed gold in_progress locked points reset_hint retry sort_hint".split()
        for suffix in keys:
            key = "ui.p2.objectives." + suffix
            self.assertIn(key, registered)
            for language in ("ko", "en"):
                self.assertTrue(rows[key][language].strip(), (key, language))
        self.assertEqual(rows["ui.p2.objectives.points"]["en"], " pts")
        self.assertIn("\n", rows["ui.p2.objectives.sort_hint"]["ko"])


if __name__ == "__main__":
    unittest.main()
