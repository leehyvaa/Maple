"""One reclaim/restore permission snapshot; authored effects use isolated restore ports."""
import unittest

import operator_restore_regression as restore_fixture


class ReclaimAccessSnapshotTests(unittest.TestCase):
    def setUp(self):
        case = restore_fixture.RestoreTests()
        case.setUp()
        self.h, self.lua = case.h, case.lua
        self.lua.execute('''
            enabled, authorityReads, booleanReads = true, 0, 0
            _OperationalFlagLogic.IsFeatureEnabled=function()return enabled end
            function installChangingAuthority(mode)
                _OperatorAuthorizationLogic.HasCapability=function(_,user,capability)
                    booleanReads=booleanReads+1
                    if mode=='stop' then enabled=false end
                    -- Each old call can see a different entry that grants only its requested permission.
                    return capability=='ASSET_RECLAIM_CURRENCY' or capability=='ASSET_RECLAIM_ITEM'
                end
                _OperatorAuthorizationLogic.ResolveCapability=function(_,user,capability)
                    assert(capability==''); authorityReads=authorityReads+1
                    if mode=='stop' then enabled=false end
                    return {ok=true,entry={capabilities={ASSET_RECLAIM_CURRENCY=true}}}
                end
            end
        ''')

    def test_mixed_assets_cannot_merge_different_roster_snapshots(self):
        self.lua.execute('''installChangingAuthority('split')
            local result=ops:RequireReclaim('op',{{kind='GOLD',id='gold'}, {kind='STACKABLE',id='potion'}})
            assert(not result.ok and result.code=='OPERATOR_FORBIDDEN',result.code)
            assert(authorityReads==1 and booleanReads==0 and commits==0 and writes==0)
        ''')

    def test_gate_closing_during_authority_read_blocks_verdict(self):
        self.lua.execute('''installChangingAuthority('stop')
            local result=ops:RequireReclaim('op',{{kind='GOLD',id='gold'}})
            assert(not result.ok and result.code=='FEATURE_DISABLED',result.code)
            assert(authorityReads==1 and booleanReads==0 and commits==0 and writes==0)
        ''')

    def test_final_restore_cannot_apply_after_gate_closes_during_authority_read(self):
        self.lua.execute('''installChangingAuthority('stop')
            local result=ops:ApplyRestore(owner,'new-restore','actor',receipt.changes,'op')
            assert(not result.ok and result.code=='FEATURE_DISABLED',result.code)
            assert(resourceData.gold==100 and commits==0 and writes==0 and lastReceipt==nil)
        ''')

    def test_valid_legacy_all_and_compound_permissions_use_one_snapshot(self):
        self.lua.execute('''
            _OperatorAuthorizationLogic.HasCapability=function()error('unexpected per-asset read')end
            for _,caps in ipairs({{ALL=true},{ASSET_RECLAIM_CURRENCY=true,ASSET_RECLAIM_ITEM=true}})do
                authorityReads=0
                _OperatorAuthorizationLogic.ResolveCapability=function(_,user,capability)
                    assert(capability=='');authorityReads=authorityReads+1
                    return {ok=true,entry={capabilities=caps}}
                end
                assert(ops:RequireReclaim('op',{{kind='GOLD',id='gold'},{kind='STACKABLE',id='potion'}}).ok)
                assert(authorityReads==1)
            end
            assert(commits==0 and writes==0)
        ''')

    def test_disabled_gate_skips_roster_and_unavailable_authority_keeps_public_denial(self):
        self.lua.execute('''enabled=false
            _OperatorAuthorizationLogic.ResolveCapability=function()error('disabled gate must skip roster')end
            assert(ops:RequireReclaim('op',{{kind='GOLD',id='gold'}}).code=='FEATURE_DISABLED')
            enabled=true
            _OperatorAuthorizationLogic.ResolveCapability=function()return {ok=false,code='OPERATOR_AUTH_UNAVAILABLE'}end
            _OperatorAuthorizationLogic.HasCapability=function()return false end
            assert(ops:RequireReclaim('op',{{kind='GOLD',id='gold'}}).code=='OPERATOR_FORBIDDEN')
            assert(commits==0 and writes==0)
        ''')


if __name__ == '__main__':
    unittest.main()
