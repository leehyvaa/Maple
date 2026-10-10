"""One supported operation envelope must govern reads, creates and transitions.

Copies released v1 operation records and rejects future/misbound envelopes using
authored storage methods and JSON-safe serialization with fake native/shared IO.
No Maker, live DB, real user account or schema migration is performed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorJobEnvelopeBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('OperatorOperationStorageLogic')
        self.h.lua.execute(r'''
            storage=_OperatorOperationStorageLogic
            _OperatorAccountFieldCatalogLogic={OperationStorageName=function() return 'DE_OPERATOR_OPERATIONS_V1' end}
            DataStorageKeyInfo=function(key,version,tag) return {Key=key,Tag=tag} end
            id='job-copy-1234';key=storage:JobKey(id)
            values={};writes,swaps=0,0
            _SharedStorageLogic={
                Get=function(_,name,readKey)
                    assert(name=='DE_OPERATOR_OPERATIONS_V1')
                    return {ok=true,value=values[readKey] or '',stale=false}
                end,
                CompareAndSwap=function(_,name,writeKey,expected,newRaw)
                    assert(name=='DE_OPERATOR_OPERATIONS_V1');swaps=swaps+1
                    if (values[writeKey] or '')~=expected then return {ok=false,conflict=true} end
                    values[writeKey]=newRaw;return {ok=true}
                end
            }
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_OPERATOR_OPERATIONS_V1')
                return {SetByInfoAndWait=function(_,info,raw) writes=writes+1;values[info.Key]=raw;return 0 end}
            end}
            function job()
                return {kind='DE_OPERATOR_OPERATION',schemaVersion=1,id=id,action='RECLAIM_ASSETS',state='READY',
                    targetProfileCode='profile-copy',actorUserId='actor',revision=1,
                    plan={assets={{kind='GOLD',quantity='10'}},resetEpoch=2},
                    extension={receipt='retained-receipt',enabled=false},pendingRewards={'retained-reward'}}
            end
            function invalid(cause)
                local body=job()
                if cause=='FUTURE' then body.schemaVersion=2 end
                if cause=='VERSION_MISSING' then body.schemaVersion=nil end
                if cause=='KIND' then body.kind='DE_OTHER' end
                if cause=='ID' then body.id='other-job-1234' end
                return body
            end
        ''')

    def test_future_or_misbound_stored_job_is_not_read_as_a_supported_operation(self):
        self.h.lua.execute(r'''
            for _,cause in ipairs({'FUTURE','VERSION_MISSING','KIND','ID'}) do
                local raw=_HttpService:JSONEncode(invalid(cause));values[key]=raw
                local loaded=storage:Read(key)
                assert(not loaded.ok and loaded.code=='RECORD_INVALID','unsupported job was accepted')
                assert(values[key]==raw and writes==0 and swaps==0)
            end
        ''')

    def test_unsupported_new_job_never_reaches_native_creation(self):
        self.h.lua.execute(r'''
            for _,cause in ipairs({'FUTURE','VERSION_MISSING','KIND','ID'}) do
                values[key]=nil
                local result=storage:WriteNew(key,'op',invalid(cause))
                assert(not result.ok and result.code=='RECORD_INVALID','unsupported job entered storage')
                assert(values[key]==nil and writes==0 and swaps==0)
            end
        ''')

    def test_unsupported_transition_preserves_released_original_without_cas(self):
        self.h.lua.execute(r'''
            local original=_HttpService:JSONEncode(job());values[key]=original
            for _,cause in ipairs({'FUTURE','VERSION_MISSING','KIND','ID'}) do
                local result=storage:Transition(key,original,invalid(cause))
                assert(not result.ok and result.code=='RECORD_INVALID','unsupported transition changed a released job')
                assert(values[key]==original and writes==0 and swaps==0)
            end
        ''')

    def test_v1_read_transition_reload_and_duplicate_create_preserve_ids_refs_and_extensions(self):
        self.h.lua.execute(r'''
            local body=job()
            assert(storage:WriteNew(key,'op',body).ok and writes==1)
            local loaded=storage:Read(key);local firstRaw=loaded.raw
            assert(loaded.ok and loaded.data.schemaVersion==1 and loaded.data.id==id)
            assert(storage:WriteNew(key,'op',body).ok and writes==1 and values[key]==firstRaw)
            loaded.data.state='EXECUTION_RESERVED';loaded.data.revision=2
            assert(storage:Transition(key,firstRaw,loaded.data).ok and swaps==1)
            local reloaded=storage:Read(key)
            assert(reloaded.data.id==id and reloaded.data.state=='EXECUTION_RESERVED' and reloaded.data.revision==2)
            assert(reloaded.data.extension.enabled==false and reloaded.data.extension.receipt=='retained-receipt')
            assert(reloaded.data.pendingRewards[1]=='retained-reward' and reloaded.data.plan.resetEpoch==2)
        ''')

    def test_other_namespace_documents_keep_their_existing_owning_codec_contract(self):
        self.h.lua.execute(r'''
            local mailKey=storage:MailKey(id)
            local payload={kind='DE_OPERATOR_MAIL_PAYLOAD',schemaVersion=1,operationId=id,attachmentJson='{}',
                targetProfileCode='profile-copy',extension={enabled=false}}
            assert(storage:WriteNew(mailKey,'opmail',payload).ok)
            local loaded=storage:Read(mailKey)
            assert(loaded.ok and loaded.data.operationId==id and loaded.data.extension.enabled==false)
            assert(loaded.data.id==nil,'job id must not be inserted into a different document type')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
