"""Settings commands edit owned fields while preserving released extensions.

Actual detached component drafts, domain setters and payload publication run
through host JSON, without Maker or live account access.
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PlayerSettingsPreservationRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.lua=self.h.lua
        self.h.load_class('PlayerResourceSettingsDomainLogic')
        self.h.load_class('PlayerResourceComponent', {'RestorePayload','CreateWorkingCopy','ApplySupportPayload',
            'SetAudioSettings','SetDisplaySettings'})
        self.lua.execute('''
            resources = setmetatable({PayloadJson='',CachedJson='',CachedData=nil,
                Entity={GetComponent=function()return nil end}}, {__index=_PlayerResourceComponent})
            resources:RestorePayload(_HttpService:JSONEncode({schemaVersion=4,dataVersion=17,gold=500,
                wallet={held_item=3},appliedOps={schemaVersion=1,['refund:held']={amount=77,marketAckPending=true}},
                financialOps={schemaVersion=1,['bid:held']={status='DEBITED',debit=99}},
                audioSettings={schemaVersion=1,masterVolume=0.2,bgmVolume=0.3,sfxVolume=0.4,devicePreset={id='legacy-device'}},
                displaySettings={schemaVersion=1,reducedMotion=false,contrastPreset={id='legacy-contrast'}}}))
            function assertRights()
                local data=resources:CreateWorkingCopy()
                assert(data.gold==500 and data.wallet.held_item==3)
                assert(data.appliedOps['refund:held'].amount==77 and data.appliedOps['refund:held'].marketAckPending)
                assert(data.financialOps['bid:held'].status=='DEBITED' and data.financialOps['bid:held'].debit==99)
                return data
            end
        ''')

    def test_audio_edit_preserves_extensions_receipts_and_noop_revision(self):
        self.lua.execute('''
            local result=resources:SetAudioSettings(0.75,0.8,0.9)
            assert(result.ok and result.mutated)
            local saved=resources.PayloadJson
            resources:RestorePayload(saved)
            local data=assertRights()
            assert(data.audioSettings.devicePreset and data.audioSettings.devicePreset.id=='legacy-device')
            assert(data.audioSettings.masterVolume==0.75 and data.displaySettings.contrastPreset.id=='legacy-contrast')
            assert(data.dataVersion==18)
            result=resources:SetAudioSettings(0.75,0.8,0.9)
            assert(result.ok and not result.mutated and resources.PayloadJson==saved)
        ''')

    def test_display_edit_preserves_extensions_receipts_and_noop_revision(self):
        self.lua.execute('''
            local result=resources:SetDisplaySettings(true)
            assert(result.ok and result.mutated)
            local saved=resources.PayloadJson
            resources:RestorePayload(saved)
            local data=assertRights()
            assert(data.displaySettings.contrastPreset and data.displaySettings.contrastPreset.id=='legacy-contrast')
            assert(data.displaySettings.reducedMotion and data.audioSettings.devicePreset.id=='legacy-device')
            assert(data.dataVersion==18)
            result=resources:SetDisplaySettings(true)
            assert(result.ok and not result.mutated and resources.PayloadJson==saved)
        ''')

    def test_map_landmark_toggles_save_beside_legacy_display_fields(self):
        # 2026-10-20: map toggles live in displaySettings.mapLandmarks; saves without them read boss-on defaults.
        self.lua.execute('''
            local domain=_PlayerResourceSettingsDomainLogic
            local defaults=domain:NormalizeMapLandmarks(nil)
            assert(defaults.BOSS==true and defaults.TREASURE==false and defaults.ALTAR==false)
            local result=resources:SetDisplaySettings(false,{BOSS=true,TREASURE=false,ALTAR=false})
            assert(result.ok and not result.mutated, 'defaults on a legacy save are not a change')
            local before=resources.PayloadJson
            result=resources:SetDisplaySettings(false,{BOSS=false,TREASURE=true,ALTAR=false})
            assert(result.ok and result.mutated and resources.PayloadJson~=before)
            resources:RestorePayload(resources.PayloadJson)
            local data=assertRights()
            local saved=data.displaySettings.mapLandmarks
            assert(saved.BOSS==false and saved.TREASURE==true and saved.ALTAR==false)
            assert(data.displaySettings.schemaVersion==1 and data.displaySettings.contrastPreset.id=='legacy-contrast')
            -- A reduced-motion edit without toggles keeps the saved toggles.
            result=resources:SetDisplaySettings(true)
            assert(result.ok and result.mutated)
            resources:RestorePayload(resources.PayloadJson)
            saved=assertRights().displaySettings.mapLandmarks
            assert(saved.BOSS==false and saved.TREASURE==true and saved.ALTAR==false)
            -- Malformed entries fall back to the defaults instead of failing.
            local odd=domain:NormalizeMapLandmarks({BOSS='yes',ALTAR=true})
            assert(odd.BOSS==true and odd.TREASURE==false and odd.ALTAR==true)
        ''')


class MapLandmarkLiveCompatibility(unittest.TestCase):
    """2026-10-20 live writer/reader, candidate settings, codecs and cold loader.

    Public synthetic thirteen-domain input only. This reuses the declared
    native-RAM and unrelated-domain validation ports of the existing release
    fixture. Actual Resources migration/full validation and settings mutations
    execute. It does not claim native RPC/UI rendering or all-account coverage.
    """

    LIVE = '24652947abd7d86b168b64341b4d23c81d75ea09'

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/resilience'))
        import shop_native_recovery_regression as release_fixture
        cls.release_fixture = release_fixture
        # Archive the newly published baseline, never the former a23 baseline.
        with patch.object(release_fixture, 'RELEASE', cls.LIVE):
            release_fixture.ShopReleaseCompatibility.setUpClass()

    @classmethod
    def tearDownClass(cls):
        cls.release_fixture.ShopReleaseCompatibility.old_tree.cleanup()

    def setUp(self):
        self.fixture = self.release_fixture.ShopReleaseCompatibility()

    def tearDown(self):
        self.fixture.doCleanups()

    def writer(self, *, live=False, bundled=False, physical=None, serial=0):
        case = self.fixture.make_case(old=live, bundled=bundled, physical=physical)
        # The harness captured this case's source inventory (live or candidate).
        case.h.load_class('PlayerResourceSettingsDomainLogic')
        case.h.load_class('PlayerResourceComponent', {'SetDisplaySettings'})
        case.lua.globals().landmark_serial = serial
        case.lua.execute('''
            resources.SetDisplaySettings=_PlayerResourceComponent.SetDisplaySettings
            compat_guid=landmark_serial
            function save_landmark_settings(motion,toggles)
                local result=resources:SetDisplaySettings(motion,toggles)
                assert(result.ok and result.mutated)
                coordinator:MarkDomainDirty('Resources')
                assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'DISPLAY_SETTINGS_COMPAT'))
                assert(unexpectedNative==0)
            end
        ''')
        return case

    @staticmethod
    def stored(case):
        return dict(case.lua.globals().stored.items())

    def assert_unchanged_other_domains_and_journals(self, case, physical, expected, previous):
        self.assertTrue(self.fixture.logical(case, physical) == expected,
                        'settings changed unrelated logical domain/receipt content')
        for key, raw in previous.items():
            if key.startswith('opsjournal:'):
                self.assertEqual(raw, physical[key], 'settings rewrote a prior journal')

    def test_new_live_candidate_new_live_roundtrip_keeps_landmarks_and_nil_setter(self):
        for bundled in (False, True):
            with self.subTest(bundled=bundled):
                live = self.writer(live=True, bundled=bundled, serial=1000)
                original = self.stored(live)
                expected = self.fixture.logical(live, original)
                live.lua.execute('''
                    save_landmark_settings(false,{BOSS=false,TREASURE=true,ALTAR=true})
                ''')
                saved_live = self.stored(live)
                expected['Resources']['displaySettings']['mapLandmarks'] = {
                    'BOSS': False, 'TREASURE': True, 'ALTAR': True}
                expected['Resources']['dataVersion'] += 1
                self.assert_unchanged_other_domains_and_journals(live, saved_live, expected, original)
                candidate_load = self.fixture.cold_load(saved_live, old=False)
                self.assertTrue(self.fixture.logical(candidate_load, saved_live) == expected)

                candidate = self.writer(physical=saved_live, serial=2000)
                candidate.lua.execute('save_landmark_settings(true,nil)')
                saved_candidate = self.stored(candidate)
                expected['Resources']['displaySettings']['reducedMotion'] = True
                expected['Resources']['dataVersion'] += 1
                self.assert_unchanged_other_domains_and_journals(
                    candidate, saved_candidate, expected, saved_live)
                live_load = self.fixture.cold_load(saved_candidate, old=True)
                self.assertTrue(self.fixture.logical(live_load, saved_candidate) == expected)

                again = self.writer(live=True, physical=saved_candidate, serial=3000)
                again.lua.execute('save_landmark_settings(false,nil)')
                saved_again = self.stored(again)
                expected['Resources']['displaySettings']['reducedMotion'] = False
                expected['Resources']['dataVersion'] += 1
                self.assert_unchanged_other_domains_and_journals(
                    again, saved_again, expected, saved_candidate)
                final = self.fixture.cold_load(saved_again, old=False)
                self.assertTrue(self.fixture.logical(final, saved_again) == expected)

    def test_candidate_migration_and_scoped_display_repair_preserve_landmark_lexical_node(self):
        live = self.writer(live=True, serial=4000)
        live.lua.execute('save_landmark_settings(false,{BOSS=false,TREASURE=true,ALTAR=true})')
        case = self.fixture.cold_load(self.stored(live), old=False)
        case.h.load_class('ResilienceScopedRepairLogic')
        case.lua.execute(r'''
            local original=rewrite_components['script.PlayerResourceComponent']:GetData()
            local data=copy(original)
            data.displaySettings.reducedMotion='invalid'
            data.displaySettings.contrastPreset={id='retained-display-extension'}
            local raw=_HttpService:JSONEncode(data)
            local lexical=[[{ "B\u004fSS" : false, "TREASURE":true, "ALTAR" : true }]]
            local replaced
            raw,replaced=string.gsub(raw,'"mapLandmarks":%b{}',function()
                return '"mapLandmarks":'..lexical end,1)
            assert(replaced==1)
            local checked=_PlayerResourceMigrationSupportLogic:SupportValidateStoredSettings(
                _HttpService:JSONDecode(raw))
            assert(checked.ok and #checked.presentationRepairs==1
                and checked.presentationRepairs[1]=='displaySettings')
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)
                return flag=='RESILIENCE_REPAIR_DISPLAY_V1_ENABLED' end}
            local migrated=_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(
                _HttpService:JSONDecode(raw),{})
            assert(migrated.ok and migrated.payloadJson~=nil)
            local migrationData=_HttpService:JSONDecode(migrated.payloadJson)
            assert(migrationData.displaySettings.mapLandmarks.BOSS==false
                and migrationData.displaySettings.mapLandmarks.TREASURE==true
                and migrationData.displaySettings.mapLandmarks.ALTAR==true)
            assert(migrationData.displaySettings.contrastPreset.id=='retained-display-extension')
            local repair=_ResilienceScopedRepairLogic:BuildPayload(raw)
            assert(repair.ok,repair.code)
            -- The existing lexical renderer normalizes inter-token whitespace;
            -- it must retain the node's escaped key and scalar spelling.
            local retained=[[{"B\u004fSS":false,"TREASURE":true,"ALTAR":true}]]
            assert(string.find(repair.value,retained,1,true)~=nil,
                'scoped repair changed or deleted the landmark lexical node')
            -- Original preservation has the stronger byte contract: quarantine
            -- keeps the unmodified source, including its inter-token spaces.
            local physical={keys={'Resources'},values={Resources=repair.value}}
            local copies=_PersistenceBootstrapWriteBatchLogic:AddQuarantineCopies(
                physical,{'Resources'},{bundles={}},{Resources=raw},
                'landmark-source-0123456789abcdef')
            assert(copies.ok and #copies.copies==1)
            assert(physical.values[copies.copies[1].key]==raw)
            assert(string.find(physical.values[copies.copies[1].key],lexical,1,true)~=nil)
            local fixed=_HttpService:JSONDecode(repair.value)
            assert(fixed.displaySettings.reducedMotion==false
                and fixed.displaySettings.schemaVersion==1
                and fixed.displaySettings.contrastPreset.id=='retained-display-extension')
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(fixed))
            assert(_ResilienceScopedRepairLogic:EconomicFingerprint(raw)
                ==_ResilienceScopedRepairLogic:EconomicFingerprint(repair.value))
            assert(rewrite_writes==0 and #rewrite_unexpected_io==0)
        ''')


if __name__ == '__main__':
    unittest.main()
