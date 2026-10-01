"""Execute production context factories: live rebinding, ownership and teardown."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies


class ViewContextContractRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        for name, entry in (
            ('ManualExplorationUILogic', 'BuildFacadeContext'),
            ('ExpeditionPresentationUILogic', 'BuildPresentationContext'),
            ('HeadquartersUILogic', 'GetPresenterContext'),
            ('PartyStatusHudUILogic', 'BuildPresentationContext'),
        ):
            source = next((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua')).read_text(encoding='utf-8-sig')
            helpers = {method for method, _, _ in method_bodies(source)
                       if method.startswith('Populate')}
            if name == 'ExpeditionPresentationUILogic':
                helpers.add('AddPresentationStateAccessors')
            if name == 'HeadquartersUILogic':
                helpers.update(('BuildHeadquartersContext', 'EnsureStrategySelection'))
            cls.h.load_class(name, helpers | {entry})
        for name in ('ManualExplorationViewRegistryLogic', 'ExpeditionPresentationViewRegistryLogic'):
            cls.h.load_class(name)
        cls.h.load_class('StrategyPlanSelectionLogic')
        cls.lua = cls.h.lua

    def test_manual_live_rebinding_and_commands(self):
        self.lua.execute('''
            local owner=setmetatable({_T={},Run={id='first'},RequestPhase='IDLE'},
                {__index=_ManualExplorationUILogic})
            local ctx=owner:BuildFacadeContext()
            assert(ctx.view==nil and ctx._T==nil and ctx.Run==nil)
            owner.Run={id='second'}
            assert(ctx.GetRun().id=='second')
            ctx.SetRequestPhase('PENDING'); assert(owner.RequestPhase=='PENDING')
            owner.SendCommand=function(self,op) self.lastCommand=op end
            ctx.SendCommand('WAIT',''); assert(owner.lastCommand=='WAIT')
        ''')

    def test_registry_sessions_and_clear_do_not_cross_owners(self):
        self.lua.execute('''
            local registry=_ManualExplorationViewRegistryLogic
            local a=setmetatable({_T={},Run={id='a'}},{__index=_ManualExplorationUILogic})
            local b=setmetatable({_T={},Run={id='b'}},{__index=_ManualExplorationUILogic})
            registry:Install('a',a:BuildFacadeContext());registry:Install('b',b:BuildFacadeContext())
            assert(registry:GetContext('a').GetRun().id=='a')
            assert(registry:GetContext('b').GetRun().id=='b')
            registry:ClearContext('a'); assert(registry:GetContext('a')==nil)
            assert(registry:GetContext('b').GetRun().id=='b')
            registry:ClearContext('b')
        ''')

    def test_expedition_scalar_and_snapshot_reassignment(self):
        self.lua.execute('''
            local owner=setmetatable({_T={},SnapshotJson='first',CurrentRunId='one'},
                {__index=_ExpeditionPresentationUILogic})
            local ctx=owner:BuildPresentationContext()
            owner.SnapshotJson='second';owner.CurrentRunId='two'
            assert(ctx.GetSnapshotJson()=='second' and ctx.GetCurrentRunId()=='two')
            ctx.SetSettlementShown(true);assert(owner.SettlementShown)
            assert(ctx.view==nil and ctx._T==nil)
            local registry=_ExpeditionPresentationViewRegistryLogic
            registry:Install('test',ctx);registry:ClearContext('test')
            assert(registry:GetContext('test')==nil)
        ''')

    def test_headquarters_cache_observes_replaced_selection(self):
        self.lua.execute('''
            local owner=setmetatable({_T={},StrategySelection=nil},{__index=_HeadquartersUILogic})
            local ctx=owner:GetPresenterContext()
            assert(ctx==owner:GetPresenterContext())
            local first=ctx.EnsureStrategySelection();first.strategyId='SAFE'
            owner.StrategySelection={strategyId='BALANCE'}
            assert(ctx.EnsureStrategySelection().strategyId=='BALANCE')
            assert(ctx.view==nil and ctx._T==nil)
        ''')

    def test_hud_async_generation_and_replaced_status_tables(self):
        self.lua.execute('''
            local owner=setmetatable({SessionGeneration=1,SlotStatusDtos={first=true}},
                {__index=_PartyStatusHudUILogic})
            local ctx=owner:BuildPresentationContext()
            local captured=ctx.GetSessionGeneration()
            owner.SessionGeneration=2;owner.SlotStatusDtos={second=true}
            assert(ctx.GetSessionGeneration()~=captured and ctx.GetSlotStatusDtos().second)
            ctx.SetHoveredHandlerKey('new');assert(owner.HoveredHandlerKey=='new')
            assert(ctx.view==nil and ctx._T==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
