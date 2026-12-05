"""Actual League ACK/rollover/enqueue/ledger/aggregate/UoW integration fixture.

No production patches. Native JSON, owner/component lookup, catalog access,
atomic-save success/failure and projection/publication are explicit ports.
Unrelated opponent generation is a fixed 12-team port; actual season creation
and schedule construction still run. VERSION_CONFLICT is injected by passing a
wrong expectedVersion to the actual inventory writer, not by replacing Grant,
Deliver or ACK with canned results. This is a recovery contract fixture, not
proof that the injected failure occurs in current normal gameplay.

The save port records participant payloads all-or-none; it does NOT exercise
PlayerDBManager preparation/validation, native Transact, yield races, account
serialization, platform reconnect or Maker typing/JSON marshalling. Reloads
invoke actual aggregate Hydrate against bytes captured by that port. The
bounded-receipt eviction policy is deliberately outside this fixture.
"""
import csv
import json
import unittest
from league_transaction_review import ROOT, create_harness


class LeagueSeasonRewardOutboxRollover(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        for name in (
            "MasterDataValueLogic", "LeagueTicketPolicyLogic", "PlayerLeagueComponent",
            "LeagueRewardChestDomainLogic", "LeagueSeasonRewardDomainLogic",
            "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic",
            "PaidRandomConsumablePolicyLogic", "DeterministicRandomLogic",
            "LeaguePromotionDomainLogic", "LeagueScheduleDomainLogic",
        ):
            cls.harness.load_class(name)
        cls.harness.load_class("LeagueSeasonDomainLogic", {
            "CreateSeason", "CreateDuelSeason", "IsDuelSeason", "HasRemainingRound", "HasRemainingPlayoffMatch"})
        cls.harness.load_class("LeagueApplicationSupportLogic", {"Deliver"})
        cls.harness.load_class("LeagueApplicationLogic", {
            "AcknowledgeSettlement", "EnsureSeason", "CreateNextSeason"})
        cls.harness.load_class("PlayerInventoryComponent", {
            "Hydrate", "GetData", "RestorePayload", "CreateWorkingCopy",
            "AddStackableOnce", "GetStackableAmount", "ValidatePayload"})
        cls.harness.load_class("PlayerInventorySupportLogic", {
            "CanonicalEngravingScrollId", "IsRetiredUnusedMaterial", "GetPayloadCompatibilityCode"})
        cls.harness.load_class("InventoryOperationCatalogLogic", {
            "CanonicalEngravingScrollId", "IsRetiredUnusedMaterial", "IsDungeonOnlyItem", "IsDungeonOnlyFlower"})
        cls.harness.load_class("SkillProjectionDomainLogic", {"LegacyFragmentStoneRate"})
        cls.lua.execute("""
            production_core={ack=_LeagueApplicationLogic.AcknowledgeSettlement,
                ensure=_LeagueApplicationLogic.EnsureSeason,
                rollover=_LeagueApplicationLogic.CreateNextSeason,
                create=_LeagueSeasonDomainLogic.CreateDuelSeason,
                enqueue=_LeagueSeasonRewardDomainLogic.EnqueueRegularSeasonReward,
                deliver=_LeagueApplicationSupportLogic.Deliver,
                grant=_ResourceLedgerSupportLogic.Grant,
                commit=_PersistenceUnitOfWorkLogic.Commit}
        """)

    def setUp(self):
        catalogs = {}
        for name in ("LeagueRewardChestData", "LeagueSeasonRewardData", "LeagueTierData",
                     "LeagueRuleData", "ResourceLedgerData", "PersistenceRuntimePolicyData",
                     "EquipmentCatalogData"):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(
                    encoding="utf-8-sig", newline="") as source:
                catalogs[name] = list(csv.DictReader(source))
        expected = {}
        for tier in ("BRONZE", "SILVER"):
            items = {}
            for row in catalogs["LeagueSeasonRewardData"]:
                if (row["enabled"] == "true" and row["rewardKind"] == "SEASON"
                        and row["tierId"] == tier
                        and int(row["minRank"]) <= 1 <= int(row["maxRank"])):
                    items[row["itemId"]] = items.get(row["itemId"], 0) + int(row["amount"])
            self.assertGreater(items.get("expedition_token", 0), 0)
            self.assertGreater(items.get("engraving_refine_stone_free", 0), 0)
            expected[tier] = items
        self.lua.globals().catalog_json = json.dumps(catalogs)
        self.lua.globals().expected_json = json.dumps(expected)
        self.lua.execute("""
            catalogs=_HttpService:JSONDecode(catalog_json)
            expected=_HttpService:JSONDecode(expected_json)
            now,save_ok,stack_conflict=86400000,true,false
            writes,persisted,dirty,observed={},{},{},{}
            function log(...) table.insert(observed,table.concat({...},' ')) end
            function log_warning(...) table.insert(observed,table.concat({...},' ')) end
            function saw(fragment)
                for _,line in ipairs(observed) do
                    if string.find(line,fragment,1,true) then return true end
                end
                return false
            end
            _GameDataRepositoryLogic={GetTable=function(_,name)
                local rows=assert(catalogs[name],name)
                return {GetRowCount=function() return #rows end,
                    GetCell=function(_,index,key) return rows[index][key] end}
            end}
            _DataSetManifestCatalogLogic={HasDeclaredRows=function() return true end}
            local tiers,tiersById,rules,stores,limits={},{},{},{},{}
            for _,row in ipairs(catalogs.LeagueTierData) do
                if row.enabled=='true' then
                    local tier=copy(row)
                    tier.tierOrder=tonumber(row.tierOrder)
                    -- Duel side size and series length (2026-10-23) are integers like the production loader.
                    tier.battleSize=tonumber(row.battleSize); tier.roundsToWin=tonumber(row.roundsToWin)
                    tier.revealOpponents=row.revealOpponents=='true'
                    table.insert(tiers,tier); tiersById[tier.tierId]=tier
                end
            end
            for _,row in ipairs(catalogs.LeagueRuleData) do rules[row.ruleKey]=tonumber(row.value) end
            for _,row in ipairs(catalogs.ResourceLedgerData) do
                if row.enabled=='true' then stores[row.itemId]=row.store end
            end
            for _,row in ipairs(catalogs.PersistenceRuntimePolicyData) do
                if row.enabled=='true' and row.valueType=='INTEGER' then
                    limits[row.policyKey]=tonumber(row.numberValue)
                end
            end
            _LeagueCatalogLogic={EnsureLoaded=function() return true end,
                GetRuleInteger=function(_,key) return assert(rules[key],key) end,
                GetTier=function(_,id) return tiersById[id] end,
                GetTiers=function() return tiers end}
            _ResourceLedgerCatalogLogic={GetStore=function(_,id) return stores[id] or '' end,
                AcceptsIntoStore=function(_,store,id) return stores[id]==store end}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function(_,key)
                return assert(limits[key],key)
            end
            _PersistenceDomainRegistryLogic.LeagueKey='League'
            _UtcSchedulePolicyLogic={NowUtcMs=function() return now end}
            _GrowthItemCatalogLogic={GetSnapshot=function() return nil end}
            -- 32926403c: the inventory compatibility gate resolves every owned EQUIPMENT row against the current
            -- equipment catalog. Explicit data-backed port over the authored enabled template ids.
            local equipmentTemplates={}
            for _,row in ipairs(catalogs.EquipmentCatalogData) do
                if row.enabled=='true' then equipmentTemplates[row.templateId]={id=row.templateId,slot=row.slot} end
            end
            _EquipmentCatalogLogic={EnsureLoaded=function() return true end,
                GetOwned=function(_,id) return equipmentTemplates[id or ''] end}
            _LeagueRewardChestDomainLogic.IsReady=false
            _LeagueSeasonRewardDomainLogic.IsReady=false
            _LeagueScheduleDomainLogic.TuningValue=0
            assert(_LeagueRewardChestDomainLogic:EnsureLoaded())
            assert(_LeagueSeasonRewardDomainLogic:EnsureLoaded())

            -- Unrelated AI roster generation is fixed; season and schedule are authored methods.
            _LeagueRivalRosterLogic={NeedsRosterMigration=function() return false end,
                ReferenceRoster=function() return {{power=10},{power=20},{power=30}} end,
                -- Every rollover since the 2026-10-23 revamp creates a tier-sized duel season.
                ReferenceRosterOfSize=function(_,_,_,size)
                    local roster={}
                    for index=1,size do roster[index]={power=10*index} end
                    return roster
                end,
                GradeAnchor=function() return 60 end}
            _LeagueTeamDomainLogic={ReconcileEmblems=function() return false end,
                BuildSeasonTeams=function(_,request)
                    local teams={}
                    for index=1,rules.TEAM_COUNT do
                        teams[index]={teamId='fixture-team-'..index,isPlayer=index==1,
                            power=request.playerPower,source='GENERATED'}
                    end
                    return {ok=true,code='OK',teams=teams}
                end}
            _DiamondLeagueRegistrationLogic={FlushPublication=function() return {ok=true} end}
            _LeagueProjectionSupportLogic.BuildLeagueView=function(_,data)
                return {seasonIndex=data.season.seasonIndex,phase=data.season.phase}
            end
            core={GetOrCreatePublicOwnerId=function() return 'outbox-fixture-owner' end}
            -- Native components always carry the transient _T table; the UoW request-unit port (922076a5d) reads it.
            coordinator={_T={},WriteInProgress=false,MarkDomainDirty=function(_,key) dirty[key]=true end}
            manager={LoadComplete=true,LoadSucceeded=true,RequestReady=true,
                MarkDomainsDirty=function(_,keys)
                    for _,key in ipairs(keys) do dirty[key]=true end
                end,
                SaveDomainsAtomicAndWait=function(_,keys,reason)
                    table.insert(writes,{keys=copy(keys),reason=reason,ok=save_ok})
                    if not save_ok then return false end
                    local staged={}
                    for _,key in ipairs(keys) do
                        local descriptor=assert(_PersistenceDomainRegistryLogic:GetDescriptor(key))
                        staged[key]=assert(owner:GetComponent(descriptor.componentType)).PayloadJson
                    end
                    for key,payload in pairs(staged) do persisted[key]=payload end
                    return true
                end}
            league=setmetatable({CachedJson='',_T={},TuningValue=0},{__index=_PlayerLeagueComponent})
            resources=setmetatable({CachedJson='',_T={}},{__index=_PlayerResourceComponent})
            inventory=setmetatable({CachedJson='',_T={}},{__index=_PlayerInventoryComponent})
            owner={GetComponent=function(_,name)
                return ({['script.PlayerDBManagerComponent']=manager,
                    ['script.PlayerSaveCoordinatorComponent']=coordinator,
                    ['script.PlayerCoreDataComponent']=core,
                    ['script.PlayerLeagueComponent']=league,
                    ['script.PlayerResourceComponent']=resources,
                    ['script.PlayerInventoryComponent']=inventory})[name]
            end}
            league.Entity,resources.Entity,inventory.Entity=owner,owner,owner
            domains={league=league,resources=resources,inventory=inventory,core=core}
            _LeagueApplicationLogic.ResolveDomains=function() return domains end
            _LeagueApplicationLogic.ResolveProfile=function() return {emblemId=''} end
            league:Hydrate(league:BuildDefaultPayload())
            resources:Hydrate(_HttpService:JSONEncode({schemaVersion=4,dataVersion=1,gold=0,
                wallet={schemaVersion=1,dimension_crystal=0,expedition_token=0},
                appliedOps={schemaVersion=1},appliedOpOrder={'__ORDER_SENTINEL__'}}))
            inventory:Hydrate(_HttpService:JSONEncode({schemaVersion=2,dataVersion=1,capacity=1,
                items={schemaVersion=1},equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1},appliedOps={schemaVersion=1}}))
            assert(inventory:ValidatePayload())
            local writer=_PlayerInventoryComponent.AddStackableOnce
            inventory.AddStackableOnce=function(self,id,item,amount,version)
                -- Controlled optimistic-lock fault; the production writer decides the failure.
                return writer(self,id,item,amount,stack_conflict and version+1 or version)
            end
            complete=function(index,tier,nextTier,settlementId)
                local data=league:GetData()
                local season=assert(data.hasSeason and data.season)
                assert(season.seasonIndex==index and season.tierId==tier)
                season.phase='COMPLETE'; season.seasonIndex=index; season.tierId=tier
                season.finalRank=1
                season.outcome={rank=1,classification='PROMOTED_DIRECT',nextTierId=nextTier}
                league:SetSeason(data,season)
                league:SetPendingSettlement(data,{settlementId=settlementId})
                league:Store(data)
            end
            ack=function(id) return _LeagueApplicationLogic:AcknowledgeSettlement(owner,id,'ack:'..id) end
            reload=function()
                league:Hydrate(assert(persisted.League))
                resources:Hydrate(assert(persisted.Resources))
                inventory:Hydrate(assert(persisted.Inventory))
            end
            assert(_LeagueApplicationLogic.AcknowledgeSettlement==production_core.ack)
            assert(_LeagueApplicationLogic.EnsureSeason==production_core.ensure)
            assert(_LeagueApplicationLogic.CreateNextSeason==production_core.rollover)
            assert(_LeagueSeasonDomainLogic.CreateDuelSeason==production_core.create)
            assert(_LeagueSeasonRewardDomainLogic.EnqueueRegularSeasonReward==production_core.enqueue)
            assert(_LeagueApplicationSupportLogic.Deliver==production_core.deliver)
            assert(_ResourceLedgerSupportLogic.Grant==production_core.grant)
            assert(_PersistenceUnitOfWorkLogic.Commit==production_core.commit)
            local initial=league:GetData()
            assert(_LeagueApplicationLogic:CreateNextSeason(owner,domains,initial,'BRONZE',1,now).ok)
            firstSeed=initial.season.seasonSeed
            league:Store(initial)
            complete(1,'BRONZE','SILVER','settlement-1')
            assert(league:ValidatePayload())
            persisted.League,persisted.Resources,persisted.Inventory=
                league.PayloadJson,resources.PayloadJson,inventory.PayloadJson
        """)

    def test_partial_grant_rolls_over_and_exact_ack_retries_after_reload(self):
        self.lua.execute("""
            stack_conflict=true
            local first=ack('settlement-1')
            assert(first.ok and #first.league.seasonRewards==0)
            local data=league:GetData()
            local entry=assert(data.seasonRewards.outbox['S1:SEASON'])
            local operationId=entry.operationId
            assert(operationId=='league-season:BRONZE:S1:'..tostring(firstSeed))
            assert(data.season.seasonIndex==2 and data.season.tierId=='SILVER')
            assert(data.lastAcknowledgedSettlementId=='settlement-1')
            assert(data.seasonHistory.S1 and not data.pendingSettlement.active)
            assert(resources:GetData().wallet.expedition_token==expected.BRONZE.expedition_token)
            assert(resources:GetData().appliedOps[operationId..':wallet']==true)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==0)
            assert(saw('code=VERSION_CONFLICT') and saw('DE-LEAGUE DUEL_SEASON_CREATED'))
            assert(#writes==1 and writes[1].reason=='LEAGUE_SETTLEMENT_ACK')
            assert(#writes[1].keys==2 and persisted.League and persisted.Resources)
            reload()
            local beforeLeague,beforeResources,beforeInventory=league.PayloadJson,resources.PayloadJson,inventory.PayloadJson
            assert(ack('wrong-settlement').code=='LEAGUE_SETTLEMENT_NOT_PENDING')
            assert(#writes==1 and league.PayloadJson==beforeLeague
                and resources.PayloadJson==beforeResources and inventory.PayloadJson==beforeInventory)
            stack_conflict=false
            local retry=ack('settlement-1')
            assert(retry.ok and #retry.league.seasonRewards==1)
            assert(not _LeagueSeasonRewardDomainLogic:HasOutbox(league:GetData()))
            assert(resources:GetData().wallet.expedition_token==expected.BRONZE.expedition_token)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==expected.BRONZE.engraving_refine_stone_free)
            assert(inventory:GetData().appliedOps[operationId..':stack:engraving_refine_stone_free']==true)
            reload()
            assert(ack('settlement-1').ok)
            assert(resources:GetData().wallet.expedition_token==expected.BRONZE.expedition_token)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==expected.BRONZE.engraving_refine_stone_free)
        """)

    def test_failed_ack_save_restores_all_three_payloads_then_retries_once(self):
        self.lua.execute("""
            local beforeLeague,beforeResources,beforeInventory=league.PayloadJson,resources.PayloadJson,inventory.PayloadJson
            save_ok=false
            local failed=ack('settlement-1')
            assert(not failed.ok and failed.code=='SAVE_FAILED')
            assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources
                and inventory.PayloadJson==beforeInventory)
            assert(persisted.League==beforeLeague and persisted.Resources==beforeResources
                and persisted.Inventory==beforeInventory)
            assert(#writes==1 and #writes[1].keys==3 and not writes[1].ok)
            assert(league:GetData().pendingSettlement.active and league:GetData().season.seasonIndex==1)
            assert(resources:GetData().wallet.expedition_token==0
                and inventory:GetStackableAmount('engraving_refine_stone_free')==0)
            save_ok=true
            local retried=ack('settlement-1')
            assert(retried.ok and #retried.league.seasonRewards==1)
            assert(#writes==2 and #writes[2].keys==3 and writes[2].ok)
            reload()
            assert(league:GetData().season.seasonIndex==2 and not league:GetData().pendingSettlement.active)
            assert(ack('settlement-1').ok)
            assert(resources:GetData().wallet.expedition_token==expected.BRONZE.expedition_token)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==expected.BRONZE.engraving_refine_stone_free)
        """)

    def test_later_ack_recovers_old_outbox_after_history_pruning(self):
        self.lua.execute("""
            league.TuningValue=1 -- explicit history-retention stress input, not a policy change
            stack_conflict=true
            assert(ack('settlement-1').ok)
            local oldEntry=copy(league:GetData().seasonRewards.outbox['S1:SEASON'])
            complete(2,'SILVER','GOLD','settlement-2')
            local second=ack('settlement-2')
            assert(second.ok and #second.league.seasonRewards==0)
            local data=league:GetData()
            assert(data.season.seasonIndex==3 and data.season.tierId=='GOLD')
            assert(data.seasonHistory.S1==nil and data.seasonHistory.S2~=nil)
            assert(data.seasonRewards.outbox['S1:SEASON'].operationId==oldEntry.operationId)
            assert(data.seasonRewards.outbox['S2:SEASON']~=nil)
            local tokenTotal=expected.BRONZE.expedition_token+expected.SILVER.expedition_token
            local stoneTotal=expected.BRONZE.engraving_refine_stone_free+expected.SILVER.engraving_refine_stone_free
            assert(resources:GetData().wallet.expedition_token==tokenTotal)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==0)
            reload()
            stack_conflict=false
            local recovered=ack('settlement-2')
            assert(recovered.ok and #recovered.league.seasonRewards==2)
            assert(recovered.league.seasonRewards[1].seasonIndex==1
                and recovered.league.seasonRewards[2].seasonIndex==2)
            assert(not _LeagueSeasonRewardDomainLogic:HasOutbox(league:GetData()))
            assert(resources:GetData().wallet.expedition_token==tokenTotal)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==stoneTotal)
            reload()
            assert(ack('settlement-2').ok)
            assert(resources:GetData().wallet.expedition_token==tokenTotal)
            assert(inventory:GetStackableAmount('engraving_refine_stone_free')==stoneTotal)
        """)

    def test_all_gold_and_higher_rank_bands_add_one_epic_awakening_stone(self):
        self.lua.execute("""
            local catalog=_LeagueSeasonRewardDomainLogic
            for _,tier in ipairs({'BRONZE','SILVER','GOLD','PLATINUM','DIAMOND'}) do
                for rank=1,12 do
                    local items=catalog:GetSeasonItems(tier,rank).items
                    local expected=(tier=='GOLD' or tier=='PLATINUM' or tier=='DIAMOND') and 1 or 0
                    assert((items.awakening_stone_low or 0)==expected,tier..':'..rank)
                    assert(items.awakening_stone_mid==nil and items.awakening_stone_high==nil)
                    assert((items.expedition_token or 0)>0)
                end
            end
            local data={}
            assert(catalog:EnqueueRegularSeasonReward(data,{phase='REGULAR',tierId='GOLD',seasonIndex=1,finalRank=1})==0)
            assert(data.seasonRewards==nil,'regular rounds must finish before paying')
        """)

    def test_gold_reward_save_failure_reload_and_duplicate_ack_preserve_one_stone(self):
        self.lua.execute("""
            assert(ack('settlement-1').ok)
            complete(2,'SILVER','GOLD','settlement-2');assert(ack('settlement-2').ok)
            complete(3,'GOLD','PLATINUM','settlement-3')
            local beforeLeague,beforeResources,beforeInventory=league.PayloadJson,resources.PayloadJson,inventory.PayloadJson
            save_ok=false
            assert(ack('settlement-3').code=='SAVE_FAILED')
            assert(league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources and inventory.PayloadJson==beforeInventory)
            assert(inventory:GetStackableAmount('awakening_stone_low')==0)
            save_ok=true
            local paid=ack('settlement-3')
            assert(paid.ok and #paid.league.seasonRewards==1)
            assert(#paid.league.seasonRewards[1].items==4)
            assert(inventory:GetStackableAmount('awakening_stone_low')==1)
            reload()
            assert(ack('settlement-3').ok)
            assert(inventory:GetStackableAmount('awakening_stone_low')==1)
            assert(not _LeagueSeasonRewardDomainLogic:HasOutbox(league:GetData()))
        """)

    def test_already_enqueued_gold_reward_keeps_original_items_and_receipts(self):
        self.lua.execute("""
            assert(ack('settlement-1').ok)
            complete(2,'SILVER','GOLD','settlement-2');assert(ack('settlement-2').ok)
            complete(3,'GOLD','PLATINUM','settlement-3')
            local data=league:GetData()
            assert(_LeagueSeasonRewardDomainLogic:EnqueueRegularSeasonReward(data,data.season)==1)
            local old=assert(data.seasonRewards.outbox['S3:SEASON'])
            old.items.awakening_stone_low=nil -- released pre-update outbox: three original rewards
            local original=_HttpService:JSONEncode(old)
            assert(_LeagueSeasonRewardDomainLogic:EnqueueRegularSeasonReward(data,data.season)==0)
            assert(_HttpService:JSONEncode(data.seasonRewards.outbox['S3:SEASON'])==original)
            league:Store(data)
            league:Hydrate(league.PayloadJson)
            local paid=ack('settlement-3')
            assert(paid.ok and #paid.league.seasonRewards[1].items==3)
            assert(inventory:GetStackableAmount('awakening_stone_low')==0)
            local receipts=_HttpService:JSONEncode(inventory:GetData().appliedOps)
            reload();assert(ack('settlement-3').ok)
            assert(inventory:GetStackableAmount('awakening_stone_low')==0)
            assert(_HttpService:JSONEncode(inventory:GetData().appliedOps)==receipts)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
