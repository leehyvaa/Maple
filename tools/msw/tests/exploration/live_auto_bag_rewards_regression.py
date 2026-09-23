"""Live automatic actions carry the same loot as manual actions before settlement.

Uses actual live Execute/Advance/checkpoint/UoW/response and cargo projection,
automatic stop handling, carried-item materializers and final item retention.
Completed combat/event outcomes and selected catalog drops are explicit ports;
the test does not simulate full battles, native storage or Maker rendering.
"""
import json
import unittest

import live_auto_checkpoint_regression as checkpoint


class LiveAutoBagRewardsRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkpoint.LiveAutoCheckpointRegression.setUpClass()
        cls.h = checkpoint.LiveAutoCheckpointRegression.h
        cls.lua = cls.h.lua
        for name in ("ManualProgressionCargoSupportLogic", "SettlementRewardPolicyLogic",
                     "SettlementRewardSupportLogic", "AutoExplorationSimulationLogic",
                     "ExplorationSettlementApplicationLogic", "AutoExplorationCombatLogic", "CombatDropPresentationLogic"):
            cls.h.load_class(name)
        cls.lua.execute("actualAutoSimulation = _AutoExplorationSimulationLogic")

    def setUp(self):
        checkpoint.LiveAutoCheckpointRegression.setUp(self)
        self.lua.execute("""
            _AutoExplorationSimulationLogic = actualAutoSimulation
            _ResourceEconomyCatalogLogic = {
                GetSettlementNumber=function(_,key)
                    local values={BASIS_POINTS=10000,NORMAL_DROP_KILL_CAP=60,BOSS_MIN_CONTRIBUTION_BP=1000}
                    assert(values[key]~=nil,key); return values[key]
                end,
                NormalizeSettlementGrade=function() return 'LOW' end,
                GetSettlementGrade=function()
                    return {normalEquipmentChanceBp=10000,bossEquipmentFloorBp=10000,
                        bossEquipmentChanceBp=10000}
                end,
            }
            -- Fixed successful drop choices isolate timing/ownership from the probability distribution.
            _SettlementRewardPolicyLogic.StableRewardRoll=function() return 0 end
            _SettlementRewardPolicyLogic.SelectDroppedEquipmentTemplate=function() return 'fixture-sword' end
            _SettlementRewardPolicyLogic.RollSkillStoneGrade=function() return 'LOW' end
            _SettlementRewardPolicyLogic.SelectDroppedSkillId=function() return 'fixture-heal' end
            _DungeonCatalogLogic={GetDungeon=function() return {gradeOrder=1} end}
            _DungeonContentRepositoryLogic={
                GetMonsterDefinition=function() return {monsterKind='NORMAL',experienceByGrade={LOW=1}} end,
                GetMonsterDropEntries=function() return {{entryId='stone',itemKind='SKILL_STONE',
                    itemTemplateId='skill_stone.fixture-heal',chanceBp=10000,minQuantity=1,maxQuantity=1}} end,
            }
            _DungeonExplorationRulesLogic={GetRareRewardChanceBp=function(_,snapshots,value)return value end}
            _EquipmentCatalogLogic={Get=function() return {name='Fixture sword',level=1} end}
            _SkillDefinitionCatalogLogic={GetSkill=function() return {name='Fixture heal'} end}
            _GrowthItemCatalogLogic={GetSnapshot=function() return {} end}
            _AutoExplorationTraceLogic={AppendAutoTrace=function() end}
            _ExplorationRunQueryLogic.FindOtherPartyAtNode=function() return nil end
            _ManualRewardSummaryDomainLogic.GetOrderedResourceIds=function() return {'low_mana_stone'} end
            session.run.runId, session.run.seed = job.jobId, job.seed
            session.run.state='ACTIVE'
            session.run.carriedItemRuleVersion='manual-carried-items-v1'
            session.run.liveCarriedRewardsVersion=1
            session.run.carriedRewardsMaterializedVersion=1
            session.run.dungeonId=job.dungeonId
            session.run.dungeonGrade='LOWER'
            session.run.environment={bossDefeated=false,hiddenBossDefeated=false}
            session.run.parties.P01.recoveredResources={schemaVersion=2}
            session.run.parties.P01.recoveredItems=_ManualProgressionCargoSupportLogic:CreateRecoveredItems()
            session.run.parties.P01.rewardEligibleMonsterKills=0
            session.run.parties.P01.commandIndex=0
            session.run.parties.P01.allianceId=''
            fixtureAction='COMBAT'
            function publishFixture()
                job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
                pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
                pending._T={}
            end
            publishFixture()
            function currentJob() return pending:CreateWorkingCopy().jobs['AUTO:S01'] end
            function currentSession()
                local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,currentJob())
                assert(loaded.ok,loaded.code); return loaded.value
            end
            function rewardEnvelope(run)
                return {runId=run.runId,seed=run.seed,dungeonId=run.dungeonId,
                    dungeonGrade=run.dungeonGrade,manual=run}
            end
            function completedOutcome(run,kind)
                local party=run.parties.P01
                run.turn=run.turn+1
                party.commandIndex=(party.commandIndex or 0)+1
                if kind=='COMBAT' then
                    party.rewardEligibleMonsterKills=party.rewardEligibleMonsterKills+1
                    party.monsterDropSources=party.monsterDropSources or {}
                    table.insert(party.monsterDropSources,{monsterId='fixture-monster',encounterKind='MONSTER',
                        battleKey='battle:'..party.commandIndex,sourceIndex=1,rewardBp=10000})
                    party.recoveredResources.low_mana_stone=(party.recoveredResources.low_mana_stone or 0)+3
                elseif kind=='EVENT' then
                    party.pendingSkillStoneRewards=(party.pendingSkillStoneRewards or 0)+1
                    party.pendingEquipmentRewardRolls=(party.pendingEquipmentRewardRolls or 0)+1
                end
            end
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function(self,run,summary,directive,dungeon)
                simulateCalls=simulateCalls+1
                completedOutcome(run,fixtureAction)
                local stop=self:ResolveAutoStop(run,run.parties.P01,'NONE',directive,dungeon,summary)
                if stop~='NONE' then return {ok=false,code=stop} end
                return {ok=true,shouldContinue=true,progressChanged=true}
            end
        """)

    def call(self, command="AUTO_STEP", action="step", version=None, battle=""):
        if version is None:
            version = self.lua.globals().currentJob().version
        result = self.lua.globals().executeAuto(command, battle, version, action)
        return result, json.loads(result.payloadJson) if result.payloadJson else {}

    def bag(self, payload):
        return payload["run"]["manual"]["parties"]["P01"]["cargo"]

    def test_kill_is_in_saved_and_projected_bag_before_settlement_or_takeover(self):
        self.lua.execute("""
            manualControl=copy(session.run)
            completedOutcome(manualControl,'COMBAT')
            assert(_ManualProgressionCargoSupportLogic:MaterializeCombatRewards(
                rewardEnvelope(manualControl),manualControl.parties.P01).ok)
            manualCargo=_PlayerRunStateClientProjectionSupportLogic:ProjectClientCargo(manualControl.parties.P01)
        """)
        result, payload = self.call()
        self.assertTrue(result.ok, result.code)
        expected = json.loads(self.lua.eval("_HttpService:JSONEncode(manualCargo)"))
        self.assertEqual(expected, self.bag(payload))
        self.assertEqual({"EQUIPMENT", "SKILL_STONE"}, {r.get("kind") for r in self.bag(payload)["rows"] if "kind" in r})
        self.assertEqual("RUNNING", self.lua.globals().currentJob().state)
        before = self.lua.globals().pending.PayloadJson
        self.lua.execute("pending._T={}; runState:RestorePayload(_HttpService:JSONEncode(initial))")
        _, reloaded = self.call("AUTO_LOAD", "reload", 0)
        self.assertEqual(self.bag(payload), self.bag(reloaded))
        _, duplicate = self.call("AUTO_STEP", "step", 1)
        self.assertEqual(self.bag(payload), self.bag(duplicate))
        self.assertEqual(1, self.lua.globals().simulateCalls)
        self.assertEqual(before, self.lua.globals().pending.PayloadJson)

    def test_distinct_events_add_immediately_without_reusing_a_drop_key(self):
        self.lua.execute("fixtureAction='EVENT'")
        for index in (1, 2):
            self.lua.execute("DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000")
            result, payload = self.call(action="event-" + str(index))
            self.assertTrue(result.ok, result.code)
            self.assertEqual(2 * index, self.bag(payload)["totalItems"])
            self.lua.execute("assert(currentSession().run.parties.P01.pendingSkillStoneRewards==0)")

    def test_failed_checkpoint_or_commit_cannot_publish_or_remember_uncommitted_loot(self):
        for failure in ("checkpointOk", "save_ok"):
            with self.subTest(failure=failure):
                self.setUp()
                before = self.lua.globals().pending.PayloadJson
                self.lua.globals()[failure] = False
                result, payload = self.call(action="retry")
                self.assertFalse(result.ok)
                self.assertEqual({}, payload)
                self.assertEqual(before, self.lua.globals().pending.PayloadJson)
                self.lua.globals()[failure] = True
                self.lua.execute("pending._T={}")
                _, restored = self.call("AUTO_LOAD", "reload", 0)
                self.assertEqual(0, self.bag(restored)["totalItems"])
                result, paid = self.call(action="retry")
                self.assertTrue(result.ok, result.code)
                self.assertEqual(5, self.bag(paid)["totalItems"])

    def test_final_auto_items_equal_manual_retention_and_never_regenerate_lost_items(self):
        self.call()
        self.lua.execute("""
            local run=currentSession().run
            local party=run.parties.P01
            assert(#(party.recoveredItems.rows or {})==2,'loot not materialized')
            -- A prior plunder/discard changed the carried quantities, not the historical kill count.
            party.recoveredItems.rows[1].quantity=0
            party.recoveredItems.rows[2].quantity=4
            local finalCarry=_ManualProgressionCargoSupportLogic:MaterializeAllAutomaticRewards(run)
            assert(finalCarry.ok and run.carriedRewardsMaterializedVersion==1)
            local manual=rewardEnvelope(run)
            local auto={runId=run.runId,seed=run.seed,dungeonId=run.dungeonId,
                dungeonGrade=run.dungeonGrade,autoSimulation={run=run}}
            for _,retained in ipairs({10000,5000,0}) do
                local expected=_SettlementRewardSupportLogic:SupportBuildProgressionDropItems(manual,party,retained)
                local actual=_SettlementRewardSupportLogic:SupportBuildProgressionDropItems(auto,party,retained)
                assert(_HttpService:JSONEncode(expected)==_HttpService:JSONEncode(actual),
                    'automatic settlement rerolled rewards instead of retaining its bag')
            end
        """)

    def test_legacy_load_materializes_existing_earned_loot_once_without_simulation(self):
        self.lua.execute("""
            session.run.liveCarriedRewardsVersion=nil
            session.run.carriedRewardsMaterializedVersion=nil
            completedOutcome(session.run,'COMBAT')
            completedOutcome(session.run,'EVENT')
            publishFixture()
        """)
        result, first = self.call("AUTO_LOAD", "load-old", 0)
        self.assertTrue(result.ok, result.code)
        self.assertEqual(7, self.bag(first)["totalItems"])
        before = self.lua.globals().pending.PayloadJson
        self.lua.execute("pending._T={}")
        _, again = self.call("AUTO_LOAD", "load-again", 0)
        self.assertEqual(self.bag(first), self.bag(again))
        self.assertEqual(before, self.lua.globals().pending.PayloadJson)
        self.assertEqual(0, self.lua.globals().simulateCalls)

    def test_takeover_keeps_the_already_observed_bag(self):
        _, before = self.call()
        result, after = self.call("AUTO_TAKEOVER", "takeover")
        self.assertTrue(result.ok, result.code)
        self.assertEqual(self.bag(before), self.bag(after))
        self.assertEqual(5, self.bag(after)["totalItems"])

    def test_legacy_recovery_save_failure_preserves_old_checkpoint_and_version(self):
        self.lua.execute("""
            session.run.liveCarriedRewardsVersion=nil
            session.run.carriedRewardsMaterializedVersion=nil
            completedOutcome(session.run,'COMBAT')
            publishFixture()
            save_ok=false
        """)
        before = self.lua.globals().pending.PayloadJson
        result, payload = self.call("AUTO_LOAD", "recover", 0)
        self.assertFalse(result.ok)
        self.assertEqual(1, result.version)
        self.assertEqual({}, payload)
        self.assertEqual(before, self.lua.globals().pending.PayloadJson)
        self.lua.execute("save_ok=true; pending._T={}")
        result, payload = self.call("AUTO_LOAD", "recover", 0)
        self.assertTrue(result.ok, result.code)
        self.assertEqual(5, self.bag(payload)["totalItems"])

    def test_direct_claim_recovers_finished_old_bag_and_preserves_the_actual_outcome(self):
        self.lua.execute("""
            session.run.liveCarriedRewardsVersion=nil
            session.run.carriedRewardsMaterializedVersion=nil
            completedOutcome(session.run,'COMBAT')
            session.finished=true
            session.run.parties.P01.state='FINISHED_EXIT'
            session.run.matchSummary={userRivalCount=0,generatedRivalCount=1}
            session.run.decisionTrace={}
            session.summary.playerMoveCount=1;session.summary.rivalMoveCount=0
            session.summary.combatCount=1;session.summary.encounterCount=0
            publishFixture()
            _AutoSnapshotRetentionLogic={LoadArchive=function()
                return {combatants={},rivalRoster={}}
            end}
            _DungeonResultReportLogic={Build=function() return {schemaVersion=1} end}
            _ManualExplorationRunDomainLogic={BuildSignature=function() return 'fixture-signature' end}
            local job=currentJob()
            job.dispatchStorageKey='frozen-dispatch'
            local prepared=_ExplorationSettlementApplicationLogic:SupportSimulateAutoSettleJob(owner,job,1,0)
            assert(prepared.ok,'direct claim preparation failed')
            assert(prepared.run.winner=='PARTY','auto settlement lost its successful outcome')
            local party=prepared.run.autoSimulation.run.parties.P01
            assert(#(party.recoveredItems.rows or {})==2,'direct claim omitted legacy carried rewards')
            assert(prepared.run.autoSimulation.run.liveCarriedRewardsVersion==1)
            assert(simulateCalls==0,'direct claim replayed finished combat')
        """)

    def test_combat_drop_cues_describe_items_already_present_in_the_actual_bag(self):
        self.lua.execute("""
            -- A completed headless battle is the port; source recording, auto resolution,
            -- materialization and per-death drop attachment below are all authored methods.
            _ExplorationRunVersionLogic={BuildMonsterBattleKeyV1=function(_,run,party,pending)return pending.battleKey end}
            _ExplorationCombatDefeatDomainLogic={GetProcessedCombatDefeat=function()return nil end}
            _AutoExplorationPartyIdentityLogic={ParsePartyNumber=function()return 1 end,
                ShouldCaptureAutoBattleReplay=function()return true end}
            _DungeonCombatCatalogLogic={BuildDungeonCombatEncounter=function()return {monsters={}} end}
            _DungeonExplorationRulesLogic.ApplyRunBossTierForGrade=function(_,encounter)return encounter end
            _DungeonExplorationRulesLogic.ApplyThemeAction=function()return {ok=true} end
            _ManualRewardSummaryDomainLogic.CaptureParty=function(_,party)return copy(party) end
            _ExplorationPartyHpDomainLogic.BuildCombatSnapshots=function()return {ok=true,snapshots={}} end
            _ExplorationPartyHpDomainLogic.ApplyBattleResult=function()return {ok=true} end
            _DimensionalInvasionDomainLogic={IsInvadingMonster=function()return false end}
            _ManaStoneGradeUpDropPolicyLogic={RollForDefeatedMonster=function()return nil end}
            _HeadlessCombatLogic.RunBattle=function()
                return {winner='PARTY',monsterDefeated=1,defeatedMonsterIds={'fixture-monster'},endTick=1,
                    cues={{type='SPAWN',team='MONSTER',monsterId='fixture-monster',unitId='M01'},
                          {type='DEATH',unitId='M01'}}}
            end
            _ManualExplorationNodeDomainLogic={ResolveNodeBattle=function(_,run,party)
                party.rewardEligibleMonsterKills=1
                party.recoveredResources.low_mana_stone=3
                return {ok=true}
            end}
            local run=session.run
            local party=run.parties.P01
            party.pendingNodeBattle={battleKey='combat:1',encounterKind='MONSTER',repeatRewardBp=10000}
            local stop=_AutoExplorationCombatLogic:ResolveAutoMonsterBattle(run,party,job.dungeonId,{combatCount=0})
            assert(stop=='NONE',stop)
            local bag=_PlayerRunStateClientProjectionSupportLogic:ProjectClientCargo(party)
            assert(bag.totalItems==5,'automatic combat did not carry its own drops')
            local drops=run.autoBattleReplays[1].replay.cues[2].drops or {}
            local equipment,stones,resources=0,0,0
            for _,row in ipairs(drops) do
                if row.kind=='EQUIPMENT' then equipment=equipment+row.quantity end
                if row.kind=='SKILL_STONE' then stones=stones+row.quantity end
                if row.resourceId=='low_mana_stone' then resources=resources+row.quantity end
            end
            assert(equipment==1 and stones==1 and resources==3,'death-cue drops diverged from the bag')
        """)

    def test_terminal_clock_step_keeps_new_boss_cargo_without_an_acting_party(self):
        self.lua.execute("""
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function(_,run)
                run.environment.bossDefeated=true
                run.parties.P01.bossContributionBp=10000
                run.parties.P01.state='FINISHED_EXIT'
                return {ok=true,shouldContinue=false}
            end
        """)
        result, payload = self.call(action="last-clock")
        self.assertTrue(result.ok, result.code)
        self.assertEqual(1, self.bag(payload)["totalItems"])
        self.assertEqual("EQUIPMENT", self.bag(payload)["rows"][0]["kind"])
        self.assertEqual("CLAIMABLE", self.lua.globals().currentJob().state)


if __name__ == "__main__":
    unittest.main(verbosity=2)
