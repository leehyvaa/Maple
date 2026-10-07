"""Exercise the non-resumable League entry semantics through authored methods.

Dungeon sessions are not resumable. This suite drives the real
LeagueApplicationLogic / LeagueApplicationSupportLogic / PlayerLeagueComponent
methods and asserts the four post-resume behaviours:

  * BeginMatch with an active pendingMatch -> LEAGUE_MATCH_ALREADY_OPEN, no ticket spent.
  * ForfeitMatch scores a zero summary and clears pendingMatch without a refund.
  * ResolveEntryAfterAbandon at login forfeits a lost league run and aborts+refunds
    an entry that never started a run or job.
  * A duplicate SettleMatch after the terminal step already settled returns
    duplicate=true and does not advance the season a second time.

Season-domain scoring, catalog values, projection and native save are deterministic
ports. This is not a Maker build, real reconnect, or published storage test.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class LeagueEntryRecoveryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        for name, methods in [
            ("LeagueApplicationSupportLogic", {"SettleAutoMatch", "ResolveEntryAfterAbandon", "AbortMatch", "CancelUnstartedEntry", "Failure", "ResolveDomains", "ResolveProfile",
                "ResolveProgressMode", "ResolveSettlementTarget", "SettleMatch", "ApplyMatchSettlement",
                "PreserveClaimedRunBeforeDispatch", "ForfeitMatch", "IsLeagueUnlocked"}),
            ("ExpeditionProgressionDomainLogic", {"IsLeagueUnlocked", "LeagueUnlockLevel"}),
            ("LeagueApplicationLogic", {"Failure", "ResolveDomains", "ResolveProfile", "ResolveProgressMode",
                "ResolveSettlementTarget", "SettleMatch", "SettleAutoMatch", "ApplyMatchSettlement",
                "EnsureSeason", "AcknowledgeSettlement", "BeginMatch", "AbortMatch", "ForfeitMatch",
                "ResolveEntryAfterAbandon",
                "PreserveClaimedRunBeforeDispatch", "ResolveActivePhase", "ValidateRoster",
                "AssignLeagueSquad", "IsRunSlotFree", "FailureAfterSeasonEnsure"}),
            ("PlayerLeagueComponent", None),
            ("PlayerRunStateComponent", {"Hydrate", "GetData", "RestorePayload", "CreateWorkingCopy",
                "BuildClientRun", "IsEphemeralHeader", "GetAuthoritativeRunData"}),
        ]:
            cls.harness.load_class(name, methods)

    def setUp(self):
        self.lua.execute("""
            _MasterDataValueLogic.CopyJsonSafe = _MasterDataValueLogic.CopyValue
            _PersistenceDomainRegistryLogic.LeagueKey = 'League'
            _UtcSchedulePolicyLogic = { NowUtcMs = function() return 1000 end }
            _LeagueCatalogLogic = {
                EnsureLoaded = function() return true end,
                GetLastErrorCode = function() return 'LEAGUE_CATALOG_NOT_READY' end,
                GetRuleInteger = function(_, key) if key == 'ROSTER_SIZE' then return 3 end return 1 end,
                GetEntryTierId = function() return 'BRONZE' end,
                GetTier = function() return { tierId = 'BRONZE', dungeonGrade = 'D', opponentSource = 'FIXED' } end,
            }
            _LeagueRewardChestDomainLogic = {
                EnsureLoaded = function() return true end,
                GetSlotCount = function() return 3 end,
            }
            _LeagueTicketPolicyLogic = {
                NormalizeTicketState = function(_, state) return state or { balance = 0 } end,
                RefreshDailyGrant = function() return { granted = false } end,
                Consume = function(_, ticket)
                    if (ticket.balance or 0) <= 0 then return { ok = false, code = 'LEAGUE_NO_TICKET' } end
                    ticket.balance = ticket.balance - 1
                    return { ok = true }
                end,
                Refund = function(_, ticket) ticket.balance = (ticket.balance or 0) + 1 end,
            }
            _LeagueDungeonSelectionPolicyLogic = {
                SelectMatchDungeon = function() return { ok = true, dungeonId = 'D-LEAGUE', themeId = 'THEME' } end,
            }
            _SquadRuleCatalogLogic = { GetLeagueSquadId = function() return 'squad-league' end }
            _LeagueTeamDomainLogic = { AbilityToPower = function(_, a) return a end, ReconcileEmblems = function() return false end }
            _LeaguePromotionDomainLogic = { ResolveCompletionIfDue = function() return { ok = true, code = 'IN_PROGRESS' } end }
            _ExpeditionProfileDomainLogic = { ResolveDisplay = function() return { name = 'Team', emblemId = '' } end }

            rounds = 0
            _LeagueSeasonDomainLogic = {
                HasRemainingRound = function(_, season) return (season.currentRound or 1) <= 10 end,
                HasRemainingPlayoffMatch = function() return false end,
                ApplyRegularRound = function(_, season, score)
                    rounds = rounds + 1
                    local round = season.currentRound or 1
                    season.currentRound = round + 1
                    season.lastScore = score
                    return { ok = true, roundIndex = round, playerEntries = {}, otherEntries = {},
                        beforeStandings = {}, afterStandings = {} }
                end,
                ApplyPlayoffMatch = function(self, season, score) return self:ApplyRegularRound(season, score) end,
                ApplyForfeitRegularRound = function(self, season) return self:ApplyRegularRound(season, 0) end,
                ApplyForfeitPlayoffMatch = function(self, season) return self:ApplyPlayoffMatch(season, 0) end,
            }
            _LeagueMatchDomainLogic = { BuildPerformanceScoreBreakdown = function(_, summary)
                return { total = (summary ~= nil and summary.score) or 0, resource = 0, token = 0 } end }
            _LeagueProjectionSupportLogic = {
                BuildLeagueView = function(_, data) return { tierId = (data.season or {}).tierId or '',
                    currentRound = (data.season or {}).currentRound or 1,
                    settlement = { available = data.pendingSettlement ~= nil and data.pendingSettlement.active == true,
                        settlementId = (data.pendingSettlement or {}).settlementId or '' },
                    ticket = data.ticket or { balance = 0 } } end,
                DecodeRosterIds = function() return { 'C1', 'C2', 'C3' } end,
                BuildRunSummary = function(_, payload) return { score = payload ~= nil and 50 or 0 } end,
                BuildAutoRunSummary = function() return { score = 50 } end,
            }

            components = {}
            saveCalls = {}
            saveOk = true
            manager = {
                SaveDomainsAtomicAndWait = function(_, keys, reason)
                    table.insert(saveCalls, reason)
                    return saveOk
                end,
                BlockUnsafeSaves = function() end,
            }
            owner = { GetComponent = function(_, name) return components[name] end,
                PlayerComponent = { ProfileCode = 'p1' } }
            components['script.PlayerDBManagerComponent'] = manager
            components['script.PlayerCoreDataComponent'] = { GetOrCreatePublicOwnerId = function() return 'owner-1' end,
                GetExpeditionProfile = function() return {} end,
                GetExpeditionProgression = function() return {level=2} end }
            components['script.CharacterDataComponent'] = {
                GetData = function() return { characters = { { characterId = 'C1', ability = 10 },
                    { characterId = 'C2', ability = 10 }, { characterId = 'C3', ability = 10 } } } end,
                GetEligibility = function() return { ok = true } end,
                FindCharacter = function(_, id) return { characterId = id, ability = 10 } end,
            }
            components['script.PlayerInventoryComponent'] = {}
            components['script.PlayerResourceComponent'] = {}
            components['script.PendingJobComponent'] = { GetData = function() return { jobs = {} } end,
                HasAppliedOperation = function() return false end }
            components['script.SquadDataComponent'] = {
                GetSpecialFormation = function() return { version = 1 } end,
                SetSpecialFormation = function() return { ok = true } end,
            }

            _PersistenceUnitOfWorkLogic = {
                Begin = function() return { ok = true } end,
                Commit = function() return { ok = true } end,
                Rollback = function() end,
            }

            function newLeague(payload)
                local league = setmetatable({ Entity = owner, PayloadJson = '', CachedJson = '', CachedData = nil,
                    SeasonHistoryLimit = 6 }, { __index = _PlayerLeagueComponent })
                league:Hydrate(payload)
                components['script.PlayerLeagueComponent'] = league
                return league
            end
            function newRunState(payload)
                local runState = setmetatable({ Entity = owner, PayloadJson = '', CachedJson = '', CachedData = nil },
                    { __index = _PlayerRunStateComponent })
                runState:Hydrate(payload or '{"state":"NONE"}')
                components['script.PlayerRunStateComponent'] = runState
                return runState
            end
            _PersistencePayloadCacheLogic = { Resolve = function(_, _, payload)
                if payload == nil or payload == '' then return nil end
                return _HttpService:JSONDecode(payload)
            end }
        """)

    def _open_match_payload(self):
        return ('{"schemaVersion":1,"dataVersion":1,"hasSeason":true,'
                '"season":{"schemaVersion":1,"seasonIndex":1,"tierId":"BRONZE","phase":"REGULAR",'
                '"currentRound":1,"playerTeamIndex":1,"teams":[{"power":1}],"standings":[],"schedule":[]},'
                '"ticket":{"balance":3},'
                '"pendingMatch":{"active":true,"progressMode":"MANUAL","phase":"REGULAR","roundIndex":1,'
                '"dungeonId":"D-LEAGUE","squadId":"squad-league","memberIds":["C1","C2","C3"],'
                '"clientActionId":"league-entry","startedAtUtcMs":500},'
                '"pendingSettlement":{"active":false},"lastAcknowledgedSettlementId":"",'
                '"seasonHistory":{"schemaVersion":1}}')

    def test_begin_match_with_active_pending_returns_already_open_without_spending(self):
        self.lua.globals().openPayload = self._open_match_payload()
        self.lua.execute("""
            newLeague(openPayload)
            newRunState()
            local result = _LeagueApplicationLogic:BeginMatch(owner, '{"entryIntent":"MATCH"}', 'stale-start', false)
            assert(not result.ok and result.code == 'LEAGUE_MATCH_ALREADY_OPEN', tostring(result.code))
            assert(components['script.PlayerLeagueComponent']:GetData().ticket.balance == 3, 'ticket spent on already-open entry')
            assert(rounds == 0, 'already-open entry advanced the season')
        """)

    def test_new_match_rejects_unavailable_chest_before_ticket_or_season_change(self):
        self.lua.globals().openPayload = self._open_match_payload()
        self.lua.execute("""
            local value = _HttpService:JSONDecode(openPayload)
            value.pendingMatch = {active=false}
            local league = newLeague(_HttpService:JSONEncode(value))
            newRunState()
            local before = league.PayloadJson
            _LeagueRewardChestDomainLogic.EnsureLoaded = function() return false end
            local missing = _LeagueApplicationLogic:BeginMatch(owner,
                '{"entryIntent":"MATCH","expectedEntryVersion":1}', 'missing-chest', false)
            assert(not missing.ok and missing.code == 'LEAGUE_REWARD_CHEST_UNAVAILABLE')
            assert(league.PayloadJson == before and league:GetData().ticket.balance == 3
                and rounds == 0, 'catalog failure consumed a ticket or changed the season')
            _LeagueRewardChestDomainLogic.EnsureLoaded = function() return true end
            _LeagueRewardChestDomainLogic.GetSlotCount = function() return 0 end
            local zeroSlots = _LeagueApplicationLogic:BeginMatch(owner,
                '{"entryIntent":"MATCH","expectedEntryVersion":1}', 'invalid-chest-count', false)
            assert(not zeroSlots.ok and zeroSlots.code == 'LEAGUE_REWARD_CHEST_UNAVAILABLE')
            assert(league.PayloadJson == before and league:GetData().ticket.balance == 3)
        """)

    def test_forfeit_scores_zero_and_clears_pending_without_refund(self):
        self.lua.globals().openPayload = self._open_match_payload()
        self.lua.execute("""
            newLeague(openPayload)
            newRunState()
            local result = _LeagueApplicationSupportLogic:ForfeitMatch(owner, 'LEAVE_ABANDON')
            assert(result.ok, tostring(result.code))
            local data = components['script.PlayerLeagueComponent']:GetData()
            assert(data.pendingMatch.active ~= true, 'forfeit left the entry open')
            assert(data.pendingSettlement.active == true, 'forfeit did not create a settlement')
            assert(data.ticket.balance == 3, 'forfeit refunded the pass')
            assert(rounds == 1, 'forfeit did not score a round')
            assert(data.season.lastScore == 0, 'forfeit scored a nonzero summary')
        """)

    def test_forfeit_without_pending_is_noop_success(self):
        self.lua.execute("""
            newLeague(_PlayerLeagueComponent.BuildDefaultPayload())
            newRunState()
            local result = _LeagueApplicationSupportLogic:ForfeitMatch(owner, 'LEAVE_ABANDON')
            assert(result.ok and result.code == 'LEAGUE_NO_PENDING_MATCH', tostring(result.code))
            assert(rounds == 0)
        """)

    def test_resolve_entry_after_abandon_forfeits_a_lost_league_run(self):
        self.lua.globals().openPayload = self._open_match_payload()
        self.lua.execute("""
            newLeague(openPayload)
            newRunState()
            local manualCleanup = { changed = true, squadId = 'squad-league' }
            local result = _LeagueApplicationLogic:ResolveEntryAfterAbandon(owner, manualCleanup, nil, true)
            assert(result.ok, tostring(result.code))
            local data = components['script.PlayerLeagueComponent']:GetData()
            assert(data.pendingMatch.active ~= true and rounds == 1, 'lost run was not forfeited')
            assert(data.ticket.balance == 3, 'forfeit refunded the pass')
        """)

    def test_resolve_entry_after_abandon_at_login_aborts_and_refunds_unstarted_entry(self):
        self.lua.globals().openPayload = self._open_match_payload()
        self.lua.execute("""
            newLeague(openPayload)
            newRunState('{"state":"NONE"}')
            -- No lost run/job cleanup, run slot is free, and no pending job for the league squad.
            local result = _LeagueApplicationLogic:ResolveEntryAfterAbandon(owner, { changed = false }, { removed = {} }, true)
            assert(result.ok, tostring(result.code))
            local data = components['script.PlayerLeagueComponent']:GetData()
            assert(data.pendingMatch.active ~= true, 'unstarted entry was not aborted')
            assert(data.ticket.balance == 4, 'abort did not refund the unstarted pass')
            assert(rounds == 0, 'abort scored a round')
        """)

    def test_duplicate_settle_after_terminal_returns_duplicate_without_second_round(self):
        # pendingMatch inactive, lastSettledRunId == runId, and a pending settlement is present.
        settled = ('{"schemaVersion":1,"dataVersion":1,"hasSeason":true,'
                   '"season":{"schemaVersion":1,"seasonIndex":1,"tierId":"BRONZE","phase":"REGULAR",'
                   '"currentRound":2,"playerTeamIndex":1,"teams":[{"power":1}],"standings":[],"schedule":[]},'
                   '"ticket":{"balance":3},'
                   '"pendingMatch":{"active":false},'
                   '"pendingSettlement":{"active":true,"settlementId":"S1:REGULAR:R1"},'
                   '"lastSettledRunId":"run-league","lastAcknowledgedSettlementId":"",'
                   '"seasonHistory":{"schemaVersion":1}}')
        self.lua.globals().settledPayload = settled
        self.lua.execute("""
            newLeague(settledPayload)
            newRunState('{"state":"CLAIMED","run":{"runId":"run-league","state":"CLAIMED"}}')
            local result = _LeagueApplicationSupportLogic:SettleMatch(owner, 'run-league', {}, 'claim-1')
            assert(result.ok and result.duplicate == true, 'duplicate settle did not report duplicate=true')
            assert(rounds == 0, 'duplicate settle advanced the season a second time')
            assert(components['script.PlayerLeagueComponent']:GetData().season.currentRound == 2)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
