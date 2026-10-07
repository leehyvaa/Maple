"""Bulk job reads must retain authority across the final command-result audit await.

Runs authored command/form, bulk read/list, roster capability and bridge methods.
Storage, audit scheduling and entities are synthetic ports; no Maker or live DB.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import operator_feature_access_regression as fixture_module


class BulkResponseBoundaryTests(unittest.TestCase):
    def setUp(self):
        fixture = fixture_module.OperatorFeatureAccessTests()
        fixture.setUp()
        self.h, self.lua = fixture.h, fixture.lua
        self.h.load_class("OperatorBulkMailLogic")
        self.h.load_class("GameRequestBridgeOperatorLogic", {"ExecuteForm"})
        self.lua.execute(r'''
            bulk = _OperatorBulkMailLogic
            command:RegisterOperatorBulkMailPort(function(tokens, user) return bulk:Execute(user, tokens) end)
            boundary = 'NONE'; reads = 0; writes = 0; auditFailed = false
            _UtilLogic.ElapsedSeconds = 1
            job = {schemaVersion=1, kind='DE_BULK_MAIL_JOB', id='bulk-test-1234', revision=7,
                caseId='SYNTHETIC_PRIVATE_CASE', templateId='synthetic-template', status='READY',
                targets={{userId='SYNTHETIC_PRIVATE_RECIPIENT', deliveryId='synthetic-delivery', status='PENDING'}},
                updatedAtUtcMs=1000}
            jobRaw = _HttpService:JSONEncode(job)
            _SharedStorageLogic = {
                Get=function(_, storage, key)
                    assert(storage=='DE_OPERATOR_BULK_MAIL_V1' and key=='job:'..job.id)
                    reads = reads + 1
                    return {ok=true, value=jobRaw}
                end,
                ReadLiveOpsPages=function(_, storage, tag)
                    assert(storage=='DE_OPERATOR_BULK_MAIL_V1' and tag=='job')
                    reads = reads + 1
                    return {code=0, pages={IsLastPage=true,
                        GetCurrentPageDatas=function() return {{Value=jobRaw, KeyInfo={Key='job:'..job.id}}} end}}
                end,
                CompareAndSwap=function() writes=writes+1; error('read mutated durable job') end,
                WriteLiveOpsRecord=function() writes=writes+1; error('read wrote durable job') end
            }
            _OperatorAuditStorageLogic.Record=function(_, user, action)
                assert(user=='operator')
                table.insert(audits, action)
                if action=='COMMAND_RESULT' then
                    if boundary=='DOWNGRADE' then entries['operator-profile'].roles={READ=true} end
                    if boundary=='REVOKE' then entries['operator-profile'].enabled=false end
                    if boundary=='AUTH_FAILURE' then rosterUnavailable=true end
                    if boundary=='DEPARTURE' then players.operator=nil end
                    if auditFailed then return {ok=false,code='AUDIT_FAILED'} end
                end
                return {ok=true,recordId='synthetic-result-audit'}
            end
            _GameRequestBridgeSupportLogic = {
                AuthorizeMutation=function(_, bridge, user, id)
                    assert(bridge==bulkBridge and user=='operator' and id=='synthetic-bulk-action')
                    return 'OK'
                end,
                DecodeRequestJson=function(_, raw) return _HttpService:JSONDecode(raw) end
            }
            bulkBridge = {
                EncodeJsonSafe=function(_, value) return _HttpService:JSONEncode(value) end,
                SendTrackedResult=function(_, operation, ok, code, locale, raw, version, id, user)
                    assert(operation=='ExecuteOperatorForm' and id=='synthetic-bulk-action' and user=='operator')
                    response={ok=ok,code=code,raw=raw,result=_HttpService:JSONDecode(raw)}
                end
            }
            function resetAuthority()
                entries['operator-profile']={enabled=true,roles={OPERATIONS=true}}
                players.operator={PlayerComponent={ProfileCode='operator-profile'}}
                rosterUnavailable=false; audits={}; response=nil
            end
            function query(verb)
                local raw = _HttpService:JSONEncode({actionId='opsbulk',
                    fields={verb=verb,arg1=verb=='status' and job.id or ''}})
                _GameRequestBridgeOperatorLogic:ExecuteForm(bulkBridge,'operator',raw,'synthetic-bulk-action')
                assert(writes==0 and jobRaw==_HttpService:JSONEncode(job))
                return response
            end
        ''')

    def test_revocation_downgrade_auth_failure_or_departure_after_audit_hides_job_reads(self):
        self.lua.execute(r'''
            for _, cause in ipairs({'DOWNGRADE','REVOKE','AUTH_FAILURE','DEPARTURE'}) do
                for _, verb in ipairs({'status','list'}) do
                    resetAuthority(); boundary=cause
                    local response=query(verb)
                    assert(not response.ok and response.code=='CAPABILITY_FORBIDDEN',
                        'bulk job read escaped final authority boundary: '..cause..' '..verb)
                    assert(response.result.report==nil)
                    assert(not string.find(response.raw,'SYNTHETIC_PRIVATE_',1,true))
                    assert(response.result.auditId=='synthetic-result-audit' and response.result.auditState=='COMMITTED')
                    assert(#audits==2 and audits[2]=='COMMAND_RESULT')
                end
            end
            assert(reads==8 and writes==0)
        ''')

    def test_current_mail_authority_preserves_old_job_status_list_and_audit_pending(self):
        self.lua.execute(r'''
            for _, failAudit in ipairs({false,true}) do
                resetAuthority(); boundary='NONE'; auditFailed=failAudit
                local status=query('status')
                assert(status.ok and status.code=='OK' and status.result.report.revision==7)
                assert(status.result.report.targets[1].userId=='SYNTHETIC_PRIVATE_RECIPIENT')
                assert(status.result.auditState==(failAudit and 'PENDING' or 'COMMITTED'))
                local list=query('list')
                assert(list.ok and #list.result.report.rows==1 and list.result.report.cursor=='')
                assert(list.result.report.rows[1].caseId=='SYNTHETIC_PRIVATE_CASE')
                assert(list.result.auditState==(failAudit and 'PENDING' or 'COMMITTED'))
            end
            assert(reads==4 and writes==0)
        ''')

    def test_committed_mutation_outcome_is_not_reported_as_failed_after_revocation(self):
        self.lua.execute(r'''
            resetAuthority(); boundary='DOWNGRADE'
            local result=command:Finish('operator',{keyword='opsbulk',handlerId='OPS_BULK_MAIL'},
                {'opsbulk','step',job.id}, {ok=true,code='QUEUED',report={id=job.id,status='READY'}})
            assert(result.ok and result.code=='QUEUED' and result.auditState=='COMMITTED')
            assert(reads==0 and writes==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
