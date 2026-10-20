"""Legacy terminal entitlement is not unfinished ACTIVE progress. Host-only regression."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ephemeral_exploration_stage3_regression as stage3


class LegacyTerminalPreservation(unittest.TestCase):
    def setUp(self):
        self.fixture = stage3.EphemeralExplorationStage3Regression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua

    def test_manual_terminal_and_unknown_state_preserve_exact_payload_and_version(self):
        run = self.fixture._run_state()
        encode = self.lua.eval('function(v)return _HttpService:JSONEncode(v)end')
        for state in ('FINISHED_UNCLAIMED', 'CLAIMED', 'FUTURE_STATE'):
            with self.subTest(state=state):
                data = self.fixture._manual_full_data(state=state, version=12)
                raw = encode(data)
                run.RestorePayload(run, raw)
                result = run.PrepareEphemeralDisconnectAbandon(run)
                self.assertTrue(result['ok'])
                self.assertTrue(result['preserved'])
                self.assertFalse(result['changed'])
                self.assertEqual(raw, run['PayloadJson'])

    def test_active_with_persisted_settlement_evidence_is_not_discarded(self):
        run = self.fixture._run_state()
        data = self.fixture._manual_full_data()
        data['run']['settlementDraftStorageKey'] = 'manual-settlement-draft:old'
        raw = self.lua.globals()._HttpService.JSONEncode(None, data)
        run.RestorePayload(run, raw)
        result = run.PrepareEphemeralDisconnectAbandon(run)
        self.assertTrue(result['preserved'])
        self.assertEqual(raw, run['PayloadJson'])

    def test_legacy_pending_terminal_keeps_rights_while_running_job_is_abandoned(self):
        self.lua.execute('''
            local jobs={schemaVersion=1}
            for _,state in ipairs({'RUNNING','CLAIMABLE','SETTLEMENT','BLOCKED','FUTURE_STATE'}) do
                jobs[state]={jobId=state,jobType='AUTO_EXPLORATION',state=state,
                    settlementId='claim:'..state,result={status='PENDING'},snapshot={squadId=state}}
            end
            jobs.DRAFT={jobId='draft',jobType='AUTO_EXPLORATION',state='RUNNING',
                settlementDraftStorageKey='auto-settlement-draft:old',snapshot={squadId='draft'}}
            local before={}
            for key,job in pairs(jobs) do if type(job)=='table' then before[key]=_HttpService:JSONEncode(job) end end
            local data={schemaVersion=1,dataVersion=2,jobs=jobs}
            local pending={CreateWorkingCopy=function()return data end,ReplaceData=function(_,value)data=value end}
            local result=_PendingJobSupportLogic:SupportPrepareEphemeralDisconnectAbandon(pending)
            assert(result.ok and result.changed and #result.removed==1 and result.removed[1].jobId=='RUNNING')
            assert(data.jobs.RUNNING==nil)
            for key,raw in pairs(before) do
                if key~='RUNNING' then assert(_HttpService:JSONEncode(data.jobs[key])==raw,key) end
            end
            local second=_PendingJobSupportLogic:SupportPrepareEphemeralDisconnectAbandon(pending)
            assert(second.ok and not second.changed)
        ''')

    def test_normal_active_disconnect_policy_remains_zero_reward_discard(self):
        self.fixture.test_login_discards_pre_ephemeral_active_run_and_auto_job()

    def test_unknown_storage_model_is_not_assumed_to_be_disposable_active_progress(self):
        run = self.fixture._run_state()
        self.lua.globals().futureRun = run
        self.lua.globals().futureData = self.fixture._manual_full_data()
        self.lua.execute('''
            futureData.run.storageModel='FUTURE_RUN_V9'
            local raw=_HttpService:JSONEncode(futureData);futureRun:RestorePayload(raw)
            local result=futureRun:PrepareEphemeralDisconnectAbandon()
            assert(result.ok and result.preserved and not result.changed and futureRun.PayloadJson==raw)
            local data={schemaVersion=1,dataVersion=1,jobs={schemaVersion=1,
                job={jobId='job',jobType='AUTO_EXPLORATION',state='RUNNING',storageModel='FUTURE_RUN_V9'}}}
            local pending={CreateWorkingCopy=function()return data end,ReplaceData=function()error('must preserve unknown format')end}
            local auto=_PendingJobSupportLogic:SupportPrepareEphemeralDisconnectAbandon(pending)
            assert(auto.ok and not auto.changed and data.jobs.job.storageModel=='FUTURE_RUN_V9')
        ''')

    def test_real_login_cleanup_preserves_legacy_terminal_without_claim_or_lock_clear(self):
        run = self.fixture._run_state()
        self.h.load_class('PlayerBootstrapLogic', {'RecoverEphemeralExplorationOnLogin'})
        self.lua.globals().legacyRun = run
        data = self.fixture._manual_full_data(state='FINISHED_UNCLAIMED', version=12)
        self.lua.globals().legacyRaw = self.lua.globals()._HttpService.JSONEncode(None, data)
        self.lua.execute('''
            legacyRun:RestorePayload(legacyRaw)
            local data={schemaVersion=1,dataVersion=2,jobs={schemaVersion=1,
                auto={jobId='auto',jobType='AUTO_EXPLORATION',state='CLAIMABLE',
                    settlementId='claim:auto',result={status='PENDING'},snapshot={squadId='squad-1'}}}}
            local raw=_HttpService:JSONEncode(data)
            local pending={CreateWorkingCopy=function()return data end,ReplaceData=function(_,v)data=v end,
                BuildSupportHandle=function(self)return self end}
            local manager={LoadComplete=true,LoadSucceeded=true,FailLoad=function()error('must not fail login')end}
            local chars={ClearRunLock=function()error('terminal locks must remain')end}
            local comps={['script.PlayerRunStateComponent']=legacyRun,['script.PendingJobComponent']=pending,
                ['script.PlayerDBManagerComponent']=manager,['script.CharacterDataComponent']=chars}
            local owner={PlayerComponent={ProfileCode='profile'},GetComponent=function(_,key)return comps[key]end}
            _PersistenceDomainRegistryLogic={ActiveRunKey='ActiveRun',PendingJobsKey='PendingJobs',CharactersKey='Characters'}
            _PersistenceUnitOfWorkLogic={Begin=function()return {ok=true}end,Rollback=function()end,
                Commit=function()error('unchanged terminal requires no commit')end}
            _ExplorationSettlementServiceLogic={ClaimManual=function()error('no speculative grant')end,
                ClaimAuto=function()error('no speculative grant')end}
            _PlayerBootstrapLogic:RecoverEphemeralExplorationOnLogin(owner)
            assert(manager.LoadComplete and manager.LoadSucceeded)
            assert(legacyRun.PayloadJson==legacyRaw and _HttpService:JSONEncode(data)==raw)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
