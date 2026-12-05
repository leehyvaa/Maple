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
            'FinalizeObservedResult', 'ReceiveObservedResult', 'ObserveResultUntilKnown',
            'NoteRequestAdmission', 'ResolveSilentWaiters'})
        cls.h.load_class('GameRequestBridgeSupportLogic', {'IsCallerBridge', 'IsRequestEnvelope',
            'AdmitRequest', 'ReleaseRequestState', 'RunQueuedRequest', 'HasQueuedRequests'})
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
          query('ManualCommand','different')
          assert(events[2].Known and not events[2].Ok and events[2].Code=='REQUEST_NOT_STARTED')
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
          -- A business rejection tracks no committed write unit for its own request.
          save._T.requestUnits={}
          send(false,'INVENTORY_FULL');bridge:FinalizeObservedResult(true)
          assert(bridge:FindObservedResult('ManualCommand','original').known)
          assert(not bridge:FindObservedResult('ManualCommand','original').ok)
          save._T.requestUnits={unit}
          send(true,'OK');bridge:FinalizeObservedResult(true)
          local sequence=bridge:FindObservedResult('ManualCommand','original').sequence
          save._T.requestUnits={}
          send(false,'INVENTORY_FULL');bridge:FinalizeObservedResult(true)
          local proof=bridge:FindObservedResult('ManualCommand','original')
          assert(proof.ok and proof.sequence==sequence and #bridge._T.observedResults.order==1)
        ''')

    def test_observers_replace_same_identity_bound_expire_and_never_push_unknown(self):
        self.lua.execute('''
          bridge:NoteRequestAdmission('original','OK')
          for i=1,40 do bridge:NoteRequestAdmission('wait-'..i,'OK')end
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
          bridge:NoteRequestAdmission('leaving','OK')
          bridge:ObserveResultUntilKnown('ManualCommand','leaving','q-leave')
          support:ReleaseRequestState(owner);assert(bridge._T.observedResultWaiters==nil)
        ''')

    def test_request_dropped_before_admission_is_final_not_started(self):
        # Rate-limit/queue drops send no reply; a proof query must not leave the client waiting forever.
        self.lua.execute('''
          query('ManualCommand','dropped','q-drop')
          assert(#events==1 and events[1].Known and not events[1].Ok and events[1].Code=='REQUEST_NOT_STARTED')
          bridge:NoteRequestAdmission('rejected','PERSISTENCE_DOMAIN_UNAVAILABLE')
          query('ManualCommand','rejected','q-rej')
          assert(events[2].Known and not events[2].Ok and events[2].Code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
        ''')

    def test_admitted_or_pending_requests_are_never_reported_not_started(self):
        self.lua.execute('''
          bridge:NoteRequestAdmission('retry','LOAD_NOT_READY');bridge:NoteRequestAdmission('retry','OK')
          bridge:NoteRequestAdmission('retry','RATE_LIMITED')
          assert(bridge:ResolveSilentRequest('retry')==nil,'an admitted identity may have run')
          save._T.pendingWriteRecoveries={incident={requestId='pending'}}
          assert(bridge:ResolveSilentRequest('pending')==nil)
          save._T.pendingWriteRecoveries=nil
          save._T.pendingBusinessContinuations={MARKET_BIDS={requests={market={operation='RequestBid'}}}}
          assert(bridge:ResolveSilentRequest('market')==nil)
          save._T.pendingBusinessContinuations=nil;save.OperationInProgress=true
          assert(bridge:ResolveSilentRequest('busy')==nil);save.OperationInProgress=false
        ''')

    def test_query_behind_queued_work_is_answered_when_queue_drains(self):
        self.lua.execute('''
          save.RunAccountOperation=function(_,name,ready,invoke)return invoke()end
          manager.BlockUnsafeSaves=function()error('queued work must not throw')end
          support:RunQueuedRequest(bridge,'u','RequestManualCommand',function()
            query('ManualCommand','late-drop','q-late')
            assert(#events==1 and not events[1].Known,'queued work may still be the original request')
          end,'','','')
          assert(#events==2 and events[2].QueryId=='q-late' and events[2].Known and not events[2].Ok)
          assert(events[2].Code=='REQUEST_NOT_STARTED' and next(bridge._T.observedResultWaiters)==nil)
        ''')

    def test_refused_recovery_hold_keeps_failure_unknown(self):
        # BlockUnsafeSaves marks the request context when HoldWriteRecovery was refused.
        self.lua.execute('''
          unit.committed=false;context.writeUncertain=true
          send(false,'ATOMIC_COMMIT_UNCERTAIN','blocked');bridge:FinalizeObservedResult(true)
          assert(not bridge:FindObservedResult('ManualCommand','blocked').known,'a blocked write may have landed')
        ''')

    def test_not_started_answer_fences_identity_against_late_arrival(self):
        self.h.load_class('GameRequestBridgeComponent', {'IsRequestFenced'})
        self.lua.execute('''
          query('ManualCommand','late','q1')
          assert(events[1].Known and events[1].Code=='REQUEST_NOT_STARTED' and bridge:IsRequestFenced('late'))
          ran=false;save.RunAccountOperation=function(_,name,ready,invoke)return invoke()end
          support:RunQueuedRequest(bridge,'u','RequestOperatorAction',function()ran=true end,'','ManualCommand','late')
          assert(not ran,'a fenced identity must never execute')
          local row=bridge._T.requestAdmissions.values['late']
          assert(not row.admitted and row.code=='REQUEST_FENCED')
          query('ManualCommand','late','q2')
          assert(events[#events].Known and not events[#events].Ok)
        ''')

    def test_rejected_operator_and_read_replies_are_not_recorded_as_admitted(self):
        self.lua.execute('''
          support:RejectQueuedOperator(bridge,'u','ManualCommand','limited','RATE_LIMITED')
          local proof=bridge:ResolveSilentRequest('limited')
          assert(proof~=nil and proof.code=='RATE_LIMITED','a refused operator request never ran')
          bridge._T.authorizedReadId='read-1';send(true,'OK','read-1')
          assert(bridge._T.requestAdmissions.values['read-1']==nil,'reads stay out of the bounded book')
        ''')

    def test_evicting_an_admitted_identity_disables_absence_proof(self):
        self.lua.execute('''
          bridge:NoteRequestAdmission('first','OK')
          for i=1,1024 do bridge:NoteRequestAdmission('fill-'..i,'RATE_LIMITED') end
          assert(bridge._T.requestAdmissions.values['first']==nil and bridge._T.requestAdmissions.lostAdmitted)
          assert(bridge:ResolveSilentRequest('first')==nil,'an evicted admitted identity may have run')
          assert(bridge:ResolveSilentRequest('fill-1024').code=='RATE_LIMITED','retained refusals stay provable')
        ''')

    def test_throwing_save_barrier_does_not_strand_the_queue(self):
        self.lua.execute('''
          save.RunAccountOperation=function(_,name,ready,invoke)return invoke()end
          manager.BlockUnsafeSaves=function()error('barrier failure')end
          support:RunQueuedRequest(bridge,'u','RequestManualCommand',function()error('application failure')end,'','','')
          assert(support._T.requestQueues['entity']==nil,'a later request would otherwise queue forever')
        ''')

    def test_completed_failure_without_committed_write_becomes_final(self):
        self.lua.execute('''
          unit.committed=false;send(false,'SAVE_FAILED');bridge:FinalizeObservedResult(true)
          -- Rollback left only an uncommitted unit: the server's own reply is final.
          local proof=bridge:FindObservedResult('ManualCommand','original')
          assert(proof.known and not proof.ok and proof.code=='SAVE_FAILED')
          save._T.pendingWriteRecoveries={incident={requestId='uncertain'}}
          send(false,'ATOMIC_COMMIT_UNCERTAIN','uncertain');bridge:FinalizeObservedResult(true)
          assert(not bridge:FindObservedResult('ManualCommand','uncertain').known)
          save._T.pendingWriteRecoveries=nil;unit.committed=true
          send(false,'LEAGUE_RESPONSE_UNCERTAIN','partial');bridge:FinalizeObservedResult(true)
          assert(not bridge:FindObservedResult('ManualCommand','partial').known,'a committed unit is not a final failure')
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
              _PlayerBootstrapLogic={RegisterBridgeFoundationPort=function(_,port)foundation=port end,
                RegisterLeaveReleasePort=function(_,port)assert(type(port.AfterFlush)=='function')end}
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
