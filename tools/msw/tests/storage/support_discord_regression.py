"""Execute the actual MSW delivery code with controlled storage and HTTP failures."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DiscordTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ['SupportInquiryPolicyLogic', 'SupportDiscordStorageLogic']:
            self.h.load_class(name)
        self.lua.execute('''
            -- Copy is an explicit port; this test owns delivery/CAS behavior, not localization.
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            d=_SupportDiscordStorageLogic; d._T={}; now=1000000; calls=0; conflict=false; failAck=false
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            reports={}
            _UtilLogic={ElapsedSeconds=1000,NewGuid=function()return 'support-diagnostic-'..tostring(#reports+1)end}
            _LiveOpsTransportStorageLogic={Send=function(_,document)table.insert(reports,document);return true end}
            Environment={WorldId='world',IsPublishedPlay=function()return true end}
            HttpContentType={ApplicationJson=1}
            cfg={enabled=true,worldId='world',allowMaker=false,webhook='https://discord.com/api/webhooks/123/test-token'}
            key='ticket:profile:1234567890123456'
            ticket={schemaVersion=1,ticketId=key,profileCode='profile',category='BUG',body='@everyone synthetic',
                noticeVersion=5,expiresAtUtcMs=now+2592000000,attached=true,
                diagnosticsCompact='OPEN_SHOP|FAILED|2|1|0',discord={state='PENDING',attempts=0,nextAttemptAtUtcMs=0}}
            saved=_HttpService:JSONEncode(ticket)
            _SharedStorageLogic={Get=function(_,name)
                return {ok=true,value=name=='DE_SUPPORT_DISCORD_PRIVATE_V1' and _HttpService:JSONEncode(cfg) or saved}
            end,CompareAndSwap=function(_,name,k,old,new)
                if conflict or saved~=old then return {ok=false} end
                if failAck and calls>0 then return {ok=false} end
                saved=new;return {ok=true}
            end}
            response='{"id":"1234567890","timestamp":"2026-09-21T12:00:00+00:00","edited_timestamp":null}'
            _HttpService.PostAndWait=function(_,url,body)
                calls=calls+1;payload=body;assert(url==cfg.webhook..'?wait=true')
                if response=='THROW' then error('SECRET_URL_MUST_NOT_ESCAPE') end
                return response
            end
            function incidentRecord(id,profile)
                return {incidentId=id or 'disconnect-1',profileCode=profile or 'profile',atUtcMs=now,
                    operation='USER_DISCONNECTED',stage='CONNECTION',outcome='UNRESOLVED',nativeCode=-1,
                    resolution='SERVER_OBSERVED_DISCONNECT',bootstrapStage='FIRST_LOGIN',accountKind='NEW',
                    loadAttempt=1,loadComplete=false,requestReady=false,
                    rawException='NEVER_SEND',account={secret='NEVER_SEND'},webhook='NEVER_SEND'}
            end
            d._T.discoverAfter=math.huge
        ''')

    def test_success_and_durable_dedup(self):
        self.lua.execute('''d:Process(key,cfg);assert(calls==1)
            assert(_HttpService:JSONDecode(saved).discord.state=='SENT')
            d._T={};d:Process(key,cfg);assert(calls==1)
            assert(string.find(payload,'"parse":[]',1,true))
            assert(not string.find(payload,'OPEN_SHOP',1,true))''')

    def test_missing_config_reports_metadata_without_discarding_pending_inquiry(self):
        self.lua.execute('''
            _SharedStorageLogic.Get=function()return {ok=true,value=''}end
            d:Queue(key);d:OnUpdate(0)
            assert(calls==0 and #d._T.pending==1 and #reports==1)
            local record=reports[1].incidents[1]
            assert(record.resolution=='DISCORD_CONFIG_MISSING' and record.relatedIncidentId==key)
            assert(reports[1].environment=='PUBLISHED' and reports[1].kind=='DE_LIVEOPS_HEALTH')
            local raw=_HttpService:JSONEncode(reports[1])
            assert(not raw:find(ticket.body,1,true) and not raw:find(cfg.webhook,1,true))
            _UtilLogic.ElapsedSeconds=1010;d:OnUpdate(0);assert(#reports==1)
            _UtilLogic.ElapsedSeconds=1060;d:OnUpdate(0);assert(#reports==2)
            d:OnEndPlay();assert(d._T.deliveryDiagnosticNext==0)
        ''')

    def test_discord_response_reason_reaches_collector_after_original_state_commit(self):
        self.lua.execute('''
            response='{"code":10015,"message":"NEVER_EXPORT_RESPONSE_BODY"}'
            _LiveOpsTransportStorageLogic.Send=function(_,document)
                assert(_HttpService:JSONDecode(saved).discord.state=='BLOCKED')
                table.insert(reports,document);return true
            end
            d:Process(key,cfg)
            assert(calls==1 and #reports==1)
            local record=reports[1].incidents[1]
            assert(record.nativeCode==10015 and record.resolution=='DISCORD_RESPONSE_REJECTED')
            assert(not _HttpService:JSONEncode(reports[1]):find('NEVER_EXPORT_RESPONSE_BODY',1,true))
        ''')

    def test_diagnostic_transport_failure_does_not_change_discord_retry_state(self):
        self.lua.execute('''
            response='THROW'
            _LiveOpsTransportStorageLogic.Send=function()error('PRIVATE_TRANSPORT_EXCEPTION')end
            d:Process(key,cfg)
            assert(calls==1 and _HttpService:JSONDecode(saved).discord.state=='RETRY')
            d:QueueIncident(incidentRecord());d:ProcessIncident(cfg)
            assert(#d._T.incidentPending==1 and d._T.incidentPending[1].attempts==1)
        ''')

    def test_idle_disabled_configuration_does_not_emit_diagnostics(self):
        self.lua.execute('''cfg.enabled=false;d:OnUpdate(0);assert(#reports==0 and calls==0)''')

    def test_native_date_token_is_removed_before_decode(self):
        self.lua.execute('''local decode=_HttpService.JSONDecode
            _HttpService.JSONDecode=function(self,raw)
                if string.find(raw,'2026-09-21T',1,true) then error('UnknownToken(timestamp/Date)') end
                return decode(self,raw)
            end
            d:Process(key,cfg);assert(_HttpService:JSONDecode(saved).discord.state=='SENT')''')

    def test_old_notice_expired_and_opt_out(self):
        self.lua.execute('''ticket.noticeVersion=4;saved=_HttpService:JSONEncode(ticket);d:Process(key,cfg);assert(calls==0)
            ticket.noticeVersion=5;ticket.expiresAtUtcMs=now;saved=_HttpService:JSONEncode(ticket);d:Process(key,cfg);assert(calls==0)
            ticket.expiresAtUtcMs=now+1000;ticket.attached=false;saved=_HttpService:JSONEncode(ticket);d:Process(key,cfg)
            assert(not string.find(payload,'OPEN_SHOP',1,true))''')

    def test_conflict_never_sends(self):
        self.lua.execute('''conflict=true;d:Process(key,cfg);assert(calls==0)''')

    def test_failure_backoff_restart_and_retry_after(self):
        self.lua.execute('''response='{"retry_after":120}';d:Process(key,cfg)
            local t=_HttpService:JSONDecode(saved);assert(t.discord.state=='RETRY' and t.discord.nextAttemptAtUtcMs==now+120000)
            d._T={};d:Process(key,cfg);assert(calls==1)
            now=now+120001;response='{"id":"2345"}';d:Process(key,cfg)
            assert(calls==2 and _HttpService:JSONDecode(saved).discord.state=='SENT')''')

    def test_lost_ack_is_recoverable_but_not_exactly_once(self):
        self.lua.execute('''failAck=true;d:Process(key,cfg)
            assert(_HttpService:JSONDecode(saved).discord.state=='SENDING')
            d:Process(key,cfg);assert(calls==1)
            now=now+120001;failAck=false;d:Process(key,cfg);assert(calls==2)''')

    def test_exhausted_and_permanent_failure_block(self):
        self.lua.execute('''ticket.discord.attempts=5;saved=_HttpService:JSONEncode(ticket)
            response='THROW';d:Process(key,cfg);assert(_HttpService:JSONDecode(saved).discord.state=='BLOCKED')
            d:Process(key,cfg);assert(calls==1)
            ticket.discord.attempts=0;saved=_HttpService:JSONEncode(ticket)
            response='{"code":10015}';d:Process(key,cfg);assert(_HttpService:JSONDecode(saved).discord.state=='BLOCKED')''')

    def test_configuration_scope_and_url_restrictions(self):
        self.lua.execute('''assert(d:Configuration().enabled)
            for _,url in ipairs({'http://discord.com/api/webhooks/123/x','https://evil.test/x','https://discord.com/api/webhooks/123/x?extra=1'}) do
                cfg.webhook=url;d._T={};assert(d:Configuration().enabled~=true)
            end
            cfg.webhook='https://discord.com/api/webhooks/123/test-token';cfg.worldId='other';d._T={};assert(d:Configuration().enabled~=true)
            cfg.worldId='world';Environment.IsPublishedPlay=function()return false end;d._T={};assert(d:Configuration().enabled~=true)
            cfg.allowMaker=true;d._T={};assert(d:Configuration().enabled)''')

    def test_notification_excludes_all_diagnostics(self):
        self.lua.execute('''local lines={};for i=1,200 do table.insert(lines,'OPEN_SHOP|FAILED|'..i..'|1|0') end
            ticket.diagnosticsCompact=table.concat(lines,'\\n');ticket.serverEvidence={secret='NEVER_SEND'}
            local raw=d:Payload(ticket);local p=_HttpService:JSONDecode(raw)
            assert(#p.embeds==1 and not string.find(raw,'NEVER_SEND',1,true))
            assert(not string.find(raw,'OPEN_SHOP',1,true) and p.embeds[1].description==ticket.body)''')

    def test_channels_are_independent_and_exports_never_fall_back(self):
        self.lua.execute('''
            assert(d:Configuration().enabled and not d:ExportConfiguration().enabled)
            cfg.exportWebhook=cfg.webhook;d._T={};assert(not d:ExportConfiguration().enabled)
            cfg.exportWebhook='https://discord.com/api/webhooks/456/export-token';d._T={}
            assert(d:Configuration().webhook==cfg.webhook)
            assert(d:ExportConfiguration().webhook==cfg.exportWebhook)
            cfg.webhook='invalid';d._T={}
            assert(not d:Configuration().enabled and d:ExportConfiguration().enabled)
            cfg.exportWebhook='https://evil.test/export';d._T={};assert(not d:ExportConfiguration().enabled)
            cfg.worldId='other';d._T={};assert(not d:ExportConfiguration().enabled)
        ''')

    def test_incident_projection_is_bounded_and_excludes_raw_data(self):
        self.lua.execute('''
            local row=incidentRecord();row.mapName=string.rep('가',300)
            row.exceptionContext=string.rep('x',200)
            local raw=d:IncidentPayload(row);local p=_HttpService:JSONDecode(raw)
            assert(not string.find(raw,'NEVER_SEND',1,true) and string.find(raw,'"parse":[]',1,true))
            assert(p.embeds[1].title=='DungeonExplorers 접속 장애 알림')
            assert(p.embeds[1].fields[1].value==row.incidentId)
            local total=#p.embeds[1].title+#p.embeds[1].description+#p.embeds[1].footer.text
            for _,field in ipairs(p.embeds[1].fields) do
                assert(#field.value<=1024);total=total+#field.name+#field.value
            end
            assert(total<6000 and #p.embeds[1].fields<=25)
            row.stage='READ';row.outcome='CHECKING';d:QueueIncident(row)
            row.outcome='RECOVERED';d:QueueIncident(row)
            assert(d._T.incidentPending==nil)
            row.outcome='TERMINAL';d:QueueIncident(row);assert(#d._T.incidentPending==1)
        ''')

    def test_leave_save_failure_is_a_direct_alert_with_its_own_title(self):
        self.lua.execute('''
            local row=incidentRecord('leave','leave-profile');row.stage='LEAVE';row.outcome='UNRESOLVED'
            row.operation='USER_LEAVE';row.resolution='LEAVE_SAVE_FAILED';row.originEventType='WRITE_UNCERTAIN'
            d:QueueIncident(row);assert(#d._T.incidentPending==1)
            local p=_HttpService:JSONDecode(d:IncidentPayload(row))
            assert(p.embeds[1].title=='DungeonExplorers 퇴장 저장 실패 알림')
        ''')

    def test_protected_login_alerts_except_credit_exhaustion(self):
        self.lua.execute('''
            local row=incidentRecord('shell','new-profile');row.stage='LOAD';row.outcome='READ_ONLY'
            row.resolution='BOOTSTRAP_PAYLOAD_INCOMPLETE';d:QueueIncident(row);assert(#d._T.incidentPending==1)
            local p=_HttpService:JSONDecode(d:IncidentPayload(row))
            assert(p.embeds[1].title=='DungeonExplorers 로그인 보호 모드 진입 알림')
            row=incidentRecord('quota','quota-profile');row.stage='LOAD';row.outcome='READ_ONLY'
            row.resolution='BATCH_GET_1000005';d:QueueIncident(row);assert(#d._T.incidentPending==1)
        ''')

    def test_terminal_kick_and_disconnect_are_one_notification(self):
        self.lua.execute('''
            local row=incidentRecord('fatal');row.stage='TERMINAL';row.outcome='TERMINAL'
            d:QueueIncident(row);d:OnUpdate(0);assert(calls==1 and #d._T.incidentPending==0)
            row=incidentRecord('kick');row.operation='WORLD_ERROR_KICK';row.relatedIncidentId='fatal'
            _UtilLogic.ElapsedSeconds=1005;d:QueueIncident(row)
            row=incidentRecord('network');d:QueueIncident(row)
            assert(#d._T.incidentPending==0)
            row=incidentRecord('fatal','other-profile');d:QueueIncident(row)
            assert(#d._T.incidentPending==1)
            _UtilLogic.ElapsedSeconds=1011;d:QueueIncident(incidentRecord('new-disconnect'))
            assert(#d._T.incidentPending==2)
        ''')

    def test_incident_enqueue_is_memory_only_and_bounded(self):
        self.lua.execute('''
            _SharedStorageLogic.Get=function()error('queue must never read storage')end
            for i=1,105 do d:QueueIncident(incidentRecord('id-'..i,'p-'..i)) end
            assert(#d._T.incidentPending==100 and #d._T.incidentSeen==100 and calls==0)
            d:QueueIncident(incidentRecord('id-1','p-1'));assert(#d._T.incidentPending==100)
        ''')

    def test_incident_wakes_idle_worker_without_bypassing_send_spacing(self):
        self.lua.execute('''
            d._T.nextTick=1010
            d:QueueIncident(incidentRecord());assert(d._T.nextTick==1000)
            d:OnUpdate(0);assert(calls==1 and d._T.lastDeliveryAt==1000)
            _UtilLogic.ElapsedSeconds=1001;d:QueueIncident(incidentRecord('second','other'))
            assert(d._T.nextTick==1010);d:OnUpdate(0);assert(calls==1)
            _UtilLogic.ElapsedSeconds=1010;d:OnUpdate(0);assert(calls==2)
        ''')

    def test_rate_limit_defers_both_incidents_and_inquiries(self):
        self.lua.execute('''
            response='{"retry_after":120}'
            d:QueueIncident(incidentRecord());d:OnUpdate(0);assert(calls==1)
            d:Queue(key);d:QueueIncident(incidentRecord('other','other'))
            _UtilLogic.ElapsedSeconds=1119;d:OnUpdate(0);assert(calls==1)
            _UtilLogic.ElapsedSeconds=1120;response='{"id":"2345"}';d:OnUpdate(0)
            assert(calls==2 and _HttpService:JSONDecode(saved).discord.state=='SENT')
            _UtilLogic.ElapsedSeconds=1130;d:OnUpdate(0)
            assert(calls==3 and #d._T.incidentPending==1)
            _UtilLogic.ElapsedSeconds=1140;d:OnUpdate(0)
            assert(calls==4 and #d._T.incidentPending==0)
        ''')

    def test_incident_retry_does_not_hold_later_alerts(self):
        self.lua.execute('''
            response='THROW';d:QueueIncident(incidentRecord());d:OnUpdate(0)
            assert(calls==1 and #d._T.incidentPending==1 and d._T.incidentPending[1].nextAttempt==1060)
            d:QueueIncident(incidentRecord('other','other'));response='{"id":"2345"}'
            _UtilLogic.ElapsedSeconds=1010;d:OnUpdate(0)
            assert(calls==2 and #d._T.incidentPending==1)
            _UtilLogic.ElapsedSeconds=1060;d:OnUpdate(0)
            assert(calls==3 and #d._T.incidentPending==0)
        ''')

    def test_incident_retry_exhaustion_is_bounded(self):
        self.lua.execute('''
            response='THROW';d:QueueIncident(incidentRecord())
            for i=1,6 do
                _UtilLogic.ElapsedSeconds=d._T.incidentPending[1].nextAttempt
                assert(d:ProcessIncident(cfg))
            end
            assert(calls==6 and #d._T.incidentPending==0)
            d:QueueIncident(incidentRecord());assert(#d._T.incidentPending==0)
            response='{"code":10015}';d:QueueIncident(incidentRecord('invalid','other'));d:ProcessIncident(cfg)
            assert(calls==7 and #d._T.incidentPending==0)
        ''')

    def test_disconnect_burst_still_delivers_inquiries(self):
        self.lua.execute('''
            d:Queue(key)
            for i=1,5 do d:QueueIncident(incidentRecord('id-'..i,'p-'..i)) end
            d:OnUpdate(0);assert(calls==1 and #d._T.incidentPending==4)
            _UtilLogic.ElapsedSeconds=1010;d:OnUpdate(0)
            assert(calls==2 and _HttpService:JSONDecode(saved).discord.state=='SENT')
            _UtilLogic.ElapsedSeconds=1020;d:OnUpdate(0)
            assert(calls==3 and #d._T.incidentPending==3)
        ''')

    def test_missing_configuration_keeps_alert_pending(self):
        self.lua.execute('''
            cfg.enabled=false;d:QueueIncident(incidentRecord());d:OnUpdate(0)
            assert(calls==0 and #d._T.incidentPending==1)
            cfg.enabled=true;d._T.configUntil=0;_UtilLogic.ElapsedSeconds=1010;d:OnUpdate(0)
            assert(calls==1 and #d._T.incidentPending==0)
        ''')

    def test_transient_config_read_failure_recovers_on_the_next_worker_tick(self):
        self.lua.execute('''
            local get=_SharedStorageLogic.Get;local reads=0
            _SharedStorageLogic.Get=function(self,name,k)
                if name=='DE_SUPPORT_DISCORD_PRIVATE_V1' then
                    reads=reads+1
                    if reads==1 then return {ok=false,value='',nativeCode=1000004} end
                end
                return get(self,name,k)
            end
            d:QueueIncident(incidentRecord());d:OnUpdate(0)
            assert(calls==0 and reads==1 and #d._T.incidentPending==1)
            _UtilLogic.ElapsedSeconds=1010;d:OnUpdate(0)
            assert(reads==2 and calls==1 and #d._T.incidentPending==0, 'temporary read failure disabled notifications for five minutes')
        ''')

    def test_config_exception_backoff_is_bounded_and_success_resets_it(self):
        self.lua.execute('''
            local get=_SharedStorageLogic.Get;local reads=0
            _SharedStorageLogic.Get=function()reads=reads+1;error('PRIVATE_CONFIG_FAILURE')end
            for _,delay in ipairs({10,20,40,80,160,300,300}) do
                local now=_UtilLogic.ElapsedSeconds
                assert(d:Configuration().enabled~=true)
                assert(d._T.configUntil==now+delay)
                local before=reads;d:Configuration();assert(reads==before)
                _UtilLogic.ElapsedSeconds=d._T.configUntil
            end
            _SharedStorageLogic.Get=get
            assert(d:Configuration().enabled and d._T.configBackoff==0)
            d:OnEndPlay();assert(d._T.configBackoff==0)
        ''')

    def test_stale_config_and_exhaustion_never_send_or_retry_immediately(self):
        self.lua.execute('''
            local get=_SharedStorageLogic.Get;local reads=0
            _SharedStorageLogic.Get=function()
                reads=reads+1
                return {ok=true,stale=true,value=_HttpService:JSONEncode(cfg),nativeCode=1000005}
            end
            d:QueueIncident(incidentRecord());d:OnUpdate(0)
            assert(calls==0 and reads==1 and d._T.configUntil==1060)
            _UtilLogic.ElapsedSeconds=1059;d:OnUpdate(0);assert(calls==0 and reads==1)
            _SharedStorageLogic.Get=get;_UtilLogic.ElapsedSeconds=1070;d:OnUpdate(0)
            assert(calls==1 and #d._T.incidentPending==0)
        ''')

    def test_explicitly_missing_or_disabled_config_keeps_long_cache(self):
        self.lua.execute('''
            local reads=0
            _SharedStorageLogic.Get=function()reads=reads+1;return {ok=true,value=''}end
            d:ReadConfiguration();assert(d._T.configUntil==1300)
            _UtilLogic.ElapsedSeconds=1010;d:ReadConfiguration();assert(reads==1)
            _UtilLogic.ElapsedSeconds=1300
            _SharedStorageLogic.Get=function()
                cfg.enabled=false;return {ok=true,value=_HttpService:JSONEncode(cfg)}
            end
            assert(d:Configuration().enabled~=true and d._T.configUntil==1600)
        ''')

    def test_inquiry_discovery_failure_does_not_block_incidents(self):
        self.lua.execute('''
            d._T.incidentTurn=false;d._T.discoverAfter=0
            d.Discover=function()error('discovery unavailable')end
            d:QueueIncident(incidentRecord());d:OnUpdate(0)
            assert(calls==1 and #d._T.incidentPending==0)
        ''')

    def test_late_delivery_cannot_change_next_runtime_queue(self):
        self.lua.execute('''
            d:QueueIncident(incidentRecord())
            _HttpService.PostAndWait=function()
                calls=calls+1;d:OnEndPlay();d:QueueIncident(incidentRecord('next','next'))
                d._T.busy=true
                return '{"retry_after":120}'
            end
            d:OnUpdate(0)
            assert(#d._T.incidentPending==1 and d._T.incidentPending[1].id=='next')
            assert(d._T.incidentPending[1].attempts==0 and d._T.deliveryNotBefore==0)
            assert(d._T.busy and d._T.incidentTurn==nil)
        ''')

    def test_late_config_read_cannot_restore_old_secret_cache(self):
        self.lua.execute('''
            local newer={enabled=true,webhook='https://discord.com/api/webhooks/456/new-token'}
            _SharedStorageLogic.Get=function()
                d:OnEndPlay();d._T.config=newer;d._T.configUntil=2000
                return {ok=true,value=_HttpService:JSONEncode(cfg)}
            end
            local result=d:ReadConfiguration()
            assert(result.enabled~=true, 'old runtime configuration became active')
            assert(d._T.config==newer and d._T.configUntil==2000)
        ''')

    def test_late_discovery_result_cannot_enqueue_into_next_runtime(self):
        self.lua.execute('''
            local nextKey='ticket:next:1234567890123456'
            d.ReadDiscoveryPage=function()
                d:OnEndPlay();d:Queue(nextKey)
                return {ok=true,rows={key},finished=true}
            end
            d:Discover()
            assert(#d._T.pending==1 and d._T.pending[1]==nextKey, 'old discovery populated the next runtime')
            assert(d._T.discoverAfter==nil or d._T.discoverAfter==0)
        ''')

    def test_late_native_page_open_cannot_restore_discovery_cursor(self):
        self.lua.execute('''
            local nextScan={pages={newRuntime=true},offset=1}
            _SupportInquiryStorageLogic={StorageName='DE_SUPPORT_INQUIRIES_V1'}
            _DataStorageService={GetGlobalDataStorage=function()
                return {GetPagesAndWait=function()
                    d:OnEndPlay();d._T.discovery=nextScan
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()return {}end}
                end}
            end}
            local result=d:ReadDiscoveryPage(1)
            assert(result.ok~=true and d._T.discovery==nextScan, 'late page result replaced the next runtime cursor')
        ''')

    def test_late_native_page_advance_cannot_clear_next_runtime_cursor(self):
        self.lua.execute('''
            local nextScan={pages={newRuntime=true},offset=1}
            d._T.discovery={offset=1,pages={IsLastPage=false,GetCurrentPageDatas=function()return {}end,
                LoadNextPageAndWait=function()
                    d:OnEndPlay();d._T.discovery=nextScan;return 7
                end,MoveToNextPageAndWait=function()error('obsolete page advanced')end}}
            local result=d:ReadDiscoveryPage(1)
            assert(result.ok~=true and d._T.discovery==nextScan, 'old read failure cleared the next runtime cursor')
        ''')

    def test_terminal_notice_also_describes_in_game_save_failure(self):
        self.lua.execute('''
            local row=incidentRecord();row.outcome='TERMINAL';row.operation='PURCHASE_SHOP'
            row.resolution='ATOMIC_COMMIT_UNCERTAIN'
            local body=_HttpService:JSONDecode(d:IncidentPayload(row)).embeds[1]
            assert(not string.find(body.description,'로딩',1,true), 'save failure was mislabeled as login failure')
        ''')

    def test_write_uncertain_title_is_distinct_from_login_failure(self):
        self.lua.execute('''
            local row=incidentRecord();row.outcome='TERMINAL';row.originEventType='WRITE_UNCERTAIN'
            row.requestKind='PickLeagueRewardChest';row.nativeWriteCode=1000001;row.confirmationReadCode=1000006
            row.terminalTransitionLocation='Shared/Persistence/PlayerDBManagerComponent.mlua:851'
            local body=_HttpService:JSONDecode(d:IncidentPayload(row)).embeds[1]
            assert(string.find(body.title,'저장 결과 미확정',1,true))
            local requestFound=false
            for _,field in ipairs(body.fields) do
              if field.name=='원인 / 요청 종류' then requestFound=string.find(field.value,'PickLeagueRewardChest',1,true)~=nil end
            end
            assert(requestFound)
        ''')

    def test_late_inquiry_read_cannot_start_delivery_in_next_runtime(self):
        self.lua.execute('''
            local before=saved;local claims=0
            _SharedStorageLogic.Get=function()
                d:OnEndPlay();return {ok=true,value=before}
            end
            _SharedStorageLogic.CompareAndSwap=function()claims=claims+1;return {ok=true}end
            d:Process(key,cfg)
            assert(calls==0 and claims==0 and saved==before, 'obsolete inquiry read started a delivery')
        ''')

    def test_late_inquiry_claim_cannot_start_http_after_cleanup(self):
        self.lua.execute('''
            _SharedStorageLogic.CompareAndSwap=function(_,_,_,old,new)
                assert(saved==old);saved=new;d:OnEndPlay();return {ok=true}
            end
            d:Process(key,cfg)
            assert(calls==0 and _HttpService:JSONDecode(saved).discord.state=='SENDING', 'obsolete claim started HTTP')
        ''')


if __name__ == '__main__':
    unittest.main()
