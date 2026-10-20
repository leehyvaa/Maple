"""Actual character aggregate and UoW over a protected lexical source; host only."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
from released_owned_catalog_regression import catalog_case


class CharacterItemIsolation(unittest.TestCase):
    def setUp(self):
        self.h,_,load=catalog_case()
        for name in ('PersistenceDomainRegistryLogic','CharacterDataComponent','PersistenceItemIsolationLogic',
                     'CharacterItemWritePolicyLogic','PersistenceUnitOfWorkLogic','ReleasedOwnedReadRecoveryLogic','AccountMigrationLogic'):
            load(name)
        self.lua=self.h.lua
        self.lua.execute('''
            item_enabled=true
            _ResiliencePolicyLogic.IsEnabled=function(_,flag)return item_enabled end
            target=_CharacterDataComponent
            local unique=_UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1]
            function member(id)
                return {characterId=id,templateId='starter',level=1,levelVersion=2,exp=0,overflowExp=0,
                    promotion=0,potential=1,stats={str=1,agi=1,int=1,vit=1,sense=1,luck=1},ability=6,
                    skillSlots={slot1='',slot2='',slot3='',slot4='',slot5=''},uniqueSkillId=unique,
                    uniqueSkillLevel=1,growthPolicy={kind='BALANCED'},injury={severity='NONE',healCompleteAtUtcMs=0},
                    runLockId='',instructorId='',equipmentVersion=0,skillFailStreak=0,skillFragments=0,retired=false}
            end
            local good,bad=member('good'),member('bad')
            assert(target:ValidateCharacter(good),'fixture character invalid')
            bad.ability=-1
            local badJson=_HttpService:JSONEncode(bad)
            protected=string.sub(badJson,1,#badJson-1)..',"unrecognized":{"n":9007199254740993,"null":null,"a":[]}}'
            original='{"schemaVersion":2,"dataVersion":1,"characters":['.._HttpService:JSONEncode(good)..','..protected..'],"appliedOps":{"old":true},"appliedOpOrder":["old"]}'
            peers={['script.CharacterDataComponent']=target,
                ['script.PlayerRunStateComponent']={PayloadJson='{"schemaVersion":1}'},
                ['script.PendingJobComponent']={PayloadJson='{"schemaVersion":1}'}}
            owner={GetComponent=function(_,name)return peers[name]end}
            target.Entity=owner;target:Hydrate(original)
            generations={Characters=4};marks=0;saves=0
            manager={LoadComplete=true,LoadSucceeded=true,
                MarkDomainsDirty=function()marks=marks+1 end,
                SaveDomainsAtomicAndWait=function()saves=saves+1;return true end}
            peers['script.PlayerDBManagerComponent']=manager
            item_savedSaveState=_PersistenceHooksLogic.SaveCoordinatorState
            _PersistenceHooksLogic.SaveCoordinatorState=function()
                return {present=true,domainGenerations=generations,savedDomainGenerations={Characters=4},blockedDomains={}}
            end
            local port=_PersistenceResiliencePortLogic.ResilienceRecoveryPort
            port.itemPrepare=function(o,d,r)return _PersistenceItemIsolationLogic:Prepare(o,d,r)end
            port.itemRead=function(o,d,r,w)return _PersistenceItemIsolationLogic:Read(o,d,r,w)end
            port.itemMerge=function(o,d,a,b,c)return _PersistenceItemIsolationLogic:Merge(o,d,a,b,c)end
            port.itemCanWrite=function(o,k,n)return _PersistenceItemIsolationLogic:CanWrite(o,k,n)end
            port.ownedWrite=function(k,a,b)return _ReleasedOwnedWritePolicyLogic:ValidateRawChange(k,a,b)end
            function prepare()
                local result=_PersistenceItemIsolationLogic:Prepare(owner,'Characters',original)
                assert(result.ok,result.code)
                assert(target:ValidatePayload() and #target:GetData().characters==1)
            end
            function start_unit()
                local u=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=target,domainKey='Characters'}})
                assert(u.ok,u.code);return u
            end
            function change()
                local draft=target:CreateWorkingCopy();draft.dataVersion=draft.dataVersion+1
                draft.characters[1].equipmentVersion=draft.characters[1].equipmentVersion+1
                target:ReplaceData(draft)
            end
        ''')

    def test_healthy_change_preserves_bad_lexeme_and_retained_receipts(self):
        self.lua.execute('''
            prepare();local unit=start_unit();change()
            local committed=_PersistenceUnitOfWorkLogic:Commit(unit,{reason='TEST',deferKeys={'Characters'}})
            assert(committed.ok and committed.deferred and saves==0 and marks==1)
            assert(string.find(target.PayloadJson,protected,1,true))
            assert(target:GetData().characters[1].equipmentVersion==1)
            assert(target:GetData().appliedOps.old and target:GetData().appliedOpOrder[1]=='old')
            item_enabled=false
            local encoded=_PersistenceDomainRegistryLogic:CollectPayloadsResult(owner,{'Characters'})
            assert(encoded.ok,encoded.code)
            local decoded=_PersistenceDomainRegistryLogic:DecodePayloads(encoded.values,{'Characters'})
            assert(decoded.ok and string.find(decoded.values.Characters,protected,1,true))
        ''')

    def test_off_stops_new_partial_write_and_rolls_back_exact_receipts(self):
        self.lua.execute('''
            prepare();local unit=start_unit()
            local draft=target:CreateWorkingCopy();draft.dataVersion=2;draft.appliedOps.new=true
            table.insert(draft.appliedOpOrder,'new');target:ReplaceData(draft)
            item_enabled=false
            local result=_PersistenceUnitOfWorkLogic:Commit(unit,{reason='TEST',deferKeys={'Characters'}})
            assert(not result.ok and result.code=='ITEM_ISOLATION_WRITE_DISABLED')
            assert(marks==0 and saves==0)
            assert(target.PayloadJson==original)
            assert(target:GetData().dataVersion==1 and target:GetData().appliedOps.new==nil)
            assert(#target:GetData().appliedOpOrder==1 and string.find(target.PayloadJson,protected,1,true))
            assert(not pcall(function()change()end))
        ''')

    def test_old_draft_cannot_rebase_after_source_generation_or_revision_changed(self):
        self.lua.execute('''
            prepare();local old=target:CreateWorkingCopy();old.characters[1].exp=2
            change();local raw=target.PayloadJson
            assert(not pcall(function()target:ReplaceData(old)end) and target.PayloadJson==raw)
            local current=target:CreateWorkingCopy();current.characters[1].exp=3;generations.Characters=5
            assert(not pcall(function()target:ReplaceData(current)end) and target.PayloadJson==raw)
        ''')

    def test_unknown_fields_invalid_new_rows_and_escaped_dependencies_fail_closed(self):
        self.lua.execute('''
            peers['script.PendingJobComponent'].PayloadJson=[=[{"characterId":"b\u0061d"}]=]
            assert(not _PersistenceItemIsolationLogic:Prepare(owner,'Characters',original).ok)
            peers['script.PendingJobComponent'].PayloadJson='{}';prepare()
            local draft=target:CreateWorkingCopy();draft.characters[1].ability=-2
            assert(not pcall(function()target:ReplaceData(draft)end))
            assert(target.PayloadJson==original)
            draft=target:CreateWorkingCopy();table.insert(draft.characters,member('new'))
            assert(not pcall(function()target:ReplaceData(draft)end) and target.PayloadJson==original)
        ''')

    def test_normal_account_has_no_partial_state_or_added_storage_calls(self):
        self.lua.execute('''
            local data=_HttpService:JSONDecode(original);table.remove(data.characters,2)
            target:Hydrate(_HttpService:JSONEncode(data));assert(target:ValidatePayload())
            assert(target._T.itemIsolation==nil)
            local unit=start_unit();change()
            assert(_PersistenceUnitOfWorkLogic:Commit(unit,{reason='NORMAL',deferKeys={'Characters'}}).ok)
            assert(marks==1 and saves==0 and target._T.itemIsolation==nil)
        ''')

    def test_live_enable_recovers_only_same_clean_source_without_reload_or_storage(self):
        self.lua.execute('''
            local save={_T={accountLayout={confirmed={Characters=original}},isolatedDomains={}},
                DomainGenerations={Characters=4,GeneralMail=8},SavedDomainGenerations={Characters=4,GeneralMail=7}}
            peers['script.PlayerSaveCoordinatorComponent']=save
            manager.RequestReady=true;manager._T={loadIsolatedDomains={Characters='INVALID',GeneralMail='OTHER'}}
            target._T.loadIsolation=true;target._T.loadIsolationRevision=3
            for _,key in ipairs(_PersistenceDomainRegistryLogic:LoadIsolationBlockedDomains('Characters'))do
                save._T.isolatedDomains[key]='INVALID'
            end
            save._T.isolatedDomains.GeneralMail='OTHER'
            local flags={RESILIENCE_LIVE_RELOAD_ENABLED=true,RESILIENCE_ITEM_ISOLATION_ENABLED=false}
            _ResiliencePolicyLogic.IsEnabled=function(_,key)return flags[key]==true end
            pushes=0;_PersistenceResiliencePortLogic.ResilienceRecoveryPort.notify=function()pushes=pushes+1 end
            assert(not _ReleasedOwnedReadRecoveryLogic:TryRecover(owner).ok and target:GetData()==nil)
            flags.RESILIENCE_ITEM_ISOLATION_ENABLED=true
            save._T.pendingWriteRecovery={};assert(not _ReleasedOwnedReadRecoveryLogic:TryRecover(owner).ok)
            save._T.pendingWriteRecovery=nil
            local recovered=_ReleasedOwnedReadRecoveryLogic:TryRecover(owner);assert(recovered.ok,recovered.code)
            assert(pushes==1 and target.PayloadJson==original and #target:GetData().characters==1)
            assert(manager._T.loadIsolatedDomains.Characters==nil and manager._T.loadIsolatedDomains.GeneralMail=='OTHER')
            assert(save._T.isolatedDomains.Characters==nil and save._T.isolatedDomains.GeneralMail=='OTHER')
            assert(save.DomainGenerations.GeneralMail==8 and save.SavedDomainGenerations.GeneralMail==7)
            assert(marks==0 and saves==0)
        ''')

    def test_catalog_failure_is_not_a_bad_character_and_full_snapshot_off_is_safe(self):
        self.lua.execute('''
            local preflight=_CharacterDomainLogic.PreflightCharacterSkills
            _CharacterDomainLogic.PreflightCharacterSkills=function()return {ok=false,code='CATALOG_NOT_READY'}end
            local failed=_PersistenceItemIsolationLogic:Prepare(owner,'Characters',original)
            assert(not failed.ok and failed.code=='ITEM_ISOLATION_CATALOG_UNAVAILABLE' and target._T.itemIsolation==nil)
            _CharacterDomainLogic.PreflightCharacterSkills=preflight
            prepare();change();local confirmed=target.PayloadJson
            target:RestoreCapturedPayload(original);assert(target.PayloadJson==original)
            item_enabled=false;target:RestoreCapturedPayload(confirmed);assert(target.PayloadJson==confirmed)
            assert(target:GetData().characters[1].equipmentVersion==1 and string.find(target.PayloadJson,protected,1,true))
            assert(marks==0 and saves==0)
        ''')

    def test_existing_migration_rejection_and_registry_validator_install_partial_view(self):
        self.lua.execute('''
            local registry=_PersistenceDomainRegistryLogic
            registry.ReadIsolationState=function()return {blockedDomains={},loadIsolatedDomains={}}end
            local descriptor=registry:GetDescriptor('Characters')
            local descriptors=registry.CachedDescriptors;registry.CachedDescriptors={descriptor}
            assert(registry:HydrateLogical(owner,{Characters=original}))
            assert(target._T.itemIsolation~=nil and #target:GetData().characters==1)
            registry.CachedDescriptors=descriptors
            -- The authored migration rejects an unknown saved skill before normalization; other domains are inert ports.
            local source=_HttpService:JSONDecode(original)
            source.characters[2].ability=6;source.characters[2].skillSlots.slot1='unreleased_corrupt_skill'
            original=_HttpService:JSONEncode(source);target._T.itemIsolation=nil;target:Hydrate(original)
            local payloads={Characters=original}
            for _,key in ipairs({'Resources','Inventory','Squads','PendingJobs','ActiveRun'})do
                local raw='{"schemaVersion":1,"dataVersion":1}'
                payloads[key]=raw
                local peer={PayloadJson=raw,_T={},Hydrate=function(self,value)self.PayloadJson=value end,
                    MigrateToCurrent=function()return {ok=true,changed=false}end,GetData=function()return {}end,
                    CreateWorkingCopy=function()return {}end}
                peers[registry:GetDescriptor(key).componentType]=peer
            end
            local migrated=_AccountMigrationLogic:MigrateDomainPayloads(owner,payloads)
            assert(migrated.ok and migrated.changedCount==0,migrated.code)
            assert(target.PayloadJson==original and target._T.itemIsolation~=nil and #target:GetData().characters==1)
            assert(marks==0 and saves==0)
            change()
            local collected=registry:CollectPayloadsResult(owner,{'Characters'})
            assert(collected.ok,collected.code)
            local decoded=registry:DecodePayloads(collected.values,{'Characters'});assert(decoded.ok,decoded.code)
            assert(string.find(decoded.values.Characters,'unreleased_corrupt_skill',1,true))
        ''')

    def test_lost_native_ack_restores_frozen_full_document_after_item_switch_off(self):
        import storage_credit_integration_regression as storage_ports
        self.lua.execute('''
            item_registry={}
            for _,key in ipairs({'GetStorageKeys','GetDescriptor','CollectPayloadsResult'})do
                item_registry[key]=_PersistenceDomainRegistryLogic[key]
            end
        ''')
        storage_ports.StorageCreditIntegrationRegression.install_coordinator(self)
        for name in ('PersistenceRecoveryStepLogic','PersistenceWriteRecoveryLogic'):
            self.h.load_class(name)
        self.h.load_class('PlayerDBManagerComponent',{'BlockUnsafeSaves','HandleTerminalLoadFailure','CapturePersistenceFailure'})
        self.lua.execute('''
            for key,fn in pairs(item_registry)do _PersistenceDomainRegistryLogic[key]=fn end
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)return peers[name] or resolve(self,name)end
            peers['script.PlayerDBManagerComponent']=manager
            peers['script.PlayerSaveCoordinatorComponent']=coordinator
            target.Entity=owner;manager.Entity=owner;manager.BlockUnsafeSaves=nil
            owner.PlayerComponent.UserId='synthetic-item-user'
            _UtilLogic.ElapsedSeconds=0
            _PersistenceHooksLogic.SaveCoordinatorState=item_savedSaveState
            manager.MarkDomainsDirty=function(_,keys)coordinator:MarkDomainsDirty(keys)end
            manager.SaveDomainsAtomicAndWait=function(_,keys,reason)return coordinator:SaveAtomicKeysAndWait(keys,reason)end
            _TimerService={SetTimerOnce=function()return 1 end,ClearTimer=function()end}
            _ResiliencePolicyLogic.IsEnabled=function(_,key)
                if key=='RESILIENCE_ITEM_ISOLATION_ENABLED'then return item_enabled end
                return true
            end
            _PersistenceIncidentLogic={Begin=function()return 'synthetic-item-incident'end,Notify=function()end,Record=function()end}
            _ResilienceReportLogic={Record=function()end,RecordCounter=function()end,ObserveResponse=function()end}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'Characters'}end
            coordinator:Initialize();prepare()
            local encoded=_PersistenceDomainRegistryLogic:CollectPayloadsResult(owner,{'Characters'});assert(encoded.ok)
            stored.Characters=encoded.values.Characters
            coordinator._T.accountLayout={bundles={},confirmed={Characters=stored.Characters},physicalConfirmed={Characters=stored.Characters}}
            reads=0;storage.BatchGetAndWait=function(_,keys)
                reads=reads+1;local rows={}
                for _,key in ipairs(keys)do if stored[key]~=nil then table.insert(rows,{KeyInfo={Key=key,Version='known'},Value=stored[key]})end end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            local native=storage.TransactSetByInfoAndWait
            storage.TransactSetByInfoAndWait=function(self,values)native(self,values);return 1000001,{}end
            local unit=start_unit();change();local expected=target.PayloadJson
            local result=_PersistenceUnitOfWorkLogic:Commit(unit,{reason='ITEM_CHANGE'})
            assert(not result.ok and writes==1 and reads==0,tostring(result.code)..':'..tostring(writes)..':'..tostring(manager.LastErrorCode)..':'..tostring(coordinator._T.lastWriteFailureReason))
            assert(target.PayloadJson==original and manager.RequestReady)
            local pending=coordinator._T.pendingWriteRecovery;assert(pending~=nil)
            item_enabled=false;_UtilLogic.ElapsedSeconds=pending.nextCheckAt;pending.rounds=1
            coordinator:ResumeWriteRecovery(pending.incidentId)
            assert(coordinator._T.pendingWriteRecovery==nil and target.PayloadJson==expected)
            assert(target:GetData().characters[1].equipmentVersion==1 and string.find(target.PayloadJson,protected,1,true))
            assert(writes==1 and reads==1 and manager.RequestReady)
        ''')

    def test_receipts_created_after_isolation_keep_existing_retention_policy(self):
        self.lua.execute('''
            prepare()
            local draft=target:CreateWorkingCopy();draft.dataVersion=2
            draft.appliedOps.created_after_isolation=true;table.insert(draft.appliedOpOrder,'created_after_isolation')
            target:ReplaceData(draft)
            draft=target:CreateWorkingCopy();draft.dataVersion=3
            draft.appliedOps={replacement=true};draft.appliedOpOrder={'replacement'}
            target:ReplaceData(draft)
            local data=target:GetData()
            assert(data.appliedOps.old and data.appliedOps.replacement)
            assert(data.appliedOps.created_after_isolation==nil)
            assert(#data.appliedOpOrder==2 and data.appliedOpOrder[1]=='old' and data.appliedOpOrder[2]=='replacement')
            assert(string.find(target.PayloadJson,protected,1,true) and marks==0 and saves==0)
        ''')


if __name__=='__main__':unittest.main()
