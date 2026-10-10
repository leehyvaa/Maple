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
        # The identity -> grade rule lives in the catalog; only its row lookup is stubbed below.
        self.h.load_class('GrowthItemCatalogLogic',only={'LevelGrade','ResolveItemGrade','GradeOrder'})
        self.h.load_class('PresentationAssetCatalogLogic',only={'LoadEquipmentAndAvatarVisuals','GetEquipmentVisual','IsPlainRuid','CopyValue'})
        self.lua=self.h.lua
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/EquipmentVisualData.csv').open(encoding='utf-8-sig',newline='') as data:
            rows=list(csv.DictReader(data))
        self.lua.globals().equipmentRows=self.lua.table_from(rows,recursive=True)
        self.lua.execute('''
            Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y)return {x=x,y=y}end})
            Color=setmetatable({FromHexCode=function(hex)
                return {r=tonumber(hex:sub(2,3),16)/255,g=tonumber(hex:sub(4,5),16)/255,b=tonumber(hex:sub(6,7),16)/255,a=1}
            end},{__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a}end})
            catalog=_PresentationAssetCatalogLogic
            catalog.IsServer=function()return false end
            catalog.EnsureLoaded=function()return true end
            local result=catalog:LoadEquipmentAndAvatarVisuals({GetRowCount=function()return #equipmentRows end,
                GetCell=function(_,row,key)return equipmentRows[row][key] or '' end})
            assert(result.ok)
            catalog.EquipmentVisuals=result.equipmentVisuals;catalog.EquipmentVisualAliases=result.equipmentVisualAliases
            _EquipmentCatalogLogic={Get=function()error('server-only catalog called by client')end}
            _MonsterSkillCatalogLogic={Get=function(_,id)return {grade='LEGENDARY'}end}
            _GrowthItemCatalogLogic.GetSnapshot=function()return {}end
            _GrowthItemCatalogLogic.Resolve=function(_,_,id)return {visualGrade=id=='rare_material' and 'RARE' or 'COMMON'}end
            _UILogic={SetSiblingIndex=function()end}
            function icon()
                local frame={Enable=false,UITransformComponent={RectSize=Vector2(1,1)},children={}}
                for _,name in ipairs({'Top','Bottom','Left','Right','TopRight','TopLeft','BottomLeft','BottomRight'})do
                    local points={Count=0,writes=0}
                    function points:Clear()for i=self.Count,1,-1 do self[i]=nil end;self.Count=0;self.writes=self.writes+1 end
                    function points:Add(p)self.Count=self.Count+1;self[self.Count]=p end
                    frame.children[name]={UITransformComponent={},PolygonGUIRendererComponent={Points=points,Color={r=0,g=0,b=0,a=1}}}
                end
                function frame:GetChildByName(name)return self.children[name]end
                local raster={Width=1,Height=1,pixels={},writes=0}
                function raster:GetPixel(x,y)return self.pixels[(y-1)*self.Width+x] or {r=0,g=0,b=0,a=0}end
                function raster:ResetWithColors(w,h,pixels)self.Width=w;self.Height=h;self.pixels=pixels;self.writes=self.writes+1 end
                frame.PixelGUIRendererComponent=raster
                local slot={Name='ItemSlot',UITransformComponent={RectSize=Vector2(112,112)}}
                local e={Name='Icon',Parent=slot,Enable=true,UITransformComponent={RectSize=Vector2(84,84)},frame=frame}
                frame.Parent=slot
                function slot:GetChildByName(name)return name=='GradeFrame' and frame or nil end
                function e:GetChildByName(name)return nil end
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
                local p=e.frame.PixelGUIRendererComponent
                assert(e.frame.Enable and p.Width>=16)
                assert(e.frame.UITransformComponent.RectSize.x==108)
                local color=Color.FromHexCode(hex)
                assert(p.Height==17 and e.frame.UITransformComponent.RectSize.y==17)
                assert(e.frame.UITransformComponent.anchoredPosition.y==-42.5,'strip lowered by one UI pixel')
                local cx=math.ceil(p.Width/2)
                local lastAlpha=1
                for y=1,p.Height do
                    local pixel=p:GetPixel(cx,y)
                    assert(pixel.a<=lastAlpha,'gradient must fade upward');lastAlpha=pixel.a
                    assert(pixel.r>=color.r and pixel.g>=color.g and pixel.b>=color.b,'upper strip is lightened')
                    if y>=7 then
                        for x=1,p.Width do assert(p:GetPixel(x,y).a==pixel.a,'straight upper gradient')end
                    end
                end
                assert(p:GetPixel(1,1).a==0 and p:GetPixel(p.Width,1).a==0,'rounded lower corners')
                assert(p:GetPixel(4,1).a>0 and p:GetPixel(4,1).a<0.96,'antialiased lower arc')
                for y=1,6 do for x=1,6 do
                    assert(p:GetPixel(x,y).a==p:GetPixel(p.Width-x+1,y).a,'symmetric corners')
                end end
                assert(p:GetPixel(cx,1).r==color.r and p:GetPixel(cx,1).a==0.96,'saturated bottom')
                assert(p:GetPixel(cx,5).a==0.96,'solid lower third')
                assert(p:GetPixel(cx,10).a>0 and p:GetPixel(cx,10).a<0.55,'fainter middle; previous alpha was about 0.698')
                assert(p:GetPixel(cx,p.Height).a==0,'transparent top')
                local writes=p.writes;grade:ApplyStripe(e,key);assert(p.writes==writes,'unchanged frame rebuilt')
            end
            grade:ApplyItemStripe(e,'','',0);assert(not e.frame.Enable)
            grade:ApplyItemStripe(e,'high_mana_stone','',0);assert(e.frame.Enable)
            assert(e.SpriteGUIRendererComponent==nil,'item art must not be tinted')
        ''')

    def test_icon_resizing_does_not_change_border_but_slot_resizing_does(self):
        self.lua.execute('''
            assert(grade:ResolveGrade('low_mana_stone','',0)=='COMMON')
            assert(grade:ResolveGrade('mid_mana_stone','',0)=='RARE')
            assert(grade:ResolveGrade('high_mana_stone','',0)=='EPIC')
            assert(grade:ResolveGrade('skill_stone.example','SKILL_STONE',0)=='LEGENDARY')
            assert(grade:ResolveGrade('rare_material','MATERIAL',0)=='RARE')
            local e=icon();grade:ApplyStripe(e,'EPIC')
            local oldWrites=e.frame.PixelGUIRendererComponent.writes
            e.UITransformComponent.RectSize=Vector2(22,32);grade:ApplyStripe(e,'EPIC')
            assert(e.frame.UITransformComponent.RectSize.x==108 and e.frame.UITransformComponent.RectSize.y==17)
            assert(e.frame.PixelGUIRendererComponent.writes==oldWrites,'icon fitting changed border')
            e.Parent.UITransformComponent.RectSize=Vector2(160,96);grade:ApplyStripe(e,'EPIC')
            assert(e.frame.UITransformComponent.RectSize.x==156 and e.frame.UITransformComponent.RectSize.y==15)
            local p=e.frame.PixelGUIRendererComponent
            local cx=math.ceil(p.Width/2)
            assert(p.Width==156 and p.Height==15,'one raster pixel per UI pixel')
            assert(e.frame.UITransformComponent.anchoredPosition.y==-35.5,'resized lowered bottom alignment')
            assert(p:GetPixel(cx,1).a==0.96 and p:GetPixel(cx,p.Height).a==0)
        ''')

    def test_single_item_details_cannot_acquire_a_grid_border(self):
        self.lua.execute('''
            local panel={Name='Detail'};local e={Name='Icon',Parent=panel,UITransformComponent={RectSize=Vector2(130,130)}}
            function panel:GetChildByName()return nil end
            function e:GetChildByName()return nil end
            assert(grade:GetGradeFrame(e)==nil)
            grade:ApplyItemStripe(e,'high_mana_stone','',0)
            assert(e.children==nil and e.frame==nil,'single-item presentation must stay undecorated')
        ''')

    def test_motion_content_keeps_yesterday_stripe_dimensions_when_native_cell_is_fitted(self):
        self.lua.execute('''
            local e=icon()
            e.Parent.Name='MotionContent'
            e.Parent.Parent={Name='FittedCell',UITransformComponent={RectSize=Vector2(83.4,83.4)}}
            grade:ApplyStripe(e,'RARE')
            assert(e.frame.UITransformComponent.RectSize.x==108)
            assert(e.frame.UITransformComponent.RectSize.y==17)
            assert(e.frame.UITransformComponent.anchoredPosition.y==-42.5)
            assert(e.frame.PixelGUIRendererComponent.Width==108)
        ''')

    def test_mail_grid_hides_currency_unknown_and_empty_rows(self):
        self.h.load_class('MailboxUILogic',only={'ApplyAttachmentCell','BuildAttachmentRows'})
        self.lua.execute('''
            _GrowthItemCatalogLogic.Resolve=function(_,_,id)return id=='mastery_stone' and {visualGrade='EPIC'} or nil end
            _HttpService={JSONDecode=function()return {items={gold=1000,mastery_stone=2},wallet={gold=20},
                equipment={{templateId=equipmentRows[1].templateId,equipmentLevel=9}},paidDimensionCrystal=1}end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            local mail=_MailboxUILogic
            local e=icon();local slot=e.Parent;slot.TextGUIRendererComponent={}
            for _,row in ipairs(mail:BuildAttachmentRows({attachmentJson='fixture'}))do
                mail:ApplyAttachmentCell(slot,row)
                local expected=row.itemId=='mastery_stone' or row.kind=='EQUIPMENT'
                assert(e.frame.Enable==expected,'currency/unknown ID acquired grade: '..row.label)
            end
            mail:ApplyAttachmentCell(slot,nil)
            assert(not e.frame.Enable and not slot.Enable and slot.TextGUIRendererComponent.Text=='')
        ''')

if __name__=='__main__':unittest.main()
