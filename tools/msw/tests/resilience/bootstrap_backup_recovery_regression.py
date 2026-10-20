"""Actual bootstrap/backup/coordinator with synthetic schemas and faulting native memory storage.

RunHistory is an actual released codec/validator; unrelated gameplay schemas remain explicit
ports from the existing bootstrap fixture. No Maker, network, or production account is used.
"""
import sys
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/resilience'))
import bootstrap_write_recovery_regression as write_ports
import mlua_test_harness as authored


class BootstrapBackupRecovery(unittest.TestCase):
    def setUp(self):
        write_ports.BootstrapWriteRecoveryRegression.setUp(self)
        self.h.classes.pop('PersistenceRecoveryLogic', None)
        self.h.load_class('PersistenceRecoveryLogic')
        self.lua.execute('''
            local sequence=0
            _UtilLogic.NewGuid=function() sequence=sequence+1;return 'backup-guid-'..sequence end
            function guidCount() return sequence end
            backupIO={};backupFault=nil;backupFaultHits=0;backupGone=false
            backupEvents={}
            _ResilienceReportLogic={} -- observation sink; authored backup/coordinator decisions remain unchanged
            _ResilienceReportLogic.Record=function(_,owner,event) table.insert(backupEvents,copy(event)) end
            flags={}
            _ResiliencePolicyLogic.IsEnabled=function(_,key) return flags[key]~=false end
            -- These unrelated schemas must also satisfy the actual terminal preflight reader.
            for key,field in pairs({ActiveRun='run',PendingJobs='jobs'}) do
                local value=_HttpService:JSONDecode(rewrite_logical[key]);value[field]={schemaVersion=1}
                if key=='ActiveRun' then value.state='NONE' end
                rewrite_logical[key]=_HttpService:JSONEncode(value)
                local encoded=_PersistencePayloadCodecLogic:EncodePayload(rewrite_logical[key],_PersistenceDomainRegistryLogic:GetDescriptor(key))
                assert(encoded.ok);rewrite_durable[key]=encoded.storedJson;rewrite_original[key]=encoded.storedJson
            end
            for i=1,3 do rewrite_durable['manual-replay:stored-run-'..i]='{"schemaVersion":1,"frozen":true}' end
            local storage=rewrite_storages['rewrite-profile']
            function storage:GetAndWait(key)
                table.insert(backupIO,{kind='GET',key=key})
                if backupFault~=nil then
                    local code,raw=backupFault('GET',key,nil)
                    if code~=nil then backupFaultHits=backupFaultHits+1;return code,raw end
                end
                local raw=rewrite_durable[key]
                return raw~=nil and 0 or 1000002,raw
            end
            function storage:SetAndWait(key,raw)
                assert(string.sub(key,1,9)=='recovery:' or string.sub(key,1,14)=='recovery-data:','backup touched account')
                table.insert(backupIO,{kind='SET',key=key,raw=raw})
                if backupFault~=nil then
                    local code=backupFault('SET',key,raw)
                    if code~=nil then backupFaultHits=backupFaultHits+1;return code end
                end
                rewrite_durable[key]=raw
                return 0
            end
            function storage:TransactSetAndWait(values)
                local pending=rewrite_manager._T.pendingBootstrapCommit
                assert(pending~=nil and pending.phase=='ACCOUNT_WRITE','account preceded backup')
                assert(rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId]~=nil,'manifest not durable')
                for key,raw in pairs(pending.values) do assert(values[key]==raw,'account bytes changed') end
                if pending.scoped then assert(rewrite_manager.RequestReady and not rewrite_manager.IsLoading) end
                rewrite_writes=rewrite_writes+1;table.insert(rewrite_batches,copy(values))
                if rewrite_persist then for key,raw in pairs(values) do rewrite_durable[key]=raw end end
                if rewrite_mode=='THROW' then error('injected native unknown') end
                local keys={};if rewrite_ack=='ALL' then for key in pairs(values) do table.insert(keys,key) end end
                return rewrite_mode=='ERROR' and 1000001 or 0,keys
            end
            local valid=isvalid
            isvalid=function(value) if backupGone and (value==rewrite_owner or value==rewrite_manager) then return false end;return valid(value) end
            function startBackup()
                rewrite_manager:LoadAndBootstrap()
                if rewrite_manager._T.pendingBootstrapCommit~=nil then rewrite_manager:ScheduleBootstrapRecovery() end
            end
            function backupCounts()
                local reads,writes=0,0
                for _,io in ipairs(backupIO) do if io.kind=='GET' then reads=reads+1 else writes=writes+1 end end
                return reads,writes
            end
            function assertScoped()
                assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_manager.LoadComplete)
                assert(not rewrite_manager.UnsafeSession and not rewrite_manager._T.protectedShell and rewrite_kicks==0)
                assert(rewrite_coordinator:GetBlockedDomains().RunHistory~=nil)
                assert(rewrite_coordinator:GetBlockedDomains().Resources==nil)
                assert(not rewrite_coordinator:CanWriteDomains({'RunHistory'}))
                assert(rewrite_coordinator:CanWriteDomains({'Resources'}))
                assert(rewrite_durable.RunHistory==rewrite_original.RunHistory)
            end
            function failManifestRead()
                backupFault=function(kind,key) if kind=='GET' and string.sub(key,1,9)=='recovery:' then return 1000006 end end
            end
        ''')

    def test_normal_path_retains_copy_count_and_released_manifest_shape(self):
        self.lua.execute('''
            startBackup()
            assert(rewrite_manager.RequestReady and rewrite_writes==1 and rewrite_kicks==0)
            local reads,writes=backupCounts()
            assert(reads==20 and writes==17,reads..':'..writes)
            assert(rewrite_manager._T.pendingBootstrapCommit==nil)
            local manifest=_HttpService:JSONDecode(rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId])
            assert(manifest.schemaVersion==1 and manifest.complete and #manifest.entries==16 and #manifest.roots==13)
            assert(_PersistenceRecoveryLogic:ReadSnapshot({storage=rewrite_storages['rewrite-profile']},manifest).ok)
        ''')

    def test_transient_read_keeps_ready_scoped_raw_and_independent_dirty_progress(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped()
            assert(rewrite_writes==0 and backupFaultHits==1)
            local pending=rewrite_manager._T.pendingBootstrapCommit;local frozen=copy(pending.values)
            local resource=rewrite_components['script.PlayerResourceComponent']
            resource.PayloadJson=resource.PayloadJson..' '
            rewrite_coordinator.DomainGenerations.Resources=7;rewrite_coordinator.SavedDomainGenerations.Resources=3
            local dirty=resource.PayloadJson;local reads=rewrite_reads
            backupFault=nil;fireBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager._T.pendingBootstrapCommit==nil)
            assert(rewrite_writes==1 and rewrite_reads==reads,'full account reloaded')
            assert(resource.PayloadJson==dirty and rewrite_coordinator.DomainGenerations.Resources==7 and rewrite_coordinator.SavedDomainGenerations.Resources==3)
            assert(rewrite_coordinator:GetBlockedDomains().RunHistory==nil)
            for key,raw in pairs(frozen) do assert(rewrite_durable[key]==raw) end
        ''')

    def test_copy_ack_loss_confirms_same_key_without_duplicate_write_or_guid(self):
        self.lua.execute('''
            local first=true
            backupFault=function(kind,key,raw)
                if first and kind=='SET' and string.sub(key,1,14)=='recovery-data:' then
                    first=false;rewrite_durable[key]=raw;return 1000001
                end
            end
            startBackup();assertScoped()
            local pending=rewrite_manager._T.pendingBootstrapCommit
            local manifest=pending.context.recoveryPlan.manifestRaw;local guids=guidCount()
            fireBootstrap()
            local reads,writes=backupCounts()
            assert(reads==20 and writes==17 and rewrite_writes==1)
            assert(guidCount()==guids and rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId]==manifest)
        ''')

    def test_absent_unique_copy_replays_frozen_bytes_after_readback(self):
        self.lua.execute('''
            local failed=false
            backupFault=function(kind,key,raw) if not failed and kind=='SET' then failed=true;return 1000005 end end
            startBackup();assertScoped()
            local pending=rewrite_manager._T.pendingBootstrapCommit;local entry=pending.context.recoveryPlan.manifest.entries[1]
            local original=pending.context.recoveryPlan.graph.values[entry.sourceKey];local guids=guidCount()
            assert(timers[rewrite_manager.LoadRetryTimerId].delay==60)
            fireBootstrap();assert(rewrite_writes==0)
            pending.context.originalPayloads={} -- the captured plan remains authoritative after its input table changes
            fireBootstrap()
            assert(rewrite_manager._T.pendingBootstrapCommit==nil and rewrite_writes==1 and guidCount()==guids)
            assert(rewrite_durable[entry.backupKey]==original)
            local _,writes=backupCounts();assert(writes==18)
        ''')

    def test_write_error_and_confirmation_read_error_keep_separate_native_provenance(self):
        self.lua.execute('''
            local copied=nil;local failedRead=false
            backupFault=function(kind,key,raw)
                if copied==nil and kind=='SET' then copied=key;rewrite_durable[key]=raw;return 1000001 end
                if key==copied and kind=='GET' and not failedRead then failedRead=true;return 1000006 end
            end
            startBackup();assertScoped();fireBootstrap()
            local event=backupEvents[#backupEvents]
            assert(event.code=='BACKUP_VERIFY_FAILED' and event.nativeWriteCode==1000001 and event.confirmationReadCode==1000006)
            assert(event.failureLocation=='Shared/Persistence/PlayerBootstrapCommitSupportLogic.mlua:NoteBackupFailure')
            fireBootstrap()
            assert(rewrite_manager._T.pendingBootstrapCommit==nil and rewrite_writes==1 and rewrite_kicks==0)
        ''')

    def test_source_read_retry_revisits_failed_reference_without_recopying_roots(self):
        self.lua.execute('''
            backupFault=function(kind,key) if kind=='GET' and key=='manual-replay:stored-run-2' then return 1000004 end end
            startBackup();assertScoped();assert(rewrite_writes==0)
            local pending=rewrite_manager._T.pendingBootstrapCommit
            assert(pending.backupNativeCode==1000004 and pending.backupStage=='SOURCE_READ')
            local before=guidCount();backupFault=nil;fireBootstrap()
            assert(rewrite_writes==1 and guidCount()==before+1)
            local manifest=_HttpService:JSONDecode(rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId])
            assert(#manifest.entries==16)
        ''')

    def test_manifest_ack_loss_confirms_frozen_manifest_without_recopy(self):
        self.lua.execute('''
            backupFault=function(kind,key,raw) if kind=='SET' and string.sub(key,1,9)=='recovery:' then rewrite_durable[key]=raw;return 1000001 end end
            startBackup();assertScoped()
            local reads,writes=backupCounts();assert(reads==20 and writes==17)
            fireBootstrap()
            local afterReads,afterWrites=backupCounts()
            assert(afterReads==reads+1 and afterWrites==writes and rewrite_writes==1)
        ''')

    def test_deterministic_copy_conflict_stops_and_preserves_original(self):
        self.lua.execute('''
            backupFault=function(kind,key,raw) if kind=='SET' then rewrite_durable[key]='conflicting bytes';return 1000001 end end
            startBackup();assertScoped();fireBootstrap()
            local pending=rewrite_manager._T.pendingBootstrapCommit
            assert(pending.requiresRepair and pending.backupCode=='BACKUP_VERIFY_MISMATCH')
            assert(rewrite_manager.LoadRetryTimerId==0 and rewrite_writes==0 and rewrite_kicks==0)
            assert(rewrite_durable.RunHistory==rewrite_original.RunHistory)
        ''')

    def test_manifest_timeout_absence_never_replays_stable_pointer_and_accepts_late_original(self):
        self.lua.execute('''
            backupFault=function(kind,key,raw) if kind=='SET' and string.sub(key,1,9)=='recovery:' then return 1000004 end end
            startBackup();assertScoped()
            local pending=rewrite_manager._T.pendingBootstrapCommit
            local manifest=pending.context.recoveryPlan.manifestRaw
            local _,writes=backupCounts()
            for i=1,3 do fireBootstrap();local _,after=backupCounts();assert(after==writes and rewrite_writes==0) end
            local event=backupEvents[#backupEvents]
            assert(event.code=='BACKUP_MANIFEST_UNCERTAIN' and event.nativeWriteCode==1000004 and event.confirmationReadCode==1000002)
            assert(rewrite_manager.RequestReady and rewrite_manager._T.pendingBootstrapCommit==pending)
            rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId]=manifest
            fireBootstrap()
            assert(rewrite_writes==1 and rewrite_manager._T.pendingBootstrapCommit==nil)
        ''')

    def test_flag_off_before_first_manifest_submission_resumes_without_false_unknown(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped()
            backupFault=function(kind,key)
                local plan=rewrite_manager._T.pendingBootstrapCommit.context.recoveryPlan
                if kind=='GET' and plan.manifest~=nil and key==plan.manifest.entries[#plan.manifest.entries].backupKey then
                    flags.RESILIENCE_ROLLFORWARD_ENABLED=false
                end
            end
            fireBootstrap()
            local pending=rewrite_manager._T.pendingBootstrapCommit
            assert(pending.context.recoveryPlan.phase=='MANIFEST_WRITE' and rewrite_writes==0)
            assert(rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId]==nil)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;backupFault=nil;fireBootstrap()
            assert(rewrite_writes==1 and rewrite_manager._T.pendingBootstrapCommit==nil)
        ''')

    def test_flags_pause_new_checks_and_replay_without_reopening_writer(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped()
            local reads,writes=backupCounts();flags.RESILIENCE_RECHECK_ENABLED=false
            fireBootstrap();local r,w=backupCounts();assert(r==reads and w==writes and rewrite_writes==0)
            flags.RESILIENCE_RECHECK_ENABLED=true;flags.RESILIENCE_ROLLFORWARD_ENABLED=false
            rewrite_manager:ScheduleBootstrapRecovery();backupFault=nil;fireBootstrap()
            local _,paused=backupCounts();assert(paused==writes and rewrite_writes==0)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;fireBootstrap();fireBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_writes==1 and rewrite_manager._T.pendingBootstrapCommit==nil)
        ''')

    def test_owner_leave_during_backup_never_submits_account(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped()
            backupFault=function(kind,key) if kind=='GET' then backupGone=true;return 1000002 end end
            fireBootstrap()
            assert(rewrite_writes==0 and rewrite_durable.RunHistory==rewrite_original.RunHistory and rewrite_kicks==0)
        ''')

    def test_failed_timer_registration_recovers_from_actual_frame_without_io_or_new_intent(self):
        for failure in ('ZERO', 'THROW'):
            with self.subTest(failure=failure):
                self.setUp()
                self.lua.globals().timerFailure = failure
                self.lua.execute('''
                    local register=_TimerService.SetTimerOnce
                    local attempts=0
                    _TimerService.SetTimerOnce=function()
                        attempts=attempts+1
                        if timerFailure=='THROW' then error('synthetic native timer registration failure') end
                        return 0
                    end
                    -- Only the unrelated daily-telemetry interval is a port; OnUpdate and recovery are actual.
                    rewrite_manager.GetOperationsPolicy=function() return {ACCOUNT_ACTIVITY_SECONDS=600} end
                    failManifestRead();startBackup();assertScoped()
                    assert(rewrite_manager.LoadRetryTimerId==0 and attempts>0)
                    local pending=rewrite_manager._T.pendingBootstrapCommit
                    local reads,writes=backupCounts();local guids=guidCount();local accountReads=rewrite_reads
                    for i=1,6 do rewrite_manager:OnUpdate(1/60) end
                    local nextReads,nextWrites=backupCounts()
                    assert(nextReads==reads and nextWrites==writes and rewrite_writes==0 and rewrite_reads==accountReads)
                    assert(rewrite_manager._T.pendingBootstrapCommit==pending and guidCount()==guids)
                    assertScoped()
                    _TimerService.SetTimerOnce=register;backupFault=nil
                    rewrite_manager:OnUpdate(1/60)
                    local timerId=rewrite_manager.LoadRetryTimerId
                    assert(timerId>0 and timers[timerId]~=nil)
                    rewrite_manager:OnUpdate(1/60)
                    assert(rewrite_manager.LoadRetryTimerId==timerId,'frame registered a duplicate timer')
                    fireBootstrap()
                    assert(rewrite_manager.RequestReady and rewrite_manager._T.pendingBootstrapCommit==nil)
                    assert(rewrite_writes==1 and rewrite_kicks==0)
                ''')

    def test_unknown_account_write_after_backup_keeps_independent_play_and_no_regrant(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped()
            backupFault=nil;rewrite_ack='EMPTY';fireBootstrap()
            assert(rewrite_writes==1 and rewrite_manager.RequestReady and rewrite_manager._T.pendingBootstrapCommit~=nil)
            fireBootstrap()
            assert(rewrite_writes==1 and rewrite_manager.RequestReady and rewrite_manager._T.pendingBootstrapCommit==nil)
        ''')

    def test_raw_or_generation_change_cannot_auto_release_frozen_view(self):
        for fault in ('raw', 'generation'):
            with self.subTest(fault=fault):
                self.setUp()
                self.lua.globals().viewFault=fault
                self.lua.execute('''
                    failManifestRead();startBackup();assertScoped()
                    if viewFault=='raw' then rewrite_history.PayloadJson=rewrite_history.PayloadJson..' '
                    else rewrite_coordinator.DomainGenerations.RunHistory=5 end
                    backupFault=nil;fireBootstrap()
                    assert(rewrite_manager._T.pendingBootstrapCommit.requiresRepair)
                    assert(rewrite_coordinator:GetBlockedDomains().RunHistory~=nil and rewrite_manager.RequestReady)
                ''')

    def test_busy_operation_and_foreign_pending_write_do_not_erase_barrier_or_dirty_state(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped();backupFault=nil
            local reads,writes=backupCounts();rewrite_coordinator.OperationInProgress=true
            fireBootstrap();local r,w=backupCounts();assert(r==reads and w==writes and rewrite_writes==0)
            rewrite_coordinator.OperationInProgress=false
            rewrite_coordinator._T.pendingWriteRecovery={blockedDomains={RunHistory=true}}
            fireBootstrap()
            assert(rewrite_manager._T.pendingBootstrapCommit~=nil and not rewrite_manager._T.pendingBootstrapCommit.requiresRepair)
            assert(rewrite_coordinator:GetBlockedDomains().RunHistory~=nil)
            rewrite_coordinator._T.pendingWriteRecovery=nil;fireBootstrap()
            assert(rewrite_manager._T.pendingBootstrapCommit==nil and rewrite_writes==1)
        ''')

    def test_independent_pending_transaction_keeps_its_barrier_after_backup_release(self):
        self.lua.execute('''
            failManifestRead();startBackup();assertScoped();backupFault=nil
            local other={blockedDomains={Resources=true},values={PlayerCore='independent frozen bytes'}}
            rewrite_coordinator._T.pendingWriteRecovery=other
            fireBootstrap()
            assert(rewrite_manager._T.pendingBootstrapCommit==nil and rewrite_writes==1)
            assert(rewrite_coordinator._T.pendingWriteRecovery==other and other.values.PlayerCore=='independent frozen bytes')
            assert(rewrite_coordinator:GetBlockedDomains().Resources~=nil and rewrite_coordinator:GetBlockedDomains().RunHistory==nil)
        ''')

    def install_released_backup(self):
        source = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Shared/Persistence/PersistenceRecoveryLogic.mlua'], cwd=ROOT).decode('utf-8-sig')
        for name, parameters, body in authored.method_bodies(source):
            names = [item.strip().split()[-1] for item in parameters.split(',') if item.strip()]
            body = authored.lower_continue(authored.lower_compound_assignments(body))
            self.lua.globals()._PersistenceRecoveryLogic[name] = self.lua.eval(
                'function(self' + (',' + ','.join(names) if names else '') + ')\n' + body + '\nend')

    def test_released_preserve_native_cost_and_old_snapshot_reader_match(self):
        self.install_released_backup()
        self.lua.execute('startBackup();assert(rewrite_manager.RequestReady)')
        old_counts = self.lua.eval('backupCounts')()
        self.setUp()
        self.lua.execute('startBackup();assert(rewrite_manager.RequestReady)')
        self.assertEqual(self.lua.eval('backupCounts')(), old_counts)
        self.install_released_backup()
        self.lua.execute('''
            local manifest=_HttpService:JSONDecode(rewrite_durable['recovery:'.._PersistenceRecoveryLogic.ReleaseId])
            local old=_PersistenceRecoveryLogic:ReadSnapshot({storage=rewrite_storages['rewrite-profile']},manifest)
            assert(old.ok and old.values.RunHistory==rewrite_original.RunHistory)
            for key,raw in pairs(rewrite_original) do assert(old.values[key]==raw) end
        ''')

    def test_deferred_login_fact_resumes_once_without_resetting_other_progress(self):
        self.lua.execute('''
            local commit=_PlayerDBManagerComponent.CommitBootstrapWrites
            _PlayerDBManagerComponent.CommitBootstrapWrites=function(self,context,batch)
                local raw=rewrite_components[_PersistenceDomainRegistryLogic:GetDescriptor('GameplayFactOutbox').componentType].PayloadJson
                local encoded=_PersistencePayloadCodecLogic:EncodePayload(raw,_PersistenceDomainRegistryLogic:GetDescriptor('GameplayFactOutbox'))
                self:StageBootstrapWrites(batch,{GameplayFactOutbox=encoded.storedJson},{'GameplayFactOutbox'},'fixture-rewrite')
                batch.validated=true -- This existing validated logical source is unchanged; only the codec-rewrite participant is added.
                return commit(self,context,batch)
            end
            factCount=0
            _AccountLoginHookRegistryLogic.Hooks.LOGIN_FACT.callback=function(owner)
                assert(owner==rewrite_owner and rewrite_manager.RequestReady);factCount=factCount+1
            end
            failManifestRead();startBackup();assertScoped()
            assert(factCount==0 and rewrite_manager._T.bootstrapHookProgress.deferred.LOGIN_FACT)
            backupFault=nil;fireBootstrap()
            assert(factCount==1 and rewrite_manager._T.bootstrapHookProgress.completed.LOGIN_FACT)
            rewrite_manager:ResumeBootstrapWriteRecovery();assert(factCount==1)
        ''')

    def test_unestablished_new_account_cannot_use_returning_partial_activation(self):
        self.lua.execute('''
            -- Exercise the admission boundary directly: no returning-account proof is accepted as NEW.
            local commit=_PlayerDBManagerComponent.CommitBootstrapWrites
            _PlayerDBManagerComponent.CommitBootstrapWrites=function(self,context,batch)
                self._T.bootstrapAccountKind='NEW';return commit(self,context,batch)
            end
            failManifestRead();startBackup()
            assert(not rewrite_manager.RequestReady and not rewrite_manager.LoadSucceeded)
            assert(rewrite_manager._T.pendingBootstrapCommit~=nil and not rewrite_manager._T.pendingBootstrapCommit.scoped)
            assert(rewrite_writes==0 and rewrite_kicks==0)
        ''')

    def test_quarantine_and_terminal_artifact_strings_are_frozen_before_backup_failure(self):
        self.lua.execute('''
            local commit=_PlayerDBManagerComponent.CommitBootstrapWrites
            _PlayerDBManagerComponent.CommitBootstrapWrites=function(self,context,batch)
                -- Explicit stage ports: actual quarantine builder plus one already-frozen terminal artifact.
                batch.quarantineKeys={'Resources'}
                return commit(self,context,batch)
            end
            local artifacts=_PersistenceBootstrapPortLogic._T.workflow.terminalArtifacts
            _PersistenceBootstrapPortLogic._T.workflow.terminalArtifacts=function(physical,batch,context)
                local result=artifacts(physical,batch,context);assert(result.ok)
                local key='legacy-terminal-original:fixture'
                physical.values[key]='{"frozen":true,"unknown":null}'
                table.insert(physical.keys,key);table.insert(result.added,{key=key})
                return result
            end
            failManifestRead();startBackup();assertScoped()
            local pending=rewrite_manager._T.pendingBootstrapCommit;local frozen=copy(pending.values);local quarantine=nil
            for key,raw in pairs(frozen) do
                if string.sub(key,1,24)=='quarantine:presentation:' then quarantine=key;assert(raw==rewrite_original.Resources) end
            end
            assert(quarantine~=nil and pending.absentBefore[quarantine] and pending.absentBefore['legacy-terminal-original:fixture'])
            local before=guidCount();backupFault=nil;fireBootstrap()
            assert(rewrite_writes==1 and guidCount()==before+1) -- only the backup prefix is allocated after its initial read failure
            for key,raw in pairs(frozen) do assert(rewrite_durable[key]==raw) end
            assert(rewrite_durable[quarantine]==rewrite_original.Resources)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
