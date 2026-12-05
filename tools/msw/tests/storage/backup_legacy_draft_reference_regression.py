"""Bootstrap backup must accept legacy terminal draft references, or legacy accounts become read-only."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

GUID = '0f0e0d0c-0000-0000-0000-000000000000'


class BackupLegacyDraftReferenceRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PersistenceRecoveryLogic', {'CollectReferences', 'ReadSource', 'BackupFailure'})
        self.lua = self.h.lua
        self.lua.execute('''
            log=function()end;log_warning=function()end
            _DiagnosticLogLogic={BeginStorageObservation=function()end,FinishStorageObservation=function()end}
            _ExplorationJournalStorageLogic={IsReference=function()return false end}
            db={};reads=0
            storage={GetAndWait=function(_,k)reads=reads+1;if failing then return 1000001,nil end
                return db[k] and 0 or 1000002, db[k] end}
            function run(v)
                local c={storage=storage,values={},keys={},visited={}}
                local r=_PersistenceRecoveryLogic:CollectReferences(c,v,0)
                return r.ok,r.code,c
            end
        ''')

    def check(self, code):
        self.lua.execute(code)

    def test_pre_ephemeral_auto_job_draft_is_copied_or_skipped_when_missing(self):
        self.check('''
            local job={schemaVersion=1,jobs={['AUTO:s']={jobType='AUTO_EXPLORATION',state='CLAIMABLE',jobId='auto-1',
                settlementDraftStorageKey='auto-settlement-draft:auto-1'}}}
            db['auto-settlement-draft:auto-1']='{"schemaVersion":1,"jobId":"auto-1"}'
            local ok,code,c=run(job);assert(ok,code);assert(c.values['auto-settlement-draft:auto-1']~=nil)
            db={};ok,code=run(job);assert(ok,'a missing legacy draft must not block the backup: '..tostring(code))
            failing=true;ok,code=run(job);assert(not ok,'a storage failure is still a retryable failure')
        ''')

    def test_pre_ephemeral_manual_run_draft_is_copied(self):
        self.check('''
            local active={schemaVersion=1,state='ACTIVE',run={runId='run-1',settlementDraftStorageKey='manual-settlement-draft:run-1'}}
            db['manual-settlement-draft:run-1']='not json'
            local ok,code=run(active);assert(ok,code)
        ''')

    def test_converted_headers_with_copy_scoped_draft_keys_are_valid_and_identity_checked(self):
        self.check(f'''
            local key='manual-settlement-draft:legacy:{GUID}'
            db[key]='{{"schemaVersion":1,"runData":{{"run":{{"runId":"run-1","ownerProfileCode":"p"}}}}}}'
            local manual={{schemaVersion=1,run={{storageModel='EPHEMERAL_RUN_V1',runId='run-1',ownerProfileCode='p',
                settlementDraftStorageKey=key}}}}
            local ok,code=run(manual);assert(ok,code)
            db[key]='{{"schemaVersion":1,"runData":{{"run":{{"runId":"other","ownerProfileCode":"p"}}}}}}'
            ok,code=run(manual);assert(not ok and code=='BACKUP_DRAFT_INVALID','identity is still enforced')
            local autoKey='auto-settlement-draft:legacy:{GUID}:1'
            db[autoKey]='{{"schemaVersion":1,"jobId":"auto-1","run":{{}},"frozenSnapshot":{{}},"simulation":{{}}}}'
            local auto={{schemaVersion=1,jobs={{a={{storageModel='EPHEMERAL_RUN_V1',jobType='AUTO_EXPLORATION',jobId='auto-1',
                settlementDraftStorageKey=autoKey}}}}}}
            ok,code=run(auto);assert(ok,code)
        ''')

    def test_foreign_or_malformed_draft_keys_remain_invalid(self):
        self.check('''
            local bad={schemaVersion=1,run={storageModel='EPHEMERAL_RUN_V1',runId='run-1',ownerProfileCode='p',
                settlementDraftStorageKey='manual-settlement-draft:legacy:../x'}}
            local ok,code=run(bad);assert(not ok and code=='BACKUP_DRAFT_REFERENCE_INVALID')
            bad.run.settlementDraftStorageKey='manual-settlement-draft:run-2'
            ok,code=run(bad);assert(not ok and code=='BACKUP_DRAFT_REFERENCE_INVALID')
        ''')


if __name__ == '__main__':
    unittest.main()
