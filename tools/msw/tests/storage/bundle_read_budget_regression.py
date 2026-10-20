"""Row 19: released bounded bundle reads, strict writers and raw domain barriers.

Actual mLua layout/bootstrap methods with local JSON/native ports; no Maker,
network or operational DB. The rollback check executes a23 layout methods.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import account_layout_regression as layout_fixture
import core_domain_load_isolation_regression as core_fixture
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class BundleReadBudgetRegression(unittest.TestCase):
    def setUp(self):
        self.f = layout_fixture.AccountLayoutRegression()
        self.f.setUp()
        self.lua, self.layout = self.f.lua, self.f.layout
        self.lua.execute('''
            budgetFlag=true;budgetPolicyReads=0
            _CatalogResiliencePortLogic={IsEnabled=function(_,flag)
                assert(flag=='RESILIENCE_TOLERANT_READ_ENABLED')
                budgetPolicyReads=budgetPolicyReads+1;return budgetFlag end}
        ''')

    def oversized(self):
        values, state, prepared = self.f.migrated()
        self.f.m.rows['Resources']['maxBytes'] = 1
        return values, state, prepared['values'].PlayerCore

    def test_reduced_writer_budget_reads_exact_bounded_bytes_but_never_writes_them(self):
        values, state, raw = self.oversized()
        read = self.layout.DecodeBundle(self.layout, raw, 'PlayerCore')
        self.assertTrue(read.ok, read.code)
        self.assertEqual(json.loads(read['values'].Resources), json.loads(values['Resources']))
        self.assertEqual(dict(read.readOnlyDomains.items()), {'Resources': 'ACCOUNT_BUNDLE_MEMBER_LIMIT'})
        for flag in (True, False):
            self.lua.globals().budgetFlag = flag
            write = self.f.prepare(state, {'PlayerCore': values['PlayerCore']})
            self.assertFalse(write.ok)
            self.assertEqual(write.code, 'ACCOUNT_BUNDLE_MEMBER_LIMIT')
        self.assertEqual(state.confirmed.Resources, values['Resources'])

    def test_off_or_unavailable_flag_keeps_the_released_fail_closed_reader(self):
        _, _, raw = self.oversized()
        for mode in ('budgetFlag=false', '_CatalogResiliencePortLogic=nil',
                     '_CatalogResiliencePortLogic={IsEnabled=function()error("policy unavailable")end}'):
            self.lua.execute(mode)
            read = self.layout.DecodeBundle(self.layout, raw, 'PlayerCore')
            self.assertFalse(read.ok)
            self.assertEqual(read.code, 'ACCOUNT_BUNDLE_MEMBER_LIMIT')

    def test_wire_expansion_unknown_descriptor_and_member_codec_guards_remain(self):
        _, _, raw = self.oversized()
        self.assertEqual(self.layout.DecodeBundle(self.layout, 'x' * 280001, 'PlayerCore').code,
                         'ACCOUNT_BUNDLE_LIMIT')
        packed = json.dumps({'storageCodec': 'ACCOUNT_BUNDLE_PACKED_8191_1',
                             'schemaVersion': 1, 'rawBytes': 280001, 'checksum': 0, 'data': 'AAAA'})
        self.assertEqual(self.layout.DecodeBundle(self.layout, packed, 'PlayerCore').code,
                         'ACCOUNT_BUNDLE_PACKED_DECODE_LIMIT')
        bad = json.loads(raw)
        bad['domains']['Resources'] = {'schemaVersion': 4, 'storageCodec': 'UNRELEASED_CODEC'}
        self.assertEqual(self.layout.DecodeBundle(self.layout, json.dumps(bad), 'PlayerCore').code,
                         'ACCOUNT_BUNDLE_MEMBER_CODEC')
        del self.f.m.rows['Resources']
        self.assertEqual(self.layout.DecodeBundle(self.layout, raw, 'PlayerCore').code,
                         'ACCOUNT_BUNDLE_MEMBER_LIMIT')

    def test_normal_path_has_no_policy_or_native_io_and_on_off_a23_layout_roundtrip(self):
        values, _, prepared = self.f.migrated()
        source = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Shared/Persistence/PersistenceAccountLayoutLogic.mlua'],
            cwd=ROOT).decode('utf-8-sig')
        self.lua.execute('oldLayout={EnableBundleMigrations=true,BundleCodec="ACCOUNT_BUNDLE_1",'
                         'PackedCodec="ACCOUNT_BUNDLE_PACKED_8191_1"}')
        old = self.lua.globals().oldLayout
        for name, params, body in method_bodies(source):
            args = [param.strip().split()[-1] for param in params.split(',') if param.strip()]
            old[name] = self.lua.eval('function(self' + (',' + ','.join(args) if args else '') + ')\n' +
                lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''_DataStorageService=setmetatable({}, {__index=function()error('unexpected IO')end})''')
        keys = self.f.table(list(values))
        for flag in (True, False):
            self.lua.globals().budgetFlag = flag
            current = self.layout.Expand(self.layout, prepared['values'], keys)
            self.assertTrue(current.ok)
            released = old.Expand(old, prepared['values'], keys)
            self.assertTrue(released.ok, released.code)
            saved = old.Prepare(old, released.state, released['values'], keys, False)
            self.assertTrue(saved.ok, saved.code)
            final = self.layout.Expand(self.layout, saved['values'], keys)
            self.assertTrue(final.ok, final.code)
            for key, value in values.items():
                self.assertEqual(json.loads(final['values'][key]), json.loads(value))
        self.assertEqual(self.lua.globals().budgetPolicyReads, 0)


class BundleReadBudgetBootstrapRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core_fixture.CoreDomainLoadIsolation.setUpClass()

    @classmethod
    def tearDownClass(cls):
        core_fixture.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.f = core_fixture.CoreDomainLoadIsolation()
        self.f.setUp()
        self.lua = self.f.lua
        self.lua.execute('''
            budgetFlag=true;budgetEvents={}
            _CatalogResiliencePortLogic={IsEnabled=function()return budgetFlag end}
            _PersistenceDomainRegistryLogic:RegisterObservationPort({
                record=function(owner,event)table.insert(budgetEvents,event)end,rule=function()end})
            local layout=_PersistenceAccountLayoutLogic
            local state=layout:Expand(rewrite_durable,_PersistenceDomainRegistryLogic:GetStorageKeys()).state
            layout.EnableBundleMigrations=true
            local prepared=layout:Prepare(state,rewrite_durable,{'PlayerCore','Resources'},true)
            assert(prepared.ok,prepared.code)
            layout.EnableBundleMigrations=false
            core_original.PlayerCore=prepared.values.PlayerCore
            _PersistenceDomainRegistryLogic.CachedDescriptorsByKey.Resources.maxBytes=1
            function budget_reset()
                core_reset();budgetEvents={};isolation_writes={}
            end
        ''')

    def test_on_off_bootstrap_preserves_original_bundle_and_saves_independent_inventory(self):
        for flag in (True, False):
            with self.subTest(flag=flag):
                self.lua.globals().budgetFlag = flag
                self.lua.execute('''
                    budget_reset();local raw=rewrite_durable.PlayerCore
                    rewrite_manager:LoadAndBootstrap()
                    assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)
                    assert(rewrite_kicks==0 and rewrite_reads==1 and rewrite_writes==0)
                    assert(rewrite_durable.PlayerCore==raw)
                    assert(not rewrite_coordinator:CanWriteDomains({'PlayerCore','Resources'}))
                    assert(rewrite_coordinator:CanWriteDomains({'Inventory'}))
                    local observed=false
                    for _,event in ipairs(budgetEvents)do
                        if event.eventType=='DOMAIN_ISOLATED' and event.causeCode=='ACCOUNT_BUNDLE_MEMBER_LIMIT' then
                            observed=true;assert(not string.find(_HttpService:JSONEncode(event),raw,1,true))
                        end
                    end
                    assert(observed)
                    local inventory=rewrite_components['script.PlayerInventoryComponent']
                    local data=inventory:GetData();data.dataVersion=(data.dataVersion or 1)+1
                    inventory.PayloadJson=_HttpService:JSONEncode(data)
                    rewrite_coordinator:MarkDomainDirty('Inventory')
                    assert(rewrite_coordinator:WriteDirtyAndWait('BUNDLE_BUDGET_TEST'))
                    assert(#isolation_writes==1 and isolation_writes[1].Inventory~=nil)
                    assert(isolation_writes[1].PlayerCore==nil and isolation_writes[1].Resources==nil)
                    assert(rewrite_durable.PlayerCore==raw and rewrite_kicks==0)
                ''')

    def test_other_opaque_anchor_does_not_drop_read_budget_barrier(self):
        self.lua.execute('''
            budget_reset();rewrite_durable.QuestProgress='{"storageCodec":"FUTURE"}'
            local raw=rewrite_durable.PlayerCore
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_kicks==0)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'QuestProgress'))
            assert(rewrite_durable.PlayerCore==raw and rewrite_writes==0 and rewrite_reads==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
