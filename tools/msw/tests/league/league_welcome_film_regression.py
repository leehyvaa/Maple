"""League welcome film (2026-10-11): the first allowed press of 리그 진행하기 on HOME shows a help film over the
standings instead of navigating; reading it (or the film giving up) continues to league entry once.
2026-10-15: the four pages over the same highlight became one film with four topic notes written at once.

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
FILM = "PRODUCT_HOME:LEAGUE_WELCOME"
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
            "OnUpdate", "PersistSeen", "SendNextSeen", "ConfirmSeen", "SeenResponse", "SeenProof", "OnEndPlay"})
        self.h.load_class("UIRequestWaitLogic")
        self.h.load_class("AutoRequestRecoveryLogic", {"Uncertain"})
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
            -- Entry is the duel popup over HOME (2026-10-23); recorded as one route so the counts stay comparable.
            _LeagueDuelSessionLogic = { OpenFromHome = function() table.insert(routes, "DUEL_POPUP") end }
            _PresentationCopyCatalogLogic = { Text = function(_, key) return key end }
            _UtilLogic = { NewGuid = function() return "guid-" .. tostring(#saves + 1) end }
            bridge = { InvalidateSnapshotCache = function() end }
            _UserService.LocalPlayer = { GetComponent = function(_, name)
                assert(name == "script.GameRequestBridgeComponent") return bridge end }
            _GameRequestBridgeTutorialLogic = { RequestMarkIntroCardSeen = function(_, _, cardKey, requestId)
                table.insert(saves, cardKey .. "@" .. requestId) end }
            queries={};waits=_UIRequestWaitLogic;waits:RegisterPolicyPort({enabled=function()return true end})
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(queries,{op=op,id=id,q=q})end}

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
            function seenTick(seconds) waits:Advance(seconds);cards:OnUpdate(seconds) end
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
            -- One film, no paging: the same highlight no longer blinks off and on between four taps.
            assert(card ~= nil and card.hostScreen == "PRODUCT_HOME" and #card.pages == 1)
            assert(card.pages[1].helpKey == FILM, card.pages[1].helpKey)
            assert(cards.Catalog.cardKeyByScreen["PRODUCT_HOME:LEAGUE_WELCOME"] == "LEAGUE_WELCOME")
            local films = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
            assert(films ~= nil, "HelpOverlayData failed catalog validation")
            assert(films.PRODUCT_HOME == nil, "HOME itself gains no help button")
            for index = 1, 4 do assert(films["PRODUCT_HOME:LEAGUE_WELCOME_" .. index] == nil, "old page films are gone") end
            -- The standings framed once, then the four topics in reading order on the same target (one column).
            local film = films[FILM]
            assert(film ~= nil and #film.callouts == 5, FILM)
            assert(film.callouts[1].kind == "FRAME")
            for _, callout in ipairs(film.callouts) do assert(callout.targetPath == PANEL, callout.targetPath) end
            for index = 1, 4 do
                local note = film.callouts[index + 1]
                assert(note.kind == "NOTE", note.kind)
                assert(note.titleKey == "ui.p2.common.help.league_welcome.page" .. index .. ".title", note.titleKey)
                assert(note.bodyKey == "ui.p2.common.help.league_welcome.page" .. index .. ".body", note.bodyKey)
            end
            -- Every page of every enabled card names a film with callouts.
            for key, other in pairs(cards.Catalog.cardsByKey) do
                for _, page in ipairs(other.pages) do
                    assert(films[page.helpKey] ~= nil and #films[page.helpKey].callouts > 0, key .. " -> " .. page.helpKey)
                end
            end
        """.replace("PANEL", '"%s"' % PANEL).replace("FILM", '"%s"' % FILM))
        # An empty page in a paged helpKey rejects the catalog.
        row = next(r for r in self.tables["FeatureIntroCardData"] if r["cardKey"] == "LEAGUE_WELCOME")
        original = row["helpKey"]
        for bad in (original + "|", "|" + original, original + "||" + original):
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
        for phrase in ("원정대 리그에 오신 것을 환영합니다!", "총 30경기", "더 높은 등급에 도전해 보세요!",
                       "누가 최고의 원정대인지를 겨룰 수 있습니다.", "꾸준히 참여해 보세요!"):
            self.assertIn(phrase, bodies)

    def test_first_press_films_then_last_page_enters_once(self):
        self.lua.execute("""
            press()
            assert(#routes == 0 and context.ScreenRoot.Enable, "the first press stays on HOME")
            assert(p.WelcomeWaiting and cards:CardStatus("LEAGUE_WELCOME") == "QUEUED")
            assert(logged("DE-LEAGUE WELCOME_QUEUED") == 1)
            local helpKey = filmOpen()
            assert(helpKey == "PRODUCT_HOME:LEAGUE_WELCOME", helpKey)
            assert(cards:HasNextPage("LEAGUE_WELCOME") == false, "a single film, no page turns")
            tick()
            -- Pressing again while the film is up never double-navigates.
            press()
            assert(#routes == 0 and #saves == 0)
            filmTap()
            assert(logged("DE-LEAGUE WELCOME_BUSY") == 1)
            assert(cards:CardStatus("LEAGUE_WELCOME") == "SEEN" and #saves == 1, "one tap reads the whole film")
            assert(string.find(saves[1], "LEAGUE_WELCOME@", 1, true) == 1)
            tick()
            assert(#routes == 1 and routes[1] == "DUEL_POPUP" and context.ScreenRoot.Enable, "the popup opens over HOME")
            assert(logged("DE-LEAGUE WELCOME_DONE status=SEEN") == 1)
            tick(); tick(10)
            assert(#routes == 1, "the continuation navigates once")
            -- Back on HOME, the next press goes straight through.
            context.ScreenRoot.Enable = true
            press()
            assert(#routes == 2 and routes[2] == "DUEL_POPUP" and cards:PendingCardKey() == "")
            assert(#saves == 1 and logged("DE-LEAGUE WELCOME_QUEUED") == 1)
        """)

    def test_save_failure_never_blocks_entry(self):
        self.lua.execute("""
            press()
            filmOpen() filmTap()
            tick()
            assert(#routes == 1, "entry does not wait for the seen flag's save")
            -- The server then refuses the save: the card stays read for this session and entry stays open.
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = false, code = "SAVE_FAILED", clientActionId = cards.LatestRequestId } end
            cards:OnSnapshotResult({ Topic = "REQUEST_RESULT", Action = "TutorialIntroCard", PayloadJson = "{}" })
            assert(cards.SeenCards.LEAGUE_WELCOME == true and cards.LatestRequestId ~= "")
            context.ScreenRoot.Enable = true
            press()
            assert(#routes == 2 and not p.WelcomeWaiting)
            -- No bridge at all (the save could not even be sent) is the same.
            cards.SeenCards = {}
            _UserService.LocalPlayer = nil
            press()
            filmOpen() filmTap()
            tick()
            assert(#routes == 3 and #saves == 1)
        """)

    def test_unknown_seen_save_is_observed_and_only_admission_rejection_retries(self):
        # Silence does not prove that storage did not commit. Read metadata for the original ID;
        # only explicit admission rejection permits a bounded repeat of that same ID.
        self.lua.execute("""
            press()
            filmOpen() filmTap()
            assert(#saves == 1 and cards.UnconfirmedSeen.LEAGUE_WELCOME == true)
            seenTick(1)
            assert(#saves == 1, "one save in flight at a time")
            seenTick(1);seenTick(2)
            assert(#saves == 1 and #queries == 1, "silence must query the original outcome, not repeat the write")
            -- The server confirms: the card leaves the resend set and nothing more is sent.
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = true, code = "OK", clientActionId = cards.LatestRequestId, payloadJson = "{}" } end
            _UIPresentationEventBusLogic.DecodeObject = function()
                return { tutorialState = { seenCards = { LEAGUE_WELCOME = true } } } end
            cards:OnSnapshotResult({ Topic = "REQUEST_RESULT", Action = "TutorialIntroCard", PayloadJson = "{}" })
            assert(cards.UnconfirmedSeen.LEAGUE_WELCOME == nil and cards.LatestRequestId == "")
            seenTick(10); seenTick(10)
            assert(#saves == 1)
            -- A card the server keeps refusing is retried a bounded number of times.
            cards:PersistSeen("DUNGEON_BASICS")
            _UIPresentationEventBusLogic.DecodePresentationEnvelope = function()
                return { ok = false, code = "RATE_LIMITED", clientActionId = cards.LatestRequestId } end
            local original=cards.LatestRequestId
            for _ = 1, 3 do
                cards:OnSnapshotResult({ Topic = "REQUEST_RESULT", Action = "TutorialIntroCard", PayloadJson = "{}" })
                seenTick(2)
            end
            local refused = 0
            for _, entry in ipairs(saves) do if string.find(entry, "DUNGEON_BASICS@", 1, true) == 1 then refused = refused + 1 end end
            assert(refused == 3, "explicit rejection stops after 3 total sends: " .. refused)
            for _,entry in ipairs(saves) do
                if string.find(entry,"DUNGEON_BASICS@",1,true)==1 then assert(entry=="DUNGEON_BASICS@"..original)end
            end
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
            -- Locked by level: the lock toast, no film. Production opens at Lv.1 (2026-10-23), so the gate is raised here.
            league.matchAvailable, league.ticket.balance = true, 5
            _ExpeditionProgressionDomainLogic.LeagueUnlockLevel = function() return 2 end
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
            assert(cards:CardStatus("LEAGUE_WELCOME") == "QUEUED")
            _UIScreenStateLogic.CurrentScreen = "EXPEDITION_PROFILE"
            tick()
            assert(#routes == 2 and not p.WelcomeWaiting and logged("DE-LEAGUE WELCOME_CANCELLED") == 1)
            assert(cards:CardStatus("LEAGUE_WELCOME") == "IDLE" and cards.SeenCards.LEAGUE_WELCOME ~= true,
                "the next press shows the film again")
            _UIScreenStateLogic.CurrentScreen = "PRODUCT_HOME"
            press()
            assert(filmOpen() == "PRODUCT_HOME:LEAGUE_WELCOME")
        """)

    def test_presenter_update_is_idle_until_a_press(self):
        self.lua.execute("""
            local probe = _FeatureIntroCardLogic
            _FeatureIntroCardLogic = nil
            p:UpdateLeagueWelcome(1)
            _FeatureIntroCardLogic = probe
            assert(#routes == 0)
        """)

    def test_single_film_reads_close_not_continue(self):
        self.h.load_class("HelpOverlayLogic", {"CloseHintKey"})
        self.lua.execute("""
            local film = _HelpOverlayLogic
            film._T.actionPath = ""
            film.IntroCardKey = ""
            assert(film:CloseHintKey() == "ui.p2.common.help.close_hint")
            press()
            -- The league welcome is one film now: its hint says a tap closes it, never "continue".
            film._T.introCandidate = "LEAGUE_WELCOME"
            assert(film:CloseHintKey() == "ui.p2.common.help.close_hint", "while the film lays out")
            film._T.introCandidate = nil
            filmOpen()
            film.IntroCardKey = "LEAGUE_WELCOME"
            assert(film:CloseHintKey() == "ui.p2.common.help.close_hint")
            film.IntroCardKey = ""
            filmTap()
            -- Other single-page cards keep the plain close hint.
            film.IntroCardKey = "SCOUT"
            assert(film:CloseHintKey() == "ui.p2.common.help.close_hint")
        """)


if __name__ == "__main__":
    unittest.main()
