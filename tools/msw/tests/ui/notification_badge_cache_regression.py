"""Run authored cache projections, client event handlers, and real mail delivery paths.

Native event/RPC delivery is a local port. DataStorage is forbidden in badge-only
scenarios; delivery scenarios retain the original fixture's counted storage ports.
"""
import csv
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/economy"))
from mlua_test_harness import create_harness
from personal_mail_ack_regression import PersonalMailAckRegression


class BadgeCacheRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        original_read = Path.read_text

        def read_handlers(path, *args, **kwargs):
            source = original_read(path, *args, **kwargs)
            if path.name in {"NotificationBadgeLogic.mlua", "LiveOpsEventBoardUILogic.mlua"}:
                # The host harness accepts methods; invoke unchanged authored handler bodies.
                source = source.replace("handler On", "method void On")
            return source

        with patch.object(Path, "read_text", read_handlers):
            for name in ("NotificationBadgeLogic", "LiveOpsEventBoardUILogic",
                         "LiveOpsEventLogic", "NotificationBadgeProjectionLogic",
                         "GameRequestBridgeNotificationLogic", "UIPresentationEventBusLogic", "UIPresentationBridgeSupportLogic",
                         "UtcSchedulePolicyLogic", "LiveOpsRuntimeCatalogSupportLogic"):
                self.h.load_class(name)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/NotificationBadgeData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            definitions = {row["badgeKey"]: {"parentKey": row["parentKey"]}
                           for row in csv.DictReader(source)}
        self.lua = self.h.lua
        self.runtime_ensure = self.lua.globals()._LiveOpsRuntimeCatalogSupportLogic.EnsureLoaded
        self.lua.globals().definitions = self.lua.table_from(definitions, recursive=True)
        self.lua.execute('''
            now, requests, writes, reads, pushes = 1000, 0, 0, 0, 0
            _DataStorageService = setmetatable({}, {__index=function() error('badge DB call') end})
            _SharedStorageLogic = setmetatable({}, {__index=function() error('badge shared read') end})
            _UtcSchedulePolicyLogic.NowUtcMs = function() return now end
            _LiveOpsCatalogLogic = {IsReady=true, EnsureLoaded=function() error('badge catalog load') end}
            flags={EVENT_BOARD_ENABLED=true, GM_MESSAGE_ENABLED=true, GENERAL_MAIL_ENABLED=true}
            _OperationalFlagLogic = {IsFeatureEnabled=function(_,id)return flags[id]==true end}
            runtime = _LiveOpsRuntimeCatalogSupportLogic
            runtime.IsReady, runtime.Events, runtime.Messages = true, {}, {}
            runtime.EnsureLoaded = function() error('badge runtime load') end
            _UIPresentationFeatureCatalogLogic = {BuildBadgeDefinitions=function()return definitions end}
            badge, view, events, port = _NotificationBadgeLogic, _LiveOpsEventBoardUILogic,
                _LiveOpsEventLogic, _NotificationBadgeProjectionLogic
            badge.ManagementBadgeRoot, badge.ExplorationBadgeRoot = {Enable=false}, {Enable=false}
            badge.MailBadgeRoot, badge.QuestBadgeRoot, badge.EventBadgeRoot = {Enable=false}, {Enable=false}, {Enable=false}
            badge:OnBeginPlay()
            mailData = {mails={schemaVersion=1}}
            mail = {_T={}, GetData=function()return mailData end}
            manager = {RequestReady=true,_T={}}
            owner = {PlayerComponent={UserId='recipient'},GetComponent=function(_,name)
                if name=='script.PlayerGeneralMailComponent' then return mail end
                if name=='script.PlayerDBManagerComponent' then return manager end
            end}
            _UserService = {UserEntities={Values={owner}}, LocalPlayer=owner}
            _UIScreenStateLogic = {CurrentScreen='PRODUCT_HOME'}
            view.ScreenRoot, view.EnterButton = {Enable=false}, {Entity={Enable=false}}
            view.NameText, view.BodyText, view.TimeText, view.StatusText = {Text=''}, {Text=''}, {Text=''}, {Text=''}
            view.EventRecyclerEntity = {RecycleScrollView={SetTotalCount=function(_,n)view.total=n end}}
            _OperationsAdminUILogic={FormatDate=function(_,utcMs) return tostring(utcMs) end}
            _PresentationCopyCatalogLogic = {Text=function(_,key)return key end}
            _GameRequestBridgeFeatureLogic = {RequestGetLiveOps=function()requests=requests+1 end}
            UIPresentationEvent=function() return {} end
            local realPublish = port.PublishUpdate
            port.PublishUpdate = function(self,source,json,revision,target)
                assert(target=='recipient', 'RPC was not recipient-scoped')
                pushes=pushes+1
                realPublish(self,source,json,revision)
            end
            owner.SendEvent = function(_,event)
                badge:OnBadgeUpdate(event)
                view:OnBoardUpdate(event)
            end
            function eventRow(id)
                return {eventId=id,titleKey='event.'..id,descriptionKey='body.'..id,
                    previewUtcMs=400,startUtcMs=500,endUtcMs=2000,closeUtcMs=2500,ctaAction='',enabled=true}
            end
            function notice(id,message)
                return {messageId=id,message=message,startUtcMs=500,endUtcMs=2000,enabled=true}
            end
        ''')

    def test_new_notice_and_event_acknowledge_without_storage_or_repeat_requests(self):
        self.lua.execute('''
            runtime.Events.first=eventRow('first')
            runtime.Messages.notice=notice('notice','New notice')
            events:PublishBoardIfChanged()
            assert(pushes==1 and badge.EventBadgeRoot.Enable and #badge.BoardRows==2)
            local rows,revision=badge.BoardRows,badge.BoardRevision
            badge:MarkBoardViewed(revision,rows)
            assert(not badge.EventBadgeRoot.Enable)
            for i=1,300 do events:PublishBoardIfChanged() end
            assert(pushes==1 and requests==0)
            runtime.Messages.next=notice('next','Another notice')
            events:PublishBoardIfChanged()
            assert(pushes==2 and badge.EventBadgeRoot.Enable)
            assert(reads==0 and writes==0)
        ''')

    def test_content_change_realerts_but_status_transition_and_duplicate_do_not(self):
        self.lua.execute('''
            runtime.Events.first=eventRow('first')
            now=450;events:PublishBoardIfChanged()
            badge:MarkBoardViewed(badge.BoardRevision,badge.BoardRows)
            now=1000;events:PublishBoardIfChanged()
            assert(not badge.EventBadgeRoot.Enable, 'Preview to Active alerted again')
            runtime.Events.first.descriptionKey='body.updated'
            events:PublishBoardIfChanged()
            assert(badge.EventBadgeRoot.Enable)
            badge:MarkBoardViewed(badge.BoardRevision,badge.BoardRows)
            runtime.Events.first=nil;events:PublishBoardIfChanged()
            assert(not badge.EventBadgeRoot.Enable)
            runtime.Messages.notice=notice('notice','v1');events:PublishBoardIfChanged()
            badge:MarkBoardViewed(badge.BoardRevision,badge.BoardRows)
            runtime.Messages.notice.message='v2';events:PublishBoardIfChanged()
            assert(badge.EventBadgeRoot.Enable)
        ''')

    def test_future_expired_and_disabled_board_items_are_not_new(self):
        self.lua.execute('''
            runtime.Events.future=eventRow('future');runtime.Events.future.previewUtcMs=1500
            runtime.Events.future.startUtcMs=1600
            runtime.Messages.old=notice('old','Expired');runtime.Messages.old.endUtcMs=now
            runtime.Messages.future=notice('future','Future');runtime.Messages.future.startUtcMs=1500
            events:PublishBoardIfChanged();assert(not badge.EventBadgeRoot.Enable)
            now=1500;events:PublishBoardIfChanged();assert(badge.EventBadgeRoot.Enable and #badge.BoardRows==2)
            flags.EVENT_BOARD_ENABLED=false;events:PublishBoardIfChanged()
            assert(not badge.EventBadgeRoot.Enable and #badge.BoardRows==0)
        ''')

    def test_open_board_uses_pushed_rows_and_acknowledges_only_successful_render(self):
        self.lua.execute('''
            runtime.Messages.notice=notice('notice','Notice body');events:PublishBoardIfChanged()
            assert(badge.EventBadgeRoot.Enable)
            view.ScreenRoot.Enable=true;_UIScreenStateLogic.CurrentScreen='LIVEOPS'
            view.LatestRequestId='expected'
            local event={Topic='REQUEST_RESULT',Action='GetLiveOps',PayloadJson=_HttpService:JSONEncode({
                clientActionId='expected',ok=false,code='LOAD_FAILED'})}
            view:OnRequestResult(event);assert(badge.EventBadgeRoot.Enable)
            view:ApplyBoard(badge.BoardRevision,badge.BoardRows)
            assert(not badge.EventBadgeRoot.Enable and view.total==1)
            view:Select(1);assert(view.BodyText.Text=='Notice body' and not view.EnterButton.Entity.Enable)
            runtime.Messages.next=notice('next','Second');events:PublishBoardIfChanged()
            assert(view.total==2 and not badge.EventBadgeRoot.Enable and requests==0)
        ''')

    def test_old_board_and_mail_responses_cannot_clear_newer_badges(self):
        self.lua.execute('''
            runtime.Events.first=eventRow('first');events:PublishBoardIfChanged()
            local old=events:BuildBoardPayload()
            runtime.Messages.notice=notice('notice','New');events:PublishBoardIfChanged()
            badge:MarkBoardViewed(old.revision,old.rows)
            badge:ObserveBoard(old.revision,{})
            assert(badge.EventBadgeRoot.Enable and #badge.BoardRows==2)
            badge:ApplyMailCount(3,1);badge:ApplyMailCount(2,0)
            assert(badge.MailBadgeRoot.Enable and badge.MailRevision==3)
            badge.LatestSummaryRequestId='summary-1'
            badge:OnBadgeRequestResult({Topic='REQUEST_RESULT',Action='NotificationBadgeSummary',
                PayloadJson=_HttpService:JSONEncode({clientActionId='summary-1',ok=true,
                    payloadJson='{"MAIL_UNCLAIMED":0,"mailRevision":2}'})})
            assert(badge.MailBadgeRoot.Enable, 'late tracked summary erased the committed push')
            badge:ApplyMailCount(4,0);assert(not badge.MailBadgeRoot.Enable)
        ''')

    def test_closed_board_retains_fresh_rows_and_rejects_older_cached_read_on_reopen(self):
        self.lua.execute('''
            runtime.Events.first=eventRow('first');events:PublishBoardIfChanged()
            local old=events:BuildBoardPayload()
            runtime.Messages.notice=notice('notice','New');events:PublishBoardIfChanged()
            assert(view.CachedBoardRows~=nil and #view.CachedBoardRows==2 and badge.EventBadgeRoot.Enable)
            view:ApplyBoard(view.BoardRevision,view.CachedBoardRows)
            assert(#view.Events==2 and not badge.EventBadgeRoot.Enable)
            view:ApplyBoard(old.revision,old.rows)
            assert(#view.Events==2 and view.BoardRevision>old.revision)
        ''')

    def test_empty_summary_remains_a_scalar_object_without_nested_untyped_arrays(self):
        self.lua.execute('''
            _TransferMarketApplicationLogic={ReadCachedMarketActivity=function()return {ready=false,count=0}end}
            _ObjectiveProgressLogic={BuildSnapshot=function()return {}end}
            local counts=_HttpService:JSONDecode(_NotificationBadgeProjectionLogic:BuildCountsJson(owner))
            assert(counts.MAIL_UNCLAIMED==0 and counts.board==nil and counts.mailRevision==1)
            assert(reads==0 and writes==0)
        ''')

    def test_mail_push_is_deduplicated_targeted_and_does_not_request_summary(self):
        self.lua.execute('''
            port:PushMail(owner);assert(pushes==1 and not badge.MailBadgeRoot.Enable)
            mailData.mails.new={expiresAtUtcMs=2000,claimed=false,revoked=false}
            port:PushMail(owner);assert(pushes==2 and badge.MailBadgeRoot.Enable)
            for i=1,200 do port:PushMail(owner) end
            assert(pushes==2 and requests==0)
            mailData.mails.new.claimed=true;port:PushMail(owner)
            assert(pushes==3 and not badge.MailBadgeRoot.Enable)
        ''')

    def test_unready_cache_and_unready_account_never_load_or_push(self):
        self.lua.execute('''
            runtime.IsReady=false;events:PublishBoardIfChanged();assert(pushes==0)
            manager.RequestReady=false;port:PushMail(owner);assert(pushes==0)
            assert(events:BuildBoardPayload()==nil)
        ''')

    def test_board_projection_uses_supplied_time_without_rereading_clock(self):
        self.lua.execute('''
            runtime.Events.first=eventRow('first')
            runtime.Messages.notice=notice('notice','Notice')
            _UtcSchedulePolicyLogic.NowUtcMs=function() error('projection reread wall clock') end
            local cases={{399,1},{400,2},{500,3},{1999,3},{2000,4},{2499,4},{2500,5}}
            for _,case in ipairs(cases) do
                local board=_LiveOpsBoardProjectionLogic:BuildBoardPayload(runtime.Events,runtime.Messages,case[1],true,true)
                local eventStatus,noticeCount=nil,0
                for _,row in ipairs(board.rows) do
                    if row.rowKind=='EVENT' then eventStatus=row.status else noticeCount=noticeCount+1 end
                end
                local expected=case[2]>=2 and case[2]<=4 and case[2] or nil
                assert(eventStatus==expected, 'event status did not use captured time')
                assert(noticeCount==((case[1]>=500 and case[1]<2000) and 1 or 0))
            end
            assert(reads==0 and writes==0)
        ''')

    def test_board_snapshot_uses_one_clock_sample_across_boundary(self):
        self.lua.execute('''
            runtime.Events.first=eventRow('first')
            runtime.Events.second=eventRow('second')
            runtime.Messages.notice=notice('notice','Notice')
            local samples=0
            _UtcSchedulePolicyLogic.NowUtcMs=function()
                samples=samples+1
                return 1998+samples
            end
            local board=_NotificationBadgeProjectionLogic:ReadBoardSnapshot()
            assert(samples==1, 'snapshot sampled the clock more than once')
            assert(#board.rows==3)
            for _,row in ipairs(board.rows) do assert(row.status==3, 'boundary mixed lifecycle states') end
            local before=board.revision
            local repeated=_LiveOpsBoardProjectionLogic:BuildBoardPayload(runtime.Events,runtime.Messages,1999,true,true)
            assert(repeated.revision==before, 'identical time changed board revision')
            assert(reads==0 and writes==0)
        ''')

    def test_existing_300_second_refresh_alone_owns_shared_reads(self):
        self.lua.globals()._LiveOpsRuntimeCatalogSupportLogic.EnsureLoaded = self.runtime_ensure
        self.lua.execute('''
            runtime.IsReady=false
            runtime.PolicyRules={CATALOG_RECONCILE_SECONDS=300,CATALOG_REFRESH_DELAY_SECONDS=1}
            local readsRevision=1
            _TimerService={SetTimerRepeat=function(_,callback,interval,delay)
                assert(interval==300 and delay==300);reconcile=callback;return 1 end}
            _LiveOpsCatalogLogic.EnsureLoaded=function()return true end
            _LiveOpsCatalogLogic.BuildCandidate=function(_,a,b)return {ok=true,
                events={first=eventRow('first')},messages=readsRevision==1 and {} or {new=notice('new','Added')},
                eventStorageRevision=a.data.revision,announcementStorageRevision=b.data.revision}end
            _LiveOpsOverrideSupportLogic={Load=function()
                reads=reads+1;return {ok=true,data={revision=readsRevision}} end}
            runtime:OnBeginPlay();assert(reads==2)
            events:PublishBoardIfChanged();assert(badge.EventBadgeRoot.Enable)
            badge:MarkBoardViewed(badge.BoardRevision,badge.BoardRows)
            for i=1,300 do events:PublishBoardIfChanged() end
            assert(reads==2 and not badge.EventBadgeRoot.Enable)
            readsRevision=2;reconcile();events:PublishBoardIfChanged()
            assert(reads==4 and badge.EventBadgeRoot.Enable and writes==0)
        ''')


