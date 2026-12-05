"""Rows 60/63: current ephemeral header leaves through authored bootstrap validation.

Native storage/timers and unrelated gameplay/bootstrap hooks are explicit ports.
Terminal migration/old a23 claim are covered separately; no live DB or Maker.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import core_domain_load_isolation_regression as core


class RunHeaderLoadRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.CoreDomainLoadIsolation.setUpClass()

    @classmethod
    def tearDownClass(cls):
        core.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.fixture = core.CoreDomainLoadIsolation()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class('PlayerRunStateComponent', {'ValidatePayload'})
        self.h.load_class('PendingJobComponent', {'ValidatePayload'})
        self.lua.globals()._PendingJobSupportLogic = self.h.load_class(
            'PendingJobSupportLogic', {'SupportValidateEphemeralAutoHeader'})
        self.lua.execute('''
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                rewrite_components['script.PlayerRunStateComponent'].ValidatePayload=_PlayerRunStateComponent.ValidatePayload
                rewrite_components['script.PlayerRunStateComponent'].ValidateData=_PlayerRunStateComponent.ValidateData
                rewrite_components['script.PlayerRunStateComponent'].ValidateRunMemberIds=_PlayerRunStateComponent.ValidateRunMemberIds
                rewrite_components['script.PlayerRunStateComponent'].IsNonNegativeInteger=_PlayerRunStateComponent.IsNonNegativeInteger
                rewrite_components['script.PendingJobComponent'].ValidatePayload=_PendingJobComponent.ValidatePayload
            end
            row_pending_base=_HttpService:JSONDecode(_PersistencePayloadCodecLogic:DecodePayload(core_original.PendingJobs,
                _PersistenceDomainRegistryLogic:GetDescriptor('PendingJobs')).logicalJson)
            function row_auto()
                return {jobId='frozen-job',jobType='AUTO_EXPLORATION',liveAuto=true,
                    storageModel='EPHEMERAL_RUN_V1',version=7,headerRevision=1,
                    snapshot={squadId='squad-01',memberIds={'one','two','three'}},
                    result={status='PENDING'},originMode='LIVE_AUTO',currentMode='LIVE_AUTO',state='CLAIMABLE'}
            end
            function row_manual()
                return {schemaVersion=1,dataVersion=9,version=7,state='FINISHED_UNCLAIMED',ownerProfileCode='rewrite-profile',
                    run={schemaVersion=1,runId='frozen-run',ownerProfileCode='rewrite-profile',version=7,
                        state='FINISHED_UNCLAIMED',dungeonId='saved-dungeon',squadId='squad-01',
                        memberIds={'one','two','three'},storageModel='EPHEMERAL_RUN_V1',currentMode='MANUAL',
                        originMode='MANUAL',settlementId='frozen-settlement',headerRevision=1,rewardMode='STANDARD'}}
            end
            core_reset()
            assert(_PendingJobSupportLogic:SupportValidateEphemeralAutoHeader(row_auto()))
            assert(rewrite_components['script.PlayerRunStateComponent']:ValidateData(row_manual()))
        ''')

    def test_row_60_current_pending_header_invariants_keep_job_and_receipts(self):
        faults = [
            "job.jobId=''", "job.version=.5", "job.snapshot.squadId=''",
            "job.snapshot.memberIds={'one','one','three'}", "job.currentMode='MANUAL'",
            "job.state='FUTURE'", "job.result.status='COMPLETE'", "job.headerRevision=0",
            "job.seed=12", "job.dispatchStorageKey='old-dispatch'",
            "job.state='SETTLEMENT';job.result.status='COMPLETE';job.snapshotStorageKey=''",
        ]
        for edit in faults:
            for enabled in (False, True):
                with self.subTest(edit=edit, flags=enabled):
                    self.lua.globals().row_flags = enabled
                    self.lua.execute('''
                        core_reset();_ResiliencePolicyLogic.IsEnabled=function()return row_flags end
                        local data=copy(row_pending_base);local job=row_auto()
                    ''' + edit + '''
                        assert(not _PendingJobSupportLogic:SupportValidateEphemeralAutoHeader(job))
                        data.jobs={schemaVersion=1,['squad-01']=job}
                        local raw=_HttpService:JSONEncode(data)
                        rewrite_durable.PendingJobs=raw
                        rewrite_manager:LoadAndBootstrap()
                        core_assert_preserved('PendingJobs',raw)
                    ''')

    def test_row_63_current_manual_header_invariants_keep_terminal_rights(self):
        faults = [
            "data.state='FUTURE'", "data.version=-1", "data.ownerProfileCode=''",
            "data.run.ownerProfileCode='different'", "data.run.version=8",
            "data.run.memberIds={'one','one','three'}", "data.run.state='ACTIVE'",
            "data.run.currentMode='FUTURE'", "data.run.settlementId=''",
            "data.run.headerRevision=0", "data.run.manual={}", "data.run.rewardMode='FUTURE'",
        ]
        for edit in faults:
            for enabled in (False, True):
                with self.subTest(edit=edit, flags=enabled):
                    self.lua.globals().row_flags = enabled
                    self.lua.execute('''
                        core_reset();_ResiliencePolicyLogic.IsEnabled=function()return row_flags end
                        local data=row_manual()
                    ''' + edit + '''
                        assert(not rewrite_components['script.PlayerRunStateComponent']:ValidateData(data))
                        local raw=_HttpService:JSONEncode(data)
                        rewrite_durable.ActiveRun=raw
                        rewrite_manager:LoadAndBootstrap()
                        core_assert_preserved('ActiveRun',raw)
                    ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
