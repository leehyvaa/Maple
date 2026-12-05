"""Objective claims across independently persisted cycle markers.

Runs authored catalog, cycle, projection, claim, ledger, payload and UoW methods.
Entity/JSON/clock/catalog hydration and atomic save are explicit local ports.
Mixed cycle markers are accepted persisted inputs; this does not simulate a full
native partial BatchSet/reconnect or Maker scheduling/type checking.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ObjectiveClaimCycleRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("ObjectiveProgressPayloadPolicyLogic")
        self.h.load_class("ObjectiveProgressLogic", {
            "CycleStartUtcMs", "ApplyCycleReset", "SeedLifetimeCounters", "IsCounterMilestone",
            "UpgradeDailyAttemptObjectives", "RefreshMilestones", "ResolveEligibilityState", "RefreshEligibilityObjectives",
            "IsAvailable", "EnsureConditionValues", "RefreshCompletion",
            "BuildSnapshot", "Claim", "ClaimChoice", "ApplyClaim", "ApplyClaimWithChoice", "ClaimAll"})
        for name in ("ObjectiveCatalogLogic",
                     "PlayerQuestProgressComponent", "PlayerAchievementProgressComponent", "PlayerInventoryComponent",
                     "UtcSchedulePolicyLogic", "ResourceLedgerCatalogLogic",
                     "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic"):
            self.h.load_class(name)
        self.lua = self.h.lua
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            entries = {row["itemId"]: {"store": row["store"]}
                       for row in csv.DictReader(source) if row["enabled"] == "true"}
        catalog = self.lua.globals()._ResourceLedgerCatalogLogic
        catalog.EntriesById = self.lua.table_from(entries, recursive=True)
        catalog.OrderedIds = self.lua.table_from(list(entries))
        catalog.IdsByStore, catalog.IsReady = self.lua.table(), True
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ObjectiveDefinitionData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            rows = list(csv.DictReader(source))
        dataset = self.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, column: rows[index - 1].get(column, ""),
        })
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": lambda _, name: dataset})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            skill_ids = {row["skillId"]: True for row in csv.DictReader(source) if row["enabled"] == "true"}
        self.lua.globals().skill_ids = self.lua.table_from(skill_ids)
        self.lua.execute('''
            _OperationalFlagLogic = { IsFeatureEnabled = function() return true end }
            -- League milestones are projected from the league record; this fixture has none.
            _LeagueSeasonRewardDomainLogic = { ResolveMilestones = function()
                return { highestTierOrder = 0, topTierChampionCount = 0 }
            end }
            _SkillDefinitionCatalogLogic = { GetSkill = function(self, id)
                return skill_ids[id] and {skillId = id} or nil
            end }
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function() return 64 end
            _PersistenceDomainRegistryLogic.QuestProgressKey = "QuestProgress"
            _PersistenceDomainRegistryLogic.AchievementProgressKey = "AchievementProgress"
            assert(_ObjectiveCatalogLogic:EnsureLoaded(), _ObjectiveCatalogLogic.LastErrorCode)
            progress = _ObjectiveProgressLogic
            quests, achievements = _PlayerQuestProgressComponent, _PlayerAchievementProgressComponent
            resources, inventory = _PlayerResourceComponent, _PlayerInventoryComponent
            -- _T is the engine per-instance table every component has; the UoW request-unit port writes to it.
            coordinator = { _T = {}, WriteInProgress = false, MarkDomainDirty = function() end }
            manager = { LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end }
            owner = { GetComponent = function(self, name)
                if name == "script.PlayerQuestProgressComponent" then return quests end
                if name == "script.PlayerAchievementProgressComponent" then return achievements end
                if name == "script.PlayerResourceComponent" then return resources end
                if name == "script.PlayerInventoryComponent" then return inventory end
                if name == "script.PlayerDBManagerComponent" then return manager end
                if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
            end }
            quests.Entity, achievements.Entity, resources.Entity, inventory.Entity = owner, owner, owner, owner
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                if saveFails then return false end
                local pending = {}
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    pending[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                for key, value in pairs(pending) do saved[key] = value end
                return true
            end
            function setNow(value)
                now = value
                DateTime.UtcNow.Elapsed = value + _UtcSchedulePolicyLogic.UnixEpochOffsetMs
            end
            function fixture(achievementStale, claimed, legacyEpoch)
                setNow(1800000000000)
                day = progress:CycleStartUtcMs("DAY", now)
                week = progress:CycleStartUtcMs("WEEK", now)
                local offset = legacyEpoch and _UtcSchedulePolicyLogic.UnixEpochOffsetMs or 0
                quests:Hydrate(_HttpService:JSONEncode({schemaVersion = 1,
                    facts = {schemaVersion = 1, LOGIN = 1, DUNGEON_CLEAR = 3},
                    -- Points come only from confirmed missions: today's login and two clears were claimed (10+20+20).
                    quests = {schemaVersion = 1, DAILY_REWARD_40 = {
                        values = {schemaVersion = 1, DAILY_POINTS = 50}, value = 40,
                        state = claimed and "CLAIMED" or "COMPLETABLE", claimCount = claimed and 1 or 0},
                        QUEST_DAILY_LOGIN = {values = {schemaVersion = 1}, value = 1, state = "CLAIMED", claimCount = 1},
                        DAILY_CLEAR_1 = {values = {schemaVersion = 1}, value = 1, state = "CLAIMED", claimCount = 1},
                        DAILY_CLEAR_3 = {values = {schemaVersion = 1}, value = 3, state = "CLAIMED", claimCount = 1}},
                    claimed = {schemaVersion = 1}, activityDay = day,
                    cycleReset = {schemaVersion = 1, DAY = day + offset, WEEK = week + offset},
                    resetAtUtcMs = day + offset}))
                achievements:Hydrate(_HttpService:JSONEncode({schemaVersion = 1,
                    facts = {schemaVersion = 1, LOGIN = 1, DUNGEON_CLEAR = 3}, counterSchema = 1,
                    achievements = {schemaVersion = 1, ACH_LOGIN_1 = {
                        value = 1, values = {schemaVersion = 1, LOGIN = 1}, state = "CLAIMED", claimCount = 1}},
                    claimed = {schemaVersion = 1}, lastAttendanceDay = day,
                    cycleReset = {schemaVersion = 1, DAY = day + offset - (achievementStale and 86400000 or 0),
                        WEEK = week + offset}, resetAtUtcMs = day + offset}))
                -- Include the existing wallet domain: achievement rewards now also credit expedition tokens.
                resources:Hydrate('{"schemaVersion":1,"dataVersion":1,"gold":500,"wallet":{"schemaVersion":1,"expedition_token":0},"appliedOps":{"schemaVersion":1}}')
                inventory:Hydrate('{"schemaVersion":2,"dataVersion":1,"capacity":200,"items":{"schemaVersion":1},"equippedByCharacter":{"schemaVersion":1},"stackables":{"schemaVersion":1},"growthDataVersion":1,"appliedOps":{"schemaVersion":1},"lastActionId":""}')
                saveAttempts, saveFails = 0, false
                saved = {QuestProgress = quests.PayloadJson, AchievementProgress = achievements.PayloadJson,
                    Resources = resources.PayloadJson}
                assert(quests:ValidatePayload() and achievements:ValidatePayload(), "invalid persisted input")
            end
            function balance() return resources:GetData().gold end
            -- Paid gold of the 40-point reward, read from the shipped catalog instead of a stale literal.
            reward40 = _HttpService:JSONDecode(_ObjectiveCatalogLogic.Objectives.DAILY_REWARD_40.rewardJson).items.gold
            function claim(command)
                if command == "ClaimAll" then return progress:ClaimAll(owner, "QUEST", "retry") end
                return progress:Claim(owner, "DAILY_REWARD_40", "retry")
            end
        ''')

    def test_stale_achievement_marker_cannot_reopen_claimed_daily_reward(self):
        for command in ("Claim", "ClaimAll"):
            for legacy in (False, True):
                with self.subTest(command=command, legacy_epoch=legacy):
                    self.lua.globals().command, self.lua.globals().legacy = command, legacy
                    self.lua.execute('''
                        fixture(true, true, legacy)
                        local result = claim(command)
                        assert(balance() == 500, "already claimed current-day reward paid again")
                        assert(quests:GetData().quests.DAILY_REWARD_40.state == "CLAIMED")
                        assert(saveAttempts == 0, "terminal daily reward caused a payout save")
                    ''')

    def test_current_markers_and_lifetime_claim_survive_repeated_snapshot(self):
        self.lua.execute('''
            fixture(false, true, false)
            progress:BuildSnapshot(owner)
            local q, a = quests.PayloadJson, achievements.PayloadJson
            progress:BuildSnapshot(owner)
            assert(quests.PayloadJson == q and achievements.PayloadJson == a)
            assert(quests:GetData().quests.DAILY_REWARD_40.state == "CLAIMED")
            assert(achievements:GetData().achievements.ACH_LOGIN_1.state == "CLAIMED")
            assert(balance() == 500 and saveAttempts == 0)
        ''')

    def test_reset_only_removes_rows_owned_by_the_stale_domain(self):
        for cycle in ("DAY", "WEEK"):
            for stale_kind in ("QUEST", "ACHIEVEMENT"):
                with self.subTest(cycle=cycle, stale_kind=stale_kind):
                    self.lua.globals().cycle, self.lua.globals().staleKind = cycle, stale_kind
                    self.lua.execute('''
                        fixture(false, true, false)
                        -- Synthetic WEEK rows exercise the catalog-supported weekly reset branch;
                        -- the shipped catalog currently uses DAY quests and NONE achievements.
                        _ObjectiveCatalogLogic.Objectives.Q_CYCLE = {kind = "QUEST", cycle = cycle}
                        _ObjectiveCatalogLogic.Objectives.A_CYCLE = {kind = "ACHIEVEMENT", cycle = cycle}
                        local q, a = quests:GetData(), achievements:GetData()
                        local span = cycle == "WEEK" and 604800000 or 86400000
                        local boundary = progress:CycleStartUtcMs(cycle, now)
                        q.quests.Q_CYCLE = {state = "CLAIMED", claimCount = 1}
                        a.achievements.A_CYCLE = {state = "CLAIMED", claimCount = 1}
                        local stale = staleKind == "QUEST" and q or a
                        local current = staleKind == "QUEST" and a or q
                        stale.cycleReset[cycle] = boundary - span
                        current.cycleReset[cycle] = boundary + 1
                        assert(progress:ApplyCycleReset(q, a))
                        if staleKind == "QUEST" then
                            assert(q.quests.Q_CYCLE == nil and a.achievements.A_CYCLE ~= nil,
                                "quest reset erased current achievement")
                        else
                            assert(a.achievements.A_CYCLE == nil and q.quests.Q_CYCLE ~= nil,
                                "achievement reset erased current quest")
                        end
                        assert(stale.cycleReset[cycle] == boundary)
                        assert(current.cycleReset[cycle] == boundary + 1, "fresh marker moved backward")
                        assert(not progress:ApplyCycleReset(q, a), "reset was not idempotent")
                    ''')

    def test_game_day_boundary_expires_old_reward_and_allows_new_day_reward(self):
        self.lua.execute('''
            fixture(false, false, false)
            setNow(day + 86400000 - 1)
            assert(claim("Claim").ok and balance() == 500 + reward40)
            setNow(day + 86400000)
            local expired = claim("Claim")
            assert(not expired.ok and expired.code == "OBJECTIVE_NOT_COMPLETABLE")
            assert(balance() == 500 + reward40)
            -- Supply earned facts for the new day; outbox delivery is outside this fixture.
            local q = quests:GetData()
            q.facts.LOGIN, q.facts.DUNGEON_ENTER = 1, 3
            quests:Store(q)
            -- Finished missions bank nothing until confirmed, so the 40-point reward waits for the claims.
            local early = progress:Claim(owner, "DAILY_REWARD_40", "new-day-early")
            assert(not early.ok and early.code == "OBJECTIVE_NOT_COMPLETABLE")
            for _, id in ipairs({"QUEST_DAILY_LOGIN", "DAILY_CLEAR_1", "DAILY_CLEAR_3"}) do
                assert(progress:Claim(owner, id, "confirm-" .. id).ok, id)
                assert(quests:GetData().quests[id].state == "CLAIMED")
            end
            assert(balance() == 500 + reward40, "mission confirmation must not pay items")
            assert(quests:GetData().quests.DAILY_REWARD_40.state == "COMPLETABLE")
            local nextReward = progress:Claim(owner, "DAILY_REWARD_40", "new-day")
            assert(nextReward.ok and balance() == 500 + 2 * reward40)
            assert(achievements:GetData().achievements.ACH_LOGIN_1.state == "CLAIMED")
        ''')

    def test_finished_missions_bank_points_only_after_claim(self):
        self.lua.execute('''
            fixture(false, false, false)
            local q = quests:GetData()
            for _, id in ipairs({"QUEST_DAILY_LOGIN", "DAILY_CLEAR_1", "DAILY_CLEAR_3"}) do
                q.quests[id].state, q.quests[id].claimCount = "COMPLETABLE", 0
            end
            q.quests.DAILY_REWARD_40 = nil
            quests:Store(q)
            local rows = {}
            for _, row in ipairs(progress:BuildSnapshot(owner)) do rows[row.objectiveId] = row end
            assert(rows.QUEST_DAILY_LOGIN.state == "COMPLETABLE" and rows.DAILY_CLEAR_3.state == "COMPLETABLE")
            assert(rows.DAILY_REWARD_40.state == "IN_PROGRESS" and rows.DAILY_REWARD_40.value == 0,
                "unconfirmed missions must not count toward daily points")
            assert(not progress:Claim(owner, "DAILY_REWARD_40", "too-early").ok)
            local all = progress:ClaimAll(owner, "QUEST", "confirm-all")
            assert(all.ok, all.code)
            assert(saveAttempts == 1 and balance() == 500, "confirming missions pays no items")
            for _, id in ipairs({"QUEST_DAILY_LOGIN", "DAILY_CLEAR_1", "DAILY_CLEAR_3"}) do
                assert(quests:GetData().quests[id].state == "CLAIMED", id)
            end
            assert(quests:GetData().quests.DAILY_REWARD_40.state == "COMPLETABLE")
            assert(progress:Claim(owner, "DAILY_REWARD_40", "milestone").ok and balance() == 500 + reward40)
        ''')

    def test_save_failure_restores_progress_and_receipt_then_retry_pays_once(self):
        for command in ("Claim", "ClaimAll"):
            with self.subTest(command=command):
                self.lua.globals().command = command
                self.lua.execute('''
                    fixture(false, false, false)
                    -- Materialize the read projection, which ClaimAll performs before its UoW.
                    progress:BuildSnapshot(owner)
                    local q, a, r = quests.PayloadJson, achievements.PayloadJson, resources.PayloadJson
                    saveFails = true
                    local failed = claim(command)
                    assert(not failed.ok and failed.code == "SAVE_FAILED")
                    assert(quests.PayloadJson == q and achievements.PayloadJson == a and resources.PayloadJson == r)
                    assert(quests.CachedData == nil and achievements.CachedData == nil and resources.CachedData == nil)
                    assert(balance() == 500)
                    saveFails = false
                    assert(claim(command).ok and balance() == 500 + reward40)
                    quests:Hydrate(saved.QuestProgress)
                    achievements:Hydrate(saved.AchievementProgress)
                    resources:Hydrate(saved.Resources)
                    claim(command)
                    assert(balance() == 500 + reward40 and saveAttempts == 2)
                ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
