import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exploration_journal_regression import footprint_harness

ROOT = Path(__file__).resolve().parents[4]

class TacticalActionAmbushRegression(unittest.TestCase):
    def setUp(self):
        self.h = footprint_harness()
        # Execute current HP/sensing dependencies while preserving the fixture's unrelated ports.
        old_resources = self.h.lua.globals()._ExplorationResourceDeltaDomainLogic
        resources = self.h.load_class('ExplorationResourceDeltaDomainLogic',
                                     {'BuildEventCombatStatuses', 'GetEventEffectBp'})
        for key, value in old_resources.items():
            if resources[key] is None:
                resources[key] = value
        self.h.classes.pop('RivalEncounterPolicyLogic', None)
        self.h.load_class('RivalEncounterPolicyLogic',
                          {'GetTuning', 'CanSenseAdjacentRival', 'GetKnownRivalNodeId', 'TraceIntelHasDirection',
                           # 497ed87bc: the encounter prompt also projects the real cooperation availability.
                           'CanCooperateWithParty'})
        old_query = self.h.lua.globals()._ExplorationRunQueryLogic
        # Arrival intel also walks the run graph for sense-based port detection.
        # 2026-10-25: the ambush bonus lives in GetRivalSense (comparisons against other expeditions only).
        sensing = ('GetBestSense', 'GetRivalSense', 'IsAmbushing', 'GetReconSense', 'GetRunNeighbors')
        real_query = self.h.load_class('ExplorationRunQueryLogic', set(sensing))
        for key, value in old_query.items():
            if key not in sensing:
                self.h.lua.globals()._ExplorationRunQueryLogic[key] = value
        # The footprint fixture now replaces the already-loaded class global with a port that stubs
        # GetBestSense (cb478401a/67c47e99a); load_class then returns the cached class without
        # reinstalling it, so install the authored sensing/graph methods on the active global explicitly.
        for key in sensing:
            self.h.lua.globals()._ExplorationRunQueryLogic[key] = real_query[key]
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv').open(encoding='utf-8-sig', newline='') as handle:
            rows = {row['ruleId']: int(row['value']) for row in csv.DictReader(handle)
                    if row['ruleId'].startswith('TACTICAL_AMBUSH_')}
        # Load the production tuning rows; the remaining unrelated ports isolate the action contract.
        self.h.lua.globals().tacticalCanonical = self.h.lua.table_from({
            key: rows[key] for key in ('TACTICAL_AMBUSH_HP_HEAL_BP', 'TACTICAL_AMBUSH_SENSE_FLAT')})
        self.h.lua.execute("""
            local tacticalIntegers = {
                MANUAL_BP_FULL = 10000,
                MANUAL_PERCENT_FULL = 100,
                MANUAL_WEEKLY_REST_HEALING_PERCENT = 70,
                TACTICAL_AMBUSH_HP_HEAL_BP = tacticalCanonical.TACTICAL_AMBUSH_HP_HEAL_BP,
                TACTICAL_AMBUSH_SENSE_FLAT = tacticalCanonical.TACTICAL_AMBUSH_SENSE_FLAT,
                MANUAL_WAIT_HEAL_BP = 2000,
                MANUAL_REST_NODE_WAIT_HEAL_BP = 3000,
                MANUAL_REST_NODE_SUPPLY_GAIN = 40,
                MANUAL_REST_NODE_TRACE_REDUCTION = 0
            }
            local priorGetInteger = _ExplorationRuleCatalogLogic.GetInteger
            _ExplorationRuleCatalogLogic.GetInteger = function(self, key)
                if tacticalIntegers[key] ~= nil then return tacticalIntegers[key] end
                if priorGetInteger ~= nil then return priorGetInteger(self, key) end
                error('missing tactical integer '..tostring(key))
            end
            _DungeonExplorationRulesLogic.ApplyPartyHpDeltaBp = function(self, party, deltaBp)
                return _ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp(party, deltaBp)
            end
            _DungeonExplorationRulesLogic.GetThemeRestHealingBp = function() return 3000 end
            _PersonalityPolicyLogic.BuildPartyAdjustedSnapshots = function(_, snapshots) return snapshots end
        """)

    def test_ambush_hp_recovery_and_sensing_without_combat_buffs(self):
        lua = self.h.lua
        lua.execute("""
            testParty = {
                partyId = "P01",
                nodeId = "N02",
                snapshots = {
                    { characterId = "C01", currentHpBp = 8000, modifiers = {} },
                    { characterId = "C02", currentHpBp = 9000, modifiers = {} }
                },
                memberHpBp = {
                    schemaVersion = 2,
                    C01 = 8000,
                    C02 = 9000
                }
            }
            testRun = {
                turn = 5,
                traces = {}
            }

            -- 1. ApplyAmbush
            ambushResult = _ManualExplorationPartyDomainLogic:ApplyAmbush(testRun, testParty)

            -- 2. BuildCombatSnapshots
            combatPrep = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(testParty, nil)
        """)

        # Check ambush result
        self.assertTrue(lua.globals().ambushResult.ok)
        self.assertIsNone(lua.globals().testParty.ambushBuff)
        self.assertEqual(lua.globals().testParty.ambushNodeId, 'N02')
        self.assertIsNone(lua.globals().testParty.defensePrepared)
        # HP recovered by 500 bp (5%)
        self.assertEqual(lua.globals().testParty.memberHpBp.C01, 8500)
        self.assertEqual(lua.globals().testParty.memberHpBp.C02, 9500)

        # Ambush supplies no outgoing damage or damage reduction.
        combat_prep = lua.globals().combatPrep
        self.assertTrue(combat_prep.ok)
        snapshots = combat_prep.snapshots
        self.assertIsNone(snapshots[1].modifiers.damageDoneBp)
        self.assertIsNone(snapshots[1].modifiers.damageReductionBp)
        self.assertIsNone(snapshots[2].modifiers.damageDoneBp)
        self.assertIsNone(snapshots[2].modifiers.damageReductionBp)

        # 3. Repeated ApplyAmbush (should not stack buffs)
        lua.execute("""
            ambushResult2 = _ManualExplorationPartyDomainLogic:ApplyAmbush(testRun, testParty)
            combatPrep2 = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(testParty, nil)
        """)
        snapshots2 = lua.globals().combatPrep2.snapshots
        self.assertIsNone(snapshots2[1].modifiers.damageDoneBp)
        self.assertIsNone(snapshots2[1].modifiers.damageReductionBp)
        self.assertEqual(lua.eval('_ExplorationRunQueryLogic:GetRivalSense(testParty)'), 10)

    def test_ambush_buff_cleared_on_relocation(self):
        lua = self.h.lua
        lua.execute("""
            party = {
                partyId = "P01",
                nodeId = "N02",
                ambushBuff = true,
                ambushNodeId = "N02",
                defensePrepared = true
            }
            run = {
                turn = 5,
                traces = {}
            }
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run, party, "N03", "N02")
        """)
        self.assertEqual(lua.globals().party.nodeId, "N03")
        self.assertIsNone(lua.globals().party.ambushBuff)
        self.assertIsNone(lua.globals().party.ambushNodeId)
        self.assertIsNone(lua.globals().party.defensePrepared)

    def test_ambush_hp_failure_is_atomic_and_exhaustion_reduces_healing(self):
        lua = self.h.lua
        lua.execute("""
            local realApply = _DungeonExplorationRulesLogic.ApplyPartyHpDeltaBp
            failedParty = {partyId='P01',nodeId='N02'}
            failedRun = {environment={}}
            _DungeonExplorationRulesLogic.ApplyPartyHpDeltaBp = function()
                return {ok=false,code='MEMBER_HP_PARTY_EMPTY'}
            end
            failedAmbush = _ManualExplorationPartyDomainLogic:ApplyAmbush(failedRun, failedParty)
            _DungeonExplorationRulesLogic.ApplyPartyHpDeltaBp = realApply

            exhaustedParty = {
                partyId='P02',nodeId='N02',exhaustionPenalty={healingBp=5000},
                snapshots={{characterId='C01',currentHpBp=8000,modifiers={}}},
                memberHpBp={schemaVersion=2,C01=8000}
            }
            exhaustedAmbush = _ManualExplorationPartyDomainLogic:ApplyAmbush(
                {environment={}}, exhaustedParty)
        """)
        self.assertFalse(lua.globals().failedAmbush.ok)
        self.assertEqual(lua.globals().failedAmbush.code, 'MEMBER_HP_PARTY_EMPTY')
        self.assertIsNone(lua.globals().failedParty.ambushBuff)
        self.assertTrue(lua.globals().exhaustedAmbush.ok)
        self.assertEqual(lua.globals().exhaustedAmbush.appliedBp, 250)
        self.assertEqual(lua.globals().exhaustedParty.memberHpBp.C01, 8250)

    def test_custom_recovery_reduction_is_rest_only_and_legacy_weekly_is_preserved(self):
        lua = self.h.lua
        lua.execute("""
            local domain = _ManualExplorationPartyDomainLogic
            recoveryParty = {exhaustionPenalty={healingBp=10000}}
            customRun = {environment={
                mutationDifficulty={recoveryReduction=true},
                weeklyMutation={restHealingReduced=true}
            }}
            customRest = domain:ApplyRecoveryAttenuation(customRun,recoveryParty,3000,'REST_NODE')
            customWait = domain:ApplyRecoveryAttenuation(customRun,recoveryParty,2000,'WAIT')
            customAmbush = domain:ApplyRecoveryAttenuation(customRun,recoveryParty,500,'AMBUSH')
            legacyRun = {environment={weeklyMutation={restHealingReduced=true}}}
            legacyRest = domain:ApplyRecoveryAttenuation(legacyRun,recoveryParty,3000,'REST_NODE')
            legacyWait = domain:ApplyRecoveryAttenuation(legacyRun,recoveryParty,2000,'WAIT')
        """)
        self.assertEqual(lua.globals().customRest, 1500)
        self.assertEqual(lua.globals().customWait, 2000)
        self.assertEqual(lua.globals().customAmbush, 500)
        self.assertEqual(lua.globals().legacyRest, 2100)
        self.assertEqual(lua.globals().legacyWait, 1400)

    def test_custom_recovery_reduction_changes_rest_maintenance_but_not_camp(self):
        lua = self.h.lua
        lua.execute("""
            local realGetNode = _ExplorationRunQueryLogic.GetNodeForRun
            _ExplorationRunQueryLogic.GetNodeForRun = function(_,run,nodeId)
                return {nodeId=nodeId,nodeType='REST'}
            end
            recoveryRun = {dungeonTheme='FOREST',environment={
                mutationDifficulty={recoveryReduction=true},
                weeklyMutation={restHealingReduced=true}
            }}
            restParty = {
                partyId='P01',nodeId='NREST',supply=10,maxSupply=100,trace=0,
                restSupplyClaimed={},exhaustionPenalty={healingBp=10000},
                snapshots={{characterId='C01',currentHpBp=5000,modifiers={}}},
                memberHpBp={schemaVersion=2,C01=5000}
            }
            restResult = _ManualExplorationPartyDomainLogic:ApplyRest(recoveryRun,restParty,'REST_NODE')
            campParty = {
                partyId='P02',nodeId='NREST',exhaustionPenalty={healingBp=10000},
                snapshots={{characterId='C02',currentHpBp=5000,modifiers={}}},
                memberHpBp={schemaVersion=2,C02=5000}
            }
            -- Camping retired 2026-10-24: entering a rest restores the squad under the same mutation reduction.
            campResult = _ManualExplorationPartyDomainLogic:ApplyRestArrivalHeal(recoveryRun,campParty)
            _ExplorationRunQueryLogic.GetNodeForRun = realGetNode
        """)
        self.assertTrue(lua.globals().restResult.ok)
        self.assertEqual(lua.globals().restResult.appliedBp, 1500)
        self.assertEqual(lua.globals().restParty.memberHpBp.C01, 6500)
        self.assertEqual(lua.globals().restParty.supply, 50)
        self.assertTrue(lua.globals().campResult.ok)
        self.assertEqual(lua.globals().campResult.appliedBp, 5000)
        self.assertEqual(lua.globals().campParty.memberHpBp.C02, 10000)

    def test_prepared_ambush_combat_plan_rejects_relocation_stale_state(self):
        lua = self.h.lua
        lua.execute("""
            staleParty = {
                partyId='P01',nodeId='N02',ambushBuff=true,
                snapshots={{characterId='C01',currentHpBp=8000,modifiers={}}},
                memberHpBp={schemaVersion=2,C01=8000}
            }
            stalePrep = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(staleParty,nil)
            staleParty.ambushBuff = nil
            staleBattle = {partyStates={{characterId='C01',hpBp=7000}}}
            staleResult = _ExplorationPartyHpDomainLogic:ApplyBattleResult(staleParty,staleBattle,stalePrep)
        """)
        self.assertFalse(lua.globals().staleResult.ok)
        self.assertEqual(lua.globals().staleResult.code, 'MEMBER_HP_PLAN_STALE')

    def test_ambush_stance_survives_combat_and_snapshot_restore(self):
        lua = self.h.lua
        lua.execute("""
            persistentParty = {
                partyId='P01',nodeId='N02',ambushNodeId='N02',
                snapshots={{characterId='C01',currentHpBp=8000,modifiers={}}},
                memberHpBp={schemaVersion=2,C01=8000}
            }
            persistentPrep = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(persistentParty,nil)
            persistentBattle = {partyStates={{characterId='C01',hpBp=7500}}}
            persistentResult = _ExplorationPartyHpDomainLogic:ApplyBattleResult(
                persistentParty,persistentBattle,persistentPrep)
            persistentPrep2 = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(persistentParty,nil)
            resumedParty = _AsyncSnapshotLogic:CopyValue(persistentParty)
            resumedPrep = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(resumedParty,nil)
        """)
        self.assertTrue(lua.globals().persistentResult.ok)
        self.assertEqual(lua.globals().persistentParty.ambushNodeId, 'N02')
        self.assertIsNone(lua.globals().persistentPrep2.snapshots[1].modifiers.damageDoneBp)
        self.assertIsNone(lua.globals().persistentPrep2.snapshots[1].modifiers.damageReductionBp)
        self.assertEqual(lua.globals().resumedParty.ambushNodeId, 'N02')
        self.assertEqual(lua.eval('_ExplorationRunQueryLogic:GetRivalSense(resumedParty)'), 10)
        self.assertIsNone(lua.globals().resumedPrep.snapshots[1].modifiers.damageDoneBp)

    def test_legacy_ambush_flag_has_no_combat_buff_and_preserves_passive(self):
        lua = self.h.lua
        lua.execute("""
            watchParty = {
                partyId='P01',nodeId='N02',ambushBuff=true,
                snapshots={{characterId='C01',currentHpBp=8000,physicalReductionBp=500,
                    magicReductionBp=500,modifiers={}}},
                memberHpBp={schemaVersion=2,C01=8000}
            }
            watchPrep = _ExplorationPartyHpDomainLogic:BuildCombatSnapshots(watchParty,nil)
        """)
        snapshot = lua.globals().watchPrep.snapshots[1]
        self.assertEqual(snapshot.physicalReductionBp, 500)
        self.assertEqual(snapshot.magicReductionBp, 500)
        self.assertIsNone(snapshot.modifiers.damageReductionBp)
        self.assertEqual(lua.eval('_ExplorationRunQueryLogic:GetRivalSense(watchParty)'), 10)

    def test_reduce_own_trace_scoped_and_cleared(self):
        lua = self.h.lua
        lua.execute("""
            run = {
                turn = 10,
                elapsedTicks = 10,
                traces = {
                    N02 = {
                        { partyId = "P01", createdTick = 0, expiresTick = 12, noticeId = "t1" },
                        { partyId = "P02", createdTick = 0, expiresTick = 15, noticeId = "t2" }
                    },
                    N05 = {
                        { partyId = "P01", createdTick = 0, expiresTick = 14, noticeId = "t3" }
                    }
                }
            }
            party = {
                partyId = "P01",
                nodeId = "N02"
            }
            _ManualExplorationPartyDomainLogic:ReduceOwnTrace(run, party, 3)
        """)
        # P01 expires at tick 9 after a three-tick reduction; elapsed tick is 10.
        n02_traces = lua.globals().run.traces.N02
        self.assertEqual(len(n02_traces), 1)
        self.assertEqual(n02_traces[1].partyId, "P02")
        self.assertEqual(n02_traces[1].expiresTick, 15)

        # N05: untouched!
        n05_traces = lua.globals().run.traces.N05
        self.assertEqual(len(n05_traces), 1)
        self.assertEqual(n05_traces[1].expiresTick, 14)

    def test_node_sensing_nonstacking_symmetric_and_never_changes_member_stats(self):
        self.h.lua.execute("""
            local p=squad('P01','N1',10)
            local q=squad('P02','N2',10)
            local run={turn=1,traces={}}
            assert(_RivalEncounterPolicyLogic:CanSenseAdjacentRival(q,p))
            assert(_ManualExplorationPartyDomainLogic:ApplyAmbush(run,p).ok)
            assert(_ExplorationRunQueryLogic:GetRivalSense(p)==20)
            assert(_ExplorationRunQueryLogic:GetBestSense(p)==10, 'ambush never sharpens environment sensing')
            assert(_ExplorationRunQueryLogic:GetReconSense(p)==10, 'ambush never sharpens danger skulls')
            assert(_RivalEncounterPolicyLogic:CanSenseAdjacentRival(p,q))
            assert(not _RivalEncounterPolicyLogic:CanSenseAdjacentRival(q,p))
            assert(p.snapshots[1].stats.sense==10)
            assert(_ManualExplorationPartyDomainLogic:ApplyAmbush(run,p).ok)
            assert(_ExplorationRunQueryLogic:GetRivalSense(p)==20)
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,p,'N1','N1')
            assert(_ExplorationRunQueryLogic:GetRivalSense(p)==20)
            _ManualExplorationPartyDomainLogic:ApplyAmbush(run,q)
            assert(_RivalEncounterPolicyLogic:CanSenseAdjacentRival(q,p))
            assert(_RivalEncounterPolicyLogic:CanSenseAdjacentRival(p,q))
            p.nodeId='N3'
            assert(_ExplorationRunQueryLogic:GetRivalSense(p)==10, 'stale node stance leaked')
        """)

    def test_ambush_refreshes_nearby_sensing_and_flows_into_existing_surprise_choice(self):
        self.h.classes.pop('ManualExplorationEncounterDomainLogic', None)
        self.h.load_class('ManualExplorationEncounterDomainLogic', {
            'PrepareSquadEncounter', 'ResolveEncounterChoice'})
        self.h.lua.execute("""
            local encounter=_ManualExplorationEncounterDomainLogic
            encounter.BuildSquadEncounterIntel=function() return {} end
            encounter.StartRivalBattle=function(_,r,a,d,ambush)
                r.started={attacker=a.partyId,defender=d.partyId,ambush=ambush}
                return {ok=true}
            end
            _RivalEncounterPolicyLogic.ResolveActingDirective=function() return 'SAFE' end
            _RivalEncounterPolicyLogic.ChooseEncounterActionDetail=function() return {action='ATTACK'} end
            _AutoExplorationDecisionLogic={BuildEncounterSituation=function() return {} end}
            _AppearanceCodeLogic={EnsureCode=function() return '' end,Decode=function() return {} end}
            _AvatarEquipmentAppearanceLogic={BuildWithWeaponTemplate=function() return {} end,BuildWithEquipment=function() return {} end}
            _CombatSpatialCatalogLogic={ GetDeploymentRules=function() return authoredCombatDeployment end,GetInteger=function() return 100 end}
            local run,p,q=scenario()
            run.autoDirective='SAFE'; p.snapshots[1].stats.sense=10
            q.snapshots[1].stats.sense=10
            q.nodeId='N2'
            _ManualExplorationPartyDomainLogic:RefreshProximityIntelAfterRelocation(run,p)
            assert(q.rivalIntelByPartyId.P01.proximity~=nil)
            _ManualExplorationPartyDomainLogic:ApplyAmbush(run,p)
            assert(p.rivalIntelByPartyId.P02.proximity~=nil)
            assert(q.rivalIntelByPartyId.P01.proximity==nil)
            local result=encounter:PrepareSquadEncounter(run,p,q,'NONE')
            assert(result=='SQUAD_ENCOUNTER' and p.pendingEncounter.detectionState=='PLAYER_ONLY')
            assert(encounter:ResolveEncounterChoice(run,p,'ATTACK')=='RIVAL_REPLAY')
            assert(run.started.ambush and run.started.attacker=='P01')
            -- Prior directional intel still counts: ambush is not guaranteed invisibility.
            -- dac2f9ab1: a footprint is directional only with its observed node and both route endpoints.
            q.rivalIntelByPartyId.P01.trace={tier='EXACT_AGE_AND_DIRECTION',nodeId='N2',fromNodeId='N2',toNodeId='N1',
                traceCreatedTick=run.elapsedTicks or 0,expiresTick=(run.elapsedTicks or 0)+20}
            encounter:PrepareSquadEncounter(run,p,q,'NONE')
            assert(p.pendingEncounter.detectionState=='MUTUAL')
            -- An ambushing NPC uses the same detection path and can surprise the player.
            p.ambushNodeId=nil; q.rivalIntelByPartyId.P01.trace=nil
            _ManualExplorationPartyDomainLogic:ApplyAmbush(run,q)
            assert(encounter:PrepareSquadEncounter(run,p,q,'NONE')=='RIVAL_REPLAY')
            assert(run.started.ambush and run.started.attacker=='P02')
        """)

    def test_surprise_bonus_remains_separate_from_ambush_stance(self):
        self.h.lua.execute("""
            local party=squad('P01','N1',10)
            party.ambushNodeId='N1'; party.ambushBonusBp=1500
            local prep=_ExplorationPartyHpDomainLogic:BuildCombatSnapshots(party,nil)
            assert(prep.ok and prep.snapshots[1].modifiers.firstStrikeDamageBp==1500)
            assert(prep.snapshots[1].modifiers.damageDoneBp==nil)
            assert(prep.snapshots[1].modifiers.damageReductionBp==nil)
            assert(prep.snapshots[1].stats.sense==10)
        """)

if __name__ == "__main__":
    unittest.main()
