"""Regress authored ABANDON_RUN -> boss forfeit -> settlement XP contracts.

ApplyCommand (including validation, copy/commit, action, and trace), boss
contribution forfeit, invasion failure loss, BuildRewardCargo, recovered wallet,
mana conversion, XP arithmetic, contribution bands, and EnsureSettlement are
actual mLua methods. Settlement amounts and command rules come from current CSVs.

Post-kill states are fixtures; boss combat itself is not replayed. Native JSON,
catalog access, graph/schema queries, environment updates, player-party identity,
unrelated progression-item rolls, and personality bonuses are explicit ports.
This Lua 5.4 harness does not prove Maker build/play, UI input, storage, or reconnect.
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


class AbandonRunExperienceTests(unittest.TestCase):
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
        self.lua.globals().canonical_json = lambda raw: json.dumps(json.loads(raw), sort_keys=True)
        self.h.load_class("DungeonExperienceLogic")
        self.h.load_class("ExplorationRunQueryLogic", {"GetNodeForRun", "GetBossNodeId"})
        self.h.load_class("ManualProgressionCargoSupportLogic")
        self.h.load_class("ManualRewardSummaryDomainLogic", {"GetOrderedResourceIds"})
        self.h.load_class("TreasureChestDomainLogic", {"HasKey"})
        self.h.load_class("ManualExplorationCommandDomainLogic", {
            "GetCommandAllowList", "ValidateApplyCommandPreconditions",
            "ResolvePendingActivityGateCode", "ExecuteApplyCommandAction",
            "ApplyCommand", "SupportApplyCommandCore", "AppendTrace",
            "Failure", "ReplaceTableContents"})
        self.h.load_class("BossContributionDomainLogic", {"ForfeitBossContributionOnExit"})
        self.h.load_class("DimensionalInvasionDomainLogic", {
            "IsEroded", "ApplyFailureLoss", "HasPendingPlayerBattle"})
        self.h.load_class("SettlementLogic", {
            "BuildRewardCargo", "BuildRecoveredWallet", "BuildProgressionDropItems",
            "ComputeCargoExperience", "EnsureSettlement"})
        self.h.load_class("SettlementRewardPolicyLogic", {"BuildRecoveredWallet", "GetExplorationParty"})
        self.h.load_class("ExplorationResourceDeltaDomainLogic", {"SetSupply", "ApplyThemeActionResult"})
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
            -- These cases do not test random progression drops or personality bonuses.
            _SettlementRewardPolicyLogic.StableRewardRoll=function() return 9999 end
            _SettlementRewardSupportLogic={SupportBuildProgressionDropItems=function() return {} end}
            _PersonalityPolicyLogic={GetDungeonPartyModifiers=function() return {goldBonusBp=0} end}
            _AsyncSnapshotLogic={CopyValue=function(self, value) return copy(value) end}
            _ManualExplorationRunDomainLogic={
                EnsureGraphSchema=function() return true end,
                PrepareActionGauge=function() return {ok=true} end}
            _ManualExplorationPartyDomainLogic={
                EnsureDiscoveredNodeTypes=function() end, ApplyExhaustionIfNeeded=function() end}
            _ManualExplorationEnvironmentDomainLogic={
                UpdateEarthquake=function() end, UpdateEnvironment=function() end,
                GetPortClockState=function() return {opened=true} end}
            _ManualExplorationEncounterDomainLogic={UpdateAlliances=function() end}
            _DungeonExplorationRulesLogic={ApplyThemeAction=function() return {ok=true} end}
            _AutoExplorationPartyIdentityLogic={
                TreatAsPlayerParty=function(self, run, party) return party.partyId==run.playerPartyId end}
            local actualForfeit=_BossContributionDomainLogic.ForfeitBossContributionOnExit
            _BossContributionDomainLogic.ForfeitBossContributionOnExit=function(self, run, party, reason)
                lastForfeit=actualForfeit(self, run, party, reason)
                return lastForfeit
            end

            function makeExitCase(kind, command, eroded, nodeType)
                nodeType=nodeType or ((command=='ROUT' or command=='USE_CENTRAL_GATE') and 'BOSS' or 'PORT')
                local sharedBoss=kind=='STANDARD' or kind=='HIDDEN'
                local party={partyId='P', state='ACTIVE', nodeId='N', retainedRewardBp=10000,
                    bossContributionBp=sharedBoss and 10000 or 0,
                    lastBossTier=kind=='HIDDEN' and 'HIDDEN' or 'STANDARD',
                    resourceScore=30,
                    recoveredResources={schemaVersion=2, low_ore=10,
                        dimension_crystal=kind=='DIMENSIONAL' and 1 or 0},
                    snapshots={}, commandIndex=0, actionGauge=100}
                local env={bossDefeated=kind=='STANDARD', hiddenBossDefeated=kind=='HIDDEN',
                    centralGateOpen=true, portsUsed={N=true}, erodedNodes=eroded and {N=0} or {}}
                if kind=='DIMENSIONAL' then
                    env.dimensionalBossDefeated=true
                    env.dimensionalBoss={defeated=true, defeatedByPartyId='P'}
                end
                local manual={playerPartyId='P', parties={P=party}, environment=env,
                    state='ACTIVE', turn=1, elapsedTicks=10, decisionTrace={}, dungeonGrade='LOWER',
                    graph={bossNodeId=(nodeType=='BOSS' or nodeType=='BOSS_GATE') and 'N' or 'B'},
                    frozenNodeLayout={N={nodeId='N',nodeType=nodeType},B={nodeId='B',nodeType='BOSS'}}}
                local bossXp=kind=='DIMENSIONAL' and fixtureGrade.bossExpDimensional
                    or (kind=='HIDDEN' and fixtureGrade.bossExpHidden
                    or (kind=='STANDARD' and fixtureGrade.bossExpStandard or 0))
                party.dungeonExperience={schemaVersion=1,total=120+bossXp,
                    mining=80,monster=40,boss=bossXp,appliedKeys={}}
                local before=copy(party)
                local result=_ManualExplorationCommandDomainLogic:ApplyCommand(
                    manual, 'P', command, '', 3, 'rules', 'rules')
                assert(result.ok, result.code)
                assert(result.stopReason=='SETTLEMENT', result.stopReason)
                assert(#manual.decisionTrace==1 and manual.decisionTrace[1].command==command)
                assert(before.state=='ACTIVE' and before.retainedRewardBp==10000)
                party=manual.parties.P
                local canonical={runId='exit-'..kind..'-'..command, seed=1, winner='DEFEAT',
                    rewardMode='STANDARD', dungeonGrade='LOWER', manual=manual,
                    memberIds={'C1','C2','C3'}}
                return {run=canonical, party=party, before=before, forfeit=lastForfeit,
                    cargo=_SettlementLogic:BuildRewardCargo(canonical)}
            end

            function verifyAbandon(kind, eroded)
                local result=makeExitCase(kind, 'ABANDON_RUN', eroded)
                local party, cargo=result.party, result.cargo
                assert(party.state=='FINISHED_ESCAPE' and party.exitCause=='ABANDON_RUN')
                assert(party.injuryCause=='NONE' and party.retainedRewardBp==0)
                assert(cargo.retainedBp==0 and cargo.gold==0)
                for key, value in pairs(cargo.walletRewards) do
                    if key~='schemaVersion' then assert(value==0, 'abandon retained wallet '..key) end
                end
                assert(#(cargo.items or {})==0, 'abandon retained item drops')
                assert((party.invasionCargoLost==true)==eroded)
                -- Preserve combat evidence; the settlement XP policy owns the abandon exclusion.
                assert(party.bossContributionBp==result.before.bossContributionBp)
                if kind=='DIMENSIONAL' then
                    assert(result.run.manual.environment.dimensionalBoss.defeatedByPartyId=='P')
                    assert(result.forfeit.code=='NOT_A_PARTICIPANT')
                elseif kind=='HIDDEN' then
                    assert(result.forfeit.code=='HIDDEN_BOSS_ALREADY_DEFEATED')
                elseif kind=='STANDARD' then
                    assert(result.forfeit.code=='BOSS_ALREADY_DEFEATED')
                end
                assert(cargo.expPerCharacter==0, kind..' abandon granted '
                    ..tostring(cargo.expPerCharacter)..' XP with retention '..tostring(cargo.retainedBp))
            end
        """)

    def test_abandon_removes_defeated_shared_boss_experience(self):
        for kind in ("STANDARD", "HIDDEN"):
            with self.subTest(boss=kind):
                self.lua.globals().verifyAbandon(kind, False)

    def test_abandon_removes_owned_dimensional_experience(self):
        for eroded in (False, True):
            with self.subTest(eroded=eroded):
                self.lua.globals().verifyAbandon("DIMENSIONAL", eroded)

    def test_abandon_without_boss_keeps_zero_experience(self):
        self.lua.globals().verifyAbandon("NONE", False)

    def test_other_exits_retain_accumulated_activity_experience_once(self):
        # Emergency escape was retired on 2026-10-17: a spent port rejects it before any exit applies.
        self.lua.execute("""
            local ok, err = pcall(makeExitCase, 'STANDARD', 'EMERGENCY_ESCAPE', false)
            assert(not ok and tostring(err):find('PORT_ALREADY_USED'), tostring(err))
        """)
        for command in ("USE_CENTRAL_GATE",):
            with self.subTest(command=command):
                self.lua.globals().exitCommand = command
                self.lua.execute("""
                    local result=makeExitCase('STANDARD', exitCommand, false)
                    local expectedBoss=fixtureGrade.bossExpStandard
                    assert(result.cargo.walletRewards.low_ore==10)
                    local expected=math.floor((120+expectedBoss)*result.cargo.retainedBp/10000)
                    assert(result.cargo.expPerCharacter==expected,
                        exitCommand..' changed existing XP: '..tostring(result.cargo.expPerCharacter)
                            ..' expected '..tostring(expected))
                """)

    def test_manual_rout_location_gate_preserves_run_on_rejection(self):
        for node_type in ("PORT", "EVENT"):
            with self.subTest(node=node_type):
                self.lua.globals().fixtureNodeType = node_type
                self.lua.execute("""
                    local party={partyId='P',state='ACTIVE',nodeId='N',commandIndex=0}
                    local run={playerPartyId='P',parties={P=party},
                        frozenNodeLayout={N={nodeId='N',nodeType=fixtureNodeType},B={nodeId='B',nodeType='BOSS'}},
                        graph={bossNodeId='B'},
                        environment={},turn=1,decisionTrace={},state='ACTIVE'}
                    local result=_ManualExplorationCommandDomainLogic:ApplyCommand(
                        run,'P','ROUT','',3,'rules','rules')
                    assert(not result.ok and result.code=='COMMAND_NOT_ALLOWED')
                    assert(run.parties.P.state=='ACTIVE' and run.parties.P.commandIndex==0)
                    assert(run.turn==1 and #run.decisionTrace==0)
                """)
        for node_type in ("BOSS", "BOSS_GATE"):
            with self.subTest(node=node_type):
                self.lua.globals().fixtureNodeType = node_type
                self.lua.execute("""
                    local result=makeExitCase('STANDARD','ROUT',false,fixtureNodeType)
                    assert(result.party.state=='ROUTED')
                """)
        self.lua.execute("""
            local player={partyId='P',state='ACTIVE',nodeId='N'}
            local npc={partyId='R',state='ACTIVE',nodeId='N'}
            local run={playerPartyId='P',parties={P=player,R=npc},
                frozenNodeLayout={N={nodeId='N',nodeType='EVENT'},B={nodeId='B',nodeType='BOSS'}},
                graph={bossNodeId='B'},
                environment={},state='ACTIVE'}
            local command=_ManualExplorationCommandDomainLogic
            assert(command:ValidateApplyCommandPreconditions(
                run,'R','ROUT','',3,'rules','rules').ok)
            run.autoMode=true
            assert(command:ValidateApplyCommandPreconditions(
                run,'P','ROUT','',3,'rules','rules').ok)
        """)

    def test_eroded_boss_node_rejects_rout_and_failure_policy_loses_cargo(self):
        self.lua.execute("""
            local party={partyId='P',state='ACTIVE',nodeId='N',commandIndex=0}
            local run={playerPartyId='P',parties={P=party},
                frozenNodeLayout={N={nodeId='N',nodeType='BOSS'}},graph={bossNodeId='N'},
                environment={erodedNodes={N=1}},turn=1,decisionTrace={},state='ACTIVE'}
            assert(_ExplorationRunQueryLogic:GetNodeForRun(run,'N').nodeType=='MONSTER')
            local denied=_ManualExplorationCommandDomainLogic:ApplyCommand(
                run,'P','ROUT','',3,'rules','rules')
            assert(not denied.ok and denied.code=='COMMAND_NOT_ALLOWED')
            assert(run.parties.P.state=='ACTIVE' and run.turn==1)
            -- Separate terminal-loss policy unit case: a routed party at an eroded node retains nothing.
            local routed={partyId='P',state='ROUTED',nodeId='N',retainedRewardBp=2500}
            _DimensionalInvasionDomainLogic:ApplyFailureLoss(run,routed)
            assert(routed.invasionCargoLost==true and routed.retainedRewardBp==0)
        """)

    def test_existing_settlement_cargo_is_not_rebuilt_after_exit_fact_changes(self):
        self.lua.execute("""
            local result=makeExitCase('STANDARD', 'USE_CENTRAL_GATE', false)
            local settlement=_SettlementLogic:EnsureSettlement(result.run)
            assert(settlement.cargo.expPerCharacter>0)
            local cargo=settlement.cargo
            local previousJson=_HttpService:JSONEncode(cargo)
            -- Model a persisted COMPLETE envelope; existing cargo stays immutable on retries.
            settlement.state='COMPLETE'
            settlement.appliedStages.experience=true
            result.party.exitCause='ABANDON_RUN'
            result.party.retainedRewardBp=0
            result.party.invasionCargoLost=true
            result.party.dungeonExperience.schemaVersion=99
            local again=_SettlementLogic:EnsureSettlement(result.run)
            assert(again==settlement and again.cargo==cargo, 'saved cargo was rebuilt')
            assert(again.state=='COMPLETE' and again.appliedStages.experience==true)
            assert(_HttpService:JSONEncode(again.cargo)==previousJson, 'saved cargo changed')
        """)

    def test_future_experience_ledger_cannot_freeze_new_settlement_cargo(self):
        self.lua.execute('''
            local result=makeExitCase('STANDARD','USE_CENTRAL_GATE',false)
            result.party.dungeonExperience.schemaVersion=99
            local before=canonical_json(_HttpService:JSONEncode(result.run))
            local ok,reason=pcall(_SettlementLogic.EnsureSettlement,_SettlementLogic,result.run)
            assert(not ok and string.find(tostring(reason),'DUNGEON_EXPERIENCE_SCHEMA_UNSUPPORTED',1,true))
            assert(result.run.settlement==nil)
            assert(canonical_json(_HttpService:JSONEncode(result.run))==before)
        ''')

    def test_absent_ledger_and_supported_save_reload_keep_activity_receipts(self):
        self.lua.execute('''
            local run={seed=5,turn=9,environment={}}
            local party={partyId='P',recoveredItems={rows={{templateId='already-carried',quantity=2}}}}
            local legacy=_DungeonExperienceLogic:BuildSettlementReceipt(party,5000)
            assert(legacy.granted==0 and party.dungeonExperience==nil)
            assert(_DungeonExperienceLogic:Accumulate(run,party,'mining','same-activity',11)==11)
            party.dungeonExperience.retainedEvidence={prior='preserve'}
            local saved=_HttpService:JSONEncode(party)
            local reloaded=_HttpService:JSONDecode(saved)
            assert(_DungeonExperienceLogic:Accumulate(run,reloaded,'mining','same-activity',11)==0)
            local receipt=_DungeonExperienceLogic:BuildSettlementReceipt(reloaded,5000)
            assert(receipt.accumulated==11 and receipt.granted==5 and receipt.lost==6)
            assert(receipt.mining==11 and receipt.monster==0 and receipt.boss==0)
            assert(reloaded.dungeonExperience.appliedKeys['same-activity'])
            assert(reloaded.dungeonExperience.retainedEvidence.prior=='preserve')
            assert(reloaded.recoveredItems.rows[1].templateId=='already-carried')
            assert(canonical_json(_HttpService:JSONEncode(reloaded))==canonical_json(saved))
        ''')

    def test_malformed_experience_ledger_is_never_reinitialized_or_projected_as_zero(self):
        self.lua.execute('''
            local valid={schemaVersion=1,total=11,mining=11,monster=0,boss=0,appliedKeys={old=true}}
            local cases={false,'invalid',copy(valid),copy(valid),copy(valid),copy(valid),copy(valid),copy(valid)}
            cases[3].total=-1;cases[4].mining=0.5;cases[5].boss='0';cases[6].appliedKeys=nil
            cases[7].appliedKeys.old='true';cases[8].appliedKeys.old=false
            for _,ledger in ipairs(cases) do
                local party={partyId='P',dungeonExperience=ledger}
                local before=canonical_json(_HttpService:JSONEncode(party))
                local ok=pcall(_DungeonExperienceLogic.BuildSettlementReceipt,_DungeonExperienceLogic,party,5000)
                assert(not ok,'corrupt ledger was projected')
                ok=pcall(_DungeonExperienceLogic.GetLedger,_DungeonExperienceLogic,party)
                assert(not ok,'corrupt ledger was initialized')
                assert(canonical_json(_HttpService:JSONEncode(party))==before)
            end
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)

