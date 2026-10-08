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
        self.h.load_class('DimensionCrystalSplitLogic')
        self.h.load_class('OperatorProfileCodeLogic')
        self.lua = self.h.lua
        for name in ['MasterDataValueLogic', 'OperatorAccountInspectionLogic', 'SupportCaseEvidenceLogic', 'SupportInquiryPolicyLogic', 'SupportInquiryArchiveStorageLogic', 'SupportInquiryApplicationLogic', 'SupportDiagnosticLogic']:
            self.h.load_class(name)
        self.lua.execute('''
            now=100000; reads=0; writes=0; tickets={}; allowed=true; audits=true; revoke=false
            owner={PlayerComponent={ProfileCode='real_profile',UserId='actual_user'},_T={}}
            owner.GetComponent=function(self) return self end
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _OperatorAccountInspectionLogic={IsProfileCode=function() return true end}
            _CoreSchemaLogic={IsFiniteInteger=function(_,x,a,b)return type(x)=='number' and x==math.floor(x) and x>=a and x<=b end}
            _OperatorAccountInspectionLogic.IsProfileCode=function(_,v)return v=='real_profile' end
            _SupportInquiryStorageLogic={
                Read=function(_,key) reads=reads+1; return {ok=true,ticket=tickets[key]} end,
                Write=function(_,ticket) writes=writes+1;tickets[ticket.ticketId]=ticket;return {ok=true,code='OK'} end,
                List=function() if revoke then allowed=false end;return {ok=true,rows={{}}} end}
            _OperatorAuthorizationLogic={HasCapability=function()return allowed end}
            _OperatorAuditStorageLogic={Record=function(_,user,action,key,ok,code)
                assert(type(ok)=='boolean' and code=='ATTEMPT');return {ok=audits} end}
            request='12345678-1234-1234-1234-123456789012'
            data={category='BUG',body='synthetic report',noticeAccepted=true,noticeVersion=6,attachDiagnostics=false,
                profileCode='spoofed',diagnostics={{action='OPEN_SHOP',status='OPEN',secondsAgo=1,email='private'}}}
        ''')

    def test_combined_consent_version_seven_requires_and_preserves_attachment(self):
        self.lua.execute('''
            data.noticeVersion=7
            assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).code=='INVALID_INPUT')
            data.attachDiagnostics=true; data.noticeAccepted=false
            assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).code=='INVALID_INPUT')
            data.noticeAccepted=true
            local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            assert(r.ok and tickets[r.ticketId].noticeVersion==7 and tickets[r.ticketId].attached)
        ''')

    def test_server_identity_and_opt_out(self):
        self.lua.execute('''local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            assert(r.ok and writes==1)
            local t=tickets[r.ticketId]
            assert(t.profileCode=='real_profile' and t.diagnosticsCompact=='' and t.diagnosticSummary==nil and t.expiresAtUtcMs==now+2592000000)
        ''')

    def test_incident_time_survives_opt_out_retry_and_submission_export(self):
        self.lua.execute('''data.incidentTime='약 5분 전';data.clientCapturedAtUtcMs=99900
            local a=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            local t=tickets[a.ticketId]
            assert(t.incidentTime=='약 5분 전' and t.clientCapturedAtUtcMs==nil)
            data.incidentTime='changed'
            assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).ok)
            assert(tickets[a.ticketId].incidentTime=='약 5분 전')
            local b=_SupportCaseEvidenceLogic:BuildSubmission(t)
            assert(b.inquiry.incidentTime=='약 5분 전')
        ''')

    def test_invalid_incident_and_clock_rejected_before_storage(self):
        self.lua.execute('''
            for _,value in ipairs({false,{},241,string.rep('a',241)}) do
                data.incidentTime=value
                assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).code=='INVALID_INPUT')
            end
            data.incidentTime=''
            for _,value in ipairs({false,{},'1',-1,0,0/0,math.huge,1.5}) do
                data.clientCapturedAtUtcMs=value
                assert(_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data).code=='INVALID_INPUT')
            end
            assert(reads==0 and writes==0)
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
            local capture=d:Capture(); assert(#capture.rows==500 and capture.omittedEvents==0)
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

class DetailedDiagnosticTests(unittest.TestCase):
    setUp = SupportInquiryTests.setUp
    def test_request_timeout_late_response_roundtrip_and_cleanup(self):
        self.lua.execute('''_UIScreenStateLogic={CurrentScreen='MAILBOX'}
            _MailboxUILogic={CurrentSource='GENERAL'}
            _ManualExplorationLogic={ContentVersion='1.2',BalanceVersion='B1'}
            local d=_SupportDiagnosticLogic;_UtilLogic.ElapsedSeconds=100
            d:ObserveTab('MAILBOX','GENERAL')
            assert(d:BeginRequest('ClaimGeneralMail','request-001','MAIL','mail-001')=='request-001')
            _UtilLogic.ElapsedSeconds=113;d:PollRequests()
            assert(#d.Entries==2 and d.Entries[2].status=='TIMEOUT')
            _UtilLogic.ElapsedSeconds=114
            d:ObserveResult('ClaimGeneralMail',{clientActionId='request-001',ok=true,code='OK'})
            assert(#d.Entries==3 and next(d.Pending)==nil)
            local a=d:Capture();local rows=_SupportInquiryPolicyLogic:DecodeCompact(a.compact)
            assert(rows[1].phase=='SENT' and rows[2].phase=='TIMEOUT' and rows[3].phase=='LATE_RESPONSE')
            assert(rows[3].elapsedMs==14000 and rows[3].subjectId=='mail-001' and rows[3].tab=='GENERAL')
            data.attachDiagnostics=true;data.diagnosticFormat=3;data.diagnosticsCompact=a.compact
            local r=_SupportInquiryApplicationLogic:Submit(owner,owner._T,request,data)
            local saved=_SupportInquiryPolicyLogic:DecodeCompact(tickets[r.ticketId].diagnosticsCompact)
            assert(#saved==3 and saved[3].requestId=='request-001' and tickets[r.ticketId].diagnosticFormat==3)
            d:OnEndPlay();assert(next(d.Pending)==nil and #d.Entries==0)
        ''')

    def test_details_are_bounded_and_requests_never_coalesce(self):
        self.lua.execute('''local d=_SupportDiagnosticLogic;_UtilLogic.ElapsedSeconds=100
            d:RecordDetail('ClaimResult','FAILED',{requestId='req-1',code='RESOURCE_LOW',subjectId='run-1',password='SECRET',payloadJson='SECRET'})
            d:RecordDetail('ClaimResult','FAILED',{requestId='req-2',code='RESOURCE_LOW',subjectId='run-1'})
            d:RecordDetail('ClaimResult','FAILED',{requestId='req-2',code='RESOURCE_LOW',subjectId='run-1'})
            assert(#d.Entries==3)
            local a=d:Capture();assert(not string.find(a.compact,'SECRET',1,true))
            local invalid=_SupportInquiryPolicyLogic:CleanDetail({requestId=string.rep('x',121),code='private text @ email',elapsedMs=0/0})
            assert(invalid.requestId==nil and invalid.code==nil and invalid.elapsedMs==0)
            for i=1,1000 do d:RecordDetail('ClaimResult','FAILED',{requestId='id-'..i,code='FAIL',subjectId='run-'..i}) end
            a=d:Capture();assert(#d.Entries==500 and #a.rows==500 and a.omittedEvents==0)
        ''')

class EconomicEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('DimensionCrystalSplitLogic')
        self.h.load_class('OperatorProfileCodeLogic'); self.lua=self.h.lua
        for name in ['PlayerResourceSupportLogic','CommerceEntitlementDomainLogic','CommerceShopPurchaseSupportLogic']:
            self.h.load_class(name)

    def test_shop_receipt_uses_original_amount_and_dedupes(self):
        self.lua.execute('''_EntitlementStateDomainLogic={EnsureData=function()return {ok=true}end}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function()return 64 end
            product={productId='cosmetic_1',currencyKey='meso',price=100,quantity=1,grantKind='COSMETIC',
                cosmeticId='hat',grantLabel='hat',maxOrderQuantity=1}
            _MonetizationCatalogLogic={FindShopProduct=function()return product end}
            local d={schemaVersion=4,dataVersion=1,wallet={meso=1000},appliedOps={schemaVersion=1},
                appliedOpOrder={},convenience={cosmetics={}}}
            local r=_CommerceEntitlementDomainLogic:PurchaseShopProductState(d,{}, {},'cosmetic_1',1,'shop-v1:req-1',1000)
            assert(r.ok and d.wallet.meso==900 and #d.supportReceipts==1)
            local receipt=d.supportReceipts[1]
            assert(receipt.totalPrice==100 and receipt.quantity==1 and receipt.requestId=='shop-v1:req-1')
            product.price=200
            r=_CommerceEntitlementDomainLogic:PurchaseShopProductState(d,{}, {},'cosmetic_1',1,'shop-v1:req-1',2000)
            assert(r.ok and r.duplicate and #d.supportReceipts==1 and receipt.totalPrice==100 and d.wallet.meso==900)
            r=_CommerceEntitlementDomainLogic:PurchaseShopProductState(d,{}, {},'cosmetic_1',2,'shop-v1:req-1',2000)
            assert(not r.ok and #d.supportReceipts==1)
        ''')

    def test_evidence_is_bounded_and_does_not_replace_idempotency_records(self):
        self.lua.execute('''local d={appliedOps={['protected-id']=true}}
            for i=1,100 do _PlayerResourceSupportLogic:SupportAppendReceipt(d,{kind='MAIL_GRANT',requestId='req-'..i,
                items=string.rep('x',400),atUtcMs=i,secret='NEVER_EXPOSE'}) end
            assert(#d.supportReceipts<=20 and #_HttpService:JSONEncode(d.supportReceipts)<=3500)
            assert(d.supportReceipts[#d.supportReceipts].requestId=='req-100' and d.appliedOps['protected-id'])
            assert(not string.find(_HttpService:JSONEncode(d.supportReceipts),'NEVER_EXPOSE',1,true))
        ''')

class InquiryStorageTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('OperatorProfileCodeLogic')
        self.lua=self.h.lua
        self.h.load_class('SupportInquiryPolicyLogic')
        self.h.load_class('SupportInquiryStorageLogic')
        self.lua.execute('''
            code=0;raw='';written={};deleted={};now=1000;writeCode=0
            _UtcSchedulePolicyLogic={NowUtcMs=function()return now end}
            _OperatorAccountInspectionLogic={IsProfileCode=function() return true end}
            _CoreSchemaLogic={IsFiniteInteger=function(_,x,a,b)return type(x)=='number' and x==math.floor(x) and x>=a and x<=b end}
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_SUPPORT_INQUIRIES_V1')
                return {GetAndWait=function()return code,raw end,
                    SetByInfoAndWait=function(_,key,value)assert(key.Tag=='inquiry');written[key.Key]=value;raw=value;return writeCode end,
                    TransactSetByInfoAndWait=function(_,kv)
                        for key,value in pairs(kv) do written[key.Key]=value;if key.Tag=='inquiry' then raw=value end end
                        return writeCode
                    end,
                    DeleteAndWait=function(_,key)deleted[key]=true;return 0 end,
                    GetPagesAndWait=function()return 0,pages end}
            end}
            ticket={schemaVersion=1,ticketId='ticket:abc:1234567890123456',profileCode='abc',createdAtUtcMs=now,body='test',expiresAtUtcMs=10000}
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
