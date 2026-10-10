"""Validate the whole released restriction document before global pruning or CAS.

Authored policy methods and JSON-safe serialization use synthetic storage ports.
No Maker, live policies, account data, platform locks or sessions are accessed.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorRestrictionSchemaBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('OperatorRestrictionLogic')
        self.h.lua.execute(r'''
            restriction=_OperatorRestrictionLogic
            restriction.PolicyRules={OPS_PRIVILEGED_REASON_MIN=1,OPS_REASON_MAX=500,
                OPS_RESTRICTION_MAX_HOURS=24,OPS_RESTRICTION_CACHE_SECONDS=10}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _UtilLogic.ElapsedSeconds=100
            _OperatorAuthorizationLogic={HasCapability=function() return true end}
            _OperatorInspectionPolicyLogic={IsProfileCode=function(_,value) return value=='profile-a' end}
            swaps,seeds,elections,readFailure=0,0,0,false
            saved=''
            _SharedStorageLogic={
                Get=function(_,name,key)
                    assert(name=='DE_GAMEPLAY_RESTRICTIONS_V1' and key=='policies:v1')
                    return {ok=not readFailure,stale=false,value=saved}
                end,
                CompareAndSwap=function(_,name,key,expected,nextRaw)
                    assert(name=='DE_GAMEPLAY_RESTRICTIONS_V1' and key=='policies:v1' and expected==saved)
                    swaps=swaps+1; saved=nextRaw; return {ok=true,code='OK'}
                end,
                ElectInitializer=function(_,name,key)
                    assert(name=='DE_LIVEOPS_INIT_V1' and key=='gameplay-restriction-policies:v1')
                    elections=elections+1; return {ok=true}
                end,
                SetOnce=function(_,name,key,raw)
                    assert(saved=='');seeds=seeds+1;saved=raw;return {ok=true}
                end
            }
            function document()
                return {schemaVersion=1,profiles={
                    ['profile-a']={schemaVersion=1,revision=4,rules={MARKET={untilUtcMs=5000,reason='existing'}}},
                    ['profile-b']={schemaVersion=1,revision=2,rules={SHOP={untilUtcMs=6000,reason='retained'}},
                        extension={auditId='retained-audit',enabled=false}}},extension={enabled=false}}
            end
            function execute()
                return restriction:Execute('operator',{'restriction','profile-a','EQUIPMENT','1','case:review'})
            end
            function reject(raw)
                saved=raw;swaps,seeds,elections=0,0,0;restriction.Cache={}
                local loaded=restriction:Load('profile-a')
                assert(not loaded.ok and loaded.code=='RESTRICTION_INVALID','invalid document was interpreted as policy')
                assert(restriction:Check('profile-a','RequestPurchaseShopProduct')=='RESTRICTION_INVALID')
                local result=execute()
                assert(not result.ok and result.code=='RESTRICTION_INVALID')
                assert(saved==raw and swaps==0 and seeds==0 and elections==0,'invalid original was changed')
            end
        ''')

    def test_profile_array_and_unrelated_invalid_policy_block_whole_document_rewrite(self):
        self.h.lua.execute(r'''
            for _,cause in ipairs({'ARRAY','OTHER_POLICY','RULE_MAP','RULE','TIME','REVISION','VERSION'}) do
                local body=document()
                if cause=='ARRAY' then body.profiles={body.profiles['profile-b']} end
                if cause=='OTHER_POLICY' then body.profiles['profile-b']='broken' end
                if cause=='RULE_MAP' then body.profiles['profile-b'].rules={{untilUtcMs=5000}} end
                if cause=='RULE' then body.profiles['profile-b'].rules.SHOP='broken' end
                if cause=='TIME' then body.profiles['profile-b'].rules.SHOP.untilUtcMs='future' end
                if cause=='REVISION' then body.profiles['profile-b'].revision='2' end
                if cause=='VERSION' then body.profiles['profile-b'].schemaVersion=2 end
                reject(_HttpService:JSONEncode(body))
            end
            local body=document(); body.schemaVersion=2;reject(_HttpService:JSONEncode(body))
            reject('{bad-json')
        ''')

    def test_released_v1_update_and_reload_preserve_other_active_scopes_and_extensions(self):
        self.h.lua.execute(r'''
            saved=_HttpService:JSONEncode(document())
            local result=execute()
            assert(result.ok and result.report.revision==5 and result.report.platformAccountUnaffected)
            local reloaded=restriction:Load('profile-a')
            assert(reloaded.ok and reloaded.data.rules.MARKET.reason=='existing')
            assert(reloaded.data.rules.EQUIPMENT.untilUtcMs==3601000)
            assert(reloaded.all.profiles['profile-b'].revision==2)
            assert(reloaded.all.profiles['profile-b'].rules.SHOP.reason=='retained')
            assert(reloaded.all.profiles['profile-b'].extension.auditId=='retained-audit')
            assert(reloaded.all.profiles['profile-b'].extension.enabled==false and reloaded.all.extension.enabled==false)
            assert(swaps==1 and seeds==0 and elections==0)
        ''')

    def test_empty_seed_and_omitted_v1_empty_profile_map_stay_readable_without_platform_state(self):
        self.h.lua.execute(r'''
            saved=_HttpService:JSONEncode({schemaVersion=1})
            assert(restriction:Load('profile-a').ok)
            assert(execute().ok and swaps==1 and seeds==0 and elections==0)
            saved='';swaps,seeds,elections=0,0,0
            assert(execute().ok)
            assert(swaps==1 and seeds==1 and elections==1)
            local reloaded=restriction:Load('profile-a')
            assert(reloaded.ok and reloaded.data.revision==1 and reloaded.data.rules.EQUIPMENT.reason=='case:review')
        ''')

    def test_storage_failure_preserves_original_and_never_creates_policy_defaults(self):
        self.h.lua.execute(r'''
            saved=_HttpService:JSONEncode(document());local original=saved;readFailure=true
            assert(restriction:Check('profile-a','RequestPurchaseShopProduct')=='RESTRICTION_UNAVAILABLE')
            assert(execute().code=='RESTRICTION_UNAVAILABLE')
            assert(saved==original and swaps==0 and seeds==0 and elections==0)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
