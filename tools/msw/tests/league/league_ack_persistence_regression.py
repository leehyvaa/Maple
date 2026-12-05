"""Production league ACK -> UoW -> save coordinator, with native storage ports."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import storage_credit_integration_regression as storage_ports


class LeagueAckPersistenceRegression(unittest.TestCase):
    INCIDENT_FIXTURE = ROOT / 'tools/msw/fixtures/storage/live_incident_6916_write_uncertain.json'

    def setUp(self):
        storage_ports.StorageCreditIntegrationRegression.setUp(self)
        storage_ports.StorageCreditIntegrationRegression.install_coordinator(self)
        self.h.load_class('PersistenceWriteRecoveryLogic')
        self.h.load_class('PersistenceRecoveryStepLogic')
        self.h.load_class('PlayerDBManagerComponent', {'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery', 'CapturePersistenceFailure'})
        self.h.load_class('LeagueTicketPolicyLogic')
        self.h.load_class('PlayerLeagueComponent')
        self.h.load_class('LeagueRewardChestDomainLogic', {'HasUnopenedChest'})
        self.h.load_class('LeagueSeasonRewardDomainLogic', {'HasOutbox'})
        self.h.load_class('LeagueApplicationLogic', {'AcknowledgeSettlement', 'Failure'})
        self.lua.execute('''
            -- Native components always have their per-instance transient table.
            manager._T={}
            -- af7f4d996: confirmed recovery reads the owner's save-coordinator state via manager.Entity.
            manager.Entity=owner
            setmetatable(manager,{__index=_PlayerDBManagerComponent})
            manager.EnsureAutosaveTimer=function()end
            -- Operational state is a memory-only port; the actual recovery algorithm is loaded above.
            _ResiliencePolicyLogic={IsEnabled=function()return true end}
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
            resources.GetData=function(self)return _HttpService:JSONDecode(self.PayloadJson)end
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

    def test_ambiguous_or_contradictory_ack_blocks_only_pending_domains(self):
        for code, keys in ((1000004, '{}'), (0, '{}'), (1000005, "{'League'}"), (1000006, "{'League'}")):
            with self.subTest(code=code, keys=keys):
                self.setUp()
                self.lua.execute(f'''
                    storage.BatchSetAndWait=function()return {code},{keys} end
                    storage.TransactSetByInfoAndWait=function()return {code},{keys} end
                    assert(ack().code=='SAVE_FAILED')
                    assert(manager.RequestReady and manager.blocked==nil)
                    assert(coordinator._T.pendingWriteRecovery~=nil and not coordinator:CanWriteDomains({{'League'}}))
                ''')

    def test_chest_and_multi_domain_saves_remain_transactional(self):
        self.lua.execute('''
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(),{'League'},'LEAGUE_REWARD_CHEST',nil))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(),{'League','Resources'},'LEAGUE_SETTLEMENT_ACK',nil))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(),{'League'},'LEAGUE_SETTLEMENT_ACK',receipt))
        ''')

    def test_pending_same_id_ack_retransmission_never_submits_or_reads_again(self):
        self.lua.execute('''
            local original=storage.BatchSetAndWait
            storage.BatchSetAndWait=function(self,values)
                local code,keys=original(self,values)
                return 1000001,{}
            end
            local reads=0
            storage.BatchGetAndWait=function(_,keys)
                reads=reads+1;local rows={}
                for _,key in ipairs(keys)do if stored[key]~=nil then
                    table.insert(rows,{KeyInfo={Key=key,Version='stored'},Value=stored[key]})end end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            assert(ack().code=='SAVE_FAILED' and writes==1)
            local pending=coordinator._T.pendingWriteRecovery;assert(pending~=nil)
            for i=1,3 do
                local again=ack()
                assert(not again.ok and writes==1 and reads==0)
                assert(coordinator._T.pendingWriteRecovery==pending)
            end
            _UtilLogic.ElapsedSeconds=pending.nextCheckAt;pending.rounds=1
            coordinator:ResumeWriteRecovery(pending.incidentId)
            assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==nil)
            assert(league:GetPendingSettlement()==nil and manager.RequestReady)
            assert(ack().duplicate and reads==1 and writes==1)
        ''')

    def exercise_live_incident_6916(self, branch):
        """Run actual chest/UoW/coordinator/recovery; only IO, time and reporting are ports."""
        spec = json.loads(self.INCIDENT_FIXTURE.read_text(encoding='utf-8'))
        self.assertIn(branch, spec['branches'])
        self.setUp()
        self.h.load_class('LeagueApplicationLogic', {'PickRewardChest'})
        self.h.load_class('PersistenceWriteRecoveryLogic')
        self.h.load_class('PlayerDBManagerComponent', {
            'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery',
            'BlockUnsafeSaves', 'HandleTerminalLoadFailure', 'CapturePersistenceFailure'})
        self.lua.globals().incident_branch = branch
        self.lua.globals().incident_id = spec['incidentId']
        self.lua.globals().incident_write_code = spec['writeCode']
        self.lua.globals().incident_read_code = spec['confirmationReadCode']
        self.lua.globals().incident_failed_reads = spec['syntheticConsecutiveFailedConfirmationReads']
        self.lua.execute('''
            manager._T={};manager.Entity=owner;manager.UnsafeSession=false
            manager.AutosaveTimerId=0;manager.TerminalNoticeTimerId=0
            manager.BlockUnsafeSaves=nil
            setmetatable(manager,{__index=_PlayerDBManagerComponent})
            manager.EnsureAutosaveTimer=function()end
            owner.PlayerComponent.UserId='synthetic-incident-user'
            _UtilLogic.ElapsedSeconds=0
            Environment.IsPublishedPlay=function()return true end
            incident_kicks=0;incident_grants=0;incident_submissions=0;incident_reads=0
            incident_wait_seconds=0;incident_trace={};incident_pending_notices=0
            _UserService.KickUser=function()incident_kicks=incident_kicks+1 end
            local initial=league:GetData()
            initial.pendingSettlement.rewardChest.pickedSlot=0
            league:Store(initial)
            resources.PayloadJson='{"gold":1000,"wallet":{},"appliedOps":{"released-receipt":true},"unknown":"synthetic-keep"}'
            resources.AddGoldOnce=function(self,operationId,amount)
                incident_grants=incident_grants+1
                local data=_HttpService:JSONDecode(self.PayloadJson)
                assert(not data.appliedOps[operationId],'business grant replayed')
                data.gold=data.gold+amount;data.appliedOps[operationId]=true
                self.PayloadJson=_HttpService:JSONEncode(data)
                return {ok=true}
            end
            _ResourceLedgerCatalogLogic={GetStore=function()return 'GOLD'end}
            _LeagueRewardChestDomainLogic.MaxSlotCount=3
            local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            local beforeData=_HttpService:JSONDecode(beforeResources)
            local selectedGrant=initial.pendingSettlement.rewardChest.slots[2].amount
            assert(selectedGrant>0)
            coordinator:Initialize()
            coordinator._T.accountLayout.physicalConfirmed={League=beforeLeague,Resources=beforeResources}
            stored.League,stored.Resources=beforeLeague,beforeResources
            local frozen,firstTagged=nil,nil
            local native=storage.TransactSetByInfoAndWait
            storage.TransactSetByInfoAndWait=function(self,tagged)
                incident_submissions=incident_submissions+1
                local plain={};for info,raw in pairs(tagged)do plain[info.Key]=raw end
                if incident_submissions==1 then
                    frozen=copy(plain);firstTagged=tagged
                    if incident_branch=='committed_ack_lost' then native(self,tagged)end
                    table.insert(incident_trace,{stage='write',code=incident_write_code})
                    return incident_write_code,{}
                end
                for key,raw in pairs(frozen)do assert(plain[key]==raw,'frozen transaction changed')end
                for key in pairs(plain)do assert(frozen[key]~=nil,'replay added a key')end
                table.insert(incident_trace,{stage='write',code=0})
                return native(self,tagged)
            end
            storage.BatchGetAndWait=function(_,keys)
                incident_reads=incident_reads+1
                assert(incident_reads<=incident_failed_reads+2,'unbounded immediate confirmations')
                if incident_reads<=incident_failed_reads then
                    table.insert(incident_trace,{stage='confirm',code=incident_read_code})
                    return incident_read_code,nil
                end
                if incident_branch=='late_commit' and incident_reads==incident_failed_reads+1 then
                    -- The original native request completes late, without another business submission.
                    native(storage,firstTagged)
                end
                local rows={}
                for _,key in ipairs(keys)do table.insert(rows,{KeyInfo={Key=key,
                    Version=stored[key]==nil and '*0' or 'stored'},Value=stored[key]})end
                table.insert(incident_trace,{stage='confirm',code=0})
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            local timers,nextTimer={},0
            _TimerService={SetTimerOnce=function(_,callback,delay)
                nextTimer=nextTimer+1;timers[nextTimer]={callback=callback,delay=delay};return nextTimer end,
                ClearTimer=function(_,id)timers[id]=nil end}
            _AccountMaintenanceOverlayLogic={ReceiveBackgroundRecovery=function(_,id)
                assert(id==incident_id);incident_pending_notices=incident_pending_notices+1 end}
            _PersistenceIncidentLogic={Begin=function()return incident_id end,
                Finish=function()end,Notify=function()end,Record=function()end}
            wait=function(seconds)
                -- Advance the authored wait duration. A no-op clock would hide the response defect.
                assert(type(seconds)=='number' and seconds>=0)
                incident_wait_seconds=incident_wait_seconds+seconds
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
            end
            local function pick()
                return coordinator:RunAccountOperation('RequestPickLeagueRewardChest',false,function()
                    return _LeagueApplicationLogic:PickRewardChest(owner,'after-chest',2,'synthetic-same-action')
                end)
            end
            local started=_UtilLogic.ElapsedSeconds
            local result=pick()
            incident_first_response_seconds=_UtilLogic.ElapsedSeconds-started
            assert(not result.ok and result.code=='LEAGUE_REWARD_PENDING')
            assert(incident_reads==0 and incident_pending_notices==1,
                'foreground response must not perform confirmation reads')
            assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
            assert(not manager.UnsafeSession and not manager._T.persistenceTerminal and incident_kicks==0)
            assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
            assert(not coordinator:CanWriteDomains({'Resources','League'}))
            local pendingWrites, pendingGrants, pendingReads = incident_submissions, incident_grants, incident_reads
            for replay=1,2 do
                local duplicatePending=pick()
                assert(not duplicatePending.ok and duplicatePending.code=='LEAGUE_REWARD_PENDING')
                assert(incident_submissions==pendingWrites and incident_grants==pendingGrants and incident_reads==pendingReads,
                    'same frozen chest intent must not start another grant, write or confirm read while outcome is unknown')
            end
            local delays={10,30,60,300}
            for round=1,incident_failed_reads+1 do
                local timer=timers[coordinator.RecoveryTimerId]
                assert(timer~=nil,'automatic recovery missing')
                assert(timer.delay==delays[round],'unexpected recovery backoff')
                timers[coordinator.RecoveryTimerId]=nil
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay
                local readsBefore=incident_reads
                timer.callback()
                assert(incident_reads==readsBefore+1,'a round must perform exactly one confirmation')
                assert(manager.RequestReady and not coordinator.WriteInProgress and not coordinator.OperationInProgress)
            end
            assert(coordinator._T.pendingWriteRecovery==nil and manager.RequestReady)
            assert(not manager._T.persistenceTerminal and incident_kicks==0)
            local data=_HttpService:JSONDecode(stored.Resources)
            assert(data.gold==2000 and data.appliedOps['chest-original'])
            assert(data.appliedOps['released-receipt'] and data.unknown=='synthetic-keep')
            assert(league:GetData().unknown.keep=='legacy-value')
            assert(league:GetData().pendingSettlement.rewardChest.pickedSlot==2)
            assert(incident_grants==1)
            local beforeReplay=incident_submissions
            assert(pick().duplicate and incident_grants==1)
            resources.PayloadJson=stored.Resources;league:Hydrate(stored.League)
            assert(pick().duplicate and incident_grants==1 and incident_submissions==beforeReplay)
            assert(incident_submissions==(incident_branch=='uncommitted' and 2 or 1))
            local afterReplay=_HttpService:JSONDecode(stored.Resources)
            local newReceipts=0
            for key,value in pairs(afterReplay.appliedOps)do
                if key~='schemaVersion' and beforeData.appliedOps[key]==nil and value~=nil then
                    newReceipts=newReceipts+1
                end
            end
            incident_result={branch=incident_branch,firstResponseSeconds=incident_first_response_seconds,
                authoredWaitSeconds=incident_wait_seconds,reads=incident_reads,writeSubmissions=incident_submissions,
                kickCount=incident_kicks,businessGrantCalls=incident_grants,newReceiptCount=newReceipts,
                durableGrantCount=(afterReplay.gold-beforeData.gold)/selectedGrant,
                duplicateGrantCount=math.max(0,incident_grants-newReceipts),
                trace=incident_trace,finalReady=manager.RequestReady}
        ''')
        result = json.loads(self.lua.eval('_HttpService:JSONEncode(incident_result)'))
        print('LIVE_INCIDENT_6916_HOST ' + json.dumps(result, sort_keys=True), flush=True)
        return spec, result

    def test_live_incident_6916_outcomes_preserve_single_grant_without_kick(self):
        spec = json.loads(self.INCIDENT_FIXTURE.read_text(encoding='utf-8'))
        for branch in spec['branches']:
            with self.subTest(branch=branch):
                _, result = self.exercise_live_incident_6916(branch)
                self.assertEqual(result['kickCount'], spec['expectations']['kickCount'])
                self.assertEqual(result['durableGrantCount'], spec['expectations']['durableGrantCount'])
                self.assertEqual(result['duplicateGrantCount'], spec['expectations']['duplicateGrantCount'])
                self.assertTrue(result['finalReady'])

    def test_live_incident_6916_first_response_within_two_seconds(self):
        spec = json.loads(self.INCIDENT_FIXTURE.read_text(encoding='utf-8'))
        for branch in spec['branches']:
            with self.subTest(branch=branch):
                _, result = self.exercise_live_incident_6916(branch)
                # Authored wait time is measured; native transport duration is separately verified in Maker.
                self.assertLessEqual(result['firstResponseSeconds'],
                                     spec['expectations']['maximumFirstResponseSeconds'])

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
                    do
                        assert(not result.ok and result.code=='LEAGUE_REWARD_PENDING' and reads==0 and pendingNotices==1)
                        assert(manager.RequestReady and not manager.UnsafeSession and manager.blocked==nil)
                        assert(not coordinator:CanWriteDomains({'Resources','League'}))
                        assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
                        local held=coordinator._T.pendingWriteRecovery
                        assert(held~=nil and not coordinator.WriteInProgress and not coordinator.OperationInProgress)
                        coordinator:ResumeWriteRecovery('wrong-id')
                        coordinator:ResumeWriteRecovery('fixture-incident')
                        assert(reads==0,'wrong identity or cooldown must not read storage')
                        if fault=='pending_leave' then
                            wait=function()error('pending leave must not wait on a held account')end
                            assert(not coordinator:FlushOnLeave({}))
                            assert(coordinator.Closing and coordinator._T.pendingWriteRecovery==held)
                            assert(submissions==1 and stored.Resources==beforeResources)
                            coordinator:ResumeWriteRecovery('fixture-incident')
                            assert(reads==0 and not manager.RequestReady)
                            return
                        elseif fault=='pending_terminal' then
                            manager._T.writeRecoveryHeld=nil
                            manager.RequestReady=false;manager.UnsafeSession=true
                            coordinator:ResumeWriteRecovery('fixture-incident')
                            assert(reads==0 and not manager.RequestReady and coordinator._T.pendingWriteRecovery==held)
                            return
                        elseif fault=='pending_generation' then
                            coordinator.DomainGenerations.League=coordinator.DomainGenerations.League+1
                        end
                        local rounds=(fault=='long_partial_read' or fault=='pending_committed') and 4
                            or (fault=='partial_read' and 2 or 1)
                        if fault=='pending_forever' then rounds=5 end
                        if fault=='repeated_internal' then rounds=3 end
                        for round=1,rounds do fireRecovery() end
                        if fault=='pending_forever' or fault=='pending_generation' then
                            assert(coordinator._T.pendingWriteRecovery==held and manager.RequestReady)
                            assert(manager.blocked==nil and not manager.UnsafeSession)
                            assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                            assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
                            assert(reads==(fault=='pending_forever' and 5 or 0))
                            if fault=='pending_forever' then
                                assert(coordinator.RecoveryTimerId>0,'long outage must retain automatic recovery')
                            else
                                assert(held.requiresRepair and coordinator.RecoveryTimerId==0,
                                    'deterministic state mismatch must not poll storage forever')
                            end
                            local after=reads
                            _UtilLogic.ElapsedSeconds=10000
                            assert(reads==after,'time passing must not enqueue storage work')
                            return
                        end
                        if fault=='repeated_internal' then
                            assert(reads==3 and submissions==4 and grants==1)
                            assert(resources.PayloadJson==beforeResources and league.PayloadJson==beforeLeague)
                            assert(manager.RequestReady and coordinator._T.pendingWriteRecovery==held)
                            fault='healthy'
                            fireRecovery()
                            assert(grants==1,'background completion must not rerun the business grant')
                        end
                        assert(coordinator._T.pendingWriteRecovery==nil)
                    end
                    assert(manager.RequestReady and manager.blocked==nil and not manager.UnsafeSession)
                    assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                    assert(grants==1)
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
