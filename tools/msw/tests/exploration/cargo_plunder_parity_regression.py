"""Carried progression loot is materialized before the real rival-plunder plan applies.

The tests use the authored progression materializer, rival plan builder and transfer
implementation. Combat outcome/HP/defeat persistence are narrow ports so the fixture
can focus on cargo ownership, transaction rollback and legacy checkpoint recovery.
"""
import json
import unittest

import live_auto_bag_rewards_regression as live


class CargoVocabularyOwnershipRegression(unittest.TestCase):
    def test_bag_and_summary_share_detached_order_without_reverse_summary_dependency(self):
        from mlua_test_harness import create_harness, ROOT
        h = create_harness()
        h.load_class('ManualProgressionCargoSupportLogic', {
            'GetOrderedResourceIds', 'BuildOrderedBagRows', 'BuildRecoveredItemKey', 'FilterEmergencyBag'})
        h.load_class('ManualRewardSummaryDomainLogic', {'GetOrderedResourceIds'})
        h.lua.execute('''
            _TreasureChestDomainLogic={HasKey=function() return false end}
            _AsyncSnapshotLogic={CopyValue=function(_,value) return copy(value) end}
            local cargo=_ManualProgressionCargoSupportLogic
            local summary=_ManualRewardSummaryDomainLogic
            local expected={'low_mana_stone','mid_mana_stone','high_mana_stone','low_ore',
                'high_ore','rare_resource','dimension_crystal_fragment','dimension_crystal'}
            local party={recoveredResources={schemaVersion=2},recoveredItems={schemaVersion=1}}
            for i,id in ipairs(expected) do party.recoveredResources[id]=i end
            local ordered=summary:GetOrderedResourceIds()
            for i,id in ipairs(expected) do assert(ordered[i]==id) end
            assert(#ordered==8)
            ordered[1]='caller-only'
            assert(cargo:GetOrderedResourceIds()[1]==expected[1])
            assert(summary:GetOrderedResourceIds()[1]==expected[1])
            _ManualRewardSummaryDomainLogic=nil
            local rows=cargo:BuildOrderedBagRows(party)
            for i,id in ipairs(expected) do
                assert(rows[i].resourceId==id and rows[i].quantity==i and rows[i].escapeRank==i)
            end
            party.cargoOrder={'R:dimension_crystal','R:low_mana_stone'}
            local reordered=cargo:BuildOrderedBagRows(party)
            assert(reordered[1].resourceId=='dimension_crystal' and reordered[2].resourceId=='low_mana_stone')
            local filtered=cargo:FilterEmergencyBag(party,{['R:dimension_crystal']=true})
            for i,id in ipairs(expected) do
                assert(filtered.recoveredResources[id]==(id=='dimension_crystal' and i or 0))
                assert(party.recoveredResources[id]==i)
            end
        ''')
        source = (ROOT / 'RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua').read_text(encoding='utf-8')
        self.assertNotIn('_ManualRewardSummaryDomainLogic', source)


class CargoPlunderParityRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        live.LiveAutoBagRewardsRegression.setUpClass()
        cls.h = live.LiveAutoBagRewardsRegression.h
        cls.lua = cls.h.lua
        cls.h.load_class("ManualExplorationRivalPlunderPolicyLogic")
        cls.h.load_class("ManualExplorationActivityDomainLogic", {"ApplyRivalPlunderPlan"})
        cls.h.load_class("ManualExplorationActivitySupportLogic", {"ValidateRivalPlunderTransfer"})
        cls.h.load_class("ExplorationResourceDeltaDomainLogic", {"SetSupply"})
        cls.h.load_class("DeterministicRandomLogic", {"Djb2HashFromSeedV1", "HashV1", "WeightedIndexV1"})
        cls.h.load_class("AutoExplorationPartyIdentityLogic", {"IsChampionshipSharedRound", "TreatAsPlayerParty", "ParsePartyNumber"})
        cls.h.load_class("AutoExplorationEncounterLogic", {
            "ReplaceTableContents", "ResolveAutoRivalReplaySides", "SupportResolveAutoRivalReplay",
            "SupportApplyAutoRivalPlunder", "SupportApplyAutoRivalBattleOutcome",
        })
        cls.h.load_class("ManualExplorationEncounterDomainLogic", {"ResolveNpcSquadCollision"})
        cls.h.load_class("ManualExplorationSimulationDomainLogic", {"SupportResolveNpcStopReason"})

    def setUp(self):
        fixture = live.LiveAutoBagRewardsRegression()
        fixture.setUp()
        self.lua.execute("""
            cargoMaterializeActual=_ManualProgressionCargoSupportLogic.MaterializeAutomaticRewards
            autoOutcomeActual=_AutoExplorationEncounterLogic.SupportApplyAutoRivalBattleOutcome
            _TreasureChestDomainLogic={HasKey=function()return false end,CanReceiveKey=function()return false end}
            _ManualRewardSummaryDomainLogic.EnsureRecoveredResources=function(self,party)
                party.recoveredResources=party.recoveredResources or {schemaVersion=2,low_mana_stone=0}
                party.recoveredResources.low_mana_stone=party.recoveredResources.low_mana_stone or 0
                return party.recoveredResources
            end
            _ManualRewardSummaryDomainLogic.CreateRecoveredResources=function()
                return {schemaVersion=2,low_mana_stone=0}
            end
            _ExplorationCombatDefeatDomainLogic={GetProcessedCombatDefeat=function()return nil end}
            _ExplorationRunVersionLogic={IsAutoRivalSymmetryEnabled=function()return true end,
                IsRivalSymmetryEnabled=function()return true end}
            _ExplorationResourceDeltaDomainLogic.SetSupply=function(_,party,value) party.supply=value end
            _DungeonContentRepositoryLogic.GetMonsterDropEntries=function()
                return {
                    {entryId='stone',itemKind='SKILL_STONE',itemTemplateId='skill_stone.fixture-heal',
                        chanceBp=10000,minQuantity=1,maxQuantity=1,minGradeOrder=1},
                    {entryId='material',itemKind='MATERIAL',itemTemplateId='MAT_FOREST_ESSENCE',
                        chanceBp=10000,minQuantity=1,maxQuantity=1,minGradeOrder=1},
                }
            end
            _GrowthItemCatalogLogic.ItemName=function(_,catalog,itemId) return itemId end
            cargoRewardRollCalls=0
            _SettlementRewardPolicyLogic.StableRewardRoll=function(_,run,salt,maximum)
                assert(run.runId=='cargo-plunder' and run.seed==17,
                    'carried roll identity diverged from persisted run identity: expected=cargo-plunder/17 actual='
                        .. tostring(run.runId) .. '/' .. tostring(run.seed))
                cargoRewardRollCalls=cargoRewardRollCalls+1
                return 0
            end
            _AutoExplorationTraceLogic.AppendAutoTrace=function()end
            _ExplorationPartyHpDomainLogic.ApplyPartyHpDeltaBp=function()return {ok=true,code='OK'} end

            function buildTwoPartyCargoRun()
                local run=copy(session.run)
                run.runId='cargo-plunder';run.seed=17;run.turn=4;run.elapsedTicks=80
                run.carriedItemRuleVersion='manual-carried-items-v1'
                run.liveCarriedRewardsVersion=1
                run.environment={bossDefeated=false,hiddenBossDefeated=false,cooperationTrace={}}
                run.rivalPlunderPolicy={schemaVersion=2,algorithm='manual-rival-plunder-v2',
                    bpFull=10000,supplyBp=0,itemBp=10000}
                run.rivalPlunderAppliedKeys={schemaVersion=2}
                local a=run.parties.P01
                a.partyId='P01';a.state='ACTIVE';a.nodeId='N1';a.lastNodeId='N0';a.commandIndex=4
                a.supply=10;a.maxSupply=100;a.resourceScore=0;a.recoveredResources={schemaVersion=2,low_mana_stone=0}
                a.recoveredItems=_ManualProgressionCargoSupportLogic:CreateRecoveredItems()
                a.rewardEligibleMonsterKills=0;a.monsterDropSources={};a.pendingSkillStoneRewards=0
                a.pendingEquipmentRewardRolls=0;a.allianceId='';a.snapshots={}
                local b=copy(a);b.partyId='P02';b.commandIndex=5
                run.parties={P01=a,P02=b};run.partyOrder={'P01','P02'};run.playerPartyId='P01'
                return run
            end
            function earnCombatCargo(run,party,battleKey)
                party.rewardEligibleMonsterKills=(party.rewardEligibleMonsterKills or 0)+1
                party.monsterDropSources=party.monsterDropSources or {}
                table.insert(party.monsterDropSources,{monsterId='fixture-monster',encounterKind='MONSTER',
                    battleKey=battleKey,sourceIndex=#party.monsterDropSources+1,rewardBp=10000})
            end
            function itemTotal(party)
                local total=0
                for _,row in ipairs(type(party.recoveredItems)=='table' and (party.recoveredItems.rows or {}) or {}) do
                    total=total+(row.quantity or 0)
                end
                return total
            end
            function prepareResolvedRival(run)
                run.pendingRivalBattle={attackerPartyId='P01',defenderPartyId='P02',rivalPartyId='P02',
                    battleKey='rival:actual',defenderSnapshots={},resolution={battle={winner='PARTY',endTick=1,
                        resolutionMode='NPC_PROXY',partyDamageDealt=0,partyDamageTaken=0}}}
            end
        """)

    def tearDown(self):
        self.lua.execute("""
            _ManualProgressionCargoSupportLogic.MaterializeAutomaticRewards=cargoMaterializeActual
            _AutoExplorationEncounterLogic.SupportApplyAutoRivalBattleOutcome=autoOutcomeActual
        """)

    def test_actual_plan_transfers_earned_bag_and_receipts_prevent_reroll_after_loss(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun();local a,b=run.parties.P01,run.parties.P02
            earnCombatCargo(run,a,'monster:a');earnCombatCargo(run,b,'monster:b')
            assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run,a).ok)
            assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run,b).ok)
            local before=itemTotal(a)+itemTotal(b);assert(before==6,before)
            local planned=_ManualExplorationRivalPlunderPolicyLogic:BuildRivalPlunderPlan(run,a,b,'rival:direct')
            assert(planned.ok and planned.plan.progressionItemUnits==3)
            local applied=_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,a,b,planned.plan)
            assert(applied.ok and applied.summary.progressionItemUnits==3)
            assert(itemTotal(a)==6 and itemTotal(b)==0 and itemTotal(a)+itemTotal(b)==before)
            assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run,b).ok)
            assert(itemTotal(b)==0,'lost cargo regenerated from historical kills')
        """)

    def test_auto_rival_transaction_materializes_both_sides_before_actual_plunder(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun();earnCombatCargo(run,run.parties.P01,'monster:a')
            earnCombatCargo(run,run.parties.P02,'monster:b');prepareResolvedRival(run)
            _AutoExplorationEncounterLogic.SupportApplyAutoRivalBattleOutcome=function()
                return {ok=true,code='OK',stopReason='NONE'}
            end
            local resolved=_AutoExplorationEncounterLogic:SupportResolveAutoRivalReplay(
                run,run.parties.P01,run.parties.P02)
            assert(resolved.ok,resolved.code)
            assert(itemTotal(run.parties.P01)==6 and itemTotal(run.parties.P02)==0)
            local outcome=run.rivalPlunderAppliedKeys['rival:actual']
            assert(outcome and outcome.plan and outcome.plan.progressionItemUnits==3)
            assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run,run.parties.P02).ok)
            assert(itemTotal(run.parties.P02)==0,'auto replay rerolled a stolen item')
        """)

    def test_auto_rival_materialization_failure_rolls_back_first_party_changes(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun();earnCombatCargo(run,run.parties.P01,'monster:a')
            earnCombatCargo(run,run.parties.P02,'monster:b');prepareResolvedRival(run)
            local actual=cargoMaterializeActual
            _ManualProgressionCargoSupportLogic.MaterializeAutomaticRewards=function(self,target,party)
                if party.partyId=='P02' then return {ok=false,code='FIXTURE_REJECT'} end
                return actual(self,target,party)
            end
            local resolved=_AutoExplorationEncounterLogic:SupportResolveAutoRivalReplay(
                run,run.parties.P01,run.parties.P02)
            assert(not resolved.ok and resolved.code=='RIVAL_CARGO_FIXTURE_REJECT_FAILED')
            assert(itemTotal(run.parties.P01)==0 and itemTotal(run.parties.P02)==0,
                'failed replay published a partially materialized bag')
            assert(run.pendingRivalBattle~=nil and run.rivalPlunderAppliedKeys['rival:actual']==nil)
        """)

    def test_manual_npc_collision_uses_materialized_items_and_actual_plunder_plan(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun();run.playerPartyId='PLAYER';run.runRuleVersion='symmetry'
            earnCombatCargo(run,run.parties.P01,'monster:a');earnCombatCargo(run,run.parties.P02,'monster:b')
            _ExplorationRunQueryLogic.FindOtherPartyAtNode=function(_,target,entrant)return target.parties.P02 end
            _ExplorationRunQueryLogic.PartyPower=function(_,party)return party.partyId=='P01' and 1000 or 1 end
            _DungeonExplorationRulesLogic.HashDeterministic=function()return 9999 end
            _ExplorationRunVersionLogic.IsRivalSymmetryEnabled=function()return true end
            local baseGet=_ExplorationRuleCatalogLogic.GetInteger
            _ExplorationRuleCatalogLogic.GetInteger=function(self,key)
                local values={MANUAL_BP_FULL=10000,MANUAL_NPC_COOPERATION_BASE_BP=0,
                    MANUAL_NPC_NEUTRAL_SPLIT_DIVISOR=2,MANUAL_NPC_SCORE_ROLL_RANGE=100,
                    MANUAL_NPC_COLLISION_WIN_RESOURCE=0}
                if values[key]~=nil then return values[key] end
                return baseGet(self,key)
            end
            _ExplorationCombatDefeatDomainLogic.ApplyRegularCombatDefeat=function(_,target,loser)
                loser.state='ROUTED';return {ok=true,code='OK',stopReason='NONE'}
            end
            _ManualExplorationPartyDomainLogic.FreezeActionGauge=function()end
            local result=_ManualExplorationEncounterDomainLogic:ResolveNpcSquadCollision(run,run.parties.P01)
            assert(result.ok,result.code)
            assert(itemTotal(run.parties.P01)==6 and itemTotal(run.parties.P02)==0)
            local found=false
            for key,outcome in pairs(run.rivalPlunderAppliedKeys) do
                if key~='schemaVersion' and type(outcome)=='table' then
                    found=outcome.plan~=nil and outcome.plan.progressionItemUnits==3
                end
            end
            assert(found,'manual NPC collision skipped the authored plunder ledger')
        """)

    def test_legacy_recovery_preserves_receipted_loss_and_rejects_missing_evidence(self):
        before, recovered, reloaded, rejected_before, rejected_after = self.lua.execute("""
            function legacyPlunderedRun()
                local run=buildTwoPartyCargoRun();local a,b=run.parties.P01,run.parties.P02
                earnCombatCargo(run,a,'monster:a');earnCombatCargo(run,b,'monster:b')
                assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run,a).ok)
                assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run,b).ok)
                local planned=_ManualExplorationRivalPlunderPolicyLogic:BuildRivalPlunderPlan(run,a,b,'rival:legacy')
                assert(planned.ok);assert(_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,a,b,planned.plan).ok)
                run.liveCarriedRewardsVersion=nil
                run.carriedRewardsMaterializedVersion=nil
                return run
            end
            local safe=legacyPlunderedRun()
            local before=_HttpService:JSONEncode(safe)
            local rollsBefore=cargoRewardRollCalls
            -- A real checkpoint's run identity is the enclosing job identity, not a fresh test label.
            -- Initialize stamps this equality; legacy-safe/legacy-ambiguous are scenario labels, not job IDs.
            local safeJob={jobId=safe.runId,seed=safe.seed}
            local recovered=_LiveAutoExplorationApplicationLogic:MaterializeDeferredCargo({run=safe},safeJob)
            assert(recovered.ok and recovered.mutated and safe.liveCarriedRewardsVersion==1)
            assert(safe.carriedRewardsMaterializedVersion==1 and cargoRewardRollCalls>rollsBefore,
                'legacy recovery skipped the actual materializer behind an already-current marker')
            assert(itemTotal(safe.parties.P02)==0,'receipted historical loss was restored')
            local after=_HttpService:JSONEncode(safe)

            -- Execute actual save/load orchestration through the fixture's checkpoint transport port.
            -- Reconnect must keep the original identity, both bags and receipts, then skip repeat recovery.
            -- Reuse the complete live-session envelope: legacy cargo markers do not
            -- remove the scheduler counters created by CreateFrozenSession/Initialize.
            local savedSession=copy(session)
            savedSession.jobId=safeJob.jobId
            savedSession.run=_HttpService:JSONDecode(after)
            local saved=_LiveAutoExplorationApplicationLogic:SaveSession(owner,savedSession)
            assert(saved.ok,saved.code)
            safeJob.liveCheckpoint=saved.reference
            pending._T={}
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,safeJob)
            assert(loaded.ok,loaded.code)
            assert(loaded.value.steps==savedSession.steps
                and loaded.value.acknowledgedBattles==savedSession.acknowledgedBattles)
            for key,value in pairs(savedSession.summary) do
                assert(loaded.value.summary[key]==value,'session summary changed: '..key)
            end
            assert(loaded.value.summary~=savedSession.summary,'loaded summary aliases saved input')
            assert(loaded.value.jobId==safeJob.jobId and loaded.value.run.runId==safeJob.jobId
                and loaded.value.run.seed==safeJob.seed)
            local rollsAfter=cargoRewardRollCalls
            local again=_LiveAutoExplorationApplicationLogic:MaterializeDeferredCargo(loaded.value,safeJob)
            assert(again.ok and not again.mutated and cargoRewardRollCalls==rollsAfter,
                'completed checkpoint recovery rerolled its historical drops')

            local ambiguous=legacyPlunderedRun()
            ambiguous.parties.P02.recoveredItems.appliedDropKeys={schemaVersion=1}
            local rejectedBefore=_HttpService:JSONEncode(ambiguous)
            local rejected=_LiveAutoExplorationApplicationLogic:MaterializeDeferredCargo(
                {run=ambiguous},{jobId=ambiguous.runId,seed=ambiguous.seed})
            assert(not rejected.ok and rejected.code=='AUTO_CARGO_LEGACY_PLUNDER_AMBIGUOUS')
            assert(ambiguous.liveCarriedRewardsVersion==nil and itemTotal(ambiguous.parties.P02)==0)
            return before,after,_HttpService:JSONEncode(loaded.value.run),
                rejectedBefore,_HttpService:JSONEncode(ambiguous)
        """)
        # Compare decoded whole snapshots rather than JSON property order. The two migration flags
        # are the only permitted differences; a rejected recovery may not change anything at all.
        expected = json.loads(before)
        expected.update(liveCarriedRewardsVersion=1, carriedRewardsMaterializedVersion=1)
        self.assertEqual(expected, json.loads(recovered))
        self.assertEqual(expected, json.loads(reloaded))
        self.assertEqual(json.loads(rejected_before), json.loads(rejected_after))

    def test_old_live_v1_materials_are_recovered_before_bag_response_and_only_once(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun()
            run.carriedRewardsMaterializedVersion=nil
            earnCombatCargo(run,run.parties.P01,'old:material')
            assert(run.liveCarriedRewardsVersion==1 and run.carriedRewardsMaterializedVersion==nil)
            local recovered=_LiveAutoExplorationApplicationLogic:MaterializeDeferredCargo({run=run},{jobId=run.runId})
            assert(recovered.ok and recovered.mutated and run.carriedRewardsMaterializedVersion==1)
            local found=false
            for _,row in ipairs(run.parties.P01.recoveredItems.rows) do
                if row.kind=='MATERIAL' then found=row.quantity==1 end
            end
            assert(found,'old live marker falsely implied material drops were already carried')
            local before=itemTotal(run.parties.P01)
            local again=_LiveAutoExplorationApplicationLogic:MaterializeDeferredCargo({run=run},{jobId=run.runId})
            assert(again.ok and not again.mutated and itemTotal(run.parties.P01)==before)
        """)

    def test_manual_npc_minigame_uses_the_same_scoring_and_immediate_bag_as_auto(self):
        # Completed native minigame input is the port; both schedulers execute the same authored
        # ResolveAutoMiniGame/BuildMiniGameScore and actual carried-item materializer.
        self.lua.execute("""
            local npcRun=buildTwoPartyCargoRun();local autoRun=copy(npcRun)
            local npc=npcRun.parties.P02;local ai=autoRun.parties.P02
            npc.pendingActivity={kind='TREASURE_CHEST',activityToken='chest',miniGameKind='LOCK'}
            ai.pendingActivity=copy(npc.pendingActivity)
            local old=_ManualExplorationActivityDomainLogic.ResolveMiniGameActivity
            local arguments={}
            _ManualExplorationActivityDomainLogic.ResolveMiniGameActivity=function(_,run,party,argument)
                table.insert(arguments,argument)
                party.pendingSkillStoneRewards=1
                party.pendingActivity=nil
                return {ok=true,continueMiniGame=false}
            end
            local manualResult=_ManualExplorationSimulationDomainLogic:SupportResolveNpcStopReason(
                npcRun,npc,{stopReason='MINIGAME'})
            local autoStop=_AutoExplorationCombatLogic:ResolveAutoMiniGame(autoRun,ai,{miniGameCount=0})
            assert(_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(autoRun,ai).ok)
            _ManualExplorationActivityDomainLogic.ResolveMiniGameActivity=old
            assert(manualResult.ok and autoStop=='NONE' and #arguments==2 and arguments[1]==arguments[2])
            assert(itemTotal(npc)==1 and itemTotal(ai)==1 and npc.pendingSkillStoneRewards==0)
            assert(npc.recoveredItems.rows[1].templateId==ai.recoveredItems.rows[1].templateId)
        """)

    def test_manual_npc_event_failure_is_not_reported_as_success(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun();local npc=run.parties.P02
            local old=_ManualExplorationActivityDomainLogic.ResolveEventActivity
            _ManualExplorationActivityDomainLogic.ResolveEventActivity=function()
                return {ok=false,code='EVENT_REWARD_REJECTED'}
            end
            local result=_ManualExplorationSimulationDomainLogic:SupportResolveNpcStopReason(
                run,npc,{stopReason='EVENT_PRESENTATION'})
            _ManualExplorationActivityDomainLogic.ResolveEventActivity=old
            assert(not result.ok and result.code=='EVENT_REWARD_REJECTED' and itemTotal(npc)==0)
        """)

    def test_common_auto_monster_outcome_keeps_already_committed_npc_pushback(self):
        self.lua.execute("""
            local run=buildTwoPartyCargoRun();local npc=run.parties.P02
            local old=_ExplorationCombatDefeatDomainLogic.GetProcessedCombatDefeat
            _ExplorationCombatDefeatDomainLogic.GetProcessedCombatDefeat=function(_,target,key)
                assert(key=='npc:loss');return {stopReason='COMBAT_DEFEAT_PUSHBACK'}
            end
            local stop=_AutoExplorationCombatLogic:SupportResolveAutoMonsterOutcome(
                run,npc,{winner='MONSTER'},'NORMAL','npc:loss')
            _ExplorationCombatDefeatDomainLogic.GetProcessedCombatDefeat=old
            assert(stop=='COMBAT_DEFEAT_PUSHBACK' and npc.state=='ACTIVE',
                'shared auto outcome overwrote an already committed manual/NPC defeat')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
