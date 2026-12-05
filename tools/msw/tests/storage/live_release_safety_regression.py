"""Production mLua with storage doubles; not a Maker or published-world test."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LiveReleaseSafety(unittest.TestCase):
    def setUp(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('OperationalFlagLogic')
        cls.h.load_class('OperationalRequestApplicationLogic')
        cls.h.load_class('PlayerResourceMigrationSupportLogic', {'SupportMigrateToCurrent', 'SupportValidateStoredSettings'})
        cls.h.load_class('SkillGrowthRuleCatalogLogic', {'ParseSkillMasteryRuleData'})
        cls.h.load_class('PlayerDBManagerComponent', {'MigrateBootstrapPayloads', 'LoadAndBootstrap', 'LoadBootstrapStoragePayloads'})
        cls.h.load_class('PersistenceRecoveryLogic')
        cls.h.load_class('PersistenceDomainRegistrySupportLogic')
        cls.h.load_class('PersistenceBootstrapWriteBatchLogic')
        cls.h.load_class('PersistenceDomainRegistryLogic', {'IsolateForLoad', 'IsLoadIsolated',
            'IsOperationUnavailable', 'IsLoginHookUnavailable', 'ReadIsolationState', 'LoadIsolationGroup'})
        cls.h.load_class('SharedStorageLogic', {'ElectInitializer'})
        cls.h.load_class('PaidCrystalReceiptStorageLogic')
        cls.h.load_class('ExplorationCheckpointCodecLogic', {'CollectReferenceKeys'})
        cls.h.load_class('ExplorationCheckpointStorageLogic', {'CollectReferenceKeys'})
        cls.h.load_class('PlayerSaveCoordinatorComponent', {'FlushOnLeave'})

    def test_leave_saves_then_closes_gates_without_session_service(self):
        self.lua.execute('''
            local manager={UnsafeSession=false,RequestReady=true,
                LoadComplete=true,LoadSucceeded=true,IsLoading=false}
            local owner={GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                return nil
            end}
            local coordinator=_PlayerSaveCoordinatorComponent
            coordinator.Entity=owner
            local calls=0
            coordinator.SaveDirtyAndWait=function(_,reason)
                assert(manager.RequestReady and coordinator.Closing and reason=='USER_LEAVE')
                calls=calls+1;return true
            end
            _PersistenceSessionOwnershipLogic=nil
            _DataStorageService={GetUserDataStorage=function()error('no session storage access')end}
            assert(coordinator:FlushOnLeave() and calls==1)
            assert(not manager.RequestReady and not manager.LoadComplete and not manager.LoadSucceeded)
            assert(incidents==nil,'a successful leave save reports nothing')
            incidents={};_PersistenceIncidentLogic={Record=function(_,o,id,operation,native,stage,outcome,detail)
                table.insert(incidents,{operation=operation,stage=stage,outcome=outcome,code=detail.resolution})end}
            manager.UnsafeSession=true
            coordinator.SaveDirtyAndWait=function()return false end
            assert(not coordinator:FlushOnLeave(),'uncertain saves must not report success')
            assert(#incidents==1 and incidents[1].stage=='LEAVE' and incidents[1].outcome=='UNRESOLVED'
                and incidents[1].code=='LEAVE_SAVE_FAILED','a failed last save must reach the incident path')
            _PersistenceIncidentLogic.Record=function()error('reporter down')end
            assert(not coordinator:FlushOnLeave(),'a reporter failure cannot change the leave result')
            manager.UnsafeSession=false
            coordinator.SaveDirtyAndWait=function()error('never save failed load defaults')end
            assert(coordinator:FlushOnLeave(),'a failed load has no data to flush')
        ''')

    def test_native_missing_receipt_and_read_failure_are_distinct(self):
        self.lua.execute('''
            local code,raw=0,nil
            _DataStorageService={GetUserDataStorage=function()return {
                GetAndWait=function()return code,raw end}end}
            local logic=_PaidCrystalReceiptStorageLogic
            local function read()return logic:ReadReceipt('profile','PaidCrystalV1:test')end
            assert(read().ok and read().found==false)
            code=1000002;assert(read().ok and read().found==false)
            code=1000004;assert(not read().ok)
            code=0;raw='';assert(read().found==true,'corrupt stored receipt must not become a new purchase')
            raw='{"purchaseId":"test"}';assert(read().found and read().raw==raw)
        ''')

    def test_bootstrap_delegates_without_custom_session_admission(self):
        self.lua.execute('''
            _PersistenceSessionOwnershipLogic=nil
            _UtilLogic.NewGuid=function()error('no session token allocation')end
            local context,keys,legacy={},{'Core'},{'OldCore'}
            local expected={ok=true,values={Core='original'}}
            local calls=0
            _PersistenceBootstrapWriteBatchLogic={LoadBootstrapStoragePayloads=function(_,c,k,l)
                assert(c==context and k==keys and l==legacy)
                calls=calls+1;return expected
            end}
            local result=_PlayerDBManagerComponent:LoadBootstrapStoragePayloads(context,keys,legacy)
            assert(result==expected and calls==1)
        ''')

    def test_account_session_initializer_is_rejected_before_storage_access(self):
        self.lua.execute('''
            local calls=0
            _DataStorageService={GetSortableDataStorage=function(_,name)
                assert(name=='DE_LIVEOPS_INIT_V1');calls=calls+1
                return {IncreaseAndWait=function()return 0,1 end}
            end}
            local shared=_SharedStorageLogic
            assert(shared:ElectInitializer('DE_ACCOUNT_SESSION_SEEDS_V1','profile').code=='INITIALIZER_NAMESPACE_INVALID')
            assert(calls==0)
            assert(shared:ElectInitializer('DE_LIVEOPS_INIT_V1','operational-flags').ok)
            assert(calls==1,'shared game state still needs atomic initialization')
        ''')

    def test_backup_published_last_and_raw_restoration_candidate(self):
        self.lua.execute('''
            local backup=_PersistenceRecoveryLogic
            local root=_HttpService:JSONEncode({schemaVersion=1,gold=77,pendingBattle={storageKey='battle-replay:1'}})
            local originalReplay='{"schemaVersion":1,"replay":{"text":"original"}}'
            local db={Core=root,['battle-replay:1']=originalReplay}
            local writes=0;local failCopy=false
            local storage={GetAndWait=function(_,key)return db[key] and 0 or 1000002,db[key] end,
                SetAndWait=function(_,key,value)
                    if failCopy then return 1000004 end
                    db[key]=value;writes=writes+1;return 0
                end}
            _PersistenceDomainRegistryLogic={GetStorageKeys=function()return {'Core'}end,
                DecodePayloads=function(_,values)return {ok=true,values=values}end}
            _UtilLogic={NewGuid=function()return 'backup-test' end}
            local context={storage=storage,originalPayloads={Core=root},requiredRoots={'Core'}}
            failCopy=true
            assert(not backup:Preserve(context,{'Core'}).ok)
            assert(db['recovery:'..backup.ReleaseId]==nil and db.Core==root)
            failCopy=false
            -- f84baa32f: an uncertain copy write is read back before a same-byte replay; its absence is
            -- pending (retryable), never success, and the manifest is still not published.
            local pending=backup:Preserve(context,{'Core'})
            assert(not pending.ok and pending.code=='BACKUP_COPY_PENDING' and pending.retryable, tostring(pending.code))
            assert(db['recovery:'..backup.ReleaseId]==nil and db.Core==root and writes==0)
            assert(backup:Preserve(context,{'Core'}).ok)
            local manifest=_HttpService:JSONDecode(db['recovery:'..backup.ReleaseId])
            assert(#manifest.entries==2 and writes==3)
            db.Core='changed';db['battle-replay:1']=nil
            local restored=backup:ReadSnapshot(context,manifest)
            assert(restored.ok and restored.values.Core==root)
            assert(restored.values['battle-replay:1']==originalReplay)
            assert(restored.requiresExternalReconciliation)
            local omitted=table.remove(manifest.entries)
            assert(not backup:ReadSnapshot(context,manifest).ok,'missing referenced copy must fail')
            table.insert(manifest.entries,omitted)
            manifest.complete=false
            assert(not backup:ReadSnapshot(context,manifest).ok)
            manifest.complete=true
            manifest.schemaVersion=2
            assert(not backup:ReadSnapshot(context,manifest).ok)
            manifest.schemaVersion=1
            manifest.roots={}
            assert(not backup:ReadSnapshot(context,manifest).ok)
            manifest.roots={'Core'}
            context.requiredRoots={'Core','Inventory'}
            assert(not backup:ReadSnapshot(context,manifest).ok)
            context.requiredRoots={'Core'}
            assert(backup:Preserve(context,{'Core'}).ok and writes==3)
            -- f84baa32f: one load context resumes its frozen plan; a later login (fresh context) re-reads and
            -- verifies the retained release manifest instead of overwriting it.
            local function relogin() return {storage=storage,originalPayloads={Core=root},requiredRoots={'Core'}} end
            assert(backup:Preserve(relogin(),{'Core'}).ok and writes==3)
            db[manifest.entries[1].backupKey]=nil
            assert(not backup:Preserve(relogin(),{'Core'}).ok)
            assert(writes==3,'a damaged retained backup is never replaced')
        ''')

    def test_flags_peer_reconcile_and_failed_reads(self):
        self.lua.execute('''
            local prototype = _OperationalFlagLogic
            local function instance()
                local x = {Values={}, StorageName='flags', StateKey='state', CatalogRevision=0,
                    StorageRevision=0, RefreshGeneration=0, RefreshInProgress=false,
                    HighestHintRevision=0, CommittedOffRevisions={}, ApplicationEvidence={},
                    LastVerifiedAt=0, AccDelta=0, ReconcileIntervalSeconds=30, MaxVerifiedAgeSeconds=60}
                return setmetatable(x, {__index=prototype})
            end
            local db, fail, stale = {}, false, false
            _DataStorageService={GetSortableDataStorage=function()return {IncreaseAndWait=function()return 0,1 end}end}
            _LiveOpsCatalogLogic={Revision=1, Flags={OBJECTIVES_ENABLED={valueType='boolean',
                defaultValue='true', enabled=true}}, EnsureLoaded=function()return true end}
            _SharedStorageLogic={ElectInitializer=function()return {ok=true}end, Get=function(_,name,key)
                return {ok=not fail, stale=stale, value=db[key] or ''}
            end, SetOnce=function(_,name,key,value)db[key]=value;return {ok=true}end,
            CompareAndSwap=function(_,name,key,expected,value)
                if (db[key] or '')~=expected then return {ok=false, conflict=true} end
                db[key]=value; return {ok=true}
            end}
            _LiveOpsOverrideSupportLogic={NotifyFlagRevision=function()end}
            local a,b=instance(),instance()
            a:RefreshCatalog(); b:RefreshCatalog()
            assert(b:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            assert(a:SetValue('OBJECTIVES_ENABLED','false'))
            b:OnUpdate(b:GetPolicy().FLAG_RECONCILE_SECONDS)
            assert(not b:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            assert(a:SetValue('OBJECTIVES_ENABLED','true'))
            fail=true; b:RefreshCatalog()
            assert(not b:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            local cold=instance(); cold:RefreshCatalog()
            assert(not cold:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            fail=false; stale=true; cold:RefreshCatalog()
            assert(not cold:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            stale=false; cold:RefreshCatalog()
            assert(cold:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            _LiveOpsCatalogLogic.Flags.OBJECTIVES_ENABLED.enabled=false
            assert(not cold:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            _LiveOpsCatalogLogic.Flags.OBJECTIVES_ENABLED.enabled=true
            -- Existing legacy shutdown is retained on first document creation.
            db={OBJECTIVES_ENABLED='false'}
            cold=instance() -- separate world: a live reader must reject a backwards storage revision
            cold:RefreshCatalog(); assert(not cold:IsFeatureEnabled('OBJECTIVES_ENABLED'))
        ''')

    def test_future_nested_resources_rejected_before_mutation(self):
        self.lua.execute('''
            for _,key in ipairs({'audioSettings','displaySettings','mutationConfigs','tutorialState'}) do
                local data={schemaVersion=1,dataVersion=9,gold=123}
                data[key]={schemaVersion=2,unknown='preserve'}
                local before=_HttpService:JSONEncode(data)
                local result=_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(data,{})
                assert(not result.ok and string.find(result.code,'NESTED_SCHEMA_FUTURE'))
                assert(_HttpService:JSONEncode(data)==before)
            end
        ''')

    def test_new_request_gates_leave_existing_settlement_available(self):
        self.lua.execute('''
            local flags=_OperationalFlagLogic
            local prior=flags.IsFeatureEnabled
            flags.IsFeatureEnabled=function()return false end
            for _,name in ipairs({'RequestPlaceTransferBid','RequestReleaseCharacter',
                'RequestPurchaseShopProduct','RequestPrepareChaosEngraving','RequestDismantleEquipment',
                'RequestClaimObjective','RequestClaimAllGeneralMail'}) do
                assert(not _OperationalRequestApplicationLogic:IsRequestAllowed(name),name)
                local bridge={_T={activeOperation=name},Entity={PlayerComponent={ProfileCode='test'},
                    GetComponent=function()return nil end},ValidateCaller=function()return 'OK' end}
                assert(_GameRequestBridgeSupportLogic:AuthorizeMutation(bridge,'user','action')=='FEATURE_DISABLED')
            end
            for _,name in ipairs({'RequestClaimResult','RequestClaimAutoExploration',
                'RequestClaimLifecycleJob','RequestResolveChaosEngraving','RequestReadMarketMail',
                'RequestExecuteOperatorCommand','RequestClaimStarterWeapon'}) do assert(_OperationalRequestApplicationLogic:IsRequestAllowed(name),name) end
            flags.IsFeatureEnabled=prior
        ''')

    def test_checkpoint_backup_follows_nested_references_and_missing_chunks(self):
        self.lua.execute('''
            local backup=_PersistenceRecoveryLogic
            local db={['exploration-checkpoint:outer:1']='outer',
                ['exploration-checkpoint:inner:1']='inner'}
            local context={storage={GetAndWait=function(_,key)return db[key] and 0 or 1000002,db[key]end},
                values={},keys={},visited={}}
            local inner={prefix='exploration-checkpoint:inner',count=1,bytes=5}
            _ExplorationCheckpointStorageLogic.DecodeValue=function(_,raw,ref)
                assert(#raw==ref.bytes)
                return {ok=true,value=raw=='outer' and {nested=inner} or {hp=10}}
            end
            local root={segments={{reference={prefix='exploration-checkpoint:outer',count=1,bytes=5}}}}
            assert(backup:CollectReferences(context,root,0).ok and #context.keys==2)
            assert(not backup:CollectReferences(context,
                {prefix='exploration-checkpoint:outer',count=1,bytes=6},0).ok)
            _PersistenceDomainRegistryLogic.GetDescriptor=function()return {}end
            _PersistencePayloadCodecLogic={DecodePayload=function(_,body)
                return {ok=true,logicalJson=_HttpService:JSONEncode(root)}end}
            context.values={};context.keys={};context.visited={}
            assert(backup:CollectReferences(context,{kind='LIVE_INLINE_V1',body='encoded-session'},0).ok)
            assert(#context.keys==2,'inline session must retain nested replay references')
            db['exploration-checkpoint:inner:1']=nil
            context.values={};context.keys={};context.visited={}
            assert(not backup:CollectReferences(context,root,0).ok)
        ''')

    def test_mastery_permutations_and_duplicate_keys(self):
        self.lua.execute('''
            _ValidationResultLogic={FailFalse=function()return false end}
            local rows={2,1,3}
            local ds={GetRowCount=function()return 3 end, GetCell=function(_,row,key)
                if key=='enabled' then return 'true' end
                if key=='masteryLevel' then return tostring(rows[row]) end
                if key=='requiredExp' then return rows[row]==3 and '0' or '100' end
                return '10000'
            end}
            local logic=_SkillGrowthRuleCatalogLogic
            local result=logic:ParseSkillMasteryRuleData(ds,{MASTERY_MAX_LEVEL=3})
            assert(result and result.masteryLevels[1].requiredExp==100)
            rows={1,1,3}; assert(not logic:ParseSkillMasteryRuleData(ds,{MASTERY_MAX_LEVEL=3}))
            rows={1,2.5,3}; assert(not logic:ParseSkillMasteryRuleData(ds,{MASTERY_MAX_LEVEL=3}))
        ''')

    def test_missing_existing_domain_never_stages_default(self):
        self.lua.execute('''
            local m=_PlayerDBManagerComponent
            m.Entity={GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return m end
            end}
            m.StageBootstrapWrites=function()error('must not stage')end
            local result=m:MigrateBootstrapPayloads({batch={}}, {Core='original'},
                {'Core','Inventory'},{'Core'},'profile')
            assert(not result.ok and result.code=='ACCOUNT_DOMAIN_MISSING_RECOVERY_REQUIRED')
        ''')

    def test_late_bootstrap_cannot_reopen_closing_or_unsafe_session(self):
        self.lua.execute('''
            local manager=_PlayerDBManagerComponent
            local coordinator={Closing=true}
            manager.Entity={GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
            end}
            manager.LoadComplete=false;manager.IsLoading=false;manager.LoadAttempt=0
            manager:LoadAndBootstrap()
            assert(manager.LoadAttempt==0)
            coordinator.Closing=false;manager.UnsafeSession=true
            manager:LoadAndBootstrap()
            assert(manager.LoadAttempt==0)
        ''')


if __name__ == '__main__':
    unittest.main()
