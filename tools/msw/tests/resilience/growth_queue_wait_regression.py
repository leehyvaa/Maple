"""Actual post-settlement queue: bounded presentation, exact proof, no economic replay."""
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'tools/msw'))
sys.path.insert(0, str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class GrowthQueueWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness(); cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('PostSettlementGrowthQueueLogic')
        for name in ('OnPostSettlementGrowthRequestResult','OnGrowthObserved','OnGrowthWriteConfirmed'):
            load_authored_handler(cls.h,'PostSettlementGrowthQueueLogic',name)

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          log=function()end;log_warning=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic={DecodeObject=function(_,v)return type(v)=='table' and v or nil end,
            DecodePresentationEnvelope=function(_,topic,op,v)return v end}
          _HttpService={JSONEncode=function(_,v)return v end}
          _ToastPresenterLogic={ShowLocalized=function()end}
          calls={};routes={};summaries=0;cancelled=0;finished=0;serial=0;enabled=true
          _UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          _UIScreenStateLogic={Navigate=function(_,action,payload)table.insert(routes,{action=action,payload=payload})end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          q=_PostSettlementGrowthQueueLogic;q:OnEndPlay();q._T={};q.Active=false;q.ProcessedAny=false
          q.ShowLevelUpSummary=function()summaries=summaries+1;q.Phase='SUMMARY'end
          q.FinishSettlement=function()error('No unknown result may acknowledge settlement')end
          bridge={RequestLoadCached=function(_,id,fresh)table.insert(calls,{op='Load',id=id})end}
          q.GetBridge=function()return bridge end
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)
            table.insert(calls,{op='ObservedResult',originalOp=op,original=id,id=query})end}
          _GameRequestBridgeCharacterLogic={RequestResolveLevelUp=function(_,b,c,o,p,id)
            assert(q.PendingResolveRequest==id and q._T.resolveRecovery.requestId==id)
            table.insert(calls,{op='ResolveLevelUp',id=id,character=c,offer=o,policy=p})end}
          _ExpeditionMaintenanceGrowthPolicyLogic={BuildPendingGrowthPlan=function()
            return {kind='RESOLVE_LEVELUP',offerId='offer',policyKind='BALANCED'}end}
          pending={characters={{characterId='C1',stats={str=10},pendingLevelUps={count=1,
            offersById={offer={offerId='offer',state='PENDING'}}}}}}
          final={characters={{characterId='C1',stats={str=11},pendingLevelUps={count=0,offersById={}}}}}
          function start()q:BeginWithSnapshotWithOptions(pending,'OPEN_PRODUCT_HOME',false)end
          function reply(op,id,ok,payload,code)q:OnPostSettlementGrowthRequestResult({Topic='REQUEST_RESULT',Action=op,
            PayloadJson={clientActionId=id,ok=ok,payloadJson=payload,code=code or 'OK'}})end
        ''')

    def test_normal_exact_resolve_retains_summary_and_adds_zero_reads(self):
        self.lua.execute('''
          start();local id=calls[1].id;reply('ResolveLevelUp',id,true,final);waiters:Advance(100)
          assert(#calls==1 and summaries==1 and #routes==0 and q._T.resolveRecovery==nil)
          reply('ResolveLevelUp',id,true,final);assert(summaries==1)
        ''')

    def test_timeout_returns_screen_by_two_seconds_and_retains_original_until_proof(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery;q._T.growthCompletion={Cancel=function()cancelled=cancelled+1 end,
            Run=function()finished=finished+1 end}
          waiters:Advance(2);assert(not q.Active and #routes==1 and cancelled==1 and finished==0)
          assert(q.Snapshot==pending and q._T.resolveRecovery==intent)
          waiters:Advance(8);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult' and calls[2].original==intent.requestId)
          q:BeginWithSnapshot(pending,'OPEN_PRODUCT_HOME');assert(#calls==2 and not q.Active)
          q:OnGrowthObserved({Operation='ResolveLevelUp',RequestId=intent.requestId,QueryId=calls[2].id,Known=false})
          for i=1,10 do q:OnUpdate(30);waiters:Advance(30)end
          assert(#calls==2 and summaries==0 and finished==0 and q._T.resolveRecovery==intent)
          q:OnGrowthWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestResolveLevelUp',StorageOperation='GROWTH_LEVEL_UP'})
          assert(q._T.resolveRecovery==nil and #routes==1 and summaries==0 and #calls==2)
        ''')

    def test_pending_snapshot_cannot_replay_or_complete_unknown_level_up(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery
          q.PendingLoadRequest='owned-read';q.WaitingLoad=true
          reply('Load','owned-read',true,pending);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult' and q._T.resolveRecovery==intent and summaries==0)
          reply('Load','owned-read',true,final);assert(q._T.resolveRecovery==intent and summaries==0)
        ''')

    def test_exact_success_before_queued_proof_replaces_it_without_extra_read(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery;q:ObserveGrowthResult()
          reply('ResolveLevelUp',intent.requestId,true,final);waiters:Advance(2)
          assert(#calls==1 and summaries==1 and q._T.resolveRecovery==nil)
        ''')

    def test_confirmed_malformed_response_reads_authority_at_most_twice(self):
        self.lua.execute('''
          start();reply('ResolveLevelUp',calls[1].id,true,{})
          waiters:Advance(2);assert(#calls==2 and calls[2].op=='Load')
          reply('Load',calls[2].id,false,nil,'1000006');waiters:Advance(2)
          assert(#calls==3);reply('Load',calls[3].id,false,nil,'1000006')
          for i=1,5 do q:OnUpdate(30);waiters:Advance(30)end
          assert(#calls==3 and not q.Active and #routes==1 and summaries==0)
          assert(q.Snapshot==pending)
        ''')

    def test_off_keeps_screen_deadline_and_only_resumes_read_observation(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery;enabled=false;waiters:Advance(2);waiters:Advance(8)
          assert(not q.Active and #routes==1 and #calls==1 and q._T.resolveRecovery==intent)
          enabled=true;q:OnUpdate(1);waiters:Advance(2);assert(#calls==2 and calls[2].original==intent.requestId)
          q:OnEndPlay();waiters:Advance(100);assert(q._T.resolveRecovery==nil and #calls==2)
        ''')

    def test_initial_load_timeout_and_late_reply_never_complete_abandoned_queue(self):
        self.lua.execute('''
          q:BeginWithLoadWithOptions('OPEN_PRODUCT_HOME',false);local id=calls[1].id
          waiters:Advance(2);assert(not q.Active and #routes==1)
          reply('Load',id,true,pending);waiters:Advance(100)
          assert(#calls==1 and summaries==0 and q.Snapshot==nil and q._T.resolveRecovery==nil)
        ''')

    def test_failed_response_cannot_reset_two_second_display_limit_even_when_off(self):
        self.lua.execute('''
          enabled=false;q:BeginWithLoadWithOptions('OPEN_PRODUCT_HOME',false)
          reply('Load',calls[1].id,false,nil,'1000006')
          q:OnUpdate(2);waiters:Advance(2)
          assert(not q.Active and #routes==1 and #calls==1 and q._T.resolveRecovery==nil)
          enabled=true;for i=1,5 do q:OnUpdate(20);waiters:Advance(20)end
          assert(#calls==1 and #routes==1)
        ''')

    def test_explicit_navigation_preserves_unknown_identity_without_late_summary(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery;q:ObserveRecoveryNavigation('OPEN_SHOP','')
          reply('ResolveLevelUp',intent.requestId,true,final);waiters:Advance(100)
          assert(q._T.resolveRecovery==nil and not q.Active and summaries==0 and #routes==0 and #calls==1)
        ''')

    def test_wrong_operation_reason_and_id_cannot_release_original(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery
          reply('ResolveLevelUp','foreign',true,final)
          q:OnGrowthWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestResolveLevelUp',StorageOperation='OTHER'})
          q:OnGrowthWriteConfirmed({RequestId=intent.requestId,RequestOperation='Other',StorageOperation='GROWTH_LEVEL_UP'})
          assert(q._T.resolveRecovery==intent and summaries==0 and #calls==1)
        ''')

    def test_initial_load_decoder_exception_keeps_finite_recovery_after_owner_consumption(self):
        self.lua.execute('''
          enabled=false;q:BeginWithLoadWithOptions('OPEN_PRODUCT_HOME',false)
          local id=calls[1].id
          _UIPresentationEventBusLogic.DecodeObject=function()error('growth owned load decode')end
          assert(pcall(function()reply('Load',id,true,pending)end))
          q:OnUpdate(2);waiters:Advance(2)
          assert(not q.Active and #routes==1 and q.Snapshot==nil and #calls==1)
          waiters:Advance(8);assert(summaries==0 and q._T.resolveRecovery==nil)
        ''')

    def test_confirmed_summary_delivery_failure_releases_queue_without_replaying_growth_or_ack(self):
        self.lua.execute('''
          start();local id=calls[1].id;q.ShowLevelUpSummary=function()error('summary delivery')end
          assert(pcall(function()reply('ResolveLevelUp',id,true,final)end))
          assert(not q.Active and q._T.resolveRecovery==nil and q.Snapshot==final and #routes==1)
          assert(not q.WaitingResolve and not q.WaitingLoad and #calls==1 and summaries==0)
          reply('ResolveLevelUp',id,true,final);waiters:Advance(30)
          assert(#calls==1 and #routes==1 and finished==0)
        ''')

    def test_load_and_resolve_transports_throw_off_with_exact_display_and_closed_hard_deadlines(self):
        for operation in ('Load','ResolveLevelUp'):
            with self.subTest(operation=operation):
                self.setUp();self.lua.globals().operation=operation
                self.lua.execute('''
                  enabled=false;nativeCalls=0
                  _DataStorageService=setmetatable({},{__index=function()nativeCalls=nativeCalls+1;error('native forbidden')end})
                  if operation=='Load'then local send=bridge.RequestLoadCached;bridge.RequestLoadCached=function(...)send(...);error('load transport')end
                  else local send=_GameRequestBridgeCharacterLogic.RequestResolveLevelUp
                    _GameRequestBridgeCharacterLogic.RequestResolveLevelUp=function(...)send(...);error('growth transport')end end
                  assert(not pcall(function()if operation=='Load'then q:BeginWithLoadWithOptions('OPEN_PRODUCT_HOME',false)else start()end end))
                  local owner=q._T.growthWaitOwner;local intent=q._T.resolveRecovery;local id=calls[1].id
                  waiters:Advance(1.5);assert(q.Active);waiters:Advance(.5)
                  assert(not q.Active and #routes==1 and q._T.resolveRecovery==intent)
                  waiters:Advance(7.5);assert(waiters.Entries[id]~=nil);waiters:Advance(.5)
                  assert(waiters.Retired[id].hard and #calls==1 and nativeCalls==0)
                  if operation=='Load'then assert(waiters.Retired[id].closed)else assert(intent.requestId==id)end
                  q:OnEndPlay();reply(operation,id,true,final);waiters:Advance(30)
                  assert(q._T.resolveRecovery==nil and #calls==1 and #routes==1 and summaries==0)
                ''')

    def test_timeout_navigation_and_cancel_exceptions_still_detach_before_late_proof(self):
        self.lua.execute('''
          start();local intent=q._T.resolveRecovery
          q._T.growthCompletion={Cancel=function()cancelled=cancelled+1;error('cancel consumer')end}
          local attempts=0;_UIScreenStateLogic.Navigate=function()attempts=attempts+1;error('navigation delivery')end
          waiters:Advance(2);assert(not q.Active and cancelled==1 and attempts==1 and q._T.resolveRecovery==intent)
          waiters:Advance(8);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult' and attempts==1)
          q:OnGrowthWriteConfirmed({RequestId=intent.requestId,RequestOperation='RequestResolveLevelUp',StorageOperation='GROWTH_LEVEL_UP'})
          assert(q._T.resolveRecovery==nil and summaries==0 and attempts==1 and finished==0)
        ''')


if __name__=='__main__':unittest.main()
