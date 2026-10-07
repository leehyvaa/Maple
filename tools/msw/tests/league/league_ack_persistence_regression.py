"""Production league ACK -> UoW -> save coordinator, with native storage ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import storage_credit_integration_regression as storage_ports


class LeagueAckPersistenceRegression(unittest.TestCase):
    def setUp(self):
        storage_ports.StorageCreditIntegrationRegression.setUp(self)
        storage_ports.StorageCreditIntegrationRegression.install_coordinator(self)
        self.h.load_class('LeagueTicketPolicyLogic')
        self.h.load_class('PlayerLeagueComponent')
        self.h.load_class('LeagueRewardChestDomainLogic', {'HasUnopenedChest'})
        self.h.load_class('LeagueSeasonRewardDomainLogic', {'HasOutbox'})
        self.h.load_class('LeagueApplicationLogic', {'AcknowledgeSettlement', 'Failure'})
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.LeagueKey='League'
            _PersistenceDomainRegistryLogic.InventoryKey='Inventory'
            _PersistenceDomainRegistryLogic.QuestProgressKey='QuestProgress'
            _PersistenceDomainRegistryLogic.AchievementProgressKey='AchievementProgress'
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey='GameplayFactOutbox'
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'League','Resources','Inventory'}end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                local names={League='script.PlayerLeagueComponent',Resources='script.PlayerResourceComponent',Inventory='script.PlayerInventoryComponent'}
                return {componentType=names[key],warnBytes=100000,maxBytes=200000}
            end
            league=setmetatable({CachedJson='',_T={}}, {__index=_PlayerLeagueComponent})
            league.Entity=owner
            league:Hydrate(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,hasSeason=true,
                season={schemaVersion=1,tierId='BRONZE',teams={},standings={},schedule={}},
                pendingMatch={active=false,legacyReceipt='entry-original'},unknown={keep='legacy-value'},
                pendingSettlement={active=true,settlementId='after-chest',rewardChest={schemaVersion=1,grantOperationId='chest-original',pickedSlot=2,slots={{itemId='gold',amount=300},{itemId='gold',amount=1000},{itemId='gold',amount=500}}}}}))
            resources.PayloadJson='{"gold":1000,"wallet":{}}'
            resources.RestorePayload=function(self,raw)self.PayloadJson=raw end
            inventory={PayloadJson='{}',RestorePayload=function(self,raw)self.PayloadJson=raw end}
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PlayerLeagueComponent' then return league end
                if name=='script.PlayerInventoryComponent' then return inventory end
                return resolve(self,name)
            end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                local values={}
                for _,key in ipairs(keys)do values[key]=owner:GetComponent(_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType).PayloadJson end
                return {ok=true,values=values}
            end
            coordinator:Initialize()
            manager.MarkDomainsDirty=function(_,keys)coordinator:MarkDomainsDirty(keys)end
            manager.SaveDomainsAtomicAndWait=function(_,keys,reason)return coordinator:SaveAtomicKeysAndWait(keys,reason)end
            _LeagueApplicationLogic.ResolveDomains=function()return {league=league,resources=resources,inventory=inventory}end
            _LeagueApplicationLogic.ResolveProfile=function()return {}end
            _LeagueApplicationLogic.EnsureSeason=function()return {ok=true,mutated=false}end
            _LeagueCatalogLogic={EnsureLoaded=function()return true end,
                GetRuleInteger=function(_,key)return ({TICKET_MAX=10,TICKET_HOLD_MAX=20})[key] or 0 end}
            _LeagueApplicationSupportLogic={Deliver=function()return {}end}
            _DiamondLeagueRegistrationLogic={FlushPublication=function()return {ok=true}end}
            _LeagueProjectionSupportLogic={BuildLeagueView=function(_,data)return {ack=data.lastAcknowledgedSettlementId}end}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return 1 end}
            function ack()return _LeagueApplicationLogic:AcknowledgeSettlement(owner,'after-chest','ack-action')end
            function rejectCredit()
                storage.BatchSetAndWait=function()batchWrites=batchWrites+1;writes=writes+1;return 1000005,{}end
                storage.TransactSetByInfoAndWait=function()transactWrites=transactWrites+1;writes=writes+1;return 1000005,{}end
            end
        ''')

    def test_regular_ack_uses_one_batch_without_regranting_chest(self):
        self.lua.execute('''
            assert(ack().ok and stored.League~=nil)
            assert(batchWrites==1 and transactWrites==0 and writes==1)
            assert(resources.PayloadJson=='{"gold":1000,"wallet":{}}')
            assert(league:GetPendingSettlement()==nil and manager.RequestReady)
            local committed=league.PayloadJson
            local replay=ack()
            assert(replay.ok and replay.duplicate and writes==1 and league.PayloadJson==committed)
            league:Hydrate(stored.League)
            assert(ack().duplicate and writes==1)
            assert(league:GetData().unknown.keep=='legacy-value' and league:GetData().pendingMatch.legacyReceipt=='entry-original')
        ''')

    def test_credit_rejection_rolls_back_without_disconnect_and_retry_commits(self):
        self.lua.execute('''
            local before=league.PayloadJson
            local nativeBatch=storage.BatchSetAndWait
            rejectCredit()
            local failed=ack()
            assert(not failed.ok and failed.code=='SAVE_FAILED')
            assert(manager.RequestReady and manager.blocked==nil)
            assert(league.PayloadJson==before and league:GetPendingSettlement()~=nil and stored.League==nil)
            storage.BatchSetAndWait=nativeBatch
            assert(ack().ok and writes==2 and stored.League~=nil)
            assert(ack().ok and writes==2 and resources.PayloadJson=='{"gold":1000,"wallet":{}}')
        ''')

    def test_season_reward_credit_rejection_rolls_back_all_participants(self):
        self.lua.execute('''
            _LeagueApplicationSupportLogic.Deliver=function()
                resources.PayloadJson='{"gold":1060,"wallet":{}}'
                inventory.PayloadJson='{"gift":1}';return {{kind='SEASON'}}
            end
            rejectCredit()
            local before=league.PayloadJson
            assert(ack().code=='SAVE_FAILED')
            assert(manager.RequestReady and manager.blocked==nil and transactWrites==1 and batchWrites==0)
            assert(league.PayloadJson==before and resources.PayloadJson=='{"gold":1000,"wallet":{}}' and inventory.PayloadJson=='{}')
        ''')

    def test_season_reward_success_is_atomic_and_replay_does_not_deliver_again(self):
        self.lua.execute('''
            local delivered=0
            _LeagueApplicationSupportLogic.Deliver=function()
                delivered=delivered+1;resources.PayloadJson='{"gold":1060,"wallet":{}}';return {{kind='SEASON'}}
            end
            assert(ack().ok and delivered==1 and transactWrites==1 and batchWrites==0)
            assert(stored.League~=nil and stored.Resources==resources.PayloadJson)
            local replay=ack()
            assert(replay.duplicate and #replay.league.seasonRewards==0 and delivered==1 and writes==1)
        ''')

    def test_credit_rejection_for_other_business_save_keeps_existing_protection(self):
        self.lua.execute('''
            rejectCredit()
            assert(not coordinator:SaveAtomicKeysAndWait({'League'},'LEAGUE_REWARD_CHEST'))
            assert(not manager.RequestReady and manager.blocked=='ATOMIC_COMMIT_UNCERTAIN')
        ''')

    def test_ambiguous_or_contradictory_ack_still_blocks_unsafe_saves(self):
        for code, keys in ((1000004, '{}'), (0, '{}'), (1000005, "{'League'}"), (1000006, "{'League'}")):
            with self.subTest(code=code, keys=keys):
                self.setUp()
                self.lua.execute(f'''
                    storage.BatchSetAndWait=function()return {code},{keys} end
                    storage.TransactSetByInfoAndWait=function()return {code},{keys} end
                    assert(ack().code=='SAVE_FAILED')
                    assert(not manager.RequestReady and manager.blocked=='ATOMIC_COMMIT_UNCERTAIN')
                ''')

    def test_chest_and_multi_domain_saves_remain_transactional(self):
        self.lua.execute('''
            assert(not coordinator:CanUseSingleKeyBatch({'League'},'LEAGUE_REWARD_CHEST',nil))
            assert(not coordinator:CanUseSingleKeyBatch({'League','Resources'},'LEAGUE_SETTLEMENT_ACK',nil))
            assert(not coordinator:CanUseSingleKeyBatch({'League'},'LEAGUE_SETTLEMENT_ACK',receipt))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
