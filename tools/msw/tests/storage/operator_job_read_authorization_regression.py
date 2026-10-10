"""Authored operation reads retain actor-ledger authority across the storage boundary.

The shared record and authorization changes are synthetic ports; no Maker/live DB.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorJobReadTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorAccountFieldCatalogLogic')
        self.h.load_class('OperatorOperationStorageLogic', {'Name', 'JobKey', 'Read'})
        self.h.load_class('OperatorOperationLogic', {'GetOperation', 'ResolveAuditRead'})
        self.h.lua.execute(r'''
            user, operationId = 'operator-user', 'job-review-1234'
            capability = {OPERATOR_AUDIT_SELF_READ=true,OPERATOR_AUDIT_ALL_READ=true}
            authFailed = false; readHook = nil; readCount=0
            job={kind='DE_OPERATOR_OPERATION',schemaVersion=1,id=operationId,
                actorUserId=user,actorProfileCode='operator-profile',targetProfileCode='SYNTHETIC_PRIVATE_TARGET',
                action='RECLAIM_ASSETS',state='COMPLETED',auditState='RESULT_COMMITTED',revision=3,
                receipt='retained-receipt'}
            jobRaw=_HttpService:JSONEncode(job)
            _OperatorAuthorizationLogic = {
                HasCapability=function(_, forUser, cap)
                    assert(forUser==user)
                    return not authFailed and (capability.ALL==true or capability[cap]==true)
                end,
                ResolveCapability=function(_, forUser, cap)
                    assert(forUser==user and cap=='')
                    if authFailed then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
                    return {ok=true,code='OK',entry={capabilities=capability}}
                end
            }
            _SharedStorageLogic = {
                Get=function(_, name, key)
                    assert(name=='DE_OPERATOR_OPERATIONS_V1' and key=='op:'..operationId)
                    readCount=readCount+1
                    if readHook~=nil then readHook() end
                    return {ok=true,value=jobRaw,stale=false}
                end,
                CompareAndSwap=function() error('read wrote job') end
            }
            _DataStorageService = {GetGlobalDataStorage=function() error('read used native write') end}
            function readJob() return _OperatorOperationLogic:GetOperation(user,operationId) end
            function deny(result, expected)
                assert(not result.ok and result.code==expected)
                assert(result.operation==nil and result.targetProfileCode==nil)
                assert(jobRaw==_HttpService:JSONEncode(job),'stored v1 outcome must remain intact')
            end
        ''')

    def test_own_job_revocation_or_authority_failure_after_read_hides_projection(self):
        self.h.lua.execute(r'''
            for _, cause in ipairs({'REVOKE','UNAVAILABLE'}) do
                capability={OPERATOR_AUDIT_SELF_READ=true}; authFailed=false
                readHook=function()
                    if cause=='REVOKE' then capability={} else authFailed=true end
                end
                deny(readJob(),cause=='REVOKE' and 'OPERATOR_FORBIDDEN' or 'OPERATOR_AUTH_UNAVAILABLE')
            end
            assert(readCount==2)
        ''')

    def test_other_actor_all_to_self_downgrade_does_not_return_the_job(self):
        self.h.lua.execute(r'''
            job.actorUserId='another-operator'; jobRaw=_HttpService:JSONEncode(job)
            capability={OPERATOR_AUDIT_ALL_READ=true}
            readHook=function() capability={OPERATOR_AUDIT_SELF_READ=true} end
            deny(readJob(),'OPERATOR_FORBIDDEN')
            assert(readCount==1)
        ''')

    def test_current_self_all_or_legacy_all_access_preserves_projection(self):
        self.h.lua.execute(r'''
            for _, cap in ipairs({'OPERATOR_AUDIT_SELF_READ','OPERATOR_AUDIT_ALL_READ','ALL'}) do
                capability={[cap]=true}
                local result=readJob()
                assert(result.ok and result.operation.id==operationId)
                assert(result.operation.state=='COMPLETED' and result.operation.auditState=='RESULT_COMMITTED')
                assert(result.operation.targetProfileCode=='SYNTHETIC_PRIVATE_TARGET')
            end
            capability={OPERATOR_AUDIT_ALL_READ=true}
            readHook=function() capability={OPERATOR_AUDIT_SELF_READ=true} end
            assert(readJob().ok,'all-to-self downgrade preserves access to this actor own job')
            assert(readCount==4 and jobRaw==_HttpService:JSONEncode(job))
        ''')

    def test_initial_denial_never_reads_storage(self):
        self.h.lua.execute(r'''
            capability={}; deny(readJob(),'OPERATOR_FORBIDDEN')
            assert(readCount==0)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
