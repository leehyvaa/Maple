"""Actual read RPC -> authored guard/dispatch -> authored observer composition.

Engine identity, request queue admission, loaded aggregate projections and shared
season reads are explicit ports. Economic entry points and native writes are
poisoned. This suite proves only these five reader paths, never their similarly
named legacy Get endpoints or any original economic mutation.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ReadOnlyHandlerPhases(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('GameRequestBridgeSupportLogic', {
            'IsCallerBridge', 'IsRequestEnvelope', 'AuthorizeRead',
            'DispatchRead', 'DispatchJsonRead'})
        self.h.load_class('RequestPayloadCodecLogic')
        self.h.load_class('GameRequestBridgeExplorationLogic', {
            'RequestObserveAutoExploration', 'RequestObserveLiveAuto', 'RequestObserveManualClaim'})
        self.h.load_class('GameRequestBridgeLeagueLogic', {'RequestObserveLeagueEntry'})
        self.h.load_class('GameRequestBridgeSeasonLogic', {'RequestObserveSeason'})
        self.h.load_class('FacilityJobApplicationLogic', {'ObserveAutoExploration', 'Result'})
        self.h.load_class('LiveAutoExplorationApplicationLogic', {'Observe'})
        self.h.load_class('ExplorationResultCodecLogic')
        self.h.load_class('ExplorationSettlementObservationLogic')
        self.h.load_class('LeagueEntryObservationLogic')
        self.h.load_class('ChampionsSeasonObservationLogic')
        self.lua.execute('''
            log=function()end;log_warning=function()end;log_error=function()end
            isvalid=function(value)return type(value)=='table' and value.destroyed~=true end
            DateTime={UtcNow={Elapsed=1000}};_UtilLogic.ElapsedSeconds=1
            function forbidden()error('economic or native write reached read-only handler')end
            _DataStorageService=setmetatable({},{__index=forbidden})
            _PersistenceUnitOfWorkLogic=setmetatable({},{__index=forbidden})
            _EndgameApplicationLogic=setmetatable({},{__index=forbidden})
            _LeagueApplicationLogic=setmetatable({},{__index=forbidden})
            _ExplorationSettlementServiceLogic=setmetatable({},{__index=forbidden})
            _ResiliencePolicyLogic.IsEnabled=function()return read_flag end
            components={};state={};calls=0;queueCalls=0;results={};auth='OK';blocked=false;kicks=0
            owner={Id='entity',PlayerComponent={UserId='owner',ProfileCode='profile'}}
            bridge={Entity=owner,_T={},ValidateCaller=function(_,user,id,readOnly)
                assert(user=='owner' and id=='read-id' and readOnly==true);return auth end}
            components['script.GameRequestBridgeComponent']=bridge
            owner.GetComponent=function(_,name)return components[name]end
            _UserService={GetUserEntityByUserId=function(_,user)return user=='owner' and owner or nil end,
                KickUser=function()kicks=kicks+1 end}
            _PersistenceDomainRegistryLogic.IsOperationUnavailable=function(_,entity,operation)
                assert(entity==owner);return blocked end
            bridge.EncodeJsonSafe=function(_,data)return _HttpService:JSONEncode(data)end
            bridge.SendTrackedResult=function(_,op,ok,code,message,raw,version,id,user)
                assert(user=='owner' and id=='read-id');table.insert(results,{operation=op,ok=ok,code=code,raw=raw})end
            bridge.SendApplicationResult=function(_,op,result,user)
                assert(user=='owner');assert(bridge._T.authorizedRequestId=='read-id')
                table.insert(results,{operation=op,ok=result.ok,code=result.code,raw=result.payloadJson})end
            bridge.SendLegacyResult=function(_,op,ok,code,message,raw,version,user)
                assert(user=='owner');table.insert(results,{operation=op,ok=ok,code=code,raw=raw})end
            local support=_GameRequestBridgeSupportLogic
            support.StartTiming=function()end
            support.RunRequest=function(_,candidate,user,operation,invoke)
                assert(candidate==bridge and user=='owner');queueCalls=queueCalls+1
                bridge._T.activeOperation=operation;invoke();bridge._T.activeOperation=nil
            end
        ''')

    def exercise(self, setup, invoke, fail):
        self.lua.execute(setup)
        self.lua.execute('function invoke_reader(candidate,requestId) '+invoke+' end')
        for enabled in (False, True):
            with self.subTest(flag=enabled):
                self.lua.globals().read_flag = enabled
                self.lua.execute('''
                    results={};queueCalls=0;calls=0;auth='OK';blocked=false
                    local before=_HttpService:JSONEncode(state)
                    senderUserId='foreign';invoke_reader(bridge,'read-id')
                    senderUserId='owner';invoke_reader(nil,'read-id')
                    invoke_reader({Entity=owner,_T={}},'read-id')
                    invoke_reader(bridge,string.rep('x',16385))
                    assert(queueCalls==0 and calls==0 and #results==0,'invalid ingress reached a read')
                    auth='LOAD_NOT_READY';invoke_reader(bridge,'read-id')
                    assert(#results==1 and not results[1].ok and results[1].code=='LOAD_NOT_READY' and calls==0)
                    auth='OK';blocked=true;invoke_reader(bridge,'read-id')
                    assert(#results==2 and not results[2].ok and results[2].code=='PERSISTENCE_DOMAIN_UNAVAILABLE' and calls==0)
                    blocked=false;invoke_reader(bridge,'read-id');invoke_reader(bridge,'read-id')
                    assert(#results==4 and results[3].ok and results[4].ok and calls==2)
                    assert(_HttpService:JSONEncode(state)==before,'observation changed loaded authority')
                ''')
        self.lua.execute(fail)
        self.lua.execute('''
            local before=_HttpService:JSONEncode(state)
            invoke_reader(bridge,'read-id')
            assert(not results[#results].ok,'unknown or missing authority became success')
            assert(_HttpService:JSONEncode(state)==before)
        ''')
        self.lua.execute(setup)
        self.exercise_exceptions()

    def exercise_exceptions(self):
        # Use the authored queue and account guard for fault paths; only engine
        # aggregate storage/projection/report transports remain explicit ports.
        self.lua.execute('_GameRequestBridgeSupportLogic.RunRequest=nil')
        self.h.load_class('GameRequestBridgeSupportLogic', {
            'RunRequest', 'RunRequestWithLoadId', 'RunQueuedRequest', 'AdmitRequest',
            'ConsumeRequestToken', 'RejectQueuedOperator', 'ReplyOperatorUnconfirmed',
            'GetOperationsPolicy'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {
            'RunAccountOperation', 'CaptureRequestState', 'RestoreFailedRequest',
            'GetBlockedDomains', 'NoteRequestException', 'RecordRequestCompletion'})
        self.lua.execute('''
            _PersistenceRuntimePolicyCatalogLogic={GetRequestRateLimitSpec=function()
                return {maxCalls=20,refillPerSecond=20}end,GetInteger=function()return 100 end,
                GetClientLoadPollPolicy=function()return {}end}
            _OperationsPolicyCatalogLogic={GetRules=function()return {REQUEST_QUEUE_MAX=16}end}
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            reports={};captures={};blockedCalls=0;completed={};observations={};faultTriggers={}
            function trigger_fault(phase)
                faultTriggers[phase]=(faultTriggers[phase] or 0)+1
                error('synthetic handler '..phase..' exception')
            end
            _ResilienceReportLogic={Record=function(_,entity,event)
                    assert(entity==owner);table.insert(reports,event)end,
                RecordCounter=function()end,ObserveResponse=function(_,operation,elapsed,failed)
                    table.insert(observations,{operation=operation,elapsed=elapsed,failed=failed})end}
            _GameRequestBridgeSupportLogic._T={};_GameRequestBridgeSupportLogic.OperationsPolicy=nil
            local independent={PayloadJson='{"olderDirtyProgress":17}',RestorePayload=function(self,raw)self.PayloadJson=raw end}
            components['script.HandlerEvidenceIndependentComponent']=independent
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                assert(key=='Evidence');return {componentType='script.HandlerEvidenceIndependentComponent'}end
            local manager=components['script.PlayerDBManagerComponent'] or {}
            manager._T={};manager.RequestReady=true;manager.LoadSucceeded=true
            manager.CapturePersistenceFailure=function(_,reason,code)
                assert(code=='REQUEST_EXCEPTION');table.insert(captures,reason)end
            manager.BlockUnsafeSaves=function()blockedCalls=blockedCalls+1 end
            components['script.PlayerDBManagerComponent']=manager
            local coordinator=setmetatable({Entity=owner,_T={},Closing=false,OperationInProgress=false,WriteInProgress=false,
                DomainGenerations={Evidence=7},SavedDomainGenerations={Evidence=3},
                GetStorageKeys=function()return {'Evidence'}end}, {__index=_PlayerSaveCoordinatorComponent})
            components['script.PlayerSaveCoordinatorComponent']=coordinator
            bridge.FinalizeObservedResult=function(_,value)table.insert(completed,value)end
            local get=owner.GetComponent
            owner.GetComponent=function(entity,name)
                if faultAt=='OBSERVE' and name~='script.GameRequestBridgeComponent'
                    and name~='script.PlayerDBManagerComponent' and name~='script.PlayerSaveCoordinatorComponent'
                    and name~='script.HandlerEvidenceIndependentComponent' then trigger_fault('OBSERVE')end
                return get(entity,name)
            end
            if _LeagueApplicationSupportLogic~=nil then
                local resolve=_LeagueApplicationSupportLogic.ResolveDomains
                _LeagueApplicationSupportLogic.ResolveDomains=function(...)
                    if faultAt=='OBSERVE' then trigger_fault('OBSERVE')end
                    return resolve(...)
                end
            end
            local tracked,application=bridge.SendTrackedResult,bridge.SendApplicationResult
            function response_fault()
                if faultAt=='RESPONSE'then trigger_fault('RESPONSE')end
                if responseDelay~=nil then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+responseDelay end
                return faultAt=='DROP'
            end
            bridge.SendTrackedResult=function(...)if response_fault()then return end;return tracked(...)end
            bridge.SendApplicationResult=function(...)if response_fault()then return end;return application(...)end
            for _,phase in ipairs({'OBSERVE','RESPONSE'})do
                faultAt=phase
                local before=_HttpService:JSONEncode(state)
                local resultCount=#results
                invoke_reader(bridge,'read-id')
                assert(#results==resultCount and _HttpService:JSONEncode(state)==before)
                assert(independent.PayloadJson=='{"olderDirtyProgress":17}' and coordinator.DomainGenerations.Evidence==7
                    and coordinator.SavedDomainGenerations.Evidence==3,'older dirty progress was changed')
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress and next(coordinator:GetBlockedDomains())==nil)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil and bridge._T.activeOperation=='')
                assert(manager.RequestReady and manager.LoadSucceeded and blockedCalls==0)
                assert(completed[#completed]==false,'failed response was recorded as complete')
            end
            assert(#reports==2 and #captures==2 and faultTriggers.OBSERVE==1 and faultTriggers.RESPONSE==1 and kicks==0)
            for _,event in ipairs(reports)do
                assert(event.eventType=='REQUEST_EXCEPTION' and string.sub(event.requestOperation,1,14)=='RequestObserve')
                assert(event.ruleId=='PERSIST.REQUEST.EXCEPTION' and event.payloadJson==nil)
            end
            local before=_HttpService:JSONEncode(state)
            local resultCount=#results
            faultAt='DROP';invoke_reader(bridge,'read-id')
            assert(#results==resultCount and completed[#completed]==true)
            assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            faultAt=nil
            for _,seconds in ipairs({3,10,30})do
                responseDelay=seconds;invoke_reader(bridge,'read-id')
                assert(results[#results].ok and completed[#completed]==true)
                assert(observations[#observations].elapsed==seconds*1000 and not observations[#observations].failed)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil and not coordinator.OperationInProgress)
            end
            responseDelay=nil
            assert(_HttpService:JSONEncode(state)==before and blockedCalls==0 and #reports==2)
        ''')

    def test_observe_auto_rpc_uses_only_loaded_job_and_never_runs_legacy_cleanup(self):
        self.exercise('''
            state={job={jobId='job',state='COMPLETE',version=4},gold=50}
            components['script.PendingJobComponent']={GetData=function()calls=calls+1;return state end,
                GetAutoJobFromData=function(_,data,squad)assert(squad=='squad');return data.job end,
                ProjectAutoJobForClient=function(_,job)return _MasterDataValueLogic:CopyValue(job)end,
                GetAutoExploration=forbidden,CreateWorkingCopy=forbidden}
            components['script.PlayerResourceComponent']={GetData=function()return {gold=state.gold}end}
            _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function()return false end}
            _SharedEndgameStorageLogic=setmetatable({},{__index=forbidden})
        ''', "_GameRequestBridgeExplorationLogic:RequestObserveAutoExploration(candidate,'squad',requestId)",
            "components['script.PendingJobComponent'].ProjectAutoJobForClient=function()return nil end")

    def test_observe_live_auto_rpc_uses_detached_runtime_without_simulation(self):
        self.exercise('''
            state={job={jobId='job',state='RUNNING',version=4,liveAuto=true},session={run={marker=8}}}
            components['script.PendingJobComponent']={GetData=function()calls=calls+1;return state end,
                GetAutoJobFromData=function()return state.job end,BuildSupportHandle=function()return {}end,
                CreateWorkingCopy=forbidden}
            _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function()return true end,
                SupportGetEphemeralAutoRuntime=function()return state end}
            _LiveAutoExplorationApplicationLogic.Response=function(_,entity,job,session)
                assert(entity==owner and job~=state.job and session~=state.session)
                job.version=99;session.run.marker=99;return {ok=true,code='OK',payloadJson='{}'}end
            _LiveAutoExplorationApplicationLogic.MaterializeDeferredCargo=forbidden
            _LiveAutoExplorationApplicationLogic.AdvanceRuntimeStep=forbidden
        ''', "_GameRequestBridgeExplorationLogic:RequestObserveLiveAuto(candidate,'squad','job',requestId)",
            "_PendingJobSupportLogic.SupportGetEphemeralAutoRuntime=function()return nil end")

    def test_observe_manual_claim_rpc_requires_completed_original_receipt(self):
        self.exercise('''
            state={run={runId='run',ownerProfileCode='profile',state='CLAIMED',squadId='squad',
                settlement={state='COMPLETE',settlementId='settled',cargo={gold=9}}},state='CLAIMED',version=4}
            components['script.PlayerRunStateComponent']={GetData=function()calls=calls+1;return state end,
                BuildClientRun=function(_,run)return run end,CreateWorkingCopy=forbidden}
            components['script.PlayerResourceComponent']={GetData=function()return {gold=50}end}
            components['script.PlayerDBManagerComponent']={BuildClientSnapshotJson=function()return '{"loaded":true}'end}
        ''', "_GameRequestBridgeExplorationLogic:RequestObserveManualClaim(candidate,'run',requestId)",
            "state.run.settlement.state='PENDING'")

    def test_observe_league_entry_rpc_requires_same_current_runtime_and_identity(self):
        self.exercise('''
            state={hasSeason=true,dataVersion=4,season={},pendingMatch={active=true,clientActionId='original',
                squadId='squad',dungeonId='dungeon',progressMode='MANUAL'}}
            local runtime={state='ACTIVE',run={runId='run',startActionId='original-run',squadId='squad',dungeonId='dungeon'}}
            local domains={league={GetData=function()calls=calls+1;return state end},squads={GetData=function()return {}end},
                runState={GetData=function()return runtime end,GetAuthoritativeRunData=function()return runtime end,
                    BuildClientRun=function(_,run)return run end}}
            _LeagueApplicationSupportLogic={ResolveDomains=function()return domains end,ResolveProfile=function()return {}end,
                ResolveProgressMode=function(_,pending)return pending.progressMode end}
            _LeagueProjectionSupportLogic={BuildLeagueView=function()return {dungeonGrade=''}end,
                BuildCandidateList=function()return {}end,BuildRivalRosters=function()return {}end,
                BuildDispatchPresetView=function()return {}end,BuildRewardTableView=function()return {}end}
            bridge._T.leagueEntryContext={actionId='original',autoProgress=false}
        ''', "_GameRequestBridgeLeagueLogic:RequestObserveLeagueEntry(candidate,'original',requestId)",
            "bridge._T.leagueEntryContext=nil")

    def test_observe_season_rpc_reads_fresh_shared_state_without_creating_or_advancing_it(self):
        self.exercise('''
            state={seasonId='season'};components['script.PlayerCoreDataComponent']={GetData=function()return {publicOwnerId='public'}end}
            _ChampionsLeagueLogic={BuildWeek=function()return {weekId='season'}end,
                BuildClientView=function(_,value,token)assert(value==state and token=='public');return {seasonId=value.seasonId}end,
                BuildOwnerMatchView=function()return {}end,ResolveOwnerChampionshipJob=function()return nil end,
                GetFairnessRules=function()return {}end}
            _SharedEndgameStorageLogic={LoadSeasonRecord=function(_,id)assert(id=='season');calls=calls+1;return {ok=true,season=state}end}
            _EndgameApplicationSupportLogic={SupportListAvailableCharacters=function()return {}end}
        ''', "_GameRequestBridgeSeasonLogic:RequestObserveSeason(candidate,'season',requestId)",
            "_SharedEndgameStorageLogic.LoadSeasonRecord=function()calls=calls+1;return {ok=false,code='1000006'}end")


if __name__ == '__main__':
    unittest.main(verbosity=2)
