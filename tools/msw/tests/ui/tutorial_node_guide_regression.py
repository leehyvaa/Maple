"""Guided first dungeon: node first-arrival films, the move-node message step and the rest-node rig.

Runs the authored TutorialStepData / FeatureIntroCardData / HelpOverlayData catalogs, ManualNodeGuideLogic,
FeatureIntroCardLogic's trigger queue and the server PlaceRestNearStart layout swap in Lua 5.4.
Since 2026-10-05 each card names a help film (helpKey); film geometry and dungeon generation are outside.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

CATALOGS = ROOT / "RootDesk/MyDesk/Data/Catalogs"


def read_rows(name):
    with (CATALOGS / name).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


class TutorialNodeGuideRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')  # 2026-10-16 clock delta / live auto ports
        self.lua = self.h.lua
        self.tables = {"TutorialStepData": read_rows("TutorialStepData.csv"),
                       "FeatureIntroCardData": read_rows("FeatureIntroCardData.csv"),
                       "HelpOverlayData": read_rows("HelpOverlayData.csv")}
        self.install_data()
        self.h.load_class("UIPresentationFeatureCatalogLogic", {"BuildTutorialCatalog", "BuildIntroCardCatalog",
                                                               "BuildHelpOverlayCatalog"})
        self.h.load_class("FeatureIntroCardLogic", {"PendingCardKey", "IsShowable", "RaiseTrigger", "HelpKeyOf",
                                                    "PublishGateState"})
        self.h.load_class("ManualNodeGuideLogic", {"ObserveNode", "TriggerForNodeType", "ObserveRenderedPayload",
                                                   "ObserveVitalsPayload"})
        self.lua.execute("""
            published = {}
            _UIPresentationEventBusLogic = { Publish = function(_, topic, action, payload)
                table.insert(published, topic .. ":" .. action .. ":" .. payload) end }
            _UIScreenStateLogic = { CurrentScreen = "MANUAL_DUNGEON" }
            _OnboardingPresentationGateLogic = {}
            fixture_live_job = false
            _LiveAutoExplorationHandoffLogic = { HasLiveJob = function() return fixture_live_job end }
            local cards = _FeatureIntroCardLogic
            cards.SnapshotReady = true
            cards.Catalog = _UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog()
            assert(cards.Catalog ~= nil, "FeatureIntroCardData failed catalog validation")
            cards.SeenCards, cards.PendingTriggers = {}, {}
        """)

    def install_data(self):
        rows_by_name = self.tables
        datasets = {name: self.lua.table_from({
            "GetRowCount": lambda _, rows=rows: len(rows),
            "GetCell": lambda _, index, column, rows=rows: rows[index - 1].get(column, ""),
        }) for name, rows in rows_by_name.items()}
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": lambda _, name: datasets.get(name)})

    def test_first_run_steps_point_at_low_forest_then_only_tell_to_move(self):
        self.lua.execute("""
            local catalog = _UIPresentationFeatureCatalogLogic:BuildTutorialCatalog()
            assert(catalog ~= nil, "TutorialStepData failed catalog validation")
            local byId = {}
            for _, step in ipairs(catalog.stepsByFlow.FLOW_MAIN) do byId[step.stepId] = step end
            local select = byId.SELECT_DUNGEON
            assert(select.targetKey == "DISPATCH.DUNGEON:DUN_LOW_FOREST", select.targetKey)
            assert(select.expectedAction == "DISPATCH_DUNGEON_SELECTED:DUN_LOW_FOREST", select.expectedAction)
            local move = byId.MOVE_NODE
            assert(move.requiredScreen == "MANUAL_DUNGEON" and move.targetKey == "MESSAGE:MANUAL.NODE_ACTIONS")
            assert(move.completionMode == "SIGNAL" and move.expectedAction == "MANUAL_PARTY_MOVED")
            assert(catalog.stepIndexById["FLOW_MAIN:MOVE_NODE"] + 1 == catalog.stepIndexById["FLOW_MAIN:FINISH_FIRST_RUN"])
            assert(catalog.stepIndexById["FLOW_MAIN:CONFIRM_MEMBERS"] + 1 == catalog.stepIndexById["FLOW_MAIN:MOVE_NODE"])
        """)

    def test_message_anchor_cannot_require_a_click(self):
        for row in self.tables["TutorialStepData"]:
            if row["stepId"] == "MOVE_NODE":
                row["completionMode"] = "TARGET_CLICK"
        self.lua.execute("""
            assert(_UIPresentationFeatureCatalogLogic:BuildTutorialCatalog() == nil,
                "a message-only anchor has nothing to click")
        """)

    def test_node_cards_are_hosted_by_the_dungeon_and_never_open_on_entry(self):
        self.lua.execute("""
            local catalog = _FeatureIntroCardLogic.Catalog
            for _, key in ipairs({ "NODE_RANDOM", "NODE_REST", "NODE_MONSTER", "NODE_EVENT", "LOW_HP", "SUPPLY_EMPTY" }) do
                local card = catalog.cardsByKey[key]
                assert(card ~= nil, key)
                assert(card.hostScreen == "MANUAL_DUNGEON", key .. " host " .. tostring(card.hostScreen))
                assert(#card.pages == 1 and _FeatureIntroCardLogic:HelpKeyOf(key) == card.screen, key .. " shows its own film")
            end
            assert(catalog.cardsByKey.NODE_COOLDOWN == nil, "cooldown is explained inside every node film")
            assert(catalog.cardKeyByScreen["MANUAL_DUNGEON:NODE_FARMING"] == "NODE_RESOURCE")
            -- 2026-10-18: the mining film only repeated the bag/loot film shown after the first battle.
            assert(#catalog.cardsByKey.NODE_RESOURCE.pages == 0, "mining film is retired")
            local mutation = catalog.cardsByKey.DUNGEON_MUTATION
            assert(mutation ~= nil and mutation.hostScreen == "DUNGEON_EXPEDITION" and #mutation.pages == 1)
            assert(#catalog.cardsByKey.DUNGEON_BASICS.pages == 0, "upfront dungeon card is retired")
            assert(_FeatureIntroCardLogic:HelpKeyOf("DUNGEON_BASICS") == "", "a disabled card has no film")
            assert(_FeatureIntroCardLogic:PendingCardKey() == "", "entering the dungeon opens nothing by itself")
        """)

    def test_every_enabled_card_names_a_film_with_callouts(self):
        self.lua.execute("""
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            assert(films ~= nil, "HelpOverlayData failed catalog validation")
            -- A LIGHT part is only a cut-out and takes no frame/label slot (HelpOverlayLogic.OpenHelp).
            local function slots(film)
                local count = 0
                for _, callout in ipairs(film.callouts) do if callout.kind ~= "LIGHT" then count = count + 1 end end
                return count
            end
            for key, card in pairs(_FeatureIntroCardLogic.Catalog.cardsByKey) do
                local helpKey = _FeatureIntroCardLogic:HelpKeyOf(key)
                if #card.pages > 0 then
                    assert(films[helpKey] ~= nil and #films[helpKey].callouts > 0, key .. " -> " .. helpKey)
                    assert(slots(films[helpKey]) <= 8, helpKey .. " exceeds the 8 callout slots")
                end
            end
            for key, film in pairs(films) do assert(slots(film) <= 8, key .. " exceeds the 8 callout slots") end
        """)

    def test_grouped_and_tagged_film_parts(self):
        # 2026-10-10: the tactical buttons share one frame with an arrowed note each (2026-10-11: 야영하기 left the
        # menu for Action1Button, so its note points there and the frame holds ambush/trace; 야영하기 has its own
        # frame since its note pointed into the shade); the scout ticket chips carry a one-line name; footprint,
        # rival and boss films frame a runtime marker through its hidden template.
        self.lua.execute("""
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            local kinds = {}
            for _, callout in ipairs(films["MANUAL_DUNGEON:TACTICAL"].callouts) do table.insert(kinds, callout.kind) end
            -- 2026-10-20: 보급하기 (only at a rest node whose supply was declined) joins the menu frame with its own note.
            assert(table.concat(kinds, ",") == "FRAME,FRAME,NOTE,NOTE,NOTE,NOTE", table.concat(kinds, ","))
            local tactical = films["MANUAL_DUNGEON:TACTICAL"].callouts
            assert(string.find(tactical[1].targetPath, "CommandPanel/TacticalSupplyBtn", 1, true), tactical[1].targetPath)
            assert(string.match(tactical[6].targetPath, "CommandPanel/TacticalSupplyBtn$")
                and tactical[6].titleKey == "ui.p2.common.help.tactical.supply.title", tactical[6].targetPath)
            -- The map film lights the landmark toggles its copy mentions (2026-10-20), without using a slot.
            local lit = nil
            for _, callout in ipairs(films.MANUAL_DUNGEON.callouts) do
                if string.match(callout.targetPath, "MapPanel/LandmarkToggles$") then lit = callout end
            end
            assert(lit ~= nil and lit.kind == "LIGHT", "the landmark toggles are lit in the map film")
            assert(not string.find(tactical[1].targetPath, "TacticalCampBtn", 1, true), tactical[1].targetPath)
            assert(not string.find(tactical[1].targetPath, "Action1Button", 1, true), "the camp frame is its own hole")
            assert(string.match(tactical[2].targetPath, "CommandPanel/Action1Button$"), tactical[2].targetPath)
            assert(string.find(tactical[3].targetPath, "CommandPanel/Action1Button", 1, true)
                and tactical[3].titleKey == "ui.p2.common.help.tactical.camp.title", tactical[3].targetPath)
            local tags = 0
            for _, callout in ipairs(films.SCOUT.callouts) do
                if callout.kind == "TAG" then tags = tags + 1 assert(callout.bodyKey == "") end
            end
            assert(tags == 2)
            for _, key in ipairs({ "FOOTPRINT", "RIVAL_SPOTTED", "BOSS_SIGHTED" }) do
                assert(_FeatureIntroCardLogic.Catalog.cardsByKey[key].hostScreen == "MANUAL_DUNGEON", key)
                assert(#films["MANUAL_DUNGEON:" .. key].covers == 5, key)
            end
        """)
        rows = self.tables["HelpOverlayData"]
        callout = next(row for row in rows if row["rowKind"] == "CALLOUT")
        original = dict(callout)
        # A tag is a title only; a light or frame carries no copy.
        for bad in ({"rowKind": "TAG"}, {"rowKind": "LIGHT"}, {"rowKind": "FRAME"}):
            callout.update(original)
            callout.update(bad)
            self.lua.execute("assert(_UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog() == nil)")
        callout.update(original)

    def test_popup_and_battle_cards_are_hosted_where_their_popup_opens(self):
        self.lua.execute("""
            local catalog = _FeatureIntroCardLogic.Catalog
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            local hosts = { CHOICE_FARMING = "MANUAL_DUNGEON", CHOICE_REST = "MANUAL_DUNGEON", CHOICE_MONSTER = "MANUAL_DUNGEON",
                DUNGEON_TIME = "MANUAL_DUNGEON", ENCOUNTER = "MANUAL_DUNGEON", TACTICAL = "MANUAL_DUNGEON",
                BOSS_SIGHTED = "MANUAL_DUNGEON", PLACEMENT = "NODE", PLUNDER = "REWARD_SUMMARY" }
            for key, host in pairs(hosts) do
                local card = catalog.cardsByKey[key]
                assert(card ~= nil and card.hostScreen == host and #card.pages == 1, key)
            end
            -- Arrival popups point at their Yes button and keep it pressable (one ACTION per film); the whole popup
            -- stays lit around it so its text reads through the film (LIGHT, 2026-10-10).
            for _, key in ipairs({ "CHOICE_FARMING", "CHOICE_REST", "CHOICE_MONSTER" }) do
                local film = films["MANUAL_DUNGEON:" .. key]
                assert(film.callouts[1].action == true, key)
                assert(string.find(film.callouts[1].targetPath, "NodeFunctionChoiceRoot/Window/YesButton", 1, true), key)
                assert(string.find(film.callouts[2].targetPath, "NodeFunctionChoiceRoot/Window", 1, true), key)
                if key == "CHOICE_REST" then
                    -- 2026-10-11 first rest arrival: the popup and the food gauge are both framed.
                    assert(#film.callouts == 3 and film.callouts[2].kind == "FRAME" and film.callouts[3].kind == "FRAME", key)
                    assert(string.match(film.callouts[3].targetPath, "HeaderStatus/SupplyChip$"), film.callouts[3].targetPath)
                else
                    assert(#film.callouts == 2 and film.callouts[2].kind == "LIGHT", key)
                end
            end
            -- Map films wait while any dungeon popup covers the map; films on a popup do not cover themselves.
            for _, key in ipairs({ "MANUAL_DUNGEON", "MANUAL_DUNGEON:NODE_RANDOM", "MANUAL_DUNGEON:NODE_FARMING", "MANUAL_DUNGEON:NODE_REST",
                "MANUAL_DUNGEON:NODE_MONSTER", "MANUAL_DUNGEON:DUNGEON_TIME", "MANUAL_DUNGEON:TACTICAL",
                "MANUAL_DUNGEON:BOSS_SIGHTED" }) do
                local covered = {}
                for _, path in ipairs(films[key].covers) do covered[string.match(path, "([^/]+)$")] = true end
                for _, popup in ipairs({ "NodeFunctionChoiceRoot", "EncounterRoot", "EventRoot", "ActivityRoot", "AbandonConfirmRoot" }) do
                    assert(covered[popup], key .. " is not held by " .. popup)
                end
            end
            for _, key in ipairs({ "MANUAL_DUNGEON:NODE_EVENT", "MANUAL_DUNGEON:ENCOUNTER", "MANUAL_DUNGEON:CHOICE_REST" }) do
                assert(#films[key].covers == 0, key .. " sits on its own popup")
            end
            -- The rest film explains the port countdown and the escape button separately (no screen-sized union).
            for _, callout in ipairs(films["MANUAL_DUNGEON:NODE_REST"].callouts) do
                assert(string.find(callout.targetPath, "|", 1, true) == nil, callout.titleKey)
            end
        """)

    def test_node_films_no_longer_point_at_a_node_function_button(self):
        # 2026-10-11: node functions fire on arrival and Action1Button became 야영하기. Only the actions row, the
        # rest film (camping there heals more) and the tactical camp note may still point at it.
        self.lua.execute("""
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            local allowed = { MANUAL_DUNGEON = true, ["MANUAL_DUNGEON:NODE_REST"] = true, ["MANUAL_DUNGEON:TACTICAL"] = true,
                ["MANUAL_DUNGEON:LOW_HP"] = true }
            for key, film in pairs(films) do
                for _, callout in ipairs(film.callouts) do
                    if string.find(callout.targetPath, "CommandPanel/Action1Button", 1, true) then
                        assert(allowed[key], key .. " still points at the old node-function button")
                    end
                end
            end
            local random = films["MANUAL_DUNGEON:NODE_RANDOM"].callouts
            assert(random[1].titleKey == "ui.p2.common.help.node_random.map.title"
                and string.find(random[1].targetPath, "Window/MapPanel", 1, true))
        """)

    def test_boss_copy_waits_for_the_boss_node_sighting(self):
        # 2026-10-11: the boss copy left the first monster-node film (often the first move) and opens when the boss
        # node first shows, framing that node through the hidden node prefab.
        self.lua.execute("""
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            for _, callout in ipairs(films["MANUAL_DUNGEON:NODE_MONSTER"].callouts) do
                assert(not string.find(callout.titleKey, "boss", 1, true), "boss copy still in the monster-node film")
            end
            local boss = films["MANUAL_DUNGEON:BOSS_SIGHTED"].callouts
            assert(#boss == 1 and boss[1].kind == "CALLOUT" and boss[1].bodyKey == "ui.p2.common.help.node_monster.boss.body")
            assert(string.match(boss[1].targetPath, "GraphHost/NodeLayer/NodePrefab$"), boss[1].targetPath)
            assert(_FeatureIntroCardLogic.Catalog.cardKeyByScreen["MANUAL_DUNGEON:BOSS_SIGHTED"] == "BOSS_SIGHTED")
        """)
        body = next(row for row in read_rows("LocaleCoreExperienceData.csv")
                    if row["Key"] == "ui.p2.common.help.node_monster.boss.body")
        self.assertIn("난입", body["ko"])
        self.assertTrue(all(body[column] for column in ("en", "zh-cn", "zh-tw", "ja", "es")))

    def test_card_rows_need_a_help_key_and_one_row_each(self):
        rows = self.tables["FeatureIntroCardData"]
        rows.append(dict(rows[0]))
        self.lua.execute("assert(_UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog() == nil, 'duplicate card row')")
        rows.pop()
        rows[0]["helpKey"] = ""
        self.lua.execute("assert(_UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog() == nil, 'missing helpKey')")

    def test_malformed_trigger_screen_rejects_the_catalog(self):
        for row in self.tables["FeatureIntroCardData"]:
            if row["cardKey"] == "NODE_EVENT":
                row["screen"] = "MANUAL_DUNGEON:"
        self.lua.execute("assert(_UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog() == nil)")

    def test_each_node_kind_explains_itself_once_and_moves_signal_the_tutorial(self):
        self.lua.execute("""
            local guide, cards = _ManualNodeGuideLogic, _FeatureIntroCardLogic
            local function arrive(node, kind)
                guide:ObserveRenderedPayload("run-1|" .. node .. "|" .. kind)
            end
            guide:ObserveRenderedPayload("run-1|N03")
            assert(guide.LastNodeId == "", "a malformed notice is ignored")
            arrive("N03", "START")
            assert(#published == 0 and #cards.PendingTriggers == 0, "the start node is not a move")
            arrive("N27", "ELITE")
            assert(published[1] == "TUTORIAL:SIGNAL:MANUAL_PARTY_MOVED")
            -- The node film first, then the dungeon clock film the first move queues (2026-10-09).
            assert(cards.PendingTriggers[1] == "NODE_MONSTER" and cards.PendingTriggers[2] == "DUNGEON_TIME"
                and #cards.PendingTriggers == 2)
            assert(cards:PendingCardKey() == "NODE_MONSTER")
            -- Re-rendering the same node is not a move and does not queue twice.
            arrive("N27", "ELITE")
            assert(#published == 1 and #cards.PendingTriggers == 2)
            cards.SeenCards.NODE_MONSTER = true
            cards.SeenCards.DUNGEON_TIME = true
            cards.PendingTriggers = {}
            arrive("N36", "MONSTER")
            assert(#cards.PendingTriggers == 0, "a seen kind stays quiet")
            for kind, card in pairs({ PORT = "NODE_REST", FARMING = "NODE_RESOURCE", RANDOM = "NODE_RANDOM" }) do
                cards.PendingTriggers = {}
                arrive("N-" .. kind, kind)
                assert(cards.PendingTriggers[1] == card and #cards.PendingTriggers == 1, kind)
            end
            -- An event explains its own window when it opens; arriving raises nothing for it.
            for _, kind in ipairs({ "EVENT", "ALTAR" }) do
                cards.PendingTriggers = {}
                arrive("N-" .. kind, kind)
                assert(#cards.PendingTriggers == 0, kind)
            end
            -- Another screen never shows a dungeon card.
            _UIScreenStateLogic.CurrentScreen = "PRODUCT_HOME"
            assert(cards:PendingCardKey() == "")
            -- A different run's first render is not a move either.
            local before = #published
            arrive("N01", "START")
            guide.LastRunId = "run-1"
            guide:ObserveNode("run-2", "N01", "START")
            assert(#published == before + 1, "only the same-run node change above counted")
        """)

    def test_watched_automatic_run_moves_without_raising_films(self):
        # 2026-10-16: a live automatic run marks its render notice "|live"; nobody would tap a film away.
        self.lua.execute("""
            local guide, cards = _ManualNodeGuideLogic, _FeatureIntroCardLogic
            guide:ObserveRenderedPayload("run-9|N01|START|live")
            guide:ObserveRenderedPayload("run-9|N02|RANDOM|live")
            assert(published[#published] == "TUTORIAL:SIGNAL:MANUAL_PARTY_MOVED", "moves still reach the tutorial")
            assert(#cards.PendingTriggers == 0, "no node or dungeon-time film while watched")
            guide:ObserveRenderedPayload("run-9|N03|RANDOM")
            assert(cards.PendingTriggers[1] == "NODE_RANDOM", "manual play keeps its films")
        """)

    def test_low_party_hp_and_empty_supply_explain_themselves_once(self):
        # 2026-10-18: average party HP below the rule threshold opens the camp film; the first empty supply opens
        # the rest-node/auto-withdraw film. Watched automatic runs raise neither.
        self.lua.execute("""
            local guide, cards = _ManualNodeGuideLogic, _FeatureIntroCardLogic
            _UIPresentationRuleCatalogLogic = { GetNumber = function(_, id)
                assert(id == "TUTORIAL_LOW_HP_AVERAGE_BP"); return 5000 end }
            guide:ObserveVitalsPayload("5000|3")
            assert(#cards.PendingTriggers == 0, "exactly half and food left raise nothing")
            guide:ObserveVitalsPayload("4999|0|live")
            assert(#cards.PendingTriggers == 0, "watched run raises nothing")
            guide:ObserveVitalsPayload("4999|0")
            assert(cards.PendingTriggers[1] == "SUPPLY_EMPTY" and cards.PendingTriggers[2] == "LOW_HP")
            guide:ObserveVitalsPayload("1000|0")
            assert(#cards.PendingTriggers == 2, "queued once")
            guide:ObserveVitalsPayload("bad")
            assert(#cards.PendingTriggers == 2)
        """)
        rule = [r for r in read_rows("UIPresentationRuleData.csv") if r["ruleId"] == "TUTORIAL_LOW_HP_AVERAGE_BP"]
        self.assertEqual(rule[0]["value"], "5000")


class TutorialRestRigRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')  # 2026-10-16 clock delta / live auto ports
        self.lua = self.h.lua
        self.h.load_class("DungeonExplorationRulesSupportLogic", {"PlaceRestNearStart"})
        self.lua.execute("""
            _DeterministicRandomLogic = { HashV1 = function(_, seed, text) return string.len(text) .. ":" .. text end }
            _ExplorationRuleCatalogLogic = { GetInteger = function() return 7 end }
            -- S - A - B - C - D(PORT); A also links to E (hidden boss anchor).
            function chain()
                local graph = { startOrder = { "S" }, nodeOrder = { "S", "A", "B", "C", "D", "E" },
                    adjacency = { S = { "A" }, A = { "S", "B", "E" }, B = { "A", "C" }, C = { "B", "D" }, D = { "C" }, E = { "A" } } }
                local layout = {
                    S = { nodeType = "START" }, A = { nodeType = "MONSTER", encounterId = "ENC_A" },
                    B = { nodeType = "FARMING", resourceSiteKind = "MANA" }, C = { nodeType = "EVENT", encounterId = "EV_C" },
                    D = { nodeType = "PORT", restDistance = 4 }, E = { nodeType = "ELITE", hiddenBossAnchor = true } }
                return { graph = graph, nodeLayout = layout, metadata = { nodeLayoutVersion = 3, layoutFingerprint = "old" } }
            end
        """)

    def test_far_rest_moves_to_the_farthest_band_within_two_hops(self):
        self.lua.execute("""
            local generated = chain()
            local rest = _DungeonExplorationRulesSupportLogic:PlaceRestNearStart(generated, 2)
            assert(rest == "B", rest)
            local layout = generated.nodeLayout
            assert(layout.B.nodeType == "PORT" and layout.B.restDistance == 4 and layout.B.resourceSiteKind == nil)
            assert(layout.D.nodeType == "FARMING" and layout.D.resourceSiteKind == "MANA")
            assert(layout.A.nodeType == "MONSTER" and layout.E.nodeType == "ELITE", "first step and boss anchor untouched")
            assert(generated.metadata.tutorialRestNodeId == "B")
            assert(generated.metadata.layoutFingerprint ~= "old" and string.find(generated.metadata.layoutFingerprint, "B|PORT", 1, true))
        """)

    def test_rest_already_close_is_left_alone(self):
        self.lua.execute("""
            local generated = chain()
            generated.nodeLayout.B.nodeType, generated.nodeLayout.D.nodeType = "PORT", "FARMING"
            local rest = _DungeonExplorationRulesSupportLogic:PlaceRestNearStart(generated, 2)
            assert(rest == "B" and generated.metadata.layoutFingerprint == "old")
            assert(generated.metadata.tutorialRestNodeId == nil)
        """)

    def test_moved_rest_keeps_spacing_from_the_other_rests(self):
        # S - A - B - Q and A - F - G - P. Moving the first PORT (P) onto B would sit beside Q;
        # moving Q onto B keeps the two rests four steps apart.
        self.lua.execute("""
            _ExplorationRuleCatalogLogic = { GetInteger = function() return 3 end }
            local graph = { startOrder = { "S" }, nodeOrder = { "S", "A", "B", "F", "G", "P", "Q" },
                adjacency = { S = { "A" }, A = { "S", "B", "F" }, B = { "A", "Q" }, F = { "A", "G" },
                    G = { "F", "P" }, P = { "G" }, Q = { "B" } } }
            local layout = { S = { nodeType = "START" }, A = { nodeType = "MONSTER" }, B = { nodeType = "FARMING" },
                F = { nodeType = "EVENT" }, G = { nodeType = "MONSTER" }, P = { nodeType = "PORT" }, Q = { nodeType = "PORT" } }
            local generated = { graph = graph, nodeLayout = layout, metadata = { layoutFingerprint = "old" } }
            local rest = _DungeonExplorationRulesSupportLogic:PlaceRestNearStart(generated, 2)
            assert(rest == "B", rest)
            assert(layout.B.nodeType == "PORT" and layout.P.nodeType == "PORT", "far rest stays")
            assert(layout.Q.nodeType == "FARMING", "the rest beside the target is the one moved")
        """)

    def test_no_candidate_or_no_rest_returns_empty(self):
        self.lua.execute("""
            local generated = chain()
            generated.nodeLayout.A.nodeType, generated.nodeLayout.B.nodeType = "START", "BOSS"
            assert(_DungeonExplorationRulesSupportLogic:PlaceRestNearStart(generated, 2) == "")
            assert(generated.nodeLayout.D.nodeType == "PORT" and generated.metadata.layoutFingerprint == "old")
            local noRest = chain()
            noRest.nodeLayout.D.nodeType = "MONSTER"
            assert(_DungeonExplorationRulesSupportLogic:PlaceRestNearStart(noRest, 2) == "")
        """)


class GuidedFirstRunGateRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')  # 2026-10-16 clock delta / live auto ports
        self.lua = self.h.lua
        with (CATALOGS / "TutorialStepData.csv").open(encoding="utf-8-sig", newline="") as source:
            rows = list(csv.DictReader(source))
        dataset = self.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, column: rows[index - 1].get(column, ""),
        })
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": lambda _, name: dataset})
        self.h.load_class("UIPresentationFeatureCatalogLogic", {"BuildTutorialCatalog"})
        self.h.load_class("PlayerRunStateSupportLogic", {"SupportIsGuidedFirstRun"})

    def test_only_runs_up_to_the_first_finish_are_rigged(self):
        self.lua.execute("""
            local gate = _PlayerRunStateSupportLogic
            local function guided(state) return gate:SupportIsGuidedFirstRun({ tutorialState = state }) end
            assert(guided({ flowId = "FLOW_MAIN", stepId = "CONFIRM_MEMBERS" }))
            assert(guided({ flowId = "FLOW_MAIN", stepId = "MOVE_NODE" }))
            assert(guided({ flowId = "FLOW_MAIN", stepId = "FINISH_FIRST_RUN" }))
            assert(guided({ stepId = "" }), "an unstarted tutorial is still the guided run")
            assert(not guided({ flowId = "FLOW_MAIN", stepId = "SKILL_SYNERGY" }))
            assert(not guided({ flowId = "FLOW_MAIN", stepId = "MOVE_NODE", completed = true }))
            assert(not guided({ flowId = "FLOW_MAIN", stepId = "MOVE_NODE", skipped = true }))
            assert(not gate:SupportIsGuidedFirstRun({}), "accounts without tutorial state play normal layouts")
        """)


class MapGuidanceRuntimeTargetRegression(unittest.TestCase):
    """2026-10-11 runtime-resolved map guidance: first-move frames, boss sighting, rest arrival notice."""

    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')  # 2026-10-16 clock delta / live auto ports
        self.lua = self.h.lua
        self.lua.execute("""
            Vector2 = function(x, y) return { x = x, y = y } end
            function mapNode(name, x)
                local entity = { Name = name, Enable = true, EnabledInHierarchy = true, VisibleInHierarchy = true }
                entity.ring = { Enable = true, x = x }
                entity.GetChildByName = function(self, child) if child == "Ready" then return self.ring end end
                return entity
            end
        """)

    def test_first_move_frames_every_rendered_move_target(self):
        self.h.load_class("ManualExplorationMapPresenterLogic", {"MoveTargetNodes"})
        self.h.load_class("TutorialFlowLogic", {"FrameMoveTargets", "HideMoveFrames", "MoveFrame", "SetRect"})
        self.lua.execute("""
            local presenter, flow = _ManualExplorationMapPresenterLogic, _TutorialFlowLogic
            local a, b, c, current, hidden = mapNode("A", -200), mapNode("B", 240), mapNode("C", 0), mapNode("S", 20), mapNode("H", 60)
            hidden.Enable = false
            -- Move targets come from the rendered graph: reachable, not the party's node, drawn on the map.
            presenter.NodeVisuals = {
                A = { entity = a, canMove = true, active = true }, B = { entity = b, canMove = true, active = true },
                C = { entity = c, canMove = false, active = true }, S = { entity = current, isCurrent = true, active = true },
                H = { entity = hidden, canMove = true, active = true } }
            local clip = { clip = true }
            _EntityService = { GetEntityByPath = function(_, path)
                assert(path == "/ui/ManualExplorationUI/ScreenRoot/Window/MapPanel/GraphClip", path) return clip end }
            _HelpOverlayLogic = { LocalRect = function(_, target)
                if target.clip then return { minX = -500, maxX = 500, minY = -300, maxY = 300 } end
                return { minX = target.x - 40, maxX = target.x + 40, minY = -30, maxY = 30 } end }
            _UIPresentationRuleCatalogLogic = { GetNumber = function() return 12 end }
            _UILogic = { GetSiblingIndex = function() return 9 end, SetSiblingIndex = function() end }
            local clones = 0
            local function bar(name)
                return { Name = name, Enable = true, UITransformComponent = {}, Clone = function(self, cloneName)
                    clones = clones + 1
                    return { Name = cloneName, Enable = true, UITransformComponent = {} } end }
            end
            flow.HighlightTop, flow.HighlightBottom = bar("HighlightTop"), bar("HighlightBottom")
            flow.HighlightLeft, flow.HighlightRight = bar("HighlightLeft"), bar("HighlightRight")
            flow.MessagePanel = { UITransformComponent = {} }
            flow.OverlayCoordinateRoot = {}
            local function framedCenters()
                local centers = {}
                for _, frame in ipairs(flow._T.moveFrames or {}) do
                    if frame[1].Enable then table.insert(centers, frame[1].UITransformComponent.anchoredPosition.x) end
                end
                table.sort(centers)
                return centers
            end
            assert(#presenter:MoveTargetNodes() == 2)
            assert(flow:FrameMoveTargets())
            local centers = framedCenters()
            assert(#centers == 2 and centers[1] == -200 and centers[2] == 240, table.concat(centers, ","))
            assert(clones == 8, "one four-bar frame per target")
            local top = flow._T.moveFrames[1][1].UITransformComponent
            assert(top.RectSize.x == 80 + 24 and top.anchoredPosition.y == 30 + 12, "frame hugs the ring plus padding")
            -- A target scrolled out of the map window is not framed; the spare frame hides.
            b.ring.x = 900
            assert(flow:FrameMoveTargets())
            centers = framedCenters()
            assert(#centers == 1 and centers[1] == -200 and clones == 8)
            -- Nothing to frame yet (graph still building): false, so the step hides and retries.
            presenter.NodeVisuals = {}
            assert(not flow:FrameMoveTargets())
            assert(#framedCenters() == 0)
        """)

    def test_boss_sighting_registers_the_live_boss_node(self):
        self.h.load_class("ManualExplorationMapPresenterLogic", {"RaiseBossSighting", "GetNodeEntity"})
        self.lua.execute("""
            local presenter = _ManualExplorationMapPresenterLogic
            local boss, other = mapNode("Boss", 0), mapNode("Other", 0)
            presenter.NodeByKey = { N05 = boss, N01 = other }
            raised = {}
            _FeatureIntroCardLogic = { RaiseTriggerAt = function(_, trigger, path, target)
                table.insert(raised, { trigger = trigger, path = path, target = target }) end }
            presenter:RaiseBossSighting({ { key = "N01", active = true }, { key = "N05", active = true, bossVisible = false } })
            assert(#raised == 0, "a fogged boss node is not a sighting")
            presenter:RaiseBossSighting({ { key = "N05", active = true, bossVisible = true, bossTier = "HIDDEN" } })
            assert(#raised == 0, "the hidden boss is not the dungeon boss")
            presenter:RaiseBossSighting({ { key = "N01", active = true },
                { key = "N05", active = true, bossVisible = true, bossTier = "MAIN" } })
            assert(#raised == 1 and raised[1].trigger == "MANUAL_DUNGEON:BOSS_SIGHTED" and raised[1].target == boss)
            assert(raised[1].path == "/ui/ManualExplorationUI/ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab")
        """)

    def test_shown_frame_follows_a_moving_target_every_frame(self):
        # 2026-10-21: the 0.1 s pass alone left the frame trailing cards that slide in with the page turn.
        self.h.load_class("TutorialFlowLogic", {"OnUpdate", "FollowBoundTarget", "TargetParameter", "SetRect"})
        self.lua.execute("""
            local flow = _TutorialFlowLogic
            local step = { stepId = "SELECT_MEMBERS", targetKey = "DISPATCH.MEMBER_LIST" }
            local target = { EnabledInHierarchy = true, VisibleInHierarchy = true }
            local placed, full = 0, 0
            -- The roster is not a button, so it is never bound; the full pass records what it placed.
            flow._T = { placedTarget = { stepId = "SELECT_MEMBERS", targetKey = "DISPATCH.MEMBER_LIST", entity = target } }
            flow.Ready, flow.Completed, flow.Skipped, flow.LayoutElapsed = true, false, false, 0
            flow.TutorialRoot = { Enable = true }
            flow.TargetEntities = {}
            flow.CurrentStep = function() return step end
            -- The cards slide 10 px per frame for the first five frames, then rest.
            local x = 0
            flow.MeasureTarget = function(_, key, measured)
                assert(key == step.targetKey and measured == target)
                return { minX = x, maxX = x + 100, minY = 0, maxY = 50 }
            end
            flow.PlaceGuidance = function(_, placedStep, placedTarget)
                assert(placedStep == step and placedTarget == target)
                placed = placed + 1
                return true
            end
            flow.IsPresentationBlocked = function() full = full + 1 return true end
            flow.Hide = function() end
            flow.CompletionNoticePending = false
            isvalid = function(value) return value ~= nil end
            for _ = 1, 5 do x = x + 10 flow:OnUpdate(1 / 60) end
            assert(placed == 5 and full == 0, "every frame the target moved re-places the bound frame")
            -- A resting target is measured but its layout is not redone.
            flow.LayoutElapsed = 0
            for _ = 1, 3 do flow:OnUpdate(1 / 60) end
            assert(placed == 5, tostring(placed))
            x = x + 0.005
            flow:OnUpdate(1 / 60)
            assert(placed == 5, "sub-0.01 jitter is not a move")
            x = x + 1
            flow:OnUpdate(1 / 60)
            assert(placed == 6 and full == 0, tostring(placed))
            x = x + 1
            -- A hidden overlay, a confirm step or a film step is never placed between passes.
            flow.LayoutElapsed = 0
            flow.TutorialRoot.Enable = false
            flow:OnUpdate(1 / 60)
            flow.TutorialRoot.Enable = true
            step.targetKey = "FILM:SCOUT:RECRUIT_INFO"
            flow:OnUpdate(1 / 60)
            step.targetKey = "DISPATCH.MEMBER_LIST"
            target.VisibleInHierarchy = false
            flow:OnUpdate(1 / 60)
            target.VisibleInHierarchy = true
            -- A placement recorded for another step is never followed into the next one.
            step.stepId = "CONFIRM_MEMBERS"
            flow:OnUpdate(1 / 60)
            step.stepId = "SELECT_MEMBERS"
            assert(placed == 6, tostring(placed))
            -- The full pass still owns screen checks.
            flow.LayoutElapsed = 0.2
            flow:OnUpdate(0)
            assert(full == 1)
            -- Unchanged geometry is not rewritten every frame.
            local writes = 0
            local store = {}
            local transform = setmetatable({}, { __index = store,
                __newindex = function(_, k, v) writes = writes + 1 store[k] = v end })
            local bar = { UITransformComponent = transform }
            flow:SetRect(bar, 10, 20, 30, 5)
            flow:SetRect(bar, 10, 20, 30, 5)
            assert(writes == 2 and transform.RectSize.x == 30 and transform.anchoredPosition.y == 20, tostring(writes))
            flow:SetRect(bar, 11, 20, 30, 5)
            assert(writes == 3 and transform.anchoredPosition.x == 11)
        """)

    def test_rest_notice_uses_arrival_sequence_and_live_auto_closes_without_input(self):
        self.h.load_class("ManualExplorationNodeFunctionChoicePresenterLogic",
                          {"ObserveRestArrival", "AcknowledgeRestNotice", "OnUpdate", "OnEndPlay"})
        self.lua.execute("""
            local presenter = _ManualExplorationNodeFunctionChoicePresenterLogic
            local root, open = { Enable = true }, true
            local replay, liveJob, runId = false, false, 'run-1'
            local view = { GetRun = function() return { runId = runId } end,
                GetAutoReplayActive = function() return replay end,
                GetNodeFunctionChoiceRoot = function() return root end,
                SetNodeFunctionChoiceOpen = function(value) open = value end }
            _ManualExplorationViewRegistryLogic = { GetContext = function() return view end }
            _LiveAutoExplorationHandoffLogic = { HasLiveJob = function() return liveJob end }
            local function at(nodeId, sequence)
                return presenter:ObserveRestArrival(view, { nodeId = nodeId, currentNodeFunction = {
                    kind = sequence ~= nil and 'REST' or 'NONE', restArrivalSequence = sequence or 0,
                    readyTick = 0, remainingTicks = 0 } })
            end
            -- The manual player has just answered the supply question (2026-10-19), so no notice follows it.
            assert(not at('S') and not at('R',1),'manual arrival raises no rest notice')
            assert(not presenter:AcknowledgeRestNotice(),'only the open notice acknowledges')
            liveJob,replay=true,true
            assert(not at('R',1),'a sequence seen while manual does not reopen once a live job starts')
            assert(at('R3',4),'live auto must show rest')
            presenter.RestNoticeOpen=true;root.Enable=true;open=true
            presenter:OnUpdate(2.9);assert(root.Enable and open)
            assert(at('R3',4),'repeated render does not restart the auto-close clock')
            presenter:OnUpdate(0.2)
            assert(not root.Enable and not open and not at('R3',4))
            assert(at('R3',5),'same node reentry works even if no intervening render was observed')
            presenter.RestNoticeOpen=true;presenter:AcknowledgeRestNotice()
            assert(not at('R2',0) and at('R2',6),'wait for server recovery acknowledgement')
            presenter.RestNoticeOpen=true;presenter:AcknowledgeRestNotice()
            liveJob=false
            assert(not at('R4',7),'archived replay must not show a live arrival prompt')
            presenter:OnEndPlay();runId='run-2';replay=false;liveJob=true
            assert(at('R',1),'a new run has its own arrival sequence')
        """)

    def test_rest_notice_reuses_the_choice_popup_with_one_confirm(self):
        self.h.load_class("ManualExplorationMapViewPolicyLogic", {"BuildRestArrivalNotice", "BuildNodeFunctionChoice"})
        self.lua.execute("""
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            local policy = _ManualExplorationMapViewPolicyLogic
            local notice = policy:BuildRestArrivalNotice()
            assert(notice.visible and notice.singleConfirm and notice.variant == "REST" and notice.kind == "REST")
            assert(notice.body == "ui.manual.node_function_choice_rest")
            assert(notice.kicker == "ui.manual.node_function_choice_kicker_rest")
            assert(notice.illustrationKey == "EVENT.evt_forgotten_camp.ILLUSTRATION")
            -- The rest supply question (2026-10-19) uses the same camp scene with 예/아니오 and the supply copy.
            local ask = policy:BuildNodeFunctionChoice({ nodeId = "R", deferredNodeFunction = true,
                deferredNodeReason = "NODE_FUNCTION_CHOICE", deferredNodeId = "R",
                currentNodeFunction = { applicable = true, kind = "REST" } })
            assert(ask.visible and not ask.singleConfirm and ask.variant == "REST" and ask.illustrationKey == notice.illustrationKey)
            assert(ask.body == "ui.manual.node_function_choice_rest_supply")
            local monster = policy:BuildNodeFunctionChoice({ nodeId = "M", deferredNodeFunction = true,
                deferredNodeReason = "NODE_FUNCTION_CHOICE", deferredNodeId = "M",
                currentNodeFunction = { applicable = true, kind = "MONSTER" } })
            assert(monster.visible and not monster.singleConfirm and monster.variant == "MONSTER")
        """)

    def test_rest_notice_clears_the_supply_gauge_and_choice_film_replaces_the_popup_dim(self):
        self.h.load_class("ManualExplorationNodeFunctionChoicePresenterLogic", {"PlaceWindow"})
        self.h.load_class("ManualExplorationUILogic", {"SyncPartyHudForModals"})
        self.lua.execute("""
            local presenter = _ManualExplorationNodeFunctionChoicePresenterLogic
            Vector3 = Vector3 or function(x, y, z) return { x = x, y = y, z = z } end
            -- Authored layout: centered 1040x560 window, 640x56 supply gauge at y=-232 (top -204).
            local transform = { anchoredPosition = Vector2(0, 0), RectSize = Vector2(1040, 560), Pivot = Vector2(0.5, 0.5) }
            local window = { UITransformComponent = transform }
            local chip = { UITransformComponent = { GetWorldCorners = function()
                return { Vector3(-548, -260, 0), Vector3(-548, -204, 0), Vector3(92, -204, 0), Vector3(92, -260, 0) } end } }
            local root = { UITransformComponent = { ToLocalPoint = function(_, point) return point end } }
            _EntityService = { GetEntityByPath = function() return chip end }
            _UIPresentationRuleCatalogLogic = { GetNumber = function() return 12 end }
            presenter:PlaceWindow(root, window, true)
            assert(transform.anchoredPosition.y == 100, "the rest notice sits 24 above the gauge top")
            presenter:PlaceWindow(root, window, true)
            assert(transform.anchoredPosition.y == 100, "placing again does not stack the lift")
            presenter:PlaceWindow(root, window, false)
            assert(transform.anchoredPosition.y == 0, "every other popup returns to the center")
            local dim = { Enable = true }
            local popup = { Enable = true, EnabledInHierarchy = true,
                GetChildByName = function(_, name) return name == "Dim" and dim or nil end }
            local ui = _ManualExplorationUILogic
            ui.NodeFunctionChoiceRoot = popup
            _PartyStatusHudUILogic = { SetMapEventLayout = function() end, SetMapHudSuppressed = function() end }
            _HelpOverlayLogic = { OpenKey = "MANUAL_DUNGEON:CHOICE_REST" }
            ui:SyncPartyHudForModals()
            assert(not dim.Enable, "the film dims the screen while it frames the gauge")
            _HelpOverlayLogic.OpenKey = "MANUAL_DUNGEON:TACTICAL"
            ui:SyncPartyHudForModals()
            assert(dim.Enable, "the popup dim returns once the choice film closes")
        """)


if __name__ == "__main__":
    unittest.main()
