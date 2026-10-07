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

    def test_committed_create_retains_write_ack_after_storage_revocation_without_case_contents(self):
        self.lua.execute("""
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _SharedStorageLogic.WriteLiveOpsRecord=function(_,name,key,tag,raw)
                assert(name=='DE_OPERATOR_CASES_V1' and tag=='case')
                caseWrites=caseWrites+1; createdRaw=raw
                entries['operator-profile'].enabled=false
                return 0
            end
            local result=_OperatorCaseManagementLogic:Execute('operator',{'opscase','create','INCIDENT','reference','Title'})
            assert(result.ok and result.code=='OK','committed create was reported as forbidden')
            assert(result.report.id~=nil and result.report.record==nil and result.report.title==nil,
                'write acknowledgement must retain audit identity without case contents')
            assert(caseWrites==1 and _HttpService:JSONDecode(createdRaw).status=='OPEN')
        """)

    def test_committed_update_retains_cas_ack_and_reloaded_history_after_revocation(self):
        self.lua.execute("""
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _SharedStorageLogic.CompareAndSwap=function(_,name,key,old,new)
                assert(name=='DE_OPERATOR_CASES_V1' and key=='case:'..record.id and old==caseRaw)
                caseWrites=caseWrites+1; caseRaw=new
                entries['operator-profile'].enabled=false
                return {ok=true,code='OK'}
            end
            local result=_OperatorCaseManagementLogic:Execute('operator',{'opscase','update',record.id,'1','note','Evidence checked'})
            assert(result.ok and result.code=='OK','committed update was reported as forbidden')
            assert(result.report.id==record.id and result.report.revision==2 and result.report.status=='OPEN')
            assert(result.report.record==nil and result.report.title==nil and result.report.reference==nil)
            local reloaded=_HttpService:JSONDecode(caseRaw)
            assert(caseWrites==1 and reloaded.revision==2 and reloaded.note=='Evidence checked')
            assert(#reloaded.history==1 and reloaded.history[1].previous=='' and reloaded.omittedHistory==0)
            assert(reloaded.id==record.id and reloaded.title==record.title and reloaded.reference==record.reference)
        """)

    def test_unconfirmed_mutation_keeps_native_outcome_after_revocation(self):
        self.lua.execute("""
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            local original=caseRaw
            _SharedStorageLogic.CompareAndSwap=function()
                caseWrites=caseWrites+1; entries['operator-profile'].enabled=false
                return {ok=false,code='STORAGE_WRITE_UNCONFIRMED',uncertain=true}
            end
            local result=_OperatorCaseManagementLogic:Execute('operator',{'opscase','update',record.id,'1','note','Evidence checked'})
            assert(not result.ok and result.code=='STORAGE_WRITE_UNCONFIRMED','native uncertainty was replaced by an authorization verdict')
            assert(result.report.id==record.id and result.report.record==nil and result.report.title==nil)
            assert(caseWrites==1 and caseRaw==original)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
