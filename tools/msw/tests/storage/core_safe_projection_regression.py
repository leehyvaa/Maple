"""Protected DTO and request admission over the existing local-copy host fixture."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_domain_load_isolation_regression as core


class CoreSafeProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.CoreDomainLoadIsolation.setUpClass()

    @classmethod
    def tearDownClass(cls):
        core.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.fixture = core.CoreDomainLoadIsolation()
        self.fixture.setUp()
        self.lua, self.h = self.fixture.lua, self.fixture.h
        self.h.load_class('PlayerClientSnapshotProjectorLogic')
        self.h.load_class('ResilienceRequestDomainPolicyLogic')

    def test_unreadable_resource_is_absent_not_zero_and_projection_has_no_io(self):
        self.lua.execute('''
            rewrite_durable.Resources='not-json'
            rewrite_manager:LoadAndBootstrap()
            local reads,writes=rewrite_reads,rewrite_writes
            local raw=_PlayerClientSnapshotProjectorLogic:BuildSafeJson(rewrite_owner,false)
            local dto=_HttpService:JSONDecode(raw)
            assert(dto.snapshotMode=='PROTECTED' and dto.replaceSnapshot)
            assert(not dto.availability.domains.Resources.readable)
            assert(not dto.availability.domains.PlayerCore.writable)
            assert(dto.gold==nil and dto.wallet==nil and dto.energy==nil and dto.crystal==nil)
            assert(dto.tutorialState==nil and dto.introPending==nil)
            assert(rewrite_reads==reads and rewrite_writes==writes and rewrite_durable.Resources=='not-json')
            assert(_PlayerClientSnapshotProjectorLogic:BuildClientProjectionSignature(rewrite_owner)=='')
        ''')

    def test_protected_shell_never_calls_economic_getters(self):
        self.lua.execute('''
            rewrite_manager._T.protectedShell=true
            for _,component in pairs(core_classes) do component.GetData=function()error('unsafe getter')end end
            for _,descriptor in ipairs(rewrite_descriptors) do
                rewrite_components[descriptor.componentType].GetData=function()error('unsafe getter')end
            end
            local dto=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildSafeJson(rewrite_owner,false))
            assert(dto.availability.protectedShell)
            for _,status in pairs(dto.availability.domains)do assert(not status.readable and not status.writable)end
            for _,key in ipairs({'gold','wallet','energy','expedition','characters','inventory','activeRun','lifecycle'})do
                assert(dto[key]==nil,'unknown section was fabricated')
            end
            assert(rewrite_reads==0 and rewrite_writes==0)
        ''')

    def test_damaged_item_views_are_separate_and_never_supply_working_copies(self):
        self.lua.execute('''
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            rewrite_durable.Inventory='{"schemaVersion":2,"items":{"one":{"templateId":"kept","kind":"EQUIPMENT",'
                ..'"privateReceipt":"never-send"}},"stackables":{"known":2},"equippedByCharacter":"bad"}'
            rewrite_manager:LoadAndBootstrap()
            -- This case injects the validator's rejection result; the fixture's unrelated
            -- gameplay validators are ports. The authored DTO and component barriers run here.
            assert(_PersistenceDomainRegistryLogic:IsolateForLoad(rewrite_owner,'Inventory','BINDING_INVALID'))
            local target=rewrite_components['script.PlayerInventoryComponent']
            assert(target:GetData()==nil and target:CreateWorkingCopy()==nil)
            local dto=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildSafeJson(rewrite_owner,false))
            assert(dto.inventory==nil and dto.characters==nil)
            local view=dto.isolatedViews.Inventory
            assert(view.readOnly and view.partial and view.items.one.templateId=='kept')
            assert(view.items.one.privateReceipt==nil and view.equippedByCharacter==nil and view.appliedOps==nil)
            assert(rewrite_writes==0)
        ''')

    def test_unknown_requests_close_only_with_barrier_and_known_independent_reads_survive(self):
        self.lua.execute('''
            local registry=_PersistenceDomainRegistryLogic
            assert(not registry:IsOperationUnavailable(rewrite_owner,'UNREGISTERED_RPC'))
            assert(registry:IsolateForLoad(rewrite_owner,'Resources','FIXTURE'))
            assert(registry:IsOperationUnavailable(rewrite_owner,'UNREGISTERED_RPC'))
            assert(registry:IsOperationUnavailable(rewrite_owner,'RequestSetAudioSettings'))
            assert(registry:IsOperationUnavailable(rewrite_owner,'RequestUseInjuryRemedy'))
            assert(not registry:IsOperationUnavailable(rewrite_owner,'RequestGetRunHistory'))
            assert(not registry:IsOperationUnavailable(rewrite_owner,'RequestLoad'))
            assert(not registry:IsOperationUnavailable(rewrite_owner,'RequestScreenData'))
            local row=_ResilienceRequestDomainPolicyLogic:DomainsForOperation('RequestGetRunHistory')
            row.reads[1]='Resources'
            assert(not registry:IsOperationUnavailable(rewrite_owner,'RequestGetRunHistory'))
            assert(rewrite_reads==0 and rewrite_writes==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
