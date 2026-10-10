"""Unavailable historical audit must not block independently verified menu authority.

Authored audit/command readers run against copied v1/v2 records and local ports.
No Maker, live DB, shared record writes, player data or external transport is used.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorAuditSnapshotFailureTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorAuditStorageLogic')
        self.h.load_class('OperatorCommandLogic', {'GetAdminSnapshot','GetAuthorizedCandidates'})
        self.h.lua.execute(r'''
            audit=_OperatorAuditStorageLogic; command=_OperatorCommandLogic
            audit.PolicyRules={OPS_AUDIT_RECORDS_PER_DAY_MAX=10,OPS_AUDIT_SNAPSHOT_DAYS=2,OPS_AUDIT_SNAPSHOT_MAX=50}
            _SharedStoragePolicyCatalogLogic={GetString=function() return 'audit-copy' end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 86400000 end,
                GetCycleStartUtcMs=function(_,cycle,at) return math.floor(at/86400000)*86400000 end,
                NormalizePersistedUtcMs=function(_,at) return at*1000 end}
            raws={['day:86400000']='{"schemaVersion":1,"records":[{"recordId":"legacy-latest","atUtcMs":20}]}',
                ['day:0']='{"schemaVersion":1,"records":[{"recordId":"legacy-old","atUtcMs":10,"ok":false}]}' }
            failures,stales={},{}
            reads,writes=0,0
            _SharedStorageLogic={
                ReadOperatorAuditPartition=function(_,name,day)
                    assert(name=='audit-copy')
                    if day=='day:86400000' then
                        return {ok=true,keys={'day:86400000:record:1'},values={
                            ['day:86400000:record:1']='{"schemaVersion":2,"recordId":"v2-latest","atUtcMs":86401000,"ok":false}'}}
                    end
                    return {ok=true,keys={},values={}}
                end,
                Get=function(_,name,day)
                    assert(name=='audit-copy');reads=reads+1
                    return {ok=not failures[day],stale=stales[day]==true,value=raws[day] or ''}
                end,
                SetOnce=function() writes=writes+1;error('audit snapshot must be read only') end
            }
            entry={capabilities={OPERATOR_READ=true,ACCOUNT_READ=true}}
            _OperatorAuthorizationLogic={HasCapability=function() return true end,
                ResolveCapability=function() return {ok=true,entry=entry} end,
                ProjectOwnRoles=function() return {} end}
            _OperationalFlagLogic={IsSnapshotVerified=function() return true end,
                IsFeatureEnabled=function() return true end}
            _LiveOpsCatalogLogic={EnsureLoaded=function() return true end,Flags={},EventStorageRevision=1,AnnouncementStorageRevision=1}
            _LiveOpsRuntimeCatalogSupportLogic={EnsureLoaded=function() return true end,Events={},Messages={}}
            _GlobalMailCampaignLogic={LoadCampaigns=function() return {campaigns={}} end}
            _MailCatalogLogic={EnsureLoaded=function() return false end}
            _OperatorAccountFieldCatalogLogic={MailAssetRows=function() return {} end}
            command.BuildCandidateRows=function() return {{keyword='existing-command'}} end
            function workspace()
                return command:GetAuthorizedCandidates('operator','')
            end
            function auditUnavailable()
                local result=workspace()
                assert(result.ok and result.code=='OK','historical audit blocked independently verified menu authority')
                assert(result.admin.auditState=='UNAVAILABLE' and result.admin.auditErrorCode=='AUDIT_UNAVAILABLE')
                assert(result.admin.audit==nil,'unavailable history was published as a successful empty or partial audit')
                assert(#result.candidates==1 and result.candidates[1].keyword=='existing-command')
                assert(writes==0)
                return result
            end
        ''')

    def test_failed_or_stale_legacy_day_does_not_publish_partial_v2_or_other_day_rows(self):
        self.h.lua.execute(r'''
            local original=_HttpService:JSONEncode(raws)
            for _,cause in ipairs({'READ','STALE'}) do
                if cause=='READ' then failures['day:0']=true else stales['day:0']=true end
                auditUnavailable()
                assert(_HttpService:JSONEncode(raws)==original)
                failures,stales={},{}
            end
        ''')

    def test_malformed_future_or_nonarray_legacy_records_fail_without_rewriting(self):
        self.h.lua.execute(r'''
            local cases={'{bad-json','false','{"schemaVersion":2,"records":[]}',
                '{"schemaVersion":1,"records":{"hidden":{"recordId":"hidden"}}}',
                '{"schemaVersion":1,"records":[false]}',
                '{"schemaVersion":1,"records":[{"recordId":"broken","atUtcMs":"twenty"}]}' }
            for _,original in ipairs(cases) do
                raws['day:0']=original
                auditUnavailable()
                assert(raws['day:0']==original)
            end
        ''')

    def test_released_v1_v2_order_false_values_and_utc_normalization_stay_compatible(self):
        self.h.lua.execute(r'''
            local original=_HttpService:JSONEncode(raws)
            local result=workspace()
            assert(result.ok and result.code=='OK' and #result.admin.audit==3)
            assert(result.admin.auditState=='FRESH' and result.admin.auditErrorCode==nil)
            local rows=result.admin.audit
            assert(rows[1].recordId=='v2-latest' and rows[1].atUtcMs==86401000 and rows[1].ok==false)
            assert(rows[2].recordId=='legacy-latest' and rows[2].atUtcMs==20000)
            assert(rows[3].recordId=='legacy-old' and rows[3].atUtcMs==10000 and rows[3].ok==false)
            assert(#result.candidates==1 and _HttpService:JSONEncode(raws)==original and writes==0)
        ''')

    def test_genuine_absence_and_omitted_empty_legacy_branch_are_successful_empty_history(self):
        self.h.lua.execute(r'''
            _SharedStorageLogic.ReadOperatorAuditPartition=function() return {ok=true,keys={},values={}} end
            raws['day:86400000']='';raws['day:0']='{"schemaVersion":1}'
            local result=workspace()
            assert(result.ok and #result.admin.audit==0 and writes==0)
            assert(result.admin.auditState=='FRESH' and result.admin.auditErrorCode==nil)
            raws['day:86400000']='{"records":[]}'
            assert(workspace().ok,'unversioned legacy empty envelope must remain readable')
        ''')

    def test_latest_row_limit_does_not_read_older_legacy_days_or_change_retained_records(self):
        self.h.lua.execute(r'''
            audit.PolicyRules.OPS_AUDIT_SNAPSHOT_MAX=1
            failures['day:86400000']=true;failures['day:0']=true
            local original=_HttpService:JSONEncode(raws)
            local result=workspace()
            assert(result.ok and #result.admin.audit==1 and result.admin.audit[1].recordId=='v2-latest')
            assert(reads==0 and writes==0 and _HttpService:JSONEncode(raws)==original)
        ''')

    def test_authority_removed_during_legacy_read_still_blocks_workspace_publication(self):
        self.h.lua.execute(r'''
            local allowed=true
            local get=_SharedStorageLogic.Get
            _SharedStorageLogic.Get=function(...)
                local result=get(...);allowed=false;return result
            end
            _OperatorAuthorizationLogic.ResolveCapability=function()
                return {ok=allowed,code=allowed and 'OK' or 'FORBIDDEN',entry=allowed and entry or nil}
            end
            local result=workspace()
            assert(not result.ok and result.code=='FORBIDDEN' and result.admin==nil and result.candidates==nil)
            assert(reads>0 and writes==0)
        ''')

    def test_partition_read_failure_does_not_publish_legacy_or_partial_append_history(self):
        self.h.lua.execute(r'''
            local original=_HttpService:JSONEncode(raws)
            for _,nativeCode in ipairs({1000004,1000005}) do
                _SharedStorageLogic.ReadOperatorAuditPartition=function()
                    return {ok=false,code='AUDIT_READ_FAILED',nativeCode=nativeCode}
                end
                auditUnavailable()
                assert(_HttpService:JSONEncode(raws)==original)
            end
        ''')

    def test_present_invalid_append_record_is_preserved_and_blocks_snapshot(self):
        self.h.lua.execute(r'''
            for _,raw in ipairs({'','{invalid','false','{"schemaVersion":3}',
                '{"schemaVersion":2,"atUtcMs":"broken"}'}) do
                local values={['day:86400000:record:1']=raw}
                local original=_HttpService:JSONEncode(values)
                _SharedStorageLogic.ReadOperatorAuditPartition=function()
                    return {ok=true,keys={'day:86400000:record:1'},values=values}
                end
                auditUnavailable()
                assert(values['day:86400000:record:1']==raw and _HttpService:JSONEncode(values)==original)
            end
        ''')

    def test_absent_consumed_append_slot_remains_a_valid_gap_without_reusing_it(self):
        self.h.lua.execute(r'''
            _SharedStorageLogic.ReadOperatorAuditPartition=function(_,name,day)
                if day=='day:86400000' then
                    return {ok=true,keys={'day:86400000:record:2','day:86400000:record:1'},
                        values={['day:86400000:record:1']='{"schemaVersion":2,"recordId":"retained","ok":false}'}}
                end
                return {ok=true,missing=true,keys={},values={}}
            end
            local result=workspace()
            assert(result.ok and #result.admin.audit==3 and result.admin.audit[1].recordId=='retained')
            assert(result.admin.audit[1].ok==false and writes==0)
        ''')

    def test_actual_shared_partition_reader_and_workspace_agree_on_failure_absence_and_retained_rows(self):
        self.h.lua.execute('legacyAuditPorts=_SharedStorageLogic')
        self.h.load_class('SharedStorageLogic', {'ReadOperatorAuditPartition'})
        self.h.load_class('MasterDataValueLogic', {'ReadStoragePages'})
        self.h.lua.execute(r'''
            _SharedStorageLogic.Get=legacyAuditPorts.Get
            _SharedStorageLogic.SetOnce=legacyAuditPorts.SetOnce
            _SharedStorageLogic.GetOperationsPolicy=function() return {OPS_AUDIT_SNAPSHOT_MAX=50} end
            indexCode,indexCount,batchCode=0,0,0
            pageRows={};noPages=false;nilIndexDay=nil;batchCalls=0;nativeWrites=0
            function rejectAuditNativeWrite()
                nativeWrites=nativeWrites+1;error('audit snapshot must not initialize or rewrite native storage')
            end
            _DataStorageService={
                GetSortableDataStorage=function(_,name)
                    assert(name=='audit-copy_INDEX_V2')
                    return {GetAndWait=function(_,day)
                        if day==nilIndexDay then return 0,nil end
                        return indexCode,indexCount
                    end,IncreaseAndWait=rejectAuditNativeWrite,SetAndWait=rejectAuditNativeWrite,
                        UpdateAndWait=rejectAuditNativeWrite,DeleteAndWait=rejectAuditNativeWrite}
                end,
                GetGlobalDataStorage=function(_,name)
                    assert(name=='audit-copy')
                    return {BatchGetAndWait=function(_,keys)
                        batchCalls=batchCalls+1
                        if noPages then return batchCode,nil end
                        local nativeRows={}
                        for _,key in ipairs(keys) do
                            local item={KeyInfo={Key=key},Value=nil}
                            for _,row in ipairs(pageRows) do if row.KeyInfo.Key==key then item.Value=row.Value end end
                            table.insert(nativeRows,item)
                        end
                        return batchCode,{IsLastPage=true,GetCurrentPageDatas=function() return nativeRows end}
                    end,SetAndWait=rejectAuditNativeWrite,UpdateAndWait=rejectAuditNativeWrite,
                        DeleteAndWait=rejectAuditNativeWrite,BatchSetAndWait=rejectAuditNativeWrite,
                        TransactSetAndWait=rejectAuditNativeWrite,BatchDeleteAndWait=rejectAuditNativeWrite,
                        TransactDeleteAndWait=rejectAuditNativeWrite}
                end
            }
            local original=_HttpService:JSONEncode(raws)
            indexCount=nil
            for _,code in ipairs({1000004,1000005,1000006}) do indexCode=code;auditUnavailable() end
            assert(batchCalls==0 and nativeWrites==0,'failed nil-valued index must not become empty success')
            indexCode=0;indexCount=-1;auditUnavailable()
            indexCount=1;batchCode=1000004;auditUnavailable()
            batchCode=0;noPages=true;auditUnavailable()
            noPages=false;indexCode=1000002
            assert(workspace().ok,'missing partition must keep legacy history readable')
            indexCode=0;indexCount=0
            assert(workspace().ok,'zero count is valid empty append history')
            indexCount=nil;batchCalls=0
            local absent=workspace()
            assert(absent.ok and absent.admin.auditState=='FRESH' and #absent.admin.audit==2,
                'native success/nil absence must preserve released schema1 history')
            assert(absent.admin.audit[1].recordId=='legacy-latest' and absent.admin.audit[1].atUtcMs==20000)
            assert(absent.admin.audit[2].recordId=='legacy-old' and absent.admin.audit[2].ok==false)
            assert(batchCalls==0 and nativeWrites==0 and _HttpService:JSONEncode(raws)==original)
            audit.PolicyRules.OPS_AUDIT_SNAPSHOT_DAYS=3;nilIndexDay='day:-86400000'
            indexCount=2;pageRows={{KeyInfo={Key='day:86400000:record:1'},
                Value='{"schemaVersion":2,"recordId":"actual-retained","ok":false}'}}
            local appendOriginal=pageRows[1].Value
            local result=workspace()
            assert(result.ok and result.admin.auditState=='FRESH' and #result.admin.audit==3)
            assert(result.admin.audit[1].recordId=='actual-retained')
            assert(result.admin.audit[1].ok==false,'missing consumed slot must not discard retained rows')
            assert(result.admin.audit[2].recordId=='legacy-latest' and result.admin.audit[3].recordId=='legacy-old')
            assert(pageRows[1].Value==appendOriginal and nativeWrites==0)
            for _,code in ipairs({1000004,1000005,1000006}) do
                batchCode=code;auditUnavailable();assert(pageRows[1].Value==appendOriginal)
            end
            batchCode=0
            pageRows[1].Value='';auditUnavailable()
            assert(pageRows[1].Value=='' and writes==0 and nativeWrites==0 and _HttpService:JSONEncode(raws)==original)
        ''')

    def test_audit_only_failure_keeps_actual_authorized_account_read_candidates_and_prior_response(self):
        self.h.lua.globals()._OperatorCommandLogic.BuildCandidateRows = None
        self.h.load_class('OperatorCommandLogic', {'BuildCandidateRows'})
        self.h.lua.execute(r'''
            Environment.IsMakerPlay=function()return true end
            _OperatorCatalogLogic={EnsureLoaded=function()return true end,Commands={
                accountinspect={enabled=true,isPublishedBuildAllowed=true,requiredCapability='ACCOUNT_READ',
                    aliases={},keyword='accountinspect',isMutation=false},
                forbidden={enabled=true,isPublishedBuildAllowed=true,requiredCapability='ACCOUNT_RESET',aliases={}}}}
            _OperatorAuthorizationLogic.ProjectOwnRoles=function(_,current)
                assert(current==entry);return {verified=true,roles={'READ'}}
            end
            local good=workspace();local rows=good.admin.audit
            assert(good.ok and good.admin.auditState=='FRESH' and #rows==3)
            local prior=_HttpService:JSONEncode(rows);local timestamp=rows[1].atUtcMs
            failures['day:0']=true
            local failed=workspace()
            assert(failed.ok and failed.admin.auditState=='UNAVAILABLE' and failed.admin.audit==nil)
            assert(failed.admin.auditErrorCode=='AUDIT_UNAVAILABLE' and failed.admin.ownRole.verified)
            assert(#failed.candidates==1 and failed.candidates[1].keyword=='accountinspect')
            assert(_HttpService:JSONEncode(rows)==prior and rows[1].atUtcMs==timestamp and writes==0)
        ''')

    def test_genuine_authority_or_feature_failure_denies_menu_despite_audit_decoupling(self):
        self.h.lua.execute(r'''
            local baseResolve=_OperatorAuthorizationLogic.ResolveCapability
            for _,code in ipairs({'FORBIDDEN','OPERATOR_AUTH_UNAVAILABLE'}) do
                reads=0
                _OperatorAuthorizationLogic.ResolveCapability=function()return {ok=false,code=code}end
                local denied=workspace()
                assert(not denied.ok and denied.code==code and denied.admin==nil and denied.candidates==nil and reads==0)
            end
            _OperatorAuthorizationLogic.ResolveCapability=baseResolve
            local get=_SharedStorageLogic.Get
            for _,code in ipairs({'FORBIDDEN','OPERATOR_AUTH_UNAVAILABLE','FLAG_UNAVAILABLE','FEATURE_DISABLED'})do
                local after=false
                _SharedStorageLogic.Get=function(...)
                    local value=get(...);after=true;return value
                end
                _OperatorAuthorizationLogic.ResolveCapability=function()
                    if after and (code=='FORBIDDEN' or code=='OPERATOR_AUTH_UNAVAILABLE')then return {ok=false,code=code}end
                    return {ok=true,entry=entry}
                end
                _OperationalFlagLogic.IsSnapshotVerified=function()return not(after and code=='FLAG_UNAVAILABLE')end
                _OperationalFlagLogic.IsFeatureEnabled=function()return not(after and code=='FEATURE_DISABLED')end
                failures['day:0']=true
                local denied=workspace()
                assert(not denied.ok and denied.admin==nil and denied.candidates==nil)
                assert(denied.code==(code=='FLAG_UNAVAILABLE' and 'OPERATOR_AUTH_UNAVAILABLE' or code))
            end
            assert(writes==0)
        ''')

    def test_other_admin_failure_semantics_remain_unchanged(self):
        self.h.lua.execute(r'''
            command.GetAdminSnapshot=function()return {ok=false,code='OTHER_CATALOG_UNAVAILABLE'}end
            local failed=workspace()
            assert(not failed.ok and failed.code=='OTHER_CATALOG_UNAVAILABLE' and failed.admin==nil)
        ''')

    def test_actual_version2_wire_preserves_audit_failure_omission_and_other_fields(self):
        self.h.load_class('GameRequestBridgeOperatorLogic', {'GetCommands'})
        self.h.load_class('GameRequestBridgeSupportLogic', {'JsonNumber','JsonString','JsonBoolean','JsonStringArray'})
        self.h.lua.execute(r'''
            _GameRequestBridgeSupportLogic.AuthorizeRead=function()return 'OK'end
            bridge={SendTrackedResult=function(_,action,ok,code,message,payload,version,id,user)
                assert(action=='GetOperatorCommands' and version==2 and id=='request-audit' and user=='operator')
                envelope={ok=ok,code=code,wire=_HttpService:JSONDecode(payload)}
            end}
            _LiveOpsRuntimeCatalogSupportLogic.Events={event={enabled=false,startUtcMs=1,endUtcMs=2}}
            _LiveOpsRuntimeCatalogSupportLogic.Messages={notice={message='kept notice',priority=1,enabled=true}}
            _LiveOpsCatalogLogic.Flags={flag={clientSync=true}}
            _OperationalFlagLogic.GetValue=function()return 'kept flag'end
            _GlobalMailCampaignLogic.LoadCampaigns=function()return {campaigns={{campaignId='kept campaign'}}}end
            _MailCatalogLogic.EnsureLoaded=function()return true end
            _MailCatalogLogic.MailTemplates={template={enabled=true,title='kept template',templateId='template'}}
            _OperatorAccountFieldCatalogLogic.MailAssetRows=function()return {{id='kept asset',kind='ITEM',maxQuantity=7}}end
            _OperatorAuthorizationLogic.ProjectOwnRoles=function()return {verified=true,roles={'READ'}}end
            function requestWire()
                _GameRequestBridgeOperatorLogic:GetCommands(bridge,'operator','','request-audit')
                return envelope
            end
            failures['day:0']=true
            local unavailable=requestWire()
            local admin=unavailable.wire.admin
            assert(unavailable.ok and unavailable.code=='OK' and admin.auditState=='UNAVAILABLE')
            assert(admin.auditErrorCode=='AUDIT_UNAVAILABLE' and admin.audit==nil)
            assert(admin.eventRevision==1 and admin.announcementRevision==1 and admin.ownRole.verified)
            assert(admin.events[1].eventId=='event' and admin.messages[1].message=='kept notice' and admin.flags[1].value=='kept flag')
            assert(admin.campaigns[1].campaignId=='kept campaign' and admin.mailTemplates[1].title=='kept template')
            assert(admin.mailAssets[1].id=='kept asset' and #unavailable.wire.candidates==1)
            failures={}
            local fresh=requestWire();assert(fresh.ok and fresh.wire.admin.auditState=='FRESH' and #fresh.wire.admin.audit==3)
            assert(fresh.wire.admin.auditErrorCode==nil)
            _SharedStorageLogic.ReadOperatorAuditPartition=function()return {ok=true,keys={},values={}}end
            raws={}
            local empty=requestWire();assert(empty.ok and empty.wire.admin.auditState=='FRESH' and #empty.wire.admin.audit==0)
            assert(empty.wire.admin.auditErrorCode==nil)
            _OperatorAuthorizationLogic.ResolveCapability=function()return {ok=false,code='FORBIDDEN'}end
            local denied=requestWire();assert(not denied.ok and denied.wire.admin==nil)
            assert(writes==0)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
