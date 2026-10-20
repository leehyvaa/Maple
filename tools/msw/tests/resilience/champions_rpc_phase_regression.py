"""Champions RPC/queue/serializer to real shared CAS, with explicit roster/combat/native ports.

Personal reward computation and roster construction use the existing tournament fixture.
This verifies these input shapes, not all reward or initial-counter uncertainty branches.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/resilience'))
import champions_shared_write_recovery_regression as shared


class ChampionsRpcPhases(unittest.TestCase):
    COMMANDS = {
        'REGISTER': ('RegisterSeason', 'RequestRegisterChampionsRoster', 'register-one',
            "_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A','synthetic-roster','register-one')"),
        'JOIN': ('JoinChampionsQueue', 'RequestJoinChampionsQueue', 'join-one',
            "_GameRequestBridgeSeasonLogic:RequestJoinChampionsQueue(bridge,'join-one')"),
        'SUBMIT': ('SubmitChampionsRound', 'RequestSubmitChampionsRound', 'submit-one',
            "_GameRequestBridgeSeasonLogic:RequestSubmitChampionsRound(bridge,plan,'submit-one')"),
        'LEAVE': ('LeaveChampionsQueue', 'RequestLeaveChampionsQueue', 'leave-one',
            "_GameRequestBridgeSeasonLogic:RequestLeaveChampionsQueue(bridge,'TRACK_A','PRELIMINARY','leave-one')"),
    }

    def setUp(self):
        shared.ChampionsSharedWriteRecoveryTests.setUp(self)
        self.h.classes.pop('RequestPayloadCodecLogic', None)
        self.h.load_class('RequestPayloadCodecLogic')
        for name, methods in (
            ('GameRequestBridgeSeasonLogic', None),
            ('GameRequestBridgeSupportLogic', {'IsCallerBridge', 'IsRequestEnvelope', 'AuthorizeMutation',
                'DispatchJsonMutation', 'RunRequest', 'RunRequestWithLoadId', 'RunQueuedRequest',
                'AdmitRequest', 'ConsumeRequestToken', 'RejectQueuedOperator', 'ReplyOperatorUnconfirmed', 'GetOperationsPolicy'}),
            ('PlayerSaveCoordinatorComponent', {'RunAccountOperation', 'CaptureRequestState', 'RestoreFailedRequest',
                'GetBlockedDomains', 'NoteRequestException', 'RecordRequestCompletion'}),
            ('GameRequestBridgeComponent', {'SendLegacyResult', 'SendTrackedResult', 'StageObservedResult',
                'FinalizeObservedResult', 'PublishObservedCandidate', 'PruneObservedResults', 'FindObservedResult'}),
            ('PersistenceCompositionLogic', {'InstallResilienceRecoveryPorts'}),
        ):
            self.h.load_class(name, methods)
        self.lua.execute('''
            owner.PlayerComponent={UserId='caller',ProfileCode='profile'}
            owner.Id='champions-owner'
            local resolve=owner.GetComponent
            manager={_T={},RequestReady=true,LoadSucceeded=true,LoadComplete=true}
            independent={PayloadJson='{"earlierDirty":17}',RestorePayload=function(self,raw)self.PayloadJson=raw end}
            save.Entity=owner;save.OperationInProgress=false;save.WriteInProgress=false
            save.DomainGenerations={Evidence=7};save.SavedDomainGenerations={Evidence=3}
            save.GetStorageKeys=function()return {'Evidence'}end
            setmetatable(save,{__index=_PlayerSaveCoordinatorComponent})
            bridge={Entity=owner,_T={},ValidateCaller=function(_,user,id,requiresId)
                assert(user=='caller' and requiresId==true);return authCode or 'OK' end}
            setmetatable(bridge,{__index=_GameRequestBridgeComponent})
            owner.GetComponent=function(self,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                if name=='script.GameRequestBridgeComponent' then return bridge end
                if name=='script.CEvidenceComponent' then return independent end
                return resolve(self,name)
            end
            _UserService.GetUserEntityByUserId=function(_,id)return id=='caller' and owner or nil end
            kicks=0;_UserService.KickUser=function()kicks=kicks+1 end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)assert(key=='Evidence');return {componentType='script.CEvidenceComponent'}end
            _PersistenceDomainRegistryLogic.IsOperationUnavailable=function()return false end
            _PersistenceRuntimePolicyCatalogLogic={GetRequestRateLimitSpec=function()return {maxCalls=100,refillPerSecond=100}end,
                GetInteger=function()return 100 end,GetClientLoadPollPolicy=function()return {}end}
            _OperationsPolicyCatalogLogic={GetRules=function()return {REQUEST_QUEUE_MAX=16}end}
            _OperationalRequestApplicationLogic={IsRequestAllowed=function()return true end}
            _OperatorRestrictionLogic={Check=function()return 'OK' end}
            reports={};captures=0;blockedCalls=0;results={};completed={};responseFault=nil;responseDelay=nil
            _ResilienceReportLogic={Record=function(_,entity,event)assert(entity==owner);table.insert(reports,event)end,
                RecordCounter=function()end,ObserveResponse=function()end}
            manager.CapturePersistenceFailure=function()captures=captures+1 end
            manager.BlockUnsafeSaves=function()blockedCalls=blockedCalls+1 end
            bridge.EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end
            bridge.FinalizeObservedResult=function(self,value)
                table.insert(completed,value);_GameRequestBridgeComponent.FinalizeObservedResult(self,value)end
            bridge.BuildSnapshotDomainStamp=function()return ''end
            bridge.ReceiveVersionedResult=function(_,operation,ok,code,message,raw,version,id,stamp,user)
                assert(user=='caller')
                if responseFault=='THROW' then error('synthetic response failure') end
                if responseDelay~=nil then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+responseDelay end
                if responseFault=='DROP' then return end
                table.insert(results,{operation=operation,ok=ok,code=code,raw=raw,id=id})
            end
            _GameRequestBridgeSupportLogic._T={};_GameRequestBridgeSupportLogic.OperationsPolicy=nil
            _PersistenceCompositionLogic:InstallResilienceRecoveryPorts()
            _PersistenceResiliencePortLogic.ReadRequestIdentity=function()
                return {requestId=bridge._T.authorizedRequestId or '',requestOperation=bridge._T.activeOperation or ''}
            end
            recoveryContext.operationBusy=function()return save.OperationInProgress end
            recoveryContext.writeBusy=function()return save.WriteInProgress end
            recoveryContext.runOperation=function(reason,unused,callback)return save:RunAccountOperation(reason,false,callback)end
            senderUserId='caller'
            function assertReleased()
                assert(not save.OperationInProgress and not save.WriteInProgress and bridge._T.activeOperation=='')
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
                assert(independent.PayloadJson=='{"earlierDirty":17}' and save.DomainGenerations.Evidence==7 and save.SavedDomainGenerations.Evidence==3)
                assert(manager.RequestReady and manager.LoadSucceeded and kicks==0 and blockedCalls==0)
            end
        ''')

    def invoke_registration(self):
        self.lua.execute("_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A','synthetic-roster','register-one')")

    def prepare_command(self, kind):
        if kind == 'SUBMIT':
            self.lua.execute('seedReadyMatch()')
        elif kind in ('JOIN', 'LEAVE'):
            self.lua.execute("assert(registerOne().ok);DateTime.UtcNow.Elapsed=3000")
            if kind == 'LEAVE':
                self.lua.execute("local r=app:JoinChampionsQueue(owner,'seed-join');assert(r.ok,r.code)")
        operation, rpc, request_id, command = self.COMMANDS[kind]
        self.lua.globals().operation_under_test = operation
        self.lua.globals().rpc_under_test = rpc
        self.lua.globals().id_under_test = request_id
        return command

    def install_client_observer(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
        from ui_request_ownership_regression import load_authored_handler
        for name in ('UIRequestWaitLogic', 'ChampionsRequestRecoveryLogic', 'ChampionsSeasonObservationLogic',
                     'GameRequestBridgeObservedResultLogic'):
            self.h.load_class(name)
        self.h.load_class('GameRequestBridgeSupportLogic', {'AuthorizeRead', 'DispatchJsonRead'})
        self.h.load_class('GameRequestBridgeComponent', {'ObserveResultUntilKnown'})
        load_authored_handler(self.h, 'ChampionsRequestRecoveryLogic', 'OnObserved')
        self.lua.execute('''
            client=_ChampionsRequestRecoveryLogic;clientApplied={};clientProofs={};visible=true
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end}
            client:Install({Current=function()return visible end,Season=function()return {seasonId='TEST'}end,
                Bridge=function()return bridge end,State=function()end,Render=function()end,Notice=function()end,
                ClearMutation=function()end,Failure=function()error('unexpected failure')end,
                Apply=function(op,result)table.insert(clientApplied,{op=op,result=result})end})
            local receive=bridge.ReceiveVersionedResult
            bridge.ReceiveVersionedResult=function(self,op,ok,code,message,raw,version,id,stamp,user)
                receive(self,op,ok,code,message,raw,version,id,stamp,user)
                client:Consume(op,{ok=ok,code=code,payloadJson=raw,clientActionId=id})
            end
            bridge.ReceiveObservedResult=function(_,query,op,id,known,ok,code,version,sequence,user)
                table.insert(clientProofs,{id=id,known=known,ok=ok,code=code})
                client:OnObserved({QueryId=query,Operation=op,RequestId=id,Known=known,Ok=ok,Code=code})
            end
            function tick(dt)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt;_UIRequestWaitLogic:Advance(dt);client:OnUpdate(dt)end
        ''')

    def test_postcommit_projection_exception_still_confirms_shared_intent_without_replaying_business(self):
        self.install_client_observer()
        self.lua.execute('''
            assert(client:Begin('RegisterSeason','register-one'))
            originalProjection=_ChampionsLeagueLogic.BuildClientView
            _ChampionsLeagueLogic.BuildClientView=function()error('synthetic projection failure')end
        ''')
        self.invoke_registration()
        self.lua.execute('''
            assertReleased();assert(#results==0 and #reports==1)
            bridge:PublishObservedCandidate({operation='RegisterSeason',requestId='register-one',ok=false,code='OK',version=0})
            assert(bridge:FindObservedResult('RegisterSeason','register-one').code=='CHAMPIONS_SHARED_CONFIRMED')
            _ChampionsLeagueLogic.BuildClientView=originalProjection
            tick(2);tick(2);tick(2)
            assert(#clientProofs==1 and clientProofs[1].known and clientProofs[1].code=='CHAMPIONS_SHARED_CONFIRMED')
            assert(client.Intent==nil and #clientApplied==1 and clientApplied[1].op=='ObserveSeason')
        ''')
        self.assertEqual(len(self.db.attempts), 1)

    def test_each_command_normal_has_no_confirmation_io_and_upgrades_scoped_proof_only_after_whole_return(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = (self.db.reads, len(self.db.attempts))
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(results[#results].ok,results[#results].code)
                    local proof=bridge:FindObservedResult(operation_under_test,id_under_test)
                    assert(proof.known and proof.ok and proof.code=='OK')
                    assert(save._T.championsAcknowledgedRequest==nil and save._T.championsPendingWrite==nil)
                ''')
                self.assertEqual((self.db.reads-before[0],len(self.db.attempts)-before[1]), (1,1))

    def test_each_command_rejects_foreign_and_denied_callers_before_native_access(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = (self.db.reads,len(self.db.attempts))
                self.lua.execute("senderUserId='foreign'")
                self.lua.execute(command)
                self.lua.execute("assert(#results==0);senderUserId='caller';authCode='PROFILE_NOT_LOADED'")
                self.lua.execute(command)
                self.lua.execute("assertReleased();assert(#results==1 and not results[1].ok and results[1].code=='PROFILE_NOT_LOADED')")
                self.assertEqual((self.db.reads,len(self.db.attempts)),before)

    def test_each_command_exception_before_shared_submission_preserves_stored_and_prior_dirty_values(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = dict(self.db.values)
                attempts = len(self.db.attempts)
                self.lua.execute("_ChampionsCommandRecoveryLogic.Commit=function()error('synthetic post-domain pre-submission failure')end")
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(#reports==1 and captures==1 and completed[#completed]==false)
                    assert(not bridge:FindObservedResult(operation_under_test,id_under_test).known)
                    assert(save._T.championsPendingWrite==nil and save._T.championsAcknowledgedRequest==nil)
                ''')
                # SUBMIT may have already archived a resolved round before this injected manifest fault.
                # That immutable archive is not a shared command completion or permission to re-simulate.
                for key,value in before.items():
                    self.assertEqual(self.db.values[key],value)
                self.assertEqual(len(self.db.attempts),attempts)

    def test_ack_proof_is_bound_to_command_kind_rpc_original_id_and_native_owner(self):
        self.lua.execute('''
            _ChampionsCommandRecoveryLogic:RetainAcknowledgedRequest(owner,{kind='REGISTER',requestOperation='RequestJoinChampionsQueue',requestId='register-one'})
            assert(save._T.championsAcknowledgedRequest==nil)
            assert(not bridge:FindObservedResult('JoinChampionsQueue','register-one').known)
            save.Closing=true
            _ChampionsCommandRecoveryLogic:RetainAcknowledgedRequest(owner,{kind='REGISTER',requestOperation='RequestRegisterChampionsRoster',requestId='register-one'})
            assert(save._T.championsAcknowledgedRequest==nil)
            save.Closing=false
        ''')
        self.invoke_registration()
        self.lua.execute('''
            assert(bridge:FindObservedResult('RegisterSeason','register-one').known)
            assert(not bridge:FindObservedResult('JoinChampionsQueue','register-one').known)
            assert(not bridge:FindObservedResult('RegisterSeason','other').known)
            assertReleased()
        ''')

    def test_each_command_native_ack_loss_and_confirmation_error_preserve_one_original_effect(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                before = len(self.db.attempts)
                self.db.update_fault = 1000001
                self.db.apply_fault = True
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(results[#results].code=='WRITE_UNCONFIRMED')
                    assert(save._T.championsPendingWrite.requestId==id_under_test)
                    assert(save._T.championsPendingWrite.requestOperation==rpc_under_test)
                    assert(not bridge:FindObservedResult(operation_under_test,id_under_test).known)
                ''')
                self.db.confirm_fault = 1000006
                self.lua.execute('''
                    recoverOne();assert(save._T.championsPendingWrite~=nil)
                    recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)
                    assert(notifications[1].requestId==id_under_test and notifications[1].requestOperation==rpc_under_test)
                    assertReleased()
                ''')
                self.assertEqual(len(self.db.attempts)-before, 1)
                if kind == 'SUBMIT':
                    self.lua.execute('assert(simulations==1)')

    def test_each_command_response_throw_uses_scoped_proof_and_one_pure_read_without_business_replay(self):
        for kind in self.COMMANDS:
            with self.subTest(kind=kind):
                self.setUp()
                command = self.prepare_command(kind)
                self.install_client_observer()
                self.lua.execute("assert(client:Begin(operation_under_test,id_under_test));responseFault='THROW'")
                before = len(self.db.attempts)
                self.lua.execute(command)
                self.lua.execute('''
                    assertReleased();assert(completed[#completed]==false)
                    responseFault=nil;tick(2);tick(2);tick(2)
                    assert(#clientProofs==1 and clientProofs[1].known and clientProofs[1].code=='CHAMPIONS_SHARED_CONFIRMED')
                    assert(client.Intent==nil and #clientApplied==1 and clientApplied[1].op=='ObserveSeason')
                ''')
                self.assertEqual(len(self.db.attempts)-before, 1)
                if kind == 'SUBMIT':
                    self.lua.execute('assert(simulations==1)')

    def test_failed_metadata_publication_retains_exact_ack_proof_until_successful_memory_publication(self):
        self.install_client_observer()
        self.lua.execute('''
            assert(client:Begin('RegisterSeason','register-one'))
            originalPublish=bridge.PublishObservedCandidate
            bridge.PublishObservedCandidate=function()error('synthetic cache fault')end
            _ResilienceReportLogic.Record=function()error('synthetic reporter fault')end
            responseFault='THROW'
        ''')
        self.invoke_registration()
        self.lua.execute('''
            local saved=save._T.championsAcknowledgedRequest
            assert(saved~=nil and saved.requestId=='register-one')
            assert(not _ChampionsCommandRecoveryLogic:FlushAcknowledgedRequest(owner,'JoinChampionsQueue','register-one'))
            assert(not _ChampionsCommandRecoveryLogic:FlushAcknowledgedRequest(owner,'RegisterSeason','other'))
            assert(save._T.championsAcknowledgedRequest==saved)
            assert(not app:JoinChampionsQueue(owner,'new-id').ok)
            bridge.PublishObservedCandidate=originalPublish;responseFault=nil;flag=false
            tick(2);tick(2);tick(2)
            assert(save._T.championsAcknowledgedRequest==nil and client.Intent==nil and #clientApplied==1)
            assertReleased()
        ''')
        self.assertEqual(len(self.db.attempts), 1)

    def test_personal_reward_exception_does_not_turn_shared_proof_into_reward_replay(self):
        self.install_client_observer()
        self.lua.execute('''
            assert(client:Begin('RegisterSeason','register-one'))
            rewardAttempts=0
            _EndgameApplicationSupportLogic.SupportTryGrantChampionsReward=function()
                rewardAttempts=rewardAttempts+1;error('synthetic separate personal reward failure')end
        ''')
        self.invoke_registration()
        self.lua.execute('''
            tick(2);tick(2);tick(2);assertReleased()
            assert(rewardAttempts==1 and client.Intent==nil and #clientApplied==1)
            assert(clientProofs[1].code=='CHAMPIONS_SHARED_CONFIRMED' and clientApplied[1].op=='ObserveSeason')
            assert(clientApplied[1].result.personalReward==nil)
        ''')
        self.assertEqual(len(self.db.attempts), 1)

    def test_submit_rpc_archive_unknown_keeps_frozen_round_and_applies_score_once(self):
        command = self.prepare_command('SUBMIT')
        self.db.archive_fault = 1000001
        self.db.archive_applied = True
        self.lua.execute(command)
        self.lua.execute('''
            assertReleased();assert(results[#results].code=='WRITE_UNCONFIRMED' and simulations==1)
            for i=1,5 do recoverOne()end
            assert(save._T.championsPendingWrite==nil and simulations==1 and #notifications==1)
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            local match=loaded.season.matches[matchId]
            assert(match.roundIndex==2 and match.players[1].totalScore==99)
        ''')
        self.assertEqual(len(self.db.archive_attempts), 1)

    def test_registration_rpc_ingress_denial_and_normal_has_one_shared_read_and_cas(self):
        before = (self.db.reads, len(self.db.attempts))
        self.lua.execute('''
            senderUserId='foreign';_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A','synthetic-roster','register-one')
            senderUserId='caller';_GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(nil,'TRACK_A','synthetic-roster','register-one')
            _GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster({Entity=owner},'TRACK_A','synthetic-roster','register-one')
            _GameRequestBridgeSeasonLogic:RequestRegisterChampionsRoster(bridge,'TRACK_A',string.rep('x',16385),'register-one')
            assert(#results==0)
            authCode='PROFILE_NOT_LOADED'
        ''')
        self.invoke_registration()
        self.lua.execute("assert(#results==1 and not results[1].ok);authCode=nil;assertReleased()")
        self.assertEqual((self.db.reads, len(self.db.attempts)), before)
        self.invoke_registration()
        self.lua.execute("assert(results[#results].ok);assert(bridge:FindObservedResult('RegisterSeason','register-one').known);assertReleased()")
        self.assertEqual((self.db.reads-before[0], len(self.db.attempts)-before[1]), (1, 1))

    def test_registration_rpc_native_unknown_then_read_failure_recovers_same_payload_once(self):
        self.db.update_fault=1000001
        self.db.apply_fault=True
        self.invoke_registration()
        self.lua.execute("assert(not results[#results].ok and results[#results].code=='WRITE_UNCONFIRMED');assertReleased()")
        original=self.db.attempts[-1]
        self.db.confirm_fault=1000006
        self.lua.execute('recoverOne();assert(save._T.championsPendingWrite~=nil);recoverOne();assert(save._T.championsPendingWrite==nil)')
        self.assertEqual(self.db.attempts, [original])
        self.lua.execute('assert(#notifications==1);assertReleased()')

    def test_registration_rpc_prewrite_throw_preserves_prior_dirty_and_releases_queue(self):
        self.lua.execute("app.BuildSeasonRegistration=function()error('synthetic roster read failure')end")
        before=(self.db.reads,len(self.db.attempts))
        self.invoke_registration()
        self.lua.execute('assertReleased();assert(#reports==1 and captures==1 and completed[#completed]==false)')
        self.assertEqual((self.db.reads,len(self.db.attempts)),before)

    def test_registration_rpc_postcommit_response_throw_never_replays_confirmed_cas(self):
        self.lua.execute("responseFault='THROW'")
        self.invoke_registration()
        self.lua.execute("assertReleased();assert(#results==0 and #reports==1 and completed[#completed]==false);assert(save._T.championsPendingWrite==nil)")
        attempts=len(self.db.attempts)
        self.lua.execute("responseFault=nil;local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok and loaded.season.registrations.RU1~=nil)")
        self.assertEqual(len(self.db.attempts),attempts)

    def test_each_command_silent_or_late_transport_has_one_effect_without_retaining_queue(self):
        for kind in self.COMMANDS:
            for mode, seconds in [('DROP', None), (None, 3), (None, 10), (None, 30)]:
                with self.subTest(kind=kind, mode=mode, seconds=seconds):
                    self.setUp()
                    command = self.prepare_command(kind)
                    before = len(self.db.attempts)
                    self.lua.globals().responseFault=mode
                    self.lua.globals().responseDelay=seconds
                    self.lua.execute(command)
                    self.lua.execute('''
                        assertReleased();assert(completed[#completed]==true and save._T.championsPendingWrite==nil)
                        local proof=bridge:FindObservedResult(operation_under_test,id_under_test)
                        assert(proof.known and proof.ok and proof.code=='OK')
                    ''')
                    self.assertEqual(len(self.db.attempts)-before,1)
                    self.assertEqual(len(self.lua.globals().results),0 if mode=='DROP' else 1)
                    if seconds is not None:
                        self.assertEqual(self.lua.globals()._UtilLogic.ElapsedSeconds,seconds)


if __name__ == '__main__':
    unittest.main(verbosity=2)
