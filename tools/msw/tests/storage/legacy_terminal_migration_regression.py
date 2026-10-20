"""Frozen legacy terminal representation migration; no Maker/network/operational DB."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ephemeral_exploration_stage3_regression as stage3
import presentation_repair_rollback_regression as rollback


class LegacyTerminalMigration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rollback.PresentationRepairRollbackRegression.setUpClass()
        cls.measurements = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('DE_LEGACY_TERMINAL_REPORT')
        if report:
            Path(report).write_text(json.dumps({'nativeBillingMeasured': False,
                'creditModel': '2 * sum(max(1, ceil(value UTF-8 bytes / 4000))) for TransactSet',
                'cases': cls.measurements}, indent=2), encoding='utf-8')
        rollback.PresentationRepairRollbackRegression.tearDownClass()

    def setUp(self):
        self.fixture = stage3.EphemeralExplorationStage3Regression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class('ManualExplorationLogic', {'EnsureActivityToken'})
        self.h.load_class('ManualExplorationActivityDomainLogic', {'EnsureActivityToken'})
        for name in ('PersistenceRecordShapeCodecLogic', 'PersistenceAccountLayoutLogic',
                     'PersistenceBootstrapWriteBatchLogic', 'LegacyTerminalMigrationLogic',
                     'ManualRewardSummaryDomainLogic', 'ManualProgressionCargoSupportLogic',
                     'ExplorationRunQueryLogic', 'PlayerRunStateComponent'):
            self.h.load_class(name)
        self.lua.globals().legacyRun = self.fixture._run_state()
        self.lua.globals().legacyData = self.fixture._manual_full_data('FINISHED_UNCLAIMED', 12)
        self.lua.execute('''
            legacyOwner=legacyRun.Entity;legacyOwner.PlayerComponent={ProfileCode='profile'}
            legacyData.run.pendingBattle=nil
            legacyData.run.manual={schemaVersion=1,playerPartyId='player',state='FINISHED',
                parties={player={partyId='player',state='FINISHED_PORT',snapshots={schemaVersion=1},
                    recoveredResources={schemaVersion=2,low_ore=2}}}}
            legacyData.run.settlement={schemaVersion=1,state='CARGO_READY',settlementId='claim:run-1',
                cargo={schemaVersion=1,gold=123,receipt='preserved-receipt'},reportFacts={schemaVersion=1}}
            local raw=_HttpService:JSONEncode(legacyData)
            legacyRaw=string.sub(raw,1,#raw-1)..',"futureNull":null,"futureNumber":1.2300e+12,"futureArray":[]}'
            legacyRun:Hydrate(legacyRaw)
            migration=_LegacyTerminalMigrationLogic
            migrationEnabled=true
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)
                assert(flag=='RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED');return migrationEnabled end}
            frozenAuto={schemaVersion=1,jobId='auto-1',run={schemaVersion=1,runId='auto-1',ownerProfileCode='profile',
                state='FINISHED_UNCLAIMED',memberIds={'c1','c2','c3'},settlement={schemaVersion=1,state='CARGO_READY',
                    settlementId='claim:auto-1',cargo={schemaVersion=1,gold=456,receipt='auto-receipt'}}},
                frozenSnapshot={schemaVersion=1,runId='auto-1',combatants={schemaVersion=1}},
                simulation={ok=true,signature='frozen-signature',run={turn=10},report={schemaVersion=1}}}
            frozenAutoRaw=_HttpService:JSONEncode(frozenAuto)
            frozenAutoRaw=string.sub(frozenAutoRaw,1,#frozenAutoRaw-1)..',"futureNull":null,"futureNumber":1.2300e+12}'
            autoJob={schemaVersion=1,jobId='auto-1',jobType='AUTO_EXPLORATION',state='CLAIMABLE',version=9,
                dungeonId='DUN_LOW_FOREST',rewardMode='STANDARD',settlementId='claim:auto-1',result={status='PENDING'},
                settlementDraftStorageKey='auto-settlement-draft:existing',snapshot={schemaVersion=1,squadId='squad-1',memberIds={'c1','c2','c3'}}}
            autoPendingRaw=_HttpService:JSONEncode({schemaVersion=1,dataVersion=6,jobs={schemaVersion=1,['auto:squad-1']=autoJob}})
        ''')

    def test_frozen_manual_plan_preserves_original_lexical_body_and_identity(self):
        self.lua.execute('''
            assert(legacyRun:ValidatePayload())
            local planned=migration:BuildManual(legacyOwner,legacyRaw,'unique-migration')
            assert(planned.ok and planned.changed,planned.code)
            local draft=_HttpService:JSONDecode(planned.draftRaw).runData
            local header=_HttpService:JSONDecode(planned.value)
            assert(header.version==12 and header.dataVersion==7 and header.run.runId=='run-1')
            assert(header.ownerProfileCode=='profile' and draft.run.ownerProfileCode=='profile')
            assert(draft.run.settlement.cargo.receipt=='preserved-receipt')
            assert(draft.run.storageModel=='EPHEMERAL_RUN_V1' and draft.run.settlementDraftStorageKey==planned.draftKey)
            assert(string.find(planned.draftRaw,'"futureNumber":1.2300e+12',1,true))
            assert(string.find(planned.draftRaw,'"futureNull":null',1,true))
            assert(string.find(planned.draftRaw,'"futureArray":[]',1,true))
            assert(legacyRun.PayloadJson==legacyRaw)
            legacyRun:Hydrate(planned.value);assert(legacyRun:ValidatePayload())
            assert(not migration:BuildManual(legacyOwner,planned.value,'another').changed)
        ''')

    def test_no_simulation_or_grant_is_used_and_unfrozen_unknown_sources_are_refused(self):
        self.lua.execute('''
            _AutoExplorationSimulationLogic={BuildFrozenSimulationResult=function()error('must not simulate')end}
            _SettlementLogic={ResumeAll=function()error('must not grant')end}
            local planned=migration:BuildManual(legacyOwner,legacyRaw,'frozen');assert(planned.ok,planned.code)
            local source=_HttpService:JSONDecode(legacyRaw);source.run.settlement=nil
            local raw=_HttpService:JSONEncode(source);legacyRun:Hydrate(raw)
            assert(migration:BuildManual(legacyOwner,raw,'missing').code=='LEGACY_TERMINAL_FROZEN_SETTLEMENT_REQUIRED')
            source.run.storageModel='FUTURE';raw=_HttpService:JSONEncode(source);legacyRun:Hydrate(raw)
            assert(migration:BuildManual(legacyOwner,raw,'future').code=='LEGACY_TERMINAL_FORMAT')
            assert(legacyRun.PayloadJson==raw)
        ''')

    def test_artifacts_and_opaque_source_are_added_atomically_with_bounds(self):
        self.lua.execute('''
            local plan=migration:BuildManual(legacyOwner,legacyRaw,'unique-migration');assert(plan.ok,plan.code)
            local batch={legacyTerminalArtifacts={plan}}
            local context={layout={bundles={}},originalPayloads={ActiveRun='EXACT-ORIGINAL-PHYSICAL'}}
            local physical={keys={'ActiveRun'},values={ActiveRun=plan.value}}
            local added=migration:AddArtifacts(physical,batch,context);assert(added.ok and #physical.keys==3)
            assert(physical.values[plan.copyKey]=='EXACT-ORIGINAL-PHYSICAL' and physical.values[plan.draftKey]==plan.draftRaw)
            local full={keys={},values={}}
            for i=1,19 do table.insert(full.keys,'key'..i);full.values['key'..i]='old'end
            assert(migration:AddArtifacts(full,batch,context).code=='LEGACY_TERMINAL_KEY_LIMIT')
            assert(#full.keys==19 and full.values[plan.draftKey]==nil)
        ''')

    def test_off_stage_and_ordinary_active_source_produce_no_artifacts(self):
        self.lua.execute('''
            migrationEnabled=false
            local batch={keys={},values={}}
            local isolated=0
            _PersistenceDomainRegistryLogic={IsLoadIsolated=function()return false end,
                IsolateForLoad=function(_,owner,key,reason)
                    assert(key=='ActiveRun' and reason=='LEGACY_TERMINAL_MIGRATION_DISABLED');isolated=isolated+1;return true end}
            local result=migration:Stage(legacyOwner,{ActiveRun=legacyRaw},batch,{})
            assert(result.ok and not result.changed and isolated==1)
            assert(batch.legacyTerminalArtifacts==nil and #batch.keys==0 and legacyRun.PayloadJson==legacyRaw)
            local data=_HttpService:JSONDecode(legacyRaw);data.state='ACTIVE';data.run.state='ACTIVE';data.run.settlement=nil
            local raw=_HttpService:JSONEncode(data);legacyRun:Hydrate(raw)
            local result=migration:BuildManual(legacyOwner,raw,'active');assert(result.ok and not result.changed)
        ''')

    def test_dependency_block_keeps_each_legacy_terminal_explicitly_guarded(self):
        self.lua.execute('''
            local manual=_HttpService:JSONDecode(legacyRaw);manual.run.settlement=nil
            local activeRaw=_HttpService:JSONEncode(manual)
            local pending=_HttpService:JSONDecode(autoPendingRaw)
            local job=pending.jobs['auto:squad-1'];job.state='SETTLEMENT';job.settlementDraftStorageKey=nil
            job.snapshotStorageKey='auto-snapshot:archived'
            job.result={status='COMPLETE',snapshotStorageKey=job.snapshotStorageKey,
                settlement={state='COMPLETE',settlementId=job.settlementId,cargo={receipt='completed-receipt'}}}
            local pendingRaw=_HttpService:JSONEncode(pending)
            local components={['script.PlayerRunStateComponent']=legacyRun,
                ['script.PendingJobComponent']={_T={},Hydrate=function(self,raw)self.PayloadJson=raw end}}
            legacyOwner.GetComponent=function(_,name)return components[name]end
            local isolated,blocked={},false
            _PersistenceDomainRegistryLogic={GetDescriptor=function(_,key)
                    return {componentType=key=='ActiveRun' and 'script.PlayerRunStateComponent' or 'script.PendingJobComponent'}end,
                IsLoadIsolated=function(_,owner,key)return isolated[key]end,
                IsolateForLoad=function(_,owner,key,reason)isolated[key]=reason;blocked=true;return true end,
                FilterLoadWritable=function(_,owner,keys)return blocked and {} or keys end,
                EncodePayloads=function()error('dependency-blocked representation must not be staged')end}
            local batch={keys={},values={}};local values={ActiveRun=activeRaw,PendingJobs=pendingRaw}
            local result=migration:Stage(legacyOwner,values,batch,{storage={BatchGetAndWait=function()error('no draft read')end}})
            assert(result.ok and not result.changed and #batch.keys==0)
            assert(isolated.ActiveRun=='LEGACY_TERMINAL_FROZEN_SETTLEMENT_REQUIRED')
            assert(isolated.PendingJobs=='LEGACY_TERMINAL_DEPENDENCY_UNAVAILABLE')
            assert(values.ActiveRun==activeRaw and values.PendingJobs==pendingRaw)
        ''')

    def test_real_a23_cleanup_and_cold_claim_read_the_new_header_and_same_frozen_draft(self):
        self.lua.execute("legacyPlan=migration:BuildManual(legacyOwner,legacyRaw,'rollback');assert(legacyPlan.ok,legacyPlan.code)")
        plan = self.lua.globals().legacyPlan
        header_raw, draft_raw, draft_key = plan.value, plan.draftRaw, plan.draftKey
        old_root = rollback.PresentationRepairRollbackRegression.old_root
        with patch.object(rollback.harness_module, 'ROOT', old_root):
            old = stage3.EphemeralExplorationStage3Regression()
            old.setUp()
            old.h.load_class('ManualExplorationLogic', {'EnsureActivityToken'})
            old.h.load_class('ManualExplorationActivityDomainLogic', {'EnsureActivityToken'})
            for name in ('PlayerRunStateComponent', 'ExplorationRunQueryLogic',
                         'ManualRewardSummaryDomainLogic', 'ManualProgressionCargoSupportLogic'):
                old.h.load_class(name)
            run = old._run_state()
        old.lua.globals().oldRun = run
        old.lua.globals().headerRaw, old.lua.globals().draftRaw, old.lua.globals().draftKey = header_raw, draft_raw, draft_key
        old.lua.execute('''
            oldRun:Hydrate(headerRaw);assert(oldRun:ValidatePayload())
            local before=oldRun.PayloadJson
            local cleanup=oldRun:PrepareEphemeralDisconnectAbandon()
            assert(cleanup.ok and cleanup.preserved and not cleanup.changed and oldRun.PayloadJson==before)
            draftReads=0
            _SharedEndgameStorageLogic={LoadUserJson=function(_,owner,key)
                assert(key==draftKey);draftReads=draftReads+1;return {ok=true,value=_HttpService:JSONDecode(draftRaw)}end}
            local claim=oldRun:PrepareRunClaim('profile','run-1',12)
            assert(claim.ok and not claim.duplicate and claim.version==12,claim.code)
            assert(claim.data.run.settlement.cargo.receipt=='preserved-receipt' and draftReads==1)
            assert(oldRun.PayloadJson==before)
        ''')

    def test_full_bootstrap_atomic_rewrite_and_real_a23_account_reload_preserve_all_other_domains(self):
        fixture = rollback.PresentationRepairRollbackRegression()
        case = fixture.make_case(fixture.copied_domains())
        for name in ('LegacyTerminalMigrationLogic', 'ManualExplorationLogic',
                     'ManualExplorationActivityDomainLogic', 'ManualRewardSummaryDomainLogic',
                     'ManualProgressionCargoSupportLogic', 'ExplorationRunQueryLogic', 'PlayerRunStateComponent',
                     'PendingJobSupportLogic'):
            case.h.load_class(name)
        case.lua.globals().terminalInput = self.lua.globals().legacyRaw
        case.lua.globals().withAutoInput = getattr(self, 'with_auto', False)
        case.lua.globals().autoInput = self.lua.globals().autoPendingRaw
        case.lua.globals().autoDraftInput = self.lua.globals().frozenAutoRaw
        case.lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)return flag=='RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED'end}
            local registry=_PersistenceDomainRegistryLogic
            local layout=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,registry:GetStorageKeys())
            local decoded=registry:DecodePayloads(layout.values)
            -- Separate pre-existing codec rewrites from this migration's one-transaction assertion.
            local normalized=registry:EncodePayloads(decoded.values);assert(normalized.ok)
            rewrite_durable=normalized.values
            layout=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,registry:GetStorageKeys())
            local data=_HttpService:JSONDecode(terminalInput)
            data.ownerProfileCode='rewrite-profile';data.run.ownerProfileCode='rewrite-profile'
            local characters=_HttpService:JSONDecode(decoded.values.Characters).characters
            data.run.memberIds={characters[1].characterId,characters[2].characterId,characters[3].characterId}
            terminalRaw=_HttpService:JSONEncode(data)
            local encoded=registry:EncodePayloads({ActiveRun=terminalRaw},{'ActiveRun'})
            local stored=_PersistenceAccountLayoutLogic:Prepare(layout.state,encoded.values,{'ActiveRun'},false)
            assert(stored.ok)
            for key,raw in pairs(stored.values)do rewrite_durable[key]=raw end
            if withAutoInput then
                local pending=_HttpService:JSONDecode(decoded.values.PendingJobs)
                pending.jobs['auto:squad-1']=_HttpService:JSONDecode(autoInput).jobs['auto:squad-1']
                pending.jobs['auto:squad-1'].snapshot.memberIds=copy(data.run.memberIds)
                local draft=_HttpService:JSONDecode(autoDraftInput)
                draft.run.ownerProfileCode='rewrite-profile';draft.run.memberIds=copy(data.run.memberIds)
                local encodedPending=registry:EncodePayloads({PendingJobs=_HttpService:JSONEncode(pending)},{'PendingJobs'})
                local storedPending=_PersistenceAccountLayoutLogic:Prepare(layout.state,encodedPending.values,{'PendingJobs'},false)
                assert(storedPending.ok)
                for key,raw in pairs(storedPending.values)do rewrite_durable[key]=raw end
                rewrite_durable['auto-settlement-draft:existing']=_HttpService:JSONEncode(draft)
            end
            terminalOriginal=copy(rewrite_durable)
            local class=_PlayerRunStateComponent
            local target=rewrite_components['script.PlayerRunStateComponent']
            for _,name in ipairs({'Hydrate','GetData','CreateWorkingCopy','RestorePayload','EnsureEphemeralRuntimeState',
                'IsEphemeralHeader','BuildEphemeralHeader','ValidatePayload','ValidateData','ValidateRunMemberIds','IsNonNegativeInteger'})do
                target[name]=class[name]
            end
            target.CachedJson='';target.CachedData=nil;target.Entity=rewrite_owner
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded,rewrite_manager.LastErrorCode)
            assert(rewrite_writes==1 and #rewrite_batches==1,'header and artifacts need one atomic request')
            assert(rewrite_reads==(withAutoInput and 2 or 1),'only frozen auto reference adds one batch read')
            local header=target:GetData()
            assert(header.run.storageModel=='EPHEMERAL_RUN_V1' and header.version==12 and header.dataVersion==7)
            terminalDraftKey=header.run.settlementDraftStorageKey
            assert(rewrite_durable[terminalDraftKey]~=nil)
            local autoDraftKey=nil
            if withAutoInput then
                local pendingHeader=rewrite_components['script.PendingJobComponent']:GetData().jobs['auto:squad-1']
                assert(pendingHeader.storageModel=='EPHEMERAL_RUN_V1' and pendingHeader.version==9)
                autoDraftKey=pendingHeader.settlementDraftStorageKey
                assert(rewrite_durable[autoDraftKey]==rewrite_durable['auto-settlement-draft:existing'])
            end
            local quarantineCount=0
            for key,raw in pairs(rewrite_durable)do
                if string.sub(key,1,20)=='quarantine:terminal:' then
                    quarantineCount=quarantineCount+1
                    local source=string.match(key,':(PendingJobs)$') or 'ActiveRun'
                    assert(raw==terminalOriginal[source])
                elseif key~='ActiveRun' and key~=terminalDraftKey and key~=autoDraftKey
                    and (not withAutoInput or key~='PendingJobs') then assert(raw==terminalOriginal[key],key)end
            end
            assert(quarantineCount==(withAutoInput and 2 or 1))
            local draft=_HttpService:JSONDecode(rewrite_durable[terminalDraftKey])
            assert(draft.runData.run.settlement.cargo.receipt=='preserved-receipt')
        ''')
        stored = dict(case.lua.globals().rewrite_durable.items())
        old = fixture.make_case(stored, old=True)
        old.lua.execute('rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)')
        self.assertEqual(stored, dict(old.lua.globals().rewrite_durable.items()))
        self.assertEqual(0, old.lua.globals().rewrite_writes)
        new_again = fixture.make_case(stored)
        new_again.lua.execute('rewrite_manager:LoadAndBootstrap();assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)')
        self.assertEqual(stored, dict(new_again.lua.globals().rewrite_durable.items()))
        self.assertEqual(0, new_again.lua.globals().rewrite_writes)
        values = dict(case.lua.globals().rewrite_batches[1].items())
        sizes = sorted(len(value.encode('utf-8')) for value in values.values())
        by_kind = {}
        for key, value in values.items():
            if key.startswith('quarantine:terminal:'):
                kind = 'source-copy:' + key.rsplit(':', 1)[1]
            elif key.startswith('manual-settlement-draft:'):
                kind = 'manual-draft'
            elif key.startswith('auto-settlement-draft:'):
                kind = 'auto-draft'
            else:
                kind = 'account:' + key
            by_kind[kind] = len(value.encode('utf-8'))
        self.measurements.append({'case': 'manual+frozen-auto' if getattr(self, 'with_auto', False) else 'manual',
            'nativeBootstrapBatchGets': int(case.lua.globals().rewrite_reads), 'nativeTransacts': 1,
            'valueBytes': sizes, 'bytesByKind': by_kind, 'keyCount': len(sizes),
            'transactSetCreditsModel': 2*sum(max(1,(n+3999)//4000) for n in sizes),
            'oldReaderWrites': 0})

    def test_full_bootstrap_manual_and_frozen_auto_share_atomic_write_and_old_account_reader(self):
        self.with_auto = True
        self.test_full_bootstrap_atomic_rewrite_and_real_a23_account_reload_preserve_all_other_domains()

    def test_auto_uses_only_exact_frozen_draft_and_completed_receipts_without_simulation(self):
        self.lua.execute('''
            local drafts={['auto-settlement-draft:existing']=frozenAutoRaw}
            local plan=migration:BuildPending(legacyOwner,autoPendingRaw,'auto-migration',drafts)
            assert(plan.ok and plan.changed and #plan.drafts==1,plan.code)
            assert(plan.drafts[1].raw==frozenAutoRaw)
            local header=_HttpService:JSONDecode(plan.value).jobs['auto:squad-1']
            assert(header.version==9 and header.jobId=='auto-1' and header.storageModel=='EPHEMERAL_RUN_V1')
            assert(_PendingJobSupportLogic:SupportValidateEphemeralAutoHeader(header))
            assert(migration:BuildPending(legacyOwner,autoPendingRaw,'missing',{}).code=='LEGACY_TERMINAL_AUTO_FROZEN_INPUT_REQUIRED')
            local wrong=_HttpService:JSONDecode(frozenAutoRaw);wrong.run.ownerProfileCode='other'
            drafts['auto-settlement-draft:existing']=_HttpService:JSONEncode(wrong)
            assert(migration:BuildPending(legacyOwner,autoPendingRaw,'wrong',drafts).code=='LEGACY_TERMINAL_AUTO_OWNER')
            local completed=_HttpService:JSONDecode(autoPendingRaw)
            local job=completed.jobs['auto:squad-1'];job.state='SETTLEMENT';job.settlementDraftStorageKey=nil
            job.snapshotStorageKey='auto-snapshot:archived'
            job.result={status='COMPLETE',snapshotStorageKey=job.snapshotStorageKey,
                settlement={state='COMPLETE',settlementId=job.settlementId,cargo={receipt='completed-receipt'}}}
            local result=migration:BuildPending(legacyOwner,_HttpService:JSONEncode(completed),'completed',{})
            assert(result.ok and result.changed and #result.drafts==0,result.code)
            assert(_HttpService:JSONDecode(result.value).jobs['auto:squad-1'].result.settlement.cargo.receipt=='completed-receipt')
        ''')

    def test_auto_reference_read_is_batched_source_owned_and_transient_is_distinct_from_missing(self):
        self.h.load_class('MasterDataValueLogic', {'ReadStoragePages'})
        self.lua.execute('''
            local calls=0
            local context={storage={BatchGetAndWait=function()error('must read original owner')end},
                sourceStorage={BatchGetAndWait=function(_,keys)
                    calls=calls+1;assert(#keys==1 and keys[1]=='auto-settlement-draft:existing')
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()
                        return {{KeyInfo={Key=keys[1]},Value=frozenAutoRaw}}end}end}}
            local read=migration:ReadPendingDrafts(context,autoPendingRaw)
            assert(read.ok and calls==1 and read.values['auto-settlement-draft:existing']==frozenAutoRaw)
            local active=_HttpService:JSONDecode(autoPendingRaw);active.jobs['auto:squad-1'].state='RUNNING'
            assert(migration:ReadPendingDrafts(context,_HttpService:JSONEncode(active)).ok and calls==1)
            context.sourceStorage.BatchGetAndWait=function()return 1000004,nil end
            assert(migration:ReadPendingDrafts(context,autoPendingRaw).transient)
            context.sourceStorage.BatchGetAndWait=function()return 1000002,nil end
            assert(not migration:ReadPendingDrafts(context,autoPendingRaw).transient)
        ''')

    def test_real_a23_auto_cleanup_and_frozen_settlement_consumption_do_not_resimulate(self):
        self.lua.execute('''autoPlan=migration:BuildPending(legacyOwner,autoPendingRaw,'rollback-auto',
            {['auto-settlement-draft:existing']=frozenAutoRaw});assert(autoPlan.ok,autoPlan.code)''')
        plan = self.lua.globals().autoPlan
        old_root = rollback.PresentationRepairRollbackRegression.old_root
        with patch.object(rollback.harness_module, 'ROOT', old_root):
            old = stage3.EphemeralExplorationStage3Regression()
            old.setUp()
            old.h.load_class('ExplorationSettlementServiceLogic', {'SupportSimulateAutoSettleJob', 'RevertAutoJobToClaimable'})
        old.lua.globals().pendingRaw = plan.value
        old.lua.globals().draftRaw = plan.drafts[1].raw
        old.lua.globals().draftKey = plan.drafts[1].key
        old.lua.execute('''
            local data=_HttpService:JSONDecode(pendingRaw)
            local before=_HttpService:JSONEncode(data)
            local pending={CreateWorkingCopy=function()return data end,ReplaceData=function()error('must preserve')end}
            local cleanup=_PendingJobSupportLogic:SupportPrepareEphemeralDisconnectAbandon(pending)
            assert(cleanup.ok and not cleanup.changed)
            local job=data.jobs['auto:squad-1']
            _AutoExplorationSimulationLogic={BuildFrozenSimulationResult=function()error('no resimulation')end}
            _AutoExplorationLogic={SimulateWithFrozenSnapshot=function()error('no resimulation')end}
            local reads=0
            _SharedEndgameStorageLogic={LoadUserJson=function(_,owner,key)
                reads=reads+1;assert(key==draftKey);return {ok=true,value=_HttpService:JSONDecode(draftRaw)}end}
            local result=_ExplorationSettlementServiceLogic:SupportSimulateAutoSettleJob(
                {GetComponent=function()return nil end},job,job.version,0)
            assert(result.ok and reads==1)
            assert(result.run.settlement.cargo.receipt=='auto-receipt' and result.simulation.signature=='frozen-signature')
            assert(_HttpService:JSONEncode(data)==before)
        ''')

    def scoped_case(self, with_auto=False):
        fixture = rollback.PresentationRepairRollbackRegression()
        case = fixture.make_case(fixture.copied_domains())
        for name in ('LegacyTerminalMigrationLogic', 'ManualExplorationLogic', 'ManualExplorationActivityDomainLogic',
                     'ManualRewardSummaryDomainLogic', 'ManualProgressionCargoSupportLogic', 'ExplorationRunQueryLogic',
                     'PlayerRunStateComponent', 'PendingJobComponent', 'PendingJobSupportLogic'):
            case.h.load_class(name)
        case.lua.globals().terminalInput = self.lua.globals().legacyRaw
        case.lua.globals().autoInput = self.lua.globals().autoPendingRaw
        case.lua.globals().autoDraftInput = self.lua.globals().frozenAutoRaw
        case.lua.globals().withAutoInput = with_auto
        case.lua.execute('''
            scopedEnabled=false
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)return scopedEnabled and
                (flag=='RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED' or flag=='RESILIENCE_LIVE_RELOAD_ENABLED')end}
            local registry=_PersistenceDomainRegistryLogic
            local expanded=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,registry:GetStorageKeys())
            local decoded=registry:DecodePayloads(expanded.values)
            local data=_HttpService:JSONDecode(terminalInput)
            data.ownerProfileCode='rewrite-profile';data.run.ownerProfileCode='rewrite-profile'
            local characters=_HttpService:JSONDecode(decoded.values.Characters).characters
            data.run.memberIds={characters[1].characterId,characters[2].characterId,characters[3].characterId}
            decoded.values.ActiveRun=_HttpService:JSONEncode(data)
            if withAutoInput then
                local pending=_HttpService:JSONDecode(decoded.values.PendingJobs)
                local job=_HttpService:JSONDecode(autoInput).jobs['auto:squad-1']
                job.snapshot.memberIds=copy(data.run.memberIds);pending.jobs['auto:squad-1']=job
                decoded.values.PendingJobs=_HttpService:JSONEncode(pending)
                local draft=_HttpService:JSONDecode(autoDraftInput)
                draft.run.ownerProfileCode='rewrite-profile';draft.run.memberIds=copy(data.run.memberIds)
                autoDraftInput=_HttpService:JSONEncode(draft)
            end
            local encoded=registry:EncodePayloads(decoded.values);assert(encoded.ok)
            rewrite_durable=encoded.values
            if withAutoInput then rewrite_durable['auto-settlement-draft:existing']=autoDraftInput end
            local target=rewrite_components['script.PlayerRunStateComponent']
            for _,name in ipairs({'Hydrate','GetData','CreateWorkingCopy','RestorePayload','EnsureEphemeralRuntimeState',
                'IsEphemeralHeader','BuildEphemeralHeader','ValidatePayload','ValidateData','ValidateRunMemberIds','IsNonNegativeInteger'})do
                target[name]=_PlayerRunStateComponent[name]
            end
            target.Entity=rewrite_owner;target.CachedJson='';target.CachedData=nil
            local pending=rewrite_components['script.PendingJobComponent']
            for _,name in ipairs({'Hydrate','GetData','CreateWorkingCopy','RestorePayload'})do pending[name]=_PendingJobComponent[name]end
            pending.Entity=rewrite_owner;pending.CachedJson='';pending.CachedData=nil
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)
            assert(rewrite_reads==1 and rewrite_writes==0,'OFF guard must not add a native request')
            assert(registry:IsLoadIsolated(rewrite_owner,'ActiveRun') and target:GetData()==nil)
            if withAutoInput then assert(registry:IsLoadIsolated(rewrite_owner,'PendingJobs') and pending:GetData()==nil)end
            scopedEnabled=true
            migration=_LegacyTerminalMigrationLogic
        ''')
        return case

    def test_loaded_scoped_plan_keeps_other_dirty_memory_and_finishes_after_off_idempotently(self):
        case = self.scoped_case()
        case.lua.execute('''
            local mail=rewrite_components['script.GeneralMailComponent']
            local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor('GeneralMail')
            mail=rewrite_components[descriptor.componentType]
            local mailRaw=mail.PayloadJson
            rewrite_coordinator.DomainGenerations.GeneralMail=8;rewrite_coordinator.SavedDomainGenerations.GeneralMail=6
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            local plan=built.plan;assert(#plan.domainKeys==1 and #plan.physical.keys==3)
            assert(migration:ValidateScopedPlan(rewrite_owner,plan,true))
            assert(rewrite_reads==1 and rewrite_writes==0)
            for key,raw in pairs(plan.physical.values)do rewrite_durable[key]=raw end
            scopedEnabled=false;assert(not migration:ValidateScopedPlan(rewrite_owner,plan,true))
            assert(migration:ApplyScopedConfirmed(rewrite_owner,plan).ok)
            local target=rewrite_components['script.PlayerRunStateComponent']
            assert(target:GetData().run.storageModel=='EPHEMERAL_RUN_V1')
            assert(not _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'ActiveRun'))
            assert(mail.PayloadJson==mailRaw and rewrite_coordinator.DomainGenerations.GeneralMail==8
                and rewrite_coordinator.SavedDomainGenerations.GeneralMail==6)
            local changed=target:CreateWorkingCopy();changed.version=13;changed.run.version=13
            target:RestorePayload(_HttpService:JSONEncode(changed));local newer=target.PayloadJson
            assert(migration:ApplyScopedConfirmed(rewrite_owner,plan).alreadyApplied)
            assert(target.PayloadJson==newer)
        ''')

    def test_loaded_scoped_auto_read_is_once_and_tampered_frozen_proof_is_rejected(self):
        case = self.scoped_case(with_auto=True)
        case.lua.execute('''
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            local plan=built.plan;assert(#plan.domainKeys==2 and #plan.physical.keys==6 and rewrite_reads==2)
            assert(migration:ValidateScopedPlan(rewrite_owner,plan,true) and rewrite_reads==2)
            assert(migration:BuildScopedPlan(rewrite_owner).ok and rewrite_reads==2,'same source/revision must reuse frozen read proof')
            local bad=copy(plan);bad.frozenDrafts['auto-settlement-draft:existing']='forged'
            assert(not migration:ValidateScopedPlan(rewrite_owner,bad,true))
            bad=copy(plan);bad.physical.values[bad.physical.keys[1]]='forged'
            assert(not migration:ValidateScopedPlan(rewrite_owner,bad,true))
            assert(rewrite_writes==0)
        ''')

    def test_loaded_scoped_partial_finalize_retries_and_new_generation_survives(self):
        case = self.scoped_case(with_auto=True)
        case.lua.execute('''
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            local plan=built.plan
            for key,raw in pairs(plan.physical.values)do rewrite_durable[key]=raw end
            local layout=_PersistenceAccountLayoutLogic;local acknowledge=layout.Acknowledge
            layout.Acknowledge=function(self,...)acknowledge(self,...);error('injected after acknowledgement')end
            assert(not pcall(function()migration:ApplyScopedConfirmed(rewrite_owner,plan)end))
            local target=rewrite_components['script.PlayerRunStateComponent']
            assert(target:GetData()==nil and _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'ActiveRun'))
            layout.Acknowledge=acknowledge
            assert(migration:ApplyScopedConfirmed(rewrite_owner,plan).ok)
            assert(not _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'PendingJobs'))
            local generation=rewrite_coordinator.DomainGenerations.ActiveRun
            assert(migration:ApplyScopedConfirmed(rewrite_owner,plan).alreadyApplied)
            assert(rewrite_coordinator.DomainGenerations.ActiveRun==generation)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
