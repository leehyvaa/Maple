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
            -- Native components always have their per-instance transient table.
            manager._T={}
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

    def test_explicit_empty_chest_credit_rejection_does_not_disconnect(self):
        self.lua.execute('''
            rejectCredit()
            assert(not coordinator:SaveAtomicKeysAndWait({'League'},'LEAGUE_REWARD_CHEST'))
            assert(manager.RequestReady and manager.blocked==nil)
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

    def test_chest_storage_fault_recovers_in_session_and_next_action_succeeds(self):
        for fault in ('lost_ack', 'partial_read', 'long_partial_read', 'pending_committed', 'repeated_internal',
                      'pending_forever', 'pending_generation', 'pending_leave', 'pending_terminal'):
            with self.subTest(fault=fault):
                self.setUp()
                self.h.load_class('LeagueApplicationLogic', {'PickRewardChest'})
                self.h.load_class('PersistenceWriteRecoveryLogic')
                self.h.load_class('PlayerDBManagerComponent', {'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery'})
                self.lua.globals().fault = fault
                self.lua.execute('''
                    manager._T={};manager.UnsafeSession=false
                    setmetatable(manager,{__index=_PlayerDBManagerComponent})
                    manager.EnsureAutosaveTimer=function()end
                    owner.PlayerComponent.UserId='fixture-user'
                    _UtilLogic.ElapsedSeconds=0
                    local original=league:GetData()
                    original.pendingSettlement.rewardChest.pickedSlot=0
                    league:Store(original)
                    resources.PayloadJson='{"gold":1000,"wallet":{},"appliedOps":{"released-receipt":true},"unknown":"keep"}'
                    grants=0
                    resources.AddGoldOnce=function(self,operationId,amount)
                        grants=grants+1
                        local data=_HttpService:JSONDecode(self.PayloadJson)
                        assert(not data.appliedOps[operationId],'business grant was replayed')
                        data.gold=data.gold+amount;data.appliedOps[operationId]=true
                        self.PayloadJson=_HttpService:JSONEncode(data)
                        return {ok=true}
                    end
                    _ResourceLedgerCatalogLogic={GetStore=function()return 'GOLD'end}
                    _LeagueRewardChestDomainLogic.MaxSlotCount=3
                    local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
                    coordinator:Initialize()
                    coordinator._T.accountLayout.physicalConfirmed={League=beforeLeague,Resources=beforeResources}
                    stored.League,stored.Resources=beforeLeague,beforeResources
                    local firstValues=nil
                    local native=storage.TransactSetByInfoAndWait
                    local submissions=0
                    storage.TransactSetByInfoAndWait=function(self,tagged)
                        submissions=submissions+1
                        local plain={};for info,raw in pairs(tagged)do plain[info.Key]=raw end
                        if submissions==1 then
                            firstValues=plain
                            if fault=='lost_ack' or fault=='pending_committed' then native(self,tagged)end
                            return 1000001,{}
                        end
                        for key,raw in pairs(firstValues)do assert(plain[key]==raw,'retry changed serialized transaction')end
                        for key,_ in pairs(plain)do assert(firstValues[key]~=nil)end
                        if fault=='repeated_internal' then return 1000001,{}end
                        return native(self,tagged)
                    end
                    local reads=0
                    storage.BatchGetAndWait=function(_,keys)
                        reads=reads+1;assert(reads<=10,'in-session recovery stalled')
                        assert(manager.blocked==nil)
                        assert(manager.RequestReady or manager._T.writeRecoveryHeld)
                        assert(coordinator.WriteInProgress and (coordinator.OperationInProgress or manager._T.writeRecoveryHeld))
                        if (fault=='partial_read' and reads==1)
                            or (string.sub(fault,1,8)=='pending_' and reads<=3)
                            or fault=='pending_forever' or (fault=='long_partial_read' and reads<=3)then
                            return 1000006,nil
                        end
                        local rows={}
                        for _,key in ipairs(keys)do
                            table.insert(rows,{KeyInfo={Key=key,Version=stored[key]==nil and '*0' or 'stored'},Value=stored[key]})
                        end
                        return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                    end
                    local notices={}
                    local pendingNotices=0
                    local timers={};local nextTimer=0
                    _TimerService={SetTimerOnce=function(_,callback,delay)
                        nextTimer=nextTimer+1;timers[nextTimer]={callback=callback,delay=delay};return nextTimer end,
                        ClearTimer=function(_,id)timers[id]=nil end}
                    local function fireRecovery()
                        local timer=timers[coordinator.RecoveryTimerId]
                        assert(timer~=nil,'automatic recovery was not scheduled')
                        timers[coordinator.RecoveryTimerId]=nil
                        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay
                        timer.callback()
                    end
                    _AccountMaintenanceOverlayLogic={ReceiveBackgroundRecovery=function(_,id,settlementId,user)
                        assert(id=='fixture-incident' and settlementId=='after-chest' and user=='fixture-user')
                        pendingNotices=pendingNotices+1
                    end}
                    _PersistenceIncidentLogic={Begin=function()table.insert(notices,'CHECKING');return 'fixture-incident'end,
                        Finish=function(_,entity,id,reason,code,result)
                            table.insert(notices,result.ok and 'DONE' or 'UNRESOLVED')
                        end,Notify=function(_,entity,id,state)table.insert(notices,state)end,Record=function()end}
                    wait=function()
                        assert(coordinator.WriteInProgress and (coordinator.OperationInProgress or manager._T.writeRecoveryHeld))
                        local concurrent=coordinator:RunAccountOperation('SECOND_INPUT',false,function()error('overlapping mutation')end)
                        assert(not concurrent.ok and concurrent.code=='ACCOUNT_BUSY')
                    end
                    local function pick()
                        return coordinator:RunAccountOperation('RequestPickLeagueRewardChest',false,function()
                            return _LeagueApplicationLogic:PickRewardChest(owner,'after-chest',2,'same-action')
                        end)
                    end
                    local result=pick()
                    if fault=='long_partial_read' or string.sub(fault,1,8)=='pending_' then
                        assert(not result.ok and result.code=='LEAGUE_REWARD_PENDING' and reads==3 and pendingNotices==1)
                        assert(manager.RequestReady and not manager.UnsafeSession and manager.blocked==nil)
                        assert(not coordinator:CanWriteDomains({'Resources','League'}))
                        assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
                        local held=coordinator._T.pendingWriteRecovery
                        assert(held~=nil and not coordinator.WriteInProgress and not coordinator.OperationInProgress)
                        coordinator:ResumeWriteRecovery('wrong-id')
                        coordinator:ResumeWriteRecovery('fixture-incident')
                        assert(reads==3,'wrong identity or cooldown must not read storage')
                        _UtilLogic.ElapsedSeconds=11
                        if fault=='pending_leave' then
                            wait=function()error('pending leave must not wait on a held account')end
                            assert(not coordinator:FlushOnLeave({}))
                            assert(coordinator.Closing and coordinator._T.pendingWriteRecovery==held)
                            assert(submissions==1 and stored.Resources==beforeResources)
                            coordinator:ResumeWriteRecovery('fixture-incident')
                            assert(reads==3 and not manager.RequestReady)
                            return
                        elseif fault=='pending_terminal' then
                            manager._T.writeRecoveryHeld=nil
                            manager.RequestReady=false;manager.UnsafeSession=true
                            coordinator:ResumeWriteRecovery('fixture-incident')
                            assert(reads==3 and not manager.RequestReady and coordinator._T.pendingWriteRecovery==held)
                            return
                        elseif fault=='pending_generation' then
                            coordinator.DomainGenerations.League=coordinator.DomainGenerations.League+1
                        end
                        fireRecovery()
                        if fault=='pending_forever' or fault=='pending_generation' then
                            assert(coordinator._T.pendingWriteRecovery==held and manager.RequestReady)
                            assert(manager.blocked==nil and not manager.UnsafeSession)
                            assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                            assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
                            assert(reads==(fault=='pending_forever' and 6 or 3))
                            local after=reads
                            _UtilLogic.ElapsedSeconds=10000
                            assert(reads==after,'time passing must not enqueue storage work')
                            return
                        end
                        assert(coordinator._T.pendingWriteRecovery==nil)
                    elseif fault=='repeated_internal' then
                        assert(not result.ok and reads==3 and submissions==3 and grants==1)
                        assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
                        assert(manager.RequestReady and manager.blocked==nil and coordinator._T.pendingWriteRecovery==nil)
                        fault='healthy'
                        storage.TransactSetByInfoAndWait=native
                        assert(pick().ok and grants==2,'uncommitted selection may be deliberately retried')
                    else assert(result.ok) end
                    assert(manager.RequestReady and manager.blocked==nil and not manager.UnsafeSession)
                    assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                    assert(grants==(fault=='healthy' and 2 or 1))
                    if fault~='healthy' then assert(submissions==((fault=='lost_ack' or fault=='pending_committed') and 1 or 2))end
                    assert(notices[1]=='CHECKING' and notices[#notices]=='DONE')
                    local data=_HttpService:JSONDecode(stored.Resources)
                    assert(data.gold==2000 and data.appliedOps['chest-original'] and data.appliedOps['released-receipt'])
                    assert(data.unknown=='keep' and league:GetData().unknown.keep=='legacy-value')
                    assert(stored.League==league.PayloadJson and league:GetData().pendingSettlement.rewardChest.pickedSlot==2)
                    local grantCount=grants
                    assert(pick().duplicate and grants==grantCount,'duplicate UI request must not grant again')
                    resources.PayloadJson=stored.Resources;league:Hydrate(stored.League)
                    assert(pick().duplicate and grants==grantCount,'reload must retain the chest receipt')
                    assert(coordinator:RunAccountOperation('NEXT_ACK',false,function()return ack()end).ok)
                    assert(league:GetPendingSettlement()==nil and manager.RequestReady)
                ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
