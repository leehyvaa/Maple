"""OPS-08/09: execute authored schedules with a controlled UTC clock, no Maker IO."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('UtcSchedulePolicyLogic', {'ResolveStatus', 'IsValidWindow'})
        self.h.load_class('LiveOpsEventLogic')
        self.h.load_class('GMMessageScheduleLogic')
        self.h.load_class('GMMessagePublishLogic')
        self.lua.execute('''
            _NotificationBadgeProjectionLogic={ReadBoardSnapshot=function() return nil end}
            now=0; ready=true; enabled=true; sent={}
            table.clear=function(t)for k in pairs(t)do t[k]=nil end end
            _UtcSchedulePolicyLogic.NowUtcMs=function()_UtilLogic.ElapsedSeconds=now/1000;return now end
            Environment={IsPublishedPlay=function()return false end}
            _LiveOpsRuntimeCatalogSupportLogic={Revision=1,Events={},Messages={},EnsureLoaded=function()return ready end}
            _OperationalFlagLogic={IsFeatureEnabled=function()return enabled end}
            _UIPresentationEventBusLogic={Publish=function(_,topic,action,raw)
                local d=_HttpService:JSONDecode(raw)
                table.insert(sent,{id=d.messageId,message=d.message,seconds=d.showSeconds,at=now}) end}
            events=_LiveOpsEventLogic; messages=_GMMessageScheduleLogic; catalog=_LiveOpsRuntimeCatalogSupportLogic
            function event(id)
                catalog.Events[id]={enabled=true,previewUtcMs=1000,startUtcMs=2000,endUtcMs=3000,closeUtcMs=4000,
                    titleKey='title',descriptionKey='description',ctaAction='OPEN_MAILBOX'}
                return catalog.Events[id]
            end
            function notice(id)
                catalog.Messages[id]={messageId=id,enabled=true,startUtcMs=1000,endUtcMs=100000,
                    intervalSeconds=60,showSeconds=5,priority=1,message='notice'}
                return catalog.Messages[id]
            end
        ''')

    def test_event_snapshot_at_every_boundary_without_waiting_for_update(self):
        self.lua.execute('''event('a');events:OnBeginPlay()
            for _,row in ipairs({{999,0},{1000,2},{1999,2},{2000,3},{2999,3},{3000,4},{3999,4},{4000,0}}) do
                now=row[1];local rows=events:BuildVisibleSnapshot()
                assert((row[2]==0 and #rows==0) or (#rows==1 and rows[1].status==row[2]), 'boundary '..now)
            end
        ''')

    def test_reschedule_active_event_hides_it_immediately(self):
        self.lua.execute('''local item=event('a');now=2000;events:OnBeginPlay()
            assert(events:BuildVisibleSnapshot()[1].status==3)
            item.previewUtcMs=10000;item.startUtcMs=20000;item.endUtcMs=30000;item.closeUtcMs=40000
            catalog.Revision=2
            assert(#events:BuildVisibleSnapshot()==0)
        ''')

    def test_event_removal_and_disable_drop_cached_status(self):
        self.lua.execute('''event('a');event('b');now=2000;events:OnBeginPlay()
            catalog.Events.a=nil;catalog.Events.b.enabled=false;catalog.Revision=2
            events:OnUpdate(1)
            assert(next(events.StatusById)==nil and events.NextBoundaryAtUtcMs==0)
            assert(#events:BuildVisibleSnapshot()==0)
        ''')

    def test_overlapping_events_are_visible_and_failed_catalog_is_empty(self):
        self.lua.execute('''event('a');event('b');now=2000;events:OnBeginPlay()
            assert(#events:BuildVisibleSnapshot()==2)
            ready=false;assert(#events:BuildVisibleSnapshot()==0)
            ready=true;enabled=false;assert(#events:BuildVisibleSnapshot()==0)
        ''')

    def test_notice_starts_at_start_and_never_at_end(self):
        self.lua.execute('''local item=notice('a');item.endUtcMs=61000;messages:OnBeginPlay()
            now=999;messages:OnUpdate(1);assert(#sent==0)
            now=1000;messages:OnUpdate(1);assert(#sent==1)
            now=61000;messages:OnUpdate(1);assert(#sent==1)
        ''')

    def test_unrelated_catalog_revision_does_not_repeat_notice_early(self):
        self.lua.execute('''notice('a');messages:OnBeginPlay();now=1000;messages:OnUpdate(1)
            now=2000;event('b');catalog.Revision=2;messages:OnUpdate(1)
            now=3000;messages:OnUpdate(1);assert(#sent==1, 'revision repeated notice')
            now=61000;messages:OnUpdate(1);assert(#sent==2)
        ''')

    def test_editing_other_notice_preserves_existing_repeat_deadline(self):
        self.lua.execute('''notice('a');messages:OnBeginPlay();now=1000;messages:OnUpdate(1)
            local item=notice('b');item.startUtcMs=90000
            catalog.Revision=2;now=2000;messages:OnUpdate(1)
            now=3000;messages:OnUpdate(1);assert(#sent==1)
        ''')

    def test_reschedule_notice_to_future_and_cancel(self):
        self.lua.execute('''local item=notice('a');messages:OnBeginPlay();now=1000;messages:OnUpdate(1)
            item.startUtcMs=70000;catalog.Revision=2;now=2000;messages:OnUpdate(1)
            now=61000;messages:OnUpdate(1);assert(#sent==1)
            now=70000;messages:OnUpdate(1);assert(#sent==2)
            catalog.Messages.a=nil;catalog.Revision=3;messages:OnUpdate(1)
            now=140000;messages:OnUpdate(1);assert(#sent==2)
        ''')

    def test_failed_catalog_load_does_not_broadcast(self):
        self.lua.execute('''notice('a');messages:OnBeginPlay();now=1000;ready=false
            messages:OnUpdate(1);assert(#sent==0)
            ready=true;messages:OnUpdate(1);assert(#sent==1)
        ''')

    def test_flag_pause_does_not_burst_missed_notices(self):
        self.lua.execute('''notice('a');messages:OnBeginPlay();enabled=false;now=65000
            messages:OnUpdate(1);assert(#sent==0)
            enabled=true;messages:OnUpdate(1);assert(#sent==1)
            messages:OnUpdate(1);assert(#sent==1)
        ''')

    def test_priority_and_id_tiebreak_order_waiting_notices_without_dropping_them(self):
        self.lua.execute('''notice('b');notice('a');local item=notice('c');item.priority=2
            messages:OnBeginPlay();now=1000;messages:OnUpdate(1)
            assert(#sent==1 and sent[1].id=='c')
            now=5000;messages:OnUpdate(1);assert(#sent==1)
            now=6000;messages:OnUpdate(1);assert(#sent==2 and sent[2].id=='a')
            now=11000;messages:OnUpdate(1);assert(#sent==3 and sent[3].id=='b')
            assert(messages.NextAtById.c==61000 and messages.NextAtById.a==66000
                and messages.NextAtById.b==71000)
        ''')

    def test_invalid_event_windows(self):
        self.lua.execute('''local p=_UtcSchedulePolicyLogic
            assert(p:IsValidWindow(1,1,2,2))
            assert(not p:IsValidWindow(-1,1,2,3))
            assert(not p:IsValidWindow(2,1,3,4))
            assert(not p:IsValidWindow(1,2,2,3))
            assert(not p:IsValidWindow(1,2,4,3))
        ''')

    def test_world_session_restart_rebuilds_without_old_deadlines(self):
        self.lua.execute('''notice('a');event('b');now=2000
            messages:OnBeginPlay();events:OnBeginPlay();messages:OnUpdate(1)
            messages:OnEndPlay();events:OnEndPlay()
            assert(next(messages.NextAtById)==nil and next(events.StatusById)==nil)
            now=3000;messages:OnBeginPlay();events:OnBeginPlay();messages:OnUpdate(1)
            assert(#sent==2 and events:BuildVisibleSnapshot()[1].status==4)
        ''')

    def test_failed_initial_load_recovers_on_catalog_revision(self):
        self.lua.execute('''notice('a');event('b');ready=false
            messages:OnBeginPlay();events:OnBeginPlay();messages:OnUpdate(1)
            assert(#sent==0)
            ready=true;now=2000;messages:OnUpdate(1);events:OnUpdate(1);messages:OnUpdate(1)
            assert(#sent==1 and events:BuildVisibleSnapshot()[1].status==3)
        ''')

    def test_changed_notice_rebuilds_with_new_content(self):
        self.lua.execute('''local item=notice('a');messages:OnBeginPlay();now=1000;messages:OnUpdate(1)
            item.message='edited';catalog.Revision=2;now=2000;messages:OnUpdate(1);messages:OnUpdate(1)
            assert(#sent==1,'editing must not truncate the current banner')
            now=6000;messages:OnUpdate(1)
            assert(#sent==2 and sent[2].message=='edited')
        ''')

    def test_same_period_notices_both_repeat_for_five_minutes(self):
        self.lua.execute('''notice('a').endUtcMs=400000;notice('b').endUtcMs=400000
            messages:OnBeginPlay()
            for second=1,301 do now=second*1000;messages:OnUpdate(1) end
            local counts={a=0,b=0}
            for index,row in ipairs(sent) do
                counts[row.id]=counts[row.id]+1
                if index>1 then assert(row.at>=sent[index-1].at+sent[index-1].seconds*1000) end
            end
            assert(counts.a==6 and counts.b==5)
        ''')

    def test_fast_high_priority_repeat_cannot_starve_older_waiters(self):
        self.lua.execute('''local a=notice('a');a.priority=99;a.intervalSeconds=1
            notice('b');notice('c');messages:OnBeginPlay()
            for second=1,11 do now=second*1000;messages:OnUpdate(1) end
            assert(#sent==3 and sent[1].id=='a' and sent[2].id=='b' and sent[3].id=='c')
        ''')

    def test_expired_or_cancelled_waiting_notices_never_publish(self):
        self.lua.execute('''notice('a');notice('b').endUtcMs=4000;notice('c')
            messages:OnBeginPlay();now=1000;messages:OnUpdate(1)
            catalog.Messages.c=nil;catalog.Revision=2;now=2000;messages:OnUpdate(1)
            now=6000;messages:OnUpdate(1)
            assert(#sent==1 and messages.NextAtById.b==nil and messages.NextAtById.c==nil)
        ''')


if __name__ == '__main__':
    unittest.main()
