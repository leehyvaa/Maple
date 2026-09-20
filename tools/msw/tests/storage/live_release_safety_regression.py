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
        cls.h.load_class('PlayerDBManagerComponent', {'MigrateBootstrapPayloads', 'LoadAndBootstrap'})
        cls.h.load_class('PersistenceRecoveryLogic')
        cls.h.load_class('PersistenceSessionOwnershipLogic')
        cls.h.load_class('PaidCrystalReceiptStorageLogic')
        cls.h.load_class('ExplorationCheckpointStorageLogic', {'CollectReferenceKeys'})
        cls.h.load_class('PlayerSaveCoordinatorComponent', {'FlushOnLeave'})

    def test_leave_closes_save_gates_before_yielding_ownership_release(self):
        self.lua.execute('''
            local manager={SessionOwned=true,UnsafeSession=false,RequestReady=true,
                LoadComplete=true,LoadSucceeded=true,SessionToken='old',IsLoading=false}
            local owner={PlayerComponent={ProfileCode='profile'},GetComponent=function()return manager end}
            local coordinator=_PlayerSaveCoordinatorComponent
            coordinator.Entity=owner
            coordinator.SaveDirtyAndWait=function()assert(manager.RequestReady);return true end
            _DataStorageService={GetUserDataStorage=function()return {}end}
            local lock=_PersistenceSessionOwnershipLogic
            local prior=lock.Release
            lock.Release=function()
                assert(not manager.RequestReady and not manager.LoadComplete and not manager.LoadSucceeded)
                assert(coordinator.Closing and manager.SessionOwned)
                return true
            end
            assert(coordinator:FlushOnLeave() and not manager.SessionOwned)
            lock.Release=prior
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

    def test_local_session_exclusion_and_automatic_restart_recovery(self):
        self.lua.execute('''
            Environment.IsPublishedPlay=function()return true end
            isvalid=function(value)return value~=nil and value.destroyed~=true end
            local function forbidden()error('durable user lock must not be consulted')end
            local storage={UserId='test-owner',GetAndWait=forbidden,SetAndWait=forbidden,UpdateAndWait=forbidden}
            local first,second={},{ }
            local context={storage=storage,owner=first}
            local lock=_PersistenceSessionOwnershipLogic
            assert(lock:Acquire(context,'server-A').ok)
            assert(lock:Acquire(context,'server-A').ok)
            context.owner=second
            assert(not lock:Acquire(context,'server-B').ok)
            assert(not lock:Release(context,'server-B'))
            assert(lock:Release(context,'server-A'))
            assert(lock:Acquire(context,'server-B').ok)
            assert(not lock:Release(context,'server-A'))
            second.destroyed=true;context.owner={}
            assert(lock:Acquire(context,'reconnect').ok,'destroyed entity cannot strand the account')
            lock:OnEndPlay()
            assert(lock:Acquire(context,'world-restart').ok,'no operator unlock after world teardown')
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
            _PersistenceDomainRegistryLogic={DecodePayloads=function(_,values)return {ok=true,values=values}end}
            _UtilLogic={NewGuid=function()return 'backup-test' end}
            local context={storage=storage,originalPayloads={Core=root},requiredRoots={'Core'}}
            failCopy=true
            assert(not backup:Preserve(context,{'Core'}).ok)
            assert(db['recovery:'..backup.ReleaseId]==nil and db.Core==root)
            failCopy=false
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
            db[manifest.entries[1].backupKey]=nil
            assert(not backup:Preserve(context,{'Core'}).ok)
        ''')

    def test_flags_peer_reconcile_and_failed_reads(self):
        self.lua.execute('''
            local prototype = _OperationalFlagLogic
            local function instance()
                local x = {Values={}, StorageName='flags', StateKey='state', CatalogRevision=0,
                    StorageRevision=0, RefreshGeneration=0, RefreshInProgress=false,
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
            _LiveOpsOverrideSupportLogic={NotifyRevision=function()end}
            local a,b=instance(),instance()
            a:RefreshCatalog(); b:RefreshCatalog()
            assert(b:IsFeatureEnabled('OBJECTIVES_ENABLED'))
            assert(a:SetValue('OBJECTIVES_ENABLED','false'))
            b:OnUpdate(30)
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
                local bridge={_T={activeOperation=name},ValidateCaller=function()return 'OK' end}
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
            m.CountPayloads=function(_,p,keys)local n=0; for _,k in ipairs(keys)do
                if p[k] and p[k]~='' then n=n+1 end end; return n end
            m.BuildExpansionPayloads=function()error('must not create defaults')end
            m.StageBootstrapWrites=function()error('must not stage')end
            local result=m:MigrateBootstrapPayloads({batch={}}, {Core='original'},
                {'Core','Inventory'},{'Core'},'profile')
            assert(not result.ok and result.code=='ACCOUNT_DOMAIN_MISSING_RECOVERY_REQUIRED')
        ''')

    def test_late_bootstrap_cannot_reopen_closing_or_unsafe_session(self):
        self.lua.execute('''
            local manager=_PlayerDBManagerComponent
            local coordinator={Closing=true}
            manager.Entity={GetComponent=function()return coordinator end}
            manager.LoadComplete=false;manager.IsLoading=false;manager.LoadAttempt=0
            manager:LoadAndBootstrap()
            assert(manager.LoadAttempt==0)
            coordinator.Closing=false;manager.UnsafeSession=true
            manager:LoadAndBootstrap()
            assert(manager.LoadAttempt==0)
        ''')


if __name__ == '__main__':
    unittest.main()
