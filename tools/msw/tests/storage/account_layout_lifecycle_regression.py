"""Full authored bootstrap and save coordinator with explicit native storage ports."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
from credit_connected_bootstrap_probe import bootstrap_case, load_once, plain


class AccountLayoutFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = load_once(bootstrap_case())
        assert cls.initial['requestReady'], cls.initial['terminalReason']
        cls.stores = cls.initial['_stores']
        cls.namespace = 'USER:host-connected-account'


    def loaded(self, stores=None):
        case = bootstrap_case(copy.deepcopy(self.stores if stores is None else stores))
        result = load_once(case)
        self.assertTrue(result['requestReady'], result['terminalReason'])
        return case, result


    def assert_logical_equal(self, left, right):
        # RunHistory's existing row decoder may reorder object properties. Compare all values;
        # separate physical-store assertions below still require unchanged stored bytes.
        self.assertEqual({k: json.loads(v) for k, v in left.items()},
                         {k: json.loads(v) for k, v in right.items()})


    def legacy_stores(self):
        stores = copy.deepcopy(self.stores)
        stores[self.namespace].update(self.initial['_domains'])
        return stores


class AccountLayoutLifecycleRegression(AccountLayoutFixture):
    def test_reset_preview_scope_reader_keeps_legacy_and_bundle_bytes_unchanged(self):
        for label, stores in [('legacy', self.legacy_stores()), ('bundle', self.stores)]:
            with self.subTest(format=label):
                # Inspect the supplied physical format before bootstrap can migrate a legacy account.
                case = bootstrap_case(copy.deepcopy(stores))
                for name in ['OperatorAccountReadAdapterLogic', 'OperatorAccountFieldCatalogLogic',
                             'OperatorInspectionPolicyLogic', 'OperatorProfileCodeLogic',
                             'OperatorAccountResetScopeLogic']:
                    case.h.load_class(name)
                before = plain(case, case.lua.globals().bootStores)
                case.lua.execute('''
                  local reader,scope=_OperatorAccountReadAdapterLogic,_OperatorAccountResetScopeLogic
                  -- The read-only adapter must work without the account mutation owner.
                  _OperatorAccountResetScopeLogic=nil
                  local profile=owner.PlayerComponent.ProfileCode
                  local before=#bootIo
                  for _,requested in ipairs({{'ROSTER'},{'PROGRESS'},{'ALL'}})do
                    local selected=scope:Resolve(requested)
                    assert(selected.ok)
                    local keys=scope:DomainKeys(selected.scopes)
                    local result=reader:ReadResetDomainKeys(profile,keys)
                    assert(result.ok,result.code)
                    for _,key in ipairs(keys)do
                      assert(result.domains[key].status=='READABLE',key..':'..tostring(result.domains[key].status))
                    end
                    if requested[1]=='ALL' then assert(#keys==13,'all reset domains must be inspected')end
                  end
                  -- Ordinary account inspection retains its previous allow-list.
                  assert(reader:ReadDomainKeys(profile,{'PlayerCore','GameplayFactOutbox'}).code=='ARGUMENT_INVALID')
                  assert(reader:ReadResetDomainKeys(profile,{'PlayerCore','account-session:v1'}).code=='ARGUMENT_INVALID')
                  local allowed={}
                  for _,key in ipairs(_OperatorAccountFieldCatalogLogic:ResetReadDomains())do
                    assert(not allowed[key],'duplicate reset read domain: '..key)
                    allowed[key]=true
                  end
                  local all=scope:DomainKeys(scope.ScopeOrder)
                  assert(#all==13 and #_OperatorAccountFieldCatalogLogic:ResetReadDomains()==#all)
                  for _,key in ipairs(all)do assert(allowed[key],'reset domain omitted: '..key)end
                  assert(#_OperatorAccountFieldCatalogLogic:ReadDomains()==8,'ordinary read scope widened')
                  for index=before+1,#bootIo do
                    assert(bootIo[index].method=='BatchGetAndWait','reset impact wrote storage')
                  end
                ''')
                # All physical bytes, including receipts and pending-job data, remain unchanged.
                self.assertEqual(plain(case, case.lua.globals().bootStores), before)

    def test_new_and_cold_load_keep_thirteen_domains_and_ten_physical_roots(self):
        self.assertTrue(self.initial['projectReadinessReady'], self.initial['projectReadinessCode'])
        self.assertEqual(self.initial['preHookDomainCount'], 13)
        self.assertEqual(len(self.initial['persistedDomains']), 13)
        self.assertEqual(len(self.initial['physicalDomainKeys']), 10)
        case, cold = self.loaded()
        self.assertTrue(cold['projectReadinessReady'], cold['projectReadinessCode'])
        self.assertEqual(cold['preHookDomainCount'], 13)
        self.assert_logical_equal(cold['_logical'], self.initial['_logical'])
        self.assertEqual(cold['_stored'], self.initial['_stored'])
        # Attendance is deliberately deferred until the ordinary periodic/leave save.
        # A clean cold-login assertion must begin from a confirmed fact bundle.
        self.assertTrue(cold['dirtyAfterLogin'])
        case.lua.execute("assert(coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))")
        confirmed_stores = plain(case, case.lua.globals().bootStores)
        _, confirmed = self.loaded(confirmed_stores)
        self.assertTrue(confirmed['projectReadinessReady'], confirmed['projectReadinessCode'])
        self.assertEqual(confirmed['preHookDomainCount'], 13)
        self.assert_logical_equal(confirmed['_logical'], cold['_logical'])
        self.assertEqual(confirmed['_stored'], confirmed_stores[self.namespace])
        self.assertFalse(confirmed['dirtyAfterLogin'])


    def test_selected_resources_never_save_unselected_dirty_core(self):
        case, _ = self.loaded()
        case.lua.execute('''
            local core=owner:GetComponent('script.PlayerCoreDataComponent')
            local before=coordinator._T.accountLayout.confirmed.PlayerCore
            local changed=_HttpService:JSONDecode(core.PayloadJson)
            changed.publicOwnerId='00000000-0000-0000-0000-999999999999'
            core:RestorePayload(_HttpService:JSONEncode(changed))
            coordinator:MarkDomainDirty('PlayerCore')
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
            assert(coordinator:IsDirty())
            assert(coordinator.DomainGenerations.PlayerCore~=coordinator.SavedDomainGenerations.PlayerCore)
            assert(coordinator.DomainGenerations.Resources==coordinator.SavedDomainGenerations.Resources)
            local read=_SharedStorageLogic:ReadAccountInspectionKeys(owner.PlayerComponent.ProfileCode,{'Resources','PlayerCore'})
            assert(read.ok)
            assert(_HttpService:JSONDecode(read.values.PlayerCore).publicOwnerId==_HttpService:JSONDecode(before).publicOwnerId)
        ''')


    def test_partial_batch_acks_only_selected_logical_keys_and_latest_generation(self):
        case, _ = self.loaded()
        case.lua.execute('''
            coordinator:MarkDomainDirty('PlayerCore');coordinator:MarkDomainDirty('QuestProgress')
            local native=_DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage=function(service,id)
                local storage=native(service,id)
                local write=storage.BatchSetAndWait
                storage.BatchSetAndWait=function(self,values)
                    assert(values.PlayerCore~=nil and values.QuestProgress~=nil)
                    local code,keys=write(self,{PlayerCore=values.PlayerCore})
                    assert(code==0)
                    return 1000006,keys
                end
                return storage
            end
            assert(not coordinator:SaveDirtyAndWait('LAYOUT_PARTIAL_TEST'))
            assert(manager.RequestReady and not manager.UnsafeSession)
            assert(coordinator.DomainGenerations.PlayerCore==coordinator.SavedDomainGenerations.PlayerCore)
            assert(coordinator.DomainGenerations.QuestProgress~=coordinator.SavedDomainGenerations.QuestProgress)
            _DataStorageService.GetUserDataStorage=native
            assert(coordinator:SaveDirtyAndWait('LAYOUT_PARTIAL_RETRY'))
            coordinator:MarkDomainDirty('Resources')
            _DataStorageService.GetUserDataStorage=function(service,id)
                local storage=native(service,id)
                local write=storage.BatchSetAndWait
                storage.BatchSetAndWait=function(self,values)
                    coordinator:MarkDomainDirty('Resources')
                    return write(self,values)
                end
                return storage
            end
            assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
            assert(coordinator:IsDirty(),'a newer generation must remain dirty after ACK')
        ''')


    def test_atomic_timeout_keeps_shadow_unconfirmed_and_blocks_affected_saves(self):
        case, _ = self.loaded()
        case.lua.execute('''
            local before=coordinator._T.accountLayout.confirmed.Resources
            coordinator:MarkDomainDirty('Resources')
            bootFailure={method='TransactSetByInfoAndWait',code=1000004,afterCommit=true}
            assert(not coordinator:SaveAtomicKeysAndWait({'PlayerCore','Resources'},'LAYOUT_TIMEOUT'))
            assert(not manager.UnsafeSession and manager.RequestReady)
            local blocked=coordinator:GetBlockedDomains()
            assert(blocked.PlayerCore~=nil and blocked.Resources~=nil)
            assert(blocked.Inventory==nil and coordinator:CanWriteDomains({'Inventory'}))
            assert(coordinator._T.accountLayout.confirmed.Resources==before)
            local calls=#bootIo
            assert(not coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
            assert(#bootIo==calls)
        ''')


    def test_recovery_copies_physical_bundles_and_validates_all_logical_domains(self):
        case, _ = self.loaded()
        case.lua.execute('''
            local keys=_PersistenceDomainRegistryLogic:GetStorageKeys()
            local values=bootStores['USER:'..owner.PlayerComponent.ProfileCode]
            local layout=_PersistenceAccountLayoutLogic:Expand(values,keys)
            assert(layout.ok and #layout.roots==10)
            local storage=_SharedStorageLogic:GetUserStorage(owner)
            local preserved=_PersistenceRecoveryLogic:Preserve({storage=storage,originalPayloads=values},layout.roots)
            assert(preserved.ok,preserved.code)
            local raw=values['recovery:'.._PersistenceRecoveryLogic.ReleaseId]
            local manifest=_HttpService:JSONDecode(raw)
            assert(#manifest.roots==10)
            local read=_PersistenceRecoveryLogic:ReadSnapshot({storage=storage},manifest)
            assert(read.ok,read.code)
            -- A retained release backup can predate the current roots. Match every copied
            -- source byte to its immutable backup entry, not to later migrated account data.
            for _,entry in ipairs(manifest.entries) do
                assert(read.values[entry.sourceKey]==values[entry.backupKey])
            end
            local firstBackup=_HttpService:JSONEncode(read.values)
            local core=owner:GetComponent('script.PlayerCoreDataComponent')
            local changed=_HttpService:JSONDecode(core.PayloadJson)
            changed.publicOwnerId='00000000-0000-0000-0000-777777777777'
            core:RestorePayload(_HttpService:JSONEncode(changed))
            coordinator:MarkDomainDirty('PlayerCore')
            assert(coordinator:SaveAtomicKeysAndWait({'PlayerCore'},'BACKUP_RETENTION_TEST'))
            assert(values.PlayerCore~=read.values.PlayerCore,'test did not change a physical root')
            local retained=_PersistenceRecoveryLogic:Preserve({storage=storage,originalPayloads=values},layout.roots)
            assert(retained.ok and retained.retained)
            assert(values['recovery:'.._PersistenceRecoveryLogic.ReleaseId]==raw,'retained manifest overwritten')
            local again=_PersistenceRecoveryLogic:ReadSnapshot({storage=storage},manifest)
            assert(again.ok and _HttpService:JSONEncode(again.values)==firstBackup,'immutable backup rewritten')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
