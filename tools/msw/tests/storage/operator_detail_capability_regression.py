"""Production detail DTO authority across a yielding account read; no UI or storage writes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorDetailCapabilityRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorPlayerDetailLogic')
        self.h.lua.execute(r'''
            allowAccount, allowRaw, authUnavailable = true, true, false
            afterRead, afterAuth, reads, sections = nil, nil, 0, 0
            _UtilLogic.ElapsedSeconds = 100
            _OperationsPolicyCatalogLogic = {GetRules=function()
                return {OPS_DETAIL_CACHE_SECONDS=120, OPS_PAGE_SIZE=20}
            end}
            _OperatorPlayerDirectoryLogic = {ReadAccessCode=function()
                return allowAccount and 'OK' or 'OPERATOR_FORBIDDEN'
            end}
            _OperatorAuthorizationLogic = {
                HasCapability=function(_, userId, capability)
                    return capability == 'ACCOUNT_RAW_READ' and allowRaw
                end,
                ResolveCapability=function(_, userId, capability)
                    assert(userId == 'operator' and capability == 'ACCOUNT_RAW_READ')
                    if afterAuth ~= nil then afterAuth() end
                    if authUnavailable then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
                    return {ok=allowAccount and allowRaw,code=allowAccount and allowRaw and 'OK' or 'FORBIDDEN'}
                end
            }
            _OperatorInspectionPolicyLogic = {IsProfileCode=function(_, code) return code == 'PROFILE01' end}
            _OperatorAccountReadAdapterLogic = {
                ReadDomains=function()
                    reads=reads+1
                    if afterRead ~= nil then afterRead() end
                    return {ok=true,observedAtUtcMs=100000,domains={Resources={
                        status='READABLE',schemaVersion=1,dataVersion=2,byteCount=123,legacy=false}}}
                end,
                SectionRows=function(_, read, section)
                    sections=sections+1
                    return {ok=true,rows={{gold=5}},returnedCount=1,totalKnownCount=1}
                end
            }
            detail = _OperatorPlayerDetailLogic
            function query(snapshotId)
                return detail:Get('operator',{targetProfileCode='PROFILE01',section='diagnostic',
                    snapshotId=snapshotId or ''})
            end
        ''')

    def test_authorized_diagnostic_and_cached_page_keep_one_account_read(self):
        self.h.lua.execute(r'''
            local first=query()
            assert(first.ok and first.section=='diagnostic' and first.rows[1].Resources.byteCount==123)
            local cached=query(first.snapshotId)
            assert(cached.ok and cached.section=='diagnostic' and reads==1 and sections==0)
        ''')

    def test_read_role_uses_summary_without_diagnostic_fields(self):
        self.h.lua.execute(r'''
            allowRaw=false
            local result=query()
            assert(result.ok and result.section=='summary' and result.rows[1].Resources==nil)
            assert(sections==1 and reads==1)
        ''')

    def test_raw_authority_removed_during_account_read_cannot_publish_diagnostic(self):
        self.h.lua.execute(r'''
            afterRead=function() allowRaw=false end
            local denied=query()
            assert(not denied.ok and denied.code=='OPERATOR_FORBIDDEN' and denied.rows==nil)
            assert(detail.Snapshots.operator==nil and sections==0 and reads==1)
            afterRead=nil
            local retry=query()
            assert(retry.ok and retry.section=='summary' and retry.rows[1].Resources==nil)
        ''')

    def test_roster_read_failure_after_account_read_is_unavailable_not_revoked(self):
        self.h.lua.execute(r'''
            afterRead=function() authUnavailable=true end
            local denied=query()
            assert(not denied.ok and denied.code=='OPERATOR_AUTH_UNAVAILABLE' and denied.rows==nil)
            assert(detail.Snapshots.operator==nil and sections==0)
        ''')

    def test_complete_account_authority_removal_during_read_rejects_request(self):
        self.h.lua.execute(r'''
            afterRead=function() allowAccount=false; allowRaw=false end
            local denied=query()
            assert(not denied.ok and denied.code=='OPERATOR_FORBIDDEN' and denied.rows==nil)
            assert(detail.Snapshots.operator==nil and sections==0)
        ''')

    def test_snapshot_canceled_during_final_authority_read_is_not_republished(self):
        self.h.lua.execute(r'''
            afterAuth=function() detail:ReleaseUser('operator') end
            local denied=query()
            assert(not denied.ok and denied.code=='SNAPSHOT_EXPIRED' and denied.rows==nil)
            assert(detail.Snapshots.operator==nil and sections==0)
        ''')


if __name__ == '__main__':
    unittest.main()
