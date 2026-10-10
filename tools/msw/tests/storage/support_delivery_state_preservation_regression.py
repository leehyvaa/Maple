"""Inquiry discovery/notification share readable-state and preservation contracts.

The actual Process/CAS/discovery bodies run with detached storage and delivery
ports. Native HTTP is forbidden by this fixture; no external messages are sent.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SupportDeliveryStatePreservationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('SupportInquiryPolicyLogic', 'SupportInquiryStorageLogic', 'SupportDiscordStorageLogic'):
            self.h.load_class(name)
        self.h.lua.execute('''
            port=_SupportDiscordStorageLogic;now=1800000000000;calls=0;writes=0;conflict=false
            key='ticket:profile:1234567890123456'
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _PresentationCopyCatalogLogic={Text=function(_,value)return value end}
            Environment.IsPublishedPlay=function()return true end
            _HttpService.PostAndWait=function()error('Native HTTP is forbidden in this fixture')end
            reply={ok=true,messageId='123'}
            port.Deliver=function(_,cfg,payload)calls=calls+1;return reply end
            _SharedStorageLogic={Get=function()return {ok=true,stale=stale,value=saved}end,
                CompareAndSwap=function(_,storage,item,expected,nextRaw)
                    assert(storage=='DE_SUPPORT_INQUIRIES_V1' and item==key and expected==saved)
                    if conflict then return {ok=false} end
                    local nextTicket=_HttpService:JSONDecode(nextRaw)
                    if nextTicket.discord.state=='SENDING' then
                        assert(nextTicket.discord.messageId==nil,'a new attempt must clear the previous message ID')
                    end
                    writes=writes+1;saved=nextRaw;return {ok=true}
                end}
            _DataStorageService={GetGlobalDataStorage=function()return {
                GetPagesAndWait=function()return 0,{IsLastPage=true,GetCurrentPageDatas=function()
                    return {{KeyInfo={Key=key},Value=saved}}
                end}end}
            end}
            function fixture()
                return {schemaVersion=1,ticketId=key,profileCode='profile',category='BUG',body='detached',
                    noticeVersion=7,expiresAtUtcMs=now+1000000,unknown={keep='envelope'},
                    discord={state='PENDING',attempts=0,nextAttemptAtUtcMs=0,unknown={keep='delivery'}}}
            end
            function store(ticket)
                saved=_HttpService:JSONEncode(ticket);calls=0;writes=0;port._T={}
            end
        ''')

    def test_unsupported_ticket_or_delivery_state_is_not_discovered_claimed_or_overwritten(self):
        self.h.lua.execute('''
            for _,variant in ipairs({'ticket-future','branch-future','unknown-state','wrong-key'}) do
                local ticket=fixture()
                if variant=='ticket-future' then ticket.schemaVersion=2 end
                if variant=='branch-future' then ticket.discord.schemaVersion=2 end
                if variant=='unknown-state' then ticket.discord.state='FUTURE_ACK' end
                if variant=='wrong-key' then ticket.ticketId='ticket:other:1234567890123456' end
                store(ticket)
                local before=saved
                local discovered=port:ReadDiscoveryPage(5)
                assert(discovered.ok and #discovered.rows==0,'unsupported stored evidence became a ready notification')
                port:Process(key,{})
                assert(saved==before and writes==0 and calls==0,'notification overwrote or sent unsupported evidence')
            end
        ''')

    def test_known_transition_keeps_unknown_delivery_fields_and_current_optional_header(self):
        self.h.lua.execute('''
            for _,version in ipairs({'legacy',1}) do
                local ticket=fixture();ticket.discord.messageId='previous-attempt'
                if version==1 then ticket.discord.schemaVersion=1 end
                store(ticket)
                port:Process(key,{})
                local cold=_HttpService:JSONDecode(saved)
                assert(cold.discord.state=='SENT' and cold.discord.attempts==1 and cold.discord.messageId=='123')
                assert(cold.unknown.keep=='envelope' and cold.discord.unknown.keep=='delivery',
                    'replacing the delivery branch discarded stored unknown fields')
                if version==1 then assert(cold.discord.schemaVersion==1) else assert(cold.discord.schemaVersion==nil) end
                local before=saved
                port._T={};port:Process(key,{})
                assert(saved==before and writes==2 and calls==1,'cold retry must honor SENT evidence')
            end
        ''')

    def test_invalid_attempt_or_schedule_cannot_become_a_default_or_retry(self):
        self.h.lua.execute('''
            for _,field in ipairs({'attempts','nextAttemptAtUtcMs'}) do
                local invalid={false,'2',-1,9007199254740992}
                if field=='attempts' then table.insert(invalid,0.5) end
                for _,value in ipairs(invalid) do
                    local ticket=fixture();ticket.discord[field]=value;store(ticket)
                    local before=saved
                    local ok=pcall(function()port:Process(key,{})end)
                    assert(ok and saved==before and writes==0 and calls==0,'invalid stored state reached a transition')
                    port._T={}
                    local discovered=port:ReadDiscoveryPage(5)
                    assert(discovered.ok and #discovered.rows==0,'discovery used a different state contract')
                end
            end
        ''')

    def test_fractional_retry_delay_written_by_the_existing_producer_remains_readable(self):
        self.h.lua.execute('''
            store(fixture());reply={ok=false,retrySeconds=120.1234}
            port:Process(key,{})
            local cold=_HttpService:JSONDecode(saved)
            assert(cold.discord.state=='RETRY' and cold.discord.nextAttemptAtUtcMs==now+120123.4)
            now=math.ceil(cold.discord.nextAttemptAtUtcMs)+1
            port._T={};reply={ok=true,messageId='456'}
            port:Process(key,{})
            assert(calls==2 and writes==4 and _HttpService:JSONDecode(saved).discord.state=='SENT',
                'a supported producer deadline became unreadable on cold retry')
        ''')

    def test_retry_limit_uses_the_same_validated_policy_at_admission_and_completion(self):
        self.h.lua.execute('''
            port:GetPolicy().DISCORD_MAX_ATTEMPTS=10
            local ticket=fixture();ticket.discord.attempts=6;store(ticket)
            port:Process(key,{})
            assert(calls==1 and _HttpService:JSONDecode(saved).discord.attempts==7,
                'a literal admission limit disagreed with the policy completion limit')
            port:GetPolicy().DISCORD_MAX_ATTEMPTS=3
            ticket=fixture();ticket.discord.attempts=3;store(ticket)
            port:Process(key,{})
            local cold=_HttpService:JSONDecode(saved)
            assert(calls==0 and writes==1 and cold.discord.state=='BLOCKED' and cold.discord.attempts==3)
            assert(cold.discord.unknown.keep=='delivery')
        ''')

    def test_supported_legacy_defaults_conflict_stale_wait_and_retry_keep_existing_contract(self):
        self.h.lua.execute('''
            local ticket=fixture();ticket.discord.attempts=nil;ticket.discord.nextAttemptAtUtcMs=nil
            store(ticket)
            stale=true;port:Process(key,{});assert(calls==0 and writes==0)
            stale=false;conflict=true;port:Process(key,{});assert(calls==0 and writes==0)
            conflict=false;reply={ok=false,retrySeconds=120};port:Process(key,{})
            local cold=_HttpService:JSONDecode(saved)
            assert(cold.discord.state=='RETRY' and cold.discord.attempts==1)
            assert(cold.discord.nextAttemptAtUtcMs==now+120000 and cold.discord.unknown.keep=='delivery')
            local before=saved
            port._T={};port:Process(key,{});assert(saved==before and calls==1 and writes==2)
            now=now+120001;reply={ok=true,messageId='456'};port:Process(key,{})
            cold=_HttpService:JSONDecode(saved)
            assert(cold.discord.state=='SENT' and cold.discord.attempts==2 and cold.discord.messageId=='456')
            assert(cold.discord.unknown.keep=='delivery' and calls==2 and writes==4)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
