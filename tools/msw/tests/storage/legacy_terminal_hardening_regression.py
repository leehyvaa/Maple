"""Legacy terminal fallback hardening: no converted memory without its write, no login refusal, durable pointer."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import legacy_terminal_migration_regression as base


class LegacyTerminalHardening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.LegacyTerminalMigration.setUpClass()

    @classmethod
    def tearDownClass(cls):
        base.LegacyTerminalMigration.tearDownClass()

    def setUp(self):
        base.LegacyTerminalMigration.setUp(self)
        self.lua.execute('''
            pendingComponent={_T={},Hydrate=function(self,raw)self.PayloadJson=raw end}
            components={['script.PlayerRunStateComponent']=legacyRun,['script.PendingJobComponent']=pendingComponent}
            legacyOwner.GetComponent=function(_,name)return components[name]end
            isolated,blocked,staged={},{},{}
            _PersistenceDomainRegistryLogic={GetDescriptor=function(_,key)
                    return {componentType=key=='ActiveRun' and 'script.PlayerRunStateComponent' or 'script.PendingJobComponent'}end,
                IsLoadIsolated=function(_,owner,key)return isolated[key]~=nil end,
                IsolateForLoad=function(_,owner,key,reason)
                    isolated[key]=reason;blocked.ActiveRun=true;blocked.PendingJobs=true
                    local c=components[key=='ActiveRun' and 'script.PlayerRunStateComponent' or 'script.PendingJobComponent']
                    c._T=c._T or {};c._T.loadIsolationRevision=(c._T.loadIsolationRevision or 0)+1;return true end,
                FilterLoadWritable=function(_,owner,keys)
                    local out={};for _,k in ipairs(keys)do if not blocked[k] then table.insert(out,k)end end;return out end,
                EncodePayloads=function(_,values)return {ok=true,values=values}end}
            _PersistenceBootstrapWriteBatchLogic={Stage=function(_,batch,values,keys)
                for k,v in pairs(values)do staged[k]=v;batch.values[k]=v;table.insert(batch.keys,k)end end}
            indexValue=nil;indexFailure=nil;indexReads=0
            _LegacyTerminalReferenceStorageLogic={Read=function(_,context,keys)
                indexReads=indexReads+1
                if indexFailure then return indexFailure end
                return {ok=true,values={[keys[1]]=indexValue}}end}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return 77 end}
            local manual=_HttpService:JSONDecode(legacyRaw);manual.run.settlement=nil
            retireRaw=_HttpService:JSONEncode(manual)
        ''')

    def test_conversion_dropped_from_the_write_set_returns_to_its_original_behind_a_barrier(self):
        self.lua.execute('''
            legacyRun:Hydrate(retireRaw)
            local values={ActiveRun=retireRaw};local batch={keys={},values={}}
            assert(migration:Stage(legacyOwner,values,batch,{}).changed)
            assert(legacyRun.PayloadJson~=retireRaw and values.ActiveRun~=retireRaw)
            -- A later domain isolation blocks the run; MigrateStages filters it out of the write set.
            blocked.ActiveRun=true;batch.keys=_PersistenceDomainRegistryLogic:FilterLoadWritable(legacyOwner,batch.keys)
            local reverted=migration:RevertUnwritten(legacyOwner,batch,batch.keys,'LEGACY_TERMINAL_DEPENDENCY_UNAVAILABLE')
            assert(reverted.ok and #batch.legacyTerminalArtifacts==0 and #batch.keys==0 and batch.values.ActiveRun==nil)
            assert(legacyRun.PayloadJson==retireRaw and values.ActiveRun==retireRaw,'memory must not keep an unwritten retirement')
            assert(isolated.ActiveRun=='LEGACY_TERMINAL_DEPENDENCY_UNAVAILABLE','scoped repair needs a LEGACY_TERMINAL_ reason')
            -- A plan that stays writable is untouched.
            isolated,blocked={},{};legacyRun:Hydrate(retireRaw);values={ActiveRun=retireRaw};batch={keys={},values={}}
            migration:Stage(legacyOwner,values,batch,{})
            assert(migration:RevertUnwritten(legacyOwner,batch,batch.keys,'X').ok and #batch.legacyTerminalArtifacts==1)
            assert(legacyRun.PayloadJson==batch.legacyTerminalArtifacts[1].value and next(isolated)==nil)
        ''')

    def test_key_limit_defers_to_scoped_repair_instead_of_refusing_every_login(self):
        self.lua.execute('''
            legacyRun:Hydrate(retireRaw)
            local values={ActiveRun=retireRaw,Inventory='INV'};local batch={keys={'Inventory'},values={Inventory='INV'}}
            migration:Stage(legacyOwner,values,batch,{})
            local full={keys={},values={}}
            for i=1,19 do table.insert(full.keys,'key'..i);full.values['key'..i]='old'end
            local result=migration:AddArtifacts(full,batch,{layout={bundles={}},originalPayloads={ActiveRun='PHYSICAL'}})
            assert(not result.ok and result.retryCommit and result.code=='LEGACY_TERMINAL_DEFERRED')
            assert(#full.keys==19,'the refused physical set is not mutated')
            assert(legacyRun.PayloadJson==retireRaw and values.ActiveRun==retireRaw and isolated.ActiveRun=='LEGACY_TERMINAL_KEY_LIMIT')
            assert(#batch.keys==1 and batch.keys[1]=='Inventory' and batch.values.ActiveRun==nil and batch.values.Inventory=='INV')
            -- Scoped plans have no owner on the batch and keep the plain refusal.
            local plan=migration:BuildOrRetire(legacyOwner,'ActiveRun',retireRaw,'copy',{})
            assert(migration:AppendArtifacts(full,{legacyTerminalArtifacts={plan},legacyTerminalIndex={atUtcMs=1}},
                {layout={bundles={}},originalPayloads={ActiveRun='PHYSICAL'}}).code=='LEGACY_TERMINAL_KEY_LIMIT')
        ''')

    def test_commit_retries_once_without_the_deferred_artifacts(self):
        h = self.h
        h.load_class('PlayerBootstrapCommitSupportLogic', {'Commit'})
        self.lua.execute('''
            local prepares,artifactCalls=0,0
            _PersistenceHooksLogic={BuildByteReport=function()return {overLimitKey=''}end}
            _PersistenceBootstrapWriteBatchLogic.IsEmpty=function(_,batch)return #batch.keys==0 end
            _PersistenceBootstrapWriteBatchLogic.BuildCommitOutcome=function()return {ok=true,code='EMPTY'}end
            _PersistenceAccountLayoutLogic={Prepare=function(_,layout,values,keys)prepares=prepares+1
                return {ok=true,keys={'k'},values={k='v'}}end}
            _PersistenceBootstrapPortLogic={TerminalArtifacts=function(_,physical,batch)artifactCalls=artifactCalls+1
                if #(batch.legacyTerminalArtifacts or {})>0 then batch.legacyTerminalArtifacts={};batch.keys={}
                    return {ok=false,code='LEGACY_TERMINAL_DEFERRED',retryCommit=true} end
                return {ok=false,code='LEGACY_TERMINAL_DEFERRED',retryCommit=true}end}
            local manager={_T={}}
            local batch={validated=true,keys={'Inventory'},values={Inventory='x'},legacyTerminalArtifacts={{}}}
            local result=_PlayerBootstrapCommitSupportLogic:Commit(manager,{layout={}},batch)
            assert(result.ok and result.code=='EMPTY' and artifactCalls==1 and batch.legacyTerminalDeferred)
            batch={validated=true,keys={'Inventory'},values={Inventory='x'},legacyTerminalDeferred=true}
            assert(_PlayerBootstrapCommitSupportLogic:Commit(manager,{layout={}},batch).code=='LEGACY_TERMINAL_DEFERRED',
                'a second deferral is a refusal, never a loop')
        ''')

    def test_retirement_needs_a_readable_durable_index_or_stays_isolated(self):
        self.lua.execute('''
            legacyRun:Hydrate(retireRaw)
            indexFailure={ok=false,code='LEGACY_TERMINAL_READ_1000001',transient=true}
            local values={ActiveRun=retireRaw};local batch={keys={},values={}}
            local result=migration:Stage(legacyOwner,values,batch,{})
            assert(result.ok and not result.changed and #batch.legacyTerminalArtifacts==0)
            assert(isolated.ActiveRun=='LEGACY_TERMINAL_READ_1000001' and legacyRun.PayloadJson==retireRaw)
            isolated,blocked,indexFailure={},{},nil;indexValue='{"schemaVersion":2,"entries":[]}'
            batch={keys={},values={}};migration:Stage(legacyOwner,{ActiveRun=retireRaw},batch,{})
            assert(isolated.ActiveRun=='LEGACY_TERMINAL_INDEX_INVALID','a newer index format is never overwritten')
            isolated,blocked={},{};indexValue='{"schemaVersion":1,"entries":[{"copyKey":"quarantine:terminal:old:ActiveRun"}]}'
            batch={keys={},values={}};migration:Stage(legacyOwner,{ActiveRun=retireRaw},batch,{})
            assert(next(isolated)==nil and batch.legacyTerminalIndex.before==indexValue)
            local physical={keys={'ActiveRun'},values={ActiveRun=batch.legacyTerminalArtifacts[1].value}}
            local added=migration:AddArtifacts(physical,batch,{layout={bundles={}},originalPayloads={ActiveRun='PHYSICAL'}})
            assert(added.ok and #_HttpService:JSONDecode(physical.values[migration.IndexKey]).entries==2)
        ''')

    def test_failed_draft_read_isolates_instead_of_failing_login(self):
        self.lua.execute('''
            indexFailure={ok=false,code='LEGACY_TERMINAL_READ_1000001',transient=true}
            local result=migration:Stage(legacyOwner,{PendingJobs=autoPendingRaw},{keys={},values={}},{})
            assert(result.ok,'a storage hiccup on a legacy draft must not become a terminal login failure')
            assert(isolated.PendingJobs=='LEGACY_TERMINAL_READ_1000001' and indexReads==1)
        ''')

    def test_converter_exception_is_isolated_and_duplicate_ids_only_claim_converted_jobs(self):
        self.lua.execute('''
            local convert=migration.ConvertPendingJob
            migration.ConvertPendingJob=function()error('converter defect')end
            local exploded=migration:BuildOrRetire(legacyOwner,'PendingJobs',autoPendingRaw,'boom',{})
            assert(not exploded.ok and exploded.code=='LEGACY_TERMINAL_PLAN_EXCEPTION','our defect never retires user data')
            migration.ConvertPendingJob=convert
            local pending=_HttpService:JSONDecode(autoPendingRaw)
            local foreign=_HttpService:JSONDecode(_HttpService:JSONEncode(pending.jobs['auto:squad-1']))
            foreign.ownerProfileCode='someone-else';pending.jobs['auto:squad-0']=foreign
            local drafts={['auto-settlement-draft:existing']=frozenAutoRaw}
            local plan=migration:BuildOrRetire(legacyOwner,'PendingJobs',_HttpService:JSONEncode(pending),'dup',drafts)
            assert(plan.ok and plan.migratedJobs==1 and #plan.retiredRecords==1,plan.code)
            assert(plan.retiredRecords[1].code=='LEGACY_TERMINAL_AUTO_OWNER')
            local after=_HttpService:JSONDecode(plan.value)
            assert(after.jobs['auto:squad-0']==nil and after.jobs['auto:squad-1'].storageModel=='EPHEMERAL_RUN_V1')
        ''')

    def test_converted_headers_pass_the_bootstrap_backup_reference_check(self):
        self.h.load_class('PersistenceRecoveryLogic', {'CollectReferences', 'ReadSource', 'BackupFailure'})
        self.lua.execute('''
            _DiagnosticLogLogic={BeginStorageObservation=function()end,FinishStorageObservation=function()end}
            _ExplorationJournalStorageLogic={IsReference=function()return false end}
            local db={}
            local storage={GetAndWait=function(_,k)return db[k] and 0 or 1000002,db[k]end}
            local function backup(raw)
                local c={storage=storage,values={},keys={},visited={}}
                return _PersistenceRecoveryLogic:CollectReferences(c,_HttpService:JSONDecode(raw),0)
            end
            local manual=migration:BuildManual(legacyOwner,legacyRaw,'0f0e0d0c-aaaa');assert(manual.ok,manual.code)
            db[manual.draftKey]=manual.draftRaw
            local collected=backup(manual.value);assert(collected.ok,collected.code)
            local auto=migration:BuildPending(legacyOwner,autoPendingRaw,'0f0e0d0c-bbbb',
                {['auto-settlement-draft:existing']=frozenAutoRaw},false)
            assert(auto.ok and #auto.drafts==1,auto.code)
            db[auto.drafts[1].key]=auto.drafts[1].raw
            collected=backup(auto.value);assert(collected.ok,collected.code)
        ''')

    def test_scoped_repair_reconciles_run_locks_once_applied(self):
        self.lua.execute('''
            local plan={copyId='c1',domainKeys={'ActiveRun'},newPayloads={ActiveRun='NEW'},originalPayloads={ActiveRun='OLD'},
                sourceIsolationIdentities={ActiveRun={reason='LEGACY_TERMINAL_STATE',revision=3}},sourceBlockedDomains={},
                physical={keys={'ActiveRun'},values={ActiveRun='NEW'}},artifacts={}}
            local run={PayloadJson='OLD',_T={loadIsolationRevision=3,loadIsolation=true},Hydrate=function(self,raw)self.PayloadJson=raw end,
                GetData=function()return {state='NONE',run={runId=''}}end}
            run._T.legacyTerminalApply={plan=plan,generations={ActiveRun=2},dataGeneration=4,done=false}
            local reconciled,dirty=0,{}
            local characters={ReconcileRunLocks=function(_,active)reconciled=reconciled+1;assert(active.state=='NONE')
                return {ok=true,changed=true}end}
            local manager={_T={loadIsolatedDomains={ActiveRun='LEGACY_TERMINAL_STATE'}},MarkDomainDirty=function(_,k)table.insert(dirty,k)end}
            local save={_T={accountLayout={}},DomainGenerations={},SavedDomainGenerations={}}
            local all={['script.PlayerDBManagerComponent']=manager,['script.PlayerSaveCoordinatorComponent']=save,
                ['script.PlayerRunStateComponent']=run,['script.CharacterDataComponent']=characters}
            local owner={GetComponent=function(_,name)return all[name]end}
            isvalid=function(v)return v~=nil end
            _PersistenceDomainRegistryLogic.CharactersKey='Characters'
            _PersistenceDomainRegistryLogic.LoadIsolationBlockedDomains=function()return {}end
            _PersistenceAccountLayoutLogic={Acknowledge=function()end}
            _PersistenceHooksLogic={SaveCoordinatorState=function()return {blockedDomains={}}end}
            _ResilienceReportLogic={Record=function()end}
            assert(migration:ApplyScopedConfirmed(owner,plan).ok)
            assert(run.PayloadJson=='NEW' and reconciled==1 and #dirty==1 and dirty[1]=='Characters')
            assert(migration:ApplyScopedConfirmed(owner,plan).alreadyApplied and reconciled==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
