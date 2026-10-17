"""M windows keep the screen they were opened from under their translucent dim.

Exercises the authored UIScreenStateLogic.OpenExclusive and UITransitionLogic swap with
deterministic timers. Without the retained underlay only the opaque common background
was left under an M window's dim (2026-10-03 playtest: "불투명한 화면이 깔림")."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ModalUnderlayRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UITransitionLogic')
        self.h.load_class('UIMotionRunnerSupportLogic', {'Ease'})
        self.h.load_class('UIScreenRegistryLogic')
        self.h.load_class('UIScreenStateLogic', {'OpenExclusive', 'HideModalRoots', 'ForceBase'})
        self.lua = self.h.lua
        self.lua.execute('''
            timers={}; nextId=0; prepared={}; order={}
            _UtilLogic.ElapsedSeconds=0
            _TimerService={SetTimerRepeat=function(_,cb) nextId=nextId+1; timers[nextId]=cb; return nextId end,
                ClearTimer=function(_,id) timers[id]=nil end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            _UIPresentationRuleCatalogLogic={GetNumber=function() return 5 end}
            _UIMotionPresetCatalogLogic={Resolve=function() return {durationSeconds=0.2,delaySeconds=0,fromScale=1,toScale=1} end}
            _UIMotionLogic={Cancel=function() end}
            _UIPresentationMotionLogic={Cancel=function() end,
                PrepareScreenEnter=function(_,root) prepared[root.Id]=(prepared[root.Id] or 0)+1 end}
            _UILargeScreenLayoutLogic={PrepareCurrentLayout=function() end}
            _UITransitionStatusLogic={SetBusy=function() end}
            _UIScreenHistoryLogic={Pending=nil}
            _UIScreenFocusPresenterLogic={ApplyOwner=function() end}
            _UIScreenDismissCatalogLogic={GetEntries=function() return {
                {screen='*',owner='/ui/Reward/ScreenRoot',size='S'},
                {screen='MANAGEMENT|MEMBER_DETAIL',owner='/ui/Loadout/ScreenRoot/Window',size='M'},
                {screen='MANAGEMENT',owner='/ui/Maint/ScreenRoot/Window',size='L'},
                {screen='SHOP',owner='/ui/Shop/ScreenRoot/Window',size='L'},
                {screen='MAGIC_ENGRAVING',owner='/ui/Engrave/ScreenRoot/Window',size='M'},
                {screen='EXPEDITION_PROFILE',owner='/ui/Profile/ScreenRoot/Window',size='M'},
            } end}
            entities={}
            local function group(name) local e={Id=name,Enable=true,UITransformComponent={name=name}}
                entities['/ui/'..name]=e; table.insert(order,name) end
            local function root(name,path) local e={Id=name,Enable=false,UITransformComponent={name=name},
                CanvasGroupComponent={GroupAlpha=1,Interactable=true}}; entities[path]=e; return e end
            for _,name in ipairs({'Engrave','Profile','Home','Maint','Shop','Reward'}) do group(name) end
            local screens={PRODUCT_HOME='/ui/Home/ScreenRoot',MANAGEMENT='/ui/Maint/ScreenRoot',
                MEMBER_DETAIL='/ui/Maint/ScreenRoot',SHOP='/ui/Shop/ScreenRoot',
                MAGIC_ENGRAVING='/ui/Engrave/ScreenRoot',EXPEDITION_PROFILE='/ui/Profile/ScreenRoot',
                REWARD_SUMMARY='/ui/Reward/ScreenRoot'}
            for screen,path in pairs(screens) do
                if entities[path]==nil then root(screen,path) end
                _UIScreenRegistryLogic:Register(screen,path,function() end)
            end
            _EntityService={GetEntityByPath=function(_,path) return entities[path] end}
            local function indexOf(t) for i,n in ipairs(order) do if n==t.name then return i-1 end end end
            _UILogic={GetSiblingIndex=function(_,t) return indexOf(t) end,
                SetSiblingIndex=function(_,t,i) table.remove(order,indexOf(t)+1); table.insert(order,i+1,t.name) end}
            state=_UIScreenStateLogic
            state.PublishStateChanged=function() end
            state.CurrentLayer='MODAL'; state.CurrentScreen='SHOP'
            entities['/ui/Shop/ScreenRoot'].Enable=true
            local handlers={OPEN_MANAGEMENT='MANAGEMENT',OPEN_SHOP='SHOP',OPEN_MAGIC_ENGRAVING='MAGIC_ENGRAVING',
                OPEN_EXPEDITION_PROFILE='EXPEDITION_PROFILE',OPEN_PRODUCT_HOME='PRODUCT_HOME'}
            view=_UITransitionLogic; view.Ready=true
            view.Routes={}
            for action,_ in pairs(handlers) do view.Routes[action]={enabled=true} end
            view:RegisterRoutePort('dispatch',function(action) state:OpenExclusive(handlers[action]) end)
            view:RegisterRoutePort('known',function() return true end)
            function go(action)
                view:Request(action,'')
                for _=1,40 do _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
                    local copy={}; for id,cb in pairs(timers) do copy[id]=cb end
                    for _,cb in pairs(copy) do cb() end end
                assert(view.State=='IDLE' and next(timers)==nil)
            end
            function rootOf(screen) return entities[_UIScreenRegistryLogic:ResolveModalRootPath(screen)] end
        ''')

    def test_m_window_over_l_screen_keeps_it_dimmed_and_returns_without_blanking(self):
        self.lua.execute('''
            go('OPEN_MANAGEMENT')
            local maint, engrave, shop = rootOf('MANAGEMENT'), rootOf('MAGIC_ENGRAVING'), rootOf('SHOP')
            assert(maint.Enable and not shop.Enable and maint.CanvasGroupComponent.Interactable)
            go('OPEN_MAGIC_ENGRAVING')
            -- The maintenance screen stays fully visible under the engraving film, input locked.
            assert(engrave.Enable and maint.Enable)
            assert(maint.CanvasGroupComponent.GroupAlpha==1 and maint.CanvasGroupComponent.Interactable==false)
            assert(state.ModalUnderlayRoot==maint and state.ModalUnderlayPath=='/ui/Maint/ScreenRoot')
            assert(engrave.CanvasGroupComponent.Interactable and engrave.CanvasGroupComponent.GroupAlpha==1)
            -- Sibling order: the engraving group renders above the maintenance group.
            assert(_UILogic:GetSiblingIndex({name='Engrave'}) > _UILogic:GetSiblingIndex({name='Maint'}))
            local before=prepared.MANAGEMENT or 0
            go('OPEN_MANAGEMENT')
            -- Closing onto the retained screen does not stage an entrance or blank it.
            assert((prepared.MANAGEMENT or 0)==before)
            assert(maint.Enable and maint.CanvasGroupComponent.GroupAlpha==1 and maint.CanvasGroupComponent.Interactable)
            assert(not engrave.Enable and state.ModalUnderlayRoot==nil)
        ''')

    def test_l_to_l_and_shared_root_routes_keep_no_underlay(self):
        self.lua.execute('''
            go('OPEN_MANAGEMENT')
            assert(state.ModalUnderlayRoot==nil and not rootOf('SHOP').Enable)
            -- MEMBER_DETAIL shares the maintenance root; the loadout M row is another group's owner.
            assert(state:IsMediumScreen('MEMBER_DETAIL')==false and state:IsMediumScreen('MANAGEMENT')==false)
            assert(state:IsMediumScreen('MAGIC_ENGRAVING') and state:IsMediumScreen('EXPEDITION_PROFILE'))
            go('OPEN_SHOP')
            assert(state.ModalUnderlayRoot==nil and not rootOf('MANAGEMENT').Enable)
        ''')

    def test_m_to_m_inherits_and_leaving_releases_the_underlay(self):
        self.lua.execute('''
            go('OPEN_MANAGEMENT'); go('OPEN_MAGIC_ENGRAVING'); go('OPEN_EXPEDITION_PROFILE')
            local maint=rootOf('MANAGEMENT')
            assert(state.ModalUnderlayRoot==maint and maint.Enable and not rootOf('MAGIC_ENGRAVING').Enable)
            assert(rootOf('EXPEDITION_PROFILE').Enable and maint.CanvasGroupComponent.Interactable==false)
            go('OPEN_SHOP')
            assert(state.ModalUnderlayRoot==nil and not maint.Enable and maint.CanvasGroupComponent.Interactable)
            assert(rootOf('SHOP').Enable)
        ''')

    def test_member_window_keeps_the_shared_maintenance_root_on(self):
        # 2026-10-16: opening a member switched the shared maintenance root off and on and staged a fresh
        # entrance (alpha 0) until the route finished; a frame in between showed the home through it.
        self.lua.execute('''
            go('OPEN_PRODUCT_HOME'); go('OPEN_MANAGEMENT')
            local path='/ui/Maint/ScreenRoot'
            local real=entities[path]; local offWrites=0
            entities[path]=setmetatable({}, {__index=real, __newindex=function(_,k,v)
                if k=='Enable' and v==false then offWrites=offWrites+1 end
                real[k]=v end})
            assert(state.ProductHomeUnderlay and real.Enable)
            local before=prepared.MANAGEMENT or 0
            state:OpenExclusive('MEMBER_DETAIL')
            assert(offWrites==0 and real.Enable and (prepared.MANAGEMENT or 0)==before,
                'the member window must not switch the shared root off or stage its entrance')
            assert(state.CurrentScreen=='MEMBER_DETAIL' and real.CanvasGroupComponent.GroupAlpha==1)
            state:OpenExclusive('MANAGEMENT')
            assert(offWrites==0 and real.Enable and (prepared.MANAGEMENT or 0)==before, 'closing back keeps it too')
            -- Another screen with its own root still replaces it.
            state:OpenExclusive('SHOP')
            assert(offWrites==1 and not real.Enable)
        ''')

    def test_screen_swap_never_leaves_both_screens_see_through(self):
        # 2026-10-16: closing appearance back to a member faded both L screens at once, so the retained home
        # showed between them. The lower screen now holds still and opaque while the upper one fades.
        self.lua.execute('''
            go('OPEN_PRODUCT_HOME'); go('OPEN_MANAGEMENT')
            local maint, shop = rootOf('MANAGEMENT'), rootOf('SHOP')
            -- Shop's group draws above maintenance: the arriving shop fades in over a still maintenance screen.
            view:Request('OPEN_SHOP','')
            assert(view.CrossFade.holdSide=='outgoing', tostring(view.CrossFade.holdSide))
            for _=1,4 do _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
                local copy={}; for id,cb in pairs(timers) do copy[id]=cb end
                for _,cb in pairs(copy) do cb() end
                if view.CrossFade ~= nil then
                    assert(maint.CanvasGroupComponent.GroupAlpha==1, 'lower screen stays opaque')
                    assert(maint.UITransformComponent.UIScale==nil, 'lower screen does not shrink')
                end
            end
            for _=1,40 do _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
                local copy={}; for id,cb in pairs(timers) do copy[id]=cb end
                for _,cb in pairs(copy) do cb() end end
            assert(shop.Enable and shop.CanvasGroupComponent.GroupAlpha==1 and not maint.Enable)
            -- Going back down: the arriving maintenance screen is underneath and shows at once.
            view:Request('OPEN_MANAGEMENT','')
            assert(view.CrossFade.holdSide=='incoming')
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.05
            local copy={}; for id,cb in pairs(timers) do copy[id]=cb end
            for _,cb in pairs(copy) do cb() end
            assert(maint.CanvasGroupComponent.GroupAlpha==1 and shop.CanvasGroupComponent.GroupAlpha<1)
        ''')

    def test_m_window_from_home_keeps_the_home_underlay(self):
        self.lua.execute('''
            go('OPEN_PRODUCT_HOME')
            go('OPEN_MAGIC_ENGRAVING')
            local home=rootOf('PRODUCT_HOME')
            assert(state.ProductHomeUnderlay and home.Enable and home.CanvasGroupComponent.Interactable==false)
            assert(state.ModalUnderlayRoot==nil and rootOf('MAGIC_ENGRAVING').Enable)
        ''')


if __name__ == '__main__':
    unittest.main()
