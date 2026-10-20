"""Initial migration commits use frozen writes and protected UI until authoritative reload."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import bootstrap_load_retry_regression as ports


class BootstrapWriteRecoveryRegression(unittest.TestCase):
    def setUp(self):
        ports.BootstrapCodecRewriteRegressionTests.make_case(self)
        self.h.load_class('PersistenceWriteRecoveryLogic')
        self.h.load_class('PersistenceRecoveryStepLogic')
        self.lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function()return true end}
            _UtilLogic.ElapsedSeconds=0
            _GameRequestBridgeSessionLogic={NotifyProfileRecovered=function()notified=(notified or 0)+1 end,
                NotifyBootstrapReady=function()notified=(notified or 0)+1 end}
            local nextTimer=0
            timers={}
            _TimerService.SetTimerOnce=function(_,callback,delay)
                nextTimer=nextTimer+1;timers[nextTimer]={callback=callback,delay=delay};return nextTimer end
            _TimerService.ClearTimer=function(_,id)timers[id]=nil end
            function fireBootstrap()
                local id=rewrite_manager.LoadRetryTimerId
                local timer=timers[id];assert(timer~=nil,'missing automatic bootstrap recovery')
                timers[id]=nil;_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay
                timer.callback()
            end
        ''')

    def test_committed_but_missing_ack_reloads_automatically_without_kick_or_regrant(self):
        self.lua.execute('''
            rewrite_ack='EMPTY'
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_kicks==0 and rewrite_writes==1 and rewrite_manager._T.protectedShell)
            assert(not rewrite_manager.RequestReady and rewrite_manager._T.pendingBootstrapCommit~=nil)
            rewrite_ack='ALL'
            fireBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_writes==1)
            assert(rewrite_reads==3 and rewrite_kicks==0 and notified==1)
            assert(rewrite_manager._T.pendingBootstrapCommit==nil and not rewrite_manager._T.protectedShell)
        ''')

    def test_failed_completed_write_replays_identical_strings_once_then_reloads(self):
        self.lua.execute('''
            local storage=rewrite_storages['rewrite-profile']
            local native=storage.TransactSetAndWait
            local calls=0;local frozen=nil
            storage.TransactSetAndWait=function(self,values)
                calls=calls+1
                if calls==1 then
                    frozen=copy(values);rewrite_writes=rewrite_writes+1
                    return 1000001,{}
                end
                for key,raw in pairs(frozen)do assert(values[key]==raw,'bootstrap recomputed its migration')end
                for key in pairs(values)do assert(frozen[key]~=nil)end
                return native(self,values)
            end
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_reads==1 and calls==1 and rewrite_kicks==0 and not rewrite_manager.RequestReady)
            fireBootstrap()
            assert(calls==2 and rewrite_writes==2 and rewrite_reads==3 and rewrite_manager.RequestReady)
            assert(notified==1 and rewrite_hooks==#_AccountLoginHookRegistryLogic.RequiredHookIds)
        ''')

    def test_uncertain_native_exception_never_blindly_replays_or_kicks(self):
        self.lua.execute('''
            rewrite_mode='THROW';rewrite_persist=false
            rewrite_manager:LoadAndBootstrap()
            for i=1,4 do fireBootstrap() end
            assert(rewrite_kicks==0 and rewrite_writes==1 and rewrite_reads==5)
            assert(rewrite_manager._T.protectedShell and not rewrite_manager.RequestReady)
            assert(rewrite_manager.LoadRetryTimerId>0 and rewrite_hooks==0)
            -- A late successful original request is then observed, without another submission.
            for key,raw in pairs(rewrite_manager._T.pendingBootstrapCommit.values)do rewrite_durable[key]=raw end
            rewrite_mode='OK';rewrite_persist=true
            fireBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_writes==1 and rewrite_kicks==0)
        ''')

    def test_legacy_source_does_not_replace_the_canonical_absence_witness(self):
        ports.BootstrapCodecRewriteRegressionTests.make_case(self, legacy_owner=True)
        self.lua.execute('''
            local owner=rewrite_owner
            local context={player=owner.PlayerComponent,storage=rewrite_storages['rewrite-profile'],
                legacyStorage=rewrite_storages['rewrite-user']}
            local loaded=rewrite_manager:LoadBootstrapStoragePayloads(context,
                _PersistenceDomainRegistryLogic:GetStorageKeys(),_PersistenceDomainRegistryLogic:GetLegacyStorageKeys())
            assert(loaded.ok and next(context.canonicalBefore)==nil)
            for _,key in ipairs(_PersistenceDomainRegistryLogic:GetStorageKeys())do
                assert(context.canonicalAbsent[key] and loaded.physicalValues[key]~=nil)
            end
            assert(rewrite_reads==2 and rewrite_writes==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
