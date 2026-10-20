"""Actual engraving controller, nested inheritance and observer handlers; native transport/UI are ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class EngravingRequestWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        for name in ('UIRequestWaitLogic','UIScreenRequestSessionLogic','EngravingRequestRecoveryLogic','MagicEngravingActionControllerLogic'):
            cls.h.load_class(name)
        cls.h.load_class('MagicEngravingUILogic', {'InstallEngravingRecovery','ReleaseEngravingWait','CloseChaosChoicePopup',
          'SyncPendingChaosChoice','OnUpdate','FetchSnapshotAndRefresh'})
        cls.h.load_class('EngravingInheritanceUILogic', {'Confirm','Close'})
        load_authored_handler(cls.h,'MagicEngravingUILogic','OnEngravingRequestResult')
        for name in ('OnObserved','OnWriteConfirmed','OnPresentation'):
            load_authored_handler(cls.h,'EngravingRequestRecoveryLogic',name)

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return type(raw)=='table' and raw or nil end,
            DecodePresentationEnvelope=function(_,topic,op,raw)return raw end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          _ToastPresenterLogic={ShowLocalized=function()end}
          _UIScreenStateLogic={CurrentScreen='MAGIC_ENGRAVING'}
          _UIScreenRequestSessionLogic.OperationsPolicy={UI_REQUEST_TIMEOUT_SECONDS=12}
          calls={};renders=0;enabled=true;serial=0
          _UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          recovery=_EngravingRequestRecoveryLogic;recovery:OnEndPlay()
          bridge={};_UserService={LocalPlayer={GetComponent=function()return bridge end}}
          view=_MagicEngravingUILogic;view.ScreenRoot={Enable=true};view.StatusText={};view.ChaosChoicePopup={Enable=true}
          view.SelectedItemId='blade';view.PendingChaosToken='existing-token';view.GetBridge=function()return bridge end
          view.RequestSession=_UIScreenRequestSessionLogic:Begin()
          view.Snapshot={inventory={dataVersion=3,items={blade={},destination={}}},gold=100,
            skillRules={refineGoldCost=1,protectedRefineGoldCost=2}}
          view.OpenChaosChoicePopup=function(_,token) view.PendingChaosToken=token;view.ChaosChoicePopup.Enable=true end
          view.CloseScrollPicker=function()end;view.CloseActionView=function()end
          view.Refresh=function()renders=renders+1;view:SyncPendingChaosChoice()end
          view.ErrorMessage=function(_,code)return code end
          view:InstallEngravingRecovery()
          _PowerChangeFeedbackLogic={CaptureMutation=function()return 'mutation-'.._UtilLogic:NewGuid()end}
          _PaidRandomConsumablePolicyLogic={BaseId=function(_,id)return id end,Available=function()return 1 end}
          _RandomConsumablePresentationLogic={NotifyBlocked=function()return false end,NotifyFailure=function()return false end}
          _MagicEngravingPresenterLogic={FormatScrollInfo=function(_,id)return {kind=id=='targeted' and 'TARGETED' or 'LEGACY',tier=1,stat='str'}end}
          _GameRequestBridgeCharacterLogic={}
          for _,op in ipairs({'ApplyTargetedEngraving','ApplyMagicEngraving','ApplyEngravingRefine','PrepareChaosEngraving','ResolveChaosEngraving','InheritEngraving'})do
            _GameRequestBridgeCharacterLogic['Request'..op]=function(_,b,...)
              local args={...};table.insert(calls,{op=op,id=args[#args],args=args})
            end
          end
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
            table.insert(calls,{op='ObservedResult',originalOp=op,original=id,id=query})end}
          _GameRequestBridgeSessionLogic={RequestScreenData=function(_,b,kind,id)table.insert(calls,{op='GetEngravingData',kind=kind,id=id})end}
          controller=_MagicEngravingActionControllerLogic
          function start(op)
            if op=='refine' then return controller:ExecuteRefine(bridge,view.Snapshot,'blade',1,false,view.StatusText,view.RequestSession) end
            if op=='resolve' then return controller:ResolveChaosChoice(bridge,view.Snapshot,'fixed-token','APPLY_CANDIDATE',view.StatusText,view.RequestSession) end
            return controller:ExecuteOptionChange(bridge,view.Snapshot,'blade',1,op or 'targeted',view.StatusText,view.RequestSession)
          end
          function reply(op,id,ok,payload,code)
            view:OnEngravingRequestResult({Topic='REQUEST_RESULT',Action=op,
              PayloadJson={clientActionId=id,ok=ok,code=code or 'OK',payloadJson=payload or {}}})
          end
        ''')

    def test_normal_engraving_success_preserves_existing_view_and_adds_no_read(self):
        self.lua.execute('''
          assert(start().handled);local call=calls[1]
          reply(call.op,call.id,true,{inventory={dataVersion=4,items={blade={}}}});waiters:Advance(100)
          assert(#calls==1 and recovery.Intent==nil and view.Snapshot.inventory.dataVersion==4 and renders==1)
        ''')

    def test_chaos_unknown_never_rerolls_and_exact_proof_reads_original_candidate(self):
        self.lua.execute('''
          assert(start('engraving_scroll_chaos').handled);local intent=recovery.Intent
          waiters:Advance(2);assert(not view.ChaosChoicePopup.Enable)
          waiters:Advance(8);waiters:Advance(2);assert(#calls==2 and calls[2].original==intent.requestId)
          recovery:OnObserved({Operation=intent.operation,RequestId=intent.requestId,QueryId=calls[2].id,Known=false,Ok=false})
          assert(not start('engraving_scroll_chaos').handled and #calls==2)
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestPrepareChaosEngraving',StorageOperation='CHAOS_ENGRAVING_PREPARE'})
          waiters:Advance(2);assert(calls[3].op=='GetEngravingData')
          reply(calls[3].op,calls[3].id,true,{inventory={dataVersion=4,items={blade={}},pendingEngravingChoice={token='server-fixed'}}})
          assert(recovery.Intent==nil and view.PendingChaosToken=='server-fixed' and view.ChaosChoicePopup.Enable and #calls==3)
        ''')

    def test_refine_native_proof_replaces_queued_metadata_without_new_cost(self):
        self.lua.execute('''
          assert(start('refine').handled);local intent=recovery.Intent
          reply(intent.operation,intent.requestId,false,nil,'SAVE_FAILED')
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestApplyEngravingRefine',StorageOperation='ENGRAVING_REFINE'})
          waiters:Advance(2);assert(#calls==2 and calls[2].op=='GetEngravingData' and intent.owner.waitReads==1)
          assert(calls[1].args[3]==false and calls[1].args[4]==3)
        ''')

    def test_close_reopen_and_item_change_cannot_replace_original_or_paint_old_result(self):
        self.lua.execute('''
          start('resolve');local intent=recovery.Intent
          _UIScreenRequestSessionLogic:Close(view.RequestSession)
          view.RequestSession=_UIScreenRequestSessionLogic:Begin();view.SelectedItemId='destination';view:InstallEngravingRecovery()
          assert(not start('refine').handled and #calls==1)
          recovery:OnPresentation({Topic='REQUEST_RESULT',Action=intent.operation,PayloadJson={clientActionId=intent.requestId,ok=true,payloadJson={inventory={dataVersion=4}}}})
          waiters:Advance(100);assert(recovery.Intent==nil and renders==0 and view.Snapshot.inventory.dataVersion==3 and #calls==1)
        ''')

    def test_inheritance_popup_closes_but_parent_retains_original_destination_and_confirmed_version(self):
        self.lua.execute('''
          local dialog=_EngravingInheritanceUILogic
          dialog.RequestSession=view.RequestSession;dialog.Candidates={'destination'};dialog.CandidateIndex=1;dialog.SourceId='blade'
          dialog.ConfirmArmed=true;dialog.ConfirmedInventoryVersion=3;dialog.Panel={Enable=true}
          dialog.SelectionHandler=function(id)view.SelectedItemId=id end
          dialog:Confirm();local intent=recovery.Intent
          assert(not dialog.Panel.Enable and #calls==1 and calls[1].op=='InheritEngraving' and calls[1].args[3]==3)
          assert(intent.itemId=='destination' and view.SelectedItemId=='destination')
          reply(intent.operation,intent.requestId,true,{inventory={dataVersion=4,items={destination={}}}})
          waiters:Advance(100);assert(#calls==1 and recovery.Intent==nil and renders==1)
        ''')

    def test_off_keeps_mandatory_cleanup_and_resumes_only_original_proof(self):
        self.lua.execute('''
          start();local intent=recovery.Intent;enabled=false;waiters:Advance(2);waiters:Advance(8)
          assert(not view.ChaosChoicePopup.Enable and #calls==1 and intent.session.actionId=='')
          enabled=true;recovery:OnUpdate(1);waiters:Advance(2)
          assert(#calls==2 and calls[2].original==intent.requestId)
          recovery:OnEndPlay();waiters:Advance(100);assert(recovery.Intent==nil and #calls==2)
        ''')

    def test_inheritance_immediate_reply_belongs_to_destination_before_transport(self):
        self.lua.execute('''
          local dialog=_EngravingInheritanceUILogic
          dialog.RequestSession=view.RequestSession;dialog.Candidates={'destination'};dialog.CandidateIndex=1;dialog.SourceId='blade'
          dialog.ConfirmArmed=true;dialog.ConfirmedInventoryVersion=3;dialog.Panel={Enable=true}
          dialog.SelectionHandler=function(id)view.SelectedItemId=id end
          _GameRequestBridgeCharacterLogic.RequestInheritEngraving=function(_,b,source,destination,version,id)
            assert(view.SelectedItemId==destination and recovery.Intent.requestId==id)
            table.insert(calls,{op='InheritEngraving',id=id})
            reply('InheritEngraving',id,true,{inventory={dataVersion=4,items={destination={}}}})
          end
          dialog:Confirm();waiters:Advance(100)
          assert(#calls==1 and recovery.Intent==nil and view.Snapshot.inventory.dataVersion==4 and renders==1)
        ''')

    def test_confirmed_snapshot_failure_budget_stops_reads_without_replaying_mutation(self):
        self.lua.execute('''
          start();local intent=recovery.Intent;reply(intent.operation,intent.requestId,true,'broken')
          waiters:Advance(2);reply(calls[2].op,calls[2].id,false,nil,'1000006')
          waiters:Advance(2);reply(calls[3].op,calls[3].id,false,nil,'1000006')
          for i=1,10 do recovery:OnUpdate(10);waiters:Advance(10);view:OnUpdate(10)end
          assert(recovery.Intent==nil and #calls==3 and view.RequestSession.recovering and view.StatusText.Text=='ui.support.domain_unavailable')
        ''')

    def test_missing_owner_capability_cannot_send_unobserved_economic_operation(self):
        self.lua.execute('''
          view.RequestSession=_UIScreenRequestSessionLogic:Begin()
          assert(not start('refine').handled and #calls==0)
        ''')

    def test_initial_read_releases_dialogs_and_stops_after_two_optional_recoveries(self):
        self.lua.execute('''
          view:FetchSnapshotAndRefresh();assert(#calls==1)
          waiters:Advance(2);view:OnUpdate(0);assert(not view.ChaosChoicePopup.Enable)
          for i=1,5 do waiters:Advance(10);view:OnUpdate(2) end
          assert(#calls==3 and view.Snapshot.inventory.dataVersion==3)
          assert(view.RequestSession.actionId=='' and view.RequestSession.recovering)
        ''')

    def test_failed_observation_after_write_proof_cannot_replace_confirmed_inventory(self):
        self.lua.execute('''
          start('legacy');local intent=recovery.Intent;reply(intent.operation,intent.requestId,false,nil,'SAVE_FAILED')
          waiters:Advance(2);local query=calls[2].id
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestApplyMagicEngraving',StorageOperation='OTHER'})
          assert(not intent.confirmed)
          recovery:OnWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestApplyMagicEngraving',StorageOperation='MAGIC_ENGRAVING'})
          recovery:OnObserved({Operation=intent.operation,RequestId=intent.requestId,QueryId=query,Known=true,Ok=false})
          waiters:Advance(2);assert(intent.confirmed and recovery.Intent==intent and calls[3].op=='GetEngravingData')
        ''')


if __name__=='__main__':unittest.main()
