"""Regress the authored manual/auto settlement reward parity contract.

A run is stored as an ActiveRun envelope (`manual`) for manual play and as a
`PendingJobs` job envelope (`autoSimulation.run`) for automatic play. Both
envelopes carry the same exploration run, so `BuildRewardCargo`,
`BuildRecoveredWallet`, and `ComputeCargoExperience` must project the exact same
cargo from it. Settlement numbers and the mana-stone exchange rates come from the
current CSVs.

Progression item rolls are a deterministic-select port here because this test
covers the recovered-wallet and experience parity, not drop selection. Native
JSON, catalog access, and unrelated policies are explicit test doubles.
This Lua 5.4 harness does not prove Maker build/play, storage, or reconnect.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".builder-work" / "ui-review-deps"))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class AutoManualRewardParityRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        catalogs = ROOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs"

        def rows(filename):
            with (catalogs / filename).open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))

        def typed(row):
            return {key: int(value) if value.lstrip("-").isdigit() else value
                    for key, value in row.items()}

        rules = rows("SettlementRuleData.csv")
        cls.numbers = {row["ruleId"]: int(row["numberValue"])
                       for row in rules if row["numberValue"]}
        cls.structures = {row["ruleId"]: json.loads(row["jsonValue"])
                          for row in rules if row["jsonValue"]}
        cls.grade = typed(next(row for row in rows("SettlementProgressionGradeData.csv")
                               if row["grade"] == "LOW"))
        cls.rewards = {row["outcome"]: typed(row) for row in rows("SettlementRewardData.csv")}

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        rates = self.structures["MANA_STONE_EXCHANGE_RATES"]  # authored per-stone meso
        globals_ = self.lua.globals()
        globals_.RATE_LOW, globals_.RATE_MID = rates["low_mana_stone"], rates["mid_mana_stone"]
        globals_.RATE_HIGH = rates["high_mana_stone"]
        self.h.load_class("DungeonExperienceLogic")
        self.h.load_class("SettlementLogic", {
            "BuildRewardCargo", "BuildRecoveredWallet", "BuildProgressionDropItems",
            "ComputeCargoExperience"})
        self.h.load_class("SettlementRewardPolicyLogic", {"BuildRecoveredWallet", "GetExplorationParty"})
        self.h.load_class("ManaStoneSettlementPolicyLogic", {
            "GetExchangeRates", "BuildConversionReceipt", "RemoveConvertedManaStones"})
        self.h.load_class("ResourceEconomyCatalogLogic", {"ResolveSettlementContributionRateBp"})
        for name, value in (("fixtureNumbers", self.numbers), ("fixtureStructures", self.structures),
                            ("fixtureGrade", self.grade), ("fixtureRewards", self.rewards)):
            self.lua.globals()[name] = self.lua.table_from(value, recursive=True)
        self.lua.execute("""
            _ResourceEconomyCatalogLogic.GetSettlementNumber=function(self, key)
                assert(fixtureNumbers[key]~=nil, key)
                return fixtureNumbers[key]
            end
            _ResourceEconomyCatalogLogic.GetSettlementJson=function(self, key)
                return copy(fixtureStructures[key])
            end
            _ResourceEconomyCatalogLogic.GetSettlementGrade=function(self, grade)
                assert(grade=='LOWER' or grade=='LOW')
                return copy(fixtureGrade)
            end
            _CharacterProgressionRepositoryLogic={
                GetSettlementReward=function(self, outcome) return copy(fixtureRewards[outcome]) end}
            _PersonalityPolicyLogic={GetDungeonPartyModifiers=function() return {goldBonusBp=0} end}
            _DimensionalInvasionDomainLogic={ApplyFailureLoss=function() end}
            -- Progression-item drop selection is deterministic and owned by other regressions.
            _SettlementRewardSupportLogic={SupportBuildProgressionDropItems=function() return {} end}

            -- The run below is the same object in both cases: only its storage envelope differs.
            function buildCargo(kind, retainedBp)
                local party={partyId='P', retainedRewardBp=retainedBp, resourceScore=30, snapshots={},
                    dungeonExperience={schemaVersion=1,total=137,mining=80,monster=57,boss=0,appliedKeys={}},
                    recoveredResources={schemaVersion=2, low_mana_stone=8, mid_mana_stone=3,
                        high_mana_stone=1, low_ore=10, high_ore=4, rare_resource=2,
                        dimension_crystal_fragment=5, dimension_crystal=1}}
                local run={playerPartyId='P', parties={P=party}, environment={}, state='ACTIVE',
                    turn=1, elapsedTicks=10, decisionTrace={}, dungeonGrade='LOWER'}
                local envelope={runId='parity-run', seed=1, winner='PARTY', rewardMode='STANDARD',
                    dungeonGrade='LOWER', memberIds={'C1'}}
                if kind=='MANUAL' then envelope.manual=run else envelope.autoSimulation={run=run} end
                return _SettlementLogic:BuildRewardCargo(envelope)
            end

            function verifyParity(retainedBp)
                local manual=buildCargo('MANUAL', retainedBp)
                local auto=buildCargo('AUTO', retainedBp)
                -- The mana stones must actually be settled, not dropped from both sides.
                assert(auto.manaSettlement.totalMeso>0, 'auto settled no mana stones')
                assert(#(auto.manaSettlement.rows or {})>0, 'auto settled an empty mana receipt')
                local manualJson=_HttpService:JSONEncode(manual)
                local autoJson=_HttpService:JSONEncode(auto)
                assert(manualJson==autoJson, 'manual/auto cargo diverged: '..manualJson..' / '..autoJson)
                -- Mana stones are converted to meso, so the wallet keeps no mana stone quantity.
                assert(auto.walletRewards.low_mana_stone==0 and auto.walletRewards.mid_mana_stone==0
                    and auto.walletRewards.high_mana_stone==0, 'mana stones leaked into the wallet')
                return auto
            end
        """)

    def test_full_retention_settles_identical_mana_stones_and_meso(self):
        self.lua.execute("""
            local cargo=verifyParity(10000)
            assert(cargo.retainedBp==10000, cargo.retainedBp)
            assert(cargo.manaSettlement.totalMeso==8*RATE_LOW+3*RATE_MID+1*RATE_HIGH,
                cargo.manaSettlement.totalMeso)
            assert(cargo.walletRewards.low_ore==10 and cargo.walletRewards.high_ore==4)
            assert(cargo.walletRewards.rare_resource==2 and cargo.walletRewards.dimension_crystal==1)
            -- Base gold 100 + exploration score 30, plus every mana stone converted to meso.
            assert(cargo.gold==130+cargo.manaSettlement.totalMeso, cargo.gold)
            -- Only the activity ledger grants XP; all converted/recovered loot is independent.
            local expected=137
            assert(cargo.expPerCharacter==expected, cargo.expPerCharacter..' expected '..expected)
        """)

    def test_partial_retention_scales_both_envelopes_identically(self):
        self.lua.execute("""
            local cargo=verifyParity(5000)
            assert(cargo.retainedBp==5000, cargo.retainedBp)
            assert(cargo.walletRewards.low_mana_stone==0 and cargo.walletRewards.mid_mana_stone==0)
            assert(cargo.manaSettlement.totalMeso==4*RATE_LOW+1*RATE_MID, cargo.manaSettlement.totalMeso)
            assert(cargo.walletRewards.low_ore==5 and cargo.walletRewards.high_ore==2)
            assert(cargo.gold>0)
            assert(cargo.expPerCharacter==68)
        """)

    def test_failed_exit_keeps_only_the_top_left_bag_cell_and_thirty_percent_xp(self):
        # 2026-10-17: retire / supply exhaustion / closure keep the bag's first cell in full; XP and gold stay 30%.
        self.h.load_class("ManualProgressionCargoSupportLogic", {
            "BuildFailureBagSelection", "FilterEmergencyBag", "BuildOrderedBagRows", "BuildCarriedBagView",
            "EnsureRecoveredItems", "BuildRecoveredItemKey", "GetOrderedResourceIds", "GetEmergencyBagLimit",
            "BuildSettlementItems"})
        self.h.load_class("InventoryOperationCatalogLogic", {"IsDungeonOnlyItem"})
        self.lua.execute("""
            _AsyncSnapshotLogic={CopyValue=function(_,value) return copy(value) end}
            _InventoryOperationCatalogLogic.CanonicalEngravingScrollId=function(_,id) return id end
            _InventoryOperationCatalogLogic.IsRetiredUnusedMaterial=function() return false end
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                assert(key=='EMERGENCY_BAG_TYPE_LIMIT',key) return 10 end}
            local function failed(order, policy, state, cause)
                local party={partyId='P',state=state or 'FORCED_ROUTED',exitCause=cause or 'SUPPLY_EXHAUSTION',
                    retainedRewardBp=3000,resourceScore=30,snapshots={},cargoOrder=order,
                    treasureKey={held=true,spent=false},
                    recoveredResources={schemaVersion=2,low_mana_stone=8,mid_mana_stone=0,high_mana_stone=0,
                        low_ore=10,high_ore=4,rare_resource=0,dimension_crystal_fragment=0,dimension_crystal=0},
                    recoveredItems={schemaVersion=1,appliedDropKeys={schemaVersion=1},rows={
                        {kind='MATERIAL',templateId='mat1',quantity=2},
                        {kind='MATERIAL',templateId='mat2',quantity=3}}},
                    dungeonExperience={schemaVersion=1,total=137,mining=80,monster=57,boss=0,appliedKeys={}}}
                local run={playerPartyId='P',parties={P=party},environment={},state='SETTLEMENT',turn=1,
                    elapsedTicks=10,decisionTrace={},dungeonGrade='LOWER',
                    carriedItemRuleVersion='manual-carried-items-v1',combatDefeatPolicy=policy}
                local envelope={runId='failed-run',seed=1,winner='MONSTER',rewardMode='STANDARD',
                    dungeonGrade='LOWER',memberIds={'C1'},manual=run}
                return _SettlementLogic:BuildRewardCargo(envelope),party
            end
            local top={failureCargoMode='TOP_SLOT'}
            local baseGold=fixtureRewards.DEFEAT.baseGold
            -- An item stack in the first cell leaves in full; every resource and other item is lost.
            local cargo,party=failed({'I:MATERIAL:mat2'},top)
            assert(cargo.failureBag.mode=='TOP_SLOT' and cargo.failureBag.keptTypeCount==1)
            assert(cargo.failureBag.kept[1].bagKey=='I:MATERIAL:mat2')
            assert(#cargo.items==1 and cargo.items[1].templateId=='mat2' and cargo.items[1].quantity==3)
            assert(cargo.walletRewards.low_ore==0 and cargo.walletRewards.high_ore==0)
            assert(cargo.manaSettlement.totalMeso==0)
            assert(cargo.retainedBp==3000 and cargo.expPerCharacter==math.floor(137*3000/10000))
            assert(cargo.gold==math.floor((baseGold+30)*3000/10000), cargo.gold)
            assert(party.recoveredItems.rows[1].quantity==2, 'the persisted bag is never filtered in place')
            -- A resource in the first cell (default order) settles its whole stack.
            cargo=failed(nil,top)
            assert(cargo.failureBag.kept[1].bagKey=='R:low_mana_stone' and cargo.items==nil)
            assert(cargo.manaSettlement.totalMeso==8*RATE_LOW and cargo.walletRewards.low_ore==0)
            -- A dungeon-only item in the first cell means nothing leaves.
            cargo=failed({'R:treasure_key'},top)
            assert(cargo.failureBag.keptTypeCount==0 and cargo.items==nil and cargo.manaSettlement.totalMeso==0)
            -- Retire (combat) uses the same rule; abandon and successful exits do not.
            cargo=failed(nil,top,'FORCED_ROUTED','RIVAL_DEFEAT')
            assert(cargo.failureBag~=nil)
            cargo=failed(nil,top,'FINISHED_ESCAPE','ABANDON_RUN')
            assert(cargo.failureBag==nil)
            -- A run frozen before the rule keeps scaling the whole bag by 30%.
            cargo=failed({'I:MATERIAL:mat2'},{})
            assert(cargo.failureBag==nil and cargo.walletRewards.low_ore==3 and cargo.walletRewards.high_ore==1)
        """)

    def test_auto_emergency_is_not_a_clear_but_keeps_its_bag_and_experience(self):
        self.h.load_class("AutoExplorationSimulationLogic", {"BuildFrozenSimulationResult"})
        self.h.load_class("DungeonResultReportLogic", {"Build", "ResolveExitCode"})
        self.h.load_class("SharedBossCombatPolicyLogic", {"ResolveCommittedPartyWins"})
        self.h.load_class("ManualProgressionCargoSupportLogic", {
            "BuildEmergencyBagSelection", "FilterEmergencyBag"})
        self.h.load_class("InventoryOperationCatalogLogic", {"IsDungeonOnlyItem"})
        self.lua.execute("""
            _AsyncSnapshotLogic={CopyValue=function(_,value) return copy(value) end}
            _InventoryOperationCatalogLogic.CanonicalEngravingScrollId=function(_,id) return id end
            _InventoryOperationCatalogLogic.IsRetiredUnusedMaterial=function() return false end
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                assert(key=='EMERGENCY_BAG_TYPE_LIMIT',key)
                return 10
            end}
            _ManualProgressionCargoSupportLogic.MaterializeAllAutomaticRewards=function()
                return {ok=true,code='OK',added=0}
            end
            _ManualProgressionCargoSupportLogic.BuildSettlementItems=function() return {} end
            _ManualExplorationRunDomainLogic={BuildSignature=function() return 'terminal-signature' end}
            _ManualExplorationProjectionPolicyLogic={ProjectClientCombatDefeat=function()
                return {count=0,limit=0}
            end}
            _DungeonResultReportLogic.BuildTraceStats=function() return {} end
            _DungeonResultReportLogic.BuildTimeline=function() return {} end
            _DungeonResultReportLogic.BuildHints=function() return {} end
            _PersonalityPolicyLogic.GetDungeonPartyModifiers=function(_,snapshots)
                return {goldBonusBp=snapshots[1].personalityTag=='THRIFTY' and 800 or 0}
            end

            local function terminal(state, cause, bossDefeated)
                local resources={schemaVersion=2,low_mana_stone=8,mid_mana_stone=3,
                    high_mana_stone=1,low_ore=10,high_ore=4,rare_resource=2,
                    dimension_crystal_fragment=5,dimension_crystal=1}
                local party={partyId='P',state=state,exitCause=cause,injuryCause=cause,
                    retainedRewardBp=10000,resourceScore=30,
                    snapshots={{personalityTag='THRIFTY'}},recoveredResources=resources,
                    recoveredItems={schemaVersion=1,appliedDropKeys={schemaVersion=1},rows={
                        {kind='MATERIAL',templateId='mat1',quantity=1},
                        {kind='MATERIAL',templateId='mat2',quantity=1},
                        {kind='MATERIAL',templateId='mat3',quantity=1}}},
                    dungeonExperience={schemaVersion=1,total=137,mining=80,monster=57,boss=0,
                        appliedKeys={}}}
                local run={playerPartyId='P',parties={P=party},partyOrder={'P'},
                    environment={bossDefeated=bossDefeated},state='SETTLEMENT',turn=1,
                    elapsedTicks=10,decisionTrace={},dungeonGrade='LOWER',
                    matchSummary={userRivalCount=0,generatedRivalCount=0}}
                local simulated=_AutoExplorationSimulationLogic:BuildFrozenSimulationResult(
                    run,{},'SURVIVAL',{})
                assert(simulated.ok and simulated.report==run.resultReport)
                local envelope={runId='terminal-'..state,seed=1,winner=simulated.winner,
                    rewardMode='STANDARD',dungeonGrade='LOWER',memberIds={'C1'},
                    autoSimulation=simulated}
                return simulated,_SettlementLogic:BuildRewardCargo(envelope),party
            end

            local emergency,cargo,original=terminal('FINISHED_ESCAPE','EMERGENCY_ESCAPE',false)
            assert(emergency.winner=='MONSTER' and emergency.summary.winner=='MONSTER')
            assert(emergency.report.summary.exitCode=='EMERGENCY_ESCAPE')
            assert(emergency.report.summary.outcomeCode=='SUCCESS')
            assert(cargo.retainedBp==10000 and cargo.expPerCharacter==137)
            assert(cargo.emergencyBag.typeLimit==10 and cargo.emergencyBag.keptTypeCount==10)
            assert(cargo.emergencyBag.discardedTypeCount==1)
            assert(original.recoveredItems.rows[3].templateId=='mat3')

            local port,portCargo=terminal('FINISHED_PORT',nil,false)
            local boss,bossCargo=terminal('FINISHED_BOSS',nil,true)
            local gate=terminal('FINISHED_CENTRAL_GATE',nil,true)
            assert(port.winner=='PARTY' and port.report.summary.exitCode=='FORMAL_PORT')
            assert(boss.winner=='PARTY' and boss.report.summary.exitCode=='BOSS_DIRECT_EXIT')
            assert(gate.winner=='PARTY' and gate.report.summary.exitCode=='CENTRAL_GATE')
            assert(portCargo.retainedBp==10000 and bossCargo.retainedBp==10000)
            assert(portCargo.expPerCharacter==137 and bossCargo.expPerCharacter==137)
            assert(portCargo.gold-cargo.gold==10, 'THRIFTY must apply only to a clear')
            assert(bossCargo.gold==portCargo.gold)
        """)

    def test_legacy_recovered_map_keeps_the_score_fallback_for_both_envelopes(self):
        self.lua.execute("""
            -- A schema-v1 recovered map has no explicit ore, so the resource-score fallback owns it.
            -- The envelope must not decide whether that legacy path runs.
            function buildLegacyCargo(kind)
                local party={partyId='P', retainedRewardBp=10000, resourceScore=30, snapshots={},
                    recoveredResources={schemaVersion=1}}
                local run={playerPartyId='P', parties={P=party}, environment={}, state='ACTIVE',
                    turn=1, elapsedTicks=10, decisionTrace={}, dungeonGrade='LOWER'}
                local envelope={runId='legacy-run', seed=1, winner='PARTY', rewardMode='STANDARD',
                    dungeonGrade='LOWER', memberIds={'C1'}}
                if kind=='MANUAL' then envelope.manual=run else envelope.autoSimulation={run=run} end
                return _SettlementLogic:BuildRewardCargo(envelope)
            end
            local manual=buildLegacyCargo('MANUAL')
            local auto=buildLegacyCargo('AUTO')
            assert(auto.walletRewards.low_mana_stone==0 and auto.manaSettlement.totalMeso==0,
                'legacy map gained mana stones')
            assert(auto.walletRewards.low_ore>0 and auto.walletRewards.high_ore>0)
            assert(auto.expPerCharacter==0, 'legacy loot reconstructed activity XP')
            assert(_HttpService:JSONEncode(manual)==_HttpService:JSONEncode(auto),
                'legacy path diverged by envelope')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
