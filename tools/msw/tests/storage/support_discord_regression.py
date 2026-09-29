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
            _UtilLogic={ElapsedSeconds=1000}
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
        ''')

    def test_success_and_durable_dedup(self):
        self.lua.execute('''d:Process(key,cfg);assert(calls==1)
            assert(_HttpService:JSONDecode(saved).discord.state=='SENT')
            d._T={};d:Process(key,cfg);assert(calls==1)
            assert(string.find(payload,'"parse":[]',1,true))
            assert(not string.find(payload,'OPEN_SHOP',1,true))''')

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


if __name__ == '__main__':
    unittest.main()
