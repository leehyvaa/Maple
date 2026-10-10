"""Reject corrupt league data before normalization; preserve exact stored bytes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
import league_transaction_review as LEAGUE_FIXTURE


class LeagueStoredShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        LEAGUE_FIXTURE.LeagueTransactionReview.setUpClass()
        cls.lua = LEAGUE_FIXTURE.LeagueTransactionReview.lua
        cls.h = LEAGUE_FIXTURE.LeagueTransactionReview.harness
        cls.h.load_class('LeagueSeasonRewardDomainLogic', {'HasOutbox', 'EnsureState'})
        cls.h.load_class('LeagueApplicationSupportLogic', {'Deliver', 'IsLeagueUnlocked'})

    def setUp(self):
        LEAGUE_FIXTURE.LeagueTransactionReview().setUp()

    def test_corrupt_containers_are_rejected_without_losing_original_bytes(self):
        self.lua.execute("""
            for _,field in ipairs({'season','ticket','pendingMatch','pendingSettlement','seasonHistory',
                'seasonRewards','leagueMilestones'}) do
                for _,bad in ipairs({false,'corrupt',7}) do
                    local data=_HttpService:JSONDecode(league.PayloadJson);data[field]=bad
                    local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                    assert(league:GetData()==nil,field..' silently normalized')
                    assert(not league:ValidatePayload(),field..' validation accepted damaged data')
                    assert(not league:MigrateToCurrent().ok,field..' migration accepted damaged data')
                    assert(league.PayloadJson==raw,'original bytes changed')
                    league:Hydrate(league:BuildDefaultPayload())
                end
            end
        """)

    def test_bad_counters_and_pending_flags_cannot_become_new_account_defaults(self):
        self.lua.execute("""
            for _,field in ipairs({'balance','rechargeCount'}) do
                for _,bad in ipairs({-1,1.5,'broken',false}) do
                    local data=_HttpService:JSONDecode(league:BuildDefaultPayload());data.ticket[field]=bad
                    local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                    assert(league:GetData()==nil,field..' corrupt count accepted')
                    assert(league.PayloadJson==raw)
                end
            end
            for _,field in ipairs({'pendingMatch','pendingSettlement'}) do
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload());data[field].active='true'
                local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                assert(league:GetData()==nil,field..' pending work silently erased')
                assert(league.PayloadJson==raw)
            end
        """)

    def test_future_nested_schema_and_invalid_json_are_not_saved(self):
        self.lua.execute("""
            for _,field in ipairs({'season','ticket','pendingMatch','pendingSettlement','seasonHistory',
                'seasonRewards','leagueMilestones'}) do
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload());data[field]=data[field] or {};data[field].schemaVersion=99
                local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                assert(league:GetData()==nil and not league:ValidatePayload(),field)
                assert(league.PayloadJson==raw)
            end
            league:Hydrate('{broken-json')
            assert(league:GetData()==nil and not league:ValidatePayload())
            assert(league.PayloadJson=='{broken-json')
            local result=purchase('corrupt-league-recharge')
            assert(not result.ok)
            assert(#writes==0,'invalid league data was saved')
            assert(resources:GetData().wallet.dimension_crystal==1000,'invalid data charged currency')
        """)

    def test_unrepresentable_stored_counts_cannot_become_unchangeable_tickets_or_entitlements(self):
        self.lua.execute("""
            local huge=1e308
            assert(huge-1==huge,'fixture must demonstrate that spending one changes no balance')
            local fields={ticket={'balance','rechargeCount'},seasonRewards={'lastEnqueuedSeasonIndex'},
                leagueMilestones={'lastRecordedSeasonIndex','highestTierOrder','topTierChampionCount'}}
            for group,counters in pairs(fields) do
                for _,field in ipairs(counters) do
                    local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
                    data[group]=data[group] or {};data[group][field]=huge
                    local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                    assert(league:GetData()==nil,group..'.'..field..' accepted an unrepresentable count')
                    assert(not league:ValidatePayload() and not league:MigrateToCurrent().ok)
                    assert(league.PayloadJson==raw and #writes==0)
                end
            end
            local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
            data.pendingSettlement={active=true,settlementId='held-settlement',rewardChest={
                schemaVersion=1,grantOperationId='held-chest',slots={{slot=1,itemId='gold',amount=huge}}}}
            local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
            assert(league:GetData()==nil and league.PayloadJson==raw,'unpayable frozen amount accepted')
            data.pendingSettlement.rewardChest.slots[1].amount=123
            data.pendingSettlement.rewardChest.pickedAtUtcMs=huge
            raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
            assert(league:GetData()==nil and league.PayloadJson==raw,'unrepresentable frozen timestamp accepted')
            assert(#writes==0 and resources:GetData().wallet.dimension_crystal==1000)
        """)

    def test_old_missing_fields_numeric_strings_and_extra_fields_survive_save_reload(self):
        self.lua.execute("""
            local original={schemaVersion=1,dataVersion=1,hasSeason=false,
                ticket={balance='15',rechargeCount='2',grantCycleId='1',rechargeCycleId='1',
                    legacyReceipt={operationId='paid-bundle',quantity=5}},
                pendingMatch={active=true,matchId='existing-match',receipt='entry-receipt'},
                pendingSettlement={active=true,settlementId='unseen-settlement',reward=123},
                seasonRewards={schemaVersion=1,lastEnqueuedSeasonIndex='2',outbox={schemaVersion=1,
                    ['S2:SEASON']={operationId='old-season-receipt',items={legacy_item=5}}}},
                leagueMilestones={schemaVersion=1,lastRecordedSeasonIndex='2',highestTierOrder=3,topTierChampionCount=1},
                unknownArchive={owned=true}}
            league:Hydrate(_HttpService:JSONEncode(original))
            local data=league:GetData();assert(data and league:ValidatePayload())
            assert(data.ticket.balance==15 and data.ticket.rechargeCount==2)
            assert(data.ticket.legacyReceipt.operationId=='paid-bundle')
            assert(data.pendingMatch.receipt=='entry-receipt')
            assert(data.pendingSettlement.settlementId=='unseen-settlement')
            assert(data.unknownArchive.owned and type(data.seasonHistory)=='table')
            league:Store(data)
            local stored=league.PayloadJson;league:Hydrate(stored)
            local restored=league:GetData();assert(restored and league:ValidatePayload())
            assert(restored.ticket.balance==15 and restored.ticket.legacyReceipt.quantity==5)
            assert(restored.pendingMatch.matchId=='existing-match')
            assert(restored.pendingSettlement.reward==123 and restored.unknownArchive.owned)
            assert(restored.seasonRewards.outbox['S2:SEASON'].operationId=='old-season-receipt')
            assert(restored.leagueMilestones.highestTierOrder==3 and restored.leagueMilestones.topTierChampionCount==1)
            assert(league:MigrateToCurrent().ok)
            assert(league.PayloadJson==stored,'repeated read/migration rewrote persisted bytes')
        """)

    def test_corrupt_reward_outbox_and_counters_cannot_reset_payout_progress(self):
        self.lua.execute("""
            for _,bad in ipairs({false,'corrupt',{schemaVersion=99}}) do
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
                data.seasonRewards={schemaVersion=1,lastEnqueuedSeasonIndex=2,outbox=bad}
                local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                assert(league:GetData()==nil and not league:ValidatePayload(),'outbox silently reset')
                assert(league.PayloadJson==raw)
            end
            for _,field in ipairs({'lastRecordedSeasonIndex','highestTierOrder','topTierChampionCount'}) do
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload());data.leagueMilestones={[field]=-1}
                local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                assert(league:GetData()==nil and league.PayloadJson==raw,'milestone counter silently reset')
            end
        """)

    def test_invalid_frozen_reward_entries_remain_pending_without_grant_or_deletion(self):
        self.lua.execute("""
            local data={seasonRewards={schemaVersion=1,lastEnqueuedSeasonIndex=2,outbox={schemaVersion=1,
                ['S1:SEASON']={key='S1:SEASON',items={gold=123}},
                ['S2:SEASON']={key='S2:SEASON',operationId='old-op',items='corrupt'}}}}
            local before=_HttpService:JSONEncode(data)
            local delivered=_LeagueApplicationSupportLogic:Deliver({resources=resources},data)
            assert(#delivered==0)
            assert(_LeagueSeasonRewardDomainLogic:HasOutbox(data))
            assert(_HttpService:JSONEncode(data)==before,'invalid frozen reward record deleted')
            assert(#writes==0 and resources:GetData().gold==0)
        """)

    def test_corrupt_frozen_chest_blocks_load_and_ack_without_erasing_entitlement(self):
        self.h.load_class('LeagueApplicationLogic', {'Failure', 'AcknowledgeSettlement'})
        self.lua.execute("""
            local valid={schemaVersion=1,grantOperationId='old-chest-receipt',pickedSlot=0,
                slots={{slot=1,rewardId='retired-reward',itemId='gold',amount=321}}}
            local damaged={false,'corrupt',{}, {schemaVersion=99,grantOperationId='old-chest-receipt',slots=valid.slots}}
            for _,field in ipairs({'grantOperationId','slots','pickedSlot'}) do
                local chest=_MasterDataValueLogic:CopyValue(valid)
                chest[field]=field=='pickedSlot' and 2 or false
                table.insert(damaged,chest)
            end
            local chest=_MasterDataValueLogic:CopyValue(valid);chest.slots[1].amount=1.5;table.insert(damaged,chest)
            chest=_MasterDataValueLogic:CopyValue(valid);chest.slots[1].itemId=false;table.insert(damaged,chest)
            for index,bad in ipairs(damaged) do
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
                data.pendingSettlement={active=true,settlementId='earned-settlement',rewardChest=bad}
                local raw=_HttpService:JSONEncode(data);league:Hydrate(raw)
                assert(league:GetData()==nil,'damaged frozen chest accepted case='..index)
                assert(not league:ValidatePayload() and league.PayloadJson==raw)
                local result=_LeagueApplicationLogic:AcknowledgeSettlement(owner,'earned-settlement','ack')
                assert(not result.ok and result.code=='LEAGUE_PAYLOAD_INVALID')
                assert(league.PayloadJson==raw and #writes==0,'damaged entitlement was acknowledged/saved')
            end
        """)

    def test_legacy_frozen_chest_survives_save_reload_without_catalog_or_receipt_replacement(self):
        self.lua.execute("""
            local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
            data.pendingSettlement={active=true,settlementId='earned-settlement',rewardChest={
                grantOperationId='released-chest-receipt',pickedSlot='1',pickedAtUtcMs=123,
                legacyAudit={paid=true},slots={{slot=1,rewardId='retired-reward',itemId='retired-wallet',amount=321}}}}
            league:Hydrate(_HttpService:JSONEncode(data))
            local loaded=league:GetData();assert(loaded and league:ValidatePayload())
            league:Store(loaded);local raw=league.PayloadJson;league:Hydrate(raw)
            local chest=league:GetData().pendingSettlement.rewardChest
            assert(chest.grantOperationId=='released-chest-receipt' and chest.pickedSlot=='1')
            assert(chest.slots[1].amount==321 and chest.slots[1].itemId=='retired-wallet')
            assert(chest.legacyAudit.paid and league.PayloadJson==raw)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
