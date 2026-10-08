"""Actual stored-inquiry worker/storage/transport with detached native IO ports.

No Maker/network/player DB. SQLite receiver integration uses a temporary DB and
the actual collector. This is not deployed-host or native runtime verification.
"""
import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / 'tools/msw'), str(ROOT / 'tools/msw/liveops')]
from mlua_test_harness import create_harness
from collector import SupportArchive


class AutomaticArchiveTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('MasterDataValueLogic', 'SupportInquiryPolicyLogic',
                     'SupportInquiryArchiveStorageLogic', 'SupportInquiryStorageLogic',
                     'SupportInquiryApplicationLogic', 'SupportCaseDiscordStorageLogic',
                     'LiveOpsTransportStorageLogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute(r'''
            auto=_SupportInquiryArchiveStorageLogic
            now=1800000000000; db={};tags={};writes=0;updates=0;gets=0;lists=0;batchReads=0
            sends=0;claimed=0;guid=0;lostHttp=false;lostState=false;failClaim=false;failBlob=false
            corruptHeader=false;duringSend=nil;sentBodies={};delivered={};envelopes={}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            Environment.WorldId='synthetic-world';Environment.IsPublishedPlay=function()return false end
            _UtilLogic.NewGuid=function()
                guid=guid+1;return string.format('00000000-0000-0000-0000-%012d',guid)
            end
            DataStorageKeyInfo=function(k,v,t)return {Key=k,Version=v,Tag=t}end
            function page(rows)
                return {IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            storage={
                GetAndWait=function(_,key)
                    gets=gets+1
                    return db[key]~=nil and 0 or 1000002,db[key]
                end,
                TransactSetByInfoAndWait=function(_,values)
                    writes=writes+1
                    local count=0
                    for info,raw in pairs(values)do
                        count=count+1;db[info.Key]=raw;tags[info.Key]=info.Tag
                    end
                    assert(count<=20)
                    return 0
                end,
                UpdateAndWait=function(_,key,expected,raw)
                    updates=updates+1
                    if db[key]~=expected then return 2000000,db[key]end
                    local header=_HttpService:JSONDecode(raw)
                    if failClaim and header.archive and header.archive.state=='SENDING' then return 1000004,expected end
                    db[key]=raw
                    if header.archive and header.archive.state=='SENDING' then claimed=claimed+1 end
                    if lostState and header.archive and header.archive.state=='STORED' then return 1000004,raw end
                    return 0,raw
                end,
                BatchGetAndWait=function(_,keys)
                    batchReads=batchReads+1
                    if failBlob then return 1000004,nil end
                    local rows={}
                    for _,key in ipairs(keys)do if db[key]~=nil then table.insert(rows,{KeyInfo={Key=key},Value=db[key]})end end
                    -- Force reconstruction to read every native page.
                    if #rows<2 then return 0,page(rows)end
                    local index=1
                    return 0,{IsLastPage=false,
                        GetCurrentPageDatas=function()return index==1 and {rows[1]} or {table.unpack(rows,2)}end,
                        LoadNextPageAndWait=function()return 0 end,
                        MoveToNextPageAndWait=function(self)index=2;self.IsLastPage=true end}
                end,
                GetPagesAndWait=function(_,tag)
                    lists=lists+1;assert(tag=='inquiry')
                    local rows={}
                    for key,raw in pairs(db)do if tags[key]=='inquiry' then table.insert(rows,{KeyInfo={Key=key},Value=raw})end end
                    table.sort(rows,function(a,b)return a.KeyInfo.Key<b.KeyInfo.Key end)
                    return 0,page(rows)
                end,
                DeleteAndWait=function()error('auto archive must never delete original')end,
                TransactDeleteAndWait=function()error('auto archive must never delete blobs')end
            }
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_SUPPORT_INQUIRIES_V1');return storage
            end,GetUserDataStorage=function()error('auto archive must never read a current player account')end}
            _OperatorAccountInspectionLogic={IsProfileCode=function()return true end,
                CaseCaptureSubmission=function()return {status='CAPTURED',value=false}end,
                CaseCaptureResponses=function()return {rows={{operation='ClaimResult',ok=false,build='FROZEN_BUILD',atUtcMs=now}},omitted=3}end}
            discordHints=0;_SupportDiscordStorageLogic={Queue=function()discordHints=discordHints+1 end}
            _LiveOpsTransportStorageLogic.SendStoredInquiryArchive=function(_,doc)
                sends=sends+1
                local body=doc.bodyBase64
                assert(sentBodies[doc.exportId]==nil or sentBodies[doc.exportId]==body,'same identity changed body')
                sentBodies[doc.exportId]=body;delivered[doc.exportId]=true
                table.insert(envelopes,doc)
                if duringSend then duringSend()end
                return lostHttp and {ok=false,code='ARCHIVE_DEFERRED'} or {ok=true,ackId=doc.exportId,transportOrigin='https://archive.invalid'}
            end
            owner={PlayerComponent={ProfileCode='profile',UserId='user'}};session={}
            submission='12345678-1234-1234-1234-123456789012';key='ticket:profile:'..submission
            data={category='BUG',body='frozen synthetic text 한글🙂',incidentTime='약 5분 전',
                noticeVersion=7,noticeAccepted=true,attachDiagnostics=true,diagnosticFormat=3,
                diagnosticsCompact='ClaimResult|TIMEOUT|5|1|0~REQUEST|TIMEOUT|request-1|RUN|run-1|OPEN_MANUAL|-|old-build|old-content|old-balance|500',
                diagnosticGroups=1,clientCapturedAtUtcMs=now-1000,diagnosticSummary={omittedEvents=2,evictedEvents=3}}
            function save()
                local result=_SupportInquiryApplicationLogic:Submit(owner,session,submission,data)
                assert(result.ok,result.code);return result
            end
            function header()return _HttpService:JSONDecode(db[key])end
            function originalBodies()
                local out={}
                for k,raw in pairs(db)do if string.sub(k,1,12)=='supportblob:' then out[k]=raw end end
                return _HttpService:JSONEncode(out)
            end
        ''')

    def test_receipt_is_atomic_and_duplicate_recheck_only_schedules_without_http(self):
        self.lua.execute(r'''
            save()
            local value=header()
            assert(writes==1 and sends==0 and #auto._T.pending==1 and discordHints==1)
            assert(value.archive.state=='PENDING' and value.archive.formatVersion==1)
            assert(value.submissionBuildId~=nil and value.discord.state=='PENDING')
            assert(tags[key]=='inquiry')
            auto:OnEndPlay()
            data.body='a changed retry must not change the original receipt'
            local receipt=save()
            assert(receipt.ticketId==key and writes==1 and sends==0 and #auto._T.pending==1)
            assert(header().body=='frozen synthetic text 한글🙂')
        ''')

    def test_actual_atomic_inline_save_read_delivery_and_original_retention(self):
        self.lua.execute(r'''
            save()
            local before=_SupportInquiryStorageLogic:Read(key).ticket
            local expires=before.expiresAtUtcMs
            assert(auto:Process(key).retry==false)
            local after=_SupportInquiryStorageLogic:Read(key).ticket
            assert(after.archive.state=='STORED' and after.archive.ackId==after.archive.exportId)
            assert(after.body==before.body and after.diagnosticsCompact==before.diagnosticsCompact)
            assert(after.serverResponses.omitted==3 and after.serverResponses.rows[1].ok==false)
            assert(after.serverEvidence.value==false and after.expiresAtUtcMs==expires)
            assert(after.discord.state=='PENDING' and writes==1 and sends==1)
            auto:OnEndPlay();auto:Discover()
            assert(#(auto._T.pending or {})==0)
        ''')

    def test_http_ack_loss_restart_and_build_policy_change_keep_exact_identity_and_body(self):
        self.lua.execute(r'''
            save();lostHttp=true
            auto:Process(key)
            local first=header().archive.exportId
            local bytes=sentBodies[first]
            assert(header().archive.state=='RETRY')
            auto:OnEndPlay()
            _SupportInquiryPolicyLogic.BuildId='NEW_BUILD'
            _SupportInquiryPolicyLogic.DetailFields={'changed-policy'}
            _SupportInquiryPolicyLogic.DiagnosticActions={}
            now=now+3600000;lostHttp=false
            auto:Discover();assert(#auto._T.pending==1)
            auto:Process(key)
            assert(header().archive.exportId==first and sentBodies[first]==bytes and sends==2)
            local count=0 for _ in pairs(delivered)do count=count+1 end
            assert(count==1 and header().archive.state=='STORED')
        ''')

    def test_lost_state_ack_after_commit_does_not_repeat_external_delivery(self):
        self.lua.execute(r'''
            save();lostState=true
            local result=auto:Process(key)
            assert(result.retry and header().archive.state=='STORED' and sends==1)
            auto:OnEndPlay();now=now+3600000
            auto:Discover()
            auto:Process(key)
            assert(sends==1 and header().archive.state=='STORED')
        ''')

    def test_lost_state_write_before_commit_retries_stored_inquiry_after_claim_timeout(self):
        self.lua.execute(r'''
            save()
            local update=storage.UpdateAndWait
            storage.UpdateAndWait=function(self,k,expected,raw)
                local value=_HttpService:JSONDecode(raw)
                if value.archive.state=='STORED' then return 1000004,expected end
                return update(self,k,expected,raw)
            end
            auto:Process(key)
            assert(header().archive.state=='SENDING' and sends==1)
            storage.UpdateAndWait=update;auto:OnEndPlay();now=now+120001
            auto:Process(key)
            assert(header().archive.state=='STORED' and sends==2)
            local count=0 for _ in pairs(delivered)do count=count+1 end
            assert(count==1)
        ''')

    def test_finish_merges_concurrent_discord_and_unknown_state_fields(self):
        self.lua.execute(r'''
            save()
            duringSend=function()
                local current=header()
                current.discord={state='SENT',messageId='notification-kept'}
                current.unknown={keep='original'}
                current.archive.futureOptional={keep=false}
                db[key]=_HttpService:JSONEncode(current)
            end
            auto:Process(key)
            local value=header()
            assert(value.archive.state=='STORED' and value.discord.messageId=='notification-kept')
            assert(value.unknown.keep=='original' and value.archive.futureOptional.keep==false)
        ''')

    def test_legacy_inline_and_blob_backfill_preserves_source_bytes_and_build(self):
        self.lua.execute(r'''
            for _,blob in ipairs({false,true})do
                db={};tags={};session={};now=1800000000000;auto:OnEndPlay()
                -- Each variant is an independent original DB/receiver fixture, not a changed body under one live ID.
                sentBodies={};delivered={}
                local ticket={schemaVersion=1,ticketId=key,profileCode='profile',category='BUG',body='legacy kept',
                    createdAtUtcMs=now-1000,expiresAtUtcMs=now+999999,noticeVersion=7,attached=true,
                    diagnosticsCompact='ClaimResult|FAILED|5|1|0',diagnosticFormat=3,
                    serverResponses={rows={{build='OLD_CAPTURE_BUILD',ok=false}},omitted=4},
                    discord={state='SENT',messageId='old-notification'},unknown={keep='original'}}
                if blob then
                    -- Evidence lives in immutable pieces; unknown top-level fields must also fit the index header.
                    for i=2,128 do ticket.serverResponses.rows[i]={build='OLD_CAPTURE_BUILD',ok=false,
                        operation=string.rep('o',80),code=string.rep('c',80),requestId=string.rep('r',120),
                        version=1,atUtcMs=now-1000}end
                end
                assert(_SupportInquiryStorageLogic:Write(ticket).ok)
                local originals=originalBodies()
                auto:Discover();assert(#auto._T.pending==1)
                auto:Process(key)
                local reread=_SupportInquiryStorageLogic:Read(key).ticket
                assert(reread.archive.state=='STORED' and reread.body=='legacy kept' and reread.unknown.keep=='original')
                assert(reread.discord.messageId=='old-notification' and originalBodies()==originals)
                assert(reread.serverResponses.rows[1].build=='OLD_CAPTURE_BUILD')
                auto:OnEndPlay();auto:Process(key)
                assert(originalBodies()==originals)
            end
        ''')

    def test_blob_failure_unknown_schema_state_and_consent_do_not_send_or_overwrite(self):
        self.lua.execute(r'''
            for _,variant in ipairs({'ticket-version','state-version','state-shape','notice5','notice6','not-attached','diagnostic-version'})do
                db={};tags={};session={};auto:OnEndPlay();save()
                local value=header()
                if variant=='ticket-version' then value.schemaVersion=99 end
                if variant=='state-version' then value.archive.schemaVersion=99 end
                if variant=='state-shape' then value.archive.attempts='broken' end
                if variant=='notice5' then value.noticeVersion=5 end
                if variant=='notice6' then value.noticeVersion=6 end
                if variant=='not-attached' then value.attached=false end
                if variant=='diagnostic-version' then value.diagnosticFormat=99 end
                db[key]=_HttpService:JSONEncode(value)
                local raw=db[key];local count=sends;local changed=updates
                auto:Process(key)
                assert(db[key]==raw and sends==count and updates==changed,variant)
            end
            db={};tags={};session={};auto:OnEndPlay()
            data.body=string.rep('x',1000)
            _OperatorAccountInspectionLogic.CaseCaptureResponses=function()
                return {rows={{build='OLD',detail=string.rep('z',30000)}}}
            end
            save();assert(header().blob~=nil)
            local original=db[key];local count=sends
            failBlob=true;auto:Process(key)
            assert(db[key]==original and sends==count)
        ''')

    def test_format_fingerprint_prevents_changed_body_under_same_export_identity(self):
        self.lua.execute(r'''
            save();lostHttp=true;auto:Process(key)
            local count=sends;local value=header();local id=value.archive.exportId
            value.body='changed storage fixture'
            db[key]=_HttpService:JSONEncode(value);now=now+3600000;lostHttp=false
            auto:Process(key)
            assert(sends==count and header().archive.exportId==id)
            assert(header().archive.state=='BLOCKED' and header().archive.code=='ARCHIVE_FORMAT_DRIFT')
        ''')

    def test_discovery_bounds_header_only_and_failed_next_page_is_not_complete(self):
        self.lua.execute(r'''
            save();auto:OnEndPlay()
            local rows={}
            for i=1,150 do
                local value=header();value.ticketId='ticket:profile:'..string.format('%032d',i)
                value.archive=nil
                rows[i]={KeyInfo={Key=value.ticketId},Value=_HttpService:JSONEncode(value)}
            end
            local loads=0
            storage.GetPagesAndWait=function()
                lists=lists+1
                return 0,{IsLastPage=false,GetCurrentPageDatas=function()return rows end,
                    LoadNextPageAndWait=function()loads=loads+1;return 1000004 end}
            end
            auto:Discover();assert(#auto._T.pending==50 and lists==1 and batchReads==0)
            auto:Discover();assert(#auto._T.pending==100 and lists==1 and batchReads==0)
            auto._T.pending={};auto._T.queued={}
            auto:Discover()
            auto._T.pending={};auto._T.queued={}
            auto:Discover();assert(loads==1 and auto._T.discovery~=nil)
            assert(batchReads==0 and sends==0)
        ''')

    def test_public_manual_case_cannot_set_auto_flag_to_bypass_authority(self):
        self.h.load_class('LiveOpsTransportStorageLogic')
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Configuration=function()return {enabled=true,url='https://unused.invalid',token=string.rep('x',32)}end
            _OperatorAuthorizationLogic={CanReadSupportCase=function()return false end}
            posts=0;HttpContentType={ApplicationJson='json'}
            _HttpService.PostAndWait=function()posts=posts+1;error('no HTTP expected')end
            local doc={kind='DE_SUPPORT_CASE_EXPORT',schemaVersion=1,archiveSource='AUTO_STORED_INQUIRY',
                archiveFormatVersion=1,exportId='synthetic-auto-id',ticketId=key,expiresAtUtcMs=now+1000}
            local result=_LiveOpsTransportStorageLogic:Request('ingest',doc)
            assert(not result.ok and result.code=='FORBIDDEN' and posts==0)
        ''')

    def test_fresh_hint_runs_next_tick_without_discovery_and_retry_keeps_backoff(self):
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Configuration=function()return {enabled=true}end
            auto.Discover=function()error('fresh send must not await discovery')end
            save();lostHttp=true;auto:OnUpdate(0.016)
            assert(sends==1 and lists==0 and header().archive.state=='RETRY')
            local nextAt=header().archive.nextAttemptAtUtcMs
            save();auto:OnUpdate(0.016)
            assert(sends==1 and nextAt==header().archive.nextAttemptAtUtcMs)
            now=nextAt;lostHttp=false;auto:OnUpdate(0.016)
            assert(sends==2 and header().archive.state=='STORED')
        ''')

    def test_discovery_wait_does_not_hold_fresh_outbound_worker(self):
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Configuration=function()return {enabled=true}end
            timerCallback=nil;cleared=0
            _TimerService={SetTimerRepeat=function(_,fn,interval,delay)
                assert(interval==60 and delay==1);timerCallback=fn;return 123 end,
                ClearTimer=function(_,id)assert(id==123);cleared=cleared+1 end}
            auto:OnBeginPlay()
            storage.GetPagesAndWait=function()
                coroutine.yield('native directory held');return 0,page({})
            end
            local scan=coroutine.create(timerCallback);assert(coroutine.resume(scan))
            assert(auto._T.discoveryBusy and coroutine.status(scan)=='suspended')
            save();auto:OnUpdate(0.016)
            assert(sends==1 and header().archive.state=='STORED' and auto._T.discoveryBusy)
            assert(coroutine.resume(scan));auto:OnEndPlay();assert(cleared==1)
        ''')

    def test_fresh_burst_is_bounded_and_hint_capacity_does_not_lose_durable_receipt(self):
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Configuration=function()return {enabled=true}end
            local attempts=0
            auto.Process=function()attempts=attempts+1;return {retry=false}end
            for i=1,100 do auto:QueueHint('ticket:profile:'..string.format('%032d',i),false)end
            save();assert(#auto._T.pending==100 and auto._T.pending[1]==key)
            for i=1,20 do auto:OnUpdate(0.016)end
            assert(attempts==2)
            now=now+4999;auto:OnUpdate(0.016);assert(attempts==2)
            now=now+1;auto:OnUpdate(0.016);assert(attempts==3 and header().body==data.body)
        ''')

    def test_configuration_read_in_flight_cannot_delay_fresh_receipt_for_a_minute(self):
        self.lua.execute(r'''
            local configReady=false
            _LiveOpsTransportStorageLogic.Configuration=function()
                return configReady and {enabled=true} or {status='UNAVAILABLE'}
            end
            save();auto:OnUpdate(0.016)
            assert(sends==0 and auto._T.deliveryAfter==now+5000)
            configReady=true;now=now+5000;auto:OnUpdate(0.016)
            assert(sends==1 and header().archive.state=='STORED')
        ''')

    def test_held_background_http_leaves_actual_gameplay_queue_serviceable(self):
        self.h.load_class('GameRequestBridgeSupportLogic', {'RunRequest'})
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Configuration=function()return {enabled=true}end
            support=_GameRequestBridgeSupportLogic
            support.AdmitRequest=function()return true end
            support.IsCallerBridge=function()return true end
            gameRuns=0;blocks=0;accountCalls=0
            manager={RequestReady=true,BlockUnsafeSaves=function()blocks=blocks+1 end}
            coordinator={Closing=false,RunAccountOperation=function(_,op,required,invoke)
                accountCalls=accountCalls+1;return invoke()end}
            owner.Id='profile';owner.GetComponent=function(_,name)
                return name=='script.PlayerDBManagerComponent' and manager or coordinator end
            bridge={Entity=owner,_T={}}
            local send=_LiveOpsTransportStorageLogic.SendStoredInquiryArchive
            _LiveOpsTransportStorageLogic.SendStoredInquiryArchive=function(self,doc)
                coroutine.yield('native HTTP held');return send(self,doc)
            end
            save()
            local worker=coroutine.create(function()auto:OnUpdate(0.016)end)
            assert(coroutine.resume(worker))
            assert(header().archive.state=='SENDING' and auto._T.busy and accountCalls==0)
            support:RunRequest(bridge,'user','RequestLoad',function()gameRuns=gameRuns+1 end)
            assert(gameRuns==1 and accountCalls==1 and blocks==0)
            assert(coroutine.resume(worker))
            assert(header().archive.state=='STORED' and not auto._T.busy)
        ''')

    def test_maximum_500_client_groups_128_server_rows_and_scope_identity_are_preserved(self):
        self.lua.execute(r'''
            local rows={}
            for i=1,500 do
                local row={action='PurchaseShop',status='TIMEOUT',secondsAgo=i,count=1,spanSeconds=0,elapsedMs=7200000}
                for _,field in ipairs(_SupportInquiryPolicyLogic.DetailFields)do
                    row[field]=string.rep('x',(field=='requestId' or field=='subjectId') and 120 or 64)
                end
                rows[i]=row
            end
            local attachment=_SupportInquiryPolicyLogic:BuildAttachment(rows)
            data.diagnosticsCompact=attachment.compact;data.diagnosticGroups=500
            _OperatorAccountInspectionLogic.CaseCaptureResponses=function()
                local responses={}
                for i=1,128 do responses[i]={operation='ClaimResult',ok=false,requestId='server-'..i,build='FROZEN_BUILD'}end
                return {rows=responses,omitted=0}
            end
            Environment.WorldId=string.rep('w',128)
            Environment.IsPublishedPlay=function()return true end
            owner.PlayerComponent.ProfileCode=string.rep('p',64)
            submission=string.rep('s',28);key='ticket:'..owner.PlayerComponent.ProfileCode..':'..submission
            assert(#key==100)
            save();local originals=originalBodies();assert(header().blob~=nil)
            auto:Process(key);documentJson=_HttpService:JSONEncode(envelopes[1])
            assert(header().archive.state=='STORED' and originalBodies()==originals)
        ''')
        doc = json.loads(self.lua.eval('documentJson'))
        raw = base64.b64decode(doc['bodyBase64'])
        body = json.loads(raw)
        self.assertEqual(len(body['clientTimeline']), 500)
        self.assertEqual(len(body['serverResponses']['rows']), 128)
        self.assertEqual(body['clientTimeline'][499]['elapsedMs'], 7200000)
        self.assertEqual(body['serverResponses']['rows'][127]['requestId'], 'server-128')
        self.assertEqual(doc['exportId'], 'support-auto-v1-PUBLISHED-' + 'w' * 128 + '-' + 'p' * 64 + '-' + 's' * 28)
        self.assertEqual(len(doc['ticketId']), 100)
        self.assertLessEqual(len(doc['exportId']), 256)
        with tempfile.TemporaryDirectory() as directory:
            receiver = SupportArchive(Path(directory) / 'support.sqlite')
            self.assertEqual(receiver.ingest(doc)['ackId'], doc['exportId'])
            self.assertEqual(receiver.file(doc['exportId'])[0], raw)
        fixture_dir = Path(tempfile.gettempdir()) / 'DungeonExplorers-support-review'
        if fixture_dir.is_dir():
            (fixture_dir / 'auto-wire-max-A.json').write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')

    def test_actual_body_is_canonical_and_actual_collector_commit_is_idempotent(self):
        self.lua.execute('save();auto:Process(key);documentJson=_HttpService:JSONEncode(envelopes[1])')
        document = json.loads(self.lua.eval('documentJson'))
        raw = base64.b64decode(document['bodyBase64'])
        body = json.loads(raw)
        self.assertEqual(body['inquiry']['body'], 'frozen synthetic text 한글🙂')
        self.assertEqual(body['clientTimeline'][0]['requestId'], 'request-1')
        self.assertFalse(body['submissionEvidence']['value'])
        self.assertNotIn('generatedAtUtcMs', body)
        self.assertEqual(list(body), sorted(body))
        self.assertNotIn('archive', body)
        self.assertNotIn('caseActorUserId', document)
        fixture_dir = Path(tempfile.gettempdir()) / 'DungeonExplorers-support-review'
        if fixture_dir.is_dir():
            (fixture_dir / 'auto-wire-A.json').write_text(json.dumps(document, ensure_ascii=False), encoding='utf-8')
        with tempfile.TemporaryDirectory() as directory:
            receiver = SupportArchive(Path(directory) / 'support.sqlite')
            first = receiver.ingest(document)
            again = receiver.ingest(document)
            self.assertEqual(first['ackId'], document['exportId'])
            self.assertEqual(first['sha256'], again['sha256'])
            downloaded, _ = receiver.file(document['exportId'])
            self.assertEqual(downloaded, raw)
            self.assertEqual(len(receiver.list(document['worldId'], 'MAKER')['cases']), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
