"""Authored manual dispatch/UoW/runtime continuation; domain generation and native IO are ports."""
import sys, unittest, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import request_exception_recovery_regression as request_ports
import ephemeral_exploration_stage3_regression as ephemeral_ports
import mlua_test_harness as harness_source


class ManualRuntimeRecoveryTests(unittest.TestCase):
    def setUp(self):
        request_ports.RequestExceptionRecoveryRegression.setUp(self)
        self._entity_serial=0
        run=ephemeral_ports.EphemeralExplorationStage3Regression._run_state(self)
        full=ephemeral_ports.EphemeralExplorationStage3Regression._manual_full_data(self)
        self.h.load_class('ManualRuntimeRecoveryLogic')
        self.h.load_class('PendingJobSupportLogic',{'SupportCaptureEquipmentReservation'})
        self.h.load_class('ManualExplorationApplicationLogic',{'StartRun'})
        self.h.load_class('PersistenceUnitOfWorkLogic')
        self.h.load_class('GameRequestBridgeComponent',{'PublishRecoveredRuntimeResult','PublishObservedCandidate','FindObservedResult','FinalizeObservedResult'})
        self.h.load_class('GameRequestBridgeComponent',{'ObserveResultUntilKnown'})
        self.lua.globals().run=run;self.lua.globals().full=full
        self.lua.execute('''
            run.Entity=owner;owner.Id='manual-runtime-owner'
            run:EnsureEphemeralRuntimeState()
            full.ownerProfileCode=owner.PlayerComponent.ProfileCode;full.run.ownerProfileCode=owner.PlayerComponent.ProfileCode
            run:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,version=3,state='NONE',run={runId='',state='NONE'}}))
            chars={_T={},PayloadJson='{"schemaVersion":2,"runLockId":""}',RestorePayload=function(self,raw)self.PayloadJson=raw end,
                ReconcileRunLocks=function()return {ok=true,changed=false}end,
                -- Saved market continuation discovery (3009d3ee0) reads clean hydrated aggregates.
                GetData=function(self)return _HttpService:JSONDecode(self.PayloadJson)end}
            resources.PayloadJson='{"energy":100,"gold":1000,"wallet":{}}'
            resources._T={};inventory._T={}
            inventory.GetData=function()return {items={},equippedByCharacter={}}end
            core={GetOrCreatePublicOwnerId=function()return 'public-owner' end}
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PlayerRunStateComponent'then return run end
                if name=='script.CharacterDataComponent'then return chars end
                if name=='script.PlayerCoreDataComponent'then return core end
                if name=='script.SquadDataComponent' then return {}end
                if name=='script.PendingJobComponent'then return {GetData=function()return {}end}end
                if name=='script.GameRequestBridgeComponent'then return bridge end
                return resolve(self,name)
            end
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun';_PersistenceDomainRegistryLogic.CharactersKey='Characters'
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'ActiveRun','Characters','Resources','League'}end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                local names={ActiveRun='PlayerRunStateComponent',Characters='CharacterDataComponent',Resources='PlayerResourceComponent',League='PlayerLeagueComponent'}
                return names[key] and {componentType='script.'..names[key],warnBytes=100000,maxBytes=200000}or nil
            end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                local values={};for _,key in ipairs(keys)do values[key]=entity:GetComponent(_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType).PayloadJson end
                return {ok=true,values=values}
            end
            _ResilienceRequestDomainPolicyLogic={DomainsForOperation=function()return {known=true,reads={'ActiveRun'},writes={}}end}
            coordinator:Initialize();manager.IsLoading=false
            manager.BlockUnsafeSaves=function()error('no account failure for a RAM publication')end
            local before={ActiveRun=run.PayloadJson,Characters=chars.PayloadJson,Resources=resources.PayloadJson,League=league.PayloadJson}
            coordinator._T.accountLayout={bundles={},confirmed=copy(before),physicalConfirmed=copy(before)}
            _HeadlessCombatLogic={IsReady=true}
            _LeagueApplicationSupportLogic={PreserveClaimedRunBeforeDispatch=function()return {ok=true}end}
            _SharedEndgameStorageLogic={QueryDungeonSnapshots=function()return {ok=true,code='OK',snapshots={}}end,
                PublishSnapshot=function()publications=publications+1;return {ok=true}end}
            _ExplorationResultCodecLogic={Result=function(_,r)return r end,Failure=function(_,code,key,version)return {ok=false,code=code,version=version}end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)return key=='MANUAL_RUN_SQUAD_MEMBER_COUNT'and 3 or 1 end}
            _SquadRuleCatalogLogic={GetLeagueSquadId=function()return 'squad-league' end}
            _DungeonCatalogLogic={GetDungeon=function()return {recommendedPower=1}end}
            run.PreflightStartRun=function()return {ok=true}end
            starts=0;publications=0;isLeague=false;operation='RequestStartRun';action='dispatch';basePublish=run.PublishEphemeralRuntime
            run.StartRun=function(self,request)
                starts=starts+1
                full.run.startActionId=request.clientActionId
                full.run.squadId=request.squadId
                full.run.entryChargeOperationId='manual-charge:'..request.clientActionId
                self:RestorePayload(_HttpService:JSONEncode(full))
                resources.PayloadJson='{"energy":90,"gold":1000,"wallet":{}}'
                chars.PayloadJson='{"schemaVersion":2,"runLockId":"run-1"}'
                return {ok=true,code='OK',mutated=true,run=copy(full.run),version=full.version}
            end
            local ports=_PersistenceResiliencePortLogic.ResilienceRecoveryPort
            ports.identity=function()return {requestId=action,requestOperation=operation}end
            ports.business=function(entity,family)assert(family=='MANUAL_RUNTIME');return _ManualRuntimeRecoveryLogic:Finalize(entity)end
            notices={};proofs={}
            bridge=setmetatable({Entity=owner,_T={}}, {__index=_GameRequestBridgeComponent})
            bridge.ReceiveObservedResult=function(_,q,op,id,known,ok) table.insert(proofs,{q=q,op=op,id=id,known=known,ok=ok})end
            ports.notify=function(entity,kind,detail)
                table.insert(notices,{kind=kind,detail=detail})
                if kind=='BUSINESS' then bridge:PublishRecoveredRuntimeResult(detail.requestId,detail.requestOperation)end
            end
            function start()
                return coordinator:RunAccountOperation(operation,false,function()
                    return _ManualExplorationApplicationLogic:StartRun(owner,3,isLeague and action..'-run' or action,
                        isLeague and 'LEAGUE' or 'STANDARD','DUN_LOW_FOREST',isLeague and 'squad-league' or 'squad-1')
                end)
            end
            function recover()coordinator:OnUpdate(1);fire()end
            function assert_once()
                assert(starts==1 and resources:GetData().energy==90 and chars.PayloadJson:find('run-1',1,true))
                assert(run:GetEphemeralRuntimeData('run-1').run.manual.rngState==777)
                assert(writes==0 and reads==nil and manager.RequestReady and not manager.UnsafeSession)
            end
        ''')

    def test_normal_deferred_dispatch_adds_no_read_write_or_recovery(self):
        self.lua.execute("assert(start().ok);assert_once();assert(run._T.manualRuntimeRecovery==nil and next(coordinator._T.pendingBusinessContinuations)==nil)")

    def test_uncommitted_runtime_cannot_enter_background_business_queue(self):
        self.lua.execute('''
            coordinator:QueueBusinessContinuation({kind='RUNTIME',committed=false,reason='MANUAL_DISPATCH_RUNTIME',requestId='bad'})
            coordinator:QueueBusinessContinuation({kind='RUNTIME',committed=true,reason='OTHER_RUNTIME',requestId='bad'})
            coordinator:OnUpdate(1)
            assert(next(coordinator._T.pendingBusinessContinuations)==nil and scheduled==nil and writes==0 and reads==nil)
        ''')

    def test_persisted_header_matches_actual_a23_builder_after_recovery(self):
        old=subprocess.check_output(['git','show','a23a64a6:RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua'],cwd=ROOT).decode('utf-8-sig')
        _,params,body=next(row for row in harness_source.method_bodies(old) if row[0]=='BuildEphemeralHeader')
        names=[part.strip().split()[-1] for part in params.split(',') if part.strip()]
        body=harness_source.lower_continue(harness_source.lower_compound_assignments(body))
        self.lua.globals().released_header=self.lua.eval('function(self,'+','.join(names)+')\n'+body+'\nend')
        self.lua.execute('''
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            run.PublishEphemeralRuntime=basePublish;recover();assert_once()
            local runtime=run:GetEphemeralRuntimeData('run-1')
            local old=released_header(run,runtime,'MANUAL','MANUAL','',1)
            local current=_HttpService:JSONDecode(run.PayloadJson)
            local function equal(a,b)
                if type(a)~=type(b) then return false end
                if type(a)~='table' then return a==b end
                for k,v in pairs(a)do if not equal(v,b[k])then return false end end
                for k,_ in pairs(b)do if a[k]==nil then return false end end
                return true
            end
            assert(equal(old,current));assert(#_HttpService:JSONEncode(old)==#run.PayloadJson)
            local decoded=_HttpService:JSONDecode(_HttpService:JSONEncode(old))
            assert(decoded.run.startActionId==action and decoded.run.entryChargeOperationId=='manual-charge:'..action)
        ''')

    def test_failed_publish_resumes_original_runtime_without_second_charge(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function()return false end
            local result=start();assert(not result.ok and result.code=='PERSISTENCE_RECOVERING')
            local draft=run._T.ephemeralDrafts['run-1']
            run.PublishEphemeralRuntime=basePublish;recover();assert_once()
            assert(run._T.ephemeralRuns['run-1']==draft and run._T.manualRuntimeRecovery.done)
            assert(coordinator._T.pendingBusinessContinuations.MANUAL_RUNTIME==nil)
            assert(bridge:FindObservedResult('StartRun',action).known)
        ''')

    def test_exception_after_publish_finishes_without_replacing_progress(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function(self,id,token)basePublish(self,id,token);error('return lost')end
            assert(not start().ok)
            run:GetEphemeralRuntimeData('run-1').run.manual.rngState=779
            run.PublishEphemeralRuntime=function()error('already published must not publish again')end
            recover();assert(run._T.manualRuntimeRecovery.done and starts==1 and resources:GetData().energy==90)
            assert(run:GetEphemeralRuntimeData('run-1').run.manual.rngState==779 and writes==0 and reads==nil)
        ''')

    def test_partial_reference_move_is_completed_once(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function(self,id,token)self._T.ephemeralRuns[id]=self._T.ephemeralDrafts[id];error('move interrupted')end
            assert(not start().ok);recover();assert_once()
            assert(run._T.ephemeralDrafts['run-1']==nil and run._T.manualRuntimeRecovery.done)
        ''')

    def test_replaced_header_stops_attempts_without_recreating_run(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            run.PayloadJson='{"state":"OTHER"}';run.PublishEphemeralRuntime=basePublish;recover()
            assert(coordinator._T.pendingBusinessContinuations.MANUAL_RUNTIME.requiresRepair)
            assert(run._T.ephemeralRuns['run-1']==nil and starts==1 and writes==0 and reads==nil)
        ''')

    def test_off_preserves_draft_and_on_resumes_without_new_ids(self):
        self.lua.execute('''
            local flags={RESILIENCE_ROLLFORWARD_ENABLED=false,RESILIENCE_RECHECK_ENABLED=false}
            _ResiliencePolicyLogic.IsEnabled=function(_,key)return flags[key]~=false end
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            coordinator:OnUpdate(1);assert(scheduled==nil)
            local record=run._T.manualRuntimeRecovery
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;flags.RESILIENCE_RECHECK_ENABLED=true
            run.PublishEphemeralRuntime=basePublish;recover();assert_once()
            assert(record==run._T.manualRuntimeRecovery and record.done)
        ''')

    def test_leave_cannot_publish_or_notify_the_old_runtime(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            coordinator:OnUpdate(1);coordinator.Closing=true;fire()
            assert(run._T.ephemeralRuns['run-1']==nil and #notices==0 and writes==0 and reads==nil)
        ''')

    def test_completion_proof_requires_done_exact_origin_and_preserves_another_staged_reply(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            bridge:PublishRecoveredRuntimeResult(action,operation)
            assert(not bridge:FindObservedResult('StartRun',action).known)
            local staged={operation='Other',requestId='other'};bridge._T.observedResultCandidate=staged
            run.PublishEphemeralRuntime=basePublish;recover()
            assert(bridge._T.observedResultCandidate==staged)
            bridge:PublishRecoveredRuntimeResult('unrelated',operation)
            assert(not bridge:FindObservedResult('StartRun','unrelated').known)
            assert(bridge:FindObservedResult('StartRun',action).ok)
        ''')

    def test_waiting_metadata_receives_recovery_success_once(self):
        self.lua.execute('''
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            bridge:ObserveResultUntilKnown('StartRun',action,'observer')
            run.PublishEphemeralRuntime=basePublish;recover()
            assert(#proofs==1 and proofs[1].id==action and proofs[1].q=='observer' and proofs[1].known and proofs[1].ok)
            bridge:PublishRecoveredRuntimeResult(action,operation)
            assert(#proofs==1 and writes==0 and reads==nil)
        ''')

    def test_league_runtime_completion_preserves_ticket_and_marks_exact_entry_without_native_io(self):
        self.lua.execute('''
            isLeague=true;operation='RequestStartLeagueMatch'
            local data=league:GetData();data.pendingMatch={active=true,clientActionId=action,squadId='squad-league',started=false}
            data.ticket={balance=3,maximum=10};league:Hydrate(_HttpService:JSONEncode(data))
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            run.PublishEphemeralRuntime=basePublish;recover();assert_once()
            assert(league:GetData().pendingMatch.started and league:GetData().ticket.balance==3)
            -- The league start RPC was removed (2026-10-23); a legacy run only marks its entry, no league reply.
            assert(not bridge:FindObservedResult('StartLeagueMatch',action).known)
            assert(not bridge:FindObservedResult('StartRun',action).known)
        ''')

    def test_league_store_exception_keeps_cached_entry_unmodified_until_retry(self):
        self.lua.execute('''
            isLeague=true;operation='RequestStartLeagueMatch'
            local data=league:GetData();data.pendingMatch={active=true,clientActionId=action,squadId='squad-league',started=false}
            league:Hydrate(_HttpService:JSONEncode(data))
            run.PublishEphemeralRuntime=function()return false end;assert(not start().ok)
            run.PublishEphemeralRuntime=basePublish
            local original=league.Store;league.Store=function()error('before payload publish')end
            recover();assert(league:GetData().pendingMatch.started==false and not run._T.manualRuntimeRecovery.done)
            league.Store=original;fire();assert_once()
            assert(league:GetData().pendingMatch.started and run._T.manualRuntimeRecovery.done)
        ''')


if __name__=='__main__':unittest.main()
