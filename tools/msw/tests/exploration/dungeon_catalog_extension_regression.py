"""Server and dispatch paths for an extra dungeon in an existing grade and theme."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class DungeonCatalogExtension(unittest.TestCase):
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

    def test_extra_dungeon_is_listed_selected_and_started_by_its_own_id(self):
        h = create_harness()
        h.load_class("ExpeditionDispatchUILogic", only={"LoadCatalog", "StartManual"})
        h.load_class("ExpeditionDispatchLifecycleSupportLogic", only={"SupportSelectGrade"})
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
            _ExpeditionDispatchBackgroundSupportLogic = {RestoreDungeonSelectionBackground=function() end}
            _IllustratedLoadingLogic = {Begin=function() end}
            _UtilLogic = {NewGuid=function() return "guid" end}
            _UIScreenStateLogic = {Navigate=function(_, action, payload)
                startedAction = action
                startedPayload = payload
            end}
            view:StartManual()
            savedDungeon = savedRun.dungeonId
            savedGraph = savedRun.graphId
            local page = {SelectedGrade="", VisibleDungeons=nil, DungeonPage=1,
                Dungeon1Button={}, Dungeon2Button={}, Dungeon3Button={}, Dungeon4Button={}, Dungeon5Button={},
                LowerButton={}, IntermediateButton={}, UpperButton={}, HighestButton={}, MutationButton={},
                DetailText={Text=""}, CatalogByGrade={LOWER={}}}
            for index=1,6 do page.CatalogByGrade.LOWER[index]={dungeonId="DUN_"..index} end
            page.SetButtonText=function() end
            page.RenderDungeonButton=function() end
            _ExpeditionDispatchLifecycleSupportLogic.GetRegisteredView=function() return page end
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
