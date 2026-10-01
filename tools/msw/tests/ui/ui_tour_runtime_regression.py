"""Execute the authored tour against detached entity, input and catalog ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class UITourRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UITourUILogic')
        self.h.load_class('UITourCatalogLogic')
        self.lua = self.h.lua
        self.lua.execute(r'''
            maker,published,nextId=true,false,0
            Vector2=function(x,y)return{x=x,y=y}end
            Vector3=function(x,y,z)return{x=x,y=y,z=z}end
            Environment={IsMakerPlay=function()return maker end,IsPublishedPlay=function()return published end}
            ButtonClickEvent={};ButtonComponent='MOD.Core.ButtonComponent'
            UITouchReceiveComponent='MOD.Core.UITouchReceiveComponent'
            TextGUIRendererInputComponent='MOD.Core.TextGUIRendererInputComponent'
            GridViewComponent='MOD.Core.GridViewComponent';SliderComponent='MOD.Core.SliderComponent'
            AlignmentType={Center=0}
            _PresentationCopyCatalogLogic={Text=function(_,key)return '문구 '..key end}
            _SoundService={PlaySound=function()end}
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
                e.UITransformComponent={RectSize=Vector2(500,300),anchoredPosition=Vector2(0,0),UIScale=Vector3(1,1,1),Pivot=Vector2(.5,.5)}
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
            world['/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/OpsHeader/UITourButton']=newEntity('Entry',nil)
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
            world['/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/OpsHeader/UITourButton']:SendEvent(ButtonClickEvent)
            assert(routes[#routes]=='OPEN_UI_TOUR')
            tour:Control('Toolbar/Close'):SendEvent(ButtonClickEvent)
            assert(routes[#routes]=='OPEN_OPERATIONS_ADMIN')
            local old=tour.Roots[1];tour:OnEndPlay()
            assert(old.destroyed and #tour.Roots==0 and #tour.Bindings==0 and not tour.IsOpen)
            assert(before==originalFingerprint())
        ''')

    def test_published_environment_hides_entry_and_rejects_open(self):
        self.lua.execute('''
            tour:OnEndPlay();published=true;tour:OnBeginPlay();tour:Open()
            assert(not tour.IsOpen)
            assert(not world['/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/OpsHeader/UITourButton'].Enable)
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
                    assert(child(child(sample,'Band'),'Name').TextGUIRendererComponent.Text=='탐험가 루나')
                    assert(child(sample,'Level').TextGUIRendererComponent.Text=='Lv. 40')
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
            local portrait=originals.ExpeditionMaintenanceUI['ScreenRoot/Window/Gallery/RosterGrid/Template/Avatar/Portrait']
            local body=newEntity('NativeAvatarBody',portrait);table.insert(portrait.children,body)
            for i,p in ipairs(pages)do if p.group=='ExpeditionMaintenanceUI' and p.focus=='ScreenRoot/Window/Gallery'then tour:Show(i);break end end
            assert(tour.Entities['ScreenRoot/Window/Gallery/RosterGrid/RuntimeRoster1']==nil)
            assert(not live.destroyed and grid.children[#grid.children]==live)
            assert(isvalid(tour.Entities['ScreenRoot/Window/Gallery/RosterGrid/Template/Avatar/Portrait/NativeAvatarBody']))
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


if __name__ == '__main__':
    unittest.main()
