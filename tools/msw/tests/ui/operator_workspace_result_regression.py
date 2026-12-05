"""Run the authored workspace event handler and event-bus decoder in local Lua.

UI rendering ports are test doubles; this is not Maker compilation or Play.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorWorkspaceResultRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIPresentationEventBusLogic')
        self.h.load_class('UIPresentationBridgeSupportLogic', {'DecodeObject'})
        # c610c927d: the handler also accepts its own unconfirmed command from the authored wait owner.
        self.h.load_class('OperatorCommandWaitLogic')
        view = self.h.load_class('OperatorWorkspaceUILogic', set())
        source = (ROOT / 'RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua').read_text(encoding='utf-8')
        match = re.search(r'^\thandler OnWorkspaceResult\(UIPresentationEvent event\)\s*\n(.*?)^\tend\s*$', source, re.M | re.S)
        self.assertIsNotNone(match)
        view.OnWorkspaceResult = self.h.lua.eval('function(self,event)\n' + match[1] + '\nend')
        self.lua = self.h.lua
        self.lua.execute('''
            view=_OperatorWorkspaceUILogic
            texts={}; commits={}; pages={}; decodeCount=0
            local nativeDecode=_HttpService.JSONDecode
            _HttpService.JSONDecode=function(self,raw)
                decodeCount=decodeCount+1
                return nativeDecode(self,raw)
            end
            view.SetText=function(_,path,value) texts[path]=value end
            view.ProfileCode='profile-1';view.PageId='COMPENSATION_EDIT';view.DraftKind='COMPENSATION'
            view._T.draftTarget='profile-1';view._T.restoreSource='operation-1'
            view.ShowOperationControls=function() end
            view.ShowExportPart=function(_,report) texts.export=report end
            _OperatorWorkspaceViewSupportLogic={SetText=view.SetText,SetEnabled=function() end,
                W=function(_,key) return key end,Reason=function(_,code) return code end}
            view.NavigatePage=function(_,page) table.insert(pages,page) end
            view.ApplyCommit=function(_,payload,ok,code)
                table.insert(commits,{payload=payload,ok=ok,code=code})
            end
            -- Presentation is a port here; request/page ownership executes in operator_request_recovery_regression.py.
            view.ApplyAssetCommit=view.ApplyCommit
            _OperatorOperationPresenterLogic={Describe=function(_,payload,ok,code) return code end,
                RestoreAssets=function() return '' end,MailAttachments=function() return '' end}
            _PresentationCopyCatalogLogic={MailText=function(_,payload,key) return payload[key] or '' end}
            routes={
                PreviewOperatorRestore='restorePreviewRequest', CommitOperatorRestore='restoreActionId',
                PreviewOperatorCompensation='mailRequest', CommitOperatorCompensation='mailActionId',
                ExecuteOperatorForm='formRequest', GetOperatorAuditDetail='auditDetailRequest',
                BeginOperatorAccountExport='exportRequest', GetOperatorOperation='statusRequest'}
            function result(action,id,ok,raw,code)
                view:OnWorkspaceResult({Topic='REQUEST_RESULT',Action=action,PayloadJson=_HttpService:JSONEncode({
                    clientActionId=id,ok=ok,payloadJson=raw,code=code or 'OK'})})
            end
        ''')

    def test_dispatch_failure_is_not_decoded_by_operator_workspace(self):
        self.lua.execute('''
            result('GetDispatchData','dispatch-1',false,'','DATA_NOT_READY')
            assert(decodeCount==0,'unrelated dispatch response was decoded')
            assert(#security_error_logs==0)
            assert(next(texts)==nil and #commits==0 and #pages==0)
        ''')

    def test_unrelated_topic_and_malformed_unrelated_envelope_are_ignored(self):
        self.lua.execute('''
            view:OnWorkspaceResult({Topic='NAVIGATION',Action='GetDispatchData',PayloadJson='broken'})
            view:OnWorkspaceResult({Topic='REQUEST_RESULT',Action='GetDispatchData',PayloadJson='broken'})
            assert(decodeCount==0 and #security_error_logs==0)
        ''')

    def test_missing_empty_and_stale_request_ids_do_not_decode_payload(self):
        self.lua.execute('''
            for action,field in pairs(routes) do
                view._T[field]=nil
                result(action,nil,true,'broken')
                view._T[field]=''
                result(action,'',true,'broken')
                assert(#security_error_logs==0)
                view._T[field]='current-request'
                local before=decodeCount
                result(action,'stale-request',true,'broken')
                assert(decodeCount==before+1,'stale payload decoded')
                assert(view._T[field]=='current-request')
            end
            assert(next(texts)==nil and #commits==0 and #pages==0)
        ''')

    def test_all_owned_success_routes_still_deliver_payload(self):
        self.lua.execute('''
            local raw=_HttpService:JSONEncode({previewId='preview-1',targetProfileCode='profile-1',
                title='reward',message='ready',sourceOperationId='operation-1',notRestored='equipment',
                operationId='operation-1',intent={action='READ'},result={effectState='COMMITTED'},
                report={page=1,total=1},operation={effectState='COMMITTED'}})
            for action,field in pairs(routes) do
                texts={};commits={};pages={}
                view._T[field]='owned-request'
                view.PageId=action=='PreviewOperatorRestore' and 'RESTORE_REVIEW'
                    or action=='PreviewOperatorCompensation' and 'COMPENSATION_EDIT'
                    or action=='BeginOperatorAccountExport' and 'ACCOUNT_EXPORT' or 'OPERATION_RESULT'
                view.DraftKind=action=='PreviewOperatorRestore' and 'RESTORE' or 'COMPENSATION'
                local before=decodeCount
                result(action,'owned-request',true,raw)
                assert(decodeCount==before+2,action)
                assert(next(texts)~=nil or #commits==1,action)
                assert(#security_error_logs==0,action)
            end
            assert(view._T.previewId=='preview-1')
        ''')

    def test_owned_failure_without_body_reports_server_error(self):
        self.lua.execute('''
            view._T.mailRequest='owned-request'
            result('PreviewOperatorCompensation','owned-request',false,'','OPERATOR_FORBIDDEN')
            assert(decodeCount==1 and #security_error_logs==0)
            assert(texts['PageHost/ActionPage/ErrorText']=='OPERATOR_FORBIDDEN')
            assert(view._T.mailRequest=='' and view._T.previewId==nil)
            assert(#pages==0)
        ''')

    def test_owned_failure_with_body_keeps_operation_details(self):
        self.lua.execute('''
            view._T.mailActionId='owned-request';view._T.mailRequestInFlight=true
            result('CommitOperatorCompensation','owned-request',false,
                _HttpService:JSONEncode({operationId='operation-1'}),'QUEUE_FAILED')
            assert(#commits==1 and not commits[1].ok and commits[1].code=='QUEUE_FAILED')
            assert(commits[1].payload.operationId=='operation-1')
            assert(not view._T.mailRequestInFlight and #security_error_logs==0)
        ''')

    def test_malformed_owned_success_still_reports_payload_error(self):
        self.lua.execute('''
            view._T.mailRequest='owned-request'
            result('PreviewOperatorCompensation','owned-request',true,'broken')
            assert(#security_error_logs==1)
            assert(security_error_logs[1]=='DE-UI RESULT_PAYLOAD_INVALID context=PreviewOperatorCompensation')
            assert(view._T.previewId==nil and #pages==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
