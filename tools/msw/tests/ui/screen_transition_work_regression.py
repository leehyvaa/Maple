"""Transition work stays proportional to changed visuals without stale UI or new I/O."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ScreenTransitionWorkRegression(unittest.TestCase):
    def test_single_screen_lookup_does_not_copy_registry_and_observes_reregistration(self):
        self.h.load_class('UIScreenRegistryLogic')
        self.h.lua.execute('''
            local registry=_UIScreenRegistryLogic
            registry:Register('A','/old',function() end)
            registry:Register('BASE','',function() end)
            local original=registry.GetModalRootMap
            local copies=0
            registry.GetModalRootMap=function(self) copies=copies+1;return original(self) end
            for i=1,100 do assert(registry:ResolveModalRootPath('A')=='/old') end
            assert(copies==0,'single-key lookup copied every screen')
            registry:Register('A','/new',function() end)
            assert(registry:ResolveModalRootPath('A')=='/new','reregistration was cached')
            assert(registry:ResolveModalRootPath('BASE')=='' and registry:ResolveModalRootPath('missing')=='')
            local exported=registry:GetModalRootMap();exported.A='/modified'
            assert(registry:ResolveModalRootPath('A')=='/new','caller mutation changed registry')
            registry:OnEndPlay();assert(registry:ResolveModalRootPath('A')=='')
        ''')

    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')  # 2026-10-16 clock delta / live auto ports
        self.h.lua.execute('''
            isvalid=function(e) return e~=nil and e.destroyed~=true end
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Color=setmetatable({white={r=1,g=1,b=1,a=1}},
                {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
        ''')

    def test_shared_and_nested_roots_normalize_each_renderer_once_per_pass(self):
        self.h.load_class('SlicedButtonPresentationLogic')
        self.h.lua.execute('''
            local p=_SlicedButtonPresentationLogic
            local child={Id='child',EnabledInHierarchy=true}
            local root={Id='root',EnabledInHierarchy=true}
            local nested={Id='nested',EnabledInHierarchy=true,Parent=root}
            child.Parent=nested
            function root:GetChildComponentsByTypeName() return {{Entity=nested},{Entity=child}} end
            function nested:GetChildComponentsByTypeName() return {{Entity=child}} end
            -- The nested current owner is discovered first; its ancestor must still normalize first.
            local paths={owner=nested,alias=root,nested=nested,['/ui/Shared']=root}
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='MANAGEMENT'}
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function() return 'owner' end,
                GetModalRootMap=function() return {A='alias',B='nested',C='owner'} end}
            _EntityService={GetEntityByPath=function(_,path) return paths[path] end}
            p.SharedGroupNames={'Shared'}
            local calls,order={},{}
            p.NormalizeEntity=function(_,e) calls[e.Id]=(calls[e.Id] or 0)+1;table.insert(order,e.Id) end
            p:NormalizeVisible()
            assert(calls.root==1 and calls.nested==1 and calls.child==1,'duplicate normalization')
            assert(table.concat(order,',')=='root,nested,child','nested layout ran before its parent')
            p:NormalizeVisible()
            assert(calls.root==2 and calls.child==2,'next pass must still reconcile dynamic changes')
        ''')

    def test_combat_lookup_reuses_live_handles_but_retries_missing_and_replaced_entities(self):
        self.h.load_class('PlacementCombatPresenterLogic', {'Find'})
        self.h.lua.execute('''
            local p=_PlacementCombatPresenterLogic
            local calls=0
            local entities={}
            _EntityService={GetEntityByPath=function(_,path) calls=calls+1;return entities[path] end}
            local path=p.BoardPath..'/GridSurface/Cell1'
            local first={Path=path}
            entities[path]=first
            assert(p:Find('/GridSurface/Cell1')==first)
            assert(p:Find('/GridSurface/Cell1')==first and calls==1,'same board path queried again')
            first.destroyed=true
            local replacement={Path=path};entities[path]=replacement
            assert(p:Find('/GridSurface/Cell1')==replacement and calls==2)
            assert(p:Find('/late')==nil)
            entities[p.BoardPath..'/late']={Path=p.BoardPath..'/late'}
            assert(p:Find('/late')~=nil,'missing lookup was cached')
            replacement.Path='moved'
            entities[path]={Path=path}
            assert(p:Find('/GridSurface/Cell1')==entities[path],'reparented handle reused')
            p.BoardPath='/replacement'
            assert(p:Find('/GridSurface/Cell1')==nil,'board switch retained old handle')
        ''')

    def setup_map(self):
        self.h.load_class('ManualExplorationMapPresenterLogic')
        self.h.lua.execute('''
            p=_ManualExplorationMapPresenterLogic
            paints=0;bossPaints=0;locale='ko';skin='FOREST';skinRuid='ready'
            _PresentationCopyCatalogLogic={CurrentLocaleId=function() return locale end}
            _DungeonUISkinLogic={ApplyNodeStates=function() paints=paints+1 end,
                ActiveTheme=function() return skin end,Ruid=function() return skinRuid end}
            p.ApplyBossNodeMarker=function() bossPaints=bossPaints+1 end
            bossSightings=0;_FeatureIntroCardLogic={RaiseTriggerAt=function() bossSightings=bossSightings+1 end}
            function makeNode(id)
                local children={}
                for _,name in ipairs({'Visual','Visited','Ready','Current','Label','TypeBadge','TypeText'}) do
                    children[name]={Enable=true,SpriteGUIRendererComponent={},TextGUIRendererComponent={}}
                    children[name].GetChildByName=function(_,key) return children[key] end
                end
                return {Id=id,Enable=false,ButtonComponent={},UITransformComponent={},
                    SpriteGUIRendererComponent={},GetChildByName=function(_,name) return children[name] end,
                    Destroy=function(e) e.destroyed=true end}
            end
            p.NodeByKey={A=makeNode('A'),B=makeNode('B')}
            p.EdgeByKey={AB=makeNode('AB')}
            p.NodePoolList={p.NodeByKey.A,p.NodeByKey.B}
            p.EdgePoolList={p.EdgeByKey.AB}
            p.NodeTemplate={};p.EdgeTemplate={}
            a={key='A',nodeId='A',active=true,canMove=true,isCurrent=false,wasVisited=false,
                position=Vector2(1,2),typeLabel='Rest',discoveredType='REST'}
            b={key='B',nodeId='B',active=true,canMove=false,isCurrent=true,wasVisited=true,
                position=Vector2(3,4),typeLabel='Boss',discoveredType='BOSS',bossVisible=true,
                bossTier='MAIN',bossHpPercent=80,bossHpText='80%',bossMonsterId='boss',bossEngaged=false}
            edge={key='AB',active=true,position=Vector2(2,3),rotation=Vector3(0,0,45),
                size=Vector2(80,4),color=Color(1,1,1,1)}
        ''')

    def test_map_repaints_only_changed_nodes_and_keeps_input_lock_independent(self):
        self.setup_map()
        self.h.lua.execute('''
            p:RenderNodes({a,b});assert(paints==2)
            p.NodeByKey.A.ButtonComponent.Enable=false
            p:RenderNodes({a,b})
            assert(paints==2,'unchanged nodes repainted')
            assert(p.NodeByKey.A.ButtonComponent.Enable,'request lock did not reconcile')
            b.bossHpPercent=70;b.bossHpText='70%';p:RenderNodes({a,b});assert(paints==3)
            b.bossEngaged=true;p:RenderNodes({a,b});assert(paints==4)
            b.position.x=99;p:RenderNodes({a,b});assert(paints==5,'mutable position was aliased')
            b.discoveredType=nil;p:RenderNodes({a,b});assert(paints==6,'removed field was missed')
            locale='en';p:RenderNodes({a,b});assert(paints==8,'locale change stayed stale')
            skin='SNOW';p:RenderNodes({a,b});assert(paints==10,'theme change stayed stale')
            skinRuid='late-resource';p:RenderNodes({a,b});assert(paints==12,'late skin stayed stale')
        ''')

    def test_hidden_or_omitted_topology_never_survives_and_return_repaints(self):
        self.setup_map()
        self.h.lua.execute('''
            p:RenderNodes({a,b});p:RenderEdges({edge})
            p:RenderNodes({a});p:RenderEdges({})
            assert(not p.NodeByKey.B.Enable and not p.EdgeByKey.AB.Enable,'hidden topology survived')
            b.active=false;p:RenderNodes({a,b});assert(not p.NodeByKey.B.Enable)
            b.active=true;p:RenderNodes({a,b});assert(p.NodeByKey.B.Enable)
            p.NodeByKey.B=makeNode('B-replaced');table.insert(p.NodePoolList,p.NodeByKey.B)
            local before=paints;p:RenderNodes({a,b});assert(paints==before+1,'replacement was not initialized')
            p:RenderNodes({});assert(not p.NodeByKey.A.Enable and not p.NodeByKey.B.Enable)
            p:RenderNodes({a,b});assert(p.NodeByKey.A.Enable and p.NodeByKey.B.Enable)
        ''')

    def test_edges_update_geometry_and_palette_without_disabling_unchanged_segments(self):
        self.setup_map()
        self.h.lua.execute('''
            local entity=p.EdgeByKey.AB
            local values={Enable=false};local disables=0
            entity.Enable=nil
            setmetatable(entity,{__index=values,__newindex=function(t,k,v)
                if k=='Enable' then if v==false then disables=disables+1 end;values[k]=v
                else rawset(t,k,v) end
            end})
            p:RenderEdges({edge});local before=disables
            p:RenderEdges({edge});assert(disables==before,'unchanged edge blinked off')
            edge.position.x=42;edge.color.r=.2;edge.size.x=99
            p:RenderEdges({edge})
            assert(entity.Enable and entity.UITransformComponent.anchoredPosition.x==42)
            assert(entity.UITransformComponent.RectSize.x==99 and entity.SpriteGUIRendererComponent.Color.r==.2)
            p:RenderEdges({});assert(not entity.Enable)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
