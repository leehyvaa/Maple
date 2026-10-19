"""An existing empty operations document fails closed; no real storage or flags are touched."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperationalEmptyStateRegression(unittest.TestCase):
    def test_overlapping_revision_change_keeps_reconcile_pending_until_reader_is_idle(self):
        h = create_harness()
        h.load_class('OperationalFlagLogic')
        h.lua.execute('''
            _LiveOpsCatalogLogic={Revision=1,EnsureLoaded=function()return true end,
                Flags={OBJECTIVES_ENABLED={valueType='boolean',defaultValue='true',enabled=true}}}
            _LiveOpsOverrideSupportLogic={NotifyFlagRevision=function()end}
            local flags=_OperationalFlagLogic
            local raw=_HttpService:JSONEncode({schemaVersion=1,revision=0,values={OBJECTIVES_ENABLED='true'}})
            local overlap=false
            local reads=0
            _SharedStorageLogic={Get=function()
                reads=reads+1
                local captured=raw
                if overlap then
                    overlap=false
                    assert(flags:SetValue('OBJECTIVES_ENABLED','false'))
                    flags:OnUpdate(0) -- a frame arrives while the older native read is still in flight
                end
                return {ok=true,value=captured,missing=false}
            end,CompareAndSwap=function(_,name,key,expected,nextRaw)
                assert(expected==raw);raw=nextRaw;return {ok=true}
            end}
            flags:RefreshCatalog()
            assert(flags:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            overlap=true
            flags:RefreshCatalog()
            assert(not flags.RefreshInProgress and flags.LastVerifiedAt==0)
            assert(flags.AccDelta>=flags:GetPolicy().FLAG_RECONCILE_SECONDS,
                'an occupied reader cannot consume the newer revision reconciliation')
            local before=reads
            flags:OnUpdate(0)
            assert(reads==before+1 and flags.StorageRevision==1 and flags:IsSnapshotVerified())
            assert(not flags:IsFeatureEnabled('OBJECTIVES_ENABLED'))
        ''')

    def test_corrupt_existing_empty_state_never_admits_or_initializes_default_flags(self):
        h = create_harness()
        h.load_class('OperationalFlagLogic')
        h.lua.execute('''
            _LiveOpsCatalogLogic={Revision=1,EnsureLoaded=function()return true end,
                Flags={OBJECTIVES_ENABLED={valueType='boolean',defaultValue='true',enabled=true}}}
            local writes,reads=0,0
            _SharedStorageLogic={Get=function(_,name,key)
                reads=reads+1;return {ok=true,value='',missing=false}
            end,ElectInitializer=function()writes=writes+1;return {ok=true}end,
                SetOnce=function()writes=writes+1;return {ok=true}end,
                CompareAndSwap=function()writes=writes+1;return {ok=true}end}
            local flags=_OperationalFlagLogic
            local result=flags:LoadState()
            assert(not result.ok and reads==1,'stored empty document must not fall back to defaults or legacy flags')
            flags:RefreshCatalog()
            assert(not flags:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            assert(not flags:SetValue('OBJECTIVES_ENABLED','true') and writes==0)
        ''')

    def test_native_absence_remains_distinct_from_stored_empty_and_allows_existing_initialization(self):
        h = create_harness()
        h.load_class('SharedStorageLogic', {'Get'})
        h.load_class('OperationalFlagLogic')
        h.lua.execute('''
            local shared=_SharedStorageLogic
            local code,raw=0,nil
            _SharedStoragePolicyCatalogLogic={EnsureLoaded=function()return false end}
            _DataStorageService={GetGlobalDataStorage=function()return {GetAndWait=function()return code,raw end}end}
            local absent=shared:Get('flags','state')
            assert(absent.ok and absent.missing==true and absent.value=='')
            raw=''
            local present=shared:Get('flags','state')
            assert(present.ok and present.missing==false and present.value=='')
            code=1000002;raw=nil
            assert(shared:Get('flags','state').missing==true)
            _LiveOpsCatalogLogic={Revision=1,EnsureLoaded=function()return true end,
                Flags={OBJECTIVES_ENABLED={valueType='boolean',defaultValue='true',enabled=true}}}
            local writes=0
            _SharedStorageLogic={Get=function()return {ok=true,value='',missing=true}end,
                ElectInitializer=function()return {ok=true}end,
                SetOnce=function(_,name,key,value)writes=writes+1;return {ok=true}end}
            local flags=_OperationalFlagLogic
            assert(flags:LoadState().ok,'genuinely absent state keeps the approved initialization path')
            flags:RefreshCatalog()
            assert(flags:IsFeatureEnabled('OBJECTIVES_ENABLED'))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
