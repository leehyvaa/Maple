"""League token rewards: authored catalogs and production grant/UoW methods."""
import csv
import json
import unittest
import league_transaction_review as existing
from league_transaction_review import ROOT, create_harness


class LeagueTokenRewards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        for name in ("MasterDataValueLogic", "LeagueTicketPolicyLogic", "PlayerLeagueComponent",
                     "LeagueRewardChestDomainLogic", "LeagueSeasonRewardDomainLogic",
                     "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic"):
            cls.harness.load_class(name)
        cls.harness.load_class("LeagueApplicationSupportLogic", {"Deliver"})
        cls.harness.load_class("LeagueApplicationLogic", {"Failure", "RechargeTicket", "PickRewardChest", "EnsureSeason"})
        cls.harness.load_class("LeagueSeasonDomainLogic", {"IsDuelSeason"})

    def setUp(self):
        existing.LeagueTransactionReview.setUp(self)
        catalogs = {}
        for name in ("LeagueRewardChestData", "LeagueSeasonRewardData", "LeagueRuleData"):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(encoding="utf-8-sig") as source:
                catalogs[name] = list(csv.DictReader(source))
        self.lua.globals().catalog_json = json.dumps(catalogs)
        self.lua.execute('''
            catalogs = _HttpService:JSONDecode(catalog_json)
            _DataService = {GetTable=function(self,name)
                local rows=catalogs[name]
                return {GetRowCount=function() return #rows end,
                    GetCell=function(self,index,key) return rows[index][key] end}
            end}
            _GameDataRepositoryLogic = {GetTable=function(_,name) return _DataService:GetTable(name) end}
            local originalRule = _LeagueCatalogLogic.GetRuleInteger
            _LeagueCatalogLogic.GetRuleInteger=function(self,key)
                if key=='TEAM_COUNT' then return 12 end
                if key=='REWARD_CHEST_MAX_TOKEN_REWARD' then
                    for _,row in ipairs(catalogs.LeagueRuleData) do
                        if row.ruleKey==key then return tonumber(row.value) end
                    end
                    error('missing authored reward token limit')
                end
                return originalRule(self,key)
            end
            _DataSetManifestCatalogLogic={HasDeclaredRows=function() return true end}
            _LeagueCatalogLogic.GetTier=function(self,id) return {tierId=id} end
            _LeagueCatalogLogic.GetTiers=function() return {
                {tierId='BRONZE'}, {tierId='SILVER'}, {tierId='GOLD'},
                {tierId='PLATINUM'}, {tierId='DIAMOND'}} end
            _ResourceLedgerCatalogLogic.GetStore=function(self,id)
                if id=='gold' then return 'GOLD' end
                if string.find(id,'engraving_') then return 'STACKABLE' end
                return 'WALLET'
            end
            _ResourceLedgerCatalogLogic.AcceptsIntoStore=function(self,store,id)
                return store==self:GetStore(id)
            end
            _LeagueRewardChestDomainLogic.IsReady=false
            _LeagueSeasonRewardDomainLogic.IsReady=false
            assert(_LeagueRewardChestDomainLogic:EnsureLoaded())
            assert(_LeagueSeasonRewardDomainLogic:EnsureLoaded())
            local data=league:GetData()
            data.pendingSettlement={active=true,settlementId='settlement-test',rewardChest={
                grantOperationId='league-chest:token-test',pickedSlot=0,slots={
                    {slot=1,rewardId='TOKEN_300',itemId='expedition_token',amount=300},
                    {slot=2,rewardId='TOKEN_20',itemId='expedition_token',amount=20},
                    {slot=3,rewardId='TOKEN_50',itemId='expedition_token',amount=50}}}}
            league:Store(data)
            pick=function(slot) return _LeagueApplicationLogic:PickRewardChest(owner,'settlement-test',slot,'pick-test') end
        ''')

    def test_catalog_distribution_and_all_rank_bands(self):
        self.lua.execute('''
            local c=_LeagueRewardChestDomainLogic
            local tokenWeight,weightedAmount=0,0
            for _,row in ipairs(c.CachedRewards) do
                assert(row.rewardId~='TOKEN_300')
                if row.itemId=='expedition_token' then
                    tokenWeight=tokenWeight+row.weight
                    weightedAmount=weightedAmount+row.weight*row.amount
                    assert(row.amount<=100 and row.iconRuid~='' and row.labelKey=='shop.currency.expedition_token')
                end
            end
            assert(c.CachedTotalWeight==10000 and tokenWeight==3000 and weightedAmount==122000)
            local expected={BRONZE={60,45,30,20,10},SILVER={100,80,65,45,30},
                GOLD={150,130,110,80,60},PLATINUM={220,200,170,140,110},DIAMOND={300,280,240,200,160}}
            for tier,amounts in pairs(expected) do
                for i,rank in ipairs({1,2,4,7,10}) do
                    local items=_LeagueSeasonRewardDomainLogic:GetSeasonItems(tier,rank).items
                    assert(items.expedition_token==amounts[i] and items.gold==nil)
                end
            end
        ''')

    def test_missing_rank_band_fails_closed_before_rollover(self):
        self.lua.execute('''
            local original=catalogs.LeagueSeasonRewardData
            local remaining={}
            for _,row in ipairs(catalogs.LeagueSeasonRewardData) do
                if not (row.tierId=='BRONZE' and row.minRank=='10' and row.maxRank=='12') then
                    table.insert(remaining,row)
                end
            end
            catalogs.LeagueSeasonRewardData=remaining
            _LeagueSeasonRewardDomainLogic.IsReady=false
            assert(not _LeagueSeasonRewardDomainLogic:EnsureLoaded())
            assert(_LeagueSeasonRewardDomainLogic.LastErrorCode=='LEAGUE_SEASON_REWARD_RANK_GAP')
            catalogs.LeagueSeasonRewardData=original
            assert(_LeagueSeasonRewardDomainLogic:EnsureLoaded())
        ''')

    def test_season_rollover_waits_until_rank_reward_is_reserved(self):
        self.lua.execute('''
            local reward = _LeagueSeasonRewardDomainLogic
            local original = catalogs.LeagueSeasonRewardData
            _LeagueRivalRosterLogic = {NeedsRosterMigration=function() return false end}
            _LeaguePromotionDomainLogic = {ResolveCompletionIfDue=function() return {ok=true,code='IN_PROGRESS'} end}
            _LeagueTeamDomainLogic = {ReconcileEmblems=function() return false end}
            local histories, nextSeasons = 0, 0
            local domains = {league={
                PushSeasonHistory=function() histories=histories+1 end,
                HasPendingSettlement=function(_,data) return _PlayerLeagueComponent:HasPendingSettlement(data) end}}
            _LeagueApplicationLogic.CreateNextSeason=function()
                nextSeasons=nextSeasons+1
                return {ok=true,code='OK',mutated=true}
            end
            local completed={hasSeason=true,season={phase='COMPLETE',seasonIndex=1,seasonSeed=42,
                tierId='BRONZE',finalRank=4,outcome={rank=4,nextTierId='BRONZE'}}}
            catalogs.LeagueSeasonRewardData={}
            reward.IsReady=false
            local blocked=_LeagueApplicationLogic:EnsureSeason(owner,domains,completed,now)
            assert(not blocked.ok and blocked.code=='LEAGUE_SEASON_REWARD_PENDING')
            assert(histories==0 and nextSeasons==0)
            catalogs.LeagueSeasonRewardData=original
            local resumed=_LeagueApplicationLogic:EnsureSeason(owner,domains,completed,now)
            assert(resumed.ok and histories==1 and nextSeasons==1)
            assert(completed.seasonRewards.outbox['S1:SEASON']~=nil)

            local playoff={hasSeason=true,season={phase='PLAYOFF',seasonIndex=2,seasonSeed=43,
                tierId='BRONZE',finalRank=4}}
            catalogs.LeagueSeasonRewardData={}
            reward.IsReady=false
            local playoffBlocked=_LeagueApplicationLogic:EnsureSeason(owner,domains,playoff,now)
            assert(not playoffBlocked.ok and playoffBlocked.code=='LEAGUE_SEASON_REWARD_PENDING')
            catalogs.LeagueSeasonRewardData=original
            local playoffResumed=_LeagueApplicationLogic:EnsureSeason(owner,domains,playoff,now)
            assert(playoffResumed.ok and playoff.seasonRewards.outbox['S2:SEASON']~=nil)
            -- 2026-10-23 revamp: an open pre-revamp playoff restarts as a duel season right after its reward is queued.
            assert(nextSeasons==2 and playoff.legacySeasonArchive.season.phase=='PLAYOFF')
        ''')

    def test_one_selected_chest_survives_reload_without_duplicate_grant(self):
        self.lua.execute('''
            assert(pick(1).ok)
            assert(resources:GetData().wallet.expedition_token==300 and #writes==1)
            assert(persisted.League and persisted.Resources)
            league:Hydrate(persisted.League)
            resources:Hydrate(persisted.Resources)
            assert(pick(2).duplicate and pick(3).duplicate)
            assert(resources:GetData().wallet.expedition_token==300 and #writes==1)
        ''')

    def test_chest_failed_save_rolls_back_then_retry_grants_once(self):
        self.lua.execute('''
            local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            save_ok=false
            assert(pick(1).code=='SAVE_FAILED')
            assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
            save_ok=true
            assert(pick(1).ok and resources:GetData().wallet.expedition_token==300)
        ''')

    def test_frozen_chest_over_cap_rejected_without_mutation(self):
        self.lua.execute('''
            local data=league:GetData()
            data.pendingSettlement.rewardChest.slots[1].amount=301
            league:Store(data)
            local before=resources.PayloadJson
            assert(pick(1).code=='LEAGUE_REWARD_CHEST_TOKEN_LIMIT')
            assert(resources.PayloadJson==before and #writes==0)
        ''')

    def test_loaders_reject_over_cap_including_split_season_rows(self):
        self.lua.execute('''
            for _,row in ipairs(catalogs.LeagueRewardChestData) do
                if row.itemId=='expedition_token' then row.amount='301' break end
            end
            _LeagueRewardChestDomainLogic.IsReady=false
            assert(not _LeagueRewardChestDomainLogic:EnsureLoaded())
            assert(_LeagueRewardChestDomainLogic.LastErrorCode=='LEAGUE_REWARD_CHEST_TOKEN_LIMIT')
            local extra=nil
            for _,row in ipairs(catalogs.LeagueSeasonRewardData) do
                if row.itemId=='expedition_token' and tonumber(row.amount)==300 then extra=copy(row) break end
            end
            assert(extra)
            extra.amount='1'
            table.insert(catalogs.LeagueSeasonRewardData,extra)
            _LeagueSeasonRewardDomainLogic.IsReady=false
            assert(not _LeagueSeasonRewardDomainLogic:EnsureLoaded())
            assert(_LeagueSeasonRewardDomainLogic.LastErrorCode=='LEAGUE_SEASON_REWARD_TOKEN_LIMIT')
        ''')

    def test_hidden_chests_expose_no_rewards_before_pick(self):
        self.lua.execute('''
            local chest=league:GetData().pendingSettlement.rewardChest
            local hidden=_LeagueRewardChestDomainLogic:BuildView(chest)
            assert(hidden.count==3 and not hidden.picked and hidden.slots==nil)
            assert(pick(1).ok)
            local shown=_LeagueRewardChestDomainLogic:BuildView(league:GetData().pendingSettlement.rewardChest)
            assert(shown.picked and #shown.slots==3 and shown.slots[1].iconRuid~='')
        ''')

    def test_frozen_season_over_cap_is_retained_without_grant(self):
        self.lua.execute('''
            local state={seasonRewards={schemaVersion=1,lastEnqueuedSeasonIndex=1,outbox={
                test={operationId='league-season:test',items={expedition_token=301}}}}}
            local before=resources.PayloadJson
            assert(#_LeagueApplicationSupportLogic:Deliver({resources=resources},state)==0)
            assert(state.seasonRewards.outbox.test and resources.PayloadJson==before)
        ''')

    def test_season_enqueue_deliver_and_receipt_replay(self):
        self.lua.execute('''
            _GrowthItemCatalogLogic={GetSnapshot=function() return nil end}
            local logic=_LeagueSeasonRewardDomainLogic
            local data={}
            local season={phase='COMPLETE',seasonIndex=1,seasonSeed=42,tierId='BRONZE',finalRank=4}
            assert(logic:EnqueueRegularSeasonReward(data,season)==1)
            assert(logic:EnqueueRegularSeasonReward(data,season)==0)
            local frozen=copy(data)
            local received=_LeagueApplicationSupportLogic:Deliver({resources=resources},data)
            assert(#received==1 and received[1].items[1].itemId=='expedition_token')
            assert(resources:GetData().wallet.expedition_token==30)
            assert(not logic:HasOutbox(data))
            assert(#_LeagueApplicationSupportLogic:Deliver({resources=resources},frozen)==1)
            assert(resources:GetData().wallet.expedition_token==30)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
