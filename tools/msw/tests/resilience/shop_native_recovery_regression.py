"""Shop RPC -> real application/domain/UoW/coordinator/write pipeline/recovery.

The released CASH_ROSTER_SLOT product and its actual debit/right arithmetic run.
Engine IO/timer, serialization collection, wallet flush preparation and response
presentation are explicit host ports. Native tagged transaction strings, journal,
ACK sets and confirmation reads are retained and counted; no live storage access.
"""
from pathlib import Path
from contextlib import ExitStack
import csv
import io
import json
import math
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.resilience import shop_handler_phase_regression as shop_ports
import mlua_test_harness as harness_module

RELEASE = 'a23a64a6a1805e506e95f4705924e4008c46e1fd'


class ShopNativeRecovery(unittest.TestCase):
    def setUp(self):
        shop_ports.ShopHandlerPhases.setUp(self)
        for name in ('PlayerSaveCoordinatorComponent', 'PersistenceWriteRecoveryLogic',
                     'LiveOpsJournalStorageLogic', 'OperatorOperationReceiptLogic',
                     'PersistenceBootstrapWriteBatchLogic'):
            self.h.load_class(name)
        if not getattr(self, 'released_source', False):
            self.h.load_class('PersistenceRecoveryStepLogic')
        self.h.load_class('PlayerDBManagerComponent', {
            'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery', 'CapturePersistenceFailure',
            'BlockUnsafeSaves', 'HandleTerminalLoadFailure'})
        self.lua.execute('''
            coordinator=_PlayerSaveCoordinatorComponent
            coordinator.Entity=owner;coordinator._T={};components['script.PlayerSaveCoordinatorComponent']=coordinator
            manager.Entity=owner;manager._T={};manager.BlockUnsafeSaves=nil
            manager.CapturePersistenceFailure=nil;manager.UnsafeSession=false
            manager.AutosaveTimerId=0;manager.TerminalNoticeTimerId=0
            setmetatable(manager,{__index=_PlayerDBManagerComponent})
            manager.EnsureAutosaveTimer=function()end
            flags={};_ResiliencePolicyLogic.IsEnabled=function(_,id)return flags[id]~=false end
            _ResilienceRequestDomainPolicyLogic={DomainsForOperation=function(_,reason)
                return {known=true,reads={'Resources','Characters','Inventory'},writes={'Resources','Characters','Inventory'}}end}
            _PersistenceIncidentLogic={Begin=function()return 'synthetic-shop-incident'end,Notify=function()end,Record=function()end}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'Resources','Characters','Inventory','PendingJobs'}end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                assert(entity==owner);local values={}
                for _,key in ipairs(keys)do
                    values[key]=components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType].PayloadJson
                end
                return {ok=true,values=values}
            end
            _PersistenceDomainRegistryLogic.DecodePayloads=function(_,values,keys)
                local decoded={};for _,key in ipairs(keys)do
                    if values[key]~=nil then assert(type(_HttpService:JSONDecode(values[key]))=='table')end
                    decoded[key]=values[key]
                end
                return {ok=true,values=decoded}
            end
            resources.PrepareForPersistence=function()end -- Flush/catalog normalization boundary, not purchase arithmetic.
            manager.MarkDomainsDirty=function(_,keys)coordinator:MarkDomainsDirty(keys)end
            manager.SaveDomainsAtomicAndWait=function(_,keys,reason)return coordinator:SaveAtomicKeysAndWait(keys,reason)end
            writes=0;reads=0;getKeys=0;getBytes=0;setBytes=0;setCredits=0;getCredits=0;unexpectedNative=0
            stored={};submissions={};nativeMode='ACK';commitNative=true;confirmCode=0
            for _,key in ipairs(_PersistenceDomainRegistryLogic:GetStorageKeys())do
                stored[key]=components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType].PayloadJson
            end
            storage=setmetatable({},{__index=function(_,method)
                unexpectedNative=unexpectedNative+1;error('UNEXPECTED_STORAGE_METHOD:'..tostring(method))end})
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            storage.TransactSetByInfoAndWait=function(_,tagged)
                writes=writes+1;local values,infos={},{}
                for info,raw in pairs(tagged)do
                    values[info.Key]=raw;table.insert(infos,info)
                    setBytes=setBytes+#raw;setCredits=setCredits+2*math.max(1,math.ceil(#raw/4000))
                    if commitNative then stored[info.Key]=raw end
                end
                table.insert(submissions,values)
                if nativeMode=='THROW'then error('synthetic native lost response')end
                if nativeMode=='PARTIAL_ACK'then return 0,{{Key='Resources'}}end
                if nativeMode~='ACK'then return tonumber(nativeMode),{}end
                return 0,infos
            end
            storage.TransactSetAndWait=function(_,values)
                local tagged={};for key,raw in pairs(values)do tagged[DataStorageKeyInfo(key,'','')]=raw end
                return storage:TransactSetByInfoAndWait(tagged)
            end
            storage.BatchSetAndWait=function()unexpectedNative=unexpectedNative+1;error('SHOP_MULTI_DOMAIN_MUST_BE_ATOMIC')end
            storage.BatchGetAndWait=function(_,keys)
                reads=reads+1;getKeys=getKeys+#keys;local rows={}
                for _,key in ipairs(keys)do
                    local raw=stored[key];getBytes=getBytes+#(raw or '')
                    getCredits=getCredits+math.max(1,math.ceil(#(raw or '')/4000))
                    if raw~=nil then table.insert(rows,{KeyInfo={Key=key,Version='known'},Value=raw})end
                end
                if confirmCode~=0 then return confirmCode,nil end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            _DataStorageService=setmetatable({GetUserDataStorage=function(_,profile)
                assert(profile==owner.PlayerComponent.ProfileCode);return storage end},{__index=function(_,method)
                    unexpectedNative=unexpectedNative+1;error('UNEXPECTED_STORAGE_HANDLE:'..tostring(method))end})
            _TimerService={SetTimerOnce=function(_,callback,delay)scheduled={callback=callback,delay=delay};return 1 end,
                ClearTimer=function()end}
            wait=function(seconds)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds end
            coordinator._T.accountLayout={bundles={},confirmed=copy(stored),physicalConfirmed=copy(stored)}
            coordinator:Initialize()
            local older=inventory:CreateWorkingCopy();older.priorDeferredProgress=true;inventory:ReplaceData(older)
            coordinator.DomainGenerations.Inventory=9;coordinator.SavedDomainGenerations.Inventory=4
            originalIndependent=inventory.PayloadJson
            function tick()
                local recovery=coordinator._T.pendingWriteRecovery;assert(recovery~=nil)
                _UtilLogic.ElapsedSeconds=recovery.nextCheckAt;recovery.rounds=recovery.rounds+1
                coordinator:ResumeWriteRecovery(recovery.incidentId)
            end
            function assert_original_progress()
                assert(inventory.PayloadJson==originalIndependent)
                assert(coordinator.DomainGenerations.Inventory==9 and coordinator.SavedDomainGenerations.Inventory==4)
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and not manager.UnsafeSession)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
            end
            function assert_shop_once()
                assert(resources:GetData().wallet.dimension_crystal==15 and capacity()==16)
                assert(stored.Resources==resources.PayloadJson and stored.Characters==characters.PayloadJson)
                assert(coordinator._T.pendingWriteRecovery==nil);assert_original_progress()
            end
        ''')

    def tearDown(self):
        self.assertEqual(self.lua.globals().unexpectedNative, 0, 'native IO attempt escaped the measured boundary')
        shop_ports.ShopHandlerPhases.tearDown(self)

    def test_normal_rpc_uses_one_native_atomic_transaction_and_no_confirmation_read(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');invoke_purchase(id)
            assert(responses[#responses].ok and writes==1 and reads==0);assert_shop_once()
            local count=0;for key in pairs(submissions[1])do count=count+1 end
            assert(count==3 and submissions[1].Resources and submissions[1].Characters)
            assert(setCredits==6 and setBytes>0)
            invoke_purchase(id);assert(writes==1 and reads==0);assert_shop_once()
        ''')

    def test_unknown_committed_rpc_blocks_same_id_until_one_read_proves_original_transaction(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');local before=resources.PayloadJson
            nativeMode='1000001';invoke_purchase(id)
            assert(not responses[#responses].ok and writes==1 and reads==0)
            local frozen=coordinator._T.pendingWriteRecovery;assert(frozen~=nil)
            assert(resources.PayloadJson==before and capacity()==15)
            assert(not coordinator:CanWriteDomains({'Resources','Characters'}) and coordinator:CanWriteDomains({'PendingJobs'}))
            for i=1,3 do invoke_purchase(id);assert(writes==1 and reads==0 and coordinator._T.pendingWriteRecovery==frozen)end
            nativeMode='ACK';tick();assert_shop_once()
            assert(writes==1 and reads==1 and getKeys==3 and getCredits==3)
            invoke_purchase(id);assert(writes==1 and reads==1);assert_shop_once()
        ''')

    def test_known_uncommitted_rpc_reuses_frozen_prices_ids_and_strings(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');nativeMode='1000001';commitNative=false
            invoke_purchase(id);assert(writes==1 and reads==0)
            rosterProduct.price=999;nativeMode='ACK';commitNative=true
            tick();assert_shop_once();assert(writes==2 and reads==1)
            for key,raw in pairs(submissions[1])do assert(submissions[2][key]==raw)end
            assert(setCredits==12)
        ''')

    def test_incomplete_atomic_ack_requires_full_proof_before_publishing_success(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');nativeMode='PARTIAL_ACK';invoke_purchase(id)
            assert(not responses[#responses].ok and writes==1 and reads==0)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            nativeMode='ACK';tick();assert_shop_once();assert(writes==1 and reads==1)
            invoke_purchase(id);assert(writes==1 and reads==1);assert_shop_once()
        ''')

    def test_native_exception_waits_for_late_original_commit_without_blind_replay(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');nativeMode='THROW';commitNative=false
            invoke_purchase(id);assert(writes==1 and reads==0)
            for i=1,3 do tick();assert(writes==1 and coordinator._T.pendingWriteRecovery~=nil)end
            for key,raw in pairs(submissions[1])do stored[key]=raw end
            tick();assert_shop_once();assert(writes==1)
        ''')

    def test_recovery_switches_off_preserve_pending_then_on_confirms_without_new_purchase(self):
        self.lua.execute('''
            flags.RESILIENCE_RECHECK_ENABLED=false;flags.RESILIENCE_ROLLFORWARD_ENABLED=false
            flags.RESILIENCE_LIVE_RELOAD_ENABLED=false
            nativeMode='1000001';local id=newPurchaseId('native-original');invoke_purchase(id)
            local original=coordinator._T.pendingWriteRecovery
            assert(writes==1 and reads==0 and original~=nil)
            coordinator:OnUpdate(10);assert(scheduled==nil and reads==0)
            flags.RESILIENCE_RECHECK_ENABLED=true;tick()
            assert(writes==1 and reads==1 and coordinator._T.pendingWriteRecovery==original)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;flags.RESILIENCE_LIVE_RELOAD_ENABLED=true
            tick();assert_shop_once();assert(writes==1 and reads==1)
        ''')

    def test_confirmed_native_write_survives_reply_exception_with_no_second_charge(self):
        self.lua.execute('''
            expectedErrorCount=1;replyFault='THROW'
            local id=newPurchaseId('native-original');invoke_purchase(id)
            assert(writes==1 and reads==0 and completed[#completed]==false);assert_shop_once()
            replyFault=nil;invoke_purchase(id)
            assert(writes==1 and reads==0 and responses[#responses].ok);assert_shop_once()
        ''')

    def test_failed_confirmation_read_never_means_the_original_purchase_was_not_committed(self):
        self.lua.execute('''
            nativeMode='1000001';invoke_purchase(newPurchaseId('native-original'))
            local original=coordinator._T.pendingWriteRecovery;confirmCode=1000006
            tick();assert(writes==1 and reads==1 and coordinator._T.pendingWriteRecovery==original)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            assert_original_progress()
            confirmCode=0;tick();assert_shop_once();assert(writes==1 and reads==2)
        ''')

    def test_closing_owner_keeps_original_pending_proof_without_background_io(self):
        self.lua.execute('''
            nativeMode='1000001';invoke_purchase(newPurchaseId('native-original'))
            local original=coordinator._T.pendingWriteRecovery;coordinator.Closing=true
            tick();assert(writes==1 and reads==0 and coordinator._T.pendingWriteRecovery==original)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            assert_original_progress()
        ''')

    def test_application_prewrite_exception_restores_request_and_keeps_older_dirty_inventory(self):
        self.lua.execute('''
            expectedErrorCount=1
            _CommerceEntitlementDomainLogic.FindShopProduct=function()error('synthetic product lookup exception')end
            invoke_purchase(newPurchaseId('native-original'))
            assert(writes==0 and reads==0 and #reports==1 and completed[#completed]==false)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            assert(coordinator._T.pendingWriteRecovery==nil);assert_original_progress()
        ''')


class ShopReleaseCompatibility(unittest.TestCase):
    """One SKU, two actual handler rows; released writer/codec and cold bootstrap.

    Public synthetic thirteen-domain account only. Native storage/timer and JSON
    ordering are deterministic ports. Purchase arithmetic, UoW, old/current
    coordinator, journal, descriptor codec and account-layout writers execute.
    Collection validates declared headers; unrelated gameplay validators and
    wallet persistence normalization remain ports. Cold bootstrap additionally
    runs the released/current full Resources validator via the established
    rollback fixture. This is neither all-SKU nor full native/Maker coverage.
    """

    @classmethod
    def setUpClass(cls):
        cls.old_tree = tempfile.TemporaryDirectory(prefix='de-shop-release-source-')
        cls.old_root = Path(cls.old_tree.name)
        archive = subprocess.check_output(['git', 'archive', '--format=tar', RELEASE, 'RootDesk/MyDesk'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            for entry in source.getmembers():
                if not entry.isfile() or not entry.name.endswith(('.mlua', '.csv')):
                    continue
                destination = cls.old_root / entry.name
                assert destination.resolve().is_relative_to(cls.old_root.resolve())
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(source.extractfile(entry).read())
        cls.measurements = []

    @classmethod
    def tearDownClass(cls):
        report = os.environ.get('DE_SHOP_COMPAT_REPORT')
        if report:
            Path(report).write_text(json.dumps({'release': RELEASE, 'nativeBillingMeasured': False,
                'sku': 'CASH_ROSTER_SLOT', 'cases': cls.measurements}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        cls.old_tree.cleanup()

    def make_case(self, *, old=False, bundled=False, physical=None):
        roster = shop_ports.roster_fixture
        scout = roster.scout_ports
        source = self.old_root if old else ROOT
        case = ShopNativeRecovery()
        case.released_source = old
        with ExitStack() as stack:
            for module in (harness_module, roster, scout):
                stack.enter_context(patch.object(module, 'ROOT', source))
            case.setUp()
        self.addCleanup(case.tearDown)
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
        import checkpoint_decode_failure_regression as codec_fixture
        logical = json.loads((ROOT / 'tools/msw/fixtures/resilience/synthetic_account_corpus.json').read_text(encoding='utf-8'))['cases'][0]['expectedLogical']
        # These are fixed public fixture identities, never a replacement of a user's stored identity.
        logical = json.loads(json.dumps(logical).replace('host-connected-account', 'rewrite-profile')
                             .replace('host-connected-user', 'rewrite-user'))
        logical['Resources']['wallet']['dimension_crystal'] = 20
        lua = case.lua
        encode = lua.globals()._HttpService.JSONEncode
        lua.globals()._HttpService.JSONEncode = lambda receiver, value: json.dumps(
            json.loads(encode(receiver, value)), ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
        case.h.classes.pop('PersistenceDomainRegistryLogic', None)
        case.h.load_class('PersistenceDomainRegistryLogic')
        case.h.load_class('ExplorationCheckpointStorageLogic', set())
        with patch.object(codec_fixture, 'ROOT', source):
            codec_fixture.connect_actual_codec(case.h)
        with (source / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(encoding='utf-8-sig', newline='') as stream:
            descriptors = [dict(row, key=row['domainKey']) for row in csv.DictReader(stream) if row['enabled'] == 'true']
        for row in descriptors:
            for field in ('sortOrder', 'schemaVersion', 'warnBytes', 'maxBytes'):
                row[field] = int(row[field])
            for field in ('enabled', 'legacy', 'validate'):
                row[field] = row[field] == 'true'
        lua.globals().full_descriptors = lua.table_from(descriptors, recursive=True)
        lua.globals().full_logical = lua.table_from(logical, recursive=True)
        lua.globals().compat_bundled = bundled
        lua.globals().compat_physical = lua.table_from(physical) if physical is not None else None
        lua.execute('''
            owner.PlayerComponent.ProfileCode='rewrite-profile'
            compat_guid=0
            _UtilLogic.NewGuid=function()compat_guid=compat_guid+1;return string.format('%032x',compat_guid)end
            local registry=_PersistenceDomainRegistryLogic
            registry.IsReady=true;registry.CachedDescriptors=full_descriptors
            registry.CachedDescriptorsByKey={};registry.CachedStorageKeys={}
            for _,descriptor in ipairs(full_descriptors)do
                registry.CachedDescriptorsByKey[descriptor.key]=descriptor;table.insert(registry.CachedStorageKeys,descriptor.key)
            end
            local raw={}
            for key,value in pairs(full_logical)do raw[key]=_HttpService:JSONEncode(value)end
            if compat_physical~=nil then
                local expanded=registry and _PersistenceAccountLayoutLogic:Expand(compat_physical,registry:GetStorageKeys())
                assert(expanded.ok,expanded.code)
                local decoded=registry:DecodePayloads(expanded.values);assert(decoded.ok,decoded.code)
                raw=decoded.values
            end
            for _,descriptor in ipairs(full_descriptors)do
                local component=components[descriptor.componentType]
                if component==nil or component.Hydrate==nil then
                    component={_T={},Entity=owner,Hydrate=function(self,value)self.PayloadJson=value end,
                        GetData=function(self)return _HttpService:JSONDecode(self.PayloadJson)end,
                        CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson)end}
                    components[descriptor.componentType]=component
                end
                component:Hydrate(raw[descriptor.key])
                component.ValidatePayload=function(self)return self:GetData().schemaVersion==descriptor.schemaVersion end
            end
            if compat_physical~=nil then stored=copy(compat_physical)
            else
                local encoded=registry:EncodePayloads(raw);assert(encoded.ok,encoded.code)
                stored=copy(encoded.values)
                if compat_bundled then
                    local layout=_PersistenceAccountLayoutLogic
                    local previous=layout.EnableBundleMigrations;layout.EnableBundleMigrations=true
                    local packed=layout:Prepare({bundles={},confirmed=copy(stored),physicalConfirmed=copy(stored)},
                        encoded.values,registry:GetStorageKeys(),true)
                    layout.EnableBundleMigrations=previous;assert(packed.ok,packed.code);stored=packed.values
                end
            end
            local expanded=_PersistenceAccountLayoutLogic:Expand(stored,registry:GetStorageKeys());assert(expanded.ok,expanded.code)
            coordinator._T={accountLayout=expanded.state}
            coordinator.DomainGenerations=nil;coordinator.SavedDomainGenerations=nil;coordinator:Initialize()
            coordinator.DomainGenerations.Inventory=9;coordinator.SavedDomainGenerations.Inventory=4
            originalIndependent=inventory.PayloadJson
            writes=0;reads=0;getKeys=0;getBytes=0;setBytes=0;setCredits=0;getCredits=0;submissions={}
            compat_before=copy(stored)
            compat_id=newPurchaseId('released-compat')
        ''')
        return case

    def logical(self, case, physical):
        lua = case.lua
        lua.globals().compat_inspect = lua.table_from(physical)
        raw = lua.eval('''(function()
            local r=_PersistenceDomainRegistryLogic
            local expanded=_PersistenceAccountLayoutLogic:Expand(compat_inspect,r:GetStorageKeys());assert(expanded.ok,expanded.code)
            local decoded=r:DecodePayloads(expanded.values);assert(decoded.ok,decoded.code)
            local out={};for key,value in pairs(decoded.values)do out[key]=_HttpService:JSONDecode(value)end
            return _HttpService:JSONEncode(out)
        end)()''')
        return json.loads(raw)

    def metrics(self, case):
        globals_ = case.lua.globals()
        values = dict(globals_.submissions[1].items())
        sizes = {('opsjournal:*' if key.startswith('opsjournal:') else key): len(value.encode('utf-8')) for key, value in values.items()}
        return {'nativeTransactions': int(globals_.writes), 'nativeReads': int(globals_.reads),
                'setCredits': int(globals_.setCredits), 'getCredits': int(globals_.getCredits),
                'valueBytes': int(globals_.setBytes), 'valueBytesByKey': sizes,
                'tiersByKey': {key: max(1, math.ceil(size / 4000)) for key, size in sizes.items()}}

    def compare_normal(self, bundled):
        old = self.make_case(old=True, bundled=bundled)
        input_physical = dict(old.lua.globals().compat_before.items())
        current = self.make_case(physical=input_physical)
        self.assertTrue(input_physical == dict(current.lua.globals().compat_before.items()), 'released/current inputs differ')
        for case in (old, current):
            case.lua.execute('''
                invoke_purchase(compat_id);assert(responses[#responses].ok,responses[#responses].code)
                assert(writes==1 and reads==0 and capacity()==16 and resources:GetData().wallet.dimension_crystal==15)
                assert(resources:GetData().appliedOps['shop-purchase:'..compat_id]=='CASH_ROSTER_SLOT:1')
                assert(inventory.PayloadJson==originalIndependent)
                assert(coordinator.DomainGenerations.Inventory==9 and coordinator.SavedDomainGenerations.Inventory==4)
            ''')
        old_metrics, current_metrics = self.metrics(old), self.metrics(current)
        self.assertEqual(current_metrics, old_metrics)
        self.assertTrue(self.logical(current, dict(current.lua.globals().stored.items())) ==
                        self.logical(old, dict(old.lua.globals().stored.items())), 'released/current logical purchase outcomes differ')
        self.measurements.append({'layout': 'bundled' if bundled else 'split', 'released': old_metrics,
                                  'candidate': current_metrics, 'additionalSetCredits': 0, 'additionalGetCredits': 0})

    def test_released_and_current_same_split_input_have_identical_native_credit_and_bytes(self):
        self.compare_normal(False)

    def test_released_and_current_same_bundle_input_have_identical_native_credit_and_bytes(self):
        self.compare_normal(True)

    def cold_load(self, physical, old):
        import checkpoint_decode_failure_regression as codec_fixture
        import presentation_repair_rollback_regression as rollback_fixture
        fixture = rollback_fixture.PresentationRepairRollbackRegression()
        fixture.old_root = self.old_root
        with patch.object(codec_fixture, 'ROOT', self.old_root if old else ROOT):
            case = fixture.make_case(physical, old=old)
        case.lua.execute('''
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_manager.LoadComplete)
            assert(rewrite_writes==0 and rewrite_kicks==0 and rewrite_reads==1)
            assert(#rewrite_unexpected_io==0)
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(rewrite_components['script.PlayerResourceComponent']:GetData()))
        ''')
        self.assertEqual(dict(case.lua.globals().rewrite_durable.items()), physical)
        return case

    def test_new_purchase_old_cold_load_duplicate_old_save_and_new_cold_load_preserve_rights(self):
        for bundled in (False, True):
            with self.subTest(bundled=bundled):
                current = self.make_case(bundled=bundled)
                current.lua.execute('invoke_purchase(compat_id);assert(responses[#responses].ok)')
                purchased = dict(current.lua.globals().stored.items())
                expected = self.logical(current, purchased)
                old_load = self.cold_load(purchased, old=True)
                self.assertEqual(self.logical(old_load, purchased), expected)
                old_writer = self.make_case(old=True, physical=purchased)
                old_writer.lua.globals().compat_original_id = current.lua.globals().compat_id
                old_writer.lua.execute('''
                    -- A different native session generates fresh GUIDs; never collide with the saved purchase journal.
                    compat_guid=1000
                    invoke_purchase(compat_original_id)
                    assert(responses[#responses].ok and writes==0 and reads==0)
                    assert(resources:GetData().wallet.dimension_crystal==15 and capacity()==16)
                    assert(resources:GetData().appliedOps['shop-purchase:'..compat_original_id]=='CASH_ROSTER_SLOT:1')
                    local data=resources:CreateWorkingCopy()
                    data.audioSettings.bgmVolume=0.25;data.dataVersion=data.dataVersion+1
                    resources:ReplaceData(data);coordinator:MarkDomainDirty('Resources')
                    assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'ROLLBACK_COMPAT_SAVE'))
                    assert(writes==1 and reads==0)
                ''')
                old_saved = dict(old_writer.lua.globals().stored.items())
                for key, value in purchased.items():
                    if key.startswith('opsjournal:'):
                        self.assertEqual(old_saved[key], value)
                expected['Resources']['audioSettings']['bgmVolume'] = 0.25
                expected['Resources']['dataVersion'] += 1
                self.assertEqual(self.logical(old_writer, old_saved), expected)
                new_load = self.cold_load(old_saved, old=False)
                self.assertEqual(self.logical(new_load, old_saved), expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
