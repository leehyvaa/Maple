"""Authored response staging/finalization and authenticated memory-only proof RPC."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ObservedResultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('GameRequestBridgeComponent', {'SendTrackedResult', 'FindObservedResult',
            'FinalizeObservedResult', 'ReceiveObservedResult', 'ObserveResultUntilKnown'})
        cls.h.load_class('GameRequestBridgeSupportLogic', {'IsCallerBridge', 'IsRequestEnvelope',
            'AdmitRequest', 'ReleaseRequestState', 'RunQueuedRequest'})
        cls.h.load_class('GameRequestBridgeObservedResultLogic')

    def setUp(self):
        self.lua.execute('''
          log=function()end;log_warning=function()end;log_error=function()end
          isvalid=function(x)return type(x)=='table' and not x.deleted end
          _UtilLogic={ElapsedSeconds=10};DateTime={UtcNow={Elapsed=10000}}
          _DataStorageService=setmetatable({},{__index=function()error('NO_STORAGE')end})
          _PersistenceRuntimePolicyCatalogLogic={GetRequestRateLimitSpec=function()return {maxCalls=4,refillPerSecond=.5}end,
            GetInteger=function()return 20 end,GetClientLoadPollPolicy=function()return {}end}
          _OperationsPolicyCatalogLogic={GetRules=function()return {REQUEST_QUEUE_MAX=16}end}
          _RequestPayloadCodecLogic={IsRequestEnvelope=function(_,values)
            for _,v in ipairs(values)do if type(v)~='string' or v=='' or #v>128 then return false end end return true end}
          _OperatorAccountInspectionLogic={ObserveOperations=function()end,CaseObserveResponse=function()return {}end}
          support=_GameRequestBridgeSupportLogic;support._T={};support.OperationsPolicy=nil
          bridge=_GameRequestBridgeComponent;bridge._T={};bridge.ResilienceMetricPort=nil
          bridge.BuildSnapshotDomainStamp=function()return 'original-stamp' end
          delivered=0;bridge.ReceiveVersionedResult=function()delivered=delivered+1 end
          unit={committed=true};context={startedAt=10,pendingCommit=false}
          manager={_T={resilienceRequestContext=context},RequestReady=true}
          save={_T={requestUnits={unit}},Closing=false}
          owner={Id='entity',PlayerComponent={UserId='u'}};bridge.Entity=owner
          owner.GetComponent=function(_,name)
            if name=='script.GameRequestBridgeComponent' then return bridge end
            if name=='script.PlayerDBManagerComponent' then return manager end
            if name=='script.PlayerSaveCoordinatorComponent' then return save end
          end
          _UserService={GetUserEntityByUserId=function(_,id)return id=='u' and owner or nil end}
          events={};PersistenceObservedResultEvent=function()return {}end
          owner.SendEvent=function(_,event)table.insert(events,event)end
          senderUserId='u';bridge._T.authorizedRequestId='original'
          function send(ok,code,id)
            bridge._T.authorizedRequestId=id or 'original'
            bridge:SendTrackedResult('ManualCommand',ok,code,'','private-payload-not-retained',7,id or 'original','u')
          end
          function query(op,id,q)
            _GameRequestBridgeObservedResultLogic:RequestObservedResult(bridge,op or 'ManualCommand',id or 'original',q or 'query')
          end
        ''')

    def test_result_is_unknown_until_final_completion_and_replay_has_no_effects(self):
        self.lua.execute('''
          send(true,'OK');query();assert(not events[1].Known and delivered==1)
          bridge:FinalizeObservedResult(true)
          assert(events[2].Known and events[2].Ok and events[2].OriginalVersion==7)
          assert(events[2].QueryId=='query' and events[2].RequestId=='original' and events[2].ObservationSequence==1)
          query();assert(delivered==1 and #events==3)
          local row=bridge._T.observedResults.values['ManualCommand:original']
          assert(row.payloadJson==nil and row.context==nil and row.units==nil)
        ''')

    def test_pending_unknown_and_optimistic_or_later_failed_requests_never_become_proof(self):
        self.lua.execute('''
          context.pendingCommit=true;send(true,'OK');bridge:FinalizeObservedResult(true)
          assert(not bridge:FindObservedResult('ManualCommand','original').known)
          context.pendingCommit=false;send(false,'SAVE_FAILED');bridge:FinalizeObservedResult(true)
          assert(not bridge:FindObservedResult('ManualCommand','original').known)
          unit.committed=false;send(true,'OK');bridge:FinalizeObservedResult(true)
          assert(not bridge:FindObservedResult('ManualCommand','original').known)
          unit.committed=true;send(true,'OK');bridge:FinalizeObservedResult(false)
          assert(not bridge:FindObservedResult('ManualCommand','original').known)
        ''')

    def test_exact_identity_authentication_rate_limit_and_unknown_absence(self):
        self.lua.execute('''
          send(true,'OK');bridge:FinalizeObservedResult(true)
          senderUserId='other';query();assert(#events==0)
          senderUserId='u';query('ClaimResult');assert(not events[1].Known)
          query('ManualCommand','different');assert(not events[2].Known)
          query(nil,nil,'');assert(#events==2)
          query();query();query();assert(#events==4,'per-endpoint proof budget was bypassed')
          assert(delivered==1)
        ''')

    def test_cache_is_bounded_expires_and_leaves_no_cross_entity_state(self):
        self.lua.execute('''
          for i=1,100 do send(true,'OK','id-'..i);bridge:FinalizeObservedResult(true)end
          assert(#bridge._T.observedResults.order==64 and bridge._T.observedResults.bytes<=65536)
          assert(not bridge:FindObservedResult('ManualCommand','id-1').known)
          _UtilLogic.ElapsedSeconds=311
          assert(not bridge:FindObservedResult('ManualCommand','id-100').known)
          assert(bridge._T.observedResults.bytes==0 and #bridge._T.observedResults.order==0)
          send(true,'OK');bridge:FinalizeObservedResult(true);support:ReleaseRequestState(owner)
          assert(bridge._T.observedResults==nil and bridge._T.observedResultCandidate==nil)
        ''')

    def test_large_allowed_identifiers_hit_byte_budget_before_entry_budget(self):
        self.lua.execute('''
          for i=1,100 do
            local id=string.rep('x',124)..string.format('%04d',i)
            send(true,'OK',id);bridge:FinalizeObservedResult(true)
          end
          local cache=bridge._T.observedResults
          assert(#cache.order<64 and cache.bytes<=65536)
          local measured=0;for _,row in pairs(cache.values)do measured=measured+row.bytes end
          assert(measured==cache.bytes and bridge._T.observedResultCandidate==nil)
        ''')

    def test_real_queue_publishes_only_after_application_finishes_and_discards_exception(self):
        self.lua.execute('''
          save.RunAccountOperation=function(_,name,ready,invoke)return invoke()end
          local inside
          support:RunQueuedRequest(bridge,'u','RequestManualCommand',function()
            send(true,'OK');inside=bridge:FindObservedResult('ManualCommand','original').known
          end,'','','')
          assert(not inside and bridge:FindObservedResult('ManualCommand','original').known)
          manager.BlockUnsafeSaves=function()end
          support:RunQueuedRequest(bridge,'u','RequestManualCommand',function()
            send(true,'OK','broken');error('after-response')
          end,'','','')
          assert(not bridge:FindObservedResult('ManualCommand','broken').known)
          assert(next(support._T.requestQueues)==nil and bridge._T.observedResultCandidate==nil)
        ''')

    def test_definitive_failure_can_be_replaced_by_success_but_success_never_regresses(self):
        self.lua.execute('''
          send(false,'INVENTORY_FULL');bridge:FinalizeObservedResult(true)
          assert(bridge:FindObservedResult('ManualCommand','original').known)
          assert(not bridge:FindObservedResult('ManualCommand','original').ok)
          send(true,'OK');bridge:FinalizeObservedResult(true)
          local sequence=bridge:FindObservedResult('ManualCommand','original').sequence
          send(false,'INVENTORY_FULL');bridge:FinalizeObservedResult(true)
          local proof=bridge:FindObservedResult('ManualCommand','original')
          assert(proof.ok and proof.sequence==sequence and #bridge._T.observedResults.order==1)
        ''')

    def test_observers_replace_same_identity_bound_expire_and_never_push_unknown(self):
        self.lua.execute('''
          bridge:ObserveResultUntilKnown('ManualCommand','original','old-query')
          bridge:ObserveResultUntilKnown('ManualCommand','original','new-query')
          context.pendingCommit=true;send(true,'OK');bridge:FinalizeObservedResult(true);assert(#events==0)
          context.pendingCommit=false;send(true,'OK');bridge:FinalizeObservedResult(true)
          assert(#events==1 and events[1].QueryId=='new-query' and events[1].Known)
          assert(next(bridge._T.observedResultWaiters)==nil)
          for i=1,40 do bridge:ObserveResultUntilKnown('ManualCommand','wait-'..i,'q-'..i)end
          local n=0;for _,unused in pairs(bridge._T.observedResultWaiters)do n=n+1 end;assert(n==16)
          _UtilLogic.ElapsedSeconds=311;bridge:PruneObservedResults()
          assert(next(bridge._T.observedResultWaiters)==nil)
          bridge:ObserveResultUntilKnown('ManualCommand','leaving','q-leave')
          support:ReleaseRequestState(owner);assert(bridge._T.observedResultWaiters==nil)
        ''')

    def test_proof_rpc_observer_and_response_exceptions_remain_local_and_reported(self):
        observe = self.lua.globals().bridge.ObserveResultUntilKnown
        receive = self.lua.globals().bridge.ReceiveObservedResult
        try:
            self.lua.execute('''
              send(true,'OK');bridge:FinalizeObservedResult(true)
              proofFailures={};bridge.ResilienceMetricPort={exception=function(event)
                table.insert(proofFailures,event)end}
              local observe,receive=bridge.ObserveResultUntilKnown,bridge.ReceiveObservedResult
              for _,phase in ipairs({'OBSERVE','RESPONSE'})do
                bridge.ObserveResultUntilKnown=phase=='OBSERVE' and function()error('private-memory-value')end or observe
                bridge.ReceiveObservedResult=phase=='RESPONSE' and function()error('private-response-value')end or receive
                local ok=pcall(query)
                assert(ok,'direct proof RPC propagated an exception without its local boundary')
                assert(bridge:FindObservedResult('ManualCommand','original').ok and delivered==1)
              end
              assert(#proofFailures==2 and #events==0)
              for _,event in ipairs(proofFailures)do
                assert(event.eventType=='REQUEST_EXCEPTION' and event.requestOperation=='RequestObservedResult')
                assert(event.exceptionType=='string' and event.payloadJson==nil)
                assert(event.requestId=='original' and event.action=='ManualCommand')
                assert(event.failureLocation=='Shared/Networking/GameRequestBridgeObservedResultLogic.mlua:RequestObservedResult')
              end
            ''')
        finally:
            self.lua.globals().bridge.ObserveResultUntilKnown = observe
            self.lua.globals().bridge.ReceiveObservedResult = receive

    def test_proof_rpc_drop_and_late_reply_do_not_repeat_or_regress_original_effect(self):
        receive = self.lua.globals().bridge.ReceiveObservedResult
        try:
            self.lua.execute('''
              send(true,'OK');bridge:FinalizeObservedResult(true)
              local receive=bridge.ReceiveObservedResult
              bridge.ReceiveObservedResult=function()end
              query();assert(delivered==1 and #events==0)
              for i,seconds in ipairs({3,10,30})do
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
                DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+seconds*1000
                bridge.ReceiveObservedResult=receive
                query(nil,nil,'late-'..i)
                assert(#events==i and events[i].Known and events[i].Ok)
                assert(events[i].OriginalVersion==7 and events[i].QueryId=='late-'..i)
                assert(delivered==1 and bridge:FindObservedResult('ManualCommand','original').sequence==1)
              end
            ''')
        finally:
            self.lua.globals().bridge.ReceiveObservedResult = receive

    def test_composed_proof_reporter_failure_is_contained_and_missing_port_is_safe(self):
        self.h.load_class('GameRequestBridgeComponent', {'RegisterResilienceMetricPort'})
        self.h.load_class('ServerApplicationCompositionLogic', {'InstallPlayerBootstrapLogicPorts'})
        observe = self.lua.globals().bridge.ObserveResultUntilKnown
        try:
            self.lua.execute('''
              send(true,'OK');bridge:FinalizeObservedResult(true)
              metricCalls=0;exceptionCalls=0;reporterBroken=false
              _ResilienceReportLogic={RecordCounter=function()end,
                ObserveResponse=function(_,operation,elapsed,failed)
                  assert(operation=='RequestObservedResult' and elapsed==0)
                  metricCalls=metricCalls+1;if reporterBroken then error('metric transport failure')end end,
                Record=function(_,entity,event)
                  assert(entity==owner and event.exceptionType=='string')
                  exceptionCalls=exceptionCalls+1;error('report transport failure')end}
              _PlayerBootstrapLogic={RegisterBridgeFoundationPort=function(_,port)foundation=port end}
              _PlayerRequestBridgeBootstrapSupportLogic={Ensure=function(_,entity)return entity==owner end,Release=function()end}
              _ServerApplicationCompositionLogic:InstallPlayerBootstrapLogicPorts()
              assert(foundation.Ensure(owner))
              query();assert(metricCalls==1 and exceptionCalls==0 and #events==1)
              bridge.ObserveResultUntilKnown=function()error('private-data')end
              reporterBroken=true
              assert(pcall(query) and metricCalls==2 and exceptionCalls==1)
              bridge.ResilienceMetricPort=nil
              assert(pcall(query) and metricCalls==2 and exceptionCalls==1)
              assert(delivered==1 and #events==1 and bridge:FindObservedResult('ManualCommand','original').ok)
            ''')
        finally:
            self.lua.globals().bridge.ObserveResultUntilKnown = observe


if __name__ == '__main__':
    unittest.main()
