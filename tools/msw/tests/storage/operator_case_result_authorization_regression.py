"""Actual case reads across the final audit await; all external ports are synthetic."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import operator_feature_access_regression as fixture_module


class CaseResponseBoundaryTests(unittest.TestCase):
    def setUp(self):
        fixture = fixture_module.OperatorFeatureAccessTests()
        fixture.setUp()
        self.h, self.lua = fixture.h, fixture.lua
        self.h.load_class("OperatorCaseManagementLogic")
        self.h.load_class("GameRequestBridgeOperatorLogic", {"ExecuteForm"})
        self.lua.execute("""
            caseReads=0; caseWrites=0; boundary='NONE'; lastResponse=nil
            _UtilLogic.ElapsedSeconds=1
            record={schemaVersion=1,id='case-test-1234',kind='INQUIRY',
                title='SYNTHETIC_PRIVATE_CASE',reference='synthetic-ticket',
                history={},omittedHistory=0,revision=1,status='OPEN'}
            caseRaw=_HttpService:JSONEncode(record)
            _HttpService.PostAndWait=function()error('network forbidden')end
            _DataStorageService={GetGlobalDataStorage=function()error('native storage forbidden')end,
                GetUserDataStorage=function()error('native storage forbidden')end}
            _SharedStorageLogic={
                Get=function(_,name,key)
                    assert(name=='DE_OPERATOR_CASES_V1' and key=='case:case-test-1234')
                    caseReads=caseReads+1
                    if boundary=='READ_REVOKE' then entries['operator-profile'].enabled=false end
                    return {ok=true,value=caseRaw}
                end,
                ReadLiveOpsPages=function(_,name,tag)
                    assert(name=='DE_OPERATOR_CASES_V1' and tag=='case')
                    caseReads=caseReads+1
                    return {code=0,pages={IsLastPage=true,
                        GetCurrentPageDatas=function()return {{Value=caseRaw}}end}}
                end,
                WriteLiveOpsRecord=function()caseWrites=caseWrites+1;error('unexpected case write')end,
                CompareAndSwap=function()caseWrites=caseWrites+1;error('unexpected case write')end
            }
            _OperatorAuditStorageLogic.Record=function(_,user,action)
                assert(user=='operator')
                table.insert(audits,action)
                if action=='COMMAND_RESULT' then
                    if boundary=='RESULT_REVOKE' then entries['operator-profile'].enabled=false end
                    if boundary=='RESULT_READ_FAILURE' then rosterUnavailable=true end
                    if boundary=='RESULT_AUDIT_FAILURE' then return {ok=false,code='AUDIT_FAILED'} end
                end
                return {ok=true,recordId='synthetic-audit'}
            end
            _GameRequestBridgeSupportLogic={
                AuthorizeMutation=function(_,bridge,user,id)
                    assert(bridge==caseBridge and user=='operator' and id=='synthetic-action')
                    return 'OK'
                end,
                DecodeRequestJson=function(_,raw)return _HttpService:JSONDecode(raw)end
            }
            caseBridge={
                EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end,
                SendTrackedResult=function(_,operation,ok,code,locale,raw,version,id,user)
                    assert(operation=='ExecuteOperatorForm' and id=='synthetic-action' and user=='operator')
                    lastResponse={ok=ok,code=code,raw=raw,result=_HttpService:JSONDecode(raw)}
                end
            }
            function readCase(verb)
                local raw=_HttpService:JSONEncode({actionId='opscase',
                    fields={verb=verb,arg1=verb=='read' and record.id or ''}})
                _GameRequestBridgeOperatorLogic:ExecuteForm(caseBridge,'operator',raw,'synthetic-action')
                assert(caseWrites==0)
                return lastResponse
            end
            function assertDenied(response)
                assert(not response.ok and response.code=='CAPABILITY_FORBIDDEN')
                assert(response.result.report==nil)
                assert(not string.find(response.raw,'SYNTHETIC_PRIVATE_CASE',1,true))
                assert(response.result.auditId=='synthetic-audit' and response.result.auditState=='COMMITTED')
            end
        """)

    def test_read_revoked_during_result_audit_returns_no_case(self):
        self.lua.execute("""
            boundary='RESULT_REVOKE'; assertDenied(readCase('read'))
            assert(caseReads==1 and #audits==2)
        """)

    def test_list_revoked_during_result_audit_returns_no_rows(self):
        self.lua.execute("""
            boundary='RESULT_REVOKE'; assertDenied(readCase('list'))
            assert(caseReads==1 and #audits==2)
        """)

    def test_roster_read_failure_during_result_audit_returns_no_case(self):
        self.lua.execute("""
            boundary='RESULT_READ_FAILURE'; assertDenied(readCase('read'))
            assert(caseReads==1 and #audits==2)
        """)

    def test_authorized_read_and_list_preserve_report_and_audit(self):
        self.lua.execute("""
            local read=readCase('read')
            assert(read.ok and read.code=='OK' and read.result.report.title==record.title)
            assert(read.result.auditState=='COMMITTED')
            local list=readCase('list')
            assert(list.ok and #list.result.report.rows==1)
            assert(list.result.report.rows[1].title==record.title and list.result.report.cursor=='')
            assert(caseReads==2 and #audits==4)
        """)

    def test_existing_storage_await_revocation_guard_is_preserved(self):
        self.lua.execute("""
            boundary='READ_REVOKE'; assertDenied(readCase('read'))
            assert(caseReads==1 and #audits==2)
        """)

    def test_failed_result_audit_keeps_existing_pending_semantics(self):
        self.lua.execute("""
            boundary='RESULT_AUDIT_FAILURE'; local read=readCase('read')
            assert(read.ok and read.code=='OK' and read.result.report.title==record.title)
            assert(read.result.auditState=='PENDING' and read.result.auditId=='')
            assert(caseReads==1 and #audits==2)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
