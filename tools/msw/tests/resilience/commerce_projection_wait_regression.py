"""Actual paid-policy/monthly projection notifications; no paid grant or DB port is callable."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class CommerceProjectionWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic');cls.h.load_class('CommerceShopPresentationLogic')
        load_authored_handler(cls.h,'CommerceShopPresentationLogic','OnCommerceSnapshotResult')

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table' and not v.invalid end
          log_warning=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _WorldShopService=setmetatable({},{__index=function()error('NO_PAID_REPLAY')end})
          enabled=true;calls={};cancelled={};events={};serial=0;invalidations=0
          _UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          bridge={RequestLoadCached=function(_,id,fresh)assert(fresh);table.insert(calls,id)end,
            CancelLoadRetry=function(_,id)table.insert(cancelled,id)end,
            InvalidateSnapshotCache=function(_,reason)assert(reason=='PAID_RANDOM_POLICY_CHANGED');invalidations=invalidations+1 end}
          player={GetComponent=function()return bridge end};_UserService={LocalPlayer=player}
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,op,value)return value end,
            Publish=function(_,topic,action,payload)assert(topic=='COMMERCE');table.insert(events,action)end}
          view=_CommerceShopPresentationLogic;view._T={}
          function reply(id,ok)view:OnCommerceSnapshotResult({Topic='REQUEST_RESULT',Action='Load',
            PayloadJson={clientActionId=id,ok=ok}})end
        ''')

    def test_normal_policy_and_monthly_keep_existing_one_read_and_notifications(self):
        self.lua.execute('''
          view:NotifyPolicyChanged();assert(#calls==1 and invalidations==1 and #events==2)
          reply(calls[1],true);waiters:Advance(10);assert(view._T.snapshotRefresh==nil and #calls==1)
          view:RefreshAfterMonthlyDaily();assert(#calls==2 and #events==3)
          reply(calls[2],true);waiters:Advance(10);assert(view._T.snapshotRefresh==nil and #calls==2)
        ''')

    def test_overlapping_notifications_coalesce_to_one_followup_without_paid_replay(self):
        self.lua.execute('''
          view:RefreshAfterMonthlyDaily();local first=calls[1]
          for i=1,20 do view:NotifyPolicyChanged()end
          assert(#calls==1 and #events==41)
          reply(first,true);assert(#calls==2)
          reply(first,true);assert(#calls==2 and view._T.snapshotRefresh.requestId==calls[2])
          reply(calls[2],true);assert(view._T.snapshotRefresh==nil)
        ''')

    def test_persistent_loss_has_two_optional_reads_and_no_permanent_pending_id(self):
        self.lua.execute('''
          view:NotifyPolicyChanged()
          for i=1,8 do waiters:Advance(10);view:OnUpdate(10);waiters:Advance(2)end
          assert(#calls==3 and view._T.snapshotRefresh==nil)
          assert(#cancelled>=3)
          reply(calls[1],true);assert(#calls==3)
        ''')

    def test_off_expires_projection_and_next_real_notification_still_refreshes(self):
        self.lua.execute('''
          view:NotifyPolicyChanged();enabled=false;waiters:Advance(10);view:OnUpdate(10)
          assert(view._T.snapshotRefresh==nil and #calls==1)
          view:RefreshAfterMonthlyDaily();assert(#calls==2)
          view:OnEndPlay();waiters:Advance(100);assert(view._T.snapshotRefresh==nil and #calls==2)
        ''')

    def test_actor_change_and_native_teardown_do_not_reuse_old_projection(self):
        self.lua.execute('''
          view:NotifyPolicyChanged();local id=calls[1];player.invalid=true
          _UserService.LocalPlayer={GetComponent=function()return bridge end};view:OnUpdate(1)
          reply(id,true);waiters:Advance(100);assert(#calls==1 and view._T.snapshotRefresh==nil)
        ''')

    def test_synchronous_reply_is_owned_before_transport_and_never_times_out(self):
        self.lua.execute('''
          bridge.RequestLoadCached=function(_,id,fresh)table.insert(calls,id);reply(id,true)end
          view:NotifyPolicyChanged();waiters:Advance(100)
          assert(#calls==1 and view._T.snapshotRefresh==nil)
        ''')

    def test_cancel_consumer_exception_cannot_strand_expired_or_completed_projection(self):
        self.lua.execute('''
          enabled=false
          bridge.CancelLoadRetry=function()error('CANCEL_CONSUMER_EXCEPTION')end
          view:NotifyPolicyChanged()
          waiters:Advance(2);assert(view._T.snapshotRefresh.owner.nonblocking)
          waiters:Advance(8)
          assert(view._T.snapshotRefresh==nil,'cancel exception stranded hard-expired owner')
          view:RefreshAfterMonthlyDaily();local id=calls[2]
          assert(pcall(function()reply(id,true)end),'cancel exception escaped a confirmed read')
          assert(view._T.snapshotRefresh==nil)
          view:NotifyPolicyChanged()
          assert(pcall(function()view:OnEndPlay()end),'cancel exception escaped teardown')
          waiters:Advance(100);assert(view._T.snapshotRefresh==nil and #calls==3)
          reply(id,true);assert(#calls==3 and next(waiters.PendingReads)==nil)
        ''')

    def test_off_before_notification_keeps_projection_nonblocking_without_optional_reads(self):
        self.lua.execute('''
          enabled=false
          for _,notify in ipairs({'NotifyPolicyChanged','RefreshAfterMonthlyDaily'})do
            view[notify](view);local state=view._T.snapshotRefresh
            waiters:Advance(2);assert(state.owner.nonblocking)
            waiters:Advance(8);assert(view._T.snapshotRefresh==nil)
          end
          waiters:Advance(100)
          assert(#calls==2 and next(waiters.PendingReads)==nil)
        ''')

    def test_notification_consumer_exception_does_not_skip_independent_policy_event(self):
        self.lua.execute('''
          local attempted={}
          _UIPresentationEventBusLogic.Publish=function(_,topic,action)
            table.insert(attempted,action);error('COMMERCE_CONSUMER_EXCEPTION')
          end
          assert(pcall(function()view:NotifyPolicyChanged()end),'notification consumer escaped')
          assert(attempted[1]=='SHOP_CHANGED' and attempted[2]=='POLICY_CHANGED')
          enabled=false;waiters:Advance(10);assert(view._T.snapshotRefresh==nil and #calls==1)
          assert(pcall(function()view:RefreshAfterMonthlyDaily()end))
          assert(attempted[3]=='SHOP_CHANGED')
          view:OnEndPlay();waiters:Advance(100);assert(#calls==2)
        ''')

    def test_transport_and_decode_exceptions_release_owner_without_paid_replay(self):
        self.lua.execute('''
          enabled=false
          bridge.RequestLoadCached=function(_,id,fresh)table.insert(calls,id);error('TRANSPORT_EXCEPTION')end
          assert(pcall(function()view:NotifyPolicyChanged()end),'projection transport escaped')
          local id=calls[1]
          _UIPresentationEventBusLogic.DecodePresentationEnvelope=function()error('ENVELOPE_EXCEPTION')end
          assert(pcall(function()reply(id,true)end),'projection decode escaped')
          waiters:Advance(2);assert(view._T.snapshotRefresh.owner.nonblocking)
          waiters:Advance(8);waiters:Advance(100)
          assert(view._T.snapshotRefresh==nil and #calls==1 and next(waiters.PendingReads)==nil)
        ''')


if __name__=='__main__':unittest.main()
