"""Authored request/save boundaries; native storage, timer and presentation are ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
import league_ack_persistence_regression as league_ports


class RequestExceptionRecoveryRegression(unittest.TestCase):
    def setUp(self):
        league_ports.LeagueAckPersistenceRegression.setUp(self)
        self.h.load_class('PlayerDBManagerComponent', {
            'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery', 'CapturePersistenceFailure',
            'BlockUnsafeSaves', 'HandleTerminalLoadFailure'})
        self.lua.execute('''
            manager.Entity=owner;manager.BlockUnsafeSaves=nil;manager.UnsafeSession=false
            manager.AutosaveTimerId=0;manager.TerminalNoticeTimerId=0
            owner.PlayerComponent.UserId='synthetic-request-user'
            _UtilLogic.ElapsedSeconds=0
            _ResilienceRequestDomainPolicyLogic={DomainsForOperation=function()
                return {known=true,reads={'League'},writes={'League'}} end}
            _PersistenceIncidentLogic={Begin=function()return 'synthetic-incident'end,
                Notify=function()end,Record=function()end}
            _ResilienceReportLogic={Record=function()end,RecordCounter=function()end,ObserveResponse=function()end}
            _TimerService={SetTimerOnce=function(_,callback,delay)
                scheduled={callback=callback,delay=delay};return 1 end,ClearTimer=function()end}
            wait=function(seconds)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds end
            function fire()
                local current=scheduled;assert(current~=nil)
                scheduled=nil;_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+current.delay
                current.callback()
            end
            storage.BatchGetAndWait=function(_,keys)
                reads=(reads or 0)+1
                local rows={}
                for _,key in ipairs(keys)do if stored[key]~=nil then
                    table.insert(rows,{KeyInfo={Key=key,Version='known'},Value=stored[key]}) end end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            coordinator._T.accountLayout.physicalConfirmed={League=league.PayloadJson,Resources=resources.PayloadJson}
            stored.League,stored.Resources=league.PayloadJson,resources.PayloadJson
        ''')

    def test_before_write_exception_restores_request_memory_and_prior_dirty_progress(self):
        self.lua.execute('''
            resources.PayloadJson='{"gold":1234,"priorDeferredProgress":true}'
            coordinator:MarkDomainDirty('Resources')
            local generation=coordinator.DomainGenerations.Resources
            local prior=resources.PayloadJson
            local result=coordinator:RunAccountOperation('SYNTHETIC',false,function()
                resources.PayloadJson='{"gold":999999}'
                coordinator:MarkDomainDirty('Resources')
                error('private exception payload must not be reported')
            end)
            assert(not result.ok and resources.PayloadJson==prior and writes==0)
            assert(coordinator.DomainGenerations.Resources==generation and coordinator:IsDirty())
            assert(manager.RequestReady and not manager.UnsafeSession and next(coordinator:GetBlockedDomains())==nil)
            assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
        ''')

    def test_after_commit_response_exception_keeps_confirmed_reward_and_receipt(self):
        self.lua.execute('''
            local result=coordinator:RunAccountOperation('SYNTHETIC',false,function()
                assert(ack().ok)
                error('presentation failure after commit')
            end)
            assert(not result.ok and writes==1 and stored.League==league.PayloadJson)
            assert(league:GetPendingSettlement()==nil and manager.RequestReady)
            assert(ack().duplicate and writes==1)
            assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
        ''')

    def test_native_exception_after_commit_reconciles_without_second_submission(self):
        self.lua.execute('''
            local before=league.PayloadJson
            local native=storage.BatchSetAndWait
            storage.BatchSetAndWait=function(self,values)native(self,values);error('native response lost')end
            local result=coordinator:RunAccountOperation('SYNTHETIC',false,function()return ack()end)
            assert(not result.ok and writes==1 and league.PayloadJson==before)
            assert(manager.RequestReady and coordinator._T.pendingWriteRecovery~=nil)
            fire()
            assert(coordinator._T.pendingWriteRecovery==nil and league.PayloadJson==stored.League)
            assert(writes==1 and reads==1 and league:GetPendingSettlement()==nil)
            assert(manager.RequestReady and not coordinator.OperationInProgress and not coordinator.WriteInProgress)
        ''')

    def test_exception_after_complete_ack_uses_confirmation_without_extra_io(self):
        self.lua.execute('''
            local ackSaved=coordinator.AcknowledgeSaved
            coordinator.AcknowledgeSaved=function()error('post-commit projection failure')end
            local result=coordinator:RunAccountOperation('SYNTHETIC',false,function()return ack()end)
            assert(not result.ok and writes==1 and coordinator._T.pendingWriteRecovery.confirmed.ok)
            coordinator.AcknowledgeSaved=ackSaved
            fire()
            assert(writes==1 and reads==nil and coordinator._T.pendingWriteRecovery==nil)
            assert(league.PayloadJson==stored.League and league:GetPendingSettlement()==nil)
        ''')

    def test_restore_exception_releases_busy_guard_and_scopes_barrier_without_kick(self):
        self.lua.execute('''
            local result=coordinator:RunAccountOperation('SYNTHETIC',false,function()
                league.PayloadJson='{"failedRequestMutation":true}'
                league.RestorePayload=function()error('restore failed')end
                error('request failed')
            end)
            assert(not result.ok and manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
            assert(not manager.UnsafeSession and not manager._T.persistenceTerminal)
            assert(coordinator:GetBlockedDomains().League~=nil and coordinator:GetBlockedDomains().Resources==nil)
            assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
        ''')

    def test_second_incident_captures_current_request_instead_of_old_snapshot(self):
        self.lua.execute('''
            coordinator:RunAccountOperation('FIRST',false,function()error('first')end)
            assert(manager._T.persistenceFailureSnapshot.requestOperation=='FIRST')
            coordinator:RunAccountOperation('SECOND',false,function()error('second')end)
            assert(manager._T.persistenceFailureSnapshot.requestOperation=='SECOND')
            assert(manager._T.persistenceFailureSnapshot.preFailure.RequestReady)
        ''')

    def test_repeated_exception_suppresses_only_that_operation_without_retrying_it(self):
        self.lua.execute('''
            local calls=0
            for i=1,3 do coordinator:RunAccountOperation('BROKEN',false,function()calls=calls+1;error('same')end)end
            local result=coordinator:RunAccountOperation('BROKEN',false,function()calls=calls+1;return {ok=true}end)
            assert(result.code=='REQUEST_TEMPORARILY_UNAVAILABLE' and calls==3 and writes==0)
            assert(coordinator:RunAccountOperation('INDEPENDENT',false,function()return {ok=true}end).ok)
            assert(manager.RequestReady and not coordinator.OperationInProgress)
        ''')

    def test_recheck_rollforward_and_live_reload_switches_preserve_pending_data(self):
        self.lua.execute('''
            local flags={RESILIENCE_RECHECK_ENABLED=false,RESILIENCE_ROLLFORWARD_ENABLED=false,
                RESILIENCE_LIVE_RELOAD_ENABLED=false}
            _ResiliencePolicyLogic.IsEnabled=function(_,key)return flags[key]~=false end
            local before=league.PayloadJson
            local native=storage.BatchSetAndWait
            local calls=0
            storage.BatchSetAndWait=function(self,values)
                calls=calls+1
                if calls==1 then return 1000001,{}end
                return native(self,values)
            end
            assert(not ack().ok and coordinator._T.pendingWriteRecovery~=nil)
            assert(scheduled==nil and reads==nil and league.PayloadJson==before)
            flags.RESILIENCE_RECHECK_ENABLED=true
            coordinator:OnUpdate(1)
            fire()
            assert(reads==1 and calls==1 and league.PayloadJson==before)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true
            fire()
            assert(reads==2 and calls==2 and league.PayloadJson==before)
            assert(coordinator._T.pendingWriteRecovery.confirmed.ok)
            flags.RESILIENCE_LIVE_RELOAD_ENABLED=true
            fire()
            assert(reads==2 and calls==2 and coordinator._T.pendingWriteRecovery==nil)
            assert(league.PayloadJson==stored.League and league:GetPendingSettlement()==nil)
        ''')

    def test_two_independent_pending_writes_keep_separate_frozen_payloads(self):
        self.lua.execute('''
            _ResilienceRequestDomainPolicyLogic.DomainsForOperation=function(_,operation)
                return {known=true,reads={operation=='INVENTORY' and 'Inventory' or 'League'}}end
            local batch=storage.BatchSetAndWait
            storage.BatchSetAndWait=function(self,values)batch(self,values);return 1000004,{}end
            assert(not coordinator:RunAccountOperation('LEAGUE',false,function()return ack()end).ok)
            local first=coordinator._T.pendingWriteRecovery
            local native=storage.TransactSetByInfoAndWait
            storage.TransactSetByInfoAndWait=function(self,values)native(self,values);return 1000004,{}end
            assert(not coordinator:RunAccountOperation('INVENTORY',false,function()
                local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=inventory,domainKey='Inventory'}})
                assert(unit.ok);inventory.PayloadJson='{"preservedItem":1}'
                return _PersistenceUnitOfWorkLogic:Commit(unit,{reason='INVENTORY_ONLY'})
            end).ok)
            local count=0
            for _,pending in pairs(coordinator._T.pendingWriteRecoveries)do count=count+1 end
            assert(count==2 and coordinator._T.pendingWriteRecovery==first)
            assert(not coordinator:CanWriteDomains({'League'}) and not coordinator:CanWriteDomains({'Inventory'}))
            fire()
            assert(manager._T.writeRecoveryHeld and coordinator._T.pendingWriteRecovery~=nil)
            fire()
            assert(coordinator._T.pendingWriteRecovery==nil and not manager._T.writeRecoveryHeld)
            assert(stored.League==league.PayloadJson and stored.Inventory==inventory.PayloadJson)
            assert(inventory.PayloadJson=='{"preservedItem":1}' and manager.RequestReady)
        ''')

    def test_confirmed_write_finalization_retries_after_autosave_exception_without_io(self):
        self.lua.execute('''
            local native=storage.BatchSetAndWait
            storage.BatchSetAndWait=function(self,values)native(self,values);return 1000004,{}end
            local attempts=0
            manager.EnsureAutosaveTimer=function()
                attempts=attempts+1
                if attempts==1 then error('injected autosave registration failure')end
            end
            assert(not coordinator:RunAccountOperation('SYNTHETIC',false,function()return ack()end).ok)
            assert(writes==1 and manager.RequestReady)
            fire()
            local pending=coordinator._T.pendingWriteRecovery
            assert(pending~=nil and pending.confirmed.ok and attempts==1)
            assert(manager._T.writeRecoveryHeld==true,'finalization lost its retry witness')
            local readCount=reads
            fire()
            assert(coordinator._T.pendingWriteRecovery==nil and manager._T.writeRecoveryHeld==nil)
            assert(writes==1 and reads==readCount and attempts==2 and manager.RequestReady)
            assert(stored.League==league.PayloadJson and league:GetPendingSettlement()==nil)
        ''')

    def test_empty_stored_operator_receipt_is_never_treated_as_absent(self):
        self.h.load_class('OperatorOperationReceiptStorageLogic')
        self.h.load_class('SharedStorageLogic', {'MissingCode'})
        self.lua.execute('''
            storage.GetAndWait=function()return 0,''end
            local result=_OperatorOperationReceiptLogic:Read('private-owner','opsreceipt:v1:synthetic:GRANT')
            assert(not result.ok and result.code=='RECEIPT_CORRUPT' and result.missing~=true and writes==0)
            storage.GetAndWait=function()return 0,nil end
            assert(_OperatorOperationReceiptLogic:Read('private-owner','opsreceipt:v1:synthetic:GRANT').missing)
            storage.GetAndWait=function()return 1000002,nil end
            assert(_OperatorOperationReceiptLogic:Read('private-owner','opsreceipt:v1:synthetic:GRANT').missing)
        ''')

    def test_isolated_balance_is_unknown_and_cannot_create_a_zero_delta_journal(self):
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.IsLoadIsolated=function(_,entity,key)return key=='Resources'end
            resources.PayloadJson='unparseable-private-source'
            local result=_LiveOpsJournalStorageLogic:Balances(owner)
            assert(result['Resources.gold']==nil and writes==0)
            local prepared=_LiveOpsJournalStorageLogic:Prepare(owner,{['Resources.gold']=1234},{'League'},'LEAGUE_ACK')
            assert(prepared.ok and prepared.balances['Resources.gold']==1234 and prepared.changeCount==0)
            local rejected=_LiveOpsJournalStorageLogic:Prepare(owner,{['Resources.gold']=1234},{'Resources'},'BAD_REQUEST')
            assert(not rejected.ok and rejected.code=='JOURNAL_DOMAIN_ISOLATED' and writes==0)
        ''')

    def test_shared_market_work_waits_for_account_confirmation_and_recovers_automatically(self):
        self.lua.execute('''
            local shared=0
            _TransferMarketApplicationLogic={ReconcileConfirmedAccountWrite=function(_,entity,family)
                assert(entity==owner and family=='MARKET_BIDS' and coordinator.OperationInProgress)
                shared=shared+1
                return {ok=shared>1,code=shared>1 and 'OK' or 'MARKET_BID_PENDING'}
            end}
            local native=storage.TransactSetByInfoAndWait
            storage.TransactSetByInfoAndWait=function(self,values)native(self,values);return 1000004,{}end
            local result=coordinator:RunAccountOperation('MARKET_BID_DEBIT',false,function()
                local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=league,domainKey='League'}})
                local data=league:GetData();data.syntheticMarker='confirmed-work';league:Store(data)
                return _PersistenceUnitOfWorkLogic:Commit(unit,{reason='MARKET_BID_DEBIT'})
            end)
            assert(not result.ok and shared==0 and next(coordinator._T.pendingBusinessContinuations)==nil)
            fire()
            assert(shared==0 and coordinator._T.pendingWriteRecovery==nil)
            assert(coordinator._T.pendingBusinessContinuations.MARKET_BIDS~=nil)
            fire()
            assert(shared==1 and coordinator.RecoveryTimerId>0 and manager.RequestReady)
            fire()
            assert(shared==2 and next(coordinator._T.pendingBusinessContinuations)==nil)
            assert(transactWrites==1 and not coordinator.OperationInProgress and not coordinator.WriteInProgress)
        ''')

    def test_shared_continuation_cannot_start_from_an_unproven_descriptor(self):
        self.lua.execute('''
            coordinator:QueueBusinessContinuation({reason='MARKET_RELEASE',incidentId='not-confirmed'})
            assert(next(coordinator._T.pendingBusinessContinuations)==nil and writes==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
