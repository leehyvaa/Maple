"""Production acquisition display isolation; native widgets and card renderer are host ports."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class RewardAcquireRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness()
        cls.h.load_class('RewardAcquireOverlayLogic')
        cls.lua=cls.h.lua
        cls.lua.execute('productionBegin=_RewardAcquireOverlayLogic.Begin')

    def setUp(self):
        self.lua.execute("""
            isvalid=function(v)return type(v)=='table' and not v.destroyed end
            v=_RewardAcquireOverlayLogic;v.Begin=productionBegin;v._T={};v.Queue={};v.Active=nil
            v.ScreenRoot={Enable=true,CanvasGroupComponent={GroupAlpha=1}}
            v.Stage={UITransformComponent={UIScale={}}}
            v.View={screenRoot=v.ScreenRoot}
            _UtilLogic={ElapsedSeconds=100}
            _UITransitionStatusLogic={IsIdle=function()return true end}
            _UIMotionRunnerSupportLogic={Ease=function(_,_,p)return p end}
            _RewardAcquireCardPresenterLogic={InteractiveAt=1,BuildCards=function()return {{itemId='gold'}}end,
                ApplyFrame=function()end,ClearCards=function()end}
            Vector3=function()return {}end
        """)

    def test_card_build_failure_returns_false_without_covering_screen(self):
        self.lua.execute("""
            v.ScreenRoot.Enable=false
            _RewardAcquireCardPresenterLogic.BuildCards=function()error('bad catalog')end
            assert(not v:Show({{itemId='gold'}},'LEAGUE_CHEST') and #v.Queue==0 and not v.ScreenRoot.Enable)
        """)

    def test_frame_failure_releases_active_and_preserves_other_queue(self):
        self.lua.execute("""
            v.Active={t=0,closing=false};v.Queue={{source='next',cards={},notBefore=100}}
            _RewardAcquireCardPresenterLogic.ApplyFrame=function()error('frame failed')end
            v:OnUpdate(.1)
            assert(v.Active==nil and not v.ScreenRoot.Enable and #v.Queue==1)
            -- Native card layout is an explicit port for the next unrelated grant.
            v.Begin=function(_,item)begun=item.source end
            v:OnUpdate(.1);assert(begun=='next' and #v.Queue==0)
        """)

    def test_skip_failure_does_not_keep_dim_lock(self):
        self.lua.execute("""
            v.Active={t=0,closing=false}
            _RewardAcquireCardPresenterLogic.ApplyFrame=function()error('skip failed')end
            v:OnDimClicked();assert(v.Active==nil and not v.ScreenRoot.Enable and not v:IsOpen())
        """)

    def test_close_frame_missing_widget_releases_overlay(self):
        self.lua.execute("""
            v.Active={closing=true,closeT=0};v.Stage=nil
            v:OnUpdate(.1);assert(v.Active==nil and not v.ScreenRoot.Enable)
        """)

    def test_cleanup_failure_still_hides_root_when_view_is_missing(self):
        self.lua.execute("""
            v.Active={t=0};v.View=nil
            v:ReleasePresentation();assert(v.Active==nil and not v.ScreenRoot.Enable)
            v.ScreenRoot.Enable=true;v.Active={t=0};v.View={screenRoot=v.ScreenRoot}
            _RewardAcquireCardPresenterLogic.ClearCards=function()error('destroy failed')end
            v:AbortPresentation('CLEANUP');assert(v.Active==nil and not v.ScreenRoot.Enable)
        """)

    def test_abort_releases_bound_root_without_hiding_replacement_even_if_cards_throw(self):
        self.lua.execute("""
            local owned=v.ScreenRoot
            v.ScreenRoot={Enable=true};v.Active={t=0}
            v.Queue={{source='next',cards={},notBefore=100}}
            local particle={Stop=function()
                assert(v.Active==nil and not owned.Enable and v.ScreenRoot.Enable)
                stopped=true
            end}
            v.View.particle={UIBasicParticleComponent=particle}
            _RewardAcquireCardPresenterLogic.ClearCards=function(_,view)
                assert(view.screenRoot==owned and stopped)
                error('destroy failed')
            end
            v:AbortPresentation('FRAME')
            assert(v.Active==nil and not owned.Enable and v.ScreenRoot.Enable and #v.Queue==1)
        """)


class PromotionLabelRecovery(unittest.TestCase):
    def test_unknown_cost_id_never_calls_server_only_or_missing_method(self):
        h=create_harness()
        h.load_class('ExpeditionMaintenanceActionControllerLogic', {'PromotionResourceLabel'})
        h.lua.execute("""
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            -- Stands in for GrowthItemCatalogLogic.ItemName over {entries}: rows resolve to names, and without any
            -- row (no prefix or fallback either) the ID comes back unchanged.
            -- (2026-10-10: the label used to probe a nonexistent `items` map, so materials showed their codes.)
            _GrowthItemCatalogLogic={GetSnapshot=function()return {entries={MAT_FOREST_ESSENCE={name='숲의 정수'}},prefixes={},fallback={}}end,
                ItemName=function(_,snapshot,id)local row=snapshot.entries[id];return row~=nil and row.name or id end}
            _InventoryOperationCatalogLogic={ContainsStackable=function()error('server-only')end}
            local presenter=_ExpeditionMaintenanceActionControllerLogic
            assert(presenter:PromotionResourceLabel('MAT_FOREST_ESSENCE')=='숲의 정수')
            assert(presenter:PromotionResourceLabel('legacy_custom')=='legacy_custom')
        """)

if __name__=='__main__':
    unittest.main(verbosity=2)
