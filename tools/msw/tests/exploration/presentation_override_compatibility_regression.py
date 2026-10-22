"""Only two red-drake art overrides: host compatibility, not native frames or account rollback."""
import csv
import io
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

LIVE_BASE = "a23a64a6a1805e506e95f4705924e4008c46e1fd"
CATALOGS = "RootDesk/MyDesk/Data/Catalogs/"
MONSTER = "mon_red_drake"
OVERRIDES = ("ACTOR:mon_red_drake", "HUD:mon_red_drake:HP")


def rows(name, baseline=False):
    path = CATALOGS + name + ".csv"
    raw = (subprocess.check_output(["git", "show", LIVE_BASE + ":" + path], cwd=ROOT)
           if baseline else (ROOT / path).read_bytes())
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def selected(name, column, value, baseline=False):
    return [row for row in rows(name, baseline) if row[column] == value]


class PresentationOverrideCompatibility(unittest.TestCase):
    def setUp(self):
        self.assertEqual(os.environ.get("DE_RESILIENCE_LIVE_BASE", LIVE_BASE), LIVE_BASE,
                         "This exact review cannot authorize a different live baseline")
        self.h = create_harness()
        for name in ("CombatVisualPresetCatalogLogic", "CombatVisualPresetLogic"):
            self.h.load_class(name)
        self.h.lua.globals().preset_rows = self.h.lua.table_from(rows("CombatVisualPresetData"), recursive=True)
        self.h.lua.execute("""
            ioCalls=0
            local function blocked() ioCalls=ioCalls+1;error('unexpected native I/O') end
            _DataStorageService=setmetatable({}, {__index=function() return blocked end})
            _ResourceService=setmetatable({}, {__index=function() return blocked end})
            local http=_HttpService
            _HttpService=setmetatable({JSONEncode=http.JSONEncode,JSONDecode=http.JSONDecode},
                {__index=function() return blocked end})
            function tablePort(values)
                return {GetRowCount=function() return #values end,
                    GetCell=function(_,i,key) return values[i][key] end}
            end
            _DataService={GetTable=function(_,name)
                assert(name=='CombatVisualPresetData',name)
                return tablePort(preset_rows)
            end}
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Environment={IsMakerPlay=function() return false end,IsPublishedPlay=function() return true end}
            c,p=_CombatVisualPresetCatalogLogic,_CombatVisualPresetLogic
        """)

    def test_a23_monster_definitions_and_owned_skill_identifiers_remain_exact(self):
        contracts = (
            ("MonsterFullData", "monsterId", MONSTER, 1),
            ("MonsterVisualData", "monsterId", MONSTER, 1),
            ("MonsterSkillData", "skillId", "skill_monster_mon_red_drake", 1),
            ("MonsterDropData", "monsterId", MONSTER, 4),
            ("SkillLegacyPoolData", "candidateId", "skill_monster_mon_red_drake", 1),
        )
        for name, column, value, count in contracts:
            with self.subTest(catalog=name):
                old, current = selected(name, column, value, True), selected(name, column, value)
                self.assertEqual(len(old), count)
                if name == "MonsterDropData":
                    # 0bf5bfa52 intentionally lowered the normal-monster mastery stone rate 1200->800 for
                    # every monster (balance, not the art exception); every other field stays exact.
                    old = [dict(row, chanceBp="800") if row["entryId"] == "mastery_stone" and row["chanceBp"] == "1200"
                           else row for row in old]
                self.assertEqual(current, old, "Required gameplay/ownership definitions cannot use the art exception")
        old_presets = {row["presetKey"]: row for row in rows("CombatVisualPresetData", True)}
        current_presets = {row["presetKey"]: row for row in rows("CombatVisualPresetData")}
        for key in OVERRIDES:
            self.assertIn(key, old_presets)
            self.assertNotIn(key, current_presets)

        self.h.load_class("DungeonContentRepositoryParseLogic")
        self.h.load_class("DungeonContentRepositoryLoaderLogic", only={"BuildMonsterCatalog"})
        self.h.load_class("PresentationAssetCatalogLogic", only={"LoadMonsterVisualCatalog", "IsPlainRuid"})
        for label, baseline in (("old", True), ("current", False)):
            for name, suffix in (("MonsterFullData", "monsters"), ("MonsterVisualData", "visuals")):
                self.h.lua.globals()[label + "_" + suffix] = self.h.lua.table_from(
                    selected(name, "monsterId", MONSTER, baseline), recursive=True)
        self.h.lua.execute("""
            local old,current={ContentThemes={LAVA={}},ContentThemeAliases={}},
                {ContentThemes={LAVA={}},ContentThemeAliases={}}
            assert(_DungeonContentRepositoryLoaderLogic:BuildMonsterCatalog(old,tablePort(old_monsters)).ok)
            assert(_DungeonContentRepositoryLoaderLogic:BuildMonsterCatalog(current,tablePort(current_monsters)).ok)
            assert(_HttpService:JSONEncode(old.Monsters.mon_red_drake)
                ==_HttpService:JSONEncode(current.Monsters.mon_red_drake))
            local a=_PresentationAssetCatalogLogic:LoadMonsterVisualCatalog(tablePort(old_visuals))
            local b=_PresentationAssetCatalogLogic:LoadMonsterVisualCatalog(tablePort(current_visuals))
            assert(a.ok and b.ok and b.monsterEntries.mon_red_drake.modelId=='mob/6130100.img')
            assert(_HttpService:JSONEncode(a.monsterEntries.mon_red_drake)
                ==_HttpService:JSONEncode(b.monsterEntries.mon_red_drake))
            assert(ioCalls==0)
        """)

    def test_missing_exact_overrides_use_identity_without_gameplay_mutation_or_io(self):
        self.h.lua.execute("""
            c:EnsureLoaded()
            for _,key in ipairs({'ACTOR:mon_red_drake','HUD:mon_red_drake:HP'}) do
                assert(c.Presets[key]==nil)
                local v=c:Get(key)
                assert(v.x==0 and v.y==0 and v.scaleX==1 and v.scaleY==1 and v.rotation==0)
                v.y=900
                assert(c:Get(key).y==0,'detached fallback must not install a mutable override')
            end
            assert(c:GetMonsterPlayRate('mon_red_drake')==1)
            local saved={monsterId='mon_red_drake',cell=7,hp=450,maxHp=450,attack=31,attackIntervalMs=1100,
                sourceIndex=2,dropContext='BASE',battleKey='saved-battle',quantity=3}
            local raw=_HttpService:JSONEncode(saved)
            local r=_HttpService:JSONDecode(raw)
            r.avatar=false
            r.entity={Id='drake',UITransformComponent={anchoredPosition=Vector2(200,100),
                RectSize=Vector2(88,74),Pivot=Vector2(.5,0),UIScale=Vector3(1,1,1),UIRotation=Vector3(0,0,0)}}
            local hp={UITransformComponent={},GetChildByName=function() return nil end}
            for i=1,3 do
                p:Register(r,Vector2(88,74))
                assert(r.entity.UITransformComponent.RectSize.x==88 and r.entity.UITransformComponent.RectSize.y==74)
                local pos=p:ActorPosition(r.entity,Vector2(200,100))
                assert(pos.x==200 and pos.y==100)
                local base=p:BasePosition(r.entity)
                assert(base.x==200 and base.y==100)
                p:LayoutHud(r.entity,hp,nil,pos)
                assert(hp.UITransformComponent.anchoredPosition.x==200 and hp.UITransformComponent.anchoredPosition.y==72)
                assert(hp.UITransformComponent.UIScale.x==1 and hp.UITransformComponent.UIRotation.z==0)
                for k,v in pairs(saved) do assert(r[k]==v,k) end
                assert(_HttpService:JSONEncode(saved)==raw)
                p:Unregister(r)
                assert(p.Actors.drake==nil)
            end
            assert(ioCalls==0)
        """)

    def test_published_draft_cannot_restore_removed_overrides_or_commit_them(self):
        self.h.lua.execute("""
            c:EnsureLoaded()
            local original=c.Presets
            c.PreviewActive=true
            c.Draft={['ACTOR:mon_red_drake']={x=9,y=-16,scaleX=2,scaleY=3,rotation=40,playRate=.3},
                ['HUD:mon_red_drake:HP']={x=8,y=20,scaleX=4,scaleY=5,rotation=90}}
            Environment.IsMakerPlay=function() return true end
            for _,key in ipairs({'ACTOR:mon_red_drake','HUD:mon_red_drake:HP'}) do
                local v=c:Get(key)
                assert(v.x==0 and v.y==0 and v.scaleX==1 and v.scaleY==1 and v.rotation==0)
            end
            assert(c:GetMonsterPlayRate('mon_red_drake')==1)
            c:Commit(c.Draft,{monsterId='another-id'})
            assert(c.Presets==original and c.Scene.monsterId=='mon_red_drake')
            -- The same draft is observable only after switching this host port to unpublished Maker.
            Environment.IsPublishedPlay=function() return false end
            assert(c:Get('ACTOR:mon_red_drake').x==9 and c:Get('HUD:mon_red_drake:HP').y==20)
            assert(c:GetMonsterPlayRate('mon_red_drake')==.3 and ioCalls==0)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
