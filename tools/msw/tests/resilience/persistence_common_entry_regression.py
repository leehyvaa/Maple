"""Execute common autosave/full-save entry wrappers with explicit native ports.

Reuse the existing storage credit fixture: byte-bucket payloads, domain collection,
native storage/timers and the failure notification are ports. The actual timer,
PDB/hook/coordinator/pipeline chain runs; no Maker scheduler or live DB is used.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
import storage_credit_integration_regression as credit_fixture


class PersistenceCommonEntryRegression(unittest.TestCase):
    def setUp(self):
        credit_fixture.StorageCreditIntegrationRegression.setUp(self)
        credit_fixture.StorageCreditIntegrationRegression.install_coordinator(self)
        self.h.load_class("PlayerDBManagerComponent", {
            "EnsureAutosaveTimer", "SaveDirtySerialized", "IsAnyDomainDirty"})
        self.h.load_class("PersistenceCompositionLogic", {"InstallPersistenceHooksLogicPorts"})
        self.lua.execute(r"""
            _PersistenceCompositionLogic:InstallPersistenceHooksLogicPorts()
            manager.Entity=owner;manager.AutosaveTimerId=0;manager.EnsureAutosaveTimer=nil
            timerCalls=0;autosaveCallback=nil
            _TimerService={SetTimerRepeat=function(_,callback,interval,start)
                timerCalls=timerCalls+1
                assert(interval==600 and start==600,'autosave cadence differs from current catalog')
                autosaveCallback=callback;return 55
            end}
        """)

    def test_actual_autosave_timer_and_hooks_skip_clean_and_flush_dirty_once(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            assert(timerCalls==1 and manager.AutosaveTimerId==55)
            manager:EnsureAutosaveTimer();assert(timerCalls==1)
            autosaveCallback();assert(writes==0)
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
            autosaveCallback()
            assert(writes==1 and batchWrites==1 and transactWrites==0 and not coordinator:IsDirty())
            assert(stored.Resources==payloads.Resources and stored.PlayerCore==payloads.PlayerCore)
            assert(sent.PendingJobs==nil and sent.ActiveRun==nil)
            autosaveCallback();assert(writes==1 and timerCalls==1)
        """)

    def test_actual_autosave_partial_ack_preserves_unsaved_generation_for_next_tick(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'});partial=true
            autosaveCallback()
            assert(writes==1 and manager.RequestReady and coordinator:IsDirty())
            assert(coordinator.SavedDomainGenerations.Resources==coordinator.DomainGenerations.Resources)
            assert(coordinator.SavedDomainGenerations.PlayerCore~=coordinator.DomainGenerations.PlayerCore)
            assert(stored.Resources==payloads.Resources and stored.PlayerCore==nil)
            partial=false;autosaveCallback()
            assert(writes==2 and batchWrites==2 and not coordinator:IsDirty())
            assert(sent.Resources==nil and sent.PlayerCore==payloads.PlayerCore)
            assert(stored.Resources==payloads.Resources and stored.PlayerCore==payloads.PlayerCore)
        """)

    def test_actual_autosave_prewrite_rejection_does_not_submit_or_clear_dirty(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            coordinator:MarkDomainDirty('Resources')
            local generation=coordinator.DomainGenerations.Resources
            local acknowledged=coordinator.SavedDomainGenerations.Resources
            local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                return {ok=false,code='PERSISTENCE_DOMAIN_UNAVAILABLE'}
            end
            autosaveCallback()
            assert(writes==0 and coordinator:IsDirty() and manager.RequestReady)
            assert(coordinator.DomainGenerations.Resources==generation
                and coordinator.SavedDomainGenerations.Resources==acknowledged)
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=collect
            autosaveCallback();assert(writes==1 and not coordinator:IsDirty())
        """)

    def test_atomic_dirty_and_explicit_full_snapshot_wrappers_keep_distinct_key_sets(self):
        self.lua.execute(r"""
            assert(coordinator:SaveAtomicAndWait('DIRTY_ONLY') and writes==0)
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveAtomicAndWait('DIRTY_ONLY') and writes==1)
            assert(sent.Resources==payloads.Resources and sent.PlayerCore==nil
                and sent.PendingJobs==nil and sent.ActiveRun==nil)
            assert(not coordinator:IsDirty())
            assert(coordinator:SaveEveryDomainAtomicAndWait('EXPLICIT_FULL') and writes==2)
            for key,raw in pairs(payloads)do assert(sent[key]==raw and stored[key]==raw,key)end
            assert(not coordinator:IsDirty() and not coordinator.WriteInProgress)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
