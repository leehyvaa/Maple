"""Deferred attendance through authored bootstrap, bundles, coordinator and claims.

Only the existing host probe's in-memory native ports are used. No transport,
accounts, native storage or Maker runs. Historical immediate-save tests stay intact.
"""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_connected_bootstrap_probe import bootstrap_case, load_once, plain

FACTS = ("QuestProgress", "AchievementProgress", "GameplayFactOutbox")
NAMESPACE = "USER:host-connected-account"


class AttendanceDeferredSaveContractRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = load_once(bootstrap_case())
        assert cls.initial["requestReady"], cls.initial["terminalReason"]
        cls.baseline = cls.initial["_stores"]

    def loaded(self, stores=None):
        case = bootstrap_case(copy.deepcopy(self.baseline if stores is None else stores))
        report = load_once(case)
        self.assertTrue(report["requestReady"], report["terminalReason"])
        case.lua.execute("""
            quests=owner:GetComponent('script.PlayerQuestProgressComponent')
            achievements=owner:GetComponent('script.PlayerAchievementProgressComponent')
            outbox=owner:GetComponent('script.PlayerGameplayFactOutboxComponent')
            resources=owner:GetComponent('script.PlayerResourceComponent')
        """)
        return case, report

    def cold(self, case):
        return self.loaded(plain(case, case.lua.globals().bootStores))

    def test_login_defers_fact_bundle_and_flush_cold_load_counts_once(self):
        self.assertEqual(len([e for e in self.initial["_events"]
                              if e["phase"] == "BOOTSTRAP_COMMIT" and "Transact" in e["method"]]), 1)
        self.assertFalse(any("Set" in e["method"] for e in self.initial["_events"]
                             if e["phase"] == "LOGIN_FACT"))
        case, _ = self.loaded()
        case.lua.execute("""
            assert(achievements:GetData().facts.LOGIN==1 and quests:GetData().facts.LOGIN==1)
            for _,key in ipairs({'QuestProgress','AchievementProgress','GameplayFactOutbox'}) do
                assert(coordinator.DomainGenerations[key]~=coordinator.SavedDomainGenerations[key])
            end
            assert(coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
            assert(not coordinator:IsDirty())
        """)
        cold, report = self.cold(case)
        cold.lua.execute("assert(achievements:GetData().facts.LOGIN==1 and quests:GetData().facts.LOGIN==1)")
        self.assertFalse(report["dirtyAfterLogin"])

    def test_failed_periodic_batch_keeps_bundle_dirty_then_retry_cold_recovers(self):
        case, _ = self.loaded()
        before = plain(case, case.lua.globals().bootStores)[NAMESPACE]["QuestProgress"]
        case.lua.execute("""
            bootFailure={method='BatchSetAndWait',code=1000005}
            assert(not coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
            assert(manager.RequestReady and not manager.UnsafeSession)
            for _,key in ipairs({'QuestProgress','AchievementProgress','GameplayFactOutbox'}) do
                assert(coordinator.DomainGenerations[key]~=coordinator.SavedDomainGenerations[key])
            end
        """)
        self.assertEqual(plain(case, case.lua.globals().bootStores)[NAMESPACE]["QuestProgress"], before)
        case.lua.execute("""
            bootFailure=nil
            assert(coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
        """)
        cold, _ = self.cold(case)
        cold.lua.execute("assert(achievements:GetData().facts.LOGIN==1)")

    def test_partial_physical_ack_cannot_ack_unsaved_fact_members(self):
        case, _ = self.loaded()
        before = plain(case, case.lua.globals().bootStores)[NAMESPACE]["QuestProgress"]
        case.lua.execute("""
            coordinator:MarkDomainDirty('Inventory')
            local native=_DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage=function(service,id)
                local storage=native(service,id)
                local write=storage.BatchSetAndWait
                storage.BatchSetAndWait=function(self,values)
                    assert(values.Inventory~=nil and values.QuestProgress~=nil)
                    local code,keys=write(self,{Inventory=values.Inventory})
                    assert(code==0)
                    return 1000006,keys
                end
                return storage
            end
            assert(not coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
            assert(manager.RequestReady and not manager.UnsafeSession)
            assert(coordinator.DomainGenerations.Inventory==coordinator.SavedDomainGenerations.Inventory)
            for _,key in ipairs({'QuestProgress','AchievementProgress','GameplayFactOutbox'}) do
                assert(coordinator.DomainGenerations[key]~=coordinator.SavedDomainGenerations[key])
            end
            _DataStorageService.GetUserDataStorage=native
        """)
        self.assertEqual(plain(case, case.lua.globals().bootStores)[NAMESPACE]["QuestProgress"], before)
        case.lua.execute("assert(coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))")
        cold, _ = self.cold(case)
        cold.lua.execute("assert(achievements:GetData().facts.LOGIN==1)")

    def test_leave_flush_confirms_attendance_before_closing_readiness(self):
        case, _ = self.loaded()
        case.lua.execute("""
            assert(coordinator:FlushOnLeave({}))
            assert(coordinator.Closing and not coordinator:IsDirty())
            assert(not manager.RequestReady and not manager.LoadComplete and not manager.LoadSucceeded)
        """)
        cold, _ = self.cold(case)
        cold.lua.execute("assert(achievements:GetData().facts.LOGIN==1)")

    def test_unloaded_account_never_submits_deferred_flush(self):
        case, _ = self.loaded()
        count = len(plain(case, case.lua.globals().bootIo))
        case.lua.execute("""
            manager.LoadSucceeded=false
            assert(not coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
            assert(coordinator:IsDirty())
        """)
        self.assertEqual(len(plain(case, case.lua.globals().bootIo)), count)

    def test_claim_failure_rolls_back_and_cold_retry_changed_action_pays_once(self):
        case, _ = self.loaded()
        case.lua.execute("""
            beforeGold=resources:GetData().gold
            beforeQuest, beforeAchievement, beforeOutbox=quests.PayloadJson,achievements.PayloadJson,outbox.PayloadJson
            bootFailure={method='TransactSetByInfoAndWait',code=1000004,afterCommit=false}
            local failed=_ObjectiveProgressLogic:Claim(owner,'ACH_LOGIN_1','deferred-claim')
            assert(not failed.ok and resources:GetData().gold==beforeGold)
            assert(quests.PayloadJson==beforeQuest and achievements.PayloadJson==beforeAchievement and outbox.PayloadJson==beforeOutbox)
            -- 283bf138e/f1142b5a6: an unconfirmed write holds only its domains for automatic recovery
            -- instead of closing the whole session; the held claim cannot be retried warm.
            assert(manager._T.writeRecoveryHeld==true and not manager.UnsafeSession)
            assert(coordinator._T.pendingWriteRecovery~=nil)
            local ioBefore=#bootIo
            bootFailure=nil
            for _,actionId in ipairs({'deferred-claim','changed-action'}) do
                local retry=_ObjectiveProgressLogic:Claim(owner,'ACH_LOGIN_1',actionId)
                assert(not retry.ok and retry.code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            end
            assert(#bootIo==ioBefore and resources:GetData().gold==beforeGold)
            assert(quests.PayloadJson==beforeQuest and achievements.PayloadJson==beforeAchievement and outbox.PayloadJson==beforeOutbox)
        """)
        cold, _ = self.cold(case)
        cold.lua.execute("""
            local before=resources:GetData().gold
            local beforeTokens=resources:GetData().wallet.expedition_token or 0
            local reward=_HttpService:JSONDecode(_ObjectiveCatalogLogic.Objectives.ACH_LOGIN_1.rewardJson).items
            local result=_ObjectiveProgressLogic:Claim(owner,'ACH_LOGIN_1','deferred-claim')
            assert(result.ok and resources:GetData().gold==before+reward.gold)
            assert(resources:GetData().wallet.expedition_token==beforeTokens+reward.expedition_token)
            assert(not coordinator:IsDirty())
        """)
        again, _ = self.cold(cold)
        again.lua.execute("""
            local before=resources:GetData().gold
            local duplicate=_ObjectiveProgressLogic:Claim(owner,'ACH_LOGIN_1','changed-action')
            assert(not duplicate.ok and resources:GetData().gold==before)
            assert(achievements:GetData().facts.LOGIN==1)
        """)

    def test_future_wrapper_never_falls_back_to_legacy_copies_or_writes(self):
        stores = copy.deepcopy(self.baseline)
        stores[NAMESPACE].update(self.initial["_domains"])
        wrapper = json.loads(self.initial["_stored"]["QuestProgress"])
        wrapper["storageCodec"] = "ACCOUNT_BUNDLE_UNKNOWN_FUTURE"
        stores[NAMESPACE]["QuestProgress"] = json.dumps(wrapper)
        failed = load_once(bootstrap_case(stores))
        # 7e1ce194b: a damaged objective bundle isolates all of its members (raw kept, writes blocked)
        # while independent domains load; the unbundled legacy copies are never used as a fallback.
        self.assertTrue(failed["requestReady"], failed["terminalReason"])
        isolated_by_format = {row["message"].split("key=", 1)[1].split(" ", 1)[0] for row in failed["_logs"]
                              if "ACCOUNT_DOMAIN_ISOLATED" in row["message"]
                              and "reason=ACCOUNT_BUNDLE_FORMAT" in row["message"]}
        self.assertEqual(isolated_by_format, set(FACTS))
        case = failed["_case"]
        g = case.lua.globals()
        for key in FACTS:
            self.assertIsNotNone(g.manager._T.loadIsolatedDomains[key], key)
            self.assertIsNotNone(g.coordinator._T.isolatedDomains[key], key)
        self.assertFalse(any("Set" in e["method"] for e in failed["_events"]))
        self.assertEqual(failed["_stores"][NAMESPACE], stores[NAMESPACE])


if __name__ == "__main__":
    unittest.main(verbosity=2)
