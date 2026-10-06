"""An ambush belongs to its actual attacking squad, including shared championship rounds."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build
from tools.msw.mlua_test_harness import create_harness


class RivalAmbushCombatProducerRegression(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.reference = [self.h.snapshot(base_build("physical", 20)) for _ in range(3)]
        for index, snapshot in enumerate(self.reference):
            snapshot["characterId"] = "player:" + str(index)
        self.rival = self.h.plain(self.h.call(
            "RivalSquadGenerationLogic", "BuildSquad", self.reference, 3620, 77, "rival:ambush"))

    def tearDown(self):
        self.h.verify()

    def build_run(self, championship):
        built = self.h.call("ManualExplorationRunDomainLogic", "SupportBuildRunParties",
                            77, self.reference, [self.rival], ["N1", "N2"], 2)
        self.assertTrue(built.ok)
        version = self.h.lua.globals()._ExplorationRunVersionLogic
        run = self.h.call("ManualExplorationRunDomainLogic", "BuildInitialRunState", dict(
            seed=77, partyCount=2, built=built.built, graphSchemaVersion=version.GraphSchemaVersion,
            runRuleVersion=version.RunRuleVersion, runRulesVersion=version.RunRulesVersion,
            graph=dict(graphId="fixture", nodeOrder=["N1", "N2"],
                       adjacency=dict(N1=["N2"], N2=["N1"]),
                       edgeOrder=[dict(edgeId="edge", fromNodeId="N1", toNodeId="N2", cost=1)]),
            environment=dict(closedEdges={})))
        run.runId = "fixture:rival:ambush"
        run.dungeonTheme = "FOREST"
        run.championshipSharedRound = championship
        return run

    def test_ambush_marks_only_attacker_in_ordinary_and_championship_rounds(self):
        for championship in (False, True):
            for attacker_id in ("P01", "P02"):
                with self.subTest(championship=championship, attacker=attacker_id):
                    run = self.build_run(championship)
                    defender_id = "P02" if attacker_id == "P01" else "P01"
                    started = self.h.call("ManualExplorationEncounterDomainLogic", "StartRivalBattle",
                                          run, run.parties[attacker_id], run.parties[defender_id], True)
                    self.assertTrue(started.ok)
                    pending = run.pendingRivalBattle
                    rival_attacked = pending.rivalPartyId == attacker_id
                    self.assertEqual(bool(pending.ambushCombatByPartySide), not rival_attacked)
                    self.assertEqual(all(snapshot.ambushCombat is True for snapshot in pending.defenderSnapshots.values()),
                                     rival_attacked)
                    self.assertEqual(all((snapshot.rivalAmbushBonusBp or 0) > 0
                                         for snapshot in pending.defenderSnapshots.values()), rival_attacked)
                    self.assertEqual((run.parties[attacker_id].ambushBonusBp or 0) > 0,
                                     not rival_attacked)
                    encounter = self.h.call("ManualExplorationEncounterDomainLogic",
                                            "BuildRivalCombatEncounter", pending.defenderSnapshots)
                    self.assertEqual(all(snapshot.ambushCombat is True
                                         for snapshot in encounter.rivalCombatants.values()), rival_attacked)

    def test_nonambush_never_marks_either_side(self):
        run = self.build_run(True)
        started = self.h.call("ManualExplorationEncounterDomainLogic", "StartRivalBattle",
                              run, run.parties.P01, run.parties.P02, False)
        self.assertTrue(started.ok)
        pending = run.pendingRivalBattle
        self.assertFalse(pending.ambushCombatByPartySide)
        self.assertTrue(all(snapshot.ambushCombat is not True for snapshot in pending.defenderSnapshots.values()))
        self.assertEqual(run.parties.P01.ambushBonusBp or 0, 0)

    def test_manual_result_consumes_ambush_once_after_a_retry(self):
        run = self.build_run(False)
        started = self.h.call("ManualExplorationEncounterDomainLogic", "StartRivalBattle",
                              run, run.parties.P01, run.parties.P02, True)
        self.assertTrue(started.ok)
        self.assert_manual_bonus_consumed_once_after_retry(run)

    def test_full_rest_bonus_is_preserved_on_failure_and_consumed_by_rival_battle(self):
        run = self.build_run(False)
        rested = self.h.call("ManualExplorationPartyDomainLogic", "ApplyRest",
                             run, run.parties.P01, "FULL")
        self.assertTrue(rested.ok)
        started = self.h.call("ManualExplorationEncounterDomainLogic", "StartRivalBattle",
                              run, run.parties.P01, run.parties.P02, False)
        self.assertTrue(started.ok)
        self.assertFalse(run.pendingRivalBattle.ambushCombatByPartySide)
        self.assert_manual_bonus_consumed_once_after_retry(run)

    def assert_manual_bonus_consumed_once_after_retry(self, run):
        armed_bonus = run.parties.P01.ambushBonusBp or 0
        self.assertGreater(armed_bonus, 0)
        base_modifiers = self.h.plain(run.parties.P01.snapshots[1].modifiers)
        base_first_strike = (base_modifiers or {}).get("firstStrikeDamageBp", 0)
        self.h.load("PlayerRunStateSupportLogic")
        self.h.lua.globals().fixtureRun = run
        # Keep production snapshot/HP/transaction logic; isolate plunder, theme, and arrival side effects.
        self.h.lua.execute("""
            local policy = _ManualExplorationRivalPlunderPolicyLogic
            policy.EnsureRivalPlunderPolicy = function() return {ok=true} end
            policy.EnsureRivalPlunderBattleKey = function() return {ok=true,battleKey='fixture:rival'} end
            policy.GetRivalPlunderOutcome = function() return nil end
            policy.BuildRivalPlunderPlan = function() return {ok=true,plan={schemaVersion=1,
                supplyAmount=0,itemUnits=0,progressionItemUnits=0}} end
            _ExplorationCombatDefeatDomainLogic.GetProcessedCombatDefeat = function() return nil end
            _ExplorationCombatDefeatDomainLogic.ApplyRegularCombatDefeat = function() return {ok=true} end
            _DungeonExplorationRulesLogic.ApplyThemeAction = function() return {} end
            _ExplorationResourceDeltaDomainLogic.ApplyThemeActionResult = function() return {ok=true} end
            _ManualRewardSummaryDomainLogic.EnsureRecoveredResources = function(_, party)
                party.recoveredResources = {schemaVersion=2}
            end
            _ManualRewardSummaryDomainLogic.CaptureParty = function() return {} end
            _ManualRewardSummaryDomainLogic.TryBuildPlunderCandidate = function()
                return {ok=true,candidate=nil}
            end
            _ManualExplorationActivityDomainLogic.ApplyRivalPlunderPlan = function()
                return {ok=true,summary={supplyAmount=0,itemUnits=0}}
            end
            _ManualExplorationPartyDomainLogic.FreezeActionGauge = function() end
            _ManualExplorationNodeDomainLogic.HandlePlayerArrivalNode = function() return 'NONE' end
            fixtureData = {run={manual=fixtureRun,runId=fixtureRun.runId,
                state='ACTIVE_WAITING_INPUT',dungeonTheme='FOREST'}}
            fixtureApplied = {stopReason='RIVAL_REPLAY'}
            local party = fixtureRun.parties.P01
            fixtureReplay = {winner='PARTY',partyStates={},rivalStates={}}
            for _, snapshot in ipairs(party.snapshots) do
                table.insert(fixtureReplay.partyStates, {characterId=snapshot.characterId,
                    hpBp=party.memberHpBp[snapshot.characterId]})
            end
            local rival = fixtureRun.parties.P02
            for _, snapshot in ipairs(rival.snapshots) do
                table.insert(fixtureReplay.rivalStates, {characterId=snapshot.characterId,
                    hpBp=rival.memberHpBp[snapshot.characterId]})
            end
            local hp = _ExplorationPartyHpDomainLogic
            local applyRival = hp.ApplyRivalBattleResult
            function applyFixtureRivalResult(injectFailure)
                if injectFailure then hp.ApplyRivalBattleResult = function()
                    return {ok=false,code='INJECTED_RIVAL_HP_FAILURE'} end end
                local result = _PlayerRunStateSupportLogic:SupportApplyRivalReplayOutcome(
                    fixtureData,fixtureApplied,fixtureData.run.manual.parties.P01,
                    fixtureReplay,100,{})
                hp.ApplyRivalBattleResult = applyRival
                return result
            end
        """)
        lua = self.h.lua
        before = lua.eval("_ExplorationPartyHpDomainLogic:BuildCombatSnapshots(fixtureRun.parties.P01,nil)")
        self.assertTrue(before.ok)
        self.assertEqual(before.snapshots[1].modifiers.firstStrikeDamageBp,
                         base_first_strike + armed_bonus)
        failed = lua.eval("applyFixtureRivalResult")(True)
        self.assertFalse(failed.ok)
        self.assertEqual(failed.code, "INJECTED_RIVAL_HP_FAILURE")
        self.assertTrue(lua.eval("fixtureData.run.manual == fixtureRun"))
        self.assertEqual(run.parties.P01.ambushBonusBp, armed_bonus)
        succeeded = lua.eval("applyFixtureRivalResult")(False)
        self.assertTrue(succeeded.ok)
        committed = lua.globals().fixtureData.run.manual
        self.assertIsNone(committed.pendingRivalBattle)
        self.assertEqual(committed.parties.P01.ambushBonusBp, 0)
        self.assertEqual(self.h.plain(committed.parties.P01.snapshots[1].modifiers), base_modifiers)
        next_battle = self.h.call("ExplorationPartyHpDomainLogic", "BuildCombatSnapshots",
                                  committed.parties.P01, None)
        self.assertTrue(next_battle.ok)
        self.assertEqual(next_battle.snapshots[1].modifiers.firstStrikeDamageBp, base_first_strike)


class ManualRivalReplayAmbushInputRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("PlayerRunStateSupportLogic", {"SupportHandleManualCombatReplay"})
        self.lua = self.h.lua
        self.lua.execute("""
            local support = _PlayerRunStateSupportLogic
            support.SupportBuildManualCombatEncounter = function() return {kind='RIVAL'} end
            _ManualExplorationRivalPlunderPolicyLogic = {
                EnsureRivalPlunderBattleKey = function() return {ok=true,battleKey='rival:test'} end
            }
            _ExplorationCombatDefeatDomainLogic = { GetProcessedCombatDefeat = function() return nil end }
            _ManualRewardSummaryDomainLogic = { CaptureParty = function() return {} end }
            capturedSnapshots = nil
            _HeadlessCombatLogic = { RunBattle = function(_, snapshots)
                capturedSnapshots = copy(snapshots)
                error('STOP_AFTER_BATTLE_INPUT')
            end }
            originalSnapshot = { characterId='C01', ambushCombat=false }
            runState = { BuildCurrentBattleSnapshots = function()
                return {ok=true,snapshots={copy(originalSnapshot)}}
            end }
            playerParty = {partyId='P01',nodeId='N1'}
            function captureManualRivalInput(attacker)
                local pending = {attackerPartyId=attacker and 'P01' or 'P02',
                    defenderPartyId=attacker and 'P02' or 'P01',rivalPartyId='P02',
                    ambushCombatByPartySide=attacker}
                local data = {version=1,run={runId='test',seed=77,manual={turn=1,
                    pendingRivalBattle=pending,preparedCombat={confirmed=true,cells={19}},playerPartyId='P01',parties={P01=playerParty}}}}
                local ok, err = pcall(function()
                    support:SupportHandleManualCombatReplay(data,runState,{stopReason='RIVAL_REPLAY'},
                        playerParty,nil,100,100,10000,{},'NODE',nil)
                end)
                assert(not ok and string.find(tostring(err),'STOP_AFTER_BATTLE_INPUT',1,true))
                return capturedSnapshots[1].ambushCombat, originalSnapshot.ambushCombat
            end
        """)

    def test_only_attacking_party_snapshot_is_marked_and_source_is_unchanged(self):
        attack, original = self.lua.eval("captureManualRivalInput")(True)
        self.assertTrue(attack)
        self.assertFalse(original)
        defense, original = self.lua.eval("captureManualRivalInput")(False)
        self.assertFalse(defense)
        self.assertFalse(original)


class AutoRivalReplayAmbushInputRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("AutoExplorationEncounterLogic",
                          {"ResolveAutoRivalReplaySides", "SupportResolveAutoRivalReplay"})
        self.lua = self.h.lua
        self.lua.execute("""
            _ManualExplorationRivalPlunderPolicyLogic = {
                EnsureRivalPlunderBattleKey = function() return {ok=true,battleKey='rival:auto'} end
            }
            _ExplorationCombatDefeatDomainLogic = { GetProcessedCombatDefeat = function() return nil end }
            _ExplorationRunVersionLogic = {
                IsAutoRivalSymmetryEnabled = function() return false end,
                IsRivalSymmetryEnabled = function() return false end
            }
            _AutoExplorationPartyIdentityLogic = {
                TreatAsPlayerParty = function() return true end,
                IsChampionshipSharedRound = function() return false end,
                ParsePartyNumber = function() return 1 end
            }
            _AutoExplorationPolicyCatalogLogic = { GetInteger = function() return 1 end }
            _ManualExplorationEncounterDomainLogic = {
                BuildRivalCombatEncounter = function() return {kind='RIVAL'} end
            }
            _AsyncSnapshotLogic = { CopyValue = function(_, value) return copy(value) end }
            originalAutoSnapshot = {characterId='C01',ambushCombat=false}
            buildCalls, battleCalls = 0, 0
            _AutoExplorationCombatLogic = { BuildContinuousCombatSnapshots = function()
                buildCalls = buildCalls + 1
                return {ok=true,snapshots={copy(originalAutoSnapshot)}}
            end }
            capturedAutoSnapshots = nil
            _HeadlessCombatLogic = { RunBattle = function(_, snapshots)
                battleCalls = battleCalls + 1
                capturedAutoSnapshots = copy(snapshots)
                error('STOP_AFTER_AUTO_BATTLE_INPUT')
            end }
            _ManualProgressionCargoSupportLogic = {
                MaterializeAutomaticRewards = function() return {ok=false,code='STOP'} end
            }
            function captureAutoRivalInput(attacker, reuse)
                local pending = {attackerPartyId=attacker and 'P01' or 'P02',
                    defenderPartyId=attacker and 'P02' or 'P01',rivalPartyId='P02',
                    defenderSnapshots={{characterId='R01'}},ambushCombatByPartySide=attacker}
                if reuse then pending.resolution={battle={winner='PARTY',resolutionMode='HEADLESS_FULL'}} end
                local run = {seed=77,turn=1,dungeonTheme='FOREST',playerPartyId='P01',
                    parties={P01={partyId='P01'},P02={partyId='P02'}},pendingRivalBattle=pending}
                local ok, value = pcall(function()
                    return _AutoExplorationEncounterLogic:SupportResolveAutoRivalReplay(
                        run,run.parties.P01,run.parties.P02)
                end)
                if reuse then
                    assert(ok and value.code=='RIVAL_CARGO_STOP_FAILED')
                else
                    assert(not ok and string.find(tostring(value),'STOP_AFTER_AUTO_BATTLE_INPUT',1,true))
                end
                return capturedAutoSnapshots ~= nil and capturedAutoSnapshots[1].ambushCombat or false,
                    originalAutoSnapshot.ambushCombat, buildCalls, battleCalls
            end
        """)

    def test_auto_party_snapshot_only_marks_its_own_ambush(self):
        attack, original, _, _ = self.lua.eval("captureAutoRivalInput")(True, False)
        self.assertTrue(attack)
        self.assertFalse(original)
        defense, original, _, _ = self.lua.eval("captureAutoRivalInput")(False, False)
        self.assertFalse(defense)
        self.assertFalse(original)

    def test_saved_resolution_reuses_battle_without_rebuilding_input(self):
        _, original, builds, battles = self.lua.eval("captureAutoRivalInput")(True, True)
        self.assertFalse(original)
        self.assertEqual((builds, battles), (0, 0))


if __name__ == "__main__":
    unittest.main()
