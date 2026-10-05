"""Rejected-claim cache projection versus cold payload reload.

Reuses only the cycle fixture setup, without running its completed regressions.
Executes authored projection/claim/login and empty-outbox/receipt-repair methods.
JSON, entity/clock/catalog hydration and atomic save remain explicit local ports;
this does not execute new fact delivery, native storage, RPC scheduling or Maker.
"""
import json
import unittest

import objective_claim_cycle_regression as cycle_fixture


class ObjectiveClaimCacheRegression(unittest.TestCase):
    def setUp(self):
        cycle_fixture.ObjectiveClaimCycleRegression.setUp(self)
        self.h.load_class("GameplayFactOutboxLogic", {"OnAccountLogin", "Drain", "PrepareDrain"})
        self.h.load_class("PlayerGameplayFactOutboxComponent")
        self.lua.execute('''
            outbox = _PlayerGameplayFactOutboxComponent
            outbox.Entity = owner
            local previousGetComponent = owner.GetComponent
            function owner:GetComponent(name)
                if name == "script.PlayerGameplayFactOutboxComponent" then return outbox end
                return previousGetComponent(self, name)
            end
            owner.PlayerComponent = { UserId = "cache-review" }
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
            outbox:Hydrate(outbox:BuildDefaultPayload())
            function rememberPayloads()
                originalQ, originalA = quests.PayloadJson, achievements.PayloadJson
            end
            function reloadOriginal()
                quests:Hydrate(originalQ)
                achievements:Hydrate(originalA)
            end
            function readObjectives()
                _GameplayFactOutboxLogic:OnAccountLogin(owner)
                return progress:BuildSnapshot(owner)
            end
        ''')

    def snapshot(self, expression="readObjectives()"):
        return json.loads(self.lua.eval("_HttpService:JSONEncode(" + expression + ")"))

    def test_rejected_projection_matches_reload_and_successful_claim_publishes_it(self):
        self.lua.execute('''
            fixture(false, false, false)
            rememberPayloads()
            local denied = progress:Claim(owner, "DAILY_REWARD_100", "incomplete")
            assert(not denied.ok and denied.code == "OBJECTIVE_NOT_COMPLETABLE")
            assert(quests.PayloadJson == originalQ and achievements.PayloadJson == originalA)
            assert(_HttpService:JSONDecode(originalQ).quests.DAILY_REWARD_100 == nil)
            assert(quests:GetData().quests.DAILY_REWARD_100 ~= nil,
                "fixture did not reach an unpublished cache projection")
            assert(balance() == 500 and saveAttempts == 0)
        ''')
        warm = self.snapshot()
        self.lua.execute('''
            assert(quests.PayloadJson == originalQ and achievements.PayloadJson == originalA,
                "expected stable cached projection to skip Store")
            reloadOriginal()
        ''')
        self.assertEqual(warm, self.snapshot())
        self.lua.execute('''
            reloadOriginal()
            assert(not progress:Claim(owner, "DAILY_REWARD_100", "incomplete-again").ok)
            assert(progress:Claim(owner, "DAILY_REWARD_40", "valid-after-denial").ok)
            assert(balance() == 500 + reward40 and saveAttempts == 1)
            quests:Hydrate(saved.QuestProgress)
            achievements:Hydrate(saved.AchievementProgress)
            resources:Hydrate(saved.Resources)
            assert(quests:GetData().quests.DAILY_REWARD_40.state == "CLAIMED")
            assert(quests:GetData().quests.DAILY_REWARD_100.state == "IN_PROGRESS")
            assert(quests:GetData().facts.DUNGEON_CLEAR == 3)
            assert(achievements:GetData().facts.DUNGEON_CLEAR == 3)
            assert(not progress:Claim(owner, "DAILY_REWARD_40", "after-reload").ok)
            assert(balance() == 500 + reward40 and saveAttempts == 1)
        ''')

    def test_reset_before_unfinished_mission_rejection_is_reconstructible(self):
        self.lua.execute('''
            fixture(false, true, false)
            rememberPayloads()
            setNow(day + 86400000)
            -- Yesterday's confirmed login does not carry over; today's is not finished yet.
            local denied = progress:Claim(owner, "QUEST_DAILY_LOGIN", "new-day-login")
            assert(not denied.ok and denied.code == "OBJECTIVE_NOT_COMPLETABLE")
            assert(quests.PayloadJson == originalQ and achievements.PayloadJson == originalA)
            assert(quests:GetData().activityDay == day + 86400000)
            assert(quests:GetData().facts.DUNGEON_CLEAR == nil)
            assert(achievements:GetData().facts.DUNGEON_CLEAR == 3)
            assert(balance() == 500 and saveAttempts == 0)
        ''')
        # No new-day attendance delivery here: compare projection alone at the same clock.
        warm = self.snapshot("progress:BuildSnapshot(owner)")
        self.lua.execute("reloadOriginal()")
        self.assertEqual(warm, self.snapshot("progress:BuildSnapshot(owner)"))

    def test_legacy_attendance_cache_skip_matches_persisted_receipt_repair(self):
        self.lua.execute('''
            fixture(false, false, false)
            local q, a = quests:CreateWorkingCopy(), achievements:CreateWorkingCopy()
            q.activityDay, q.facts = nil, nil
            q.quests = { schemaVersion = 1,
                QUEST_DAILY_LOGIN = { value = 1, state = "COMPLETABLE", claimCount = 0 } }
            a.counterSchema, a.facts, a.lastAttendanceDay = nil, nil, nil
            quests:ReplaceData(q)
            achievements:ReplaceData(a)
            assert(quests:ValidatePayload() and achievements:ValidatePayload())
            local data = outbox:CreateWorkingCopy()
            local loginId = "login:" .. owner.PlayerComponent.UserId .. ":day:"
                .. tostring(_UtcSchedulePolicyLogic:GetGameDayIndex(now))
            data.receipts[loginId] = now
            outbox:ReplaceData(data)
            rememberPayloads()
            local denied = progress:Claim(owner, "DAILY_REWARD_100", "legacy-denial")
            assert(not denied.ok and denied.code == "OBJECTIVE_NOT_COMPLETABLE")
            assert(achievements:GetData().lastAttendanceDay == day)
        ''')
        warm = self.snapshot()
        self.lua.execute('''
            assert(saveAttempts == 0)
            assert(quests.PayloadJson == originalQ and achievements.PayloadJson == originalA)
            reloadOriginal()
        ''')
        self.assertEqual(warm, self.snapshot())
        self.lua.execute('''
            assert(saveAttempts == 1, "cold receipt repair must publish via its UoW")
            assert(quests:GetData().facts.LOGIN == 1 and achievements:GetData().facts.LOGIN == 1)
            quests:Hydrate(saved.QuestProgress)
            achievements:Hydrate(saved.AchievementProgress)
            assert(quests:GetData().facts.LOGIN == 1 and achievements:GetData().facts.LOGIN == 1)
            assert(achievements:GetData().lastAttendanceDay == day)
            assert(balance() == 500)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
