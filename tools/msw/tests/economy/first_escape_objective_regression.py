"""First expedition reward lives in the achievement claim transaction.

Runs authored Objective catalog/projection/fixed skill-stone claim, ResourceLedger stackable
grant, UoW rollback and the settlement eligibility helper in Lua 5.4. Native
DataStorage, Maker rendering and button events are outside this fixture.
"""
import csv
import json
from pathlib import Path
import unittest

import objective_claim_cycle_regression as objective_fixture


ROOT = Path(__file__).resolve().parents[4]
OBJECTIVE_ID = "ACH_FIRST_NORMAL_ESCAPE"
STONE = "skill_monster_mon_lava_fire_stone_ball"
STONE_LUA = f"STONE = '{STONE}'\n"


class FirstEscapeObjectiveRegression(unittest.TestCase):
    def test_inline_choice_locks_during_claim_and_completed_row_uses_server_choice(self):
        self.h.load_class("QuestAchievementUILogic", {"CurrentChoice", "Preview"})
        self.lua.execute("""
            local view=_QuestAchievementUILogic
            local row={objectiveId='ACH_FIRST_NORMAL_ESCAPE',state='COMPLETABLE',rewardChoices={
                {choiceId='skill_minor_heal'}, {choiceId='skill_guard'}, {choiceId='skill_precise_shot'}}}
            view.ChoiceIndexes={}; view.PendingClaimId='in-flight';view.PendingRequestId=''
            view.FilterRows=function() end -- Rendering is unrelated to selection authority.
            _UIScreenRequestSessionLogic={CanRequest=function() return true end}
            assert(view:CurrentChoice(row).index==1)
            view:Preview(row)
            assert(view:CurrentChoice(row).index==1,'pending claim changed its displayed choice')
            view.PendingClaimId=''
            view:Preview(row)
            assert(view:CurrentChoice(row).index==2)
            row.state='CLAIMED';row.selectedChoiceId='skill_precise_shot'
            assert(view:CurrentChoice(row).index==3,'local preview concealed the actual rewarded choice')
        """)

    def setUp(self):
        fixture = objective_fixture.ObjectiveClaimCycleRegression(
            methodName="test_current_markers_and_lifetime_claim_survive_repeated_snapshot"
        )
        fixture.setUp()
        self.fixture = fixture
        self.h, self.lua = fixture.h, fixture.lua
        self.h.load_class("OperatorRestrictionLogic", {"Check"})
        # AddStackableOnce drops dungeon-only identities through the authored catalog predicate.
        self.h.load_class("InventoryOperationCatalogLogic", {"IsDungeonOnlyItem", "IsDungeonOnlyFlower"})
        self.h.load_class("SettlementRewardSupportLogic", {
            "SupportResolveBossMaterialPityOnce",
            "SupportMarkFirstNormalEscapeEligibilityOnce",
            "SupportApplyCurrentStage",
        })
        self.h.load_class("UIScreenRequestSessionLogic", {
            "Begin", "Track", "Accept", "Close", "CanRequest",
        })
        self.h.load_class("UIPresentationEventBusLogic", {"Publish"})
        self.h.load_class("UIPresentationEventBusLogic", {"DecodeObject"})
        self.h.load_class("UIPresentationBridgeSupportLogic", {"DecodeObject"})
        self.h.load_class("RewardIconStripPresenterLogic", {"EntriesFromRewardJson"})
        self.h.load_class("QuestAchievementUILogic", {
            "Copy", "GetBridge", "CurrentChoice", "Preview", "ClaimRow",
        })
        self.lua.execute("""
            -- 922076a5d: UoW Begin reports its unit through PersistenceComposition.trackUnit,
            -- which reads the native per-instance _T of the save coordinator port.
            coordinator._T = coordinator._T or {}
            -- UI reward sorting is a display port; mixed meso/token/stone grants use the real parser.
            _GrowthItemCatalogLogic={GetSnapshot=function() return {} end,
                ItemSortOrder=function(_,snapshot,id) return id=='expedition_token' and 1 or 2 end}
            -- League milestones are projected from a league record this fixture does not own.
            _LeagueSeasonRewardDomainLogic = _LeagueSeasonRewardDomainLogic or {
                ResolveMilestones = function(self, data) return {highestTierOrder = 0, topTierChampionCount = 0} end}
            -- Engraving scroll aliasing is unrelated to skill stones.
            _PlayerInventorySupportLogic = _PlayerInventorySupportLogic or {
                CanonicalEngravingScrollId = function(self, itemId) return itemId end,
                IsRetiredUnusedMaterial = function(self, itemId) return false end}
            _SkillProjectionDomainLogic = _SkillProjectionDomainLogic or {
                LegacyFragmentStoneRate = function(self, itemId) return 0 end}
            _OperationalFlagBridgeValidatorLogic = _OperationalFlagBridgeValidatorLogic or {
                IsFeatureEnabled = function(self, flag) return true end}
            function firstRow(rows)
                for _, row in ipairs(rows) do
                    if row.objectiveId == 'ACH_FIRST_NORMAL_ESCAPE' then return row end
                end
                return nil
            end
            function setFirstEligibility()
                local data = resources:CreateWorkingCopy()
                data.objectiveEligibility = data.objectiveEligibility or {schemaVersion = 1}
                data.objectiveEligibility.FIRST_NORMAL_ESCAPE = true
                resources:ReplaceData(data)
            end
            function clearAchievementFacts()
                local data = achievements:GetData()
                data.facts = {schemaVersion = 1}
                data.achievements = {schemaVersion = 1}
                data.counterSchema = 1
                achievements:Store(data)
            end
            function stoneAmount(skillId)
                return inventory:GetStackableAmount('skill_stone.' .. skillId)
            end
            _SettlementRewardPolicyLogic = _SettlementRewardPolicyLogic or {}
            _SettlementRewardPolicyLogic.GetExplorationParty = function(self, run) return run.testParty end
            function settlementEligibility(rewardMode, winner, outcome, state, claimed)
                local data = {schemaVersion = 4, dataVersion = 1,
                    rewardClaims = {schemaVersion = 1, FIRST_NORMAL_ESCAPE = claimed == true}}
                local result = _SettlementRewardSupportLogic:SupportMarkFirstNormalEscapeEligibilityOnce(data, {
                    rewardMode = rewardMode, winner = winner, settlementOutcome = outcome,
                    testParty = {state = state, bossExitReady = true}})
                return result, data
            end

            function setupInlineObjectiveView(row)
                local bridge = _GameRequestBridgeComponent
                bridge._T = {}
                bridge.Entity = owner
                bridge.SecurityReady = true
                bridge.LastOperation = ''
                bridge.LastPayloadJson = ''
                bridge.LastClientActionId = ''
                bridge.LastResultCode = ''
                bridge.LastResultOk = false
                bridge.ResultSequence = 0
                bridge.SnapshotCacheValid = false
                bridge.CachedSnapshotJson = ''
                bridge.CachedSnapshotVersion = 0
                bridge.CachedDomainStamp = ''

                owner.Id = 'first-escape-owner'
                owner.PlayerComponent = {UserId = 'player-one'}
                manager.RequestReady = true
                manager.LoadAttempt = 1
                -- Native elapsed time and the fake manager's exception sink are explicit ports.
                _UtilLogic.ElapsedSeconds = 100
                manager._unsafeSaveBlocks = 0
                manager.BlockUnsafeSaves = function(self, reason)
                    self._unsafeSaveBlocks = self._unsafeSaveBlocks + 1
                    self._unsafeSaveBlockReason = reason
                end
                coordinator.Closing = false
                coordinator.DomainGenerations = {}
                coordinator.RunAccountOperation = function(self, functionName, isMutation, invoke)
                    return invoke()
                end

                local identity = {MatchesCurrentPlayer = function(self) return true end}
                owner.GetComponent = function(self, name)
                    if name == 'script.PlayerQuestProgressComponent' then return quests end
                    if name == 'script.PlayerAchievementProgressComponent' then return achievements end
                    if name == 'script.PlayerResourceComponent' then return resources end
                    if name == 'script.PlayerInventoryComponent' then return inventory end
                    if name == 'script.PlayerDBManagerComponent' then return manager end
                    if name == 'script.PlayerSaveCoordinatorComponent' then return coordinator end
                    if name == 'script.GameRequestBridgeComponent' then return bridge end
                    if name == 'script.PlayerIdentityComponent' then return identity end
                    return nil
                end

                _ProjectReadinessLogic = {EnsureReady = function(self) return true end}
                _PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec = function(self, functionName)
                    return {maxCalls = 64, refillPerSecond = 64}
                end
                -- Native load scheduling is outside this claim fixture; its manager is already ready.
                _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy = function(self)
                    return {maxAttempts = 64, delayMs = 100, millisecondsPerSecond = 1000}
                end
                _PersistenceDomainRegistryLogic.SquadsKey = 'Squads'
                _PersistenceDomainRegistryLogic.ActiveRunKey = 'ActiveRun'
                _PersistenceDomainRegistryLogic.PlayerCoreKey = 'PlayerCore'
                _GameRequestBridgeSupportLogic._T.requestQueues = {}
                _GameRequestBridgeSupportLogic._T.requestRateBuckets = {}

                senderUserId = 'player-one'
                _UserService = {LocalPlayer = owner}
                _UserService.GetUserEntityByUserId = function(self, userId)
                    if userId == 'player-one' then return owner end
                    return nil
                end
                publishedEvents = {}
                owner.SendEvent = function(self, event)
                    table.insert(publishedEvents, {
                        Topic = event.Topic, Action = event.Action, PayloadJson = event.PayloadJson
                    })
                end
                UIPresentationEvent = function() return {} end
                _PresentationCopyCatalogLogic = {Text = function(self, key) return key end}
                popupCalls = 0
                _NoticePopupLogic = {Show = function(self, text, context) popupCalls = popupCalls + 1 end}

                local function tabButton()
                    local selected = {Enable = false}
                    local entity = {}
                    entity.GetChildByName = function(self, name)
                        if name == 'Selected' then return selected end
                        return nil
                    end
                    return {Entity = entity}
                end
                local dailyPanel = {Enable = false}
                dailyPanel.GetChildByName = function(self, name) return {Enable = false} end
                local recycler = {}
                recycler.SetTotalCount = function(self, count, resetPosition)
                    self.count, self.resetPosition = count, resetPosition
                end

                local view = _QuestAchievementUILogic
                view.Rows = {row}
                view.VisibleRows = {}
                view.Milestones = {}
                view.ChoiceIndexes = {}
                view.Kind = 'ACHIEVEMENT'
                view.PendingRequestId = ''
                view.PendingClaimId = ''
                view.RequestSession = _UIScreenRequestSessionLogic:Begin()
                view.DailyPanel = dailyPanel
                view.AchievementSummary = {Enable = false}
                view.QuestTab = tabButton()
                view.AchievementTab = tabButton()
                view.ScoreText = {Text = ''}
                view.SummaryText = {Text = ''}
                view.ClaimAllButton = {Enable = false, Entity = {TextGUIRendererComponent = {Text = ''}}}
                view.ObjectiveRecyclerEntity = {RecycleScrollView = recycler}
                view.ScreenRoot = {Enable = true}
                view.StatusText = {Text = ''}
                -- FilterRows contains MapleStory World's inline statement syntax that the host Lua
                -- translator cannot compile. Rendering is outside this regression, so keep only its
                -- refresh boundary while CurrentChoice/Preview/ClaimRow remain authored methods.
                filterRowsCalls = 0
                view.FilterRows = function(self, resetPosition)
                    filterRowsCalls = filterRowsCalls + 1
                end
                return view, bridge
            end
        """)

    def test_catalog_grants_the_fixed_onboarding_skill_stone(self):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ObjectiveDefinitionData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            row = next(r for r in csv.DictReader(source) if r["objectiveId"] == OBJECTIVE_ID)
        self.assertEqual(json.loads(row["rewardChoicesJson"]), [])
        # 2026-10-10: one free time accelerator joins the reward so the scout lesson can teach instant completion.
        self.assertEqual(json.loads(row["rewardJson"]), {"items": {
            f"skill_stone.{STONE}": 1, "gold": 1000, "expedition_token": 100,
            "promotion_speed_ticket_free": 1}})

    def test_reward_strip_keeps_the_skill_stone_out_of_the_folded_slot(self):
        # The objective card shows three icons and folds the rest into "+N"; the fourth grant
        # (2026-10-10) pushed the tutorial stone into that fold. Stones now sort right after meso.
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ObjectiveDefinitionData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            row = next(r for r in csv.DictReader(source) if r["objectiveId"] == OBJECTIVE_ID)
        self.lua.globals().rewardJson = row["rewardJson"]
        self.lua.execute(f"""
            local entries=_RewardIconStripPresenterLogic:EntriesFromRewardJson(rewardJson,'OBJECTIVE_REWARD')
            assert(#entries==4, tostring(#entries))
            assert(entries[1].itemId=='gold', entries[1].itemId)
            assert(entries[2].itemId=='skill_stone.{STONE}', entries[2].itemId)
        """)

    def test_settlement_marks_any_standard_settlement_once(self):
        self.lua.execute("""
            -- The onboarding reward follows the first STANDARD expedition with any outcome.
            for _, case in ipairs({
                {'PARTY','SUCCESS','FINISHED_PORT'}, {'PARTY','SUCCESS','FINISHED_BOSS'},
                {'MONSTER','FAILED','ROUTED'}, {'PARTY','SUCCESS','FINISHED_ESCAPE'}
            }) do
                local result, data = settlementEligibility('STANDARD', case[1], case[2], case[3], false)
                assert(result.ok and result.mutated)
                assert(data.objectiveEligibility.FIRST_NORMAL_ESCAPE == true)
                local duplicate = _SettlementRewardSupportLogic:SupportMarkFirstNormalEscapeEligibilityOnce(data, {
                    rewardMode='STANDARD', winner=case[1], settlementOutcome=case[2], testParty={state=case[3]}})
                assert(duplicate.ok and not duplicate.mutated)
            end
            local practice, practiceData = settlementEligibility('PRACTICE','PARTY','SUCCESS','FINISHED_PORT',false)
            assert(practice.ok and not practice.mutated and practiceData.objectiveEligibility == nil)
            local claimed, data = settlementEligibility('STANDARD','PARTY','SUCCESS','FINISHED_PORT',true)
            assert(claimed.ok and not claimed.mutated and data.objectiveEligibility == nil)
        """)

    def test_new_and_legacy_eligibility_project_inline_achievement_state(self):
        self.lua.execute("""
            fixture(false, false, false)
            setFirstEligibility()
            local row = firstRow(progress:BuildSnapshot(owner))
            assert(row ~= nil and row.kind == 'ACHIEVEMENT' and row.state == 'COMPLETABLE')
            assert(#(row.rewardChoices or {}) == 0)

            fixture(false, false, false)
            local data = resources:CreateWorkingCopy()
            data.pendingRewards = {schemaVersion=1, firstNormalEscape={state='PENDING'}}
            resources:ReplaceData(data)
            row = firstRow(progress:BuildSnapshot(owner))
            assert(row ~= nil and row.state == 'COMPLETABLE', 'legacy pending reward was stranded')

            fixture(false, false, false)
            data = resources:CreateWorkingCopy()
            data.rewardClaims = {schemaVersion=1, FIRST_NORMAL_ESCAPE=true,
                firstNormalEscapeSkillId='skill_guard'}
            resources:ReplaceData(data)
            row = firstRow(progress:BuildSnapshot(owner))
            assert(row ~= nil and row.state == 'CLAIMED' and row.selectedChoiceId == 'skill_guard',
                'pre-change claims keep the stone they actually received')
        """)

    def test_fixed_stone_claims_once_and_rejects_a_choice(self):
        self.lua.execute(STONE_LUA + """
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility(); progress:BuildSnapshot(owner)
            local beforeR, beforeI = resources.PayloadJson, inventory.PayloadJson
            local choice = progress:ClaimChoice(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'skill_guard', 'bad-choice')
            assert(not choice.ok and choice.code == 'OBJECTIVE_CHOICE_NOT_ALLOWED')
            assert(resources.PayloadJson == beforeR and inventory.PayloadJson == beforeI)

            local claimed = progress:Claim(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'fixed-claim')
            assert(claimed.ok and stoneAmount(STONE) == 1)
            local data = resources:GetData()
            assert(data.rewardClaims.FIRST_NORMAL_ESCAPE == true)
            assert(data.rewardClaims.firstNormalEscapeSkillId == STONE)
            assert(data.objectiveEligibility.FIRST_NORMAL_ESCAPE == nil)
            assert(achievements:GetData().achievements.ACH_FIRST_NORMAL_ESCAPE.state == 'CLAIMED')
            local repeatClaim = progress:Claim(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'repeat-claim')
            assert(not repeatClaim.ok and repeatClaim.code == 'OBJECTIVE_NOT_COMPLETABLE')
            assert(stoneAmount(STONE) == 1)
        """)

    def test_atomic_failure_restores_reward_and_retry_commits(self):
        self.lua.execute(STONE_LUA + """
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility(); progress:BuildSnapshot(owner)
            local q, a, r, i = quests.PayloadJson, achievements.PayloadJson, resources.PayloadJson, inventory.PayloadJson
            saveFails = true
            local failed = progress:Claim(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'retry-claim')
            assert(not failed.ok and failed.code == 'SAVE_FAILED')
            assert(quests.PayloadJson == q and achievements.PayloadJson == a
                and resources.PayloadJson == r and inventory.PayloadJson == i)
            assert(stoneAmount(STONE) == 0)
            saveFails = false
            local retried = progress:Claim(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'retry-claim')
            assert(retried.ok and stoneAmount(STONE) == 1)
        """)

    def test_claim_all_also_pays_the_fixed_stone(self):
        self.lua.execute(STONE_LUA + """
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility()
            local before = firstRow(progress:BuildSnapshot(owner))
            assert(before ~= nil and before.state == 'COMPLETABLE')
            local result = progress:ClaimAll(owner, 'ACHIEVEMENT', 'all-achievements')
            assert(result.ok)
            local after = firstRow(progress:BuildSnapshot(owner))
            assert(after ~= nil and after.state == 'CLAIMED')
            assert(stoneAmount(STONE) == 1)
        """)

    def test_inline_claim_cycles_through_actual_rpc_and_ledger_with_request_ownership(self):
        self.lua.execute(STONE_LUA + """
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility()
            local serverRow = firstRow(progress:BuildSnapshot(owner))
            assert(serverRow ~= nil and serverRow.state == 'COMPLETABLE')

            local encoded = _GameRequestBridgeObjectiveLogic:EncodeRow(serverRow)
            local row = _HttpService:JSONDecode(encoded)
            assert(#(row.rewardChoices or {}) == 0)

            -- ClaimRow -> Feature RPC -> Objective bridge -> ObjectiveProgress -> ledger/UoW.
            -- The bridge's client result port is outside this fixture; the ledger is the authority.
            local view, bridge = setupInlineObjectiveView(row)
            view:ClaimRow(row)
            local firstActionId = view.PendingClaimId
            assert(firstActionId ~= '')
            assert(view.PendingClaimObjectiveId == 'ACH_FIRST_NORMAL_ESCAPE',
                'the tutorial success signal needs the claimed objective id')
            assert(view.RequestSession.actionId == firstActionId)
            assert(stoneAmount(STONE) == 1)
            local resourceData = resources:GetData()
            assert(resourceData.rewardClaims.FIRST_NORMAL_ESCAPE == true)
            assert(resourceData.rewardClaims.firstNormalEscapeSkillId == STONE)
            assert(achievements:GetData().achievements.ACH_FIRST_NORMAL_ESCAPE.state == 'CLAIMED')

            -- A second click while this screen still owns an in-flight id never reaches the RPC.
            view:ClaimRow(row)
            assert(view.PendingClaimId == firstActionId and stoneAmount(STONE) == 1)

            -- A stale COMPLETABLE row is rejected by server state without another payout.
            assert(_UIScreenRequestSessionLogic:Accept(view.RequestSession, 'ClaimObjective', firstActionId))
            view.PendingClaimId = ''
            view:ClaimRow(row)
            assert(view.PendingClaimId ~= '' and view.PendingClaimId ~= firstActionId)
            assert(stoneAmount(STONE) == 1)
            assert(manager._unsafeSaveBlocks == 0, 'request entered the unsafe-save exception path')
        """)

    def test_grant_resources_stage_persists_first_escape_eligibility_in_returned_payload(self):
        self.lua.execute("""
            -- Reward amounts and later settlement stages are unrelated to this contract. Keep them as
            -- explicit ports while executing SupportApplyCurrentStage and its eligibility helper intact.
            local walletCalls, goldCalls = 0, 0
            _PlayerResourceSupportLogic.SupportAddWalletOnce = function(self, data, operationId, rewards)
                walletCalls = walletCalls + 1
                return {ok = true, code = 'OK'}
            end
            _PlayerResourceSupportLogic.SupportAddGoldOnce = function(self, data, operationId, amount)
                goldCalls = goldCalls + 1
                return {ok = true, code = 'OK'}
            end
            _SettlementRewardPolicyLogic.BuildBossMaterialPityContext = function(self, run)
                return {eligible = false, grade = 'LOW'}
            end
            _SettlementRewardPolicyLogic.AddFact = function(self, settlement, factType, payload) end
            _SettlementRewardPolicyLogic.FinishStage = function(self, settlement, currentStage, nextStage)
                assert(settlement.state == currentStage)
                settlement.state = nextStage
            end

            local resourceData = {
                schemaVersion = 4,
                dataVersion = 1,
                rewardClaims = {schemaVersion = 1}
            }
            local settlement = {
                settlementId = 'first-escape-stage',
                state = 'GRANT_RESOURCES',
                cargo = {gold = 17, walletRewards = {schemaVersion = 1}}
            }
            local run = {
                rewardMode = 'STANDARD', winner = 'PARTY', settlementOutcome = 'SUCCESS',
                testParty = {state = 'FINISHED_CENTRAL_GATE'}
            }

            local result = _SettlementRewardSupportLogic:SupportApplyCurrentStage(
                run, settlement, resourceData, nil, nil, nil)
            assert(result.ok and result.code == 'OK')
            assert(result.settlement.state == 'GRANT_EXPERIENCE')
            assert(walletCalls == 1 and goldCalls == 1)
            assert(resourceData.objectiveEligibility.FIRST_NORMAL_ESCAPE == true)
            assert(resourceData.dataVersion == 2)
            assert(result.resourcePayloadJson ~= nil and result.resourcePayloadJson ~= '')
            local persisted = _HttpService:JSONDecode(result.resourcePayloadJson)
            assert(persisted.objectiveEligibility.FIRST_NORMAL_ESCAPE == true)
            assert(persisted.dataVersion == 2)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
