"""League welcome film (2026-10-11): the first allowed press of 리그 진행하기 on HOME shows a paged help film over the
standings instead of navigating; reading its last page (or the film giving up) continues to league entry once.

Runs the authored FeatureIntroCardData / HelpOverlayData / locale rows, the catalog builder, FeatureIntroCardLogic's
card state (pages, seen flag, save request) and HeadquartersLeaguePresenterLogic's button path in Lua 5.4. The film
geometry is help_overlay_film_regression.py; HelpOverlayLogic is represented by the card calls it makes.
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness, lower_compound_assignments, method_bodies

CATALOGS = ROOT / "RootDesk/MyDesk/Data/Catalogs"
PAGES = ["PRODUCT_HOME:LEAGUE_WELCOME_%d" % index for index in range(1, 5)]
PANEL = "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeaguePanel"


def read_rows(name):
    with (CATALOGS / name).open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def locale_row(file_name, key):
    return next(row for row in read_rows(file_name) if row["Key"] == key)


class LeagueWelcomeFilm(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.tables = {"FeatureIntroCardData": read_rows("FeatureIntroCardData.csv"),
                       "HelpOverlayData": read_rows("HelpOverlayData.csv")}
        datasets = {name: self.lua.table_from({
            "GetRowCount": lambda _, rows=rows: len(rows),
            "GetCell": lambda _, index, column, rows=rows: rows[index - 1].get(column, ""),
        }) for name, rows in self.tables.items()}
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": lambda _, name: datasets.get(name)})
        self.h.load_class("UIPresentationFeatureCatalogLogic", {"BuildIntroCardCatalog", "BuildHelpOverlayCatalog"})
        self.h.load_class("FeatureIntroCardLogic", {
            "PendingCardKeys", "PendingCardKey", "RaiseTrigger", "HelpKeyOf", "HasNextPage", "IsCardUnseen",
            "CardStatus", "MarkOpened", "FinishCard", "WithdrawCard", "SkipForSession", "ApplyTutorialState",
            "OnUpdate", "PersistSeen", "SendNextSeen", "ConfirmSeen"})
        self.load_snapshot_handler()
        self.h.load_class("ExpeditionProgressionDomainLogic", {"IsLeagueUnlocked", "LeagueUnlockLevel"})
        self.h.load_class("HeadquartersLeaguePresenterLogic", {
            "Install", "OpenLeagueEntry", "UpdateLeagueWelcome"})
        self.lua.execute("""
            logs, routes, toasts, saves = {}, {}, {}, {}
            function log(message) table.insert(logs, message) end
            function log_warning(message) table.insert(logs, "W:" .. message) end
            function logged(prefix)
                local count = 0
                for _, line in ipairs(logs) do if string.find(line, prefix, 1, true) == 1 then count = count + 1 end end
                return count
            end
            _UIPresentationEventBusLogic = { Publish = function() end }
            _OnboardingPresentationGateLogic = {}
            _UIScreenStateLogic = { CurrentScreen = "PRODUCT_HOME",
                Navigate = function(_, action) table.insert(routes, action) end }
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            _UtilLogic = { NewGuid = function() return "guid-" .. tostring(#saves + 1) end }
            bridge = { InvalidateSnapshotCache = function() end }
            _UserService.LocalPlayer = { GetComponent = function(_, name)
                assert(name == "script.GameRequestBridgeComponent") return bridge end }
            _GameRequestBridgeTutorialLogic = { RequestMarkIntroCardSeen = function(_, _, cardKey, requestId)
                table.insert(saves, cardKey .. "@" .. requestId) end }

            cards = _FeatureIntroCardLogic
            cards.Catalog = _UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog()
            assert(cards.Catalog ~= nil, "FeatureIntroCardData failed catalog validation")
            cards.SeenCards, cards.PendingTriggers, cards.PageByCard = {}, {}, {}
            cards.OpenCardKey = ""
            cards.SnapshotReady = true

            league = { matchAvailable = true, ticket = { balance = 5, maximum = 20 } }
            context = { ScreenRoot = { Enable = true }, GetLatestLeague = function() return league end,
                ShowToast = function(text) table.insert(toasts, text) end,
                GetCurrentScreen = function() return "HOME" end, GetTemp = function() return {} end }
            p = _HeadquartersLeaguePresenterLogic
            p.ExpeditionLevel = 5
            p:Install("default", context)

            -- What HelpOverlayLogic does with a pending card: open its current page's film, then a tap closes it read.
            function filmOpen()
                local key = cards:PendingCardKey()
                if key == "" then return "" end
                cards:MarkOpened(key)
                return cards:HelpKeyOf(key)
            end
            function filmTap() cards:FinishCard(cards.OpenCardKey, true) end
            function press() p:OpenLeagueEntry("default") end
            function tick(seconds) p:UpdateLeagueWelcome(seconds or 0.1) end
        """)

    def load_snapshot_handler(self):
        # The account-load / save-ack handler is a `handler`, which the harness does not compile; run its body as-is.
        source = next((ROOT / "RootDesk/MyDesk").rglob("FeatureIntroCardLogic.mlua")).read_text(encoding="utf-8-sig")
        source = re.sub(r"^(\s*)handler (\w+)\(", r"\1method void \2(", source, flags=re.M)
        body = next(body for name, _, body in method_bodies(source) if name == "OnSnapshotResult")
        handler = self.lua.eval("function(self, event)\n" + lower_compound_assignments(body) + "\nend")
        self.lua.globals()._FeatureIntroCardLogic.OnSnapshotResult = handler

    def test_card_pages_and_films_are_authored(self):
        self.lua.execute("""
            local card = cards.Catalog.cardsByKey.LEAGUE_WELCOME
            assert(card ~= nil and card.hostScreen == "PRODUCT_HOME" and #card.pages == 4)
            assert(cards.Catalog.cardKeyByScreen["PRODUCT_HOME:LEAGUE_WELCOME"] == "LEAGUE_WELCOME")
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            assert(films ~= nil, "HelpOverlayData failed catalog validation")
            assert(films.PRODUCT_HOME == nil, "HOME itself gains no help button")
            for index, page in ipairs(card.pages) do
                assert(page.helpKey == "PRODUCT_HOME:LEAGUE_WELCOME_" .. index, page.helpKey)
                local film = films[page.helpKey]
                assert(film ~= nil and #film.callouts == 2, page.helpKey)
                assert(film.callouts[1].kind == "FRAME" and film.callouts[2].kind == "NOTE", page.helpKey)
                for _, callout in ipairs(film.callouts) do assert(callout.targetPath == PANEL, callout.targetPath) end
                assert(film.callouts[2].titleKey == "ui.p2.common.help.league_welcome.page" .. index .. ".title")
            end
            -- Every page of every enabled card names a film with callouts.
            for key, other in pairs(cards.Catalog.cardsByKey) do
                for _, page in ipairs(other.pages) do
                    assert(films[page.helpKey] ~= nil and #films[page.helpKey].callouts > 0, key .. " -> " .. page.helpKey)
                end
            end
        """.replace("PANEL", '"%s"' % PANEL))
        # An empty page in a paged helpKey rejects the catalog.
        row = next(r for r in self.tables["FeatureIntroCardData"] if r["cardKey"] == "LEAGUE_WELCOME")
        original = row["helpKey"]
        for bad in (original + "|", "|" + original, original.replace("|", "||", 1)):
            row["helpKey"] = bad
            self.lua.execute("assert(_UIPresentationFeatureCatalogLogic:BuildIntroCardCatalog() == nil)")
        row["helpKey"] = original

    def test_copy_is_localized_and_uses_catalog_item_names(self):
        keys = ["ui.p2.common.help.league_welcome.page%d.%s" % (i, part) for i in range(1, 5) for part in ("title", "body")]
        keys.append("ui.p2.common.help.next_hint")
        with (CATALOGS / "ContentLocaleKeys.csv").open(encoding="utf-8-sig", newline="") as source:
            registered = {row[0] for row in csv.reader(source) if row}
        for key in keys:
            row = locale_row("LocaleCoreExperienceData.csv", key)
            self.assertIn(key, registered)
            self.assertEqual(row["Source"], row["ko"], key)
            for column in ("ko", "en", "zh-cn", "zh-tw", "ja", "es"):
                self.assertTrue(row[column], key + ":" + column)
                if column != "ko":
                    self.assertIsNone(re.search("[가-힣]", row[column]), key + ":" + column)
        bodies = "".join(locale_row("LocaleCoreExperienceData.csv",
                                    "ui.p2.common.help.league_welcome.page%d.body" % i)["ko"] for i in range(1, 5))
        self.assertIn(locale_row("LocaleCharacterData.csv", "ui.growthitem.engraving_refine_stone.name")["ko"], bodies)
        scroll = locale_row("LocaleCharacterData.csv", "ui.growthitem.engraving_scroll_chaos.name")["ko"]
        self.assertIn(scroll.replace("혼돈의 ", ""), bodies)
        self.assertIn(locale_row("LocaleEconomyData.csv", "shop.currency.expedition_token")["ko"], bodies)
        self.assertIn(locale_row("LocaleHeadquartersData.csv", "ui.league.044")["ko"], bodies)
        for phrase in ("원정대 리그에 오신 걸 환영합니다!", "30경기 동안", "좋겠죠?", "누가 최고의 원정대인지를 겨룰 수 있습니다.",
                       "리그 경기를 진행해 주세요!"):
            self.assertIn(phrase, bodies)

    def test_first_press_films_then_last_page_enters_once(self):
        self.lua.execute("""
            press()
            assert(#routes == 0 and context.ScreenRoot.Enable, "the first press stays on HOME")
            assert(p.WelcomeWaiting and cards:CardStatus("LEAGUE_WELCOME") == "QUEUED")
            assert(logged("DE-LEAGUE WELCOME_QUEUED") == 1)
            for page = 1, 4 do
                local helpKey = filmOpen()
                assert(helpKey == "PRODUCT_HOME:LEAGUE_WELCOME_" .. page, helpKey)
                assert(cards:HasNextPage("LEAGUE_WELCOME") == (page < 4))
                tick()
                -- Pressing again while the film is up never double-navigates.
                press()
                assert(#routes == 0 and #saves == 0, "page " .. page)
                filmTap()
                if page < 4 then
                    assert(cards:CardStatus("LEAGUE_WELCOME") == "QUEUED", "between pages the card waits for its next film")
                    tick()
                    assert(#routes == 0, "a page turn is not the end of the film")
                end
            end
            assert(logged("DE-LEAGUE WELCOME_BUSY") == 4)
            assert(cards:CardStatus("LEAGUE_WELCOME") == "SEEN" and #saves == 1, "one save after the last page")
            assert(string.find(saves[1], "LEAGUE_WELCOME@", 1, true) == 1)
            tick()
            assert(#routes == 1 and routes[1] == "OPEN_LEAGUE_ENTRY" and not context.ScreenRoot.Enable)
            assert(logged("DE-LEAGUE WELCOME_DONE status=SEEN") == 1)
            tick(); tick(10)
            assert(#routes == 1, "the continuation navigates once")
            -- Back on HOME, the next press goes straight through.
            context.ScreenRoot.Enable = true
            press()
            assert(#routes == 2 and routes[2] == "OPEN_LEAGUE_ENTRY" and cards:PendingCardKey() == "")
            assert(#saves == 1 and logged("DE-LEAGUE WELCOME_QUEUED") == 1)
        """)

    def test_save_failure_never_blocks_entry(self):
        self.lua.execute("""
            press()
            for page = 1, 4 do filmOpen() filmTap() end
            tick()
            assert(#routes == 1, "entry does not wait for the seen flag's save")
            -- The server then refuses the save: the card stays read for this session and entry stays open.
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = false, code = "SAVE_FAILED", clientActionId = cards.LatestRequestId } end
            cards:OnSnapshotResult({ Topic = "REQUEST_RESULT", Action = "TutorialIntroCard", PayloadJson = "{}" })
            assert(logged("W:DE-INTRO SAVE_FAILED") == 1)
            assert(cards.SeenCards.LEAGUE_WELCOME == true and cards.LatestRequestId == "")
            context.ScreenRoot.Enable = true
            press()
            assert(#routes == 2 and not p.WelcomeWaiting)
            -- No bridge at all (the save could not even be sent) is the same.
            cards.SeenCards = {}
            _UserService.LocalPlayer = nil
            press()
            for page = 1, 4 do filmOpen() filmTap() end
            tick()
            assert(#routes == 3 and #saves == 1)
        """)

    def test_a_dropped_or_refused_seen_save_is_sent_again_until_confirmed(self):
        # 2026-10-12: the request queue drops saves past its rate limit with no reply, so a read card returned at the
        # next login. The save is now re-sent (paced, one in flight) until the server reports the card seen.
        self.lua.execute("""
            press()
            for page = 1, 4 do filmOpen() filmTap() end
            assert(#saves == 1 and cards.UnconfirmedSeen.LEAGUE_WELCOME == true)
            cards:OnUpdate(1)
            assert(#saves == 1, "one save in flight at a time")
            cards:OnUpdate(8)
            assert(#saves == 2 and logged("W:DE-INTRO SAVE_NO_REPLY") == 1, "no reply in 8s means it was dropped")
            -- The server confirms: the card leaves the resend set and nothing more is sent.
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = true, code = "OK", clientActionId = cards.LatestRequestId, payloadJson = "{}" } end
            _UIPresentationEventBusLogic.DecodeObject = function()
                return { tutorialState = { seenCards = { LEAGUE_WELCOME = true } } } end
            cards:OnSnapshotResult({ Topic = "REQUEST_RESULT", Action = "TutorialIntroCard", PayloadJson = "{}" })
            assert(cards.UnconfirmedSeen.LEAGUE_WELCOME == nil and cards.LatestRequestId == "")
            cards:OnUpdate(10); cards:OnUpdate(10)
            assert(#saves == 2)
            -- A card the server keeps refusing is retried a bounded number of times.
            cards:PersistSeen("DUNGEON_BASICS")
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = false, code = "SAVE_FAILED", clientActionId = cards.LatestRequestId } end
            for _ = 1, 10 do
                cards:OnSnapshotResult({ Topic = "REQUEST_RESULT", Action = "TutorialIntroCard", PayloadJson = "{}" })
                cards:OnUpdate(3)
            end
            local refused = 0
            for _, entry in ipairs(saves) do if string.find(entry, "DUNGEON_BASICS@", 1, true) == 1 then refused = refused + 1 end end
            assert(refused == 5, "retries stop after 5 sends: " .. refused)
        """)

    def test_blocked_or_unknown_presses_keep_the_existing_behavior(self):
        self.lua.execute("""
            -- No pass: the toast wins and no film is queued (the film ends by entering, which is not allowed).
            league.ticket.balance = 0
            press()
            assert(#routes == 0 and toasts[#toasts] == "ui.league.011" and not p.WelcomeWaiting)
            assert(cards:CardStatus("LEAGUE_WELCOME") == "IDLE")
            league.matchAvailable = false
            press()
            assert(toasts[#toasts] == "ui.league.010" and not p.WelcomeWaiting)
            -- Locked by level: the lock toast, no film.
            league.matchAvailable, league.ticket.balance = true, 5
            p.ExpeditionLevel = 1
            press()
            assert(#routes == 0 and not p.WelcomeWaiting)
            p.ExpeditionLevel = 5
            -- Seen state not loaded yet: never wait for it; the film shows on a later press.
            cards.SnapshotReady = false
            press()
            assert(#routes == 1 and not p.WelcomeWaiting and cards:CardStatus("LEAGUE_WELCOME") == "IDLE")
        """)

    def test_film_that_never_opens_or_screen_change(self):
        self.lua.execute("""
            -- The film owner gives up (nothing to point at for 3s) and withdraws the card: entry continues.
            press()
            cards:WithdrawCard("LEAGUE_WELCOME")
            tick()
            assert(#routes == 1 and logged("DE-LEAGUE WELCOME_DONE status=IDLE") == 1)
            assert(cards.SeenCards.LEAGUE_WELCOME ~= true, "an unread film is shown again on the next press")
            -- A queued film that never opens is given up after the wait limit.
            context.ScreenRoot.Enable = true
            press()
            assert(#routes == 1 and p.WelcomeWaiting)
            for _ = 1, 4 do tick(1) end
            assert(#routes == 1, "still within the wait")
            tick(1.5)
            assert(#routes == 2 and logged("W:DE-LEAGUE WELCOME_TIMEOUT") == 1)
            assert(cards:CardStatus("LEAGUE_WELCOME") == "IDLE")
            -- Leaving HOME another way (the profile gate) drops the pending entry and the queued card.
            context.ScreenRoot.Enable = true
            press()
            filmOpen()
            filmTap()
            assert(cards.PageByCard.LEAGUE_WELCOME == 2)
            _UIScreenStateLogic.CurrentScreen = "EXPEDITION_PROFILE"
            tick()
            assert(#routes == 2 and not p.WelcomeWaiting and logged("DE-LEAGUE WELCOME_CANCELLED") == 1)
            assert(cards:CardStatus("LEAGUE_WELCOME") == "IDLE" and cards.PageByCard.LEAGUE_WELCOME == nil,
                "the next raise starts again from page 1")
            _UIScreenStateLogic.CurrentScreen = "PRODUCT_HOME"
            press()
            assert(filmOpen() == "PRODUCT_HOME:LEAGUE_WELCOME_1")
        """)

    def test_presenter_update_is_idle_until_a_press(self):
        self.lua.execute("""
            local probe = _FeatureIntroCardLogic
            _FeatureIntroCardLogic = nil
            p:UpdateLeagueWelcome(1)
            _FeatureIntroCardLogic = probe
            assert(#routes == 0)
        """)

    def test_film_close_hint_reads_continue_until_the_last_page(self):
        self.h.load_class("HelpOverlayLogic", {"CloseHintKey"})
        self.lua.execute("""
            local film = _HelpOverlayLogic
            film._T.actionPath = ""
            film.IntroCardKey = ""
            assert(film:CloseHintKey() == "ui.p2.common.help.close_hint")
            press()
            film._T.introCandidate = "LEAGUE_WELCOME"
            assert(film:CloseHintKey() == "ui.p2.common.help.next_hint", "known while the first page lays out")
            film._T.introCandidate = nil
            for page = 1, 4 do
                filmOpen()
                film.IntroCardKey = "LEAGUE_WELCOME"
                local expected = page < 4 and "ui.p2.common.help.next_hint" or "ui.p2.common.help.close_hint"
                assert(film:CloseHintKey() == expected, "page " .. page)
                film.IntroCardKey = ""
                filmTap()
            end
            -- Single-page cards keep the plain close hint.
            film.IntroCardKey = "SCOUT"
            assert(film:CloseHintKey() == "ui.p2.common.help.close_hint")
        """)


if __name__ == "__main__":
    unittest.main()
