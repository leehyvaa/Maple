"""Actual mLua backup/header methods with isolated JSON and user-storage ports.

Host Lua is not Maker, native storage, or an account restore. The registry port
uses two plain JSON roots; production layout expansion and graph validation run.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from lupa.lua54 import LuaRuntime, lua_type
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue

SOURCE = "RootDesk/MyDesk/Shared/Persistence/PersistenceRecoveryLogic.mlua"


class SettlementDraftBackupReferenceRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.inputs = {}
        sources = {
            # f84baa32f split Preserve into a frozen, resumable plan (prepare/gather/copy/verify/publish).
            SOURCE: {"ReadSnapshot", "Preserve", "CollectRootReferences", "CollectReferences", "ReadSource", "Fingerprint",
                "BackupFailure", "BackupRead", "BackupWrite", "PrepareBackupPlan", "GatherBackupPlan",
                "ContinueBackupCopies", "VerifyRetainedBackup"},
            "RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua":
                {"BuildEphemeralHeader", "IsEphemeralHeader", "PrepareRunClaim"},
            "RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua":
                {"SupportBuildEphemeralAutoHeader"},
            "RootDesk/MyDesk/Shared/Common/MasterDataValueLogic.mlua": {"CopyJsonSafe", "CopyValue"},
            "RootDesk/MyDesk/Shared/Storage/ExplorationJournalStorageLogic.mlua": {"IsReference"},
            "RootDesk/MyDesk/Shared/Persistence/ExplorationCheckpointCodecLogic.mlua": {"IsJournalReference"},
            "RootDesk/MyDesk/Shared/Persistence/PersistenceAccountLayoutLogic.mlua": {"Expand", "Anchor", "Groups"},
            "RootDesk/MyDesk/Shared/Storage/SharedEndgameStorageLogic.mlua": {"LoadUserJson"},
            "RootDesk/MyDesk/Exploration/Application/ExplorationSettlementServiceLogic.mlua":
                {"BuildNextSettlementDraftKey"},
            "RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua": {"GetOrderedResourceIds"},
            "RootDesk/MyDesk/Exploration/Domain/ManualRewardSummaryDomainLogic.mlua":
                {"GetOrderedResourceIds", "ValidateRecoveredResources", "ValidateRunRecoveredResources", "EnsureRunRecoveredResourcesForRun",
                    "EnsureRecoveredResources", "CreateRecoveredResources"},
            "RootDesk/MyDesk/Settlement/Policy/SettlementRewardPolicyLogic.mlua": {"BuildRecoveredWallet"},
        }
        for relative, selected in sources.items():
            text = (ROOT / relative).read_text(encoding="utf-8-sig")
            obj = self.lua.table()
            self.lua.globals()["_" + Path(relative).stem] = obj
            for name, params, body in method_bodies(text):
                if name in selected:
                    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
                    obj[name] = self.lua.eval(
                        "function(self" + (", " + ", ".join(names) if names else "") + ")\n"
                        + lower_continue(lower_compound_assignments(body)) + "\nend"
                    )

        def to_python(value):
            if lua_type(value) != "table":
                return value
            items = dict(value.items())
            if items and set(items) == set(range(1, len(items) + 1)):
                return [to_python(items[i]) for i in range(1, len(items) + 1)]
            return {str(k): to_python(v) for k, v in items.items()}

        self.lua.globals()._HttpService = self.lua.table_from({
            "JSONEncode": lambda _, value: json.dumps(to_python(value), separators=(",", ":"), allow_nan=False),
            "JSONDecode": lambda _, raw: self.lua.table_from(json.loads(raw), recursive=True),
        })
        self.lua.execute("""
            function log() end
            function log_warning() end
            _PersistenceRecoveryLogic.ReleaseId='account-bundle-20260924'
            _ExplorationCheckpointCodecLogic.ReferenceKind='LIVE_JOURNAL_V1'
            _ExplorationCheckpointCodecLogic.JournalTailReferenceKind='LIVE_JOURNAL_TAIL_V2'
            Environment={IsPublishedPlay=function()return false end}
            DateTime={UtcNow={Elapsed=1000}}
            _UtilLogic={NewGuid=function()return 'isolated-draft-backup' end}
            _PersistenceDomainRegistryLogic={
                GetStorageKeys=function()return {'ActiveRun','PendingJobs'}end,
                DecodePayloads=function(_,values)return {ok=true,values=values}end}
            backup=_PersistenceRecoveryLogic
            function records(revision)
                revision=revision or ':r1'
                local manualKey='manual-settlement-draft:manual-1'..revision
                local autoKey='auto-settlement-draft:auto-1'..revision
                manualData={schemaVersion=1,dataVersion=3,ownerProfileCode='profile-A',
                    version=3,state='FINISHED_UNCLAIMED',run={schemaVersion=1,
                    storageModel='EPHEMERAL_RUN_V1',runId='manual-1',ownerProfileCode='profile-A',
                    version=3,squadId='squad-1',memberIds={'c1','c2','c3'},
                    combat={status='COMPLETE'},settlementDraftStorageKey=manualKey}}
                manualHeader=_PlayerRunStateComponent:BuildEphemeralHeader(
                    manualData,'MANUAL','MANUAL','',1)
                autoHeader=_PendingJobSupportLogic:SupportBuildEphemeralAutoHeader({
                    jobId='auto-1',storageModel='EPHEMERAL_RUN_V1',jobType='AUTO_EXPLORATION',
                    liveAuto=true,state='CLAIMABLE',version=3,
                    snapshot={squadId='squad-1',memberIds={'c1','c2','c3'}},
                    result={status='PENDING'},settlementDraftStorageKey=autoKey})
                manualDraft={schemaVersion=1,runData=manualData}
                autoDraft={schemaVersion=1,jobId='auto-1',
                    run={schemaVersion=1,runId='auto-1',state='FINISHED_UNCLAIMED',
                        combat={status='COMPLETE'},memberIds={'c1','c2','c3'}},
                    frozenSnapshot={schemaVersion=1,runId='auto-1',
                        squadId='squad-1',memberIds={'c1','c2','c3'}},
                    simulation={ok=true,winner='PLAYER'}}
                db={[manualKey]=_HttpService:JSONEncode(manualDraft),
                    [autoKey]=_HttpService:JSONEncode(autoDraft)}
                reads={}; writes={}; failures={}; writeFailure=nil
                storage={GetAndWait=function(_,key)
                    reads[key]=(reads[key] or 0)+1
                    if failures[key] then return failures[key],nil end
                    return db[key] and 0 or 1000002,db[key]
                end,SetAndWait=function(_,key,raw)
                    if writeFailure then return writeFailure end
                    db[key]=raw; table.insert(writes,key);return 0
                end}
                roots={ActiveRun=_HttpService:JSONEncode(manualHeader),
                    PendingJobs=_HttpService:JSONEncode({schemaVersion=1,jobs={AUTO=autoHeader}})}
                context={storage=storage,values={},keys={},visited={}}
                storageContext={storage=storage,originalPayloads=roots}
                return manualKey,autoKey
            end
            function candidate(includeDrafts)
                local values={ActiveRun=roots.ActiveRun,PendingJobs=roots.PendingJobs}
                if includeDrafts then
                    values[manualHeader.run.settlementDraftStorageKey]=db[manualHeader.run.settlementDraftStorageKey]
                    values[autoHeader.settlementDraftStorageKey]=db[autoHeader.settlementDraftStorageKey]
                end
                local manifest={schemaVersion=1,releaseId=backup.ReleaseId,complete=true,
                    roots={'ActiveRun','PendingJobs'},entries={}}
                local copies={}
                for key,raw in pairs(values) do
                    local copyKey='recovery-data:isolated:'..tostring(#manifest.entries+1)
                    copies[copyKey]=raw
                    table.insert(manifest.entries,{sourceKey=key,backupKey=copyKey,
                        bytes=#raw,fingerprint=backup:Fingerprint(raw)})
                end
                local port={GetAndWait=function(_,key)
                    return copies[key] and 0 or 1000002,copies[key]
                end}
                return backup:ReadSnapshot({storage=port},manifest)
            end
            function newLogin()
                -- Preserve freezes one plan per bootstrap context (f84baa32f); a later login starts fresh.
                storageContext={storage=storage,originalPayloads=roots,
                    recoveryIsolatedDomains=storageContext.recoveryIsolatedDomains}
            end
            function refreshRoots()
                roots.ActiveRun=_HttpService:JSONEncode(manualHeader)
                roots.PendingJobs=_HttpService:JSONEncode({schemaVersion=1,jobs={AUTO=autoHeader}})
            end
        """)

    def test_authored_draft_reference_is_collected_for_backup(self):
        for kind in ("manual", "auto"):
            with self.subTest(kind=kind):
                self.lua.execute("""
                    mk,ak=records()
                    header=manualHeader
                """)
                self.lua.execute("header=autoHeader" if kind == "auto" else "")
                result = self.lua.eval("backup:CollectReferences(context,header,0)")
                self.assertTrue(result["ok"])
                key = self.lua.globals().ak if kind == "auto" else self.lua.globals().mk
                self.assertEqual(self.lua.globals().context["values"][key], self.lua.globals().db[key])

    def test_snapshot_graph_rejects_missing_draft_dependency(self):
        self.lua.execute("records()")
        self.assertFalse(self.lua.eval("candidate(false)")["ok"])

    def test_preserve_snapshot_and_retained_manifest_keep_exact_drafts(self):
        self.lua.execute("""
            mk,ak=records()
            local mr,ar=db[mk],db[ak]
            assert(backup:Preserve(storageContext,{'ActiveRun','PendingJobs'}).ok)
            local manifest=_HttpService:JSONDecode(db['recovery:'..backup.ReleaseId])
            assert(#manifest.entries==4 and #writes==5)
            assert(writes[#writes]=='recovery:'..backup.ReleaseId)
            db[mk]=nil; db[ak]=nil
            local result=backup:ReadSnapshot({storage=storage},manifest)
            assert(result.ok and result.requiresExternalReconciliation)
            assert(result.values[mk]==mr and result.values[ak]==ar)
            assert(result.values.ActiveRun==roots.ActiveRun)
            newLogin()
            assert(backup:Preserve(storageContext,{'ActiveRun','PendingJobs'}).retained)
            assert(#writes==5,'retained immutable graph must not be rewritten')
            for i,entry in ipairs(manifest.entries) do
                if entry.sourceKey==mk or entry.sourceKey==ak then
                    local omitted=table.remove(manifest.entries,i)
                    assert(not backup:ReadSnapshot({storage=storage},manifest).ok)
                    table.insert(manifest.entries,i,omitted)
                end
            end
        """)

    def test_absent_source_blocks_manifest_without_writes(self):
        self.lua.execute("""
            mk=records(); db[mk]=nil
            local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs'})
            assert(not result.ok and result.code=='BACKUP_SOURCE_MISSING')
            assert(#writes==0 and db['recovery:'..backup.ReleaseId]==nil)
        """)

    def test_read_failure_is_distinct_from_absent_source(self):
        for code in (1000004, 1000005):
            with self.subTest(code=code):
                self.lua.execute(f"""
                    mk=records(); failures[mk]={code}
                    local result=backup:Preserve(storageContext,{{'ActiveRun','PendingJobs'}})
                    assert(not result.ok and result.code=='BACKUP_SOURCE_READ_FAILED')
                    assert(#writes==0)
                """)

    def test_malformed_key_cannot_read_unrelated_record(self):
        for bad in ("other-record", "manual-settlement-draft:other", "manual-settlement-draft:manual-1:rBAD", True):
            with self.subTest(key=bad):
                self.lua.execute("records()")
                self.lua.globals().badKey = bad
                self.lua.execute("""
                    manualHeader.run.settlementDraftStorageKey=badKey
                    local result=backup:CollectReferences(context,manualHeader,0)
                    assert(not result.ok and result.code=='BACKUP_DRAFT_REFERENCE_INVALID')
                    assert(next(reads)==nil)
                """)

    def test_wrong_owner_wrong_run_and_wrong_job_are_rejected(self):
        for field in ("owner", "run", "job"):
            with self.subTest(field=field):
                self.lua.execute("mk,ak=records()")
                if field == "job":
                    self.lua.execute("autoDraft.jobId='other'; db[ak]=_HttpService:JSONEncode(autoDraft); header=autoHeader")
                else:
                    self.lua.execute(
                        "manualDraft.runData.run." + ("ownerProfileCode" if field == "owner" else "runId")
                        + "='other'; db[mk]=_HttpService:JSONEncode(manualDraft); header=manualHeader"
                    )
                self.lua.execute("""
                    local result=backup:CollectReferences(context,header,0)
                    assert(not result.ok and result.code=='BACKUP_DRAFT_INVALID')
                    refreshRoots(); assert(not candidate(true).ok)
                """)

    def test_stale_identity_header_rejected_without_substituting_latest_revision(self):
        self.lua.execute("""
            mk,ak=records(':r1')
            local exact=db[mk]
            db['manual-settlement-draft:manual-1:r2']='unreferenced newer bytes'
            assert(backup:CollectReferences(context,manualHeader,0).ok)
            assert(context.values[mk]==exact)
            assert(context.values['manual-settlement-draft:manual-1:r2']==nil)
            manualHeader.run.runId='new-run'
            assert(not backup:CollectReferences(context,manualHeader,0).ok)
            autoHeader.jobId='new-job'
            assert(not backup:CollectReferences(context,autoHeader,0).ok)
        """)

    def test_manual_version_guard_remains_with_actual_claim_consumer(self):
        self.lua.execute("""
            mk=records()
            manualDraft.runData.version=2
            db[mk]=_HttpService:JSONEncode(manualDraft)
            assert(backup:CollectReferences(context,manualHeader,0).ok)
            assert(context.values[mk]==db[mk],'backup preserves bytes rather than inventing a new version')
            local runState=_PlayerRunStateComponent
            runState.CreateWorkingCopy=function()return manualHeader end
            runState.CreateEphemeralRuntimeWorkingCopy=function()return nil end
            runState.Entity={PlayerComponent={ProfileCode='profile-A'}}
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile=='profile-A');return storage end}
            local result=runState:PrepareRunClaim('profile-A','manual-1',manualHeader.version)
            assert(not result.ok and result.code=='VERSION_CONFLICT')
        """)

    def test_legacy_no_reference_and_completed_headers_remain_compatible(self):
        self.lua.execute("""
            records('')
            assert(backup:CollectReferences(context,manualHeader,0).ok)
            assert(backup:CollectReferences(context,autoHeader,0).ok)
            assert(#context.keys==2,'unrevisioned terminal keys are authored by leave fences')
            for _,empty in ipairs({'',false}) do
                records()
                manualHeader.run.settlementDraftStorageKey=empty==false and nil or empty
                autoHeader.settlementDraftStorageKey=empty==false and nil or empty
                if empty==false then
                    manualHeader.run.settlementDraftStorageKey=nil
                    autoHeader.settlementDraftStorageKey=nil
                end
                manualHeader.state='CLAIMED'; manualHeader.run.state='CLAIMED'
                manualHeader.run.settlement={state='COMPLETE'}
                autoHeader.state='SETTLEMENT'; autoHeader.result={status='COMPLETE'}
                refreshRoots()
                assert(candidate(false).ok)
                assert(next(reads)==nil,'snapshot-only must never fetch live records')
            end
        """)

    def prepare_manual_claim(self):
        self.lua.execute("""
            local runState=_PlayerRunStateComponent
            runState.CreateWorkingCopy=function()return manualHeader end
            runState.CreateEphemeralRuntimeWorkingCopy=function()return nil end
            runState.Entity={PlayerComponent={ProfileCode='profile-A'}}
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile=='profile-A');return storage end}
            _ExplorationRunQueryLogic={IsPlayerTerminalForSettlement=function()return true end}
            claimResult=runState:PrepareRunClaim('profile-A','manual-1',manualHeader.version)
        """)
        return self.lua.globals().claimResult

    def test_manual_claim_rejects_unknown_draft_schema_without_mutating_bytes(self):
        for target in ('manualDraft', 'manualDraft.runData', 'manualDraft.runData.run'):
            for version in ('2', 'nil', "'1'"):
                with self.subTest(target=target, version=version):
                    self.lua.execute("""
                        mk=records(); originalHeader=roots.ActiveRun
                    """ + target + '.schemaVersion=' + version + """
                        db[mk]=_HttpService:JSONEncode(manualDraft);originalDraft=db[mk]
                    """)
                    result = self.prepare_manual_claim()
                    self.assertFalse(result.ok)
                    self.assertEqual(result.code, 'SETTLEMENT_DRAFT_INVALID')
                    self.lua.execute("""
                        assert(db[mk]==originalDraft and #writes==0)
                        assert(_HttpService:JSONEncode(manualHeader)==originalHeader)
                    """)

    def test_manual_claim_reads_v1_revisioned_and_legacy_drafts_after_reload(self):
        for revision in ('', ':r1', ':r2'):
            with self.subTest(revision=revision):
                self.lua.globals().draftRevision = revision
                self.lua.execute("""
                    mk=records(draftRevision)
                    manualDraft.runData.run.manual={state='TIMEOUT',parties={}}
                    manualDraft.runData.run.settlement={state='BLOCKED_INVENTORY',
                        appliedStages={GRANT_GOLD=true},cargo={gold=73,items={{templateId='owned-item'}}}}
                    db[mk]=_HttpService:JSONEncode(manualDraft);originalDraft=db[mk]
                    manualHeader=_HttpService:JSONDecode(roots.ActiveRun)
                """)
                result = self.prepare_manual_claim()
                self.assertTrue(result.ok)
                self.lua.execute("""
                    assert(claimResult.data.run.settlement.appliedStages.GRANT_GOLD)
                    assert(claimResult.data.run.settlement.cargo.gold==73)
                    assert(claimResult.data.run.settlement.cargo.items[1].templateId=='owned-item')
                    assert(db[mk]==originalDraft and #writes==0)
                """)

    def test_duplicate_nested_and_cyclic_references_are_bounded(self):
        self.lua.execute("""
            mk=records()
            local replayKey='battle-replay:draft-test'
            local replay='{"schemaVersion":1,"replay":{"text":"exact"}}'
            manualDraft.runData.run.pendingBattle={storageKey=replayKey}
            db[replayKey]=replay; db[mk]=_HttpService:JSONEncode(manualDraft)
            assert(backup:CollectReferences(context,{first=manualHeader,second=manualHeader},0).ok)
            assert(#context.keys==2 and reads[mk]==1 and reads[replayKey]==1)
            assert(context.values[replayKey]==replay)
            manualHeader.run.ownerProfileCode='other'
            assert(not backup:CollectReferences(context,manualHeader,0).ok,
                'visited draft must not bypass conflicting owner validation')
            local cycle={}; cycle.self=cycle
            local result=backup:CollectReferences(context,cycle,0)
            assert(not result.ok and result.code=='BACKUP_DEPTH_LIMIT')
        """)

    def test_next_revision_keeps_existing_draft_keys_and_values(self):
        self.lua.execute("""
            local service=_ExplorationSettlementServiceLogic
            local drafts={}
            for _,prefix in ipairs({'manual-settlement-draft:manual-1','auto-settlement-draft:auto-1',
                'manual-settlement-draft:auto:inherited-id'}) do
                for previous,suffix in pairs({['']=':r1',[prefix]=':r1',[prefix..':r1']=':r2',
                    [prefix..':r2']=':r3',[prefix..':r19']=':r20',['another-run:r12']=':r1'}) do
                    drafts[previous]='original receipt and cargo'
                    local key=service:BuildNextSettlementDraftKey(prefix,previous)
                    assert(key==prefix..suffix and key~=previous)
                    assert(drafts[previous]=='original receipt and cargo' and drafts[key]==nil)
                    drafts[previous]=nil
                end
            end
        """)

    def test_malformed_draft_blocks_graph_validation(self):
        for raw in ("not json", '{"schemaVersion":1}', '{"schemaVersion":2,"jobId":"auto-1"}'):
            with self.subTest(raw=raw):
                self.lua.execute("mk,ak=records()")
                self.lua.globals().db[self.lua.globals().mk] = raw
                self.lua.execute("""
                    local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs'})
                    assert(not result.ok and result.code=='BACKUP_DRAFT_INVALID')
                    assert(#writes==0)
                    assert(not candidate(true).ok)
                """)

    def test_copy_failure_never_publishes_manifest(self):
        self.lua.execute("""
            mk,ak=records(); writeFailure=1000004
            local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs'})
            assert(not result.ok and result.code=='BACKUP_COPY_FAILED')
            assert(#writes==0 and db['recovery:'..backup.ReleaseId]==nil)
            assert(db[mk]~=nil and db[ak]~=nil and storageContext.originalPayloads.ActiveRun==roots.ActiveRun)
        """)

    def test_row_73_reference_key_limit_stops_before_read_or_copy(self):
        self.lua.execute("""
            records()
            for i=1,512 do context.keys[i]='already-'..tostring(i) end
            local result=backup:ReadSource(context,'unread-reward-draft')
            assert(not result.ok and result.code=='BACKUP_KEY_LIMIT')
            assert(next(reads)==nil and #writes==0 and #context.keys==512)
            local cycle={};cycle.loop=cycle
            result=backup:CollectReferences(context,cycle,0)
            assert(not result.ok and result.code=='BACKUP_DEPTH_LIMIT' and #writes==0)
        """)

    def test_row_74_existing_invalid_manifest_copy_and_root_are_never_overwritten(self):
        self.lua.execute("""
            for _,kind in ipairs({'future','duplicate_root','missing_copy','fingerprint','missing_root'})do
                local mk,ak=records()
                assert(backup:Preserve(storageContext,{'ActiveRun','PendingJobs'}).ok)
                local key='recovery:'..backup.ReleaseId
                local manifest=_HttpService:JSONDecode(db[key])
                if kind=='future' then manifest.schemaVersion=2
                elseif kind=='duplicate_root' then manifest.roots[2]=manifest.roots[1]
                elseif kind=='missing_copy' then db[manifest.entries[1].backupKey]=nil
                elseif kind=='fingerprint' then manifest.entries[1].fingerprint=0
                else
                    for i,entry in ipairs(manifest.entries)do
                        if entry.sourceKey=='ActiveRun' then table.remove(manifest.entries,i);break end
                    end
                end
                db[key]=_HttpService:JSONEncode(manifest)
                local before=_MasterDataValueLogic:CopyValue(db)
                local count=#writes
                newLogin()
                local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs'})
                assert(not result.ok and #writes==count,'invalid old backup was overwritten')
                for stored,raw in pairs(before)do assert(db[stored]==raw)end
                assert(db[mk]~=nil and db[ak]~=nil and storageContext.originalPayloads.ActiveRun==roots.ActiveRun)
            end
        """)

    def test_isolated_mail_is_copied_without_decoding_other_drafts_still_checked(self):
        self.lua.execute("""
            mk,ak=records()
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()
                return {'ActiveRun','PendingJobs','GeneralMail'} end
            roots.GeneralMail='malformed mail with original bytes'
            storageContext.recoveryIsolatedDomains={GeneralMail='DECODE_FAILED'}
            local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs','GeneralMail'})
            assert(result.ok)
            local manifest=_HttpService:JSONDecode(db['recovery:'..backup.ReleaseId])
            assert(manifest.opaqueDomains.GeneralMail and manifest.dependencyCompleteness=='UNKNOWN')
            local restored=backup:ReadSnapshot({storage=storage},manifest)
            assert(restored.ok and restored.dependencyCompleteness=='UNKNOWN')
            assert(restored.requiresExternalReconciliation)
            assert(restored.values.GeneralMail==roots.GeneralMail)
            assert(restored.values[mk]==db[mk] and restored.values[ak]==db[ak])
            local count=#writes
            newLogin()
            assert(backup:Preserve(storageContext,{'ActiveRun','PendingJobs','GeneralMail'}).retained)
            assert(#writes==count,'retained raw backup must not write again')
            assert(roots.GeneralMail=='malformed mail with original bytes')
        """)

    def test_opaque_root_does_not_waive_valid_roots_missing_reward_draft(self):
        self.lua.execute("""
            mk,ak=records()
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()
                return {'ActiveRun','PendingJobs','GeneralMail'} end
            roots.GeneralMail='broken'
            storageContext.recoveryIsolatedDomains={GeneralMail='DECODE_FAILED'}
            db[mk]=nil
            local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs','GeneralMail'})
            assert(not result.ok and result.code=='BACKUP_SOURCE_MISSING')
            assert(#writes==0,'cannot announce a complete readable reward graph')
        """)

    def test_unisolated_malformed_root_is_not_silently_treated_as_opaque(self):
        self.lua.execute("""
            records()
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()
                return {'ActiveRun','PendingJobs','GeneralMail'} end
            roots.GeneralMail='broken'
            local result=backup:Preserve(storageContext,{'ActiveRun','PendingJobs','GeneralMail'})
            assert(not result.ok and result.code=='BACKUP_DECODE_FAILED')
            assert(#writes==0)
        """)


    def test_cold_claim_rejects_unsupported_embedded_resources_without_touching_draft(self):
        self.lua.execute("""
            mk=records();originalHeader=roots.ActiveRun
            manualDraft.runData.run.manual={state='TIMEOUT',playerPartyId='p',parties={p={
                partyId='p',state='FINISHED_PORT',resourceScore=83,
                recoveredResources={schemaVersion=3,low_ore=113,receipt={operationId='preserve'}}}}}
            db[mk]=_HttpService:JSONEncode(manualDraft);originalDraft=db[mk]
        """)
        result = self.prepare_manual_claim()
        self.assertFalse(result.ok)
        self.assertEqual(result.code, 'RECOVERED_RESOURCE_SCHEMA_INVALID')
        self.lua.execute("""
            assert(db[mk]==originalDraft and #writes==0)
            assert(_HttpService:JSONEncode(manualHeader)==originalHeader)
        """)

    def test_cold_saved_cargo_requires_no_current_grade_and_keeps_source_balance(self):
        self.lua.execute("""
            mk=records()
            manualDraft.runData.run.manual={state='TIMEOUT',playerPartyId='p',parties={p={
                partyId='p',state='FINISHED_PORT',resourceScore=83,
                recoveredResources={schemaVersion=1,low_ore=113,receipt={operationId='preserve'}}}}}
            manualDraft.runData.run.settlement={state='APPLY_INJURIES',cargo={schemaVersion=1,gold=91,
                items={{templateId='owned-item',quantity=2}}},appliedStages={GRANT_RESOURCES=true}}
            _ResourceEconomyCatalogLogic={GetSettlementGrade=function()error('frozen cargo must not read grades')end}
            db[mk]=_HttpService:JSONEncode(manualDraft);originalDraft=db[mk]
        """)
        result = self.prepare_manual_claim()
        self.assertTrue(result.ok)
        self.lua.execute("""
            assert(claimResult.data.run.settlement.cargo.gold==91)
            assert(claimResult.data.run.settlement.cargo.items[1].quantity==2)
            assert(claimResult.data.run.settlement.appliedStages.GRANT_RESOURCES)
            local original=claimResult.data.run.manual.parties.p.recoveredResources
            assert(original.schemaVersion==1 and original.low_ore==113 and original.high_ore==nil)
            assert(original.receipt.operationId=='preserve' and db[mk]==originalDraft and #writes==0)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
