"""Execute production League/Resources/UoW methods; replace only engine IO and catalogs."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class LeagueTransactionReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        cls.harness.load_class("LeagueApplicationLogic", {"Failure", "RechargeTicket"})
        cls.harness.load_class("LeagueApplicationSupportLogic", {"IsLeagueUnlocked"})
        cls.harness.load_class("ExpeditionProgressionDomainLogic", {"IsLeagueUnlocked", "LeagueUnlockLevel"})
        cls.harness.load_class("LeagueTicketPolicyLogic")
        cls.harness.load_class("PlayerLeagueComponent")

    def setUp(self):
        self.lua.execute("""
            day, save_ok, writes, persisted, dirty, bundle_amount = 1, true, {}, {}, {}, 1
            _MasterDataValueLogic.CopyJsonSafe = _MasterDataValueLogic.CopyValue
            _LeagueCatalogLogic = {
                EnsureLoaded = function() return true end,
                GetRuleInteger = function(self, key)
                    return ({TICKET_MAX=10, TICKET_HOLD_MAX=20, TICKET_RECHARGE_COST=30, TICKET_RECHARGE_AMOUNT=bundle_amount,
                        TICKET_RECHARGE_DAILY_LIMIT=3, TICKET_DAILY_GRANT=1, SEASON_HISTORY_RETAINED=6})[key] or 0
                end
            }
            _UtcSchedulePolicyLogic = {
                NowUtcMs = function() return day * 86400000 end,
                GetCycleId = function() return tostring(day) end,
                IsCurrentCycleOrLater = function(self, id) return id == tostring(day) end,
                GetNextBoundaryUtcMs = function() return (day+1) * 86400000 end
            }
            _ResourceLedgerCatalogLogic = {
                AcceptsIntoStore = function(self, store, key)
                    return store == 'WALLET' and key == 'dimension_crystal'
                end
            }
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function() return 256 end
            _PersistenceDomainRegistryLogic.LeagueKey = 'League'
            _PersistenceDomainRegistryLogic.ResourcesKey = 'Resources'
            _PersistenceDomainRegistryLogic.GetDescriptor = function(self, key)
                local names = {League='script.PlayerLeagueComponent', Resources='script.PlayerResourceComponent'}
                return names[key] and {componentType=names[key]} or nil
            end
            -- _T is the engine per-instance table every component has; the UoW request-unit port writes to it.
            coordinator = {_T={}, WriteInProgress=false,
                MarkDomainDirty=function(self, key) dirty[key]=true end}
            manager = {LoadComplete=true, LoadSucceeded=true, RequestReady=true,
                MarkDomainsDirty=function(self, keys)
                    for _, key in ipairs(keys) do dirty[key]=true end
                end,
                SaveDomainsAtomicAndWait=function(self, keys, reason)
                    table.insert(writes, {keys=keys, reason=reason})
                    if not save_ok then return false end
                    for _, key in ipairs(keys) do
                        local name = _PersistenceDomainRegistryLogic:GetDescriptor(key).componentType
                        persisted[key] = owner:GetComponent(name).PayloadJson
                    end
                    return true
                end}
            league = setmetatable({CachedJson='', _T={}, TuningValue=0}, {__index=_PlayerLeagueComponent})
            resources = setmetatable({CachedJson='', _T={}}, {__index=_PlayerResourceComponent})
            owner = {GetComponent=function(self, name)
                return ({['script.PlayerDBManagerComponent']=manager,
                    ['script.PlayerSaveCoordinatorComponent']=coordinator,
                    ['script.PlayerLeagueComponent']=league,
                    ['script.PlayerResourceComponent']=resources})[name]
                end}
            league.Entity, resources.Entity = owner, owner
            league:Hydrate(_HttpService:JSONEncode({schemaVersion=1, dataVersion=1, hasSeason=false,
                ticket={balance=1, grantCycleId='1', rechargeCycleId='1', rechargeCount=0},
                seasonHistory={schemaVersion=1}}))
            resources:Hydrate(_HttpService:JSONEncode({schemaVersion=4, dataVersion=1, gold=0,
                wallet={schemaVersion=1, dimension_crystal=1000},
                appliedOps={schemaVersion=1}, appliedOpOrder={'__ORDER_SENTINEL__'}}))
            -- Payment scenarios start from an account already eligible for the live level gate.
            core = {GetExpeditionProgression=function() return {level=2} end}
            _LeagueApplicationLogic.ResolveDomains = function() return {league=league, resources=resources, core=core} end
            _LeagueApplicationLogic.ResolveProfile = function() return {} end
            _LeagueProjectionSupportLogic.BuildLeagueView = function(self, data)
                return {ticket=_MasterDataValueLogic:CopyValue(data.ticket)}
            end
            purchase = function(id) return _LeagueApplicationLogic:RechargeTicket(owner, id) end
        """)

    def test_repeated_action_never_grants_a_second_ticket(self):
        self.lua.execute("""
            assert(purchase('recharge-123').ok)
            assert(purchase('recharge-123').ok)
            assert(league:GetData().ticket.balance == 2, 'replayed payment granted another ticket')
            assert(league:GetData().ticket.rechargeCount == 1, 'replay spent another daily purchase')
            assert(resources:GetData().wallet.dimension_crystal == 970)
        """)

    def test_full_bundle_can_cross_ten_and_survives_reload_without_duplicate_payment(self):
        self.lua.execute("""
            bundle_amount=5
            local data=league:GetData();data.ticket.balance=9;league:Store(data)
            assert(purchase('cross-ten').ok)
            assert(league:GetData().ticket.balance==14,'paid bundle was clipped at ten')
            assert(resources:GetData().wallet.dimension_crystal==970)
            league:Hydrate(persisted.League);resources:Hydrate(persisted.Resources)
            local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            assert(purchase('cross-ten').ok,'paid retry must succeed even above ten')
            assert(#writes==1 and league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
            local full=league:GetData();full.ticket.balance=20;league:Store(full)
            beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            local blocked=purchase('at-twenty')
            assert(not blocked.ok and blocked.code=='LEAGUE_TICKET_FULL')
            assert(#writes==1 and league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
        """)

    def test_crossing_bundle_rollback_and_daily_limit_do_not_lose_wallet_or_passes(self):
        self.lua.execute("""
            bundle_amount=5
            local data=league:GetData();data.ticket.balance=9;league:Store(data)
            local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            save_ok=false;assert(not purchase('cross-fail').ok)
            assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
            save_ok=true;assert(purchase('cross-fail').ok)
            assert(league:GetData().ticket.balance==14 and resources:GetData().wallet.dimension_crystal==970)
            data=league:GetData();data.ticket.balance=9;data.ticket.rechargeCount=3;league:Store(data)
            beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            local result=purchase('daily-limit')
            assert(not result.ok and result.code=='LEAGUE_TICKET_RECHARGE_LIMIT')
            assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources and #writes==2)
        """)

    def test_fifteen_can_buy_to_twenty_but_sixteen_to_twenty_cannot_pay(self):
        self.lua.execute("""
            bundle_amount=5
            local data=league:GetData();data.ticket.balance=15;league:Store(data)
            assert(purchase('fill-twenty').ok)
            assert(league:GetData().ticket.balance==20 and resources:GetData().wallet.dimension_crystal==970)
            for balance=16,20 do
                data=league:GetData();data.ticket.balance=balance;league:Store(data)
                local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
                local result=purchase('overflow-'..tostring(balance))
                assert(not result.ok and result.code=='LEAGUE_TICKET_FULL')
                assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources and #writes==1)
            end
        """)

    def test_paid_overflow_survives_daily_grant_and_consume_refund(self):
        self.lua.execute("""
            bundle_amount=5
            local policy=_LeagueTicketPolicyLogic
            for balance=0,15 do
                local state={balance=balance,grantCycleId='1',rechargeCycleId='1',rechargeCount=0}
                assert(policy:EvaluateRecharge(state,86400000).ok)
            end
            for balance=16,24 do
                local state={balance=balance,grantCycleId='1',rechargeCycleId='1',rechargeCount=0}
                assert(policy:EvaluateRecharge(state,86400000).code=='LEAGUE_TICKET_FULL')
            end
            local state={balance=14,grantCycleId='1',rechargeCycleId='1',rechargeCount=1}
            day=2;policy:RefreshDailyGrant(state,day*86400000)
            assert(state.balance==14 and state.rechargeCount==0,'daily grant clipped paid overflow')
            assert(policy:Consume(state,day*86400000).ok and state.balance==13)
            policy:Refund(state);assert(state.balance==14,'aborted entry clipped paid overflow')
            local encoded=_HttpService:JSONEncode(state)
            local restored=policy:NormalizeTicketState(_HttpService:JSONDecode(encoded))
            assert(restored.balance==14 and restored.rechargeCount==0)
            local view=policy:BuildTicketView(restored,day*86400000)
            assert(view.maximum==20 and view.freeMaximum==10,'UI must project the paid and free limits separately')
            day=3;restored.balance=9;policy:RefreshDailyGrant(restored,day*86400000)
            assert(restored.balance==10,'free grants must still stop at ten')
        """)

    def test_success_atomically_saves_both_domains_and_survives_reload(self):
        self.lua.execute("""
            assert(purchase('recharge-123').ok)
            assert(#writes == 1, 'purchase acknowledged without an atomic save')
            assert(#writes[1].keys == 2 and persisted.League and persisted.Resources,
                'ticket and debit must share the same commit')
            league:Hydrate(persisted.League)
            resources:Hydrate(persisted.Resources)
            assert(league:GetData().ticket.balance == 2)
            assert(resources:GetData().wallet.dimension_crystal == 970)
            assert(purchase('recharge-123').ok)
            assert(league:GetData().ticket.balance == 2 and #writes == 1)
        """)

    def test_failed_save_rolls_back_ticket_wallet_and_receipt(self):
        self.lua.execute("""
            local beforeLeague, beforeResources = league.PayloadJson, resources.PayloadJson
            save_ok = false
            local result = purchase('recharge-123')
            assert(not result.ok and result.code == 'SAVE_FAILED', 'must not acknowledge an unsaved purchase')
            assert(league.PayloadJson == beforeLeague and resources.PayloadJson == beforeResources,
                'failed save left a partial debit or grant')
            save_ok = true
            assert(purchase('recharge-123').ok)
            assert(league:GetData().ticket.balance == 2 and resources:GetData().wallet.dimension_crystal == 970)
        """)

    def test_replay_after_daily_limit_is_noop_success(self):
        self.lua.execute("""
            for index=1,3 do assert(purchase('recharge-00'..index).ok) end
            local beforeLeague, beforeResources = league.PayloadJson, resources.PayloadJson
            assert(purchase('recharge-001').ok, 'already-paid operation is not a new daily purchase')
            assert(league.PayloadJson == beforeLeague and resources.PayloadJson == beforeResources)
            assert(#writes == 3)
            assert(not purchase('recharge-004').ok)
        """)

    def test_unready_persistence_does_not_mutate_either_domain(self):
        self.lua.execute("""
            manager.LoadSucceeded = false
            local beforeLeague, beforeResources = league.PayloadJson, resources.PayloadJson
            assert(not purchase('recharge-123').ok)
            assert(league.PayloadJson == beforeLeague and resources.PayloadJson == beforeResources)
            assert(#writes == 0)
        """)

    def test_insufficient_funds_does_not_issue_a_ticket(self):
        self.lua.execute("""
            local data = resources:CreateWorkingCopy()
            data.wallet.dimension_crystal = 0
            resources:ReplaceData(data)
            local result = purchase('recharge-123')
            assert(not result.ok and result.code == 'RESOURCE_LOW_dimension_crystal')
            assert(league:GetData().ticket.balance == 1 and league:GetData().ticket.rechargeCount == 0)
            assert(resources:GetData().appliedOps['recharge-123-league-ticket'] == nil)
            assert(#writes == 0)
        """)

    def test_history_keeps_numerically_newest_seasons_past_nine(self):
        self.lua.execute("""
            local data = league:GetData()
            for index=1,12 do
                league:PushSeasonHistory(data, {seasonIndex=index, tierId='BRONZE',
                    outcome={rank=1, classification='STAYED'}})
            end
            for index=1,6 do assert(data.seasonHistory['S'..index] == nil, 'old history retained') end
            for index=7,12 do assert(data.seasonHistory['S'..index] ~= nil, 'recent history evicted') end
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
