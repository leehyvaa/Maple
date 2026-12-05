"""Released codec dictionaries survive mutable CSV faults with no storage IO."""
import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments, lower_continue
from checkpoint_decode_failure_regression import connect_actual_codec


class ReleasedAliasResilienceRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExplorationCheckpointStorageLogic', set())
        connect_actual_codec(self.h)
        self.h.load_class('ContentValidatorLogic', {'BuildIdSet', 'ValidateDataSetManifest'})
        self.lua = self.h.lua
        self.fixture = json.loads((ROOT / 'tools/msw/fixtures/resilience/released_alias_faults.json').read_text(encoding='utf-8'))
        self.lua.globals().logical = json.dumps(self.fixture['logical'],separators=(',',':'))
        self.lua.globals().unknownFingerprint = self.fixture['unknownFingerprint']
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv').open(encoding='utf-8-sig', newline='') as stream:
            self.rows = list(csv.DictReader(stream))
        self.lua.execute('''
            alias=_PersistenceCodecAliasCatalogLogic;codec=_PersistenceTextKeyCodecLogic
            aliasEvents={};fallbackFlag=true
            _ResiliencePolicyLogic={IsEnabled=function()return fallbackFlag end}
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(aliasEvents,event)end}
            _DataStorageService=setmetatable({},{__index=function()error('catalog must not access storage')end})
            _SharedStorageLogic=setmetatable({},{__index=function()error('catalog must not access shared storage')end})
            releasedWire={}
            for name in pairs(alias.FingerprintsByCodec)do
                local result=codec:EncodePayload(logical,{codecId=name,schemaVersion=1})
                assert(result.ok,result.code);releasedWire[name]=result.storedJson
            end
        ''')

    def install(self, rows, *, missing=False, declared=None):
        self.lua.globals().aliasRows = self.lua.table_from(rows, recursive=True)
        self.lua.globals().declaredAliasRows = len(rows) if declared is None else declared
        self.lua.globals().missingAlias = missing
        self.lua.execute('''
            local manifest={
                {dataSetName='DataSetManifestData',category='SYSTEM',primaryKey='dataSetName',minRows='2',cardinalityMode='MINIMUM',maintainerNote='fixture'},
                {dataSetName='PersistenceCodecAliasData',category='SYSTEM',primaryKey='codecId,aliasOrder',minRows=tostring(declaredAliasRows),cardinalityMode='EXACT',maintainerNote='fixture'}}
            local function data(rows)return {GetRowCount=function()return #rows end,
                GetCell=function(_,row,key)return rows[row][key]end}end
            _DataService={GetTable=function(_,name)
                if name=='DataSetManifestData' then return data(manifest) end
                if name=='PersistenceCodecAliasData' and not missingAlias then return data(aliasRows) end
            end}
            alias.CatalogReady=false
        ''')

    def assert_preserved(self):
        self.lua.execute('''
            assert(alias:EnsureLoaded())
            for name,raw in pairs(releasedWire)do
                local result=codec:DecodePayload(raw,{codecId=name,schemaVersion=1})
                assert(result.ok,result.code);assert(result.logicalJson==logical)
                local encoded=codec:EncodePayload(logical,{codecId=name,schemaVersion=1})
                assert(encoded.ok and encoded.storedJson==raw,'writer changed released wire')
            end
        ''')

    def test_added_alias_keeps_all_seven_released_readers_and_writers(self):
        rows = [dict(row) for row in self.rows]
        rows.append(dict(self.fixture['addedAlias']))
        self.install(rows)
        self.assert_preserved()
        self.lua.execute("assert(alias.LastErrorCode=='PERSIST_CODEC_RELEASED_DICTIONARY_ACTIVE' and #aliasEvents==1)")

    def test_deleted_reordered_disabled_and_malformed_aliases_preserve_existing_payloads(self):
        variants = []
        variants.append(self.rows[:-1])
        for field, value in self.fixture['edits']:
            rows = [dict(row) for row in self.rows]
            rows[0][field] = value
            variants.append(rows)
        for rows in variants:
            self.install(rows)
            self.assert_preserved()

    def test_cold_missing_csv_and_flag_off_keep_mandatory_released_decoder(self):
        self.install([], missing=True, declared=1207)
        self.lua.execute('alias._T.releasedDictionaries=nil;fallbackFlag=false')
        self.assert_preserved()
        self.lua.execute("assert(alias:EffectiveValidationSummary().count==1207)")

    def test_effective_manifest_validates_pinned_protocol_even_if_editing_candidate_is_wrong(self):
        self.install(self.rows[:-1], declared=1206)
        self.lua.execute('''
            local result=_ContentValidatorLogic:ValidateDataSetManifest()
            assert(result.ok,result.code)
            assert(result.total==1209,'2 manifest rows plus 1207 effective alias rows')
        ''')
        self.install([], missing=True, declared=1207)
        self.lua.execute("local r=_ContentValidatorLogic:ValidateDataSetManifest();assert(r.ok,r.code)")

    def test_unknown_fingerprint_is_rejected_without_interpreting_current_dictionary(self):
        self.lua.execute('''
            for name,raw in pairs(releasedWire)do
                local wrapper=_HttpService:JSONDecode(raw);wrapper.aliasFingerprint=unknownFingerprint
                local result=codec:DecodePayload(_HttpService:JSONEncode(wrapper),{codecId=name,schemaVersion=1})
                assert(not result.ok and result.code=='PERSIST_CODEC_ALIAS_CATALOG')
            end
        ''')

    def test_new_wire_is_decodable_by_actual_a23_decoder_and_pinned_fingerprints_match_release(self):
        old = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua'], cwd=ROOT).decode('utf-8-sig')
        body = next(body for name, _, body in method_bodies(old) if name == 'DecodePayload')
        self.lua.globals().oldDecode = self.lua.eval('function(self,raw,descriptor)\n' +
            lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            for name,raw in pairs(releasedWire)do
                local old=oldDecode(codec,raw,{codecId=name,schemaVersion=1})
                assert(old.ok and old.logicalJson==logical)
            end
        ''')
        source = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv'], cwd=ROOT).decode('utf-8-sig')
        groups = {}
        for row in csv.DictReader(io.StringIO(source)):
            groups.setdefault(row['codecId'], []).append(row)
        for name, rows in groups.items():
            fingerprint = 17
            for row in sorted(rows, key=lambda row: int(row['aliasOrder'])):
                for byte in (row['aliasOrder'] + ':' + row['propertyName'] + ';').encode('utf-8'):
                    fingerprint = (fingerprint * 131 + byte) % 2147483647
            self.assertEqual(fingerprint, self.lua.globals().alias.FingerprintsByCodec[name])
            self.assertEqual(fingerprint, self.fixture['fingerprints'][name])


if __name__ == '__main__':
    unittest.main(verbosity=2)
