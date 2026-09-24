"""Exercise authored live orchestration and atomic takeover with controlled storage/simulator ports.

The existing response harness provides real UoW, serialization and private projections.
Simulation here has a known one-battle effect so retries can be counted precisely.
Native DataStorage transport is verified separately in Maker.
"""
import json
import unittest
from manual_command_response_regression import ManualCommandResponseRegression as Base


class LiveAutoCheckpointRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.setUpClass()
        cls.h, cls.lua = Base.h, Base.lua
        cls.h.load_class('ExplorationCheckpointCodecLogic')
        cls.h.load_class('ExplorationResultCodecLogic')
        cls.h.load_class('LiveExplorationCheckpointStorageLogic')
        cls.h.load_class('LiveAutoExplorationApplicationLogic')
        cls.h.load_class('ExplorationCheckpointStorageLogic')

    def setUp(self):
        Base.setUp(self)
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.PendingJobsKey = 'PendingJobs'
            _PersistenceDomainRegistryLogic.CharactersKey = 'Characters'
            checkpointRecords, checkpointSerial, checkpointOk, simulateCalls = {}, 0, true, 0
            actualCheckpointStorage = actualCheckpointStorage or _ExplorationCheckpointStorageLogic
            _ExplorationCheckpointStorageLogic = {
                Save=function(_,owner,value)
                    if not checkpointOk then return {ok=false,code='CHECKPOINT_SAVE_FAILED'} end
                    checkpointSerial=checkpointSerial+1
                    local ref={prefix='checkpoint-'..checkpointSerial,count=1,bytes=1}
                    checkpointRecords[ref.prefix]=copy(value)
                    return {ok=true,reference=ref}
                end,
                Load=function(_,owner,ref)
                    local value=checkpointRecords[ref.prefix]
                    return {ok=value~=nil,value=copy(value),code='CHECKPOINT_MISSING'}
                end,
                Delete=function(_,owner,ref) if ref then checkpointRecords[ref.prefix]=nil end end,
            }
            -- Keep authored schema/record helpers while controlling only storage I/O.
            setmetatable(_ExplorationCheckpointStorageLogic, {__index=actualCheckpointStorage})
            pending={_T={},PayloadJson=''}
            pending.CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson) end
            pending.ReplaceData=function(self,data)self.PayloadJson=_HttpService:JSONEncode(data) end
            pending.RestorePayload=function(self,raw)self.PayloadJson=raw end
            pending.GetAutoJobFromData=function(_,data,squadId)return (data.jobs or {})['AUTO:'..squadId] end
            pending.AutoJobKey=function(_,squadId)return 'AUTO:'..squadId end
            pending.GetCheckpointReadContext=function(self,jobId,reference)
                if type(jobId)~='string' or jobId=='' or type(reference)~='table' then return nil end
                self._T.liveAutoSessions=self._T.liveAutoSessions or {}
                local cached=self._T.liveAutoSessions[jobId]
                if type(cached)~='table' then return nil end
                local inline=reference.kind~=nil or reference.body~=nil
                local matches=(inline and cached.inlineKind==reference.kind and cached.inlineBody==reference.body)
                    or (not inline and cached.inlineBody==nil and cached.prefix==reference.prefix)
                if not matches then return nil end
                return cached
            end
            pending.PublishCheckpointSession=function(self,jobId,reference,value,buffered)
                self._T.liveAutoSessions=self._T.liveAutoSessions or {}
                if reference==nil or type(reference)~='table' then return end
                self._T.liveAutoSessions[jobId]={
                    prefix=reference.prefix,
                    inlineKind=reference.kind,
                    inlineBody=reference.body,
                    value=value,
                    buffered=buffered==true
                }
            end
            pending.InvalidateCheckpointSession=function(self,jobId)
                if self._T.liveAutoSessions~=nil then self._T.liveAutoSessions[jobId]=nil end
                if self._T.liveJournalCodecs~=nil then self._T.liveJournalCodecs[jobId]=nil end
            end
            pending.GetJournalCodecContext=function(self,jobId)
                return self._T.liveJournalCodecs~=nil and self._T.liveJournalCodecs[jobId] or nil
            end
            pending.SetJournalCodecContext=function(self,jobId,context)
                self._T.liveJournalCodecs=self._T.liveJournalCodecs or {}
                self._T.liveJournalCodecs[jobId]=context
            end
            characters.PayloadJson='{"lock":""}'
            characters.RestorePayload=function(self,raw)self.PayloadJson=raw end
            characters.SetRunLock=function(self,ids,runId)
                self.PayloadJson=_HttpService:JSONEncode({lock=runId,ids=ids});return true
            end
            local oldGet=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PendingJobComponent' then return pending end
                return oldGet(self,name)
            end
            _LeagueApplicationLogic={PreserveClaimedRunBeforeDispatch=function()return {ok=true} end}
            _HeadlessCombatLogic={SimRuleVersion='test'}
            _ManualExplorationLogic={BalanceVersion='test',ContentVersion='test'}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,key)
                return key=='AUTO_MAX_STEPS' and 1000 or 5
            end}
            _AutoExplorationSimulationLogic={SimulateFrozenSnapshotStep=function(_,run)
                simulateCalls=simulateCalls+1
                run.turn=run.turn+1
                run.parties.P01.recoveredResources.gold=12
                run.autoBattleReplays=run.autoBattleReplays or {}
                table.insert(run.autoBattleReplays,{turn=run.turn,partyId='P01',replay={winner='PARTY',
                    cues={{kind='DAMAGE',timeMs=100,value=27},{kind='END',timeMs=200}}}})
                return {ok=true,shouldContinue=true,progressChanged=true}
            end}
            job={liveAuto=true,jobId='auto-1',state='RUNNING',version=1,seed=55,
                directive='SAFE',dungeonId='DUN_LOW_FOREST',dungeonName='Forest',
                snapshot={squadId='S01',memberIds={'C001','C002','C003'}},
                entryEnergyOperationId='charged-once'}
            -- Persist the actual CreateFrozenSession summary shape even though this
            -- fixture's action port does not consume the production counters.
            session={schemaVersion=1,jobId=job.jobId,steps=0,
                summary={schemaVersion=1,playerMoveCount=0,rivalMoveCount=0,nodeResolutionCount=0,
                    miniGameCount=0,eventCount=0,combatCount=0,encounterCount=0,cooperationCount=0,
                    rivalBattleCount=0,obstacleRetryCount=0},normalized={count=0},
                acknowledgedBattles=0,run=copy(initial.run.manual)}
            session.run.autoMode=true
            session.run.liveAuto=true
            session.run.parties.P01.actionGauge=37
            job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
            runState:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,version=8,state='NONE'}))
            function executeAuto(command,battleId,version,actionId)
                return _LiveAutoExplorationApplicationLogic:Execute(owner,'auto-1',command,
                    _HttpService:JSONEncode({squadId='S01',battleId=battleId or ''}),version,actionId)
            end
            DateTime.UtcNow.Elapsed=1000000
        ''')

    def call(self, command, version, action, battle=''):
        r = self.lua.globals().executeAuto(command, battle, version, action)
        return r, json.loads(r.payloadJson) if r.payloadJson else {}

    def test_battle_reconnect_and_repeated_steps_do_not_resimulate(self):
        r, first = self.call('AUTO_STEP', 1, 'step-1')
        self.assertTrue(r.ok)
        before = self.lua.globals().pending.PayloadJson
        for i in range(5):
            self.lua.execute('pending._T = {}')  # reconnect must reload durable data
            _, loaded = self.call('AUTO_LOAD', 0, 'load-'+str(i))
            self.assertEqual(loaded['replay'], first['replay'])
            _, repeat = self.call('AUTO_STEP', 2, 'repeat-'+str(i))
            self.assertEqual(repeat['replay'], first['replay'])
        self.assertEqual(self.lua.globals().simulateCalls, 1)
        self.assertEqual(self.lua.globals().pending.PayloadJson, before)
        self.assertNotIn('checkpoint', json.dumps(first))
        self.assertNotIn('private-', json.dumps(first))

    def test_takeover_waits_for_battle_then_atomically_preserves_the_run(self):
        _, first = self.call('AUTO_STEP', 1, 'step-1')
        _, requested = self.call('AUTO_TAKEOVER', 2, 'takeover-1')
        self.assertTrue(requested['takeoverRequested'])
        self.assertEqual(requested['replay'], first['replay'])
        self.assertEqual(json.loads(self.lua.globals().runState.PayloadJson)['state'], 'NONE')
        self.lua.execute('pending._T = {}')
        r, moved = self.call('AUTO_ACK_REPLAY', 3, 'ack-1', first['run']['pendingBattleId'])
        self.assertTrue(r.ok)
        active = json.loads(self.lua.globals().runState.PayloadJson)['run']
        self.assertEqual(active['runId'], 'auto-1')
        self.assertTrue(active['transferredFromAuto'])
        self.assertEqual(active['manual']['turn'], 2)
        self.assertEqual(active['manual']['parties']['P01']['actionGauge'], 37)
        self.assertEqual(active['manual']['parties']['P01']['recoveredResources']['gold'], 12)
        self.assertEqual(active['entryChargeOperationId'], 'charged-once')
        self.assertFalse(active['manual']['autoMode'])
        self.assertEqual(json.loads(self.lua.globals().characters.PayloadJson)['lock'], 'auto-1')
        self.assertNotIn('AUTO:S01', json.loads(self.lua.globals().pending.PayloadJson).get('jobs', {}))
        _, recovered = self.call('AUTO_LOAD', 0, 'lost-response-reconnect')
        self.assertEqual(recovered['run'], moved['run'])
        self.assertEqual(self.lua.globals().simulateCalls, 1)

    def test_takeover_save_failure_restores_all_domains(self):
        pending_before = self.lua.globals().pending.PayloadJson
        run_before = self.lua.globals().runState.PayloadJson
        characters_before = self.lua.globals().characters.PayloadJson
        self.lua.globals().save_ok = False
        r, payload = self.call('AUTO_TAKEOVER', 1, 'takeover-1')
        self.assertFalse(r.ok)
        self.assertEqual(r.code, 'SAVE_FAILED')
        self.assertEqual(payload, {})
        self.assertEqual(self.lua.globals().pending.PayloadJson, pending_before)
        self.assertEqual(self.lua.globals().runState.PayloadJson, run_before)
        self.assertEqual(self.lua.globals().characters.PayloadJson, characters_before)

    def test_checkpoint_failure_does_not_publish_combat_or_replace_the_reference(self):
        before = self.lua.globals().pending.PayloadJson
        self.lua.globals().checkpointOk = False
        r, payload = self.call('AUTO_STEP', 1, 'step-1')
        self.assertFalse(r.ok)
        self.assertEqual(payload, {})
        self.assertEqual(self.lua.globals().pending.PayloadJson, before)
        _, loaded = self.call('AUTO_LOAD', 0, 'load-1')
        self.assertNotIn('replay', loaded)

    def test_wrong_battle_stale_version_and_active_run_are_rejected(self):
        self.call('AUTO_STEP', 1, 'step-1')
        r, _ = self.call('AUTO_ACK_REPLAY', 2, 'ack-wrong', 'another-battle')
        self.assertEqual(r.code, 'BATTLE_REPLAY_ID_MISMATCH')
        r, _ = self.call('AUTO_TAKEOVER', 1, 'stale')
        self.assertEqual(r.code, 'VERSION_CONFLICT')
        self.assertEqual(self.lua.globals().simulateCalls, 1)

    def test_league_mode_identity_and_locks_change_in_the_same_commit(self):
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.LeagueKey='League'
            league={PayloadJson=_HttpService:JSONEncode({dataVersion=2,pendingMatch={active=true,
                progressMode='AUTO',squadId='squad-league',dungeonId=job.dungeonId,
                clientActionId='league-entry',memberIds=job.snapshot.memberIds}})}
            league.CreateWorkingCopy=pending.CreateWorkingCopy
            league.ReplaceData=pending.ReplaceData
            league.RestorePayload=pending.RestorePayload
            local get=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PlayerLeagueComponent' then return league end
                return get(self,name)
            end
            job.snapshot.squadId='squad-league'
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:squad-league']=job}})
            result=_LiveAutoExplorationApplicationLogic:Execute(owner,job.jobId,'AUTO_TAKEOVER',
                _HttpService:JSONEncode({squadId='squad-league'}),1,'league-takeover')
        ''')
        self.assertTrue(self.lua.globals().result.ok)
        self.assertEqual(json.loads(self.lua.globals().league.PayloadJson)['pendingMatch']['progressMode'], 'MANUAL')
        self.assertEqual(json.loads(self.lua.globals().runState.PayloadJson)['run']['startActionId'], 'league-entry-run')

    def test_battle_archive_is_reused_until_a_new_battle_and_survives_reconnect(self):
        _, first = self.call('AUTO_STEP', 1, 'first')
        self.lua.execute('''
            local job=pending:CreateWorkingCopy().jobs['AUTO:S01']
            stored=checkpointRecords[job.liveCheckpoint.prefix]
            firstArchive=stored.battleReplayCheckpoint.prefix
            assert(stored.run.autoBattleReplays==nil)
            assert(checkpointRecords[firstArchive].replays[1].replay.cues[1].value==27)
            writesBeforeAck=checkpointSerial
        ''')
        self.call('AUTO_ACK_REPLAY', 2, 'ack-first', first['run']['pendingBattleId'])
        self.lua.execute('''
            assert(checkpointSerial==writesBeforeAck+1)
            local job=pending:CreateWorkingCopy().jobs['AUTO:S01']
            assert(checkpointRecords[job.liveCheckpoint.prefix].battleReplayCheckpoint.prefix==firstArchive)
            pending._T={}
            local restored=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(restored.ok and #restored.value.run.autoBattleReplays==1)
            assert(restored.value.acknowledgedBattles==1)
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
        ''')
        _, second = self.call('AUTO_STEP', 3, 'second')
        self.assertEqual(second['run']['pendingBattleId'], 'auto-1:2')
        self.lua.execute('''
            local job=pending:CreateWorkingCopy().jobs['AUTO:S01']
            local current=checkpointRecords[job.liveCheckpoint.prefix]
            assert(checkpointRecords[firstArchive]==nil)
            assert(#checkpointRecords[current.battleReplayCheckpoint.prefix].replays==2)
        ''')

    def test_missing_battle_archive_fails_closed_without_resimulation(self):
        self.call('AUTO_STEP', 1, 'first')
        self.lua.execute('''
            local job=pending:CreateWorkingCopy().jobs['AUTO:S01']
            local stored=checkpointRecords[job.liveCheckpoint.prefix]
            checkpointRecords[stored.battleReplayCheckpoint.prefix]=nil
            pending._T={}
        ''')
        r, payload = self.call('AUTO_LOAD', 0, 'reload')
        self.assertFalse(r.ok)
        self.assertEqual(payload, {})
        self.assertEqual(self.lua.globals().simulateCalls, 1)

    def test_failed_new_battle_commit_keeps_old_archive_and_checkpoint(self):
        _, first = self.call('AUTO_STEP', 1, 'first')
        self.call('AUTO_ACK_REPLAY', 2, 'ack', first['run']['pendingBattleId'])
        before = self.lua.globals().pending.PayloadJson
        self.lua.execute('save_ok=false;DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000')
        r, _ = self.call('AUTO_STEP', 3, 'second')
        self.assertFalse(r.ok)
        self.assertEqual(before, self.lua.globals().pending.PayloadJson)
        self.lua.execute('''
            pending._T={}
            local job=pending:CreateWorkingCopy().jobs['AUTO:S01']
            local restored=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(restored.ok and #restored.value.run.autoBattleReplays==1)
        ''')

    def test_legacy_inline_battle_is_migrated_without_changing_its_id(self):
        self.lua.execute('''
            session.run.autoBattleReplays={{replay={cues={{kind='END'}},winner='PARTY'}}}
            job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            pending:ReplaceData({dataVersion=1,jobs={['AUTO:S01']=job}})
        ''')
        _, loaded = self.call('AUTO_LOAD', 0, 'load')
        self.assertEqual(loaded['run']['pendingBattleId'], 'auto-1:1')
        r, _ = self.call('AUTO_ACK_REPLAY', 1, 'ack', 'auto-1:1')
        self.assertTrue(r.ok)
        self.lua.execute('''
            local job=pending:CreateWorkingCopy().jobs['AUTO:S01']
            local stored=checkpointRecords[job.liveCheckpoint.prefix]
            assert(stored.battleReplayCheckpoint~=nil and stored.run.autoBattleReplays==nil)
        ''')

    def test_malformed_json_is_rejected_without_throwing(self):
        r = self.lua.eval("_LiveAutoExplorationApplicationLogic:Execute(owner,'auto-1','AUTO_STEP','{',1,'invalid')")
        self.assertFalse(r.ok)
        self.assertEqual(r.code, 'INVALID_PAYLOAD')


    def test_live_cache_observation_does_not_advance_or_rewrite_the_run(self):
        self.h.classes.pop('DiagnosticLogLogic', None)
        self.h.load_class('DiagnosticLogLogic')
        self.lua.execute('''
            _UtilLogic.ElapsedSeconds=100
            _DiagnosticLogLogic:ConfigureStorageMetrics(true)
            local before=pending.PayloadJson
            assert(_LiveAutoExplorationApplicationLogic:LoadSession(owner,job).ok)
            assert(_LiveAutoExplorationApplicationLogic:LoadSession(owner,job).ok)
            pending._T={}
            assert(_LiveAutoExplorationApplicationLogic:LoadSession(owner,job).ok)
            local hits,misses=0,0
            for _,row in ipairs(_DiagnosticLogLogic:StorageMetricsSnapshot().buckets) do
                assert(row.group=='Observation' and row.attemptedModelCredits==0)
                if row.site=='LIVE_SESSION_HIT' then hits=hits+row.attempts end
                if row.site=='LIVE_SESSION_MISS' then misses=misses+row.attempts end
            end
            assert(hits==1 and misses==2)
            assert(simulateCalls==0 and checkpointSerial==1 and pending.PayloadJson==before)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
