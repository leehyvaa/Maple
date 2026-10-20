"""Settings commands edit owned fields while preserving released extensions.

Actual detached component drafts, domain setters and payload publication run
through host JSON, without Maker or live account access.
"""
from pathlib import Path
import sys
import unittest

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
            resources = setmetatable({PayloadJson='',CachedJson='',CachedData=nil}, {__index=_PlayerResourceComponent})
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


if __name__ == '__main__':
    unittest.main()
