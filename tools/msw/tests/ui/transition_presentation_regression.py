"""Exercise actual transition ownership with deterministic timers and screen ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class TransitionRegression(unittest.TestCase):
    def test_missing_native_timer_callbacks_recover_from_frame_clock(self):
        self.lua.execute('''
            view:Request('OPEN_A','')
            _UtilLogic.ElapsedSeconds=0.3;view:OnUpdate(.3)
            _UtilLogic.ElapsedSeconds=0.6;view:OnUpdate(.3)
            settled('A');assert(calls.OPEN_A==1)
        ''')

    def test_two_second_admin_wait_uses_neutral_shell_and_keeps_request(self):
        self.lua.execute('''
            local shells=0
            _OperationsAdminUILogic.ShowAuthorizationPending=function()shells=shells+1 roots.OPERATIONS_ADMIN.Enable=true end
            _OperationsAdminUILogic.AuthorizationRequestId='original'
            view:Request('OPEN_OPERATIONS_ADMIN','')
            _UtilLogic.ElapsedSeconds=2;view:OnUpdate(2)
            settled('OPERATIONS_ADMIN')
            assert(shells==1 and _OperationsAdminUILogic.AuthorizationRequestId=='original')
            assert(calls.OPEN_PRODUCT_HOME==nil)
        ''')

    def test_timer_cancel_exception_does_not_skip_owned_input_cleanup(self):
        self.lua.execute('''
            view:Request('OPEN_A','')
            _TimerService.ClearTimer=function()error('native-cancel-failure')end
            advance(1)
            assert(view.State=='IDLE' and not busy and view.TimerId==0)
            assert(roots.A.Enable and roots.A.CanvasGroupComponent.Interactable and roots.A.CanvasGroupComponent.BlocksRaycasts)
        ''')

    def test_preparation_exception_releases_input_and_allows_next_navigation(self):
        self.lua.execute('''
            local resolve=_UIMotionPresetCatalogLogic.Resolve
            _UIMotionPresetCatalogLogic.Resolve=function() error('preset unavailable') end
            local ok=pcall(function() view:Request('OPEN_A','') end)
            assert(ok,'preparation exception escaped the presentation boundary')
            settled('A')
            assert(calls.OPEN_A==1,'failed preparation repeated the route')
            _UIMotionPresetCatalogLogic.Resolve=resolve
            view:Request('OPEN_B','');advance(0.3);settled('B')
        ''')

    def test_gate_probe_exception_returns_home_without_revealing_unknown_gate(self):
        self.lua.execute('''
            view:RegisterRoutePort('fadeGate.A',{begin=function() return true end,
                pending=function() error('gate unavailable') end,
                maxWaitSeconds=function() return 2 end,readyLog='ready'})
            view:Request('OPEN_A','')
            assert(roots.A.CanvasGroupComponent.GroupAlpha==0)
            local ok=pcall(function() advance(0.1) end)
            assert(ok,'gate probe left the repeating clock throwing forever')
            advance(0.3);settled('PRODUCT_HOME')
            assert(not roots.A.Enable and calls.OPEN_A==1 and calls.OPEN_PRODUCT_HOME==1)
        ''')

    def test_gate_begin_exception_cannot_reveal_authorization_content(self):
        self.lua.execute('''
            view:RegisterRoutePort('fadeGate.OPERATIONS_ADMIN',{
                begin=function() error('authorization view unavailable') end,
                pending=function() return false end,timeoutAction='OPEN_PRODUCT_HOME'})
            local ok=pcall(function() view:Request('OPEN_OPERATIONS_ADMIN','') end)
            assert(ok,'gate initialization escaped before a recovery clock existed')
            advance(0.3);settled('PRODUCT_HOME')
            assert(not roots.OPERATIONS_ADMIN.Enable and calls.OPEN_OPERATIONS_ADMIN==1)
        ''')

    def test_diagnostic_exception_cannot_hold_recovery_or_completion(self):
        self.lua.execute('''
            view:RegisterRoutePort('routeObserved',function() error('diagnostic unavailable') end)
            _ExpeditionDispatchUILogic.RequestPhase='LOADING:REFRESH'
            view:Request('OPEN_DUNGEON_EXPEDITION','')
            local ok=pcall(function() advance(6) end)
            assert(ok,'diagnostic exception interrupted timeout recovery')
            settled('DUNGEON_EXPEDITION')
            assert(calls.OPEN_DUNGEON_EXPEDITION==1)
        ''')

    def test_immediate_route_exception_restores_flag_and_visible_owner(self):
        self.lua.execute('''
            _UILargeScreenLayoutLogic.PrepareCurrentLayout=function() error('layout unavailable') end
            local ok=pcall(function() view:Request('OPEN_REWARD_SUMMARY','LOOT') end)
            assert(ok,'immediate presentation failed without releasing its mode')
            assert(not _UIScreenStateLogic.ImmediatePresentation)
            settled('REWARD_SUMMARY')
            assert(calls.OPEN_REWARD_SUMMARY==1)
        ''')

    def test_incoming_motion_cancel_failure_recovers_prepared_opacity_and_input(self):
        self.lua.execute('''
            local dispatch=view.Ports.dispatch
            view:RegisterRoutePort('dispatch',function(action,payload)
                dispatch(action,payload)
                if action=='OPEN_A' then
                    roots.A.CanvasGroupComponent.GroupAlpha=0
                    roots.A.CanvasGroupComponent.Interactable=false
                end
            end)
            _UIPresentationMotionLogic.Cancel=function(_,root)
                if root==roots.A then error('incoming preparation cancellation unavailable') end
            end
            view:Request('OPEN_A','');advance(0.3)
            settled('A')
            assert(calls.OPEN_A==1 and not roots.HOME.Enable)
        ''')

    def test_motion_cleanup_exception_cannot_leave_captured_input_locked(self):
        self.lua.execute('''
            view:Request('OPEN_A','')
            _UIMotionLogic.Cancel=function() error('motion cleanup unavailable') end
            local ok=pcall(function() advance(0.3) end)
            assert(ok,'cleanup exception stranded transition input')
            settled('A')
            assert(not roots.HOME.Enable and calls.OPEN_A==1)
        ''')

    def test_same_owner_refresh_releases_retention_before_final_layout(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='A';roots.A.Enable=true
            local finalLayouts=0
            _UILargeScreenLayoutLogic.PrepareCurrentLayout=function()
                if _UIScreenStateLogic.TransitionRetainedRoot==roots.A then return end
                finalLayouts=finalLayouts+1
            end
            view:Request('OPEN_A','refresh-after-league')
            settled('A')
            assert(finalLayouts==1,'same-owner refresh missed its final layout')
            assert(_UIScreenStateLogic.TransitionRetainedRoot==nil)
        ''')

    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UITransitionLogic')
        self.h.load_class('UIMotionRunnerSupportLogic', {'Ease'})
        self.h.load_class('UIScreenShellPortsLogic', {'RegisterTransitionAndKeyPorts'})
        self.lua = self.h.lua
        self.lua.execute('''
            reduced=false; failTimer=false; timers={}; nextId=0; calls={}; busy=false
            _UtilLogic.ElapsedSeconds=0
            _TimerService={SetTimerRepeat=function(_,cb)
                if failTimer then return 0 end
                nextId=nextId+1; timers[nextId]=cb; return nextId end,
                ClearTimer=function(_,id) timers[id]=nil end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return reduced end}
            -- Covered-return timing has its own real-controller regression; this fixture tests dispatch cleanup.
            _IllustratedLoadingLogic={BeginCoveredReturn=function()return false end}
            _UIPresentationRuleCatalogLogic={GetNumber=function()return 5 end}
            _UIMotionPresetCatalogLogic={Resolve=function()return {durationSeconds=0.2,delaySeconds=0,fromScale=1,toScale=1}end}
            _UIMotionLogic={Cancel=function()end}
            _UIPresentationMotionLogic={Cancel=function()end}
            _UILargeScreenLayoutLogic={PrepareCurrentLayout=function()end}
            _UITransitionStatusLogic={SetBusy=function(_,key,value)busy=value end}
            _ExpeditionDispatchUILogic={RequestPhase='IDLE'}
            _SupportDiagnosticLogic={ObserveRoute=function()end}
            _OperationsAdminUILogic={AuthorizationRequestId=''}
            roots={}
            for _,name in ipairs({'HOME','A','B','PRODUCT_HOME','DUNGEON_EXPEDITION','REWARD_SUMMARY','OPERATIONS_ADMIN'})do
                roots[name]={Id=name,Enable=name=='HOME',CanvasGroupComponent={GroupAlpha=1,Interactable=true,BlocksRaycasts=true}}
            end
            _EntityService={GetEntityByPath=function(_,path)return roots[path]end}
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='HOME',ProductHomeUnderlay=false,
                ResolvePresentationRootPath=function(_,layer,screen)return screen end,
                ResolveModalRootPath=function(_,screen)return screen end,
                LogOwnershipInvariant=function()end}
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function(_,layer,screen)return screen end,
                ResolveModalRootPath=function(_,screen)return screen end}
            _UIScreenKeyboardRouterLogic={RegisterKeyPort=function()end}
            _UIScreenHistoryLogic={Pending=nil}
            _UIScreenCoordinatorLogic={RouteImmediate=function(_,action,payload)
                calls[action]=(calls[action]or 0)+1
                local screen=action:gsub('OPEN_','')
                _UIScreenStateLogic.CurrentScreen=screen
                roots[screen].Enable=true
                if screen=='PRODUCT_HOME' then
                    _UIScreenStateLogic.ProductHomeUnderlay=false
                    _OperationsAdminUILogic.AuthorizationRequestId=''
                end
            end}
            view=_UITransitionLogic; view.Ready=true
            view.Routes={OPEN_A={enabled=true},OPEN_B={enabled=true},OPEN_PRODUCT_HOME={enabled=true},
                OPEN_DUNGEON_EXPEDITION={enabled=true},OPEN_REWARD_SUMMARY={enabled=true},OPEN_OPERATIONS_ADMIN={enabled=true}}
            view:RegisterRoutePort('dispatch',function(action,payload)_UIScreenCoordinatorLogic:RouteImmediate(action,payload)end)
            view:RegisterRoutePort('known',function()return true end)
            _UIScreenShellPortsLogic:RegisterTransitionAndKeyPorts()
            function advance(dt)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt
                local copy={}; for id,cb in pairs(timers)do copy[id]=cb end
                for _,cb in pairs(copy)do cb()end
            end
            function settled(screen)
                assert(view.State=='IDLE' and not busy)
                assert(next(timers)==nil)
                assert(roots[screen].Enable and roots[screen].CanvasGroupComponent.GroupAlpha==1)
                assert(roots[screen].CanvasGroupComponent.Interactable)
                assert(roots[screen].CanvasGroupComponent.BlocksRaycasts)
            end
        ''')

    def test_fade_holds_taps_without_the_disabled_button_tint(self):
        # 2026-10-16: an Interactable=false group draws every ColorTint button in its blue-grey DisabledColor,
        # so each opened screen flashed blue for the fade. Taps are held by BlocksRaycasts instead.
        self.lua.execute('''
            view:Request('OPEN_A',''); advance(0.05)
            for _,name in ipairs({'HOME','A'}) do
                local canvas=roots[name].CanvasGroupComponent
                assert(canvas.Interactable,name..' keeps its normal button tint during the fade')
                assert(not canvas.BlocksRaycasts,name..' takes no taps during the fade')
            end
            advance(0.3); settled('A')
        ''')

    def test_league_result_screens_use_the_slower_result_swap(self):
        # 2026-10-18: the 0.12 s menu swap read as a flash between the league result stages.
        self.lua.execute('''
            local requested={}
            _UIMotionPresetCatalogLogic.Resolve=function(_,id)
                table.insert(requested,id)
                return {durationSeconds=0.2,delaySeconds=0,fromScale=1,toScale=1}
            end
            for _,name in ipairs({'LEAGUE_MATCH_SETTLEMENT','LEAGUE_STANDINGS_TRANSITION'}) do
                roots[name]={Id=name,Enable=false,CanvasGroupComponent={GroupAlpha=1,Interactable=true,BlocksRaycasts=true}}
                view.Routes['OPEN_'..name]={enabled=true}
            end
            view:Request('OPEN_A',''); advance(0.3); settled('A')
            assert(requested[1]=='SCREEN_SWAP_OUT' and requested[2]=='SCREEN_SWAP_IN')
            requested={}
            view:Request('OPEN_LEAGUE_MATCH_SETTLEMENT',''); advance(0.3); settled('LEAGUE_MATCH_SETTLEMENT')
            assert(requested[1]=='RESULT_SWAP_OUT' and requested[2]=='RESULT_SWAP_IN')
            requested={}
            view:Request('OPEN_LEAGUE_STANDINGS_TRANSITION',''); advance(0.3); settled('LEAGUE_STANDINGS_TRANSITION')
            assert(requested[1]=='RESULT_SWAP_OUT' and requested[2]=='RESULT_SWAP_IN')
            requested={}
            view:Request('OPEN_B',''); advance(0.3); settled('B')
            assert(requested[1]=='RESULT_SWAP_OUT','leaving a result screen is slow too')
        ''')

    def test_duplicate_and_stale_callbacks_do_not_dispatch_again(self):
        self.lua.execute('''
            view:Request('OPEN_A',''); local stale=timers[1]
            view:Request('OPEN_A',''); assert(calls.OPEN_A==1)
            advance(0.05); view:Request('OPEN_B',''); stale()
            advance(0.3); settled('B')
            assert(calls.OPEN_A==1 and calls.OPEN_B==1)
            assert(not roots.A.Enable and roots.A.CanvasGroupComponent.GroupAlpha==0)
            view:Request('OPEN_A',''); advance(0.3); settled('A')
        ''')

    def test_deferred_home_timer_failure_dispatches_once(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='A'; _UIScreenStateLogic.ProductHomeUnderlay=true
            roots.A.Enable=true; roots.PRODUCT_HOME.Enable=true; failTimer=true
            view:Request('OPEN_PRODUCT_HOME',''); settled('PRODUCT_HOME')
            assert(calls.OPEN_PRODUCT_HOME==1 and not roots.A.Enable)
        ''')

    def test_reduced_motion_mid_fade_preserves_owner(self):
        self.lua.execute('''
            view:Request('OPEN_A',''); advance(0.05)
            reduced=true; advance(0.01); settled('A'); assert(calls.OPEN_A==1)
        ''')

    def test_reduced_motion_still_waits_for_dispatch_data(self):
        self.lua.execute('''
            reduced=true; _ExpeditionDispatchUILogic.RequestPhase='LOADING:REFRESH'
            view:Request('OPEN_DUNGEON_EXPEDITION',''); advance(0.1)
            assert(busy and roots.HOME.Enable)
            _ExpeditionDispatchUILogic.RequestPhase='IDLE'; advance(0.01)
            settled('DUNGEON_EXPEDITION'); assert(calls.OPEN_DUNGEON_EXPEDITION==1)
        ''')

    def test_immediate_reward_restores_retired_opacity(self):
        self.lua.execute('''
            view:Request('OPEN_REWARD_SUMMARY','FINAL_SETTLEMENT'); advance(0.3)
            view:Request('OPEN_A',''); advance(0.3)
            assert(roots.REWARD_SUMMARY.CanvasGroupComponent.GroupAlpha==0)
            view:Request('OPEN_REWARD_SUMMARY','LOOT'); settled('REWARD_SUMMARY')
            assert(not _UIScreenStateLogic.ImmediatePresentation)
        ''')

    def test_admin_waits_for_authorization_before_fading(self):
        self.lua.execute('''
            _OperationsAdminUILogic.AuthorizationRequestId='pending'
            view:Request('OPEN_OPERATIONS_ADMIN',''); advance(0.3)
            assert(busy and roots.HOME.CanvasGroupComponent.GroupAlpha==1)
            assert(roots.OPERATIONS_ADMIN.CanvasGroupComponent.GroupAlpha==0)
            _OperationsAdminUILogic.AuthorizationRequestId=''; advance(0.01); advance(0.3)
            settled('OPERATIONS_ADMIN')
            view:Request('OPEN_PRODUCT_HOME','')
            local previous=1
            for i=1,20 do
                advance(0.02)
                local alpha=roots.OPERATIONS_ADMIN.CanvasGroupComponent.GroupAlpha
                assert(alpha<=previous); previous=alpha
            end
            settled('PRODUCT_HOME'); assert(not roots.OPERATIONS_ADMIN.Enable)
        ''')

    def test_timeout_clears_input_and_does_not_repeat_route(self):
        self.lua.execute('''
            _ExpeditionDispatchUILogic.RequestPhase='LOADING:REFRESH'
            view:Request('OPEN_DUNGEON_EXPEDITION',''); advance(6)
            settled('DUNGEON_EXPEDITION'); assert(calls.OPEN_DUNGEON_EXPEDITION==1)
        ''')

    def test_admin_timeout_falls_back_home_if_neutral_shell_is_unavailable(self):
        self.lua.execute('''
            _OperationsAdminUILogic.AuthorizationRequestId='pending'
            view:Request('OPEN_OPERATIONS_ADMIN',''); advance(0.3)
            assert(roots.OPERATIONS_ADMIN.CanvasGroupComponent.GroupAlpha==0)
            advance(6); advance(0.3)
            assert(_UIScreenStateLogic.CurrentScreen=='PRODUCT_HOME', 'transition recovery revealed an unauthorized workspace')
            settled('PRODUCT_HOME')
            assert(not roots.OPERATIONS_ADMIN.Enable and roots.OPERATIONS_ADMIN.CanvasGroupComponent.GroupAlpha==0)
            assert(_OperationsAdminUILogic.AuthorizationRequestId=='')
        ''')

    def test_admin_timer_failure_and_reduced_motion_preserve_authorization_gate(self):
        self.lua.execute('''
            _OperationsAdminUILogic.AuthorizationRequestId='pending'; failTimer=true
            view:Request('OPEN_OPERATIONS_ADMIN','')
            assert(_UIScreenStateLogic.CurrentScreen=='PRODUCT_HOME', 'timer failure revealed an unauthorized workspace')
            settled('PRODUCT_HOME'); assert(not roots.OPERATIONS_ADMIN.Enable)
            failTimer=false; reduced=true; _OperationsAdminUILogic.AuthorizationRequestId='pending'
            view:Request('OPEN_OPERATIONS_ADMIN',''); advance(0.3)
            assert(roots.OPERATIONS_ADMIN.CanvasGroupComponent.GroupAlpha==0)
            advance(6); advance(0.3)
            settled('PRODUCT_HOME'); assert(not roots.OPERATIONS_ADMIN.Enable)
        ''')

    def test_admin_timeout_keeps_neutral_shell_and_original_request(self):
        self.lua.execute('''
            local shells=0
            _OperationsAdminUILogic.ShowAuthorizationPending=function()
                shells=shells+1
                roots.OPERATIONS_ADMIN.Enable=true
            end
            _OperationsAdminUILogic.AuthorizationRequestId='pending'
            view:Request('OPEN_OPERATIONS_ADMIN',''); advance(0.3); advance(6)
            settled('OPERATIONS_ADMIN')
            assert(shells==1 and _OperationsAdminUILogic.AuthorizationRequestId=='pending')
            assert(calls.OPEN_PRODUCT_HOME==nil, 'slow authorization returned the operator to home')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
