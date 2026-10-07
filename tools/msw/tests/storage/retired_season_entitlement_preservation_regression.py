"""Retired season ownership survives entitlement normalization and Resources I/O.

The legacy shape is BuildSeasonState from c9f4dc08's parent: seasonId, xp,
premiumUnlocked, freeClaimed and premiumClaimed. Copies include earned progress,
claims and an unknown nested field. Native JSON/storage are host ports; the
authored entitlement and current Resources PASS_THROUGH codec methods run.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RetiredSeasonEntitlementPreservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class('EntitlementStateDomainLogic')
        cls.h.load_class('PersistencePayloadCodecLogic', {'EncodePayload', 'DecodePayload'})

    def setUp(self):
        self.h.lua.execute('''
            _MonetizationCatalogLogic={EnsureLoaded=function() return true end,
                GetWalletDefaults=function() return {dimension_crystal=0} end}
            d=_EntitlementStateDomainLogic
            descriptor={domainKey='Resources',codecId='PASS_THROUGH',schemaVersion=4}
            legacy={schemaVersion=1,seasonId='PASS-S27',xp=375,premiumUnlocked=true,
                freeClaimed={schemaVersion=1,['tier:1']=true,['tier:4']=true},
                premiumClaimed={schemaVersion=1,['tier:1']=true},
                retainedExtension={grantId='earned-before-retirement',amount=9}}
            data={schemaVersion=4,dataVersion=17,wallet={dimension_crystal=31},
                appliedOps={schemaVersion=1,['purchase:old']='committed-receipt'},
                pendingJobs={schemaVersion=1,work={id='running-job',progress=3}},
                convenience={schemaVersion=1,seasonPass=copy(legacy),
                    monthlyPass={expiresAtUtcMs=9000,lastDailyGrantDay=12},
                    cosmetics={schemaVersion=1,owned='kept'},
                    champions={schemaVersion=1,titles={schemaVersion=1},claims={schemaVersion=1}}}}
            original=_HttpService:JSONEncode(data)
            function assertLegacy(value)
                assert(type(value)=='table','retired season ownership was deleted')
                assert(value.seasonId==legacy.seasonId and value.xp==375 and value.premiumUnlocked)
                assert(value.freeClaimed['tier:1'] and value.freeClaimed['tier:4'])
                assert(value.premiumClaimed['tier:1'])
                assert(value.retainedExtension.grantId=='earned-before-retirement' and value.retainedExtension.amount==9)
            end
        ''')

    def test_complete_legacy_state_is_unchanged_and_does_not_mark_dirty(self):
        self.h.lua.execute('''
            local before=_HttpService:JSONEncode(data)
            local result=d:EnsureData(data,1000000)
            assert(result.ok and not result.changed)
            assertLegacy(data.convenience.seasonPass)
            assert(_HttpService:JSONEncode(data)==before)
        ''')

    def test_active_default_completion_preserves_legacy_progress_and_is_idempotent(self):
        self.h.lua.execute('''
            data.convenience.champions=nil;data.convenience.monthlyPass.lastDailyGrantDay=nil
            assert(d:EnsureData(data,1000000).changed)
            assertLegacy(data.convenience.seasonPass)
            assert(data.convenience.monthlyPass.expiresAtUtcMs==9000)
            assert(data.convenience.monthlyPass.lastDailyGrantDay==-1)
            assert(not d:EnsureData(data,2000000).changed)
            assertLegacy(data.convenience.seasonPass)
        ''')

    def test_resources_read_normalize_write_reload_keeps_progress_receipts_and_work(self):
        self.h.lua.execute('''
            local codec=_PersistencePayloadCodecLogic
            local loaded=codec:DecodePayload(original,descriptor);assert(loaded.ok)
            local state=_HttpService:JSONDecode(loaded.logicalJson)
            assert(d:EnsureData(state,1000000).ok)
            local stored=codec:EncodePayload(_HttpService:JSONEncode(state),descriptor);assert(stored.ok)
            local restored=codec:DecodePayload(stored.storedJson,descriptor);assert(restored.ok)
            local reloaded=_HttpService:JSONDecode(restored.logicalJson)
            assertLegacy(reloaded.convenience.seasonPass)
            assert(reloaded.appliedOps['purchase:old']=='committed-receipt')
            assert(reloaded.wallet.dimension_crystal==31 and reloaded.dataVersion==17)
            assert(reloaded.pendingJobs.work.id=='running-job' and reloaded.pendingJobs.work.progress==3)
            assert(not d:EnsureData(reloaded,2000000).changed)
            preservedReloadJson=restored.logicalJson
        ''')
        # JSON object order is not a storage contract; compare every retained value.
        self.assertEqual(json.loads(self.h.lua.globals().preservedReloadJson),
                         json.loads(self.h.lua.globals().original))

    def test_retired_payload_is_not_reinterpreted_by_current_season_or_schema(self):
        self.h.lua.execute('''
            data.convenience.seasonPass={schemaVersion=99,seasonId='unrecognized-legacy',
                purchased=true,progress={earned=123},receipt='keep-exact'}
            local before=_HttpService:JSONEncode(data.convenience.seasonPass)
            assert(d:EnsureData(data,1000000).ok)
            assert(_HttpService:JSONEncode(data.convenience.seasonPass)==before)
            assert(d:IsMonthlyPassActive(data,8000))
            assert(not d:IsMonthlyPassActive(data,10000))
            assert(_HttpService:JSONEncode(data.convenience.seasonPass)==before)
        ''')

    def test_new_account_does_not_recreate_retired_feature(self):
        self.h.lua.execute('''
            data.convenience=nil
            assert(d:EnsureData(data,1000).ok)
            assert(data.convenience.seasonPass==nil)
            assert(not d:IsMonthlyPassActive(data,1000))
        ''')

    def test_catalog_failure_preserves_the_original_snapshot(self):
        self.h.lua.execute('''
            _MonetizationCatalogLogic.EnsureLoaded=function() return false end
            local result=d:EnsureData(data,1000)
            assert(not result.ok and result.code=='COMMERCE_CATALOG_NOT_READY' and not result.changed)
            assert(_HttpService:JSONEncode(data)==original)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
