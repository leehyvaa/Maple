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
        self.h.load_class('OperatorPlayerDirectoryLogic', {'ReadAccessCode', 'ResolveReadAccessCode', 'IsRevoked'})
        self.h.lua.execute(r'''
            allowAccount, allowRaw, authUnavailable, directoryEnabled = true, true, false, true
            afterRead, afterAuth, reads, sections = nil, nil, 0, 0
            _UtilLogic.ElapsedSeconds = 100
            _OperationsPolicyCatalogLogic = {GetRules=function()
                return {OPS_DETAIL_CACHE_SECONDS=120, OPS_PAGE_SIZE=20}
            end}
            _OperatorFeatureGateSupportLogic = {IsEnabled=function(_,flag)
                assert(flag=='OPERATOR_PLAYER_DIRECTORY_ENABLED'); return directoryEnabled
            end}
            _OperatorAuthorizationLogic = {
                HasCapability=function(_, userId, capability)
                    return capability == 'ACCOUNT_RAW_READ' and allowRaw
                end,
                ResolveCapability=function(_, userId, capability)
                    assert(userId == 'operator' and (capability == 'ACCOUNT_RAW_READ' or capability == 'ACCOUNT_READ'))
                    if capability=='ACCOUNT_RAW_READ' and afterAuth ~= nil then afterAuth() end
                    if authUnavailable then return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'} end
                    local allowed=capability=='ACCOUNT_RAW_READ' and allowRaw or capability=='ACCOUNT_READ' and allowAccount
                    return {ok=allowed,code=allowed and 'OK' or 'FORBIDDEN',entry={capabilities={
                        ACCOUNT_READ=allowAccount,ACCOUNT_RAW_READ=allowRaw}}}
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
            -- Since 1cc6a43c a fresh shared read is projected once as a candidate (validated before it is
            -- adopted into the snapshot) and once for the published page; both are pure projections of one read.
            assert(sections==2 and reads==1)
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
            -- Unavailable (not revoked) authority keeps the selection (IsRevoked contract) but adopts no read.
            local kept=detail.Snapshots.operator
            assert(kept~=nil and kept.read==nil and sections==0)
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

    def test_directory_gate_closing_during_final_raw_read_blocks_diagnostic(self):
        self.h.lua.execute(r'''
            afterAuth=function() directoryEnabled=false end
            local denied=query()
            assert(not denied.ok and denied.code=='FEATURE_DISABLED' and denied.rows==nil,denied.code)
            assert(detail.Snapshots.operator==nil and sections==0 and reads==1)
        ''')

    def test_raw_only_roster_after_final_read_cannot_replace_account_authority(self):
        self.h.lua.execute(r'''
            afterAuth=function() allowAccount=false end
            local denied=query()
            assert(not denied.ok and denied.code=='OPERATOR_FORBIDDEN' and denied.rows==nil,denied.code)
            assert(allowRaw and detail.Snapshots.operator==nil and sections==0 and reads==1)
        ''')

    def test_legacy_all_capability_still_allows_complete_diagnostic_scope(self):
        self.h.lua.execute(r'''
            _OperatorAuthorizationLogic.ResolveCapability=function(_,user,capability)
                return {ok=true,code='OK',entry={capabilities={ALL=true}}}
            end
            local result=query()
            assert(result.ok and result.section=='diagnostic' and result.rows[1].Resources.byteCount==123)
            assert(reads==1 and sections==0)
        ''')

    def test_ordinary_read_policy_keeps_one_roster_read_and_existing_error_codes(self):
        self.h.lua.execute(r'''
            local calls=0
            _OperatorAuthorizationLogic.ResolveCapability=function(_,user,capability)
                assert(capability=='ACCOUNT_READ');calls=calls+1;return {ok=true,code='OK'}
            end
            assert(_OperatorPlayerDirectoryLogic:ReadAccessCode('operator')=='OK' and calls==1)
            directoryEnabled=false
            assert(_OperatorPlayerDirectoryLogic:ReadAccessCode('operator')=='FEATURE_DISABLED' and calls==2)
            _OperatorAuthorizationLogic.ResolveCapability=function()return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'}end
            assert(_OperatorPlayerDirectoryLogic:ReadAccessCode('operator')=='OPERATOR_AUTH_UNAVAILABLE')
            assert(reads==0 and sections==0)
        ''')


if __name__ == '__main__':
    unittest.main()
