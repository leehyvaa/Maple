"""Host policy checks for the client kill bit; native replication is separately Maker-verified."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ResilienceClientFlagRegression(unittest.TestCase):
    def test_cold_on_off_expired_and_teardown_publish_only_cached_decisions(self):
        h = create_harness()
        h.load_class('ResiliencePolicyLogic')
        h.lua.execute('''
            local enabled=false
            _OperationalFlagLogic={IsCachedFeatureEnabled=function(_,flag)
                assert(flag=='RESILIENCE_CLIENT_WAIT_RECOVERY_ENABLED');return enabled end}
            _DataStorageService={GetUserDataStorage=function()error('native access forbidden')end,
                GetGlobalDataStorage=function()error('native access forbidden')end}
            local p=_ResiliencePolicyLogic
            p:OnBeginPlay();assert(not p:IsClientWaitRecoveryEnabled())
            p:OnUpdate(0.016);assert(not p:IsClientWaitRecoveryEnabled())
            enabled=true;p:OnUpdate(0.016);assert(p:IsClientWaitRecoveryEnabled())
            for i=1,100 do p:OnUpdate(0.016) end
            enabled=false;p:OnUpdate(0.016);assert(not p:IsClientWaitRecoveryEnabled())
            enabled=true;p:OnUpdate(0.016);assert(p:IsClientWaitRecoveryEnabled())
            p:OnEndPlay();assert(not p:IsClientWaitRecoveryEnabled())
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
