"""Exercise minigame projection with authored producers and consumers.

UI, clock, timers, network delivery, and sense/trap queries are explicit local
test ports. This is not a Maker build, rendered UI, or DataStorage integration.
"""
import unittest

import exploration_minigame_timing_regression as timing_ports


class MiniGameProjectionRegression(unittest.TestCase):
    def setUp(self):
        # Reuse the existing native UI/clock fixture without rerunning its tests.
        self.port = timing_ports.MiniGameTimingRegression()
        self.port.setUp()
        self.port.load_result_controller()
        self.h = self.port.h
        self.lua = self.port.lua
        self.h.load_class("PlayerRunStateClientProjectionSupportLogic", {"ProjectClientPendingActivity"})
        self.h.load_class("TreasureChestDomainLogic", {"CreateUnlockActivity"})
        self.h.load_class("TreasureChestUnlockSupportLogic", {"ParseUnlockArgument"})
        self.h.load_class("ManualExplorationActivityDomainLogic", {
            "CreateFarmingActivity", "SelectFarmingMiniGameKind", "ParseMiniGameArgument"
        })
        self.lua.execute("""
            _DungeonExplorationRulesLogic = {
                GetExplorationRequiredStat = function() return 40 end,
                GetMiniGameSenseValue = function() return 50 end,
                GetMiniGameSenseModifierBp = function() return 2500 end
            }
            _ExplorationRunQueryLogic = { GetResourceSiteKind = function() return "ORE" end }
            _ManualExplorationActivityDomainLogic.SupportCollectFarmingSenseStats = function()
                return { bestSense = 50, totalSense = 50, averageSense = 50 }
            end
            _ManualExplorationActivityDomainLogic.SupportResolveFarmingTrapContext = function()
                return { trapTriggered = false, trapDetected = false, trapMiniGameKind = "SPIKE_PATH" }
            end
            function createActivity(kind)
                local run = { dungeonGrade = "LOWER", dungeonTheme = "FOREST" }
                local party = { snapshots = {} }
                local node = { nodeId = "NODE_A" }
                if kind == "FARMING" then
                    return _ManualExplorationActivityDomainLogic:CreateFarmingActivity(run, party, node)
                end
                return _TreasureChestDomainLogic:CreateUnlockActivity(run, party, node)
            end
            function projectActivity(activity)
                return _PlayerRunStateClientProjectionSupportLogic:ProjectClientPendingActivity(activity)
            end
            function parseSubmission(activity, argument)
                local maximum = _ExplorationRuleCatalogLogic:GetInteger("MINIGAME_SCORE_MAX")
                if activity.kind == "FARMING" then
                    return _ManualExplorationActivityDomainLogic:ParseMiniGameArgument(activity, argument, maximum)
                end
                return _TreasureChestUnlockSupportLogic:ParseUnlockArgument(activity, argument, maximum)
            end
            function submitProjected(activity, score)
                local v = resultFixture()
                local projected = projectActivity(activity)
                -- Cross the same JSON value boundary before the real client consumers.
                v.ActiveActivity = _HttpService:JSONDecode(_HttpService:JSONEncode(projected))
                v.MiniGameKind = v.ActiveActivity.miniGameKind
                _ManualExplorationMiniGameTimingLogic:Begin(function(value)
                    _ManualExplorationMiniGameControllerLogic:CompleteMiniGame('default', value)
                end)
                local round = _ManualExplorationMiniGameTimingLogic._T.round
                local maximum, speed = round.scoreMax, round.speedRate
                _ManualExplorationMiniGameControllerLogic:CompleteMiniGame('default', score)
                local callback = timers[v.ActivityTimerId]
                local countBefore = #submissions
                _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + 0.3
                callback()
                callback()
                assert(#submissions == countBefore + 1, "result must submit once")
                assert(submissions[#submissions].command == "MINIGAME_COMPLETE")
                assert(v.ActivityTimerId == 0 and v.MiniGameTimerId == 0 and next(timers) == nil)
                return { projected = projected, maximum = maximum, speed = speed,
                    argument = submissions[#submissions].argument }
            end
        """)

    def test_farming_creation_to_submission_preserves_score_and_sense(self):
        self.lua.execute("""
            local activity = createActivity("FARMING")
            local result = submitProjected(activity, 83)
            assert(result.maximum == activity.displayUnits.minigameScoreMax, "projected score maximum lost")
            local expectedSpeed = math.max(rules.NEEDLE_SPEED_RATE_MIN,
                math.min(rules.NEEDLE_SPEED_RATE_MAX, 1 - activity.senseModifierBp / rules.SENSE_RATE_DIVISOR_BP))
            assert(math.abs(result.speed - expectedSpeed) < 0.000001, "authored sense modifier lost")
            assert(result.projected.senseModifierBp == activity.senseModifierBp)
            assert(result.projected.displayUnits.basisPointsPerPercent == activity.displayUnits.basisPointsPerPercent)
            assert(result.argument == activity.activityToken .. ":MINING:83")
            local parsed = parseSubmission(activity, result.argument)
            assert(parsed.ok and parsed.reportedScore == 83)
        """)

    def test_chest_creation_to_submission_preserves_token_and_score(self):
        self.lua.execute("""
            local activity = createActivity("TREASURE_CHEST")
            local result = submitProjected(activity, 83)
            assert(result.projected.activityToken == activity.activityToken, "chest token lost")
            assert(result.maximum == activity.displayUnits.minigameScoreMax, "chest score maximum lost")
            assert(result.speed == 1 and result.projected.senseModifierBp == 0)
            assert(result.argument == activity.activityToken .. ":LOCKPICK:83")
            local parsed = parseSubmission(activity, result.argument)
            assert(parsed.ok and parsed.reportedScore == 83)
        """)

    def test_failed_lock_submits_fail_marker_only_for_lockpick(self):
        self.lua.execute("""
            -- 2026-10-16: a failed lock reports -1, submits FAIL and leaves the chest closed.
            local chest = createActivity("TREASURE_CHEST")
            local result = submitProjected(chest, -1)
            assert(result.argument == chest.activityToken .. ":LOCKPICK:FAIL", "failed lock must submit FAIL")
            local parsed = parseSubmission(chest, result.argument)
            assert(parsed.ok and parsed.failed == true and parsed.reportedScore == 0)
            local farming = createActivity("FARMING")
            local mining = parseSubmission(farming, farming.activityToken .. ":" .. farming.miniGameKind .. ":FAIL")
            assert(not mining.ok and mining.code == "MINIGAME_RESULT_INVALID", "only the lock may fail")
        """)

    def test_projected_consumers_keep_score_bounds(self):
        self.lua.execute("""
            for _, kind in ipairs({ "FARMING", "TREASURE_CHEST" }) do
                local activity = createActivity(kind)
                local maximum = activity.displayUnits.minigameScoreMax
                for _, input in ipairs({ -5, maximum + 83 }) do
                    local expected = math.max(0, math.min(maximum, input))
                    local result = submitProjected(activity, input)
                    local parsed = parseSubmission(activity, result.argument)
                    assert(parsed.ok and parsed.reportedScore == expected, "score bound changed")
                end
            end
        """)

    def test_empty_stale_and_invalid_envelopes_remain_rejected(self):
        self.lua.execute("""
            for _, kind in ipairs({ "FARMING", "TREASURE_CHEST" }) do
                local activity = createActivity(kind)
                for _, token in ipairs({ "", "previous-phase-token" }) do
                    local parsed = parseSubmission(activity, token .. ":" .. activity.miniGameKind .. ":83")
                    assert(not parsed.ok and parsed.code == "MINIGAME_ACTIVITY_TOKEN_INVALID")
                end
                for _, suffix in ipairs({ ":WRONG_KIND:83", ":" .. activity.miniGameKind .. ":-1",
                    ":" .. activity.miniGameKind .. ":101" }) do
                    local parsed = parseSubmission(activity, activity.activityToken .. suffix)
                    assert(not parsed.ok and parsed.code == "MINIGAME_RESULT_INVALID")
                end
                local oldToken = activity.activityToken
                activity.activityToken = "current-phase-token"
                local projected = projectActivity(activity)
                assert(projected.activityToken == "current-phase-token", "current token not projected")
                assert(not parseSubmission(activity, oldToken .. ":" .. activity.miniGameKind .. ":83").ok)
                assert(parseSubmission(activity, projected.activityToken .. ":" .. projected.miniGameKind .. ":83").ok)
            end
        """)

    def test_only_allowlisted_minigame_fields_cross_projection(self):
        self.lua.execute("""
            for _, kind in ipairs({ "FARMING", "TREASURE_CHEST" }) do
                local activity = createActivity(kind)
                activity.seed = 123
                activity.snapshots = { { stats = { sense = 999 } } }
                activity.trapDefinition = { futureOutcome = "PRIVATE" }
                activity.trapCheck = { roll = 12 }
                activity.lastServerEnvelope = { roll = 9, verifiedScore = 100 }
                activity.futureActivityToken = "PRIVATE"
                activity.displayUnits.serverEnvelope = { roll = 77 }
                activity.displayUnits.seed = 456
                local projected = projectActivity(activity)
                for _, key in ipairs({ "seed", "snapshots", "trapDefinition", "trapCheck",
                    "lastServerEnvelope", "claimToken", "futureActivityToken", "requiredStat", "senseValue" }) do
                    assert(projected[key] == nil, "private field exposed: " .. key)
                end
                assert(type(projected.displayUnits) == "table", "display units lost")
                local count = 0
                for key, value in pairs(projected.displayUnits) do
                    assert(key == "basisPointsPerPercent" or key == "minigameScoreMax",
                        "unexpected nested display field: " .. tostring(key))
                    assert(type(value) == "number")
                    count = count + 1
                end
                assert(count == 2)
                projected.displayUnits.minigameScoreMax = -1
                assert(activity.displayUnits.minigameScoreMax == 100, "projection aliases server units")
                assert(activity.claimToken ~= nil and activity.lastServerEnvelope.roll == 9)
            end
        """)

    def test_unrelated_activities_do_not_gain_minigame_capabilities(self):
        self.lua.execute("""
            local empty = projectActivity(nil)
            assert(empty.kind == "NONE" and empty.activityToken == nil and empty.displayUnits == nil)
            for _, kind in ipairs({ "EVENT", "NONE", "UNKNOWN" }) do
                local projected = projectActivity({ kind = kind, activityToken = "PRIVATE",
                    senseModifierBp = 2500, displayUnits = { minigameScoreMax = 100, basisPointsPerPercent = 100 },
                    eventId = "EVENT_A", choiceId = "CHOICE_A" })
                assert(projected.kind == kind and projected.activityToken == "")
                assert(projected.displayUnits == nil and projected.senseModifierBp == nil)
                assert(projected.eventId == "EVENT_A" and projected.choiceId == "CHOICE_A")
            end
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)

