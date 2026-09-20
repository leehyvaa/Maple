"""Execute the authored inquiry policy/application with isolated storage ports."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class SupportInquiryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ['SupportInquiryPolicyLogic', 'SupportInquiryApplicationLogic', 'SupportDiagnosticLogic']:
            self.h.load_class(name)
        self.lua.execute('''
            now=100000; reads=0; writes=0; tickets={}; allowed=true; audits=true; revoke=false
            owner={PlayerComponent={ProfileCode='real_profile',UserId='actual_user'},_T={}}
            owner.GetComponent=function(self) return self end
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _OperatorAccountInspectionLogic={IsProfileCode=function(_,v)return v=='real_profile' end}
            _SupportInquiryStorageLogic={
                Read=function(_,key) reads=reads+1; return {ok=true,ticket=tickets[key]} end,
                Write=function(_,ticket) writes=writes+1;tickets[ticket.ticketId]=ticket;return {ok=true,code='OK'} end,
                List=function() if revoke then allowed=false end;return {ok=true,rows={{}}} end}
            _OperatorAuthorizationLogic={HasCapability=function()return allowed end}
            _OperatorAuditStorageLogic={Record=function(_,user,action,key,ok,code)
                assert(type(ok)=='boolean' and code=='ATTEMPT');return {ok=audits} end}
            request='12345678-1234-1234-1234-123456789012'
            data={category='BUG',body='synthetic report',noticeAccepted=true,attachDiagnostics=false,
                profileCode='spoofed',diagnostics={{action='OPEN_SHOP',status='OPEN',secondsAgo=1,email='private'}}}
        ''')

    def test_server_identity_and_opt_out(self):
        self.lua.execute('''local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            assert(r.ok and writes==1)
            local t=tickets[r.ticketId]
            assert(t.profileCode=='real_profile' and t.diagnosticsCompact=='' and t.diagnosticSummary==nil and t.expiresAtUtcMs==now+2592000000)
        ''')

    def test_allowlist_discards_untrusted_fields(self):
        self.lua.execute('''data.attachDiagnostics=true
            table.insert(data.diagnostics,{action='email_private',status='OPEN',secondsAgo=1})
            table.insert(data.diagnostics,{action='OPEN_SHOP',status='OPEN',secondsAgo=7201})
            table.insert(data.diagnostics,{action='OPEN_SHOP',status='private',secondsAgo=1})
            local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            local rows=_SupportInquiryPolicyLogic:DecodeCompact(tickets[r.ticketId].diagnosticsCompact)
            assert(#rows==1 and rows[1].email==nil and rows[1].profileCode==nil)
        ''')

    def test_retry_keeps_original_record(self):
        self.lua.execute('''local a=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            data.body='changed'; local b=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            assert(a.ok and b.ok and writes==1 and tickets[a.ticketId].body=='synthetic report')
        ''')

    def test_invalid_or_unconsented_never_reads_storage(self):
        self.lua.execute('''data.noticeAccepted=false
            assert(not _SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).ok)
            data.noticeAccepted=true;data.body=string.rep('a',1801)
            assert(not _SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).ok)
            data.body=' ';assert(not _SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).ok)
            data.body='ok';data.category='MALICIOUS';assert(not _SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).ok)
            assert(reads==0 and writes==0)
        ''')

    def test_second_distinct_submission_is_throttled(self):
        self.lua.execute('''assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).ok)
            local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request..'b',data)
            assert(r.code=='RATE_LIMITED' and writes==1)
        ''')

    def test_privileged_reads_fail_closed(self):
        self.lua.execute('''allowed=false
            assert(_SupportInquiryApplicationLogic:ReadForOperator(owner,owner._T,'READ','ticket:other:123').code=='FORBIDDEN')
            allowed=true;audits=false
            assert(_SupportInquiryApplicationLogic:ReadForOperator(owner,owner._T,'READ','ticket:other:123').code=='AUDIT_FAILED')
            assert(reads==0)
            audits=true;revoke=true
            assert(_SupportInquiryApplicationLogic:ReadForOperator(owner,owner._T,'LIST','').code=='FORBIDDEN')
        ''')

    def test_diagnostic_count_age_and_session_clear(self):
        self.lua.execute('''_UtilLogic={ElapsedSeconds=10}
            for i=1,50 do _SupportDiagnosticLogic:Record('OPEN_SHOP','OPEN') end
            assert(#_SupportDiagnosticLogic:Snapshot()==1 and _SupportDiagnosticLogic:Snapshot()[1].count==50)
            _UtilLogic.ElapsedSeconds=7211; _SupportDiagnosticLogic:OnUpdate(31)
            assert(#_SupportDiagnosticLogic.Entries==0 and _SupportDiagnosticLogic.ExpiredEvents==50)
            _SupportDiagnosticLogic:OnEndPlay()
            assert(#_SupportDiagnosticLogic.Entries==0 and _SupportDiagnosticLogic.ExpiredEvents==0)
        ''')

    def test_navigation_flood_preserves_failures_and_payment_with_wire_limit(self):
        self.h.load_class('RequestPayloadCodecLogic')
        self.lua.execute('''_UtilLogic={ElapsedSeconds=0}
            _CoreSchemaLogic={IsFiniteInteger=function(_,x,lo,hi)return type(x)=='number' and x==math.floor(x) and x>=lo and x<=hi end}
            local d=_SupportDiagnosticLogic
            d:Record('ClaimResult','FAILED');d:Record('PAYMENT_PROMPT','REQUEST')
            for i=1,1000 do _UtilLogic.ElapsedSeconds=i;d:Record(i%2==0 and 'OPEN_SHOP' or 'OPEN_MANUAL','OPEN') end
            local memory=d:Snapshot(); assert(#memory==500 and d.EvictedEvents==502)
            local capture=d:Capture(); assert(#capture.compact<=9000 and capture.omittedEvents>0)
            assert(capture.rows[1].action=='ClaimResult' and capture.rows[2].action=='PAYMENT_PROMPT')
            local raw=_HttpService:JSONEncode({category='BUG',body=string.rep('한',600),noticeAccepted=true,
                attachDiagnostics=true,diagnosticFormat=2,diagnosticsCompact=capture.compact,
                diagnosticSummary={omittedEvents=capture.omittedEvents,evictedEvents=capture.evictedEvents,expiredEvents=0}})
            assert(#raw<=16384 and _RequestPayloadCodecLogic:DecodeRequestJson(raw)~=nil)
        ''')

    def test_repeat_group_has_bounded_span_and_does_not_swallow_old_history(self):
        self.lua.execute('''_UtilLogic={ElapsedSeconds=0}
            local d=_SupportDiagnosticLogic
            for i=0,120 do _UtilLogic.ElapsedSeconds=i;d:Record('OPEN_SHOP','OPEN') end
            local rows=d:Snapshot()
            assert(#rows==2 and rows[1].count==61 and rows[1].spanSeconds==60 and rows[2].count==60)
            _UtilLogic.ElapsedSeconds=7201;d:Prune()
            assert(#d.Entries==1 and d.ExpiredEvents==61)
        ''')

    def test_compact_attachment_reconstructs_only_allowed_fields(self):
        self.lua.execute('''data.attachDiagnostics=true;data.diagnosticFormat=2
            data.diagnosticsCompact='ClaimResult|FAILED|5|3|2\\nprivate_email|OK|0|1|0\\nOPEN_SHOP|OPEN|9000|1|0'
            data.diagnosticSummary={omittedEvents=12,evictedEvents=0/0,expiredEvents=-1,email='NEVER'}
            data.serverRecords={gold=999999};data.diagnosticSource='SERVER_PERSISTED'
            local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            local t=tickets[r.ticketId]
            assert(t.diagnosticsCompact=='ClaimResult|FAILED|5|3|2')
            assert(t.diagnosticSource=='CLIENT_UNVERIFIED_SESSION' and t.serverRecords==nil)
            assert(t.diagnosticSummary.omittedEvents==12 and t.diagnosticSummary.evictedEvents==0
                and t.diagnosticSummary.expiredEvents==0 and t.diagnosticSummary.email==nil)
        ''')

    def test_native_key_limit_rejects_before_storage(self):
        self.lua.execute('''
            assert(_SupportInquiryPolicyLogic:IsTicketKey('ticket:a:'..string.rep('x',91)))
            assert(not _SupportInquiryPolicyLogic:IsTicketKey('ticket:a:'..string.rep('x',92)))
            owner.PlayerComponent.ProfileCode=string.rep('p',64)
            _OperatorAccountInspectionLogic.IsProfileCode=function()return true end
            assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).code=='INVALID_INPUT')
            assert(reads==0 and writes==0)
        ''')

class InquiryStorageTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.lua=self.h.lua
        self.h.load_class('SupportInquiryPolicyLogic')
        self.h.load_class('SupportInquiryStorageLogic')
        self.lua.execute('''
            code=0;raw='';written={};deleted={};now=1000;writeCode=0
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_SUPPORT_INQUIRIES_V1')
                return {GetAndWait=function()return code,raw end,
                    SetByInfoAndWait=function(_,key,value)assert(key.Tag=='inquiry');written[key.Key]=value;raw=value;return writeCode end,
                    DeleteAndWait=function(_,key)deleted[key]=true;return 0 end,
                    GetPagesAndWait=function()return 0,pages end}
            end}
            ticket={schemaVersion=1,ticketId='ticket:abc:1234567890123456',body='test',expiresAtUtcMs=10000}
        ''')

    def test_both_native_missing_encodings(self):
        self.lua.execute('''assert(_SupportInquiryStorageLogic:Read(ticket.ticketId).missing)
            code=1000002;assert(_SupportInquiryStorageLogic:Read(ticket.ticketId).missing)
            code=42;assert(not _SupportInquiryStorageLogic:Read(ticket.ticketId).ok)
            code=0;raw='{bad';assert(_SupportInquiryStorageLogic:Read(ticket.ticketId).code=='INVALID_STORAGE')
        ''')

    def test_lost_ack_readback_and_tagged_write(self):
        self.lua.execute('''writeCode=42
            assert(_SupportInquiryStorageLogic:Write(ticket).ok)
            assert(written[ticket.ticketId]~=nil)
            local read=_SupportInquiryStorageLogic:Read(ticket.ticketId)
            assert(read.ok and read.code=='OK' and read.ticket.body=='test')
        ''')

    def test_expired_records_are_physically_deleted(self):
        self.lua.execute('''ticket.expiresAtUtcMs=now-1
            pages={IsLastPage=true,GetCurrentPageDatas=function()return {
                {KeyInfo={Key=ticket.ticketId},Value=_HttpService:JSONEncode(ticket)}}end}
            _SupportInquiryStorageLogic:SweepExpired()
            assert(deleted[ticket.ticketId] and _SupportInquiryStorageLogic._T.sweepPages==nil)
        ''')

    def test_page_filters_expired_and_cursor_is_owner_bound(self):
        self.lua.execute('''local items={}
            for i=1,7 do table.insert(items,{Value=_HttpService:JSONEncode({schemaVersion=1,
                ticketId='ticket:abc:entry'..i,expiresAtUtcMs=i==1 and now-1 or now+1,category='BUG',createdAtUtcMs=now})}) end
            pages={IsLastPage=true,GetCurrentPageDatas=function()return items end}
            local owner={_T={}};owner.GetComponent=function(self)return self end
            local first=_SupportInquiryStorageLogic:List(owner,'')
            assert(first.ok and #first.rows==5 and first.cursor~='')
            assert(_SupportInquiryStorageLogic:List({_T={},GetComponent=function(self)return self end},first.cursor).code=='CURSOR_EXPIRED')
            local second=_SupportInquiryStorageLogic:List(owner,first.cursor)
            assert(second.ok and #second.rows==1 and second.cursor=='')
        ''')

class InquiryBridgeTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.lua=self.h.lua
        self.h.load_class('GameRequestBridgeSupportInquiryLogic')
        self.lua.execute('''
            bridge={Entity={},_T={privateServerState=true}}; calls=0
            _RequestPayloadCodecLogic={DecodeRequestJson=function()return {} end}
            _SupportInquiryApplicationLogic={Submit=function(_,owner,state)
                assert(owner==bridge.Entity and state==bridge._T and state.privateServerState)
                calls=calls+1;return reply end}
        ''')

    def test_success_and_malformed_reply_are_safe(self):
        self.lua.execute('''reply={ok=true,code='OK',ticketId='receipt'}
            assert(_GameRequestBridgeSupportInquiryLogic:Process(bridge,'SUBMIT','{}','req').ticketId=='receipt')
            reply={ok=true}
            assert(_GameRequestBridgeSupportInquiryLogic:Process(bridge,'SUBMIT','{}','req').code=='SUPPORT_UNAVAILABLE')
        ''')

    def test_storage_exception_does_not_escape_request_queue(self):
        self.lua.execute('''_SupportInquiryApplicationLogic.Submit=function()error('storage offline')end
            local r=_GameRequestBridgeSupportInquiryLogic:Process(bridge,'SUBMIT','{}','req')
            assert(not r.ok and r.code=='SUPPORT_UNAVAILABLE')
        ''')

if __name__=='__main__': unittest.main()
