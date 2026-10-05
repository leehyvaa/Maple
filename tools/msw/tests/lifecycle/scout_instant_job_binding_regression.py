"""A retained instant-ticket receipt cannot complete another waiting scout.

Reuses only the setup/teardown ports from the deadline fixture, never its test
methods. Uses a real catalog level with two scout slots and valid slot indices.
No Maker/native storage or actual recruit/weapon-generation integration.
"""
import unittest
import scout_instant_deadline_regression as deadline_fixture


class ScoutInstantJobBindingRegression(unittest.TestCase):
    def setUp(self):
        deadline_fixture.ScoutInstantDeadlineRegression.setUp(self)
        self.lua.execute("""
            function bindingFixture(tickets)
                fixture(18000000, "RUNNING", tickets)
                local data = pending:CreateWorkingCopy()
                local config = _CharacterProgressionRepositoryLogic:GetLifecycleFacility(4)
                assert(config.slots == 2 and config.durationMs == 18000000)
                data.lifecycle.facilities.scout = 4
                data.lifecycle.nextSequence = 2
                data.lifecycle.jobs.JOB_1.startedAtUtcMs = 100000
                data.lifecycle.jobs.JOB_1.scoutSlotIndex = 1
                data.lifecycle.jobs.JOB_2 = copy(data.lifecycle.jobs.JOB_1)
                data.lifecycle.jobs.JOB_2.jobId = "JOB_2"
                data.lifecycle.jobs.JOB_2.seed = 2
                data.lifecycle.jobs.JOB_2.scoutSlotIndex = 2
                pending:ReplaceData(data)
                initial, saved = payloads(), payloads()
                saves = {}
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                assert(reason == "SCOUT_INSTANT_COMPLETE_AND_CLAIM")
                local selected = {}
                for _, key in ipairs(keys) do selected[key] = true end
                for key, value in pairs(payloads()) do
                    if saved[key] ~= value then assert(selected[key], key .. " mutation omitted from save") end
                end
                if saveFails then return false end
                for _, key in ipairs(keys) do saved[key] = payloads()[key] end
                table.insert(saves, selected)
                return true
            end
            function claimJob(jobId, actionId)
                return app:HandleInstantScout("test-user", jobId, actionId)
            end
            function assertRecruitCount(count)
                assert(#characters:GetData().characters == count)
                assert(#inventory:GetData().items == count)
            end
        """)

    def tearDown(self):
        deadline_fixture.ScoutInstantDeadlineRegression.tearDown(self)

    def test_retained_receipt_rejects_other_waiting_job(self):
        for tickets in (1, 3):
            with self.subTest(tickets=tickets):
                expected_code = 'RESOURCE_LOW_promotion_speed_ticket' if tickets == 1 else 'OPERATION_ID_REUSED'
                self.lua.execute(f"""
                    bindingFixture({tickets})
                    assert(claimJob("JOB_1", "shared-action").ok)
                    assert(resources:GetData().wallet.promotion_speed_ticket == {tickets} - 1)
                    local afterFirst = payloads()
                    local second = claimJob("JOB_2", "shared-action")
                    assert(not second.ok and second.code == "{expected_code}",
                        "reused ticket receipt completed a second job: " .. tostring(second.code))
                    assertUnchanged(afterFirst)
                    assertRecruitCount(1)
                    assert(pending:GetData().lifecycle.jobs.JOB_2.completeAtUtcMs == 18100000)
                    assert(saveAttempts == 1 and generated == 1)
                    assert(claimJob("JOB_1", "shared-action").ok)
                    assertUnchanged(afterFirst)
                    assert(saveAttempts == 1 and generated == 1)
                """)

    def test_distinct_actions_charge_for_each_waiting_job(self):
        self.lua.execute("""
            bindingFixture(2)
            assert(claimJob("JOB_1", "first-action").ok)
            assert(claimJob("JOB_2", "second-action").ok)
            assert(resources:GetData().wallet.promotion_speed_ticket == 0)
            assertRecruitCount(2)
            assert(saveAttempts == 2 and generated == 2)
            assert(saves[1].Resources and saves[2].Resources)
            local after = payloads()
            assert(claimJob("JOB_2", "second-action").ok)
            assertUnchanged(after)
            assert(saveAttempts == 2)
        """)

    def test_failed_new_job_can_retry_its_own_action(self):
        self.lua.execute("""
            bindingFixture(2)
            assert(claimJob("JOB_1", "first-action").ok)
            local afterFirst = payloads()
            weaponFails = true
            local failed = claimJob("JOB_2", "second-action")
            assert(not failed.ok and failed.code == "INVENTORY_FULL")
            assertUnchanged(afterFirst)
            assertRecruitCount(1)
            assert(saveAttempts == 1)
            weaponFails = false
            assert(claimJob("JOB_2", "second-action").ok)
            assert(resources:GetData().wallet.promotion_speed_ticket == 0)
            assertRecruitCount(2)
            assert(saveAttempts == 2)
        """)

    def test_elapsed_other_job_uses_existing_free_claim(self):
        self.lua.execute("""
            bindingFixture(1)
            assert(claimJob("JOB_1", "shared-action").ok)
            local resourcePayload = resources.PayloadJson
            DateTime.UtcNow.Elapsed = 18100000
            assert(claimJob("JOB_2", "shared-action").ok)
            assert(resources.PayloadJson == resourcePayload)
            assertRecruitCount(2)
            assert(pending:GetData().lifecycle.jobs.JOB_2.completeAtUtcMs == 18100000)
            assert(saveAttempts == 2 and not saves[2].Resources)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
