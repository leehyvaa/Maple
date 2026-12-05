"""Rows 23–26: actual bounded decoders through returning-account isolation.

Synthetic malformed wires are installed into an already-local released account
copy. Native storage/JSON are host ports; no Maker, network or operational DB.
Prefix invariant injection explicitly models an implementation fault, not a
normally constructible stored alias prefix. No frequency claim is made.
"""
import base64
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import core_domain_load_isolation_regression as core_fixture


class CodecLoadRowsRegression(unittest.TestCase):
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
            rowCodec=_PersistencePayloadCodecLogic;rowText=_PersistenceTextKeyCodecLogic
            rowShape=_PersistenceRecordShapeCodecLogic
            function row_alias(raw,key)
                local encoded=rowText:EncodePayload(raw,_PersistenceDomainRegistryLogic:GetDescriptor(key))
                assert(encoded.ok,encoded.code);return encoded.storedJson
            end
            function row_pack(raw,codec)
                local encoded=rowText:TryEncodePacked8191(raw,codec)
                assert(encoded.ok and encoded.selected,encoded.code);return encoded.value
            end
            function row_decode(raw,key)
                return rowCodec:DecodePayload(raw,_PersistenceDomainRegistryLogic:GetDescriptor(key))
            end
            function row_check(raw,key,expected,flag)
                _ResiliencePolicyLogic.IsEnabled=function()return flag end
                local rejected=row_decode(raw,key)
                assert(not rejected.ok and rejected.logicalJson=='' and not rejected.needsRewrite,
                    'decoder accepted damaged wire: '..key)
                if expected~='' then assert(rejected.code==expected,rejected.code..' expected '..expected)end
                core_reset();rewrite_durable[key]=raw
                isolation_source=copy(rewrite_durable)
                rewrite_manager:LoadAndBootstrap()
                if key=='RunHistory' then assert_isolated(key)
                else core_assert_preserved(key,raw)end
                assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')
            end
        ''')

    def json_table(self, value):
        http = self.lua.globals()._HttpService
        return http.JSONDecode(http, json.dumps(value, separators=(',', ':')))

    def wire(self, value):
        return json.dumps(value, separators=(',', ':'), ensure_ascii=False)

    def assert_rejected_and_preserved(self, key, wire, expected=''):
        for flag in (False, True):
            with self.subTest(domain=key, reason=expected, flag=flag):
                self.lua.globals().row_check(wire, key, expected, flag)

    def test_alias_unknown_token_and_inner_schema_isolate_without_guessing(self):
        raw = self.lua.globals().row_alias('{"schemaVersion":2,"characters":[]}', 'Characters')
        original = json.loads(raw)
        unknown = copy.deepcopy(original)
        unknown['payload'][unknown['aliasPrefix'] + '999999'] = 123
        self.assert_rejected_and_preserved('Characters', self.wire(unknown), 'PERSIST_CODEC_ALIAS_TOKEN')
        mismatch = copy.deepcopy(original)
        mismatch['schemaVersion'] = 1
        self.assert_rejected_and_preserved('Characters', self.wire(mismatch), 'PERSIST_CODEC_SCHEMA')

    def test_alias_prefix_internal_escape_fault_preserves_source_and_does_not_poll(self):
        self.lua.execute('''
            local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor('Characters')
            local raw=row_alias('{"schemaVersion":2,"characters":[]}', 'Characters')
            local original=string.gsub
            local ok,failure=pcall(function()
                string.gsub=function(value,pattern,replacement,...)
                    if pattern=='%p' then return value,0 end
                    return original(value,pattern,replacement,...)
                end
                for _,flag in ipairs({false,true})do
                    row_check(raw,'Characters','PERSIST_CODEC_ALIAS_PREFIX',flag)
                end
            end)
            string.gsub=original;assert(ok,failure)
            assert(row_decode(raw,'Characters').ok,'the stored source itself is valid')
        ''')

    def test_packed_damage_checksum_stream_envelope_and_expansion_are_domain_isolated(self):
        inner = self.lua.globals().row_alias(self.wire({'schemaVersion': 1,
                'unchanged': 'retained-receipt-' * 1200}), 'ActiveRun')
        packed = json.loads(self.lua.globals().row_pack(inner, 'ACTIVE_RUN_PACKED_8191_1'))
        self.assertTrue(self.lua.globals().row_decode(self.wire(packed), 'ActiveRun').ok)
        faults = []
        for field, value in [('schemaVersion', 2), ('rawBytes', 280001), ('rawBytes', -1),
                             ('checksum', (packed['checksum'] + 1) % 4294967296), ('data', 'AB==')]:
            bad = dict(packed); bad[field] = value; faults.append(bad)
        bad = dict(packed); bad['unexpected'] = 1; faults.append(bad)
        compressed = bytearray(base64.b64decode(packed['data']))
        compressed[0] ^= 255
        bad = dict(packed); bad['data'] = base64.b64encode(compressed).decode('ascii'); faults.append(bad)
        for bad in faults:
            self.assert_rejected_and_preserved('ActiveRun', self.wire(bad))
        bad = dict(packed); bad['data'] = 'A' * 280000
        self.assert_rejected_and_preserved('ActiveRun', self.wire(bad),
                                           'PERSIST_ACTIVE_RUN_PACKED_ENVELOPE_LIMIT')
        # Other account codecs retain domain binding and the same expansion guard.
        for key, codec in [('Inventory', 'INVENTORY_PACKED_8191_1'),
                           ('Characters', 'CHARACTERS_PACKED_8191_1'),
                           ('PendingJobs', 'PENDING_JOBS_PACKED_8191_1')]:
            bad = dict(packed, storageCodec=codec, rawBytes=280001)
            self.assert_rejected_and_preserved(key, self.wire(bad), 'PERSIST_ACCOUNT_PACKED_DECODE_LIMIT')

    def test_record_shape_faults_preserve_active_run_and_never_guess_a_record_as_run(self):
        raw = '{"schemaVersion":1,"jobId":"shape-test","replays":[{"a":1,"b":2}]}'
        shape = self.lua.globals().rowShape
        good = shape.Encode(shape, raw)
        self.assertTrue(good.ok, good.code)
        original = json.loads(good.value)
        self.assertTrue(self.lua.globals().row_decode(good.value, 'ActiveRun').ok)
        for field, value in [('root', [99999]), ('root', [-1, 99999]), ('root', [-7]),
                             ('strings', [12]), ('shapes', [None]), ('schemaVersion', 2)]:
            bad = copy.deepcopy(original); bad[field] = value
            self.assert_rejected_and_preserved('ActiveRun', self.wire(bad))
        # Successfully decoding an archive is not proof of an account run's semantic validity.
        self.f.h.load_class('PlayerRunStateComponent', {'ValidateData', 'IsNonNegativeInteger'})
        run = self.lua.globals()._PlayerRunStateComponent
        self.assertFalse(run.ValidateData(run, self.json_table(json.loads(raw))))
        self.assert_rejected_and_preserved('Inventory', good.value, 'PERSIST_RECORD_CODEC_BOUNDARY')
        packed = self.lua.globals().row_pack(self.wire({'storageCodec': 'UNKNOWN',
                 'padding': 'retained-reference-' * 800}), 'EXPLORATION_RECORD_PACKED_8191_1')
        self.assert_rejected_and_preserved('ActiveRun', packed, 'PERSIST_RECORD_INNER_CODEC')

    def test_history_row_format_references_and_expanded_size_preserve_all_raw_receipts(self):
        self.lua.execute('''
            rowHistoryDescriptor=_PersistenceDomainRegistryLogic:GetDescriptor('RunHistory')
            rowHistoryAlias={codecId=rowCodec.RunHistoryCodecId,schemaVersion=rowHistoryDescriptor.schemaVersion}
            function row_history_wire(package,format)
                local encoded=rowText:EncodePayload(rowText:EncodeJsonTable(package),rowHistoryAlias)
                assert(encoded.ok,encoded.code)
                local wrapper=_HttpService:JSONDecode(encoded.storedJson)
                wrapper.storageCodec=rowHistoryDescriptor.codecId;wrapper.rowFormat=format
                return rowText:EncodeJsonTable(wrapper)
            end
            local data={schemaVersion=1,dataVersion=1,maxEntries=20,entries={schemaVersion=1,
                retained={reportFacts={{kind='KILL',values={count=2}}},
                    summary={items={{itemId='gold',quantity=1}}},receipt='keep'}}}
            rowHistoryLogical=rowText:EncodeJsonTable(data)
            local packed=rowText:PackHistoryRows(data);assert(packed.ok,packed.code)
            rowHistoryPackage=packed.package
            rowHistoryWire=row_history_wire(rowHistoryPackage,1)
            local decoded=row_decode(rowHistoryWire,'RunHistory');assert(decoded.ok,decoded.code)
        ''')
        encode = self.lua.globals()._HttpService.JSONEncode
        package = json.loads(encode(self.lua.globals()._HttpService, self.lua.globals().rowHistoryPackage))
        faults = []
        bad = copy.deepcopy(package); bad['logicalBytes'] -= 1; faults.append(bad)
        bad = copy.deepcopy(package); bad['logicalBytes'] = 1048577; faults.append(bad)
        bad = copy.deepcopy(package); bad['packedLists']['absent'] = {'facts': True}; faults.append(bad)
        bad = copy.deepcopy(package); bad['data']['entries']['retained']['reportFacts'][0][0] = 9999; faults.append(bad)
        bad = copy.deepcopy(package); bad['templates'][0]['keys'].append(bad['templates'][0]['keys'][0]); faults.append(bad)
        for bad in faults:
            raw = self.lua.globals().row_history_wire(self.json_table(bad), 1)
            self.assert_rejected_and_preserved('RunHistory', raw, 'PERSIST_HISTORY_ROWS')
        bad = json.loads(self.lua.globals().rowHistoryWire); bad['rowFormat'] = 2
        self.assert_rejected_and_preserved('RunHistory', self.wire(bad), 'PERSIST_HISTORY_ROWS')
        raw = self.lua.globals().row_history_wire(self.json_table(json.loads(self.lua.globals().rowHistoryLogical)), 0)
        self.lua.globals().rowText.MaxHistoryLogicalBytes = 1
        self.assert_rejected_and_preserved('RunHistory', raw, 'PERSIST_HISTORY_LOGICAL_SIZE')


if __name__ == '__main__':
    unittest.main(verbosity=2)
