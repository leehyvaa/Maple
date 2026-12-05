"""Actual click handlers explain policy refusals before dispatching a mutation RPC."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
from mlua_test_harness import create_harness
from operator_ui_fixture import bind_handlers

class RandomPolicyNotice(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name,methods in {
            'FacilityManagementUILogic':{'StartJob','HandleScoutSlotInstant','AccelerateActiveJob'},
            'ExpeditionMaintenanceUILogic':{'ToggleInheritanceBooster'},
            'MagicEngravingActionControllerLogic':{'ExecuteRefine','ExecuteOptionChange'},
            'ShopUILogic':{'OpenPurchaseConfirm'},
        }.items():self.h.load_class(name,methods)
        self.lua.execute('''
            messages={}
            _NoticePopupLogic={Show=function(_,text,reason) table.insert(messages,text) return true end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _UIScreenRequestSessionLogic={CanRequest=function() return true end}
            function fixture(state,allowed,free)
                messages={}
                local policy={state=state,paidAllowed=allowed}
                snapshot={paidRandomPolicy=policy,facilityRules={paidRandomPolicy=policy},wallet={},inventory={stackables={}}}
                for base,freeId in pairs(_PaidRandomConsumablePolicyLogic.FreeIds) do
                    local store=(base=='engraving_scroll_chaos' or base=='engraving_refine_stone')
                        and snapshot.inventory.stackables or snapshot.wallet
                    store[base]=3;store[freeId]=free
                end
                _FacilityManagementUILogic.Snapshot=snapshot
                _FacilityManagementUILogic.ScoutJobsBySlot={{kind='SCOUT',state='RUNNING',costSnapshot={scout_ticket_free=1}}}
                _ExpeditionMaintenanceUILogic.Snapshot=snapshot
                _ExpeditionMaintenanceUILogic.UseInheritanceBooster=false
                _ShopUILogic.Snapshot=snapshot
                _ShopUILogic.PurchaseInFlight=false
                _ShopUILogic.ProductAtSlot=function() return {productId='CASH_SCOUT_TICKET',policyBlockCode='PAID_RANDOM_RESTRICTED'} end
                -- A blocked handler must exit before reaching any bridge or render continuation.
                _FacilityManagementUILogic.GetBridge=function() error('RPC path reached') end
                _ShopUILogic.Render=function() error('purchase confirmation reached') end
                _ShopUILogic.RenderConfirmPopup=function() error('purchase confirmation reached') end
                _ExpeditionMaintenanceUILogic.RenderGrowth=function() error('growth action reached') end
            end
        ''')

    def test_four_random_consumable_actions_and_shop_report_confirmed_true(self):
        self.lua.execute('''
            for _,state in ipairs({'READY'}) do
                fixture(state,false,0)
                _FacilityManagementUILogic:StartJob('SCOUT','1')
                _ExpeditionMaintenanceUILogic:ToggleInheritanceBooster()
                local engravingSession={canMutate=function()return true end}
                _MagicEngravingActionControllerLogic:ExecuteRefine({},snapshot,'blade',1,false,nil,engravingSession)
                _MagicEngravingActionControllerLogic:ExecuteOptionChange({},snapshot,'blade',1,'engraving_scroll_chaos',nil,engravingSession)
                _ShopUILogic:OpenPurchaseConfirm(1)
                assert(#messages==5,tostring(#messages))
                local expected='ui.random.restricted'
                for _,text in ipairs(messages) do assert(text==expected,text) end
            end
        ''')

    def test_free_stock_and_allowed_paid_stock_do_not_trigger_policy_notice(self):
        self.lua.execute('''
            for _,case in ipairs({{false,1},{true,0}}) do
                fixture('READY',case[1],case[2])
                for base,_ in pairs(_PaidRandomConsumablePolicyLogic.FreeIds) do
                    assert(not _RandomConsumablePresentationLogic:NotifyBlocked(snapshot,base),base)
                end
                assert(#messages==0)
            end
        ''')

    def test_late_server_refusal_uses_popup_and_distinguishes_unknown(self):
        self.h.load_class('ExpeditionMaintenanceLifecycleSupportLogic', {'SupportHandleCharacterActionResult'})
        self.lua.execute('''
            fixture('READY',true,0)
            local p=_RandomConsumablePresentationLogic
            assert(p:NotifyFailure('PAID_RANDOM_RESTRICTED',snapshot))
            assert(messages[1]=='ui.random.restricted')
            assert(not p:NotifyFailure('PAID_RANDOM_POLICY_UNAVAILABLE',snapshot))
            assert(not p:NotifyFailure('GOLD_LOW',snapshot) and #messages==1)
            local context={GetTemp=function() return {} end,GetSnapshot=function() return snapshot end,StatusText={Text='old'},
                GetPendingCharacterAction=function() return '' end}
            local support=_ExpeditionMaintenanceLifecycleSupportLogic
            support.GetContext=function() return context end
            assert(support:SupportHandleCharacterActionResult('default','AcceleratePromotion',{ok=false,code='PAID_RANDOM_RESTRICTED'}))
            assert(messages[2]=='ui.random.restricted' and context.StatusText.Text=='')
        ''')

    def test_unconfirmed_policy_and_time_only_items_do_not_restrict(self):
        self.lua.execute('''
            for _,state in ipairs({'PENDING','UNAVAILABLE'}) do
                fixture(state,false,0)
                for base,_ in pairs(_PaidRandomConsumablePolicyLogic.FreeIds) do
                    assert(not _RandomConsumablePresentationLogic:NotifyBlocked(snapshot,base),base)
                    assert(_PaidRandomConsumablePolicyLogic:Available(snapshot,base)==3,base)
                end
                _RandomConsumablePresentationLogic:NotifyPolicy(snapshot)
                assert(#messages==0)
            end
            fixture('READY',false,0)
            for _,base in ipairs({'promotion_speed_ticket','promotion_speed_ticket'}) do
                assert(not _RandomConsumablePresentationLogic:NotifyBlocked(snapshot,base))
                assert(_PaidRandomConsumablePolicyLogic:Available(snapshot,base)==3)
            end
            assert(#messages==0)
        ''')

    def test_policy_arrival_invalidates_cache_and_reconciles_open_maintenance(self):
        self.h.load_class('CommerceShopPresentationLogic', {'NotifyPolicyChanged'})
        self.h.load_class('GameRequestBridgeComponent', {'InvalidateSnapshotCache', 'InvalidateLoadSnapshot'})
        bind_handlers(self.h, 'ExpeditionMaintenanceUILogic')
        self.lua.execute('''
            local bridge=_GameRequestBridgeComponent
            bridge.SnapshotCacheValid=true
            bridge.CachedSnapshotJson='old-pending-policy'
            bridge._T.dispatchCache={old={}}
            local maintenance=_ExpeditionMaintenanceUILogic
            maintenance.ScreenRoot={Enable=true}
            maintenance._T.maintenanceNeedsReload=false
            local requests,events=0,0
            bridge.RequestLoadCached=function(_,id,fresh)
                assert(not bridge.SnapshotCacheValid and bridge.CachedSnapshotJson=='')
                assert(next(bridge._T.dispatchCache)==nil and fresh)
                requests=requests+1
            end
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _UIPresentationEventBusLogic={Publish=function(_,topic,action)
                events=events+1
                maintenance:OnRandomPolicyChanged({Topic=topic,Action=action})
            end}
            _CommerceShopPresentationLogic:NotifyPolicyChanged()
            assert(requests==1 and events==2 and maintenance._T.maintenanceNeedsReload)
            maintenance._T.maintenanceNeedsReload=false
            maintenance.ScreenRoot.Enable=false
            maintenance:OnRandomPolicyChanged({Topic='COMMERCE',Action='POLICY_CHANGED'})
            assert(not maintenance._T.maintenanceNeedsReload)
        ''')

    def test_ticket_hover_tap_refresh_and_disconnect_use_crystal_tooltip_contract(self):
        self.h.load_class('DimensionCrystalTooltipPresenterLogic')
        self.lua.execute('''
            UITouchEnterEvent='enter';UITouchExitEvent='exit';ButtonClickEvent='click'
            local nodes={};local disconnected=0
            _EntityService={GetEntityByPath=function(_,path) return nodes[path] end}
            _UILogic={SetSiblingIndex=function() end}
            _PresentationCopyCatalogLogic.Text=function(_,key)
                if key=='ui.crystal.tooltip_paid' then return 'Paid crystals {n}' end
                if key=='ui.crystal.tooltip_free' then return 'Free crystals {n}' end
                if key=='ui.random.tooltip_paid' then return 'Paid {n}' end
                if key=='ui.random.tooltip_free' then return 'Free {n}' end
                return key
            end
            local p=_DimensionCrystalTooltipPresenterLogic
            p:OnBeginPlay()
            for _,a in ipairs(p.Anchors) do
                local body={TextGUIRendererComponent={}},hint
                hint={TextGUIRendererComponent={}}
                nodes[a.tooltip]={Enable=true,Parent={UITransformComponent={}},
                    GetChildByName=function(_,name) return name=='Body' and body or hint end}
                local events={}
                nodes[a.hover]={events=events,ConnectEvent=function(_,kind,fn) events[kind]=fn return fn end,
                    DisconnectEvent=function() disconnected=disconnected+1 end}
            end
            p:EnsureBound()
            p:Remember({total=10,paid=4,free=6})
            p:RememberScoutWallet({scout_ticket=3,scout_ticket_free=2,promotion_speed_ticket=7,promotion_speed_ticket_free=1},{state='READY',paidAllowed=false})
            for _,a in ipairs(p.Anchors) do
                local h,t=nodes[a.hover],nodes[a.tooltip]
                assert(not t.Enable)
                h.events.enter();assert(t.Enable)
                local expected=a.itemId=='scout_ticket' and 'Paid 3\\nFree 2'
                    or (a.itemId=='promotion_speed_ticket' and 'Paid 7\\nFree 1' or 'Paid crystals 4\\nFree crystals 6')
                assert(t:GetChildByName('Body').TextGUIRendererComponent.Text==expected)
                h.events.exit();assert(not t.Enable)
                h.events.click();assert(t.Enable)
                h.events.click();assert(not t.Enable)
            end
            local a=p.Anchors[3];nodes[a.hover].events.enter()
            p:RememberScoutWallet({scout_ticket=3,scout_ticket_free=5},{state='READY',paidAllowed=false})
            assert(nodes[a.tooltip]:GetChildByName('Body').TextGUIRendererComponent.Text=='Paid 3\\nFree 5')
            p:HideScoutTooltips();assert(not nodes[a.tooltip].Enable)
            for _,policy in ipairs({{state='READY',paidAllowed=true},{state='UNAVAILABLE',paidAllowed=false}}) do
                p:RememberScoutWallet({scout_ticket=3,scout_ticket_free=5},policy)
                assert(not nodes[a.hover].Enable)
                nodes[a.hover].events.enter();assert(not nodes[a.tooltip].Enable)
                local crystal=p.Anchors[1]
                nodes[crystal.hover].events.enter();assert(nodes[crystal.tooltip].Enable)
                nodes[crystal.hover].events.exit()
            end
            p:OnEndPlay();assert(disconnected==12)
        ''')

    def test_ownership_split_is_only_for_confirmed_true(self):
        self.lua.execute('''
            _PresentationCopyCatalogLogic.Text=function(_,key)
                return key=='ui.random.counts' and 'Free %d / Paid %d' or 'Owned %d'
            end
            local p=_RandomConsumablePresentationLogic
            for _,state in ipairs({'READY','PENDING','UNAVAILABLE'}) do
                fixture(state,false,2)
                _PresentationCopyCatalogLogic.Text=function(_,key)
                    return key=='ui.random.counts' and 'Free %d / Paid %d' or 'Owned %d'
                end
                local text=p:CountsText(snapshot,'engraving_refine_stone')
                assert(text==(state=='READY' and 'Free 2 / Paid 3' or 'Owned 5'),text)
            end
            fixture('READY',true,2)
            _PresentationCopyCatalogLogic.Text=function() return 'Owned %d' end
            assert(p:CountsText(snapshot,'scout_ticket')=='Owned 5')
        ''')

if __name__=='__main__':unittest.main(verbosity=2)
