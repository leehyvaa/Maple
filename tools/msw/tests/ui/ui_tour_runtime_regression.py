"""Execute the authored tour against detached entity, input and catalog ports."""
import sys
import csv
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT / 'tools' / 'msw' / 'tests'))
from native_localization_test_support import install_native_localization


class UITourRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UITourUILogic')
        self.h.load_class('UITourCatalogLogic')
        self.h.load_class('ShowcaseMenuUILogic')
        install_native_localization(self.h)
        self.lua = self.h.lua
        copies = {}
        for file in sorted((ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('Locale*Data.csv')):
            with file.open(encoding='utf-8-sig', newline='') as stream:
                for row in csv.DictReader(stream):
                    copies[row['Key']] = row.get('ko', '').replace('\\n', '\n')
        self.lua.globals().localeCopies = self.lua.table_from(copies)
        self.lua.execute(r'''
            maker,published,nextId=true,false,0
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            Environment={IsMakerPlay=function()return maker end,IsPublishedPlay=function()return published end}
            ButtonClickEvent={};ButtonComponent='MOD.Core.ButtonComponent'
            UITouchReceiveComponent='MOD.Core.UITouchReceiveComponent'
            TextGUIRendererInputComponent='MOD.Core.TextGUIRendererInputComponent'
            GridViewComponent='MOD.Core.GridViewComponent';SliderComponent='MOD.Core.SliderComponent'
            AlignmentType={Center=0,TopLeft=4}
            _SoundService={PlaySound=function()end}
            _PresentationAssetCatalogLogic={GetRuid=function()return 'click-sound' end}
            _UILogic={SetSiblingIndex=function()end}
            routes={};_UIScreenStateLogic={Navigate=function(_,action)table.insert(routes,action)end}
            _DataStorageService=setmetatable({},{__index=function()error('UI tour accessed persistence')end})
            _UserService=setmetatable({},{__index=function()error('UI tour requested gameplay')end})
            function isvalid(e)return e~=nil and not e.destroyed end
            function copy(t)if type(t)~='table'then return t end;local r={};for k,v in pairs(t)do if k~='Entity'then r[k]=copy(v)end end;return r end
            local entityMethods={}
            function entityMethods:Destroy()self.destroyed=true;return true end
            function entityMethods:AttachTo(parent)self.Parent=parent;table.insert(parent.children,self);return true end
            function entityMethods:GetComponent(kind)return self.components[kind]end
            function entityMethods:GetChildByName(name)
                for _,child in ipairs(self.children)do if isvalid(child)and child.Name==name then return child end end
            end
            function entityMethods:GetChildComponentsByTypeName(kind,recursive)
                local result={}
                local function scan(root)
                    for _,e in ipairs(root.children)do
                        if e.components[kind]then table.insert(result,e.components[kind])end
                        if recursive then scan(e)end
                    end
                end
                scan(self);return result
            end
            function entityMethods:RemoveComponent(kind)
                self.components[kind]=nil;self[string.match(kind,'[^.]+$')]=nil;return true
            end
            function entityMethods:ConnectEvent(kind,fn)table.insert(self.connections,fn);return fn end
            function entityMethods:DisconnectEvent(kind,fn)for i,v in ipairs(self.connections)do if v==fn then table.remove(self.connections,i)break end end end
            function entityMethods:SendEvent(event)for _,fn in ipairs(self.connections)do fn(event)end end
            function entityMethods:Clone(name)
                if sampleFailOnce and name:match('^TourSample_')then sampleFailOnce=false;return nil end
                local function cloneTree(source,parent,cloneName)
                    local e=newEntity(cloneName,parent);e.Enable=source.Enable;e.Visible=source.Visible
                    e.UITransformComponent=copy(source.UITransformComponent)
                    e.components={}
                    for kind,c in pairs(source.components)do local cc=copy(c);cc.Entity=e;e.components[kind]=cc;e[string.match(kind,'[^.]+$')]=cc end
                    e.UITransformComponent=e.components['MOD.Core.UITransformComponent']or e.UITransformComponent
                    for _,child in ipairs(source.children)do table.insert(e.children,cloneTree(child,e,child.Name))end
                    return e
                end
                local e=cloneTree(self,self.Parent,name)
                if self.Parent then table.insert(self.Parent.children,e)end
                return e
            end
            function newEntity(name,parent)
                nextId=nextId+1
                local e={Name=name,Id=tostring(nextId),Parent=parent,Enable=true,Visible=true,children={},components={},connections={}}
                e.Children={ToTable=function()return e.children end}
                e.UITransformComponent={RectSize=Vector2(500,300),anchoredPosition=Vector2(0,0),UIScale=Vector3(1,1,1),Pivot=Vector2(.5,.5),AlignmentOption=0,AnchorsMin=Vector2(.5,.5),AnchorsMax=Vector2(.5,.5)}
                e.UITransformComponent.Entity=e;e.components['MOD.Core.UITransformComponent']=e.UITransformComponent
                return setmetatable(e,{__index=function(t,key)
                    if key=='EnabledInHierarchy'then return t.Enable and(not t.Parent or t.Parent.EnabledInHierarchy)end
                    return entityMethods[key]
                end})
            end
            world={};originals={}
            _EntityService={GetEntityByPath=function(_,path)return world[path]end}
            local shell='/ui/UITourUI/ScreenRoot/'
            for _,path in ipairs({'PreviewHost','Toolbar','Toolbar/Title','Toolbar/Source','Toolbar/Previous','Toolbar/Next','Toolbar/Close'})do
                local e=newEntity(path,nil);e.TextGUIRendererComponent={Text=''};e.CanvasGroupComponent={Interactable=false,GroupAlpha=1};world[shell..path]=e
            end
            for _,name in ipairs({'Skill','Sound','Background','MiniGame','UITour','TowerEditor','Close'})do
                world['/ui/ShowcaseMenuUI/ScreenRoot/Window/'..name]=newEntity(name,nil)
            end
            _FeatureClientLogic={IsEnabled=function()error('Maker demos must not require operator flags')end}
            menu=_ShowcaseMenuUILogic;menu:OnBeginPlay()
            tour=_UITourUILogic;pages=_UITourCatalogLogic:Pages()
            for _,page in ipairs(pages)do
                if not originals[page.group]then
                    local g=_UITourCatalogLogic:Group(page.group);local nodes={};originals[page.group]=nodes
                    for _,n in ipairs(g.nodes)do
                        local parentPath=string.match(n.path,'^(.*)/[^/]+$')
                        local parent=parentPath and nodes[parentPath]or nil
                        local e=newEntity(string.match(n.path,'[^/]+$'),parent);e.Enable=n.enable
                        if parent then table.insert(parent.children,e)end
                        for _,kind in ipairs(n.remove or{})do local c={Entity=e};e.components[kind]=c;e[string.match(kind,'[^.]+$')]=c end
                        if n.text then local c={Text=n.text,Entity=e};e.TextGUIRendererComponent=c;e.components['MOD.Core.TextGUIRendererComponent']=c end
                        nodes[n.path]=e;world['/ui/'..g.key..'/'..n.path]=e
                    end
                end
            end
            function originalFingerprint()
                local result={}
                for group,nodes in pairs(originals)do for p,e in pairs(nodes)do
                    local cs={};for k in pairs(e.components)do table.insert(cs,k)end;table.sort(cs)
                    table.insert(result,group..p..tostring(e.Enable)..tostring(e.Visible)..(e.TextGUIRendererComponent and e.TextGUIRendererComponent.Text or '')..table.concat(cs,','))
                end end
                table.sort(result);return table.concat(result,'|')
            end
            before=originalFingerprint();tour:OnBeginPlay();tour:Open()
        ''')

    def test_all_catalog_visits_render_and_cycle_without_touching_sources(self):
        self.lua.execute('''
            local first=tour.Index
            for n=1,#pages do
                local page=tour.Pages[tour.Index]
                assert(isvalid(tour.Entities[page.focus]),page.group..page.focus)
                assert(tour.Entities[page.focus].EnabledInHierarchy,page.group..page.focus)
                for _,node in ipairs(tour.GroupData.nodes)do
                    local e=tour.Entities[node.path]
                    if isvalid(e)then for _,kind in ipairs(node.remove or{})do assert(e:GetComponent(kind)==nil,kind)end end
                end
                tour:Control('Toolbar/Next'):SendEvent(ButtonClickEvent)
            end
            assert(tour.Index==first)
            tour:Control('Toolbar/Previous'):SendEvent(ButtonClickEvent)
            assert(tour.Index==#pages)
            assert(before==originalFingerprint(),'source UI was mutated')
        ''')

    def test_entry_close_and_cleanup_use_real_button_callbacks(self):
        self.lua.execute('''
            assert(menu:CanAccess() and #menu.Bindings==7)
            for _,choice in ipairs({
                {'Skill','OPEN_SKILL_SHOWCASE'},{'Sound','OPEN_SOUND_SHOWCASE'},
                {'Background','OPEN_BACKGROUND_SHOWCASE'},{'MiniGame','OPEN_MINIGAME_TEST'},
                {'UITour','OPEN_UI_TOUR'},{'TowerEditor','OPEN_TOWER_EDITOR'},{'Close','OPEN_PRODUCT_HOME'}
            })do
                world['/ui/ShowcaseMenuUI/ScreenRoot/Window/'..choice[1]]:SendEvent(ButtonClickEvent)
                assert(routes[#routes]==choice[2])
            end
            tour:Control('Toolbar/Close'):SendEvent(ButtonClickEvent)
            assert(routes[#routes]=='OPEN_SHOWCASE_MENU')
            local old=tour.Roots[1];tour:OnEndPlay()
            assert(old.destroyed and #tour.Roots==0 and #tour.Bindings==0 and not tour.IsOpen)
            menu:OnEndPlay();assert(#menu.Bindings==0)
            for _,name in ipairs({'Skill','Sound','Background','MiniGame','UITour','TowerEditor','Close'})do
                assert(#world['/ui/ShowcaseMenuUI/ScreenRoot/Window/'..name].connections==0)
            end
            assert(before==originalFingerprint())
        ''')

    def test_published_and_non_maker_environments_reject_demo_access(self):
        self.lua.execute('''
            tour:OnEndPlay();published=true;tour:OnBeginPlay();tour:Open()
            assert(not tour.IsOpen)
            assert(not menu:CanAccess())
            world['/ui/ShowcaseMenuUI/ScreenRoot/Window/UITour']:SendEvent(ButtonClickEvent)
            assert(#routes==0)
            published=false;maker=false
            assert(not menu:CanAccess())
            world['/ui/ShowcaseMenuUI/ScreenRoot/Window/MiniGame']:SendEvent(ButtonClickEvent)
            assert(#routes==0)
        ''')

    def test_failed_preview_does_not_trap_the_next_button(self):
        self.lua.execute('''
            local show=tour.LoadGroup
            local group=pages[5].group
            tour.LoadGroup=function(self,key)if key==group then error('preview port failure')end;show(self,key)end
            tour:Show(5)
            assert(tour.Index==5 and not tour.Busy)
            tour:Control('Toolbar/Next'):SendEvent(ButtonClickEvent)
            assert(tour.Index==6 and not tour.Busy)
            tour.LoadGroup=show
            tour:Show(1)
            assert(tour.Entities[pages[1].focus].EnabledInHierarchy)
        ''')

    def test_roster_samples_have_populated_descendant_text(self):
        self.lua.execute('''
            for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI' and p.focus=='ScreenRoot/Window/Gallery'then tour:Show(i);break end end
            local template=tour.Entities['ScreenRoot/Window/Gallery/RosterGrid/Template']
            local function child(e,name)for _,c in ipairs(e.children)do if c.Name==name then return c end end end
            local count=0
            for _,sample in ipairs(template.Parent.children)do
                if sample.Name:match('^TourSample_Template_')then
                    count=count+1
                    local content=child(sample,'MotionContent')
                    assert(content.EnabledInHierarchy)
                    assert(child(child(content,'Band'),'Name').TextGUIRendererComponent.Text=='탐험가 루나')
                    assert(child(content,'Level').TextGUIRendererComponent.Text=='Lv. 40')
                end
            end
            assert(count>0 and before==originalFingerprint())
        ''')

    def test_dynamic_script_nodes_are_stripped_before_preview_activation(self):
        self.lua.execute('''
            local source=originals.ShopUI['ScreenRoot/Window/BottomBar/Pagination/ScrollLayout']
            local cell=newEntity('RuntimePage1',source)
            local comp={Entity=cell,ClickHandler=function()error('old callback invoked')end}
            cell.components['script.UIPaginationItem']=comp
            table.insert(source.children,cell)
            for i,p in ipairs(pages)do if p.group=='ShopUI'then tour:Show(i);break end end
            local clone=tour.Entities['ScreenRoot/Window/BottomBar/Pagination/ScrollLayout/RuntimePage1']
            assert(isvalid(clone) and clone:GetComponent('script.UIPaginationItem')==nil)
            assert(source.children[#source.children]:GetComponent('script.UIPaginationItem')==comp)
        ''')

    def test_population_failure_clears_cache_and_retries_next_visit(self):
        self.lua.execute('''
            local original=tour.PopulateExamples
            local attempts=0
            tour.PopulateExamples=function(self)attempts=attempts+1;if attempts==1 then error('sample port failure')end;original(self)end
            local index
            for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI'then index=i;break end end
            tour:Show(index)
            assert(tour.GroupKey=='' and tour.GroupData==nil and #tour.Roots==0 and not tour.Busy)
            tour:Move(1)
            assert(attempts==2 and tour.GroupKey=='ExpeditionMaintenanceUI')
            assert(tour.Entities[pages[tour.Index].focus].EnabledInHierarchy)
            assert(before==originalFingerprint())
        ''')

    def test_runtime_preview_scale_is_applied_after_maker_deserialization(self):
        self.lua.execute('''
            local transform=tour:Control('PreviewHost').UITransformComponent
            transform.UIScale=Vector3(1,1,1)
            tour:Open()
            assert(transform.UIScale.x==.78 and transform.UIScale.y==.78)
            assert(transform.anchoredPosition.y==64)
        ''')

    def test_live_list_cells_are_replaced_without_touching_source_or_avatar_children(self):
        self.lua.execute('''
            local grid=originals.ExpeditionMaintenanceUI['ScreenRoot/Window/Gallery/RosterGrid']
            local live=newEntity('RuntimeRoster1',grid);table.insert(grid.children,live)
            local portrait=originals.ExpeditionMaintenanceUI['ScreenRoot/Window/Gallery/RosterGrid/Template/MotionContent/Avatar/Portrait']
            local body=newEntity('NativeAvatarBody',portrait);table.insert(portrait.children,body)
            for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI' and p.focus=='ScreenRoot/Window/Gallery'then tour:Show(i);break end end
            assert(tour.Entities['ScreenRoot/Window/Gallery/RosterGrid/RuntimeRoster1']==nil)
            assert(not live.destroyed and grid.children[#grid.children]==live)
            assert(isvalid(tour.Entities['ScreenRoot/Window/Gallery/RosterGrid/Template/MotionContent/Avatar/Portrait/NativeAvatarBody']))
            local samples=0
            for _,child in ipairs(tour.Entities['ScreenRoot/Window/Gallery/RosterGrid'].children)do
                if isvalid(child)and child.Name:match('^TourSample_Template_')then samples=samples+1 end
            end
            assert(samples>0 and before==originalFingerprint())
        ''')

    def test_sample_clone_failure_is_atomic_and_next_visit_retries(self):
        self.lua.execute('''
            sampleFailOnce=true
            local index
            for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI' and p.focus=='ScreenRoot/Window/Gallery'then index=i;break end end
            tour:Show(index)
            assert(not sampleFailOnce and tour.GroupKey==''and #tour.Roots==0 and not tour.Busy)
            tour:Move(1)
            assert(tour.GroupKey=='ExpeditionMaintenanceUI'and tour.Entities[pages[tour.Index].focus].EnabledInHierarchy)
            assert(before==originalFingerprint())
        ''')

    def test_intermediate_container_visits_show_a_concrete_dialog(self):
        self.lua.execute('''
            for _,check in ipairs({
                {'ExpeditionMaintenanceUI','ScreenRoot/ItemDialogs','ScreenRoot/ItemDialogs/Confirm'},
                {'ManualExplorationUI','ScreenRoot/ActivityRoot','ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel'},
                {'ManualExplorationUI','ScreenRoot/ActivityRoot/MiniGamePopup','ScreenRoot/ActivityRoot/MiniGamePopup/ArrowPanel'}
            })do
                local found=false
                for i,p in ipairs(pages)do if p.group==check[1]and p.focus==check[2]then tour:Show(i);found=true;break end end
                assert(found and tour.Entities[check[3]].EnabledInHierarchy,check[2])
            end
        ''')

    def test_instructor_and_empty_gallery_hide_member_content_and_restore_on_return(self):
        self.lua.execute('''
            local base='ScreenRoot/Window/Gallery'
            local function visit(focus)
                for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI'and p.focus==focus then tour:Show(i);return end end
                error('missing gallery visit '..focus)
            end
            visit(base..'/Instructors')
            assert(tour.Entities[base..'/Instructors'].EnabledInHierarchy)
            for _,name in ipairs({'RosterGrid','Quick','Filter0','Filter1','Filter2','Sort'})do
                assert(not tour.Entities[base..'/'..name].EnabledInHierarchy,name..' remained over instructors')
            end
            visit(base..'/Empty')
            assert(tour.Entities[base..'/Empty'].EnabledInHierarchy)
            assert(not tour.Entities[base..'/RosterGrid'].EnabledInHierarchy)
            assert(not tour.Entities[base..'/Quick'].EnabledInHierarchy)
            visit(base)
            assert(tour.Entities[base..'/RosterGrid'].EnabledInHierarchy)
            assert(tour.Entities[base..'/Quick'].EnabledInHierarchy)
            assert(not tour.Entities[base..'/Instructors'].EnabledInHierarchy)
            assert(before==originalFingerprint())
        ''')

    def test_scout_and_reveal_use_scout_background_then_restore_clinic(self):
        self.lua.execute('''
            local base='ScreenRoot/Window/'
            local function visit(focus)
                for i,p in ipairs(pages)do if p.group=='FacilityManagementUI'and p.focus==focus then tour:Show(i);return end end
                error('missing facility visit '..focus)
            end
            for _,name in ipairs({'ScoutFocusPanel','ScoutRevealOverlay'})do
                visit(base..name)
                assert(tour.Entities[base..name].EnabledInHierarchy)
                assert(tour.Entities[base..'ScoutFocusPanel'].EnabledInHierarchy)
                assert(not tour.Entities[base..'Clinic'].EnabledInHierarchy,'clinic remained over scout')
            end
            visit('ScreenRoot')
            assert(tour.Entities[base..'Clinic'].EnabledInHierarchy)
            assert(not tour.Entities[base..'ScoutFocusPanel'].EnabledInHierarchy)
            assert(not tour.Entities[base..'ScoutRevealOverlay'].EnabledInHierarchy)
            assert(before==originalFingerprint())
        ''')

    def test_tour_route_has_home_music_mapping(self):
        self.h.load_class('BGMStateLogic')
        self.lua.execute('''
            local bgm=_BGMStateLogic
            bgm:BuildRouteStateMaps()
            assert(bgm:ResolveState('OPEN_UI_TOUR','UI_TOUR')=='HOME')
        ''')

    def test_league_sample_columns_preserve_authored_origins_and_share_row_spacing(self):
        self.lua.execute('''
            for i,p in ipairs(pages)do if p.group=='HeadquartersUI'and p.focus=='ScreenRoot/Window/ContentRoot/HOME'then tour:Show(i);break end end
            local base='ScreenRoot/Window/ContentRoot/HOME/LeaguePanel/'
            local parent=tour.Entities[base..'RowTemplate'].Parent
            local function child(name)for _,e in ipairs(parent.children)do if e.Name==name then return e end end end
            local rank=child('TourSample_RowTemplate_1')
            local name=child('TourSample_RowNameTemplate_1')
            local points=child('TourSample_RowPointsTemplate_1')
            local name2=child('TourSample_RowNameTemplate_2')
            local expected={}
            for _,node in ipairs(_UITourCatalogLogic:Group('HeadquartersUI').nodes)do
                if node.sampleRows then expected[node.path]=node.sampleRows end
            end
            local nameRows=expected[base..'RowNameTemplate']
            assert(rank and name and points and name2)
            assert(rank.UITransformComponent.anchoredPosition.x==26)
            assert(name.UITransformComponent.anchoredPosition.x==128,'name column was reflowed')
            assert(points.UITransformComponent.anchoredPosition.x==565,'points column was reflowed')
            assert(name.UITransformComponent.AlignmentOption==4)
            assert(nameRows and nameRows.spacing>0)
            assert(name.UITransformComponent.anchoredPosition.y==nameRows.position.y)
            assert(name2.UITransformComponent.anchoredPosition.y==nameRows.position.y-nameRows.spacing)
            assert(rank.TextGUIRendererComponent.Text=='1')
            assert(before==originalFingerprint())
        ''')

    def test_sample_descendant_visibility_uses_authored_state_after_a_warm_source(self):
        self.lua.execute('''
            local base='ScreenRoot/Window/Gallery/RosterGrid/Template/MotionContent/'
            local source=originals.ExpeditionMaintenanceUI[base..'Band/Name']
            source.Enable=false
            local warmFingerprint=originalFingerprint()
            for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI'and p.focus=='ScreenRoot/Window/Gallery'then tour:Show(i);break end end
            local template=tour.Entities[base..'Band/Name']
            assert(template.Enable,'authored node was not restored')
            local grid=tour.Entities['ScreenRoot/Window/Gallery/RosterGrid']
            local function child(e,name)for _,c in ipairs(e.children)do if c.Name==name then return c end end end
            local sample=child(grid,'TourSample_Template_1')
            assert(sample)
            assert(child(child(child(sample,'MotionContent'),'Band'),'Name').EnabledInHierarchy,'sample retained a hidden source descendant')
            assert(warmFingerprint==originalFingerprint(),'warm source was changed')
        ''')

    def test_native_fixture_batches_resume_and_complete_the_entire_catalog(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='UI_TOUR'
            _UITransitionStatusLogic={IsIdle=function()return true end}
            ButtonClickEvent=setmetatable(ButtonClickEvent,{__call=function()return{}end})
            wait=function()end
            fixtureLogs={};fixtureErrors={}
            log=function(line)table.insert(fixtureLogs,line)end
            log_error=function(line)table.insert(fixtureErrors,line)end
        ''')
        fixture = (ROOT / 'tools/msw/fixtures/ui_tour_client.lua').read_text(encoding='utf-8')
        self.lua.execute(fixture)
        self.lua.execute('assert(tour._T.TourVerification.visited==4 and tour.Index==5)')
        count = int(self.lua.eval('#pages'))
        for _ in range((count + 3) // 4 - 1):
            self.lua.execute(fixture)
        self.lua.execute('''
            assert(tour._T.TourVerification==nil and tour.Index==1)
            assert(#fixtureErrors==0,table.concat(fixtureErrors,'; '))
            assert(fixtureLogs[#fixtureLogs]=='TOUR_VERIFY_DONE visited='..#pages..' failures=0 nextPrevious=true readonly=true')
            assert(before==originalFingerprint())
        ''')


if __name__ == '__main__':
    unittest.main()
