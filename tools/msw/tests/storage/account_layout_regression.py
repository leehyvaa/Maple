"""Execute the account layout and native-shaped failures; this is host, not native billing evidence."""
import json
import os
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_full_flow_probe import CodecMeter, value_credits


class AccountLayoutRegression(unittest.TestCase):
    def setUp(self):
        self.m = CodecMeter(active_run_packed_8191=True)
        self.lua = self.m.lua
        self.layout = self.m.h.load_class("PersistenceAccountLayoutLogic")
        self.m.h.load_class("PersistenceRecordShapeCodecLogic")
        self.lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor = (
            lambda _, key: self.lua.table_from(self.m.rows[key]) if key in self.m.rows else None)

    def table(self, value):
        return self.lua.table_from(value, recursive=True)

    def values(self):
        return {key: self.m.encode(key, json.dumps({"schemaVersion": row["schemaVersion"],
                "test": {"emptyObject": {}, "emptyArray": [], "nullValue": None,
                         "flag": False, "name": '한글 "escape" \\'}}, ensure_ascii=False))
                for key, row in self.m.rows.items()}

    def prepare(self, state, values, migrate=False):
        return self.layout.Prepare(self.layout, state, self.table(values), self.table(list(values)), migrate)

    def expand(self, physical, keys=None):
        return self.layout.Expand(self.layout, physical, self.table(keys or list(self.m.rows)))

    def migrated(self):
        values = self.values()
        state = self.expand(self.table(values)).state
        prepared = self.prepare(state, values, True)
        self.assertTrue(prepared.ok, prepared.code)
        self.layout.Acknowledge(self.layout, state, prepared, prepared['keys'])
        return values, state, prepared

    def test_thirteen_logical_domains_ten_physical_values_lossless(self):
        values, state, prepared = self.migrated()
        self.assertEqual(len(prepared['keys']), 10)
        read = self.expand(prepared['values'])
        self.assertTrue(read.ok, read.code)
        self.assertEqual(len(read.roots), 10)
        for key, raw in values.items():
            self.assertEqual(json.loads(read['values'][key]), json.loads(raw), key)
        self.assertEqual(len(self.layout.MigrationKeys(self.layout, state)), 0)

    def test_operator_adapter_released_legacy_and_bundle_reads_preserve_bytes_and_receipts(self):
        h = self.m.h
        for name in ['SharedStorageLogic', 'MasterDataValueLogic', 'OperatorAccountReadAdapterLogic',
                     'OperatorInspectionPolicyLogic', 'OperatorAccountFieldCatalogLogic']:
            h.load_class(name)
        values = self.values()
        core = {'schemaVersion': self.m.rows['PlayerCore']['schemaVersion'], 'ownerProfileCode': 'PROFILE01'}
        values['PlayerCore'] = self.m.encode('PlayerCore', json.dumps(core))
        values['Resources'] = self.m.encode('Resources', json.dumps({
            'schemaVersion': self.m.rows['Resources']['schemaVersion'], 'gold': 987,
            'financialOps': {'schemaVersion': 1, 'purchase:old': {'status': 'COMMITTED', 'amount': 200}}}))
        values['PendingJobs'] = self.m.encode('PendingJobs', json.dumps({
            'schemaVersion': self.m.rows['PendingJobs']['schemaVersion'],
            'jobs': {'old-job': {'state': 'CLAIMABLE', 'result': {'gold': 31}}}}))
        values['GeneralMail'] = self.m.encode('GeneralMail', json.dumps({
            'schemaVersion': self.m.rows['GeneralMail']['schemaVersion'],
            'mails': {'old-mail': {'claimed': False}}, 'claimed': {'receipt:old': True}}))
        prepared = self.prepare(self.expand(self.table(values)).state, values, True)
        self.assertTrue(prepared.ok)
        self.lua.execute('''
            inspectionReads=0; inspectionWrites=0; inspectionCode=0
            _OperatorInspectionPolicyLogic.IsProfileCode=function(_,p)return p=='PROFILE01'end
            _DataStorageService={GetUserDataStorage=function(_,p)
                assert(p=='PROFILE01')
                return setmetatable({BatchGetAndWait=function(_,keys)
                    inspectionReads=inspectionReads+1
                    if inspectionCode~=0 then return inspectionCode,nil end
                    local items={};for _,key in ipairs(keys)do if physical[key]~=nil then
                        table.insert(items,{KeyInfo={Key=key},Value=physical[key]})end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()return items end}
                end},{__index=function(_,name)inspectionWrites=inspectionWrites+1;error('Unexpected native write '..name)end})
            end}
        ''')
        for physical in [values, dict(prepared['values'].items())]:
            original = dict(physical)
            self.lua.globals().physical = self.table(physical)
            read = self.lua.globals()._OperatorAccountReadAdapterLogic.ReadDomains(
                self.lua.globals()._OperatorAccountReadAdapterLogic, 'PROFILE01')
            self.assertTrue(read.ok, read.code)
            self.assertTrue(read.complete)
            self.assertEqual(read.domains.Resources.data.gold, 987)
            self.assertEqual(read.domains.Resources.data.financialOps['purchase:old'].status, 'COMMITTED')
            self.assertEqual(read.domains.PendingJobs.data.jobs['old-job'].state, 'CLAIMABLE')
            self.assertFalse(read.domains.GeneralMail.data.mails['old-mail'].claimed)
            self.assertTrue(read.domains.GeneralMail.data.claimed['receipt:old'])
            self.assertEqual(dict(self.lua.globals().physical.items()), original)
            self.assertEqual(self.lua.globals().inspectionWrites, 0)
        self.lua.execute('''inspectionCode=1000005
            local read=_OperatorAccountReadAdapterLogic:ReadDomains('PROFILE01')
            assert(not read.ok and read.nativeCode==1000005 and inspectionWrites==0)
        ''')

    def test_preserves_numeric_lexemes_null_arrays_and_unknown_fields(self):
        values = self.values()
        values['PlayerCore'] = '{"schemaVersion":2,"future":[null,{},[],false,1e-27,9007199254740993]}'
        state = self.expand(self.table(values)).state
        prepared = self.prepare(state, values, True)
        read = self.expand(prepared['values'])
        self.assertTrue(read.ok, read.code)
        self.assertEqual(read['values']['PlayerCore'], values['PlayerCore'])

    def test_unselected_dirty_member_does_not_leak_and_partial_ack_is_physical(self):
        values, state, _ = self.migrated()
        original_core = state.confirmed.PlayerCore
        update = dict(Resources='{"schemaVersion":4,"gold":42}', Squads='{"schemaVersion":1,"test":2}')
        prepared = self.prepare(state, update)
        self.assertEqual(prepared.mapping.Resources, 'PlayerCore')
        self.assertEqual(state.confirmed.Resources, values['Resources'])
        decoded = self.layout.DecodeBundle(self.layout, prepared['values'].PlayerCore, 'PlayerCore')
        self.assertEqual(json.loads(decoded['values'].PlayerCore), json.loads(original_core))
        ack = self.layout.Acknowledge(self.layout, state, prepared, self.table(['PlayerCore']))
        self.assertEqual(list(ack.values()), ['Resources'])
        self.assertEqual(state.confirmed.Squads, values['Squads'])
        self.assertEqual(state.confirmed.Resources, update['Resources'])
        # An unconfirmed core change cannot appear in the next resource-only write.
        ignored = self.prepare(state, {'PlayerCore': '{"schemaVersion":2,"unconfirmed":true}'})
        self.assertTrue(ignored.ok)
        later = self.prepare(state, {'Resources': '{"schemaVersion":4,"gold":43}'})
        decoded = self.layout.DecodeBundle(self.layout, later['values'].PlayerCore, 'PlayerCore')
        self.assertEqual(json.loads(decoded['values'].PlayerCore), json.loads(original_core))

    def test_missing_base_blocks_before_any_write(self):
        state = self.table({'bundles': {'PlayerCore': True}, 'confirmed': {}})
        result = self.prepare(state, {'Resources': '{"schemaVersion":4}'})
        self.assertFalse(result.ok)
        self.assertEqual(result.code, 'ACCOUNT_LAYOUT_BASE_MISSING')

    def test_receipts_pass_through_but_do_not_grow_confirmed_cache(self):
        _, state, _ = self.migrated()
        prepared = self.prepare(state, {'PlayerCore': '{"schemaVersion":2}',
            'Resources': '{"schemaVersion":4}', 'PaidCrystalV1:purchase': '{"receipt":1}'})
        self.assertEqual(len(prepared['keys']), 2)
        self.layout.Acknowledge(self.layout, state, prepared, prepared['keys'])
        self.assertIsNone(state.confirmed['PaidCrystalV1:purchase'])
        self.assertIsNone(state.physicalConfirmed['PaidCrystalV1:purchase'])
        self.assertEqual(state.physicalConfirmed['PlayerCore'], prepared['values']['PlayerCore'])

    def test_private_released_copy_decodes_saves_and_reloads_without_field_loss(self):
        source = os.environ.get('DE_RELEASED_SNAPSHOT')
        if not source:
            self.skipTest('Explicit private released snapshot path not provided')
        docs = [json.loads(line)['document'] for line in Path(source).read_text(encoding='utf-8-sig').splitlines()]
        original = next(d['domains'] for d in docs if d['kind'] == 'DE_ACCOUNT_RESET_BACKUP')
        self.assertEqual(set(original), set(self.m.rows))
        loaded = self.expand(self.table(original))
        self.assertTrue(loaded.ok, loaded.code)
        logical = {key: self.m.decode(key, raw) for key, raw in loaded['values'].items()}
        encoded = {key: self.m.encode(key, raw) for key, raw in logical.items()}
        prepared = self.prepare(loaded.state, encoded, False)
        self.assertTrue(prepared.ok, prepared.code)
        self.layout.Acknowledge(self.layout, loaded.state, prepared, prepared['keys'])
        reloaded = self.expand(prepared['values'])
        self.assertTrue(reloaded.ok, reloaded.code)
        for key, raw in logical.items():
            self.assertEqual(json.loads(raw), json.loads(self.m.decode(key, reloaded['values'][key])), key)
        # This checks all fields/receipts inside 13 roots, not external referenced bodies or shared ledgers.

    def test_corrupt_new_bundle_never_falls_back_to_stale_legacy(self):
        values, _, prepared = self.migrated()
        original = json.loads(prepared['values'].PlayerCore)
        for mutate in ('missing', 'extra', 'anchor', 'schema', 'codec', 'nested'):
            bad = json.loads(json.dumps(original))
            if mutate == 'missing': del bad['domains']['Resources']
            if mutate == 'extra': bad['domains']['PendingJobs'] = {'schemaVersion': 1}
            if mutate == 'anchor': bad['anchor'] = 'QuestProgress'
            if mutate == 'schema': bad['schemaVersion'] = 2
            if mutate == 'codec': bad['storageCodec'] = 'UNKNOWN_FUTURE'
            if mutate == 'nested': bad['domains']['PlayerCore'] = original
            physical = self.table(dict(values, PlayerCore=json.dumps(bad)))
            self.assertFalse(self.expand(physical).ok, mutate)
        raw = prepared['values'].PlayerCore
        duplicate = raw.replace('"domains":{', '"domains":{},"domains":{', 1)
        self.assertFalse(self.expand(self.table(dict(values, PlayerCore=duplicate))).ok)

    def test_bundle_authority_survives_disabled_migration_and_stale_copies(self):
        values, state, prepared = self.migrated()
        physical = {key: raw for key, raw in prepared['values'].items()}
        physical['Resources'] = '{"schemaVersion":4,"gold":999999}'
        self.layout.EnableBundleMigrations = False
        read = self.expand(self.table(physical))
        self.assertEqual(json.loads(read['values'].Resources), json.loads(values['Resources']))
        written = self.prepare(state, {'Resources': '{"schemaVersion":4,"gold":1}'})
        self.assertEqual(list(written['keys'].values()), ['PlayerCore'])

    def test_partial_operator_query_adds_anchor_and_keeps_opaque_keys(self):
        requested = self.table(['Resources', 'battle-replay:example'])
        physical = self.layout.InspectionKeys(self.layout, requested)
        self.assertEqual(set(physical.values()), {'Resources', 'PlayerCore', 'battle-replay:example'})
        _, _, prepared = self.migrated()
        prepared['values']['battle-replay:example'] = 'opaque'
        read = self.layout.Expand(self.layout, prepared['values'], requested)
        self.assertTrue(read.ok)
        self.assertEqual(read['values']['battle-replay:example'], 'opaque')

    def test_pending_job_packing_is_independent_and_reader_remains_available(self):
        raw = json.dumps({'schemaVersion': 1, 'retained': [{'id': i, 'value': 'retained archive reference'} for i in range(300)]})
        encoded = self.m.encode('PendingJobs', raw)
        self.assertEqual(json.loads(encoded)['storageCodec'], 'PENDING_JOBS_PACKED_8191_1')
        self.assertLess(value_credits(encoded), value_credits(raw))
        self.m.lua.globals()._PersistencePayloadCodecLogic.EnableAccountPacked8191Writes = False
        self.assertEqual(self.m.decode('PendingJobs', encoded), raw)
        for key in ('PlayerCore', 'Inventory', 'ActiveRun'):
            with self.assertRaises(AssertionError): self.m.decode(key, encoded)
        _, state, _ = self.migrated()
        prepared = self.prepare(state, {'PendingJobs': encoded})
        self.assertEqual(list(prepared['keys'].values()), ['PendingJobs'])

    def test_existing_domain_size_limits_fit_bundles_at_capacity(self):
        rng = random.Random(240924)
        values = self.values()
        for key in ('PlayerCore', 'Resources', 'QuestProgress', 'AchievementProgress', 'GameplayFactOutbox'):
            prefix = '{"schemaVersion":' + str(self.m.rows[key]['schemaVersion']) + ',"future":"'
            size = self.m.rows[key]['maxBytes'] - len(prefix) - 2
            values[key] = prefix + ''.join(rng.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=size)) + '"}'
        state = self.expand(self.table(values)).state
        prepared = self.prepare(state, values, True)
        self.assertTrue(prepared.ok, prepared.code)
        read = self.expand(prepared['values'])
        self.assertTrue(read.ok, read.code)
        for key in values:
            self.assertEqual(json.loads(read['values'][key]), json.loads(values[key]))


if __name__ == '__main__':
    unittest.main(verbosity=2)
