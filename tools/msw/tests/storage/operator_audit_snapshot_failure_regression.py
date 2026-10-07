"""Legacy daily audit read failures must not become a successful workspace snapshot.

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
            entry={capabilities={OPERATOR_READ=true}}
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
            function rejected()
                local result=workspace()
                assert(not result.ok and result.code=='AUDIT_UNAVAILABLE','incomplete audit was published as a successful workspace')
                assert(result.admin==nil and result.candidates==nil)
                assert(writes==0)
            end
        ''')

    def test_failed_or_stale_legacy_day_does_not_publish_partial_v2_or_other_day_rows(self):
        self.h.lua.execute(r'''
            local original=_HttpService:JSONEncode(raws)
            for _,cause in ipairs({'READ','STALE'}) do
                if cause=='READ' then failures['day:0']=true else stales['day:0']=true end
                rejected()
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
                rejected()
                assert(raws['day:0']==original)
            end
        ''')

    def test_released_v1_v2_order_false_values_and_utc_normalization_stay_compatible(self):
        self.h.lua.execute(r'''
            local original=_HttpService:JSONEncode(raws)
            local result=workspace()
            assert(result.ok and result.code=='OK' and #result.admin.audit==3)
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
                rejected()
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
                rejected()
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
            pageRows={};noPages=false
            _DataStorageService={
                GetSortableDataStorage=function(_,name)
                    assert(name=='audit-copy_INDEX_V2')
                    return {GetAndWait=function() return indexCode,indexCount end}
                end,
                GetGlobalDataStorage=function(_,name)
                    assert(name=='audit-copy')
                    return {BatchGetAndWait=function()
                        if noPages then return batchCode,nil end
                        return batchCode,{IsLastPage=true,GetCurrentPageDatas=function() return pageRows end}
                    end}
                end
            }
            local original=_HttpService:JSONEncode(raws)
            for _,code in ipairs({1000004,1000005}) do indexCode=code;rejected() end
            indexCode=0;indexCount=-1;rejected()
            indexCount=1;batchCode=1000004;rejected()
            batchCode=0;noPages=true;rejected()
            noPages=false;indexCode=1000002
            assert(workspace().ok,'missing partition must keep legacy history readable')
            indexCode=0;indexCount=0
            assert(workspace().ok,'zero count is valid empty append history')
            indexCount=2;pageRows={{KeyInfo={Key='day:86400000:record:1'},
                Value='{"schemaVersion":2,"recordId":"actual-retained","ok":false}'}}
            local result=workspace()
            assert(result.ok and result.admin.audit[1].recordId=='actual-retained')
            assert(result.admin.audit[1].ok==false,'missing consumed slot must not discard retained rows')
            pageRows[1].Value='';rejected()
            assert(pageRows[1].Value=='' and writes==0 and _HttpService:JSONEncode(raws)==original)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
