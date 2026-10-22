"""Promotion close/force-quit recovery through authored login migration and commit.

Runs AccountMigration, DBManager migration staging, bootstrap batch write/outcome and
CharacterData payload boundaries. Prevalidated domain schemas, codec/byte-limit
checks, the typed bootstrap commit workflow (bridged to the batch's one native
transaction) and native atomic storage are explicit ports; this is not Maker/reconnect.

2026-10-21: personality is fixed at character creation and promotions no longer
create a choice. This migration is the compatibility path for choices saved by
earlier builds.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PromotionCloseRecoveryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('AccountMigrationLogic')
        self.h.load_class('CharacterDataComponent', {'Hydrate', 'RestorePayload', 'ReplaceData', 'CreateWorkingCopy'})
        self.h.load_class('PlayerDBManagerComponent', {'MigrateDomainPayloads', 'StageBootstrapWrites', 'CommitBootstrapWrites'})
        self.h.load_class('PersistenceBootstrapWriteBatchLogic', {'NewBatch', 'Stage', 'IsEmpty', 'WriteFrozen', 'BuildCommitOutcome'})
        self.h.load_class('PersistenceAccountLayoutLogic')
        self.h.load_class('MasterDataValueLogic', {'ContainsEveryKey'})
        self.lua.execute('''
            _PersistenceAccountLayoutLogic.EnableBundleMigrations=false
            _PersistenceDomainRegistryLogic.SquadsKey='Squads'
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            -- No domain is isolated in this suite; every migrated key stays writable.
            _PersistenceDomainRegistryLogic.FilterLoadWritable=function(_,_,keys) return keys end
            codecOK=true; storageMode='OK'; writes=0
            _PersistenceDomainRegistryLogic.EncodePayloads=function(_,values,keys)
                if not codecOK then return {ok=false,code='PROBE_REJECTED'} end
                return {ok=true,values=copy(values)}
            end
            _SkillProjectionDomainLogic={FoldLegacyCharacterFragmentBalances=function() return false end}
            components={}
            owner={GetComponent=function(_,name) return components[name] end}
            characters=setmetatable({Entity=owner},{__index=_CharacterDataComponent})
            -- These fixture payloads have already passed each domain's unrelated schema migration.
            characters.MigrateToCurrent=function() return {ok=true,changed=false} end
            components['script.CharacterDataComponent']=characters
            for name,key in pairs({PlayerResourceComponent='Resources',PlayerInventoryComponent='Inventory',
                SquadDataComponent='Squads',PendingJobComponent='PendingJobs',PlayerRunStateComponent='ActiveRun'}) do
                components['script.'..name]={
                    Hydrate=function(self,raw) self.PayloadJson=raw end,
                    GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
                    MigrateToCurrent=function() return {ok=true,changed=false} end,
                    CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end}
            end
            components['script.PlayerSaveCoordinatorComponent']={BuildByteReport=function() return {overLimitKey=''} end}
            manager=setmetatable({Entity=owner,LoginBootstrapWriteCalls=0},{__index=_PlayerDBManagerComponent})
            -- Recovery storage is a port here; this suite covers personality choice migration/commit.
            -- The typed commit workflow is a port; it runs the batch's one native transaction and outcome.
            manager.CommitBootstrapWrites=function(_,ctx,batch)
                local writer=_PersistenceBootstrapWriteBatchLogic
                if writer:IsEmpty(batch) then return writer:BuildCommitOutcome(batch,0,{},0) end
                local written=writer:WriteFrozen(ctx,batch.values,'bootstrap')
                return writer:BuildCommitOutcome(batch,written.code,written.keys,1)
            end
            manager.GetStorageKeys=function() return {'Resources','Inventory','Squads','PendingJobs','ActiveRun','Characters'} end
            _PersistenceRecoveryLogic={Preserve=function() return {ok=true} end}
            durable={Resources='{"schemaVersion":4}',Inventory='{"schemaVersion":2}',
                Squads='{"schemaVersion":1}',PendingJobs='{"schemaVersion":1}',ActiveRun='{"schemaVersion":1}'}
            durable.Characters=_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,characters={
                {characterId='A',promotion=2,personalityTag='BOLD',appearance={hairRuid='unchanged'},
                    pendingPersonalityChoice={state='PENDING',promotion=2,currentTag='BOLD',candidateTag='KEEN',operationId=''}},
                {characterId='B',promotion=3,personalityTag='KEEN',
                    pendingPersonalityChoice={state='RESOLVED',promotion=3,currentTag='BOLD',candidateTag='KEEN',
                        appliedCandidate=true,operationId='explicit-apply'}},
                {characterId='C',promotion=1,personalityTag='CALM'}
            }})
            context={originalRoots={},storage={TransactSetAndWait=function(_,values)
                writes=writes+1
                if storageMode=='FAIL' then return 1000004,{} end
                local keys={}
                for key,value in pairs(values) do durable[key]=value; table.insert(keys,key) end
                if storageMode=='LOST_ACK' then return 0,{} end
                return 0,keys
            end}}
            function migrateLogin()
                -- This suite isolates promotion-close migration on the direct-key layout.
                -- Rebuild the layout from durable bytes just as a fresh bootstrap read would.
                context.layout={bundles={},confirmed=copy(durable)}
                local payloads=copy(durable)
                local batch=_PersistenceBootstrapWriteBatchLogic:NewBatch()
                local result=manager:MigrateDomainPayloads(payloads,batch)
                if not result.ok then return result,batch end
                -- The full bootstrap's semantic-validator stage is a port, not skipped native validation.
                batch.validated=true
                return manager:CommitBootstrapWrites(context,batch),batch
            end
        ''')

    def test_unclosed_candidate_defaults_to_previous_in_the_bootstrap_transaction(self):
        self.lua.execute('''
            local before=_HttpService:JSONDecode(durable.Characters)
            local result,batch=migrateLogin()
            assert(result.ok and result.transacts==1 and #batch.keys==1 and batch.keys[1]=='Characters')
            local after=_HttpService:JSONDecode(durable.Characters)
            local a=after.characters[1]
            assert(a.personalityTag=='BOLD' and a.pendingPersonalityChoice.state=='RESOLVED')
            assert(a.pendingPersonalityChoice.appliedCandidate==false)
            assert(a.pendingPersonalityChoice.resolutionReason=='CONNECTION_CLOSED')
            assert(a.pendingPersonalityChoice.operationId=='promotion-default-keep:A:2')
            assert(a.appearance.hairRuid==before.characters[1].appearance.hairRuid)
            assert(after.dataVersion==8)
            assert(after.characters[2].personalityTag=='KEEN')
            assert(after.characters[2].pendingPersonalityChoice.operationId=='explicit-apply')
            assert(after.characters[3].pendingPersonalityChoice==nil and writes==1)
        ''')

    def test_failed_write_preserves_durable_choice_and_retry_resolves_once(self):
        self.lua.execute('''
            local before=durable.Characters
            storageMode='FAIL'
            assert(not migrateLogin().ok)
            assert(durable.Characters==before)
            storageMode='OK'
            assert(migrateLogin().ok)
            local after=durable.Characters
            local result=migrateLogin()
            assert(result.ok and result.transacts==0 and durable.Characters==after and writes==2)
        ''')

    def test_lost_ack_reload_keeps_committed_previous_without_another_write(self):
        self.lua.execute('''
            storageMode='LOST_ACK'
            assert(not migrateLogin().ok)
            local after=_HttpService:JSONDecode(durable.Characters)
            assert(after.characters[1].pendingPersonalityChoice.state=='RESOLVED')
            assert(after.characters[1].personalityTag=='BOLD')
            storageMode='OK'
            assert(migrateLogin().ok and writes==1)
        ''')

    def test_codec_refusal_never_commits_and_fresh_login_can_retry(self):
        self.lua.execute('''
            local before=durable.Characters
            codecOK=false
            local result,batch=migrateLogin()
            assert(not result.ok and result.code=='DOMAIN_MIGRATION_CODEC_PROBE_REJECTED')
            assert(#batch.keys==0 and writes==0 and durable.Characters==before)
            codecOK=true
            local retry=migrateLogin()
            assert(retry.ok and writes==1,tostring(retry.code)..':writes='..tostring(writes))
        ''')

    def test_closed_choice_is_final_because_no_resolver_remains(self):
        # 2026-10-21: personality is fixed at creation. A choice saved by an earlier build is closed as KEEP at
        # login and nothing on the server can apply its candidate later.
        self.assertNotIn('ResolvePersonalityChoice',
            (ROOT / 'RootDesk/MyDesk/Facility/Policy/FacilityTrainingPolicyLogic.mlua').read_text(encoding='utf-8'))
        self.lua.execute('''
            assert(migrateLogin().ok)
            local data=_HttpService:JSONDecode(durable.Characters)
            assert(data.characters[1].personalityTag=='BOLD')
            assert(data.characters[1].pendingPersonalityChoice.appliedCandidate==false)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
