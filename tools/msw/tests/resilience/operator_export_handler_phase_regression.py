"""Actual export RPC, authored queue/account boundary and export authorization.

Reuses synthetic roster/account read ports from the existing authorization suite.
All native writes and UnitOfWork entry are poisoned. These two read endpoints
have no economic commit phase; this does not cover console export/audit writers.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.storage import operator_export_authorization_regression as export_fixture


class OperatorExportHandlerPhases(unittest.TestCase):
    def setUp(self):
        # Fixture composition only, not inheritance of unexecuted test claims.
        export_fixture.OperatorExportAuthorizationTests.setUp(self)
        self.h.load_class('PlayerSaveCoordinatorComponent', {
            'RunAccountOperation', 'CaptureRequestState', 'RestoreFailedRequest',
            'GetBlockedDomains', 'NoteRequestException', 'RecordRequestCompletion'})
        self.lua.execute('''
            function no_write()error('READ_ENDPOINT_REACHED_WRITE')end
            _DataStorageService=setmetatable({},{__index=no_write})
            _PersistenceUnitOfWorkLogic=setmetatable({},{__index=no_write})
            _ResiliencePolicyLogic.IsEnabled=function()return guardEnabled end
            guardEnabled=true;blockedCalls=0;captures={};reports={};completions={};emergency={};responses={}
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(reports,event)end,
                RecordCounter=function()end,ObserveResponse=function()end}
            independent={PayloadJson='{"olderDirty":17}',RestorePayload=function(self,raw)self.PayloadJson=raw end}
            local priorDescriptor=_PersistenceDomainRegistryLogic.GetDescriptor
            _PersistenceDomainRegistryLogic.GetDescriptor=function(self,key)
                if key=='Evidence'then return {componentType='script.ExportEvidenceComponent'}end
                return priorDescriptor(self,key)
            end
            manager={_T={},RequestReady=true,LoadComplete=true,LoadSucceeded=true,
                CapturePersistenceFailure=function(_,reason,origin)table.insert(captures,{reason=reason,origin=origin})end,
                BlockUnsafeSaves=function()blockedCalls=blockedCalls+1 end}
            owner=users.admin
            coordinator=setmetatable({Entity=owner,_T={},Closing=false,OperationInProgress=false,WriteInProgress=false,
                DomainGenerations={Evidence=7},SavedDomainGenerations={Evidence=3},
                GetStorageKeys=function()return {'Evidence'}end},{__index=_PlayerSaveCoordinatorComponent})
            local previous=owner.GetComponent
            owner.GetComponent=function(entity,kind)
                if kind=='script.PlayerDBManagerComponent'then return manager end
                if kind=='script.PlayerSaveCoordinatorComponent'then return coordinator end
                if kind=='script.ExportEvidenceComponent'then return independent end
                return previous(entity,kind)
            end
            bridge.Entity=owner;bridge._T={};senderUserId='admin'
            bridge.FinalizeObservedResult=function(_,value)table.insert(completions,value)end
            bridge.ReceiveVersionedResult=function(_,op,ok,code,message,raw,version,id)
                table.insert(emergency,{operation=op,code=code,id=id})end
            local send=bridge.SendTrackedResult
            bridge.SendTrackedResult=function(self,action,ok,code,message,payload,version,id,user)
                if responseFault=='THROW'then error('synthetic response boundary')end
                if responseDelay then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+responseDelay end
                if responseFault=='DROP'then return end
                table.insert(responses,{operation=action,ok=ok,code=code,id=id,user=user})
                return send(self,action,ok,code,message,payload)
            end
            local read=_SharedStorageLogic.ReadAccountInspectionKeys
            _SharedStorageLogic.ReadAccountInspectionKeys=function(...)
                if readFault then error('synthetic account read boundary')end
                if readDelay then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+readDelay end
                return read(...)
            end
            function invoke_begin(candidate,id)
                _GameRequestBridgeFeatureLogic:RequestBeginOperatorAccountExport(candidate,
                    '{"targetProfileCode":"synthetic-other-account"}',id or 'export-request-0001')
            end
            function invoke_part(exportId,id)
                _GameRequestBridgeFeatureLogic:RequestGetOperatorAccountExportPart(bridge,
                    _HttpService:JSONEncode({exportId=exportId,page=1}),id or 'export-part-0001')
            end
            function assert_clean()
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues or {})==nil)
                assert(bridge._T.activeOperation=='' and bridge._T.authorizedRequestId=='')
                assert(independent.PayloadJson=='{"olderDirty":17}')
                assert(coordinator.DomainGenerations.Evidence==7 and coordinator.SavedDomainGenerations.Evidence==3)
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
                assert(next(coordinator:GetBlockedDomains())==nil)
            end
        ''')

    def test_actual_two_read_rpcs_execute_with_zero_write_and_both_flag_states(self):
        self.lua.execute('''
            for _,enabled in ipairs({false,true})do
                guardEnabled=enabled
                invoke_begin(bridge)
                assert(reply.ok,reply.code)
                local part=_HttpService:JSONDecode(reply.payload).report
                local before=accountReads
                invoke_part(part.exportId)
                assert(reply.ok and _HttpService:JSONDecode(reply.payload).report.data==part.data)
                assert(accountReads==before,'cached part unexpectedly reread account storage')
                assert(completions[#completions] and completions[#completions-1])
                assert_clean()
            end
            assert(accountReads==2 and #reports==0 and blockedCalls==0)
        ''')

    def test_foreign_invalid_and_revoked_requests_never_reach_account_read(self):
        self.lua.execute('''
            senderUserId='ordinary';invoke_begin(bridge)
            senderUserId='admin';invoke_begin(nil);invoke_begin({Entity=owner,_T={}})
            invoke_begin(bridge,string.rep('x',16385))
            assert(accountReads==0 and #responses==0)
            roster.entries.admin.enabled=false
            invoke_begin(bridge);invoke_part('guessed-export')
            assert(accountReads==0 and #responses==2)
            for _,response in ipairs(responses)do assert(not response.ok and response.code=='CAPABILITY_FORBIDDEN')end
            assert_clean()
        ''')

    def test_read_and_response_exceptions_release_queue_without_losing_older_progress(self):
        self.lua.execute('''
            readFault=true;invoke_begin(bridge)
            assert(completions[#completions]==false and #reports==1 and #emergency==1)
            assert(emergency[1].code=='OPERATOR_RESULT_UNCONFIRMED')
            assert(accountReads==0 and blockedCalls==0);assert_clean()
            readFault=false;responseFault='THROW';invoke_begin(bridge)
            assert(completions[#completions]==false and #reports==2 and #emergency==2)
            assert(accountReads==1 and blockedCalls==0);assert_clean()
            responseFault=nil;invoke_begin(bridge)
            assert(reply.ok)
            local part=_HttpService:JSONDecode(reply.payload).report
            responseFault='THROW';invoke_part(part.exportId)
            assert(completions[#completions]==false and #reports==3 and #emergency==3)
            assert(accountReads==2 and blockedCalls==0);assert_clean()
            responseFault=nil
            _OperatorRosterStorageLogic.LoadDocument=function()error('synthetic roster read boundary')end
            invoke_part(part.exportId)
            assert(completions[#completions]==false and #reports==4 and #emergency==4)
            assert(accountReads==2 and blockedCalls==0);assert_clean()
            for _,event in ipairs(reports)do assert(event.eventType=='REQUEST_EXCEPTION')end
        ''')

    def test_lost_and_delayed_reply_does_not_retry_or_publish_false_economic_confirmation(self):
        self.lua.execute('''
            responseFault='DROP';invoke_begin(bridge)
            assert(accountReads==1 and #responses==0 and completions[#completions]==true)
            assert(_OperatorDataExplorerLogic.Sessions.admin~=nil);assert_clean()
            responseFault=nil
            for _,delay in ipairs({3,10,30})do
                readDelay=delay;responseDelay=delay
                local before=accountReads
                invoke_begin(bridge)
                local part=_HttpService:JSONDecode(reply.payload).report
                invoke_part(part.exportId)
                assert(accountReads==before+1 and completions[#completions]==true)
                assert_clean()
            end
            assert(#reports==0 and #emergency==0 and blockedCalls==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
