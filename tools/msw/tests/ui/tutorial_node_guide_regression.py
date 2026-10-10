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
        self.lua = self.h.lua
        self.tables = {"TutorialStepData": read_rows("TutorialStepData.csv"),
                       "FeatureIntroCardData": read_rows("FeatureIntroCardData.csv"),
                       "HelpOverlayData": read_rows("HelpOverlayData.csv")}
        self.install_data()
        self.h.load_class("UIPresentationFeatureCatalogLogic", {"BuildTutorialCatalog", "BuildIntroCardCatalog",
                                                               "BuildHelpOverlayCatalog"})
        self.h.load_class("FeatureIntroCardLogic", {"PendingCardKey", "IsShowable", "RaiseTrigger", "HelpKeyOf",
                                                    "PublishGateState"})
        self.h.load_class("ManualNodeGuideLogic", {"ObserveNode", "TriggerForNodeType", "ObserveRenderedPayload"})
        self.lua.execute("""
            published = {}
            _UIPresentationEventBusLogic = { Publish = function(_, topic, action, payload)
                table.insert(published, topic .. ":" .. action .. ":" .. payload) end }
            _UIScreenStateLogic = { CurrentScreen = "MANUAL_DUNGEON" }
            _OnboardingPresentationGateLogic = {}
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
            for _, key in ipairs({ "NODE_RANDOM", "NODE_RESOURCE", "NODE_REST", "NODE_MONSTER", "NODE_EVENT" }) do
                local card = catalog.cardsByKey[key]
                assert(card ~= nil, key)
                assert(card.hostScreen == "MANUAL_DUNGEON", key .. " host " .. tostring(card.hostScreen))
                assert(#card.pages == 1 and _FeatureIntroCardLogic:HelpKeyOf(key) == card.screen, key .. " shows its own film")
            end
            assert(catalog.cardsByKey.NODE_COOLDOWN == nil, "cooldown is explained inside every node film")
            assert(catalog.cardKeyByScreen["MANUAL_DUNGEON:NODE_FARMING"] == "NODE_RESOURCE")
            assert(#catalog.cardsByKey.DUNGEON_BASICS.pages == 0, "upfront dungeon card is retired")
            assert(_FeatureIntroCardLogic:HelpKeyOf("DUNGEON_BASICS") == "", "a disabled card has no film")
            assert(_FeatureIntroCardLogic:PendingCardKey() == "", "entering the dungeon opens nothing by itself")
        """)

    def test_every_enabled_card_names_a_film_with_callouts(self):
        self.lua.execute("""
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            assert(films ~= nil, "HelpOverlayData failed catalog validation")
            for key, card in pairs(_FeatureIntroCardLogic.Catalog.cardsByKey) do
                local helpKey = _FeatureIntroCardLogic:HelpKeyOf(key)
                if #card.pages > 0 then
                    assert(films[helpKey] ~= nil and #films[helpKey].callouts > 0, key .. " -> " .. helpKey)
                    assert(#films[helpKey].callouts <= 8, helpKey .. " exceeds the 8 callout slots")
                end
            end
            for key, film in pairs(films) do assert(#film.callouts <= 8, key .. " exceeds the 8 callout slots") end
        """)

    def test_grouped_and_tagged_film_parts(self):
        # 2026-10-10: the tactical buttons share one frame with an arrowed note each (2026-10-11: 야영하기 left the
        # menu for Action1Button, so its note points there and the frame holds ambush/trace); the scout ticket chips
        # carry a one-line name; footprint and rival films frame a runtime marker through its hidden template.
        self.lua.execute("""
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            local kinds = {}
            for _, callout in ipairs(films["MANUAL_DUNGEON:TACTICAL"].callouts) do table.insert(kinds, callout.kind) end
            assert(table.concat(kinds, ",") == "FRAME,NOTE,NOTE,NOTE", table.concat(kinds, ","))
            local tactical = films["MANUAL_DUNGEON:TACTICAL"].callouts
            assert(not string.find(tactical[1].targetPath, "TacticalCampBtn", 1, true), tactical[1].targetPath)
            assert(string.find(tactical[2].targetPath, "CommandPanel/Action1Button", 1, true), tactical[2].targetPath)
            local tags = 0
            for _, callout in ipairs(films.SCOUT.callouts) do
                if callout.kind == "TAG" then tags = tags + 1 assert(callout.bodyKey == "") end
            end
            assert(tags == 2)
            for _, key in ipairs({ "FOOTPRINT", "RIVAL_SPOTTED" }) do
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
                PLACEMENT = "NODE", PLUNDER = "REWARD_SUMMARY" }
            for key, host in pairs(hosts) do
                local card = catalog.cardsByKey[key]
                assert(card ~= nil and card.hostScreen == host and #card.pages == 1, key)
            end
            -- Arrival popups point at their Yes button and keep it pressable (one ACTION per film); the whole popup
            -- stays lit around it so its text reads through the film (LIGHT, 2026-10-10).
            for _, key in ipairs({ "CHOICE_FARMING", "CHOICE_REST", "CHOICE_MONSTER" }) do
                local film = films["MANUAL_DUNGEON:" .. key]
                assert(#film.callouts == 2 and film.callouts[1].action == true, key)
                assert(string.find(film.callouts[1].targetPath, "NodeFunctionChoiceRoot/Window/YesButton", 1, true), key)
                assert(film.callouts[2].kind == "LIGHT"
                    and string.find(film.callouts[2].targetPath, "NodeFunctionChoiceRoot/Window", 1, true), key)
            end
            -- Map films wait while any dungeon popup covers the map; films on a popup do not cover themselves.
            for _, key in ipairs({ "MANUAL_DUNGEON", "MANUAL_DUNGEON:NODE_RANDOM", "MANUAL_DUNGEON:NODE_FARMING", "MANUAL_DUNGEON:NODE_REST",
                "MANUAL_DUNGEON:NODE_MONSTER", "MANUAL_DUNGEON:DUNGEON_TIME", "MANUAL_DUNGEON:TACTICAL" }) do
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
            local allowed = { MANUAL_DUNGEON = true, ["MANUAL_DUNGEON:NODE_REST"] = true, ["MANUAL_DUNGEON:TACTICAL"] = true }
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


class TutorialRestRigRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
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


if __name__ == "__main__":
    unittest.main()