class MailDeliveryBadgeRegression(PersonalMailAckRegression):
    # Retain the real delivery fixture's counted save/CAS/read ports.
    def setUp(self):
        super().setUp()
        self.lua.execute('''
            _LiveOpsCatalogLogic={IsReady=true}
            badgePushes=0
            _NotificationBadgeProjectionLogic.PublishUpdate=function(_,source,json,revision,target)
                assert(source=='MAIL' and target=='recipient')
                assert(persistedMail==mail.PayloadJson, 'badge preceded mailbox commit')
                badgePushes=badgePushes+1;badgeCount=tonumber(json)
            end
        ''')

    def test_notification_after_delivery_adds_no_storage_and_ack_failure_keeps_badge(self):
        self.install_online_driver()
        self.lua.execute('''
            enableSharedFaultTest()
            assert(_SharedStorageLogic:ConfigureFailureInjection('CAS',3))
            personal:TryIngestOnline(owner,'recipient')
            assert(mailCount()==1 and saveAttempts==1 and badgePushes==1 and badgeCount==1)
            assert(getAttempts==3 and casAttempts==0, 'existing three ACK retries changed')
            local oldReads,oldSaves=getAttempts,saveAttempts
            for i=1,100 do _NotificationBadgeProjectionLogic:PushMail(owner) end
            assert(getAttempts==oldReads and saveAttempts==oldSaves and badgePushes==1)
        ''')

    def test_failed_delivery_save_does_not_publish_draft_mail(self):
        self.install_online_driver()
        self.lua.execute('''
            saveFails=true;personal:TryIngestOnline(owner,'recipient')
            assert(saveAttempts==1 and badgePushes==0 and mailCount()==0)
        ''')


if __name__ == "__main__":
    # Inherited delivery tests are run by their own suite; select the new cases here.
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BadgeCacheRegression)
    suite.addTests(MailDeliveryBadgeRegression(name) for name in (
        "test_notification_after_delivery_adds_no_storage_and_ack_failure_keeps_badge",
        "test_failed_delivery_save_does_not_publish_draft_mail"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
