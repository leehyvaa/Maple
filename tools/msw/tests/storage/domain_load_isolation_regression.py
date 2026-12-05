"""Per-domain load isolation using authored loader/codec/validators and in-memory IO.

The private released account is already local. No network, Maker or operational DB
is accessed by this test. Unrelated primary-domain migrations remain explicit ports
in the shared rollback fixture; the six isolated validators run authored code.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import presentation_repair_rollback_regression as rollback_module


class DomainLoadIsolationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rollback_module.PresentationRepairRollbackRegression.setUpClass()

    @classmethod
    def tearDownClass(cls):
        rollback_module.PresentationRepairRollbackRegression.tearDownClass()

    def setUp(self):
        self.rollback = rollback_module.PresentationRepairRollbackRegression()
        self.original = self.rollback.copied_domains()
        self.case = self.rollback.make_case(self.original)
        self.h, self.lua = self.case.h, self.case.lua
        for name in ('PlayerGeneralMailComponent', 'PlayerLeagueComponent',
                     'PlayerQuestProgressComponent', 'PlayerAchievementProgressComponent',
                     'PlayerGameplayFactOutboxComponent', 'ObjectiveProgressPayloadPolicyLogic',
                     'LeagueTicketPolicyLogic', 'PersonalMailDeliveryLogic',
                     'GlobalMailCampaignLogic', 'GeneralMailLogic', 'GameplayFactOutboxLogic',
                     'StorageRetryBackoffLogic'):
            self.h.load_class(name)
        self.lua.execute('''
            local classes={GeneralMail=_PlayerGeneralMailComponent,League=_PlayerLeagueComponent,
                RunHistory=_RunHistoryComponent,QuestProgress=_PlayerQuestProgressComponent,
                AchievementProgress=_PlayerAchievementProgressComponent,
                GameplayFactOutbox=_PlayerGameplayFactOutboxComponent}
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                for key,class in pairs(classes)do
                    local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                    rewrite_components[descriptor.componentType]=setmetatable({Entity=rewrite_owner,_T={},
                        PayloadJson='',CachedJson=''}, {__index=class})
                end
                rewrite_history=rewrite_components['script.RunHistoryComponent']
                rewrite_components['script.CharacterDataComponent'].ReconcileRunLocks=function()
                    assert(rewrite_coordinator:CanWriteDomains({'ActiveRun','PendingJobs'}),
                        'run locks reconciled without required settlement receipts')
                    return {changed=false}
                end
            end
            -- Re-encode the released copy into current readable codecs before fault injection;
            -- tests below measure quarantine itself, not independent legacy codec upgrade writes.
            local registry=_PersistenceDomainRegistryLogic
            local expanded=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,registry:GetStorageKeys())
            local decoded=registry:DecodePayloads(expanded.values)
            local encoded=registry:EncodePayloads(decoded.values);assert(encoded.ok)
            rewrite_durable=encoded.values
            _UtilLogic.RandomIntegerRange=function(_,low,high)return low end
            _UtilLogic.RandomDouble=function()return 0.5 end
            isolation_source=copy(rewrite_durable)
            isolation_writes={};isolation_reads=0
            -- Authoritative persistence is a native in-memory port, not a stubbed coordinator.
            local storage=rewrite_storages['rewrite-profile']
            storage.BatchSetAndWait=function(_,values)
                table.insert(isolation_writes,copy(values));local keys={}
                for key,raw in pairs(values)do rewrite_durable[key]=raw;table.insert(keys,key)end
                return 0,keys
            end
            _LiveOpsJournalStorageLogic.Prepare=function()return {ok=true,changeCount=0}end
            rewrite_new_session()
            function assert_isolated(key)
                assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded,'isolated account not ready')
                assert(rewrite_kicks==0 and rewrite_manager.LoadAttempt==1 and rewrite_reads==1)
                local registry=_PersistenceDomainRegistryLogic
                for _,member in ipairs(registry:LoadIsolationGroup(key))do
                    assert(registry:IsLoadIsolated(rewrite_owner,member),'group member not isolated')
                    assert(not rewrite_coordinator:CanWriteDomains({member}))
                    local target=rewrite_components[registry:GetDescriptor(member).componentType]
                    local before=target.PayloadJson
                    assert(target:CreateWorkingCopy()==nil)
                    target:ReplaceData({schemaVersion=1})
                    if target.Store~=nil then target:Store({schemaVersion=1})end
                    assert(target.PayloadJson==before,'unavailable source mutated')
                    local unit=_PersistenceUnitOfWorkLogic:Begin(rewrite_owner,{{target=target,domainKey=member}})
                    assert(not unit.ok and unit.code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
                    assert(not registry:CollectPayloadsResult(rewrite_owner,{member}).ok)
                end
                assert(rewrite_coordinator:CanWriteDomains({'Resources','Inventory'}),'unrelated holdings blocked')
                assert(rewrite_writes==0,'isolated login wrote a placeholder or migration')
                for key,raw in pairs(isolation_source)do assert(rewrite_durable[key]==raw,'stored source changed')end
            end
            function isolate_payload(key,raw)
                rewrite_durable[key]=raw
                isolation_source=copy(rewrite_durable)
                rewrite_manager:LoadAndBootstrap()
                assert_isolated(key)
            end
        ''')
        self.original = dict(self.lua.globals().isolation_source.items())

    def test_future_schemas_isolate_each_reviewed_domain_without_retry_or_write(self):
        # Separate fresh owners avoid carrying a quarantine decision between independent cases.
        for key in ('GeneralMail', 'League', 'RunHistory', 'QuestProgress',
                    'AchievementProgress', 'GameplayFactOutbox'):
            with self.subTest(domain=key):
                self.lua.globals().case_key = key
                self.lua.globals().case_original = self.lua.table_from(self.original)
                self.lua.execute('''rewrite_durable=copy(case_original);rewrite_reads=0;rewrite_writes=0
                    rewrite_kicks=0;rewrite_timers={};rewrite_new_session()
                    isolate_payload(case_key,'{"schemaVersion":999,"receipt":"retain"}')''')

    def test_malformed_json_and_missing_mail_are_not_new_accounts(self):
        for raw in ('not-json', '', None):
            with self.subTest(shape=raw):
                self.lua.globals().case_raw = raw
                self.lua.globals().case_original = self.lua.table_from(self.original)
                self.lua.execute('''rewrite_durable=copy(case_original);rewrite_reads=0;rewrite_writes=0
                    rewrite_kicks=0;rewrite_timers={};rewrite_new_session()
                    isolate_payload('GeneralMail',case_raw)
                    assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')''')

    def test_missing_optional_domain_with_layout_migrations_enabled_never_stages_defaults(self):
        self.lua.execute('''
            _PersistenceAccountLayoutLogic.EnableBundleMigrations=true
            isolate_payload('QuestProgress',nil)
            assert(rewrite_writes==0 and rewrite_durable.QuestProgress==nil)
            assert(rewrite_durable.AchievementProgress==isolation_source.AchievementProgress)
        ''')

    def test_semantic_mail_receipt_damage_is_not_defaulted_or_acknowledged(self):
        self.lua.execute('''isolate_payload('GeneralMail',
            '{"schemaVersion":1,"mails":{"schemaVersion":1},"claimed":{"schemaVersion":1,"paid-mail":-1}}')
            local ingest=_PersonalMailDeliveryLogic:Ingest(rewrite_owner,'rewrite-user')
            assert(not ingest.ok and ingest.code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            assert(not _GeneralMailLogic:TryDeliverTemplateSnapshot(rewrite_owner,'ANY','delivery',{}).ok)
            assert(not _GlobalMailCampaignLogic:ReconcileCampaigns(rewrite_owner,{}).ok)
            assert(rewrite_reads==1 and rewrite_writes==0)
            assert(_PersistenceDomainRegistryLogic:IsOperationUnavailable(rewrite_owner,'RequestGetGeneralMail'))
            assert(not _PersistenceDomainRegistryLogic:IsOperationUnavailable(rewrite_owner,'RequestLoad'))
            assert(not _PersistenceDomainRegistryLogic:IsOperationUnavailable(rewrite_owner,'RequestGetLeague'))
        ''')

    def test_bad_objective_bundle_never_falls_back_to_abandoned_shadow_keys(self):
        self.lua.execute('''
            local layout=_PersistenceAccountLayoutLogic
            local state=layout:Expand(rewrite_durable,_PersistenceDomainRegistryLogic:GetStorageKeys()).state
            local keys={'QuestProgress','AchievementProgress','GameplayFactOutbox'}
            layout.EnableBundleMigrations=true
            local prepared=layout:Prepare(state,rewrite_durable,keys,true);assert(prepared.ok)
            rewrite_durable.QuestProgress='{"storageCodec":"UNKNOWN_FUTURE_BUNDLE","schemaVersion":99}'
            isolation_source=copy(rewrite_durable)
            layout.EnableBundleMigrations=false
            rewrite_manager:LoadAndBootstrap();assert_isolated('QuestProgress')
            local blocked=rewrite_coordinator:GetBlockedDomains()
            assert(blocked.ActiveRun~=nil and blocked.PendingJobs~=nil)
            assert(not _GameplayFactOutboxLogic:Stage(rewrite_owner,'fact','LOGIN',1,'{}'))
            assert(rewrite_durable.AchievementProgress==isolation_source.AchievementProgress)
            assert(rewrite_durable.GameplayFactOutbox==isolation_source.GameplayFactOutbox)
        ''')

    def test_dirty_and_leave_saves_preserve_isolated_source_and_save_independent_inventory(self):
        self.lua.execute('''isolate_payload('RunHistory','{"schemaVersion":999,"receipts":"keep"}')
            local inventory=rewrite_components['script.PlayerInventoryComponent']
            local data=inventory:GetData();data.dataVersion=(data.dataVersion or 1)+1
            inventory.PayloadJson=_HttpService:JSONEncode(data)
            rewrite_coordinator:MarkDomainDirty('Inventory')
            -- Even accidental dirty flags cannot cause a protected physical key to enter the write batch.
            rewrite_coordinator:MarkDomainsDirty({'RunHistory','ActiveRun','PendingJobs'})
            assert(rewrite_coordinator:WriteDirtyAndWait('PERIODIC_ISOLATION_TEST'))
            assert(#isolation_writes==1 and isolation_writes[1].Inventory~=nil)
            assert(isolation_writes[1].RunHistory==nil and isolation_writes[1].ActiveRun==nil
                and isolation_writes[1].PendingJobs==nil)
            assert(rewrite_durable.RunHistory==isolation_source.RunHistory)
            rewrite_coordinator.FenceEphemeralTerminalsOnLeave=function()error('invalid input reached leave settlement')end
            assert(rewrite_coordinator:FlushOnLeave({}))
            assert(rewrite_durable.RunHistory==isolation_source.RunHistory and rewrite_kicks==0)
        ''')

    def test_infrastructure_error_does_not_become_domain_quarantine(self):
        self.lua.execute('''rewrite_storages['rewrite-profile'].BatchGetAndWait=function()return 1000004,nil end
            rewrite_manager:LoadAndBootstrap()
            assert(not rewrite_manager.RequestReady and rewrite_manager._T.loadIsolatedDomains==nil)
            assert(next(rewrite_coordinator:GetBlockedDomains())==nil)
            assert(rewrite_writes==0 and rewrite_kicks==0 and rewrite_manager.LoadRetryTimerId>0)
        ''')

    def test_primary_holdings_are_readonly_without_fabricating_currency(self):
        self.lua.execute('''rewrite_durable.Resources='{"schemaVersion":999,"gold":123456}'
            local before=copy(rewrite_durable)
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_kicks==0)
            assert(rewrite_manager._T.loadIsolatedDomains.Resources~=nil and rewrite_writes==0)
            assert(not rewrite_coordinator:CanWriteDomains({'Resources'}))
            assert(not rewrite_coordinator:CanWriteDomains({'PlayerCore'}))
            for key,raw in pairs(before)do assert(rewrite_durable[key]==raw)end
        ''')

    def test_primary_holdings_still_fail_closed_without_fabricating_currency(self):
        # Preserve the WIP's separate economic fail-closed case. Current policy
        # keeps the account ready but denies every write to the unknown holding.
        self.lua.execute('''rewrite_durable.Resources='{"schemaVersion":999,"gold":123456}'
            local before=copy(rewrite_durable)
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded)
            assert(rewrite_manager._T.loadIsolatedDomains.Resources~=nil)
            assert(not rewrite_coordinator:CanWriteDomains({'Resources','PlayerCore'}))
            local resource=rewrite_components['script.PlayerResourceComponent']
            local unit=_PersistenceUnitOfWorkLogic:Begin(rewrite_owner,
                {{target=resource,domainKey='Resources'}})
            assert(not unit.ok and unit.code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            assert(not rewrite_manager:SaveDomainsAtomicAndWait(
                {'Resources'},'FUTURE_RESOURCE_MUST_NOT_SAVE'))
            assert(rewrite_writes==0 and rewrite_kicks==0)
            for key,raw in pairs(before)do assert(rewrite_durable[key]==raw)end
        ''')

    def test_old_code_rejects_the_same_preexisting_damage_without_new_schema_or_data_loss(self):
        # Rollback compatibility does not mean that released code learns the new isolation behavior.
        self.lua.execute('''isolate_payload('GeneralMail','{"schemaVersion":999,"claimed":"keep"}')''')
        preserved = dict(self.lua.globals().rewrite_durable.items())
        self.assertEqual(preserved['GeneralMail'], '{"schemaVersion":999,"claimed":"keep"}')
        self.assertEqual(set(preserved), set(self.original))
        for key in self.original:
            if key != 'GeneralMail':
                self.assertEqual(preserved[key], self.original[key], 'unrelated domain changed: '+key)
        for physical in (preserved, dict(self.original, GeneralMail=preserved['GeneralMail'])):
            old = self.rollback.make_case(physical, old=True)
            old.lua.execute('''rewrite_manager:LoadAndBootstrap()
                assert(not rewrite_manager.RequestReady and rewrite_writes==0)''')
            self.assertEqual(dict(old.lua.globals().rewrite_durable.items()), physical)


if __name__ == '__main__':
    unittest.main(verbosity=2)
