"""Stored corruption stays distinct from absence; native IO is an in-memory port."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class BootstrapStoredEmptyRegression(unittest.TestCase):
    def test_native_unwritten_rows_are_absent_on_both_owner_addresses(self):
        h = create_harness()
        h.load_class('MasterDataValueLogic', {'ReadStoragePages'})
        h.load_class('PersistenceBootstrapWriteBatchLogic')
        h.load_class('PersistenceDomainRegistryLogic', {'IsolateForLoad'})
        h.lua.execute('''
            local logic = _PersistenceBootstrapWriteBatchLogic
            local reads = 0
            local function storage(value, version)
                return {BatchGetAndWait=function()
                    reads = reads + 1
                    return 0, {IsLastPage=true, GetCurrentPageDatas=function()
                        return {{KeyInfo={Key='Core', Version=version, Tag=''}, Value=value}}
                    end}
                end}
            end
            -- Maker native control: successful BatchGet includes never-written keys as nil/*0 rows.
            local batch = logic:NewBatch()
            local result = logic:LoadBootstrapStoragePayloads({batch=batch,
                storage=storage(nil, '*0'), legacyStorage=storage(nil, '*0')}, {'Core'}, {'Core'})
            assert(result.ok and result.foundCount == 0, 'native absence must reach first-login creation')
            assert(reads == 2 and #batch.keys == 0, 'both addresses must be checked without staging guessed data')

            local old = '{"schemaVersion":1,"gold":77,"receipt":"keep"}'
            batch = logic:NewBatch()
            result = logic:LoadBootstrapStoragePayloads({batch=batch,
                storage=storage(nil, '*0'), legacyStorage=storage(old, '')}, {'Core'}, {'Core'})
            assert(result.ok and result.foundCount == 1 and result.payloads.Core == old)
            assert(batch.values.Core == old, 'native absence must preserve the released legacy-owner fallback')

            for _,bad in ipairs({'', false, 123}) do
                batch = logic:NewBatch()
                result = logic:LoadBootstrapStoragePayloads({batch=batch,
                    storage=storage(bad, '*0'), legacyStorage=storage(old, '')}, {'Core'}, {'Core'})
                assert(not result.ok and result.code == 'ACCOUNT_DOMAIN_STORED_INVALID')
                assert(#batch.keys == 0, 'a version marker alone must not authorize account recreation')
            end
            for _,version in ipairs({'', 'stored-version'}) do
                result = logic:LoadBootstrapStoragePayloads({batch=logic:NewBatch(),
                    storage=storage(nil, version)}, {'Core'}, {'Core'})
                assert(not result.ok, 'only the observed native absence shape is accepted')
            end
        ''')

    def test_stored_invalid_values_never_fall_back_to_legacy_or_stage_defaults(self):
        h = create_harness()
        h.load_class('MasterDataValueLogic', {'ReadStoragePages'})
        h.load_class('PersistenceBootstrapWriteBatchLogic')
        h.load_class('PersistenceDomainRegistryLogic', {'IsolateForLoad'})
        h.load_class('PersistenceRecordShapeCodecLogic')
        h.lua.execute('''
            local logic = _PersistenceBootstrapWriteBatchLogic
            local function storage(items, reads)
                return {BatchGetAndWait=function()
                    reads.count=reads.count+1
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()return items end}
                end}
            end
            for _,bad in ipairs({'',false,123}) do
                local currentReads,legacyReads={count=0},{count=0}
                local batch=logic:NewBatch()
                local result=logic:LoadBootstrapStoragePayloads({batch=batch,
                    storage=storage({{KeyInfo={Key='Core'},Value=bad}},currentReads),
                    legacyStorage=storage({{KeyInfo={Key='Core'},Value='{"schemaVersion":1,"gold":77}'}},legacyReads)
                },{'Core'},{'Core'})
                assert(not result.ok,'stored invalid value must fail before legacy fallback')
                assert(result.code=='ACCOUNT_DOMAIN_STORED_INVALID')
                assert(legacyReads.count==0 and #batch.keys==0)
            end
            local reads={count=0}
            local missingValue=logic:LoadBootstrapStoragePayloads({batch=logic:NewBatch(),
                storage=storage({{KeyInfo={Key='Core'}}},reads)}, {'Core'},{'Core'})
            assert(not missingValue.ok,'returned item with missing Value is corruption, not absence')
            local empty=logic:LoadBootstrapStoragePayloads({batch=logic:NewBatch(),
                storage=storage({},reads)}, {'Core'},{'Core'})
            assert(empty.ok and empty.foundCount==0,'omitted keys remain a genuinely new account')
            local batch=logic:NewBatch()
            local legacy=logic:LoadBootstrapStoragePayloads({batch=batch,storage=storage({},reads),
                legacyStorage=storage({{KeyInfo={Key='Core'},Value=''}},reads)}, {'Core'},{'Core'})
            assert(not legacy.ok and #batch.keys==0,'legacy corruption must also block first-login staging')

            -- A complete bundle owns Resources; stale legacy members cannot invalidate it.
            local descriptor=_PersistenceDomainRegistryLogic.GetDescriptor
            local codec=_PersistencePayloadCodecLogic
            _PersistenceDomainRegistryLogic.GetDescriptor=function()return {maxBytes=1000}end
            _PersistencePayloadCodecLogic={DecodePayload=function(_,raw)return {ok=true,logicalJson=raw}end}
            local bundle='{"schemaVersion":1,"storageCodec":"ACCOUNT_BUNDLE_1","anchor":"PlayerCore",'
                ..'"domains":{"PlayerCore":{"schemaVersion":2,"gold":77},"Resources":{"schemaVersion":1,"gold":123}}}'
            local retained=logic:LoadBootstrapStoragePayloads({batch=logic:NewBatch(),
                storage=storage({{KeyInfo={Key='PlayerCore'},Value=bundle},
                    {KeyInfo={Key='Resources'},Value=''}},reads)}, {'PlayerCore','Resources'},{'PlayerCore','Resources'})
            assert(retained.ok and retained.foundCount==2)
            assert(_HttpService:JSONDecode(retained.payloads.Resources).gold==123)
            _PersistenceDomainRegistryLogic.GetDescriptor=descriptor
            _PersistencePayloadCodecLogic=codec
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
