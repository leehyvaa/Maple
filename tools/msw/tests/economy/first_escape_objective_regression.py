"""First successful escape reward lives in the achievement claim transaction.

Runs authored Objective catalog/projection/choice claim, ResourceLedger stackable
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
CHOICES = ["skill_minor_heal", "skill_guard", "skill_precise_shot"]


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
        self.h.load_class("SettlementRewardSupportLogic", {
            "SupportResolveBossMaterialPityOnce",
            "SupportMarkFirstNormalEscapeEligibilityOnce",
            "SupportApplyCurrentStage",
        })
        self.h.load_class("UIScreenRequestSessionLogic", {
            "Begin", "Track", "Accept", "Close", "CanRequest",
        })
        self.h.load_class("UIPresentationEventBusLogic", {"Publish"})
        self.h.load_class("QuestAchievementUILogic", {
            "Copy", "GetBridge", "CurrentChoice", "Preview", "ClaimRow",
        })
        self.lua.execute("""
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

    def test_catalog_keeps_the_original_three_server_owned_choices(self):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ObjectiveDefinitionData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            row = next(r for r in csv.DictReader(source) if r["objectiveId"] == OBJECTIVE_ID)
        choices = json.loads(row["rewardChoicesJson"])
        self.assertEqual([choice["choiceId"] for choice in choices], CHOICES)
        self.assertEqual(
            [choice["itemId"] for choice in choices],
            [f"skill_stone.{skill_id}" for skill_id in CHOICES],
        )
        self.assertTrue(all(choice["amount"] == 1 for choice in choices))

    def test_settlement_marks_only_standard_successful_actual_escape_states(self):
        self.lua.execute("""
            for _, state in ipairs({'FINISHED_PORT', 'FINISHED_CENTRAL_GATE', 'FINISHED_BOSS'}) do
                local result, data = settlementEligibility('STANDARD', 'PARTY', 'SUCCESS', state, false)
                assert(result.ok and result.mutated)
                assert(data.objectiveEligibility.FIRST_NORMAL_ESCAPE == true)
                local duplicate = _SettlementRewardSupportLogic:SupportMarkFirstNormalEscapeEligibilityOnce(data, {
                    rewardMode='STANDARD', winner='PARTY', settlementOutcome='SUCCESS', testParty={state=state}})
                assert(duplicate.ok and not duplicate.mutated)
            end
            for _, case in ipairs({
                {'PRACTICE','PARTY','SUCCESS','FINISHED_PORT'},
                {'STANDARD','MONSTER','FAILED','FINISHED_PORT'},
                {'STANDARD','PARTY','SUCCESS','FINISHED_ESCAPE'},
                {'STANDARD','PARTY','SUCCESS','ROUTED'}
            }) do
                local result, data = settlementEligibility(case[1], case[2], case[3], case[4], false)
                assert(result.ok and not result.mutated)
                assert(data.objectiveEligibility == nil)
            end
            local claimed, data = settlementEligibility('STANDARD','PARTY','SUCCESS','FINISHED_PORT',true)
            assert(claimed.ok and not claimed.mutated and data.objectiveEligibility == nil)
        """)

    def test_new_and_legacy_eligibility_project_inline_achievement_state(self):
        self.lua.execute("""
            fixture(false, false, false)
            setFirstEligibility()
            local row = firstRow(progress:BuildSnapshot(owner))
            assert(row ~= nil and row.kind == 'ACHIEVEMENT' and row.state == 'COMPLETABLE')
            assert(#row.rewardChoices == 3)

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
            assert(row ~= nil and row.state == 'CLAIMED' and row.selectedChoiceId == 'skill_guard')
        """)

    def test_choice_is_required_and_selected_stone_claims_once(self):
        self.lua.execute("""
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility(); progress:BuildSnapshot(owner)
            local beforeR, beforeI = resources.PayloadJson, inventory.PayloadJson
            local missing = progress:Claim(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'missing-choice')
            assert(not missing.ok and missing.code == 'OBJECTIVE_CHOICE_REQUIRED')
            local invalid = progress:ClaimChoice(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'skill_unknown', 'bad-choice')
            assert(not invalid.ok and invalid.code == 'OBJECTIVE_CHOICE_INVALID')
            assert(resources.PayloadJson == beforeR and inventory.PayloadJson == beforeI)

            local claimed = progress:ClaimChoice(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'skill_guard', 'selected-choice')
            assert(claimed.ok and stoneAmount('skill_guard') == 1)
            assert(stoneAmount('skill_minor_heal') == 0 and stoneAmount('skill_precise_shot') == 0)
            local data = resources:GetData()
            assert(data.rewardClaims.FIRST_NORMAL_ESCAPE == true)
            assert(data.rewardClaims.firstNormalEscapeSkillId == 'skill_guard')
            assert(data.objectiveEligibility.FIRST_NORMAL_ESCAPE == nil)
            assert(achievements:GetData().achievements.ACH_FIRST_NORMAL_ESCAPE.state == 'CLAIMED')
            local repeatClaim = progress:ClaimChoice(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'skill_guard', 'repeat-choice')
            assert(not repeatClaim.ok and repeatClaim.code == 'OBJECTIVE_NOT_COMPLETABLE')
            assert(stoneAmount('skill_guard') == 1)
        """)

    def test_atomic_failure_restores_selection_reward_and_retry_commits(self):
        self.lua.execute("""
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility(); progress:BuildSnapshot(owner)
            local q, a, r, i = quests.PayloadJson, achievements.PayloadJson, resources.PayloadJson, inventory.PayloadJson
            saveFails = true
            local failed = progress:ClaimChoice(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'skill_precise_shot', 'retry-choice')
            assert(not failed.ok and failed.code == 'SAVE_FAILED')
            assert(quests.PayloadJson == q and achievements.PayloadJson == a
                and resources.PayloadJson == r and inventory.PayloadJson == i)
            assert(stoneAmount('skill_precise_shot') == 0)
            saveFails = false
            local retried = progress:ClaimChoice(owner, 'ACH_FIRST_NORMAL_ESCAPE', 'skill_precise_shot', 'retry-choice')
            assert(retried.ok and stoneAmount('skill_precise_shot') == 1)
        """)

    def test_claim_all_leaves_choice_reward_for_explicit_selection(self):
        self.lua.execute("""
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility()
            local before = firstRow(progress:BuildSnapshot(owner))
            assert(before ~= nil and before.state == 'COMPLETABLE')
            local result = progress:ClaimAll(owner, 'ACHIEVEMENT', 'all-achievements')
            assert(result.ok)
            local after = firstRow(progress:BuildSnapshot(owner))
            assert(after ~= nil and after.state == 'COMPLETABLE')
            assert(stoneAmount('skill_minor_heal') == 0 and stoneAmount('skill_guard') == 0
                and stoneAmount('skill_precise_shot') == 0)
        """)

    def test_inline_choice_cycles_through_actual_rpc_and_ledger_with_request_ownership(self):
        self.lua.execute("""
            fixture(false, false, false)
            clearAchievementFacts(); setFirstEligibility()
            local serverRow = firstRow(progress:BuildSnapshot(owner))
            assert(serverRow ~= nil and serverRow.state == 'COMPLETABLE')

            -- Cross the real objective encoder before handing the row to the UI. The selector therefore
            -- consumes exactly the server-authored candidates that a client receives.
            local encoded = _GameRequestBridgeObjectiveLogic:EncodeRow(serverRow)
            local row = _HttpService:JSONDecode(encoded)
            assert(#row.rewardChoices == 3)
            assert(row.rewardChoices[1].choiceId == 'skill_minor_heal')
            assert(row.rewardChoices[2].choiceId == 'skill_guard')
            assert(row.rewardChoices[3].choiceId == 'skill_precise_shot')

            local view, bridge = setupInlineObjectiveView(row)
            local selected = view:CurrentChoice(row)
            assert(selected.choice.choiceId == 'skill_minor_heal' and selected.index == 1)
            view:Preview(row)
            assert(popupCalls == 0, 'choice preview opened a standalone popup')
            selected = view:CurrentChoice(row)
            assert(selected.choice.choiceId == 'skill_guard' and selected.index == 2)

            -- ClaimRow -> Feature RPC -> Objective bridge -> ObjectiveProgress -> ledger/UoW.
            view:ClaimRow(row)
            local firstActionId = view.PendingClaimId
            assert(firstActionId ~= '')
            assert(bridge.LastOperation == 'ClaimObjectiveChoice' and bridge.LastResultOk)
            assert(bridge.LastResultCode == 'OK' and bridge.LastClientActionId == firstActionId)
            assert(stoneAmount('skill_guard') == 1)
            assert(stoneAmount('skill_minor_heal') == 0 and stoneAmount('skill_precise_shot') == 0)
            local resourceData = resources:GetData()
            assert(resourceData.rewardClaims.FIRST_NORMAL_ESCAPE == true)
            assert(resourceData.rewardClaims.firstNormalEscapeSkillId == 'skill_guard')
            assert(achievements:GetData().achievements.ACH_FIRST_NORMAL_ESCAPE.state == 'CLAIMED')
            assert(#publishedEvents == 1)
            local firstEvent = publishedEvents[1]
            local firstEnvelope = _HttpService:JSONDecode(firstEvent.PayloadJson)
            assert(firstEvent.Topic == 'REQUEST_RESULT' and firstEvent.Action == 'ClaimObjectiveChoice')
            assert(firstEnvelope.clientActionId == firstActionId and firstEnvelope.code == 'OK')

            -- A second click while this screen still owns an in-flight id never reaches the RPC.
            local sequenceAfterClaim = bridge.ResultSequence
            view:ClaimRow(row)
            assert(bridge.ResultSequence == sequenceAfterClaim and stoneAmount('skill_guard') == 1)

            -- Request ownership accepts only the exact response once.
            assert(not _UIScreenRequestSessionLogic:Accept(
                view.RequestSession, 'ClaimObjectiveChoice', 'objective:wrong-response'))
            assert(view.RequestSession.actionId == firstActionId)
            assert(_UIScreenRequestSessionLogic:Accept(
                view.RequestSession, 'ClaimObjectiveChoice', firstActionId))
            assert(not _UIScreenRequestSessionLogic:Accept(
                view.RequestSession, 'ClaimObjectiveChoice', firstActionId))
            view.PendingClaimId = ''

            -- A stale COMPLETABLE row may still be clicked after a delayed redraw, but server state owns
            -- claimability and rejects it without another payout.
            view:ClaimRow(row)
            local staleActionId = view.PendingClaimId
            assert(staleActionId ~= '' and staleActionId ~= firstActionId)
            assert(bridge.ResultSequence == sequenceAfterClaim + 1)
            assert(bridge.LastResultCode == 'OBJECTIVE_NOT_COMPLETABLE')
            assert(bridge.LastClientActionId == staleActionId and stoneAmount('skill_guard') == 1)
            assert(#publishedEvents == 2)
            local staleEnvelope = _HttpService:JSONDecode(publishedEvents[2].PayloadJson)
            assert(staleEnvelope.clientActionId == staleActionId)
            assert(staleEnvelope.code == 'OBJECTIVE_NOT_COMPLETABLE')
            assert(_UIScreenRequestSessionLogic:Accept(
                view.RequestSession, 'ClaimObjectiveChoice', staleActionId))
            view.PendingClaimId = ''

            -- A response from the previous screen visit has no ownership in a fresh session.
            _UIScreenRequestSessionLogic:Close(view.RequestSession)
            view.RequestSession = _UIScreenRequestSessionLogic:Begin()
            assert(not _UIScreenRequestSessionLogic:Accept(
                view.RequestSession, 'ClaimObjectiveChoice', staleActionId))

            -- The actual Feature RPC entry verifies native caller/bridge ownership before dispatch.
            senderUserId = 'other-player'
            local beforeForeignSequence = bridge.ResultSequence
            view:ClaimRow(row)
            assert(view.PendingClaimId ~= '')
            assert(bridge.ResultSequence == beforeForeignSequence)
            assert(stoneAmount('skill_guard') == 1 and #publishedEvents == 2)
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
