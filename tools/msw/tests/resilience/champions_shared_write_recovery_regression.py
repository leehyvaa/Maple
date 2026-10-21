"""Authored Champions CAS recovery; native byte ports and deterministic combat are explicit fixtures."""
import sys,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/league'))
from champions_cross_instance_regression import NativeStorage,world
from mlua_test_harness import method_bodies,lower_continue,lower_compound_assignments


class FaultStorage(NativeStorage):
    def __init__(self):
        super().__init__();self.update_fault=0;self.apply_fault=False;self.confirm_fault=0
        self.attempts=[];self.reads=0;self.archive_fault=0;self.archive_applied=False;self.archive_attempts=[];self.before_get=None

    def attach(self,h):
        super().attach(h)
        native=h.lua.globals()._DataStorageService.GetGlobalDataStorage
        def bind(_,name):
            store=native(_,name);update=store.UpdateAndWait;get=store.GetAndWait;transact=store.TransactSetAndWait
            def update_once(s,key,expected,raw):
                self.attempts.append((key,expected,raw))
                code,self.update_fault=self.update_fault,0
                if code:
                    if self.apply_fault:update(s,key,expected,raw)
                    return code,None
                return update(s,key,expected,raw)
            def get_once(s,key):
                self.reads+=1
                if self.before_get:
                    callback,self.before_get=self.before_get,None;callback()
                code,self.confirm_fault=self.confirm_fault,0
                if code:return code,None
                return get(s,key)
            def archive_once(s,values):
                self.archive_attempts.append(dict(values.items()))
                code,self.archive_fault=self.archive_fault,0
                if code:
                    if self.archive_applied:transact(s,values)
                    return code,h.lua.table()
                return transact(s,values)
            store.UpdateAndWait=update_once;store.GetAndWait=get_once;store.TransactSetAndWait=archive_once;return store
        h.lua.globals()._DataStorageService.GetGlobalDataStorage=bind


class ChampionsSharedWriteRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.db=FaultStorage();self.h=world(self.db,1);self.lua=self.h.lua
        for name in ('PersistenceRecoverySupportLogic','PersistenceResiliencePortLogic'):
            self.h.load_class(name)
        self.lua.execute('''
            flag=true;notifications={};identity={requestId='register-one',requestOperation='RequestRegisterChampionsRoster'}
            _ResiliencePolicyLogic={IsEnabled=function()return flag end}
            _PersistenceResiliencePortLogic.ReadRequestIdentity=function()return identity end
            _PersistenceResiliencePortLogic.RunBusinessContinuation=function(_,entity,family)
                assert(entity==owner and family=='CHAMPIONS_SEASON');return _ChampionsCommandRecoveryLogic:Finalize(entity)end
            _PersistenceResiliencePortLogic.NotifyRecovery=function(_,entity,kind,detail)
                assert(entity==owner and kind=='BUSINESS');table.insert(notifications,detail)end
            _ResilienceReportLogic={Record=function()end}
            recoveryContext={owner=owner,memory=save._T,closing=function()return save.Closing end,
                operationBusy=function()return false end,writeBusy=function()return false end,
                canWrite=function(keys)assert(#keys==0);return true end,
                runOperation=function(reason,unused,callback)assert(reason=='CHAMPIONS_SHARED_WRITE');return callback()end}
            save.QueueBusinessContinuation=function(_,write)_PersistenceRecoverySupportLogic:QueueBusinessContinuation(recoveryContext,write)end
            _EndgameApplicationLogic.BuildSeasonRegistration=function()return {ok=true,ownerToken=actorId,registration=registration(actorId)}end
            app=_EndgameApplicationLogic
            assert(app:LoadAndAdvanceSeason('TEST',1000,true).ok)
            function registerOne()return app:RegisterSeason(owner,'TRACK_A','synthetic-roster','register-one')end
            function recoverOne()_PersistenceRecoverySupportLogic:ResumeBusinessContinuation(recoveryContext,'CHAMPIONS_SEASON')end
            function seedReadyMatch()
                local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');local season=loaded.season
                season.leagueStates.TRACK_A.state='PRELIMINARY'
                local players={}
                for i=1,6 do
                    local id='U'..i;season.registrations['R'..id]=registration(id)
                    players[i]={ownerToken=id,registrationId='R'..id,isFill=false,totalScore=0}
                end
                local match=_ChampionsMatchDomainLogic:CreateMatch(season,'TRACK_A','PRELIMINARY',players,3000)
                for i=2,6 do
                    local id='U'..i
                    match.plans[id]={memberIds={id..'C1',id..'C2',id..'C3'},strategyId='BOSS',huntToken='',avoidToken='',
                        strategyPlan={schemaVersion=1,strategyId='BOSS',huntTokens={},avoidTokens={},cooperateTokens={}},submittedAtUtcMs=3000}
                end
                assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',loaded.token,season).ok)
                DateTime.UtcNow.Elapsed=3000;matchId=match.matchId;plan=submitPlan(match)
                identity={requestId='submit-one',requestOperation='RequestSubmitChampionsRound'}
                simulations=0;local simulate=_ChampionsSimulationDomainLogic.SimulateSharedChampionshipRound
                _ChampionsSimulationDomainLogic.SimulateSharedChampionshipRound=function(...)
                    simulations=simulations+1;return simulate(...)end
            end
        ''')

    def test_normal_registration_has_no_extra_confirmation_read_or_pending_queue(self):
        reads=self.db.reads
        self.lua.execute("assert(registerOne().ok);assert(save._T.championsPendingWrite==nil and save._T.pendingBusinessContinuations==nil)")
        self.assertEqual(self.db.reads-reads,1)
        self.assertEqual(len(self.db.attempts),1)

    def test_ack_loss_then_read_1000006_keeps_original_bytes_and_completes_once(self):
        self.db.update_fault=1000001;self.db.apply_fault=True
        self.lua.execute("local r=registerOne();assert(not r.ok and r.code=='WRITE_UNCONFIRMED');assert(#notifications==0)")
        original=self.db.attempts[-1]
        self.db.confirm_fault=1000006
        self.lua.execute("recoverOne();assert(save._T.championsPendingWrite~=nil and #notifications==0)")
        self.lua.execute("recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1);recoverOne();assert(#notifications==1)")
        self.assertEqual(self.db.attempts,[original])

    def test_uncommitted_cas_replays_same_expected_token_and_payload_even_after_ambiguous_code(self):
        self.db.update_fault=1000004
        self.lua.execute("assert(not registerOne().ok); frozen=save._T.championsPendingWrite.write.raw")
        self.lua.execute("recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)")
        self.assertEqual(len(self.db.attempts),2)
        self.assertEqual(self.db.attempts[0],self.db.attempts[1])

    def test_late_cas_commit_wins_before_replay_without_second_effect_or_overwrite(self):
        self.db.update_fault=1000001
        self.lua.execute("assert(not registerOne().ok)")
        write=self.lua.globals().save._T.championsPendingWrite.write
        self.db.before_update=lambda:self.db.values.__setitem__((write.storageName,write.key),write.raw)
        self.lua.execute("recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)")
        self.assertEqual(len(self.db.attempts),2)
        self.assertEqual(self.db.attempts[0],self.db.attempts[1])
        self.assertEqual(sum(x[0]=='cas' for x in self.db.writes),0)

    def test_actual_credit_observer_counts_committed_manifest_recovery_as_one_get_zero_set(self):
        self.h.load_class('DiagnosticLogLogic')
        self.lua.execute("_DiagnosticLogLogic.GetPolicy=function()return {DIAGNOSTIC_STORAGE_BUCKET_LIMIT=256}end")
        self.db.update_fault=1000001;self.db.apply_fault=True
        self.lua.execute('''
            assert(not registerOne().ok)
            _DiagnosticLogLogic:ConfigureStorageMetrics(true)
            recoverOne()
            local totals={Get=0,Set=0}
            for _,bucket in ipairs(_DiagnosticLogLogic:StorageMetricsSnapshot().buckets)do
                if totals[bucket.group]~=nil then totals[bucket.group]=totals[bucket.group]+bucket.attemptedModelCredits end
            end
            assert(totals.Get==1 and totals.Set==0)
            measured=_HttpService:JSONEncode(totals)
        ''')
        print('CHAMPIONS_CONFIRMED_RECOVERY_HOST_CREDIT',self.lua.globals().measured)

    def test_second_mutation_and_off_never_replay_or_replace_pending_intent(self):
        self.db.update_fault=1000005
        self.lua.execute("assert(not registerOne().ok);record=save._T.championsPendingWrite;assert(not app:JoinChampionsQueue(owner,'new-id').ok);assert(record==save._T.championsPendingWrite)")
        self.lua.execute("flag=false;recoverOne();assert(record==save._T.championsPendingWrite)")
        self.assertEqual(len(self.db.attempts),1)
        self.lua.execute("flag=true;recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)")

    def test_owner_leave_preserves_durable_effect_without_a_late_ui_proof(self):
        self.db.update_fault=1000001;self.db.apply_fault=True
        self.lua.execute("assert(not registerOne().ok);save.Closing=true;recoverOne();assert(#notifications==0)")
        self.assertEqual(len(self.db.attempts),1)
        second=world(self.db,2)
        second.lua.execute("local r=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(r.ok and r.season.registrations.RU1~=nil)")

    def test_leave_during_confirmation_read_does_not_start_another_write_or_emit_proof(self):
        self.db.update_fault=1000001
        self.lua.execute("assert(not registerOne().ok)")
        self.db.before_get=lambda:self.lua.execute('save.Closing=true')
        self.lua.execute("recoverOne();assert(#notifications==0 and save._T.championsPendingWrite~=nil)")
        self.assertEqual(len(self.db.attempts),1)

    def test_peer_advanced_manifest_confirms_exact_registration_without_overwriting_peer(self):
        self.db.update_fault=1000001;self.db.apply_fault=True
        self.lua.execute("assert(not registerOne().ok)")
        peer=world(self.db,2)
        peer.lua.execute("assert(_EndgameApplicationLogic:PersistSeasonRegistration('TEST',registration(actorId),'peer',1000).ok)")
        count=len(self.db.attempts)
        self.lua.execute("recoverOne();assert(save._T.championsPendingWrite==nil and #notifications==1)")
        self.assertEqual(len(self.db.attempts),count)
        peer.lua.execute("local r=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(r.ok and r.season.registrations.RU1 and r.season.registrations.RU2)")

    def test_corrupt_peer_manifest_stops_data_retries_without_overwriting_original_bytes(self):
        self.db.update_fault=1000001
        self.lua.execute("assert(not registerOne().ok)")
        write=self.lua.globals().save._T.championsPendingWrite.write
        self.db.values[write.storageName,write.key]='broken-original'
        self.lua.execute("recoverOne();assert(save._T.pendingBusinessContinuations.CHAMPIONS_SEASON.requiresRepair and #notifications==0)")
        reads=self.db.reads
        self.lua.execute('recoverOne()')
        self.assertEqual(self.db.reads,reads)
        self.assertEqual(self.db.values[write.storageName,write.key],'broken-original')
        self.assertEqual(len(self.db.attempts),1)

    def test_parts_failure_keeps_exact_guid_keys_and_recovers_before_publishing_manifest(self):
        self.db.fail_parts=True
        self.lua.execute("assert(not registerOne().ok);record=save._T.championsPendingWrite;frozen=record.write.raw;assert(record.write.phase=='PARTS')")
        self.assertEqual(len(self.db.attempts),0)
        self.db.fail_parts=False
        self.lua.execute("recoverOne();assert(record.write.phase=='MANIFEST' and record.write.raw==frozen and #notifications==0);recoverOne();assert(#notifications==1 and save._T.championsPendingWrite==nil)")
        self.assertEqual(len(self.db.attempts),1)

    def test_initial_manifest_ack_loss_returns_without_confirmation_and_later_reads_same_bytes(self):
        self.db.set_error=1000001;self.db.commit_on_error=True
        self.lua.execute("fresh=_ChampionsFrozenWriteStorageLogic:Prepare('FIRST','',_ChampionsLeagueLogic:CreateSeasonState('FIRST'))")
        before=self.db.reads
        self.lua.execute("local r=_ChampionsFrozenWriteStorageLogic:Submit(fresh);assert(not r.ok and fresh.initializerTicket==1)")
        self.assertEqual(self.db.reads-before,1)
        self.lua.execute("assert(_ChampionsFrozenWriteStorageLogic:Recover(fresh).ok)")
        self.assertEqual(self.db.reads-before,2)
        self.assertEqual(sum(x[0]=='set' and x[2]=='season:FIRST' for x in self.db.writes),1)

    def test_proven_initial_quota_rejection_retains_one_ticket_and_same_raw_while_peer_is_blocked(self):
        self.db.set_error=1000005
        self.lua.execute("fresh=_ChampionsFrozenWriteStorageLogic:Prepare('FIRST','',_ChampionsLeagueLogic:CreateSeasonState('FIRST'));assert(not _ChampionsFrozenWriteStorageLogic:Submit(fresh).ok)")
        peer=world(self.db,2)
        peer.lua.execute("local r=_SharedEndgameStorageLogic:CompareAndSwapSeason('FIRST','',_ChampionsLeagueLogic:CreateSeasonState('FIRST'));assert(not r.ok and r.code=='SEASON_INITIALIZATION_PENDING')")
        self.db.set_error=0
        self.lua.execute("assert(_ChampionsFrozenWriteStorageLogic:Recover(fresh).ok)")
        self.assertEqual(self.db.counters['DE_CHAMPIONS_INIT_V1','season:FIRST'],2)
        raw=self.lua.globals().fresh.raw
        self.assertIn(('season:FIRST',raw),[(key,value) for (_name,key),value in self.db.values.items()])

    def commit_first_season(self):
        self.lua.execute("local r=_ChampionsCommandRecoveryLogic:Commit(owner,'FIRST','',_ChampionsLeagueLogic:CreateSeasonState('FIRST'),'REGISTER','first-one',nil);assert(not r.ok and r.code=='WRITE_UNCONFIRMED');record=save._T.championsPendingWrite;assert(record.write.initializerTicket==1)")

    def peer_initialize_first(self):
        peer=world(self.db,2)
        peer.lua.execute("result=_SharedEndgameStorageLogic:CompareAndSwapSeason('FIRST','',_ChampionsLeagueLogic:CreateSeasonState('FIRST'))")
        return peer.lua.globals().result

    def test_owner_leave_after_proven_quota_rejection_releases_ticket_for_peer(self):
        self.db.set_error=1000005
        self.commit_first_season()
        self.db.set_error=0
        self.lua.execute("_ChampionsCommandRecoveryLogic:ReleaseInitializerOnLeave(owner)")
        self.assertEqual(self.db.counters['DE_CHAMPIONS_INIT_V1','season:FIRST'],1,'release ran while the owner was still online')
        self.lua.execute("save.Closing=true;_ChampionsCommandRecoveryLogic:ReleaseInitializerOnLeave(owner);assert(record.write.initializerStage=='RELEASED')")
        self.assertEqual(self.db.counters['DE_CHAMPIONS_INIT_V1','season:FIRST'],0)
        result=self.peer_initialize_first()
        self.assertTrue(result.ok,result.code)

    def test_owner_leave_never_releases_an_ambiguous_or_unreadable_initializer(self):
        self.db.set_error=1000004
        self.commit_first_season()
        self.db.set_error=0
        self.lua.execute("save.Closing=true;_ChampionsCommandRecoveryLogic:ReleaseInitializerOnLeave(owner)")
        self.assertEqual(self.db.counters['DE_CHAMPIONS_INIT_V1','season:FIRST'],1)
        self.assertEqual(self.peer_initialize_first().code,'SEASON_INITIALIZATION_PENDING')

    def test_owner_leave_keeps_ticket_when_absence_cannot_be_read(self):
        self.db.set_error=1000005
        self.commit_first_season()
        self.db.set_error=0;self.db.confirm_fault=1000006
        self.lua.execute("save.Closing=true;_ChampionsCommandRecoveryLogic:ReleaseInitializerOnLeave(owner)")
        self.assertEqual(self.db.counters['DE_CHAMPIONS_INIT_V1','season:FIRST'],1)

    def test_unknown_initializer_ticket_never_invents_ownership_or_replays_increase(self):
        self.lua.execute('''
            local original=_DataStorageService.GetSortableDataStorage;ticketCalls=0
            _DataStorageService.GetSortableDataStorage=function(self,name)
                local storage=original(self,name);local increase=storage.IncreaseAndWait
                storage.IncreaseAndWait=function(self,key,delta)
                    ticketCalls=ticketCalls+1;increase(self,key,delta);return 1000001,nil end
                return storage
            end
            fresh=_ChampionsFrozenWriteStorageLogic:Prepare('FIRST','',_ChampionsLeagueLogic:CreateSeasonState('FIRST'))
            assert(not _ChampionsFrozenWriteStorageLogic:Submit(fresh).ok)
            local result=_ChampionsFrozenWriteStorageLogic:Recover(fresh)
            assert(not result.ok and result.requiresRepair and result.code=='SEASON_INITIALIZER_OWNERSHIP_UNKNOWN' and ticketCalls==1)
        ''')
        self.assertFalse(any(key=='season:FIRST' and kind=='set' for kind,_name,key in self.db.writes))

    def test_new_shared_save_actual_a23_read_save_then_new_reload_keeps_registration_and_unknown_fields(self):
        self.lua.execute("assert(registerOne().ok)")
        old=world(self.db,2)
        files={
            'SharedEndgameStorageLogic':'Shared/Storage',
            'SharedEndgameStorageSupportLogic':'Shared/Storage',
            'ChampionsSeasonPartStorageLogic':'Champions/Storage',
            'ChampionsSeasonDomainLogic':'Champions/Domain',
        }
        for name,directory in files.items():
            raw=subprocess.check_output(['git','show',f'a23a64a6:RootDesk/MyDesk/{directory}/{name}.mlua'],cwd=ROOT).decode('utf-8-sig')
            for method,parameters,body in method_bodies(raw):
                args=[part.strip().split()[-1] for part in parameters.split(',') if part.strip()]
                body=lower_continue(lower_compound_assignments(body))
                old.lua.execute(f'function _{name}:{method}({",".join(args)})\n{body}\nend')
        old.lua.execute('''
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok,loaded.code)
            assert(_ChampionsSeasonDomainLogic:EnsureSeasonSchema(loaded.season,'TEST').ok)
            assert(loaded.season.registrations.RU1.ownerToken=='U1')
            loaded.season.unknownKept={future=false,receipt='synthetic-only'}
            assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',loaded.token,loaded.season).ok)
        ''')
        self.lua.execute('''
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');assert(loaded.ok)
            assert(loaded.season.registrations.RU1.ownerToken=='U1' and #loaded.season.registrations.RU1.roster==9)
            assert(loaded.season.unknownKept.future==false and loaded.season.unknownKept.receipt=='synthetic-only')
        ''')

    def test_round_archive_ack_loss_recovers_frozen_result_and_applies_score_exactly_once(self):
        self.lua.execute('seedReadyMatch()')
        self.db.archive_fault=1000001;self.db.archive_applied=True
        self.lua.execute("local result=app:SubmitChampionsRound(owner,plan,'submit-one');assert(not result.ok and result.code=='WRITE_UNCONFIRMED');assert(simulations==1 and save._T.championsPendingWrite.mode=='ROUND')")
        self.assertEqual(len(self.db.archive_attempts),1)
        self.lua.execute("for i=1,5 do recoverOne() end;assert(simulations==1 and save._T.championsPendingWrite==nil and #notifications==1)")
        self.assertEqual(len(self.db.archive_attempts),1)
        self.lua.execute("local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST');local match=loaded.season.matches[matchId];assert(match.roundIndex==2 and match.players[1].totalScore==99)")

    def test_partial_memory_apply_exception_discards_candidate_before_single_recovery_apply(self):
        self.lua.execute('''
            seedReadyMatch()
            local apply=_ChampionsMatchDomainLogic.ApplyRound;local fail=true
            _ChampionsMatchDomainLogic.ApplyRound=function(self,season,match,...)
                if fail then fail=false;match.players[1].totalScore=999999;error('synthetic partial apply')end
                return apply(self,season,match,...)
            end
            assert(not app:SubmitChampionsRound(owner,plan,'submit-one').ok)
            local pending=save._T.championsPendingWrite
            assert(pending.context.season.matches[matchId].players[1].totalScore==0)
            for i=1,5 do recoverOne()end
            assert(simulations==1 and #notifications==1 and save._T.championsPendingWrite==nil)
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            assert(loaded.season.matches[matchId].players[1].totalScore==99)
        ''')
        self.assertEqual(len(self.db.archive_attempts),1)

    def test_uncommitted_round_archive_replays_identical_strings_without_new_guid_or_simulation(self):
        self.lua.execute('seedReadyMatch()')
        self.db.archive_fault=1000006
        self.lua.execute("assert(not app:SubmitChampionsRound(owner,plan,'submit-one').ok);for i=1,5 do recoverOne() end;assert(simulations==1 and save._T.championsPendingWrite==nil and #notifications==1)")
        self.assertEqual(len(self.db.archive_attempts),2)
        self.assertEqual(self.db.archive_attempts[0],self.db.archive_attempts[1])

    def test_command_not_started_after_incidental_round_recovery_ends_with_false_metadata_not_confirmation(self):
        self.lua.execute('''
            seedReadyMatch()
            local loaded=_SharedEndgameStorageLogic:LoadSeasonRecord('TEST')
            local match=loaded.season.matches[matchId];match.plans.U1=_HttpService:JSONDecode(plan)
            assert(_SharedEndgameStorageLogic:CompareAndSwapSeason('TEST',loaded.token,loaded.season).ok)
            DateTime.UtcNow.Elapsed=match.roundDeadlineUtcMs;actorId='U7'
            identity={requestId='join-seven',requestOperation='RequestJoinChampionsQueue'}
        ''')
        self.db.archive_fault=1000001;self.db.archive_applied=True
        before=len(self.db.attempts)
        self.lua.execute("local result=app:JoinChampionsQueue(owner,'join-seven');assert(not result.ok and result.code=='WRITE_UNCONFIRMED');for i=1,4 do recoverOne()end;assert(save._T.championsPendingWrite==nil and #notifications==1 and notifications[1].requestRejected)")
        self.assertEqual(len(self.db.attempts),before)
        self.h.load_class('GameRequestBridgeComponent',{'PublishRejectedChampionsResult','PublishObservedCandidate','PruneObservedResults','FindObservedResult'})
        self.lua.execute('''
            bridge=_GameRequestBridgeComponent;bridge.Entity=owner
            bridge:PublishRejectedChampionsResult('other','RequestJoinChampionsQueue')
            assert(not bridge:FindObservedResult('JoinChampionsQueue','join-seven').known)
            bridge:PublishRejectedChampionsResult('join-seven','RequestJoinChampionsQueue')
            local proof=bridge:FindObservedResult('JoinChampionsQueue','join-seven')
            assert(proof.known and not proof.ok and proof.code=='CHAMPIONS_NOT_REGISTERED')
        ''')


if __name__=='__main__':unittest.main(verbosity=2)
