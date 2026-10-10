"""Lossless 500-group uploads, atomic storage, and fail-closed reconstruction."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class FullLogsTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorProfileCodeLogic', 'MasterDataValueLogic', 'SupportInquiryPolicyLogic', 'SupportInquiryApplicationLogic',
                     'SupportInquiryStorageLogic', 'SupportInquiryArchiveStorageLogic', 'RequestPayloadCodecLogic']:
            self.h.load_class(name)
        self.h.load_class('SupportCaseDiscordStorageLogic', {'Checksum'})
        self.h.load_class('SupportInquiryUILogic', {'GetPolicy', 'SendSubmissionPart'})
        self.lua = self.h.lua
        self.lua.execute('''
            now=1000000; db={}; atomic=0; reads=0; fail=false; ackLost=false
            _CoreSchemaLogic={IsFiniteInteger=function(_,x,a,b) return type(x)=='number' and x==math.floor(x) and x>=a and x<=b end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return now end}
            _UtilLogic={NewGuid=function() return '12345678123412341234123456789012' end}
            DataStorageKeyInfo=function(k,v,t) return {Key=k,Tag=t} end
            storage={
                GetAndWait=function(_,k) reads=reads+1; return db[k] and 0 or 1000002,db[k] end,
                SetByInfoAndWait=function(_,k,v) if fail then return 1000004 end; db[k.Key]=v;return ackLost and 1000004 or 0 end,
                TransactSetByInfoAndWait=function(_,kv)
                    atomic=atomic+1
                    if fail then return 1000004 end
                    local n=0; for k,v in pairs(kv) do n=n+1; assert(#v<=50000); db[k.Key]=v end
                    assert(n<=20); return ackLost and 1000004 or 0
                end,
                BatchGetAndWait=function(_,keys)
                    local rows={};for _,k in ipairs(keys) do if db[k] then table.insert(rows,{KeyInfo={Key=k},Value=db[k]}) end end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return rows end}
                end,
                TransactDeleteAndWait=function(_,keys) for _,k in ipairs(keys) do db[k]=nil end; return 0 end,
                DeleteAndWait=function(_,k) db[k]=nil;return 0 end
            }
            _DataStorageService={GetGlobalDataStorage=function() return storage end}
            _OperatorAccountInspectionLogic={IsProfileCode=function() return true end,
                CaseCaptureSubmission=function() return {status='CAPTURED'} end,
                CaseCaptureResponses=function() local r={} for i=1,128 do r[i]={requestId='server-'..i} end; return {rows=r,omitted=0} end}
            _SupportDiscordStorageLogic={Queue=function() end}
            owner={PlayerComponent={ProfileCode='profile',UserId='user'}}; session={}
            id='12345678-1234-1234-1234-123456789012'
            rows={}
            for i=1,500 do
                local r={action='PurchaseShop',status='TIMEOUT',secondsAgo=i,count=1,spanSeconds=0,elapsedMs=7200000}
                for _,k in ipairs(_SupportInquiryPolicyLogic.DetailFields) do r[k]=string.rep('x',(k=='requestId' or k=='subjectId') and 120 or 64) end
                r.requestId=string.rep('0',120-#tostring(i))..tostring(i)
                rows[i]=r
            end
            capture=_SupportInquiryPolicyLogic:BuildAttachment(rows)
            assert(#capture.rows==500 and capture.omittedEvents==0 and #capture.compact<=420000)
            assert(#_SupportInquiryPolicyLogic:DecodeCompact(capture.compact)==500)
            header={category='BUG',body='full log fixture',incidentTime='약 5분 전',clientCapturedAtUtcMs=now-30000,noticeAccepted=true,noticeVersion=6,attachDiagnostics=true,
                diagnosticFormat=3,diagnosticGroups=500,diagnosticSummary={omittedEvents=0}}
            total=math.ceil(#capture.compact/6000)
            function part(i)
                local data={kind='SUPPORT_UPLOAD',part=i,total=total,bytes=#capture.compact,text=string.sub(capture.compact,(i-1)*6000+1,i*6000)}
                if i==1 then data.header=header end
                local wire=_HttpService:JSONEncode(data)
                assert(#wire<16384 and _RequestPayloadCodecLogic:DecodeRequestJson(wire)~=nil)
                return _RequestPayloadCodecLogic:DecodeRequestJson(wire)
            end
            function upload()
                local result
                for i=1,total do result=_SupportInquiryApplicationLogic:Upload(owner,session,id,part(i));assert(result.ok,result.code) end
                return result
            end
        ''')

    def test_account_quota_survives_reconnect_and_resets_at_korean_midnight(self):
        self.lua.execute('''
            local data={category='BUG',body='quota test',noticeAccepted=true,noticeVersion=6,attachDiagnostics=false}
            local app=_SupportInquiryApplicationLogic
            local function send(n) return app:Submit(owner,{},id..tostring(n),data) end
            now=86400000-32400000+1000
            assert(send(1).ok)
            now=now+29999;assert(send(2).code=='RATE_LIMITED')
            now=now+1;assert(send(2).ok)
            for i=3,10 do now=now+30000;assert(send(i).ok) end
            assert(_HttpService:JSONDecode(db['quota:profile']).count==10)
            assert(send(10).ok) -- same ticket is a read-only confirmation, even at the cap
            now=now+30000;assert(send(11).code=='DAILY_LIMITED')
            local other={PlayerComponent={ProfileCode='second',UserId='second'}}
            assert(app:Submit(other,{},id..'other',data).ok)
            local midnight=(math.floor((now+32400000)/86400000)+1)*86400000-32400000
            now=midnight-1;assert(send(11).code=='DAILY_LIMITED')
            now=midnight;assert(send(11).ok)
            assert(_HttpService:JSONDecode(db['quota:profile']).count==1)
        ''')

    def test_failed_commit_does_not_consume_quota_and_corrupt_quota_fails_closed(self):
        self.lua.execute('''
            local data={category='BUG',body='quota failure',noticeAccepted=true,noticeVersion=6,attachDiagnostics=false}
            fail=true
            assert(not _SupportInquiryApplicationLogic:Submit(owner,session,id,data).ok)
            assert(db['quota:profile']==nil)
            fail=false;ackLost=true
            assert(_SupportInquiryApplicationLogic:Submit(owner,session,id,data).ok)
            assert(_HttpService:JSONDecode(db['quota:profile']).count==1)
            assert(_SupportInquiryApplicationLogic:Submit(owner,{},id,data).ok)
            assert(_HttpService:JSONDecode(db['quota:profile']).count==1)
            now=now+30000;db['quota:profile']='broken'
            assert(_SupportInquiryApplicationLogic:Submit(owner,{},id..'x',data).code=='INVALID_STORAGE')
        ''')

    def test_thirty_second_spacing_is_preserved_across_midnight(self):
        self.lua.execute('''
            local data={category='OTHER',body='midnight',noticeAccepted=true,noticeVersion=6,attachDiagnostics=false}
            now=86400000-32400000-1000
            assert(_SupportInquiryApplicationLogic:Submit(owner,{},id,data).ok)
            now=now+1000
            assert(_SupportInquiryApplicationLogic:Submit(owner,{},id..'b',data).code=='RATE_LIMITED')
            now=now+29000
            assert(_SupportInquiryApplicationLogic:Submit(owner,{},id..'b',data).ok)
            assert(_HttpService:JSONDecode(db['quota:profile']).count==1)
        ''')

    def test_all_500_and_128_survive_upload_storage_retry_and_delete(self):
        self.lua.execute('''
            local first=_SupportInquiryApplicationLogic:Upload(owner,session,id,part(1));assert(first.ok and first.upload.part==1)
            assert(_SupportInquiryApplicationLogic:Upload(owner,session,id,part(1)).ok)
            local result=upload(); assert(atomic==1)
            local ticket=_SupportInquiryStorageLogic:Read(result.ticketId).ticket
            assert(ticket.diagnosticsCompact==capture.compact and #ticket.serverResponses.rows==128)
            assert(ticket.incidentTime=='약 5분 전' and ticket.clientCapturedAtUtcMs==now-30000)
            assert(_SupportInquiryApplicationLogic:Upload(owner,session,id,part(total)).ok and atomic==1)
            local preview=_SupportInquiryStorageLogic:ReadHeader(result.ticketId).ticket
            assert(preview.previewOnly and preview.diagnosticTotalGroups==500)
            assert(preview.incidentTime==ticket.incidentTime and preview.clientCapturedAtUtcMs==ticket.clientCapturedAtUtcMs)
            assert(#_SupportInquiryPolicyLogic:DecodeCompact(preview.diagnosticsCompact)==15)
            assert(_SupportInquiryStorageLogic:Delete(result.ticketId).ok)
            assert(_HttpService:JSONDecode(db['quota:profile']).count==1)
            for key in pairs(db) do assert(key=='quota:profile') end
        ''')

    def test_missing_corrupt_piece_never_returns_success(self):
        self.lua.execute('''
            local result=upload(); local preview=_SupportInquiryStorageLogic:ReadHeader(result.ticketId).ticket
            local key='supportblob:'..preview.blob.id..':2'; local raw=db[key]
            db[key]=nil; assert(not _SupportInquiryStorageLogic:Read(result.ticketId).ok)
            db[key]='corrupt'; assert(not _SupportInquiryStorageLogic:Read(result.ticketId).ok)
            db[key]=raw; assert(_SupportInquiryStorageLogic:Read(result.ticketId).ok)
        ''')

    def test_atomic_failure_and_lost_ack(self):
        self.lua.execute('''
            fail=true
            for i=1,total-1 do assert(_SupportInquiryApplicationLogic:Upload(owner,session,id,part(i)).ok) end
            assert(not _SupportInquiryApplicationLogic:Upload(owner,session,id,part(total)).ok and next(db)==nil)
            fail=false;ackLost=true;now=now+60001
            assert(_SupportInquiryApplicationLogic:Upload(owner,session,id,part(total)).ok)
            assert(_SupportInquiryStorageLogic:Read('ticket:profile:'..id).ticket.diagnosticsCompact==capture.compact)
        ''')

    def test_missing_out_of_order_mismatch_and_no_consent(self):
        self.lua.execute('''
            assert(not _SupportInquiryApplicationLogic:Upload(owner,session,id,part(2)).ok)
            local a=part(1);a.header.noticeAccepted=false
            assert(not _SupportInquiryApplicationLogic:Upload(owner,session,id,a).ok)
            assert(_SupportInquiryApplicationLogic:Upload(owner,session,id,part(1)).ok)
            local b=part(1);b.text=string.rep('z',#b.text)
            assert(not _SupportInquiryApplicationLogic:Upload(owner,session,id,b).ok)
            assert(not _SupportInquiryApplicationLogic:Upload(owner,session,id,part(3)).ok and atomic==0)
        ''')

    def test_actual_client_chunk_sender(self):
        self.lua.execute('''
            local ui=_SupportInquiryUILogic
            _UserService={LocalPlayer=owner}
            _UIScreenStateLogic={CurrentScreen='SUPPORT'}
            ui.ScreenRoot={Enable=true,EnabledInHierarchy=true};ui.InboxMode=false
            ui.SubmissionId=id;ui._T.submissionOwner=ui:LocalSubmissionOwner()
            assert(ui:IsSubmissionOwnerCurrent(ui._T.submissionOwner) and ui:VisibleSubmissionForm(),
                'fixture must model the authenticated owner and active native inquiry form')
            ui.Control=function() return {TextGUIRendererComponent={}} end; ui.Copy=function() return "Sending" end
            header.diagnosticsCompact=capture.compact; ui.SubmissionJson=_HttpService:JSONEncode(header); header.diagnosticsCompact=nil
            ui.Request=function(_,action,raw)
                assert(action=='SUBMIT' and #raw<=16384)
                local data=_RequestPayloadCodecLogic:DecodeRequestJson(raw);assert(data~=nil)
                last=_SupportInquiryApplicationLogic:Upload(owner,session,id,data);assert(last.ok,last.code)
            end
            for i=1,total do ui._T.uploadPart=i;ui:SendSubmissionPart() end
            assert(last.ticketId~=nil and atomic==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
