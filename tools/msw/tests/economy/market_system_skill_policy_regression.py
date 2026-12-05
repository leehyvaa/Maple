"""System generation versus released-member skill ownership; production mLua and CSV, host only."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/lifecycle'))
import general_unique_acquisition_regression as unique_fixture


class MarketSystemSkillPolicy(unittest.TestCase):
    def setUp(self):
        self.fixture = unique_fixture.GeneralUniqueAcquisition()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.rows = {}

        def dataset(_, name):
            if name not in self.rows:
                path = ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')
                if not path.exists():
                    return None
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    self.rows[name] = list(csv.DictReader(stream))
            rows = self.rows[name]
            return self.lua.table_from({'GetRowCount': lambda _: len(rows),
                'GetCell': lambda _, index, key: rows[index - 1].get(key, '')})

        self.lua.globals()._DataService = self.lua.table_from({'GetTable': dataset})
        self.h.load_class('CharacterGenerationCatalogLogic', {'Roll', 'MixedRoll'})
        self.h.load_class('DeterministicRandomLogic')
        self.h.load_class('CharacterLifecycleCatalogLogic',
            {'LoadPromotionCatalog', 'GetLevelCap', 'GetMaxPromotion', 'GetLifecycleRule'})
        self.h.load_class('MarketCatalogLogic',
            {'LoadNpcArchetypes_ParseEntry', 'GetNpcArchetypes', 'GetNpcTotalWeight', 'GetRuleInteger'})
        self.h.load_class('CharacterDomainLogic', {'SanitizeTransferCharacter', 'IsSupportedLevelVersion'})
        self.h.load_class('CharacterDataComponent', {'BuildMarketSnapshot', 'ImportFromMarket', 'ValidateCharacter', 'Hydrate'})
        self.lua.execute('''
            market = _TransferMarketLogic
            local life = _CharacterLifecycleCatalogLogic
            local progression = life:LoadPromotionCatalog(_DataService:GetTable('PromotionProgressionData'))
            assert(progression.ok)
            life.Promotions, life.MaxPromotion = progression.promotions, progression.maxPromotion
            life.LifecycleRule = {promotionPotentialCap=100}
            life.EnsureLoaded = function() return true end
            local rules = _DataService:GetTable('MarketRuleData')
            local marketCatalog = _MarketCatalogLogic
            marketCatalog.RulesByKey = {}
            for row=1,rules:GetRowCount() do
                marketCatalog.RulesByKey[rules:GetCell(row,'ruleKey')] = {value=tonumber(rules:GetCell(row,'value'))}
            end
            local data = _DataService:GetTable('MarketNpcArchetypeData')
            marketCatalog.MarketNpcArchetypes, marketCatalog.MarketNpcTotalWeight = {}, 0
            for row=1,data:GetRowCount() do
                local entry=marketCatalog:LoadNpcArchetypes_ParseEntry(data,row)
                table.insert(marketCatalog.MarketNpcArchetypes,entry)
                marketCatalog.MarketNpcTotalWeight=marketCatalog.MarketNpcTotalWeight+entry.weight
            end
            marketCatalog.EnsureLoaded=function() return true end
            _CharacterGenerationCatalogLogic.EnsureLoaded=function() return true end
            _CharacterGenerationCatalogLogic.GetNameBySeed=function(_,seed) return 'Member-'..tostring(seed) end
            _CharacterGenerationCatalogLogic.BuildAppearance=function() return {fixture=true} end
            _CharacterMetaDomainLogic={ValidateRosterCapacityData=function() return {ok=true,code='OK'} end}
            _SystemTextCatalogLogic={Get=function(_,key) return key end,Format=function(_,key) return key end}
            _SkillSelectionPolicyLogic={BuildCandidates=function() error('system member rolled general skills') end}
            assert(catalog:EnsureLoaded())
            function fixedLevel(level)
                local promotion=0
                while level>life:GetLevelCap(promotion) do promotion=promotion+1 end
                local entry=marketCatalog:GetNpcArchetypes()[1]
                entry.levelMin,entry.levelMax=level,level
                entry.promotionMin,entry.promotionMax=promotion,promotion
                entry.uniqueGradeByPromotion={[tostring(promotion)]='COMMON'}
                -- Obsolete authored skill counts/level must never override the generation contract.
                entry.skillCountMin,entry.skillCountMax=5,5
                entry.uniqueLevelByPromotion={[tostring(promotion)]=5}
                market.PickMarketNpcArchetype=function() return entry end
                return entry
            end
            function assertSystemSkills(ch)
                assert(ch~=nil)
                local stages=math.floor((ch.level-1)/10)+1
                assert(ch.promotion==stages-1 and ch.uniqueSkillLevel==stages)
                assert(catalog:ValidateOwnership(ch)=='OK')
                assert(#catalog:GetUnlockedSkills(ch)==stages)
                for stage=1,stages do
                    local id=ch.uniqueSkillsByStage['stage'..stage]
                    local rule=catalog:Get(id,1)
                    assert(rule and rule.stage==stage and rule.generationEnabled)
                end
                assert(ch.uniqueSkillId==ch.uniqueSkillsByStage.stage1)
                assert(ch.equippedUniqueSkillId==ch.uniqueSkillsByStage['stage'..stages])
                for slot=1,5 do assert(ch.skillSlots['slot'..slot]=='') end
                assert(_CharacterDataComponent:ValidateCharacter(ch))
            end
            function roundtrip(value) return _HttpService:JSONDecode(_HttpService:JSONEncode(value)) end
            function skillSnapshot(ch)
                return {uniqueSkillId=ch.uniqueSkillId,uniqueSkillGrade=ch.uniqueSkillGrade,
                    uniqueSkillLevel=ch.uniqueSkillLevel,uniqueSkillsByStage=ch.uniqueSkillsByStage,
                    equippedUniqueSkillId=ch.equippedUniqueSkillId,skillSlots=ch.skillSlots,
                    skillSlotMetadata=ch.skillSlotMetadata,skillFailStreak=ch.skillFailStreak,
                    skillFragments=ch.skillFragments,retainedExtension=ch.retainedExtension}
            end
            function assertSameSkills(expected,actual)
                local function equal(a,b)
                    if type(a)~='table' then return a==b end
                    if type(b)~='table' then return false end
                    for key,value in pairs(a) do if not equal(value,b[key]) then return false end end
                    for key in pairs(b) do if a[key]==nil then return false end end
                    return true
                end
                assert(equal(skillSnapshot(expected),skillSnapshot(actual)),'release-time skill values changed')
            end
            function restoreRoster(ch)
                _CharacterDataComponent:RestorePayload(_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,
                    characters={ch},marketAcquisitionReceipts={schemaVersion=1,old={listingId='old',characterId='old'}}}))
            end
        ''')

    def test_all_fifty_levels_have_only_the_earned_stage_skills(self):
        self.lua.execute('''
            for level=1,50 do
                fixedLevel(level)
                for day=1,12 do assertSystemSkills(market:BuildDailyCharacter(day,1)) end
            end
        ''')

    def test_current_archetypes_keep_authored_ranges_without_premature_promotion(self):
        self.lua.execute('''
            for day=1,100 do
                for slot=1,market:Rule('DAILY_LISTING_COUNT') do
                    local ch=market:BuildDailyCharacter(day,slot)
                    assert(ch.level>=4 and ch.level<=30 and ch.promotion<=2)
                    assertSystemSkills(ch)
                end
            end
        ''')

    def test_each_stage_randomizes_independently_and_retries_are_stable(self):
        self.lua.execute('''
            fixedLevel(40)
            local seen,signatures={},{}
            local mixed=false
            for stage=1,4 do seen[stage]={} end
            for day=1,200 do
                local ch=market:BuildDailyCharacter(day,1)
                assertSameSkills(ch,market:BuildDailyCharacter(day,1))
                local first=catalog:Get(ch.uniqueSkillsByStage.stage1,1).family
                for stage=1,4 do
                    local id=ch.uniqueSkillsByStage['stage'..stage]
                    seen[stage][id]=true
                    if catalog:Get(id,1).family~=first then mixed=true end
                end
                signatures[_HttpService:JSONEncode(ch.uniqueSkillsByStage)]=true
            end
            assert(mixed)
            for stage=1,4 do
                local count=0;for _ in pairs(seen[stage]) do count=count+1 end
                assert(count==#catalog:GetGenerationIdsForStage(stage),'stage pool not fully reached '..stage)
            end
            local count=0;for _ in pairs(signatures) do count=count+1 end
            assert(count>10,'stages are coupled to one family selection')
        ''')

    def test_generation_disabled_skills_are_never_selected(self):
        rows = [dict(row, generationEnabled='false') if row['familyId'] == 'vitality' else row
                for row in self.fixture.rows]
        self.fixture.bind(rows)
        self.lua.execute('''
            fixedLevel(50)
            for day=1,100 do
                local ch=market:BuildDailyCharacter(day,1)
                assertSystemSkills(ch)
                for _,id in pairs(ch.uniqueSkillsByStage) do assert(catalog:Get(id,1).family~='vitality') end
            end
        ''')

    def test_missing_stage_pool_and_invalid_level_band_do_not_publish_or_rotate(self):
        self.lua.execute('''
            fixedLevel(40)
            local state=market:CreateState()
            local before=_HttpService:JSONEncode(state)
            catalog.GenerationByStage[4]={}
            assert(not market:EnsureDailyListings(state,1000000000000))
            assert(_HttpService:JSONEncode(state)==before)
            local entry=fixedLevel(11)
            entry.levelMin,entry.levelMax=10,10
            assert(market:BuildDailyCharacter(1,1)==nil,'clamped outside authored band')
            entry.promotionMin,entry.promotionMax=5,5
            assert(market:BuildDailyCharacter(1,1)==nil,'accepted unsupported promotion')
        ''')

    def test_new_daily_rows_and_imported_roster_keep_empty_general_slots_after_reload(self):
        self.lua.execute('''
            local state=market:CreateState()
            assert(market:EnsureDailyListings(state,1000000000000))
            state=roundtrip(state)
            for _,listing in pairs(state.listings) do
                if type(listing)=='table' then
                    assertSystemSkills(listing.character)
                    _CharacterDataComponent:RestorePayload(_HttpService:JSONEncode({schemaVersion=2,dataVersion=1,characters={}}))
                    local r=_CharacterDataComponent:ImportFromMarket(listing.character,listing.listingId,'acquire:'..listing.listingId)
                    assert(r.ok,r.code)
                    local saved=_CharacterDataComponent.PayloadJson
                    _CharacterDataComponent:Hydrate(saved)
                    assertSystemSkills(_CharacterDataComponent:GetData().characters[1])
                    local repeated=_CharacterDataComponent:ImportFromMarket(listing.character,listing.listingId,'acquire:'..listing.listingId)
                    assert(repeated.ok and repeated.duplicate and _CharacterDataComponent.PayloadJson==saved)
                end
            end
        ''')

    def test_released_member_preserves_all_skills_through_award_import_and_reload(self):
        self.lua.execute('''
            fixedLevel(50)
            local source=market:BuildDailyCharacter(15,2)
            source.characterId='released-member'
            source.equippedUniqueSkillId=source.uniqueSkillsByStage.stage2
            local skills=_DataService:GetTable('MonsterSkillData')
            source.skillSlots={slot1=skills:GetCell(1,'skillId'),slot2='',slot3='unique_v2_vitality_s4',
                slot4=skills:GetCell(2,'skillId'),slot5=source.uniqueSkillsByStage.stage5}
            source.skillSlotMetadata={schemaVersion=1,
                slot1={skillId=source.skillSlots.slot1,masteryLevel=4,masteryExp=77},
                slot3={skillId=source.skillSlots.slot3,source='INHERITED',inheritedLevel=4,masteryLevel=1,masteryExp=0},
                slot4={skillId=source.skillSlots.slot4,masteryLevel=3,masteryExp=18},
                slot5={skillId=source.skillSlots.slot5,source='OWNED_UNIQUE',inheritedLevel=5}}
            source.skillFailStreak,source.skillFragments=3,19
            source.retainedExtension={receipt='keep-original'}
            restoreRoster(source)
            local outgoing=_CharacterDataComponent:BuildMarketSnapshot(source.characterId)
            assertSameSkills(source,outgoing)
            -- The listing must own a detached snapshot of the release-time values.
            local expected=roundtrip(source)
            outgoing.skillSlots.slot2='copy-only'
            assert(_CharacterDataComponent:FindCharacter(source.characterId).skillSlots.slot2=='')
            outgoing=_CharacterDataComponent:BuildMarketSnapshot(source.characterId)
            -- 2026-10-21: releases no longer list members; a legacy auction stored by the former flow still settles.
            local state=market:CreateState()
            state.listings['released:1']={schemaVersion=1,listingId='released:1',assetId='released:1',
                sourceType='USER_RELEASE',state='LISTED',character=outgoing,releaseFingerprint='release-fp',
                sellerProfileCode='seller',sellerExpeditionName='Seller',createdAtUtcMs=1001,
                acceptUntilUtcMs=1001+604800000,auctionEndsAtUtcMs=0,startPrice=100,currentBid=0,
                currentBidderProfileCode='',currentBidderExpeditionName='',releasePayout=50,version=2,
                appliedOps={schemaVersion=1}}
            table.insert(state.listingOrder,'released:1')
            state=roundtrip(state)
            local listing=state.listings['released:1']
            assertSameSkills(expected,listing.character)
            listing.currentBid,listing.currentBidderProfileCode,listing.currentBidderExpeditionName=100,'winner','Winner'
            listing.state,listing.auctionEndsAtUtcMs='BIDDING',2000
            assert(market:ProcessDueListings(state,2000))
            local right=roundtrip(state.acquisitions.winner[1])
            assertSameSkills(expected,right.character)
            _CharacterDataComponent:RestorePayload(_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,characters={},
                marketAcquisitionReceipts={schemaVersion=1,old={listingId='old',characterId='old'}}}))
            local imported=_CharacterDataComponent:ImportFromMarket(right.character,right.listingId,right.entitlementId)
            assert(imported.ok,imported.code)
            local saved=_CharacterDataComponent.PayloadJson
            _CharacterDataComponent:Hydrate(saved)
            assertSameSkills(expected,_CharacterDataComponent:GetData().characters[1])
            assert(_CharacterDataComponent:GetData().marketAcquisitionReceipts.old.characterId=='old')
            assert(_CharacterDataComponent:ImportFromMarket(right.character,right.listingId,right.entitlementId).duplicate)
            assert(_CharacterDataComponent.PayloadJson==saved)
        ''')

    def test_legacy_promoted_at_cap_and_existing_system_listing_are_not_rewritten(self):
        self.lua.execute('''
            fixedLevel(40)
            local existing=market:BuildDailyCharacter(7,1)
            -- Previously earned stage 4 at Lv30 remains owned; only new generation changes.
            existing.level=30
            existing.skillSlots.slot1='monster_hp_boost'
            local before=_HttpService:JSONEncode(existing)
            local copied=market:SanitizeCharacter(existing)
            assertSameSkills(existing,copied)
            assert(_HttpService:JSONEncode(existing)==before)
            local state=market:CreateState()
            state.dailyDayId=_UtcSchedulePolicyLogic:GetGameDayIndex(1000000000000)
            state.listings.old={sourceType='SYSTEM_DAILY',state='BIDDING',character=existing,currentBid=4000,
                currentBidderProfileCode='bidder',startPrice=2000}
            local stored=_HttpService:JSONEncode(state)
            assert(not market:EnsureDailyListings(state,1000000000000))
            assert(_HttpService:JSONEncode(state)==stored)
            state=roundtrip(state)
            assertSameSkills(existing,state.listings.old.character)
            assert(state.listings.old.currentBid==4000 and state.listings.old.currentBidderProfileCode=='bidder')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
