"""Preserve released operator inbox bodies across linking, pruning and fresh reload.

Uses authored storage/JSON-safe writer methods with synthetic shared/native ports.
The stored v1 envelopes and omitted empty branch match the current production writer.
No Maker, real user data or live shared storage is accessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorInboxPreservationTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('OperatorOperationStorageLogic')
        self.h.lua.execute(r'''
            storage = _OperatorOperationStorageLogic
            _OperatorAccountFieldCatalogLogic = {OperationStorageName=function() return 'DE_OPERATOR_OPERATIONS_V1' end}
            storage.PolicyRules = {OPS_INBOX_MAX=32}
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000 end}
            _SharedStoragePolicyCatalogLogic = {WaitBeforeCasRetry=function() end}
            DataStorageKeyInfo = function(key, version, tag) return {Key=key,Tag=tag} end
            writes, swaps, elections, failRead = 0, 0, 0, false
            saved = {}
            _SharedStorageLogic = {}
            _SharedStorageLogic.Get = function(_, name, key)
                assert(name=='DE_OPERATOR_OPERATIONS_V1')
                if failRead then return {ok=false,code='STORAGE_READ_FAILED'} end
                return {ok=true,value=saved[key] or '',stale=false}
            end
            _SharedStorageLogic.CompareAndSwap = function(_, name, key, old, new)
                assert(name=='DE_OPERATOR_OPERATIONS_V1')
                swaps=swaps+1
                if (saved[key] or '') ~= old then return {ok=false,conflict=true} end
                saved[key]=new
                return {ok=true}
            end
            _DataStorageService = {
                GetGlobalDataStorage=function(_, name)
                    assert(name=='DE_OPERATOR_OPERATIONS_V1')
                    return {SetByInfoAndWait=function(_, info, raw)
                        writes=writes+1; saved[info.Key]=raw; return 0
                    end}
                end,
                GetSortableDataStorage=function()
                    return {IncreaseAndWait=function() elections=elections+1; return 0,1 end}
                end
            }
            profile, inboxKey = 'review-inbox', storage:InboxKey('review-inbox')
            function baseInbox()
                return {kind='DE_OPERATOR_INBOX',schemaVersion=1,profileCode=profile,
                    operationIds={'retained-op'},extension={receipt='retained-receipt',enabled=false}}
            end
            function terminal(id)
                saved[storage:JobKey(id)] = _HttpService:JSONEncode({kind='DE_OPERATOR_OPERATION',schemaVersion=1,
                    id=id,targetProfileCode=profile,state='CANCELED'})
            end
            function checkRejected(raw)
                saved[inboxKey]=raw; terminal('retained-op')
                writes,swaps,elections=0,0,0
                local linked=storage:LinkInbox(profile,'new-op')
                assert(not linked.ok and linked.code=='RECORD_INVALID','invalid inbox was accepted for linking')
                local unlinked=storage:UnlinkInbox(profile,'retained-op')
                assert(not unlinked.ok and unlinked.code=='RECORD_INVALID','invalid inbox was acknowledged or pruned')
                local initialized=storage:InitializeInbox(profile)
                assert(not initialized.ok and initialized.code=='RECORD_INVALID','invalid inbox was treated as a seed')
                assert(saved[inboxKey]==raw and writes==0 and swaps==0 and elections==0,
                    'rejected record must remain byte-for-byte intact')
            end
        ''')

    def test_unknown_version_kind_owner_or_list_shape_blocks_every_inbox_write(self):
        self.h.lua.execute(r'''
            for _, corruption in ipairs({'FUTURE','VERSION_MISSING','KIND','PROFILE','SCALAR','OBJECT','ENTRY','EMPTY_ID'}) do
                local body=baseInbox()
                if corruption=='FUTURE' then body.schemaVersion=2 end
                if corruption=='VERSION_MISSING' then body.schemaVersion=nil end
                if corruption=='KIND' then body.kind='OTHER' end
                if corruption=='PROFILE' then body.profileCode='another-profile' end
                if corruption=='SCALAR' then body.operationIds='retained-op' end
                if corruption=='OBJECT' then body.operationIds={hidden='retained-op'} end
                if corruption=='ENTRY' then body.operationIds={'retained-op',17} end
                if corruption=='EMPTY_ID' then body.operationIds={'retained-op',''} end
                checkRejected(_HttpService:JSONEncode(body))
            end
            checkRejected('{invalid-json')
        ''')

    def test_released_v1_link_prune_reload_preserves_other_refs_and_extension_fields(self):
        self.h.lua.execute(r'''
            saved[inboxKey]=_HttpService:JSONEncode(baseInbox())
            assert(storage:LinkInbox(profile,'new-op').ok)
            local loaded=storage:Read(inboxKey)
            assert(loaded.ok and loaded.data.schemaVersion==1)
            assert(#loaded.data.operationIds==2 and loaded.data.operationIds[1]=='retained-op')
            assert(loaded.data.operationIds[2]=='new-op' and loaded.data.extension.receipt=='retained-receipt')
            assert(loaded.data.extension.enabled==false)
            local linkedRaw=saved[inboxKey]
            assert(storage:LinkInbox(profile,'new-op').ok and saved[inboxKey]==linkedRaw and swaps==1)
            terminal('retained-op')
            assert(storage:UnlinkInbox(profile,'retained-op').ok)
            local reloaded=storage:Read(inboxKey)
            assert(#reloaded.data.operationIds==1 and reloaded.data.operationIds[1]=='new-op')
            assert(reloaded.data.extension.receipt=='retained-receipt' and reloaded.data.extension.enabled==false)
            assert(saved[storage:JobKey('retained-op')]~=nil,'terminal job body is retained')
            assert(writes==0 and elections==0 and swaps==2)
        ''')

    def test_existing_seed_with_omitted_empty_branch_and_missing_document_remain_compatible(self):
        self.h.lua.execute(r'''
            local seed=baseInbox(); seed.operationIds=nil
            saved[inboxKey]=_HttpService:JSONEncode(seed)
            assert(storage:LinkInbox(profile,'seed-op').ok)
            local loaded=storage:Read(inboxKey)
            assert(#loaded.data.operationIds==1 and loaded.data.operationIds[1]=='seed-op')
            assert(loaded.data.extension.receipt=='retained-receipt')
            saved[inboxKey]=nil; writes,swaps,elections=0,0,0
            assert(storage:LinkInbox(profile,'first-op').ok)
            local created=storage:Read(inboxKey)
            assert(created.data.schemaVersion==1 and created.data.kind=='DE_OPERATOR_INBOX')
            assert(created.data.profileCode==profile and created.data.operationIds[1]=='first-op')
            assert(writes==1 and elections==1 and swaps==1)
        ''')

    def test_failed_read_keeps_stored_refs_and_blocks_seed_or_rewrite(self):
        self.h.lua.execute(r'''
            saved[inboxKey]=_HttpService:JSONEncode(baseInbox()); terminal('retained-op')
            local original=saved[inboxKey]; failRead=true
            assert(not storage:LinkInbox(profile,'new-op').ok)
            assert(not storage:UnlinkInbox(profile,'retained-op').ok)
            assert(not storage:InitializeInbox(profile).ok)
            assert(saved[inboxKey]==original and swaps==0 and writes==0 and elections==0)
        ''')

    def test_cas_retry_revalidates_the_changed_document_before_any_rewrite(self):
        self.h.lua.execute(r'''
            saved[inboxKey]=_HttpService:JSONEncode(baseInbox())
            local newer=baseInbox(); newer.schemaVersion=2
            newer.operationIds={'retained-op','future-op'}
            local newerRaw=_HttpService:JSONEncode(newer)
            _SharedStorageLogic.CompareAndSwap=function(_, name, key, old, new)
                assert(key==inboxKey and swaps==0)
                swaps=swaps+1
                saved[key]=newerRaw
                return {ok=false,conflict=true}
            end
            local result=storage:LinkInbox(profile,'new-op')
            assert(not result.ok and result.code=='RECORD_INVALID')
            assert(saved[inboxKey]==newerRaw and swaps==1 and writes==0 and elections==0)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
