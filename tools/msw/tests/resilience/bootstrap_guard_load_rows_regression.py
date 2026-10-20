"""Rows 70/75/76/77: actual composition, size, batch and first-account refusal gates."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import core_domain_load_isolation_regression as core


class BootstrapGuardLoadRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.CoreDomainLoadIsolation.setUpClass()

    @classmethod
    def tearDownClass(cls):
        core.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.fixture = core.CoreDomainLoadIsolation()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.lua.execute('''
            function row_assert_protected()
                assert(not rewrite_manager.RequestReady and not rewrite_manager.LoadSucceeded)
                assert(rewrite_manager._T.protectedShell and rewrite_kicks==0)
                assert(rewrite_writes==0)
                assert(not rewrite_coordinator:CanWriteDomains({'Resources'}))
            end
        ''')

    def test_row_70_missing_isolation_port_or_component_falls_back_to_protected_shell(self):
        for defect in ('port', 'component'):
            with self.subTest(defect=defect):
                self.lua.globals().row_defect = defect
                self.lua.execute('''
                    core_reset()
                    local port=_PersistenceDomainRegistryLogic.LoadIsolationPort
                    if row_defect=='port' then _PersistenceDomainRegistryLogic.LoadIsolationPort=nil
                    else rewrite_components['script.PlayerGeneralMailComponent']=nil end
                    rewrite_durable.GeneralMail='{"schemaVersion":999,"claimed":{"keep":true}}'
                    local source=copy(rewrite_durable)
                    rewrite_manager:LoadAndBootstrap()
                    row_assert_protected()
                    assert(rewrite_reads==1 and rewrite_manager.LoadAttempt==1)
                    for key,raw in pairs(source)do assert(rewrite_durable[key]==raw)end
                    _PersistenceDomainRegistryLogic.LoadIsolationPort=port
                ''')

    def test_row_75_authored_size_gate_protects_source_before_any_native_write(self):
        self.lua.execute('''
            core_reset()
            local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor('Resources')
            local data=_HttpService:JSONDecode(_PersistencePayloadCodecLogic:DecodePayload(core_original.Resources,descriptor).logicalJson)
            data.retainedLargeField=string.rep('x',descriptor.maxBytes+1)
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(data),'size fault must not be invalid economic state')
            local batch={validated=true,keys={'Resources'},values={Resources=_HttpService:JSONEncode(data)}}
            local outcome=rewrite_manager:CommitBootstrapWrites({},batch)
            assert(not outcome.ok and outcome.code=='BOOTSTRAP_PAYLOAD_LIMIT_Resources')
            assert(not batch.ownerWriteAttempted and outcome.transacts==0)
            rewrite_manager:FailLoad(outcome.code);row_assert_protected()
            assert(rewrite_reads==0)
            for key,raw in pairs(core_original)do assert(rewrite_durable[key]==raw)end
        ''')

    def test_row_76_invalid_or_unvalidated_bootstrap_batch_never_reaches_storage(self):
        self.lua.execute('''
            for _,kind in ipairs({'invalid','unvalidated','too_many_keys'})do
                core_reset()
                local batch={validated=true,keys={},values={}}
                if kind=='invalid' then batch.invalid=true
                elseif kind=='unvalidated' then batch.validated=false
                else for i=1,21 do table.insert(batch.keys,'extra-'..tostring(i))end end
                local result=rewrite_manager:CommitBootstrapWrites({},batch)
                assert(not result.ok and result.code=='BOOTSTRAP_BATCH_INVALID' and result.transacts==0)
                assert(not batch.ownerWriteAttempted)
                rewrite_manager:FailLoad(result.code);row_assert_protected()
                assert(rewrite_reads==0)
                for key,raw in pairs(core_original)do assert(rewrite_durable[key]==raw)end
            end
        ''')

    def test_row_77_failed_starter_or_missing_starting_gold_never_creates_partial_account(self):
        self.lua.globals()._AccountInitializationLogic = self.h.load_class('AccountInitializationLogic')
        for kind in ('roster', 'gold'):
            with self.subTest(kind=kind):
                self.lua.globals().row_new_fault = kind
                self.lua.execute('''
                    core_reset();rewrite_durable={}
                    _CharacterDataSupportLogic={BuildStarterRoster=function()
                        return {ok=row_new_fault~='roster',characters={},defaultSquads={},squadId='squad-01'}
                    end}
                    local get=_ResourceEconomyCatalogLogic.GetNumber
                    _ResourceEconomyCatalogLogic.GetNumber=function(_,key)
                        if key=='STARTING_GOLD' then return -1 end
                        return get(_ResourceEconomyCatalogLogic,key)
                    end
                    rewrite_manager:LoadAndBootstrap()
                    row_assert_protected()
                    assert(rewrite_manager._T.bootstrapAccountKind=='NEW')
                    assert(next(rewrite_durable)==nil and rewrite_writes==0)
                    local found=false
                    for _,line in ipairs(rewrite_logs)do
                        if string.find(line,'BOOTSTRAP_PAYLOAD_INCOMPLETE',1,true) then found=true end
                    end
                    assert(found,'missing starter must retain its typed leaf')
                    _ResourceEconomyCatalogLogic.GetNumber=get
                ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
