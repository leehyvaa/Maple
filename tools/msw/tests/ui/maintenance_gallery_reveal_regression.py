"""Execute gallery, avatar cache and progressive reveal with deferred native/resource callbacks."""
import unittest

from tools.msw.tests.ui import warehouse_browse_regression as warehouse


class MaintenanceGalleryReveal(unittest.TestCase):
    def setUp(self):
        fixture = warehouse.WarehouseRevealVisibility()
        fixture.setUp()
        self.h = fixture.h
        self.h.load_class('MaintenanceDetailLayoutLogic')
        self.h.load_class('AvatarAppearanceUILogic')
        self.h.lua.execute('''
            g=_MaintenanceDetailLayoutLogic
            function node(id,parent)
                local e={Id=id,Name=id,Enable=true,Parent=parent,children={},
                    UITransformComponent={RectSize=Vector2(180,224),UIScale=Vector3(1,1,1),anchoredPosition=Vector2(0,0)},
                    CanvasGroupComponent={GroupAlpha=1,Interactable=true},SpriteGUIRendererComponent={},
                    TextGUIRendererComponent={},ButtonComponent={},CostumeManagerComponent={}}
                setmetatable(e,{__index=function(t,k)
                    if k=='EnabledInHierarchy' then return t.Enable and (not t.Parent or t.Parent.EnabledInHierarchy) end
                end})
                function e:GetChildByName(name)
                    if not self.children[name] then self.children[name]=node(self.Id..'/'..name,self) end
                    return self.children[name]
                end
                e.Children={ToTable=function()local a={};for _,c in pairs(e.children)do a[#a+1]=c end;return a end}
                function e:ConnectEvent(_,fn) self.click=fn;return fn end
                function e:DisconnectEvent()self.click=nil end
                return e
            end
            window=node('window'); nodes={}
            function control(path)
                if not nodes[path] then nodes[path]=node(path,window) end
                return nodes[path]
            end
            gallery=control('Gallery');roster=control('Gallery/RosterGrid');roster.Parent=gallery
            refreshes=0;scrollResets=0
            grid={Entity=roster,TotalCount=3,FixedCount=3,CellSize=Vector2(180,224),Spacing=Vector2(0,0),
                Padding={top=0,bottom=0},UseScroll=true,
                Refresh=function(_,reset,force) assert(reset and force);refreshes=refreshes+1 end,
                SetScrollPositionByItemIndex=function(_,index)assert(index==0);scrollResets=scrollResets+1 end}
            roster.GridViewComponent=grid;roster.UITransformComponent.RectSize=Vector2(540,224)
            currentTab='CHARACTER';loading=false;snapshot={lifecycle={}};screen=node('screen')
            view={ScreenRoot=screen,GetTemp=function()return{maintenanceLoading=loading}end,
                GetCurrentTab=function()return currentTab end,GetSnapshot=function()return snapshot end,
                GetCharacterIds=function()return{'m1','m2','m3'}end,
                GetSelectedCharacterId=function()return''end,CharacterDisplayName=function(c)return c.characterId end}
            for _,key in ipairs({'CharacterTab','InstructorTab','CharacterRail'})do view[key]=node(key)end
            for _,key in ipairs({'CloseButton','GrowthTabButton','SpecialTabButton','CharacterTabButton','InstructorTabButton'})do
                view[key]={Entity=node(key)}
            end
            g.GetContext=function()return view end;g.Control=function(_,path)return control(path)end
            g.CellBindings={};g.Connections={};g.Mode='GALLERY';g.CareerSource=snapshot
            g.BuildMembers=function()return g.Members end
            g.Members={{characterId='m1',appearance={bodyRuid='body1'}},
                {characterId='m2',appearance={bodyRuid='body2'}},{characterId='m3',appearance={bodyRuid='body3'}}}
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
            _UILargeScreenLayoutLogic={PrepareScreenTitle=function()end,PrepareCurrentLayout=function()end}
            _CharacterDetailUILogic={Snapshot=nil}
            _MaintenanceInstructorLayoutLogic={_T={},CellBindings={},Control=function()return node('instructor')end}
            _PresentationCopyCatalogLogic={Text=function(_,s)return s end,FormatLegacy=function(_,s)return s end}
            _CharacterAbilityStarPresenterLogic={Render=function()end}
            Color={white={},FromHexCode=function()return{}end};TransitionType={None=0}
            g.SetGalleryButton=function()end;g.SetQuickContentVisible=function()end
            g.SelectedCharacter=function()return nil end
            PreloadResultStatus={Success=1,Failure=2};loads={}
            _ResourceService={PreloadAsync=function(_,ruids,done)loads[#loads+1]={ruids=ruids,done=done}end}
            _AvatarAppearanceUILogic:OnBeginPlay()
            function complete_load(i,fail)
                local statuses={};for j=1,#loads[i].ruids do statuses[j]=fail and 2 or 1 end
                loads[i].done(statuses)
            end
            cells={}
            for i=1,3 do cells[i]=node('cell'..i,roster);roster.children['cell'..i]=cells[i]end
            template=roster:GetChildByName('Template');template.Enable=false
            nodes['Gallery/RosterGrid/Template']=template
            local render=g.RenderCard
            g.RenderCard=function(self,index,cell)
                local content=cell:GetChildByName('MotionContent')
                if not content.Enable then fills=(fills or 0)+1 end
                return render(self,index,cell)
            end
            function begin()
                g:ArmGalleryReveal(false);g:Render()
            end
            function stage(i,cell)g:StageCard(i,cell or cells[i])end
            local oldTick=tick
            function tick()oldTick();g:OnUpdate(0.02)end
            function settle(n)for _=1,(n or 40)do tick()end end
            function finish_loads()for i=1,#loads do complete_load(i)end end
            function content(i)return cells[i]:GetChildByName('MotionContent')end
        ''')

    def test_deferred_refresh_hides_entire_pool_and_template(self):
        self.h.lua.execute('''
            begin()
            assert(refreshes==1 and roster.CanvasGroupComponent.GroupAlpha==0)
            for i=1,3 do assert(not content(i).Enable)end
            assert(not template:GetChildByName('MotionContent').Enable)
            settle();assert(#shown==0 and not grid.UseScroll)
        ''')

    def test_first_boot_initializes_missing_motion_groups_before_alpha_access(self):
        self.h.lua.execute('''
            CanvasGroupComponent={}
            local added=0
            local items={content(1),content(2),content(3),template:GetChildByName('MotionContent')}
            for _,e in ipairs(items)do
                e.CanvasGroupComponent=nil
                e.AddComponent=function(self,kind)
                    assert(kind==CanvasGroupComponent and not self.Enable)
                    assert(self.CanvasGroupComponent==nil)
                    added=added+1
                    self.CanvasGroupComponent={GroupAlpha=1,Interactable=true}
                end
            end
            begin()
            assert(added==4 and refreshes==1)
            for _,e in ipairs(items)do assert(not e.Enable and e.CanvasGroupComponent.GroupAlpha==0)end
            for i=1,3 do stage(i)end
            settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1,2,3')
            g:CancelMemberReveal();assert(added==4,'existing groups must not be replaced')
        ''')

    def test_native_new_cells_enabled_before_binding_remain_covered(self):
        self.h.lua.execute('''
            begin()
            -- Maker can activate freshly cloned children before OnRefresh delivers their index.
            -- The grid cover must survive this native phase, then StageCard disables each visual.
            for _,index in ipairs({3,2,1})do
                content(index).Enable=true
                assert(roster.CanvasGroupComponent.GroupAlpha==0,'unbound clone escaped the cover')
                stage(index)
                assert(not content(index).Enable,'binding must take over the native clone visibility')
                tick()
                assert(#shown==0)
            end
            settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1,2,3')
        ''')

    def test_late_first_cells_and_slow_portrait_never_show_middle_cards(self):
        self.h.lua.execute('''
            begin();stage(3);tick();stage(2);settle()
            assert(#shown==0 and #loads==0 and roster.CanvasGroupComponent.GroupAlpha==0)
            stage(1);tick();assert(roster.CanvasGroupComponent.GroupAlpha==0)
            settle();assert(fills==3 and #loads==3 and #shown==0)
            complete_load(3);complete_load(2);settle(100)
            assert(#shown==0,'slow first portrait must not time out')
            complete_load(1)
            assert(not content(1).Enable,'resource completion must not reveal artwork')
            settle()
            assert(table.concat(shown,',')=='1,2,3')
            for i=1,3 do
                assert(content(i):GetChildByName('Band'):GetChildByName('Name').TextGUIRendererComponent.Text=='m'..i)
                assert(content(i):GetChildByName('Avatar'):GetChildByName('Portrait').CostumeManagerComponent.CustomBodyEquip=='body'..i)
            end
        ''')

    def test_native_enable_and_motion_cancel_cannot_expose_unrevealed_artwork(self):
        self.h.lua.execute('''
            begin();stage(1);stage(2);stage(3);settle();finish_loads()
            for i=1,3 do
                cells[i].Enable=true
                _UIMotionLogic:Cancel(content(i))
                assert(not content(i).Enable)
            end
            settle();assert(table.concat(shown,',')=='1,2,3')
        ''')

    def test_repeated_visits_ignore_old_portraits_and_restart_at_one(self):
        self.h.lua.execute('''
            begin();for i=1,3 do stage(i)end;settle()
            assert(#loads==3)
            for visit=1,12 do
                g:HideGalleryShell()
                for i=1,3 do assert(not content(i).Enable)end
                for i=1,3 do g.Members[i]={characterId='new'..visit..i,appearance={bodyRuid='body'..visit..'-'..i}}end
                begin();stage(3);tick();assert(#shown==0)
            end
            for i=1,3 do complete_load(i)end
            assert(#shown==0 and not content(3):GetChildByName('Avatar'):GetChildByName('Portrait').Enable)
            stage(2);stage(1);settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1,2,3')
            assert(content(1):GetChildByName('Avatar'):GetChildByName('Portrait').CostumeManagerComponent.CustomBodyEquip=='body12-1')
        ''')

    def test_recycled_cell_rejects_old_clear_and_resource_completion(self):
        self.h.lua.execute('''
            begin();for i=1,3 do stage(i)end;settle();finish_loads();settle()
            g.Members[4]={characterId='four',appearance={bodyRuid='four'}}
            g.Members[5]={characterId='five',appearance={bodyRuid='five'}}
            stage(4,cells[1]);settle();local old=#loads
            stage(5,cells[1]);g:ClearCard(4,cells[1]);settle();local newest=#loads
            complete_load(old);settle();assert(not content(1).Enable)
            complete_load(newest);settle();assert(content(1).Enable)
            assert(content(1):GetChildByName('Avatar'):GetChildByName('Portrait').CostumeManagerComponent.CustomBodyEquip=='five')
            assert(shown[#shown]==5)
        ''')

    def test_failed_portrait_releases_order_without_reusing_old_costume(self):
        self.h.lua.execute('''
            begin();for i=1,3 do stage(i)end;settle()
            complete_load(1,true);complete_load(2);complete_load(3);settle()
            assert(table.concat(shown,',')=='1,2,3')
            assert(not content(1):GetChildByName('Avatar'):GetChildByName('Portrait').Enable)
            assert(content(1):GetChildByName('Band'):GetChildByName('Name').TextGUIRendererComponent.Text=='m1')
        ''')

    def test_empty_loading_and_same_list_return_use_new_native_refresh(self):
        self.h.lua.execute('''
            loading=true;g.Members={};begin();settle()
            assert(roster.CanvasGroupComponent.GroupAlpha==0 and #shown==0)
            loading=false;settle();assert(grid.UseScroll and roster.CanvasGroupComponent.GroupAlpha==1)
            local before=refreshes;begin();assert(refreshes==before+1)
        ''')

    def test_same_identity_refresh_preserves_visible_card_and_scroll(self):
        self.h.lua.execute('''
            begin();for i=1,3 do stage(i)end;settle();finish_loads();settle()
            local count=#shown;local before=refreshes
            g.Members[1].level=99;g:Render();settle()
            assert(refreshes==before and #loads==3 and #shown==count)
            assert(content(1):GetChildByName('Level').TextGUIRendererComponent.Text=='Lv.99')
            assert(content(1).Enable and grid.UseScroll)
        ''')

    def test_click_hides_cards_before_selection_cleanup(self):
        self.h.load_class('ExpeditionMaintenanceUILogic', only={'SelectTab'})
        self.h.lua.execute('''
            local v=_ExpeditionMaintenanceUILogic;v.CurrentTab='CHARACTER'
            _SupportDiagnosticLogic={ObserveTab=function()end}
            _UIScreenHistoryLogic={CaptureCurrent=function()
                assert(not gallery.Enable)
                for i=1,3 do assert(not content(i).Enable)end
            end}
            v.ClearBrowseSelection=function()
                assert(not gallery.Enable)
                for i=1,3 do assert(not content(i).Enable)end
            end
            v.CharacterTab=node('ct');v.InstructorTab=node('it');v.CharacterRail=node('rail')
            _WarehousePresentationLogic={Apply=function()end,Control=function()return{Enable=false}end}
            v.Render=function()end
            v:SelectTab('INSTRUCTOR');assert(v.CurrentTab=='INSTRUCTOR')
        ''')

    def test_sort_and_filter_clicks_hide_cards_before_rebuilding_members(self):
        self.h.lua.execute('''
            g.InstallDetailContext=function()end
            g:OnBeginPlay()
            begin();for i=1,3 do stage(i)end;settle();finish_loads();settle()
            local build=g.BuildMembers
            g.BuildMembers=function(self)
                for i=1,3 do assert(not content(i).Enable,'input must hide before rebuilding')end
                return build(self)
            end
            control('Gallery/SortMenu/Option0').click()
            assert(not grid.UseScroll and roster.CanvasGroupComponent.GroupAlpha==0)
            for i=1,3 do stage(i)end;settle()
            control('Gallery/Filter1').click()
            assert(g.Filter=='AVAILABLE' and roster.CanvasGroupComponent.GroupAlpha==0)
        ''')

    def test_long_frame_reduced_motion_and_late_completion_after_close(self):
        self.h.lua.execute('''
            _ClientDisplaySettingsLogic.IsReducedMotion=function()return true end
            begin();for i=1,3 do stage(i)end;settle();finish_loads()
            for expected=1,3 do
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+2
                q:OnUpdate(2)
                assert(#shown==expected,'long frame must reveal at most one card')
            end
            for i=1,3 do g.Members[i].appearance={bodyRuid='late'..i}end
            begin();for i=1,3 do stage(i)end;settle()
            g:OnEndPlay();finish_loads();settle()
            for i=1,3 do assert(not content(i).Enable)end
            assert(not q:IsOpen('MANAGEMENT_GALLERY'))
        ''')

    def test_cancelled_cell_during_fill_cannot_join_reveal_queue(self):
        self.h.lua.execute('''
            begin();for i=1,3 do stage(i)end
            local fill=g.RenderCard
            g.RenderCard=function(self,index,cell)
                fill(self,index,cell)
                if index==2 then self:ClearCard(index,cell)end
            end
            settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1','a cleared first-page cell must keep its turn')
            assert(not content(2).Enable)
            g.RenderCard=fill;stage(2);settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1,2,3')
        ''')

    def test_late_native_recycle_keeps_first_page_sequence_while_all_cells_are_clear(self):
        self.h.lua.execute('''
            begin();for i=1,3 do stage(i)end;settle()
            for i=1,3 do g:ClearCard(i,cells[i])end
            finish_loads();settle(100)
            assert(q:IsOpen('MANAGEMENT_GALLERY') and #shown==0)
            stage(3);settle(100);assert(#shown==0)
            stage(2);stage(1);settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1,2,3')
        ''')

    def test_new_request_during_roster_build_is_rendered_on_next_update(self):
        self.h.lua.execute('''
            begin()
            local build=g.BuildMembers;local interrupted=false
            g.BuildMembers=function(self)
                if not interrupted then
                    interrupted=true
                    self:ArmGalleryReveal(false)
                    self.Filter='INJURED'
                    self:Render()
                end
                return build(self)
            end
            g:Render()
            assert(not g.Rendering and g._T.galleryRenderPending)
            tick()
            assert(not g._T.galleryRenderPending and g._T.memberReveal.configured)
            stage(3);tick();assert(#shown==0)
            stage(1);stage(2);settle();finish_loads();settle()
            assert(table.concat(shown,',')=='1,2,3')
        ''')


if __name__ == '__main__':
    unittest.main()
