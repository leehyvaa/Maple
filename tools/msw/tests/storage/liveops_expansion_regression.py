"""Execute authored mLua against read-only storage and explicit failure/permission stubs."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class LiveOpsTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('OperatorCompensationMailLogic', {'ApplyCrystalGrade'}); self.lua=self.h.lua
        for name in ['OperatorDataExplorerLogic','OperatorCaseManagementLogic','OperatorRestrictionLogic','OperatorBulkMailLogic','LiveOpsObservationLogic']:
            self.h.load_class(name)
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.lua.execute('''
            allowed=true; reads=0; writes=0; listCode=0; pageCode=0
            _UtilLogic={ElapsedSeconds=0,NewGuid=function() return 'test-guid-1234' end}
            Environment={WorldId='test-world',IsPublishedPlay=function() return false end}
            _OperatorAuthorizationLogic={HasCapability=function() return allowed end}
            _OperatorAccountFieldCatalogLogic={FeatureOn=function() return true end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000000 end}
            local authoredInspectionPolicy=_OperatorInspectionPolicyLogic
            _OperatorInspectionPolicyLogic=setmetatable({IsProfileCode=function(_,id) return #id>0 and string.match(id,'^[%w_%-]+$')~=nil end,
                InspectDomain=function(_,key,raw) return raw and {status='READABLE',data={ownerProfileCode='target',gold=500}} or {status='MISSING'} end},{__index=authoredInspectionPolicy})
            _DiagnosticLogLogic.StorageMetricsSnapshot=function() return {} end
            _SupportInquiryPolicyLogic={BuildId='test-build'}
            values={PlayerCore='core',Resources='res'}
            _SharedStorageLogic={ReadAccountInspectionKeys=function(_,id,keys) reads=reads+1;return {ok=true,values=values} end}
            local pages={IsLastPage=false,GetCurrentPageDatas=function()return {{UserId='target'}} end,
                LoadNextPageAndWait=function()return pageCode end,MoveToNextPageAndWait=function(self)self.IsLastPage=true end}
            _DataStorageService={GetUserDataStoragePagesAndWait=function()reads=reads+1;return listCode,pages end}
            _SharedStorageLogic.ReadAccountDirectoryPages=function()
                local code,result=_DataStorageService:GetUserDataStoragePagesAndWait();return {code=code,pages=result}end
            _SharedStorageLogic.WriteLiveOpsRecord=function(_,storage,key,tag,raw)
                return _DataStorageService:GetGlobalDataStorage(storage):SetByInfoAndWait(DataStorageKeyInfo(key,'',tag),raw)end
        ''')

    def test_scan_replays_lost_response_without_skipping_and_stops_at_limit(self):
        self.lua.execute('''local x=_OperatorDataExplorerLogic
            local begin=x:Run('op',{'accounts','scan','1'});assert(begin.ok and begin.report.scanned==0)
            assert(x:ScanNext('op',begin.report.scanId,-1).code=='SCAN_POSITION_CHANGED')
            _UtilLogic.ElapsedSeconds=21
            local first=x:Run('op',{'accounts','scan-next',begin.report.scanId,'0'})
            assert(first.ok and first.report.kind=='DE_ACCOUNT_EXPORT_PART');local calls=reads
            _UtilLogic.ElapsedSeconds=42
            local replay=x:Run('op',{'accounts','scan-next',begin.report.scanId,'0'})
            assert(replay.report.data==first.report.data and reads==calls)
            _UtilLogic.ElapsedSeconds=63
            local finish=x:Run('op',{'accounts','scan-next',begin.report.scanId,'1'})
            assert(finish.report.status=='LIMIT_REACHED' and finish.report.exported==1)
            assert(writes==0)
        ''')

    def test_scan_read_failure_retains_position_and_revoke_hides_result(self):
        self.lua.execute('''local x=_OperatorDataExplorerLogic
            local begin=x:Run('op',{'accounts','scan','2'})
            _SharedStorageLogic.ReadAccountInspectionKeys=function()return {ok=false}end
            _UtilLogic.ElapsedSeconds=21
            assert(x:Run('op',{'accounts','scan-next',begin.report.scanId,'0'}).code=='ACCOUNT_READ_FAILED')
            assert(x.Sessions.op.scan.scanned==0)
            _UtilLogic.ElapsedSeconds=27
            local skip=x:Run('op',{'accounts','scan-skip',begin.report.scanId,'0'})
            assert(skip.ok and skip.report.scanned==1 and skip.report.failed==1 and skip.report.lastFailure.code=='READ_FAILED_OPERATOR_SKIPPED')
            _UtilLogic.ElapsedSeconds=33
            assert(x:Run('op',{'accounts','scan-skip',begin.report.scanId,'0'}).code=='SCAN_POSITION_CHANGED')
            allowed=false;_UtilLogic.ElapsedSeconds=42
            local r=x:Run('op',{'accounts','scan-status'});assert(r.report==nil and x.Sessions.op==nil)
        ''')

    def test_collect_copy_ack_and_pause_preserve_buffer(self):
        self.h.load_class('OperatorCommandConsoleUILogic', {'GetPolicy','ShowReport','ContinueCollection','Execute'})
        self.lua.execute('''local c=_OperatorCommandConsoleUILogic
            c.ReportOutput={Text=''};c.ResultText={Text=''};c.Collecting=true;c.CollectPaused=false
            local report={kind='DE_ACCOUNT_EXPORT_PART',page=1,total=10,exportId='id',data=string.rep('a',9000)}
            for i=1,5 do report.page=i;c:ShowReport({report=report}) end
            assert(c.CollectPaused and c.CollectNeedsCopy and #c.CollectBuffer>38000 and #c.CollectBuffer<60000)
            c.CommandInput={Text='accounts part id 6'};c.GetBridge=function()return {}end
            _GameRequestBridgeFeatureLogic={RequestExecuteOperatorCommand=function()error('must wait for copy acknowledgement')end}
            c:Execute()
            local bytes=#c.CollectBuffer;c:ContinueCollection(false);assert(#c.CollectBuffer==bytes and c.CollectPaused)
            c:ContinueCollection(true);assert(c.CollectBuffer=='' and not c.CollectPaused and c.CollectBatch==2)
            c.CollectPaused=true;c:ShowReport({report=report});assert(c.CollectPaused)
        ''')

    def test_latency_and_login_observation_do_not_write_or_invent_signup(self):
        self.lua.execute('''isvalid=function(v)return v~=nil end
            local o=_LiveOpsObservationLogic;local owner={PlayerComponent={ProfileCode='target'}}
            o:ObserveTimed(owner,'Buy',false,'FAILED',450)
            o:ObserveTimed(owner,'Buy',false,'FAILED',-1)
            o:ObserveLogin(owner,0)
            local row=o.Groups['Buy:FAILED'];assert(row.latencyCount==1 and row.latencyBuckets[3]==1 and row.failures==2)
            assert(row.affectedProfiles.target==1000000 and o.Logins.target.createdAtUtcMs==0 and writes==0)
        ''')

    def test_listing_bounded_cursor_rate_failure_and_identity(self):
        self.lua.execute('''local x=_OperatorDataExplorerLogic
            local r=x:Run('op',{'accounts','list'});assert(r.ok and #r.report.rows==1 and r.report.rows[1].identityVerified)
            assert(x:Run('op',{'accounts','next',r.report.cursor}).code=='RATE_LIMITED')
            _UtilLogic.ElapsedSeconds=21
            assert(x:Run('op',{'accounts','next','forged'}).code=='CURSOR_EXPIRED')
            _UtilLogic.ElapsedSeconds=42;pageCode=1000005
            assert(x:Run('op',{'accounts','next',r.report.cursor}).code=='ACCOUNT_LIST_FAILED')
            assert(writes==0)
        ''')

    def test_export_missing_is_partial_identity_required_and_parts_repeat(self):
        self.lua.execute('''local x=_OperatorDataExplorerLogic
            local r=x:Run('op',{'accounts','export','target'});assert(r.ok and r.report.kind=='DE_ACCOUNT_EXPORT_PART')
            assert(r.report.encoding=='UTF8_HEX' and #r.report.data<=9000)
            _UtilLogic.ElapsedSeconds=6
            local again=x:Run('op',{'accounts','part',r.report.exportId,'1'});assert(again.report.data==r.report.data)
            _UtilLogic.ElapsedSeconds=42
            assert(x:Run('op',{'accounts','export','foreign'}).code=='ACCOUNT_IDENTITY_UNVERIFIED')
            assert(writes==0)
        ''')

    def test_revoke_after_await_drops_sensitive_result(self):
        self.lua.execute('''allowed=false;local x=_OperatorDataExplorerLogic
            assert(x:Run('op',{'accounts','list'}).code=='CAPABILITY_FORBIDDEN' and reads==0)
            allowed=true
            _SharedStorageLogic.ReadAccountInspectionKeys=function()allowed=false;return {ok=true,values=values} end
            local r=x:Run('op',{'accounts','export','target'})
            assert(r.code=='CAPABILITY_FORBIDDEN' and r.report==nil and x.Sessions.op==nil)
        ''')

    def test_exception_releases_busy_cursor_and_expiry(self):
        self.lua.execute('''_DataStorageService.GetUserDataStoragePagesAndWait=function() error('failure') end
            local x=_OperatorDataExplorerLogic
            assert(x:Run('op',{'accounts','list'}).code=='EXPLORER_READ_FAILED' and not x.Busy.op)
            assert(x:ExportPart('op','missing',1).code=='EXPORT_EXPIRED')
        ''')

    def test_restriction_never_blocks_settlement_and_expiry(self):
        self.lua.execute('''local x=_OperatorRestrictionLogic
            x.Cache.target={expires=30,data={rules={MARKET={untilUtcMs=2000000}}}}
            assert(x:Check('target','RequestPlaceTransferBid')=='GAMEPLAY_RESTRICTED')
            assert(x:Check('target','ClaimMarketMail')=='OK')
            assert(x:Check('target','RequestClaimGeneralMail')=='OK')
            x.Cache.target.data.rules.MARKET.untilUtcMs=1
            assert(x:Check('target','RequestPlaceTransferBid')=='OK')
        ''')

    def test_restriction_initialization_rechecks_authority_after_election_and_seed(self):
        self.lua.execute('''
            local x=_OperatorRestrictionLogic
            for _,phase in ipairs({'election','seed'}) do
                allowed=true
                local raw='';local cas=0;local seeds=0;local elections=0
                _SharedStorageLogic.Get=function()return {ok=true,value=raw}end
                _SharedStorageLogic.ElectInitializer=function()
                    elections=elections+1
                    if phase=='election' then allowed=false end
                    return {ok=true}
                end
                _SharedStorageLogic.SetOnce=function(_,storage,key,value)
                    assert(storage==x.StorageName and key=='policies:v1')
                    seeds=seeds+1;raw=value
                    if phase=='seed' then allowed=false end
                    return {ok=true}
                end
                _SharedStorageLogic.CompareAndSwap=function()cas=cas+1;return {ok=true}end
                local result=x:Execute('op',{'opsrestrict','target','MARKET','1','case-verified-1234'})
                assert(not result.ok and result.code=='CAPABILITY_FORBIDDEN' and result.report==nil)
                assert(elections==1 and seeds==1 and cas==0,phase)
                local saved=_HttpService:JSONDecode(raw)
                assert(saved.profiles==nil or next(saved.profiles)==nil)
            end
        ''')

    def test_restriction_initialization_and_later_authorized_release_keep_cas_contract(self):
        self.lua.execute('''
            local x=_OperatorRestrictionLogic
            local raw='';local cas=0;local seeds=0;local elections=0
            _SharedStorageLogic.Get=function()return {ok=true,value=raw}end
            _SharedStorageLogic.ElectInitializer=function()elections=elections+1;return {ok=true}end
            _SharedStorageLogic.SetOnce=function(_,storage,key,value)seeds=seeds+1;raw=value;return {ok=true}end
            _SharedStorageLogic.CompareAndSwap=function(_,storage,key,expected,value)
                assert(expected==raw);cas=cas+1;raw=value;return {ok=true}
            end
            assert(x:Execute('op',{'opsrestrict','target','MARKET','1','case-verified-1234'}).ok)
            assert(elections==1 and seeds==1 and cas==1)
            assert(x:Check('target','RequestPlaceTransferBid')=='GAMEPLAY_RESTRICTED')
            assert(x:Execute('op',{'opsrestrict','target','MARKET','0','case-verified-1234'}).ok)
            assert(elections==1 and seeds==1 and cas==2)
            assert(x:Check('target','RequestPlaceTransferBid')=='OK')
        ''')

    def test_case_rejects_writes_without_write_capability(self):
        self.lua.execute('''_OperatorAuthorizationLogic.HasCapability=function(_,id,cap)return cap=='SUPPORT_READ' end
            assert(_OperatorCaseManagementLogic:Execute('op',{'opscase','create','INCIDENT','ref','title'}).code=='CAPABILITY_FORBIDDEN')
            assert(reads==0 and writes==0)
        ''')

    def test_bulk_ambiguous_delivery_is_not_replayed(self):
        self.lua.execute('''local b=_OperatorBulkMailLogic
            local job={schemaVersion=1,id='job-guid-1234',revision=2,status='READY',targets={{userId='target',deliveryId='fixed',status='UNKNOWN'}}}
            _SharedStorageLogic.Get=function()return {ok=true,value=_HttpService:JSONEncode(job)}end
            local r=b:Execute('op',{'opsbulk','step','job-guid-1234','2'})
            assert(r.code=='NO_PENDING_TARGETS' and writes==0)
            _PersonalMailQueueStorageLogic={LoadState=function()return {ok=true,data={receipts={},deliveries={}}}end}
            r=b:Execute('op',{'opsbulk','reconcile','job-guid-1234','2','1'})
            assert(r.code=='NO_RETAINED_EVIDENCE_MANUAL_REVIEW')
        ''')

    def test_profile_targets_require_exact_native_identity_before_preparing(self):
        self.lua.execute('''local b=_OperatorBulkMailLogic
            local prepares=0
            b.Prepare=function(_,user,tokens)prepares=prepares+1;assert(tokens[5]=='user-one,user-two');return {ok=true}end
            _UserService={GetUserByProfileCode=function(_,p)return {ProfileCode=p,UserId=p=='one' and 'user-one' or 'user-two'}end}
            assert(b:Execute('op',{'opsbulk','prepare-profiles','template','case-1234','one,two'}).ok and prepares==1)
            assert(b:Execute('op',{'opsbulk','prepare-profiles','template','case-1234','one,one'}).code=='PROFILE_CODE_INVALID' and prepares==1)
            _UserService.GetUserByProfileCode=function()return {ProfileCode='other',UserId='wrong'}end
            assert(b:Execute('op',{'opsbulk','prepare-profiles','template','case-1234','one'}).code=='PROFILE_USER_ID_UNRESOLVED' and prepares==1)
        ''')

    def test_observation_bounds_and_no_storage_write_per_event(self):
        self.lua.execute('''local o=_LiveOpsObservationLogic
            for i=1,1000 do o:Observe(nil,'operation'..i,false,'SAVE_FAILED') end
            assert(o.GroupCount==64 and o.Dropped==936 and writes==0)
            local r=o:Snapshot();assert(#r.groups==64 and r.coverage=='SERVER_RESPONSE_WINDOW_NOT_FULL_TRANSACTION_LOG')
        ''')

    def test_case_revision_conflict_and_resolution_gate(self):
        self.lua.execute('''local c=_OperatorCaseManagementLogic
            local raw=_HttpService:JSONEncode({schemaVersion=1,id='case-test-1234',revision=1,status='OPEN',history={},omittedHistory=0})
            _SharedStorageLogic.Get=function()return {ok=true,value=raw}end
            _SharedStorageLogic.CompareAndSwap=function(_,storage,key,expected,nextRaw)
                assert(expected==raw);raw=nextRaw;writes=writes+1;return {ok=true}end
            assert(c:Execute('op',{'opscase','update','case-test-1234','1','status','CLOSED'}).code=='RESOLUTION_REQUIRED')
            assert(c:Execute('op',{'opscase','update','case-test-1234','1','resolution','verified fix'}).ok)
            assert(c:Execute('op',{'opscase','update','case-test-1234','1','status','CLOSED'}).code=='CASE_REVISION_CONFLICT')
            assert(c:Execute('op',{'opscase','update','case-test-1234','2','status','CLOSED'}).ok)
            assert(writes==2 and _HttpService:JSONDecode(raw).status=='CLOSED')
        ''')

    def test_bulk_persists_unknown_before_queue_and_cannot_double_step(self):
        self.h.load_class('OperatorAccountFieldCatalogLogic', {'FeatureOn'})
        self.lua.execute('''local b=_OperatorBulkMailLogic
            _OperationalFlagLogic={IsFeatureEnabled=function(_,flag)return flag=='OPERATOR_COMPENSATION_MAIL_ENABLED' end}
            local template={enabled=true,id='mail'};local calls=0
            local raw=_HttpService:JSONEncode({schemaVersion=1,id='job-test-1234',revision=1,status='READY',templateId='mail',
                templateJson=_HttpService:JSONEncode(template),createdAtUtcMs=1000000,targets={{userId='target',deliveryId='fixed-delivery',status='PENDING'}}})
            _SharedStorageLogic.Get=function()return {ok=true,value=raw}end
            _SharedStorageLogic.CompareAndSwap=function(_,storage,key,expected,nextRaw)
                if expected~=raw then return {ok=false,code='CAS_CONFLICT'} end
                raw=nextRaw;writes=writes+1;return {ok=true}end
            _MailCatalogLogic={EnsureLoaded=function()return true end,MailTemplates={mail=template}}
            -- The bulk job delegates approved rewards to the frozen compensation boundary.
            _OperatorCompensationMailLogic={ApplyCrystalGrade=_OperatorCompensationMailLogic.ApplyCrystalGrade,QueueFrozen=function(_,actor,recipient,profile,payload,id)
                assert(actor=='op' and recipient=='target' and profile=='' and id=='fixed-delivery')
                assert(payload.sourceTemplateId=='mail' and payload.attachmentJson=='{}' and payload.retentionDays==7)
                assert(_HttpService:JSONDecode(raw).targets[1].status=='UNKNOWN');calls=calls+1;return {ok=true,code='QUEUE_CONFIRMED'}end}
            local r=b:Execute('op',{'opsbulk','step','job-test-1234','1'})
            assert(r.ok and r.report.status=='COMPLETE' and calls==1 and writes==2)
            assert(b:Execute('op',{'opsbulk','step','job-test-1234','1'}).code=='JOB_REVISION_CONFLICT')
            assert(b:Execute('op',{'opsbulk','step','job-test-1234','3'}).code=='JOB_NOT_READY' and calls==1)
        ''')

    def test_automatic_bulk_rediscovers_approved_job_and_runs_real_cas_step(self):
        self.h.load_class('OperatorAccountFieldCatalogLogic', {'FeatureOn'})
        self.lua.execute('''local b=_OperatorBulkMailLogic
            _OperationalFlagLogic={IsFeatureEnabled=function(_,flag)return flag=='OPERATOR_COMPENSATION_MAIL_ENABLED' end}
            local template={id='mail',enabled=true};local calls=0;local audits=0
            local raw=_HttpService:JSONEncode({schemaVersion=1,kind='DE_BULK_MAIL_JOB',id='job-auto-1234',revision=1,status='READY',templateId='mail',
                templateJson=_HttpService:JSONEncode(template),createdAtUtcMs=1000000,targets={{userId='target',deliveryId='fixed-delivery',status='PENDING'}}})
            _SharedStorageLogic.Get=function()return {ok=true,value=raw}end
            _SharedStorageLogic.CompareAndSwap=function(_,storage,key,expected,value)
                if expected~=raw then return {ok=false,code='CAS_CONFLICT'}end
                writes=writes+1;raw=value;return {ok=true}end
            _SharedStorageLogic.ReadLiveOpsPages=function()return {code=0,pages={IsLastPage=true,
                GetCurrentPageDatas=function()return {{KeyInfo={Key='job:job-auto-1234'},Value=raw}}end}}end
            _MailCatalogLogic={EnsureLoaded=function()return true end,MailTemplates={mail=template}}
            _OperatorCompensationMailLogic={ApplyCrystalGrade=_OperatorCompensationMailLogic.ApplyCrystalGrade,QueueFrozen=function(_,actor,recipient,profile,payload,id)
                assert(actor=='op' and recipient=='target' and profile=='' and id=='fixed-delivery')
                assert(payload.sourceTemplateId=='mail' and payload.attachmentJson=='{}' and payload.retentionDays==7)
                assert(_HttpService:JSONDecode(raw).targets[1].status=='UNKNOWN');calls=calls+1;return {ok=true,code='QUEUE_CONFIRMED'}end}
            _OperatorAuditStorageLogic={Record=function()audits=audits+1;return {ok=true}end}
            assert(b:Execute('op',{'opsbulk','run','job-auto-1234','1'}).ok)
            b:OnEndPlay();assert(next(b.AutomaticJobs)==nil)
            b:AdvanceAutomatic()
            assert(_HttpService:JSONDecode(raw).status=='COMPLETE' and writes==3 and calls==1 and audits==2)
            b:AdvanceAutomatic();assert(calls==1)
        ''')

    def test_bulk_only_proven_prequeue_failure_can_retry(self):
        self.lua.execute('''local b=_OperatorBulkMailLogic
            local job={schemaVersion=1,id='job-test-1234',revision=1,status='READY',targets={{status='UNKNOWN'}}}
            _SharedStorageLogic.Get=function()return {ok=true,value=_HttpService:JSONEncode(job)}end
            _SharedStorageLogic.CompareAndSwap=function(_,s,k,old,raw)job=_HttpService:JSONDecode(raw);return {ok=true}end
            assert(b:Execute('op',{'opsbulk','retry','job-test-1234','1','1'}).code=='TARGET_NOT_RETRYABLE')
            job.targets[1].status='FAILED_BEFORE_QUEUE'
            assert(b:Execute('op',{'opsbulk','retry','job-test-1234','1','1'}).code=='RETRY_READY')
            assert(job.targets[1].status=='PENDING' and job.revision==2)
        ''')

    def test_bootstrap_owner_requires_explicit_roster_and_role_changes_require_security_admin(self):
        self.h.load_class('OperatorAuthorizationLogic')
        self.h.load_class('OperatorRosterStorageLogic', {'Resolve', 'ResolveDocument', 'IsActiveEntry'})
        self.h.load_class('OperatorCommandLogic', {'GetPolicy','ManageRole'})
        self.lua.execute('''local auth=_OperatorAuthorizationLogic
            local owner={PlayerComponent={ProfileCode=auth.BootstrapOwnerProfileCode}}
            local stranger={PlayerComponent={ProfileCode='stranger-profile'}}
            isvalid=function(v)return v~=nil end
            _UserService={GetUserEntityByUserId=function(_,id)
                if id=='creator' then return owner end
                if id=='stranger' then return stranger end
                return nil
            end}
            Environment.IsPublishedPlay=function()return true end
            local rosterActive=true
            local authoredRoster=_OperatorRosterStorageLogic
            _OperatorRosterStorageLogic=setmetatable({
                EnsureBootstrap=function(_,profile)assert(profile==auth.BootstrapOwnerProfileCode);return {ok=true}end,
                LoadDocument=function()
                    return {ok=true,missing=false,data={entries={
                        [auth.BootstrapOwnerProfileCode]={enabled=rosterActive,
                            roles={SECURITY_ADMIN=true,OPERATIONS=true}}}}}
                end,
                ApplyRoleChange=function(_,actor,subject,role,reason)
                    assert(actor==auth.BootstrapOwnerProfileCode and subject==actor and reason=='reason123')
                    if role=='REVOKE' then return {ok=false,code='LAST_SECURITY_ADMIN'} end
                    return {ok=true,code='OK',securityAdminCount=1,revision=2}
                end}, {__index=authoredRoster})
            -- The unlisted stranger is checked before any role command.
            _SharedStorageLogic.Get=function(_,storage,key)
                assert(storage==authoredRoster.StorageName and (key=='operator:creator' or key=='operator:stranger'))
                return {ok=true,value=''}
            end
            assert(auth:HasCapability('creator','SECURITY_ADMIN'))
            assert(auth:HasCapability('creator','GENERAL_MAIL_WRITE'))
            assert(_OperatorCommandLogic:ManageRole('stranger',{'opsrole','self','OPERATIONS','reason123'}).code=='SECURITY_ADMIN_REQUIRED')
            assert(_OperatorCommandLogic:ManageRole('creator',{'opsrole','self','OPERATIONS','reason123'}).ok)
            assert(_OperatorCommandLogic:ManageRole('creator',{'opsrole','self','REVOKE','reason123'}).code=='LAST_SECURITY_ADMIN')
            -- A disabled canonical row must not restore authority through the empty legacy record.
            rosterActive=false
            assert(not auth:HasCapability('creator','ACCOUNT_READ'))
        ''')

    def test_case_native_encoder_rejects_empty_branches_but_create_is_safe(self):
        self.lua.execute('''local encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                local function check(v)
                    if type(v)~='table' then return end
                    assert(next(v)~=nil,'native encoder empty table')
                    for _,child in pairs(v)do check(child)end
                end
                check(value);return encode(self,value)
            end
            DataStorageKeyInfo=function(k)return {Key=k}end
            _DataStorageService.GetGlobalDataStorage=function()return {SetByInfoAndWait=function(_,key,raw)
                writes=writes+1;assert(_HttpService:JSONDecode(raw).history==nil);return 0 end}end
            assert(_OperatorCaseManagementLogic:Execute('op',{'opscase','create','INCIDENT','reference','title'}).ok)
            assert(writes==1)
        ''')

    def test_published_role_matrix_and_stale_or_revoked_roster(self):
        self.h.load_class('OperatorAuthorizationLogic')
        self.h.load_class('OperatorRosterStorageLogic')
        self.h.load_class('OperatorCommandLogic', {'ManageRole', 'GetPolicy'})
        self.lua.execute('''local auth=_OperatorAuthorizationLogic
            isvalid=function(v)return v~=nil end
            _UserService={GetUserEntityByUserId=function(_,id)
                if id=='creator' then return {PlayerComponent={ProfileCode='creator-profile'}}end
                return {PlayerComponent={ProfileCode=id}}
            end}
            Environment.IsPublishedPlay=function()return true end
            local roster={};local stale=false;local readOk=true
            _SharedStorageLogic.Get=function(_,s,k)return {ok=readOk,stale=stale,value=roster[k] or ''}end
            _SharedStorageLogic.SetOnce=function(_,s,k,v)roster[k]=v;return {ok=true}end
            _SharedStorageLogic.CompareAndSwap=function(_,s,k,old,v)assert(old==roster[k]);roster[k]=v;return {ok=true}end
            assert(not auth:HasCapability('subject','ACCOUNT_READ'))
            local expected={
                READ={OPERATOR_READ=true,ACCOUNT_READ=true,SUPPORT_READ=true},
                SUPPORT={OPERATOR_READ=true,ACCOUNT_READ=true,SUPPORT_READ=true,SUPPORT_WRITE=true},
                OPERATIONS={OPERATOR_READ=true,ACCOUNT_READ=true,SUPPORT_READ=true,SUPPORT_WRITE=true,
                    GENERAL_MAIL_WRITE=true,GLOBAL_MAIL_WRITE=true,LIVEOPS_FLAG_WRITE=true,LIVEOPS_MESSAGE_WRITE=true,
                    LIVEOPS_EVENT_WRITE=true,GAMEPLAY_RESTRICT=true},
                PLAYER_OPS={OPERATOR_READ=true,ACCOUNT_READ=true,SUPPORT_READ=true,GENERAL_MAIL_WRITE=true,
                    ASSET_RECLAIM_CURRENCY=true,ASSET_RECLAIM_ITEM=true,OPERATOR_AUDIT_SELF_READ=true},
                AUDITOR={OPERATOR_READ=true,ACCOUNT_READ=true,SUPPORT_READ=true,OPERATOR_AUDIT_ALL_READ=true,ACCOUNT_RAW_READ=true},
                REVOKE={}}
            roster[_OperatorRosterStorageLogic.RosterKey]=_OperatorRosterStorageLogic:EncodeDocument(
                _OperatorRosterStorageLogic:BuildBootstrapDocument('creator-profile',now))
            local all={}
            for _,caps in pairs(expected)do for cap in pairs(caps)do all[cap]=true end end
            for role,caps in pairs(expected)do
                assert(_OperatorCommandLogic:ManageRole('creator',{'opsrole','subject',role,'verified test'}).ok)
                for cap in pairs(all)do assert(auth:HasCapability('subject',cap)==(caps[cap]==true),role..':'..cap)end
            end
            assert(_OperatorCommandLogic:ManageRole('creator',{'opsrole','subject','OPERATIONS','verified test'}).ok)
            stale=true;assert(not auth:HasCapability('subject','GENERAL_MAIL_WRITE'))
            stale=false;readOk=false;assert(not auth:HasCapability('subject','GENERAL_MAIL_WRITE'))
            readOk=true
            assert(_OperatorCommandLogic:ManageRole('creator',{'opsrole','subject','REVOKE','verified test'}).ok)
            assert(not auth:HasCapability('subject','GENERAL_MAIL_WRITE'))
        ''')

    def test_economy_observes_only_successful_net_commit(self):
        self.lua.execute('''local o=_LiveOpsObservationLogic
            isvalid=function(v)return v~=nil end
            local owner={PlayerComponent={ProfileCode='target'},GetComponent=function()return {_T={authorizedRequestId='request-123'}}end}
            local unit={manager={Entity=owner},entries={{domainKey='Resources',payloadJson='{"gold":100}',target={PayloadJson='{"gold":90}'}}}}
            o:ObserveCommit(unit,'PURCHASE',false);assert(#o.Economy==0)
            o:ObserveCommit(unit,'PURCHASE',true)
            assert(o.Economy[1].changes[1].delta==-10 and o.Economy[1].observationId~=nil)
            assert(o.EconomyTotals['Resources.gold'].outflow==10 and writes==0)
        ''')

if __name__=='__main__':unittest.main()
