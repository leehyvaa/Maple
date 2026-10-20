"""Single-select warehouse dropdowns preserve quantities, identities and tab preferences."""
import csv
import random
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class WarehouseBrowse(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('WarehousePresentationLogic', only={
            'IsEquipmentCategory', 'FilterKeys', 'IsFilterChecked', 'WeaponFilterKind', 'BrowseRows',
            'SetFilterValue', 'ToggleBrowseSort', 'BrowseCategory'})
        self.h.load_class('GrowthItemCatalogLogic', only={'LevelGrade', 'GradeOrder'})
        self.h.load_class('CombatSpatialCatalogLogic', only={'ResolveWeaponType'})
        self.h.lua.execute("""
            v=_WarehousePresentationLogic
            local category='WEAPON'
            v.Context={getCurrentTab=function()return v:IsEquipmentCategory(category) and 'EQUIPMENT' or 'GROWTH_ITEMS' end,
                getEquipmentBrowseSlot=function()return category end,getStorageCategory=function()return category end}
            function setCategory(value)category=value end
            v.IsWarehouse=function()return true end
            v.RefreshBrowse=function(_,clear)lastClear=clear end
            function choose(key)v.FilterOpen=true;v:SetFilterValue(key) end
            _GrowthItemCatalogLogic.ResolveItemGrade=function(_,id)return id end
        """)

    def test_weapon_catalog_all_four_choices_and_legacy_families(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv').open(encoding='utf-8-sig', newline='') as f:
            weapons=[dict(itemId=r['templateId'],templateId=r['templateId'],equipmentLevel=int(r['level']),count=7)
                     for r in csv.DictReader(f) if r['slot']=='WEAPON']
        self.h.lua.globals().rows=self.h.lua.table_from(weapons, recursive=True)
        self.h.lua.execute("""
            for _,row in ipairs(rows) do row.weaponType=_CombatSpatialCatalogLogic:ResolveWeaponType(row.templateId,'') end
            local keys=v:FilterKeys('WEAPON')
            assert(#keys==4 and table.concat(keys,',')=='ALL,SWORD,BOW,STAFF')
            for _,key in ipairs(keys) do
                choose(key);assert(not v.FilterOpen)
                local out=v:BrowseRows(rows,'WEAPON',true)
                local expected=0
                for _,row in ipairs(rows) do
                    if key=='ALL' or v:WeaponFilterKind(row.weaponType)==key then expected=expected+1 end
                end
                assert(#out==expected and #out>0)
                for i,row in ipairs(out) do
                    assert(row.count==7)
                    if i>1 then assert(out[i-1].equipmentLevel<=row.equipmentLevel) end
                end
                v:ToggleBrowseSort();out=v:BrowseRows(rows,'WEAPON',true)
                for i=2,#out do assert(out[i-1].equipmentLevel>=out[i].equipmentLevel) end
                v:ToggleBrowseSort()
            end
            assert(rows[1].itemId=='wp_rust_sword' and rows[1].count==7)
            assert(v:WeaponFilterKind('WAND')=='STAFF' and v:WeaponFilterKind('GREATSWORD')=='SWORD')
            choose('ALL');assert(#v:BrowseRows(rows,'WEAPON',true)==#rows)
        """)

    def test_single_grade_replaces_previous_and_six_tabs_are_independent(self):
        self.h.lua.execute("""
            local rows={{itemId='ULTIMATE',count=4},{itemId='EPIC',count=3},{itemId='COMMON',count=2},{itemId='RARE',count=1}}
            for _,category in ipairs({'CONSUMABLE','MATERIAL','SKILL_STONE'}) do
                setCategory(category);choose('RARE');choose('EPIC')
                local out=v:BrowseRows(rows,category,false)
                assert(#out==1 and out[1].itemId=='EPIC' and out[1].count==3)
                v:ToggleBrowseSort();choose('ALL');out=v:BrowseRows(rows,category,false)
                assert(#out==4 and out[1].itemId=='ULTIMATE' and out[4].itemId=='COMMON')
                choose('EPIC')
            end
            for _,category in ipairs({'ARMOR','ACCESSORY'}) do
                setCategory(category);choose('EPIC')
                local equipment={{equipmentLevel=1},{equipmentLevel=5},{equipmentLevel=6},{equipmentLevel=10}}
                local out=v:BrowseRows(equipment,category,true)
                assert(#out==2 and out[1].equipmentLevel==5 and out[2].equipmentLevel==6)
                v:ToggleBrowseSort();out=v:BrowseRows(equipment,category,true)
                assert(out[1].equipmentLevel==6)
            end
            setCategory('WEAPON');choose('BOW')
            assert(v.BrowseFilters.WEAPON=='BOW' and v.BrowseDescending.WEAPON==nil)
            assert(v.BrowseFilters.MATERIAL=='EPIC' and v.BrowseDescending.MATERIAL==true)
            assert(rows[1].itemId=='ULTIMATE' and rows[1].count==4)
        """)

    def test_empty_unknown_kind_stable_ties_and_invalid_callbacks(self):
        self.h.lua.execute("""
            local rows={{itemId='a',weaponType='SWORD',equipmentLevel=3},{itemId='b',weaponType='SWORD',equipmentLevel=3},
                {itemId='legacy',weaponType='DAGGER',equipmentLevel=1}}
            choose('BOW');assert(#v:BrowseRows(rows,'WEAPON',true)==0)
            choose('ALL');v:ToggleBrowseSort();local out=v:BrowseRows(rows,'WEAPON',true)
            assert(#out==3 and out[1].itemId=='a' and out[2].itemId=='b' and out[3].itemId=='legacy')
            choose('11');assert(v.BrowseFilters.WEAPON==nil)
            v.FilterOpen=false;v:SetFilterValue('SWORD');assert(v.BrowseFilters.WEAPON==nil)
            choose('SWORD');out=v:BrowseRows(rows,'WEAPON',true)
            assert(#out==2 and out[1].itemId=='a' and lastClear==true)
            v:ToggleBrowseSort();assert(lastClear==false)
        """)

    def test_ordered_rows_avoid_resorting_and_weapon_grade_work(self):
        self.h.lua.execute("""
            local sort, levelGrade = table.sort, _GrowthItemCatalogLogic.LevelGrade
            local sortCalls, comparisons, gradeCalls = 0, 0, 0
            table.sort = function(rows, compare)
                sortCalls = sortCalls + 1
                return sort(rows, function(a, b) comparisons = comparisons + 1; return compare(a, b) end)
            end
            _GrowthItemCatalogLogic.LevelGrade = function(self, level)
                gradeCalls = gradeCalls + 1
                return levelGrade(self, level)
            end
            local rows = {}
            for i=1,250 do rows[i]={itemId=tostring(i),equipmentLevel=i,weaponType='SWORD',count=7} end
            local out=v:BrowseRows(rows,'WEAPON',true)
            assert(out~=rows and #out==250 and sortCalls==0 and gradeCalls==0)
            for i,row in ipairs(out)do assert(row==rows[i] and row.count==7)end
            v.BrowseDescending.WEAPON=true
            out=v:BrowseRows(rows,'WEAPON',true)
            assert(sortCalls==1 and comparisons>0 and gradeCalls==0)
            for i,row in ipairs(out)do assert(row==rows[251-i])end
            v:BrowseRows(out,'WEAPON',true)
            assert(sortCalls==1,'already descending output should not sort again')
            -- Same input tables can change between renders: never reuse an ordering decision.
            v.BrowseDescending.WEAPON=false
            rows[125].equipmentLevel=0
            out=v:BrowseRows(rows,'WEAPON',true)
            assert(sortCalls==2 and out[1]==rows[125])
            assert(rows[1].itemId=='1' and rows[125].itemId=='125' and rows[125].count==7)
            v.BrowseFilters.ARMOR='COMMON'
            v:BrowseRows(rows,'ARMOR',true)
            assert(gradeCalls==250,'armor still needs its visual grade for filtering')
        """)

    def test_all_tabs_match_expected_order_without_mutating_inputs(self):
        rng = random.Random(81008)
        grade_rank = {'COMMON': 1, 'RARE': 2, 'EPIC': 3, 'UNIQUE': 4, 'LEGENDARY': 5, 'ULTIMATE': 6}
        weapon_family = {'SWORD': 'SWORD', 'GREATSWORD': 'SWORD', 'BOW': 'BOW',
                         'STAFF': 'STAFF', 'WAND': 'STAFF', 'ROD': 'STAFF', 'FOCUS': 'STAFF'}
        cases = 0
        for category in ('WEAPON', 'ARMOR', 'ACCESSORY', 'CONSUMABLE', 'MATERIAL', 'SKILL_STONE'):
            equipment = category in ('WEAPON', 'ARMOR', 'ACCESSORY')
            filters = ('ALL', 'SWORD', 'BOW', 'STAFF') if category == 'WEAPON' else ('ALL', *grade_rank)
            for size in (0, 1, 2, 9, 35, 250):
                rows = [dict(itemId=rng.choice((*grade_rank, 'UNKNOWN')), equipmentLevel=rng.choice((None, 1, 2, 3, 5, 7, 9)),
                             weaponType=rng.choice((*weapon_family, 'DAGGER', '')), count=index + 2, identity=index + 1)
                        for index in range(size)]
                def rank(row):
                    return (row['equipmentLevel'] or 1) if equipment else grade_rank.get(row['itemId'], 1)
                # Cover already ordered inputs, inversions, equal ranks and missing levels.
                if size == 35:
                    rows.sort(key=rank)
                if size == 250:
                    rows.sort(key=rank, reverse=True)
                source = self.h.lua.table_from(rows, recursive=True)
                for descending in (False, True):
                    for selected in filters:
                        def included(row):
                            level = row['equipmentLevel'] or 1
                            grade = ('ULTIMATE' if level >= 9 else 'LEGENDARY' if level >= 7 else
                                     'EPIC' if level >= 5 else 'RARE' if level >= 3 else 'COMMON')
                            key = weapon_family.get(row['weaponType'], row['weaponType']) if category == 'WEAPON' else (
                                grade if equipment else row['itemId'])
                            return selected == 'ALL' or selected == key
                        expected = sorted((row for row in rows if included(row)), key=rank, reverse=descending)
                        self.h.lua.globals().v.BrowseFilters[category] = selected
                        self.h.lua.globals().v.BrowseDescending[category] = descending
                        out = self.h.lua.eval('function(rows,category,equipment) return v:BrowseRows(rows,category,equipment) end')(
                            source, category, equipment)
                        self.assertEqual([out[i]['identity'] for i in range(1, len(out) + 1)], [r['identity'] for r in expected])
                        self.assertEqual([source[i]['identity'] for i in range(1, len(source) + 1)], [r['identity'] for r in rows])
                        self.assertEqual([out[i]['count'] for i in range(1, len(out) + 1)], [r['count'] for r in expected])
                        cases += 1
        self.assertEqual(cases, 468)

    def test_repeated_row_identity_keeps_legacy_last_ordinal_tie_order(self):
        self.h.lua.execute("""
            local a={itemId='a',equipmentLevel=3,weaponType='SWORD'}
            local b={itemId='b',equipmentLevel=3,weaponType='SWORD'}
            local rows={a,b,a}
            for _,descending in ipairs({false,true})do
                v.BrowseDescending.WEAPON=descending
                local out=v:BrowseRows(rows,'WEAPON',true)
                assert(out[1]==b and out[2]==a and out[3]==a,'tie order changed for repeated row identity')
                assert(rows[1]==a and rows[2]==b and rows[3]==a)
            end
            assert(#v:BrowseRows(nil,'WEAPON',true)==0)
        """)

class DropdownNativeBoundary(unittest.TestCase):
    def test_recycled_row_and_forwarded_click_use_explicit_component_lookup(self):
        h=create_harness()
        h.load_class('UIDropdown',only={'OnRefresh','OnClear','OnClickItem'})
        h.lua.execute('''
            local d=_UIDropdown
            local item={SetData=function(self,i,data)self.Index=i;self.Data=data end,
                Clear=function(self)self.Text.Text='' end}
            local e={TextGUIRendererComponent={Text='stale'},GetComponent=function(_,kind)
                assert(kind=='script.UIDropdownItem');return item end}
            d.DataList={{key='BOW',label='Bow'}}
            d.OnRefreshText=function(i,text)text.Text=d.DataList[i].label end
            d:OnRefresh(0,e);assert(item.Index==1 and item.Data.key=='BOW' and e.TextGUIRendererComponent.Text=='Bow')
            local selected,closed
            d.SetSelectedIndex=function(_,i,send)selected=i;assert(send)end
            d.CloseDropdown=function()closed=true end
            d:OnClickItem({Entity=e});assert(selected==1 and closed)
            d:OnClear(0,e);assert(e.TextGUIRendererComponent.Text=='')
        ''')

    def test_scaled_button_opens_above_and_connections_are_released(self):
        h=create_harness()
        h.load_class('UIDropdown',only={'SetGridViewPosition','OnEndPlay'})
        h.lua.execute('''
            local d=_UIDropdown
            _UIDropdownDirectionEnum={TOP=1,CENTER=2}
            FastVector2=function(x,y)return {x=x,y=y}end
            function isvalid(value)return value~=nil end
            local disconnected={}
            d.Btn={UITransformComponent={RectSize={x=560,y=88},UIScale={y=0.5}},
                DisconnectEvent=function(_,_,c)disconnected[#disconnected+1]=c end}
            d.GridView={UITransformComponent={RectSize={x=280,y=1},anchoredPosition={x=0,y=0}},
                GridViewComponent={OnRefresh=true,OnClear=true},
                DisconnectEvent=function(_,_,c)disconnected[#disconnected+1]=c end}
            d.DropdownDirection=1;d.GridViewHeight=184;d:SetGridViewPosition()
            local t=d.GridView.UITransformComponent
            assert(t.Pivot.y==0 and t.anchoredPosition.y==22 and t.RectSize.y==184)
            d.ButtonConnection='button';d.ItemConnection='item';d.IsInitialized=true
            d:OnEndPlay()
            assert(#disconnected==2 and disconnected[1]=='button' and disconnected[2]=='item')
            assert(d.GridView.GridViewComponent.OnRefresh==nil and d.GridView.GridViewComponent.OnClear==nil)
            assert(not d.IsInitialized and d.ButtonConnection==nil and d.ItemConnection==nil)
        ''')

    def test_first_open_refreshes_enabled_full_height_list_and_late_clear_keeps_ultimate(self):
        h=create_harness()
        h.load_class('UIDropdown',only={'OpenDropdown','OnRefresh','OnClear'})
        h.lua.execute('''
            local d=_UIDropdown
            FastVector2=function(x,y)return{x=x,y=y}end
            _UIDropdownDirectionEnum={TOP=1,CENTER=2}
            local rebound
            _TimerService={SetTimerOnce=function(_,fn)rebound=fn;return 1 end,ClearTimer=function()end}
            d.Btn={UITransformComponent={RectSize={y=44},UIScale={y=1}},GetChildByName=function()return nil end}
            local item={SetData=function(self,index,data)self.Index=index;self.Data=data end,
                Clear=function(self)self.Text.Text='' end}
            local e={TextGUIRendererComponent={Text=''},GetComponent=function()return item end}
            d.DataList={{},{},{},{},{},{label='Ultimate'}}
            d.GridView={Enable=false,UITransformComponent={RectSize={y=180},anchoredPosition={y=0}},
                Children={ToTable=function()return{}end},
                GridViewComponent={CellSize={y=44},Spacing={y=0},Padding={top=4,bottom=4}}}
            d.GridView.GridViewComponent.Refresh=function()
                assert(d.GridView.Enable and d.GridView.UITransformComponent.RectSize.y==272)
                d:OnRefresh(5,e)
            end
            d.OnRefreshText=function(index,text)text.Text=d.DataList[index].label end
            d.IsShowAll=true;d.DropdownDirection=1;d:OpenDropdown()
            assert(rebound~=nil);rebound()
            assert(item.Index==6 and e.TextGUIRendererComponent.Text=='Ultimate')
            d:OnClear(0,e) -- delayed clear from the previous pool binding
            assert(e.TextGUIRendererComponent.Text=='Ultimate')
            d:OnClear(5,e)
            assert(e.TextGUIRendererComponent.Text=='')
        ''')

class WarehouseBackdropOrdering(unittest.TestCase):
    def test_layout_and_later_header_pass_keep_opaque_surface_behind_shared_panels(self):
        h=create_harness()
        h.load_class('WarehousePresentationLogic',only={'ApplyWarehouseGeometry'})
        h.lua.execute('''
            local v=_WarehousePresentationLogic
            v.IsWarehouse=function()return true end
            Vector2=function(x,y)return {x=x,y=y}end
            RectOffset=function(l,r,t,b)return {left=l,right=r,top=t,bottom=b}end
            GridViewFixedType={ColumnCountFixed=0};ScrollBarVisibility={Hide=2}
            function isvalid(e)return e~=nil end
            local entities={}
            local function entity(key)
                if entities[key] then return entities[key] end
                local e={UITransformComponent={ownerName=key,RectSize={x=1480,y=760},anchoredPosition={x=0,y=-30}},
                    SpriteGUIRendererComponent={Enable=true}}
                entities[key]=e
                e.GetChildByName=function(_,name)return entity(key..'/'..name)end
                return e
            end
            v.Control=function(_,key)return entity(key)end
            local grid=entity('EquipmentTab/EquipmentGridPanel/EquipmentGrid')
            grid.GridViewComponent={FixedCount=1,CellSize={x=112,y=112},Spacing={x=8},
                Padding={left=4,right=4,top=4,bottom=4},Refresh=function()end}
            entity('GrowthItemsTab/GrowthItemScroll').GridViewComponent={FixedCount=1,CellSize={x=112,y=112},Spacing={x=8},
                Padding={left=4,right=4,top=4,bottom=4},Refresh=function()end}
            local order={'WarehousePanels','WarehouseHeader','LargeScreenSurface','EquipmentTab','WarehouseBrowse'}
            _UILogic={SetSiblingIndex=function(_,t,index)
                for i,key in ipairs(order) do if key==t.ownerName then table.remove(order,i);break end end
                table.insert(order,math.min(index,#order+1),t.ownerName)
            end}
            for i=1,3 do
                v:ApplyWarehouseGeometry()
                assert(order[1]=='LargeScreenSurface' and order[2]=='WarehousePanels')
                assert(not entities.WarehousePanels.SpriteGUIRendererComponent.Enable)
                assert(grid.GridViewComponent.FixedCount==10 and grid.GridViewComponent.Padding.left==0
                    and grid.GridViewComponent.ScrollBarVisible==2)
                assert(math.abs(10*grid.GridViewComponent.CellSize.x+9*10-grid.UITransformComponent.RectSize.x)<0.001)
                -- The shared chrome places WarehouseHeader at slot 2 on its later pass.
                _UILogic:SetSiblingIndex(entity('WarehouseHeader').UITransformComponent,2)
                assert(order[1]=='LargeScreenSurface' and order[2]=='WarehouseHeader' and order[3]=='WarehousePanels')
            end
        ''')

class WarehouseItemDetail(unittest.TestCase):
    def test_unusable_consumables_hide_action_without_losing_reason_or_quantity(self):
        h=create_harness()
        h.load_class('ExpeditionMaintenancePresenterLogic',only={'ApplyGrowthItemDetailCard'})
        h.lua.execute(r'''
            function isvalid(e)return e~=nil end
            _SlicedButtonPresentationLogic={NormalizeEntity=function()end}
            _SkillStoneIconPresentationLogic={Clear=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key=='ui.warehouse.detail.owned_count' and 'Owned: %s' or key end,
                FormatLegacy=function(_,text,args)return string.format(text,table.unpack(args))end}
            local count={TextGUIRendererComponent={Text=''}}
            local button={Entity={Enable=true,TextGUIRendererComponent={Text=''}},Enable=true}
            local root={GetChildByName=function(_,name)
                if name=='OwnedCount' then return count end
                if name=='UseActionButton' then return button.Entity end
            end}
            local view={storageCategory='CONSUMABLE',tooltipRoot=root,useActionButton=button,
                tooltipNameText={Text=''},useDetailText={Text=''}}
            local p=_ExpeditionMaintenancePresenterLogic
            for _,reason in ipairs({'USE_UNSUPPORTED','CHARACTER_REQUIRED'}) do
                local slot={kind='MASTERY',count=4,usable=false,disabledReason=reason,
                    detail='Readable description\n'..reason}
                p:ApplyGrowthItemDetailCard(view,slot)
                assert(not button.Entity.Enable and not button.Enable)
                assert(count.Enable and count.TextGUIRendererComponent.Text=='Owned: 4')
                assert(view.useDetailText.Text=='Readable description')
                assert(slot.count==4 and slot.disabledReason==reason)
            end
            p:ApplyGrowthItemDetailCard(view,{kind='MASTERY',count=2,usable=true,detail='Readable',
                ownedCountText='Free 1 / Paid 1'})
            assert(button.Entity.Enable and button.Enable and count.TextGUIRendererComponent.Text=='Free 1 / Paid 1')
            p:ApplyGrowthItemDetailCard(view,nil)
            assert(not count.Enable and count.TextGUIRendererComponent.Text=='' and not button.Entity.Enable)
        ''')

    def test_recycled_cells_preserve_entrance_motion_pose_after_initial_fit(self):
        h=create_harness()
        h.load_class('ExpeditionMaintenanceGridPresenterLogic',only={'SupportFitWarehouseCell'})
        h.lua.execute('''
            function isvalid(e)return e~=nil end
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            UITransformAxis={Vertical=1}
            local p=_ExpeditionMaintenanceGridPresenterLogic
            _UIMotionLogic={Cancel=function()end}
            local t={RectSize={x=112,y=112},UIScale={x=1,y=1,z=1}}
            local g={CellSize={x=104,y=104}}
            local e={Id='cell',UITransformComponent={RectSize={x=83.4,y=83.4},UIScale={x=1,y=1}},Parent={GridViewComponent=g},GetChildByName=function()return{UITransformComponent=t}end}
            p:SupportFitWarehouseCell(e)
            assert(e.UITransformComponent.RectSize.x==83.4)
            assert(math.abs(e.UITransformComponent.RectSize.x*e.UITransformComponent.UIScale.x-104)<0.001)
            assert(math.abs(t.RectSize.x*t.UIScale.x*e.UITransformComponent.UIScale.x-104)<0.001)
            t.UIScale.x=0.7 -- an entrance tween is currently in flight
            p:SupportFitWarehouseCell(e)
            assert(t.UIScale.x==0.7)
            g.CellSize={x=118,y=118}
            p:SupportFitWarehouseCell(e)
            assert(math.abs(t.RectSize.x*t.UIScale.x*e.UITransformComponent.UIScale.x-118)<0.001)
        ''')

    def test_template_is_sized_before_native_cloning_and_born_hidden(self):
        h=create_harness()
        h.load_class('ExpeditionMaintenanceGridPresenterLogic',only={'SupportHideTemplateContent'})
        h.lua.execute('''
            function isvalid(e)return e~=nil end
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            _UIMotionLogic={Cancel=function()end}
            local content={UITransformComponent={},CanvasGroupComponent={GroupAlpha=1}}
            local template={Id='template',UITransformComponent={RectSize={x=83.4,y=83.4},UIScale={x=1,y=1}},
                Parent={GridViewComponent={CellSize={x=109.35675,y=109.35675}}},
                GetChildByName=function()return content end}
            _ExpeditionMaintenanceGridPresenterLogic:SupportHideTemplateContent(template)
            assert(math.abs(template.UITransformComponent.RectSize.x*template.UITransformComponent.UIScale.x-109.35675)<0.001)
            assert(content.CanvasGroupComponent.GroupAlpha==0)
            assert(math.abs(content.UITransformComponent.RectSize.x*content.UITransformComponent.UIScale.x*template.UITransformComponent.UIScale.x-109.35675)<0.001)
        ''')

class WarehouseRevealVisibility(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionMaintenanceGridPresenterLogic')
        self.h.load_class('UIProgressiveFillLogic')
        self.h.load_class('UIMotionRunnerSupportLogic')
        self.h.load_class('UIMotionLogic')
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            _UtilLogic={ElapsedSeconds=0}
            _UITransitionStatusLogic={IsIdle=function()return true end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return false end}
            UITransformAxis={Vertical=1}
            local preset={presetId='CARD_FILL_IN',channels={ALPHA=true},fromAlpha=0,toAlpha=1,
                fromScale=1,toScale=1,fromOffsetX=0,toOffsetX=0,fromOffsetY=0,toOffsetY=0,
                durationSeconds=0.2,delaySeconds=0,easeKind='LINEAR',blockInput=true,restoreOnFinish=true}
            _UIMotionPresetCatalogLogic={Resolve=function()return preset end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                if key=='UI_PROGRESSIVE_FILL_CARDS_PER_FRAME' then return 3 end
                if key=='UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS' then return 0.05 end
                if key=='UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS' then return 1 end
                if key=='UI_MOTION_TICK_SECONDS' then return 0.01 end
                return 0.5
            end}
            timers={};local nextTimer=0
            _TimerService={SetTimerRepeat=function(_,fn)nextTimer=nextTimer+1;timers[nextTimer]=fn;return nextTimer end,
                ClearTimer=function(_,id)timers[id]=nil end}
            _SlicedButtonPresentationLogic={RestoreRoot=function()end,NormalizeRoot=function()end}
            _ExpeditionMaintenancePresenterLogic={ApplyEquipmentGridEntity=function()end,ApplyGrowthGridEntity=function()end}
            p=_ExpeditionMaintenanceGridPresenterLogic;q=_UIProgressiveFillLogic
            root={Id='root',EnabledInHierarchy=true,CanvasGroupComponent={GroupAlpha=1},
                UITransformComponent={RectSize={x=300,y=100},UIScale=Vector3(1,1,1),anchoredPosition=Vector2(0,0)}}
            cells={}
            for i=1,3 do
                local content={Id='content-'..i,Enable=true,
                    CanvasGroupComponent={GroupAlpha=1,Interactable=true},
                    UITransformComponent={UIScale=Vector3(1,1,1),anchoredPosition=Vector2(0,0)}}
                setmetatable(content,{__index=function(self,key)
                    if key=='EnabledInHierarchy' then return self.Enable end
                end})
                cells[i]={Id='cell-'..i,Enable=true,EnabledInHierarchy=true,
                    GetChildByName=function()return content end}
            end
            root.Children={ToTable=function()return cells end}
            grid={Entity=root,TotalCount=3,FixedCount=3,CellSize={x=100,y=100},Spacing={y=0},Padding={top=0,bottom=0},
                UseScroll=true,scrollPosition=0,
                -- Native GridView can recycle to a later page while its normalized read still reports zero.
                GetScrollNormalizedPosition=function()return 0 end,
                SetScrollPositionByItemIndex=function(self,index)assert(index==0);self.scrollPosition=0 end}
            p.EquipmentGridView=grid;p.GrowthItemGridView=grid
            p.EquipmentActiveQuery=function()return true end;p.IsStorageActive=function()return true end
            p.EquipmentVisibleByIndex={};p.EquipmentVisibleIndexByEntityId={}
            p.GrowthVisibleByIndex={};p.GrowthVisibleIndexByEntityId={}
            shown={}
            local reveal=q.RevealJob
            q.RevealJob=function(self,state,job)shown[#shown+1]=job.order;reveal(self,state,job)end
            function stage(i,equipment)
                local byIndex=equipment and p.EquipmentVisibleByIndex or p.GrowthVisibleByIndex
                local byEntity=equipment and p.EquipmentVisibleIndexByEntityId or p.GrowthVisibleIndexByEntityId
                byIndex[i]=cells[i];byEntity[cells[i].Id]=i
                if equipment then p:SupportStageEquipmentCell(i,cells[i])else p:SupportStageGrowthCell(i,cells[i])end
            end
            function configured(equipment)
                p._T[equipment and 'equipmentRevealConfigured' or 'storageRevealConfigured']=true
            end
            function tick()
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.02
                q:OnUpdate(0.02)
                for _,fn in pairs(timers)do fn()end
            end
        ''')

    def test_partial_native_handoff_stays_covered_until_first_page_is_ready(self):
        for equipment in (True, False):
            with self.subTest(equipment=equipment):
                self.h.lua.globals().equipment = equipment
                self.h.lua.execute('''
                    if equipment then p:PrepareEquipmentReveal();p:SupportBeginEquipmentReveal()
                    else p:PrepareStorageReveal();p:SupportBeginStorageReveal()end
                    configured(equipment)
                    for _,i in ipairs({3,2})do
                        stage(i,equipment);tick()
                        assert(root.CanvasGroupComponent.GroupAlpha==0,'partial pool exposed before first card')
                        assert(#shown==0,'middle card overtook first card')
                    end
                    stage(1,equipment);tick()
                    assert(root.CanvasGroupComponent.GroupAlpha==0,'layout needs a frame to settle')
                    for _=1,20 do tick()end
                    assert(root.CanvasGroupComponent.GroupAlpha==1)
                    assert(table.concat(shown,',')=='1,2,3',table.concat(shown,','))
                    q:Cancel(equipment and 'WAREHOUSE_EQUIPMENT' or 'WAREHOUSE_STORAGE');shown={}
                ''')

    def test_reset_cancels_motion_in_pool_even_after_mapping_was_cleared(self):
        self.h.lua.execute('''
            local content=cells[3]:GetChildByName('MotionContent')
            _UIMotionLogic:Play(content,'CARD_FILL_IN')
            assert(_UIMotionLogic:IsPlaying(content))
            p:PrepareEquipmentReveal()
            assert(not _UIMotionLogic:IsPlaying(content),'unmapped pooled card retained old reveal timer')
            for _=1,20 do tick()end
            assert(content.CanvasGroupComponent.GroupAlpha==0)
        ''')

    def test_pre_reveal_scroll_recovers_first_page_and_unlocks_both_lists(self):
        for equipment in (True, False):
            with self.subTest(equipment=equipment):
                self.h.lua.globals().equipment = equipment
                self.h.lua.execute('''
                    grid.TotalCount=6;grid.scrollPosition=0;shown={}
                    p.EquipmentVisibleByIndex={};p.GrowthVisibleByIndex={}
                    if equipment then p:PrepareEquipmentReveal();p:SupportBeginEquipmentReveal()
                    else p:PrepareStorageReveal();p:SupportBeginStorageReveal()end
                    configured(equipment)
                    assert(not grid.UseScroll,'hidden first-page handoff must block pointer scrolling')
                    -- Reproduce the native disagreement: recycled rows moved, normalized read stayed zero.
                    grid.scrollPosition=1
                    local byIndex=equipment and p.EquipmentVisibleByIndex or p.GrowthVisibleByIndex
                    local byEntity=equipment and p.EquipmentVisibleIndexByEntityId or p.GrowthVisibleIndexByEntityId
                    for index=4,6 do
                        local cell=cells[index-3]
                        byIndex[index]=cell;byEntity[cell.Id]=index
                        if equipment then p:SupportStageEquipmentCell(index,cell)
                        else p:SupportStageGrowthCell(index,cell)end
                    end
                    tick()
                    assert(grid.scrollPosition==0,'offscreen first-page cells must be requested again')
                    assert(root.CanvasGroupComponent.GroupAlpha==0 and #shown==0)
                    p.EquipmentVisibleByIndex={};p.GrowthVisibleByIndex={}
                    for index=1,3 do stage(index,equipment)end
                    for _=1,40 do tick()end
                    assert(root.CanvasGroupComponent.GroupAlpha==1 and grid.UseScroll)
                    assert(table.concat(shown,',')=='1,2,3')
                    grid.scrollPosition=0.75;tick()
                    assert(grid.scrollPosition==0.75,'visible lists must keep normal scrolling')
                    q:Cancel(equipment and 'WAREHOUSE_EQUIPMENT' or 'WAREHOUSE_STORAGE')
                ''')

    def test_empty_lists_release_the_scroll_lock(self):
        self.h.lua.execute('''
            grid.TotalCount=0
            p:PrepareEquipmentReveal();assert(not grid.UseScroll)
            p:SupportShowEquipmentRoot();assert(grid.UseScroll and root.CanvasGroupComponent.GroupAlpha==1)
            p:PrepareStorageReveal();assert(not grid.UseScroll)
            p:SupportShowStorageRoot();assert(grid.UseScroll and root.CanvasGroupComponent.GroupAlpha==1)
        ''')

    def test_return_visit_resets_scroll_but_ordinary_refresh_preserves_it(self):
        self.h.lua.execute('''
            _MasterDataValueLogic={CopyValue=function(_,value)return value end}
            p.EquipmentGridSlot1={Entity=cells[1]}
            p.EquipmentGridCategory='WEAPON'
            local slots={{itemId='a'},{itemId='b'},{itemId='c'}}
            p.EquipmentGridSlots=slots
            local refreshes=0
            grid.Refresh=function(_,reset,force)
                assert(reset and force,'return visit must scroll back to card one')
                refreshes=refreshes+1
            end
            p:PrepareEquipmentReveal()
            p:SupportConfigureEquipmentGrid(slots,'WEAPON',nil,function()return true end)
            assert(refreshes==1 and root.CanvasGroupComponent.GroupAlpha==0)
            p:SupportConfigureEquipmentGrid(slots,'WEAPON',nil,function()return true end)
            assert(refreshes==1,'same-list updates must not restart native recycling')
        ''')

    def test_interrupted_handoff_cannot_open_the_next_category_early(self):
        self.h.lua.execute('''
            for round=1,12 do
                p:PrepareEquipmentReveal();p:SupportBeginEquipmentReveal()
                configured(true)
                stage(3,true);stage(2,true);tick()
                assert(root.CanvasGroupComponent.GroupAlpha==0 and #shown==0)
            end
            stage(1,true);tick()
            assert(root.CanvasGroupComponent.GroupAlpha==0)
            for _=1,20 do tick()end
            assert(table.concat(shown,',')=='1,2,3')
        ''')

    def test_unconfigured_native_grid_cannot_latch_an_empty_first_page(self):
        self.h.lua.execute('''
            p:PrepareStorageReveal();p:SupportBeginStorageReveal()
            grid.TotalCount=0
            tick();tick()
            assert(root.CanvasGroupComponent.GroupAlpha==0,'native count is stale until configure completes')
            grid.TotalCount=3;configured(false)
            stage(3,false);tick()
            assert(#shown==0 and root.CanvasGroupComponent.GroupAlpha==0)
            stage(2,false);stage(1,false)
            for _=1,20 do tick()end
            assert(table.concat(shown,',')=='1,2,3')
        ''')

    def test_category_click_disables_all_cards_before_selection_cleanup(self):
        self.h.load_class('WarehousePresentationLogic', only={'SelectCategory'})
        self.h.lua.execute('''
            local v=_WarehousePresentationLogic
            local cleared=false
            v.Context={getCurrentTab=function()return 'EQUIPMENT'end,
                getEquipmentBrowseSlot=function()return 'WEAPON'end,
                getStorageCategory=function()return 'CONSUMABLE'end,
                clearBrowseSelection=function()
                    for _,cell in ipairs(cells)do
                        assert(cell:GetChildByName('MotionContent').Enable==false,
                            'old cards still enabled when selection cleanup starts')
                    end
                    cleared=true
                end,
                selectEquipmentCategory=function()assert(cleared)end,
                selectTab=function()end}
            v.Apply=function()end
            v:SelectCategory('ARMOR')
            assert(cleared)
        ''')

    def test_icon_fill_cannot_render_any_card_before_its_own_reveal(self):
        self.h.lua.execute('''
            p.EquipmentGridSlots={{itemId='armor1'},{itemId='armor2'},{itemId='armor3'}}
            local applied=0
            _ExpeditionMaintenancePresenterLogic.ApplyEquipmentGridEntity=function(_,cell,slot)
                local content=cell:GetChildByName('MotionContent')
                assert(not content.EnabledInHierarchy,'motion restore exposed a card inside icon fill')
                content.icon=slot.itemId;applied=applied+1
            end
            p:PrepareEquipmentReveal();p:SupportBeginEquipmentReveal();configured(true)
            stage(3,true);stage(2,true);stage(1,true)
            tick();tick();tick()
            assert(applied==3 and #shown==1)
            for i,cell in ipairs(cells)do
                local content=cell:GetChildByName('MotionContent')
                assert(content.icon=='armor'..i)
                assert(content.Enable==(i==1),'filled middle card enabled ahead of its turn')
            end
            for _=1,20 do tick()end
            assert(table.concat(shown,',')=='1,2,3')
            for _,cell in ipairs(cells)do assert(cell:GetChildByName('MotionContent').Enable)end
        ''')

    def test_canceled_fill_cannot_enable_artwork_for_a_new_click(self):
        self.h.lua.execute('''
            local content=cells[1]:GetChildByName('MotionContent')
            local owner='WAREHOUSE_EQUIPMENT'
            q:StageHidden(owner,content,function()
                assert(not content.EnabledInHierarchy)
                q:Open(owner,nil)
                q:StageHidden(owner,content,function()content.icon='new-tab'end)
                q:Order(owner,content,1)
            end)
            assert(not content.Enable,'superseded direct fill exposed the new pending card')
            tick();assert(not content.Enable and content.icon=='new-tab')
            tick();assert(content.Enable and shown[1]==1)
            q:Cancel(owner)
            q:Open(owner,nil)
            q:StageHidden(owner,content,function()
                q:Cancel(owner)
                content.icon='canceled'
            end)
            tick();assert(not content.Enable,'canceled queued fill was enabled')
        ''')

    def test_old_click_cannot_resume_category_setters_after_newer_click(self):
        self.h.load_class('WarehousePresentationLogic', only={'SelectCategory'})
        self.h.lua.execute('''
            local v=_WarehousePresentationLogic
            local selected=false
            v.Context={getCurrentTab=function()return 'EQUIPMENT'end,
                getEquipmentBrowseSlot=function()return 'WEAPON'end,
                getStorageCategory=function()return 'CONSUMABLE'end,
                clearBrowseSelection=function()
                    local newer=p:BeginCategoryChange()
                    assert(p:FinishCategoryChange(newer,false))
                end,
                selectEquipmentCategory=function()selected=true end,
                selectTab=function()selected=true end}
            v.Apply=function()selected=true end
            v:SelectCategory('ARMOR')
            assert(not selected and p.StorageRevealPending)
        ''')


class WarehouseFittedGrid(unittest.TestCase):
    def test_common_safe_layout_cannot_temporarily_resize_warehouse_subtrees(self):
        h=create_harness()
        h.load_class('UISafeContentLayoutLogic',only={'ResizeTree'})
        h.lua.execute('''
            local layout=_UISafeContentLayoutLogic
            local e={Id='warehouse-content',Path='/owned',UITransformComponent={RectSize={x=924,y=704}}}
            layout.Ports={ownsEntityLayout=function(entity)return entity==e end}
            layout.Geometry={}
            layout:ResizeTree(e,1.26,{},false)
            assert(e.UITransformComponent.RectSize.x==924 and next(layout.Geometry)==nil)
        ''')

    def test_reveal_waits_for_late_top_left_cell_then_runs_in_visual_order(self):
        h=create_harness()
        h.load_class('ExpeditionMaintenanceGridPresenterLogic',only={'SupportBeginEquipmentReveal','SupportStageEquipmentCell'})
        h.load_class('UIProgressiveFillLogic')
        h.lua.execute('''
            function isvalid(e)return e~=nil end
            _UtilLogic={ElapsedSeconds=0}
            _UITransitionStatusLogic={IsIdle=function()return true end}
            _UIMotionLogic={Cancel=function()end,IsPlaying=function()return false end}
            _UIMotionRunnerSupportLogic={Prepare=function()end}
            _UIMotionPresetCatalogLogic={Resolve=function()return{}end}
            _ExpeditionMaintenancePresenterLogic={ApplyEquipmentGridEntity=function()end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                if key=='UI_PROGRESSIVE_FILL_CARDS_PER_FRAME' then return 2 end
                if key=='UI_PROGRESSIVE_REVEAL_STAGGER_SECONDS' then return 0.01 end
                if key=='UI_PROGRESSIVE_REVEAL_MAX_SPAN_SECONDS' then return 1 end
                return 0.5
            end}
            local p=_ExpeditionMaintenanceGridPresenterLogic
            p.EquipmentActiveQuery=function()return true end
            p.EquipmentRevealPending=true
            p.EquipmentGridView={TotalCount=13,FixedCount=10,CellSize={x=110,y=110},Spacing={y=10},
                Padding={left=0,right=0,top=0,bottom=0},Entity={UITransformComponent={RectSize={y=704}}},
                SetScrollPositionByItemIndex=function(_,index)assert(index==0)end}
            UITransformAxis={Vertical=1}
            p.EquipmentVisibleByIndex={};p.EquipmentVisibleIndexByEntityId={}
            local q=_UIProgressiveFillLogic
            q.FillJob=function(_,owner,state,job)job.fill();job.filled=true;return true end
            local shown={}
            q.RevealJob=function(_,state,job)
                shown[#shown+1]=job.order
                state.byKey[job.key]=nil;state.filledKeys[job.key]=true
            end
            assert(p:SupportBeginEquipmentReveal())
            p._T.equipmentRevealConfigured=true
            local state=q.Owners.WAREHOUSE_EQUIPMENT
            for _,i in ipairs({13,11,12,10,9,8,7,6,5,4,3,2,1}) do
                local content={Id='content-'..i,UITransformComponent={},CanvasGroupComponent={GroupAlpha=1},EnabledInHierarchy=true}
                local e={Id='cell-'..i,GetChildByName=function()return content end}
                p.EquipmentVisibleByIndex[i]=e;p.EquipmentVisibleIndexByEntityId[e.Id]=i
                p:SupportStageEquipmentCell(i,e)

                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
                q:Advance('WAREHOUSE_EQUIPMENT',state,0.05)
                if i>1 then assert(#shown==0,'late first card was overtaken')end
            end
            for tick=1,20 do
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
                q:Advance('WAREHOUSE_EQUIPMENT',state,0.05)
            end
            assert(#shown==13)
            for i=1,13 do assert(shown[i]==i,'reveal order')end
        ''')

    def test_ten_columns_fill_various_widths_with_equal_side_and_top_margins(self):
        h=create_harness()
        h.load_class('WarehousePresentationLogic',only={'ConfigureWarehouseGrid'})
        h.lua.execute('''
            Vector2=function(x,y)return{x=x,y=y}end
            RectOffset=function(l,r,t,b)return{left=l,right=r,top=t,bottom=b}end
            GridViewFixedType={ColumnCountFixed=0};ScrollBarVisibility={Hide=2}
            local g={FixedCount=1,CellSize={x=104,y=104},Spacing={x=8,y=8},UseScroll=false,
                Padding={left=0,right=0,top=0,bottom=0},Refresh=function()end}
            for _,width in ipairs({680,956,1215.568,1600,956}) do
                _WarehousePresentationLogic:ConfigureWarehouseGrid(g,width)
                assert(not g.UseScroll,'geometry refresh must preserve the presenter scroll lock')
                assert(g.FixedCount==10 and g.CellSize.x==g.CellSize.y)
                assert(g.Padding.left==0 and g.Padding.right==0 and g.Padding.top==0)
                assert(math.abs(g.CellSize.x*10+g.Spacing.x*9-width)<0.001)
            end
        ''')

    def test_highlight_tracks_current_choice_and_font_does_not_follow_auto_fit(self):
        h=create_harness()
        h.load_class('WarehousePresentationLogic',only={'ApplyFilterRowStyle','StabilizeBrowseFont'})
        h.lua.execute('''
            Color=function(r,g,b,a)return{r=r,g=g,b=b,a=a}end
            TransitionType={None=0}
            local e={Id='footer',SpriteGUIRendererComponent={},TextGUIRendererComponent={BestFit=true},
                ButtonComponent={},UITransformComponent={UIScale={y=44/72}}}
            _SlicedButtonPresentationLogic={States={footer={factor=72/44}}}
            local v=_WarehousePresentationLogic
            for i=1,8 do
                e.TextGUIRendererComponent.FontSize=24
                e.TextGUIRendererComponent.BestFit=true
                v:StabilizeBrowseFont(e)
                assert(not e.TextGUIRendererComponent.BestFit and not e.TextGUIRendererComponent.SizeFit)
                assert(math.abs(e.TextGUIRendererComponent.FontSize*e.UITransformComponent.UIScale.y-24)<0.001)
            end
            v:ApplyFilterRowStyle(e,true)
            assert(e.SpriteGUIRendererComponent.Color.r>0.8 and e.TextGUIRendererComponent.FontColor.r<0.2)
            v:ApplyFilterRowStyle(e,false)
            assert(e.SpriteGUIRendererComponent.Color.r<0.2 and e.TextGUIRendererComponent.FontColor.r==1)
        ''')



class WarehouseBackNavigation(unittest.TestCase):
    """The tutorial can leave the shared member detail directly for scout/home."""
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('WarehousePresentationLogic', only={'ApplyHeader'})
        self.h.load_class('MaintenanceDetailLayoutLogic', only={'PrepareShell'})
        self.h.load_class('ExpeditionMaintenanceUILogic', only={'Back'})
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', only={'SupportWireOpenCloseButtons'})
        self.h.load_class('UIScreenDismissLogic', only={'Back'})
        self.h.load_class('UIScreenHistoryLogic')
        self.h.lua.execute('''
            function isvalid(value)return value~=nil end
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            controls={}
            function control(name)
                if controls[name] then return controls[name] end
                local e={Name=name,Enable=true,UITransformComponent={RectSize={x=1920,y=1080}},
                    TextGUIRendererComponent={Text='title'},CanvasGroupComponent={},
                    ButtonComponent={Enable=true},callbacks={}}
                e.ButtonComponent.Entity=e
                e.ConnectEvent=function(self,_,fn)self.callbacks[#self.callbacks+1]=fn;return fn end
                e.SendEvent=function(self,event)for _,fn in ipairs(self.callbacks)do fn(event)end end
                setmetatable(e,{__index=function(self,key)
                    if key=='EnabledInHierarchy' then return self.Enable end
                end})
                controls[name]=e
                return e
            end
            control('Gallery').Parent=control('Window')
            _UILogic={SetSiblingIndex=function(_,t,index)t.index=index end,
                GetSiblingIndex=function(_,t)return t.index or 1 end}
            _UILargeScreenLayoutLogic={PrepareScreenTitle=function()end}
            _UIViewportLayoutLogic={CoverScreen=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            routes={}
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME',CurrentProductSection='HOME',
                Navigate=function(_,action)routes[#routes+1]=action end}
            _UITransitionStatusLogic={IsIdle=function()return true end}
            _LeagueSettlementFlowLogic={PendingAckActionId='',IsAckPresentationBlocking=function()return false end}
            _UIScreenHistoryStateLogic={Capture=function()
                local screen=_UIScreenStateLogic.CurrentScreen
                return {screen=screen,location=screen..(screen=='PRODUCT_HOME' and ':HOME' or ':page')}
            end}
            _UIScreenHistoryLogic:Reset()
            back=control('CloseButton')
            local context={GetHandlers=function()return{}end,CloseButton=back.ButtonComponent,
                Back=function()_ExpeditionMaintenanceUILogic:Back()end}
            for _,name in ipairs({'GrowthTabButton','SpecialTabButton','EquipmentTabButton',
                'GrowthItemsTabButton','CharacterTabButton','InstructorTabButton'})do
                context[name]=control(name).ButtonComponent
            end
            for _,name in ipairs({'CharacterRail','CharacterTab','GrowthTab'})do context[name]=control(name)end
            local detail=_MaintenanceDetailLayoutLogic
            detail.GetContext=function()return context end
            detail.Control=function(_,name)return control(name)end
            detail.PrepareDetailGeometry=function()end
            detail.SetGalleryButton=function()end
            detail.LiftConfirmPopups=function()end
            _ExpeditionMaintenanceLifecycleSupportLogic:SupportWireOpenCloseButtons(context)
            v=_WarehousePresentationLogic
            v.Control=function(_,name)return control(name)end
            v.Context={closeButton=back.ButtonComponent,characterRail=context.CharacterRail}
            _EntityService={GetEntityByPath=function(_,name)return control(name)end}
            _UIScreenDismissLogic.Entries={{screen='MANAGEMENT',owner='Window',target='CloseButton',size='L'}}
            function visit(screen)
                _UIScreenStateLogic.CurrentScreen=screen
                _UIScreenHistoryLogic:CaptureCurrent()
            end
            function leaveDetailForWarehouse()
                detail:PrepareShell(true)
                assert(not back.Enable,'member detail must use its own close control')
                visit('SCOUT');visit('PRODUCT_HOME');visit('MANAGEMENT')
                v:ApplyHeader(true)
            end
        ''')

    def test_back_button_returns_home_after_detail_scout_home_warehouse(self):
        self.h.lua.execute('''
            leaveDetailForWarehouse()
            assert(back.EnabledInHierarchy and back.ButtonComponent.Enable,'warehouse back stayed hidden')
            assert(_UIScreenHistoryLogic:Depth()==1)
            back:SendEvent({})
            assert(#routes==1 and routes[1]=='RESTORE_L_HISTORY')
            assert(_UIScreenHistoryLogic.Pending.visit.location=='PRODUCT_HOME:HOME')
        ''')

    def test_escape_uses_the_same_restored_back_target(self):
        self.h.lua.execute('''
            leaveDetailForWarehouse()
            _UIScreenDismissLogic:Back() -- the Escape handler delegates directly here
            assert(#routes==1,'Escape was blocked by the hidden shared button')
            assert(_UIScreenHistoryLogic.Pending.visit.location=='PRODUCT_HOME:HOME')
        ''')

    def test_inactive_header_keeps_detail_close_policy_and_active_keeps_input_lock(self):
        self.h.lua.execute('''
            _MaintenanceDetailLayoutLogic:PrepareShell(true)
            v:ApplyHeader(false)
            assert(not back.Enable,'inactive warehouse changed the member detail close policy')
            back.ButtonComponent.Enable=false
            visit('MANAGEMENT');v:ApplyHeader(true)
            assert(back.Enable and not back.ButtonComponent.Enable,'header must not remove submission locks')
            _UIScreenDismissLogic:Back()
            assert(#routes==0 and _UIScreenHistoryLogic.Pending==nil)
        ''')

    def test_escape_closes_child_before_restoring_the_warehouse_visit(self):
        self.h.lua.execute('''
            leaveDetailForWarehouse()
            local childOpen=true
            _UIScreenDismissLogic.Ports={['back.*']=function()
                if not childOpen then return false end
                childOpen=false;return true
            end}
            _UIScreenDismissLogic:Back()
            assert(not childOpen and #routes==0)
            _UIScreenDismissLogic:Back()
            assert(#routes==1 and _UIScreenHistoryLogic.Pending.visit.location=='PRODUCT_HOME:HOME')
        ''')

if __name__ == '__main__':
    unittest.main()
