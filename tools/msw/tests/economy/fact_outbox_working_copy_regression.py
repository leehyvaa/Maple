"""Legacy gameplay-fact arrays must survive Stage, durable reload and Drain.

Runs authored outbox/cache/CopyJsonSafe/UoW/objective projection methods using
the existing cycle fixture. Entity, JSON, clock, catalog hydration and atomic
save are local ports. This does not emulate ClaimManual, native transactions,
network reconnect, Maker type checking or refresh.
"""
from pathlib import Path
from unittest.mock import patch
import unittest

import objective_claim_cycle_regression as cycle_fixture


class FactOutboxWorkingCopyRegression(unittest.TestCase):
    def setUp(self):
        cycle_fixture.ObjectiveClaimCycleRegression.setUp(self)
        # The shared harness lowers one trailing "end"; this authored inline
        # expression has two. Lower only that syntax in memory, not its behavior.
        original_read = Path.read_text

        def read_for_lua(path, *args, **kwargs):
            text = original_read(path, *args, **kwargs)
            if path.name == "ObjectiveProgressLogic.mlua":
                text = text.replace("count += 1 end end", "count = count + 1 end end")
            return text

        self.h.classes.pop("ObjectiveProgressLogic")
        with patch.object(Path, "read_text", read_for_lua):
            self.h.load_class("ObjectiveProgressLogic", {
                "CycleStartUtcMs", "ApplyCycleReset", "SeedLifetimeCounters",
                "IsCounterMilestone", "UpgradeDailyAttemptObjectives", "RefreshMilestones", "IsAvailable",
                "EnsureConditionValues", "RefreshCompletion", "MatchesCondition",
                "ApplyConditionValue", "ApplyFactRecord"})
        for name in ("PlayerGameplayFactOutboxComponent", "MasterDataValueLogic"):
            self.h.load_class(name)
        self.h.load_class("GameplayFactOutboxLogic", {"Stage", "Drain", "PrepareDrain", "OnAccountLogin", "GetOperationsPolicy"})
        self.h.load_class("LeagueSeasonRewardDomainLogic", {"ResolveMilestones"})
        self.lua.execute('''
            progress = _ObjectiveProgressLogic
            outbox = _PlayerGameplayFactOutboxComponent
            outbox.Entity = owner
            local previous = owner.GetComponent
            function owner:GetComponent(name)
                if name == "script.PlayerGameplayFactOutboxComponent" then return outbox end
                return previous(self, name)
            end
            owner.PlayerComponent = { UserId = "fact-regression" }
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
            function seedOutbox(array)
                fixture(false, false, false)
                outbox:Hydrate(outbox:BuildDefaultPayload())
                assert(_GameplayFactOutboxLogic:Stage(owner, "old", "DUNGEON_CLEAR", 1, ""))
                local data = outbox:CreateWorkingCopy()
                if array then data.pending = {data.pending.old} end
                data.receipts.seen = now
                outbox:Hydrate(_HttpService:JSONEncode(data))
                saved.GameplayFactOutbox = outbox.PayloadJson
                assert(outbox:ValidatePayload(), "legacy input must satisfy the reader contract")
            end
            function stageAndCommit()
                local unit = _PersistenceUnitOfWorkLogic:Begin(owner, {
                    {target = outbox, domainKey = "GameplayFactOutbox"}})
                assert(unit.ok)
                assert(_GameplayFactOutboxLogic:Stage(owner, "new", "DUNGEON_CLEAR", 1, ""))
                return _PersistenceUnitOfWorkLogic:Commit(unit, {reason = "REGRESSION_SOURCE"})
            end
            function reload()
                quests:Hydrate(saved.QuestProgress)
                achievements:Hydrate(saved.AchievementProgress)
                outbox:Hydrate(saved.GameplayFactOutbox)
            end
            function assertBothPending()
                local data = outbox:GetData()
                assert(data.pending.old ~= nil, "prior pending fact lost")
                assert(data.pending.new ~= nil, "Stage succeeded but new fact was discarded")
                assert(data.receipts.seen == now)
            end
            function assertAppliedOnce()
                assert(quests:GetData().facts.DUNGEON_CLEAR == 5)
                assert(achievements:GetData().facts.DUNGEON_CLEAR == 5)
                local data = outbox:CreateWorkingCopy()
                assert(data.pending.old == nil and data.pending.new == nil)
                assert(data.receipts.old == now and data.receipts.new == now and data.receipts.seen == now)
            end
        ''')

    def test_array_and_map_stage_survive_reload_and_failed_drain(self):
        for array in (True, False):
            for warm in (True, False):
                with self.subTest(array=array, warm_cache=warm):
                    self.lua.globals().array, self.lua.globals().warm = array, warm
                    self.lua.execute('''
                        seedOutbox(array)
                        if not warm then outbox:Hydrate(outbox.PayloadJson) end
                        assert(stageAndCommit().ok)
                        assertBothPending()
                        reload()
                        local q, a, o = quests.PayloadJson, achievements.PayloadJson, outbox.PayloadJson
                        local beforeWrites = saveAttempts
                        _GameplayFactOutboxLogic:Drain(owner)
                        assertAppliedOnce()
                        -- Current Drain buffers all three domains for periodic/leave flush.
                        assert(saveAttempts == beforeWrites)
                        assert(saved.QuestProgress == q and saved.AchievementProgress == a and saved.GameplayFactOutbox == o)
                        local keys = {'QuestProgress', 'AchievementProgress', 'GameplayFactOutbox'}
                        saveFails = true
                        assert(not manager:SaveDomainsAtomicAndWait(keys, 'TEST_FLUSH'))
                        assertAppliedOnce()
                        assert(saved.QuestProgress == q and saved.AchievementProgress == a and saved.GameplayFactOutbox == o)
                        saveFails = false
                        assert(manager:SaveDomainsAtomicAndWait(keys, 'TEST_FLUSH'))
                        reload()
                        local writes, raw = saveAttempts, outbox.PayloadJson
                        assert(_GameplayFactOutboxLogic:Stage(owner, "new", "DUNGEON_CLEAR", 1, ""))
                        _GameplayFactOutboxLogic:Drain(owner)
                        assertAppliedOnce()
                        assert(saveAttempts == writes and outbox.PayloadJson == raw)
                    ''')

    def test_source_save_rejection_restores_array_bytes_before_retry(self):
        self.lua.execute('''
            seedOutbox(true)
            local raw = outbox.PayloadJson
            saveFails = true
            assert(not stageAndCommit().ok)
            assert(outbox.PayloadJson == raw and saved.GameplayFactOutbox == raw)
            assert(outbox.CachedData == nil)
            saveFails = false
            reload()
            assert(stageAndCommit().ok)
            assertBothPending()
            _GameplayFactOutboxLogic:Drain(owner)
            assertAppliedOnce()
        ''')

    def test_disabled_objectives_login_retains_fact_for_later_stage(self):
        self.lua.execute('''
            seedOutbox(true)
            _OperationalFlagLogic.IsFeatureEnabled = function() return false end
            _GameplayFactOutboxLogic:OnAccountLogin(owner)
            assert(outbox:GetData().pending.old ~= nil)
            assert(outbox:GetData().receipts.old == nil)
            assert(quests:GetData().facts.DUNGEON_CLEAR == 3)
            _OperationalFlagLogic.IsFeatureEnabled = function() return true end
            assert(stageAndCommit().ok)
            _GameplayFactOutboxLogic:Drain(owner)
            assertAppliedOnce()
        ''')

    def test_abandoned_draft_keeps_read_cache_and_raw_payload_detached(self):
        self.lua.execute('''
            seedOutbox(true)
            local raw, cached = outbox.PayloadJson, outbox:GetData()
            local draft = outbox:CreateWorkingCopy()
            assert(draft.pending.old ~= nil)
            draft.pending.old.amount = 99
            draft.receipts.seen = 0
            assert(cached.pending.old.amount == 1 and cached.receipts.seen == now)
            assert(outbox.PayloadJson == raw and outbox:GetData() == cached)
            outbox:Hydrate('{"schemaVersion":1}')
            assert(outbox:ValidatePayload())
            assert(stageAndCommit().ok)
            assert(outbox:GetData().pending.new ~= nil)
        ''')

    def test_source_and_objectives_share_one_commit_and_one_rollback(self):
        self.lua.execute('''
            seedOutbox(false)
            function combined()
                local unit = _PersistenceUnitOfWorkLogic:Begin(owner, {
                    {target=resources,domainKey='Resources'},
                    {target=outbox,domainKey='GameplayFactOutbox'},
                    {target=quests,domainKey='QuestProgress'},
                    {target=achievements,domainKey='AchievementProgress'}})
                assert(unit.ok)
                local data=resources:GetData()
                data.gold=data.gold+30
                resources:RestorePayload(_HttpService:JSONEncode(data))
                assert(_GameplayFactOutboxLogic:Stage(owner,'new','DUNGEON_CLEAR',1,''))
                local prepared=_GameplayFactOutboxLogic:PrepareDrain(unit)
                assert(prepared.ok and prepared.applied==2)
                return _PersistenceUnitOfWorkLogic:Commit(unit,{reason='AUTO_SETTLEMENT'})
            end
            local q,a,o,r=quests.PayloadJson,achievements.PayloadJson,outbox.PayloadJson,resources.PayloadJson
            saveFails=true
            assert(not combined().ok and saveAttempts==1)
            assert(quests.PayloadJson==q and achievements.PayloadJson==a and outbox.PayloadJson==o and resources.PayloadJson==r)
            assert(saved.QuestProgress==q and saved.AchievementProgress==a and saved.GameplayFactOutbox==o and saved.Resources==r)
            saveFails=false
            assert(combined().ok and saveAttempts==2)
            reload();resources:Hydrate(saved.Resources)
            assert(balance()==530)
            assertAppliedOnce()
            local writes=saveAttempts
            assert(_GameplayFactOutboxLogic:Stage(owner,'new','DUNGEON_CLEAR',1,''))
            _GameplayFactOutboxLogic:Drain(owner)
            assertAppliedOnce()
            assert(saveAttempts==writes and balance()==530)
        ''')

    def test_prepare_rejects_missing_participant_before_mutating_any_domain(self):
        self.lua.execute('''
            seedOutbox(false)
            local q,a,o=quests.PayloadJson,achievements.PayloadJson,outbox.PayloadJson
            local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=outbox,domainKey='GameplayFactOutbox'}})
            local result=_GameplayFactOutboxLogic:PrepareDrain(unit)
            assert(not result.ok and result.code=='FACT_UOW_PARTICIPANT_MISSING')
            assert(quests.PayloadJson==q and achievements.PayloadJson==a and outbox.PayloadJson==o and saveAttempts==0)
            _PersistenceUnitOfWorkLogic:Rollback(unit)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
