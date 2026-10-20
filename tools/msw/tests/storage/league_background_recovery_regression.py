"""Authored coordinator/UoW/league recovery with native IO/timer ports; no live DB."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LeagueBackgroundRecoveryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('PlayerSaveCoordinatorComponent', 'PlayerDBManagerComponent',
                     'PersistenceBootstrapWriteBatchLogic',
                     'PersistenceWriteRecoveryLogic', 'PersistenceRecoveryStepLogic', 'LiveOpsJournalStorageLogic',
                     'LeagueApplicationSupportLogic', 'AccountMaintenanceOverlayLogic',
                     'LeagueSettlementFlowLogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute('''
            calls={read=0,write=0,batch=0,kick=0,notice=0,ack=0}
            recoveryFlags=true
            _ResiliencePolicyLogic={IsEnabled=function()return recoveryFlags end}
            timers={};nextTimer=0;_UtilLogic.ElapsedSeconds=0
            _TimerService={SetTimerOnce=function(_,callback,delay)
                nextTimer=nextTimer+1;timers[nextTimer]={callback=callback,delay=delay};return nextTimer end,
                ClearTimer=function(_,id)timers[id]=nil end,
                SetTimerRepeat=function()return 999 end}
            function fire()
                local id=save.RecoveryTimerId;assert(id>0 and timers[id]~=nil)
                local timer=timers[id];timers[id]=nil
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay;timer.callback()
            end
            wait=function(n)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+n end
            local keys={'PlayerCore','Resources','League','Inventory','ActiveRun'}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return keys end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                for _,k in ipairs(keys)do if key==k then return {componentType='script.'..key,maxBytes=300000,warnBytes=280000}end end end
            parts={}
            for _,key in ipairs(keys)do parts['script.'..key]={PayloadJson='old-'..key,
                RestorePayload=function(self,raw)self.PayloadJson=raw end}end
            owner={PlayerComponent={ProfileCode='fixture',UserId='user'},GetComponent=function(_,name)
                if name=='script.PlayerSaveCoordinatorComponent'then return save end
                if name=='script.PlayerDBManagerComponent'then return manager end
                return parts[name] end}
            manager=setmetatable({Entity=owner,_T={},RequestReady=true,LoadComplete=true,
                LoadSucceeded=true,UnsafeSession=false,AutosaveTimerId=999},{__index=_PlayerDBManagerComponent})
            save=setmetatable({Entity=owner,_T={accountLayout={bundles={PlayerCore=true},
                confirmed={Resources='old-Resources',PlayerCore='old-PlayerCore',League='old-League'},
                physicalConfirmed={PlayerCore='old-bundle',League='old-League'}},
                liveOpsBalances={['Resources.gold']=1,['Inventory.stackables.ore']=9}},
                DomainGenerations={},SavedDomainGenerations={},DataGeneration=2,SavedGeneration=0,
                Closing=false,WriteInProgress=false,OperationInProgress=false,RecoveryTimerId=0},
                {__index=_PlayerSaveCoordinatorComponent})
            for _,key in ipairs(keys)do save.DomainGenerations[key]=0;save.SavedDomainGenerations[key]=0 end
            save.DomainGenerations.Resources=1;save.DomainGenerations.League=1
            _PersistenceHooksLogic:RegisterSaveCoordinatorStatePort(function()
                return {present=true,writeInProgress=save.WriteInProgress,operationInProgress=save.OperationInProgress,
                    blockedDomains=save:GetBlockedDomains(),recoveryPending=save._T.pendingWriteRecovery~=nil}end)
            receiveBackground=_AccountMaintenanceOverlayLogic.ReceiveBackgroundRecovery
            _AccountMaintenanceOverlayLogic.ReceiveBackgroundRecovery=function()calls.notice=calls.notice+1 end
            _PersistenceIncidentLogic={Notify=function()end,Record=function()end}
            _UserService.KickUser=function()calls.kick=calls.kick+1 end
            physical={keys={'PlayerCore','League'},values={PlayerCore='new-bundle',League='new-League'},
                selected={Resources='new-Resources',League='new-League'},mapping={Resources='PlayerCore',League='League'},
                bundles={PlayerCore=true}}
            confirmation={incidentId='incident',reason='LEAGUE_REWARD_CHEST',code=1000004,nativeCompleted=true,
                values={PlayerCore='new-bundle',League='new-League',['opsjournal:one']='frozen-journal'},
                before={PlayerCore='old-bundle',League='old-League'},
                journal={key='opsjournal:one',raw='frozen-journal',balances={['Resources.gold']=7,
                    ['Inventory.stackables.ore']=9}}}
            durable={PlayerCore='old-bundle',League='old-League'};readCode=1000006
            _LiveOpsJournalStorageLogic.ReadRecoveryValues=function(_,_,keys)
                calls.read=calls.read+1;return {code=readCode,values=copy(durable)}end
            _LiveOpsJournalStorageLogic.Write=function(_,_,values,journal)
                calls.write=calls.write+1
                for key,raw in pairs(confirmation.values)do assert(values[key]==raw,'replay bytes changed')end
                durable=copy(values);local keys={};for key in pairs(values)do table.insert(keys,key)end
                return {code=0,keys=keys}end
            function hold()
                parts['script.Resources'].PayloadJson='new-Resources'
                parts['script.League'].PayloadJson='new-League'
                assert(_PersistenceRecoverySupportLogic:HoldWriteRecovery(save:BuildPersistenceContext(),confirmation,physical,{'Resources','League'},
                    {Resources=1,League=1},{ok=true},{reads=3,nextCheckDelay=10}))
                -- The original chest UoW rolls back after Save returns false.
                parts['script.Resources']:RestorePayload('old-Resources')
                parts['script.League']:RestorePayload('old-League')
            end
        ''')

    def test_pending_protects_bundle_but_keeps_account_and_independent_uow_ready(self):
        self.lua.execute('''hold()
            assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and not manager.UnsafeSession)
            assert(not save:CanWriteDomains({'Resources'}) and not save:CanWriteDomains({'League'}))
            assert(not save:CanWriteDomains({'PlayerCore'}) and save:CanWriteDomains({'ActiveRun','Inventory'}))
            local denied=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=parts['script.Resources'],domainKey='Resources'}})
            local allowed=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=parts['script.ActiveRun'],domainKey='ActiveRun'}})
            assert(not denied.ok and denied.code=='PERSISTENCE_DOMAIN_UNAVAILABLE' and allowed.ok)
            assert(calls.notice==1 and calls.kick==0 and save.RecoveryTimerId>0)
        ''')

    def test_automatic_lost_ack_restores_once_and_keeps_unrelated_progress(self):
        self.lua.execute('''hold()
            durable=copy(confirmation.values);readCode=0
            parts['script.Inventory'].PayloadJson='newer-unrelated'
            save._T.liveOpsBalances['Inventory.stackables.ore']=42
            fire()
            assert(save._T.pendingWriteRecovery==nil and save.RecoveryTimerId==0)
            assert(parts['script.Resources'].PayloadJson=='new-Resources')
            assert(parts['script.Inventory'].PayloadJson=='newer-unrelated')
            assert(save._T.liveOpsBalances['Inventory.stackables.ore']==42)
            assert(save.SavedDomainGenerations.Resources==1 and manager.RequestReady)
            assert(calls.read==1 and calls.write==0 and calls.kick==0)
        ''')

    def test_automatic_replay_uses_frozen_journal_and_result(self):
        self.lua.execute('''confirmation.code=1000001;hold();readCode=0;fire()
            assert(save._T.pendingWriteRecovery==nil and calls.read==1 and calls.write==1)
            assert(durable['opsjournal:one']=='frozen-journal' and manager.RequestReady)
        ''')

    def test_infrastructure_exhaustion_has_no_button_or_unbounded_timer_loop(self):
        self.lua.execute('''hold()
            -- Current policy is one native attempt per sparse server round, not three
            -- synchronous reads and a permanently abandoned transaction after round three.
            for round,delay in ipairs({10,30,60})do
                assert(timers[save.RecoveryTimerId].delay==delay)
                fire()
                assert(calls.read==round and calls.write==0 and manager.RequestReady)
            end
            assert(save.RecoveryTimerId>0 and timers[save.RecoveryTimerId].delay==300)
            assert(save._T.pendingWriteRecovery~=nil and manager.RequestReady)
            local timer=save.RecoveryTimerId
            manager:RequestWriteRecovery('incident')
            assert(calls.read==3 and save.RecoveryTimerId==timer,'legacy manual endpoint bypassed budget')
            recoveryFlags=false;fire()
            assert(calls.read==3 and calls.write==0 and save.RecoveryTimerId==0)
            assert(save._T.pendingWriteRecovery~=nil and not save:CanWriteDomains({'Resources','League'}))
            assert(parts['script.Resources'].PayloadJson=='old-Resources' and calls.kick==0)
        ''')

    def test_data_conflict_stops_background_retries_and_keeps_originals(self):
        self.lua.execute('''hold();readCode=0;durable.PlayerCore='foreign'
            durable['opsjournal:one']='frozen-journal';fire()
            assert(save.RecoveryTimerId==0 and calls.read==1 and calls.write==0)
            assert(parts['script.Resources'].PayloadJson=='old-Resources' and durable.PlayerCore=='foreign')
        ''')

    def test_dirty_flush_excludes_protected_physical_domains(self):
        self.lua.execute('''hold();save.DomainGenerations.Inventory=1
            _LiveOpsJournalStorageLogic.Prepare=function()return {ok=true,changeCount=0}end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                assert(entity==owner)
                assert(#keys==1 and keys[1]=='Inventory');return {ok=true,values={Inventory='newer-inventory'}}end
            _DataStorageService={GetUserDataStorage=function()return {BatchSetAndWait=function(_,values)
                calls.batch=calls.batch+1;assert(values.PlayerCore==nil and values.Resources==nil and values.League==nil)
                assert(values.Inventory=='newer-inventory');durable.Inventory=values.Inventory;return 0,{'Inventory'}end}end}
            assert(save:WriteDirtyAndWait('PERIODIC_TEST'))
            assert(calls.batch==1 and save.SavedDomainGenerations.Inventory==1)
            assert(save.SavedDomainGenerations.Resources==0 and durable.PlayerCore=='old-bundle')
        ''')

    def test_closed_owner_and_late_timer_cannot_write_or_restore(self):
        self.lua.execute('''hold();local late=timers[save.RecoveryTimerId].callback
            save.Closing=true;save:OnEndPlay();late()
            assert(calls.read==0 and calls.write==0 and save.RecoveryTimerId==0)
            assert(parts['script.Resources'].PayloadJson=='old-Resources')
        ''')

    def test_resource_maintenance_cannot_publish_a_protected_draft(self):
        self.lua.execute('''hold()
            local resource=setmetatable({Entity=owner,PayloadJson='old-Resources'},{__index=_PlayerResourceComponent})
            local result={ok=true,changed=true,payloadJson='must-not-publish'}
            resource:ApplySupportPayload(result)
            assert(not result.ok and result.code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            assert(resource.PayloadJson=='old-Resources' and result.payloadJson==nil)
        ''')

    def test_archive_retains_pending_journal_with_user_id_dictionary(self):
        self.lua.execute('''hold()
            _UserService.UserEntities={Values={owner}}
            assert(_LiveOpsJournalStorageLogic:HasPendingAccountWrite('fixture'))
            assert(not _LiveOpsJournalStorageLogic:HasPendingAccountWrite('different-profile'))
            save._T.pendingWriteRecovery=nil
            save._T.pendingWriteRecoveries={}
            assert(not _LiveOpsJournalStorageLogic:HasPendingAccountWrite('fixture'))
        ''')

    def test_fresh_load_reconciles_journal_without_regrant_or_guessed_noncommit(self):
        self.lua.execute('''
            local chest={grantOperationId='league-chest:one',pickedSlot=1}
            local data={pendingSettlement={active=true,settlementId='settlement',rewardChest=chest}}
            local resource={appliedOps={['league-chest:one']=true}}
            parts['script.PlayerLeagueComponent']={GetData=function()return data end}
            parts['script.PlayerResourceComponent']={GetData=function()return resource end}
            readCode=0
            local journal={kind='DE_ACCOUNT_JOURNAL',schemaVersion=1,eventId='league-chest:one',
                profileCode='fixture',reason='LEAGUE_REWARD_CHEST',chestRecovery={
                    operationId='league-chest:one',settlementId='settlement',pickedSlot=1}}
            durable={['opsjournal:league-chest:one']=_HttpService:JSONEncode(journal)}
            local r=_LeagueApplicationSupportLogic:ReconcileLoadedChest(owner)
            assert(r.ok and r.code=='JOURNAL_CONFIRMED' and calls.write==0)
            durable={};resource.appliedOps={}
            r=_LeagueApplicationSupportLogic:ReconcileLoadedChest(owner)
            assert(r.ok and r.code=='PICKED_IN_FRESH_ACCOUNT','archived journal or pruned receipt cannot reopen chest')
            chest.pickedSlot=0;readCode=1000004
            r=_LeagueApplicationSupportLogic:ReconcileLoadedChest(owner)
            assert(r.ok and r.code=='UNOPENED_IN_FRESH_ACCOUNT_JOURNAL_UNAVAILABLE' and calls.write==0)
            resource.appliedOps['league-chest:one']=true
            r=_LeagueApplicationSupportLogic:ReconcileLoadedChest(owner)
            assert(not r.ok and r.code=='CHEST_RECEIPT_CONFLICT')
            assert(not save:CanWriteDomains({'Resources','PlayerCore','League'}) and manager.RequestReady and calls.kick==0)
        ''')

    def test_deferred_presentation_never_sends_ack_or_reopens_unpaid_modal(self):
        self.lua.execute('''
            routes={};_UIScreenStateLogic={Navigate=function(_,action)table.insert(routes,action)end}
            local flow=_LeagueSettlementFlowLogic
            flow._T={};flow.ActiveFlow={settlementId='S',returnAction='OPEN_PRODUCT_HOME'}
            flow.AckTimerId=0;flow.PendingAckActionId='';flow.PresentingReward=false
            flow:DeferUnconfirmedSettlement('S')
            assert(flow.ActiveFlow==nil and #routes==1 and routes[1]=='OPEN_PRODUCT_HOME')
            assert(not flow:TryStartSettlementFlowWithReturn({settlement={available=true,settlementId='S',
                rewardChest={picked=false}}},nil,''))
            assert(#routes==1 and calls.ack==0)
        ''')

    def test_background_notice_releases_only_its_own_input_claim(self):
        self.lua.execute('''
            _UIScreenStateLogic={};_UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function()end}
            _ToastPresenterLogic={ShowLocalized=function()calls.notice=calls.notice+1 end}
            _LeagueSettlementFlowLogic.DeferUnconfirmedSettlement=function()end
            local overlay=_AccountMaintenanceOverlayLogic
            overlay.Blocker=nil;overlay.Message=nil;overlay.RetryButton=nil;overlay.RetryLabel=nil
            overlay.Claims={};overlay.Retired={};overlay.RetiredOrder={}
            overlay:SetClaim('PERSISTENCE','one','checking',100)
            assert(_UIScreenStateLogic.AccountMaintenanceBlocked)
            receiveBackground(overlay,'one','S')
            assert(not _UIScreenStateLogic.AccountMaintenanceBlocked and overlay.PendingRecoveryId=='')
            receiveBackground(overlay,'one','S');assert(calls.notice==1)
            overlay:SetClaim('RESET','reset','reset',300)
            overlay:SetClaim('PERSISTENCE','two','checking',100)
            receiveBackground(overlay,'two','S')
            assert(_UIScreenStateLogic.AccountMaintenanceBlocked and overlay.Claims.RESET~=nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
