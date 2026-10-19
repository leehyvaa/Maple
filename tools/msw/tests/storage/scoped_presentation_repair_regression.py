"""Scoped repair planner/finalizer with real local snapshot bytes and real released reader."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import core_domain_load_isolation_regression as core


class ScopedPresentationRepair(unittest.TestCase):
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
        self.h.load_class('ResilienceScopedRepairLogic')
        self.lua.execute('''
            local registry=_PersistenceDomainRegistryLogic
            local layout=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,registry:GetStorageKeys())
            local decoded=registry:DecodePayloads(layout.values)
            local data=_HttpService:JSONDecode(decoded.values.Resources)
            data.audioSettings={schemaVersion=1,masterVolume='bad',bgmVolume=0.25,sfxVolume=9,extra='preserve'}
            data.displaySettings='bad'
            local raw=_HttpService:JSONEncode(data)
            raw=string.sub(raw,1,#raw-1)..',"futureNull":null,"exactFutureNumber":1.2300e+12,"futureArray":[]}'
            local encoded=registry:EncodePayloads({Resources=raw},{'Resources'});assert(encoded.ok)
            local physical=_PersistenceAccountLayoutLogic:Prepare(layout.state,encoded.values,{'Resources'},false)
            assert(physical.ok)
            for key,value in pairs(physical.values)do rewrite_durable[key]=value end
            repair_before=copy(rewrite_durable)
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and registry:IsLoadIsolated(rewrite_owner,'Resources'))
            assert(rewrite_writes==0)
            repair_allowed=true
            _ResiliencePolicyLogic.IsEnabled=function(_,flag)return repair_allowed end
            repair_original=rewrite_components['script.PlayerResourceComponent'].PayloadJson
            repair_logic=_ResilienceScopedRepairLogic
        ''')

    def test_planner_is_pure_lexically_preserves_economic_and_unknown_fields(self):
        self.lua.execute('''
            local built=repair_logic:BuildPlan(rewrite_owner);assert(built.ok,built.code)
            repair_plan=built.plan
            assert(repair_logic:ValidatePlan(rewrite_owner,repair_plan,true))
            assert(repair_logic:EconomicFingerprint(repair_original)==repair_logic:EconomicFingerprint(repair_plan.newPayload))
            assert(string.find(repair_plan.newPayload,'1.2300e+12',1,true))
            assert(string.find(repair_plan.newPayload,'"futureNull":null',1,true))
            assert(string.find(repair_plan.newPayload,'"futureArray":[]',1,true))
            assert(#repair_plan.physical.keys==2 and rewrite_reads==1 and rewrite_writes==0)
            assert(rewrite_components['script.PlayerResourceComponent'].PayloadJson==repair_original)
            for key,raw in pairs(repair_before)do assert(rewrite_durable[key]==raw)end
        ''')

    def test_confirmed_apply_with_flags_off_preserves_other_dirty_domains_and_releases_only_its_barrier(self):
        self.lua.execute('''
            local repairedEvents=0
            _ResilienceReportLogic={Record=function(_,owner,event)
                if event.eventType=='REPAIRED' then repairedEvents=repairedEvents+1 end end,
                RecordRuleEvaluation=function()end}
            local registry=_PersistenceDomainRegistryLogic
            assert(registry:IsolateForLoad(rewrite_owner,'GeneralMail','OTHER_FAILURE'))
            rewrite_coordinator.DomainGenerations.Inventory=7
            rewrite_coordinator.SavedDomainGenerations.Inventory=5
            local inventory=rewrite_components['script.PlayerInventoryComponent']
            local inventoryRaw=inventory.PayloadJson
            local built=repair_logic:BuildPlan(rewrite_owner);assert(built.ok,built.code)
            local plan=built.plan
            assert(repairedEvents==0,'planning is not a confirmed repair')
            for key,raw in pairs(plan.physical.values)do rewrite_durable[key]=raw end
            repair_allowed=false
            assert(not repair_logic:ValidatePlan(rewrite_owner,plan,true))
            local applied=repair_logic:ApplyConfirmed(rewrite_owner,plan);assert(applied.ok,applied.code)
            local resources=rewrite_components['script.PlayerResourceComponent']
            assert(resources:GetData()~=nil and resources:GetData().audioSettings.masterVolume==1)
            assert(not registry:IsLoadIsolated(rewrite_owner,'Resources'))
            assert(registry:IsLoadIsolated(rewrite_owner,'GeneralMail'))
            assert(rewrite_coordinator._T.isolatedDomains.GeneralMail=='OTHER_FAILURE')
            assert(rewrite_coordinator:CanWriteDomains({'Resources'}))
            assert(inventory.PayloadJson==inventoryRaw and rewrite_coordinator.DomainGenerations.Inventory==7
                and rewrite_coordinator.SavedDomainGenerations.Inventory==5)
            assert(repair_logic:ApplyConfirmed(rewrite_owner,plan).alreadyApplied)
            assert(repairedEvents==1,'confirmed repair must report exactly once')
            assert(rewrite_durable[plan.quarantineKey]==plan.before[plan.physical.mapping.Resources])
        ''')

    def test_mid_finalize_exception_keeps_barrier_and_replays_idempotently(self):
        self.lua.execute('''
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            for key,raw in pairs(plan.physical.values)do rewrite_durable[key]=raw end
            local layout=_PersistenceAccountLayoutLogic
            local acknowledge=layout.Acknowledge
            layout.Acknowledge=function(self,...)
                acknowledge(self,...)
                error('injected after physical acknowledgement')
            end
            assert(not pcall(function()repair_logic:ApplyConfirmed(rewrite_owner,plan)end))
            local resource=rewrite_components['script.PlayerResourceComponent']
            assert(resource.PayloadJson==plan.newPayload and resource:GetData()==nil)
            assert(not rewrite_coordinator:CanWriteDomains({'Resources'}))
            layout.Acknowledge=acknowledge
            assert(repair_logic:ApplyConfirmed(rewrite_owner,plan).ok)
            local generation=rewrite_coordinator.DomainGenerations.Resources
            local data=resource:CreateWorkingCopy();data.dataVersion=data.dataVersion+1
            resource:ReplaceData(data)
            local newer=resource.PayloadJson
            assert(repair_logic:ApplyConfirmed(rewrite_owner,plan).alreadyApplied)
            assert(resource.PayloadJson==newer and rewrite_coordinator.DomainGenerations.Resources==generation)
        ''')

    def test_tampered_or_reisolated_plan_cannot_publish(self):
        self.lua.execute('''
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            local changed=copy(plan);changed.physical.values[changed.physical.mapping.Resources]='forged'
            assert(not repair_logic:ValidatePlan(rewrite_owner,changed,true))
            changed=copy(plan);changed.physical.selected.Inventory='invented'
            assert(not repair_logic:ValidatePlan(rewrite_owner,changed,true))
            changed=copy(plan);changed.newPayload='{"schemaVersion":4,"gold":0}'
            assert(not repair_logic:ValidatePlan(rewrite_owner,changed,true))
            assert(_PersistenceDomainRegistryLogic:IsolateForLoad(rewrite_owner,'Resources',plan.sourceIsolationIdentity.reason))
            assert(not repair_logic:ApplyConfirmed(rewrite_owner,plan).ok)
            assert(rewrite_components['script.PlayerResourceComponent'].PayloadJson==repair_original)
        ''')

    def test_off_and_future_settings_never_create_a_plan(self):
        self.lua.execute('''
            repair_allowed=false
            assert(not repair_logic:BuildPlan(rewrite_owner).ok)
            local data=_HttpService:JSONDecode(repair_original)
            data.audioSettings={schemaVersion=99,masterVolume=0.2}
            assert(not repair_logic:BuildPayload(_HttpService:JSONEncode(data)).ok)
            data=_HttpService:JSONDecode(repair_original);data.paidDimensionCrystal='invalid'
            assert(not repair_logic:BuildPayload(_HttpService:JSONEncode(data)).ok)
            assert(rewrite_reads==1 and rewrite_writes==0)
        ''')

    def test_a23_reader_reloads_confirmed_scoped_repair_and_retains_raw_copy(self):
        self.lua.execute('''
            local built=repair_logic:BuildPlan(rewrite_owner);assert(built.ok,built.code)
            repair_plan=built.plan
            for key,raw in pairs(repair_plan.physical.values)do rewrite_durable[key]=raw end
            assert(repair_logic:ApplyConfirmed(rewrite_owner,repair_plan).ok)
        ''')
        saved = dict(self.lua.globals().rewrite_durable.items())
        old = self.fixture.fixture.rollback.make_case(saved, old=True)
        old.lua.execute('rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady)')
        self.assertEqual(saved, dict(old.lua.globals().rewrite_durable.items()))
        self.assertEqual(old.lua.globals().rewrite_writes, 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
