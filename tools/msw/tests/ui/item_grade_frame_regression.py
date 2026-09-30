"""Execute the shared item border and public equipment-grade projection with native list ports."""
import csv
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class ItemGradeFrameRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('MasterDataValueLogic',only={'CopyValue'})
        self.h.load_class('ItemGradePresentationLogic')
        self.h.load_class('PresentationAssetCatalogLogic',only={'LoadEquipmentAndAvatarVisuals','GetEquipmentVisual','IsPlainRuid','CopyValue'})
        self.lua=self.h.lua
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/EquipmentVisualData.csv').open(encoding='utf-8-sig',newline='') as data:
            rows=list(csv.DictReader(data))
        self.lua.globals().equipmentRows=self.lua.table_from(rows,recursive=True)
        self.lua.execute('''
            Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y)return {x=x,y=y}end})
            Color={FromHexCode=function(hex)
                return {r=tonumber(hex:sub(2,3),16)/255,g=tonumber(hex:sub(4,5),16)/255,b=tonumber(hex:sub(6,7),16)/255,a=1}
            end}
            catalog=_PresentationAssetCatalogLogic
            catalog.IsServer=function()return false end
            catalog.EnsureLoaded=function()return true end
            local result=catalog:LoadEquipmentAndAvatarVisuals({GetRowCount=function()return #equipmentRows end,
                GetCell=function(_,row,key)return equipmentRows[row][key] or '' end})
            assert(result.ok)
            catalog.EquipmentVisuals=result.equipmentVisuals;catalog.EquipmentVisualAliases=result.equipmentVisualAliases
            _EquipmentCatalogLogic={Get=function()error('server-only catalog called by client')end}
            _MonsterSkillCatalogLogic={Get=function(_,id)return {grade='LEGENDARY'}end}
            _GrowthItemCatalogLogic={GetSnapshot=function()return {}end,
                Resolve=function(_,_,id)return {visualGrade=id=='rare_material' and 'RARE' or 'COMMON'}end}
            function LinePoint(position,color,width)return {Position=position,Color=color,Width=width}end
            function icon()
                local points={Count=0,writes=0}
                function points:Clear()for i=self.Count,1,-1 do self[i]=nil end;self.Count=0;self.writes=self.writes+1 end
                function points:Add(p)self.Count=self.Count+1;self[self.Count]=p end
                local frame={Enable=false,UITransformComponent={RectSize=Vector2(1,1)},LineGUIRendererComponent={Points=points}}
                local e={Enable=true,UITransformComponent={RectSize=Vector2(84,84)},frame=frame}
                function e:GetChildByName(name)return name=='GradeFrame' and self.frame or nil end
                return e
            end
            grade=_ItemGradePresentationLogic
        ''')

    def test_every_equipment_visual_and_alias_uses_public_template_level(self):
        self.lua.execute('''
            for _,row in ipairs(equipmentRows)do
                local expected=grade:LevelGrade(tonumber(row.equipmentLevel))
                assert(grade:ResolveGrade(row.templateId,'EQUIPMENT',0)==expected,row.templateId)
                assert(grade:ResolveGrade(row.legacyAlias,'EQUIPMENT',0)==expected,row.legacyAlias)
                assert(grade:ResolveGrade(row.templateId,'',0)==expected,'drop identity')
            end
        ''')

    def test_recycling_clears_border_and_recolors_all_five_grades_without_tinting_icon(self):
        self.lua.execute('''
            local e=icon()
            local expected={COMMON='#727272',RARE='#26986A',EPIC='#347ECC',LEGENDARY='#904ECB',ULTIMATE='#C69B2E'}
            for key,hex in pairs(expected)do
                grade:ApplyStripe(e,key)
                local p=e.frame.LineGUIRendererComponent.Points
                assert(e.frame.Enable and p.Count==32 and e.frame.LineGUIRendererComponent.Loop)
                assert(e.frame.UITransformComponent.RectSize.x==92)
                local color=Color.FromHexCode(hex)
                for i=1,p.Count do assert(p[i].Color.r==color.r and p[i].Color.g==color.g and p[i].Color.b==color.b)end
                local writes=p.writes;grade:ApplyStripe(e,key);assert(p.writes==writes,'unchanged frame rebuilt')
            end
            grade:ApplyItemStripe(e,'','',0);assert(not e.frame.Enable)
            grade:ApplyItemStripe(e,'high_mana_stone','',0);assert(e.frame.Enable)
            assert(e.SpriteGUIRendererComponent==nil,'item art must not be tinted')
        ''')

    def test_grade_identity_and_resized_floating_icon_keep_border_geometry(self):
        self.lua.execute('''
            assert(grade:ResolveGrade('low_mana_stone','',0)=='COMMON')
            assert(grade:ResolveGrade('mid_mana_stone','',0)=='RARE')
            assert(grade:ResolveGrade('high_mana_stone','',0)=='EPIC')
            assert(grade:ResolveGrade('skill_stone.example','SKILL_STONE',0)=='LEGENDARY')
            assert(grade:ResolveGrade('rare_material','MATERIAL',0)=='RARE')
            local e=icon();grade:ApplyStripe(e,'EPIC')
            e.UITransformComponent.RectSize=Vector2(22,32);grade:ApplyStripe(e,'EPIC')
            assert(e.frame.UITransformComponent.RectSize.x==30 and e.frame.UITransformComponent.RectSize.y==40)
            local minx,maxx,miny,maxy=1e9,-1e9,1e9,-1e9
            for _,p in ipairs(e.frame.LineGUIRendererComponent.Points)do
                minx=math.min(minx,p.Position.x);maxx=math.max(maxx,p.Position.x)
                miny=math.min(miny,p.Position.y);maxy=math.max(maxy,p.Position.y)
                assert(p.Width==1)
            end
            assert(minx==-14.5 and maxx==14.5 and miny==-19.5 and maxy==19.5)
        ''')

if __name__=='__main__':unittest.main()
