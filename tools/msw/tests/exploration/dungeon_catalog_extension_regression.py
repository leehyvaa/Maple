"""Server and dispatch paths for an extra dungeon in an existing grade and theme."""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, lower_compound_assignments, ROOT



def load_neutral_personality(h):
    # Catalog input is neutral; adjustment/cap behavior remains the authored policy.
    h.load_class("PersonalityPolicyLogic", {"BuildPartyAdjustedSnapshots", "GetDungeonPartyModifiers"})
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CharacterLifecycleRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
        cap = int(next(row for row in csv.DictReader(stream) if row["enabled"] == "true")["practicalStatCap"])
    def definition(_, tag):
        assert tag == "", "fixture has only neutral personalities"
        return h.lua.table_from({"tag": ""})
    h.lua.globals()._PersonalityCatalogLogic = h.lua.table_from({"EnsureLoaded": lambda _: True, "GetDefinition": definition})
    h.lua.globals()._CharacterLifecycleCatalogLogic = h.lua.table_from({"EnsureLoaded": lambda _: True, "GetPracticalStatCap": lambda _: cap})

class DungeonCatalogExtension(unittest.TestCase):
    def test_multiline_compound_assignment_lowering_preserves_statement_boundary(self):
        self.assertEqual(
            lower_compound_assignments("value += base\n    + bonus\nother = 7"),
            "value = value + (base + bonus)\nother = 7",
        )
        self.assertEqual(
            lower_compound_assignments("value += (base\n    + bonus)\nother = 7"),
            "value = value + ((base + bonus))\nother = 7",
        )

    def test_server_start_carries_second_same_theme_dungeon_into_record(self):
        h = create_harness()
        h.load_class("PlayerRunStateSupportLogic", only={"SupportStartRun"})
        h.lua.execute("""
            local support=_PlayerRunStateSupportLogic
            _DungeonCatalogLogic={GetDungeon=function(_, id)
                if id=="DUN_LOW_FOREST_B" then
                    return {dungeonId=id,themeId="FOREST",grade="LOWER",enabled=true}
                end
            end}
            support.SupportValidateStartRunSquad=function()
                return {ok=true,activeSquad={squadId="S"},activeMemberIds={"A"},snapshots={{characterId="A"}}}
            end
            support.SupportBuildManualRivalMatch=function()
                return {ownedPublic={squadId="S"},matched={parties={},userCount=0,npcCount=0,
                    bandCounts={LOW=0,SIMILAR=0,HIGH=0}},partyCount=1,eligibleRivalCount=0,nowUtcMs=0}
            end
            support.SupportChargeAndLockStartRun=function()
                return {ok=true,chargeOperationId="charge-1"}
            end
            support.SupportCreateManualRunRecord=function(_,data,runState,profile,version,action,runId,
                seed,squad,members,dungeon,manual,rewardMode,chargeId)
                recorded={dungeonId=dungeon.dungeonId,manualId=manual.dungeonId,
                    configuredId=configuredDungeonId,runId=runId,version=version,
                    rewardMode=rewardMode,chargeId=chargeId}
                return {result={ok=true,run=manual,mutated=true}}
            end
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end}
            _UtilLogic={NewGuid=function()return "run-1" end}
            _CommerceEntitlementLogic={GetDungeonModifiers=function()return {} end}
            _ManualExplorationRivalPlunderPolicyLogic={EnsureRivalPlunderPolicy=function()return {ok=true} end}
            _SquadRuleCatalogLogic={ResolveLeagueRewardRule=function()return "" end,GetLeagueSquadId=function() return "squad_league" end}
            _ManualExplorationLogic={
                CreateRunWithRivals=function() return {environment={}} end,
                ConfigureDungeonSession=function(_,run,id,theme,grade)
                    configuredDungeonId=id
                    run.dungeonId=id;run.dungeonTheme=theme;run.dungeonGrade=grade
                    return {ok=true}
                end}
            _ExplorationTestOverrideLogic={ConsumeInvasion=function()end}
            local resources={GetData=function()return {} end}
            local runState={Failure=function(_,code,version)return {ok=false,code=code,version=version}end}
            started=support:SupportStartRun({version=3,state="NONE"},nil,runState,"profile",3,
                "new","DUN_LOW_FOREST_B","S",nil,nil,nil,nil,resources,"STANDARD",{},nil)
        """)
        g = h.lua.globals()
        self.assertTrue(g.started.ok)
        self.assertTrue(g.started.mutated)
        self.assertEqual([g.recorded.dungeonId, g.recorded.manualId, g.recorded.configuredId],
                         ["DUN_LOW_FOREST_B"] * 3)
        self.assertEqual([g.recorded.runId, g.recorded.version, g.recorded.chargeId],
                         ["run-1", 4, "charge-1"])

    def test_server_start_rejects_disabled_entry_without_changing_existing_run(self):
        h = create_harness()
        h.load_class("PlayerRunStateSupportLogic", only={"SupportStartRun"})
        h.lua.execute("""
            catalogReads=0
            _DungeonCatalogLogic={GetDungeon=function(_, id)
                catalogReads=catalogReads+1
                if id=="DUN_LOW_FOREST_B" then
                    return {dungeonId=id, themeId="FOREST", grade="LOWER", enabled=false}
                end
            end}
            local runState={
                Failure=function(_,code,version) return {ok=false,code=code,version=version} end,
                Success=function(_,run,version,mutated)
                    return {ok=true,run=run,version=version,mutated=mutated} end,
            }
            local saved={dungeonId="DUN_LOW_FOREST_B",graphId="GRAPH_39_LOWER",
                runRulesVersion="v1",confirmedRewards={gold=7}}
            local newData={version=8,state="NONE",run=nil}
            refused=_PlayerRunStateSupportLogic:SupportStartRun(newData,nil,runState,"p",8,"new",
                "DUN_LOW_FOREST_B","S",nil,nil,nil,nil,nil,"STANDARD",{},nil)
            local active={version=9,state="ACTIVE",lastActionId="prior",run=saved}
            replay=_PlayerRunStateSupportLogic:SupportStartRun(active,nil,runState,"p",9,"prior",
                "DUN_LOW_FOREST_B","S",nil,nil,nil,nil,nil,"STANDARD",{},nil)
            unrelated=_PlayerRunStateSupportLogic:SupportStartRun(active,nil,runState,"p",9,"other",
                "DUN_LOW_FOREST_B","S",nil,nil,nil,nil,nil,"STANDARD",{},nil)
            savedAfter=saved
        """)
        g = h.lua.globals()
        self.assertEqual(g.refused.code, "DUNGEON_INVALID")
        self.assertEqual(g.refused.version, 8)
        self.assertTrue(g.replay.ok)
        self.assertFalse(g.replay.mutated)
        self.assertEqual(g.replay.run.dungeonId, "DUN_LOW_FOREST_B")
        self.assertEqual(g.replay.run.graphId, "GRAPH_39_LOWER")
        self.assertEqual(g.replay.run.confirmedRewards.gold, 7)
        self.assertEqual(g.unrelated.code, "STATE_INVALID")
        self.assertEqual(g.catalogReads, 1)

    def test_manual_charge_receipt_cannot_start_a_second_run(self):
        h = create_harness()
        h.load_class("PlayerRunStateSupportLogic", only={"SupportStartRun", "SupportChargeAndLockStartRun"})
        h.load_class("PlayerResourceSupportLogic", only={"SupportConsumeEnergy", "SupportRefundConsumedEnergy"})
        h.lua.execute("""
            local support = _PlayerRunStateSupportLogic
            local resourceSupport = _PlayerResourceSupportLogic
            resourceSupport.SupportRefreshEnergy = function() return {ok=true} end
            resourceSupport.SupportIndexAppliedOperation = function(_, data, id, value)
                data.appliedOps[id] = value
                return 0
            end
            _ResourceEconomyCatalogLogic = {GetNumber=function(_, key)
                if key == "ENERGY_COST_PER_EXPEDITION" then return 1 end
                if key == "ENERGY_HOLD_MAX" then return 1 end
                error(key)
            end}
            _DungeonCatalogLogic = {GetDungeon=function(_, id)
                return {dungeonId=id, grade="LOWER", enabled=true}
            end}
            _ExplorationRuleCatalogLogic = {GetInteger=function() return 1 end}
            local nextRun = 0
            _UtilLogic = {NewGuid=function()
                nextRun = nextRun + 1
                return "run-" .. nextRun
            end}
            _CommerceEntitlementLogic = {GetDungeonModifiers=function() return {} end}
            _ManualExplorationRivalPlunderPolicyLogic = {EnsureRivalPlunderPolicy=function()
                return {ok=true}
            end}
            _SquadRuleCatalogLogic = {ResolveLeagueRewardRule=function() return "" end,GetLeagueSquadId=function() return "squad_league" end}
            _ManualExplorationLogic = {
                CreateRunWithRivals=function() return {environment={}} end,
                ConfigureDungeonSession=function() return {ok=true} end,
            }
            _ExplorationTestOverrideLogic = {ConsumeInvasion=function() end}
            support.SupportValidateStartRunSquad = function()
                return {ok=true, activeSquad={squadId="S", memberIds={"A"}},
                    activeMemberIds={"A"}, snapshots={{characterId="A"}}}
            end
            support.SupportBuildManualRivalMatch = function()
                return {ownedPublic={}, matched={ok=true, parties={}, userCount=0, npcCount=0,
                    bandCounts={LOW=0, SIMILAR=0, HIGH=0}}, partyCount=1,
                    eligibleRivalCount=0, nowUtcMs=100}
            end
            local created = 0
            support.SupportCreateManualRunRecord = function(_, data, runState, profile, version, action,
                    runId, seed, squad, members, dungeon, manual, mode, chargeId)
                created = created + 1
                data.version, data.state, data.lastActionId = version, "ACTIVE", action
                data.run = {runId=runId, entryChargeOperationId=chargeId}
                return {result=runState:Success(data.run, version, true)}
            end
            local function freshLedger()
                return {energy={current=1, max=1, nextRechargeAtUtcMs=0, rechargeIntervalMs=1000},
                    appliedOps={schemaVersion=1}, energySpendAmounts={schemaVersion=1},
                    energyRefunds={schemaVersion=1}, dataVersion=1}
            end
            local function scenario(kind)
                local ledger = freshLedger()
                local state = {version=3, state="NONE", lastActionId="", run={runId=""}}
                local locked = nil
                local resources = {
                    GetData=function() return ledger end,
                    ConsumeRewardCharge=function(_, id, now)
                        return resourceSupport:SupportConsumeEnergy(ledger, id, now)
                    end,
                    RefundConsumedRewardCharge=function(_, consumeId, refundId, now)
                        return resourceSupport:SupportRefundConsumedEnergy(ledger, consumeId, refundId, now)
                    end,
                }
                local characters = {SetRunLock=function(_, members, id)
                    locked = id
                    return true
                end}
                local runState = {
                    Failure=function(_, code, version) return {ok=false, code=code, version=version} end,
                    Success=function(_, run, version, mutated)
                        return {ok=true, code="OK", run=run, version=version, mutated=mutated}
                    end,
                }
                local function start(action, expectedVersion)
                    return support:SupportStartRun(state, nil, runState, "profile",
                        expectedVersion or state.version, action,
                        "DUN01", "S", nil, characters, nil, nil, resources, "STANDARD", {}, nil)
                end
                local createdBefore = created
                local first = start("X")
                assert(first.ok and first.mutated and ledger.energy.current == 0)
                assert(created == createdBefore + 1)
                assert(ledger.appliedOps["manual-charge:X"] == true and locked == "run-" .. nextRun)
                local firstRunId = state.run.runId
                local immediate = start("X")
                assert(immediate.ok and immediate.mutated == false and immediate.run.runId == firstRunId)
                assert(start("X", 3).code == "VERSION_CONFLICT")
                assert(ledger.energy.current == 0 and created == createdBefore + 1)
                if kind == "rollback" then
                    -- A failed UOW restores both domain snapshots before the same request is retried.
                    ledger = freshLedger()
                    state = {version=3, state="NONE", lastActionId="", run={runId=""}}
                    locked = nil
                    local retried = start("X")
                    assert(retried.ok and retried.mutated and state.run.runId ~= firstRunId)
                    assert(ledger.energy.current == 0 and ledger.appliedOps["manual-charge:X"] == true)
                    return
                end
                if kind == "cancel" then
                    local refund = resources:RefundConsumedRewardCharge("manual-charge:X",
                        "manual-charge-cancel:" .. firstRunId, 100)
                    assert(refund.ok and refund.mutated and ledger.energy.current == 1)
                end
                -- ABANDON and CANCEL both close the old run and replace lastActionId with Y.
                state.version, state.state, state.lastActionId = state.version + 1, "NONE", "Y"
                state.run, locked = {runId=""}, nil
                local beforeCreated = created
                local reused = start("X")
                assert(not reused.ok and reused.code == "ACTION_ID_REUSED")
                assert(state.state == "NONE" and created == beforeCreated and locked == nil)
                assert(ledger.energy.current == (kind == "cancel" and 1 or 0))
                local fresh = start("Z")
                if kind == "cancel" then
                    assert(fresh.ok and fresh.mutated and ledger.energy.current == 0)
                else
                    assert(not fresh.ok and fresh.code == "ENERGY_EMPTY")
                end
            end
            scenario("abandon")
            scenario("cancel")
            scenario("rollback")
        """)

    def test_extra_dungeon_is_listed_selected_and_started_by_its_own_id(self):
        h = create_harness()
        h.load_class("ExpeditionDispatchUILogic", only={"LoadCatalog", "StartManual"})
        h.load_class("ExpeditionDispatchLifecycleSupportLogic", only={"Install", "GetContext", "SupportSelectGrade"})
        h.lua.execute("""
            local view = _ExpeditionDispatchUILogic
            view._T = {}
            view.Snapshot = { dungeons = {
                {dungeonId="DUN_LOW_FOREST", grade="LOWER", themeId="FOREST", enabled=true, displayName="Forest"},
                {dungeonId="DUN_LOW_FOREST_B", grade="LOWER", themeId="FOREST", enabled=true, displayName="Forest B"},
                {dungeonId="DUN_LOW_FOREST_OFF", grade="LOWER", themeId="FOREST", enabled=false, displayName="Retired"},
                {dungeonId="DUN_MYTHIC", grade="MYTHIC", themeId="FOREST", enabled=true, displayName="Mythic"},
            }, squads = {{squadId="S", memberIds={"A"}, version=1}}, squadRules={regularMemberRequired=1} }
            view.CatalogByGrade = nil
            _PresentationCopyCatalogLogic = {ContentText=function(_, _, _, name) return name end, Text=function() return "" end}
            assert(view:LoadCatalog())
            local ids = {}
            for _, row in ipairs(view.CatalogByGrade.LOWER) do table.insert(ids, row.dungeonId) end
            listed = table.concat(ids, ",")
            local savedRun = {dungeonId="DUN_LOW_FOREST_OFF", graphId="GRAPH_39_LOWER"}
            view.SelectedSquadId = "S"
            view.SelectedDungeon = view.CatalogByGrade.LOWER[2]
            view.ManualOccupied = false
            view.SessionActive = true
            view.ScreenRoot = {Enable=true}
            view.GetSquadJobLockReason = function() return "" end
            _ExpeditionDispatchBackgroundSupportLogic = {RestoreDungeonSelectionBackground=function() end, RestoreDefaultBackground=function() end}
            _IllustratedLoadingLogic = {Begin=function() end}
            _UtilLogic = {NewGuid=function() return "guid" end}
            _UIScreenStateLogic = {Navigate=function(_, action, payload)
                startedAction = action
                startedPayload = payload
            end}
            view:StartManual()
            savedDungeon = savedRun.dungeonId
            savedGraph = savedRun.graphId
            local page = {SelectedGrade="", VisibleDungeons=nil, DungeonPage=1, DungeonPageCount=1, SelectedDungeon=nil,
                Dungeon1Button={}, Dungeon2Button={}, Dungeon3Button={}, Dungeon4Button={}, Dungeon5Button={},
                LowerButton={}, IntermediateButton={}, UpperButton={}, HighestButton={}, MutationButton={},
                DetailText={Text=""}, CatalogByGrade={LOWER={}}}
            for index=1,6 do page.CatalogByGrade.LOWER[index]={dungeonId="DUN_"..index} end
            local pageContext={ Dungeon1Button=page.Dungeon1Button, Dungeon2Button=page.Dungeon2Button,
                Dungeon3Button=page.Dungeon3Button, Dungeon4Button=page.Dungeon4Button, Dungeon5Button=page.Dungeon5Button,
                LowerButton=page.LowerButton, IntermediateButton=page.IntermediateButton, UpperButton=page.UpperButton,
                HighestButton=page.HighestButton, MutationButton=page.MutationButton, DetailText=page.DetailText,
                GetCatalogByGrade=function() return page.CatalogByGrade end,
                GetSelectedGrade=function() return page.SelectedGrade end,
                SetSelectedGrade=function(value) page.SelectedGrade=value end,
                GetVisibleDungeons=function() return page.VisibleDungeons end,
                SetVisibleDungeons=function(value) page.VisibleDungeons=value end,
                SetSelectedDungeon=function(value) page.SelectedDungeon=value end,
                GetDungeonPage=function() return page.DungeonPage end,
                SetDungeonPage=function(value) page.DungeonPage=value end,
                SetDungeonPageCount=function(value) page.DungeonPageCount=value end,
                SetButtonText=function() end, RenderDungeonButton=function() end }
            _ExpeditionDispatchLifecycleSupportLogic:Install("s", pageContext)
            _ExpeditionDispatchLifecycleSupportLogic:SupportSelectGrade("s", "LOWER")
            _ExpeditionDispatchLifecycleSupportLogic:SupportSelectGrade("s", "LOWER")
            pageLast = page.VisibleDungeons[1].dungeonId
        """)
        self.assertEqual(h.lua.globals().listed, "DUN_LOW_FOREST,DUN_LOW_FOREST_B")
        payload = json.loads(h.lua.globals().startedPayload)
        self.assertEqual(h.lua.globals().startedAction, "OPEN_MANUAL")
        self.assertEqual(payload["dungeonId"], "DUN_LOW_FOREST_B")
        self.assertEqual(payload["themeId"], "FOREST")
        self.assertEqual(h.lua.globals().savedDungeon, "DUN_LOW_FOREST_OFF")
        self.assertEqual(h.lua.globals().savedGraph, "GRAPH_39_LOWER")
        self.assertEqual(h.lua.globals().pageLast, "DUN_6")

    def test_extra_dungeon_start_persists_dungeon_id_and_party_placement(self):
        h = create_harness()
        h.load_class("PlayerRunStateSupportLogic", only={"SupportStartRun", "SupportCreateManualRunRecord"})
        h.load_class("ManualExplorationLogic", only={"ConfigureDungeonSession"})
        load_neutral_personality(h)
        h.load_class("ManualExplorationRunDomainLogic", only={
            "ConfigureDungeonSession", "SupportApplyGeneratedNodeLayout"})
        h.load_class("ExplorationFrozenLayoutSupportLogic", only={"CollectNodeEncounterRefs"})
        h.lua.execute("""
            local support=_PlayerRunStateSupportLogic
            local graph={graphId="GRAPH_EXTRA", nodeOrder={"N0"}, startOrder={"N0"}}
            _DungeonCatalogLogic={
                GetDungeon=function(_, id)
                    if id=="DUN_LOW_FOREST_B" then
                        return {dungeonId=id, themeId="FOREST", grade="LOWER", enabled=true,
                            displayName="Forest B", nodeMapId="GRAPH_EXTRA"}
                    end
                end,
                GetGraph=function(_, id) return id=="GRAPH_EXTRA" and graph or nil end,
                GetGraphForPartyCount=function() return nil end,
                BuildEnvironmentDeclarationForLayout=function() return {} end
            }
            _DungeonExplorationRulesLogic={
                BuildSessionNodeLayout=function()
                    return {ok=true, graph=graph, nodeLayout={N0={encounterId=""}},
                        metadata={nodeLayoutVersion=1, nodeLayoutAlgorithmVersion=1, layoutSeed=7,
                            layoutFingerprint="fp", selectedStartNodeId="N0", roleCounts={}, restSpacing=0}}
                end,
                GetPartyMobility=function() return 1 end,
                CalculateStartingSupply=function() return 10 end,
                GetPartyExplorationModifier=function() return 0 end,
                HasPartyExplorationFlag=function() return false end
            }
            _AsyncSnapshotLogic={CopyValue=function(_, value) return value end}
            _ManualExplorationPartyDomainLogic={
                RefreshProximityIntelAfterRelocation=function() end,
                GetPartyVisionRadius=function() return 1 end
            }
            _CalendarRuleCatalogLogic={GetUtcWeekIndex=function() return 1 end}
            _MutationDifficultyPolicyLogic={BuildEnvironmentMutation=function()
                return {id="none", startingSupply=10} end}
            _ExplorationRuleCatalogLogic={
                GetInteger=function() return 1 end,
                GetThemeRules=function() return {mobilityBp=10000} end,
                GetPortOpenTick=function() return 2 end,
                GetCollapseTick=function() return 9 end
            }
            _HeadlessCombatLogic={SimRuleVersion="sim"}
            _ExplorationRunVersionLogic={RunRulesVersion="rules", GraphSchemaVersion=1, RunRuleVersion="rule"}
            _ManualExplorationLogic.BalanceVersion="bal"
            _ManualExplorationLogic.ContentVersion="content"
            _ContentBuildCatalogLogic={GetContentBundleId=function() return "bundle" end,
                GetPatchPolicyId=function() return "patch" end}
            _ExplorationJournalDomainLogic={Append=function() end}
            support.SupportValidateStartRunSquad=function()
                return {ok=true, activeSquad={squadId="S", memberIds={"A"}}, activeMemberIds={"A"},
                    snapshots={{characterId="A"}}}
            end
            support.SupportBuildManualRivalMatch=function()
                return {ownedPublic={squadId="S"}, matched={parties={}, userCount=0, npcCount=0,
                    bandCounts={LOW=0, SIMILAR=0, HIGH=0}}, partyCount=1, eligibleRivalCount=0, nowUtcMs=0}
            end
            support.SupportChargeAndLockStartRun=function()
                return {ok=true, chargeOperationId="charge-1"}
            end
            _CommerceEntitlementLogic={GetDungeonModifiers=function() return {} end}
            _ManualExplorationRivalPlunderPolicyLogic={EnsureRivalPlunderPolicy=function() return {ok=true} end}
            _SquadRuleCatalogLogic={ResolveLeagueRewardRule=function() return "" end,GetLeagueSquadId=function() return "squad_league" end}
            _ExplorationTestOverrideLogic={ConsumeInvasion=function() end}
            _UtilLogic={NewGuid=function() return "run-extra" end}
            _ManualExplorationLogic.CreateRunWithRivals=function()
                return {runId="run-extra", seed=1, playerPartyId="P", partyOrder={"P"},
                    parties={P={snapshots={{characterId="A"}}}}, environment={}, matchSummary={partyCount=1}}
            end
            local runState={
                Failure=function(_, code, version) return {ok=false, code=code, version=version} end,
                Success=function(_, run, version, mutated) return {ok=true, run=run, version=version, mutated=mutated} end,
                EncodeData=function() return "{}" end
            }
            local data={version=3, state="NONE"}
            started=support:SupportStartRun(data, nil, runState, "profile", 3, "new",
                "DUN_LOW_FOREST_B", "S", nil, nil, nil, nil, {GetData=function() return {} end},
                "STANDARD", {}, nil)
            saved=data.run
        """)
        saved = h.lua.globals().saved
        self.assertTrue(h.lua.globals().started.ok)
        self.assertEqual(saved.dungeonId, "DUN_LOW_FOREST_B")
        self.assertEqual(saved.manual.dungeonId, "DUN_LOW_FOREST_B")
        self.assertEqual(saved.manual.parties.P.nodeId, "N0")
        self.assertEqual(saved.currentNodeId, "N0")

    def test_request_start_run_defers_thin_header_and_cold_abandons_without_resimulation(self):
        """DUN01/DUN06: dispatch, RAM/header separation, deferred keys and cold cleanup.

        Catalog/layout and native storage are host ports. Entry, charge, lock, UoW,
        RAM publication, header hydration and disconnect-abandon are authored methods.
        Onboarding is skipped to isolate catalog dispatch. This case does not execute
        periodic/leave flushing, login bootstrap, combat or Maker.
        """
        import csv
        root = Path(__file__).resolve().parents[4]
        catalog_dir = root / "RootDesk/MyDesk/Data/Catalogs"
        h = create_harness()
        selections = {
            "ManualExplorationApplicationLogic": {"StartRun", "Failure", "Result"},
            "ExplorationResultCodecLogic": {"Failure", "Result"},
            "PlayerRunStateComponent": {"BuildSupportHandle", 
                "Hydrate", "GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData",
                "EncodeData", "BuildPersistenceData", "Success", "Failure", "PreflightStartRun", "StartRun",
                "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
                "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "DiscardEphemeralRuntimeDraft",
                "GetEphemeralRuntimeData", "GetAuthoritativeRunData", "PrepareEphemeralDisconnectAbandon",
                "MigrateToCurrent", "HasCompleteFrozenManualLayout", "ValidatePayload", "ValidateRunMemberIds",
                "IsNonNegativeInteger", "BuildClientRun",
                "ProjectClientManual"},
            # 43381fd4b: a committed deferred dispatch publishes its RAM runtime through this owner.
            "ManualRuntimeRecoveryLogic": {"Publish", "Blocked"},
            "PlayerRunStateSupportLogic": {
                "SupportStartRun", "SupportIsGuidedFirstRun", "SupportValidateStartRunSquad", "SupportChargeAndLockStartRun",
                "SupportBuildManualRivalMatch", "SupportCreateManualRunRecord"},
            "CharacterDataComponent": {
                "GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData", "FindCharacter",
                "GetEligibility", "SetRunLock", "BuildCombatantSnapshot", "ReconcileRunLocks",
                "IsNonNegativeInteger", "ValidatePayload", "ValidateCharacter"},
            "CharacterDataSupportLogic": {
                "FindCombatantCharacter", "BuildCombatSkillSlotContext", "BuildCombatantSnapshotCore",
                "ApplyCombatantPowerAndAppearance", "FinalizeCombatantCombatStats", "BuildCombatantSnapshot"},
            "CharacterDomainLogic": None,
            "CharacterGenerationCatalogLogic": None,
            "CharacterAvatarPartCatalogSupportLogic": None,
            "DeterministicRandomLogic": None,
            "SquadDataComponent": {"GetData", "FindSquad", "ResolveDispatchSquad"},
            "SquadRuleCatalogLogic": None,
            "PendingJobComponent": {"GetData", "CreateWorkingCopy", "HasActiveJobForCharacter"},
            "PlayerInventoryComponent": {
                "GetData", "GetEquippedStatBonuses", "GetEquippedCombatBonuses",
                "ProjectCombatSnapshot", "BuildEquipmentExplorationModifiers", "MergeExplorationModifiers",
                "BuildDungeonEquipmentView"},
            "PlayerResourceComponent": {"GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData",
                "ApplySupportPayload", "ConsumeRewardCharge", "PrepareForPersistence", "IsNonNegativeInteger"},
            "PlayerDBManagerComponent": {"SaveDomainsAtomicAndWait", "MarkDomainsDirty", "BlockUnsafeSaves"},
            "PlayerSaveCoordinatorComponent": None,
            "GameplayFactOutboxLogic": {"StageExplorationAttempt", "Stage", "PrepareDrain", "GetOperationsPolicy"},
            "PlayerGameplayFactOutboxComponent": None,
            "PlayerQuestProgressComponent": None,
            "PlayerAchievementProgressComponent": None,
            "ObjectiveProgressLogic": {"ApplyFactRecord"},
            "ObjectiveCatalogLogic": None,
            "ObjectiveProgressPayloadPolicyLogic": None,
            "LeagueSeasonRewardDomainLogic": {"ResolveMilestones"},
            "UtcSchedulePolicyLogic": None,
            "SquadRuleCatalogLogic": {"GetLeagueSquadId", "ResolveLeagueRewardRule"},
            "OperationsPolicyCatalogLogic": None,
            "LiveOpsJournalStorageLogic": None,
            "OperatorOperationReceiptLogic": {"Normalize", "ValidKey"},
            "PersistencePayloadCodecLogic": None,
            "PersistenceTextKeyCodecLogic": None,
            "PersistenceCodecAliasCatalogLogic": None,
            "PersistenceDomainRegistryLogic": None,
            "PersistenceDomainRegistrySupportLogic": None,
            "LeagueApplicationLogic": {"PreserveClaimedRunBeforeDispatch"},
            "LeagueApplicationSupportLogic": {"PreserveClaimedRunBeforeDispatch"},
            "LeagueRivalRosterLogic": {"ResolveEntryRunMatch"},
            "PendingJobSupportLogic": {"SupportCaptureEquipmentReservation"},
            "ManualExplorationLogic": {"GetPartyCountForDungeon", "BuildGeneratedRivalSnapshots",
                "CreateRunWithRivals", "ConfigureDungeonSession", "EnsureActivityToken"},
            "ManualExplorationActivityDomainLogic": None,
            "DungeonExplorationRulesSupportLogic": None,
            "ExplorationFrozenLayoutSupportLogic": None,
            "ExplorationRuleCatalogLogic": None,
            "ExplorationRuleCatalogLoaderLogic": None,
            "ExplorationRuleCatalogLoaderSupportLogic": None,
            "ExplorationRuleCatalogParseLogic": None,
            "ManualExplorationRunDomainLogic": None,
            "ExplorationPartyHpDomainLogic": None,
            "ExplorationCombatDefeatDomainLogic": None,
            "ManualExplorationPartyDomainLogic": None,
            "ManualExplorationProjectionPolicyLogic": None,
            "PlayerRunStateClientProjectionSupportLogic": None,
            "ManualExplorationNodeFunctionLedgerSupportLogic": None,
            "DimensionalInvasionDomainLogic": None,
            "TreasureChestDomainLogic": None,
            "ManualExplorationRivalPlunderPolicyLogic": None,
            "ExplorationRunQueryLogic": None,
            "FixedPointMathLogic": None,
            "ManualRewardSummaryDomainLogic": None,
            "ManualProgressionCargoSupportLogic": None,
            "AutoExplorationDecisionLogic": None,
            "RivalEncounterPolicyLogic": None,
            "AutoExplorationPolicyCatalogLogic": None,
            "AutoExplorationPolicyScalarSchemaSupportLogic": None,
            "AutoExplorationPartyIdentityLogic": None,
            "HeadlessCombatLogic": set(),
            "ExplorationRunVersionLogic": None,
            "ContentBuildCatalogLogic": None,
            "ResourceEconomyCatalogLogic": None,
            "ResourceEconomyCatalogSupportLogic": None,
            "ResourceLedgerCatalogLogic": None,
            "ValidationResultLogic": {"FailFalse"},
            "CalendarRuleCatalogLogic": None,
            "CharacterProgressionRepositoryLogic": None,
            "SkillGrowthRuleCatalogLogic": None,
            "UniqueSkillEvolutionCatalogLogic": None,
            "SkillDefinitionCatalogLogic": None,
            "SkillCompatibilityCatalogLogic": None,
            "MonsterSkillCatalogLogic": None,
            "SkillSelectionPolicyLogic": None,
            "CharacterLifecycleCatalogLogic": None,
            "PersonalityPolicyLogic": None,
            "PersonalityTagLogic": None,
            "PersonalityCatalogLogic": None,
            "CombatFormulaLogic": {"ComputeMaxHp", "ComputeAttack", "ComputeMagic"},
            "CombatDefinitionRepositoryLogic": None,
            "CombatRuntimeCatalogLogic": None,
            "CombatSkillCatalogLogic": None,
            "SkillCatalogCodecLogic": None,
            "AppearanceCodeLogic": None,
            "CharacterAppearanceGenerationSupportLogic": None,
            "AvatarEquipmentAppearanceLogic": None,
            "PresentationAssetCatalogLogic": None,
            "PlayerInventorySupportLogic": {"BuildEquippedCombatBonuses"},
            "ExplorationJournalDomainLogic": None,
            "ProjectReadinessLogic": {"EnsureReady"},
            "OperatorRestrictionLogic": {"Check"},
            "PlayerIdentityComponent": {"MatchesCurrentPlayer"},
            "DataSetManifestCatalogLogic": None,
            "SystemTextCatalogLogic": None,
            "MasterDataValueLogic": None,
        }
        for name, methods in selections.items():
            h.load_class(name, methods)
        tables = {}

        def dataset(name):
            if name not in tables:
                with (catalog_dir / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
                    entries = list(csv.DictReader(stream))
                tables[name] = h.lua.table_from({
                    "GetRowCount": lambda _, count=len(entries): count,
                    "GetCell": lambda _, index, column, rows=entries: rows[index - 1].get(column, ""),
                })
            return tables[name]

        g = h.lua.globals()
        g._DataService = h.lua.table_from({"GetTable": lambda _, name: dataset(name)})
        g._GameDataRepositoryLogic = h.lua.table_from({"GetTable": lambda _, name: dataset(name)})
        numbers = {}
        with (catalog_dir / "PlayerResourceRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] == "true":
                    numbers[row["ruleId"]] = int(row["numberValue"])
        self.assertGreaterEqual(numbers["ENERGY_COST_PER_EXPEDITION"], 1)
        g.energyCost = numbers["ENERGY_COST_PER_EXPEDITION"]
        g.energyMax = numbers["ENERGY_MAX"]
        g.energyRechargeInterval = numbers["ENERGY_RECHARGE_INTERVAL_MS"]
        h.lua.execute(r"""
            observedLogs = {}
            function log(message) table.insert(observedLogs, tostring(message)) end
            function log_error(message) table.insert(observedLogs, "ERR " .. tostring(message)) end
            function wait() end
            assert(_PersistenceRuntimePolicyCatalogLogic:EnsureLoaded())
            _PresentationAssetCatalogLogic.IsServer = function() return true end
            _MonsterSkillCatalogLogic.IsServer = function() return true end
            _ExplorationRuleCatalogLogic.GetCollapseTick = function() return 9 end
            _ExplorationRuleCatalogLogic.GetPortOpenTick = function() return 2 end
            assert(_ResourceEconomyCatalogLogic:EnsureLoaded())
            assert(_CalendarRuleCatalogLogic:EnsureLoaded())
            assert(_CharacterProgressionRepositoryLogic:EnsureLoaded())
            assert(_SkillGrowthRuleCatalogLogic:EnsureLoaded())
            assert(_CharacterLifecycleCatalogLogic:EnsureLoaded())
            assert(_DataSetManifestCatalogLogic:GetDeclaredMinimum("PersistenceDomainData") >= 1)
            assert(_PersistenceDomainRegistryLogic:EnsureLoaded())
            _HeadlessCombatLogic.IsReady = true
            _ProjectReadinessLogic.IsReady = true
            local graph = {graphId="GRAPH_EXTRA", nodeOrder={"N0", "N1"}, startOrder={"N0", "N1"},
                adjacency={N0={"N1"}, N1={"N0"}}}
            -- This synthetic two-node dungeon has no authored boss pool.
            _DungeonContentRepositoryLogic={GetDungeonMonsterPool=function(_,id,tier)
                assert(id=='DUN_LOW_FOREST_B' and tier=='BOSS');return {}
            end}
            local dungeon = {dungeonId="DUN_LOW_FOREST_B", themeId="FOREST", grade="LOWER", enabled=true,
                displayName="Forest B", nodeMapId="GRAPH_EXTRA", partyCount=1, recommendedPower=1}
            _DungeonCatalogLogic = {
                GetDungeon=function(_, id)
                    if id == dungeon.dungeonId then return dungeon end
                end,
                GetGraph=function(_, id) return id == "GRAPH_EXTRA" and graph or nil end,
                GetGraphForPartyCount=function() return graph end,
                BuildEnvironmentDeclarationForLayout=function() return {} end,
                BuildEnvironmentDeclaration=function() return {} end
            }
            _DungeonExplorationRulesLogic = {
                BuildSessionNodeLayout=function()
                    return {ok=true, graph=graph, nodeLayout={N0={encounterId=""}, N1={encounterId=""}},
                        metadata={nodeLayoutVersion=1, nodeLayoutAlgorithmVersion=1, layoutSeed=7,
                            layoutFingerprint="fp-extra", selectedStartNodeId="N0", roleCounts={}, restSpacing=0}}
                end,
                GetPartyMobility=function() return 1 end,
                GetPortSenseRadius=function() return 1 end,
                CalculateStartingSupply=function() return 10 end,
                GetPartyExplorationModifier=function() return 0 end,
                HasPartyExplorationFlag=function() return false end
            }
            _MutationDifficultyPolicyLogic = _MutationDifficultyPolicyLogic or {}
            _SharedEndgameStorageLogic = {QueryDungeonSnapshots=function() return {ok=true, code="EMPTY", snapshots={}} end,
                PublishSnapshot=function() return {ok=true, code="PORT"} end}
            _SharedStoragePolicyCatalogLogic = {GetInteger=function() return 1 end}
            _ExplorationTestOverrideLogic = {ConsumeInvasion=function() end}
            _CommerceEntitlementLogic = {GetDungeonModifiers=function() return {} end}
            _AsyncSnapshotLogic = {
                Publish=function(_, source, nowUtcMs) return {schemaVersion=2, snapshotId="snapshot:owner",
                    publicOwnerId=source.publicOwnerId, combatants=source.combatants, power=source.power,
                    createdAtUtcMs=nowUtcMs} end,
                BuildDungeonAnchoredMatch=function() return {parties={}, userCount=0, npcCount=0,
                    bandCounts={LOW=0, SIMILAR=0, HIGH=0}} end,
                CopyValue=function(_, value) return value end
            }
            _LiveOpsObservationLogic = {ObserveCommit=function() end}
            _LiveOpsAnalyticsLogic = {ObserveCommit=function() end}
            _OperatorPlayerDirectoryLogic = {NoteAccountChanged=function() end}
            local function character(id)
                return {characterId=id, displayName=id, baseName=id, templateId="tpl", promotion=0, level=1,
                    exp=0, overflowExp=0, potential=0, ability=6,
                    stats={str=1, agi=1, int=1, vit=1, sense=1, luck=1},
                    skillSlots={slot1="", slot2="", slot3="", slot4="", slot5=""},
                    uniqueSkillId="unique_v2_ignition", uniqueSkillLevel=1,
                    growthPolicy={kind="BALANCED"}, injury={severity="NONE", healCompleteAtUtcMs=0},
                    runLockId="", instructorId="", equipmentVersion=0, skillFailStreak=0,
                    skillFragments=0, retired=false, appearance={}}
            end
            local characterJson = _HttpService:JSONEncode({schemaVersion=2, dataVersion=1,
                characters={character("A"), character("B"), character("C")}})
            local squadJson = _HttpService:JSONEncode({schemaVersion=1, dataVersion=1,
                squads={{squadId="S", memberIds={"A","B","C"}, version=1}}})
            local resourceJson = _HttpService:JSONEncode({schemaVersion=4, dataVersion=1, gold=0,
                wallet=_ResourceEconomyCatalogLogic:BuildInitialWallet(),
                energy={current=energyMax, max=energyMax, nextRechargeAtUtcMs=0,
                    rechargeIntervalMs=energyRechargeInterval},
                appliedOps={schemaVersion=1}, appliedOpOrder={"__ORDER_SENTINEL__"},
                financialOps={schemaVersion=1}, energySpendAmounts={schemaVersion=1},
                energyRefunds={schemaVersion=1},
                progressionPity={schemaVersion=1, midPromotionSealFailures=0, highAscensionCoreFailures=0},
                tutorialState={schemaVersion=1, flowId="INTRO", stepId="START", completed=false,
                    skipped=true, grantGeneration=1, rewardGranted=false},
                audioSettings={schemaVersion=1, masterVolume=1, bgmVolume=1, sfxVolume=1},
                displaySettings={schemaVersion=1, reducedMotion=false},
                convenience={schemaVersion=1, monthlyPass={expiresAtUtcMs=0, lastDailyGrantDay=-1},
                    cosmetics={schemaVersion=1}, champions={schemaVersion=1,
                        titles={schemaVersion=1}, claims={schemaVersion=1}}}})
            local runJson = _HttpService:JSONEncode({schemaVersion=1, ownerProfileCode="profile-1",
                version=3, state="NONE", dataVersion=1, run={runId=""}})
            local pendingJson = _HttpService:JSONEncode({schemaVersion=1, jobs={schemaVersion=1}})
            local inventoryJson = _HttpService:JSONEncode({schemaVersion=1, items={}, equippedByCharacter={}})
            characters = setmetatable({PayloadJson=characterJson, CachedJson="", CachedData=nil},
                {__index=_CharacterDataComponent})
            squads = setmetatable({PayloadJson=squadJson, CachedJson="", CachedData=nil}, {__index=_SquadDataComponent})
            resources = setmetatable({PayloadJson=resourceJson, CachedJson="", CachedData=nil},
                {__index=_PlayerResourceComponent})
            runState = setmetatable({PayloadJson=runJson, CachedJson="", CachedData=nil, _T={}},
                {__index=_PlayerRunStateComponent})
            pending = setmetatable({PayloadJson=pendingJson, CachedJson="", CachedData=nil},
                {__index=_PendingJobComponent})
            inventory = setmetatable({PayloadJson=inventoryJson, CachedJson="", CachedData=nil},
                {__index=_PlayerInventoryComponent})
            manager = setmetatable({LoadComplete=true, LoadSucceeded=true, RequestReady=true, LoadAttempt=1,
                BlockUnsafeSaves=function(self, reason) self.blocked = reason end},
                {__index=_PlayerDBManagerComponent})
            coordinator = _PlayerSaveCoordinatorComponent
            coordinator._T = {accountLayout={bundles={}, confirmed={}}}
            identity = setmetatable({OwnerProfileCode="profile-1", Entity=nil}, {__index=_PlayerIdentityComponent})
            bridge = setmetatable({SecurityReady=true, _T={}, Entity=nil, LastResultOk=false, LastResultCode=""},
                {__index=_GameRequestBridgeComponent})
            bridge.ReceiveVersionedResult = function(self, operation, ok, code, messageKey, payloadJson)
                self.LastResultOk = ok
                self.LastResultCode = code
                self.LastPayloadJson = payloadJson
            end
            outbox=_PlayerGameplayFactOutboxComponent
            quests=_PlayerQuestProgressComponent
            achievements=_PlayerAchievementProgressComponent
            for _,component in ipairs({outbox,quests,achievements}) do
                component:Hydrate(component:BuildDefaultPayload())
            end
            _OperationalFlagLogic={IsFeatureEnabled=function()return true end}
            owner = {Id="owner-1", PlayerComponent={UserId="user-1", ProfileCode="profile-1"},
                GetComponent=function(_, name)
                    if name == "script.PlayerCoreDataComponent" then
                        return {GetOrCreatePublicOwnerId=function() return "public-owner" end,
                            GetExpeditionProgression=function() return {level=1} end}
                    end
                    if name == "script.PlayerGameplayFactOutboxComponent" then return outbox end
                    if name == "script.PlayerQuestProgressComponent" then return quests end
                    if name == "script.PlayerAchievementProgressComponent" then return achievements end
                    if name == "script.PlayerRunStateComponent" then return runState end
                    if name == "script.SquadDataComponent" then return squads end
                    if name == "script.CharacterDataComponent" then return characters end
                    if name == "script.PlayerInventoryComponent" then return inventory end
                    if name == "script.PendingJobComponent" then return pending end
                    if name == "script.PlayerResourceComponent" then return resources end
                    if name == "script.PlayerDBManagerComponent" then return manager end
                    if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
                    if name == "script.PlayerIdentityComponent" then return identity end
                    if name == "script.GameRequestBridgeComponent" then return bridge end
                end}
            identity.Entity = owner
            manager.Entity = owner
            bridge.Entity = owner
            coordinator.Entity = owner
            runState.Entity = owner
            runState:EnsureEphemeralRuntimeState()
            characters.Entity = owner
            outbox.Entity=owner;quests.Entity=owner;achievements.Entity=owner
            resources.Entity = owner
            _UserService = {LocalPlayer=nil, GetUserEntityByUserId=function(_, id)
                return id == "user-1" and owner or nil end}
            senderUserId = "user-1"
            stored = {}
            nativeWriteCalls = 0
            saveReasons = {}
            storage = {
                BatchSetAndWait=function(_, values)
                    nativeWriteCalls = nativeWriteCalls + 1
                    local keys = {}
                    for key, raw in pairs(values) do stored[key] = raw; table.insert(keys, key) end
                    return 0, keys
                end
            }
            storage.TransactSetByInfoAndWait = function(_, values)
                local plain = {}
                for info, raw in pairs(values) do plain[info.Key] = raw end
                local code, keys = storage:BatchSetAndWait(plain)
                local infos = {}
                for _, key in ipairs(keys) do table.insert(infos, {Key=key}) end
                return code, infos
            end
            _DataStorageService = {GetUserDataStorage=function(_, profile)
                assert(profile == "profile-1")
                return storage
            end}
            DataStorageKeyInfo = function(key) return {Key=key, Tag=""} end
            local nativeMark = coordinator.MarkDomainsDirty
            coordinator.MarkDomainsDirty = function(self, keys)
                nativeMark(self, keys)
                table.insert(saveReasons, "MARK")
            end
            coordinator:Initialize()
            local beforeEnergy = resources:CreateWorkingCopy().energy.current
            _GameRequestBridgeExplorationLogic:RequestStartRun(bridge, 3, "start-extra-dungeon",
                "STANDARD", "DUN_LOW_FOREST_B", "S")
            startedCode = bridge.LastResultCode
            startedOk = bridge.LastResultOk
            startedPayload = bridge.LastPayloadJson
            afterEnergy = resources:CreateWorkingCopy().energy.current
            active = runState:GetData()
            runtime = runState:GetEphemeralRuntimeData(active.run.runId)
            assert(runtime ~= nil and runtime.run.manual ~= nil)
            headerValid = runState:ValidatePayload()
            headerModel = active.run.storageModel
            headerHasProgress = active.run.manual ~= nil or active.run.seed ~= nil or active.run.pendingBattle ~= nil
            dirtyKeys = coordinator:GetDirtyKeys()
            deferredKeys = table.concat(dirtyKeys, ",")
            savedRunId = active.run and active.run.dungeonId or nil
            savedRunActualId = active.run and active.run.runId or nil
            savedLocks = {}
            for _, character in ipairs(characters:GetData().characters or {}) do
                table.insert(savedLocks, character.runLockId)
            end
            savedNode = runtime.run.currentNodeId
            savedManualNode = runtime.run.manual.parties[runtime.run.manual.playerPartyId].nodeId
            savedBytes = runState.PayloadJson
            -- A deferred dispatch must still leave its exact changed aggregates dirty.
            wroteActive = stored.ActiveRun ~= nil
            dispatchWriteCalls = nativeWriteCalls
            dispatchBlocked = manager.blocked
            dungeon.enabled = false
            -- A fresh Entity has no RAM record. Migration and active-header cleanup
            -- must not invoke the replay/simulation ports used by recovery.
            resimulationCalls = 0
            local function forbiddenSimulation()
                resimulationCalls = resimulationCalls + 1
                error("Stage3 cold active header must not simulate or replay")
            end
            _HeadlessCombatLogic.RunBattle = forbiddenSimulation
            _HeadlessCombatLogic.InitializeBattleState = forbiddenSimulation
            _AutoExplorationSimulationLogic = {SimulateWithFrozenSnapshot=forbiddenSimulation,
                CreateInitialLiveSession=forbiddenSimulation, AdvanceLiveSession=forbiddenSimulation}
            local cold = setmetatable({PayloadJson="", CachedJson="", CachedData=nil, _T={}},
                {__index=_PlayerRunStateComponent})
            cold.Entity = {Id="cold-owner-1"}
            cold:Hydrate(savedBytes)
            local migrated = cold:MigrateToCurrent()
            local coldData = cold:GetData()
            coldDungeon = coldData.run and coldData.run.dungeonId or nil
            coldNode = coldData.run and coldData.run.manual
                and coldData.run.manual.parties[coldData.run.manual.playerPartyId].nodeId or nil
            coldHasRuntime = cold:GetAuthoritativeRunData(savedRunActualId) ~= nil
            coldReward = coldData.run.rewardAmount
            local energyBeforeCleanup = resources:CreateWorkingCopy().energy.current
            local walletBeforeCleanup = resources.PayloadJson
            coldAbandoned = cold:PrepareEphemeralDisconnectAbandon()
            coldClosed = cold:GetData()
            coldClosureKind = coldClosed.lastEphemeralClosure.kind
            coldState = coldClosed.state
            coldRunId = coldClosed.run.runId
            coldCleanupChangedWallet = resources.PayloadJson ~= walletBeforeCleanup
            coldCleanupRefund = resources:CreateWorkingCopy().energy.current - energyBeforeCleanup
            coldBytes = cold.PayloadJson
            local duplicateCleanup = cold:PrepareEphemeralDisconnectAbandon()
            coldCleanupDuplicateChanged = duplicateCleanup.changed
            coldCleanupDuplicateUnchanged = cold.PayloadJson == coldBytes
            -- A synthetic terminal fence isolates the preservation gate; this case does not write/recover the draft.
            local fencedHeader = _HttpService:JSONDecode(savedBytes)
            fencedHeader.state = "FINISHED_UNCLAIMED"
            fencedHeader.run.state = "FINISHED_UNCLAIMED"
            fencedHeader.run.settlementDraftStorageKey = "manual-settlement-draft:exact-run"
            local terminalCold = setmetatable({PayloadJson="", CachedJson="", CachedData=nil, _T={}},
                {__index=_PlayerRunStateComponent})
            terminalCold.Entity = {Id="cold-terminal-owner"}
            terminalCold:Hydrate(_HttpService:JSONEncode(fencedHeader))
            local fencedBytes = terminalCold.PayloadJson
            terminalPreserved = terminalCold:PrepareEphemeralDisconnectAbandon()
            terminalBytesUnchanged = terminalCold.PayloadJson == fencedBytes
            local freshJson = runJson
            local fresh = setmetatable({PayloadJson=freshJson, CachedJson="", CachedData=nil, _T={}},
                {__index=_PlayerRunStateComponent})
            runState = fresh
            fresh.Entity = owner
            local energyBeforeRefusal = resources:CreateWorkingCopy().energy.current
            _GameRequestBridgeExplorationLogic:RequestStartRun(bridge, 3, "start-disabled-dungeon",
                "STANDARD", "DUN_LOW_FOREST_B", "S")
            refusedCode = bridge.LastResultCode
            refusedOk = bridge.LastResultOk
            energyAfterRefusal = resources:CreateWorkingCopy().energy.current
            coldUnchanged = cold.PayloadJson == coldBytes
            energySpent = beforeEnergy - afterEnergy
            refusalSpent = energyBeforeRefusal - energyAfterRefusal
            migrateOk = migrated.ok
            -- Control the UoW save-failure boundary independently of the deferred RPC:
            -- forceSave must override deferKeys and restore the captured payload on failure.
            local guardTarget = {PayloadJson="changed",
                RestorePayload=function(self, value) self.PayloadJson=value end}
            forcedSaveCalls = 0
            forcedDirtyKeys = nil
            local guardManager = {
                MarkDomainsDirty=function(_, keys) forcedDirtyKeys=keys end,
                SaveDomainsAtomicAndWait=function(_, keys, reason)
                    forcedSaveCalls = forcedSaveCalls + 1
                    assert(#keys == 1 and keys[1] == "Resources" and reason == "FIXTURE_FORCE_SAVE")
                    return false
                end}
            forcedResult = _PersistenceUnitOfWorkLogic:Commit({ok=true, manager=guardManager,
                entries={{target=guardTarget, domainKey="Resources", payloadJson="before"}}},
                {reason="FIXTURE_FORCE_SAVE", forceSave=true, deferKeys={"Resources"}})
            forcedPayloadAfter = guardTarget.PayloadJson
            dispatchLogged = false
            for _, line in ipairs(observedLogs) do
                if string.find(line, "COMMIT_DEFERRED reason=MANUAL_DISPATCH", 1, true) then dispatchLogged = true end
            end
        """)
        g = h.lua.globals()
        self.assertTrue(g.startedOk, (g.startedCode, list(g.observedLogs.values())))
        self.assertEqual(g.startedCode, "OK")
        self.assertEqual(g.savedRunId, "DUN_LOW_FOREST_B")
        self.assertEqual([g.savedLocks[i] for i in range(1, 4)], [g.savedRunActualId] * 3)
        self.assertEqual(g.savedNode, "N0")
        self.assertEqual(g.savedManualNode, "N0")
        self.assertEqual(g.energySpent, g.energyCost)
        self.assertFalse(g.wroteActive)
        self.assertEqual(g.dispatchWriteCalls, 0)
        self.assertIsNone(g.dispatchBlocked)
        self.assertTrue(g.headerValid)
        self.assertEqual(g.headerModel, "EPHEMERAL_RUN_V1")
        self.assertFalse(g.headerHasProgress)
        # 2026-10-16: daily attempt missions count at settlement, so dispatch touches no objective domain.
        self.assertEqual(set(g.deferredKeys.split(",")), {"ActiveRun", "Characters", "Resources"})
        self.assertEqual(len(g.dirtyKeys), 3)
        self.assertIsNone(g.quests.GetData(g.quests).facts.DUNGEON_ENTER)
        self.assertIsNone(g.outbox.GetData(g.outbox).receipts["exploration-start:MANUAL:" + g.savedRunActualId])
        self.assertTrue(g.dispatchLogged)
        self.assertTrue(g.migrateOk)
        self.assertEqual(g.coldDungeon, "DUN_LOW_FOREST_B")
        self.assertIsNone(g.coldNode)
        self.assertFalse(g.coldHasRuntime)
        self.assertEqual(g.coldReward, 0)
        self.assertTrue(g.coldAbandoned.ok)
        self.assertTrue(g.coldAbandoned.changed)
        self.assertEqual(g.coldAbandoned.runId, g.savedRunActualId)
        self.assertEqual(g.coldClosureKind, "DISCONNECT_ABANDON")
        self.assertEqual(g.coldState, "NONE")
        self.assertEqual(g.coldRunId, "")
        self.assertFalse(g.coldCleanupChangedWallet)
        self.assertEqual(g.coldCleanupRefund, 0)
        self.assertFalse(g.coldCleanupDuplicateChanged)
        self.assertTrue(g.coldCleanupDuplicateUnchanged)
        self.assertEqual(g.resimulationCalls, 0)
        self.assertTrue(g.terminalPreserved.ok)
        self.assertTrue(g.terminalPreserved.preserved)
        self.assertFalse(g.terminalPreserved.changed)
        self.assertTrue(g.terminalBytesUnchanged)
        self.assertFalse(g.refusedOk)
        self.assertEqual(g.refusedCode, "DUNGEON_INVALID")
        self.assertEqual(g.refusalSpent, 0)
        self.assertTrue(g.coldUnchanged)
        self.assertEqual(g.nativeWriteCalls, 0)
        self.assertFalse(g.forcedResult.ok)
        self.assertEqual(g.forcedResult.code, "SAVE_FAILED")
        self.assertEqual(g.forcedSaveCalls, 1)
        self.assertEqual([g.forcedDirtyKeys[i] for i in range(1, 2)], ["Resources"])
        self.assertEqual(g.forcedPayloadAfter, "before")


if __name__ == "__main__":
    unittest.main(verbosity=2)
